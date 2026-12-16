# Existing CI baseline snapshot

This snapshot records the latest relevant successful CI evidence inspected during the initial migration audit. It is not a new run of the legacy repositories.

| Project | Source revision | Run date (UTC) | Verified result |
|---|---|---|---|
| GM Backend | `b989defec4f1f301a9ad2f275d75ff36b800c6ce` | 2026-12-14 | Backend tests workflow passed; 144 unit tests passed in 1.652 s |
| GoatVPN app | `b182d282edb98e3d1ba8fb775ce10bfd089c33f1` | 2026-12-15 | Android debug assembly passed |
| GM Probe | `b182d282edb98e3d1ba8fb775ce10bfd089c33f1` | 2026-12-15 | Probe unit-test task and debug APK assembly passed |
| GM Engine contracts | `1ec9f56baf723e8a09362ea84e9a8e87d84f42f0` | 2026-12-16 | Contract schema and sanitized fixture tests passed |
| GM Engine pinned artifacts | `0e287b233d688e8ea8ee206e757932535a27d78d` | 2026-12-16 | Server release digest/version/revision and Android AAR digest/archive/ABI checks passed |

## Scope limitations

- The Backend baseline is the most recent Backend tests run found in the repository's Actions history at audit time; it predates the current date by two days.
- GoatVPN's latest observed Android CI confirms build and unit-test task success, but the inspected log excerpt did not expose a test count.
- Artifact validation confirms downloaded bytes and packaging, not runtime interoperability.
- No Xray-vs-sing-box shadow comparison has been run.
- No production source repository has been modified by this migration yet.
