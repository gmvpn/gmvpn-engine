# Migration plan

## Phase 0 — audit and baseline (current)

No production engine switch.

1. Enumerate source files, dependencies, workflows, secrets/variables (names only), and build entry points.
2. Trace all Backend queues, database transitions, batch issue/report contracts, and publication decisions.
3. Trace Probe network binding, lease lifecycle, cancellation, persistence, retry, and verdict logic.
4. Trace GoatVPN service/TUN lifecycle, config conversion, schedulers, DNS/routing, tests, and diagnostics.
5. Capture representative redacted configs and Xray baseline outputs.
6. Define compatibility and rollback gates.

**Exit gate:** reviewed audit documents and reproducible baseline tests for all three components.

## Phase 1 — shared engine foundation

1. Pin sing-box and Android libbox to the same exact upstream release.
2. Add provenance-verified build scripts for server binary and Android libbox.
3. Define canonical config, error, test profile, and result contracts.
4. Add golden test vectors and schema validation.
5. Build a minimal non-production smoke-test harness.

**Exit gate:** server and Android artifacts are reproducible, version-matched, and pass config validation and smoke tests.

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
