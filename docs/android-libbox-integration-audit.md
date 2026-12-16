# Android libbox integration audit

## Artifact validation

The pinned libbox 1.14.9 AAR was downloaded in CI, matched against its recorded SHA-256, and passed ZIP integrity checks. The archive contains classes.jar and native libraries for armeabi-v7a, arm64-v8a, x86, and x86_64. This is packaging validation, not a full Android app integration build.

The pinned sing-box 1.14.9 Linux amd64 binary was also digest-verified, its reported version and source revision were checked, its config checker accepted a minimal local SOCKS configuration, and a runtime smoke test completed a SOCKS5 greeting against the local listener.

## Exact libbox 1.14.9 API findings

The AAR's own classes.jar was inspected with javap in CI (not inferred from a newer source branch). The public Java package is `io.nekohasekai.libbox`.

Verified types and methods include:

- `Libbox.setup(SetupOptions)`, `Libbox.version()`, `Libbox.checkConfig(String)`, `Libbox.parseConfig(String)`, and `Libbox.generateConfigSchema()`.
- Pinned `SetupOptions` exposes base, working, and temp paths; Android stack fix; command-server listen port/secret; debug/log limits; app version/marketing version; crash report source; OOM controls; power reporting; and platform metadata.
- `Libbox.newCommandServer(CommandServerHandler, PlatformInterface)`.
- `CommandServer.start()`, `startOrReloadService(String, OverrideOptions)`, `closeService()`, `close()`, `pause()`, and `wake()`.
- `CommandServerHandler` callbacks for service stop/reload, system proxy state, native crash trigger, debug messages, and SSH agent.
- `PlatformInterface` callbacks for `openTun(TunOptions)`, socket/interface protection, interface enumeration and monitoring, connection-owner lookup, local DNS transport, notifications, shell sessions, Wi-Fi state, and neighbor monitoring.

The exact pinned `PlatformInterface` has a substantially larger surface than a simple core-start function. The full public signatures are emitted in the Pinned artifact validation workflow logs and should be treated as the API reference for this AAR. CI asserts the lifecycle, TUN, setup, config validation, and schema methods to detect unexpected API drift. The exact-version config schema is generated from the downloaded server binary and uploaded as a workflow artifact.

## Important conversion finding

The pinned AAR's `Libbox` class exposes config validation/parsing/schema functions and runtime/service APIs. It does **not** expose the current GoatVPN-specific `convertShareLinksToXrayJson` RPC method. The existing `XrayConfigConverter` therefore cannot be switched to libbox by changing the class import or method name.

GM Engine must supply the missing share-link normalization and sing-box-native configuration generation from the canonical descriptor contract. That conversion must be shared by production connection and test execution, and covered by sanitized fixtures before any production switch.

## Android host integration surface

The SagerNet Android client implementation was also inspected as an integration reference for how to host the binding. Its service architecture uses `CommandServer` and `PlatformInterface`; it establishes the TUN descriptor in `openTun(TunOptions)` and supplies interface monitoring, socket protection, network metadata, notifications, and other platform services.

**Version caveat:** the client implementation inspected for detailed callback behavior is its current development branch, not yet proven to be the exact source snapshot used to build the pinned 1.14.9 AAR. Use the pinned AAR's javap output for exact signatures; use the client source only as architectural guidance.

## GoatVPN impact

A safe GoatVPN adapter cannot be a thin replacement for `LibXray.invoke`. It must account for:
- existing `VpnService` ownership and TUN file descriptor lifetime;
- socket protection and network binding;
- foreground service, notification, and shutdown lifecycle;
- DNS and interface monitoring;
- bridge ownership and existing process boundaries;
- per-app routing and existing package filters;
- service reload, reconnect, cancellation and diagnostics.

The current Xray service must remain available while this new host is developed independently. Do not have both cores establish competing TUNs or bind the same test listener simultaneously.

## Probe impact

Probe uses a local proxy test path and does not need to own the device's system VPN TUN. Its adapter should be a separate no-TUN libbox service/session with a local SOCKS inbound, preserving:
- the existing verified IranCell process binding;
- the process-wide core lock and single-thread executor;
- the per-config hard timeout and active request cancellation;
- verified shutdown or process poisoning;
- Health-before-Speed behavior and existing result upload schema.

The Probe adapter must not change its queue, lease, or report contract in the initial shadow phase.
