# CARPSTEM 002 — Living Tissue

**Disposition:** finite local native witness; no promotion/authority grant.

001 reconstructed the same original 1,355-byte C constructor by joining dormant source pieces. 002 recovers a **bounded construction capability** without retaining that source or binary in a specialized carrier. Each surviving organ performs useful work, independently, as a small stdin/stdout program.

| Organ | Standalone work |
|---|---|
| grammar.py | Type-check bounded stack expressions, reject unknown/ill-typed vocabulary and output a typed plan. |
| interpreter.py | Evaluate a typed plan against concrete inputs, independently checking types, arity, ranges and stack shape. |
| fabricator.py | Emit standalone native C from a typed plan using fixed templates, not imported code. It independently checks stack shape and types. |

The nine primitive names and signatures and C emission approach are adapted from CARP SEED 032 `construct.c` at commit ec15f6079f336268bb24d28df5569aaab88bcf23 / blob d5d05a1a4892f8d943a2271d6cad209d3b244e49. The grammar, bounded composition, interpreter and fabricator split are newly authored adaptations, not an unchanged native donor implementation. Actual original donor was independently compiled and run as baseline for all nine primitive operations. Actual pinned Static OS LOADOUT is invoked for the local effect fence; this is not a sandbox or cryptographic authorization.

## Trial

From this branch, with Python 3 and C compiler on PATH, provide the exact trusted CARP SEED source for **baseline comparison only**:

    python3 scripts/carpstem-002.py /trusted/carp-seed/construct.c fresh-receipt.json

No original source or constructor executable is copied into the carriers. The harness stages a local donor, verifies Git blob, checks nine original operations, then removes the staged donor/executable before the first specialization. The original external donor is still accessible to the host; no claim of isolated execution or forgotten information.

1. Generate native ADD and run input/output truth checks.
2. During specialized life, separately run grammar refusal, interpreter-only less-than, and native emitter-only less-than. Three separate organ subprocesses with explicit contracts.
3. Recover from first carrier's tissue and specialize to **(a+b)*a−2**. The original monolithic constructor only accepts a single primitive; this is an unseen bounded composition. For inputs 4,7, expected 42, Python interpreter 42, native 42. Other fixtures 8 and −4.
4. Remove the previous carrier; recover from the second and generate **a<b OR a==b**. True, false, true on three fixtures.
5. Recover all nine primitive capabilities from the third carrier; compare fixed expectations and actual interpreter/native outputs.

Negative controls: missing each organ, corrupted organ, changed manifest, unknown executable token, token resource budget, arithmetic overflow in interpreter and native outputs, denied LOADOUT effect fence, wrong original donor, preservation of an existing receipt; first native executable unchanged. No arbitrary source code accepted in any imported program. Independent expected values in harness are not produced by the grammar or fabricator.

Observed local evidence: `experiments/carpstem/002-local-witness.json`. Trial is host-side, not isolated. An attempted bubblewrap network namespace was refused by the host (HOLD for guest isolation); no workaround or OS boot claim. Source and code identity, actual C compile/execution, and program functionality are distinct from general computation or biological pluripotency.

## Portable differentiation

The three organ files and manifest are a standalone transferable working tissue package. Retain the manifest SHA-256 separately as a trusted identity reference. The general-purpose runner is a fixed orchestrator supplied by Static OS, not the dormant original constructor; it contains no C emission templates.

    python3 scripts/carpstem-differentiate.py carpstem/tissue <trusted-manifest-sha256> experiments/carpstem/002-example-request.json fresh-output \
      --allow-effect LOCAL_READ --allow-effect LOCAL_COMPUTE --allow-effect CREATE_LOCAL_ARTIFACT --allow-effect COMPILE_SEED

This runner requires Static OS's existing LOADOUT and host Python/C compiler, checks the tissue against the separately provided manifest pin, executes the three organs, compares against at least two independent examples, builds into a staging directory, and emits a fresh native artifact and inherited tissue with receipt. It does not take the original constructor source. The provided sample computes max(a,b)*2. Both that sample and a second descendant deriving min(a,b)−b were actually compiled and executed through this runner. Future callers must supply their own effect admission and examples; an inherited seed confers none.

No host paths, credentials, private archive material, model weights, or native binaries are committed. The tissue is larger than the original donor; no size reduction claimed. Runtime, compiler, harness, and manifest pin remain external dependencies. No runtime autodeployment, arbitrary synthesis, self-modifying code, unbounded propagation, or independently functioning OS seed claimed.

## Next discriminating step

Run the exact carrier-only CLI inside a cold offline MoonKarp guest with no donor tree or original tool mounted. Then remove the external orchestration dependency by demonstrating an ordinary installed orchestrator that discovers the same task-capability closure at restart. Later: choose useful organs from different existing specialized applications, reconcile versioned contracts, and recover a genuinely new family of capabilities. Preserve the original 001 witness and do not confuse successful source assembly with real rejuvenation.
