import unittest

from resolver.providers import detect_provider


class ProviderDetectionTests(unittest.TestCase):
    def test_detects_lootlabs_domain(self):
        self.assertEqual(detect_provider("https://loot-links.com/s/abc"), "lootlabs")

    def test_detects_subdomain(self):
        self.assertEqual(detect_provider("https://go.linkvertise.com/a"), "linkvertise")

    def test_unknown_provider(self):
        self.assertIsNone(detect_provider("https://example.org/"))


if __name__ == "__main__":
    unittest.main()
