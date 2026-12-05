@echo off
cd /d "%~dp0"
if not exist "%~dp0state\logs" mkdir "%~dp0state\logs"
set DO_NOT_TRACK=1
set MOBILEMCP_DISABLE_TELEMETRY=1
set CLAUDE_MEM_ONLINE_OPTIN=false
set SUPERPOWERS_DISABLE_TELEMETRY=1
set OIL_NO_UPDATE_CHECK=1
set IMPECCABLE_PRO=off
"E:\ProgramFile\nodejs\node.exe" "%~dp0watchdog-daemon.mjs" >> "%~dp0state\logs\watchdog.log" 2>&1
