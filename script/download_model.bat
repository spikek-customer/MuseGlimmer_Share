@echo off
REM ==============================================================================
REM MuseGlimmer - モデルダウンロード & Ollama 登録ツール (Windows)
REM ==============================================================================
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0\.." || goto :cd_error

echo ================================================================================
echo 📥 Muse Glimmer - モデルダウンロードツール (Windows)
echo ================================================================================

where curl.exe >nul 2>&1
if errorlevel 1 (
    echo ❌ curl.exe が見つからないため、Ollama の接続確認ができません。
    goto :error
)

where ollama.exe >nul 2>&1
if errorlevel 1 (
    echo ❌ Ollama が見つかりません。Ollama をインストールしてから再実行してください。
    goto :error
)

curl.exe -fsS http://127.0.0.1:11434/api/tags >nul 2>&1
if errorlevel 1 (
    echo ⚠️ Ollama が起動していません。Ollama を起動しています...
    start "Ollama" /min ollama serve
    call :wait_for_ollama
    if errorlevel 1 (
        echo ❌ 30秒以内に Ollama の起動を確認できませんでした。
        goto :error
    )
)

if not defined MODEL_TAG set "MODEL_TAG=muse-glimmer:30b-q4_K_M"
echo 📥 対象モデル "%MODEL_TAG%" の取得を開始します...
echo    ※ 容量が約18GB〜20GBあるため、時間がかかります。
echo --------------------------------------------------------------------------------

ollama pull "%MODEL_TAG%"
set "PULL_STATUS=%errorlevel%"
if "%PULL_STATUS%"=="0" (
    echo --------------------------------------------------------------------------------
    echo ✅ Muse Glimmer のダウンロードと登録が完了しました！
    echo ================================================================================
) else (
    echo --------------------------------------------------------------------------------
    echo ⚠️ ダウンロードが中断されました。再実行すると続きから自動で再開されます。
    echo ================================================================================
)
pause
exit /b %PULL_STATUS%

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
