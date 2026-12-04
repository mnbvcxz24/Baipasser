from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urljoin

import requests

from .errors import InvalidURL, RedirectLimitExceeded, ResolverError
from .models import Hop, Resolution
from .providers import detect_provider
from .safety import validate_public_http_url

REDIRECT_CODES = {301, 302, 303, 307, 308}
HUMAN_GATE_PATTERNS = (
    r"verify\s+you\s+are\s+human",
    r"human\s+verification\s+(?:required| is required)",
    r"complete\s+(?:the\s+)?(?:security\s+)?(?:check|verification|task|offer)",
    r"sign\s+in\s+to\s+continue",
    r"log\s+in\s+to\s+continue",
    r"checking\s+your\s+browser\s+before\s+accessing",
    r"please\s+confirm\s+you\s+are\s+not\s+a\s+robot",
    r"security\s+challenge\s+(?:required|in progress)",
)
FLUXUS_CHECKPOINT_PATTERNS = (
    r"key\s*system",
    r"checkpoint",
    r"get\s+(?:your\s+)?key",
    r"complete\s+(?:the\s+)?(?:steps|tasks|offers)",
)


class _PageParser(HTMLParser):
    """Collect visible text and static navigation hints without executing scripts."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._ignored_depth = 0
        self.parts: list[str] = []
        self.meta_refresh: str | None = None
        self.script_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        values = {key.lower(): value for key, value in attrs if key}
        if tag in {"style", "noscript", "svg"}:
            self._ignored_depth += 1
        if tag == "meta" and (values.get("http-equiv") or "").lower() == "refresh":
            self.meta_refresh = values.get("content")
        if tag == "script":
            self._ignored_depth += 1
            self.script_parts.append("")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"style", "noscript", "svg", "script"} and self._ignored_depth:
            self._ignored_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._ignored_depth:
            if self.script_parts:
                self.script_parts[-1] += data
        else:
            self.parts.append(data)


def _extract_static_redirect(response: requests.Response) -> str | None:
    """Read explicit literal redirects; never execute page JavaScript."""
    content_type = response.headers.get("content-type", "").lower()
    if "text/html" not in content_type:
        return None

    parser = _PageParser()
    try:
        parser.feed(response.text[:200_000])
    except Exception:
        return None

    if parser.meta_refresh:
        match = re.search(r"url\s*=\s*['\"]?([^;'\"]+)['\"]?", parser.meta_refresh, re.I)
        if match:
            return match.group(1).strip()

    patterns = (
        r"(?:window\.)?location\.href\s*=\s*['\"]([^'\"]+)['\"]",
        r"(?:window\.)?location\.assign\(\s*['\"]([^'\"]+)['\"]\s*\)",
        r"(?:window\.)?location\.replace\(\s*['\"]([^'\"]+)['\"]\s*\)",
    )
    for script in parser.script_parts:
        for pattern in patterns:
            match = re.search(pattern, script, re.I)
            if match:
                return match.group(1).strip()
    return None


def _visible_text(response: requests.Response) -> str:
    if "text/html" not in response.headers.get("content-type", "").lower():
        return ""
    parser = _PageParser()
    try:
        parser.feed(response.text[:200_000])
    except Exception:
        return ""
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip().lower()


def _looks_like_human_gate(response: requests.Response) -> bool:
    visible_text = _visible_text(response)
    return any(re.search(pattern, visible_text) for pattern in HUMAN_GATE_PATTERNS)


def _looks_like_fluxus_checkpoint(provider: str | None, visible_text: str) -> bool:
    return provider == "fluxus" and any(
        re.search(pattern, visible_text) for pattern in FLUXUS_CHECKPOINT_PATTERNS
    )


def resolve_url(url: str, *, max_redirects: int = 10, timeout: float = 15.0) -> Resolution:
    if max_redirects < 0 or max_redirects > 30:
        raise InvalidURL("max_redirects must be between 0 and 30.")
    if timeout <= 0 or timeout > 120:
        raise InvalidURL("timeout must be greater than 0 and no more than 120 seconds.")

    current = validate_public_http_url(url)
    provider = detect_provider(current)
    hops: list[Hop] = []
    session = requests.Session()
    session.headers.update({"User-Agent": "UniversalLinkResolver/0.2 (+ordinary HTTP inspection)"})

    try:
        for _ in range(max_redirects + 1):
            validate_public_http_url(current)
            try:
                response = session.get(
                    current, allow_redirects=False, timeout=timeout, stream=False
                )
            except requests.RequestException as exc:
                return Resolution(url, provider, None, "http_error", hops, str(exc))

            location = response.headers.get("Location")
            hops.append(Hop(current, response.status_code, location))

            if response.status_code in REDIRECT_CODES and location:
                next_url = urljoin(current, location)
                response.close()
                current = validate_public_http_url(next_url)
                if provider is None:
                    provider = detect_provider(current)
                continue

            visible_text = _visible_text(response)

            static_redirect = _extract_static_redirect(response)
            if static_redirect:
                next_url = validate_public_http_url(urljoin(current, static_redirect))
                hops[-1].location = next_url
                response.close()
                current = next_url
                if provider is None:
                    provider = detect_provider(current)
                continue

            # Classify a Fluxus key checkpoint before generic "complete the task"
            # wording can classify the same page as a generic human gate.
            # Fluxus pages often render their checkpoint with client-side code.
            # A static HTTP fetch can therefore return a successful page without
            # exposing checkpoint text or its eventual destination. Do not report
            # that unchanged provider page as a successfully resolved link.
            if (provider == "fluxus" or detect_provider(current) == "fluxus") and response.ok:
                response.close()
                detail = (
                    "Fluxus checkpoint text detected."
                    if _looks_like_fluxus_checkpoint(provider, visible_text)
                    else "Fluxus returned a page that requires browser-side inspection; its destination was not present in the static response."
                )
                return Resolution(
                    url, "fluxus", current, "provider_checkpoint_required", hops,
                    detail + " Open the page in your browser and complete any required steps manually. This resolver does not automate checkpoints or extract keys.",
                )

            if _looks_like_human_gate(response):
                response.close()
                return Resolution(
                    url, provider, current, "human_action_required", hops,
                    "Visible page text indicates verification or another human action. No gate was automated.",
                )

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
