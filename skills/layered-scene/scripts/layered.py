#!/usr/bin/env python3
"""分層場景：把「背景→前景」的多張透明圖層組成有層次感的推進動畫。

  python3 layered.py check  layers/*.png
  python3 layered.py key    IN OUT [--color auto|#hex] [--tol 40] [--soft 40] [--erode 1] [--feather 1]
  python3 layered.py web    OUT.html  --layers back.png mid.png front.png [--depths 0,0.5,1] [--auto] ...
  python3 layered.py pptx   OUT.pptx  --layers back.png mid.png front.png [--stops 2] [--seconds 3] ...
  python3 layered.py scaffold OUT_DIR                     # 複製「程式畫圖層」的漫畫風樣板（不需要任何圖）

圖層順序一律「最遠 → 最近」。第 1 張是背景（不透明），其餘需要透明邊。
需要 Pillow、numpy；pptx 另需 python-pptx 與同在 ~/.claude/skills 的 pptx-animate。
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageFilter
except ImportError:
    sys.exit("需要 Pillow 與 numpy：python3 -m pip install --user Pillow numpy")

PERSPECTIVE = 1000.0   # 視角深度（px），數字越小透視越誇張
DEPTH_RANGE = 600.0    # 最遠與最近圖層的距離（px）


# ------------------------------------------------------------------ 共用
def load_rgba(path) -> Image.Image:
    return Image.open(path).convert("RGBA")


def ease(t: float) -> float:
    return t * t * (3 - 2 * t)


def depths_for(n: int, given: str | None) -> list[float]:
    if given:
        vals = [float(x) for x in given.split(",")]
        if len(vals) != n:
            sys.exit(f"--depths 要給 {n} 個數字（最遠 0 → 最近 1），你給了 {len(vals)} 個")
        if any(v < 0 or v > 1 for v in vals):
            sys.exit("--depths 的值要在 0 到 1 之間")
        return vals
    return [i / (n - 1) for i in range(n)] if n > 1 else [1.0]


def zs_for(depths: list[float]) -> list[float]:
    return [-(1 - d) * DEPTH_RANGE for d in depths]


def growth(z: float, c: float) -> float:
    """鏡頭前進 c 之後，這一層相對於起點的放大倍率。"""
    return (PERSPECTIVE - z) / (PERSPECTIVE - z - c)


# ------------------------------------------------------------------ check
def cmd_check(a):
    files = [Path(f) for f in a.files]
    if not files:
        sys.exit("請給圖層檔案")
    sizes = set()
    warn = 0
    print(f"{'#':<3}{'檔案':<28}{'尺寸':<12}{'透明比例':<10}備註")
    for i, f in enumerate(files):
        im = load_rgba(f)
        arr = np.asarray(im)[:, :, 3]
        sizes.add(im.size)
        clear = float((arr < 8).mean())
        notes = []
        if i == 0 and clear > 0.001:
            notes.append("背景層不應有透明洞，推進時會露出底")
        if i > 0 and clear < 0.02:
            notes.append("幾乎不透明，會整片擋住後面的層")
        if i > 0 and clear > 0.97:
            notes.append("幾乎全透明，確認有沒有去背過頭")
        if i > 0:
            edge = np.asarray(im)[:, :, :3].astype(int)
            semi = (arr > 8) & (arr < 247)
            if semi.sum() > 50:
                m = edge[semi].mean(axis=0)
                if m[1] > m[0] + 40 and m[1] > m[2] + 40:
                    notes.append("半透明邊緣偏綠，可能有綠邊，用 key 的 --despill")
        warn += bool(notes)
        print(f"{i + 1:<3}{f.name[:26]:<28}{im.width}x{im.height:<6}{clear * 100:>6.1f}%   {'；'.join(notes)}")
    if len(sizes) > 1:
        print("✗ 圖層尺寸不一致：", sorted(sizes), "（請全部用同樣尺寸，這樣位置才會對齊）")
        sys.exit(1)
    print("✓ 尺寸一致" + (f"，{warn} 層有提醒" if warn else "，沒有發現問題"))


# ------------------------------------------------------------------ key
def hex_to_rgb(s: str):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def cmd_key(a):
    im = load_rgba(a.input)
    arr = np.asarray(im).astype(np.float32)
    rgb = arr[:, :, :3]
    if a.color == "auto":
        border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
        key = np.median(border, axis=0)
    else:
        key = np.array(hex_to_rgb(a.color), dtype=np.float32)
    dist = np.sqrt(((rgb - key) ** 2).sum(axis=2))
    alpha = np.clip((dist - a.tol) / max(a.soft, 1e-6), 0, 1)
    # 去除背景色滲入：C = a*F + (1-a)*K  =>  F = (C - (1-a)*K) / a
    if a.despill:
        safe = np.maximum(alpha, 0.05)[..., None]
        fg = (rgb - (1 - alpha)[..., None] * key) / safe
        rgb = np.where((alpha < 0.98)[..., None], np.clip(fg, 0, 255), rgb)
    a_img = Image.fromarray((alpha * 255).astype(np.uint8), "L")
    if a.erode > 0:
        a_img = a_img.filter(ImageFilter.MinFilter(2 * a.erode + 1))
    if a.feather > 0:
        a_img = a_img.filter(ImageFilter.GaussianBlur(a.feather))
    out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    out.putalpha(a_img)
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    out.save(a.output)
    cov = float((np.asarray(a_img) > 8).mean()) * 100
    print(f"鍵色 {tuple(int(x) for x in key)} → {a.output}（保留 {cov:.1f}% 的畫面）")
    if cov < 1 or cov > 99:
        print("⚠ 保留比例很極端，請看一下成品；可調 --tol／--soft")


# ------------------------------------------------------------------ web
WEB_TEMPLATE = r"""<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
html,body{margin:0;height:100%;background:#0b0d12;color:#e8ecf3;font:15px/1.5 -apple-system,"PingFang TC","Microsoft JhengHei",sans-serif;overflow:hidden}
#frame{position:fixed;inset:0;display:grid;place-items:center}
#stage{position:relative;width:min(100vw,calc(100vh * __AR__));aspect-ratio:__AR__;overflow:hidden;perspective:__P__px;perspective-origin:50% 50%;background:#000}
#world{position:absolute;inset:0;transform-style:preserve-3d;will-change:transform}
.layer{position:absolute;inset:0;will-change:transform;backface-visibility:hidden}
.layer img{display:block;width:100%;height:100%;object-fit:cover;user-select:none;-webkit-user-drag:none}
#bar{position:fixed;left:0;right:0;bottom:0;display:flex;gap:12px;align-items:center;padding:10px 16px;background:linear-gradient(transparent,rgba(0,0,0,.55));opacity:0;transition:opacity .3s}
body:hover #bar,#bar:focus-within{opacity:1}
#bar button{font:inherit;color:inherit;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.3);border-radius:8px;padding:4px 14px;cursor:pointer}
#bar input{flex:1;accent-color:#fff}
#cap{position:absolute;left:0;right:0;bottom:8%;text-align:center;font-size:clamp(16px,2.6vw,32px);font-weight:600;text-shadow:0 2px 12px rgba(0,0,0,.7);pointer-events:none;transition:opacity .5s}
:focus-visible{outline:3px solid #fff;outline-offset:2px}
</style></head><body>
<div id="frame"><div id="stage"><div id="world">
__LAYERS__
</div><div id="cap"></div></div></div>
<div id="bar"><button id="play" aria-label="播放或暫停">暫停</button><input id="seek" type="range" min="0" max="1000" value="0" aria-label="推進位置"><span id="hint">空白鍵：播放／暫停　←→：微調　滑鼠移動：視角微晃</span></div>
<script>
const CFG=__CFG__;
const world=document.getElementById('world'),layers=[...document.querySelectorAll('.layer')],seek=document.getElementById('seek'),play=document.getElementById('play'),cap=document.getElementById('cap');
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
const P=CFG.perspective,R=CFG.range;
let t=0,dir=1,playing=CFG.auto&&!reduce,last=performance.now(),mx=0,my=0,smx=0,smy=0;
const ease=x=>x*x*(3-2*x);
layers.forEach((el,i)=>{const z=-(1-CFG.depths[i])*R;el.dataset.z=z;el.style.transform=`translateZ(${z}px) scale(${((P-z)/P*CFG.overscan).toFixed(4)})`});
function draw(){
 const c=ease(t)*CFG.travel*R, px=ease(t)*CFG.pan*-1, sway=reduce?0:CFG.sway;
 world.style.transform=`translate3d(${(px*100).toFixed(3)}%,0,${c.toFixed(2)}px) rotateY(${(smx*sway*1.2).toFixed(3)}deg) rotateX(${(-smy*sway*0.8).toFixed(3)}deg)`;
 seek.value=Math.round(t*1000);
 if(CFG.captions.length){const k=Math.min(CFG.captions.length-1,Math.floor(t*CFG.captions.length*0.999));cap.textContent=CFG.captions[k]}
}
function tick(now){const dt=(now-last)/1000;last=now;
 if(playing){t+=dir*dt/CFG.seconds;if(t>=1){t=1;if(CFG.loop){dir=-1}else{playing=false}}if(t<=0){t=0;dir=1}}
 smx+=(mx-smx)*0.08;smy+=(my-smy)*0.08;draw();requestAnimationFrame(tick)}
seek.oninput=()=>{t=seek.value/1000;playing=false;play.textContent='播放'};
play.onclick=()=>{playing=!playing;if(playing&&t>=1){t=0;dir=1}play.textContent=playing?'暫停':'播放'};
addEventListener('keydown',e=>{if(e.code==='Space'){e.preventDefault();play.click()}if(e.code==='ArrowRight'){t=Math.min(1,t+0.05);playing=false}if(e.code==='ArrowLeft'){t=Math.max(0,t-0.05);playing=false}});
addEventListener('pointermove',e=>{mx=e.clientX/innerWidth-0.5;my=e.clientY/innerHeight-0.5});
play.textContent=playing?'暫停':'播放';requestAnimationFrame(tick);
</script></body></html>
"""


def data_uri(im: Image.Image, fmt: str, quality: int) -> str:
    buf = io.BytesIO()
    if fmt == "webp":
        try:
            im.save(buf, "WEBP", quality=quality, method=4)
            return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
        except Exception:
            buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def cmd_web(a):
    files = [Path(f) for f in a.layers]
    if len(files) < 2:
        sys.exit("至少要 2 層（背景＋一層前景）")
    ims = [load_rgba(f) for f in files]
    if len({i.size for i in ims}) > 1:
        sys.exit("圖層尺寸不一致，先用 check 看一下")
    w, h = ims[0].size
    depths = depths_for(len(ims), a.depths)
    caps = [c for c in (a.captions or "").split("|") if c.strip()]
    layers_html = "\n".join(
        f'<div class="layer" aria-hidden="true"><img alt="" src="{data_uri(im, a.format, a.quality)}"></div>' for im in ims
    )
    cfg = {"depths": depths, "perspective": PERSPECTIVE, "range": DEPTH_RANGE, "travel": a.travel, "pan": a.pan,
           "sway": a.sway, "seconds": a.seconds, "auto": a.auto, "loop": not a.once, "overscan": a.overscan, "captions": caps}
    html = (WEB_TEMPLATE.replace("__TITLE__", a.title).replace("__AR__", f"{w}/{h}").replace("__P__", str(int(PERSPECTIVE)))
            .replace("__LAYERS__", layers_html).replace("__CFG__", json.dumps(cfg, ensure_ascii=False)))
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"✓ {out}（{len(ims)} 層，{out.stat().st_size / 1e6:.1f} MB，單一檔案、離線可開）")


# ------------------------------------------------------------------ pptx
def cmd_pptx(a):
    try:
        from pptx import Presentation
        from pptx.util import Emu, Pt
        from pptx.dml.color import RGBColor
    except ImportError:
        sys.exit("需要 python-pptx：python3 -m pip install --user python-pptx")
    files = [Path(f) for f in a.layers]
    if len(files) < 2:
        sys.exit("至少要 2 層（背景＋一層前景）")
    ims = [load_rgba(f) for f in files]
    if len({i.size for i in ims}) > 1:
        sys.exit("圖層尺寸不一致，先用 check 看一下")
    depths = depths_for(len(ims), a.depths)
    zs = zs_for(depths)
    caps = [c.strip() for c in (a.captions or "").split("|")]
    n_slides = a.stops + 1
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)   # 16:9
    SW, SH = prs.slide_width, prs.slide_height
    blank = prs.slide_layouts[6]
    tmp = Path(tempfile.mkdtemp(prefix="layered-pptx-"))
    pngs = []
    for i, im in enumerate(ims):
        p = tmp / f"layer-{i + 1}.png"
        im.save(p, optimize=True)
        pngs.append(p)
    for k in range(n_slides):
        t = k / a.stops
        c = ease(t) * a.travel * DEPTH_RANGE
        slide = prs.slides.add_slide(blank)
        for i, (p, z) in enumerate(zip(pngs, zs)):
            g = growth(z, c) * a.overscan
            wv, hv = int(SW * g), int(SH * g)
            shift = int(-ease(t) * a.pan * SW * (1 + depths[i]))   # 越近的層橫移越多
            pic = slide.shapes.add_picture(str(p), int((SW - wv) / 2) + shift, int((SH - hv) / 2), wv, hv)
            pic.name = f"!!layer-{i + 1}"          # 開頭兩個驚嘆號 = 讓 Morph 強制配對同名物件
        cap = caps[min(k, len(caps) - 1)] if caps and caps[0] else ""
        if cap:
            tb = slide.shapes.add_textbox(int(SW * 0.1), int(SH * 0.82), int(SW * 0.8), int(SH * 0.1))
            tb.name = "!!caption"
            tf = tb.text_frame
            tf.word_wrap = True
            run = tf.paragraphs[0].add_run()
            run.text = cap
            run.font.size = Pt(28)
            run.font.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)
            tf.paragraphs[0].alignment = 2
    stage = tmp / "stage.pptx"
    prs.save(stage)
    # Morph 換頁：第 2 頁起，每頁都用 Morph 接上一頁
    anim = Path.home() / ".claude" / "skills" / "pptx-animate" / "scripts" / "animate_pptx.py"
    if not anim.is_file():
        sys.exit(f"找不到 {anim}（需要 pptx-animate skill 來寫入 Morph 換頁）")
    plan = {"transition": {"type": "none"},
            "slides": {str(k + 1): {"transition": {"type": "morph", "duration": a.seconds}} for k in range(1, n_slides)}}
    plan_path = tmp / "plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, str(anim), str(stage), str(plan_path), "-o", str(out)], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("寫入 Morph 失敗：\n" + r.stdout + r.stderr)
    print(f"✓ {out}（{n_slides} 頁，{len(ims)} 層；第 2 頁起用 Morph 換頁，時長 {a.seconds} 秒）")
    print("  播放時從第 1 頁開始，按下一頁就會推進。需要 PowerPoint 365／2019 以上；Google Slides 與 Keynote 不支援 Morph。")


# ------------------------------------------------------------------ scaffold
def cmd_scaffold(a):
    import shutil
    src = Path(__file__).resolve().parent.parent / "assets" / "manga-scene"
    if not src.is_dir():
        sys.exit(f"找不到樣板：{src}")
    dst = Path(a.out_dir)
    if dst.exists() and any(dst.iterdir()) and not a.force:
        sys.exit(f"{dst} 已有檔案；要覆蓋請加 --force")
    shutil.copytree(src, dst, dirs_exist_ok=True)
    print(f"✓ 樣板已複製到 {dst}")
    print("  用瀏覽器開 demo.html；改裡面的文字、章節、步驟數。動畫編排說明見 references/choreography.md")


# ------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    c = sp.add_parser("check"); c.add_argument("files", nargs="+"); c.set_defaults(fn=cmd_check)

    k = sp.add_parser("key")
    k.add_argument("input"); k.add_argument("output")
    k.add_argument("--color", default="auto", help="auto 取四邊中位數，或 #rrggbb")
    k.add_argument("--tol", type=float, default=40, help="與鍵色多接近算背景（0-441）")
    k.add_argument("--soft", type=float, default=40, help="過渡寬度，越大邊緣越柔")
    k.add_argument("--erode", type=int, default=1, help="邊緣內縮像素，去掉殘留色邊")
    k.add_argument("--feather", type=float, default=1.0, help="邊緣羽化半徑")
    k.add_argument("--no-despill", dest="despill", action="store_false", help="不做去背景色滲入")
    k.set_defaults(fn=cmd_key)

    def common(p):
        p.add_argument("output")
        p.add_argument("--layers", nargs="+", required=True, help="由最遠到最近")
        p.add_argument("--depths", help="每層深度 0（最遠）到 1（最近），逗號分隔；預設平均分配")
        p.add_argument("--travel", type=float, default=0.35, help="鏡頭推進距離，佔深度範圍的比例（0.2 柔和、0.5 強烈）")
        p.add_argument("--pan", type=float, default=0.0, help="推進時的橫向平移（畫面寬度比例，例 0.03）")
        p.add_argument("--overscan", type=float, default=1.06, help="整體預先放大，避免晃動時露出邊")
        p.add_argument("--captions", help="每一段的字幕，用 | 分隔")

    w = sp.add_parser("web", help="單一離線 HTML（CSS 3D）")
    common(w)
    w.add_argument("--title", default="分層場景")
    w.add_argument("--seconds", type=float, default=10, help="推進一趟的秒數")
    w.add_argument("--auto", action="store_true", help="開啟就自動播放")
    w.add_argument("--once", action="store_true", help="只播一次（預設來回循環）")
    w.add_argument("--sway", type=float, default=1.0, help="滑鼠視角微晃的強度，0 關閉")
    w.add_argument("--format", choices=["webp", "png"], default="webp"); w.add_argument("--quality", type=int, default=88)
    w.set_defaults(fn=cmd_web)

    p = sp.add_parser("pptx", help="PowerPoint：多頁＋Morph 換頁做出推進")
    common(p)
    p.add_argument("--stops", type=int, default=2, help="推進分幾段（頁數 = 段數 + 1）")
    p.add_argument("--seconds", type=float, default=3.0, help="每次 Morph 換頁的秒數")
    p.set_defaults(fn=cmd_pptx)

    sc = sp.add_parser("scaffold", help="複製程式畫圖層的漫畫風樣板（CSS 3D，不需要圖）")
    sc.add_argument("out_dir"); sc.add_argument("--force", action="store_true"); sc.set_defaults(fn=cmd_scaffold)

    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
