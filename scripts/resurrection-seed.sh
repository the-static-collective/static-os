#!/bin/sh
# Run from a Static OS checkout on an x86-64 Debian or Ubuntu build host.
# Inputs are local. The optional first-time downloads are documented separately.
set -eu
if [ "$#" -ne 3 ] && [ "$#" -ne 4 ]; then
    echo "usage: sh scripts/resurrection-seed.sh TINYCC_CHECKOUT LINUX_KERNEL NEW_SEED_DIRECTORY [MUSL_PREFIX]" >&2
    exit 2
fi
pin=3d75aa81765c1231b00a54249e3febb3619f0fb0
test ! -e "$3"
test -f "$2"
test "$(git -C "$1" rev-parse HEAD)" = "$pin"
git -C "$1" diff --quiet HEAD --
# Export tracked inputs alone. Ignore any earlier generated compiler or Makefile fragments.
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/tcc"
git -C "$1" archive --format=tar -o "$work/tcc.tar" "$pin"
tar -xf "$work/tcc.tar" -C "$work/tcc"
(cd "$work/tcc" && sh configure --prefix=/usr --config-bcheck=no --config-backtrace=no && make -j2 tcc)
if [ "$#" = 4 ]; then
    python3 scripts/static-resurrection.py prepare "$work/tcc" "$3" --kernel "$2" --source-checkout "$1" --musl "$4"
else
    python3 scripts/static-resurrection.py prepare "$work/tcc" "$3" --kernel "$2" --source-checkout "$1"
fi
