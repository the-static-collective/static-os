# Human Terminal — Portable Door 001

Static OS consumes the existing Workbench-owned Living Lexicon without maintaining a second registry. This launcher is a standalone HTML builder, not an installed OS feature or boot proof.

From a local Static OS checkout with the exact Workbench commit already present in a sibling checkout:

```sh
python3 scripts/static-human-terminal.py
```

Open the printed HTML path in your browser. If Workbench is elsewhere, pass `--workbench /path/to/static-workbench`. Use `--out` to choose a new filename. Existing output is never overwritten.

The builder reads only the exact immutable [Workbench source revision](https://github.com/the-static-collective/static-workbench/commit/256f9e796a55cf0b5018f1f05c2c0e0d1f8d6fcf) using local Git. If the object is missing, obtain the Workbench feature branch separately; the launcher does not fetch from the network.

The resulting page shares the exact command definitions and browser-local execution implementation: inventory, count, hash, duplicates, compare, help and clarification. No API keys, network runtime, shell commands in prompts, automatic deletion, or background processes. Hashing requires a browser that supports Web Crypto on the page's origin. No native OS installation or browser field proof yet.

Source wiki: [Human Terminal command reference](https://github.com/the-static-collective/static-workbench/blob/feature/human-terminal-living-lexicon-20261219/docs/wiki/Home.md).

## Learn the neighborhood — TEACHME v1

This repository now publishes its own [TEACHME descriptor](../TEACHME.json). With CANNON and the participating revisions checked out under a common local parent, invoke its source-owned discovery engine:

```sh
node ~/static/CANNON/scripts/teachme.cjs ~/static static-os
```

The result is a local capability atlas, not an execution or canon grant. Missing descriptors and unavailable checkouts remain visible. See [CANNON USEME](https://github.com/the-static-collective/CANNON/blob/feature/useme-teachme-001/USEME.md) for the standard. No background discovery or duplicate registry is installed. Native contextual menu import is a subsequent adapter step.
