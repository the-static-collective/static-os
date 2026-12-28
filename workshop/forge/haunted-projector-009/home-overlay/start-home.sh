#!/bin/sh
set -eu
umask 077
export HOME=/home/workshop USER=workshop LOGNAME=workshop DISPLAY=:0
export XDG_RUNTIME_DIR=$HOME/.run
mkdir -p "$HOME/.static-home" "$HOME/.run" "$HOME/Static-Memory" "$HOME/.browser-profile"
chmod 700 "$HOME/.run" "$HOME/.static-home" "$HOME/.browser-profile"
cd /opt/static-os/source/workshop/offline
python3 workshop.py --furnished --no-browser --port 18765 --store "$HOME/.static-home/archive.sqlite3" --school-store "$HOME/.static-home/school.json" --fleet-store "$HOME/.static-home/fleet.db" --memory-home "$HOME/Static-Memory" >"$HOME/.static-home/workshop.log" 2>&1 &
server=$!
python3 /opt/static-toolshed/furnish_server.py >"$HOME/.static-home/toolshed.log" 2>&1 &
shed=$!
python3 /opt/static-apphouse/apphouse.py --no-browser >"$HOME/.static-home/apphouse.log" 2>&1 &
apphouse=$!
python3 /opt/static-image-foundry/web.py --no-browser --memory-home "$HOME/Static-Memory" >"$HOME/.static-home/image-foundry.log" 2>&1 &
imagefoundry=$!
python3 /opt/static-recording-room/web.py --no-browser >"$HOME/.static-home/recording-room.log" 2>&1 &
recordingroom=$!
python3 /opt/static-projector/web.py --no-browser --memory-home "$HOME/Static-Memory" >"$HOME/.static-home/projector.log" 2>&1 &
projector=$!
trap 'kill "$server" "$shed" "$apphouse" "$imagefoundry" "$recordingroom" "$projector" 2>/dev/null || true; wait "$server" "$shed" "$apphouse" "$imagefoundry" "$recordingroom" "$projector" 2>/dev/null || true' EXIT
python3 /opt/static-home/home.py "${1:-normal}"
# Local browser profile lives with the user's memory; no background network services in this VM.
cat >"$HOME/.browser-profile/user.js" <<'PREF'
user_pref("browser.aboutwelcome.enabled", false);
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("browser.startup.page", 0);
user_pref("browser.tabs.warnOnClose", false);
user_pref("browser.sessionstore.resume_from_crash", false);
user_pref("browser.newtabpage.enabled", false);
user_pref("browser.startup.firstrunSkipsHomepage", true);
user_pref("datareporting.healthreport.uploadEnabled", false);
user_pref("toolkit.telemetry.enabled", false);
user_pref("app.update.auto", false);
user_pref("network.connectivity-service.enabled", false);
user_pref("network.captive-portal-service.enabled", false);
user_pref("browser.safebrowsing.downloads.remote.enabled", false);
user_pref("browser.tabs.inTitlebar", 0);
PREF
# Browser is run as the ordinary workshop user, not root.
openbox >"$HOME/.static-home/openbox.log" 2>&1 &
if test "${STATIC_TOOLSHED_PROOF:-0}" = 1; then
 firefox-esr --marionette --no-remote --profile "$HOME/.browser-profile" "file://$HOME/.static-home/index.html" >"$HOME/.static-home/firefox.log" 2>&1 &
else
 firefox-esr --no-remote --profile "$HOME/.browser-profile" "file://$HOME/.static-home/index.html" >"$HOME/.static-home/firefox.log" 2>&1 &
fi
browser=$!
if test "${STATIC_TOOLSHED_PROOF:-0}" = 1; then
 cd /opt/static-toolshed
 python3 -m unittest test_toolshed -v
 python3 browser-proof-004.py
 # DeleteSession asks the browser to tear down the test session. Ensure browser data is flushed.
 for i in $(busybox seq 1 12); do kill -0 "$browser" 2>/dev/null || break; sleep 1; done
 kill -TERM "$browser" 2>/dev/null || true
 wait "$browser" 2>/dev/null || true
 echo TOOLSHED_USER_SESSION_ENDED
else
 wait "$browser"
fi
