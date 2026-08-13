@echo off
REM ==============================================================================
REM MuseGlimmer - ワンクリック停止スクリプト (Windows)
REM ==============================================================================
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul

echo ================================================================================
echo 🛑 MuseGlimmer の Open WebUI を停止しています...
echo ================================================================================

where powershell.exe >nul 2>&1
if errorlevel 1 (
    echo ❌ PowerShell が見つからないため、安全に対象プロセスを特定できません。
    pause
    exit /b 1
)

set "FOUND_OPEN_WEBUI="
for /f "usebackq delims=" %%a in (`powershell.exe -NoProfile -Command "$seen = @{}; $connections = Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue; foreach ($connection in $connections) { $owner = [int]$connection.OwningProcess; $processInfo = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $owner) -ErrorAction SilentlyContinue; if (($processInfo.CommandLine -like '*open-webui*' -or $processInfo.CommandLine -like '*open_webui*') -and -not $seen.ContainsKey($owner)) { $seen[$owner] = $true; $owner } }"`) do (
    set "FOUND_OPEN_WEBUI=1"
    echo 🧹 Open WebUI プロセス（PID: %%a）を停止しています...
    taskkill /pid %%a /t >nul 2>&1
    timeout /t 2 /nobreak >nul
    tasklist /fi "PID eq %%a" 2>nul | findstr /R /C:"[ ]%%a[ ]" >nul 2>&1
    if not errorlevel 1 taskkill /f /pid %%a /t >nul 2>&1
)

if defined FOUND_OPEN_WEBUI (
    echo ✅ Open WebUI を停止しました。
) else (
    netstat -aon | findstr /R /C:":8080 .*LISTENING" >nul 2>&1
    if errorlevel 1 (
        echo ℹ️ 起動中の Open WebUI はありません。
    ) else (
        echo ⚠️ ポート8080は別のアプリが使用しているため、停止しませんでした。
    )
)

pause
exit /b 0
