#!/usr/bin/env python3
"""Re-run the art-director model benchmark and build labelled contact sheets.

  python3 bench.py --models k9 phoenix --prompts flat --dir /tmp/bench

WARNING: every image spends the shared free daily budget (10,000 neurons). The full default
(6 models x 3 prompts = 18 images) used most of a day's quota. Test only the new or changed
model(s) and one prompt unless there is a real reason.
Results are a single sample per cell: look at the sheets, then record findings in notebook.md
and references/models.md.
"""
# Windows：預設編碼不是 UTF-8 時（例如繁中 Windows 的 cp950），改用 UTF-8 模式重跑一次，避免中文亂碼或讀檔失敗
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode and not _os.environ.get("PYTHONUTF8"):
    import subprocess as _sp
    _os.environ["PYTHONUTF8"] = "1"
    raise SystemExit(_sp.call([_sys.executable] + _sys.argv))
import argparse, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = "1536x864"
PROMPTS = {
    "text": "A clean modern presentation cover slide, large bold headline text reading 'Acme' and below it Chinese text '智能報價決策系統', dark navy background, thin cyan accent line, minimal corporate design",
    "flat": "Flat vector illustration of a small team of business people reviewing a quotation dashboard on a large screen, soft blue and teal palette, clean shapes, no text, wide composition",
    "photo": "Photograph of a modern bright office meeting room with glass walls and a large wall display showing charts, soft natural light, shallow depth of field, realistic, no text",
}
ALL = ["k9", "k4", "dev", "phoenix", "lucid", "schnell"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=ALL)
    ap.add_argument("--prompts", nargs="+", default=list(PROMPTS), choices=list(PROMPTS))
    ap.add_argument("--dir", default="bench_out")
    a = ap.parse_args()
    os.makedirs(a.dir, exist_ok=True)
    done = {}
    for pk in a.prompts:
        for m in a.models:
            out = os.path.join(a.dir, f"{m}_{pk}.jpg")
            cmd = [sys.executable, os.path.join(HERE, "gen.py"), PROMPTS[pk], "--model", m, "--out", out]
            if m != "schnell":
                cmd += ["--size", SIZE]
            t0 = time.time()
            r = subprocess.run(cmd, capture_output=True, text=True)
            ok = os.path.exists(out)
            done[(m, pk)] = ok
            print(f"{pk:6s} {m:8s} {'OK ' if ok else 'FAIL'} {time.time() - t0:5.1f}s {'' if ok else (r.stdout + r.stderr).strip()[:160]}", flush=True)
            if not ok and "額度" in (r.stdout + r.stderr):
                print("額度用完，停止。")
                return sheets(a, done)
    sheets(a, done)


def sheets(a, done):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return
    f = ImageFont.load_default(size=30)
    for pk in a.prompts:
        cells = [m for m in a.models if done.get((m, pk))]
        if not cells:
            continue
        cw, ch = 720, 405
        rows = -(-len(cells) // 2)
        sheet = Image.new("RGB", (cw * 2 + 30, ch * rows + 10 * (rows + 1)), "#222")
        for i, m in enumerate(cells):
            im = Image.open(os.path.join(a.dir, f"{m}_{pk}.jpg")).convert("RGB")
            im.thumbnail((cw, ch))
            cell = Image.new("RGB", (cw, ch), "#444")
            cell.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2))
            d = ImageDraw.Draw(cell)
            d.rectangle((0, 0, cw, 40), fill=(0, 0, 0))
            d.text((10, 4), m, fill="white", font=f)
            sheet.paste(cell, (10 + (i % 2) * (cw + 10), 10 + (i // 2) * (ch + 10)))
        p = os.path.join(a.dir, f"sheet_{pk}.jpg")
        sheet.save(p, quality=88)
        print("sheet", p)


if __name__ == "__main__":
    main()
