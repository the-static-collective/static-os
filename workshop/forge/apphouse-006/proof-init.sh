#!/bin/sh
export PATH=/usr/local/bin:/usr/bin:/usr/sbin:/bin:/sbin LANG=C TERM=vt100
set -eu
trap 'echo STATIC_HOME_HELD; sync; busybox poweroff -f' EXIT
# /dev, /proc and /sys have been moved into the new root by the loader.
mkdir -p /dev/shm /run /tmp
busybox mount -t tmpfs -o mode=1777,size=256m tmpfs /tmp
busybox mount -t tmpfs -o mode=0755,size=64m tmpfs /run
busybox mount -t tmpfs tmpfs /dev/shm
chmod 1777 /tmp /dev/shm
for mod in virtio_gpu bochs evdev psmouse hid_generic usbhid; do busybox modprobe "$mod" || echo "MODULE HOLD $mod"; done
busybox hostname static-os
busybox ip link set lo up
sleep 2
echo STATIC_HOME_BOOTED_002
cmd=" $(cat /proc/cmdline) "
export STATIC_HOME_PERSISTENT=0
export STATIC_TOOLSHED_PROOF=0
mode=normal
case "$cmd" in *" static.home.installed=1 "*)
  # Never silently fall back to an ephemeral home for an installed boot.
  test "$(cat /static-home-marker)" = STATIC_HOME_002
  test -d /home/workshop
  grep -q "^/dev/vda1 / ext4 rw," /proc/mounts
  export STATIC_HOME_PERSISTENT=1
  echo STATIC_HOME_PERSISTENT_MOUNT_OK
;; *) busybox chown 1000:1000 /home/workshop; chmod 700 /home/workshop;; esac
case "$cmd" in *" static.home.proof=1 "*)
  test "$STATIC_HOME_PERSISTENT" = 1
  test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
  test "$(cat /sys/block/vda/serial)" = STATICHOME002
  if test -f /home/workshop/.static-home/proof.json; then mode=return; else mode=seed; fi
;; esac
case "$cmd" in *" static.toolshed.proof=1 "*)
  test "$STATIC_HOME_PERSISTENT" = 1
  test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
  test "$(cat /sys/block/vda/serial)" = STATICHOME002
  export STATIC_TOOLSHED_PROOF=1
;; esac
# A dedicated unprivileged local account, no passwords or network login.
printf 'root:x:0:0:root:/root:/bin/sh\nworkshop:x:1000:1000:Static Workshop:/home/workshop:/bin/sh\n' >/etc/passwd
printf 'root:x:0:\nworkshop:x:1000:\n' >/etc/group
printf '127.0.0.1 localhost static-os\n' >/etc/hosts
printf 'passwd: files\ngroup: files\nhosts: files dns\n' >/etc/nsswitch.conf
dbus-uuidgen --ensure=/etc/machine-id
mkdir -p /var/lib/dbus
cp /etc/machine-id /var/lib/dbus/machine-id
# Real Xorg login session on the VM VGA device. Read exact input devices; do not guess.
keyboard=; mouse=
for f in /sys/class/input/event*/device/name; do
  case "$(cat "$f")" in *'Translated Set 2 keyboard'*) keyboard="/dev/input/$(basename "$(dirname "$(dirname "$f")")")";; *'PS/2'*) mouse="/dev/input/$(basename "$(dirname "$(dirname "$f")")")";; esac
done
test -c /dev/dri/card0
cat >/etc/X11/static.conf <<'CONF'
Section "ServerFlags"
 Option "AutoAddDevices" "false"
 Option "AutoEnableDevices" "false"
EndSection
Section "Device"
 Identifier "Virtual GPU"
 Driver "modesetting"
 Option "AccelMethod" "none"
 Option "kmsdev" "/dev/dri/card0"
EndSection
Section "Screen"
 Identifier "Screen0"
 Device "Virtual GPU"
 DefaultDepth 24
 SubSection "Display"
  Depth 24
  Virtual 1280 800
 EndSubSection
EndSection
CONF
if test -n "$keyboard"; then cat >>/etc/X11/static.conf <<CONF
Section "InputDevice"
 Identifier "Keyboard0"
 Driver "evdev"
 Option "Device" "$keyboard"
 Option "XkbLayout" "us"
EndSection
CONF
fi
if test -n "$mouse"; then cat >>/etc/X11/static.conf <<CONF
Section "InputDevice"
 Identifier "Mouse0"
 Driver "evdev"
 Option "Device" "$mouse"
EndSection
CONF
fi
printf 'Section "ServerLayout"\n Identifier "Layout0"\n Screen "Screen0"\n' >>/etc/X11/static.conf
test -z "$keyboard" || printf ' InputDevice "Keyboard0" "CoreKeyboard"\n' >>/etc/X11/static.conf
test -z "$mouse" || printf ' InputDevice "Mouse0" "CorePointer"\n' >>/etc/X11/static.conf
printf 'EndSection\n' >>/etc/X11/static.conf
export XAUTHORITY=/run/static-xauth DISPLAY=:0
cookie=$(python3 -c 'import secrets;print(secrets.token_hex(16))')
touch "$XAUTHORITY"; chmod 600 "$XAUTHORITY"
xauth -f "$XAUTHORITY" add :0 . "$cookie"
busybox chown 1000:1000 "$XAUTHORITY"
mkdir -p /tmp/.X11-unix; chmod 1777 /tmp/.X11-unix
/usr/lib/xorg/Xorg :0 -config /etc/X11/static.conf -auth "$XAUTHORITY" -logfile /tmp/Xorg.log -noreset -nolisten tcp vt1 >/tmp/Xorg.out 2>&1 &
xp=$!
for i in $(busybox seq 1 25); do if xrandr >/tmp/xrandr 2>&1; then break; fi; sleep 1; done
if ! xrandr; then cat /tmp/Xorg.out /tmp/Xorg.log; exit 1; fi
xrandr --output "$(xrandr | awk '/ connected/{print $1;exit}')" --mode 1280x800 || true
xset s off; xset -dpms || true
echo STATIC_HOME_XORG_OK
busybox su -s /bin/sh workshop -c "/opt/static-home/start-home.sh $mode" &
hp=$!
if echo "$cmd" | grep -q " static.apphouse.proof=1 "; then
  test "$STATIC_HOME_PERSISTENT" = 1
  test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
  test "$(cat /sys/block/vda/serial)" = STATICHOME002
  busybox su -s /bin/sh workshop -c "python3 -B /opt/static-apphouse/guest-proof.py"
  ready=
  for i in $(busybox seq 1 60); do
   title=$(xdotool getactivewindow getwindowname 2>/dev/null || true)
   case "$title" in *'Static OS'*'Home'*) ready=1;break;; esac
   sleep 1
  done
  if test -n "$ready"; then
   xdotool key F11; sleep 2
   echo APPHOUSE_006_HOME_GUI_RENDERED; sleep 3
   xdotool mousemove 640 400 click 1
   for i in $(busybox seq 1 20); do
    title=$(xdotool getactivewindow getwindowname 2>/dev/null || true)
    case "$title" in *'Static Apphouse'*) sleep 12; echo APPHOUSE_006_GUI_OPENED; sleep 5;break;; esac
    sleep 1
   done
  fi
  xdotool key ctrl+q || true
  for i in $(busybox seq 1 12); do kill -0 "$hp" 2>/dev/null || break; sleep 1; done
elif test "$STATIC_TOOLSHED_PROOF" = 1; then
  wait "$hp"
  echo TOOLSHED_GUEST_SESSION_PASS
elif test "$mode" = normal; then wait "$hp" || true; else
  ready=
  for i in $(busybox seq 1 100); do
    win=$(xdotool getactivewindow 2>/dev/null || true)
    if test -n "$win"; then
      title=$(xdotool getwindowname "$win" 2>/dev/null || true)
      case "$title" in *'Static OS'*'Home'*) ready=1; break;; esac
    fi
    if ! kill -0 "$hp" 2>/dev/null; then break; fi
    sleep 1
  done
  if test -z "$ready"; then echo STATIC_HOME_GUI_TITLE_HOLD; xdotool getactivewindow getwindowname 2>&1 || true; cat /home/workshop/.static-home/openbox.log /home/workshop/.static-home/firefox.log 2>/dev/null || true; exit 1; fi
  echo STATIC_HOME_GUI_READY
  echo "WINDOW_TITLE: $title"
  sleep 3
  xdotool key F11; sleep 3
  echo STATIC_HOME_GUI_SCREENSHOT_WINDOW
  sleep 10
  xdotool mousemove 210 400 click 1
  opened=
  for i in $(busybox seq 1 30); do
    title=$(xdotool getactivewindow getwindowname 2>/dev/null || true)
    case "$title" in *'Static Workshop'*'Talk to your tools'*) opened=1; break;; esac
    sleep 1
  done
  if test -z "$opened"; then echo "STATIC_HOME_GUI_ROUTE_HOLD: $title"; exit 1; fi
  echo STATIC_HOME_GUI_NATIVE_WORKSHOP_OPENED
  sleep 5
  xdotool key alt+Left
  sleep 3
  title=$(xdotool getactivewindow getwindowname 2>/dev/null || true)
  case "$title" in *'Static OS'*'Home'*) :;; *) echo "STATIC_HOME_GUI_RETURN_HOLD: $title";exit 1;; esac
  echo STATIC_HOME_GUI_RETURNED
  sleep 5
  xdotool key ctrl+q
  for i in $(busybox seq 1 20); do kill -0 "$hp" 2>/dev/null || break; sleep 1; done
fi
kill "$hp" 2>/dev/null || true
kill "$xp" 2>/dev/null || true
sync
if test "$STATIC_HOME_PERSISTENT" = 1; then busybox mount -o remount,ro / || true; fi
echo STATIC_HOME_SHUTDOWN
busybox poweroff -f
