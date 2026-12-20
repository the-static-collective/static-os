# Living Ark 3.4 workshop evidence

Adapted actual workspace source from Ark 3.3, verified its repository release
manifest on Static-OS main before changing it. New modules: ark_workshop.py and
workshop_gui.py. Existing backup/sharding/installer/receipt flow is retained.

New capabilities: inventory local and explicitly attached same-ID shard paths,
retain distinct source copies, resolve and export a selected Git commit into
separate prepared source, package source ZIPs, syntax-check/package Python
zipapps, and generate a local starter with initial Git history. Build receipts
pin original source and actual output bytes and flag prepared edits. Runtime
project commands, arbitrary compilers and generated apps are never run by the
workshop. Backend verifies selected repo belongs to its actual inventory.

Tests: python -m unittest test_living_ark test_shards test_distribution
 test_workshop — 19 passed. Four new tests cover full generated-source ->
prepared-source -> built-Python-app -> execution of known fixture -> edited
prepared-source build; unchanged original Git source; same-ID mounted shard
inventory and preparation; unrelated ID rejection; tar traversal/symlink and
metadata collision rejection; and dirty-project preparation rejection. Full
Git preservation, shard and installer/registry tests remain passing.

The fixture-generated app actually ran in the local test. This does not prove
arbitrary user apps, dependencies, native compiler builds or Windows GUI
behavior. Python compile checks passed. No GUI display environment was
available. No user data, external project or cloud database was modified by
workshop tests. No automatic network discovery, peer data transfer, semantic
organization, provider publication, or native C++/Android compiler exists.
Operations use the Ark lock and separate workspace folders.

## Living Ark 3.6 Crossforge evidence

Added `crossforge.py`, `test_crossforge.py`, `CROSSFORGE.md`, and the explicit
Workshop **Cross to Rust** action. The translator uses a local lexer, parser,
portable-profile validator, Rust emitter, atomic output folder and two receipts.
It copies the exact selected JavaScript into the output and emits a Cargo project
without dependencies or a build script. Unknown names and unsupported runtime
features are refused with source positions.

The full regression suite reports 26 passing tests and one skipped test. The
three Crossforge tests cover a function/control-flow/console JavaScript fixture,
output and receipt construction, rejection of unknown runtimes and invalid file
types, and a conditional native Node/Cargo output comparison. Cargo/Rust was not
installed in this build environment, so the native proof test skipped; Node was
available. This means translation behavior is exercised, Python syntax is
verified, and existing Ark regressions pass, but actual Rust compilation remains
an honest field test rather than a completed claim.
