import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference" / "python"))

from gm_engine.xray import XrayConversionError, render_config, render_outbound


class XrayRendererTests(unittest.TestCase):
    def test_vless_reality_xhttp_preserves_options(self):
        identity = {
            "protocol": "vless", "server": "example.com", "port": 443,
            "uuid": "00000000-0000-0000-0000-000000000001",
            "security": "reality", "pbk": "public-key", "sid": "abcd",
            "spx": "/", "sni": "cdn.example.com", "fp": "chrome",
            "type": "xhttp", "host": "cdn.example.com", "path": "/edge",
            "mode": "packet-up",
        }
        outbound = render_outbound(identity)
        self.assertEqual(outbound["protocol"], "vless")
        self.assertEqual(outbound["streamSettings"]["network"], "xhttp")
        self.assertEqual(outbound["streamSettings"]["xhttpSettings"]["path"], "/edge")
        self.assertEqual(outbound["streamSettings"]["security"], "reality")
        self.assertEqual(outbound["streamSettings"]["realitySettings"]["shortId"], "abcd")

    def test_vmess_legacy_ws_tls(self):
        outbound = render_outbound({
            "protocol": "vmess", "server": "example.com", "port": 443,
            "uuid": "00000000-0000-0000-0000-000000000001", "aid": 0,
            "cipher": "auto", "network": "ws", "tls": "tls",
            "sni": "example.com", "host": "cdn.example.com", "path": "/ws",
        })
        self.assertEqual(outbound["streamSettings"]["network"], "ws")
        self.assertEqual(outbound["streamSettings"]["wsSettings"]["headers"]["Host"], "cdn.example.com")
        self.assertEqual(outbound["streamSettings"]["security"], "tls")

    def test_trojan_grpc(self):
        outbound = render_outbound({
            "protocol": "trojan", "server": "example.com", "port": 443,
            "password": "secret", "security": "tls", "type": "grpc",
            "serviceName": "tunnel",
        })
        self.assertEqual(outbound["streamSettings"]["grpcSettings"]["serviceName"], "tunnel")

    def test_shadowsocks(self):
        outbound = render_outbound({
            "protocol": "ss", "server": "example.com", "port": 8388,
            "method": "chacha20-ietf-poly1305", "password": "secret",
        })
        self.assertEqual(outbound["settings"]["servers"][0]["method"], "chacha20-ietf-poly1305")

    def test_unknown_fields_fail_closed(self):
        with self.assertRaises(XrayConversionError) as error:
            render_outbound({
                "protocol": "vless", "server": "example.com", "port": 443,
                "uuid": "00000000-0000-0000-0000-000000000001",
                "mystery_option": "must-not-be-dropped",
            })
        self.assertEqual(error.exception.code, "UNSUPPORTED_FEATURE")

    def test_ssr_is_not_misrouted_to_xray(self):
        with self.assertRaises(XrayConversionError) as error:
            render_outbound({"protocol": "ssr", "server": "example.com", "port": 443})
        self.assertEqual(error.exception.code, "UNSUPPORTED_PROTOCOL")

    def test_full_config_contains_local_socks(self):
        config = render_config({
            "protocol": "vless", "server": "example.com", "port": 443,
            "uuid": "00000000-0000-0000-0000-000000000001",
        }, 10808)
        self.assertEqual(config["inbounds"][0]["port"], 10808)
        self.assertEqual(config["inbounds"][0]["protocol"], "socks")


if __name__ == "__main__":
    unittest.main()
