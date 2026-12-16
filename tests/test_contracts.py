import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


class ContractSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proxy_schema = load_json(ROOT / "contracts/proxy-config.schema.json")
        cls.result_schema = load_json(ROOT / "contracts/test-result.schema.json")
        cls.proxy_validator = Draft202012Validator(
            cls.proxy_schema, format_checker=FormatChecker()
        )
        cls.result_validator = Draft202012Validator(
            cls.result_schema, format_checker=FormatChecker()
        )

    def test_sanitized_protocol_descriptors_validate(self):
        descriptors = load_json(ROOT / "fixtures/proxy-descriptors.json")
        self.assertEqual(
            {item["protocol"] for item in descriptors},
            {"vless", "vmess", "trojan", "shadowsocks", "shadowsocksr", "hysteria2"},
        )
        for descriptor in descriptors:
            with self.subTest(protocol=descriptor["protocol"]):
                self.proxy_validator.validate(descriptor)

    def test_protocol_credentials_are_required(self):
        invalid = {
            "schemaVersion": 1,
            "protocol": "vless",
            "server": "missing-uuid.example.invalid",
            "port": 443,
        }
        self.assertTrue(list(self.proxy_validator.iter_errors(invalid)))

    def test_invalid_port_is_rejected(self):
        invalid = {
            "schemaVersion": 1,
            "protocol": "trojan",
            "server": "bad-port.example.invalid",
            "port": 70000,
            "password": "fixture-only",
        }
        self.assertTrue(list(self.proxy_validator.iter_errors(invalid)))

    def test_synthetic_probe_result_validates(self):
        result = load_json(ROOT / "fixtures/test-result-probe.json")
        self.result_validator.validate(result)

    def test_unknown_status_is_rejected(self):
        result = load_json(ROOT / "fixtures/test-result-probe.json")
        result["overallStatus"] = "ERROR"
        self.assertTrue(list(self.result_validator.iter_errors(result)))


if __name__ == "__main__":
    unittest.main()
