# CARPSTEM 001 — bounded computational reprogramming

**Disposition:** experimental, local witness supports the finite hypothesis; no owner admission.

## Question and task world cut

Can a specialized native tool carrier reconstruct the generic constructor from retained source components, and use it to produce a differently specialized descendant, twice in succession, without using a retained constructor executable?

Selected source cut: Static OS ARKSEED-004 at [d600b759](https://github.com/the-static-collective/static-os/commit/d600b759c76aa925a48d9f7134838c6f8f58d3ab); CARP SEED 032 at [ec15f607](https://github.com/the-static-collective/carp-seed/commit/ec15f6079f336268bb24d28df5569aaab88bcf23), construct.c blob d5d05a1a4892f8d943a2271d6cad209d3b244e49. The pinned ARKSEED base supplies LOADOUT; the constructor is not reimplemented or vendored. Deeper MOTIF, SofaCarp, OS boot and remote crossing are omitted. Cut is sufficient for the finite host-side trial only.

## Procedure

Stage a trusted local CARP SEED checkout at the exact revision above. Preserve upstream rights and source. From this branch, on a host with Python 3 and a C compiler:

```sh
python3 scripts/carpstem-001.py /path/to/carp-seed/construct.c new-receipt.json
```

No network access is required by the trial. It accepts a single pinned source blob and a fresh receipt path. The existing LOADOUT binding checks declared effects, not an OS sandbox.

1. Compile the initial constructor and specialize to addition.
2. Retain its complete source in three parts (header, vocabulary, emitter) in the specialized carrier, with no generic executable retained. Remove the staged original and dormant-constructor control.
3. Check amputation and altered-component refusal before construction.
4. Reconstitute the constructor from the carrier alone, exercise all nine fixed operations, specialize to less-than, compare generated source to dormant control, and verify the first tool's executable did not change.
5. Transfer the retained parts to the less-than carrier; remove the first carrier and first recovered constructor. Reconstitute again and specialize to Boolean AND.
6. Write a receipt only on success. Temporary artifacts are removed; this experiment does not export a persistent deployable seed.

## Actual local execution — 2026-12-29

The experiment ran in an x86_64 Linux container, Python 3.13.5, GCC 14.2.0 (Debian 14.2.0-19). Direct GitHub access from the container was unavailable. Files retrieved via the GitHub connector were staged locally and checked with git hash-object against the connector's exact blobs before execution. No checkout or CI run is claimed.

| Component | Verified Git blob |
|---|---|
| scripts/carpstem-001.py (commit cdd20cafe87c9c57f939ad7263f34fe04115eee6) | e622d5f60f3368ce2690b4f3fe36ab3da9dffd8b |
| donor construct.c | d5d05a1a4892f8d943a2271d6cad209d3b244e49 |
| LOADOUT bind.py | 5898cc8b9a2c6cb78dc7cb95c03e0a1407b55665 |
| LOADOUT canonical.py | a76d0dfd178efc1bbc1d44c3208faddc365b54c5 |
| LOADOUT fence.py | 095bb9a84e8c703f8633904bc3687d9519eec726 |
| LOADOUT reach.py | 23b7b6e600f49200ef5d91812a1037f285e70c4e |

Observed result: supports. LOADOUT BIND, authority delta none. All nine operation fixtures passed (two inputs each); all three specialized instruments passed their two fixtures. Dormant control produced identical less-than source. Missing vocabulary and changed vocabulary both refused before creating output. First executable unchanged. Additional manual checks: empty effect fence refused; wrong donor blob refused; existing receipt preserved. See [local receipt summary](../experiments/carpstem/001-local-witness.json).

The retained source parts total 1,355 bytes, compared with 16,256 bytes for the compiled dormant constructor on this host. This is a narrow comparison of component bytes and one executable, not overall footprint or a proof of compression; the full original source is still retained, and the C compiler and runtime are external.

## Boundary and next pressure

This is not de novo invention or recovery of missing information. Recovery is exact source reassembly and native compilation, not derivation of the constructor from a specialized binary. The original donor is still accessible to the host, though the recovery function is not given it. No hardware or process isolation, OS boot, source minimization, indefinite inheritance, autonomous propagation, credential transfer or generic OS pluripotency is established.

The next discriminating question is whether independently useful construction modules can be retained instead of a partition of the entire original constructor, with a declared dependency closure that rebuilds the general construction role. A later MoonKarp guest trial could then test the same crossing with no original source mounted and a local effect fence. No promotion authority is granted by this receipt.
