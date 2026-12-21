import json
from pathlib import Path
import unittest


class ExtendedProtocolMatrixContractTests(unittest.TestCase):
    def test_canonical_matrix_has_unique_ids_and_explicit_engine_targets(self):
        path = Path(__file__).parents[1] / "fixtures" / "extended-protocol-matrix.json"
        fixtures = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(22, len(fixtures))
        ids = [item["id"] for item in fixtures]
        self.assertEqual(len(ids), len(set(ids)))
        for item in fixtures:
            with self.subTest(fixture=item.get("id")):
                self.assertTrue(item["input"].strip())
                self.assertIn(item["engine"], {"sing-box", "xray"})
                self.assertIn(item["kind"], {"outbound", "endpoint"})
                self.assertTrue(item["type"].strip())
                if item["kind"] == "endpoint":
                    self.assertEqual("sing-box", item["engine"])


if __name__ == "__main__":
    unittest.main()
