@echo off
cd /d "%~dp0"
echo Temple project preview server is running:
echo   Story site  http://localhost:8765/
echo   3D preview  http://localhost:8765/3d.html
echo Keep this window open while previewing. Close it to stop.
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m http.server 8765 --directory site
) else (
  python -m http.server 8765 --directory site
)
pause
