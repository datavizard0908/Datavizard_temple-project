# claude.ai 上的 artifact 備份（2026-12-17）

這個資料夾放的是存在 claude.ai 上、不在本機專案裡的成品。本機專案（上一層資料夾）最後更新是 2026-12-08，claude.ai 上的互動原型比它新。

## 已下載

| 檔案 | 來源 artifact | 最後更新 | 說明 |
|---|---|---|---|
| `docs/神明住在哪裡：待釐清資料整理.md` | [連結](https://claude.ai/artifact/CxzhJf6UZzHFMAbMyx1EFP) | 11/10 | 候選資料集評估、分工清單 |
| `docs/神明住在哪裡：台灣漢人祖籍分布與分類械鬥資料整理.md` | [連結](https://claude.ai/artifact/NSf3Ry11eAoB7bVhqQgmuB) | 11/10 | 祖籍分布、分類械鬥、族群與神明 |
| `sheets/taipei_basin_temples_coordinates_to_fix.csv` | [連結](https://claude.ai/artifact/Q4hChYvkojQNDYbPXWYvvw) | 12/08 | 14 間待人工確認座標的廟（Result 欄尚未填）。另一份「(Copy)」內容完全相同，沒有另存 |
| `html/大廟3D_神明住在哪裡.html` | [連結](https://claude.ai/artifact/XwvvtbdGVZsxzxQARGoLSw) | 11/10 | 早期 three.js 風格化 3D 大廟頁（4 間廟） | （2026-12-18 已移出專案）
| `html/臺北3D名廟資源包.html` | [連結](https://claude.ai/artifact/BA3LawqcuEtgNtU4AeGNJq) | 12/01 | 與 `../docs/3d_resource_guide.html` 內容相同，只多了 claude.ai 的外框 | （2026-12-18 已移出專案）

## 手動下載的互動原型（2026-12-17 從 claude.ai 下載）

| 檔案 | 來源 artifact | 最後更新 | 說明 |
|---|---|---|---|
| `html/v3/`（index.html、baoan_glb.js、baoan_context.json） | [草稿 v3](https://claude.ai/artifact/M9iYwUpx9Z2LwBrDJrAGBZ)（已公開） | **12/17（最新）** | 三個檔的 SHA-256 與 claude.ai 上一致；`_original_download.zip` 是原始下載檔 |
| `html/v2/index.html` | [神明住在哪裡？互動原型](https://claude.ai/artifact/Qum5CiVadJjmGCbnjGvBEP) | 12/15 | 2.7 MB，資料內嵌 |
| `html/視覺提案.html` | [神明住在哪裡 視覺提案](https://claude.ai/artifact/Jd2Cuox8kRaq2nzNowJ1Wz) | 12/01 | 354 KB | （2026-12-18 已移出專案）

v3 三個檔要放在同一資料夾：index.html 會先找 `./baoan.glb`，找不到就讀 `./baoan_glb.js`，並讀 `./baoan_context.json`。直接雙擊開啟時瀏覽器可能擋掉讀 JSON，建議用本機伺服器開（例如在 `html/v3` 執行 `python -m http.server 8766`）。

v3 的 index.html 把鄉鎮界與廟宇統計直接內嵌成 `<script type="application/json" id="towndata">`，所以很大；`baoan_glb.js` 是保安宮 3D 模型（GLB 轉成 JS），`baoan_context.json` 是保安宮周邊的情境資料。
