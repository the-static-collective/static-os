# Living Ark 3.3 evidence

User receipt living-ark-20261220T135447640330Z.json: GitHub 121/121 OK,
GitLab API discovery authenticated successfully; GitLab Git access failed with
shell 'unexpected EOF' in the helper command embedding an apostrophe-bearing
Windows user path. New override invokes glab through PATH, preserving local
authentication while avoiding the malformed stored helper path. No credentials
are copied, printed or committed. Test reproduces a malformed apostrophe-path
helper and succeeds through the new argument list using a fixture credential.

Static-OS repository main observed at commit
2833ee03e26a4492138d2167f2102c674bf91970. Tree has Forage/Glean implementation,
no existing Ark or installer on main. Added source under living-ark/ without
editing those implementations or creating CI jobs. Prior local 3.2 source was
adapted. Native Windows full GitLab backup remains unconfirmed.

Added pinned side-by-side installer, versioned ABOUT information, a private
receipt outbox and optional psql PostgreSQL service writer. Shared summaries
have Ark/node/time/slice and outcome counts; no repository names or local
paths. Insert uses deterministic IDs and ON CONFLICT DO NOTHING. Offline/error
leaves queued receipts. Registry table provisioned on authorized existing Neon
Memento database, separate living_ark schema. Native-client credential setup is
not available on the user's machine; end-to-end app-to-Neon sync is unverified.

15 local tests pass: inherited mirror/shard tests plus malformed helper path,
pinned installer integrity, failed install leaving prior selection untouched,
invalid release path rejection, local outbox retry/dedup and sensitive-field
omission. psql calls mocked. Dependency installation, live update download and
native Windows GUI tests are pending. Existing GitHub backup success is user
receipt evidence; do not extrapolate to GitLab success or shared receipt sync.
