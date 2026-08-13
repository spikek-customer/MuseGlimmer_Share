#!/bin/bash
# ==============================================================================
# MuseGlimmer - モデルダウンロード & Ollama 登録ツール (macOS)
# ==============================================================================

set -u

pause_if_interactive() {
    if [ -t 0 ]; then
        echo "何かキーを押すと終了します..."
        read -r -n 1 -s
        echo ""
    fi
}

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd) || exit 1
PROJECT_ROOT=$(cd "${SCRIPT_DIR}/.." && pwd) || exit 1
cd "${PROJECT_ROOT}" || exit 1

echo "================================================================================"
echo "📥 Muse Glimmer - モデルダウンロードツール (macOS)"
echo "================================================================================"

command -v curl >/dev/null 2>&1 || {
    echo "❌ curl が見つからないため、Ollama の接続確認ができません。"
    pause_if_interactive
    exit 1
}

OLLAMA_BIN=""
if command -v ollama >/dev/null 2>&1; then
    OLLAMA_BIN=$(command -v ollama)
elif [ -x "/Applications/Ollama.app/Contents/Resources/ollama" ]; then
    OLLAMA_BIN="/Applications/Ollama.app/Contents/Resources/ollama"
fi

if [ -z "${OLLAMA_BIN}" ]; then
    echo "❌ Ollama が見つかりません。Ollama をインストールしてから再実行してください。"
    pause_if_interactive
    exit 1
fi

echo "🦙 Ollama 推論エンジンの接続テスト中..."
if ! curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
    echo "⚠️ Ollama が起動していません。起動しています..."
    if [ -d "/Applications/Ollama.app" ]; then
        open -a Ollama || {
            echo "❌ Ollama アプリを起動できませんでした。"
            pause_if_interactive
            exit 1
        }
    else
        "${OLLAMA_BIN}" serve >/dev/null 2>&1 &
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
        pause_if_interactive
        exit 1
    fi
fi

echo "✅ Ollama との接続に成功しました。"
MODEL_TAG=${MODEL_TAG:-muse-glimmer:30b-q4_K_M}
echo ""
echo "📥 対象モデル '${MODEL_TAG}' の取得を開始します..."
echo "   ※ 容量が約18GB〜20GBあるため、回線速度に応じて時間がかかります。"
echo "--------------------------------------------------------------------------------"

if "${OLLAMA_BIN}" pull "${MODEL_TAG}"; then
    echo "--------------------------------------------------------------------------------"
    echo "✅ Muse Glimmer のダウンロードと登録が完了しました！"
    echo "================================================================================"
    STATUS=0
else
    STATUS=$?
    echo "--------------------------------------------------------------------------------"
    echo "⚠️ ダウンロードが中断されました。再実行すると続きから自動で再開されます。"
    echo "================================================================================"
fi

pause_if_interactive
exit "${STATUS}"
