import unittest

from resolver.errors import InvalidURL, UnsafeDestination
from resolver.safety import validate_public_http_url


class URLSafetyTests(unittest.TestCase):
    def test_rejects_unsupported_scheme(self):
        with self.assertRaises(InvalidURL):
            validate_public_http_url("file:///etc/passwd")

    def test_rejects_localhost(self):
        with self.assertRaises(UnsafeDestination):
            validate_public_http_url("http://localhost:8000/")


if __name__ == "__main__":
    unittest.main()
