#!/bin/bash
# Unprivileged BIOS/amd64 proof image from exact local package files and prior source stage.
set -euo pipefail
[[ $# == 3 ]] || { echo "Usage: bash build-proof.sh STAGE PACKAGE_DIRECTORY NEW_OUTPUT"; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
STAGE=$(realpath "$1"); PACKAGES=$(realpath "$2"); OUT=$(realpath -m "$3")
[[ ! -e "$OUT" ]] || { echo "Choose a fresh output."; exit 2; }
for c in python3 dpkg-deb depmod modprobe cpio xorriso gzip tar sha256sum; do command -v "$c" >/dev/null || { echo "Missing $c"; exit 2; }; done
python3 - "$HERE/inputs.lock.json" "$PACKAGES" <<'PY'
import json,pathlib,hashlib,sys
lock=json.load(open(sys.argv[1])); base=pathlib.Path(sys.argv[2])
for row in lock['files']:
 p=base/row['file']
 if not p.is_file() or p.stat().st_size!=row['bytes'] or hashlib.file_digest(p.open('rb'),'sha256').hexdigest()!=row['sha256']: raise SystemExit('Missing/changed input: '+row['file'])
PY
mkdir -p "$OUT"/{root,kernel,iso/boot,iso/isolinux}
R=$OUT/root; K=$OUT/kernel; I=$OUT/iso
while IFS= read -r name; do
 case "$name" in linux-image-6*.deb) dpkg-deb -x "$PACKAGES/$name" "$K";; *.deb) dpkg-deb -x "$PACKAGES/$name" "$R";; esac
done < <(python3 -c 'import json,sys;print("\n".join(x["file"] for x in json.load(open(sys.argv[1]))["files"]))' "$HERE/inputs.lock.json")
for d in bin sbin lib lib64; do [[ -e "$R/$d" ]] || ln -s "usr/$d" "$R/$d"; done
[[ -e "$K/lib" ]] || ln -s usr/lib "$K/lib"
V=$(basename "$K"/usr/lib/modules/*)
depmod -b "$K" "$V"
mkdir -p "$R/usr/lib/modules/$V"; cp "$K/usr/lib/modules/$V"/modules.* "$R/usr/lib/modules/$V/"
for mod in ata_piix sd_mod sr_mod isofs crc32c_generic ext4 virtio_blk virtio_pci; do
 modprobe -d "$K" -S "$V" --show-depends "$mod" | awk '$1=="insmod"{print $2}' | while read -r f; do rel=${f#*/lib/modules/}; mkdir -p "$R/usr/lib/modules/$(dirname "$rel")"; cp "$f" "$R/usr/lib/modules/$rel"; done
done
depmod -b "$R" "$V"
mkdir -p "$R"/{dev,proc,sys,tmp,run,root,mnt,media,boot,opt/static-os/stage,opt/static-os/source,usr/local}
# Forge verifies the exact staged donor pin and runtime digest before restoration.
python3 "$HERE/../forge.py" verify "$STAGE"
cp "$STAGE"/{static-os-source.tar,genesis-005-source.tar,moonkarp-004-source.tar,runtime-checks.zip,stage.json} "$R/opt/static-os/stage/"
tar -xf "$STAGE/static-os-source.tar" -C "$R/opt/static-os/source"
python3 "$HERE/../restore-checks.py" "$STAGE/runtime-checks.zip" "$R/opt/static-os/source/workshop/offline"
"$R/usr/bin/busybox" --list | while read -r cmd; do
 case "$cmd" in sh|mount|umount|modprobe|poweroff|reboot|mdev|sync|cat|mkdir|cp|dd|cmp|grep|sed|head|tail|ls|uname|sleep|find|sha256sum|cut|tr|wc|echo|printf|chmod|ln|df|test|rm|sort|env|tar|gzip|cpio|blkid|dmesg|ps|ip|stat|readlink|touch|true|false|awk|date|hostname|setsid|chroot|switch_root) [[ -e "$R/usr/bin/$cmd" ]] || ln -s busybox "$R/usr/bin/$cmd";; esac
done
ln -sf /proc/mounts "$R/etc/mtab"
tar -xJf "$PACKAGES/node-v24.24.0-linux-x64.tar.xz" -C "$R/usr/local" --strip-components=1 node-v24.24.0-linux-x64/bin/node node-v24.24.0-linux-x64/LICENSE
install -m 755 "$HERE/proof-init.sh" "$R/init"
cp "$K/boot/"vmlinuz-* "$I/boot/vmlinuz"
cp "$R/usr/lib/ISOLINUX/isolinux.bin" "$I/boot/"
cp "$R/usr/lib/syslinux/modules/bios/ldlinux.c32" "$I/boot/"
cp "$I/boot/isolinux.bin" "$I/boot/ldlinux.c32" "$I/isolinux/"
cp "$HERE/isolinux.cfg" "$I/isolinux/isolinux.cfg"
sed 's|KERNEL /boot/vmlinuz|KERNEL vmlinuz|;s|initrd=/boot/initrd.gz|initrd=initrd.gz|' "$HERE/isolinux.cfg" > "$I/boot/isolinux.cfg"
(cd "$R"; find . -print0 | LC_ALL=C sort -z | cpio --null -o -H newc --owner=0:0 --reproducible | gzip -1 > "$I/boot/initrd.gz")
xorriso -as mkisofs -o "$OUT/Static-OS-Proof.iso" -V STATIC_OS_PROOF -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -R -J "$I"
sha256sum "$OUT/Static-OS-Proof.iso" > "$OUT/image.sha256"
echo 'IMAGE_BUILT_NOT_BOOT_WITNESSED'
