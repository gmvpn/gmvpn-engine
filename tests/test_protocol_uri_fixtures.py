import json
import unittest
from pathlib import Path


class SharedProtocolUriFixtureTests(unittest.TestCase):
    def test_fixture_contract_is_complete_and_unique(self):
        path = Path(__file__).parents[1] / "fixtures" / "protocol-uris.json"
        fixtures = json.loads(path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(fixtures), 8)
        ids = [item["id"] for item in fixtures]
        self.assertEqual(len(ids), len(set(ids)))
        for item in fixtures:
            with self.subTest(fixture=item.get("id")):
                self.assertTrue(item["uri"].startswith(("tuic://", "anytls://", "hysteria://",
                                                        "hysteria2://", "shadowtls://", "socks5://",
                                                        "http://", "ssh://", "naive://")))
                self.assertEqual(item["engine"], "sing-box")
                self.assertTrue(item["type"])


if __name__ == "__main__":
    unittest.main()
