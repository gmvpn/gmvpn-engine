"""Strict Xray-core renderer for GMVPN canonical descriptors.

The input contract is the same schemaVersion=1 descriptor consumed by the
sing-box renderer. Unsupported fields are rejected rather than discarded.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

ENGINE_VERSION = "26.10.31"
SUPPORTED_PROTOCOLS = {"vless", "vmess", "trojan", "shadowsocks"}
SUPPORTED_TRANSPORTS = {"tcp", "ws", "grpc", "httpupgrade", "xhttp", "kcp"}


class XrayConversionError(ValueError):
    def __init__(self, code: str, field: str | None = None):
        self.code = code
        self.field = field
        super().__init__(f"{code}" + (f": {field}" if field else ""))


def _required(data: dict[str, Any], key: str) -> Any:
    value = data.get(key)
    if value is None or value == "":
        raise XrayConversionError("INVALID_CONFIG", key)
    return value


def _present(data: dict[str, Any], key: str) -> bool:
    return data.get(key) is not None and data.get(key) != ""


def _reject_unknown(data: dict[str, Any], allowed: set[str]) -> None:
    for key, value in data.items():
        if key not in allowed and value not in (None, ""):
            raise XrayConversionError("UNSUPPORTED_FEATURE", key)


def _stream_settings(d: dict[str, Any], protocol: str) -> dict[str, Any]:
    transport = str(d.get("transport") or "tcp").lower()
    if transport not in SUPPORTED_TRANSPORTS:
        raise XrayConversionError("UNSUPPORTED_FEATURE", "transport")

    transport_fields = {
        "tcp": set(),
        "ws": {"host", "path"},
        "grpc": {"serviceName", "authority", "mode"},
        "httpupgrade": {"host", "path"},
        "xhttp": {"host", "path", "mode"},
        "kcp": {"headerType", "seed"},
    }[transport]
    for key in ("serviceName", "host", "path", "mode", "headerType", "seed"):
        if key not in transport_fields and _present(d, key):
            # Generic parsers may retain stale host/path values for raw TCP.
            if not (transport == "tcp" and key in {"host", "path"}):
                raise XrayConversionError("UNSUPPORTED_FEATURE", key)

    stream: dict[str, Any] = {"network": "raw" if transport == "tcp" else transport,
                              "security": "none"}
    if transport == "ws":
        settings: dict[str, Any] = {"path": d.get("path") or "/"}
        if _present(d, "host"):
            settings["headers"] = {"Host": d["host"]}
        stream["wsSettings"] = settings
    elif transport == "grpc":
        settings = {}
        if _present(d, "serviceName"):
            settings["serviceName"] = d["serviceName"]
        else:
            raise XrayConversionError("INVALID_CONFIG", "serviceName")
        if _present(d, "authority"):
            settings["authority"] = d["authority"]
        if _present(d, "mode"):
            settings["multiMode"] = str(d["mode"]).lower() == "multi"
        stream["grpcSettings"] = settings
    elif transport == "httpupgrade":
        settings = {"path": d.get("path") or "/"}
        if _present(d, "host"):
            settings["host"] = d["host"]
        stream["httpupgradeSettings"] = settings
    elif transport == "xhttp":
        settings = {"path": d.get("path") or "/"}
        if _present(d, "host"):
            settings["host"] = d["host"]
        if _present(d, "mode"):
            settings["mode"] = d["mode"]
        stream["xhttpSettings"] = settings
    elif transport == "kcp":
        header_type = str(d.get("headerType") or "none").strip().lower()
        supported_headers = {"none", "srtp", "utp", "wechat-video", "dtls", "wireguard"}
        if header_type not in supported_headers:
            raise XrayConversionError("UNSUPPORTED_FEATURE", "headerType")
        settings = {"header": {"type": header_type}}
        if _present(d, "seed"):
            settings["seed"] = d["seed"]
        stream["kcpSettings"] = settings

    security = str(d.get("security") or "none").lower()
    if security != "reality" and any(_present(d, key) for key in ("publicKey", "shortId", "spiderX")):
        raise XrayConversionError("UNSUPPORTED_FEATURE", "reality_fields_without_reality")
    if security == "tls":
        tls: dict[str, Any] = {}
        if _present(d, "sni"):
            tls["serverName"] = d["sni"]
        if _present(d, "alpn"):
            if not isinstance(d["alpn"], list) or not all(isinstance(x, str) for x in d["alpn"]):
                raise XrayConversionError("INVALID_CONFIG", "alpn")
            tls["alpn"] = list(d["alpn"])
        if _present(d, "fingerprint"):
            tls["fingerprint"] = d["fingerprint"]
        if d.get("insecure") is True:
            tls["allowInsecure"] = True
        stream["security"] = "tls"
        stream["tlsSettings"] = tls
    elif security == "reality":
        if protocol != "vless":
            raise XrayConversionError("UNSUPPORTED_FEATURE", "reality")
        reality: dict[str, Any] = {
            "serverName": d.get("sni") or _required(d, "server"),
            "fingerprint": d.get("fingerprint") or "chrome",
            "publicKey": _required(d, "publicKey"),
            "shortId": d.get("shortId") or "",
        }
        if _present(d, "spiderX"):
            reality["spiderX"] = d["spiderX"]
        stream["security"] = "reality"
        stream["realitySettings"] = reality
    elif security not in {"none", "auto", ""}:
        raise XrayConversionError("UNSUPPORTED_FEATURE", "security")

    if protocol == "shadowsocks" and transport != "tcp":
        raise XrayConversionError("UNSUPPORTED_FEATURE", "shadowsocks_transport")
    if protocol == "trojan" and security not in {"tls", "reality"}:
        raise XrayConversionError("INVALID_CONFIG", "security")
    return stream


def render_outbound(descriptor: dict[str, Any]) -> dict[str, Any]:
    """Render one canonical GMVPN descriptor to an Xray outbound."""
    d = deepcopy(descriptor)
    protocol = str(_required(d, "protocol")).lower()
    if protocol not in SUPPORTED_PROTOCOLS:
        raise XrayConversionError("UNSUPPORTED_PROTOCOL", "protocol")

    shared = {"schemaVersion", "protocol", "server", "port", "security",
              "sni", "fingerprint", "alpn", "insecure", "transport",
              "host", "path", "serviceName", "authority", "mode", "headerType", "seed", "publicKey", "shortId", "spiderX"}
    protocol_fields = {
        "vless": {"uuid", "flow"},
        "vmess": {"uuid", "alterId", "cipher"},
        "trojan": {"password"},
        "shadowsocks": {"method", "password", "plugin", "pluginOptions"},
    }[protocol]
    _reject_unknown(d, shared | protocol_fields)

    server = _required(d, "server")
    port = d.get("port")
    if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
        raise XrayConversionError("INVALID_CONFIG", "port")

    if protocol == "vless":
        user = {"id": _required(d, "uuid"), "encryption": "none"}
        if _present(d, "flow"):
            if d["flow"] != "xtls-rprx-vision":
                raise XrayConversionError("UNSUPPORTED_FEATURE", "flow")
            user["flow"] = d["flow"]
        settings = {"vnext": [{"address": server, "port": port, "users": [user]}]}
    elif protocol == "vmess":
        alter_id = d.get("alterId", 0)
        if not isinstance(alter_id, int) or isinstance(alter_id, bool) or alter_id < 0:
            raise XrayConversionError("INVALID_CONFIG", "alterId")
        settings = {"vnext": [{"address": server, "port": port, "users": [{
            "id": _required(d, "uuid"), "alterId": alter_id,
            "security": d.get("cipher") or "auto",
        }]}]}
    elif protocol == "trojan":
        settings = {"servers": [{"address": server, "port": port,
                                 "password": _required(d, "password")}]}
    else:
        if _present(d, "plugin") or _present(d, "pluginOptions"):
            raise XrayConversionError("UNSUPPORTED_FEATURE", "shadowsocks_plugin")
        settings = {"servers": [{"address": server, "port": port,
                                 "method": _required(d, "method"),
                                 "password": _required(d, "password")}]}

    outbound: dict[str, Any] = {"protocol": protocol, "tag": "proxy-out", "settings": settings}
    outbound["streamSettings"] = _stream_settings(d, protocol)
    return outbound


def render_config(descriptor: dict[str, Any], socks_port: int) -> dict[str, Any]:
    if not 1 <= int(socks_port) <= 65535:
        raise XrayConversionError("INVALID_CONFIG", "socks_port")
    return {
        "log": {"loglevel": "warning"},
        "inbounds": [{
            "tag": "probe-socks-in", "listen": "127.0.0.1", "port": int(socks_port),
            "protocol": "socks", "settings": {"auth": "noauth", "udp": True},
        }],
        "outbounds": [render_outbound(descriptor), {"protocol": "freedom", "tag": "direct"}],
    }
