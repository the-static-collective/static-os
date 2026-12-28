#!/bin/sh
set -eu
export PATH=/usr/local/bin:/usr/bin:/usr/sbin:/bin:/sbin LANG=C HOME=/home/workshop
trap 'echo STATIC_FOUNDRY_HELD; sync; busybox poweroff -f' EXIT
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
test "$(cat /sys/block/vda/serial)" = STATICHOME002
case " $(cat /proc/cmdline) " in *" static.foundry.proof=1 "*) :;; *) exec /init-previous-home;; esac
test "$(cat /static-home-marker)" = STATIC_HOME_002
grep -q "^/dev/vda1 / ext4 rw," /proc/mounts
test ! -e /home/workshop/Foundry-return
mkdir -p /dev/shm /run /tmp
busybox mount -t tmpfs tmpfs /dev/shm
busybox mount -t tmpfs tmpfs /run
busybox mount -t tmpfs tmpfs /tmp
chmod 1777 /tmp /dev/shm
busybox ip link set lo up
printf 'root:x:0:0:root:/root:/bin/sh\nworkshop:x:1000:1000:Static Workshop:/home/workshop:/bin/sh\n' >/etc/passwd
printf 'root:x:0:\nworkshop:x:1000:\n' >/etc/group
printf '127.0.0.1 localhost static-os\n' >/etc/hosts
printf 'passwd: files\ngroup: files\nhosts: files dns\n' >/etc/nsswitch.conf
echo STATIC_FOUNDRY_FRESH_DISK_EMPTY
busybox su -s /bin/sh workshop -c 'export HOME=/home/workshop PATH=/usr/local/bin:/usr/bin:/bin FOUNDRY_WORKSHOP=/opt/static-os/source/workshop/offline; python3 -B /opt/static-foundry/source/foundry.py --platform /opt/static-foundry/platform --store /home/workshop/Foundry-return restore --file /opt/static-foundry/Four-Little-Windows-work-copy.zip --confirm' >/tmp/foundry-receipt.json
cat /tmp/foundry-receipt.json
test -f /home/workshop/Foundry-return/book.html
test ! -e /home/workshop/Foundry-return/ghot-private
grep -q '"native_thumbnails": 4' /tmp/foundry-receipt.json
echo STATIC_FOUNDRY_FRESH_DISK_PASS
busybox cp /tmp/foundry-receipt.json /home/workshop/foundry-receipt.json
busybox chown 1000:1000 /home/workshop/foundry-receipt.json
if busybox su -s /bin/sh workshop -c 'export HOME=/home/workshop PATH=/usr/local/bin:/usr/bin:/bin; timeout 60 firefox-esr --headless --no-remote --profile /home/workshop/foundry-preview-profile --screenshot /home/workshop/foundry-book.png --window-size 1280,1100 file:///home/workshop/Foundry-return/book.html'; then echo STATIC_FOUNDRY_BOOK_RENDERED; else echo STATIC_FOUNDRY_BROWSER_HOLD; fi
sync
echo STATIC_FOUNDRY_SHUTDOWN
trap - EXIT
busybox poweroff -f
