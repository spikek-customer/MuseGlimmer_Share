#!/bin/bash
# ==============================================================================
# MuseGlimmer - 自動環境構築インストーラー (macOS)
# ==============================================================================

set -u

pause_if_interactive() {
    if [ -t 0 ]; then
        echo "何かキーを押すと終了します..."
        read -r -n 1 -s
        echo ""
    fi
}

fail() {
    echo "❌ $1"
    pause_if_interactive
    exit 1
}

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd) || exit 1
PROJECT_ROOT=$(cd "${SCRIPT_DIR}/.." && pwd) || exit 1
cd "${PROJECT_ROOT}" || exit 1

echo "================================================================================"
echo "🌟 MuseGlimmer - 自動環境構築インストーラー (macOS)"
echo "================================================================================"
echo "作業フォルダ: ${PROJECT_ROOT}"
echo "対象モデル: Meta Muse Glimmer"
echo ""

ARCH=$(uname -m)
if [ "${ARCH}" = "arm64" ]; then
    echo "✅ Apple Silicon (${ARCH}) を検出しました。Metal GPU が利用可能です。"
else
    echo "ℹ️ Intel Mac (${ARCH}) を検出しました。"
fi

PYTHON_BIN=""
for CANDIDATE in python3.12 python3.11 python3; do
    if command -v "${CANDIDATE}" >/dev/null 2>&1 && \
        "${CANDIDATE}" -c 'import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] < (3, 13) else 1)' >/dev/null 2>&1; then
        PYTHON_BIN=$(command -v "${CANDIDATE}")
        break
    fi
done

if [ -z "${PYTHON_BIN}" ]; then
    fail "互換性のある Python 3.11 または 3.12 が見つかりません。Python をインストールして再実行してください。"
fi

PYTHON_VERSION=$("${PYTHON_BIN}" --version 2>&1) || fail "Python のバージョンを確認できませんでした。"
echo "✅ 使用する Python: ${PYTHON_BIN} (${PYTHON_VERSION})"

if [ ! -f ".venv/bin/python" ]; then
    echo "🔒 独立仮想環境 (.venv) を作成しています..."
    "${PYTHON_BIN}" -m venv .venv || fail "仮想環境の作成に失敗しました。"
else
    echo "✅ 既存の仮想環境 (.venv) を確認しました。"
fi

VENV_PYTHON="${PROJECT_ROOT}/.venv/bin/python"
[ -x "${VENV_PYTHON}" ] || fail "仮想環境の Python を実行できません。"

echo "📦 操作画面 (Open WebUI) を専用環境にインストールしています..."
"${VENV_PYTHON}" -m pip install --upgrade pip setuptools wheel || fail "pip などの更新に失敗しました。"
"${VENV_PYTHON}" -m pip install open-webui || fail "Open WebUI のインストールに失敗しました。"

if [ ! -x "${PROJECT_ROOT}/.venv/bin/open-webui" ]; then
    fail "Open WebUI の実行ファイルを確認できませんでした。"
fi

mkdir -p "${PROJECT_ROOT}/data/open-webui" || fail "データ保存フォルダを作成できませんでした。"

echo ""
echo "================================================================================"
echo "🎉 環境構築が正常に完了しました！"
echo "   続いて script/download_model.command で Muse Glimmer を取得してください。"
echo "================================================================================"
pause_if_interactive
