LIVING ARK 3.6 — JavaScript → Rust Crossforge, forge bridge, distributed Ark

RUN NOW
Extract the full folder, close older Ark windows after their run finishes,
and run Start-Living-Ark-3.6.cmd. Choose the existing archive, then Update Ark.
GitLab now overrides the broken per-user credential helper FOR THIS COMMAND
with 'glab auth git-credential' from PATH. It does not embed an apostrophe-
containing Windows profile path in shell code or change global Git config.
Check connections should continue to show your authenticated GitLab account.

INSTALL ONCE
Run Install-Living-Ark.cmd from this folder. It uses your existing gh login
to resolve Static-OS main to one commit, reads that commit's release manifest,
checks file digests, and stages a version under:
  %LOCALAPPDATA%\Static-OS\Living-Ark\versions\<version>-<commit>
Open %LOCALAPPDATA%\Static-OS\Living-Ark\Start-Living-Ark.cmd thereafter.
Previous versions are kept. The app and archive are separate directories.
Dependencies remain Python 3 with tkinter, Git, gh, glab; installer does not
install packages or run repository install hooks. Launch files use python/py.
If using a custom --root installation, continue to pass that --root manually.

UPDATE / INFORMATION
App / updates shows versioned operating information in ABOUT.json.
Install repository update resolves and downloads one consistent commit into
another version directory. Restart from the installed launcher to switch.
The running app and its archive are not overwritten during the download.
The repository is the source of trusted app releases; file digests check
transfer consistency. They do not authenticate an independently compromised
repository. Operating information is displayed text, not executable commands.
To return to an older version, open its ark_gui.py from the retained version
folder. current.json records the previous installed directory.

SLICES / SHARED IDENTITY
Default slice 1/1 updates all. For multiple machines: export a passport;
choose a NEW archive folder on the second machine and Join / import BEFORE
its first update or Coverage action; choose 1/2 on one machine and 2/2 on the
other. Each authenticates locally. Exchange updated passports for per-source
coverage. Slices are deterministic by repository identity, not byte-balanced.
A second machine can keep the same slice for redundancy. No background sync.
Every archive has a shared Ark ID; every computer has its own node UUID.

PRIVATE DATABASE RECEIPTS (OPTIONAL)
Each completed run queues a summary under archive/.ark/outbox. It includes
Ark ID, node ID, time, slice, provider outcomes and counts. It excludes repo
names, file paths, account names, errors and credentials. The local detailed
CSV/JSON and passport remain on the computer. The source repository is public;
operational receipts are NOT committed to it.

The living_ark.run_receipts table is provisioned in the existing private Neon
Memento database. Configure psql on each computer and a PostgreSQL connection
service named ark_receipts, using the actual Neon host/database/role. Store
passwords in the local PostgreSQL password file, never the app or repository.
Then set ARK_RECEIPT_SERVICE=ark_receipts in the user environment and restart
Ark. Completed backups automatically try the outbox. App / updates -> Sync
private receipts retries queued runs and shows the latest report per node.
No connection is bundled; missing database access leaves backups usable.
The role needs USAGE on living_ark, INSERT/SELECT on living_ark.run_receipts.
Windows service file: %APPDATA%\postgresql\.pg_service.conf
Example (fill placeholders locally):
  [ark_receipts]
  host=<Neon hostname>
  dbname=memento
  user=<authorized database role>
  sslmode=verify-full
A separate password file and installed trusted CA may be needed for psql.
Use registry.sql to provision the same schema on another authorized database.

SCOPE
GitHub/GitLab source Git only. Neon/Supabase data dumps and Cloudflare object
backups are future adapters. LFS, issues, wikis, separate submodule repos and
CI artifacts are not included. The database ledger stores node reports, not
proof of restore or complete per-source coverage. Passport exchange retains
per-source observations. Extract Books/Replicate Ark remain outside this app.
26 tests pass locally (one Rust-native proof test skips when Cargo is absent);
native Windows, real database client sync, and the Cargo proof need field testing.

WORKSHOP — PRESERVE, GATHER, PREPARE, BUILD, MAKE
Open Workshop from the main window. Gather lists existing Git mirrors and
local workshop projects. Add shard folder registers an accessible USB/mounted
archive with the same Ark ID. Peer passport reports alone do not contain data.
Select a source copy and Prepare source. Choose HEAD, branch, tag, or commit.
It exports a pinned source revision into workshop/prepared in this archive.
Build source-zip for a source package, or python-zipapp for a Python app whose
source root has __main__.py. See WORKSHOP.md. No external compiler is invoked.
New project creates a small working Python app with an initial local Git
commit, ready to select, prepare and build. No remote project is created.

FORGE: Open Workshop / Forge. Recover a pinned component from TROJAN CARP.
CARPFORGE can explicitly generate one of two Android source projects using Node.js.
No APK build, CI, cloud upload or automatic execution of recovered packages.

CROSSFORGE: Open Workshop / Cross to Rust and choose a portable JavaScript file.
Translate-only creates a dependency-free Cargo project without executing code.
Native proof additionally builds offline, runs both versions locally, and compares
their output. Unsupported JavaScript stops with a line/column error. See
CROSSFORGE.md for the exact supported profile and receipt meaning.
