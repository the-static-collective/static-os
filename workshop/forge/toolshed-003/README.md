# STATIC OS 003 — TOOLSHED

First independently built, installed and updated application: Windowseed. The goal is to add a door to HOME without reinstalling or erasing the user's work.

## Boundaries

- A single explicit, source-addressed adapter for Windowseed 002 and 003. The catalog pins the exact donor source commit, each required file, native Node version and the known original HTML output hash. Native build scripts run only after the files are checked. This is not a shell for arbitrary package files or remote package installation.
- The platform service runs as the ordinary HOME user. Builds are placed in a versioned object store; candidate builds do not change the active pointer. Activation requires explicit confirmation and an exact expected prior ID. A formerly activated object can be selected as a rollback. Every served artifact is rechecked; changed bytes are held. The registry is written atomically under a local file lock.
- The application sits at its own constant loopback origin, http://127.0.0.1:18767/, so browser localStorage belongs to the book rather than any particular build directory. The manager is isolated on another loopback origin with an ephemeral session key and explicit operations. Its UI is linked from the HOME entrance. No remote API, network repository, credentials or account needed to perform the declared build.
- The old standalone file-origin Windowseed is not silently merged into the new origin. Export a portable book from the old app and open it in the installed app. No private book data is in packages, build receipts or the source repo.
- The proof's browser control port is enabled only on a QEMU disposable test disk under an explicit proof boot flag. Normal HOME starts Firefox without remote browser control.

## Bootstrap

This is a small platform overlay on the exact HOME 002 corrected build, not a whole new OS ISO. Keep the previous installation intact. From a stopped mounted HOME 002 filesystem or staged build root, use:

    python3 apply-home-overlay.py --stopped-home-root /path/to/offline/root

The script checks the four exact parent files, preserves their originals under the ToolShed platform directory, and refuses a running root or conflicting installation. It is deliberately separate from the user's application lifecycle. Do not point it at a personal machine's live filesystem. The new service starts when HOME starts. Click Build or update an instrument, choose a release, build, review the exact output, activate, then open your book. Reload existing app tabs after activation.

The direct CLI can also inspect/build/activate a pinned release. Book data and Firefox profile are managed by the existing HOME user; the object store contains only program files, receipts and the registry. No system privilege is needed for app builds.

## Witness

The VM specimen first fresh-installs the corrected HOME 002 ISO, boots and cold-returns without its ISO, then adds the small reviewed ToolShed platform overlay to that stopped disposable disk without reformatting. Tests use a fictional book. The guest explicitly builds 002, saves a book and a game through native Windowseed, builds 003, switches the active version under the same origin, checks exact book and garden bytes, adds a new scrap and rolls back to 002 without erasing that newer scrap. Then it reactivates 003 and checks the same state after a real restart. Receipt records distinguish successful runs, holds, and exact source pins.

App-level rollback here is established only for the compatible 002/003 pair. Unsupported apps/versions, source changes, changed installed artifacts, stale selections, and unconfirmed activation are held. No claims about arbitrary synthesis, system-wide dependency solving, hardware compatibility, or production isolation are made.

A repeated boot revealed a stale X11 lock on the formerly persistent /tmp. The overlay now mounts fresh temporary filesystems for /tmp and /run on every boot; the actual user home and installed program registry remain on ext4. The first application upgrade succeeded byte-for-byte, but the browser probe initially tried to call a page-global JS helper from the automation sandbox and was held. The corrected probe uses the native DOM controls and resumes the already existing fictional book instead of recreating it; the receipt names the actual sequence.

For the synthetic full lifecycle test, start with the 3 GiB file-backed disk created by the HOME 002 proof harness, halted. Apply the overlay to its offline filesystem; set static.toolshed.proof=1 only on the existing proof boot entry of that disposable disk (alongside static.home.installed=1 and static.home.proof=1), not on normal HOME. The guest independently checks QEMU and the exact proof serial. Run the VM proof harness against that disposable file, with no NIC. The actual development run performed an offline patch to its generated virtual disk rather than changing the original ISO.

A separate source-only Windowseed capsule can also be generated with make-windowseed-capsule.py. It includes only the exact required input files for 002 and 003, and the declaration for inspection. In an independent directory the trusted ToolShed can rebuild both releases from this capsule without the rest of the original repo; neither an activation nor a book is inherited. Do not treat a capsule-provided catalog as new execution authority.
