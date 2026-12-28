#!/bin/sh
export PATH=/usr/local/bin:/usr/bin:/usr/sbin:/bin:/sbin
export HOME=/root LANG=C.UTF-8 TERM=vt100
set -eu
trap 'echo STATIC_PROOF_HELD; busybox poweroff -f' EXIT
busybox mount -t devtmpfs devtmpfs /dev
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
for mod in ata_piix sd_mod sr_mod isofs crc32c_generic ext4 virtio_pci virtio_blk; do busybox modprobe "$mod" || echo "MODULE HOLD $mod"; done
sleep 2
S=/opt/static-os/source
echo STATIC_OS_BOOTED_001
uname -a
python3 --version
node --version
python3 "$S/workshop/forge/forge.py" verify /opt/static-os/stage
python3 "$S/workshop/forge/forge.py" replay /opt/static-os/stage /tmp/rebuilt-stage
echo STATIC_SOURCE_REPLAY_OK
busybox ip link set lo up
(cd "$S/workshop/offline"; python3 workshop.py --furnished --no-browser --port 18765 --store /tmp/workshop.db --school-store /tmp/school.json --fleet-store /tmp/fleet.db --memory-home /tmp/memory >/tmp/workshop-server.log 2>&1) &
wp=$!
python3 -c "import urllib.request,time; exec('for i in range(20):\n try:\n  r=urllib.request.urlopen(\'http://127.0.0.1:18765/\',timeout=2); assert r.status==200; print(\'STATIC_WORKSHOP_HTTP_OK\'); break\n except Exception: time.sleep(1)\nelse: raise SystemExit(1)')" || echo STATIC_WORKSHOP_HTTP_HOLD
kill "$wp" 2>/dev/null || true
(cd "$S/workshop/offline"; python3 -m unittest discover -s tests -p test_furnished.py -v; python3 -m unittest discover -s tests -p test_first_light.py -v) && echo STATIC_WORKSHOP_TESTS_OK || echo STATIC_WORKSHOP_TESTS_HOLD
if (cd "$S/workshop/windowseed"; cp WINDOWSEED.html /tmp/original-windowseed.html; node build.mjs && cmp WINDOWSEED.html /tmp/original-windowseed.html); then echo STATIC_WINDOWSEED_BYTE_REBUILD_OK; else echo STATIC_WINDOWSEED_REBUILD_HOLD; fi
case " $(cat /proc/cmdline) " in
 *" static.installed=1 "*)
  busybox mount -t ext4 /dev/vda1 /mnt
  test "$(cat /mnt/static-proof-marker)" = STATIC_PROOF_001
  echo STATIC_INSTALLED_COLD_RETURN_OK
  busybox umount /mnt
  busybox poweroff -f
  ;;
 *" static.proof.install=1 "*)
  # Deliberately limited to an empty QEMU virtio disk attached by proof harness.
  test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
  test "$(cat /sys/block/vda/serial)" = STATICPROOF001
  test ! -e /dev/vda1
  dd if=/dev/vda bs=512 count=2048 of=/tmp/first-meg status=none
  dd if=/dev/zero bs=512 count=2048 of=/tmp/blank-meg status=none
  cmp /tmp/first-meg /tmp/blank-meg
  busybox mount -t iso9660 -o ro /dev/sr0 /media
  # Re-materialize live ISO from its own inputs inside the guest.
  mkdir /tmp/iso-input; cp -r /media/boot /media/isolinux /tmp/iso-input/
  xorriso -as mkisofs -o /tmp/rebuilt.iso -V STATIC_OS_PROOF -b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table -R /tmp/iso-input
  xorriso -indev /tmp/rebuilt.iso -report_el_torito plain
  echo STATIC_ISO_REMATERIALIZED_OK
  printf 'label: dos\nstart=2048, type=83, bootable\n' | sfdisk /dev/vda
  sleep 2
  mkfs.ext4 -F -O ^64bit,^metadata_csum,^metadata_csum_seed,^orphan_file -L STATICPROOF /dev/vda1
  busybox mount -t ext4 /dev/vda1 /mnt
  mkdir /mnt/boot
  cp /tmp/rebuilt.iso /mnt/rebuilt.iso
  cp /media/boot/vmlinuz /media/boot/initrd.gz /media/boot/ldlinux.c32 /mnt/boot/
  printf 'SERIAL 0 115200\nDEFAULT static\nLABEL static\n KERNEL vmlinuz\n APPEND initrd=initrd.gz console=ttyS0,115200 static.installed=1 quiet\n' >/mnt/boot/extlinux.conf
  extlinux --install /mnt/boot
  dd if=/usr/lib/syslinux/mbr/mbr.bin of=/dev/vda bs=440 count=1 conv=notrunc
  echo STATIC_PROOF_001 >/mnt/static-proof-marker
  sync
  busybox umount /mnt
  busybox umount /media
  echo STATIC_INSTALL_TO_VIRTUAL_DISK_OK
  busybox poweroff -f
  ;;
 *) echo "Static OS proof console. Source and workshop under /opt/static-os. No disk writes."; exec sh ;;
esac
