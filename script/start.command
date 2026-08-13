#!/bin/bash
# ==============================================================================
# MuseGlimmer - ワンクリック起動スクリプト (macOS)
# ==============================================================================

set -u

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd) || exit 1
PROJECT_ROOT=$(cd "${SCRIPT_DIR}/.." && pwd) || exit 1
cd "${PROJECT_ROOT}" || exit 1

echo "================================================================================"
echo "🚀 Muse Glimmer サービスを起動しています..."
echo "   ローカルアクセスURL: http://127.0.0.1:8080"
echo "================================================================================"

WEBUI_BIN="${PROJECT_ROOT}/.venv/bin/open-webui"
if [ ! -x "${WEBUI_BIN}" ]; then
    echo "❌ Open WebUI が見つかりません。先に script/install.command を実行してください。"
    exit 1
fi

if ! command -v curl >/dev/null 2>&1; then
    echo "❌ curl が見つからないため、Ollama の接続確認ができません。"
    exit 1
fi

OLLAMA_BIN=""
if command -v ollama >/dev/null 2>&1; then
    OLLAMA_BIN=$(command -v ollama)
elif [ -x "/Applications/Ollama.app/Contents/Resources/ollama" ]; then
    OLLAMA_BIN="/Applications/Ollama.app/Contents/Resources/ollama"
fi

if ! curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
    echo "🦙 Ollama を起動しています..."
    if [ -d "/Applications/Ollama.app" ]; then
        open -a Ollama || {
            echo "❌ Ollama アプリを起動できませんでした。"
            exit 1
        }
    elif [ -n "${OLLAMA_BIN}" ]; then
        "${OLLAMA_BIN}" serve >/dev/null 2>&1 &
    else
        echo "❌ Ollama が見つかりません。Ollama をインストールしてから再実行してください。"
        exit 1
    fi

    READY=0
    WAIT_COUNT=0
    while [ "${WAIT_COUNT}" -lt 30 ]; do
        if curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
            READY=1
            break
        fi
        sleep 1
        WAIT_COUNT=$((WAIT_COUNT + 1))
    done
    if [ "${READY}" -ne 1 ]; then
        echo "❌ 30秒以内に Ollama の起動を確認できませんでした。"
        exit 1
    fi
fi

if lsof -nP -iTCP:8080 -sTCP:LISTEN >/dev/null 2>&1; then
    echo "❌ ポート8080は既に使用されています。既存サービスを確認してから再実行してください。"
    exit 1
fi

mkdir -p "${PROJECT_ROOT}/data/open-webui" || {
    echo "❌ データ保存フォルダを作成できませんでした。"
    exit 1
}

export OLLAMA_BASE_URL="http://127.0.0.1:11434"
export WEBUI_AUTH="True"
export CORS_ALLOW_ORIGIN="http://127.0.0.1:8080"
export DATA_DIR="${PROJECT_ROOT}/data/open-webui"

echo "🖥️ Open WebUI 画面を起動しています..."
"${WEBUI_BIN}" serve --host 127.0.0.1 --port 8080
STATUS=$?
if [ "${STATUS}" -ne 0 ]; then
    echo "❌ Open WebUI がエラー終了しました (終了コード: ${STATUS})。"
fi
exit "${STATUS}"
