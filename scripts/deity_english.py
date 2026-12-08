"""主神英文名的後備規則：deity_groups.py 對照表沒有英文名時使用。

順序：
1. data/reference/deity_english.csv（人工指定；欄位：主神,主神_英文,備註）
2. 規則：王爺類（X府千歲、X府王爺…）、X府元帥、X府將軍，以及「祖師、尊王、元帥、大帝…」等常見稱號
3. 其餘用漢語拼音（不標聲調），首字大寫

回傳 (英文名, 來源)；來源為「人工」「規則」「拼音」。
"""
import re
from pathlib import Path
import pandas as pd
from pypinyin import lazy_pinyin, Style

ROOT = Path(__file__).resolve().parents[1]
_MANUAL = {}
_mf = ROOT / "data" / "reference" / "deity_english.csv"
if _mf.exists():
    _m = pd.read_csv(_mf, dtype=str).fillna("")
    _MANUAL = dict(zip(_m["主神"], _m["主神_英文"]))

def py(s):
    return "".join(lazy_pinyin(s, style=Style.NORMAL, errors="ignore"))

def py_words(s):
    """兩字一組轉拼音，讓長名稱好讀：保安尊 → Baoan Zun"""
    s = re.sub(r"[^一-鿿]", "", s)
    if not s:
        return ""
    chunks = [s[i:i + 2] for i in range(0, len(s), 2)]
    return " ".join(py(c).capitalize() for c in chunks)

def surnames(s):
    """「張李莫」→ Zhang, Li and Mo"""
    names = [py(c).capitalize() for c in s]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]

RANK = {"大": "Eldest", "二": "Second", "三": "Third", "四": "Fourth", "五": "Fifth", "六": "Sixth", "七": "Seventh", "八": "Eighth", "九": "Ninth"}

# 稱號（後綴）→ 英文；title_first=True 時寫成「Patriarch Bagua」，否則「Baoan Zunwang」
SUFFIX = [
    ("祖師", "Patriarch", True), ("禪師", "Chan Master", True), ("元帥", "Marshal", True), ("將軍", "General", True),
    ("天君", "Heavenly Lord", True), ("星君", "Star Lord", True), ("真人", "Perfected", True), ("仙姑", "Immortal Maiden", True),
    ("夫人", "Lady", True), ("聖母", "Holy Mother", True), ("娘娘", "Niangniang", False), ("大帝", "Emperor", True),
    ("帝君", "Dijun", False), ("尊王", "Zunwang", False), ("聖王", "Sacred King", True), ("王爺", "Wangye", False),
    ("千歲", "Qiansui", False), ("菩薩", "Bodhisattva", False), ("佛", "Buddha", False), ("公", "Gong", False),
]

def english(name):
    if not isinstance(name, str) or not name.strip():
        return "", ""
    n = name.strip()
    if n in _MANUAL and _MANUAL[n]:
        return _MANUAL[n], "人工"
    # 王爺：池府千歲、吳府三千歲、蘇府大王爺、朱李池三府王爺、張李莫府千歲
    m = re.fullmatch(r"([一-鿿]{1,6}?)[一二三四五六]?府([大二三四五六七八九]?)(千歲|王爺|大王爺|王|大王|王公)", n)
    if m:
        who, rank = m.group(1), m.group(2) or ("大" if m.group(3).startswith("大") else "")
        en = f"{surnames(who)} Wangye"
        return (en + f" ({RANK[rank]})" if rank else en), "規則"
    m = re.fullmatch(r"([一-鿿]{1,3}?)[一二三四五]?府(元帥|將軍|太師|太傅|大人)", n)
    if m:
        title = {"元帥": "Marshal", "將軍": "General", "太師": "Grand Preceptor", "太傅": "Grand Tutor", "大人": "Lord"}[m.group(2)]
        return f"{title} {surnames(m.group(1))}", "規則"
    for zh, en, title_first in SUFFIX:
        if n.endswith(zh) and len(n) > len(zh):
            body = py_words(n[: -len(zh)])
            if body:
                return (f"{en} {body}" if title_first else f"{body} {en}"), "規則"
    return py_words(n), "拼音"
