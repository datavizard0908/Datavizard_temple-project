# Datavizard Temple Project

> 專案簡介：**神明住在哪裡？** 以台灣寺廟開放資料製作的互動式資料視覺化網站（課程專案，非商業用途），用資料說「信仰、移民、城市」的故事：今天廟裡拜的神，還記得一百年前住在這裡的人從哪裡來嗎？

## 團隊成員

三位成員共用同一個 GitHub 帳號（`datavizard0908`），commit 訊息或 PR 說明請寫上是誰做的。

成員：Javiis、Paul、Wendy

## 開始使用

```bash
git clone https://github.com/datavizard0908/Datavizard_temple-project.git
cd Datavizard_temple-project
```

第一次使用前，請設定自己的 git 名字與信箱，讓 commit 看得出是誰改的：

```bash
git config --global user.name "你的名字"
git config --global user.email "你的GitHub信箱"
```

## 協作流程

1. 開始工作前先拉最新版：`git pull`
2. 開一個自己的分支，不要直接改 `main`：
   `git switch -c feature/功能名稱`
3. 寫完後 commit 並推上 GitHub：
   `git push -u origin feature/功能名稱`
4. 在 GitHub 開 Pull Request，請另一位成員看過再合併進 `main`
5. 合併後切回 `main` 並更新：`git switch main && git pull`

### 分支命名

- `feature/…`：新功能
- `fix/…`：修 bug
- `docs/…`：文件修改

## 專案結構

```
data/
  raw/          原始資料（不進 repo，由腳本重新下載；含個資）
  processed/    清理後資料（已移除電話、負責人）
  reference/    審核後的對照表（主神正規化、原鄉）
scripts/        資料處理腳本，依編號順序執行
reports/        資料體檢報告，先看 reports/SUMMARY.md
docs/           說明文件（見下方「文件」）
site/           網站
  index.html      故事網站「神明住在哪裡？」（3D 捲動故事，由 11/17 的設計原型接上真實資料）
  3d.html         3D 地理預覽（臺北名廟模型＋地形） （2026-12-18 已移出專案）
  data/           網站讀的資料（07、09、11 產生）
  models/         臺北 3D 名廟模型 GLB（09 產生）
  terrain/        內政部 20 m DTM 地形圖磚（10 產生） （2026-12-18 已移出專案）
run_update.bat    一鍵更新資料與 3D 模型（Windows，雙擊）
start_preview.bat 一鍵開預覽伺服器（Windows，雙擊）
```

### 組員最常改的檔案

| 想做的事 | 改這個檔 | 改完 |
|---|---|---|
| 補或修正某間廟的位置 | `reports/coords_manual.csv`（填 緯度lat、經度lon） | 雙擊 `run_update.bat` |
| 查證、修改 3D 名廟介紹卡 | `data/reference/temple_stories.csv` | 雙擊 `run_update.bat` |
| 指定主神英文名 | `data/reference/deity_english.csv` | 雙擊 `run_update.bat` |
| 指定廟名英文 | `data/reference/manual_english.csv` | 雙擊 `run_update.bat` |

### 文件

- `docs/故事網站說明.md`：故事網站 `site/index.html` 的章節、哪些是真實資料、哪些還是示範
- `docs/3d_resource_guide.html`：3D 資源包（給組員看的總覽頁） （2026-12-18 已移出專案）
- `docs/地理資訊對齊說明.md`：廟宇點位與 3D 模型怎麼對到地圖上（白話版）
- `docs/原鄉延伸層級查證.md`：原鄉「延伸」層級六尊神明的查證紀錄與來源
- `docs/故事B與C_決定紀錄.md`：故事 B 的尺度與範圍、故事 C 俗名對照表（`data/reference/temple_aliases.csv`）
- `docs/3d_models_on_map.md`、`docs/3D建築與地理資訊_資料評估與預覽頁.md`：3D 技術筆記與資料評估 （2026-12-18 已移出專案）

### 重跑資料流程

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt   # macOS／Linux：.venv/bin/pip
```

1. `scripts/01_fetch_temples.py`：下載 data.gov.tw #8203 寺廟 XML（需要 curl）
2. `scripts/02_parse_temples.py`：XML → CSV，移除個資欄位
3. `scripts/03_health_check.py`：體檢報告（缺值、筆數、主神寫法、地址抽樣）
4. `scripts/04_check_coords.py`：座標落區檢查。需先把國土測繪中心鄉鎮界（#7441）的 `TOWN_MOI_*` 解壓到 `data/raw/town_boundary/`
5. `scripts/05_geocode_fix.py`：用 OSM Nominatim 補有問題的座標（每秒 1 次，有快取，全量約 30–40 分鐘）
6. `scripts/06_build_clean.py`：產生分析用資料與網站資料。需先把村里界（#7438）的 `VILLAGE_NLSC_*` 解壓到 `data/raw/village_boundary/`
7. `scripts/07_enrich.py`：主神大類與英文名、英文廟名（Wikidata → 拼音）、座標補點與更正、3D 名廟介紹卡 → `site/data/`
8. （沒有 08）
9. `scripts/09_kmz_to_glb.py`：下載臺北市宗教建築 3D 模型（#121136）並轉成 GLB → `site/models/`、`site/data/models.json`（約 5–10 分鐘）
10. `scripts/10_dtm_to_tiles.py`：內政部 20 m DTM（#176927）轉成地形圖磚 → `site/terrain/`。要先手動下載 757 MB 的全台 DTM，做法寫在腳本開頭。地形不常變，平常不用重跑 （2026-12-18 已移出專案）

11. `scripts/11_build_story_data.py`：把 07 的結果整理成故事網站讀的 `site/data/story_temples.js`（幾秒鐘）

一般只需要重跑 07、09、11：Windows 雙擊 `run_update.bat` 即可。

### 看預覽頁

Windows：雙擊 `start_preview.bat`，視窗不要關。其他系統：

```bash
python -m http.server 8765 --directory site
```

然後開 http://localhost:8765/ （故事網站）。故事網站也可以直接雙擊 `site/index.html` 開啟（需要網路）。資料更新後畫面沒變，按 `Ctrl + Shift + R`。

### 資料來源與授權

- 寺廟：內政部〈全國宗教資訊系統資料－寺廟〉（data.gov.tw #8203），政府資料開放授權條款第 1 版
- 鄉鎮界、村里界：國土測繪中心（#7441、#7438），政府資料開放授權條款第 1 版
- 部分補點座標：© OpenStreetMap 貢獻者，ODbL（`coord_source` 為 `nominatim_*` 的列）
- 部分補點座標：Google 地圖地標（`google_maps`）、國土測繪中心門牌定位（`nlsc_*`）
- 臺北名廟 3D 模型：臺北市政府民政局〈臺北市宗教建築3D模型庫〉（data.gov.tw #121136），政府資料開放授權條款第 1 版
- 地形：內政部〈2025年版全臺灣20公尺網格數值地形模型DTM資料〉（data.gov.tw #176927），政府資料開放授權條款第 1 版
- 歷史地圖：中央研究院人社中心 GIS 專題中心〈臺北百年歷史地圖〉，CC BY-NC（僅限非商業使用）
- 英文廟名：Wikidata（CC0）
- 底圖與城市建物：OpenFreeMap © OpenMapTiles © OpenStreetMap 貢獻者
