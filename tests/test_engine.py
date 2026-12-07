import base64
import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from resolver.providers import detect_provider
from resolver.lootlabs import extract_lootlabs_destination, extract_directory_files
from resolver.models import Hop
from resolver.engine import (
    _extract_static_redirect,
    _looks_like_human_gate,
    _looks_like_fluxus_checkpoint,
    resolve_url,
)


def response(html: str):
    return SimpleNamespace(headers={"content-type": "text/html; charset=utf-8"}, text=html)


def http_response(url: str, *, status: int = 200, headers=None, html: str = ""):
    return SimpleNamespace(
        url=url, status_code=status, ok=200 <= status < 400,
        headers={"content-type": "text/html; charset=utf-8", **(headers or {})},
        text=html, close=Mock(),
    )


class LootLabsDecodeTests(unittest.TestCase):
    def make_link(self, data):
        raw = json.dumps(data).encode()
        cc = base64.urlsafe_b64encode(raw).decode().rstrip("=")
        return "https://loot-reward.com/t?cc=" + cc

    def test_decodes_urlsafe_base64_json_destination(self):
        destination = "https://downloads.example.org/files/archive.zip"
        self.assertEqual(extract_lootlabs_destination(self.make_link({"link": destination})), destination)

    def test_decodes_double_base64_json_destination(self):
        destination = "https://downloads.example.org/files/archive.zip"
        inner = base64.b64encode(json.dumps({"link": destination}).encode()).decode()
        outer = base64.urlsafe_b64encode(inner.encode()).decode().rstrip("=")
        self.assertEqual(
            extract_lootlabs_destination("https://loot-reward.com/t?cc=" + outer), destination
        )

    def test_ignores_other_hosts(self):
        self.assertIsNone(extract_lootlabs_destination("https://lootlabs.gg/s/abc"))

    def test_extracts_file_candidates_from_directory_page(self):
        html = '<a href="game.zip">game</a><a href="../">parent</a><a href="index.html">index</a>'
        items = extract_directory_files(html, "https://downloads.example.org/games/")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["url"], "https://downloads.example.org/games/game.zip")


class DetectionTests(unittest.TestCase):
    def test_ignores_captcha_word_inside_script(self):
        self.assertFalse(_looks_like_human_gate(response("<script>var x='captcha-helper';</script><p>Welcome!</p>")))

    def test_ignores_unrelated_visible_captcha_mention(self):
        self.assertFalse(_looks_like_human_gate(response("<p>Our help center explains what a CAPTCHA is.</p>")))

    def test_detects_explicit_human_verification_message(self):
        self.assertTrue(_looks_like_human_gate(response("<h1>Please verify you are human</h1>")))

    def test_detects_sign_in_gate(self):
        self.assertTrue(_looks_like_human_gate(response("<p>Sign in to continue to this page.</p>")))

    def test_extracts_meta_refresh(self):
        self.assertEqual(_extract_static_redirect(response('<meta http-equiv="refresh" content="0; url=/destination">')), "/destination")

    def test_extracts_literal_js_navigation_without_execution(self):
        self.assertEqual(_extract_static_redirect(response("<script>window.location.href = 'https://example.org/end';</script>")), "https://example.org/end")

    def test_does_not_extract_dynamic_js_navigation(self):
        self.assertIsNone(_extract_static_redirect(response("<script>window.location.href = buildUrl(token);</script>")))

    def test_detects_fluxus_checkpoint_copy(self):
        self.assertTrue(_looks_like_fluxus_checkpoint("fluxus", "complete the steps to get your key"))
        self.assertFalse(_looks_like_fluxus_checkpoint("fluxus", "welcome"))
        self.assertFalse(_looks_like_fluxus_checkpoint("other", "fluxus key system checkpoint"))

    def test_ignores_non_html_response(self):
        page = SimpleNamespace(headers={"content-type": "application/json"}, text="verify you are human")
        self.assertFalse(_looks_like_human_gate(page))


class ProviderDomainTests(unittest.TestCase):
    def test_reference_domains_are_recognized(self):
        cases = {
            "https://loot-reward.com/t?cc=eyJ0ZXN0IjoxfQ": "lootlabs",
            "https://linkvertise.com/123": "linkvertise",
            "https://work.ink/123": "work.ink",
            "https://lootlabs.gg/123": "lootlabs",
            "https://lockr.so/123": "lockr",
            "https://rekonise.com/123": "rekonise",
            "https://boost.ink/123": "boost.ink",
            "https://sub2unlock.com/123": "sub2unlock",
        }
        for url, expected in cases.items():
            with self.subTest(url=url):
                self.assertEqual(detect_provider(url), expected)

    def test_provider_domains_match_subdomains_but_not_lookalikes(self):
        self.assertEqual(detect_provider("https://links.lockr.so/a"), "lockr")
        self.assertIsNone(detect_provider("https://notlockr.so/a"))
        self.assertIsNone(detect_provider("https://lockr.so.example.org/a"))
        self.assertIsNone(detect_provider("https://loot-reward.com.example.org/t?cc=x"))


class ResolveFlowTests(unittest.TestCase):
    def run_with_responses(self, start_url, responses):
        session = Mock()
        session.headers = {}
        session.get.side_effect = responses
        with patch("resolver.engine.validate_public_http_url", side_effect=lambda value: value), \
             patch("resolver.lootlabs.validate_public_http_url", side_effect=lambda value: value), \
             patch("resolver.engine.requests.Session", return_value=session):
            return resolve_url(start_url)

    def make_lootlabs_link(self, target):
        raw = json.dumps({"link": target}).encode()
        cc = base64.urlsafe_b64encode(raw).decode().rstrip("=")
        return "https://loot-reward.com/t?cc=" + cc

    def test_lootlabs_cc_decodes_then_checks_destination(self):
        target = "https://downloads.example.org/archive.zip"
        start = self.make_lootlabs_link(target)
        result = self.run_with_responses(start, [
            http_response("https://loot-reward.com/"),
            http_response(target, headers={"content-type": "application/zip"})
        ])
        self.assertEqual(result.status, "resolved")
        self.assertEqual(result.final_url, target)
        self.assertEqual(result.provider, "lootlabs")
        self.assertEqual(result.hops[0].location, target)

    def test_lootlabs_directory_returns_candidate_files(self):
        target = "https://downloads.example.org/games/"
        start = self.make_lootlabs_link(target)
        result = self.run_with_responses(start, [
            http_response("https://loot-reward.com/"),
            http_response(target, html='<html><a href="setup.zip">setup</a></html>')
        ])
        self.assertEqual(result.status, "directory_listing")
        self.assertEqual(result.candidates[0]["url"], target + "setup.zip")

    def test_lockr_http_200_landing_page_is_not_resolved(self):
        url = "https://lockr.so/some-link"
        result = self.run_with_responses(url, [http_response(url, html="<html><body>Continue</body></html>")])
        self.assertEqual(result.status, "provider_checkpoint_required")
        self.assertEqual(result.provider, "lockr")

    def test_lootlabs_http_200_landing_page_is_not_resolved(self):
        url = "https://lootlabs.gg/some-link"
        result = self.run_with_responses(url, [http_response(url, html="<html><body>Continue</body></html>")])
        self.assertEqual(result.status, "provider_checkpoint_required")
        self.assertEqual(result.provider, "lootlabs")

    def test_fluxus_checkpoint_without_visible_copy_is_not_resolved(self):
        url = "https://flux.li/some-link"
        result = self.run_with_responses(url, [http_response(url, html="<html><body><div id='app'></div></body></html>")])
        self.assertEqual(result.status, "provider_checkpoint_required")
        self.assertEqual(result.provider, "fluxus")

    def test_redirect_from_provider_to_destination_is_resolved(self):
        start, destination = "https://lootlabs.gg/some-link", "https://example.org/final"
        result = self.run_with_responses(start, [
            http_response(start, status=302, headers={"Location": destination}),
            http_response(destination, html="<html><body>Destination</body></html>"),
        ])
        self.assertEqual(result.status, "resolved")
        self.assertEqual(result.final_url, destination)
        self.assertEqual(result.provider, "lootlabs")

    def test_static_redirect_from_provider_is_followed(self):
        start, destination = "https://lootlabs.gg/some-link", "https://example.org/final"
        result = self.run_with_responses(start, [
            http_response(start, html='<meta http-equiv="refresh" content="0; url=https://example.org/final">'),
            http_response(destination, html="<html><body>Destination</body></html>"),
        ])
        self.assertEqual(result.status, "resolved")
        self.assertEqual(result.final_url, destination)

    def test_generic_human_gate_is_not_resolved(self):
        url = "https://example.org/check"
        result = self.run_with_responses(url, [http_response(url, html="<h1>Please verify you are human</h1>")])
        self.assertEqual(result.status, "human_action_required")

    @patch("resolver.engine.inspect_browser_navigation")
    def test_same_page_without_navigation_is_not_reported_as_resolved(self, browser):
        url = "https://example.org/page"
        browser.return_value = (url, [], "normal page", None)
        result = self.run_with_responses(url, [http_response(url, html="<html><body>Normal page</body></html>")])
        self.assertEqual(result.status, "no_redirect_found")

    @patch("resolver.engine.inspect_browser_navigation")
    def test_browser_rendered_javascript_navigation_resolves_destination(self, browser):
        url, destination = "https://short.example.org/abc", "https://destination.example.net/page"
        browser.return_value = (destination, [Hop(url, 200, None), Hop(destination, 200, None)], "destination page", None)
        result = self.run_with_responses(url, [http_response(url, html="<html><body><div id='app'></div></body></html>")])
        self.assertEqual(result.status, "resolved")
        self.assertEqual(result.final_url, destination)


if __name__ == "__main__":
    unittest.main()
