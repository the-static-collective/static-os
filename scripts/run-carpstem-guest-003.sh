#!/bin/sh
set -eu
# Direct kernel and derived initrd; no block device, network device, host share, CD or old project source.
# Usage: run-carpstem-guest-003.sh kernel initramfs serial-log
[ "$#" -eq 3 ]
[ ! -e "$3" ]
exec timeout 180 "${QEMU:-qemu-system-x86_64}" -machine pc,accel=tcg -m 1400 -smp 2 -display none -nodefaults -serial "file:$3" -monitor none -no-reboot -nic none -kernel "$1" -initrd "$2" -append 'console=ttyS0,115200 rdinit=/init quiet panic=-1'
