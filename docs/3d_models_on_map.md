# 3D 名廟模型：預覽與放上地圖（技術筆記）

> **2026-12-01 更新：** `site/index.html`、`site/map3d.html`、`site/models.html` 已刪除，網站只保留 `site/3d.html`。下文提到這三頁的部分是當時的紀錄。座標對齊的白話說明見 `docs/地理資訊對齊說明.md`。

最後更新：2026-11-17
適用專案：神明住在哪裡？（Where Do the Gods Live?）
本機路徑：`D:\Claude Tool\Temple project`

---

## 1. 現況一覽

| 項目 | 位置 | 說明 |
| --- | --- | --- |
| 原始模型 | `data/raw/3d_kmz/*.kmz` | 臺北市政府民政局「臺北市宗教建築3D模型庫」（data.gov.tw #121136，政府資料開放授權條款第 1 版），SketchUp 匯出的 KMZ（KML＋Collada .dae） |
| 模型清單來源 | `data/reference/taipei_3d_models.csv` | 連結、寺廟編號、名稱、分棟、行政區 |
| 轉檔腳本 | `scripts/09_kmz_to_glb.py` | KMZ → GLB，產生 `site/models/*.glb` 與 `site/data/models.json` |
| 網頁模型 | `site/models/*.glb` | 共 43 個（39 個寺廟＋4 個非寺廟：清真寺與 3 間基督長老教會），總計約 78 MB |
| 模型清單 | `site/data/models.json` | 每筆：`model_id, temple_id, name, part, district, is_temple, file, source_url, lon, lat, heading, size_m, triangles, textures, bytes` |
| 單一模型預覽頁 | `site/models.html` | 用 Google `<model-viewer>`，左側清單點選、可旋轉縮放 |
| 地圖原型頁 | `site/map3d.html` | MapLibre GL＋deck.gl ScenegraphLayer，把模型放到地圖上 |
| 一鍵更新 | `run_update.bat` | 安裝套件 → `07_enrich.py` → `09_kmz_to_glb.py` |

---

## 2. 如何預覽

本機開伺服器（瀏覽器不能直接開 `file://` 讀模型）：

```
cd "D:\Claude Tool\Temple project"
.venv\Scripts\python -m http.server 8765 --directory site
```

- 單一模型預覽：http://localhost:8765/models.html
- 地圖上的 3D 模型：http://localhost:8765/map3d.html
- 關閉伺服器：在 cmd 視窗按 Ctrl + C
- 模型更新後若畫面沒變：Ctrl + Shift + R 強制重新整理（http.server 不會關快取）

注意：
- `.venv` 只是 Python 虛擬環境，不含模型，分享資料夾給 Claude 時要分享整個 `Temple project`。
- Claude 內建瀏覽器可以開 `http://localhost:8765/...`，前提是使用者自己電腦上的伺服器正在執行。
- 把模型發布成 claude.ai artifact 行不通：artifact 不接受 `.glb` 副檔名，改副檔名繞過會被系統擋下，不要再嘗試。

---

## 3. 放上地圖的做法（map3d.html）

技術選擇：既有網站 `site/index.html` 已用 MapLibre GL 4.7.1＋OpenFreeMap dark 底圖，因此疊一層 deck.gl（`deck.MapboxOverlay`，`interleaved: true`），每個模型一個 `ScenegraphLayer`。
（替代方案：three.js 自訂圖層，彈性更大但每個模型要自己算矩陣，目前不需要。）

關鍵設定：

```js
new deck.ScenegraphLayer({
  data: [m],
  scenegraph: m.file,
  getPosition: d => [d.lon, d.lat, 0],
  getOrientation: d => [0, -(d.heading || 0), 90], // KML heading 順時針→deck yaw 逆時針取負；90 把 glTF Y-up 立起來
  sizeScale: 1,                                     // 模型單位已是公尺
  _lighting: "pbr",
  pickable: true
});
```

效能與畫面：
- 縮放 ≥ 15.5 才顯示模型，且只建立「曾進入畫面範圍」的模型圖層（43 個一次載完約 78 MB，手機吃不消）。
- 預設 pitch 60°。
- 關閉底圖所有 `fill-extrusion` 圖層，避免 3D 建物和寺廟模型打架。
- 左上下拉選單可飛到指定寺廟；滑鼠移上去顯示名稱與行政區。

---

## 4. 已修正的錯誤：位置與方向錯誤（2026-11-17）

症狀：模型在地圖上明顯偏位、方向亂轉。

原因（都在 `scripts/09_kmz_to_glb.py`）：

1. **讀錯經緯度與角度。** KMZ 的 `doc.kml` 有兩組座標：
   - `<LookAt>`：Google Earth 攝影機的位置與視角（排在前面）
   - `<Model><Location>` / `<Orientation>`：模型真正的定位點與朝向
   原本用 regex 抓第一個 `<longitude>`/`<latitude>`/`<heading>`，抓到的是攝影機。結果位置偏 5–37 m，角度錯最多超過 180°（例：臺灣省城隍廟 203°、聖靈寺 211°、龍山寺 309.5°）。
   **修正：** 只在 `<Model>…</Model>` 區塊內找 `longitude/latitude/heading`。
2. **原點被移到外框中心。** 原本把頂點減去 `off = [外框中心x, 最低y, 外框中心z]`，但 KML 經緯度指的是 SketchUp 原點，造成大院區偏數十公尺。
   **修正：** `off = np.zeros(3)`，保留原始原點。model-viewer 會自行依外框置中，`models.html` 不受影響。

修正後：所有模型 heading 都約 359.4°（SketchUp 地理定位的正北修正值），位置經地圖檢查：龍山寺（含廣州街側牌坊）、行天宮都正確對齊街道。43 個 GLB 與 `models.json` 已重新產生並寫回。

KMZ 結構備忘：單位多為英吋（`<unit meter="0.0254">`），`Z_UP`；腳本會套上單位與軸向轉換，輸出 glTF 為 Y-up、公尺。轉換後 glTF 的 +x＝東、−z＝北。

---

## 5. 已知限制與待辦

- **山坡上的寺廟會沉入地面。** 指南宮、樟山寺、開漳聖王廟、慈惠堂、護國延平宮、惠濟宮等模型內含 10–15 m 地形高低差（模型最低點 y 約 −10 ～ −15 m），平面底圖上低處會沉到地面下。可選解法：MapLibre 加 terrain（DEM 高程），或對這幾間把底部抬高。
- 多棟／附屬模型（善導寺各殿、慈諴宮 02、惠濟宮牌坊、慈生宮 2、臨濟護國禪寺）原點不在建物範圍內，屬正常：同一寺廟的分棟共用原點。
- 非寺廟模型（`is_temple: false`）在 `models.html` 清單中被過濾掉；`map3d.html` 目前仍會顯示，正式版可依需要過濾。
- `map3d.html` 是原型，尚未併入主站 `index.html` 的章節／自由探索模式；設計規格（紅金配色、顯示創建年代、遷徙故事、主神與祈求項目）待整合。
- 台北以外的寺廟沒有真實模型，依既定設計使用風格化表現。
