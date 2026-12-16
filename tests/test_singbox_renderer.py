import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference" / "python"))

from gm_engine.singbox import ConversionError, normalize_legacy_identity, render_config, render_outbound


class SingBoxGoldenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.expected = json.loads((ROOT / "fixtures/singbox-outbounds-1.14.9.json").read_text())

    def setUp(self):
        self.descriptors = json.loads((ROOT / "fixtures/proxy-descriptors.json").read_text())

    def test_backend_parser_identities_normalize_to_canonical_descriptors(self):
        identities = json.loads((ROOT / "fixtures/legacy-parser-identities.json").read_text())
        self.assertEqual(len(identities), len(self.descriptors))
        for identity, expected in zip(identities, self.descriptors):
            with self.subTest(protocol=identity["protocol"]):
                self.assertEqual(normalize_legacy_identity(identity), expected)

    def test_unknown_legacy_parser_field_is_not_dropped(self):
        identity = json.loads((ROOT / "fixtures/legacy-parser-identities.json").read_text())[0]
        identity["future_option_from_parser"] = "value"
        with self.assertRaises(ConversionError) as raised:
            normalize_legacy_identity(identity)
        self.assertEqual(raised.exception.code, "UNSUPPORTED_FEATURE")

    def test_supported_protocols_match_golden_outbounds(self):
        supported = [d for d in self.descriptors if d["protocol"] != "shadowsocksr"]
        self.assertEqual(len(supported), len(self.expected))
        for descriptor, expected in zip(supported, self.expected):
            with self.subTest(protocol=descriptor["protocol"]):
                self.assertEqual(render_outbound(descriptor), expected)

    def test_ssr_is_explicitly_unsupported_not_silently_dropped(self):
        ssr = next(d for d in self.descriptors if d["protocol"] == "shadowsocksr")
        with self.assertRaises(ConversionError) as raised:
            render_outbound(ssr)
        self.assertEqual(raised.exception.code, "UNSUPPORTED_PROTOCOL")

    def test_hysteria2_always_renders_required_tls(self):
        hy2 = next(d for d in self.descriptors if d["protocol"] == "hysteria2")
        outbound = render_outbound(hy2)
        self.assertTrue(outbound["tls"]["enabled"])
        self.assertEqual(outbound["tls"]["alpn"], ["h3"])

    def test_alpn_preference_order_is_preserved(self):
        vless = next(d for d in self.descriptors if d["protocol"] == "vless")
        vless["alpn"] = ["h2", "http/1.1"]
        self.assertEqual(render_outbound(vless)["tls"]["alpn"], ["h2", "http/1.1"])

    def test_unsupported_vless_flow_is_rejected(self):
        vless = next(d for d in self.descriptors if d["protocol"] == "vless")
        vless["flow"] = "unknown-flow"
        with self.assertRaises(ConversionError) as raised:
            render_outbound(vless)
        self.assertEqual(raised.exception.code, "UNSUPPORTED_FEATURE")
        self.assertEqual(raised.exception.field, "flow")

    def test_unknown_or_unmapped_descriptor_field_is_rejected(self):
        trojan = next(d for d in self.descriptors if d["protocol"] == "trojan")
        trojan["authority"] = "not-safely-mapped"
        with self.assertRaises(ConversionError) as raised:
            render_outbound(trojan)
        self.assertEqual(raised.exception.code, "UNSUPPORTED_FEATURE")

    def test_reality_spider_x_is_rejected_until_supported(self):
        vless = next(d for d in self.descriptors if d["protocol"] == "vless")
        vless["spiderX"] = "/"
        with self.assertRaises(ConversionError) as raised:
            render_outbound(vless)
        self.assertEqual(raised.exception.code, "UNSUPPORTED_FEATURE")

    def test_unmapped_hysteria_congestion_is_rejected(self):
        hy2 = next(d for d in self.descriptors if d["protocol"] == "hysteria2")
        hy2["congestion"] = "bbr"
        with self.assertRaises(ConversionError) as raised:
            render_outbound(hy2)
        self.assertEqual(raised.exception.code, "UNSUPPORTED_FEATURE")

    def test_invalid_port_is_rejected(self):
        trojan = next(d for d in self.descriptors if d["protocol"] == "trojan")
        trojan["port"] = 70000
        with self.assertRaises(ConversionError) as raised:
            render_outbound(trojan)
        self.assertEqual(raised.exception.code, "INVALID_CONFIG")

    def test_full_config_has_proxy_final_route_and_no_credential_logging(self):
        vless = next(d for d in self.descriptors if d["protocol"] == "vless")
        config = render_config(vless)
        self.assertEqual(config["route"]["final"], "proxy")
        self.assertEqual(config["inbounds"][0]["listen"], "127.0.0.1")
        self.assertEqual(config["outbounds"][0]["uuid"], vless["uuid"])
        self.assertTrue(config["log"]["disabled"])


if __name__ == "__main__":
    unittest.main()
