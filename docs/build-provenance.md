# Pinned artifact provenance

## Server binary

- Repository: [SagerNet/sing-box](https://github.com/SagerNet/sing-box)
- Tag: v1.14.9
- Resolved tag commit: `45705f2fd5aaece9b64ee55802b5ec04e658c6a0`
- Artifact: Linux amd64 release archive
- SHA-256: `24cadd90f6907ea0c5786a7dd61a3bfc1aa6b6fd0c4455fcf8737b57f6018f33`

## Android binding

- Repository: [singbox-android/libbox](https://github.com/singbox-android/libbox)
- Tag: 1.14.9
- Resolved tag commit: `83e377f561a1f2deeeab3e25be5b05aefcc58c57`
- Artifact: `libbox.aar`
- SHA-256: `762fc56f5be9664cdd7783ce9296d2452c74d4cb3619f93abf3801f4b091dbac`

The Android AAR is distributed as a GitHub Release asset because it exceeds GitHub's single-file repository limit. The repository build script downloads the version-matched release asset. Pin both the tag/commit and the release asset digest; do not rely on a floating Maven version or an unchecked download.

## Validation scope

The artifact-validation workflow downloads both exact release assets, verifies their SHA-256 digests, checks the server binary reports the pinned version, and checks the AAR archive structure. This validates artifact identity and packaging only. It does **not** prove that GM's Android integration compiles, that every protocol/feature is supported, or that runtime behavior matches Xray.

## Reproducibility caveat

The server archive is an upstream release binary, not a local reproducible source build. The Android AAR is a separately published binary artifact from the pinned libbox repository. Before production cutover, preserve these release digests and complete API/ABI, license, dependency, and device-runtime validation.
