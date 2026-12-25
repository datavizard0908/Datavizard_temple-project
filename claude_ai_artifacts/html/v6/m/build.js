/* 手機版的資料建置：從電腦版 ../index.html 抽出內容與數字，寫成 data.js（一進頁面就載入）和 temples.js（找廟時才載入）。
   電腦版的資料或文字改了之後，重新執行一次：  node build.js
   這支程式只讀 ../index.html，不會改它。 */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const SRC = path.join(__dirname, '..', 'index.html');
const html = fs.readFileSync(SRC, 'utf8');

const block = id => { const m = html.indexOf(`id="${id}">`); if(m < 0) throw new Error('找不到資料區塊 ' + id); const st = m + id.length + 6; return JSON.parse(html.slice(st, html.indexOf('</script>', st))); };
const STATS = block('statsdata'), RD = block('realdata'), TOWNS = block('towndata');

/* 主程式：取出某個 const 或 function 的原始碼（括號配對，略過字串） */
const jsAt = html.indexOf("'use strict';\nconst reduce"), JS = html.slice(jsAt, html.indexOf('</script>', jsAt));
function match(src, open){
  let d = 0, q = null;
  for(let i = open; i < src.length; i++){
    const c = src[i];
    if(q){ if(c === '\\'){ i++; continue; } if(c === q) q = null; continue; }
    if(c === "'" || c === '"' || c === '`'){ q = c; continue; }
    if(c === '{' || c === '[' || c === '(') d++;
    else if(c === '}' || c === ']' || c === ')'){ d--; if(d === 0) return i; }
  }
  throw new Error('括號沒有配對');
}
function constSrc(name){
  const m = new RegExp('\\n\\s*const ' + name + ' = ').exec(JS); if(!m) throw new Error('找不到 const ' + name);
  const st = m.index + m[0].length; return JS.slice(st, match(JS, st) + 1);
}
function fnSrc(name){
  const st = JS.indexOf('function ' + name + '('); if(st < 0) throw new Error('找不到 function ' + name);
  const body = JS.indexOf('{', match(JS, JS.indexOf('(', st))); return JS.slice(st, match(JS, body) + 1);
}
const ctx = vm.createContext({HER:id => 'https://nchdb.boch.gov.tw/assets/overview/monument/' + id, planSrc:() => null, STATS, STATS0:STATS, NUM:n => Number(n).toLocaleString('en-US'), LANG:'zh'});
const ev = code => vm.runInContext('(' + code + ')', ctx);
const DCARD = ev(constSrc('DCARD')), G8 = ev(constSrc('G8')), G5P = ev(constSrc('G5P')), DCOL = ev(constSrc('DCOL')), LOT = ev(constSrc('LOT')), DT = ev(constSrc('DT')), DT_FIG = ev(constSrc('DT_FIG'));
vm.runInContext('const FIG = ' + constSrc('FIG') + ';\n' + fnSrc('godFig') + '\nthis.godFig = godFig;', ctx);
const fig = k => ctx.godFig(k);

const FGK = ['wealth', 'health', 'exams', 'travel', 'farm', 'children', 'bless', 'guard', 'exorcism', 'justice', 'afterlife', 'trades', 'any'];
const FEATURED = {'天上聖母':'mazu', '保生大帝':'baosheng', '清水祖師':'qingshui', '開漳聖王':'kaizhang', '三山國王':'sanshan', '廣澤尊王':'guangze', '福德正神':'tudi', '關聖帝君':'guangong'};
const NAME_OF = Object.fromEntries(Object.entries(FEATURED).map(([zh, id]) => [id, zh]));
const DEN = {mazu:'Mazu', baosheng:'Baosheng Dadi', qingshui:'Qingshui Zushi', kaizhang:'Kaizhang Shengwang', sanshan:'Three Mountain Kings', guangze:'Guangze Zunwang', tudi:'Tudigong', guangong:'Guan Gong'};
const D_EN = Object.fromEntries(RD.D.map(d => [d[0], d[1]])), D_N = Object.fromEntries(RD.D.map(d => [d[0], d[2]]));
const fkOf = t => t[18] >= 0 ? RD.FK[t[18]] : null, fnsOf = fk => fk && fk.st === 0 ? fk.g.map(j => FGK[j]) : [];
const clean = s => String(s).replace(/※/g, '');   /* ※ 是電腦版的註腳記號，手機版把出處寫在卡片下方 */

/* 第二章：主神起源地的占比（和電腦版圓餅圖同一個算法） */
const OGK = {q:'quanzhou', z:'zhangzhou', y:'yuedong'};
const AB = RD.T.filter(t => t[13] === 'A' || t[13] === 'B'), dn = t => RD.D[t[3]][0], og = t => OGK[t[5]] || 'other';
const isWy = t => t[13] === 'B' && /千歲|王爺/.test(dn(t));
let origin = [
  {zh:'福建南部（閩南）', en:'Southern Fujian (Minnan)', gz:'各姓王爺、保生大帝、清水祖師、廣澤尊王、開漳聖王', ge:'the Wangye lords, Baosheng Dadi, Qingshui Zushi, Guangze Zunwang, Kaizhang Shengwang', is:t => isWy(t) || og(t) === 'quanzhou' || og(t) === 'zhangzhou'},
  {zh:'福建莆田（湄洲）', en:'Putian, Fujian (Meizhou)', gz:'媽祖', ge:'Mazu', is:t => dn(t) === '天上聖母'},
  {zh:'廣東東部', en:'Eastern Guangdong', gz:'三山國王、慚愧祖師', ge:'Three Mountain Kings, Cankui Zushi', is:t => og(t) === 'yuedong'}
];
origin.forEach(r => { r.n = AB.filter(r.is).length; });
origin = origin.filter(r => r.n/AB.length >= .05).sort((a, b) => b.n - a.n);
{ const rest = AB.filter(t => !origin.some(r => r.is(t))), k = new Set(rest.map(dn)).size; origin.push({zh:'其他地方', en:'Other places', gz:`其餘 ${k} 位神明的起源地`, ge:`Origins of the other ${k} gods`, n:rest.length}); }
origin = origin.map(({zh, en, gz, ge, n}) => ({zh, en, gz, ge, n}));

/* 第二章：五位神明 */
const C2D = ['baosheng', 'sanshan', 'qingshui', 'guangze', 'kaizhang'];
const gods5 = C2D.map(id => {
  const c = DCARD[id], zh = NAME_OF[id], fk = RD.FK.find(f => f.k === zh) || {}, b = STATS.badge.find(x => x.deity === zh) || {};
  return {id, zh, en:DEN[id], col:DCOL[id], fig:fig(id), place:c.place, now:c.now, from:G5P[id], who:c.who.map(clean), cite:c.cite, n:RD.ST2[id].n, top:RD.ST2[id].top,
    pray:[fk.pz || '', fk.pe || ''], near:b.avg_share_at_deity, all:b.avg_share_all_temples, ratio:b.ratio};
});
const mazuRatio = STATS.badge.filter(x => x.deity === '天上聖母').map(x => x.ratio);

/* 第三章：四個街區 */
const hoods = Object.keys(DT).map(k => {
  const d = DT[k], ph = (DT_FIG[k] || []).map(f => ({src:f.src && f.src(), zh:f.zh, en:f.en, by:f.by || '', pg:f.pg || '', pos:f.pos || ''})).filter(f => f.src);
  return {id:k, lab:d.lab, t:d.t, b:d.b(), tl:d.tl, so:d.so, nt:d.nt || null, ph:ph.map(f => ({...f, src:'../' + f.src}))};
});

/* 第四章：八位常見的神明 */
const gods8 = G8.map(([id, role, txt]) => { const zh = NAME_OF[id] || id, fk = RD.FK.find(f => f.k === zh); return {id, zh, en:DEN[id] || D_EN[zh] || zh, fig:fig(id), role, txt:txt.map(clean), n:D_N[zh] || 0, fns:fnsOf(fk)}; });
const fnGroups = STATS.fn_groups.map((g, i) => ({k:FGK[i], zh:g[0], en:g[1], n:g[2]}));

/* 第五章：找廟。六個願望各自對應哪些神明、全台有幾間 */
const WISH = ['wealth', 'health', 'exams', 'travel', 'children', 'bless'], WCOL = {wealth:'#E3A700', health:'#166B3C', exams:'#2F49B8', travel:'#3DA5D9', children:'#E0559B', bless:'#B32B19'};
const slim = [];
RD.T.forEach(t => { const fns = fnsOf(fkOf(t)); let mask = 0; WISH.forEach((w, i) => { if(fns.includes(w)) mask |= 1 << i; }); if(mask) slim.push([t[1], t[2], t[3], t[7], t[8], +t[9].toFixed(5), +t[10].toFixed(5), t[12], mask, t[0]]); });
const wishes = WISH.map((k, i) => {
  const g = fnGroups.find(x => x.k === k), cnt = {}; slim.forEach(t => { if(t[8] & (1 << i)) cnt[t[2]] = (cnt[t[2]] || 0) + 1; });
  const top = Object.entries(cnt).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([di]) => [RD.D[di][0], RD.D[di][1]]);
  const n = slim.filter(t => t[8] & (1 << i)).length; if(n !== g.n) console.warn('注意：' + k + ' 的間數和統計表不同', n, g.n);
  return {k, zh:g.zh, en:g.en, n, col:WCOL[k], top, lot:LOT[k]};
});

/* 小結頁與最後一頁：整段文字直接沿用電腦版，兩邊不會不一致 */
function stepHTML(id){ const a = html.indexOf(`data-step="${id}"><article`); if(a < 0) throw new Error('找不到頁面 ' + id); const st = html.indexOf('<article', a), en = html.indexOf('</article>', st); return html.slice(html.indexOf('>', st) + 1, en); }
const tagAll = (h, re) => { const o = []; let m; while((m = re.exec(h))) o.push(m); return o; };
const sums = ['c1k', 'c2k', 'c3k', 'c4k'].map(id => {
  const h = stepHTML(id), pick = (tag, cls, l) => tagAll(h, new RegExp(`<${tag}( class="${cls}")? data-l="${l}">([\\s\\S]*?)</${tag}>`, 'g')).filter(m => cls ? m[1] : !m[1]).map(m => m[2]);
  return {id, h:[pick('h2', '', 'zh')[0], pick('h2', '', 'en')[0]], p:[pick('p', '', 'zh')[0], pick('p', '', 'en')[0]], next:[pick('p', 'k-next', 'zh')[0], pick('p', 'k-next', 'en')[0]]};
});
sums.forEach(s => { if(!s.h[0] || !s.p[0]) throw new Error('小結頁的文字沒有抽到：' + s.id); });
const finAt = html.indexOf('<div class="fin-in">'), finEnd = html.indexOf('<p class="fin-note"', finAt);   /* 從第一個小標到版本標示之前（按鈕已經移到小標上方，不會被包進來） */
if(finAt < 0 || finEnd < 0) throw new Error('找不到最後一頁的內容');
const fin = html.slice(html.indexOf('<h3 class="fin-h">', finAt), finEnd);
const heroLead = l => tagAll(html, new RegExp(`<p class="lead( lead2)?" data-l="${l}">([\\s\\S]*?)</p>`, 'g')).map(m => m[2]);

/* 圖像：各章開頭的老照片與古地圖（電腦版是內嵌的，存成檔案）、小結頁的插圖 */
const QART = block('qartdata'), art = {};
Object.keys(QART).forEach(k => { const a = QART[k]; let src = a.src; const m = /^data:image\/(jpeg|png|webp);base64,(.+)$/.exec(src);
  if(m){ const f = 'art_' + k + '.' + (m[1] === 'jpeg' ? 'jpg' : m[1]); fs.writeFileSync(path.join(__dirname, f), Buffer.from(m[2], 'base64')); src = f; } else src = '../' + src;
  art[k] = {src, page:a.page, cap:[a.cap[0] + '・' + a.cap[2], a.cap[1] + ' · ' + a.cap[3]]}; });
const sumArt = ['../img/art_sunset.jpg', '../img/art_censer.jpg', '../img/art_dragon.webp', '../img/art_stonelion.jpg'];

/* 考考你：七題，題目與解說直接用電腦版的那一段程式算出來 */
vm.runInContext('const RD = this.RD, d3 = {min:(a, f) => Math.min(...a.map(f)), max:(a, f) => Math.max(...a.map(f))}, PCTq = v => (v*100).toFixed(v < .1 ? 1 : 0) + "%";\n' + fnSrc('KQS') + '\nthis.KQS = KQS;', Object.assign(ctx, {RD}));
const kq = ctx.KQS().map(q => ({q:q.q, o:q.o, a:q.a, e:q.e}));
kq.forEach((q, i) => { if(!(q.a >= 0 && q.a < q.o.length)) throw new Error('考考你第 ' + (i + 1) + ' 題沒有正確答案'); });

/* 走進一座廟：七間廟依建廟年代排列（手機版只列出來，不開立體模型） */
const BIG = ev(constSrc('BIG'));
const walk = [['baoan', '保生大帝・同安人', 'Baosheng Dadi · Tong’an settlers'], ['xiahai', '霞海城隍・同安人', 'City God · Tong’an settlers'], ['qingshuiyan', '清水祖師・安溪人', 'Qingshui Zushi · Anxi settlers'], ['huiji', '開漳聖王・漳州人', 'Kaizhang Shengwang · Zhangzhou settlers'], ['guandu', '媽祖・福建移民', 'Mazu · Fujian settlers'], ['guangfu', '三山國王・潮州人', 'Three Mountain Kings · Chaozhou settlers'], ['changfu', '清水祖師・安溪人', 'Qingshui Zushi · Anxi settlers']]
  .map(([id, zh, en]) => { const b = BIG.find(x => x.id === id); return b && {id, year:b.year, name:[b.name, b.en], who:[zh, en]}; }).filter(Boolean).sort((a, b) => a.year - b.year);

/* 靜態地圖：只有形狀與顏色，不能拖曳、縮放。座標在這裡先算好 */
const MAPD = block('mapdata'), COSM = Math.cos(24.5*Math.PI/180);
function proj(bb, W){ const s = W/((bb[2] - bb[0])*COSM), f = (lng, lat) => [(lng - bb[0])*COSM*s, (bb[3] - lat)*s]; f.W = W; f.H = +((bb[3] - bb[1])*s).toFixed(1); return f; }
function ringD(r, f, tol){ let out = '', lx = 1e9, ly = 1e9, n = 0; r.forEach((p, i) => { const q = f(p[0], p[1]); if(i && i < r.length - 1 && Math.hypot(q[0] - lx, q[1] - ly) < tol) return; out += (n++ ? 'L' : 'M') + q[0].toFixed(1) + ' ' + q[1].toFixed(1); lx = q[0]; ly = q[1]; }); return n > 2 ? out + 'Z' : ''; }
const inBB = (t, bb) => t.c[0] > bb[0] && t.c[0] < bb[2] && t.c[1] > bb[1] && t.c[1] < bb[3];
const tsClass = t => { const n = t.t + t.s; if(n < 10) return 0; if(t.t === t.s) return 7; const r = t.t > t.s ? t.t/Math.max(t.s, .5) : t.s/Math.max(t.t, .5), k = r >= 4 ? 3 : r >= 2 ? 2 : 1; return t.t > t.s ? k : 3 + k; };   /* 0 太少不上色；1–3 廟多（倍數由小到大）；4–6 便利商店多；7 一樣多 */
const ogClass = t => { if(!t.g) return 0; const g = t.g, a = [['q', 1], ['z', 2], ['y', 3], ['f', 4]].sort((x, y) => g[y[0]] - g[x[0]]); return g[a[0][0]] > 0 ? a[0][1] : 0; };   /* 1 泉州 2 漳州 3 廣東 4 福建其他 0 未調查 */
const bbTW = [119.95, 21.85, 122.05, 25.35], pTW = proj(bbTW, 300), twTowns = TOWNS.filter(t => inBB(t, bbTW));
const mapTW = {w:pTW.W, h:pTW.H, d:twTowns.map(t => t.r.map(r => ringD(r, pTW, .7)).join('')), ts:twTowns.map(tsClass), og:twTowns.map(ogClass)};
const tpTowns = TOWNS.filter(t => t.k === '臺北市' || t.k === '新北市'), bbTP = [121.26, 24.66, 122.03, 25.31], pTP = proj(bbTP, 340);
const hoodPt = Object.keys(DT).map((k, i) => { const ds = DT[k].d, ts = tpTowns.filter(t => ds.includes(t.n)), c = pTP(ts[0].c[0], ts[0].c[1]); return {n:i + 1, x:+c[0].toFixed(1), y:+c[1].toFixed(1)}; });
const mapTP = {w:pTP.W, h:pTP.H, d:tpTowns.map(t => t.r.map(r => ringD(r, pTP, .5)).join('')), og:tpTowns.map(ogClass), hoods:hoodPt};
const bbX = [115.2, 21.7, 122.3, 26.3], pX = proj(bbX, 360), lineD = (pts, f) => ringD(pts, f, .6);
const arcs = C2D.map(id => { const o = RD.ORIG[id], a = pX(o.lng, o.lat), cl = RD.CL[id].slice(0, 3);
  return {id, col:DCOL[id], o:[+a[0].toFixed(1), +a[1].toFixed(1)], to:cl.map(c => { const b = pX(c[0], c[1]), mx = (a[0] + b[0])/2, my = Math.min(a[1], b[1]) - Math.hypot(b[0] - a[0], b[1] - a[1])*.22; return {d:`M${a[0].toFixed(1)} ${a[1].toFixed(1)}Q${mx.toFixed(1)} ${my.toFixed(1)} ${b[0].toFixed(1)} ${b[1].toFixed(1)}`, n:c[3]}; })}; });
const lab = (lng, lat) => pX(lng, lat).map(v => +v.toFixed(1));
/* 每一間廟一條線：五位神明各自的廟的位置（和電腦版的渡海圖同一批資料） */
const xpts = {}; C2D.forEach(id => { const zh = NAME_OF[id]; xpts[id] = RD.T.filter(t => RD.D[t[3]][0] === zh && t[9] > bbX[0] && t[9] < bbX[2] && t[10] > bbX[1] && t[10] < bbX[3]).map(t => pX(t[9], t[10]).map(v => +v.toFixed(1))); });
const mapX = {w:pX.W, h:pX.H, cn:lineD(MAPD.cn, pX), tw:lineD(MAPD.tw, pX), isl:MAPD.isl.map(r => ringD(r.p || r, pX, .4)).filter(Boolean).join(''), arcs, pts:xpts, labs:[[...lab(117.3, 25.75), '福建', 'Fujian'], [...lab(115.5, 24.35), '廣東', 'Guangdong'], [...lab(121.05, 23.75), '臺灣', 'Taiwan']]};
fs.writeFileSync(path.join(__dirname, 'maps.js'), '/* 由 build.js 產生，請不要手動修改 */\nwindow.MM = ' + JSON.stringify({tw:mapTW, tp:mapTP, x:mapX}) + ';\n');

const counties = STATS.county_ts.map(c => ({zh:c[0], en:c[3], t:c[1], s:c[2]}));
const MD = {
  built:new Date().toISOString().slice(0, 10),
  stats:{temples:STATS.temples, stores:STATS.stores, brands:STATS.brands, originAbPct:STATS.origin_ab_pct, mazu:STATS.mazu, p1926:STATS.p1926,
    basin:{temples:STATS.basin_temples, folk:STATS.basin_folk, dated:STATS.basin_dated, pre:STATS.basin_pre1895, jp:STATS.basin_1895_1945, post:STATS.basin_post1945, decades:STATS.basin_decades},
    fest:{events:STATS.fest.events, days:STATS.fest.days_with_events, perMonth:STATS.fest.per_month, top:STATS.fest.top_days},
    fnSourced:STATS.fn_states['Primary function sourced']},
  hero:{zh:heroLead('zh'), en:heroLead('en')},
  art, sumArt, kq, walk, townWin:STATS.town_win, counties, origin, originTotal:AB.length, gods5, mazuRatio, hoods, fnGroups, gods8, wishes, sums, fin
};
fs.writeFileSync(path.join(__dirname, 'data.js'), '/* 由 build.js 產生，請不要手動修改 */\nwindow.MD = ' + JSON.stringify(MD) + ';\n');
const dist = TOWNS.map(t => [t.k, t.n, t.ke || '', t.ne || '', +t.c[0].toFixed(4), +t.c[1].toFixed(4)]);
fs.writeFileSync(path.join(__dirname, 'temples.js'), '/* 由 build.js 產生，請不要手動修改 */\nwindow.MT = ' + JSON.stringify({T:slim, D:RD.D.map(d => [d[0], d[1]]), K:RD.K, X:RD.X, dist}) + ';\n');

/* 封面的圖在電腦版是內嵌的，存成一個檔案給手機版用 */
{ const m = /class="hero-art"[^>]*><img alt="" src="data:image\/(jpeg|png|webp);base64,([^"]+)"/.exec(html); if(!m) throw new Error('找不到封面圖'); fs.writeFileSync(path.join(__dirname, 'hero.' + (m[1] === 'jpeg' ? 'jpg' : m[1])), Buffer.from(m[2], 'base64')); }
const kb = f => (fs.statSync(path.join(__dirname, f)).size/1024).toFixed(0) + ' KB';
console.log('data.js', kb('data.js'), '｜temples.js', kb('temples.js'), '｜maps.js', kb('maps.js'));
console.log('圖像', Object.keys(art).map(k => k + '→' + art[k].src).join('、'), '｜考考你', kq.length, '題，答案', kq.map(q => q.a + 1).join(''), '｜七間廟', walk.map(w => w.year + w.name[0]).join('、'));
console.log('地圖：全臺', twTowns.length, '個鄉鎮', mapTW.w + '×' + mapTW.h, '｜雙北', tpTowns.length, '區，街區位置', JSON.stringify(hoodPt), '｜渡海圖', mapX.w + '×' + mapX.h, C2D.map(id => id + ' ' + xpts[id].length + ' 條').join('、'));
console.log('廟', MD.stats.temples, '便利商店', MD.stats.stores, '｜起源地有記載', MD.originTotal, origin.map(r => r.zh + ' ' + r.n).join('、'));
console.log('五位神明', gods5.map(g => g.zh + ' ' + g.n + ' 倍數 ' + g.ratio).join('、'));
console.log('街區', hoods.map(h => h.lab[0] + '（照片 ' + h.ph.length + '）').join('、'), '｜八位神明', gods8.map(g => g.zh + ' ' + g.n).join('、'));
console.log('願望', wishes.map(w => w.zh + ' ' + w.n + '：' + w.top.map(t => t[0]).join('/')).join('；'));
console.log('小結', sums.map(s => s.h[0]).join(' ｜ '));
