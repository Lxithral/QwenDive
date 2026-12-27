@echo off
setlocal EnableExtensions
set "PYTHONUTF8=1"

REM Launch QwenDive-Gateway on Windows (HTTPS/WSS, default 127.0.0.1:8151)
REM Usage: server\scripts\start_gateway.bat [PORT] [HOST]
REM Reads QWENDIVE_* settings from the repo-root .env (same file as the client).

cd /d "%~dp0..\.."
set "PYTHONPATH=%CD%;%PYTHONPATH%"

if exist ".env" (
    for /f "eol=# tokens=1,* delims==" %%a in (.env) do if not "%%~a"=="" set "%%~a=%%~b"
)

if not defined QWENDIVE_CPU_GATEWAY set "QWENDIVE_CPU_GATEWAY=1"

set "PORT=%~1"
if "%PORT%"=="" set "PORT=8151"
set "HOST=%~2"
if "%HOST%"=="" set "HOST=127.0.0.1"

set "CERT_DIR=%QWENDIVE_CERT_DIR%"
if "%CERT_DIR%"=="" set "CERT_DIR=%CD%\certs"

set "OPENSSL=openssl"
where openssl >nul 2>&1
if errorlevel 1 set "OPENSSL=%ProgramFiles%\Git\usr\bin\openssl.exe"

if not exist "%CERT_DIR%\server.key" (
    if not exist "%CERT_DIR%" mkdir "%CERT_DIR%"
    echo [QwenDive] Generating self-signed TLS certificate in "%CERT_DIR%" ...
    "%OPENSSL%" req -x509 -newkey rsa:2048 -nodes -keyout "%CERT_DIR%\server.key" -out "%CERT_DIR%\server.crt" -days 3650 -subj "/CN=qwendive-gateway"
)
if not exist "%CERT_DIR%\server.key" (
    echo [QwenDive] Could not find or generate a TLS certificate. Install Git for Windows or OpenSSL, then retry.
    exit /b 1
)

echo [QwenDive] Gateway listening on wss://%HOST%:%PORT%/ws/skydive-native (Ctrl+C to stop)
python -m uvicorn server.gateway:app --host %HOST% --port %PORT% --ssl-keyfile "%CERT_DIR%\server.key" --ssl-certfile "%CERT_DIR%\server.crt" --ws-max-size 16777216 --ws-per-message-deflate false
