# STATIC Capability Protocol — release specimen v1
Status: experimental. Android is the first adapter, not the protocol's owner.

A capability is not an APK. It is a named offer, with a signed artifact identity, compatible habitat, invocation contract, provider roads, and a local admission decision. Discovery is not trust; verified bytes are not installation; installation is not permission; permission is not invocation.

## Envelope
UTF-8 JSON with schema "static.capability.envelope/v1", publicKey (base64 DER SubjectPublicKeyInfo), payload (base64 exact UTF-8 release JSON), signature (base64 ASN.1 DER ECDSA P-256 SHA-256 signature over EXACT payload bytes). No JSON reserialization before signature verification. Trust fingerprint = SHA-256 of DER public key, lower hex; independently supplied by the operator. The specimen is a single-release register leaf; unsigned discovery may supply multiple leaf addresses but never trust roots. Use limits and strict types. A production successor should adopt audited TUF-style root/targets/snapshot/timestamp, key rotation, expiry, delegation and rollback protection.

Payload fields:
- schema: static.capability.release/v1
- id: stable lower-case dotted capability/organ identifier; label: human display string
- sequence: positive integer monotonically increasing per id and authority
- expires: UTC epoch seconds (strictly future at intake)
- habitat: android (future linux, windows, browser, firmware, service)
- artifact: sha256 (lower hex), bytes (exact length), mediaType, providers (ordered HTTPS URLs; local file is a separate road)
- adapter: for Android, packageName, versionCode, certificateSha256 (leaf signer DER digest)
- offers: list of named capability contracts; specimen supports only launch via android.launch/v1. Others are informational until a compatible adapter exists.

State: DISCOVERED -> VERIFIED OFFER -> VERIFIED ARTIFACT -> LOCAL ADMISSION -> INSTALL REQUEST -> OBSERVED AVAILABLE. REFUSE can occur before fetching. Failed mirrors never override the expected bytes. The host pins one operator-provided fingerprint at intake, requires the signed version to be current, records the sequence floor and authority per id upon verified admission, and rechecks package identity before launch. Different authorities require a future explicit migration protocol. A successful launch only establishes launch, not every declared service.

## Portability
Linux can map artifact identity to a signed deb/flatpak or isolated service; browser to a reviewed origin or sandboxed package; Windows to signed MSIX; firmware to platform-specific signed update plus physical owner consent. A remote service requires authenticated API identity and separate permissions. Each habitat owns execution and authority. No shared executable format, universal privilege, automatic flash, or remote command authority is implied. Share protocol fixtures and conformance tests across adapters rather than duplicating trust rules.

## Inheritance
Source references (not claims of deployment):
- Static OS universal cartridge experiment: https://github.com/the-static-collective/static-os/tree/experiment/genesis-boot-008-universal-cartridge-festival
- GrO Android crossing: https://github.com/the-static-collective/GrO/tree/experiment/gro-android-crossing-002
- HUMKIN native radio: https://github.com/the-static-collective/HUMKIN/tree/fix/android-r2-native-playback-035
- FilePort: https://github.com/the-static-collective/fileport
- Static ID: https://github.com/the-static-collective/staticID
Next adapters: HUMKIN Media3 session, GrO crossing HOLD, FilePort share/open with content URIs and scoped grants. Neon stores catalog observations and signed leaves via an authenticated API, not device-held database credentials. GitHub releases, object storage and local files are interchangeable roads when independently verified. No provider is mandatory.
