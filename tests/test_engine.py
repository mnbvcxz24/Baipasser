import unittest
from types import SimpleNamespace

from resolver.engine import _looks_like_human_gate


def response(html: str):
    return SimpleNamespace(
        headers={"content-type": "text/html; charset=utf-8"},
        text=html,
    )


class HumanGateDetectionTests(unittest.TestCase):
    def test_ignores_captcha_word_inside_script(self):
        page = response(
            "<html><script>var libraryName = 'captcha-helper';</script>"
            "<body><p>Welcome! Your destination is ready.</p></body></html>"
        )
        self.assertFalse(_looks_like_human_gate(page))

    def test_ignores_unrelated_visible_captcha_mention(self):
        page = response(
            "<html><body><p>Our help center explains what a CAPTCHA is.</p>"
            "</body></html>"
        )
        self.assertFalse(_looks_like_human_gate(page))

    def test_detects_explicit_human_verification_message(self):
        page = response(
            "<html><body><h1>Please verify you are human</h1></body></html>"
        )
        self.assertTrue(_looks_like_human_gate(page))

    def test_detects_sign_in_gate(self):
        page = response(
            "<html><body><p>Sign in to continue to this page.</p></body></html>"
        )
        self.assertTrue(_looks_like_human_gate(page))

    def test_ignores_non_html_response(self):
        page = SimpleNamespace(
            headers={"content-type": "application/json"},
            text='{"message":"verify you are human"}',
        )
        self.assertFalse(_looks_like_human_gate(page))


if __name__ == "__main__":
    unittest.main()
