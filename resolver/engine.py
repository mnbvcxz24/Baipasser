from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urljoin

import requests

from .errors import InvalidURL, RedirectLimitExceeded, ResolverError
from .browser import inspect_browser_navigation
from .lootlabs import extract_directory_files, extract_lootlabs_destination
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


def _parse_page(response: requests.Response) -> _PageParser | None:
    if "text/html" not in response.headers.get("content-type", "").lower():
        return None
    parser = _PageParser()
    try:
        parser.feed(response.text[:200_000])
    except Exception:
        return None
    return parser


def _extract_static_redirect(response: requests.Response) -> str | None:
    """Read explicit literal redirects; never execute page JavaScript."""
    parser = _parse_page(response)
    if parser is None:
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
    parser = _parse_page(response)
    if parser is None:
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

    original_url = validate_public_http_url(url)
    provider = detect_provider(original_url)
    current = original_url
    hops: list[Hop] = []

    # LootLabs' loot-reward.com/t?cc= links contain a Base64-encoded JSON
    # destination. Decode that public parameter before making a network request.
    lootlabs_destination = extract_lootlabs_destination(original_url)
    if lootlabs_destination:
        provider = provider or "lootlabs"
        current = validate_public_http_url(lootlabs_destination)
        hops.append(Hop(original_url, None, current))

    session = requests.Session()
    session.headers.update({"User-Agent": "Baipasser/0.4 (+public link inspection)"})
    if lootlabs_destination:
        session.headers.update({
            "Referer": "https://loot-reward.com/",
            "Origin": "https://loot-reward.com",
        })
        # Establish ordinary LootLabs session cookies for hosts that require the
        # documented referrer/session context when serving the decoded file URL.
        try:
            warmup = session.get(
                "https://loot-reward.com/", allow_redirects=False, timeout=timeout
            )
            warmup.close()
        except requests.RequestException:
            pass

    try:
        for _ in range(max_redirects + 1):
            current = validate_public_http_url(current)
            try:
                response = session.get(
                    current, allow_redirects=False, timeout=timeout, stream=False
                )
            except requests.RequestException as exc:
                return Resolution(url, provider, None, "http_error", hops, str(exc))

            location = response.headers.get("Location")
            hops.append(Hop(current, response.status_code, location))

            if response.status_code in REDIRECT_CODES and location:
                next_url = validate_public_http_url(urljoin(current, location))
                response.close()
                current = next_url
                if provider is None:
                    provider = detect_provider(current)
                continue

            static_redirect = _extract_static_redirect(response)
            if static_redirect:
                next_url = validate_public_http_url(urljoin(current, static_redirect))
                hops[-1].location = next_url
                response.close()
                current = next_url
                if provider is None:
                    provider = detect_provider(current)
                continue

            visible_text = _visible_text(response)

            if detect_provider(current) == "fluxus" and response.ok:
                response.close()
                detail = (
                    "Fluxus checkpoint text detected."
                    if _looks_like_fluxus_checkpoint("fluxus", visible_text)
                    else "Fluxus returned a browser-rendered key-system page; no destination was present in the static response."
                )
                return Resolution(
                    url, provider or "fluxus", current, "provider_checkpoint_required", hops,
                    detail + " Open it in your browser and complete any required steps manually. Baipasser does not automate checkpoints or extract keys.",
                )

            if _looks_like_human_gate(response):
                response.close()
                return Resolution(
                    url, provider, current, "human_action_required", hops,
                    "Visible page text indicates verification or another human action. No gate was automated.",
                )

            if detect_provider(current) is not None and response.ok:
                current_provider = detect_provider(current)
                response.close()
                return Resolution(
                    url, provider or current_provider, current,
                    "provider_checkpoint_required", hops,
                    f"{current_provider} returned a provider page without exposing a static destination URL. Open it in your browser and complete any required steps manually, then paste the resulting destination URL. No checkpoint or offer was automated.",
                )

            final_url = response.url or current
            response_ok = response.ok
            response_status = response.status_code
            content_type = response.headers.get("content-type", "").lower()
            page_text = response.text if "text/html" in content_type else ""
            response.close()

            if not response_ok:
                return Resolution(
                    url, provider, final_url, "http_error", hops,
                    f"Server returned HTTP {response_status}.",
                )

            # The LootLabs reference tool also recognizes ordinary web-index pages.
            # Report candidate files without downloading or executing them.
            if provider == "lootlabs" and page_text:
                candidates = extract_directory_files(page_text, final_url)
                if candidates:
                    return Resolution(
                        url, provider, final_url, "directory_listing", hops,
                        "LootLabs destination is a directory listing. Select a listed file URL; Baipasser does not download files automatically.",
                        candidates,
                    )

            if current != original_url and detect_provider(current) is None:
                return Resolution(
                    url, provider, final_url, "resolved", hops,
                    "Destination reached through decoded LootLabs data, HTTP redirect, or static navigation.",
                )

            if detect_provider(current) is None:
                browser_url, browser_hops, browser_text, browser_error = (
                    inspect_browser_navigation(current, timeout=timeout)
                )
                if browser_hops:
                    hops.extend(browser_hops)
                if browser_text and any(
                    re.search(pattern, browser_text) for pattern in HUMAN_GATE_PATTERNS
                ):
                    return Resolution(
                        url, provider, browser_url or current, "human_action_required",
                        hops, "The rendered page requires a human action. Baipasser did not interact with the page.",
                    )
                if browser_url and browser_url.rstrip("/") != current.rstrip("/"):
                    final_browser_status = browser_hops[-1].status if browser_hops else None
                    if final_browser_status is not None and not 200 <= final_browser_status < 400:
                        return Resolution(
                            url, provider, browser_url, "http_error", hops,
                            f"Browser navigation reached a destination that returned HTTP {final_browser_status}.",
                        )
                    if detect_provider(browser_url):
                        return Resolution(
                            url, detect_provider(browser_url), browser_url,
                            "provider_checkpoint_required", hops,
                            "Navigation reached a recognized provider page. Complete any required steps manually; no checkpoint or offer was automated.",
                        )
                    return Resolution(
                        url, provider, browser_url, "resolved", hops,
                        "Destination found through ordinary browser-rendered navigation.",
                    )
                detail = browser_error or "No destination redirect was exposed."
                return Resolution(
                    url, provider, final_url, "no_redirect_found", hops,
                    detail + " The page stayed on the submitted URL; it is not reported as resolved.",
                )

            return Resolution(
                url, provider, final_url, "no_redirect_found", hops,
                "The page returned successfully but did not expose a destination redirect. It is not reported as resolved.",
            )

        raise RedirectLimitExceeded(f"More than {max_redirects} redirects.")
    except ResolverError:
        raise
    finally:
        session.close()
