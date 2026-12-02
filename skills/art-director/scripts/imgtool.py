#!/usr/bin/env python3
"""Small image post-processing toolkit (Pillow + numpy only, offline).

Run:  python3 imgtool.py <command> ...      (python3 imgtool.py -h for the list)

Commands
  info    IN
  crop    IN OUT (--box L,T,R,B | --ratio W:H | --square) [--gravity center|n|s|e|w|ne|nw|se|sw]
  fit     IN OUT --size WxH [--mode cover|contain] [--bg transparent|#hex] [--gravity ...]
  rmbg    IN OUT [--threshold 0] [--feather 0]                           (any background -> transparent, U2-Net model)
  keyout  IN OUT [--color auto|#hex] [--tol 40] [--soft 30] [--shrink 0] [--global]   (flat colour -> transparent)
  trim    IN OUT [--pad 0]                                               (crop to non-transparent area)
  grid    OUT IN... [--cols 3] [--cell WxH] [--gap 16] [--bg #hex|transparent] [--mode contain|cover] [--margin 0]
  overlay BASE TOP OUT [--anchor center|n|s|e|w|ne|nw|se|sw] [--pos X,Y] [--scale 0.5] [--opacity 1] [--margin 0]
  round   IN OUT --radius N
  convert IN OUT [--quality 90] [--bg #hex]                              (format by extension; flattens for JPG)
Colours: #rrggbb or names such as white. Output formats follow the file extension (png keeps transparency).
"""
# Windows：預設編碼不是 UTF-8 時（例如繁中 Windows 的 cp950），改用 UTF-8 模式重跑一次，避免中文亂碼或讀檔失敗
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode and not _os.environ.get("PYTHONUTF8"):
    import subprocess as _sp
    _os.environ["PYTHONUTF8"] = "1"
    raise SystemExit(_sp.call([_sys.executable] + _sys.argv))
import argparse, os, sys
from PIL import Image, ImageColor, ImageDraw, ImageFilter
import numpy as np

GRAV = {"center": (.5, .5), "n": (.5, 0), "s": (.5, 1), "e": (1, .5), "w": (0, .5),
        "ne": (1, 0), "nw": (0, 0), "se": (1, 1), "sw": (0, 1)}


def load(p):
    return Image.open(p).convert("RGBA")


def save(im, p):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    ext = os.path.splitext(p)[1].lower()
    if ext in (".jpg", ".jpeg"):
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.split()[3])
        bg.save(p, quality=92)
    else:
        im.save(p)
    print(f"OK {p} {im.size[0]}x{im.size[1]}")


def color(s, alpha_ok=True):
    if s == "transparent":
        return (0, 0, 0, 0)
    c = ImageColor.getcolor(s, "RGBA")
    return c


def crop_to_ratio(im, rw, rh, g):
    w, h = im.size
    if w / h > rw / rh:
        nw, nh = round(h * rw / rh), h
    else:
        nw, nh = w, round(w * rh / rw)
    gx, gy = GRAV[g]
    l, t = round((w - nw) * gx), round((h - nh) * gy)
    return im.crop((l, t, l + nw, t + nh))


def parse_size(s):
    w, h = s.lower().split("x")
    return int(w), int(h)


def cmd_info(a):
    im = Image.open(a.input)
    print(f"{a.input}: {im.size[0]}x{im.size[1]} mode={im.mode} format={im.format}")


def cmd_crop(a):
    im = load(a.input)
    if a.box:
        l, t, r, b = (int(v) for v in a.box.split(","))
        im = im.crop((l, t, r, b))
    elif a.square:
        im = crop_to_ratio(im, 1, 1, a.gravity)
    elif a.ratio:
        rw, rh = (float(v) for v in a.ratio.split(":"))
        im = crop_to_ratio(im, rw, rh, a.gravity)
    else:
        sys.exit("crop 需要 --box、--ratio 或 --square 其中之一")
    save(im, a.output)


def fit_into(im, w, h, mode, bg, g):
    if mode == "cover":
        im = crop_to_ratio(im, w, h, g)
        return im.resize((w, h), Image.LANCZOS)
    s = min(w / im.width, h / im.height)
    nw, nh = max(1, round(im.width * s)), max(1, round(im.height * s))
    im = im.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", (w, h), bg)
    gx, gy = GRAV[g]
    canvas.alpha_composite(im, (round((w - nw) * gx), round((h - nh) * gy)))
    return canvas


def cmd_fit(a):
    w, h = parse_size(a.size)
    save(fit_into(load(a.input), w, h, a.mode, color(a.bg), a.gravity), a.output)


def cmd_keyout(a):
    im = load(a.input)
    arr = np.asarray(im).astype(np.float32)
    rgb = arr[..., :3]
    if a.color == "auto":
        h, w = rgb.shape[:2]
        pts = np.array([rgb[0, 0], rgb[0, w - 1], rgb[h - 1, 0], rgb[h - 1, w - 1]])
        key = np.median(pts, axis=0)
        spread = np.abs(pts - key).max()
        if spread > 40:
            print(f"注意：四個角落顏色差異大（{spread:.0f}），背景可能不是純色，結果請自行檢查", file=sys.stderr)
    else:
        key = np.array(ImageColor.getcolor(a.color, "RGB"), dtype=np.float32)
    dist = np.sqrt(((rgb - key) ** 2).sum(axis=2))
    near = dist <= a.tol + a.soft
    if a.glob:
        region = near
    else:
        # only background connected to the border is removed, so same-coloured details inside the subject survive
        region = np.zeros_like(near)
        region[0, :], region[-1, :], region[:, 0], region[:, -1] = True, True, True, True
        region &= near
        for _ in range(8000):  # grow from the border through matching pixels until nothing changes
            g = region.copy()
            g[1:, :] |= region[:-1, :]; g[:-1, :] |= region[1:, :]
            g[:, 1:] |= region[:, :-1]; g[:, :-1] |= region[:, 1:]
            g &= near
            if (g == region).all():
                break
            region = g
    alpha = np.where(region, np.clip((dist - a.tol) / max(a.soft, 1e-3), 0, 1), 1.0)
    out = arr.copy()
    out[..., 3] = np.minimum(out[..., 3], alpha * 255)
    if a.shrink:  # pull the edge inward to drop the light halo left by shadows / anti-aliasing
        al = Image.fromarray(out[..., 3].astype(np.uint8), "L").filter(ImageFilter.MinFilter(2 * a.shrink + 1))
        out[..., 3] = np.asarray(al)
    removed = 100 * (1 - alpha.mean())
    print(f"已透明化約 {removed:.0f}% 的面積")
    save(Image.fromarray(out.astype(np.uint8), "RGBA"), a.output)


MODEL_PATH = os.path.expanduser("~/.cache/imgtool/u2net.onnx")


def cmd_rmbg(a):
    """Remove background of any subject with the U2-Net model (offline, onnxruntime)."""
    try:
        import onnxruntime as ort
    except ImportError:
        sys.exit("缺少 onnxruntime。改用 keyout（純色背景）或請使用者決定是否安裝。")
    if not os.path.exists(a.model):
        sys.exit(f"找不到模型 {a.model}。見 SKILL.md「去背模型」一節。")
    im = load(a.input)
    rgb = im.convert("RGB").resize((320, 320), Image.LANCZOS)
    x = np.asarray(rgb).astype(np.float32)
    x = x / max(float(x.max()), 1e-6)
    x = (x - np.array([0.485, 0.456, 0.406], dtype=np.float32)) / np.array([0.229, 0.224, 0.225], dtype=np.float32)
    x = x.transpose(2, 0, 1)[None].astype(np.float32)
    sess = ort.InferenceSession(a.model, providers=["CPUExecutionProvider"])
    pred = sess.run(None, {sess.get_inputs()[0].name: x})[0][0, 0]
    pred = (pred - pred.min()) / max(float(pred.max() - pred.min()), 1e-6)
    mask = Image.fromarray((pred * 255).astype(np.uint8), "L").resize(im.size, Image.LANCZOS)
    if a.threshold:
        t = a.threshold
        mask = mask.point(lambda v: 0 if v < t - 20 else (255 if v > t + 20 else round((v - (t - 20)) * 255 / 40)))
    if a.feather:
        mask = mask.filter(ImageFilter.GaussianBlur(a.feather))
    im.putalpha(Image.fromarray(np.minimum(np.asarray(im.split()[3]), np.asarray(mask))))
    save(im, a.output)


def cmd_trim(a):
    im = load(a.input)
    bbox = im.split()[3].point(lambda v: 255 if v > 8 else 0).getbbox()
    if not bbox:
        sys.exit("整張圖都是透明的")
    l, t, r, b = bbox
    p = a.pad
    im = im.crop((max(0, l - p), max(0, t - p), min(im.width, r + p), min(im.height, b + p)))
    save(im, a.output)


def cmd_grid(a):
    cw, ch = parse_size(a.cell)
    n = len(a.inputs)
    cols = min(a.cols, n)
    rows = -(-n // cols)
    m, g = a.margin, a.gap
    W, H = m * 2 + cols * cw + (cols - 1) * g, m * 2 + rows * ch + (rows - 1) * g
    canvas = Image.new("RGBA", (W, H), color(a.bg))
    for i, p in enumerate(a.inputs):
        cell = fit_into(load(p), cw, ch, a.mode, (0, 0, 0, 0), "center")
        canvas.alpha_composite(cell, (m + (i % cols) * (cw + g), m + (i // cols) * (ch + g)))
    save(canvas, a.output)


def cmd_overlay(a):
    base, top = load(a.base), load(a.top)
    if a.scale != 1:
        top = top.resize((max(1, round(top.width * a.scale)), max(1, round(top.height * a.scale))), Image.LANCZOS)
    if a.opacity < 1:
        top.putalpha(top.split()[3].point(lambda v: round(v * a.opacity)))
    if a.pos:
        x, y = (int(v) for v in a.pos.split(","))
    else:
        gx, gy = GRAV[a.anchor]
        x = round(a.margin + (base.width - top.width - 2 * a.margin) * gx)
        y = round(a.margin + (base.height - top.height - 2 * a.margin) * gy)
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.alpha_composite(top, (x, y)) if (x >= 0 and y >= 0) else layer.paste(top, (x, y))
    save(Image.alpha_composite(base, layer), a.output)


def cmd_round(a):
    im = load(a.input)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), a.radius, fill=255)
    im.putalpha(Image.fromarray(np.minimum(np.asarray(im.split()[3]), np.asarray(mask))))
    save(im, a.output)


def cmd_convert(a):
    im = load(a.input)
    if os.path.splitext(a.output)[1].lower() in (".jpg", ".jpeg"):
        bg = Image.new("RGBA", im.size, color(a.bg))
        im = Image.alpha_composite(bg, im)
    save(im, a.output)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *args):
        p = sp.add_parser(name)
        p.set_defaults(fn=fn)
        return p

    p = add("info", cmd_info); p.add_argument("input")
    p = add("crop", cmd_crop); p.add_argument("input"); p.add_argument("output")
    p.add_argument("--box"); p.add_argument("--ratio"); p.add_argument("--square", action="store_true")
    p.add_argument("--gravity", default="center", choices=GRAV)
    p = add("fit", cmd_fit); p.add_argument("input"); p.add_argument("output")
    p.add_argument("--size", required=True); p.add_argument("--mode", default="cover", choices=["cover", "contain"])
    p.add_argument("--bg", default="transparent"); p.add_argument("--gravity", default="center", choices=GRAV)
    p = add("keyout", cmd_keyout); p.add_argument("input"); p.add_argument("output")
    p.add_argument("--color", default="auto"); p.add_argument("--tol", type=float, default=40)
    p.add_argument("--soft", type=float, default=30); p.add_argument("--global", dest="glob", action="store_true")
    p.add_argument("--shrink", type=int, default=0, help="內縮邊緣 N 像素去白邊（常用 1–3）")
    p = add("rmbg", cmd_rmbg); p.add_argument("input"); p.add_argument("output")
    p.add_argument("--model", default=MODEL_PATH); p.add_argument("--threshold", type=int, default=0,
                   help="0 keeps the soft mask; ~128 makes edges crisper")
    p.add_argument("--feather", type=float, default=0, help="blur radius to soften edges")
    p = add("trim", cmd_trim); p.add_argument("input"); p.add_argument("output"); p.add_argument("--pad", type=int, default=0)
    p = add("grid", cmd_grid); p.add_argument("output"); p.add_argument("inputs", nargs="+")
    p.add_argument("--cols", type=int, default=3); p.add_argument("--cell", default="512x512")
    p.add_argument("--gap", type=int, default=16); p.add_argument("--margin", type=int, default=0)
    p.add_argument("--bg", default="white"); p.add_argument("--mode", default="contain", choices=["cover", "contain"])
    p = add("overlay", cmd_overlay); p.add_argument("base"); p.add_argument("top"); p.add_argument("output")
    p.add_argument("--anchor", default="center", choices=GRAV); p.add_argument("--pos")
    p.add_argument("--scale", type=float, default=1.0); p.add_argument("--opacity", type=float, default=1.0)
    p.add_argument("--margin", type=int, default=0)
    p = add("round", cmd_round); p.add_argument("input"); p.add_argument("output"); p.add_argument("--radius", type=int, required=True)
    p = add("convert", cmd_convert); p.add_argument("input"); p.add_argument("output")
    p.add_argument("--quality", type=int, default=90); p.add_argument("--bg", default="white")

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
