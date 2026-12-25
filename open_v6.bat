@echo off
rem Open the Temple story site (v6) without keeping a terminal window open.
rem The preview server runs hidden in the background; run "stop_v6_preview.bat" to stop it.
set "PORT=8796"
set "DIR=%~dp0claude_ai_artifacts\html\v6"
powershell -NoProfile -WindowStyle Hidden -Command "if(-not (Get-NetTCPConnection -State Listen -LocalPort %PORT% -ErrorAction SilentlyContinue)){ Start-Process python -ArgumentList '-m','http.server','%PORT%','--bind','127.0.0.1','--directory','\"%DIR%\"' -WindowStyle Hidden; Start-Sleep -Milliseconds 1200 }; Start-Process 'http://127.0.0.1:%PORT%/'"
