"""Reference sing-box 1.14.9 outbound renderer for GM canonical descriptors.

This module is deliberately strict: it rejects fields that cannot be represented
without loss. It never logs or embeds credentials in error messages.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any


ENGINE_VERSION = "1.14.9"
SUPPORTED_PROTOCOLS = {"vless", "vmess", "trojan", "shadowsocks", "hysteria2"}
SUPPORTED_TRANSPORTS = {"tcp", "ws", "grpc", "http", "httpupgrade"}


class ConversionError(ValueError):
    def __init__(self, code: str, field: str | None = None):
        self.code = code
        self.field = field
        super().__init__(f"{code}" + (f": {field}" if field else ""))


def _required(d: dict[str, Any], key: str) -> Any:
    value = d.get(key)
    if value is None or value == "":
        raise ConversionError("INVALID_CONFIG", key)
    return value


def _present(d: dict[str, Any], key: str) -> bool:
    return d.get(key) is not None and d.get(key) != ""


def _reject(d: dict[str, Any], keys: tuple[str, ...]) -> None:
    for key in keys:
        if _present(d, key):
            raise ConversionError("UNSUPPORTED_FEATURE", key)


def _tls(d: dict[str, Any], *, reality_allowed: bool = True) -> dict[str, Any] | None:
    security = (d.get("security") or "").lower()
    tls_value = d.get("tls")
    if tls_value not in (None, "", True, False):
        raise ConversionError("UNSUPPORTED_FEATURE", "tls")
    enabled = security in {"tls", "reality"} or tls_value is True
    if not enabled:
        if security not in {"", "none", "auto"}:
            raise ConversionError("UNSUPPORTED_FEATURE", "security")
        _reject(d, ("sni", "fingerprint", "alpn", "publicKey", "shortId",
                    "insecure", "pinnedPeerCertificateSha256", "verifyPeerCertificateByName",
                    "pinSHA256", "ech", "seed", "spiderX"))
        return None

    result: dict[str, Any] = {"enabled": True}
    if _present(d, "sni"):
        result["server_name"] = d["sni"]
    if d.get("insecure") is True:
        result["insecure"] = True
    if _present(d, "alpn"):
        if not isinstance(d["alpn"], list) or not all(isinstance(x, str) for x in d["alpn"]):
            raise ConversionError("INVALID_CONFIG", "alpn")
        result["alpn"] = list(d["alpn"])  # preserve preference order
    if _present(d, "fingerprint"):
        fingerprint = str(d["fingerprint"]).strip().lower()
        if fingerprint == "unsafe":
            raise ConversionError("UNSUPPORTED_FEATURE", "fingerprint_unsafe")
        supported_fingerprints = {
            "chrome", "firefox", "edge", "safari", "360", "qq",
            "ios", "android", "random", "randomized",
        }
        if fingerprint not in supported_fingerprints:
            raise ConversionError("UNSUPPORTED_FEATURE", "fingerprint")
        result["utls"] = {"enabled": True, "fingerprint": fingerprint}
    elif security == "reality":
        # Xray's Reality client defaults to Chrome uTLS when fp is omitted.
        # sing-box requires an explicit uTLS client for Reality.
        result["utls"] = {"enabled": True, "fingerprint": "chrome"}
    if security == "reality":
        if not reality_allowed:
            raise ConversionError("UNSUPPORTED_FEATURE", "reality")
        reality = {"enabled": True,
                   "public_key": _required(d, "publicKey"),
                   "short_id": d.get("shortId") or ""}
        result["reality"] = reality
    elif _present(d, "publicKey") or _present(d, "shortId") or _present(d, "spiderX"):
        raise ConversionError("UNSUPPORTED_FEATURE", "reality_fields_without_reality")
    _reject(d, ("pinnedPeerCertificateSha256", "verifyPeerCertificateByName",
                "pinSHA256", "ech", "seed", "spiderX"))
    return result


def _transport(d: dict[str, Any]) -> dict[str, Any] | None:
    kind = (d.get("transport") or "tcp").lower()
    if kind == "tcp":
        header_type = str(d.get("headerType") or "").strip().lower()
        if header_type not in {"", "none"}:
            raise ConversionError("UNSUPPORTED_FEATURE", "tcp_header")
        # Xray share links often carry stale host/path values even when the
        # selected network is raw TCP. Those values do not participate in the
        # TCP transport and are intentionally not copied into sing-box.
        _reject(d, ("serviceName", "authority", "mode"))
        return None
    if kind not in SUPPORTED_TRANSPORTS:
        raise ConversionError("UNSUPPORTED_FEATURE", "transport")
    result: dict[str, Any] = {"type": kind}
    if kind == "ws":
        if _present(d, "path"):
            result["path"] = d["path"]
        if _present(d, "host"):
            result["headers"] = {"Host": d["host"]}
        _reject(d, ("serviceName", "headerType", "authority", "mode"))
    elif kind == "grpc":
        if _present(d, "serviceName"):
            result["service_name"] = d["serviceName"]
        _reject(d, ("host", "path", "headerType", "authority", "mode"))
    elif kind == "http":
        if _present(d, "path"):
            result["path"] = d["path"]
        if _present(d, "host"):
            result["host"] = [d["host"]]
        _reject(d, ("serviceName", "headerType", "authority", "mode"))
    elif kind == "httpupgrade":
        if _present(d, "path"):
            result["path"] = d["path"]
        if _present(d, "host"):
            result["host"] = d["host"]
        _reject(d, ("serviceName", "headerType", "authority", "mode"))
    return result



LEGACY_FIELD_MAP = {
    "vless": {
        "uuid": "uuid", "security": "security", "pbk": "publicKey",
        "sid": "shortId", "spx": "spiderX", "sni": "sni", "flow": "flow",
        "type": "transport", "host": "host", "path": "path",
        "serviceName": "serviceName", "alpn": "alpn", "fp": "fingerprint",
        "headerType": "headerType", "seed": "seed",
    },
    "vmess": {
        "uuid": "uuid", "aid": "alterId", "cipher": "cipher",
        "network": "transport", "tls": "security", "sni": "sni",
        "fp": "fingerprint", "alpn": "alpn", "host": "host",
        "path": "path", "headerType": "headerType",
        "serviceName": "serviceName", "seed": "seed",
        "mode": "mode", "authority": "authority",
    },
    "trojan": {
        "password": "password", "security": "security", "sni": "sni",
        "fp": "fingerprint", "alpn": "alpn", "type": "transport",
        "host": "host", "path": "path", "serviceName": "serviceName",
        "mode": "mode", "authority": "authority", "flow": "flow",
    },
    "ss": {
        "method": "method", "password": "password", "plugin": "plugin",
        "plugin_opts": "pluginOptions",
    },
    "ssr": {
        "method": "method", "password": "password",
        "protocol_param_type": "ssrProtocol",
        "protocol_param": "ssrProtocolParam",
        "obfs": "obfs", "obfs_param": "obfsParam",
    },
    "hysteria2": {
        "auth": "auth", "sni": "sni", "alpn": "alpn",
        "fp": "fingerprint", "pcs": "pinnedPeerCertificateSha256",
        "vcn": "verifyPeerCertificateByName", "insecure": "insecure",
        "pinSHA256": "pinSHA256", "ech": "ech", "obfs": "obfs",
        "obfs-password": "obfsPassword", "congestion": "congestion",
        "up": "up", "down": "down",
    },
}


def normalize_legacy_identity(identity: dict[str, Any]) -> dict[str, Any]:
    """Normalize one GM Backend config_parser identity without dropping fields.

    Parser aliases are explicit and versioned. Unknown non-empty keys fail
    closed so a parser upgrade cannot silently lose a newly added option.
    """
    if not isinstance(identity, dict):
        raise ConversionError("INVALID_CONFIG", "identity")
    source_protocol = identity.get("protocol")
    protocol = {"hy2": "hysteria2"}.get(source_protocol, source_protocol)
    if protocol not in LEGACY_FIELD_MAP:
        raise ConversionError("UNSUPPORTED_PROTOCOL", "protocol")

    result: dict[str, Any] = {
        "schemaVersion": 1,
        "protocol": {"ss": "shadowsocks", "ssr": "shadowsocksr"}.get(protocol, protocol),
    }
    for key in ("server", "port"):
        value = identity.get(key)
        if value is not None and value != "":
            result[key] = value

    field_map = LEGACY_FIELD_MAP[protocol]
    allowed_source = {"protocol", "server", "port", *field_map.keys()}
    for key, value in identity.items():
        if key not in allowed_source and value not in (None, ""):
            raise ConversionError("UNSUPPORTED_FEATURE", key)
        if key not in field_map or value is None or value == "":
            continue
        if key == "insecure" and value is False:
            continue
        if key == "aid" and protocol == "vmess":
            try:
                value = int(value)
            except (TypeError, ValueError):
                raise ConversionError("INVALID_CONFIG", "alterId") from None
            if value < 0:
                raise ConversionError("INVALID_CONFIG", "alterId")
        if key == "fp":
            value = str(value).strip().lower()
        if key == "type" and protocol == "vless" and str(value).lower() == "raw":
            value = "tcp"
        result[field_map[key]] = value

    # Backend parser emits tls=none for VMess links without TLS. In this
    # state Xray ignores SNI/ALPN/fingerprint; retaining them would make the
    # strict sing-box renderer reject otherwise equivalent non-TLS links.
    security = str(result.get("security") or "").strip().lower()
    if security in {"none", "auto"}:
        for key in ("sni", "fingerprint", "alpn"):
            result.pop(key, None)

    return result


def render_outbound(descriptor: dict[str, Any]) -> dict[str, Any]:
    """Render one canonical descriptor to a sing-box 1.14.9 outbound.

    This is a reference implementation, not yet wired to Backend or Android.
    """
    d = deepcopy(descriptor)
    protocol = _required(d, "protocol")
    if protocol == "shadowsocksr":
        raise ConversionError("UNSUPPORTED_PROTOCOL", "shadowsocksr")
    if protocol not in SUPPORTED_PROTOCOLS:
        raise ConversionError("UNSUPPORTED_PROTOCOL", "protocol")

    allowed = {
        "vless": {"uuid", "flow"},
        "vmess": {"uuid", "cipher", "alterId"},
        "trojan": {"password"},
        "shadowsocks": {"method", "password", "plugin", "pluginOptions"},
        "hysteria2": {"auth", "obfs", "obfsPassword", "up", "down"},
    }[protocol]
    shared = {
        "schemaVersion", "protocol", "server", "port", "security", "tls",
        "sni", "fingerprint", "alpn", "insecure", "transport", "host", "path",
        "serviceName", "headerType", "authority", "mode", "publicKey", "shortId",
        "pinnedPeerCertificateSha256", "verifyPeerCertificateByName",
        "pinSHA256", "ech",
    }
    for key, value in d.items():
        if value is not None and value != "" and key not in shared and key not in allowed:
            raise ConversionError("UNSUPPORTED_FEATURE", key)

    server = _required(d, "server")
    port = _required(d, "port")
    if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
        raise ConversionError("INVALID_CONFIG", "port")

    out: dict[str, Any] = {
        "type": protocol,
        "tag": "proxy",
        "server": server,
        "server_port": port,
    }

    if protocol == "vless":
        out["uuid"] = _required(d, "uuid")
        if _present(d, "flow"):
            if d["flow"] != "xtls-rprx-vision":
                raise ConversionError("UNSUPPORTED_FEATURE", "flow")
            out["flow"] = d["flow"]
    elif protocol == "vmess":
        out["uuid"] = _required(d, "uuid")
        out["security"] = d.get("cipher") or "auto"
        if out["security"] not in {"auto", "none", "zero", "aes-128-gcm",
                                    "chacha20-poly1305", "aes-128-ctr", "aes-128-cfb"}:
            raise ConversionError("UNSUPPORTED_FEATURE", "cipher")
        alter_id = d.get("alterId", 0)
        if not isinstance(alter_id, int) or alter_id < 0:
            raise ConversionError("INVALID_CONFIG", "alterId")
        out["alter_id"] = alter_id
    elif protocol == "trojan":
        out["password"] = _required(d, "password")
    elif protocol == "shadowsocks":
        out["method"] = _required(d, "method")
        out["password"] = _required(d, "password")
        if _present(d, "plugin"):
            if d["plugin"] not in {"obfs-local", "v2ray-plugin"}:
                raise ConversionError("UNSUPPORTED_FEATURE", "plugin")
            out["plugin"] = d["plugin"]
            out["plugin_opts"] = d.get("pluginOptions") or ""
    elif protocol == "hysteria2":
        # Hysteria2 authentication is optional; omit password when the link
        # intentionally uses an unauthenticated server.
        if _present(d, "auth"):
            out["password"] = d["auth"]
        if _present(d, "obfs"):
            if d["obfs"] != "salamander":
                raise ConversionError("UNSUPPORTED_FEATURE", "obfs")
            out["obfs"] = {"type": "salamander",
                           "password": _required(d, "obfsPassword")}
        for source, target in (("up", "up_mbps"), ("down", "down_mbps")):
            if _present(d, source):
                value = str(d[source]).strip().lower().replace("mbps", "").strip()
                try:
                    numeric = float(value)
                except ValueError:
                    raise ConversionError("UNSUPPORTED_FEATURE", source) from None
                if not numeric.is_integer() or numeric <= 0:
                    raise ConversionError("UNSUPPORTED_FEATURE", source)
                out[target] = int(numeric)

    if protocol in {"trojan", "hysteria2"} and not _present(d, "security"):
        # Trojan and Hysteria2 use TLS by protocol definition when omitted.
        d["security"] = "tls"
    tls = _tls(d, reality_allowed=(protocol == "vless"))
    if protocol == "hysteria2" and tls is None:
        raise ConversionError("INVALID_CONFIG", "tls")
    if tls is not None:
        out["tls"] = tls
    transport = _transport(d)
    if protocol == "hysteria2" and transport is not None:
        raise ConversionError("UNSUPPORTED_FEATURE", "transport")
    if transport is not None:
        out["transport"] = transport

    # These fields are not safely representable by the initial adapter contract.
    consumed = {
        "schemaVersion", "protocol", "server", "port", "uuid", "password", "auth",
        "method", "alterId", "cipher", "security", "tls", "sni", "fingerprint",
        "alpn", "flow", "transport", "host", "path", "serviceName", "publicKey",
        "shortId", "plugin", "pluginOptions", "obfs", "obfsPassword",
        "up", "down", "insecure", "headerType", "authority", "mode",
        "pinnedPeerCertificateSha256", "verifyPeerCertificateByName", "pinSHA256",
        "ech",
    }
    for key, value in d.items():
        if key not in consumed and value is not None:
            raise ConversionError("UNSUPPORTED_FEATURE", key)
    return out


def render_config(descriptor: dict[str, Any]) -> dict[str, Any]:
    """Return a minimal runnable local SOCKS5 client configuration."""
    return {
        "log": {"disabled": True},
        "inbounds": [{
            "type": "socks",
            "tag": "gm-local-socks",
            "listen": "127.0.0.1",
            "listen_port": 2080,
        }],
        "dns": {
            "servers": [{"type": "local", "tag": "gm-local-dns"}],
            "final": "gm-local-dns",
        },
        "outbounds": [
            render_outbound(descriptor),
            {"type": "direct", "tag": "direct"},
        ],
        "route": {
            "default_domain_resolver": {
                "server": "gm-local-dns",
                "strategy": "prefer_ipv4",
            },
            "final": "proxy",
        },
    }
