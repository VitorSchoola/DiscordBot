#!/usr/bin/env bash
set -euo pipefail

# Prevent overlapping update runs if a previous pip install is still active.
LOCK_FILE="/tmp/discordbot-updater.lock"
exec 9>"$LOCK_FILE"
flock -n 9 || exit 0

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

BRANCH="${DEPLOY_BRANCH:-main}"

git fetch origin "$BRANCH" --quiet

LOCAL_SHA="$(git rev-parse HEAD)"
REMOTE_SHA="$(git rev-parse "origin/$BRANCH")"

if [[ "$LOCAL_SHA" == "$REMOTE_SHA" ]]; then
    exit 0
fi

echo "[$(date -Is)] Update detected on origin/${BRANCH}: ${LOCAL_SHA:0:7} -> ${REMOTE_SHA:0:7}"

git pull --ff-only origin "$BRANCH"

if git diff --name-only "$LOCAL_SHA" "$REMOTE_SHA" -- requirements.txt | grep -q .; then
    echo "[$(date -Is)] requirements.txt changed; updating Python dependencies..."

    IS_VENV=0
    if [[ -x "$REPO_DIR/.venv/bin/python" ]]; then
        PYTHON_BIN="$REPO_DIR/.venv/bin/python"
        IS_VENV=1
    elif [[ -x "$REPO_DIR/venv/bin/python" ]]; then
        PYTHON_BIN="$REPO_DIR/venv/bin/python"
        IS_VENV=1
    else
        PYTHON_BIN="$(command -v python3)"
    fi

    PIP_ARGS=(-r requirements.txt --upgrade)
    if [[ "$IS_VENV" -eq 0 ]] && "$PYTHON_BIN" -m pip install --help 2>/dev/null | grep -q -- '--break-system-packages'; then
        PIP_ARGS=(--break-system-packages "${PIP_ARGS[@]}")
    fi

    "$PYTHON_BIN" -m pip install "${PIP_ARGS[@]}"
fi

SYSTEMCTL_BIN="$(command -v systemctl)"
echo "[$(date -Is)] Restarting discordbot.service..."
sudo -n "$SYSTEMCTL_BIN" restart discordbot.service

echo "[$(date -Is)] Deploy completed (${REMOTE_SHA:0:7})."
