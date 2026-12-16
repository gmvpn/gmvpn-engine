# GMVPN Engine

A shared, version-pinned proxy execution and testing engine for:

- **GM Backend** — server-side execution and orchestration.
- **GM Probe** — Android probe execution and reporting.
- **GoatVPN** — Android VPN runtime and diagnostics.

This repository is the single source of truth for the engine version, cross-platform compatibility policy, shared configuration normalization, test semantics, result contracts, and migration gates.

## Current status

**Phase 0 — audit and architecture baseline.** No production runtime has been migrated. Existing Xray integrations remain authoritative and must continue to work until each replacement passes its migration gates.

Initial pinned candidate: **sing-box 1.14.9** for both the server core and Android libbox. This is a candidate pin for compatibility work, not a claim that the integrations are already built or validated. See [VERSION](VERSION) and [the migration plan](docs/migration-plan.md).

## Non-negotiable migration rules

1. Do not remove, overwrite, or silently change existing Backend, Probe, or GoatVPN capabilities.
2. Keep the existing Xray path available during migration and until explicit acceptance of the replacement.
3. Do not change queue cadence, thresholds, verdict semantics, subscription limits, or publication behavior as an incidental effect of changing the core.
4. Keep server sing-box and Android libbox on the exact same upstream version and record the source commit/build provenance.
5. Share schemas and test semantics; allow platform-specific lifecycle adapters where required.
6. Treat unsupported or unconvertible input explicitly. Never silently drop a field or protocol.
7. Do not commit credentials, private signing keys, subscription secrets, or device identifiers.
8. Require parity tests and a rollback path before switching any production component.

## Repository map

- `VERSION` — pinned upstream engine version.
- `docs/audit-baseline.md` — observed legacy architecture and capability inventory.
- `docs/architecture.md` — target shared-engine boundaries.
- `docs/migration-plan.md` — phased migration and acceptance gates.

The implementation directories and contracts will be added only after the source audit defines their exact interfaces.
