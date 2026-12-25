# 專案現況總覽：神明住在哪裡？（2026-12-17）

給接手編輯的人或 AI 先讀這份，再讀 `README.md`。

## 這個資料夾是什麼

- 由 `D:\Claude Tool\Temple project`（本機 git repo，`main` 分支，最後 commit `a7968e5`，2026-12-08）完整複製而來，**排除 `.venv/`**（Python 虛擬環境，可用 `requirements.txt` 重建）。保留 `.git/`，所以 git 歷史還在。
- 另外新增 `claude_ai_artifacts/`：存在 claude.ai 上、本機沒有的成品（文件、座標待修表、早期 3D 頁），見該資料夾的 `README.md`。

## 最新版在哪裡（重要）

| 版本 | 位置 | 日期 |
|---|---|---|
| 故事網站，本機版 | `site/index.html`（資料讀 `site/data/story_temples.js`） | 12/08 |
| 互動原型 v2 | `claude_ai_artifacts/html/v2/index.html` | 12/15 |
| 互動原型 草稿 v3 | `claude_ai_artifacts/html/v3/`（index.html＋baoan_glb.js＋baoan_context.json） | 12/17 |
| 互動原型 草稿 v4 | `claude_ai_artifacts/html/v4/` | 12/18，claude.ai：https://claude.ai/artifact/H4MzeLp8Sq9TUG5NH2eyXa（私人，需在 claude.ai 按分享） |
| 版本 V6（**目前最新**） | `claude_ai_artifacts/html/v6/`（電腦版）＋ `v6/m/`（手機專用版） | 12/21，由 v5 複製後修改，共 40 多項，清單見 `docs/修改紀錄與AI協作揭露_2026-12-21.md`。電腦版：`open_v6.bat` 開啟（埠 8796）。手機版：獨立的一頁，資料由 `m/build.js` 從電腦版抽出（電腦版文字或資料改了要在 `m/` 重跑 `node build.js`）；用 `http://127.0.0.1:8796/mobile_preview.html` 預覽。上架用的複本在 `netlify_v6/` 與 `netlify_v6.zip`，步驟見 `netlify_v6_上架說明.md`。12/21 已上傳 claude.ai：https://claude.ai/artifact/PGASp3jYFgJqdp6fkJu73P（目前私人，需按分享）；尚未上架 Netlify |
| 互動原型 草稿 v5 | `claude_ai_artifacts/html/v5/` | 12/19，依 Google 文件「v4_comments」修改的第一版；12/21 已上傳 claude.ai：https://claude.ai/artifact/F6CWK3nDpatTW5PKj3uPy8（目前私人，需按分享）。修改清單見 `docs/修改紀錄與AI協作揭露_2026-12-19.md` |

v2、v3 比本機 `site/index.html` 新，但它們是把資料直接內嵌進 HTML 的單檔版；v3 另有保安宮 3D 模型（`baoan_glb.js`）與周邊情境資料（`baoan_context.json`）。要繼續開發時，建議以 v3 為設計基準，把內嵌資料改回讀 `site/data/` 的檔案。

## 資料夾地圖

```
site/                網站（index.html 故事網站，12/08 的本機版）
  data/              網站讀的資料：story_temples.js、temples_site.geojson、temples_detail.json、models.json、temple_stories.json
  models/            臺北 3D 名廟 GLB（31 間、39 檔，約 78 MB）
data/
  raw/               原始資料（約 1.3 GB；含寺廟 XML、鄉鎮／村里界、KMZ 模型、DTM；有個資，不進 repo）
  processed/         清理後資料（已移除電話、負責人）
  reference/         人工審核的對照表（可直接編輯：temple_stories.csv、deity_english.csv、manual_english.csv 等）
scripts/             01–11 資料處理腳本（依編號執行；平常只跑 07、09、11 → run_update.bat）
reports/             資料體檢報告（先看 reports/SUMMARY.md）；coords_manual.csv 是人工補座標表
docs/                說明文件；故事網站各章節現況見 docs/故事網站說明.md
claude_ai_artifacts/ claude.ai 上的文件、試算表與 HTML 備份
```

## 目前進度與待辦（整理自 docs/故事網站說明.md 與 claude.ai 文件）

- 資料：全台 12,379 間登記寺廟已清理、正規化主神、補座標；807 間有「原鄉」（核心＋延伸層級）。
- 故事網站：開場、第一、三、五章接真實資料；第二章時間軸、第四章便利商店比較仍是示範。
- 待討論：原始資料沒有建廟年份（時間軸要刪、改寫或只用名廟年份）；第二章文案「台北盆地」應改「臺北市與新北市」；第四→五章捲動時柱子沒收起。
- 待補點：27 間廟只有概略位置（`reports/coords_manual.csv`）；另有 14 間臺北盆地廟待人工確認（`claude_ai_artifacts/sheets/` 的 CSV，Result 欄未填）。
- 待查證：31 間 3D 名廟介紹卡（`data/reference/temple_stories.csv`），松山慈惠堂、福佑宮查不到沿革。
- 3D 地圖尚未接入第五章「自由探索」；地形只涵蓋臺灣本島。

## 怎麼跑

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
run_update.bat        # 重跑 07、09、11
start_preview.bat     # 開 http://localhost:8765/
```

資料來源與授權見 `README.md` 末段（含 CC BY-NC 的歷史地圖，僅限非商業使用）。

## 2026-12-18 整理

早期的 3D 預覽與相關內容已從專案刪除（2026-12-18，使用者確認）；原本有進 git 的檔案仍可從歷史紀錄取回：`site/3d.html`、`site/terrain/`、`scripts/10_dtm_to_tiles.py`、`docs/3d_resource_guide.html`、`docs/3D建築與地理資訊_資料評估與預覽頁.md`、`claude_ai_artifacts/html/` 下的「大廟3D」「臺北3D名廟資源包」「視覺提案」三頁、`v3/_original_download.zip`，以及空的 `prototype/`。

## 2026-12-18 修改

今天對 v4 做了大量修改（效能、地圖、過場、各章內容、3D 廟宇、配色）。完整清單、AI 協作揭露與未完成事項見 `docs/修改紀錄與AI協作揭露_2026-12-18.md`。
