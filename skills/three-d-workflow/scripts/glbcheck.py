#!/usr/bin/env python3
"""glbcheck.py — 唯讀檢查 .glb：面數、頂點、材質、貼圖、檔案大小、壓縮、動畫、授權欄位。
只用標準庫；不連網、不寫檔、不執行 GLB 內任何東西。

  python3 glbcheck.py model.glb [more.glb ...] [--target web|game] [--max-tris N] [--max-mb N] [--max-tex N] [--json]
結束碼：0 全部在預算內；1 有超標；2 檔案無法解析。
"""
import argparse, json, os, struct, sys, base64

BUDGET = {"web": (50000, 5.0, 2048), "game": (30000, 20.0, 2048)}  # 面數、MB、貼圖邊長
MAGIC, JSON_T, BIN_T = 0x46546C67, 0x4E4F534A, 0x004E4942


def parse(path):
    data = open(path, "rb").read()
    if len(data) < 20: raise ValueError("檔案太小，不是 GLB")
    magic, ver, total = struct.unpack_from("<III", data, 0)
    if magic != MAGIC: raise ValueError("不是 GLB（檔頭不符；.gltf 請先轉成 .glb）")
    if ver != 2: raise ValueError(f"只支援 glTF 2.0（此檔版本 {ver}）")
    if total > len(data): raise ValueError("檔案被截斷（宣告長度大於實際）")
    off, js, binc = 12, None, b""
    while off + 8 <= total:
        ln, ty = struct.unpack_from("<II", data, off); off += 8
        if off + ln > total: raise ValueError("chunk 長度超出檔案")
        if ty == JSON_T: js = json.loads(data[off:off + ln].decode("utf-8"))
        elif ty == BIN_T and not binc: binc = data[off:off + ln]
        off += ln
    if js is None: raise ValueError("找不到 JSON chunk")
    return js, binc, len(data)


def img_size(b):
    """從檔頭讀 PNG／JPEG 尺寸；其他格式回 None。"""
    if b[:8] == b"\x89PNG\r\n\x1a\n" and len(b) >= 24:
        return struct.unpack(">II", b[16:24]), "png"
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF: i += 1; continue
            m = b[i + 1]
            if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7: i += 2; continue
            ln = struct.unpack(">H", b[i + 2:i + 4])[0]
            if m in (0xC0, 0xC1, 0xC2): h, w = struct.unpack(">HH", b[i + 5:i + 9]); return (w, h), "jpeg"
            i += 2 + ln
        return None, "jpeg"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP": return None, "webp"
    if b[:12] == b"\xabKTX 20\xbb\r\n\x1a\n": return None, "ktx2"
    return None, "unknown"


def tris_of(js, prim):
    acc = js.get("accessors", [])
    mode = prim.get("mode", 4)
    if "indices" in prim: n = acc[prim["indices"]]["count"]
    else: n = acc[prim["attributes"]["POSITION"]]["count"]
    return {4: n // 3, 5: max(n - 2, 0), 6: max(n - 2, 0)}.get(mode, 0)


def analyse(path):
    js, binc, size = parse(path)
    meshes, nodes = js.get("meshes", []), js.get("nodes", [])
    uniq_tris = uniq_verts = 0
    per_mesh = []
    for m in meshes:
        t = sum(tris_of(js, p) for p in m.get("primitives", []))
        v = sum(js["accessors"][p["attributes"]["POSITION"]]["count"] for p in m.get("primitives", []) if "POSITION" in p.get("attributes", {}))
        per_mesh.append((t, v)); uniq_tris += t; uniq_verts += v
    # 場景實例化後的總面數（同一個網格被多個節點使用會重複計算）
    inst_tris, seen_scene = 0, False

    def walk(i, depth=0):
        nonlocal inst_tris
        if depth > 64 or i >= len(nodes): return
        n = nodes[i]
        if "mesh" in n and n["mesh"] < len(per_mesh): inst_tris += per_mesh[n["mesh"]][0]
        for c in n.get("children", []): walk(c, depth + 1)

    scenes = js.get("scenes", [])
    if scenes:
        sc = scenes[js.get("scene", 0)]
        for r in sc.get("nodes", []): walk(r)
        seen_scene = True
    if not seen_scene: inst_tris = uniq_tris
    # 貼圖
    views = js.get("bufferViews", [])
    textures = []
    for i, im in enumerate(js.get("images", [])):
        raw = None
        if "bufferView" in im:
            bv = views[im["bufferView"]]; s = bv.get("byteOffset", 0); raw = binc[s:s + bv["byteLength"]]
        elif im.get("uri", "").startswith("data:"):
            try: raw = base64.b64decode(im["uri"].split(",", 1)[1])
            except Exception: raw = None
        if raw is not None: dim, fmt = img_size(raw); kb = len(raw) / 1024
        else: dim, fmt, kb = None, "外部檔" if "uri" in im else "未知", 0
        textures.append({"index": i, "format": fmt, "size": dim, "kb": round(kb, 1), "name": im.get("name", "")})
    ext_used = js.get("extensionsUsed", [])
    asset = js.get("asset", {})
    lic = {"copyright": asset.get("copyright"), "generator": asset.get("generator"),
           "extras": asset.get("extras"), "extensions": [e for e in ext_used if "license" in e.lower()]}
    return {
        "file": path, "mb": round(size / 1048576, 3), "triangles_instanced": inst_tris, "triangles_unique": uniq_tris,
        "vertices_unique": uniq_verts, "meshes": len(meshes), "nodes": len(nodes), "materials": len(js.get("materials", [])),
        "textures": textures, "animations": len(js.get("animations", [])), "skins": len(js.get("skins", [])),
        "compression": [e for e in ext_used if e in ("KHR_draco_mesh_compression", "EXT_meshopt_compression", "KHR_texture_basisu")],
        "extensions_used": ext_used, "license": lic,
    }


def judge(r, max_tris, max_mb, max_tex):
    issues = []
    if r["triangles_instanced"] > max_tris: issues.append(f"面數 {r['triangles_instanced']} > {max_tris}")
    if r["mb"] > max_mb: issues.append(f"檔案 {r['mb']} MB > {max_mb} MB")
    for t in r["textures"]:
        if t["size"] and max(t["size"]) > max_tex: issues.append(f"貼圖 #{t['index']} {t['size'][0]}x{t['size'][1]} 邊長 > {max_tex}")
        if t["format"] == "png" and t["kb"] > 2048: issues.append(f"貼圖 #{t['index']} PNG 達 {t['kb']:.0f} KB，建議改 JPEG／WebP／KTX2")
    return issues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+"); ap.add_argument("--target", choices=BUDGET, default="web")
    ap.add_argument("--max-tris", type=int); ap.add_argument("--max-mb", type=float); ap.add_argument("--max-tex", type=int)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    dt, dm, dx = BUDGET[a.target]
    mt, mm, mx = a.max_tris or dt, a.max_mb or dm, a.max_tex or dx
    red = (lambda s: f"\033[31m{s}\033[0m") if sys.stdout.isatty() else (lambda s: s)
    out, code = [], 0
    for f in a.files:
        try: r = analyse(f)
        except Exception as e:
            out.append({"file": f, "error": str(e)}); code = max(code, 2)
            if not a.json: print(red(f"✗ {f}：無法解析：{e}"))
            continue
        r["issues"] = judge(r, mt, mm, mx); out.append(r)
        if r["issues"]: code = max(code, 1)
        if a.json: continue
        print(f"{'✗' if r['issues'] else '✓'} {os.path.basename(f)}  [{a.target}：≤{mt} 面、≤{mm} MB、貼圖邊長 ≤{mx}]")
        print(f"   面數 {r['triangles_instanced']}（不重複 {r['triangles_unique']}）　頂點 {r['vertices_unique']}　網格 {r['meshes']}　材質 {r['materials']}　大小 {r['mb']} MB")
        print(f"   動畫 {r['animations']}　骨架 {r['skins']}　壓縮 {', '.join(r['compression']) or '無'}")
        for t in r["textures"]:
            sz = f"{t['size'][0]}x{t['size'][1]}" if t["size"] else "尺寸未知"
            print(f"   貼圖 #{t['index']} {t['format']} {sz} {t['kb']} KB {t['name']}")
        L = r["license"]
        if L["copyright"] or L["extras"] or L["extensions"]: print(f"   授權欄位：{L['copyright'] or ''} {L['extras'] or ''} {L['extensions'] or ''}".rstrip())
        else: print("   授權欄位：檔內沒有；來源與授權請另記入 來源.md")
        for i in r["issues"]: print(red(f"   ✗ {i}"))
    if a.json: print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(code)


if __name__ == "__main__":
    main()
