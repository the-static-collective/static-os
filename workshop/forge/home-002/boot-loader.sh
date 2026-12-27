#!/bin/sh
export PATH=/usr/local/bin:/usr/bin:/usr/sbin:/bin:/sbin LANG=C.UTF-8
set -eu
trap 'echo STATIC_HOME_LOADER_HELD; sync; busybox poweroff -f' EXIT
busybox mount -t devtmpfs devtmpfs /dev
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
mkdir -p /newroot /media /tmp
for mod in ata_piix sd_mod sr_mod isofs crc32c_generic ext4 virtio_pci virtio_blk; do busybox modprobe "$mod" || echo "MODULE HOLD $mod"; done
sleep 1
cmd=" $(cat /proc/cmdline) "
case "$cmd" in
 *" static.home.installed=1 "*)
  busybox mount -t ext4 /dev/vda1 /newroot
  test "$(cat /newroot/static-home-marker)" = STATIC_HOME_002
  echo STATIC_HOME_DISK_ROOT_MOUNTED
 ;;
 *" static.home.install=1 "*)
  test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
  test "$(cat /sys/block/vda/serial)" = STATICHOME002
  test ! -e /dev/vda1
  dd if=/dev/vda bs=512 count=2048 of=/tmp/first status=none
  dd if=/dev/zero bs=512 count=2048 of=/tmp/zero status=none
  cmp /tmp/first /tmp/zero
  busybox mount -t iso9660 -o ro /dev/sr0 /media
  (cd /media; sha256sum -c rootfs.sha256)
  printf 'label: dos\nstart=2048, type=83, bootable\n' | sfdisk /dev/vda
  sleep 2
  mkfs.ext4 -F -O ^64bit,^metadata_csum,^metadata_csum_seed,^orphan_file -L STATICHOME /dev/vda1
  busybox mount -t ext4 /dev/vda1 /newroot
  tar -xzf /media/rootfs.tar.gz -C /newroot --numeric-owner
  mkdir -p /newroot/boot /newroot/home/workshop
  busybox chown 1000:1000 /newroot/home/workshop; chmod 700 /newroot/home/workshop
  cp /media/boot/vmlinuz /media/boot/initrd.gz /media/isolinux/ldlinux.c32 /newroot/boot/
  cat >/newroot/boot/extlinux.conf <<'CONF'
SERIAL 0 115200
DEFAULT proof
PROMPT 1
TIMEOUT 30
LABEL home
 KERNEL vmlinuz
 APPEND initrd=initrd.gz console=ttyS0,115200 static.home.installed=1 quiet
LABEL proof
 KERNEL vmlinuz
 APPEND initrd=initrd.gz console=ttyS0,115200 static.home.installed=1 static.home.proof=1 quiet
CONF
  extlinux --install /newroot/boot
  dd if=/usr/lib/syslinux/mbr/mbr.bin of=/dev/vda bs=440 count=1 conv=notrunc
  echo STATIC_HOME_002 >/newroot/static-home-marker
  sync; busybox umount /newroot; busybox umount /media
  echo STATIC_HOME_INSTALL_OK
  busybox poweroff -f
 ;;
 *)
  busybox mount -t iso9660 -o ro /dev/sr0 /media
  (cd /media; sha256sum -c rootfs.sha256)
  busybox mount -t tmpfs -o size=2200m tmpfs /newroot
  tar -xzf /media/rootfs.tar.gz -C /newroot --numeric-owner
  busybox umount /media
  echo STATIC_HOME_TEMPORARY_ROOT_MOUNTED
 ;;
esac
for d in dev proc sys; do mkdir -p "/newroot/$d"; busybox mount --move "/$d" "/newroot/$d"; done
exec busybox switch_root /newroot /init
