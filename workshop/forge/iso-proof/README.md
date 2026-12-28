# Static OS Proof 001: rootless boot/install specimen

This is a bounded BIOS/amd64 RAM-root Linux specimen for the Workshop source cut, **not** the XFCE Debian live-build desktop or a general physical-disk installer. The existing `build-installable-image.sh` remains a separate candidate. The smoke tests use synthetic data and a local runtime supplement which is not distributed here.

## Rebuild

Prerequisites: Debian x86_64 build environment (not necessarily root), Python 3.12+, dpkg-deb, kmod (depmod/modprobe), GNU cpio, xorriso, GNU tar, gzip, GNU coreutils, and QEMU x86_64 with SeaBIOS for the proof. Obtain the exact files in `inputs.lock.json` from the signed Debian trixie package archive or a Debian snapshot; do not substitute a different version unnoticed. For example, from an already configured Debian APT index, in a new input directory:

```sh
python3 -c 'import json,sys;print("\n".join(x["package"]+"="+x["version"] for x in json.load(open(sys.argv[1]))["files"] if "package" in x))' /path/to/inputs.lock.json | while IFS= read -r p; do apt-get download "$p" || exit 1; done
curl -fLO https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz
```

The exact lock verifies every supplied file's length and SHA-256 before extraction. A package missing from the current index needs the historical archive matching the lock. No user secrets, archive, or donor runtime payload are included in this repository.

Generate the source stage with the parent `forge.py` and the previously reviewed local runtime supplement, at the source commit named in the receipt. Then:

```sh
bash build-proof.sh /path/to/stage /path/to/inputs /path/to/new-build
python3 vm-proof.py /path/to/new-build/Static-OS-Proof.iso /path/to/new-vm-proof
```

The proof harness creates an empty 768 MiB disk **file** in a fresh output directory. It never accepts an existing disk or device, and QEMU has no network adapter. The ISO default entry is non-installing. The installer entry is deliberately restricted to QEMU and a virtio disk with the proof serial, partition absence and first-MiB zero check; never attach a genuine storage device or use the proof as a real machine installer. The image creates an ext4 partition, installs a BIOS bootloader and kernel/initramfs, writes a synthetic continuity marker, then powers down. Cold boot is from this disk alone. The Workshop currently runs in RAM; the test demonstrates persistence of the marker, not general persistent app state.

Inside the image, the pinned source stage is verified and replayed; Windowseed is rebuilt from source and compared byte for byte; the Workshop HTTP endpoint and functional suites run locally. The guest also rematerializes a new El Torito ISO from the original image's boot payload, not a kernel/toolchain source compilation. Reproducible input selection does not imply byte-identical ISO output because filesystem/image timestamps may differ. No UEFI, Secure Boot, physical boot, full graphical desktop, or arbitrary project-rebuilding claim is made.
