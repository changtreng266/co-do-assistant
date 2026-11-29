import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from components import qr_helper


class QRHelperTests(unittest.TestCase):
    def test_build_checkin_url_normalizes_and_encodes_code(self):
        with patch.object(
            qr_helper,
            "get_app_base_url",
            return_value="https://example.test",
        ):
            url = qr_helper.build_checkin_url("  abc-123 /?  ")

        parsed_url = urlparse(url)
        self.assertEqual(parsed_url.scheme, "https")
        self.assertEqual(parsed_url.netloc, "example.test")
        self.assertEqual(parsed_url.path, "/")
        self.assertEqual(parse_qs(parsed_url.query), {"checkin": ["ABC-123 /?"]})


if __name__ == "__main__":
    unittest.main()
