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
