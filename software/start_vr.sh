#!/usr/bin/env bash
# Start the local Marshall portal and Bittle Studio as desktop user services.
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "${script_dir}/.." && pwd)"
studio_dir="${BITTLE_STUDIO_DIR:-${repo_root}/../bittle_studio}"
portal_unit="marshall-vr-portal.service"
studio_unit="marshall-bittle-studio.service"
mode="${1:---serial}"

case "${mode}" in
  --serial) description="Marshall VR portal (Studio serial)" ;;
  --sim) description="Marshall VR portal (simulation)" ;;
  *) echo "Usage: $0 [--serial|--sim]" >&2; exit 2 ;;
esac
if (($# > 1)); then
  echo "Usage: $0 [--serial|--sim]" >&2
  exit 2
fi

exec 9>"${XDG_RUNTIME_DIR:?Run this script from your Linux desktop session}/marshall-vr.lock"
flock 9
systemctl --user show-environment >/dev/null

if [[ ! -x "${studio_dir}/.venv/bin/python" || ! -f "${studio_dir}/app/server.py" ]]; then
  echo "Bittle Studio is missing or has not been set up in ${studio_dir}." >&2
  exit 1
fi
studio_dir="$(cd "${studio_dir}" && pwd)"
if [[ "${mode}" == --serial ]] &&
   ! grep -Fq '/static/studio-serial.js' "${studio_dir}/app/web/index.html"; then
  echo "Install the Bittle Studio serial hook described in software/README.md first." >&2
  exit 1
fi

check_port() {
  local listeners
  listeners="$(ss -H -ltn "sport = :$1")"
  if [[ -n "${listeners}" ]]; then
    echo "Port $1 is already in use. Stop the existing instance before starting the managed stack." >&2
    exit 1
  fi
}

portal_active=false
studio_active=false
if systemctl --user is-active --quiet "${portal_unit}"; then
  portal_active=true
  if [[ "$(systemctl --user show --property=Description --value "${portal_unit}")" != "${description}" ]]; then
    echo "The portal is running in another mode. Run software/stop_vr.sh before switching modes." >&2
    exit 1
  fi
else
  check_port 8000
  check_port 8443
fi
if systemctl --user is-active --quiet "${studio_unit}"; then
  studio_active=true
else
  check_port 8765
fi

created=()
rollback() {
  local unit
  for unit in "${created[@]}"; do
    if systemctl --user is-active --quiet "${unit}"; then
      systemctl --user stop "${unit}" || true
    fi
  done
}
trap rollback EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

wait_ready() {
  local unit="$1"
  shift
  for ((attempt = 0; attempt < 60; attempt++)); do
    if ! systemctl --user is-active --quiet "${unit}"; then
      break
    fi
    if curl --noproxy '*' --fail --silent --max-time 1 --output /dev/null "$@"; then
      return
    fi
    sleep 1
  done
  echo "${unit} is unavailable. See journalctl --user -u ${unit}." >&2
  return 1
}

if ! "${portal_active}"; then
  systemd-run --user --collect --unit="${portal_unit}" --description="${description}" \
    --property=Type=exec --property=KillMode=mixed --property=TimeoutStopSec=15s \
    --working-directory="${repo_root}" /usr/bin/bash "${script_dir}/run_prototype.sh" "${mode}"
  created+=("${portal_unit}")
fi
wait_ready "${portal_unit}" http://127.0.0.1:8000/
wait_ready "${portal_unit}" --insecure https://127.0.0.1:8443/

if ! "${studio_active}"; then
  studio_args=("${studio_dir}/app/server.py")
  if [[ "${mode}" == --sim ]]; then
    studio_args=("${script_dir}/studio_viewport.py" "${studio_dir}")
  fi
  systemd-run --user --collect --unit="${studio_unit}" --description="Marshall Bittle Studio" \
    --property=Type=exec --property=TimeoutStopSec=15s --working-directory="${studio_dir}" \
    "${studio_dir}/.venv/bin/python" "${studio_args[@]}"
  created+=("${studio_unit}")
fi
wait_ready "${studio_unit}" http://127.0.0.1:8765/api/model
if [[ "${mode}" == --sim ]]; then
  wait_ready "${studio_unit}" http://127.0.0.1:8765/marshall-viewport.js
fi
trap - EXIT INT TERM

lan_ip="$(hostname -I 2>/dev/null | awk '{print $1}' || true)"
printf 'VR portal       https://%s:8443/\n' "${lan_ip:-127.0.0.1}"
printf 'Bittle Studio   http://127.0.0.1:8765/\n'
if [[ "${mode}" == --serial ]]; then
  echo "Connect in Bittle Studio using Bluetooth / USB serial and leave the tab open."
fi
if ! "${studio_active}" && [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]] && command -v xdg-open >/dev/null; then
  xdg-open http://127.0.0.1:8765/ > /dev/null 2>&1 9>&- &
fi
