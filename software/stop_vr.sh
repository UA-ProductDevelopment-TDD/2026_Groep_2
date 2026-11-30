#!/usr/bin/env bash
# Stop only the desktop user services owned by start_vr.sh.
set -euo pipefail

exec 9>"${XDG_RUNTIME_DIR:?Run this script from your Linux desktop session}/marshall-vr.lock"
flock 9
systemctl --user show-environment >/dev/null

result=0
for unit in marshall-vr-portal.service marshall-bittle-studio.service; do
  if systemctl --user is-active --quiet "${unit}"; then
    systemctl --user stop "${unit}" || result=1
  fi
done
if ((result == 0)); then
  echo "Managed VR portal and Bittle Studio are stopped."
fi
exit "${result}"
