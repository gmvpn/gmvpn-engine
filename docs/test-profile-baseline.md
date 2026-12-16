# Legacy test-profile baseline (observed source values)

These values are transcribed from the inspected Backend tester and Probe runner. They are baselines for parity tests, not a proposal to make the products use identical policies.

## Backend ConfigTester

- Health endpoints: gstatic generate_204, then Cloudflare generate_204.
- Health body sample: 8 KiB from Cloudflare; a CacheFly fallback URL is configured.
- Proxy download sample: 256 KiB from Cloudflare; CacheFly is the second target.
- Download connect timeout: 5 s.
- Download TTFB/header timeout: 5 s.
- Download body read inactivity timeout: 5 s.
- General tester timeout default: 12 s.
- Core check timeout default: 30 s (minimum 10 s).
- Core startup timeout default: 30 s (minimum 5 s).
- Hard per-config process timeout default: 120 s.
- Throughput partial-speed window: 5 s.
- Worker setting: 1 by default, bounded to 1–32.
- Direct network monitoring checks both 204 endpoints; loss of direct connectivity cancels rather than records a proxy failure.
- Speed is PASS only when the complete 256 KiB target is transferred; the tester explicitly has no minimum throughput threshold. The 40 KB/s publication eligibility gate is applied later in the Probe/Backend publication path, not by this byte-completion verdict.
- Backend TEST_CORE currently rejects anything other than xray.

## Probe runner

- Health endpoints: gstatic generate_204 and Cloudflare generate_204.
- Health body sample: 8 KiB from Cloudflare.
- Proxy download sample: 256 KiB from Cloudflare.
- Direct control download sample: 128 KiB.
- Health connect timeout: 3 s.
- General connect timeout: 5 s.
- Response timeout: 5 s.
- Transfer timeout: 5 s.
- Hard Health+Speed per-config timeout: 120 s.
- Health must PASS before Speed runs; otherwise Speed is SKIPPED.
- Result verdict is tri-state: PASS / FAIL / INCONCLUSIVE.
- The process must remain bound to the verified cellular network; binding readiness is checked before network operations.
- Probe speed PASS is based on reading the full target byte count; the decimal KB/s measurement is stored separately. The downstream 40 KB/s subscription gate is not the ProbeSpeedPolicy pass criterion.
- A process-wide lock and single-thread core executor serialize core execution. Unverified native shutdown poisons the process.

## Comparability warning

Although Backend and Probe both use an 8 KiB health sample and a 256 KiB proxy download target, their request lifecycle, timeout composition, routing guarantees, direct-control tests, result structures, and acceptance policies are not identical. A shared engine must expose explicit profiles and preserve these differences.

The GoatVPN Active, Reserve, General, Triple, Manual, and IP-family jobs are separate orchestration profiles. Their scheduling cadence and thresholds must remain outside the core adapter and be audited before mapping them to this contract.

## Semantic inconsistency found in Backend

In the inspected Backend source, when both HTTPS 204 health endpoints fail while direct internet is confirmed online, the returned machine field is `status="fail"`, but the accompanying details string says `INCONCLUSIVE`. The same mismatch appears when the separate 8 KiB health transfer fails. This must be reconciled with the intended tri-state contract and covered by tests before the shared adapter maps Backend results. Do not copy the human-readable detail string or the machine status in isolation.
