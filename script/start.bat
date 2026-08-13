@echo off
REM ==============================================================================
REM MuseGlimmer - ワンクリック起動スクリプト (Windows)
REM ==============================================================================
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0\.." || goto :cd_error

echo ================================================================================
echo 🚀 Muse Glimmer サービスを起動しています...
echo    ローカルアクセスURL: http://127.0.0.1:8080
echo ================================================================================

if not exist ".venv\Scripts\open-webui.exe" (
    echo ❌ Open WebUI が見つかりません。先に script\install.bat を実行してください。
    goto :error
)

where curl.exe >nul 2>&1
if errorlevel 1 (
    echo ❌ curl.exe が見つからないため、Ollama の接続確認ができません。
    goto :error
)

curl.exe -fsS http://127.0.0.1:11434/api/tags >nul 2>&1
if errorlevel 1 (
    where ollama.exe >nul 2>&1
    if errorlevel 1 (
        echo ❌ Ollama が見つかりません。Ollama をインストールしてから再実行してください。
        goto :error
    )
    echo 🦙 Ollama を起動しています...
    start "Ollama" /min ollama serve
    call :wait_for_ollama
    if errorlevel 1 (
        echo ❌ 30秒以内に Ollama の起動を確認できませんでした。
        goto :error
    )
)

netstat -aon | findstr /R /C:":8080 .*LISTENING" >nul 2>&1
if not errorlevel 1 (
    echo ❌ ポート8080は既に使用されています。既存サービスを確認してから再実行してください。
    goto :error
)

if not exist "data\open-webui" (
    mkdir "data\open-webui"
    if errorlevel 1 (
        echo ❌ データ保存フォルダを作成できませんでした。
        goto :error
    )
)

set "OLLAMA_BASE_URL=http://127.0.0.1:11434"
set "WEBUI_AUTH=True"
set "CORS_ALLOW_ORIGIN=http://127.0.0.1:8080"
set "DATA_DIR=%CD%\data\open-webui"

echo 🖥️ Open WebUI 画面を起動しています...
".venv\Scripts\open-webui.exe" serve --host 127.0.0.1 --port 8080
set "WEBUI_STATUS=%errorlevel%"
if not "%WEBUI_STATUS%"=="0" echo ❌ Open WebUI がエラー終了しました（終了コード: %WEBUI_STATUS%）。
pause
exit /b %WEBUI_STATUS%

:wait_for_ollama
for /L %%i in (1,1,30) do (
    curl.exe -fsS http://127.0.0.1:11434/api/tags >nul 2>&1
    if not errorlevel 1 exit /b 0
    timeout /t 1 /nobreak >nul
)
exit /b 1

:cd_error
echo ❌ プロジェクトフォルダへ移動できませんでした。

:error
pause
exit /b 1
