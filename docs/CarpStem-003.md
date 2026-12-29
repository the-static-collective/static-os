# CARPSTEM 003 — Guest-grown donor organs

Stacked on CARPSTEM 002 (593497158a902db0d01b943f1fb66ddbb6f317ef). This is deliberately a disposable, RAM-only **Static OS-derived proof guest**, not an installation or independently bootstrapped MoonKarp kernel.

## Exact antecedents

- Existing Static OS Proof 001 v3 ISO, SHA-256 899a903b939230a3baeb29e8707c8f952a65774bb04d7bc066a19096d8ba9515. Directly recovered its Debian kernel (14159c607ad9762133db41e479dafecde1d6a5fe715a8d65d292a3262e4b6bed) and original initrd (d700b2a9608ea6b046bb7988bbfc35449b7db55113e1c229e171f389cd853b36).
- Source-pinned CARPSTEM 002 three organs, manifest identity 5eb0021a65eb3593a05c52a0fdfcc08ef69e936278e833d4b5d14960a0889a16; original LOADOUT module blob identities as in 002.
- GRAFT 030, exact native source `src/visual-grammar-030.mjs` at GRAFT commit 0347c492c5e517788c0cbd87ee6f57aef3ce2a81, blob 6a3731deaa6c715e5d32ffdcd36004cf01d54cdf, included unchanged for reproducibility.
- Debian 13 GCC 14.2.0, system headers and explicit binutils closure, plus QEMU 10.0.13 from signed Debian snapshot. Host package files are construction dependencies, not part of original 002 genome. No package installing on the host.

Only the specified original OS runtime paths are copied into a new initramfs, plus the public system compiler and headers and explicitly staged source seed. No original Static OS project directory, CARP SEED constructor source/binary, guest disk or external mount is supplied. No NIC, network fetch, model, private archive or old source mount. The guest init checks QEMU vendor, loopback-only network and empty output.

## Native crossing to test

1. Recover first carrier from its three living organs: MAX(a,b)*2, with held-out 1,9 → 18.
2. Remove initial staged tissue; from first carrier's inherited tissue recover second carrier: MIN(a,b)−b, with held-out 5,8 → −3. Remove the first carrier.
3. Add the distinct native GRAFT visual grammar as a donor organ in the second carrier, then remove the original staged copy. Independently synthesize three competing finite visual candidates from the donor's own fixture suite; admit none to any persistent runtime. Evaluate the unique held candidate locally.
4. Use second carrier's native arithmetic program to compute -1 from 6,7; pass that actual value to GRAFT's one-cell translation operator, twice. Independent expected fixture frames witness motion of a synthetic 2×2 red square, from x=3 to x=2 to x=1, with out-of-bounds and obstacle refusal.

Important: the gap packet in this integration specimen is synthetic and structured to match GRAFT's contract. It is not a claim that MOTIF actually independently proved an impossibility here. GRAFT selects from a finite declared grammar; no arbitrary code or photograph synthesis. The raster is test data, not physical fabrication. Copying a native GRAFT organ alongside the second carrier gives a composable foreign capability, not a proof it can be regenerated from arithmetic tissue.

## Reproduce

Use an x86_64 Debian-style guest-build host with the compiler paths described in the build script, Python and QEMU. No physical disk is touched. From this branch:

    python3 scripts/carpstem-read-proof-iso.py Static-OS-Proof-001-v3.iso fresh-boot
    python3 scripts/prepare-carpstem-guest-003.py carpstem/guest-003/donors/visual-grammar-030.mjs fresh-stage
    python3 scripts/build-carpstem-guest-003.py fresh-boot/initrd.gz fresh-stage fresh-initrd.gz --manifest fresh-manifest.json
    sh scripts/run-carpstem-guest-003.sh fresh-boot/vmlinuz fresh-initrd.gz fresh-serial.log

The proof ran with a QEMU executable and firmware unpacked in a local scratch directory from Debian packages, using its packaged dynamic loader and library directory. The ordinary reproduction command expects an installed QEMU. On the measured pass, the initramfs was built incrementally with standard concatenated newc/gzip archives as missing compiler header targets and external Node builtin data were identified. Rebuilding a single archive from the corrected source is semantically equivalent in intent, but bitwise equality is not claimed. Exact executed initrd identity and serial witness are retained in the measured receipt.

Do not count QEMU exit status alone: require explicit success markers and absence of HOLD. Earlier attempts booted but refused on missing toolchain closure, missing UAPI headers or Debian Node externalized builtin data. The corrected builder includes those dependencies rather than hiding the failures.

## Boundaries

Host and guest are separated by QEMU TCG, without NIC or drive, but this is a trusted test specimen, not a general security guarantee. The guest is RAM-only: no second VM cold boot from saved descendant or persistent disk is demonstrated by this fixture. Source ancestry and local compiled behavior are not equivalent to authority, generalized stem-cell OS capability, or infinite regeneration. No merge, deployment or external effects.

## Measured result (2026-12-29)

**PASS**, guest shutdown at 67.53 guest-clock seconds. Both actual native specializations matched independent expected examples and interpreter outputs. Initial tissue and first carrier were removed before subsequent activity. The GRAFT source was transferred from the seed into the second carrier; its original seed copy was removed before invoking the crossing. Three candidate modes evaluated, unique held `move` selected after 3 training + 3 selection + 3 negative fixtures. Native arithmetic yielded -1; two visual moves and both refusal controls passed. The raw serial receipt and structured witness are in `experiments/carpstem/003-guest-serial.log` and `003-guest-witness.json`. QEMU shut down cleanly and exited zero. No physical or production OS was changed.
