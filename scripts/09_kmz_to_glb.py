"""09：把臺北市宗教建築 3D 模型（KMZ／Collada）轉成網頁用的 GLB。

來源：臺北市政府民政局〈臺北市宗教建築3D模型庫〉data.gov.tw #121136，政府資料開放授權條款第 1 版
輸入：data/reference/taipei_3d_models.csv（連結、編號）
輸出：
  data/raw/3d_kmz/<模型編號>.kmz   原始下載（有檔案就不重抓）
  site/models/<模型編號>.glb       網頁用模型：Y 軸朝上、單位公尺、原點＝KML <Location> 定位點（不置中）
  site/data/models.json            模型清單：寺廟編號、名稱、檔名、經緯度、朝向、尺寸、面數、檔案大小

處理：
- 貼圖最長邊縮到 1024 px；無透明的貼圖轉 JPEG，有透明（鏤空）的保留 PNG 並縮到 512 px
- 所有元件的變換矩陣直接套進頂點，同一材質合併成一個 primitive，重複頂點合併
- 雙面材質（SketchUp 模型常有單面牆）

用法：.venv/Scripts/python scripts/09_kmz_to_glb.py        （需要 numpy、pillow）
"""
import csv, io, json, math, re, struct, sys, urllib.request, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "3d_kmz"
OUT = ROOT / "site" / "models"
MAXTEX, MAXTEX_ALPHA = 1024, 512


def strip_ns(root):
    for el in root.iter():
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    return root


def floats(text):
    return np.array([float(x) for x in (text or "").split()], dtype=np.float64)


def ints(text):
    return np.array([int(x) for x in (text or "").split()], dtype=np.int64)


def convert(kmz_bytes, model_id):
    z = zipfile.ZipFile(io.BytesIO(kmz_bytes))
    names = z.namelist()
    dae_name = next(n for n in names if n.lower().endswith(".dae"))
    dae_dir = dae_name.rsplit("/", 1)[0] + "/" if "/" in dae_name else ""
    root = strip_ns(ET.fromstring(z.read(dae_name)))
    by_id = {el.get("id"): el for el in root.iter() if el.get("id")}
    ref = lambda u: by_id.get((u or "").lstrip("#"))

    unit_el = root.find("asset/unit")
    unit = float(unit_el.get("meter", "1")) if unit_el is not None else 1.0
    up_el = root.find("asset/up_axis")
    up = up_el.text.strip() if up_el is not None and up_el.text else "Y_UP"

    # ---------- 貼圖與材質 ----------
    images, img_index, mat_cache = [], {}, {}

    def resolve_image(img_id):
        if img_id in img_index:
            return img_index[img_id]
        im = by_id.get(img_id)
        init = im.find(".//init_from") if im is not None else None
        if init is None or not init.text:
            img_index[img_id] = -1
            return -1
        path = re.sub(r"^(file://|\./)", "", urllib.request.unquote(init.text.strip()))
        base = path.split("/")[-1]
        key = next((n for n in names if n in (dae_dir + path, path)), None) or \
              next((n for n in names if n.split("/")[-1] == base), None)
        if key is None:
            img_index[img_id] = -1
            return -1
        img = Image.open(io.BytesIO(z.read(key)))
        img.load()
        has_alpha = False
        if img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info):
            a = np.asarray(img.convert("RGBA"))[..., 3]
            has_alpha = (a < 128).mean() > 0.02
        limit = MAXTEX_ALPHA if has_alpha else MAXTEX
        s = min(1.0, limit / max(img.size))
        if s < 1:
            img = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)
        buf = io.BytesIO()
        if has_alpha:
            img.convert("RGBA").save(buf, "PNG", optimize=True)
            mime = "image/png"
        else:
            img.convert("RGB").save(buf, "JPEG", quality=82, optimize=True)
            mime = "image/jpeg"
        images.append((buf.getvalue(), mime, has_alpha))
        img_index[img_id] = len(images) - 1
        return img_index[img_id]

    def material(mat_id):
        if mat_id in mat_cache:
            return mat_cache[mat_id]
        m = {"name": mat_id or "default", "color": [0.8, 0.8, 0.8, 1.0], "tex": -1, "alpha": False}
        mat = by_id.get(mat_id)
        ie = mat.find("instance_effect") if mat is not None else None
        eff = ref(ie.get("url")) if ie is not None else None
        if eff is not None:
            diff = eff.find(".//diffuse")
            if diff is not None:
                col = diff.find("color")
                if col is not None:
                    m["color"] = [float(x) for x in col.text.split()][:4]
                tx = diff.find("texture")
                if tx is not None:
                    samp = tx.get("texture")
                    params = {p.get("sid"): p for p in eff.iter("newparam")}
                    img_id = samp
                    sp = params.get(samp)
                    if sp is not None:
                        src = sp.find(".//source")
                        surf = params.get(src.text.strip()) if src is not None else None
                        init = surf.find(".//init_from") if surf is not None else None
                        img_id = init.text.strip() if init is not None else (src.text.strip() if src is not None else samp)
                    m["tex"] = resolve_image(img_id)
                    m["color"] = [1.0, 1.0, 1.0, 1.0]
            tr, trn = eff.find(".//transparency/float"), eff.find(".//transparent")
            if tr is not None and trn is not None and trn.find("texture") is None:
                a = float(tr.text)
                alpha = 1 - a if trn.get("opaque", "A_ONE") == "RGB_ZERO" else a
                if alpha < 0.99:
                    m["color"][3] = alpha
                    m["alpha"] = True
            if m["tex"] >= 0 and images[m["tex"]][2]:
                m["alpha"] = True
        mat_cache[mat_id] = m
        return m

    # ---------- 幾何 ----------
    src_cache = {}

    def source(u):
        sid = u.lstrip("#")
        if sid in src_cache:
            return src_cache[sid]
        el = by_id[sid]
        if el.tag == "vertices":
            inp = next(i for i in el.findall("input") if i.get("semantic") == "POSITION")
            el = ref(inp.get("source"))
        acc = el.find(".//accessor")
        stride = int(acc.get("stride", "3")) if acc is not None else 3
        arr = floats(el.find("float_array").text)
        src_cache[sid] = arr.reshape(-1, stride)
        return src_cache[sid]

    prims = {}

    def add_geometry(geom, M, bind):
        mesh = geom.find("mesh") if geom is not None else None
        if mesh is None:
            return
        for pr in [c for c in mesh if c.tag in ("triangles", "polylist", "polygons")]:
            inputs = pr.findall("input")
            stride = max(int(i.get("offset", "0")) for i in inputs) + 1
            get = lambda sem: next((i for i in inputs if i.get("semantic") == sem), None)
            iv, inn, it = get("VERTEX"), get("NORMAL"), get("TEXCOORD")
            P = source(iv.get("source"))
            N = source(inn.get("source")) if inn is not None else None
            T = source(it.get("source")) if it is not None else None
            oV = int(iv.get("offset"))
            oN = int(inn.get("offset")) if inn is not None else -1
            oT = int(it.get("offset")) if it is not None else -1
            # 轉成三角形索引表 (n,3,stride)
            if pr.tag == "triangles":
                p = ints(pr.find("p").text if pr.find("p") is not None else "")
                tri = p.reshape(-1, 3, stride)
            else:
                polys = []
                if pr.tag == "polylist":
                    vc = ints(pr.find("vcount").text)
                    p = ints(pr.find("p").text).reshape(-1, stride)
                    o = 0
                    for c in vc:
                        polys.append(p[o:o + c]); o += c
                else:
                    for pe in pr.findall("p"):
                        polys.append(ints(pe.text).reshape(-1, stride))
                tri = [np.stack([pl[0], pl[k], pl[k + 1]]) for pl in polys for k in range(1, len(pl) - 1)]
                tri = np.array(tri).reshape(-1, 3, stride) if tri else np.zeros((0, 3, stride), dtype=np.int64)
            if not len(tri):
                continue
            sym = pr.get("material")
            mat_id = (bind.get(sym) or sym or "").lstrip("#")
            tgt = prims.setdefault(mat_id or "_default", {"mat": material(mat_id), "pos": [], "nor": [], "uv": []})
            pos = P[tri[:, :, oV].ravel(), :3]
            pos_h = np.c_[pos, np.ones(len(pos))] @ M.T
            pos = pos_h[:, :3]
            R = M[:3, :3]
            if N is not None and oN >= 0:
                nor = N[tri[:, :, oN].ravel(), :3] @ np.linalg.inv(R).T
            else:
                p3 = pos.reshape(-1, 3, 3)
                fn = np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0])
                nor = np.repeat(fn, 3, axis=0)
            nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-12)
            if T is not None and oT >= 0:
                uv = T[tri[:, :, oT].ravel(), :2].copy()
                uv[:, 1] = 1 - uv[:, 1]
            else:
                uv = np.zeros((len(pos), 2))
            tgt["pos"].append(pos); tgt["nor"].append(nor); tgt["uv"].append(uv)

    def local_matrix(node):
        L = np.eye(4)
        for c in node:
            v = floats(c.text) if c.text else None
            if c.tag == "matrix":
                L = L @ v.reshape(4, 4)
            elif c.tag == "translate":
                T_ = np.eye(4); T_[:3, 3] = v; L = L @ T_
            elif c.tag == "scale":
                L = L @ np.diag([v[0], v[1], v[2], 1.0])
            elif c.tag == "rotate":
                ax, ang = v[:3] / (np.linalg.norm(v[:3]) or 1), math.radians(v[3])
                x, y, z_ = ax; cs, sn = math.cos(ang), math.sin(ang); C = 1 - cs
                Rm = np.eye(4)
                Rm[:3, :3] = [[cs + x*x*C, x*y*C - z_*sn, x*z_*C + y*sn],
                              [y*x*C + z_*sn, cs + y*y*C, y*z_*C - x*sn],
                              [z_*x*C - y*sn, z_*y*C + x*sn, cs + z_*z_*C]]
                L = L @ Rm
        return L

    def walk(node, M, depth=0):
        if depth > 64:
            return
        W = M @ local_matrix(node)
        for c in node:
            if c.tag == "instance_geometry":
                bind = {im.get("symbol"): im.get("target") for im in c.iter("instance_material")}
                add_geometry(ref(c.get("url")), W, bind)
            elif c.tag == "instance_node":
                n = ref(c.get("url"))
                if n is not None:
                    walk(n, W, depth + 1)
            elif c.tag == "node":
                walk(c, W, depth + 1)

    AX = {"Z_UP": [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]],
          "X_UP": [[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]}.get(up, np.eye(4))
    root_M = np.array(AX, dtype=float) @ np.diag([unit, unit, unit, 1.0])
    ivs = root.find("scene/instance_visual_scene")
    scene = ref(ivs.get("url")) if ivs is not None else root.find("library_visual_scenes/visual_scene")
    for n in scene.findall("node"):
        walk(n, root_M)

    allpos = np.concatenate([np.concatenate(p["pos"]) for p in prims.values() if p["pos"]])
    mn, mx = allpos.min(0), allpos.max(0)
    # 不移動原點：KML 的 <Location> 經緯度指的就是模型原點（SketchUp 地理定位點），
    # 移到外框中心會讓模型在地圖上偏掉（大院區可達數十公尺）。model-viewer 會自己依外框置中。
    off = np.zeros(3)

    # ---------- 組 GLB ----------
    chunks, buffer_views, accessors, gl_prims, gl_mats = [], [], [], [], []
    blen = 0

    def push(data, target=None):
        nonlocal blen
        pad = (-blen) % 4
        if pad:
            chunks.append(b"\0" * pad); blen += pad
        bv = {"buffer": 0, "byteOffset": blen, "byteLength": len(data)}
        if target:
            bv["target"] = target
        buffer_views.append(bv); chunks.append(data); blen += len(data)
        return len(buffer_views) - 1

    gl_images = [{"bufferView": push(b), "mimeType": mime} for b, mime, _ in images]
    tris = 0
    for key, p in prims.items():
        if not p["pos"]:
            continue
        pos = np.concatenate(p["pos"]) - off
        nor = np.concatenate(p["nor"]); uv = np.concatenate(p["uv"])
        tris += len(pos) // 3
        keys = np.c_[np.round(pos, 4), np.round(nor, 3), np.round(uv, 4)]
        uniq, inverse = np.unique(keys, axis=0, return_inverse=True)
        first = np.zeros(len(uniq), dtype=np.int64); first[inverse[::-1]] = np.arange(len(inverse))[::-1]
        P2 = pos[first].astype(np.float32); N2 = nor[first].astype(np.float32); U2 = uv[first].astype(np.float32)
        idx = inverse.astype(np.uint32).ravel()
        aP = len(accessors); accessors.append({"bufferView": push(P2.tobytes(), 34962), "componentType": 5126,
                     "count": len(P2), "type": "VEC3", "min": P2.min(0).tolist(), "max": P2.max(0).tolist()})
        aN = len(accessors); accessors.append({"bufferView": push(N2.tobytes(), 34962), "componentType": 5126, "count": len(N2), "type": "VEC3"})
        aU = len(accessors); accessors.append({"bufferView": push(U2.tobytes(), 34962), "componentType": 5126, "count": len(U2), "type": "VEC2"})
        aI = len(accessors); accessors.append({"bufferView": push(idx.tobytes(), 34963), "componentType": 5125, "count": len(idx), "type": "SCALAR"})
        m = p["mat"]
        gm = {"name": m["name"], "doubleSided": True,
              "pbrMetallicRoughness": {"baseColorFactor": [float(x) for x in m["color"]], "metallicFactor": 0.0, "roughnessFactor": 1.0}}
        if m["tex"] >= 0:
            gm["pbrMetallicRoughness"]["baseColorTexture"] = {"index": m["tex"]}
        if m["alpha"]:
            if m["tex"] >= 0 and images[m["tex"]][2] and m["color"][3] >= 0.99:
                gm["alphaMode"], gm["alphaCutoff"] = "MASK", 0.5
            else:
                gm["alphaMode"] = "BLEND"
        gl_mats.append(gm)
        gl_prims.append({"attributes": {"POSITION": aP, "NORMAL": aN, "TEXCOORD_0": aU}, "indices": aI, "material": len(gl_mats) - 1})

    bin_ = b"".join(chunks); bin_ += b"\0" * ((-len(bin_)) % 4)
    gltf = {"asset": {"version": "2.0", "generator": "Where Do the Gods Live kmz2glb",
                      "copyright": "臺北市政府民政局 臺北市宗教建築3D模型庫（政府資料開放授權條款第1版）"},
            "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": model_id, "mesh": 0}],
            "meshes": [{"primitives": gl_prims}], "materials": gl_mats, "accessors": accessors,
            "bufferViews": buffer_views, "buffers": [{"byteLength": len(bin_)}]}
    if images:
        gltf["images"] = gl_images
        gltf["textures"] = [{"source": i, "sampler": 0} for i in range(len(images))]
        gltf["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
    js = json.dumps(gltf, ensure_ascii=False).encode("utf-8"); js += b" " * ((-len(js)) % 4)
    glb = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)) + \
          struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(bin_), 0x004E4942) + bin_

    kml_name = next((n for n in names if n.lower().endswith(".kml")), None)
    kml = z.read(kml_name).decode("utf-8", "ignore") if kml_name else ""
    # 只讀 <Model> 裡的 <Location>／<Orientation>；KML 前面的 <LookAt> 是 Google Earth 攝影機位置，不是模型位置
    mdl = re.search(r"<Model[ >].*?</Model>", kml, re.S)
    mtxt = mdl.group(0) if mdl else ""
    g = lambda t: (re.search(rf"<{t}>([^<]*)</{t}>", mtxt) or [None, None])[1]
    size = (mx - mn).round(1).tolist()
    info = {"lon": float(g("longitude")) if g("longitude") else None,
            "lat": float(g("latitude")) if g("latitude") else None,
            "heading": float(g("heading")) if g("heading") else 0.0,
            "size_m": {"width": size[0], "height": size[1], "depth": size[2]},
            "triangles": int(tris), "textures": len(images), "bytes": len(glb)}
    return glb, info


def main():
    OUT.mkdir(parents=True, exist_ok=True); RAW.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(ROOT / "data" / "reference" / "taipei_3d_models.csv", encoding="utf-8-sig")))
    manifest = []
    for r in rows:
        url = r["連結"]; mid = url.rsplit("/", 1)[-1].replace(".kmz", "")
        kmz = RAW / f"{mid}.kmz"
        if not kmz.exists():
            print("下載", url)
            req = urllib.request.Request(url, headers={"User-Agent": "where-do-the-gods-live class project"})
            kmz.write_bytes(urllib.request.urlopen(req, timeout=120).read())
        try:
            glb, info = convert(kmz.read_bytes(), mid)
        except Exception as e:  # 轉檔失敗就記下來，不中斷其他模型
            print("轉檔失敗", mid, e); continue
        (OUT / f"{mid}.glb").write_bytes(glb)
        manifest.append({"model_id": mid, "temple_id": int(float(r["編號"])) if r.get("編號") else None,
                         "name": r["名稱"], "part": r.get("分棟") or "", "district": r["行政區"],
                         "is_temple": bool(r.get("編號")), "file": f"models/{mid}.glb", "source_url": url, **info})
        print(f"{mid}.glb  {info['bytes']/1e6:.1f} MB  {info['triangles']} 面  {r['名稱']} {r.get('分棟') or ''}")
    (ROOT / "site" / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "site" / "data" / "models.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"完成 {len(manifest)} 個模型 → site/models/，清單 site/data/models.json")


if __name__ == "__main__":
    if len(sys.argv) > 1:  # 單檔測試：python 09_kmz_to_glb.py 檔案.kmz 輸出.glb
        glb, info = convert(Path(sys.argv[1]).read_bytes(), Path(sys.argv[1]).stem)
        Path(sys.argv[2]).write_bytes(glb); print(json.dumps(info, ensure_ascii=False))
    else:
        main()
