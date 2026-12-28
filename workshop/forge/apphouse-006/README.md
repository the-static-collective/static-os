# Static OS 006 — APPHOUSE

**Your tools. One place.** Thirteen app identities from the existing Static family. The device-specific state is not inherited from catalog descriptions.

## Windows and desktop

Unpack the local desktop kit. Double-click OPEN-APPHOUSE.cmd (Python 3 installed), or run python3 apphouse.py on Linux. It opens a private local browser shelf, no account or network needed. Keep the small console running while using it. The same Python implementation is designed for Windows, but physical Windows execution is not claimed by this proof.

- Windowseed 002 and 003: pinned original ToolShed builds, installed at a stable private app origin. Preparing a version does not activate it; explicit install, native rebuild (requires Node v24.24.0), activate and rollback. The actual browser book survives update and rollback.
- GOATnotes: exact main source files at the pinned commit, checked install and dedicated local origin. Notes in an older browser origin are not silently moved; use original backup/import.
- Haunted Toaster and existing desktop applications: explicitly register an already-owned local launcher. Exact selected launcher bytes are checked at registration and again when opening. Dependency closure, arbitrary EXE builds, publisher signature and updating desktop packages are not established. No automatic repository or package executable download.
- HUMKIN Tower: adapted its real Windows active-station registry (prefer station-one, probe local state with its local token). Opens only an already-running loopback Tower, no starting/stopping/altering broadcasts or sending tokens elsewhere. Tested using synthetic local station registration and actual request; no physical user's stream accessed.
- Save my work: choose a native app's own exported file (up to 16 MiB), explicitly retain a hash-checked local copy, then download it exactly. Apphouse does not silently read app storage; native app import remains separate. Large media should use the original app/export or GHoT.

## Static OS

The normal HOME gets an **All my apps** door. Its private Apphouse server inherits the exact existing native ToolShed service via the local session, delegates native Windowseed and First Light/Folder Check/Research prepare and activate operations, and gives GOATnotes its own checked portable origin. It does not duplicate the native ToolShed registry. Native rooms do not support rollback in this release; Windowseed does. Native Workshop and existing HOME doors stay.

Use the checked offline staging overlay only on the exact stopped HOME 004 filesystem or staging tree:

    python apply-home-overlay.py --stopped-home-root /path/to/reviewed-offline-home

The overlay checks parent 004 and replacement hashes, preserves prior platform code, writes only the new platform and HOME files. It does not access user home or change activation. Do not point at a running or personal physical disk. No new ISO required.

## Android

The same exact standalone index.html is the pocket face, compiled using Pocket Forge 001's original native host, SDK and build process. Signed development APK, Android API 26+, zero requested permissions. Its offline catalog supports favorites, search, device-aware availability, native document-door export/import of shelf layout and deliberate web/source doors. It cannot enumerate or install other Android packages, execute PC programs or manage another app's private data. Existing APKs remain separate installs. A phone can open the standalone HTML as a catalog too.

Shelf layout exports contain only known favorite IDs. Neither paths, tokens, identity keys, installations nor work are copied across devices. No external network request is required for browsing or local management; online apps require Internet when deliberately opened. Android device install/native picker and Windows hardware are not verified.

## Reproduction

Use build-face.py for the shared offline HTML. build-portable.py accepts the exact source directory in the Static OS checkout at workshop/windowseed and reproduces the two checked Windowseed artifacts with Node 24.24.0. GOATnote source is an exact small public donor at the catalog pin; no user notes are included. The local source kit includes the checked standalone Windowseed artifacts and its exact rebuild inputs. Android build manifest is android-app.json; place with index.html and feed to original Pocket Forge 001 forge.py, preserving a private signing key. Do not distribute keys with the source.

Run test_apphouse.py for local lifecycle and negative controls. browser-check.py runs headless Chromium against the real local manager, native apps and extracted signed APK asset. guest-proof.py is a fixed disposable QEMU guest witness; do not run it on an occupied home. Proof records distinguish real host browser, native ToolShed, guest HOME, and hardware/Android limitations. Public source contains no actual local registry, private files, note data, APK signer, runtime capsule, or raw logs.

The actual HOME GUI door was opened in a QEMU VM, then the same disk cold-returned exact admitted native First Light and portable GOATnotes. An initial cold probe observed the stale HTML before the new listener was ready; the current HOME code verifies the live Apphouse session with a bounded authenticated ping before rendering its link, and the corrected cold probe passed. The final screenshot came from the actual guest. The disposable proof-init.sh is a test-only kernel-command-line/QEMU-serial-gated runner; it is not part of the normal platform overlay. For cold proof replace its guest-proof.py with guest-cold-proof.py.
