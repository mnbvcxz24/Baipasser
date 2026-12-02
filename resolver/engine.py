from __future__ import annotations

from urllib.parse import urljoin

import requests

from .errors import InvalidURL, RedirectLimitExceeded, ResolverError
from .models import Hop, Resolution
from .providers import detect_provider
from .safety import validate_public_http_url

REDIRECT_CODES = {301, 302, 303, 307, 308}
GATE_MARKERS = (
    "captcha",
    "turnstile",
    "verify you are human",
    "complete the task",
    "complete the offer",
    "sign in to continue",
    "log in to continue",
    "human verification",
)


def _looks_like_human_gate(response: requests.Response) -> bool:
    content_type = response.headers.get("content-type", "").lower()
    if "text/html" not in content_type:
        return False
    sample = response.text[:200_000].lower()
    return any(marker in sample for marker in GATE_MARKERS)


def resolve_url(url: str, *, max_redirects: int = 10, timeout: float = 15.0) -> Resolution:
    if max_redirects < 0 or max_redirects > 30:
        raise InvalidURL("max_redirects must be between 0 and 30.")
    if timeout <= 0 or timeout > 120:
        raise InvalidURL("timeout must be greater than 0 and no more than 120 seconds.")

    current = validate_public_http_url(url)
    provider = detect_provider(current)
    hops: list[Hop] = []
    session = requests.Session()
    session.headers.update({"User-Agent": "UniversalLinkResolver/0.1 (+ordinary HTTP inspection)"})

    try:
        for _ in range(max_redirects + 1):
            validate_public_http_url(current)
            try:
                response = session.get(
                    current,
                    allow_redirects=False,
                    timeout=timeout,
                    stream=False,
                )
            except requests.RequestException as exc:
                return Resolution(url, provider, None, "http_error", hops, str(exc))

            location = response.headers.get("Location")
            hops.append(Hop(current, response.status_code, location))

            if _looks_like_human_gate(response):
                response.close()
                return Resolution(
                    url, provider, current, "human_action_required", hops,
                    "The page appears to require verification, login, or a human action. No gate was automated.",
                )

            if response.status_code in REDIRECT_CODES and location:
                next_url = urljoin(current, location)
                response.close()
                current = validate_public_http_url(next_url)
                if provider is None:
                    provider = detect_provider(current)
                continue

            final_url = response.url
            status = "resolved" if response.ok else "http_error"
            message = None if response.ok else f"Server returned HTTP {response.status_code}."
            response.close()
            return Resolution(url, provider, final_url, status, hops, message)

        raise RedirectLimitExceeded(f"More than {max_redirects} redirects.")
    except ResolverError:
        raise
    finally:
        session.close()
