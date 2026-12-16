# Detailed source audit — verified findings

Audit snapshot: 2026-12-16. Source branch inspected: `main` in the repositories listed below. This is a focused audit of migration-critical paths, not yet a line-by-line audit of every UI, database, and scraper module.

## 1. GM Backend — `gmvpn/gmvpn-backend`

### Core selection and execution

- `app/tester.py` defines `ConfigTester`.
- `TEST_CORE` defaults to `xray`; the constructor rejects every value other than `xray`.
- The configured executable is `XRAY_BIN`; its source default is a machine-specific Windows path. CI overrides it with the downloaded runner-temp Xray executable.
- The scheduled workflow explicitly sets `TEST_CORE=xray`.
- The scheduled workflow downloads and verifies the pinned Xray release from `toolchain/xray-version.env`.
- The repository tree also contains a directory named `sing-box-1.14.4-windows-amd64`; the active tester and scheduled workflow inspected here still select Xray. No active sing-box execution path was established in this audit. Treat the bundled directory as a legacy/experimental artifact until its provenance and references are fully traced; do not assume it is a working integration.

### Test behavior observed in source

- Tester worker count defaults to 1 and is bounded to 32; scheduled CI explicitly sets both worker variables to 1.
- Proxy test timeout defaults to 12 seconds at the tester setting level; CI separately configures a 120-second hard process timeout.
- The tester has separate connection, response-header/TTFB, and body-read timeout controls.
- Health testing uses HTTP 204 endpoints and a separate 8 KiB sample.
- Download testing uses a 256 KiB sample and Cloudflare/CacheFly endpoints.
- The tester resolves A and AAAA concurrently and currently prefers an available IPv4 result in its resolver selection path.
- The tester includes process isolation, child-process cleanup, and bounded core-log capture. These lifecycle and timeout guarantees must survive the adapter replacement.
- `UnsupportedCoreProtocolError` is used for valid links that the selected core adapter cannot represent. This distinction must be preserved in the shared error taxonomy.

### Backend orchestration and persistence

- `app/worker.py` owns the scrape/test/publish cycle orchestration.
- `app/probe_queue.py` implements a GitHub Issues-backed queue with queued/claimed labels, claim comments, lease timestamps, claim arbitration, stale-claim recovery, result validation, and deduplication.
- Probe jobs declare required tests `HEALTH` and `SPEED`; issue payloads include a lease duration of 3600 seconds. Queue enqueue defaults to a bounded maximum and the scheduled workflow sets `PROBE_QUEUE_LIMIT=20`.
- `app/publisher.py` owns Telegram publication. It must remain outside the engine repository's execution layer.
- Persistent SQLite is checked out from a separate repository by the scheduled workflow; the engine migration must not change its schema or persistence lifecycle as a side effect.

### CI and scheduling

- `.github/workflows/scheduled-backend.yml` schedules every five minutes and uses a concurrency group with `cancel-in-progress: false`.
- A separate fallback workflow runs on an offset five-minute schedule and calls the primary workflow.
- The primary workflow has a 350-minute job timeout, validates the persistent SQLite database, checks the one-hour cooldown, installs Python dependencies, installs pinned Xray, then runs the scheduled backend.
- It checks out a separate Telegram discovery scraper and the persistent DB repository.
- Current subscription publication configuration includes a limit of 500 and the `gh-pages/subscription.txt` target.
- Secret names are consumed for GitHub data/subscription access and Telegram API/session/proxy credentials. Secret values must never be copied into this repository.

## 2. GM Backend Runner — `gmvpn/gmvpn-backend-runner`

- The inspected repository tree contains only a README and `.github/workflows/connection-smoke-test.yml`.
- It is not the owner of the primary batch scheduler, database, probe queue, or subscription publisher in the inspected architecture.
- Do not move orchestration into the runner as part of the engine integration unless a separate design explicitly approves that change.

## 3. GM Probe — `gmvpn/goatvpn/probe`

### Runtime and core binding

- Probe is an Android application module in the GoatVPN repository, not a separate repository.
- `probe/build.gradle.kts` packages the same `app/libs/libXray.aar` file used by GoatVPN.
- Both Android modules declare `minSdk = 24`; Probe currently declares `versionCode = 1` and `versionName = 0.1.0`.
- The AAR pin file records Xray Core 26.10.31 and libXray tag `goatvpn-speedtest-26.10.31-r1`, including source commit and artifact checksums.
- Probe calls libXray through API version 3 and uses Xray-specific conversion and lifecycle methods.

### Network safety and test behavior

- `CellularNetworkController.kt` verifies the active data subscription and IranCell PLMN `43235`, binds the process to the cellular Network, verifies that binding, and fails closed on network loss. It deliberately does not bind to null on loss because that could restore an unintended default route.
- `ProbeTestRunner.kt` uses a single-thread executor and process-wide lock for core execution.
- Per-config Health+Speed hard timeout is 120 seconds.
- Health uses gstatic and Cloudflare 204 endpoints plus an 8 KiB health download.
- Proxy speed uses a 256 KiB sample; direct control uses 128 KiB and can try CacheFly/Cloudflare.
- Result records retain direct-health state, selected target, speed, bytes, TTFB, and reason.
- If Health does not PASS, Speed is skipped by `ProbeVerdict`; overall verdict is tri-state PASS / FAIL / INCONCLUSIVE.
- A timeout requests cancellation and core shutdown; an unconfirmed native shutdown poisons the process to prevent unsafe reuse.
- Probe's queue/lease and result-submission logic must remain untouched by the first core adapter change.

## 4. GoatVPN — `gmvpn/goatvpn/app`

### Build and core binding

- `app/build.gradle.kts` uses `applicationId = com.goatvpn.app`, `minSdk = 24`, `targetSdk = 35`, `versionCode = 1`, and `versionName = 1.0`.
- The app depends directly on `app/libs/libXray.aar`.
- The Android build workflow downloads a specific libXray AAR release, records its Xray/libXray provenance and checksums, and verifies the pinned artifact before building.
- The current Android workflow builds both app and Probe APKs and runs Probe unit tests. It uploads APK artifacts; the inspected workflow does not configure a persistent release signing key.
- The current native interface is libXray API v3 / `LibXray.invoke`, plus `DialerController` callbacks and service/bridge ownership. A sing-box adapter must provide equivalent lifecycle, cancellation, socket protection, stats, and diagnostics before replacing it.

### Runtime/test architecture

- `GoatVpnService.kt` owns the VPN service and TUN lifecycle.
- `XrayTestService.kt` is a large isolated test service with its own process/core lifecycle, bridge lease, active cancellation hooks, test outcomes, and shutdown verification. It must be decomposed carefully; do not replace the file with a simplistic wrapper.
- `TestCoordinator.kt` serializes and prioritizes test tasks. Existing task priority and preemption rules must remain in the app layer.
- `ConfigTestScheduler.kt` owns Active/Reserve/General scheduling and the independent IPv6 maintenance queue. It currently has a minimum Active speed threshold of 40 KB/s and explicit handling for missing Active, inconclusive outcomes, and Reserve lifecycle.
- `XrayDnsPolicy.kt` sets global `UseIPv4` DNS query strategy and routes TUN DNS to a dedicated DNS outbound.
- `XrayIpFamilyPolicy.kt` currently declares family forcing unsupported and returns outbounds unchanged.
- `IpFamilySelectorService.kt` is a separate low-cost active-config IPv4/IPv6 selector. It measures 16 KiB downloads, uses 8-second connect and 5-second read budgets, and keeps family/cycle gaps. It coordinates switch requests and uses bridge/socket-protection logic. It must remain isolated from the config-selection and General/triple queues.
- The app has separate diagnostics, traffic gate, direct DNS resolver, maintenance worker, health service, and network-path diagnostic components. These are part of the migration surface, not disposable helpers.

## 5. Confirmed migration hazards

1. **Backend already contains an old sing-box binary directory, but its active workflow and tester are Xray-only.** The new engine must not reuse that old artifact without checking provenance, architecture, and version.
2. **The Android modules share one libXray AAR.** Migration must introduce one libbox AAR/binding shared by Probe and GoatVPN, with a single provenance record.
3. **Probe cellular binding is a safety boundary.** Core sockets and any child/helper network traffic must use the verified cellular Network; otherwise Probe could accidentally test through Wi-Fi or another VPN.
4. **Probe and GoatVPN require different Android lifecycles.** Probe uses a dedicated cellular-bound test process; GoatVPN owns a VpnService/TUN and also launches isolated test services.
5. **The app's current IP-family selector is not equivalent to Hiddify fallback.** Measurement, enforcement, DNS policy, per-outbound capability learning, and user-traffic fallback must be designed and tested separately.
6. **Current Android version codes are fixed at 1.** APK update/signing is a separate release-engineering task and should be fixed without coupling it to the core replacement.
7. **Backend workflow schedules and queue semantics are business-critical.** Do not alter the five-minute trigger, fallback schedule, one-hour cooldown, issue lease behavior, SQLite lifecycle, or publication limit as part of engine migration.

## 6. Next audit tasks before implementation

- [ ] Read the complete `app/tester.py` execution path, including process startup, SOCKS readiness, direct-control handling, partial speed acceptance, and all protocol builders.
- [ ] Read every parser normalization field and compare it with the Backend's outbound builder and Android share-link converter.
- [ ] Document SQLite tables and state transitions used by config, test, and Probe queues.
- [ ] Read all Probe queue client, service, secure-store, boot, and crash-log paths.
- [ ] Read all GoatVPN service/bridge/client/maintenance/data classes and the remaining portions of DNS and IPv6 policies.
- [ ] Inventory existing unit tests and add golden vectors before writing the sing-box converter.
- [ ] Verify sing-box 1.14.9 and libbox 1.14.9 source/API compatibility and build toolchains in CI.
- [ ] Run baseline tests/builds on the current Xray branch and preserve the reports.
