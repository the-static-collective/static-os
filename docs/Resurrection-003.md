# Static OS · Resurrection 003

A small x86-64 Linux guest rebuilds its C compiler, its startup program and a selected application. A second guest boots from the image it produces. Both use the same externally supplied Linux kernel.

The browser is the planner. The native builder is a command-line program for a Debian or Ubuntu x86-64 computer. No model, accounts or remote build service are needed after preparation. The host needs Python 3.10+, an executable temporary directory and QEMU for booting. Initial preparation also needs Git, Make, GCC, glibc development files and tar.

## First preparation

From this Static OS checkout on a compatible host, obtain a trusted TinyCC checkout and a readable, directly bootable x86-64 Linux kernel. The kernel needs initramfs support and a built-in 8250 serial console. The two commands below contact GitHub for the compiler source. Skip them if you already have the pinned checkout.

```sh
git clone https://github.com/TinyCC/tinycc.git tinycc
git -C tinycc checkout --detach 3d75aa81765c1231b00a54249e3febb3619f0fb0
```

One way to obtain the kernel on Ubuntu 24.04 with a current apt index is to download and extract the virtual kernel package into a new directory. This leaves the installed kernel alone. Run these commands from a clean working directory with only one matching package.

```sh
mkdir stock
pkg=$(apt-cache depends linux-image-virtual | awk '/Depends: linux-image-[0-9]/ {print $2;exit}')
test -n "$pkg" && (cd stock && apt-get download "$pkg" && dpkg-deb -x linux-image-*.deb .)
chmod +r stock/boot/vmlinuz-*
sh scripts/resurrection-seed.sh tinycc stock/boot/vmlinuz-* seed
```

The seed helper exports a clean Git tree from the specified commit, builds TinyCC with GCC and prepares preprocessed C plus the compiler, loader, runtime and kernel. The manifest records the actual input digests. Retain the printed manifest digest separately alongside a trusted copy of the source checkout, seed and host tools. Verify that digest when restoring. The internal checks detect damage relative to the manifest and cannot authenticate a replacement manifest. Treat the seed as executable software.

## Try the round trip

```sh
python3 scripts/static-resurrection.py prove seed proof --ram 768
```

The two boots take place under QEMU software emulation, with no guest NIC and no attached disk. The host makes independent reference images. The first guest recompiles the compiler and PID 1, checks those binaries against its running versions, builds Library and writes an entire newc archive to the second serial port. The host compares the bytes with its reference, then boots the captured archive. Library builds Humkin the same way. A mismatch stops the test. The host terminates each disposable VM after its export marker. The process writes proof/verified.json only after both comparisons. To repeat at 512 MiB, choose a new output folder.

## Select a purpose

Download [the single-file workshop](../carpcrater/CarpCrater-002.html), open **Static OS** and save an OS plan. Place static-os.json in the checkout. Profiles select the initial application. Both include both sets of source. RAM is the guest budget. ARM64 is not implemented.

```sh
python3 scripts/static-resurrection.py realize seed static-os.json MyOS
python3 scripts/static-resurrection.py run seed MyOS/root.cpio --ram 768
```

Use the RAM setting shown by the planner. The plan cannot include a command, source, URL or output path. LOADOUT checks declared effects before building. The output directory must be new. To skip the planner, run `python3 scripts/static-resurrection.py build seed humkin humkin.cpio` or substitute library.

At the console, Humkin extracts a title from an audio path such as Album/Moon Tune.flac. Library prints repeated exact names from a single line such as a|b|a|c. It does not compare file contents. Use **:test** for the current sample, **:build library** or **:build humkin** for a fresh image, then **:export** once. The run command reserves a new file next to the image ending in .descendant. Supply **--export** with another fresh path for a later session. Close QEMU with Ctrl+C. An empty or incomplete export is unusable. Use the automated proof to verify both directions.

## What remains external

The guest seed includes a compiled TinyCC executable, prepared C translation units, three startup objects, the x86-64 dynamic loader and glibc. The compiler support routines are rebuilt from C. The Linux kernel, standard library, loader, startup objects and host emulator are supplied. The guest does not rebuild the full Linux distribution, desktop, bootloader, ISO or compiler from a handful of machine instructions. Identical bytes are required within one prepared seed. Different kernels, headers or toolchains may change the seed.

This is a RAM-only, serial-console experiment. It offers no persistence, network services or physical installation. No operating system image is uploaded by CI. The workflow saves test receipts and serial logs. Source for the compiler is [TinyCC at the pinned revision](https://github.com/TinyCC/tinycc/tree/3d75aa81765c1231b00a54249e3febb3619f0fb0). Preserve upstream source and licensing terms with any distribution.

## Checks

```sh
STATIC_SEED=seed python3 tests/test_resurrection.py -v
python3 carpcrater/test_offline.py
python3 tests/test_carpcrater_002.py
```

The cross-runtime tests use Node. The source checks include both original Humkin example pairs, rejection of changed or missing inputs and an independent readback of the generated archive. The browser plan test feeds the same JSON format into the native builder.
