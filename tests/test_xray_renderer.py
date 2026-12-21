import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference" / "python"))

from gm_engine.xray import XrayConversionError, render_config, render_outbound


class XrayRendererTests(unittest.TestCase):
    def setUp(self):
        self.vless = {
            "schemaVersion": 1, "protocol": "vless", "server": "example.com",
            "port": 443, "uuid": "00000000-0000-0000-0000-000000000001",
            "security": "reality", "sni": "cdn.example.com",
            "fingerprint": "chrome", "publicKey": "public-key", "shortId": "abcd",
            "transport": "xhttp", "host": "cdn.example.com", "path": "/edge",
            "mode": "packet-up", "flow": "xtls-rprx-vision",
        }

    def test_vless_reality_xhttp_preserves_canonical_options(self):
        outbound = render_outbound(self.vless)
        stream = outbound["streamSettings"]
        self.assertEqual(stream["network"], "xhttp")
        self.assertEqual(stream["xhttpSettings"]["path"], "/edge")
        self.assertEqual(stream["xhttpSettings"]["mode"], "packet-up")
        self.assertEqual(stream["security"], "reality")
        self.assertEqual(stream["realitySettings"]["shortId"], "abcd")
        self.assertEqual(outbound["settings"]["vnext"][0]["users"][0]["flow"], "xtls-rprx-vision")

    def test_vless_reality_spider_x_is_preserved_for_xray_fallback(self):
        descriptor = dict(self.vless, spiderX="/edge-path")
        outbound = render_outbound(descriptor)
        self.assertEqual(outbound["streamSettings"]["realitySettings"]["spiderX"], "/edge-path")

    def test_vmess_ws_tls_canonical_descriptor(self):
        outbound = render_outbound({
            "schemaVersion": 1, "protocol": "vmess", "server": "example.com",
            "port": 443, "uuid": "00000000-0000-0000-0000-000000000002",
            "alterId": 0, "cipher": "auto", "security": "tls",
            "sni": "example.com", "transport": "ws",
            "host": "cdn.example.com", "path": "/ws",
        })
        stream = outbound["streamSettings"]
        self.assertEqual(stream["network"], "ws")
        self.assertEqual(stream["wsSettings"]["headers"]["Host"], "cdn.example.com")
        self.assertEqual(stream["security"], "tls")

    def test_vless_kcp_header_and_seed_are_preserved(self):
        outbound = render_outbound({
            "schemaVersion": 1, "protocol": "vless", "server": "example.com",
            "port": 443, "uuid": "00000000-0000-0000-0000-000000000003",
            "security": "none", "transport": "kcp",
            "headerType": "wechat-video", "seed": "fixture-seed",
        })
        stream = outbound["streamSettings"]
        self.assertEqual(stream["network"], "kcp")
        self.assertEqual(stream["kcpSettings"]["header"]["type"], "wechat-video")
        self.assertEqual(stream["kcpSettings"]["seed"], "fixture-seed")

    def test_trojan_grpc(self):
        outbound = render_outbound({
            "schemaVersion": 1, "protocol": "trojan", "server": "example.com",
            "port": 443, "password": "secret", "security": "tls",
            "transport": "grpc", "serviceName": "tunnel", "authority": "grpc.example", "mode": "multi",
        })
        grpc = outbound["streamSettings"]["grpcSettings"]
        self.assertEqual(grpc["serviceName"], "tunnel")
        self.assertEqual(grpc["authority"], "grpc.example")
        self.assertTrue(grpc["multiMode"])

    def test_shadowsocks(self):
        outbound = render_outbound({
            "schemaVersion": 1, "protocol": "shadowsocks", "server": "example.com",
            "port": 8388, "method": "chacha20-ietf-poly1305", "password": "secret",
        })
        self.assertEqual(outbound["protocol"], "shadowsocks")
        self.assertEqual(outbound["settings"]["servers"][0]["method"], "chacha20-ietf-poly1305")

    def test_ss_plugin_is_not_silently_discarded(self):
        descriptor = {
            "schemaVersion": 1, "protocol": "shadowsocks", "server": "example.com",
            "port": 8388, "method": "aes-256-gcm", "password": "secret",
            "plugin": "v2ray-plugin", "pluginOptions": "mode=websocket",
        }
        with self.assertRaises(XrayConversionError) as error:
            render_outbound(descriptor)
        self.assertEqual(error.exception.code, "UNSUPPORTED_FEATURE")

    def test_unknown_fields_fail_closed(self):
        descriptor = dict(self.vless, mystery_option="must-not-be-dropped")
        with self.assertRaises(XrayConversionError) as error:
            render_outbound(descriptor)
        self.assertEqual(error.exception.code, "UNSUPPORTED_FEATURE")

    def test_reality_only_fields_are_rejected_without_reality_security(self):
        descriptor = dict(self.vless, security="tls", spiderX="/should-not-be-dropped")
        with self.assertRaises(XrayConversionError) as error:
            render_outbound(descriptor)
        self.assertEqual(error.exception.code, "UNSUPPORTED_FEATURE")
        self.assertEqual(error.exception.field, "reality_fields_without_reality")

    def test_singbox_only_protocols_are_not_misrouted_to_xray(self):
        for protocol in ("hysteria2", "shadowsocksr", "tuic"):
            with self.subTest(protocol=protocol):
                with self.assertRaises(XrayConversionError) as error:
                    render_outbound({"schemaVersion": 1, "protocol": protocol})
                self.assertEqual(error.exception.code, "UNSUPPORTED_PROTOCOL")

    def test_transport_specific_fields_are_not_ignored(self):
        descriptor = dict(self.vless, transport="tcp", mode="packet-up")
        with self.assertRaises(XrayConversionError) as error:
            render_outbound(descriptor)
        self.assertEqual(error.exception.code, "UNSUPPORTED_FEATURE")

    def test_invalid_port_is_rejected(self):
        descriptor = dict(self.vless, port=70000)
        with self.assertRaises(XrayConversionError) as error:
            render_outbound(descriptor)
        self.assertEqual(error.exception.code, "INVALID_CONFIG")

    def test_full_config_contains_local_socks(self):
        config = render_config(self.vless, 10808)
        self.assertEqual(config["inbounds"][0]["port"], 10808)
        self.assertEqual(config["inbounds"][0]["protocol"], "socks")
        self.assertEqual(config["outbounds"][0]["protocol"], "vless")


if __name__ == "__main__":
    unittest.main()
