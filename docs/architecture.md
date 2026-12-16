# Target architecture

## Design objective

Use one upstream sing-box version and one shared set of configuration, test, and result contracts across GM Backend, GM Probe, and GoatVPN. Do not attempt to force all three applications into one binary or one lifecycle implementation.

## Logical layers

```text
                   GM Engine (this repository)
 ┌─────────────────────────────────────────────────────────────┐
 │ Version pin + provenance                                    │
 │ Config normalization + capability validation               │
 │ Shared test definitions + verdict contract                  │
 │ Error taxonomy + structured diagnostics                     │
 │ Golden test vectors + compatibility tests                   │
 └─────────────────────────────────────────────────────────────┘
             │                  │                  │
       Server adapter      Android adapter    Android adapter
             │                  │                  │
        GM Backend           GM Probe           GoatVPN
       sing-box CLI          libbox              libbox
       Python orchestration  cellular binding   Android TUN/VPN
       batch + DB + publish  leases + reports    UI + services
```

## Shared responsibilities

The engine repository owns:

- Exact upstream sing-box version and source provenance.
- Canonical internal representation of supported proxy configurations.
- Explicit conversion and validation rules for supported protocols and fields.
- Shared test profiles and their semantics (not necessarily identical platform timeouts).
- Stable verdict and error-code definitions.
- Structured result schema and compatibility tests.
- Golden test vectors and cross-platform regression tests.

## Platform responsibilities

### Backend adapter

- Invoke the pinned server binary.
- Preserve Python orchestration, SQLite, batch scheduling, GitHub issue integration, and publication.
- Return normalized engine results without taking ownership of Backend queue state.

### Probe adapter

- Invoke pinned Android libbox.
- Preserve SIM/cellular network binding, queue leases, persistent result delivery, and Android service lifecycle.
- Ensure all core sockets use the selected cellular Network where the Android API and libbox integration permit it.
- Never claim a config is invalid solely because the device temporarily lost cellular connectivity.

### GoatVPN adapter

- Invoke pinned Android libbox for VPN runtime and controlled tests.
- Preserve Android VpnService/TUN ownership, notifications, settings, and UI.
- Keep Active/Reserve selection, General/triple comparison, and independent IP-family measurement orchestration outside the core.
- Use sing-box routing, DNS, and outbound capability features through explicit, testable policy generation.

## Configuration pipeline

```text
raw share link / subscription item
          ↓
legacy-compatible parser
          ↓
canonical config model
          ↓
field/protocol capability validation
          ↓
platform-specific sing-box config
          ↓
sing-box config validation
          ↓
runtime / test
```

Conversion must be loss-aware. Unsupported fields, ambiguous values, and lossy conversions must produce explicit typed errors and diagnostics. Do not silently omit fields.

## Test model

The engine exposes test primitives and normalized results. Each product retains its own orchestration:

- Backend: ingestion validation and server-side test policy.
- Probe: health → download → verdict → lease/report lifecycle.
- GoatVPN: Active/Reserve, General, triple comparison, manual tests, and IP-family measurement.

A shared verdict schema does not imply shared thresholds. Thresholds, timeouts, cadence, sample sizes, and acceptance rules remain owned by the relevant product until an explicit reviewed policy change.

## IPv4 / IPv6 and DNS

- Record address family, DNS answers, selected outbound, connect stage, and fallback reason in diagnostics.
- Track IPv6 capability per outbound only when the test can attribute the result to that outbound.
- Separate a proxy's IPv6 transport capability from the device/network's IPv6 availability.
- Do not infer IPv6 unsupported from a generic timeout or unrelated remote failure.
- Keep GoatVPN's low-cost IPv4-vs-IPv6 comparison isolated from Active/Reserve and General/triple queues.
- Validate fallback behavior with destinations that publish both A and AAAA records and with IPv4-only / IPv6-only controls.

## Version and release policy

- Server core and Android libbox must use the exact same sing-box version.
- Record upstream tag, source commit, build toolchain, Go version, Android NDK/ABI matrix, and artifact checksums.
- Version changes require a compatibility review and the full golden test suite.
- Do not track upstream main or floating tags in production builds.

## Security

- Never commit secrets, signing material, private subscriptions, or user/device identifiers.
- Treat subscription links and remote config content as untrusted input.
- Enforce resource/time limits for config parsing and test execution.
- Keep diagnostic exports redacted by default.
