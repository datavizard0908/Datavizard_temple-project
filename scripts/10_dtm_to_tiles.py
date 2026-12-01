"""10：把內政部 20 公尺 DTM 轉成網頁地圖用的地形圖磚（terrarium PNG）。

輸入
  data/raw/dtm20/DEM_tawiwan_V2025.tif
    內政部「2025年版全臺灣20公尺網格數值地形模型DTM資料」（data.gov.tw #176927，政府資料開放授權條款第 1 版）
    不分幅全台檔，下載網址見 data/raw/dtm20/index_2025.csv 的「不分幅_台灣20MDEM(2025)」。
    坐標：TWD97 TM2 121 分帶（EPSG:3826），網格 20 m，只涵蓋臺灣本島（不含澎湖、金門、馬祖）。
輸出
  site/terrain/{z}/{x}/{y}.png    MapLibre raster-dem（encoding: terrarium），zoom 5–12
  site/terrain/meta.json          範圍與產製資訊（3d.html 讀 bounds）

做法
  每張圖磚 256×256 個像素，算出每個像素中心的經緯度 → 轉成 TWD97 坐標 → 在 DTM 網格上做雙線性內插取高度。
  海面與 DTM 沒有資料的地方高度設為 0。
  terrarium 編碼：高度 h（公尺）+ 32768 = R×256 + G + B/256。

需要：numpy、pillow、tifffile、pyproj（requirements.txt）
執行：.venv/Scripts/python scripts/10_dtm_to_tiles.py     約 5–10 分鐘
"""
import json, math, time
from pathlib import Path
import numpy as np
import tifffile
from PIL import Image
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "dtm20" / "DEM_tawiwan_V2025.tif"
OUT = ROOT / "site" / "terrain"
ZMIN, ZMAX = 5, 12
BOUNDS = [119.95, 21.85, 122.05, 25.35]   # 臺灣本島外加一點海面 [西, 南, 東, 北]
NODATA = -32767

tif = tifffile.TiffFile(SRC)
page = tif.pages[0]
E0, N0 = page.tags["ModelTiepointTag"].value[3:5]
RES = page.tags["ModelPixelScaleTag"].value[0]
dem = tifffile.memmap(SRC)                      # (rows, cols) float32，不用整個讀進記憶體
H, W = dem.shape
to_twd97 = Transformer.from_crs("EPSG:4326", "EPSG:3826", always_xy=True)

def tile_range(z):
    n = 2 ** z
    x0 = int((BOUNDS[0] + 180) / 360 * n); x1 = int((BOUNDS[2] + 180) / 360 * n)
    def ty(lat):
        r = math.radians(lat); return int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n)
    return range(x0, x1 + 1), range(ty(BOUNDS[3]), ty(BOUNDS[1]) + 1)

def pixel_lonlat(z, x, y):
    n = 2 ** z
    px = (np.arange(256) + 0.5) / 256
    lon = (x + px) / n * 360 - 180
    lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * (y + px) / n))))
    return np.meshgrid(lon, lat)

def sample(lon, lat):
    e, nn = to_twd97.transform(lon, lat)
    c = (e - E0) / RES - 0.5                    # 像素中心對齊（PixelIsArea）
    r = (N0 - nn) / RES - 0.5
    c0 = np.floor(c).astype(int); r0 = np.floor(r).astype(int)
    fc = c - c0; fr = r - r0
    inside = (c0 >= 0) & (r0 >= 0) & (c0 < W - 1) & (r0 < H - 1)
    out = np.zeros(lon.shape, dtype=np.float32)
    if not inside.any():
        return out
    ci, ri, fci, fri = c0[inside], r0[inside], fc[inside], fr[inside]
    v00 = dem[ri, ci]; v01 = dem[ri, ci + 1]; v10 = dem[ri + 1, ci]; v11 = dem[ri + 1, ci + 1]
    vs = np.stack([v00, v01, v10, v11]).astype(np.float32)
    vs[vs <= NODATA + 1] = 0                    # 沒資料當海平面
    val = (vs[0] * (1 - fci) * (1 - fri) + vs[1] * fci * (1 - fri) + vs[2] * (1 - fci) * fri + vs[3] * fci * fri)
    out[inside] = val
    return out

def encode(h):
    v = np.clip(h, -32768, 32767) + 32768.0
    r = np.floor(v / 256); g = np.floor(v - r * 256); b = np.floor((v - np.floor(v)) * 256)
    return np.dstack([r, g, b]).astype(np.uint8)

t0 = time.time(); count = 0; size = 0
for z in range(ZMIN, ZMAX + 1):
    xs, ys = tile_range(z)
    for x in xs:
        d = OUT / str(z) / str(x); d.mkdir(parents=True, exist_ok=True)
        for y in ys:
            lon, lat = pixel_lonlat(z, x, y)
            p = d / f"{y}.png"
            Image.fromarray(encode(sample(lon, lat)), "RGB").save(p, optimize=True)
            count += 1; size += p.stat().st_size
    print(f"zoom {z}：累計 {count} 張，{size / 1e6:.1f} MB，{time.time() - t0:.0f} 秒", flush=True)

(OUT / "meta.json").write_text(json.dumps({
    "source": "內政部 2025年版全臺灣20公尺網格數值地形模型DTM（data.gov.tw #176927），政府資料開放授權條款第 1 版",
    "encoding": "terrarium", "minzoom": ZMIN, "maxzoom": ZMAX, "bounds": BOUNDS,
    "coverage": "臺灣本島；澎湖、金門、馬祖無資料（高度為 0）", "tiles": count, "bytes": size,
}, ensure_ascii=False, indent=1), encoding="utf-8")
print("完成", count, "張", f"{size / 1e6:.1f} MB")
