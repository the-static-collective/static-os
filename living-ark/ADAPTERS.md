# Extending Ark without making the window complicated

Existing shared unit: source ID -> local copy -> dated receipt. Every provider
adapter should emit that same shape so slice assignment and coverage can be
reused. Today's implementation handles Git repositories only; the observations
schema's remote_refs field is specific to Git and must be extended/versioned
before object stores or databases can count as verified copies.

| Candidate | Backup unit | Verification required before saying copied |
| --- | --- | --- |
| Neon | One selected PostgreSQL database snapshot | Valid dump + isolated restore trial, roles/extensions/config inventory |
| Supabase | PostgreSQL dump, storage objects, functions and project configuration as separate units | Restore trial plus complete object inventory and content checks |
| Cloudflare | R2 bucket/prefix objects, D1 exports, Worker source/config as separate units | Paginated inventory, successful exports, content comparison and restore checks |
| Local files | Explicit directory collection | Stable inventory and copied-file comparison |

Database snapshots should be internally consistent independent units. Splitting
random database rows across computers is not a recovery plan. Bucket prefixes
or individual immutable objects can be sliced more finely than repositories.
Some provider secrets cannot be exported later; back them up separately through
explicit local configuration. No cloud credential should cross in a passport.

A future catalog can advertise adapter, source identity, snapshot identity,
expected bytes, source coverage and restore state. Only implemented providers
should appear as backup actions. A second copy and periodic restore verification
are useful measures of recovery, beyond counting files on disk.

The next narrow implementation would be ONE selected database dump plus a
restore fixture, or ONE selected R2 prefix with a paginated object manifest.
It needs an actual locally authorized provider connection and storage target.
