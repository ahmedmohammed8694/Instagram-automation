@echo off
title Operator Clipper - Cloudflare Tunnel
cd /d "%~dp0"
if not exist "tools\cloudflared.exe" (
    echo ERROR: tools\cloudflared.exe not found.
    pause
    exit /b 1
)
echo Starting Cloudflare Tunnel to http://127.0.0.1:8765 ...
echo Keep this window open while accessing Operator Clipper remotely.
echo Look for the https://*.trycloudflare.com URL below (keep your ?key=... from start.bat).
echo.
"tools\cloudflared.exe" tunnel --url http://127.0.0.1:8765
pause
