# STATIC WORKSHOP: source home 041

Static Workshop is the forge. Static OS is the bootable habitat and can carry the forge and exact source for subsequent local construction.

* **offline/**: first-party Offline Workshop 041 runtime/launchers and browser interfaces. A separate small local runtime supplement is needed before launch; it is deliberately not published in Git.
* **windowseed/**: Windowseed 003 standalone HTML and editable source. Open WINDOWSEED.html directly, or rebuild using Node with `node build.mjs`.
* **forge/**: local exact source staging, native Genesis and MoonKarp source pins, and an installable live-image candidate recipe.

## Start Workshop

Clone this branch; download the separately supplied `Workshop-041-local-runtime.zip` to your computer. From the repository root:

```sh
python workshop/forge/restore-checks.py PATH_TO_LOCAL_RUNTIME_ZIP workshop/offline
cd workshop/offline
python workshop.py --furnished
```

Use `--first-light` for photography. Pillow is needed for First Light; native Node instruments may require Node 24. Windows CMD launchers are available. The separate local runtime pack restores exact reviewed assets without overwriting conflicting files. Do not commit it to a public repository.

## Workshop builds Static OS

Once, fetch the exact original native branch commit objects into your checkout:

```sh
git fetch origin 3a694c3cc1ffc38386aa4d503b686636412ab235 1f41c919211b42b0549be8680b0aecb648943ba1
python3 workshop/forge/forge.py stage . ../static-source-stage --checks PATH_TO_LOCAL_RUNTIME_ZIP
python3 workshop/forge/forge.py verify ../static-source-stage
```

The stage contains the exact committed tree, actual MoonKarp 004 and Genesis 005 source trees, and explicitly selected local runtime with SHA-256 receipts. In a dedicated Debian live-build VM with root and reviewed package repositories, use the separate `forge/build-installable-image.sh --disposable-build-vm STAGE NEW_OUTPUT` recipe to attempt an amd64 hybrid live ISO with an interactive Debian installer. It never picks or writes a physical disk. The image build uses upstream package downloads; stock Node may not satisfy every Node 24 instrument. Do not treat preparation as built image, boot, installation, or complete offline rebuild proof. Those are separate gates.

Inside Static OS, the same source stage lives under /opt/static-os; the forge can verify and replay the local staged bytes into a fresh destination offline. The original MoonKarp recipe has more restricted self-rebuilding capabilities; it is not a universal compiler for arbitrary Static repositories.

## Boundaries

Only the first-party source cut and Windowseed are published in this first landing. The full archived packages and separately selected runtime supplement remain private. Some sample, legal plugin, private-donor, historical, and optional native features require original local dependencies; no claim of full package parity. Main is untouched. 
