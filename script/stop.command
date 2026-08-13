#!/bin/bash
# ==============================================================================
# MuseGlimmer - ワンクリック停止スクリプト (macOS)
# ==============================================================================

set -u

pause_if_interactive() {
    if [ -t 0 ]; then
        echo "何かキーを押すと終了します..."
        read -r -n 1 -s
        echo ""
    fi
}

echo "================================================================================"
echo "🛑 MuseGlimmer の Open WebUI を停止しています..."
echo "================================================================================"

PIDS_8080=$(lsof -nP -tiTCP:8080 -sTCP:LISTEN 2>/dev/null || true)
MATCHED_PIDS=""
for PROCESS_ID in ${PIDS_8080}; do
    case "${PROCESS_ID}" in
        ''|*[!0-9]*) continue ;;
    esac
    PROCESS_COMMAND=$(ps -p "${PROCESS_ID}" -o command= 2>/dev/null || true)
    case "${PROCESS_COMMAND}" in
        *open-webui*|*open_webui*) MATCHED_PIDS="${MATCHED_PIDS} ${PROCESS_ID}" ;;
    esac
done

if [ -z "${MATCHED_PIDS}" ]; then
    if [ -n "${PIDS_8080}" ]; then
        echo "⚠️ ポート8080は別のアプリが使用しているため、停止しませんでした。"
    else
        echo "ℹ️ 起動中の Open WebUI はありません。"
    fi
else
    for PROCESS_ID in ${MATCHED_PIDS}; do
        echo "🧹 Open WebUI プロセス (PID: ${PROCESS_ID}) を停止しています..."
        kill -TERM "${PROCESS_ID}" 2>/dev/null || true
    done

    WAIT_COUNT=0
    while [ "${WAIT_COUNT}" -lt 5 ]; do
        STILL_RUNNING=0
        for PROCESS_ID in ${MATCHED_PIDS}; do
            if kill -0 "${PROCESS_ID}" 2>/dev/null; then
                STILL_RUNNING=1
            fi
        done
        [ "${STILL_RUNNING}" -eq 0 ] && break
        sleep 1
        WAIT_COUNT=$((WAIT_COUNT + 1))
    done

    for PROCESS_ID in ${MATCHED_PIDS}; do
        if kill -0 "${PROCESS_ID}" 2>/dev/null; then
            echo "⚠️ 通常停止できなかったため、PID ${PROCESS_ID} を強制停止します。"
            kill -KILL "${PROCESS_ID}" 2>/dev/null || true
        fi
    done
    echo "✅ Open WebUI を停止しました。"
fi

pause_if_interactive
