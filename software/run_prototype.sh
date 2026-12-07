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

if [[ ! -x "${VENV_PY}" ]]; then
  echo "Creating Python virtual environment in software/.venv ..."
  python3 -m venv "${SCRIPT_DIR}/.venv"
  "${SCRIPT_DIR}/.venv/bin/pip" install -r "${SCRIPT_DIR}/requirements.txt"
fi

if [[ ! -f "${REPO_ROOT}/certs/cert.pem" ]]; then
  bash "${SCRIPT_DIR}/generate_cert.sh"
fi

LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}' || echo '127.0.0.1')"

cleanup() {
  echo ""
  echo "Stopping prototype servers..."
  kill $(jobs -p) 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# 1. Main Server: HTTP :8000 (browser, camera ingest, heat sensor ingest) and
#    HTTPS :8443 (Quest WebXR) in one process, so both show the same live data.
"${VENV_PY}" "${SCRIPT_DIR}/server/main.py" \
  --host 0.0.0.0 \
  --port 8000 \
  --https-port 8443 \
  --ssl-certfile "${REPO_ROOT}/certs/cert.pem" \
  --ssl-keyfile "${REPO_ROOT}/certs/key.pem" &

camera_mode="XIAO / configured MJPEG source"
if [[ ! "${CAMERA_IP:-}${CAMERA_STREAM_URL:-}" =~ [^[:space:]] ]]; then
  # The simulator reconnects if the main server is still starting.
  "${VENV_PY}" "${SCRIPT_DIR}/camera_sim/simulator.py" \
    --host 0.0.0.0 \
    --port 8081 \
    --source synthetic \
    --push "ws://127.0.0.1:8000/ws/camera" &
  camera_mode="Local synthetic simulator"
fi

echo "=================================================================="
echo "Marshall Video & WebXR Prototype Running!"
echo "  - Desktop / Phone (HTTP):  http://${LAN_IP}:8000"
echo "  - Meta Quest (HTTPS/VR):   https://${LAN_IP}:8443"
echo "  - Camera source:          ${camera_mode}"
echo "  - Heat sensor ingest:      POST http://${LAN_IP}:8000/api/sensor"
echo "Press Ctrl+C to stop all servers."
echo "=================================================================="

wait
