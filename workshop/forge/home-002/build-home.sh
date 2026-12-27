#!/bin/bash
# Build only from the earlier verified rootless ISO-proof build directory; never from a running OS.
set -euo pipefail
[[ $# == 3 ]] || { echo "Usage: bash build-home.sh PRIOR_PROOF_BUILD GUI_PACKAGES NEW_OUTPUT"; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
BASE=$(realpath "$1");PK=$(realpath "$2");OUT=$(realpath -m "$3")
[[ ! -e "$OUT" ]] || { echo "Choose a fresh output."; exit 2; }
[[ -f "$BASE/root/opt/static-os/stage/stage.json" && -d "$BASE/kernel/usr/lib/modules" && -f "$BASE/iso/boot/vmlinuz" ]] || { echo "Provide the rootless Proof 001 build directory."; exit 2; }
[[ -z "$(find "$BASE/root/home" "$BASE/root/root" -type f 2>/dev/null || true)" ]] || { echo "Refusing a populated home directory.";exit 2; }
for c in python3 dpkg-deb depmod modprobe cpio xorriso gzip tar sha256sum glib-compile-schemas mkfontdir; do command -v "$c" >/dev/null || { echo "Missing $c"; exit 2; }; done
python3 - "$HERE/gui-inputs.lock.json" "$PK" <<'PY'
import json,pathlib,hashlib,sys
for r in json.load(open(sys.argv[1]))['files']:
 p=pathlib.Path(sys.argv[2])/r['file']
 if not p.is_file() or p.stat().st_size!=r['bytes'] or hashlib.file_digest(p.open('rb'),'sha256').hexdigest()!=r['sha256']:raise SystemExit('Missing/changed GUI input: '+r['file'])
PY
mkdir -p "$OUT"/{root,loader,iso/boot,iso/isolinux}
R=$OUT/root;L=$OUT/loader;I=$OUT/iso;K=$BASE/kernel;V=$(basename "$K"/usr/lib/modules/*)
cp -a "$BASE/root/." "$R/"
cp -a "$BASE/root/." "$L/"
python3 "$HERE/../forge.py" verify "$R/opt/static-os/stage"
while IFS= read -r name; do dpkg-deb -x "$PK/$name" "$R"; done < <(python3 -c 'import json,sys;print("\n".join(x["file"] for x in json.load(open(sys.argv[1]))["files"]))' "$HERE/gui-inputs.lock.json")
for mod in virtio_gpu bochs evdev psmouse hid_generic usbhid; do
 modprobe -d "$K" -S "$V" --show-depends "$mod" | awk '$1=="insmod"{print $2}' | while read -r f; do rel=${f#*/lib/modules/}; mkdir -p "$R/usr/lib/modules/$(dirname "$rel")"; cp "$f" "$R/usr/lib/modules/$rel"; done
done
depmod -b "$R" "$V"
mkdir -p "$R"/{etc/X11,home/workshop,usr/local/bin,var/lib/dbus,var/log,run,dev,proc,sys,opt/static-home}
cp "$HERE/"{porch.html,home.py,start-home.sh} "$R/opt/static-home/"; chmod 755 "$R/opt/static-home/start-home.sh"
install -m 755 "$HERE/init-home.sh" "$R/init"
glib-compile-schemas "$R/usr/share/glib-2.0/schemas"
mkfontdir "$R/usr/share/fonts/X11/misc"
cp "$R/etc/X11/fonts/misc/xfonts-base.alias" "$R/usr/share/fonts/X11/misc/fonts.alias"
# Only remove application and language runtime files in the *new* boot carrier.
rm -rf "$L/opt/static-os" "$L/usr/local/bin/node" "$L/usr/share/nodejs" "$L/usr/lib/x86_64-linux-gnu/libnode.so"* "$L/usr/lib/node_modules" "$L/usr/lib/python3.13" "$L/usr/lib/python3"
cp -a "$R/usr/lib/modules/." "$L/usr/lib/modules/"
install -m 755 "$HERE/boot-loader.sh" "$L/init"
cp "$BASE/iso/boot/vmlinuz" "$I/boot/"
cp "$BASE/iso/isolinux/"{isolinux.bin,ldlinux.c32} "$I/isolinux/"
cp "$HERE/isolinux.cfg" "$I/isolinux/"
(cd "$R";tar --numeric-owner --owner=0 --group=0 --sort=name -cf - . | gzip -1 >"$I/rootfs.tar.gz")
(cd "$I";sha256sum rootfs.tar.gz >rootfs.sha256)
(cd "$L";find . -print0 | LC_ALL=C sort -z | cpio --null -o -H newc --owner=0:0 --reproducible | gzip -1 >"$I/boot/initrd.gz")
xorriso -as mkisofs -o "$OUT/Static-OS-Home-002.iso" -V STATIC_OS_HOME -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -R -J "$I"
sha256sum "$OUT/Static-OS-Home-002.iso" > "$OUT/image.sha256"
echo 'IMAGE_BUILT_NOT_BOOT_WITNESSED'
