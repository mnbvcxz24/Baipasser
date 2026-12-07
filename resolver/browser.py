from __future__ import annotations

from .errors import ResolverError
from .models import Hop
from .safety import validate_public_http_url


def inspect_browser_navigation(
    url: str, *, timeout: float = 15.0, wait_ms: int = 3500
) -> tuple[str | None, list[Hop], str | None, str | None]:
    """
    Render an ordinary, unrecognized page to observe client-side navigation.
    It never clicks, submits forms, solves challenges, or interacts with page UI.
    Returns (final_url, hops, visible_text, error_message).
    """
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None, [], None, "Browser support is not installed. Install requirements.txt."

    hops: list[Hop] = []
    visible_text: str | None = None
    final_url: str | None = None

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(java_script_enabled=True)
            page = context.new_page()

            def guard_request(route):
                try:
                    validate_public_http_url(route.request.url)
                except ResolverError:
                    route.abort()
                else:
                    route.continue_()

            page.route("**/*", guard_request)

            def record_navigation(response):
                try:
                    if response.request.is_navigation_request() and response.frame == page.main_frame:
                        hops.append(Hop(response.url, response.status, None))
                except Exception:
                    pass

            page.on("response", record_navigation)
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=int(timeout * 1000))
            except PlaywrightTimeoutError:
                # A slow page may still have navigated; inspect its current URL.
                pass
            page.wait_for_timeout(min(wait_ms, int(timeout * 1000)))
            final_url = page.url
            try:
                visible_text = page.locator("body").inner_text(timeout=1500).lower()
            except Exception:
                visible_text = ""
            context.close()
            browser.close()
    except Exception as exc:
        return None, hops, visible_text, f"Browser inspection failed: {exc}"

    if final_url and final_url.startswith(("http://", "https://")):
        try:
            validate_public_http_url(final_url)
        except ResolverError as exc:
            return None, hops, visible_text, str(exc)
        return final_url, hops, visible_text, None
    return None, hops, visible_text, "The browser did not finish on a public HTTP or HTTPS URL."
