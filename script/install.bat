@echo off
REM ==============================================================================
REM MuseGlimmer - 自動環境構築インストーラー (Windows)
REM ==============================================================================
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0\.." || goto :cd_error

echo ================================================================================
echo 🌟 MuseGlimmer - 自動環境構築インストーラー (Windows)
echo ================================================================================

set "PY_CMD="
py -3.12 -c "import sys; raise SystemExit(sys.version_info[:2] not in ((3, 11), (3, 12)))" >nul 2>&1
if not errorlevel 1 set "PY_CMD=py -3.12"

if not defined PY_CMD (
    py -3.11 -c "import sys; raise SystemExit(sys.version_info[:2] not in ((3, 11), (3, 12)))" >nul 2>&1
    if not errorlevel 1 set "PY_CMD=py -3.11"
)

if not defined PY_CMD (
    python -c "import sys; raise SystemExit(sys.version_info[:2] not in ((3, 11), (3, 12)))" >nul 2>&1
    if not errorlevel 1 set "PY_CMD=python"
)

if not defined PY_CMD (
    echo ❌ 互換性のある Python 3.11 または 3.12 が見つかりません。
    echo    https://www.python.org/ より Python をインストールして再実行してください。
    goto :error
)

echo ✅ 使用する Python: %PY_CMD%

if not exist ".venv\Scripts\python.exe" (
    echo 🔒 独立仮想環境（.venv）を作成しています...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo ❌ 仮想環境の作成に失敗しました。
        goto :error
    )
) else (
    echo ✅ 既存の仮想環境（.venv）を確認しました。
)

if not exist ".venv\Scripts\python.exe" (
    echo ❌ 仮想環境の Python を確認できませんでした。
    goto :error
)

echo 📦 操作画面（Open WebUI）を専用環境にインストールしています...
".venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel
if errorlevel 1 (
    echo ❌ pip などの更新に失敗しました。
    goto :error
)

".venv\Scripts\python.exe" -m pip install open-webui
if errorlevel 1 (
    echo ❌ Open WebUI のインストールに失敗しました。
    goto :error
)

if not exist ".venv\Scripts\open-webui.exe" (
    echo ❌ Open WebUI の実行ファイルを確認できませんでした。
    goto :error
)

if not exist "data\open-webui" (
    mkdir "data\open-webui"
    if errorlevel 1 (
        echo ❌ データ保存フォルダを作成できませんでした。
        goto :error
    )
)

echo ================================================================================
echo 🎉 環境構築が正常に完了しました！
echo    続いて script\download_model.bat で Muse Glimmer を取得してください。
echo ================================================================================
pause
exit /b 0

:cd_error
echo ❌ プロジェクトフォルダへ移動できませんでした。

:error
pause
exit /b 1
