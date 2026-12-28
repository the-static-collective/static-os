#!/usr/bin/env bash
# A candidate Debian live ISO with an interactive installer. Run ONLY inside a dedicated build VM.
# Source preparation is separate from system image construction and from installation.
set -euo pipefail
[[ $# == 3 && "$1" == '--disposable-build-vm' ]] || { echo "Usage: $0 --disposable-build-vm STAGED_SOURCE NEW_OUTPUT_DIRECTORY"; exit 2; }
[[ "$(id -u)" == 0 ]] || { echo "Use a disposable Debian build VM with root/live-build, not your daily OS."; exit 2; }
for c in python3 lb tar sha256sum; do command -v "$c" >/dev/null || { echo "Missing $c"; exit 2; }; done
HERE="$(cd "$(dirname "$0")" && pwd)"
STAGE="$(realpath "$2")"; OUT="$(realpath -m "$3")"
[[ ! -e "$OUT" ]] || { echo "Refuse existing output"; exit 2; }
python3 "$HERE/forge.py" verify "$STAGE"
test -f "$STAGE/runtime-checks.zip" || { echo "Provide the local runtime checks when staging the source."; exit 2; }
mkdir -p "$OUT"; cd "$OUT"
# Deliberate interactive install support. No preseed, autoinstall, disk target or write-to-device.
lb config --distribution trixie --architectures amd64 --binary-images iso-hybrid --debian-installer live --archive-areas "main"
mkdir -p config/package-lists config/includes.chroot/opt/static-os config/includes.chroot/usr/local/bin
cat > config/package-lists/workshop.list.chroot <<'EOF'
xfce4
lightdm
xorg
firefox-esr
git
python3
python3-pil
python3-venv
nodejs
npm
ffmpeg
ca-certificates
sudo
EOF
# Only source tar payloads from reviewed pinned local checkouts, never an actual private home.
install -m 0644 "$STAGE/"*.tar "$STAGE/stage.json" config/includes.chroot/opt/static-os/
mkdir config/includes.chroot/opt/static-os/source
tar -xf "$STAGE/static-os-source.tar" --no-same-owner --no-same-permissions -C config/includes.chroot/opt/static-os/source
python3 "$HERE/restore-checks.py" "$STAGE/runtime-checks.zip" config/includes.chroot/opt/static-os/source/workshop/offline
install -m 0644 "$STAGE/runtime-checks.zip" config/includes.chroot/opt/static-os/
cat > config/includes.chroot/usr/local/bin/static-workshop <<'EOF'
#!/bin/sh
exec python3 /opt/static-os/source/workshop/offline/workshop.py --furnished "$@"
EOF
chmod 0755 config/includes.chroot/usr/local/bin/static-workshop
cat > config/includes.chroot/usr/local/bin/windowseed <<'EOF'
#!/bin/sh
exec xdg-open /opt/static-os/source/workshop/windowseed/WINDOWSEED.html
EOF
chmod 0755 config/includes.chroot/usr/local/bin/windowseed
lb build
mapfile -t images < <(find . -maxdepth 1 -type f -name '*.iso' -print)
[[ ${#images[@]} == 1 ]] && [[ -s "${images[0]}" ]] || { echo "Expected one nonempty ISO"; exit 2; }
sha256sum "${images[0]}" > image.sha256
printf '%s\n' 'IMAGE_CANDIDATE_ONLY: test in disposable VM, including installer onto disposable virtual disk, then offline launch and rebuild. Never write a physical disk from this script.'
