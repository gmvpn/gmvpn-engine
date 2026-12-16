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
        _reject(d, ("sni", "fingerprint", "alpn", "publicKey", "shortId", "spiderX",
                    "insecure", "pinnedPeerCertificateSha256", "verifyPeerCertificateByName",
                    "pinSHA256", "ech"))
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
        result["utls"] = {"enabled": True, "fingerprint": d["fingerprint"]}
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
                "pinSHA256", "ech"))
    return result


def _transport(d: dict[str, Any]) -> dict[str, Any] | None:
    kind = (d.get("transport") or "tcp").lower()
    if kind == "tcp":
        _reject(d, ("host", "path", "serviceName", "headerType", "authority", "mode"))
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
        "spiderX", "pinnedPeerCertificateSha256", "verifyPeerCertificateByName",
        "pinSHA256", "ech", "seed", "congestion",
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
        _reject(d, ("uuid", "flow")) if False else None
    elif protocol == "vmess":
        out["uuid"] = _required(d, "uuid")
        out["security"] = d.get("cipher") or "auto"
        if out["security"] not in {"auto", "none", "zero", "aes-128-gcm",
                                    "chacha20-poly1305", "aes-128-ctr"}:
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
        out["password"] = _required(d, "auth")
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

    if protocol == "hysteria2" and not _present(d, "security"):
        d["security"] = "tls"  # Hysteria2 requires TLS by protocol definition.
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
        "shortId", "spiderX", "plugin", "pluginOptions", "obfs", "obfsPassword",
        "up", "down", "insecure", "headerType", "authority", "mode",
        "pinnedPeerCertificateSha256", "verifyPeerCertificateByName", "pinSHA256",
        "ech", "seed", "congestion",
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
        "outbounds": [
            render_outbound(descriptor),
            {"type": "direct", "tag": "direct"},
        ],
        "route": {"final": "proxy"},
    }
