# GMVPN Engine

A shared, version-pinned proxy execution and testing engine for:

- **GM Backend** — server-side execution and orchestration.
- **GM Probe** — Android probe execution and reporting.
- **GoatVPN** — Android VPN runtime and diagnostics.

This repository is the single source of truth for engine version/provenance, canonical proxy descriptors, cross-platform compatibility policy, test semantics, result contracts, and migration gates.

## Current status

**Phase 0 — source audit in progress; Phase 1 — contract foundation started.** No production runtime has been migrated. Existing Xray integrations remain authoritative and must continue to work until each replacement passes its migration gates.

Initial pinned candidate: **sing-box 1.14.9** for both the server core and Android libbox. This is a candidate pin for compatibility work, not a claim that integrations are built or validated. See [VERSION](VERSION) and [the migration plan](docs/migration-plan.md).

## Contracts

- [Canonical proxy descriptor schema](contracts/proxy-config.schema.json)
- [Structured test-result schema](contracts/test-result.schema.json)
- [Engine adapter/lifecycle contract](docs/engine-api-contract.md)
- [Pinned server/libbox artifact provenance](docs/build-provenance.md)
- [Android libbox integration audit](docs/android-libbox-integration-audit.md)
- [Licensing review gate](docs/licensing-review.md)
- [Legacy CI baseline evidence](docs/ci-baseline.md)
- [Artifact digest manifest](toolchain/artifacts.env)
- [Protocol compatibility matrix and fallback rules](docs/protocol-compatibility.md)
- [Observed Backend and Probe test-profile baseline](docs/test-profile-baseline.md)
- [Legacy behavior inventory](docs/legacy-behavior-inventory.md)
- [Sanitized protocol descriptor fixtures](fixtures/proxy-descriptors.json)
- [Legacy Backend parser identity fixtures](fixtures/legacy-parser-identities.json)
- [sing-box 1.14.9 outbound golden vectors](fixtures/singbox-outbounds-1.14.9.json)
- [Python reference normalizer and renderer](reference/python/gm_engine/singbox.py)
- [Shared Kotlin renderer and Android AAR module](engine-kotlin/engine-android/build.gradle.kts)
- [Android library integration contract](docs/android-library-integration.md)
- [Synthetic Probe result fixture](fixtures/test-result-probe.json)

The initial fixtures are synthetic and contain no production credentials. Contract JSON validation runs in GitHub Actions through [contract-validation.yml](.github/workflows/contract-validation.yml).

## Non-negotiable migration rules

1. Do not remove, overwrite, or silently change existing Backend, Probe, or GoatVPN capabilities.
2. Keep the existing Xray path available during migration and until explicit acceptance of the replacement.
3. Do not change queue cadence, thresholds, verdict semantics, subscription limits, or publication behavior as an incidental effect of changing the core.
4. Keep server sing-box and Android libbox on the exact same upstream version and record source commit/build provenance.
5. Share schemas and test semantics; allow platform-specific lifecycle adapters where required.
6. Treat unsupported or unconvertible input explicitly. Never silently drop a field or protocol.
7. Do not commit credentials, private signing keys, subscription secrets, or device identifiers.
8. Require parity tests and a rollback path before switching any production component.

## Repository map

- `VERSION` — pinned upstream engine candidate.
- `contracts/` — versioned canonical input and output schemas.
- `fixtures/` — sanitized golden-test inputs and synthetic outputs.
- `tests/` — contract validation tests.
- `docs/audit-baseline.md` and `docs/legacy-behavior-inventory.md` — observed legacy architecture and capabilities.
- `docs/architecture.md` — target shared-engine boundaries.
- `docs/migration-plan.md` — phased migration and acceptance gates.

The Python reference normalizer/renderer and protocol golden tests are implemented. The production Backend, Probe and GoatVPN adapters are not wired to this reference implementation yet. They will be added only after the remaining source audit and sing-box/libbox compatibility checks establish safe interfaces.
