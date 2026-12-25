# Netlify 上架說明（版本 V6，2026-12-21）

## 要上傳的東西

- 資料夾：`netlify_v6/`（39 個檔案，約 25 MB），或同樣內容的壓縮檔 `netlify_v6.zip`（約 15 MB）。兩個擇一即可。
- 內容是 `claude_ai_artifacts/html/v6/` 的複本，拿掉了兩個開發用的檔案（`mobile_preview.html`、`m/build.js`），多了一個 `_headers`（快取設定）。
- 之後 v6 再有修改，要重新產生這個資料夾再上傳一次；`netlify_v6/` 本身不要直接改。

## 上架步驟（不用安裝任何東西）

1. 登入 https://app.netlify.com/ 。
2. 到 Sites（或 Projects）頁面最下方，把 `netlify_v6` 整個資料夾拖進「Drag and drop your site output folder here」的框。也可以直接開 https://app.netlify.com/drop 拖曳。
3. 上傳完成後會得到一個隨機網址，例如 `random-name-123.netlify.app`。
4. 到 Site configuration → Change site name，改成想要的英文名稱。

## 上架後請檢查

- 電腦開網址：看到封面，可以一路捲到最後一頁。
- 手機開同一個網址：會自動轉到 `/m/`，看到手機版。
- 手機版走一次「找你的廟」到領取祝福籤、按下載。
- 定位功能需要 https，Netlify 預設就有。

## 結構

- `/index.html`：電腦版（螢幕寬度 760px 以下會自動轉到手機版；網址加 `?full=1` 可留在電腦版）。
- `/m/index.html`：手機專用版，資料在 `m/data.js`、`m/temples.js`、`m/maps.js`。
- `/img/`：圖片與祝福籤圖檔。其餘 `.js` 是廟的立體模型與照片資料，電腦版需要時才載入。
- 外部資源：字型用 Google Fonts；電腦版另外從 cdnjs、jsDelivr 載入 d3、three.js、Lenis。
