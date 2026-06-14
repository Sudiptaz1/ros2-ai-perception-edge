#!/usr/bin/env bash
set -euo pipefail

SERVICE_NAME="ros2-ai-perception-edge.service"
SERVICE_SRC="deployment/${SERVICE_NAME}"
SERVICE_DST="/etc/systemd/system/${SERVICE_NAME}"

if [[ ! -f "${SERVICE_SRC}" ]]; then
  echo "Run this script from the repository root. Missing ${SERVICE_SRC}"
  exit 1
fi

sudo cp "${SERVICE_SRC}" "${SERVICE_DST}"
sudo systemctl daemon-reload
sudo systemctl enable "${SERVICE_NAME}"

echo "Installed ${SERVICE_NAME}. Edit ${SERVICE_DST} to set the correct User and WorkingDirectory."
echo "Start with: sudo systemctl start ${SERVICE_NAME}"
echo "Logs: journalctl -u ${SERVICE_NAME} -f"
