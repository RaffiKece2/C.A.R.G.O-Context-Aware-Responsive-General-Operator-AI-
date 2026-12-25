```bat
@echo off
title CARGO Launcher

cd /d "C:\Users\hp\Documents\DATA\AI_cargo\python-agent"

echo.
echo ==================================
echo       C.A.R.G.O AI SYSTEM
echo ==================================
echo.

echo [1] Membuat password baru...

for /f %%P in ('py -c "import secrets; print(secrets.token_hex(32))"') do set "OPENCODE_PASSWORD=%%P"

if not defined OPENCODE_PASSWORD (
    echo [ERROR] Gagal membuat password!
    pause
    exit /b 1
)

set "OPENCODE_SERVER_PASSWORD=%OPENCODE_PASSWORD%"
set "OPENCODE_SERVER_USERNAME=opencode"
set "CARGO_API_TOKEN=C.A.R.G.Obyraffi"

echo [OK] Password berhasil dibuat.
echo.

echo [2] Menjalankan CARGO Main dan Services...

wt.exe -w new --pos 100,0 --size 78,58 ^
new-tab --title "CARGO Main" --startingDirectory "C:\Users\hp\Documents\DATA\AI_cargo\python-agent" cmd /k "py main.py" ^
; new-tab --title "CARGO Python API" --startingDirectory "C:\Users\hp\Documents\DATA\AI_cargo\python-agent/mobile" cmd /k "set CARGO_API_TOKEN=%CARGO_API_TOKEN% && py server.py" ^
; new-tab --title "CARGO Desktop API" --startingDirectory "C:\Users\hp\Documents\DATA\AI_cargo\cargo_dekstop\_internal" cmd /k "set CARGO_API_TOKEN=%CARGO_API_TOKEN% && set ngrok http --url=commorant-womanishly-aliana.ngrok-free.dev 8000" ^
; new-tab --title "OpenCode Server" --startingDirectory "C:\Users\hp\Documents\DATA\AI_cargo\python-agent" cmd /k "set OPENCODE_SERVER_PASSWORD=%OPENCODE_PASSWORD% && set OPENCODE_SERVER_USERNAME=opencode && opencode.cmd serve --hostname 127.0.0.1 --port 4097"


exit /b
```
