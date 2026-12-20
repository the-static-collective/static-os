# Human Terminal — Portable Door 001

Static OS consumes the existing Workbench-owned Living Lexicon without maintaining a second registry. This launcher is a standalone HTML builder, not an installed OS feature or boot proof.

From a local Static OS checkout with the exact Workbench commit already present in a sibling checkout:

```sh
python3 scripts/static-human-terminal.py
```

Open the printed HTML path in your browser. If Workbench is elsewhere, pass `--workbench /path/to/static-workbench`. Use `--out` to choose a new filename. Existing output is never overwritten.

The builder reads only the exact immutable [Workbench source revision](https://github.com/the-static-collective/static-workbench/commit/ae9e50d33faefc70385f2185227514b37ea523dc) using local Git. If the object is missing, obtain the Workbench feature branch separately; the launcher does not fetch from the network.

The resulting page shares the exact command definitions and browser-local execution implementation: inventory, count, hash, duplicates, compare, help and clarification. No API keys, network runtime, shell commands in prompts, automatic deletion, or background processes. Hashing requires a browser that supports Web Crypto on the page's origin. No native OS installation or browser field proof yet.

Source wiki: [Human Terminal command reference](https://github.com/the-static-collective/static-workbench/blob/feature/human-terminal-living-lexicon-20261219/docs/wiki/Home.md).

## Learn the neighborhood — TEACHME v1

This repository now publishes its own [TEACHME descriptor](../TEACHME.json). With CANNON and the participating revisions checked out under a common local parent, invoke its source-owned discovery engine:

```sh
node ~/static/CANNON/scripts/teachme.cjs ~/static static-os
```

The result is a local capability atlas, not an execution or canon grant. Missing descriptors and unavailable checkouts remain visible. See [CANNON USEME](https://github.com/the-static-collective/CANNON/blob/feature/useme-teachme-001/USEME.md) for the standard. No background discovery or duplicate registry is installed. Native contextual menu import is a subsequent adapter step.

## Duplicate books and return

The pinned Workbench source now includes editable extension exclusions, preflight counts/bytes, grouped results, progress/cancellation, and completed receipts. Open a receipt and select today's folder to compare added, missing and changed paths. Imported inventories remain unverified baselines; source file access must be freshly selected. See [Workbench return-loop notes](https://github.com/the-static-collective/static-workbench/blob/ae9e50d33faefc70385f2185227514b37ea523dc/HUMAN-TERMINAL-RETURN.md) and [Workbench PR #129](https://github.com/the-static-collective/static-workbench/pull/129).

This pin is a source integration proposal. Workbench source compilation, five core fixture tests and a minimal DOM simulation passed in V8. The Python builder, real-browser folder selection/Web Crypto, offline opening and cross-repository tests were not run: the host shell failed to initialize. Build/field verification remains open. No duplicate command implementation is introduced.
