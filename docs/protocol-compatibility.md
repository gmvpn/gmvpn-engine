# Protocol compatibility and preservation

This document is a migration gate, not a claim that every legacy protocol already works on sing-box 1.14.9.

## Protocols observed in the Backend parser

| Input scheme | Canonical protocol | Required identity fields | Migration status |
|---|---|---|---|
| vless | vless | server, port, UUID | Validate Reality, TLS, flow, and transport parity |
| vmess | vmess | server, port, UUID | Validate legacy VMess JSON and URI forms, cipher, alterId |
| trojan | trojan | server, port, password | Validate TLS and transport options |
| ss | shadowsocks | server, port, method, password | Validate SIP002, plugin and plugin options |
| ssr | shadowsocksr | server, port, method, password | Compatibility not established; preserve Xray fallback until proven |
| hy2 / hysteria2 | hysteria2 | server, port | Validate auth, TLS, obfuscation, congestion and bandwidth options |

The parser normalizes the aliases hy2 to hysteria2. ALPN list order is significant and must be preserved. DNS names are normalized to lowercase; port validation is strict (1–65535). Credentials and key material are secrets.

## Non-negotiable compatibility rules

1. A syntactically valid legacy link must not silently lose a field during normalization or conversion.
2. An unsupported protocol or unsupported option must produce a typed UNSUPPORTED_PROTOCOL or UNSUPPORTED_FEATURE result; it must not be reported as a bad server.
3. Keep the existing Xray execution path available per config until sing-box parity is proven for that protocol and option combination.
4. Never log raw links, UUIDs, passwords, auth tokens, Reality public keys, short IDs, plugin credentials, or generated core JSON.
5. The same canonical descriptor must feed production connection and test execution where the product already shares a converter.
6. SSR is explicitly a compatibility blocker until a real sing-box adapter or a documented safe fallback is implemented and tested.

## Required protocol test matrix

For every supported input form, maintain sanitized golden fixtures for:
- parser output and canonical descriptor;
- sing-box configuration output;
- start/stop lifecycle;
- outbound connectivity;
- health request and bounded download;
- timeout, cancellation, and cleanup;
- IPv4 and IPv6 behavior where applicable.

A protocol is not eligible for cutover based only on successful JSON generation.


## Implemented reference mapping (Backend parser -> canonical descriptor)

The Python reference adapter lives at `reference/python/gm_engine/singbox.py`. It accepts the normalized identity object returned by the inspected Backend `app/config_parser.py` and uses an explicit per-protocol key map. The current sanitized source-to-canonical vectors are in `fixtures/legacy-parser-identities.json`; their expected descriptors are in `fixtures/proxy-descriptors.json`.

Key aliases covered by golden tests:

| Backend parser key | Canonical descriptor key |
|---|---|
| `pbk` / `sid` / `spx` | `publicKey` / `shortId` / `spiderX` |
| `type` / `network` | `transport` |
| `tls` / `fp` | `security` / `fingerprint` |
| `aid` | `alterId` |
| `plugin_opts` | `pluginOptions` |
| `protocol_param_type` / `protocol_param` | `ssrProtocol` / `ssrProtocolParam` |
| `obfs-password` | `obfsPassword` |
| `pcs` / `vcn` | `pinnedPeerCertificateSha256` / `verifyPeerCertificateByName` |

Unknown non-empty parser keys fail with `UNSUPPORTED_FEATURE`. The conversion layer does not silently drop parser fields.

## Current sing-box reference renderer coverage

The reference renderer creates a single outbound for VLESS, VMess, Trojan, Shadowsocks and Hysteria2. It also creates a minimal local SOCKS5 configuration for isolated core checks. SSR is deliberately rejected with `UNSUPPORTED_PROTOCOL` because sing-box 1.14.9 has no equivalent SSR outbound in the reviewed protocol set.

Explicitly unsupported fields include Reality `spiderX`, VMess `seed`/unsupported header modes, Trojan fields without a direct sing-box mapping, Hysteria2 certificate pin/verification aliases and legacy congestion strings. These must stay on the Xray path or be separately mapped and validated; they are not discarded.

Golden tests compare parser identities to canonical descriptors and canonical descriptors to sing-box JSON. CI additionally runs the generated configurations through the exact pinned sing-box 1.14.9 `check` command. A successful config check establishes schema/option acceptance only, not server connectivity or Xray parity.

## Cross-project extended protocol matrix

The canonical input manifest is `fixtures/extended-protocol-matrix.json`. It is mirrored into GoatVPN's `:gm-engine` test resources and Backend's `tests/fixtures`; CI compares the files byte-for-byte before running tests. The Android workflow also runs the same manifest through the Probe facade tests.

The current manifest contains sanitized examples for VLESS, VMess, Trojan, Shadowsocks, Hysteria v1/v2, TUIC, AnyTLS, ShadowTLS, SOCKS5, HTTP(S), SSH, NaiveProxy, WireGuard endpoint input, MASQUE/Xray, Clash YAML, and native sing-box/Xray JSON.

Backend CI validates converted configs with the pinned sing-box 1.14.9 and Xray 26.10.31 executables. This establishes that the specific fixture's converted schema is accepted by that core version. It does not establish remote-server connectivity, all option combinations, or full Clash policy parity. Unsupported Clash rule types (including GEOIP/GEOSITE/RULE-SET), providers, DNS/TUN/listener sections, scripts and sub-rules remain fail-closed until lossless converters and corresponding native-core tests exist. Common domain/IP/network/port rules and nested select groups are covered by the matrix.

## Xray auxiliary transports

The strict Xray reference renderer supports the tested VLESS XHTTP and KCP transport mappings. KCP uses an allow-listed `headerType` and preserves the optional `seed`; unsupported header types fail with `UNSUPPORTED_FEATURE`. These descriptors are rejected by the sing-box 1.14.9 renderer and are therefore candidates for the Xray auxiliary core, not for silent sing-box conversion.

The canonical 23-entry matrix includes XHTTP, KCP, Reality spiderX, HTTPUpgrade, and nested Clash selector/rule vectors. CI runs those generated configs through the pinned Xray executable. This does not imply support for every Xray transport or every server-side option.
