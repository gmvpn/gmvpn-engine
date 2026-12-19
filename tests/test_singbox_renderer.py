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

    def test_vmess_string_zero_alter_id_is_normalized_to_integer(self):
        identity = {
            "protocol": "vmess", "server": "vmess.example.invalid", "port": 443,
            "uuid": "00000000-0000-0000-0000-000000000002", "aid": "0",
            "cipher": "auto", "network": "tcp", "tls": "none",
            "sni": "ignored.example.invalid", "fp": "", "alpn": [],
            "host": "", "path": "", "headerType": "", "serviceName": "",
            "seed": "", "mode": "", "authority": "",
        }
        descriptor = normalize_legacy_identity(identity)
        self.assertEqual(descriptor["alterId"], 0)
        self.assertEqual(descriptor["security"], "none")
        self.assertNotIn("sni", descriptor)

    def test_vmess_invalid_alter_id_is_invalid_config(self):
        identity = {
            "protocol": "vmess", "server": "vmess.example.invalid", "port": 443,
            "uuid": "00000000-0000-0000-0000-000000000002", "aid": "not-a-number",
        }
        with self.assertRaises(ConversionError) as raised:
            normalize_legacy_identity(identity)
        self.assertEqual(raised.exception.code, "INVALID_CONFIG")
        self.assertEqual(raised.exception.field, "alterId")

    def test_vless_raw_transport_is_normalized_to_tcp(self):
        identity = {
            "protocol": "vless", "uuid": "00000000-0000-0000-0000-000000000001",
            "server": "vless.example.invalid", "port": 443, "security": "none",
            "type": "raw", "host": "stale.example.invalid", "path": "/unused",
        }
        descriptor = normalize_legacy_identity(identity)
        self.assertEqual(descriptor["transport"], "tcp")
        outbound = render_outbound(descriptor)
        self.assertNotIn("transport", outbound)

    def test_reality_without_fingerprint_uses_xray_compatible_chrome_utls(self):
        vless = next(d for d in self.descriptors if d["protocol"] == "vless")
        vless.pop("fingerprint", None)
        tls = render_outbound(vless)["tls"]
        self.assertEqual(tls["utls"], {"enabled": True, "fingerprint": "chrome"})

    def test_unsafe_fingerprint_is_explicitly_unsupported(self):
        vless = next(d for d in self.descriptors if d["protocol"] == "vless")
        vless["fingerprint"] = "unsafe"
        with self.assertRaises(ConversionError) as raised:
            render_outbound(vless)
        self.assertEqual(raised.exception.code, "UNSUPPORTED_FEATURE")
        self.assertEqual(raised.exception.field, "fingerprint_unsafe")

    def test_xhttp_transport_is_explicitly_unsupported(self):
        vless = next(d for d in self.descriptors if d["protocol"] == "vless")
        vless["transport"] = "xhttp"
        with self.assertRaises(ConversionError) as raised:
            render_outbound(vless)
        self.assertEqual(raised.exception.code, "UNSUPPORTED_FEATURE")
        self.assertEqual(raised.exception.field, "transport")

    def test_unauthenticated_hysteria2_is_rendered_without_password(self):
        descriptor = {
            "schemaVersion": 1,
            "protocol": "hysteria2",
            "server": "hy2.example.invalid",
            "port": 443,
            "security": "tls",
        }
        outbound = render_outbound(descriptor)
        self.assertEqual(outbound["type"], "hysteria2")
        self.assertNotIn("password", outbound)
        self.assertTrue(outbound["tls"]["enabled"])

    def test_tcp_transport_ignores_stale_host_and_path_fields(self):
        descriptor = {
            "schemaVersion": 1,
            "protocol": "vless",
            "server": "vless.example.invalid",
            "port": 443,
            "uuid": "00000000-0000-0000-0000-000000000001",
            "security": "none",
            "transport": "tcp",
            "host": "stale.example.invalid",
            "path": "/unused",
            "headerType": "none",
        }
        outbound = render_outbound(descriptor)
        self.assertNotIn("transport", outbound)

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
        self.assertEqual(
            config["route"]["default_domain_resolver"],
            {"server": "gm-local-dns", "strategy": "prefer_ipv4"},
        )
        self.assertEqual(
            config["dns"],
            {
                "servers": [{"type": "local", "tag": "gm-local-dns"}],
                "final": "gm-local-dns",
            },
        )
        self.assertEqual(config["inbounds"][0]["listen"], "127.0.0.1")
        self.assertEqual(config["outbounds"][0]["uuid"], vless["uuid"])
        self.assertTrue(config["log"]["disabled"])


if __name__ == "__main__":
    unittest.main()
