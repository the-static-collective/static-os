# CarpCrater 002 · Offline tool workshop

Use [the standalone file](../carpcrater/CarpCrater-002.html). On GitHub choose **Download raw file**, then open the saved HTML in a browser with JavaScript enabled. All workshop code and examples travel inside it.

## Try the two-generation experiment

1. Choose **Try a longer job**, then **Find a tool**. The starter shelf has no match for the playlist task within three blocks.
2. Choose **Reset example**, then **Find a tool**. The first task turns audio paths into track titles and drops artwork. Inspect the proposed order and try different input. Choose **Keep on shelf**.
3. Choose **Save workshop**. Open the newly downloaded HTML to start another session with that tool. The original file stays unchanged.
4. Choose **Try a longer job**, then **Find a tool**. The saved tool now counts as one block. Lowercasing and replacing spaces can finish the job. Try a path like `Album/Moon Tune.flac` and expect `moon_tune`.
5. **Keep on shelf** retains the new tool for this session. **Save workshop** again for the next session. **Python tool** exports just the selected program. **Ark recipe** exports portable data that can also be reopened with **Open recipe**.

Each retained tool includes both examples. Use sample data that can travel with it. The trial text stays out of the exports. A shelf download starts with the default reasoning case. To keep a diagnostic session, use **Reason → Save receipt** separately. **Build & save** exports diagnostic cases and case programs with an empty shelf.

## How it chooses

The search combines 11 fixed text operations and up to eight retained tools in increasing order of block count. It tries at most three blocks and twelve expanded operations. Each candidate must match the first pair and replay the second pair exactly. The second pair participates in selection, so both pairs are examples, not an independent accuracy measure. A match establishes only those examples. Different matching orders can behave differently on new inputs.

When two to 32 routes match, the browser uses the MOTIF planner over their predictions on a few fixed inputs. If a question separates them, it proposes the one with most information gain. An answer filters the current options. Try sorting and reversing two different pairs of descending lines to see why an extra question helps. With no match the tool reports a gap. It never invents a step or evaluates imported code.

ASCII case conversion, UTF-16 ordering and LF line endings match the Python runner. Empty lines count. Examples allow 2 KiB per field. Trial input accepts 64 KiB. The operations transform text and leave referenced files untouched.

## Build a native Living Ark project

From a Static OS checkout with Git and Python 3.10 or newer, use an existing recipe and a fresh output directory. Use `python3` where needed.

```sh
python scripts/static-carpcrater.py carpcrater/example.json MyFirstTool
```

Replace the example with the path to a downloaded recipe. The command rechecks the two examples, binds the fixed local build effects with LOADOUT, creates a new Living Ark project, commits the generated source locally, prepares that commit, and builds a Python zipapp. It compares the commit, source and artifact digests and replays both examples through the packaged program. The new directory includes the following.

- `verified.json` records the tested output path, artifact digest, local commit, gate and examples. Only a completed replay creates this receipt.
- `workshop/projects/carp-tool` is editable local Git source.
- `workshop/artifacts` holds a directly runnable Python app and Ark's build receipt. Ark records packaging. The later replay is recorded separately.

Run the printed app path with Python and `--test`, or supply UTF-8 text on stdin. A failure may leave a partial directory for inspection. Existing destinations are refused. This tool never fetches packages or pushes changes. Git and the local interpreter are trusted. The effect check covers declared operations and does not provide OS isolation.

## Rebuild and verify

```sh
python carpcrater/build.py
python carpcrater/test_offline.py
python tests/test_carpcrater_002.py
```

Rebuilding replaces the generated HTML in this checkout. Tests use Python and Node 22+ for cross-runtime comparisons and Git for actual Living Ark packaging. The Node harness simulates document calls. The Chrome smoke test, when available, exercises the interface separately. No training service or local model is required.

## Sources

The browser builder extends CarpCrater 001. Local project snapshots preserve disconnected builds.

- [LOADOUT](https://github.com/the-static-collective/LOADOUT/tree/c0af9aed6d2f55ca7a2790ec1d180ecc69ee5fc7/src/loadout) supplies bind, canonical, fence and reach. The build used main at this revision, verified through `.live/current-organ.json` and `skills/loadout/SKILL.md`, without fallback.
- [JAR-VIS's MOTIF spine](https://github.com/the-static-collective/JAR-VIS/blob/989ce05506007e5ec268d823c7cac66ba01c1471/integrations/motif-spine/reason_spine.py) supplies the Python planner. Its browser counterpart is a port. The standalone diagnostic Python export joins the pinned functions into one file.
- [Living Ark workshop](../living-ark/ark_workshop.py) supplies project creation, preparation and zipapp packaging directly from the checkout. The original Ark release is unchanged.

These snapshots are pinned for offline use. The integration is a source-tree tool. It does not change an installed system, boot image or existing archive.

## Keep the example that catches the wrong answer

Two teaching examples can fit more than one route. In **Try it**, open **Pin a regression check**, enter what the *new input* should produce, and pin it. A mismatch shows expected and actual output and blocks keeping or exporting that route. Try another route without changing the check. Save the checks to replay them next time; the checks are separate from recipes and aren't stored in the shelf, Python export, or saved workshop.

For a concrete case, sorting and reversing both turn `b / a` into `a / b` and `z / x` into `x / z`. The checked-in example uses three filenames in a different order to catch the reverse route. The browser and Ark tests use the same independently written check file:

```sh
python scripts/static-carpcrater.py carpcrater/fixtures/order-recipe.json sort-inventory --checks carpcrater/fixtures/order-checks.json
```

A failed check stops the build before it creates the output folder. A passing build also replays the checks through the packaged app and names them in `verified.json`. Passing these examples is evidence for those inputs, not a guarantee for all inputs. No network connection is needed. Check files contain the input and expected output in plain text.
