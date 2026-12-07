#!/usr/bin/env bash
# Starts the Main Server (HTTP :8000 + HTTPS :8443) with a real camera or the simulator.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
VENV_PY="${SCRIPT_DIR}/.venv/bin/python"

# The local .env uses Bash assignments and is ignored by Git.
if [[ -f "${REPO_ROOT}/.env" ]]; then
  set -a
  source "${REPO_ROOT}/.env"
  set +a
fi

case "${1:-}" in
  --serial) export BITTLE_STUDIO_SERIAL=1 BITTLE_STUDIO=0 ;;
  --sim) export BITTLE_STUDIO_SERIAL=0 BITTLE_STUDIO=1 ;;
  "") ;;
  *) echo "Usage: $0 [--serial|--sim]" >&2; exit 2 ;;
esac

if [[ ! -x "${VENV_PY}" ]]; then
  echo "Creating Python virtual environment in software/.venv ..."
  python3 -m venv "${SCRIPT_DIR}/.venv"
  "${SCRIPT_DIR}/.venv/bin/pip" install -r "${SCRIPT_DIR}/requirements.txt"
fi

LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}' || true)"
LAN_IP="${LAN_IP:-127.0.0.1}"
cert_root="${REPO_ROOT}/certs"
cert_dir=""
for candidate in "${cert_root}/vr-hotspot" "${cert_root}" "${cert_root}/${LAN_IP}"; do
  if [[ -f "${candidate}/cert.pem" && -f "${candidate}/key.pem" ]] &&
     openssl x509 -in "${candidate}/cert.pem" -noout -checkend 0 >/dev/null &&
     openssl x509 -in "${candidate}/cert.pem" -noout -checkip "${LAN_IP}" | grep -q 'does match'; then
    cert_dir="${candidate}"
    break
  fi
done
if [[ -z "${cert_dir}" ]]; then
  cert_dir="${cert_root}/${LAN_IP}"
  bash "${SCRIPT_DIR}/generate_cert.sh" "${cert_dir}" "${LAN_IP}"
fi

pids=()
cleanup() {
  if ((${#pids[@]})); then
    kill "${pids[@]}" 2>/dev/null || true
    wait "${pids[@]}" 2>/dev/null || true
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 0' TERM

# 1. Main Server: HTTP :8000 (browser, camera ingest, heat sensor ingest) and
#    HTTPS :8443 (Quest WebXR) in one process, so both show the same live data.
"${VENV_PY}" "${SCRIPT_DIR}/server/main.py" \
  --host 0.0.0.0 \
  --port 8000 \
  --https-port 8443 \
  --ssl-certfile "${cert_dir}/cert.pem" \
  --ssl-keyfile "${cert_dir}/key.pem" &
pids+=("$!")

camera_mode="XIAO / configured MJPEG source"
sim_args=()
if [[ "${BITTLE_STUDIO:-}" == 1 ]]; then
  camera_mode="Bittle Studio Perspective viewport"
  sim_args=(--sensor-only)
fi
if [[ ! "${CAMERA_IP:-}${CAMERA_STREAM_URL:-}" =~ [^[:space:]] ]]; then
  # The simulator reconnects if the main server is still starting.
  "${VENV_PY}" "${SCRIPT_DIR}/camera_sim/simulator.py" \
    --host 0.0.0.0 \
    --port 8081 \
    --source synthetic \
    "${sim_args[@]}" \
    --push "ws://127.0.0.1:8000/ws/camera" &
  pids+=("$!")
  if [[ "${BITTLE_STUDIO:-}" != 1 ]]; then
    camera_mode="Local synthetic simulator"
  fi
fi

echo "=================================================================="
echo "Marshall Video & WebXR Prototype Running!"
echo "  - Desktop / Phone (HTTP):  http://${LAN_IP}:8000"
echo "  - Meta Quest (HTTPS/VR):   https://${LAN_IP}:8443"
echo "  - Camera source:          ${camera_mode}"
echo "  - Heat sensor ingest:      POST http://${LAN_IP}:8000/api/sensor"
echo "Press Ctrl+C to stop all servers."
echo "=================================================================="

wait -n "${pids[@]}"
