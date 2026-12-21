#!/bin/sh
# Run from the repository root with two clean, local git checkouts.
set -eu
test "$#" = 3 || { echo 'usage: sh scripts/moonkarp-foundation.sh LINUX MUSL NEW_DIRECTORY' >&2; exit 2; }
linux=$(realpath "$1")
musl=$(realpath "$2")
kernel_pin=013075f5de70b3c9e3d12bd3fd15e18faad91552
musl_pin=0784374d561435f7c787a555aeab8ede699ed298
clean_source() {
    test "$(git -C "$1" rev-parse HEAD)" = "$2"
    test -z "$(git -C "$1" status --porcelain --ignored)"
}
clean_source "$linux" "$kernel_pin"
clean_source "$musl" "$musl_pin"
mkdir "$3"
dest=$(realpath "$3")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
jobs=${JOBS:-2}
export KBUILD_BUILD_USER=workshop KBUILD_BUILD_HOST=static KBUILD_BUILD_VERSION=1
export KBUILD_BUILD_TIMESTAMP='2025-01-01 00:00:00 +0000' LC_ALL=C
mkdir "$work/libc"
(cd "$work/libc"
    "$musl/configure" --prefix=/usr --syslibdir=/lib --disable-static
    make -s -j"$jobs"
    make -s DESTDIR="$dest" install)
test -x "$dest/usr/lib/libc.so"
kmake() {
    make -s -C "$linux" O="$work/kernel" ARCH=x86_64 "$@"
}
kmake tinyconfig
config=$work/kernel/.config
"$linux/scripts/config" --file "$config" \
    -e 64BIT -e PRINTK -e TTY -e SERIAL_8250 -e SERIAL_8250_CONSOLE \
    --set-val SERIAL_8250_NR_UARTS 4 --set-val SERIAL_8250_RUNTIME_UARTS 4 \
    -e BLK_DEV_INITRD -e BINFMT_ELF -e MULTIUSER -e FUTEX -e POSIX_TIMERS \
    -e SYSFS -e PROC_FS -e SHMEM -e TMPFS -e SMP -e ACPI -e PCI \
    -d MODULES -d NET -d LOCALVERSION_AUTO -d SYSTEM_TRUSTED_KEYRING
kmake olddefconfig
for option in 64BIT PRINTK TTY SERIAL_8250 SERIAL_8250_CONSOLE BLK_DEV_INITRD BINFMT_ELF FUTEX SMP; do
    grep -x "CONFIG_$option=y" "$config"
done
kmake -j"$jobs" bzImage
cp "$work/kernel/arch/x86/boot/bzImage" "$dest/vmlinuz"
cp "$config" "$dest/kernel.config"
(cd "$dest"
    printf '%s linux\n%s musl\n' "$kernel_pin" "$musl_pin" > sources
    gcc --version | head -1 >> sources
    sha256sum sources kernel.config vmlinuz usr/lib/libc.so usr/lib/crt*.o > SHA256SUMS)
