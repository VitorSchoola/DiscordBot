#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID:-$(id -u)}" -eq 0 ]]; then
    echo "Error: do not run this script as root. Run it as your regular VM user (e.g., vschoola)." >&2
    exit 1
fi

export PATH="${HOME}/.pyenv/shims:${HOME}/.pyenv/bin:${HOME}/.local/bin:${PATH}"
SERVICE_PATH="${HOME}/.pyenv/shims:${HOME}/.pyenv/bin:${HOME}/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

for cmd in git python3 systemctl; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "Error: required command '$cmd' not found." >&2
        exit 1
    fi
done

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_USER="$(id -un)"
SYSTEMCTL_BIN="$(command -v systemctl)"

if [[ -x "$REPO_DIR/.venv/bin/python" ]]; then
    PYTHON_BIN="$REPO_DIR/.venv/bin/python"
elif [[ -x "$REPO_DIR/venv/bin/python" ]]; then
    PYTHON_BIN="$REPO_DIR/venv/bin/python"
elif [[ -x "${HOME}/.pyenv/shims/python3" ]]; then
    PYTHON_BIN="${HOME}/.pyenv/shims/python3"
else
    PYTHON_BIN="$(command -v python3)"
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "Warning: 'ffmpeg' not found in PATH. Voice/audio commands require ffmpeg." >&2
fi

if [[ ! -f "$REPO_DIR/.env" ]]; then
    echo "Warning: '$REPO_DIR/.env' not found. Make sure environment variables are configured." >&2
fi

chmod +x "$REPO_DIR/deploy/update_bot.sh" "$REPO_DIR/deploy/install_systemd.sh" "$REPO_DIR/deploy/logs.sh"

echo "Installing systemd units for user '${RUN_USER}'"
echo "  Repo directory: ${REPO_DIR}"
echo "  Python binary:  ${PYTHON_BIN}"

sudo tee /etc/systemd/system/discordbot.service >/dev/null <<EOF
[Unit]
Description=Discord Bot
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=300
StartLimitBurst=5

[Service]
Type=simple
User=${RUN_USER}
WorkingDirectory=${REPO_DIR}
Environment="PATH=${SERVICE_PATH}"
ExecStart=${PYTHON_BIN} -u ${REPO_DIR}/src/__main__.py
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

sudo tee /etc/systemd/system/discordbot-updater.service >/dev/null <<EOF
[Unit]
Description=Discord Bot Auto-Updater (git pull + restart)
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=${RUN_USER}
WorkingDirectory=${REPO_DIR}
Environment="PATH=${SERVICE_PATH}"
ExecStart=/bin/bash ${REPO_DIR}/deploy/update_bot.sh
StandardOutput=journal
StandardError=journal
EOF

sudo tee /etc/systemd/system/discordbot-updater.timer >/dev/null <<EOF
[Unit]
Description=Check GitHub main branch for Discord Bot updates every minute

[Timer]
OnBootSec=1min
OnUnitActiveSec=1min
AccuracySec=15s
Unit=discordbot-updater.service

[Install]
WantedBy=timers.target
EOF

# Grant passwordless permission strictly to restart discordbot.service.
TMP_SUDOERS="$(mktemp)"
trap 'rm -f "$TMP_SUDOERS"' EXIT
printf '%s ALL=(root) NOPASSWD: %s restart discordbot.service\n' "$RUN_USER" "$SYSTEMCTL_BIN" > "$TMP_SUDOERS"
sudo visudo -cf "$TMP_SUDOERS"
sudo install -m 0440 -o root -g root "$TMP_SUDOERS" /etc/sudoers.d/discordbot-updater

sudo "$SYSTEMCTL_BIN" daemon-reload
sudo "$SYSTEMCTL_BIN" enable --now discordbot.service
sudo "$SYSTEMCTL_BIN" enable --now discordbot-updater.timer

cat <<EOF

Installation complete!

Useful commands:
  Logs do bot (vivo):    bash deploy/logs.sh
  Logs do updater:       bash deploy/logs.sh updater
  Status geral:          bash deploy/logs.sh status
  Apenas erros/avisos:   bash deploy/logs.sh errors
  Acompanhar log.txt:    bash deploy/logs.sh file
  Reiniciar manualmente: sudo systemctl restart discordbot
EOF
