# GENESIS MOBILE 001 — Static capability habitat

**Living branch:** See [LIVING-001.md](LIVING-001.md) for the new default flow, build order and separate app IDs. The following is the historical laboratory flow; this branch's APK includes a bundled test.
Experimental Android host and portable release contract. No existing organ or main branch is changed. Java/platform UI avoids runtime framework dependencies; Android 8+ (API 26), Android 11 is the initial field target.

## First field trial
1. Build both debug APKs with JDK 17, Gradle 8.9, Android SDK 35: `cd mobile && gradle :host:assembleDebug :probe:assembleDebug`.
2. Run `python3 tools/make_probe.py probe/build/outputs/apk/debug/probe-debug.apk /path/to/sdk/build-tools/35.0.0/apksigner /tmp/mobile-proof`. The script creates a disposable test signing key outside the output, signed envelope, APK copy and fingerprint. Never use the test key as production authority.
3. Copy host APK, envelope.json, probe.apk and fingerprint.txt to phone. Install host through Android's installer. Open host and enter the independently checked fingerprint from the build output. Import envelope; verify details; choose local APK; inspect verification; explicitly request install. Allow Android's per-source install permission only if desired; repeat install request after granting. Confirm OS prompt.
4. Return to host; refresh. Probe tab becomes launchable only if installed package, version and signer match the admitted release. Launch probe; host was not rebuilt.
5. Try modified envelope, wrong fingerprint, modified APK, mismatched signer, and declining the OS prompt. None may cause verified availability. For road replacement, create a new test envelope with two HTTPS mirrors (or supply local APK after a failed remote retrieval); same digest must verify. See protocol for boundaries.
6. Preserve actual device model, Android version, artifact hashes and observed results. Debug signing keys may change between builds; uninstall only a disposable test app if required, not a real organ.

## Scope
HUMKIN, GrO and FilePort are source discovery entries, not certified packages. No existing app install, private credential, background updater, dynamic code loading or direct Neon connection. User chooses every import/install. The probe is the initial independently installed organ; native media/session and FilePort adapters are subsequent proofs. Native host UI currently launches companion Activity rather than embedding it. Local ledger uses app-private preferences; clearing app data loses its admissions and rollback floor. No production key rotation, multi-user auth, signed full index, or protected registry is implemented. Do not distribute as production.
