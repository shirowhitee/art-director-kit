#!/usr/bin/env python3
"""驗證你的 Cloudflare 帳號上各生圖模型的實際行為，並產出對照圖。會耗用免費額度（約 17 張 512×512 小圖）。

  python3 verify_models.py [--dir out_dir] [--only basic,seed,params,negative,edit]

測什麼（依優先順序，額度用完就停）：
  basic     每個模型都能生一張 512×512（含新版 gen.py 的 multipart、二進位回應、JSON 回應三條路徑）
  seed      phoenix、lucid、k9 用同一個 seed 生兩次，內容是否相同（做成套系列圖會用到）
  params    k9 接不接受 --steps 與 --guidance
  edit      k9、k4、dev 單張參考圖改色（比較三個模型的編輯效果，輸出對照圖給人看）
  negative  phoenix 有／沒有反向提示詞的對照圖（輸出對照圖給人看）
結果印在畫面上，並寫成 out_dir/verify_report.md。對照圖要人（或 AI）自己看過才能下結論。
"""
# Windows：預設編碼不是 UTF-8 時（例如繁中 Windows 的 cp950），改用 UTF-8 模式重跑一次，避免中文亂碼或讀檔失敗
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode and not _os.environ.get("PYTHONUTF8"):
    import subprocess as _sp
    _os.environ["PYTHONUTF8"] = "1"
    raise SystemExit(_sp.call([_sys.executable] + _sys.argv))
import argparse, hashlib, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "gen.py")
IMGTOOL = os.path.join(HERE, "imgtool.py")
PROMPT = "a small ceramic teapot on a wooden table, soft window light, product photo"
MODELS = ["k9", "k4", "dev", "phoenix", "lucid", "schnell"]
QUOTA = False
LINES = []


def say(s=""):
    print(s, flush=True); LINES.append(s)


def gen(prompt, out, model, extra=()):
    """回傳 (成功, 秒數, 訊息)。偵測到額度用完會設 QUOTA。"""
    global QUOTA
    if QUOTA:
        return False, 0, "已停止（額度用完）"
    cmd = [sys.executable, GEN, prompt, "--model", model, "--out", out] + list(extra)
    if model != "schnell" and "--size" not in extra:
        cmd += ["--size", "512x512"]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    msg = (r.stdout + r.stderr).strip().splitlines()
    last = msg[-1] if msg else ""
    if "額度" in (r.stdout + r.stderr):
        QUOTA = True
        return False, time.time() - t0, "今天的免費額度用完了"
    return os.path.exists(out) and os.path.getsize(out) > 0, time.time() - t0, last


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def sizeof(p):
    try:
        from PIL import Image
        return "x".join(map(str, Image.open(p).size))
    except Exception:
        return f"{os.path.getsize(p) // 1024} KB"


def sheet(out, files):
    files = [f for f in files if os.path.exists(f)]
    if len(files) >= 2:
        subprocess.run([sys.executable, IMGTOOL, "grid", out] + files + ["--cols", str(min(4, len(files))), "--cell", "400x400", "--gap", "8", "--bg", "#222"], capture_output=True)
        return out if os.path.exists(out) else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=os.path.join(tempfile.gettempdir(), "art-verify"))
    ap.add_argument("--only", default="basic,seed,params,edit,negative")
    a = ap.parse_args()
    os.makedirs(a.dir, exist_ok=True)
    todo = a.only.split(",")
    say(f"# 生圖模型驗證（{time.strftime('%Y-%m-%d %H:%M')}）\n輸出資料夾：{a.dir}\n")

    if "basic" in todo:
        say("## basic：每個模型生一張 512×512")
        for m in MODELS:
            out = os.path.join(a.dir, f"basic_{m}.jpg")
            ok, sec, msg = gen(PROMPT, out, m)
            say(f"- {m:8s} {'OK ' if ok else 'FAIL'} {sec:5.1f}s  {sizeof(out) if ok else msg}")
        if QUOTA: say("\n⚠ 額度用完，後面的測試略過。明天或稍後再執行。"); return finish(a)

    if "seed" in todo:
        say("\n## seed：同一個 seed 生兩次，內容是否相同")
        for m in ("phoenix", "lucid", "k9"):
            r1, r2, r3 = (os.path.join(a.dir, f"seed_{m}_{i}.jpg") for i in (1, 2, 3))
            ok1, *_ = gen(PROMPT, r1, m, ("--seed", "42")); ok2, *_ = gen(PROMPT, r2, m, ("--seed", "42")); ok3, *_ = gen(PROMPT, r3, m, ("--seed", "7"))
            if not (ok1 and ok2 and ok3):
                say(f"- {m:8s} 無法完成（{'額度用完' if QUOTA else '生圖失敗，可能不接受 seed'}）");
                if QUOTA: return finish(a)
                continue
            same, diff = sha(r1) == sha(r2), sha(r1) != sha(r3)
            say(f"- {m:8s} 同 seed 兩次{'完全相同 ✓' if same else '不同 ✗'}；換 seed {'會變' if diff else '沒變（seed 可能被忽略）'}")

    if "params" in todo:
        say("\n## params：k9 接不接受 --steps 與 --guidance")
        out = os.path.join(a.dir, "params_k9.jpg")
        ok, sec, msg = gen(PROMPT, out, "k9", ("--steps", "8", "--guidance", "3"))
        say(f"- k9 --steps 8 --guidance 3：{'被接受（不代表有效，要和預設比較畫質）' if ok else '失敗：' + msg}")
        if QUOTA: return finish(a)

    if "edit" in todo:
        say("\n## edit：單張參考圖改色（k9、k4、dev）")
        ref = os.path.join(a.dir, "edit_ref.png")
        try:
            from PIL import Image, ImageDraw
            im = Image.new("RGB", (512, 512), (235, 235, 235)); ImageDraw.Draw(im).ellipse((156, 156, 356, 356), fill=(40, 90, 200)); im.save(ref)
        except Exception as e:
            say(f"- 無法建立測試圖（缺 Pillow）：{e}"); ref = None
        outs = [ref] if ref else []
        for m in ("k9", "k4", "dev"):
            if not ref: break
            out = os.path.join(a.dir, f"edit_{m}.jpg")
            ok, sec, msg = gen("Change the blue circle to red. Keep the same shape, position and the plain light grey background.", out, m, ("--ref", ref))
            say(f"- {m:4s} {'OK ' if ok else 'FAIL'} {sec:5.1f}s  {'' if ok else msg}")
            if ok: outs.append(out)
            if QUOTA: break
        s = sheet(os.path.join(a.dir, "edit_sheet.png"), outs)
        if s: say(f"  對照圖（第一張是原圖，之後依序 k9、k4、dev）：{s}")
        if QUOTA: return finish(a)

    if "negative" in todo:
        say("\n## negative：phoenix 有／沒有反向提示詞")
        p = "a teapot and a green apple on a wooden table, studio photo"
        a1, a2 = os.path.join(a.dir, "neg_without.jpg"), os.path.join(a.dir, "neg_with.jpg")
        ok1, *_ = gen(p, a1, "phoenix", ("--seed", "5")); ok2, *_ = gen(p, a2, "phoenix", ("--seed", "5", "--negative", "apple"))
        if ok1 and ok2:
            s = sheet(os.path.join(a.dir, "neg_sheet.png"), [a1, a2])
            say(f"- 完成。對照圖（左：沒有反向提示詞，右：反向提示詞寫 apple，右邊應該沒有蘋果）：{s}")
        else:
            say("- 未完成" + ("（額度用完）" if QUOTA else ""))
    finish(a)


def finish(a):
    rp = os.path.join(a.dir, "verify_report.md")
    open(rp, "w", encoding="utf8").write("\n".join(LINES) + "\n")
    say(f"\n報告已存：{rp}")
    sys.exit(2 if QUOTA else 0)


if __name__ == "__main__":
    main()
