#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="${1:-bot}"
LINES="${2:-50}"

usage() {
    cat <<'EOF'
Uso: bash deploy/logs.sh [modo] [linhas]

Modos disponíveis:
  bot      Logs do bot ao vivo (padrão; Ctrl+C para sair)
  updater  Logs das verificações/atualizações automáticas
  status   Status do bot e do timer de atualização
  errors   Apenas avisos e erros recentes do bot
  file     Acompanha o arquivo log.txt do bot ao vivo
  help     Mostra esta ajuda

Exemplos:
  bash deploy/logs.sh
  bash deploy/logs.sh bot 100
  bash deploy/logs.sh updater 30
  bash deploy/logs.sh status
  bash deploy/logs.sh errors
  bash deploy/logs.sh file
EOF
}

run_journalctl() {
    if journalctl -n 1 >/dev/null 2>&1; then
        journalctl "$@"
    else
        sudo journalctl "$@"
    fi
}

case "$MODE" in
    bot)
        run_journalctl -u discordbot.service -n "$LINES" -f
        ;;
    updater)
        run_journalctl -u discordbot-updater.service -n "$LINES" --no-pager
        ;;
    status)
        echo "=== Status do bot ==="
        systemctl status discordbot.service --no-pager || true
        echo ""
        echo "=== Timer de atualização ==="
        systemctl list-timers discordbot-updater.timer --no-pager || true
        ;;
    errors)
        run_journalctl -u discordbot.service -p warning -n "$LINES" --no-pager
        ;;
    file)
        LOG_FILE="$REPO_DIR/log.txt"
        if [[ -f "$LOG_FILE" ]]; then
            tail -n "$LINES" -f "$LOG_FILE"
        else
            echo "Arquivo '$LOG_FILE' ainda não existe."
            exit 1
        fi
        ;;
    -h|--help|help)
        usage
        ;;
    *)
        echo "Modo inválido: '$MODE'" >&2
        echo "" >&2
        usage >&2
        exit 1
        ;;
esac
