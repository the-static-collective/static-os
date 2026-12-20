# The workshop loop

Preserve a source in Ark -> gather accessible copies -> choose origin/revision
-> prepare a separate working copy -> build an artifact -> make a new local
project -> keep its history and repeat.

Open **Workshop**. The action bar is deliberately small:

| Action | What happens |
| --- | --- |
| Gather | Lists Git mirrors and workshop Git projects on registered accessible shards |
| Add shard folder | Registers a local/USB/mounted archive with the same Ark identity |
| Prepare source | Resolves the chosen ref to a commit and exports it into workshop/prepared |
| Build | Makes a source ZIP or Python app archive and writes a build receipt |
| New project | Creates a small Python starter with an initial local Git commit |
| Forge | Recovers a fixed, receipt-bearing forge component from an accessible shard |
| Cross to Rust | Translates portable JavaScript into a dependency-free Rust Cargo project |

Choose an existing source row, then **Prepare source**. HEAD is convenient;
a named branch, tag or exact commit may be better when the mirror retains
many versions. Source HEAD may be historical; the workshop does not infer
which version is latest upstream. Source and mirror paths remain visible.

**source-zip** packages the prepared files without running their code.
**python-zipapp** requires __main__.py at the prepared root, checks Python
syntax, and produces a .pyz runnable with `py -3 path\to\app.pyz` on Windows
or `python3 path/to/app.pyz` elsewhere. It does not install dependencies, verify
imports, test arbitrary apps, cross-compile, or create a native executable.
Run an application separately when you choose to do so.

Prepared source can be edited independently. Build receipts include original
commit ID, actual packaged-file hashes, artifact digest, and whether prepared
files changed. The build receipt stays beside its artifact, under
workshop/artifacts. It is a local record and isn't uploaded to the run-summary
database automatically. File hashes describe included bytes; they are not a
claim that the resulting program behaves correctly.

New project creates workshop/projects/<name> with an initial local Git history.
Select it after Gather, prepare HEAD and build python-zipapp to get a first
working artifact. Edit the working project and commit before preparing its next
revision; dirty projects are refused to keep commit attribution accurate.
This local history is on this disk. Publish it through your normal Git tools
or copy its containing archive to obtain another independent copy. Creating
it does not silently publish, admit it to provider discovery, or replicate it.

The inventory preserves distinct copies of the same origin. It never combines
Git objects from unrelated copies or flattens their commit histories. Sources
stay where they are until a selected revision is exported. Attached peers may
be offline; their unavailability is shown. Passport metadata and accessible
source data are separate inputs.

Git archive export rules apply, including export-ignore. Symlinks, special
files, submodules, LFS pointers and unsafe/nonportable paths are refused by
this first preparation recipe. They need explicit materialization recipes.
Preparation is bounded to 50,000 archive members and 2 GiB of file data.
Existing backup locks are honored. Operations run in a worker thread; the
window stays responsive, but closing waits for an operation to finish.

Future compiler recipes should state target platform, exact source commits,
dependency/toolchain inputs, build command, and verification. The current
workshop does not execute commands found in READMEs, notes, or passports.

Crossforge is the first compiler crossing. Translate-only does not execute the
selected program. Native proof is a separate explicit choice: it uses Cargo in
offline mode, then runs the accepted portable JavaScript with Node and the
generated native program, with timeouts, and compares normalized stdout. See
CROSSFORGE.md for the supported language profile and limitations.
