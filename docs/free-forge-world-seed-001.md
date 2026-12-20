# FREE FORGE / WORLD SEED 001 — Resurrection

Status: executable recovery-kernel candidate; not a booted ISO, live federation,
authenticated peer protocol, or complete OS reconstruction.

A world must not depend on the survival of its original forge. Git is the
source-history carrier; Static OS owns local admission and recovery decisions.
GitHub, GitLab, storage buckets, physical media and other nodes are transports,
not authorities.

## Run (Python 3.9+ and Git with bundle/object-format support)

    python3 scripts/static-forge.py capture /path/to/repository /path/to/new-seed --identity static-collective/static-os
    python3 scripts/static-forge.py verify /path/to/new-seed
    python3 scripts/static-forge.py inventory /path/to/seed-a /path/to/seed-b
    python3 scripts/static-forge.py reconstruct /path/to/new-recovery.git /path/to/seed-a /path/to/seed-b

Capture a quiescent full repository; prefer mirror clones. The output directory
must not exist. Transfer both files in each seed together using an independent
carrier (USB, SSH, Neon, R2, or another forge). No credentials or uploads are
performed by this kernel. Treat all recovered private history as private.

Verification checks the exact bundle bytes, declared refs, standalone bundle
prerequisites, restored refs and object integrity in a scratch bare repository.
Reconstruction imports only into a new bare repository, under
refs/witnesses/<bundle-sha256>/..., retaining disagreements and ref absences.
It does not promote a canonical branch, checkout or execute recovered code.
An explicitly reviewed local decision may later create a working branch from
a chosen witness commit using normal Git.

## Scope and boundaries

- Repository identity is an operator declaration, not authenticated ownership.
- SHA-256 verifies bytes against a manifest, not the manifest's authorship.
  A malicious party can replace both; pin the manifest through an independent
  channel before trusting provenance. Peer signatures and key rotation are next.
- An absent ref in one witness is not a proof of global absence or deletion.
- Bundle history is reachable Git objects, not reflogs, uncommitted work,
  GitHub PR metadata, external LFS bytes, submodule contents or package closure.
- Full OS seed must add pinned component commits, independently recoverable
  build inputs, build recipes, dependency manifests, authority boundaries,
  locations, licenses, receipts and known gaps. This slice is only the Git
  history component.
- Local filesystem inputs are explicitly selected by the operator; this is not
  a sandbox for hostile Git repositories or packs. Run untrusted recovery
  in an isolated, resource-limited environment. Failed operations may leave
  partial output; never treat directory existence as verification.
- No automatic merge, push, network discovery, remote execution, privilege
  escalation or inherited authority. GRAFT/reLATTE integration is a proposal,
  not an assertion that a peer protocol already exists.

## Gates

    python3 -m unittest discover -s tests -p 'test_free_forge_world_seed_001.py' -v

Local fixture gate: two independently carried snapshots, original source
removed from its original location, reconstruct both histories and expose
conflicts and missing refs; reject corrupt bundle, forged inventory and shallow
capture; refuse overwriting existing recovery.

Field gate (NOT yet witnessed): independently bootstrapped second machine,
network disconnected from original provider, receive a seed across physical
media or explicitly consented LAN transport; reconstruct source, satisfy
pinned build prerequisites, build and boot an OS descendant, and create an
independently attributable new branch. Record failures and missing material.

Later slices: signed peer inventory and explicit offer/receive/HOLD; storage
adapters with independent read-back receipts; seed-of-seeds dependency closure;
image integration and cold-boot witness. No GitHub account is required to
execute the local recovery kernel after it has been obtained.
