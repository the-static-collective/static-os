# Ark → Forge crossing 001

Open Workshop → Forge. Select one of four pinned components, then Recover component.
The tool reads an accessible same-Ark TROJAN CARP GitLab mirror. If missing, update
its assigned slice or attach the disk/network folder with that shard. No remote
fetch, cloud jobs, or publication happens in the Forge operation itself.

- freeforge-005: intact ZIP, verified against GitLab's SHA-256.
- execution-006: intact ZIP with execution.py and its tests, verified against GitLab's SHA-256.
- phoenix-022: recovered CANNON pilot source subtree and original test code.
- carpforge: Android forge 001–004 source tree plus the pinned MOONCARP HTML input.

Recovery uses fixed commit IDs. Extracts go to workshop/forge, not into the mirror.
A separate JSON receipt lists the source commit, archive hash when applicable,
file hashes, and local recovery time. It does not claim the recovered code ran.

After recovering CARPFORGE, enter carpseed or mooncarp to generate an Android
Gradle source project with the original pinned generator and recipe. Cancel
if you only want recovery. Node.js must be installed; edited recovery files
are not executed. The generated source and receipt live under workshop/forge-output.
This is source generation only, not Gradle compilation, APK signing, or device testing.

Local regression suite: 23 passing tests, including fixture ZIP recovery,
digest mismatch, unsafe names, missing mirror, tree recovery, and explicit
Node fixture generation. The original private ZIP internals have not been
executed in this pass. Native Windows GUI and actual mirrored-source field
run remain unverified. FREEFORGE collaboration and restricted execution are
recovered source, not yet integrated runtime services.
