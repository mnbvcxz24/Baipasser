import unittest
from types import SimpleNamespace

from resolver.engine import (
    _extract_static_redirect,
    _looks_like_human_gate,
    _looks_like_fluxus_checkpoint,
)


def response(html: str):
    return SimpleNamespace(
        headers={"content-type": "text/html; charset=utf-8"},
        text=html,
    )


class DetectionTests(unittest.TestCase):
    def test_ignores_captcha_word_inside_script(self):
        page = response("<script>var x = 'captcha-helper';</script><p>Welcome!</p>")
        self.assertFalse(_looks_like_human_gate(page))

    def test_ignores_unrelated_visible_captcha_mention(self):
        page = response("<p>Our help center explains what a CAPTCHA is.</p>")
        self.assertFalse(_looks_like_human_gate(page))

    def test_detects_explicit_human_verification_message(self):
        page = response("<h1>Please verify you are human</h1>")
        self.assertTrue(_looks_like_human_gate(page))

    def test_detects_sign_in_gate(self):
        page = response("<p>Sign in to continue to this page.</p>")
        self.assertTrue(_looks_like_human_gate(page))

    def test_extracts_meta_refresh(self):
        page = response('<meta http-equiv="refresh" content="0; url=/destination">')
        self.assertEqual(_extract_static_redirect(page), "/destination")

    def test_extracts_literal_js_navigation_without_execution(self):
        page = response("<script>window.location.href = 'https://example.org/end';</script>")
        self.assertEqual(_extract_static_redirect(page), "https://example.org/end")

    def test_does_not_extract_dynamic_js_navigation(self):
        page = response("<script>window.location.href = buildUrl(token);</script>")
        self.assertIsNone(_extract_static_redirect(page))

    def test_detects_fluxus_checkpoint_copy(self):
        self.assertTrue(_looks_like_fluxus_checkpoint("fluxus", "complete the steps to get your key"))
        self.assertFalse(_looks_like_fluxus_checkpoint("fluxus", "welcome"))
        self.assertFalse(_looks_like_fluxus_checkpoint("other", "fluxus key system checkpoint"))

    def test_ignores_non_html_response(self):
        page = SimpleNamespace(headers={"content-type": "application/json"}, text="verify you are human")
        self.assertFalse(_looks_like_human_gate(page))


if __name__ == "__main__":
    unittest.main()
