"""11：把真實寺廟資料整理成故事網站（site/index.html）讀的格式。

輸入
  site/data/temples.geojson        07_enrich.py 的輸出（點位、主神、原鄉）
  site/data/temples_detail.json    07_enrich.py 的輸出（英文廟名、主神英文名）
輸出
  site/data/story_temples.js       window.STORY_DATA = {...}
                                   用 <script> 載入，直接雙擊 index.html（file://）也能讀

故事網站用 8 個神明分組上色：媽祖、保生大帝、清水祖師、開漳聖王、三山國王、廣澤尊王、土地公，其餘歸「其他」。
第三章的行政區圓心＝該區廟宇座標的中位數（落在廟宇集中的地方，不會落在山區）。
"""
import json
import statistics
from pathlib import Path

try:
    from pypinyin import lazy_pinyin
except ImportError:  # 沒裝 pypinyin 時英文區名留空，網頁會改顯示中文
    lazy_pinyin = None

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site" / "data"

DEITY_GROUP = {
    "天上聖母": "mazu", "保生大帝": "baosheng", "清水祖師": "qingshui", "開漳聖王": "kaizhang",
    "三山國王": "sanshan", "廣澤尊王": "guangze", "福德正神": "tudi",
}
# 由北到南、本島在前、離島在後
COUNTIES = [
    ("基隆市", "Keelung"), ("臺北市", "Taipei"), ("新北市", "New Taipei"), ("桃園市", "Taoyuan"),
    ("新竹市", "Hsinchu City"), ("新竹縣", "Hsinchu County"), ("苗栗縣", "Miaoli"), ("臺中市", "Taichung"),
    ("彰化縣", "Changhua"), ("南投縣", "Nantou"), ("雲林縣", "Yunlin"), ("嘉義市", "Chiayi City"),
    ("嘉義縣", "Chiayi County"), ("臺南市", "Tainan"), ("高雄市", "Kaohsiung"), ("屏東縣", "Pingtung"),
    ("宜蘭縣", "Yilan"), ("花蓮縣", "Hualien"), ("臺東縣", "Taitung"), ("澎湖縣", "Penghu"),
    ("金門縣", "Kinmen"), ("連江縣", "Lienchiang (Matsu)"),
]
STORY_COUNTIES = ("臺北市", "新北市")  # 第二、三章的範圍
TOWN_EN_FIX = {"淡水區": "Tamsui", "萬華區": "Wanhua", "板橋區": "Banqiao", "永和區": "Yonghe", "中和區": "Zhonghe"}


def town_en(name):
    if name in TOWN_EN_FIX:
        return TOWN_EN_FIX[name]
    if not lazy_pinyin:
        return ""
    base = name[:-1] if name[-1] in "區鄉鎮市" and len(name) > 2 else name
    return "".join(lazy_pinyin(base)).capitalize()


def main():
    feats = json.loads((SITE / "temples.geojson").read_text(encoding="utf-8"))["features"]
    detail = json.loads((SITE / "temples_detail.json").read_text(encoding="utf-8"))
    dcol = {k: i for i, k in enumerate(detail["fields"])}
    drows = detail["rows"]

    county_idx = {c: i for i, (c, _) in enumerate(COUNTIES)}
    towns, town_idx = [], {}
    deities, deity_idx = [], {}
    origins, origin_idx = [""], {"": 0}
    rows, skipped = [], 0
    by_town = {}

    for f in feats:
        p, g = f["properties"], f.get("geometry")
        if not g or not g.get("coordinates"):
            skipped += 1
            continue
        lng, lat = g["coordinates"][:2]
        county, town = p["縣市"], p["鄉鎮市區"]
        if county not in county_idx:
            raise SystemExit(f"未知縣市：{county}（請補進 COUNTIES）")
        tk = (county, town)
        if tk not in town_idx:
            town_idx[tk] = len(towns)
            towns.append([county_idx[county], town, town_en(town)])
        deity = p["主神"] or p["主祀神祇_原始"] or ""
        d = drows.get(str(p["編號"]))
        if deity not in deity_idx:
            deity_idx[deity] = len(deities)
            deities.append([deity, d[dcol["主神_英文"]] if d else "", DEITY_GROUP.get(deity, "other")])
        # 原鄉只採「核心」「延伸」兩個層級（跨族群信仰、信心不足不算原鄉）
        origin = p["原鄉"] if p["原鄉層級"] in ("核心", "延伸") else ""
        if origin not in origin_idx:
            origin_idx[origin] = len(origins)
            origins.append(origin)
        rows.append([
            int(p["編號"]), p["寺廟名稱"], d[dcol["寺廟名稱_英文"]] if d else "",
            deity_idx[deity], round(lng, 5), round(lat, 5),
            town_idx[tk], origin_idx[origin], p["地址"],
        ])
        if county in STORY_COUNTIES:
            by_town.setdefault(tk, []).append((lng, lat))

    districts = []
    for (county, town), pts in sorted(by_town.items(), key=lambda kv: (STORY_COUNTIES.index(kv[0][0]), kv[0][1])):
        districts.append([town_idx[(county, town)],
                          round(statistics.median(x for x, _ in pts), 5),
                          round(statistics.median(y for _, y in pts), 5)])

    summary = json.loads((SITE / "summary.json").read_text(encoding="utf-8"))
    out = {
        "source": "內政部，全國宗教資訊系統資料－寺廟（政府資料開放授權條款第 1 版）",
        "source_modified": summary.get("source_modified", ""),
        "fields": ["id", "name", "name_en", "deity", "lng", "lat", "town", "origin", "address"],
        "counties": [list(c) for c in COUNTIES],
        "towns": towns,
        "deities": deities,
        "origins": origins,
        "districts": districts,
        "rows": rows,
    }
    js = "/* 由 scripts/11_build_story_data.py 產生，請勿手動修改 */\nwindow.STORY_DATA = " + \
        json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n"
    dst = SITE / "story_temples.js"
    dst.write_text(js, encoding="utf-8")
    print(f"寫出 {dst.relative_to(ROOT)}：{len(rows)} 間廟（略過無座標 {skipped}），"
          f"{len(towns)} 個鄉鎮市區，{len(districts)} 個第三章行政區，{len(deities)} 種主神，"
          f"{dst.stat().st_size/1e6:.1f} MB")


if __name__ == "__main__":
    main()
