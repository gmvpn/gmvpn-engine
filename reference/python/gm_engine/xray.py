"""Strict Xray-core renderer for GMVPN canonical/legacy identities.

This adapter is intentionally independent from the sing-box renderer. It
preserves Xray-native transports and TLS/Reality options and rejects unknown
fields instead of silently dropping them.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any


ENGINE_VERSION = "26.10.31"
SUPPORTED_PROTOCOLS = {"vless", "vmess", "trojan", "shadowsocks"}
SUPPORTED_TRANSPORTS = {"tcp", "raw", "ws", "grpc", "httpupgrade", "xhttp", "kcp"}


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
    transport = str(d.get("type") or d.get("network") or "tcp").lower()
    aliases = {"none": "raw", "tcp": "raw", "websocket": "ws", "splithttp": "xhttp", "mkcp": "kcp"}
    transport = aliases.get(transport, transport)
    if transport not in SUPPORTED_TRANSPORTS:
        raise XrayConversionError("UNSUPPORTED_FEATURE", "transport")

    stream: dict[str, Any] = {"network": transport, "security": "none"}
    if transport == "ws":
        settings: dict[str, Any] = {"path": d.get("path") or "/"}
        if _present(d, "host"):
            settings["headers"] = {"Host": d["host"]}
        stream["wsSettings"] = settings
    elif transport == "grpc":
        settings = {}
        if _present(d, "serviceName"):
            settings["serviceName"] = d["serviceName"]
        elif _present(d, "path"):
            settings["serviceName"] = str(d["path"]).lstrip("/")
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
        settings = {"mtu": 1350, "tti": 20, "uplinkCapacity": 5,
                    "downlinkCapacity": 20, "congestion": False,
                    "readBufferSize": 2, "writeBufferSize": 2}
        if _present(d, "seed"):
            settings["seed"] = d["seed"]
        header = str(d.get("headerType") or "").lower()
        if header and header != "none":
            settings["header"] = {"type": header}
        stream["kcpSettings"] = settings
    elif transport == "raw":
        header = str(d.get("headerType") or "").lower()
        if header and header != "none":
            if header != "http":
                raise XrayConversionError("UNSUPPORTED_FEATURE", "headerType")
            stream["rawSettings"] = {"header": {"type": "http"}}

    security = str(d.get("security") or d.get("tls") or "none").lower()
    if security in {"tls", "true"}:
        tls: dict[str, Any] = {}
        if _present(d, "sni"):
            tls["serverName"] = d["sni"]
        if _present(d, "alpn"):
            alpn = d["alpn"]
            tls["alpn"] = alpn if isinstance(alpn, list) else [x.strip() for x in str(alpn).split(",") if x.strip()]
        if _present(d, "fp"):
            tls["fingerprint"] = d["fp"]
        if d.get("insecure") is True:
            tls["allowInsecure"] = True
        stream["security"] = "tls"
        stream["tlsSettings"] = tls
    elif security == "reality":
        if protocol not in {"vless"}:
            raise XrayConversionError("UNSUPPORTED_FEATURE", "reality")
        reality: dict[str, Any] = {
            "serverName": d.get("sni") or d.get("server"),
            "fingerprint": d.get("fp") or "chrome",
            "publicKey": _required(d, "pbk"),
            "shortId": d.get("sid") or "",
        }
        if _present(d, "spx"):
            reality["spiderX"] = d["spx"]
        stream["security"] = "reality"
        stream["realitySettings"] = reality
    elif security not in {"", "none", "auto", "false"}:
        raise XrayConversionError("UNSUPPORTED_FEATURE", "security")
    return stream


def render_outbound(identity: dict[str, Any]) -> dict[str, Any]:
    """Render a parsed share-link identity to one Xray outbound."""
    d = deepcopy(identity)
    protocol = str(_required(d, "protocol")).lower()
    if protocol not in SUPPORTED_PROTOCOLS:
        raise XrayConversionError("UNSUPPORTED_PROTOCOL", "protocol")
    common = {"protocol", "server", "port", "security", "tls", "sni", "fp",
              "alpn", "insecure", "type", "network", "host", "path",
              "serviceName", "authority", "mode", "headerType", "seed"}
    allowed = {
        "vless": common | {"uuid", "flow", "pbk", "sid", "spx"},
        "vmess": common | {"uuid", "aid", "cipher"},
        "trojan": common | {"password", "flow"},
        "ss": {"protocol", "server", "port", "method", "password", "plugin", "plugin_opts"},
    }[protocol]
    _reject_unknown(d, allowed)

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
        alter_id = int(d.get("aid") or 0)
        if alter_id < 0:
            raise XrayConversionError("INVALID_CONFIG", "alterId")
        settings = {"vnext": [{"address": server, "port": port, "users": [{
            "id": _required(d, "uuid"), "alterId": alter_id,
            "security": d.get("cipher") or "auto",
        }]}]}
    elif protocol == "trojan":
        settings = {"servers": [{"address": server, "port": port,
                                 "password": _required(d, "password")}]}
    else:
        if _present(d, "plugin"):
            raise XrayConversionError("UNSUPPORTED_FEATURE", "shadowsocks_plugin")
        settings = {"servers": [{"address": server, "port": port,
                                 "method": _required(d, "method"),
                                 "password": _required(d, "password")}]}

    outbound: dict[str, Any] = {"protocol": protocol, "tag": "proxy-out", "settings": settings}
    if protocol != "ss":
        outbound["streamSettings"] = _stream_settings(d, protocol)
    return outbound


def render_config(identity: dict[str, Any], socks_port: int) -> dict[str, Any]:
    if not 1 <= int(socks_port) <= 65535:
        raise XrayConversionError("INVALID_CONFIG", "socks_port")
    return {
        "log": {"loglevel": "warning"},
        "inbounds": [{
            "tag": "probe-socks-in", "listen": "127.0.0.1", "port": int(socks_port),
            "protocol": "socks", "settings": {"auth": "noauth", "udp": True},
        }],
        "outbounds": [render_outbound(identity)],
    }
