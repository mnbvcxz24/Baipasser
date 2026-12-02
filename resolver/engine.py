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

# These are phrases that strongly indicate an actual access gate. Avoid checking
# for isolated words such as "captcha" or "login": they commonly occur in
# scripts, libraries, help text, and unrelated page content.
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


class _VisibleTextParser(HTMLParser):
    """Collect readable HTML text while ignoring executable/hidden code blocks."""

    _IGNORED_TAGS = {"script", "style", "noscript", "svg"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._ignored_depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() in self._IGNORED_TAGS:
            self._ignored_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self._IGNORED_TAGS and self._ignored_depth:
            self._ignored_depth -= 1

    def handle_data(self, data: str) -> None:
        if not self._ignored_depth:
            self.parts.append(data)


def _looks_like_human_gate(response: requests.Response) -> bool:
    content_type = response.headers.get("content-type", "").lower()
    if "text/html" not in content_type:
        return False

    parser = _VisibleTextParser()
    try:
        parser.feed(response.text[:200_000])
    except Exception:
        # Malformed HTML should not by itself be treated as a verification gate.
        return False

    visible_text = re.sub(r"\s+", " ", " ".join(parser.parts)).strip().lower()
    return any(re.search(pattern, visible_text) for pattern in HUMAN_GATE_PATTERNS)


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

            # Process standard HTTP redirects first. An intermediary response
            # body should not prevent following its explicit Location header.
            if response.status_code in REDIRECT_CODES and location:
                next_url = urljoin(current, location)
                response.close()
                current = validate_public_http_url(next_url)
                if provider is None:
                    provider = detect_provider(current)
                continue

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
