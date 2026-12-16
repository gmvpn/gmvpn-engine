# Android library integration

The shared Kotlin renderer is exposed as an Android library module at
`engine-kotlin/engine-android`. Its main source set compiles the exact same
Kotlin source file used by the JVM reference tests; there is no second copy of
the renderer.

## Compatibility

- Android Gradle Plugin: 8.13.2
- Kotlin Android plugin: 2.2.20
- Compile SDK: 35
- Minimum SDK: 24
- Engine target: sing-box 1.14.9

## Build

From the repository root:

```bash
gradle -p engine-kotlin :engine-android:assembleRelease
gradle -p engine-kotlin test
```

The AAR output is produced under
`engine-kotlin/engine-android/build/outputs/aar/`.

## Consumer integration rule

Consumers must pin an immutable GM Engine commit or versioned AAR and record its
SHA-256. Do not consume a moving branch or download a floating artifact during
a production build. Probe and GoatVPN should integrate the same artifact
version, while retaining their separate Xray runtime paths during shadow
validation.

The first consumer integration must be Probe shadow mode only. It must not
change cellular binding, queue leases, result submission, health/download
thresholds, test cadence, or verdict ownership. The shared renderer only
normalizes and validates descriptors; it does not own the core lifecycle.

## Current status

The module is a library build target, not yet consumed by either Android app.
The Android AAR build workflow must pass before publishing or pinning an AAR.
