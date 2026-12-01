"""主神 → 大類（依功能區分）＋英文名稱。2026-11-17 依團隊決定：
- 不同主神保持各自的正規名稱（不合併佛菩薩），大類只用於地圖配色與篩選。
- 大士爺、焦面大士歸「城隍與冥界」（以普度鬼王的功能區分）。
- 原鄉另有欄位，大類不重複表達原鄉。
"""
import re

GROUPS = {  # key: (中文, English)
    "celestial": ("天界尊神", "Celestial Deities"),
    "mazu":      ("媽祖", "Mazu"),
    "wangye":    ("王爺與瘟神", "Wangye and Plague Gods"),
    "earth":     ("土地與境主", "Earth and Local Guardians"),
    "underworld":("城隍與冥界", "City Gods and Underworld"),
    "spirits":   ("陰神與義民", "Unnamed Dead and Martyrs"),
    "buddhist":  ("佛教神佛", "Buddhas and Bodhisattvas"),
    "regional":  ("鄉土守護神", "Regional Patron Gods"),
    "martial":   ("武神與護法", "Martial and Guardian Gods"),
    "enlighten": ("恩主與文教", "Patron Saints and Literary Gods"),
    "women":     ("婦幼與姻緣", "Women, Children and Marriage"),
    "trade":     ("行業與民生", "Trades and Livelihood"),
    "historic":  ("歷史人物", "Deified Historical Figures"),
    "other":     ("其他", "Other"),
}

# 主神正規名稱 → (大類, 英文名)。英文採常見英文文獻寫法，沒有通用譯名者用漢語拼音。
DEITIES = {
 "福德正神":("earth","Tudigong (Earth God)"),"后土":("earth","Houtu"),"土地婆":("earth","Tudipo (Earth Goddess)"),
 "境主公":("earth","Jingzhu Gong (Local Guardian)"),"地基主":("earth","Dijizhu (Household Site Guardian)"),
 "天上聖母":("mazu","Mazu"),
 "釋迦牟尼佛":("buddhist","Shakyamuni Buddha"),"觀世音菩薩":("buddhist","Guanyin"),"阿彌陀佛":("buddhist","Amitabha Buddha"),
 "彌勒佛":("buddhist","Maitreya Buddha"),"藥師佛":("buddhist","Medicine Buddha"),"三寶佛":("buddhist","Three Jewels Buddhas"),
 "西方三聖":("buddhist","Three Saints of the West"),"準提菩薩":("buddhist","Cundi Bodhisattva"),"文殊菩薩":("buddhist","Manjushri"),
 "普賢菩薩":("buddhist","Samantabhadra"),"韋馱菩薩":("buddhist","Skanda (Weituo)"),"大勢至菩薩":("buddhist","Mahasthamaprapta"),
 "虛空藏菩薩":("buddhist","Akashagarbha"),"達摩祖師":("buddhist","Bodhidharma"),"普庵祖師":("buddhist","Pu'an Patriarch"),
 "濟公活佛":("buddhist","Jigong"),"定光古佛":("buddhist","Dingguang Buddha"),"蓮花生大士":("buddhist","Padmasambhava"),
 "四面佛":("buddhist","Four-Faced Buddha"),"毘盧遮那佛":("buddhist","Vairocana Buddha"),"三聖佛":("buddhist","Three Saint Buddhas"),
 "南海佛祖":("buddhist","Guanyin of the South Sea"),"佛祖":("buddhist","Buddha"),"慈航菩薩":("buddhist","Cihang Bodhisattva"),
 "地藏王菩薩":("underworld","Ksitigarbha"),"城隍爺":("underworld","City God"),"霞海城隍":("underworld","Xiahai City God"),
 "安溪城隍":("underworld","Anxi City God"),"東嶽大帝":("underworld","Emperor of Mount Tai"),"大士爺":("underworld","Dashi Ye (Ghost King)"),
 "焦面大士":("underworld","Jiaomian Dashi (Ghost King)"),"十殿閻王":("underworld","Ten Kings of Hell"),"酆都大帝":("underworld","Fengdu Emperor"),
 "閻羅天子":("underworld","King Yama"),
 "有應公類":("spirits","Youying Gong (Unnamed Dead)"),"義民爺":("spirits","Yimin Ye (Righteous Martyrs)"),"大眾媽":("spirits","Dazhong Ma"),
 "大眾公":("spirits","Dazhong Gong"),"大眾爺":("spirits","Dazhong Ye"),"姑娘":("spirits","Guniang (Maiden Spirits)"),"忠義公":("spirits","Zhongyi Gong"),
 "玉皇大帝":("celestial","Jade Emperor"),"三官大帝":("celestial","Three Officials"),"三清道祖":("celestial","Three Pure Ones"),
 "太上老君":("celestial","Laozi (Taishang Laojun)"),"元始天尊":("celestial","Yuanshi Tianzun"),"道德天尊":("celestial","Daode Tianzun"),
 "靈寶天尊":("celestial","Lingbao Tianzun"),"太上道祖":("celestial","Taishang Daozu"),"玄天上帝":("celestial","Xuantian Shangdi"),
 "瑤池金母":("celestial","Queen Mother of the West"),"九天玄女":("celestial","Jiutian Xuannu"),"明明上帝":("celestial","Mingming Shangdi"),
 "無極老母":("celestial","Wuji Laomu (Eternal Mother)"),"張天師":("celestial","Celestial Master Zhang"),"太陽星君":("celestial","Sun God"),
 "太陰娘娘":("celestial","Moon Goddess"),"斗姥元君":("celestial","Doumu"),"紫微大帝":("celestial","Ziwei Emperor"),"女媧娘娘":("celestial","Nuwa"),
 "地母至尊":("celestial","Earth Mother"),"圓通自在天尊":("celestial","Yuantong Zizai Tianzun"),"元始天王":("celestial","Yuanshi Tianwang"),
 "南北斗星君":("celestial","Northern and Southern Dipper Lords"),
 "五府千歲":("wangye","Five Lords (Wufu Qiansui)"),"五福大帝":("wangye","Five Blessings Emperors"),"五年千歲":("wangye","Wunian Qiansui"),
 "諸府千歲":("wangye","Various Wangye"),"三府千歲":("wangye","Three Lords (Sanfu Qiansui)"),"七府千歲":("wangye","Seven Lords (Qifu Qiansui)"),
 "王爺":("wangye","Wangye"),"十二瘟王":("wangye","Twelve Plague Kings"),
 "保生大帝":("regional","Baosheng Dadi"),"清水祖師":("regional","Qingshui Zushi"),"開漳聖王":("regional","Kaizhang Shengwang"),
 "三山國王":("regional","Three Mountain Kings"),"廣澤尊王":("regional","Guangze Zunwang"),"靈安尊王":("regional","Ling'an Zunwang (Qingshan Wang)"),
 "保儀尊王":("regional","Baoyi Zunwang"),"保儀大夫":("regional","Baoyi Dafu"),"慚愧祖師":("regional","Cankui Zushi"),"法主公":("regional","Fazhu Gong"),
 "顯應祖師":("regional","Xianying Zushi"),"三代祖師":("regional","Sandai Zushi"),"輔順將軍":("regional","Fushun Jiangjun"),
 "中壇元帥":("martial","Nezha"),"齊天大聖":("martial","Sun Wukong"),"五顯大帝":("martial","Wuxian Dadi"),"玄壇元帥":("martial","Xuantan Marshal"),
 "謝府元帥":("martial","Marshal Xie"),"楊府元帥":("martial","Marshal Yang"),"趙府元帥":("martial","Marshal Zhao"),"康府元帥":("martial","Marshal Kang"),
 "元帥爺":("martial","Yuanshuai Ye"),"虎爺":("martial","Tiger God"),"二郎神":("martial","Erlang Shen"),
 "關聖帝君":("enlighten","Guan Yu (Guansheng Dijun)"),"孚佑帝君":("enlighten","Lu Dongbin"),"文昌帝君":("enlighten","Wenchang Dijun"),
 "三恩主":("enlighten","Three Patron Saints"),"五恩主":("enlighten","Five Patron Saints"),"司命真君":("enlighten","Kitchen God"),
 "至聖先師":("enlighten","Confucius"),"魁星":("enlighten","Kui Xing"),"倉頡":("enlighten","Cangjie"),"朱子":("enlighten","Zhu Xi"),
 "註生娘娘":("women","Zhusheng Niangniang"),"順天聖母":("women","Shuntian Shengmu (Lady Linshui)"),"臨水夫人":("women","Lady Linshui"),
 "三奶夫人":("women","Three Ladies"),"七娘媽":("women","Qiniang Ma"),"月下老人":("women","Yuelao (Matchmaker God)"),
 "神農大帝":("trade","Shennong"),"巧聖先師":("trade","Lu Ban"),"田都元帥":("trade","Tiandu Yuanshuai"),"西秦王爺":("trade","Xiqin Wangye"),
 "華佗仙師":("trade","Hua Tuo"),"水仙尊王":("trade","Water Immortal Kings"),"財神":("trade","God of Wealth"),"九龍三公":("trade","Jiulong Sangong"),
 "延平郡王":("historic","Koxinga"),"開台尊王":("historic","Kaitai Zunwang (Koxinga)"),"岳武穆王":("historic","Yue Fei"),
 "軒轅黃帝":("historic","Yellow Emperor"),"吳鳳":("historic","Wu Feng"),"武安尊王":("historic","Wu'an Zunwang"),"白馬尊王":("historic","Baima Zunwang"),
 "古公三王":("historic","Gugong Sanwang"),
}

# 同一位神的寫法差異（只合併同一位神，不合併不同的神）
ALIASES = {
 "阿彌佗佛":"阿彌陀佛","如來佛祖":"釋迦牟尼佛","三寶佛祖":"三寶佛","西方三聖佛":"西方三聖","準提佛母":"準提菩薩","准提菩薩":"準提菩薩",
 "準提大菩薩":"準提菩薩","準提王菩薩":"準提菩薩","佛母準提王菩薩":"準提菩薩","普庵佛祖":"普庵祖師","普唵佛祖":"普庵祖師","普庵祖佛":"普庵祖師",
 "普庵菩薩":"普庵祖師","文殊師利菩薩":"文殊菩薩","藥師琉璃光佛":"藥師佛","道濟古佛":"濟公活佛","道濟仙師":"濟公活佛","圓通大士":"觀世音菩薩",
 "巧聖仙師":"巧聖先師","魯班公":"巧聖先師","太上李老君":"太上老君","三清祖師":"三清道祖","王爺公":"王爺","大眾媽神":"大眾媽",
}
ALIASES.update({
 "山西夫子":"關聖帝君","伏魔大帝":"關聖帝君","三尊恩主":"三恩主","三聖恩主":"三恩主","呂仙祖":"孚佑帝君","陳靖姑":"臨水夫人",
 "藥師琉璃光如來":"藥師佛","道濟禪師":"濟公活佛","吳鳳公":"吳鳳","開山聖王":"延平郡王","國聖爺":"延平郡王","岳飛":"岳武穆王",
 "張巡":"保儀尊王","司命灶君":"司命真君","二郎神君":"二郎神","正一天師":"張天師","天師大帝":"張天師","水仙王":"水仙尊王",
 "五顯靈官大帝":"五顯大帝","田督元帥":"田都元帥","大聖爺":"齊天大聖","代天巡狩":"王爺","五路財神":"財神","孔子":"至聖先師",
 "地母":"地母至尊","地母尊神":"地母至尊","地母娘娘":"地母至尊","聖公聖媽":"有應公類","聖媽":"有應公類","萬姓爺":"有應公類",
 "黃帝":"軒轅黃帝","開天炎帝":"神農大帝","包青天":"包府千歲",
})
for _s in "池朱李吳蘇溫金邢刑康范蕭雷包薛何伍黃周劉徐郭厲":
    ALIASES.setdefault(f"{_s}王爺", f"{_s}府千歲"); ALIASES.setdefault(f"{_s}王", f"{_s}府千歲")
DEITIES.update({"伽藍尊王":("buddhist","Sangharama (Qielan)"),"鍾馗":("underworld","Zhong Kui"),"華嚴三聖":("buddhist","Three Saints of Huayan"),
 "王禪老祖":("celestial","Wang Chan Laozu (Guiguzi)"),"鴻鈞老祖":("celestial","Hongjun Laozu"),"盤古萬歲":("celestial","Pangu"),
 "三一教主":("enlighten","Lin Zhao'en (Three-in-One Teaching)"),"阿立祖":("other","Alizu (Siraya Ancestral Spirit)"),
 "大宋三忠王":("historic","Three Loyal Kings of Song"),"趙子龍":("historic","Zhao Yun"),"周倉爺":("martial","Zhou Cang"),
 "王孫大使":("wangye","Wangsun Dashi"),"李鐵拐":("celestial","Li Tieguai"),"包府千歲":("wangye","Lord Bao (Bao Zheng)")})

# 長尾規則：(正則, 大類)。只決定大類，不改主神名稱。
GROUP_RULES = [
 (r"大士", "underworld"), (r"城隍|閻|冥|東嶽|酆都|范府將軍|謝府將軍|七爺|八爺", "underworld"),
 (r"媽祖|聖母媽|湄", "mazu"),
 (r"府.{0,2}千歲|王爺|千歲|瘟", "wangye"),
 (r"福德|土地|伯公|境主|地基", "earth"),
 (r"萬善|有應|萬應|百姓|大眾|義民|姑娘|陰|靈骨|將軍公|聖公|聖媽|義勇|忠勇|英靈|骨", "spirits"),
 (r"佛|菩薩|觀音|如來|羅漢|尊者|禪師|和尚|祖師(?!公)", "buddhist"),
 (r"元帥|將軍|太子|大聖|天王|護法|靈官", "martial"),
 (r"恩主|帝君|文昌|夫子|先師|孔|魁", "enlighten"),
 (r"註生|夫人|娘娘|月老|七娘|婆姐|床母", "women"),
 (r"神農|五穀|藥王|仙師|財神|水仙", "trade"),
 (r"天尊|上帝|大帝|星君|玉皇|老母|金母|天公|三清|老君|真人|真君|仙姑|仙翁|仙公", "celestial"),
 (r"聖王|尊王|國王|公$", "regional"),
]

def classify(main):
    """回傳 (主神正規名稱, 大類key, 英文名, 大類判定方式)"""
    if not isinstance(main, str) or not main.strip():
        return main, "other", "", "缺值"
    name = ALIASES.get(main, main)
    if name in DEITIES:
        g, en = DEITIES[name]
        return name, g, en, "對照表"
    m = re.match(r"^(.{1,4})府(千歲|王爺|大王爺|三千歲|三王爺)$", name)
    if m:
        return name, "wangye", "", "府號王爺"
    for pat, g in GROUP_RULES:
        if re.search(pat, name):
            return name, g, "", "規則"
    return name, "other", "", "未分類"

# ---- 2026-11-24 第二輪：清查「其他」397 間 ----
# (1) 同一位神的錯字、別稱：併到正規名稱
ALIASES.update({
 "關二爺":"關聖帝君","關雲長":"關聖帝君","褔德正神":"福德正神","福神正神":"福德正神","閰羅天子":"閻羅天子",
 "陳靖姑三姐妹":"三奶夫人","三奶娘":"三奶夫人","順天聖母陳靖姑":"順天聖母","女媧娘神":"女媧娘娘","女媧娘":"女媧娘娘",
 "鴻鈞道祖":"鴻鈞老祖","魯班":"巧聖先師","灶君爺":"司命真君","鬼谷子":"王禪老祖","子龍爺":"趙子龍","周倉聖爺":"周倉爺",
 "伽藍尊神":"伽藍尊王","伽藍爺":"伽藍尊王","關呂張三聖":"三恩主","包公尊主":"包府千歲","包公聖祖":"包府千歲",
 "虛空地母":"地母至尊","無上虛空地母慈尊":"地母至尊","無上虛空地母至尊":"地母至尊","西王聖母":"瑤池金母","王母":"瑤池金母",
 "趙公明":"玄壇元帥","寒單爺":"玄壇元帥","黃帝老祖":"軒轅黃帝","黃帝道祖":"軒轅黃帝","太上始祖軒轅黃帝":"軒轅黃帝",
 "太上道祖軒轅黃帝":"軒轅黃帝","張聖君":"法主公","古公三聖":"古公三王","娑婆三聖西方三聖":"西方三聖","郭子儀":"汾陽王郭子儀",
})
DEITIES.update({"汾陽王郭子儀":("historic","Guo Ziyi"),"韓愈":("enlighten","Han Yu"),"盤古":("celestial","Pangu")})

# (2) 保留原名、只依功能指定大類（僅用於原本歸不了類的主神，不影響其他廟）
_EXTRA = {
 "celestial": "盤古帝王 盤古爺 盤古聖帝 盤古開天祖 磐古聖帝 太白金星 李太白金星 太白金仙 太白神君 李府仙祖 余仙祖 石明仙祖 李仙祖 泰山仙祖 "
   "吳公真仙 董公真仙 董公真仙迦昆羅王 宇宙母娘 鳳凰母娘 鳳凰元母 五母 神母 太上皇母 九天玄母 九天真王 九天三聖帝 九天四聖帝 九聖帝 "
   "開天聖帝 南天聖帝 玄德聖帝 大夏聖帝 文賢聖帝 黃皇聖帝 護界聖帝 開國仙帝 青雲仙帝 開天萬歲 空中萬歲 通天教主 通天聖主 混元聖祖 "
   "混元老祖 混玄聖祖 混元玄玄上尊 玄玄上人 宇宙三祖 一炁宗主 一氣宗主 一旡宗主 一炁玄童 乾元一炁至上至尊 至尊 天羅至尊 "
   "天上主宰大原靈聖位 太上道尊 聖祖 伏羲氏 天皇 都天靈聖 都天聖君 南斗天神 三光 三十六天罡 虛空三十六天童 天德聖母 天上三聖母 "
   "太元聖母 玉二聖母 慧妙聖母 三令聖母 開基聖母 八仙 三仙女 風神爺 水德聖君 甘露神 天符神 林聖四帝 萬年神 泰山",
 "mazu": "娘媽 小祖娘媽",
 "wangye": "楊府太師 林太師 江府太師 太師爺 蕭府太傅 蕭太傅 蕭府公祖 大使爺 大二使爺 黃二大使 岑府大使 王府大使 馬使爺 黃府天使 "
   "遊巡七府大王 遊巡七王 北府五王 五王 五年王 五王代天巡守 白府代天巡狩 吳府三王 三王太歲 五尊恩王 三尊恩王 五尊恩祖 周府老爺 王府老爺 "
   "福王老爺 溫府 池府 朱府 池 朱 金 蘇 張 李朱池 塩糖池 池府四公子爺 公子爺 千秋爺 千眾爺 金府帝爺 倪府大人 刑府大人 楊府爺 楊府大神 "
   "楊府三大神 楊府六使 楊公八使 楊府二太保 黃府太保 鄭府聖侯 南府鯤鯓 林府駙馬 戴代王 鄧府天神 天下巡按君 五帝爺 顯靈五帝 天遷五帝 "
   "天僊伍帝 五天聖帝 五福神 五福天仙 五毒神 周大王 趙大王 老頭大王 張王 張府厲王 周黃府先鋒 正官正王 王孫大二 北極先天朱王",
 "earth": "福神像 本埔八卦福神像 公王 石頭公王 石聖爺 石太保 石碑 檨仔王 松王 竹仔腳祖 山王聖君 山有神君 皇靈地祗",
 "spirits": "萬聖爺 清雲萬聖爺 萬士爺 好漢爺 義士爺 忠義公碑 忠義烈士 清朝末年戰亡官兵 節孝貞烈婦 人頭爺 應公應媽 陌姓公陌姓婆 "
   "九郎公神龕 莊公阿賽之香位 義善姑 辜婦媽 路嬌姑媽 金鳳姑 張姑婆媽 姑婆媽 春姑婆 聖姑 徐媽 天宋媽 王大姊 朱大姐 邱春娘 陳蕊娘 "
   "秋香尊神 大伯爺 大伯爺介子推 大寮伯 白少爺 天艶公主",
 "underworld": "枉死城城主",
 "women": "碧霞元君",
 "buddhist": "果碩喇嘛 御本尊 蓮花童子",
 "martial": "王天君 靈宮王天君 王靈天君 大將爺 雷府大將 雷府大將爺 黑虎大將 飛天大將 五虎將 六將尊神 一將二軍 千軍萬馬帥 萬軍主帥 "
   "林女帥 陳主帥 武帥 帥爺 蔡婆主帥 孫千帥 出軍公元師 三仙元師 中軍府 丁軍爺 萬里千君 李托塔大王",
 "regional": "牧馬侯 武德英侯 武德尊侯 武德侯 南嶽聖侯 詹公聖侯 開山聖侯 聖侯公祖 昭應侯 威烈侯 宣靈公劉 劉公聖君 忠義聖君 "
   "張蕭連公聖君 閭山張公法王 三法師 三法王 三法司 廣澤童子 金童仙子 高總管 康濟明王 顯濟靈王 照應神君",
 "trade": "海皇天子 三魚王 老鼠礁大王 漁師爺 九龍殿下 九龍二殿下 九龍魏府三公爺",
 "historic": "周文王 寧靖王 平西王 曹公謹 陳公協台 宋江爺 姜子牙 謝安王 王先生 郭先生 阿善師 悟龍師父 吳必力 六桂宗祖 "
   "白馬大王 大坵白馬大王 白馬文武大王 平水大王 武安王 武安尊二王 陳刑科昌文",
}
EXTRA_GROUP = {n: g for g, s in _EXTRA.items() for n in s.split()}

_classify_base = classify
def classify(main):
    name, g, en, how = _classify_base(main)
    if g == "other" and name in EXTRA_GROUP:
        return name, EXTRA_GROUP[name], en, "人工歸類"
    return name, g, en, how
