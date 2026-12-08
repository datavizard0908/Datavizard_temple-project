@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === 神明住在哪裡：更新資料與 3D 模型 ===
if not exist ".venv\Scripts\python.exe" (
  echo 建立 Python 虛擬環境 .venv ...
  python -m venv .venv || goto :fail
)
echo [1/3] 安裝套件（含拼音工具 pypinyin、圖片處理 pillow）...
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :fail
echo [2/3] 主神大類、英文廟名、座標整合（07_enrich.py）...
".venv\Scripts\python.exe" scripts\07_enrich.py || goto :fail
echo [3/3] 下載 3D 模型並轉成網頁格式 GLB（09_kmz_to_glb.py，第一次約需 5-10 分鐘）...
".venv\Scripts\python.exe" scripts\09_kmz_to_glb.py || goto :fail
echo.
echo 完成！看 3D 預覽：在這個資料夾執行  .venv\Scripts\python -m http.server 8765 --directory site
echo 然後開瀏覽器 http://localhost:8765/3d.html
pause
exit /b 0
:fail
echo.
echo 發生錯誤，請把上面的訊息複製給 Claude。
pause
exit /b 1
