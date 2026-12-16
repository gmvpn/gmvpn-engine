# Legacy behavior inventory — source inspection update

## Backend: gmvpn/gmvpn-backend

Inspected the current main-branch parser, ConfigTester, database schema initialization, and test inventory.

### Parsing and conversion

- Parser accepts VLESS, VMess, Trojan, Shadowsocks, ShadowsocksR, and Hysteria2 (including hy2 alias).
- It normalizes host names, validates ports, normalizes UUIDs, parses ALPN lists, and has protocol-specific field allowlists.
- Legacy VMess is decoded from Base64 JSON; Shadowsocks supports SIP002 and legacy Base64 userinfo; SSR has its own Base64 payload parser.
- The tester currently requires TEST_CORE=xray and rejects other core names at initialization.
- The tester's outbound builder explicitly returns INCONCLUSIVE for SSR because the configured core path does not support it.
- VLESS supports the Vision flow only; Vision requires TCP/RAW.
- Xray transport mapping includes TCP/RAW, WS, gRPC, HTTPUpgrade, XHTTP, KCP, and Hysteria transport. Legacy HTTP/2 transport is explicitly rejected.
- Hysteria2 is represented as Xray Hysteria version 2. Some Hysteria2 TLS options (insecure and pinSHA256) are rejected by the pinned Xray path; Salamander obfuscation requires a valid obfs password.
- Reality requires a public key; the builder maps fingerprint, short ID, and spiderX.
- TLS builder maps SNI, ALPN, fingerprint, pinned peer certificate SHA-256, ECH, and verify-peer-name where supported.

### Test lifecycle and result handling

- Backend executes each config test inside a killable isolated process boundary and attempts to terminate the process tree on hard timeout.
- Infrastructure failures, DNS resolver failures, unsupported core capabilities, and direct-network loss are distinguished from invalid config/proxy outcomes.
- The tester reports latency, probe latency, download throughput, duration, and diagnostic details.
- Core startup, SOCKS readiness, HTTP health, bounded download, cancellation, and child cleanup are distinct lifecycle stages.
- Debug diagnostics are opt-in. The tester's debug helper expects callers not to provide credentials; logs still need a formal redaction test before reuse in the shared engine.

### Persistence and orchestration

- SQLite schema includes channel_state, raw_configs, config_checks, probe_jobs, probe_results, config_refresh_state, and scheduler_state.
- Config test history is stored separately from current raw_configs state; INCONCLUSIVE is retained as history and must not be collapsed into FAIL.
- Probe job states include pending_publish, queued, claimed, completed, expired, and error.
- Probe result submission is tied to a claimed job/probe identity and is persisted separately from the queue row.
- The Backend remains owner of scheduling, SQLite, queue lease/state transitions, scrape, and publication. None of these responsibilities move into the core repository.

## Probe: goatvpn/probe

- Probe is a separate Android application module in the GoatVPN repository and consumes the same libXray AAR as GoatVPN.
- It has dedicated cellular binding enforcement, including verification of the selected cellular network and process binding.
- It uses one core executor and a process-wide lock; a hard timeout cancels active RPC work and requests orderly native shutdown.
- If native shutdown cannot be verified, the process is marked poisoned and refuses another core start.
- Combined Health+Speed reuses one core session and only starts Speed after Health PASS.
- Its result object carries direct health, selected target, proxy speed, direct speed, per-target speeds, bytes, TTFB, and reason.
- ManualTestActivity is a separate UI surface; manual work must continue to use the same serialized runner and cellular guard.
- Queue, claim/lease, result upload, secure storage, foreground service, boot recovery, and crash logging are product-owned and remain unchanged during the first engine integration.

## GoatVPN app: goatvpn/app

- Production VPN service and isolated test service have distinct ownership and lifecycle responsibilities.
- The app has separate orchestration for Active, Reserve, General, Triple, Manual and IP-family selection; these are not core responsibilities.
- Existing Xray conversion is shared by production startup/switching and isolated tests.
- TUN/VpnService, socket protection, bridge ownership, test scheduling, cancellation, DNS policy, IP-family selection, traffic gate, maintenance worker, and diagnostics are migration-critical surfaces.
- The current app and Probe both package the same libXray AAR. The new libbox integration must not create duplicate competing engine instances or weaken process/network isolation.

## Current migration blockers

1. The canonical descriptor schema is now defined, but parser-to-descriptor parity fixtures are not complete.
2. sing-box 1.14.9/libbox API and ABI/toolchain compatibility have not yet been built or validated in CI.
3. Protocol/option compatibility must be established per feature; SSR is not yet a proven sing-box capability in this migration.
4. The full GoatVPN orchestration and service lifecycle audit is not complete.
5. The existing Xray builds and automated tests must be captured as the baseline before any shadow execution.
6. No production repository has been modified by the migration at this stage.
