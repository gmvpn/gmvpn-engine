# GM Engine adapter contract

## Scope

The engine contract standardizes conversion, execution lifecycle, test semantics, result codes, and diagnostics. It does not merge Backend scheduling, Probe job leases, GoatVPN VPN service ownership, or their independent policies.

## Adapter operations

Every platform adapter must provide the following logical operations:

- validate(descriptor): validate schema and report stable error codes.
- render(descriptor, runtimeOptions): produce a core-native configuration without mutating the canonical descriptor.
- start(config, runtimeContext): start one isolated engine session and return a session handle only after readiness is verified.
- runHealth(session, profile): execute bounded HTTP health checks through the session.
- runDownload(session, profile): execute a bounded download measurement through the session.
- cancel(session, reason): cancel in-flight RPC/network operations.
- stop(session): stop the engine and verify shutdown; inability to verify shutdown must poison/quarantine the process rather than permit overlapping core instances.
- diagnostics(session): return redacted structured diagnostics.

Backend uses a killable child-process boundary. Android adapters must preserve native lifecycle and socket/TUN ownership, process-wide serialization, network binding and cancellation guarantees.

## Stable status semantics

- PASS: the requested stage completed and met its explicit success criterion.
- FAIL: the stage completed and failed that criterion.
- INCONCLUSIVE: infrastructure, routing, timeout, cancellation, unsupported capability, or measurement failure prevented a reliable verdict.
- SKIPPED: a dependent stage was intentionally not run (for example Speed when Health did not PASS).

Overall verdict remains tri-state. Health must PASS before Speed is eligible in the Probe profile. An infrastructure failure must never be reclassified as a bad proxy.

## Measurement rules

- Store bytes read, target bytes, TTFB, body-transfer duration, and throughput separately.
- Throughput unit is decimal kB/s (1000 bytes), calculated from body bytes / body-transfer seconds. Do not include TTFB in the transfer interval.
- Do not compare results produced with different payload sizes or materially different test profiles as if they were equivalent.
- Test profiles define endpoints, payload sizes, connect/read/total timeouts, retry policy, and acceptance threshold. Profile values remain owned by each product until separately approved.
- Direct-network control measurements are diagnostic context; they do not prove proxy quality.

## Isolation and concurrency

- A session is exclusive unless an adapter explicitly proves safe concurrent isolation.
- A timeout must cancel the active request and stop the engine. If native shutdown cannot be verified, the process is quarantined and no second engine session may start in it.
- Probe must re-check cellular readiness and process binding immediately before network operations.
- Manual tests may be queued alongside automation, but must use the product's existing coordinator/lock and must not bypass core serialization.
- Adapter lifecycle events must be observable without emitting credentials or full generated configuration.

## Version and capability negotiation

Each adapter reports engine name, exact version, platform, ABI, and supported protocol/feature set. A feature absent from the reported capability set returns a typed unsupported result and follows the configured legacy fallback policy.
