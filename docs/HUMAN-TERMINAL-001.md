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
