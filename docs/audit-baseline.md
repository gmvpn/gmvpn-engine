# Legacy system audit baseline

Audit status: **initial inventory; detailed source-level audit remains in progress**.

This document records the currently observed architecture and the capabilities that must be protected. It is not a declaration that every source file, code path, or runtime behavior has already been exhaustively verified.

## Repositories in scope

| Component | Repository | Current implementation |
|---|---|---|
| Backend | `gmvpn/gmvpn-backend` | Python orchestration and Xray CLI execution |
| Backend Runner | `gmvpn/gmvpn-backend-runner` | GitHub Actions runner / connectivity and compile checks; orchestration remains in Backend |
| Probe | `gmvpn/goatvpn`, `probe/` | Android module using libXray |
| GoatVPN | `gmvpn/goatvpn`, `app/` | Android VPN application using libXray and Xray-specific adapters |

Probe is currently co-located with GoatVPN. It is not to be split into another repository as part of the engine bootstrap.

## Backend capability inventory to preserve

- Source ingestion from configured Telegram and GitHub sources.
- Parsing, normalization, deduplication, and filtering of subscription links.
- SQLite persistence and queue/history management.
- Batch scheduling, concurrency protection, retry/recovery, and cooldown behavior.
- Existing Xray-based initial validation and speed testing.
- Probe issue-batch creation, lease/claim lifecycle, and result ingestion.
- Probe result validation, deduplication, and publication eligibility.
- Subscription generation and publication.
- Existing GitHub Actions schedules, fallback behavior, and operational limits.

Detailed audit must record exact modules, call graph, database schema, queue state transitions, timers, environment variables, secrets, and workflow dependencies before replacing any execution path.

## Probe capability inventory to preserve

- Cellular-network selection and enforcement, including the current Irancell/SIM-only behavior.
- Wi-Fi/VPN avoidance and network validation.
- GitHub queue pagination, claiming, lease renewal, and result submission.
- Persistent handling of pending submissions and retry behavior.
- Single-core execution protection and reliable shutdown.
- Existing health checks followed by download tests.
- Existing per-config timeout and PASS / FAIL / INCONCLUSIVE semantics.
- Existing speed thresholds, eligibility windows, batch limits, and diagnostics.
- Manual and automatic test coexistence where already supported.

Exact values and implementation locations must be confirmed from source and tests before the migration adapter is implemented.

## GoatVPN capability inventory to preserve

- Subscription ingestion, parsing, and configuration persistence.
- Active / Reserve selection and all existing scheduler priorities.
- Active and Reserve probe cadence.
- General and triple comparison cadence and switching threshold.
- Direct-unhealthy skip and existing recovery behavior.
- Independent IPv4/IPv6 comparison logic and its scheduling isolation.
- VPN lifecycle, TUN ownership, foreground service, notifications, and Android network callbacks.
- DNS policy, routing, per-outbound behavior, and connection diagnostics.
- Manual tests, automatic tests, cancellation, and mutual exclusion rules.
- Existing logging, JSONL diagnostics, crash reporting, and user settings.
- Existing application identity, data migration, and update/install compatibility.

The previously identified implementation concerns — global IPv4 DNS policy and an IPv4/IPv6 enforcement policy currently disabled — require targeted verification against the current source revision and runtime logs. They must not be “fixed” by deleting the existing selection workflow.

## Cross-project risks

1. The legacy Backend invokes Xray CLI while Android modules use libXray/RPC. These are different integration surfaces.
2. Existing Xray configuration conversion and sing-box configuration conversion are not assumed to be behaviorally equivalent.
3. A core migration can change latency, DNS resolution, protocol defaults, TLS behavior, UDP behavior, and speed-test results.
4. Server and Android bindings must be pinned to the same upstream release and audited for build provenance.
5. Android VPN lifecycle and Probe cellular-network binding must remain platform adapters, not be forced into server code.
6. Existing queue contracts and test verdicts must remain stable even if the underlying core changes.

## Required detailed audit artifacts

Before runtime migration, produce and review:

- [ ] Complete source tree and dependency inventory for all three active components.
- [ ] Backend call graph for parse → normalize → queue → execute → persist → publish.
- [ ] Database schema and state-transition documentation.
- [ ] GitHub Actions workflow and secret/variable inventory (names only; never values).
- [ ] Probe lifecycle, network binding, lease, retry, and submission state diagrams.
- [ ] GoatVPN service, TUN, RPC, test scheduler, DNS, routing, and UI dependency map.
- [ ] Supported-protocol and field-level config compatibility matrix.
- [ ] Golden test corpus with representative valid, invalid, edge-case, and redacted configs.
- [ ] Baseline Xray test results from identical devices/networks and test URLs.
- [ ] Build matrix for server and Android ABIs, including minimum Android API requirements.
- [ ] Rollback and data-compatibility plan.

No production component should switch to sing-box until the relevant audit artifacts and parity gates are complete.
