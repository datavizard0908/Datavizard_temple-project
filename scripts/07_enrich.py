"""07：在清理後的寺廟資料上加入主神大類、英文名稱、補強座標與 3D 模型欄位。

輸入
  data/processed/temples_clean.csv          06_build_clean.py 的輸出
  data/reference/google_fix_validated.csv   Google 地圖補點（只採用 accepted=True）
  data/reference/manual_coords.csv          人工補點（選用；編號,lat,lon,備註）
  data/reference/wikidata_matches.csv       Wikidata 英文名稱對應
  data/reference/manual_english.csv         人工指定的英文名稱（優先於 Wikidata）
  data/reference/taipei_3d_models.csv       臺北市宗教建築 3D 模型（data.gov.tw #121136）
輸出
  data/processed/temples_enriched.csv、temples_enriched.geojson
  reports/coords_manual.csv                 待人工補點的廟（附 Google 地圖連結）；填好的 緯度lat／經度lon 會被讀回，重跑不會覆蓋
  data/reference/nlsc_fix_validated.csv     國土測繪中心門牌定位補點（只採用 accepted=True）
  reports/deity_categories.csv              主神 → 大類、英文名對照（含筆數）
  site/data/temples_site.geojson            網站地圖點位（精簡欄位，3d.html 先載入）
  site/data/temples_detail.json             網站詳細資料（點擊廟宇時才載入）
  site/data/temple_stories.json             3D 名廟介紹卡內容（來自 data/reference/temple_stories.csv）

英文廟名：先用 Wikidata；沒有的話，若有安裝 pypinyin 就自動產生漢語拼音（英文名稱來源=拼音自動產生），
否則留空（英文名稱來源=待補）。安裝：.venv/Scripts/pip install pypinyin
"""
import json, re, sys
from pathlib import Path
from urllib.parse import quote
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent))
from deity_groups import classify, GROUPS

P = ROOT / "data" / "processed"; R = ROOT / "data" / "reference"; REP = ROOT / "reports"
df = pd.read_csv(P / "temples_clean.csv")

# ---- 主神：同一位神的寫法合併、加大類與英文 ----
res = df["主神"].apply(lambda x: pd.Series(classify(x), index=["主神_新", "g", "主神_英文", "大類判定"]))
df["主神_原正規"] = df["主神"]
df["主神"] = res["主神_新"]
df["主神_英文"] = res["主神_英文"]
df["主神英文來源"] = df["主神_英文"].fillna("").ne("").map({True: "對照表", False: ""})
# 對照表沒有英文名的主神：人工表 data/reference/deity_english.csv → 王爺等規則 → 拼音（scripts/deity_english.py）
from deity_english import english as deity_en
_m = df["主神_英文"].fillna("").eq("")
_en = df.loc[_m, "主神"].map(deity_en)
df.loc[_m, "主神_英文"] = _en.str[0].values
df.loc[_m, "主神英文來源"] = _en.str[1].values
df["大類"] = res["g"].map(lambda k: GROUPS[k][0])
df["大類_英文"] = res["g"].map(lambda k: GROUPS[k][1])
df["大類判定"] = res["大類判定"]

# ---- 座標：Google 地圖補點（已驗證）→ 人工補點 ----
df["coord_note"] = ""
gf = R / "google_fix_validated.csv"
if gf.exists():
    g = pd.read_csv(gf)
    g = g[g["accepted"] == True].set_index("編號")
    m = df["編號"].isin(g.index) & (df["coord_flag"] == "概略位置")
    idx = df.loc[m, "編號"]
    df.loc[m, "lat"] = idx.map(g["lat"]).values
    df.loc[m, "lon"] = idx.map(g["lon"]).values
    df.loc[m, "coord_source"] = "google_maps"
    df.loc[m, "coord_precision"] = idx.map(g["coord_precision"]).values
    df.loc[m, "coord_flag"] = pd.NA
    dates = idx.map(g["查詢日期"]) if "查詢日期" in g.columns else pd.Series("2026-11-17", index=idx.index)
    df.loc[m, "coord_note"] = ("Google 地圖地標，名稱與地址已比對（" + dates.fillna("2026-11-17").astype(str) + "）").values
nf = R / "nlsc_fix_validated.csv"
if nf.exists():
    n = pd.read_csv(nf)
    n = n[n["accepted"] == True].set_index("編號")
    m = df["編號"].isin(n.index) & (df["coord_flag"] == "概略位置")
    idx = df.loc[m, "編號"]
    df.loc[m, "lat"] = idx.map(n["lat"]).values
    df.loc[m, "lon"] = idx.map(n["lon"]).values
    df.loc[m, "coord_source"] = "nlsc_門牌"
    df.loc[m, "coord_precision"] = "門牌"
    df.loc[m, "coord_flag"] = pd.NA
    df.loc[m, "coord_note"] = "國土測繪中心門牌定位（2026-11-17）"
# 座標更正：data/reference/coord_corrections.csv（查核發現的錯點；放在人工補點之前，組員之後填的仍優先）
cf = R / "coord_corrections.csv"
if cf.exists():
    cc = pd.read_csv(cf, dtype={"編號": int}).set_index("編號")
    m = df["編號"].isin(cc.index)
    idx = df.loc[m, "編號"]
    for c in ["lat", "lon", "coord_source", "coord_precision"]:
        df.loc[m, c] = idx.map(cc[c]).values
    df.loc[m, "coord_flag"] = idx.map(cc["coord_flag"]).values
    df.loc[m, "coord_note"] = idx.map(cc["備註"]).values
# 人工補點：reports/coords_manual.csv（組員填寫的 lat、lon）與 data/reference/manual_coords.csv
MANUAL_SHEET = REP / "coords_manual.csv"
frames = []
if MANUAL_SHEET.exists():
    ms = pd.read_csv(MANUAL_SHEET, dtype=str)
    ms = ms.rename(columns={"緯度lat": "lat", "經度lon": "lon"})
    frames.append(ms[["編號", "lat", "lon", "備註"]])
mf = R / "manual_coords.csv"
if mf.exists():
    frames.append(pd.read_csv(mf, dtype=str).reindex(columns=["編號", "lat", "lon", "備註"]))
if frames:
    mc = pd.concat(frames)
    mc["lat"] = pd.to_numeric(mc["lat"].astype(str).str.strip(), errors="coerce")
    mc["lon"] = pd.to_numeric(mc["lon"].astype(str).str.strip(), errors="coerce")
    mc = mc.dropna(subset=["lat", "lon"])
    mc = mc[(mc.lat.between(21.8, 26.5)) & (mc.lon.between(118.1, 122.1))]
    mc["編號"] = mc["編號"].astype(float).astype(int)
    mc = mc.drop_duplicates("編號", keep="last").set_index("編號")
    m = df["編號"].isin(mc.index)
    idx = df.loc[m, "編號"]
    df.loc[m, "lat"] = idx.map(mc["lat"]).values
    df.loc[m, "lon"] = idx.map(mc["lon"]).values
    df.loc[m, ["coord_source", "coord_precision"]] = ["manual", "人工確認"]
    df.loc[m, "coord_flag"] = pd.NA
    df.loc[m, "coord_note"] = idx.map(mc["備註"]).fillna("人工補點").values

# ---- 英文廟名 ----
df["寺廟名稱_英文"] = ""; df["英文名稱來源"] = "待補"; df["wikidata"] = ""
wf = R / "wikidata_matches.csv"
if wf.exists():
    w = pd.read_csv(wf).set_index("編號")
    m = df["編號"].isin(w.index)
    df.loc[m, "寺廟名稱_英文"] = df.loc[m, "編號"].map(w["name_en"]).values
    df.loc[m, "wikidata"] = df.loc[m, "編號"].map(w["qid"]).values
    df.loc[m, "英文名稱來源"] = "Wikidata"

mf2 = R / "manual_english.csv"
if mf2.exists():
    me = pd.read_csv(mf2).set_index("編號")
    m = df["編號"].isin(me.index)
    df.loc[m, "寺廟名稱_英文"] = df.loc[m, "編號"].map(me["寺廟名稱_英文"]).values
    df.loc[m, "英文名稱來源"] = df.loc[m, "編號"].map(me["英文名稱來源"]).values

TYPE_EN = [("禪寺", "Chan Temple"), ("精舍", "Vihara"), ("道院", "Taoist Temple"), ("佛堂", "Buddhist Hall"),
           ("講堂", "Lecture Hall"), ("宮", "Temple"), ("廟", "Temple"), ("寺", "Temple"), ("殿", "Temple"),
           ("巖", "Temple"), ("岩", "Temple"), ("庵", "Temple"), ("院", "Temple"), ("府", "Temple"),
           ("觀", "Temple"), ("堂", "Hall"), ("祠", "Shrine"), ("壇", "Altar"), ("亭", "Pavilion")]
try:
    from pypinyin import lazy_pinyin, Style
    def py(s):
        return "".join(lazy_pinyin(s, style=Style.NORMAL, errors="ignore"))
except ImportError:
    py = None

def auto_en(name):
    n = re.sub(r"^財團法人(臺灣省|台灣省)?", "", str(name))
    n = re.sub(r"[（(].*?[）)]", "", n).strip()
    for zh, en in TYPE_EN:
        if n.endswith(zh) and len(n) > len(zh):
            body = n[: -len(zh)]
            break
    else:
        body, en = n, "Temple"
    # 最後兩字通常是廟名本身，前面是地名
    parts = [body[:-2], body[-2:]] if len(body) > 3 else [body]
    words = [py(p).capitalize() for p in parts if p]
    return " ".join(w for w in words if w) + " " + en

if py:
    m = df["寺廟名稱_英文"].fillna("").eq("")
    df.loc[m, "寺廟名稱_英文"] = df.loc[m, "寺廟名稱"].map(auto_en)
    df.loc[m, "英文名稱來源"] = "拼音自動產生"
elif (P / "temples_enriched.csv").exists():  # 這台電腦沒有 pypinyin：沿用上次產生的拼音，避免被洗掉
    prev = pd.read_csv(P / "temples_enriched.csv", dtype=str, usecols=["編號", "寺廟名稱", "寺廟名稱_英文", "英文名稱來源"])
    prev = prev[prev["英文名稱來源"] == "拼音自動產生"]
    prev["編號"] = prev["編號"].astype(int)
    prev = prev.set_index("編號")
    m = df["寺廟名稱_英文"].fillna("").eq("") & df["編號"].isin(prev.index)
    same = df.loc[m, "寺廟名稱"].values == df.loc[m, "編號"].map(prev["寺廟名稱"]).values
    m.loc[m[m].index[~same]] = False
    df.loc[m, "寺廟名稱_英文"] = df.loc[m, "編號"].map(prev["寺廟名稱_英文"]).values
    df.loc[m, "英文名稱來源"] = "拼音自動產生"

# ---- 3D 模型 ----
df["has_3d"] = False; df["model_urls"] = ""
tf = R / "taipei_3d_models.csv"
if tf.exists():
    t = pd.read_csv(tf).dropna(subset=["編號"])
    t["編號"] = t["編號"].astype(int)
    urls = t.groupby("編號")["連結"].apply(lambda s: "|".join(s))
    m = df["編號"].isin(urls.index)
    df.loc[m, "has_3d"] = True
    df.loc[m, "model_urls"] = df.loc[m, "編號"].map(urls).values

# ---- 重複登記（data/reference/duplicates.csv）：原始紀錄保留並標記，網站地圖只畫保留的那一筆 ----
df["重複登記"] = False; df["併入編號"] = ""
dupf = R / "duplicates.csv"
if dupf.exists():
    dp = pd.read_csv(dupf, dtype=str)
    keep = dict(zip(dp["重複編號"].astype(int), dp["保留編號"]))
    m = df["編號"].isin(keep.keys())
    df.loc[m, "重複登記"] = True
    df.loc[m, "併入編號"] = df.loc[m, "編號"].map(keep).values

# ---- 輸出 ----
df.to_csv(P / "temples_enriched.csv", index=False, encoding="utf-8-sig")
props = [c for c in df.columns if c not in ("lat", "lon")]
feats = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(r.lon, 6), round(r.lat, 6)]},
          "properties": {k: (None if pd.isna(getattr(r, k)) else getattr(r, k)) for k in props}}
         for r in df.itertuples() if pd.notna(r.lat)]
(P / "temples_enriched.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats},
                                            ensure_ascii=False, default=str), encoding="utf-8")

# 網站用資料：點位檔只放畫地圖需要的欄位（越小越快），詳細資料另存、點擊時才載入
POINT_FIELDS = ["編號", "寺廟名稱", "大類", "原鄉", "coord_flag", "has_3d"]
DETAIL_FIELDS = ["寺廟名稱_英文", "縣市", "鄉鎮市區", "地址", "主神", "主神_英文", "大類_英文", "原鄉層級", "教別", "coord_source"]
def _v(x):
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    return None if pd.isna(x) or x == "" else x
site_feats, details = [], {}
for r in df.to_dict("records"):
    if pd.isna(r["lat"]) or r["重複登記"]:
        continue
    props = {k: _v(r[k]) for k in POINT_FIELDS}
    props = {k: v for k, v in props.items() if v not in (None, False)}   # 空值不寫，省空間
    site_feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(r["lon"], 5), round(r["lat"], 5)]}, "properties": props})
    details[str(r["編號"])] = [_v(r[k]) for k in DETAIL_FIELDS]
(ROOT / "site" / "data").mkdir(parents=True, exist_ok=True)
(ROOT / "site" / "data" / "temples_site.geojson").write_text(
    json.dumps({"type": "FeatureCollection", "features": site_feats}, ensure_ascii=False, separators=(",", ":"), default=str), encoding="utf-8")
(ROOT / "site" / "data" / "temples_detail.json").write_text(
    json.dumps({"fields": DETAIL_FIELDS, "rows": details}, ensure_ascii=False, separators=(",", ":"), default=str), encoding="utf-8")

# 3D 名廟介紹（資料組填 data/reference/temple_stories.csv）→ site/data/temple_stories.json
sf = R / "temple_stories.csv"
if sf.exists():
    st = pd.read_csv(sf, dtype=str).fillna("")
    stories = {r["編號"]: {"founded": r.get("創建年份", ""), "story_zh": r.get("遷徙故事", ""), "story_en": r.get("migration_story_en", ""),
                           "prayers_zh": r.get("信眾祈求", ""), "prayers_en": r.get("prayers_en", ""), "source": r.get("出處", "")}
               for _, r in st.iterrows()}
    (ROOT / "site" / "data" / "temple_stories.json").write_text(json.dumps(stories, ensure_ascii=False, indent=1), encoding="utf-8")

todo = df[(df["coord_flag"] == "概略位置") & ~df["重複登記"]][["編號", "寺廟名稱", "縣市", "鄉鎮市區", "地址"]].copy()
todo["Google地圖"] = (todo["寺廟名稱"] + " " + todo["地址"]).map(
    lambda q: "https://www.google.com/maps/search/" + quote(q))
todo["緯度lat"] = ""; todo["經度lon"] = ""; todo["備註"] = ""
if MANUAL_SHEET.exists():  # 保留組員已填的內容；已經有確切座標、也沒人填的廟就從表上拿掉
    old = pd.read_csv(MANUAL_SHEET, dtype=str)
    still = set(todo["編號"].astype(str))
    filled = old["緯度lat"].fillna("").str.strip().ne("") | old["經度lon"].fillna("").str.strip().ne("")
    old = old[old["編號"].astype(str).isin(still) | filled]
    todo = pd.concat([old, todo[~todo["編號"].astype(str).isin(old["編號"].astype(str))].astype(str)])
todo.to_csv(MANUAL_SHEET, index=False, encoding="utf-8-sig")

cat = (df.groupby(["大類", "大類_英文", "主神", "主神_英文"], dropna=False).size()
         .reset_index(name="筆數").sort_values(["大類", "筆數"], ascending=[True, False]))
cat.to_csv(REP / "deity_categories.csv", index=False, encoding="utf-8-sig")

print(f"重複登記 {int(df['重複登記'].sum())} 筆（網站不顯示）")
print(f"寺廟 {len(df)} 筆；概略位置剩 {int((df.coord_flag == '概略位置').sum())} 筆；有 3D 模型 {int(df.has_3d.sum())} 間")
print("英文名稱來源：", df["英文名稱來源"].value_counts().to_dict())
print("大類：", df["大類"].value_counts().to_dict())
