# Migration plan

## Phase 0 — audit and baseline (in progress)

No production engine switch.

Completed:
- Enumerated the main source trees and current CI entry points for Backend, GoatVPN app, Probe, and Backend Runner.
- Inspected Backend config parser, core selection, outbound builders, key test lifecycle paths, and SQLite schema/state transitions.
- Inspected Probe runner, tri-state verdict, speed policy, cellular-bound test lifecycle, and Android module/build configuration.
- Inspected GoatVPN's shared Xray converter and identified the production VPN, test, scheduler, DNS, maintenance, and IP-family surfaces that require deeper review.
- Recorded the first protocol compatibility matrix, test-profile baseline, and source behavior inventory.
- Captured the existing Xray Android build success for both GoatVPN and Probe as the currently visible CI baseline.

Still required:
1. Complete all Backend parser and outbound builder branches, queue transitions, result validation, and test coverage review.
2. Complete Probe queue/client/service, secure storage, boot/crash recovery, and network-binding audit.
3. Complete GoatVPN bridge/service/maintenance/data-layer lifecycle and test inventory.
4. Capture current Backend unit-test workflow results and representative redacted Xray test outputs.
5. Produce complete sanitized parser/converter golden vectors.

**Exit gate:** reviewed audit documents and reproducible baseline tests for all three components.

## Phase 1 — shared engine foundation (contracts and artifacts started)

Completed:
- Pinned sing-box 1.14.9 and libbox 1.14.9 with resolved source tags/commits.
- Recorded SHA-256 digests for the Linux amd64 server release and Android libbox AAR.
- Added canonical proxy descriptor and structured test-result JSON Schemas.
- Added synthetic descriptors for the six protocols recognized by the legacy Backend parser.
- Added contract validation tests and a GitHub Actions workflow; the contract validation run passed.
- Added a pinned-artifact workflow; the corrected run successfully verified the server release version/revision, both artifact digests, and the AAR archive/native ABI contents.
- Added a strict Python reference adapter for Backend parser identity -> canonical descriptor -> sing-box 1.14.9 outbound.
- Added sanitized parser identity and sing-box outbound golden fixtures for the six legacy parser protocols; SSR is explicitly rejected by the renderer while the other five have outbound vectors.
- Added tests for alias normalization, ALPN ordering, invalid ports, unsupported features, and no-silent-drop behavior.
- Added exact-version sing-box config checks for each supported protocol in CI; all five supported protocol configs passed the pinned 1.14.9 checker after correcting invalid synthetic fixture credentials.

Still required:
1. Verify the libbox API surface, ABI, Android/Gradle toolchain, license and dependency implications.
2. Implement and compile the actual Backend and Android adapters.
3. Port the Python reference normalization and rendering contracts to Backend production code and the shared Kotlin implementation; then add the remaining parser-to-descriptor variants and descriptor-to-native-config vectors.
4. Build server and Android smoke tests that start/stop the engine and exercise proxy traffic.
5. Resolve the licensing review gate before distributing any integrated libbox APK.

**Exit gate:** server and Android artifacts are version-matched, provenance-verified, integrated in isolated adapters, and pass config validation and smoke tests.

## Phase 2 — Probe shadow execution

1. Add libbox behind an explicit feature flag; retain the Xray path.
2. Run a controlled, bounded Xray-vs-sing-box comparison on the same redacted test corpus and network.
3. Preserve cellular binding, queue/lease semantics, timeouts, verdicts, and report format.
4. Record differences; classify expected engine differences versus regressions.
5. Do not submit sing-box results as authoritative until the acceptance gate passes.

**Exit gate:** no lost batches/results, no lifecycle leaks, and agreed parity for supported protocols and verdict behavior.

## Phase 3 — Backend shadow execution

1. Add pinned server sing-box execution behind a feature flag.
2. Keep ingestion, database, queue scheduling, GitHub issue integration, and publication logic unchanged.
3. Compare output with existing Xray execution.
4. Validate throughput, concurrency, timeout behavior, process cleanup, and resource limits.

**Exit gate:** existing batch cadence, queue state, publication eligibility, and operational limits are preserved.

## Phase 4 — GoatVPN shadow execution

1. Add libbox integration without removing libXray.
2. Preserve Android VpnService/TUN lifecycle and existing UI/data model.
3. Port config conversion and test adapters with explicit unsupported-field handling.
4. Port DNS, routing, per-outbound IPv6 capability, and fallback policies.
5. Keep existing test queues independent and retain manual/automatic coexistence.
6. Compare connection success, DNS, TCP/UDP, throughput, memory, battery, and crash behavior.

**Exit gate:** stable VPN operation across supported Android versions/devices and no loss of current app functionality.

## Phase 5 — controlled cutover

- Enable sing-box per component only after its gate passes.
- Keep Xray rollback artifacts and configuration path for a defined observation window.
- Do not cut over all three components in one release.
- Monitor structured errors, latency, throughput, DNS failures, fallback events, and crash rates.

## Phase 6 — Xray retirement

Only after all three components have passed their gates and the rollback window has closed:

- Remove obsolete Xray runtime dependencies.
- Keep legacy data/config migrations and compatibility tests.
- Document the final engine version and release provenance.

## Global invariants

- No queue, database, subscription, user setting, or diagnostic history is deleted as a migration shortcut.
- No existing threshold, interval, timeout, protocol field, or acceptance rule changes without an explicit change record.
- No secrets are copied into this repository.
- Every migration step is independently revertible.
