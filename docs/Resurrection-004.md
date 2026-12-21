# MoonKarp 004

One parent can produce different Static OS consoles on different x86-64 machines. The guest exports a complete initramfs over a serial port. The workshop can also reconstruct a particular descendant from a small receipt and its matching seed.

## From source to first boot

Use an x86-64 Linux host with an executable temporary directory. CI uses Ubuntu 24.04. Building Linux takes considerably more space and compute than running the console. For a smaller computer, prepare the seed elsewhere and transfer it with its manifest and matching workshop checkout.

The following commands stage the external inputs once. Skip any checkouts you already have. Use a fresh directory for each output.

```sh
sudo apt-get install build-essential git python3 flex bison libelf-dev libssl-dev bc qemu-system-x86
fetch_source() {
    git init -q "$1" &&
    git -C "$1" fetch --depth=1 "https://github.com/$2.git" "$3" &&
    git -C "$1" checkout -q --detach FETCH_HEAD
}
fetch_source linux gregkh/linux 013075f5de70b3c9e3d12bd3fd15e18faad91552
fetch_source musl ifduyue/musl 0784374d561435f7c787a555aeab8ede699ed298
fetch_source tinycc TinyCC/tinycc 3d75aa81765c1231b00a54249e3febb3619f0fb0
```

From the Static OS root, these commands use local inputs only. Keep Linux and musl checkouts clean, including ignored files. The first script defaults to two build jobs. Set JOBS=1 to reduce parallelism.

```sh
sh scripts/moonkarp-foundation.sh linux musl foundation
(cd foundation && sha256sum -c SHA256SUMS)
sh scripts/resurrection-seed.sh tinycc foundation/vmlinuz seed foundation/usr
STATIC_SEED=seed python3 tests/test_moonkarp.py -v
python3 scripts/moonkarp.py seed proof
```

The host GCC and binutils build the kernel, musl, startup objects and first TinyCC. TinyCC preprocesses the compiler, support routines, console and tool sources. The prepared seed contains a compiled TinyCC, the preprocessed C, musl loader and libc in one file, startup objects and the kernel. Save the printed manifest digest separately with trusted copies of the inputs. File hashes detect changes relative to that manifest. They cannot authenticate a replacement seed.

The guest rebuilds TinyCC and PID 1 and checks both against the running generation. It generates the selected tool, runs its self-test and writes a new archive. It carries musl and startup objects forward. The kernel remains outside every archive. ELF interpreters in this experiment use a relative path to the private musl runtime. Run the images with the provided builder or QEMU. Executables extracted into an unrelated current directory cannot locate that runtime reliably.

## Make a descendant

Start a session with a new serial capture path. With the supplied plain stdio setup use Ctrl-C from the host.

```sh
python3 scripts/static-resurrection.py run seed proof/parent.cpio --ram 768 --cpus 2 --export child.cpio
```

At the guest prompt, enter `:plan` to see the two reviewed probes. Then enter `:build auto` and `:export`. Wait for STATIC EXPORTED before closing QEMU. Boot that output with a new capture path.

```sh
python3 scripts/static-resurrection.py run seed child.cpio --ram 768 --cpus 2 --export grandchild.cpio
```

Paste `one/Moon.wav|two/moon.mp3|art.png|Air.ogg`. The rich tool prints `moon`. Enter `:lineage`, then `:build add-n` and `:export`. Boot grandchild.cpio with the same settings and the same data to see `1. moon`. One export per session. Every build forks the currently booted recipe, so boot a child before extending it again.

The 35 recipes combine optional stages in the following order. At least one stage is required. The guest generates C from fixed fragments. Input paths are strings and no audio files are opened.

| Stage | Codes | Behavior |
| --- | --- | --- |
| Extract | t or b | Audio titles or all basenames |
| Normalize | f | Lowercase ASCII |
| Group | d or u | Repeated values once on the second occurrence, or unique values in first-seen order |
| Label | n | Number the output |

Try `:build mix-bun` for a numbered list of unique filenames. Each recipe fits one console line of up to 2,046 bytes plus newline. Grouping retains at most 512 nonempty entries. A lineage can have 40 revisions after the root. Keep receipts outside the VM for long-term history.

The automatic goal is to find repeated track titles with available resources. The guest measures usable memory with sysinfo and its permitted processors with sched_getaffinity. The policy holds builds below 320 MiB, enables grouping at 600 MiB and enables case folding at two CPUs. These conservative demonstration thresholds are policy choices. They do not represent measured minimum requirements or parallel execution. Manual in-guest builds recheck those gates. The low-level host build command can produce reference images independent of target policy.

### Portable plan

Open [planner.html](../resurrection/planner.html) locally using GitHub’s Download raw file option. Choose the memory and processor count, preview the recipe, and save moonkarp.json. The browser performs no build. It exports the following format.

LOADOUT binds the recipe, seed digest, destination and permitted local build effects before construction. Only the listed fields, one or two CPUs and 512 or 768 MiB are accepted. The run command separately sets the machine budget.

```json
{"schema":"static-os.plan/4","architecture":"x86_64","purpose":"mix-tfdn","memory_mib":768,"cpus":2}
```

```sh
python3 scripts/static-resurrection.py realize seed moonkarp.json MyOS
python3 scripts/static-resurrection.py run seed MyOS/root.cpio --ram 768 --cpus 2
```

## What the tests establish

The differential test compares native decisions against [MOTIF Reason Spine](../carpcrater/vendor/reason_spine.py) across 729 combinations of two sources reporting yes, no or no observation on three probes. The guest implements a four-hypothesis binary subset with information gain, probe costs, revision slots, conflict handling and abstention. The live observations come from the local kernel. No model weights or Python interpreter are in the guest. Tests compile all 35 recipes and compare outputs to a separate Python calculation.

The [first source build and boot](https://github.com/the-static-collective/static-os/actions/runs/50891749508) compiled the kernel and runtime locally on the runner. Later jobs may reuse those outputs under a cache key derived from the build script. The [hardware trial](https://github.com/the-static-collective/static-os/actions/runs/50892509384) booted the same parent twice. The 512 MiB, one CPU machine reported 494 MiB and chose mix-t. The 768 MiB, two CPU machine reported 745 MiB and chose mix-tfd. Its exported child made mix-tfdn, which booted and built Humkin. Each output matched a clean construction from the same seed and ancestor list. QEMU had no NIC or attached disk. This evidence covers the experimental console. Bare metal, the Genesis desktop, ARM phones and independent host-toolchain reproduction remain untested.

## Optional offline field handoff

The [workflow](../.github/workflows/resurrection-004.yml) pins all adapters. Stage these additional repos once using the fetch_source function above, with Node 24 and npm available. Only the handoff uses these dependencies.

```sh
fetch_source bodies the-static-collective/GHoT 5f0414912ed46db2287c5f211a36c9702d743427
fetch_source witness the-static-collective/static-briars 72ca3ca3ea84c25fc42aa386745f0f6c8188664b
fetch_source roads the-static-collective/reLATTE f7b51ec13ab084aa3c4d3880758f5f0f0562c5c8
fetch_source door the-static-collective/reLATTE a63c6be77e0de090dec0a648dee7c99a07f6c0f8
(cd roads && npm install --omit=dev --ignore-scripts --no-audit --no-fund --package-lock=false json-canonicalize@3.0.1)
```

Then disconnect and run these commands on the original machine.

```sh
PYTHONPATH=bodies/ghot:witness/STATIC/field python3 scripts/moonkarp-field.py proof
node scripts/moonkarp-courier.mjs proof roads door
```

Carry proof/courier.json to a second staging directory. A recipient with the same trusted seed, roads checkout and workshop can inspect it, review the recovered recipe, then request a rebuild.

```sh
node scripts/moonkarp-receive.mjs roads proof/courier.json recovered.json
cat recovered.json
python3 scripts/moonkarp-replay.py seed recovered.json replay.cpio
```

A local replay can compare the result using `cmp proof/fork.cpio replay.cpio`. The receiver verifies the crossing with its included public key. Keys are ephemeral. Confirm the crossing ID independently to establish which crossing you intended to inspect. The file contains a receipt and an unsent invitation. It carries no OS image, compiler, private key or message history.

### Where the branches enter

- [reLATTE Spawn 022](https://github.com/the-static-collective/reLATTE/blob/36b2a83f7bd0d8c34963a7a140531a2268575a54/experiments/lantern-commons-014/Lantern_022_Evolutionary_Worlds.html) inspired the bounded parent-preserving fork. The native recipe grammar and lineage file implement it here.
- [GHoT Body Choice](https://github.com/the-static-collective/GHoT/blob/5f0414912ed46db2287c5f211a36c9702d743427/ghot/body_choice.py) inspired the two hardware checks. The host also runs its actual candidate evaluator and offer verifier against the recorded VM snapshots. It performs no network discovery or remote assignment.
- [Static Briars Offline Witness](https://github.com/the-static-collective/static-briars/blob/72ca3ca3ea84c25fc42aa386745f0f6c8188664b/STATIC/field/offline_witness.py) validates four automated runtime observations in its restricted schema. These are labeled replay observations. No human or phone delivery is claimed.
- [reLATTE Transport Composition](https://github.com/the-static-collective/reLATTE/blob/f7b51ec13ab084aa3c4d3880758f5f0f0562c5c8/src/transport-composition.ts) signs, fragments and restores the receipt. The sender tests a gap and duplicate. [Briar Door](https://github.com/the-static-collective/reLATTE/blob/a63c6be77e0de090dec0a648dee7c99a07f6c0f8/src/briar-door.ts) prepares the invitation locally. No radios or messaging services are used.
