# Static OS HOME 002

A BIOS/amd64 proof environment with a small RAM bootloader and a full ext4 installed Linux root, using the Workshop 041 source stage and the private locally supplied runtime supplement. The original Proof 001 remains intact. This is a VM-only installer specimen, not a physical-device deployment.

## What is different

- The boot ISO carries the bounded bootloader plus a SHA-256-checked root filesystem tarball. Installed boots load the small carrier and switch root onto the VM's ext4 filesystem. There is no silent RAM-home fallback.
- The live entry uses a disposable temporary filesystem. It says so in the front door.
- The local Workshop runs on loopback under the ordinary `workshop` account. Its archive, school, fleet, Static Memory Home and Firefox profile live under that account's home. The browser uses a managed local profile; no credentials or personal data are shipped.
- The graphical porch is rendered from the actual Workshop session and its saved-result count. Links open the original native Workshop surfaces, rather than a second mocked implementation. Windowseed opens the local standalone book.
- The proof installer only accepts the exact fresh file-backed QEMU target with the test serial, no existing partition and a zero first MiB. The harness creates a new file and never accepts a device path. No network adapter is attached. The normal live entry never invokes the installer.

## Build

First produce the unprivileged parent `../iso-proof/build-proof.sh` output using its verified inputs and the required local runtime supplement. Supply the exact GUI package files in `gui-inputs.lock.json` (Debian signed trixie metadata) in a separate directory. For instance, with the appropriate APT index:

```sh
python3 -c 'import json,sys; print("\n".join(x["package"]+"="+x["version"] for x in json.load(open(sys.argv[1]))["files"]))' /path/to/gui-inputs.lock.json | while IFS= read -r p; do apt-get download "$p" || exit 1; done
```

The build additionally needs `glib-compile-schemas` and `mkfontdir` on the build host for the guest's desktop assets.

```sh
bash build-home.sh /path/to/prior-proof-build /path/to/gui-package-inputs /path/to/new-home-build
python3 vm-home-proof.py /path/to/new-home-build/Static-OS-Home-002.iso /path/to/new-vm-proof
```

The harness creates a 3 GiB disposable virtual disk, installs into it, and starts the disk without the ISO twice. The synthetic first session asks the *actual* Furnished House API to prepare knowledge search, preview, run and keep a fictional result as helpful. On cold return it retrieves the same receipt and checks that a subsequent native preview cites the earlier helpful result. No private archive is imported. The proof reports actual Xorg/Firefox navigation separately from the memory test.

No physical hardware, UEFI/Secure Boot, general package manager correctness, networked multi-user isolation, password/login security, driver auto-selection or production readiness is claimed. The proof VM is an offline single-user prototype; do not use it for untrusted software.

## Observed witness

The initial disk-root image installed and booted, rendering the porch with a real saved result. Its initial title-based automation failed to recognize the Firefox window and held the shutdown witness. A second cold boot retained and recovered the same native result and helpfulness verdict. A narrowly scoped installed-system correction changed the porch title to ASCII and changed the UI probe to inspect the active window title. It did not overwrite the home. The corrected installed system rendered the porch, opened the native Workshop via a real mouse click, and returned to the porch. A corrected ISO was then materialized from the clean build inputs; the correction was exercised on the installed system, not by a fresh install from that corrected ISO. The parent Proof 001 remains unmodified.
