@echo off
rem Stop the hidden v6 preview server (port 8796).
powershell -NoProfile -WindowStyle Hidden -Command "Get-NetTCPConnection -State Listen -LocalPort 8796 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"
