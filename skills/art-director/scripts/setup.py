#!/usr/bin/env python3
"""art-director 安裝精靈：掃描這台電腦，讓你決定要不要納入各個整合項目，並記住你的決定。

  python3 setup.py                         互動精靈（可以重複開啟；輸入錯了會回到選單，不會直接結束）
  python3 setup.py --check [--json]        只偵測並列出項目，不改任何東西
  python3 setup.py --pending [--brief|--json]   列出「等你決定」的項目：新偵測到的軟體、改版後新增的項目…
  python3 setup.py --decide id=include|decline|later[,…]   只記錄你的決定，不安裝
  python3 setup.py --install a,b --yes     安裝／整合指定項目（必須先徵得使用者同意）
  python3 setup.py --write-launcher        建立短指令入口

隨時可以重新開啟精靈（不用問 AI）：  bash ~/.config/art-kit/setup

什麼時候會再問你一次：
  - 你選了「略過」，但後來電腦上新出現了相關的軟體
  - 這個 skill 改版後新增了整合項目
  - 你選了「稍後」，而且過了 14 天
  - 你選了「納入」，但還沒有完成
其他時候不會一直問。
"""
from __future__ import annotations
# Windows：預設編碼不是 UTF-8 時（例如繁中 Windows 的 cp950），改用 UTF-8 模式重跑一次，避免中文亂碼或讀檔失敗
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode and not _os.environ.get("PYTHONUTF8"):
    import subprocess as _sp
    _os.environ["PYTHONUTF8"] = "1"
    raise SystemExit(_sp.call([_sys.executable] + _sys.argv))

import argparse
import getpass
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILE_PY = HERE / "profile.py"
CF_SCRIPT = HERE / "setup-cloudflare.sh"

CATALOG_VERSION = 3          # 新增整合項目時把這個數字加 1，已經用過精靈的人才會被問到新的項目
SNOOZE_DAYS = 14
SETUP_HINT = "bash ~/.config/art-kit/setup"
LAUNCHER = Path.home() / ".config" / "art-kit" / "setup"

U2NET_URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net.onnx"
U2NET_SIZE = 175997641
U2NET_MD5 = "60024c5c889badc19c04ad937298a77b"
U2NET_PATH = Path.home() / ".cache" / "imgtool" / "u2net.onnx"

AGY_INSTALL_URL = "https://antigravity.google/cli/install.sh"
GEMINI_API_INSTALL_URL = "https://raw.githubusercontent.com/google-gemini/gemini-api-cli/main/scripts/install.sh"
GEMINI_API_REPO_URL = "https://github.com/google-gemini/gemini-api-cli"


# ---------------------------------------------------------------- 基本工具
def is_tty() -> bool:
    return os.environ.get("ART_KIT_INTERACTIVE") == "1" or sys.stdin.isatty()


def relaunch_in_terminal(argv: list) -> bool:
    """沒有鍵盤輸入時，另開一個終端機視窗重跑自己（與 setup-cloudflare.sh 同一套作法）。失敗回傳 False。"""
    import shlex, subprocess
    cmd = "ART_KIT_RELAUNCHED=1 " + " ".join(shlex.quote(a) for a in argv)
    if os.environ.get("ART_KIT_NO_RELAUNCH") == "1":      # 測試或不想彈窗時用
        return False
    if os.environ.get("ART_KIT_RELAUNCH_DRY") == "1":     # 只印出會執行的指令，不開窗
        print("[dry] " + cmd)
        return True
    try:
        if sys.platform == "darwin":
            esc = cmd.replace("\\", "\\\\").replace('"', '\\"')
            r = subprocess.run(["/usr/bin/osascript", "-e", 'tell application "Terminal" to activate',
                                "-e", f'tell application "Terminal" to do script "{esc}"'],
                               capture_output=True, timeout=30)
            return r.returncode == 0
        if sys.platform.startswith("linux"):
            for t in ("x-terminal-emulator", "gnome-terminal", "konsole", "xfce4-terminal", "xterm"):
                if shutil.which(t):
                    flag = "--" if t in ("gnome-terminal", "xfce4-terminal") else "-e"
                    subprocess.Popen([t, flag, "bash", "-c", cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return True
    except Exception:
        return False
    return False


def ask(prompt: str, default: str = "") -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        return default


def ask_secret(prompt: str) -> str:
    try:
        return getpass.getpass(prompt).strip()
    except EOFError:
        return ""


def yes(prompt: str, default: bool = True) -> bool:
    raw = ask(prompt + (" [Y/n] " if default else " [y/N] ")).lower()
    return default if not raw else raw in ("y", "yes", "是", "好")


def has_cmd(name: str) -> bool:
    return bool(shutil.which(name)) or (Path.home() / ".local" / "bin" / name).is_file()


def has_app(name: str) -> bool:
    if Path(f"/Applications/{name}.app").is_dir() or (Path.home() / "Applications" / f"{name}.app").is_dir():
        return True
    if os.name == "nt":   # Windows：多半裝在 %LOCALAPPDATA%\Programs\<名稱> 或 Program Files\<名稱>（路徑未經實測）
        for env in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"):
            base = os.environ.get(env)
            if base and ((Path(base) / "Programs" / name).is_dir() or (Path(base) / name).is_dir()):
                return True
    return False


def has_py(mod: str) -> bool:
    try:
        return importlib.util.find_spec(mod) is not None
    except Exception:
        return False


def has_file(path) -> bool:
    return Path(path).expanduser().is_file()


def write_secret(path: Path, text: str) -> None:
    """以 0600 直接建立檔案（不是先寫再改權限），目錄用 0700。"""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf8") as f:
        f.write(text)
    os.chmod(path, 0o600)


def ensure_launcher() -> None:
    """建立 ~/.config/art-kit/setup：一個短而固定的入口，不管 art-director 裝在哪個 AI 工具的資料夾都找得到。"""
    body = (
        "#!/usr/bin/env bash\n"
        "# 美術 skill 設定入口（自動找到 art-director 的安裝位置）。用法：bash ~/.config/art-kit/setup [--check|--pending|--help]\n"
        # 逐一試跑確認真的是 Python 3.8 以上：Windows 的 python3 常是會跳到商店的假檔，不能只看 command -v
        'PY=""\n'
        'for c in python3 python py; do\n'
        '  command -v "$c" >/dev/null 2>&1 && "$c" -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" >/dev/null 2>&1 && { PY="$c"; break; }\n'
        "done\n"
        '[ -n "$PY" ] || { echo "找不到 Python 3.8 以上，請先安裝。"; exit 1; }\n'
        "for d in \"$HOME/.agents/skills/art-director\" \"$HOME/.claude/skills/art-director\" \"$HOME/.gemini/config/skills/art-director\"; do\n"
        '  if [ -f "$d/scripts/setup.py" ]; then exec "$PY" "$d/scripts/setup.py" "$@"; fi\n'
        "done\n"
        'echo "找不到 art-director。請先安裝共享包：bash install.sh"; exit 1\n'
    )
    try:
        if not LAUNCHER.exists() or LAUNCHER.read_text(encoding="utf8") != body:
            LAUNCHER.parent.mkdir(parents=True, exist_ok=True)
            LAUNCHER.write_text(body, encoding="utf8")
            os.chmod(LAUNCHER, 0o755)
    except OSError:
        pass


# ---------------------------------------------------------------- 偵測
def detect_software() -> dict:
    return {
        "app_antigravity": has_app("Antigravity"), "app_claude": has_app("Claude"), "app_chatgpt": has_app("ChatGPT"),
        "app_cursor": has_app("Cursor"), "app_chrome": has_app("Google Chrome") or has_cmd("google-chrome") or has_cmd("chrome"),
        "app_draw_things": has_app("Draw Things"),
        "cli_agy": has_cmd("agy"), "cli_claude": has_cmd("claude"), "cli_codex": has_cmd("codex"), "cli_gemini": has_cmd("gemini"),
        "cli_gemini_api": has_cmd("gemini-api"), "cli_ffmpeg": has_cmd("ffmpeg"), "cli_node": has_cmd("node"),
        "cli_brew": has_cmd("brew"), "cli_comfy": has_cmd("comfy") or (Path.home() / "ComfyUI").is_dir(),
        "cred_cloudflare": has_file("~/.config/cloudflare-ai/account-id") and has_file("~/.config/cloudflare-ai/api-token"),
        "cred_openai": bool(os.environ.get("OPENAI_API_KEY")) or has_file("~/.config/openai/api-key"),
        "cred_gemini": (bool(os.environ.get("GEMINI_API_KEY")) or bool(os.environ.get("GOOGLE_API_KEY"))
                        or has_file("~/.config/gemini/api-key") or has_file("~/.config/gemini-api/config.yaml")),
        "py_pillow_numpy": has_py("PIL") and has_py("numpy"), "py_onnxruntime": has_py("onnxruntime"),
        "model_u2net": U2NET_PATH.is_file(),
    }


def profile_dir() -> Path:
    return Path(os.environ.get("ART_KIT_PROFILE_DIR") or (Path.home() / ".config" / "art-kit" / "profile"))


def detect_assets_config() -> dict:
    cfg_file = profile_dir() / "assets.json"
    desktop_default = Path.home() / "素材庫"
    base = {"configured": False, "enabled": False, "path": None, "exists": False, "desktop_candidate_exists": desktop_default.is_dir()}
    if cfg_file.is_file():
        try:
            d = json.loads(cfg_file.read_text(encoding="utf8"))
            raw = d.get("path")
            resolved = str(Path(raw).expanduser()) if raw else None
            base.update(configured=True, enabled=bool(d.get("enabled")), path=resolved, exists=bool(resolved and Path(resolved).is_dir()))
        except Exception:
            pass
    return base


def build_catalog(sw: dict, assets_cfg: dict | None = None) -> list:
    """項目清單。since = 哪一版新增；trigger = 偵測到什麼相關軟體（None 代表每個人都適用）。"""
    a = assets_cfg or detect_assets_config()

    def trig(*pairs):
        hits = [label for key, label in pairs if sw.get(key)]
        return "、".join(hits) if hits else None

    if not a["configured"]:
        asset_note = ("尚未設定（偵測到已有 ~/素材庫，可決定是否啟用或改選其他路徑）" if a.get("desktop_candidate_exists")
                      else "尚未設定（可決定是否建立通用素材資料夾；不啟用就不納入）")
    elif not a["enabled"]:
        asset_note = "已設為停用（不納入；想啟用時可再選）"
    elif a["exists"]:
        asset_note = f"已啟用：{a['path']}"
    else:
        asset_note = f"已啟用：{a['path']}（資料夾尚不存在，可選建立）"

    t_ag = trig(("app_antigravity", "Antigravity.app"), ("cli_agy", "agy CLI"))
    t_gem = trig(("cli_gemini", "gemini CLI"), ("cli_gemini_api", "gemini-api CLI"), ("cred_gemini", "Gemini 金鑰"))
    t_gpt = trig(("app_chatgpt", "ChatGPT.app"), ("cli_codex", "codex CLI"), ("cred_openai", "OpenAI 金鑰"))
    return [
        {"id": "asset-library", "since": 3, "trigger": None, "category": "asset-library", "manual": False,
         "name": "通用素材資料夾（跨專案參考與沉澱，路徑存在成長區）", "installed": a["configured"] and (not a["enabled"] or a["exists"]),
         "detected_note": asset_note, "recommended": not a["configured"],
         "size_or_cost": "本機資料夾（不用下載；可自選路徑、決定是否新建，或選擇停用）", "source": "寫入 ~/.config/art-kit/profile/assets.json",
         "what_it_does": "讓人與 AI 依情境子資料夾（公司、LOGO、網頁…）共同維護共用素材；設計前先參考，設計後把通用素材放回。"},
        {"id": "antigravity", "since": 3, "trigger": t_ag, "category": "ai-provider", "manual": True,
         "name": "Antigravity 生圖整合（agy CLI）", "installed": sw["cli_agy"],
         "detected_note": "偵測到 Antigravity.app" if sw["app_antigravity"] else "未偵測到 Antigravity.app",
         "recommended": bool(t_ag) and not sw["cli_agy"],
         "size_or_cost": "agy CLI 免費（使用你的 Antigravity 帳號額度，免額外 API Key）", "source": AGY_INSTALL_URL,
         "what_it_does": "讓 Claude Code、Codex 或終端機透過 agy_gen.py 呼叫 Antigravity 生圖與改圖。"},
        {"id": "gemini-api", "since": 3, "trigger": t_gem, "category": "ai-provider", "manual": True,
         "name": "Google Gemini / Nano Banana 整合（gemini-api CLI）", "installed": sw["cli_gemini_api"] and sw["cred_gemini"],
         "detected_note": f"{'已有 gemini-api CLI' if sw['cli_gemini_api'] else '未偵測到 gemini-api CLI'}；金鑰：{'已設定' if sw['cred_gemini'] else '尚未設定'}",
         "recommended": sw["cred_gemini"] and not sw["cli_gemini_api"],
         "size_or_cost": "CLI 免費；圖像生成依 Gemini API 計費（免費層不提供圖像生成）", "source": GEMINI_API_REPO_URL,
         "what_it_does": "安裝官方 gemini-api CLI，呼叫 Nano Banana 生圖，以及 Gemini 看圖審稿。"},
        {"id": "openai", "since": 3, "trigger": t_gpt, "category": "ai-provider", "manual": False,
         "name": "OpenAI / GPT 生圖整合（gpt-image-1）", "installed": sw["cred_openai"],
         "detected_note": f"金鑰：{'已設定' if sw['cred_openai'] else '尚未設定'}", "recommended": bool(t_gpt) and not sw["cred_openai"],
         "size_or_cost": "腳本已內建（不用下載）；OpenAI API 按量計費；轉接器尚未用真實金鑰實測", "source": "本機設定 ~/.config/openai/api-key",
         "what_it_does": "設定 OpenAI 金鑰後，用 openai_gen.py 呼叫 gpt-image-1 生圖與改圖，與其他家的模型交叉分工。"},
        {"id": "cloudflare", "since": 1, "trigger": None, "category": "ai-provider", "manual": False,
         "name": "Cloudflare Workers AI（選填，6 個模型）", "installed": sw["cred_cloudflare"],
         "detected_note": f"憑證：{'已設定' if sw['cred_cloudflare'] else '尚未設定'}", "recommended": not sw["cred_cloudflare"],
         "size_or_cost": "免費方案每天 10,000 neurons（免信用卡），適合草稿、批次、探索", "source": "本機設定 ~/.config/cloudflare-ai/",
         "what_it_does": "提供 schnell／k4／phoenix 草稿探索與 k9／dev／lucid 出圖；你的 AI 工具若已自帶生圖，可以不裝。"},
        {"id": "imgtool-deps", "since": 1, "trigger": None, "category": "local-tool", "manual": False,
         "name": "本機圖片後製套件（Pillow + numpy）", "installed": sw["py_pillow_numpy"],
         "detected_note": "已安裝" if sw["py_pillow_numpy"] else "尚未安裝（imgtool.py 需要）", "recommended": not sw["py_pillow_numpy"],
         "size_or_cost": "免費開源 Python 套件，pip 下載（約數十 MB）", "source": "PyPI（pillow、numpy）",
         "what_it_does": "裁切、縮放、疊圖合成、拼貼、摳純色背景、圓角與轉檔。"},
        {"id": "u2net", "since": 1, "trigger": None, "category": "model", "manual": False,
         "name": "任意背景去背模型（U²-Net + onnxruntime）", "installed": sw["model_u2net"] and sw["py_onnxruntime"],
         "detected_note": f"onnxruntime：{'有' if sw['py_onnxruntime'] else '無'}；模型：{'已下載' if sw['model_u2net'] else '未下載'}",
         "recommended": False, "size_or_cost": "約 168 MB，Apache-2.0 可商用（下載後驗證 MD5）", "source": U2NET_URL,
         "what_it_does": "離線去背，適合照片與非純色背景（imgtool.py rmbg）。"},
        {"id": "ffmpeg", "since": 1, "trigger": None, "category": "local-tool", "manual": False,
         "name": "ffmpeg（影片鏡頭、轉場、混音、字幕燒錄）", "installed": sw["cli_ffmpeg"],
         "detected_note": "已安裝" if sw["cli_ffmpeg"] else "尚未安裝", "recommended": False,
         "size_or_cost": "免費開源（macOS 用 Homebrew 安裝）", "source": "Homebrew（brew install ffmpeg）",
         "what_it_does": "把靜態圖轉成鏡頭、串接轉場、配樂混音、燒錄字幕；只有做影片才需要。"},
    ]


# ---------------------------------------------------------------- 決定紀錄
def decisions_path() -> Path:
    return profile_dir() / "decisions.json"


def load_decisions() -> dict:
    try:
        d = json.loads(decisions_path().read_text(encoding="utf8"))
        d.setdefault("modules", {}); d.setdefault("catalog_version", 0)
        return d
    except Exception:
        return {"catalog_version": 0, "modules": {}}


def save_decisions(d: dict) -> None:
    decisions_path().parent.mkdir(parents=True, exist_ok=True)
    tmp = decisions_path().with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf8")
    os.replace(tmp, decisions_path())


def record(ids, decision: str, catalog: list) -> None:
    d = load_decisions(); by = {c["id"]: c for c in catalog}; now = time.time()
    for i in ids:
        if i not in by:
            continue
        m = {"decision": decision, "at": time.strftime("%Y-%m-%d %H:%M"), "relevant": by[i]["trigger"] is not None, "catalog_version": CATALOG_VERSION}
        if decision == "later":
            m["snooze_until"] = now + SNOOZE_DAYS * 86400
        d["modules"][i] = m
    d["catalog_version"] = CATALOG_VERSION
    save_decisions(d)


def compute_pending(catalog: list, d: dict) -> list:
    """回傳 [{id, name, reason}]：現在值得再問使用者一次的項目。"""
    out, now = [], time.time()
    mods = d["modules"]; used_before = bool(mods)
    for c in catalog:
        if c["installed"]:
            continue
        m = mods.get(c["id"])
        if m is None:
            if c["trigger"]:
                reason = f"偵測到 {c['trigger']}"
            elif used_before and c["since"] > d.get("catalog_version", 0):
                reason = "改版後新增的整合項目"
            elif c["recommended"]:
                reason = "尚未決定"
            else:
                continue
        elif m["decision"] == "decline":
            if c["trigger"] and not m.get("relevant"):
                reason = f"新偵測到 {c['trigger']}（你之前略過時還沒有）"
            else:
                continue
        elif m["decision"] == "later":
            if now < m.get("snooze_until", 0):
                continue
            reason = "你之前選擇稍後，現在再問一次"
        else:  # include 但沒完成
            reason = "你選擇納入，但還沒完成"
        out.append({"id": c["id"], "name": c["name"], "reason": reason})
    return out


# ---------------------------------------------------------------- 輸入憑證（錯了可以一直重來）
def secret_flow(label: str, validate, store, intro: str = "") -> bool:
    if intro:
        print(intro)
    while True:
        val = ask_secret(f"{label}（貼上時畫面不會顯示；直接按 Enter 先跳過）：")
        if not val or val.lower() == "q":
            print(f"已跳過。想繼續時隨時執行：{SETUP_HINT}")
            return False
        print(f"  已收到 {len(val)} 個字元（結尾 …{val[-4:]}）")
        ok, msg = validate(val)
        if ok:
            store(val)
            print(msg)
            return True
        print(f"✗ {msg}")
        print("  沒關係，輸入錯了可以重來：再貼一次，或直接按 Enter 離開（之後用 " + SETUP_HINT + " 再回來）。")


def http_status(url: str, headers: dict) -> int:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


def validate_openai(key: str):
    if not key.startswith("sk-"):
        print("  ⚠ OpenAI 金鑰通常以 sk- 開頭，這串看起來不像；最常見的原因是貼到了別的東西。")
    code = http_status("https://api.openai.com/v1/models", {"Authorization": f"Bearer {key}", "User-Agent": "art-director-setup"})
    if code == 200:
        return True, "✓ OpenAI 確認這串金鑰有效。"
    if code in (401, 403):
        return False, f"OpenAI 回應 {code}：這串金鑰不對，或已失效。"
    return True, f"（無法向 OpenAI 確認，回應 {code or '連不上'}；金鑰已先存起來，之後用到時才會知道是否有效）"


def validate_gemini(key: str):
    code = http_status("https://generativelanguage.googleapis.com/v1beta/models", {"x-goog-api-key": key, "User-Agent": "art-director-setup"})
    if code == 200:
        return True, "✓ Google 確認這串金鑰有效。"
    if code in (400, 401, 403):
        return False, f"Google 回應 {code}：這串金鑰不對，或已失效。"
    return True, f"（無法向 Google 確認，回應 {code or '連不上'}；金鑰已先存起來）"


# ---------------------------------------------------------------- 各項目的處理
def manual_install(title: str, commands: list, notes: list, check, interactive: bool) -> bool:
    """不由本程式直接執行網路上的安裝腳本：顯示官方指令，讓使用者先看過內容、自己在終端機執行。"""
    print(f"\n{title} 的安裝由你自己執行（本程式不會替你執行網路上的腳本）。請在**另一個終端機視窗**依序執行：")
    for c in commands:
        print(f"    {c}")
    for n in notes:
        print(f"  • {n}")
    if not (interactive and is_tty()):
        print(f"完成後再執行 {SETUP_HINT}，我會重新偵測。")
        return False
    while True:
        ans = ask("裝好之後回到這裡按 Enter 重新偵測（輸入 q 先放棄）：").lower()
        if ans == "q":
            print(f"好的，之後想繼續再執行 {SETUP_HINT}。")
            return False
        if check():
            print("✓ 偵測到了，已就緒。")
            return True
        print("還沒偵測到。可能還沒裝好，或需要開新的終端機視窗才找得到指令；按 Enter 再偵測一次，或輸入 q 放棄。")


def install_antigravity(interactive: bool) -> bool:
    if has_cmd("agy"):
        print("✓ agy CLI 已就緒。")
        return True
    return manual_install(
        "Antigravity CLI（agy）",
        [f"curl -fsSL {AGY_INSTALL_URL} -o /tmp/agy-install.sh", "less /tmp/agy-install.sh      # 先看過內容，按 q 離開", "bash /tmp/agy-install.sh"],
        ["第一次使用要在終端機執行一次 agy，用你的 Google 帳號登入。", "之後 art-director 會用它的沙盒模式生圖，不會略過權限確認。"],
        lambda: has_cmd("agy"), interactive)


def install_gemini_api(interactive: bool) -> bool:
    ok = has_cmd("gemini-api")
    if not ok:
        ok = manual_install(
            "Gemini API CLI（官方實驗性專案）",
            [f"curl -fsSL {GEMINI_API_INSTALL_URL} -o /tmp/gemini-api-install.sh", "less /tmp/gemini-api-install.sh      # 先看過內容，按 q 離開", "bash /tmp/gemini-api-install.sh"],
            [f"專案頁面與說明：{GEMINI_API_REPO_URL}"], lambda: has_cmd("gemini-api"), interactive)
    if ok and not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or has_file("~/.config/gemini/api-key") or has_file("~/.config/gemini-api/config.yaml")):
        if interactive and is_tty() and yes("要現在設定 Gemini API 金鑰嗎？（圖像生成需要付費方案）", False):
            secret_flow("Gemini API 金鑰", validate_gemini, lambda k: write_secret(Path.home() / ".config" / "gemini" / "api-key", k + "\n"),
                        "到 Google AI Studio 建立金鑰後貼上。")
    return ok


KEYFORM_PY = Path(__file__).resolve().parent / "keyform.py"


def keyform_launch(provider: str, wait: bool = False) -> bool:
    """用瀏覽器小表單輸入金鑰（不用終端機，金鑰不經過 AI 對話）。預設背景啟動後立刻回來，結果用 keyform.py --status 查。"""
    if not KEYFORM_PY.is_file():
        print("找不到 keyform.py，請重新安裝共享包。")
        return False
    if provider == "status":
        return subprocess.run([sys.executable, str(KEYFORM_PY), "--status"]).returncode == 0
    cmd = [sys.executable, str(KEYFORM_PY), provider] + ([] if wait else ["--detach"])
    return subprocess.run(cmd).returncode == 0


def install_openai(interactive: bool) -> bool:
    key_file = Path.home() / ".config" / "openai" / "api-key"
    if key_file.is_file() or os.environ.get("OPENAI_API_KEY"):
        print("✓ OpenAI 金鑰已設定，可直接使用 scripts/openai_gen.py。")
        return True
    if interactive and is_tty():
        return secret_flow("OpenAI API 金鑰", validate_openai, lambda k: (write_secret(key_file, k + "\n"), print(f"✓ 已安全寫入 {key_file}（權限 600）")),
                           "到 OpenAI 平台建立 API 金鑰（需先設定計費）後貼上。")
    print("沒有可以打字的終端機，改用瀏覽器表單輸入 OpenAI 金鑰（金鑰不會經過對話）：")
    return keyform_launch("openai")


def install_cloudflare(interactive: bool) -> bool:
    if has_file("~/.config/cloudflare-ai/account-id") and has_file("~/.config/cloudflare-ai/api-token"):
        print("✓ Cloudflare Workers AI 憑證已存在。")
        return True
    if not (interactive and is_tty()):
        print("沒有可以打字的終端機，改用瀏覽器表單輸入 Cloudflare 憑證（金鑰不會經過對話）：")
        return keyform_launch("cloudflare")
    if CF_SCRIPT.is_file():
        subprocess.run(["bash", str(CF_SCRIPT)])      # 這支腳本有完整的引導、格式檢查、連線驗證，輸入錯了可以重來
        return has_file("~/.config/cloudflare-ai/account-id") and has_file("~/.config/cloudflare-ai/api-token")
    print(f"找不到 setup-cloudflare.sh，請重新安裝共享包後再執行 {SETUP_HINT}。")
    return False


def install_imgtool_deps(_i: bool) -> bool:
    while True:
        rc = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "pillow", "numpy"]).returncode
        if rc == 0:
            print("✓ pillow 與 numpy 已安裝。")
            return True
        print("✗ 安裝失敗（網路、公司代理，或這個 Python 不允許安裝套件）。")
        if not (is_tty() and yes("要再試一次嗎？")):
            print(f"想之後再試：{SETUP_HINT}")
            return False


def install_u2net(_i: bool) -> bool:
    if not has_py("onnxruntime"):
        if subprocess.run([sys.executable, "-m", "pip", "install", "--user", "onnxruntime"]).returncode != 0:
            print("✗ onnxruntime 安裝失敗。")
            return False
    if U2NET_PATH.is_file() and U2NET_PATH.stat().st_size == U2NET_SIZE:
        print(f"✓ {U2NET_PATH} 已存在且大小相符。")
        return True
    U2NET_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = U2NET_PATH.with_suffix(".onnx.tmp")
    while True:
        print(f"→ 下載 U²-Net 去背模型（約 168 MB）：{U2NET_URL}")
        try:
            urllib.request.urlretrieve(U2NET_URL, tmp)
            size, md5 = tmp.stat().st_size, hashlib.md5(tmp.read_bytes()).hexdigest()
            if size == U2NET_SIZE and md5 == U2NET_MD5:
                tmp.replace(U2NET_PATH)
                print(f"✓ 已驗證並儲存至 {U2NET_PATH}。")
                return True
            print(f"✗ 檔案校驗失敗（size={size}, md5={md5}），已刪除，不使用這個檔案。")
        except Exception as e:
            print(f"✗ 下載失敗：{e}")
        tmp.unlink(missing_ok=True)
        if not (is_tty() and yes("要再試一次嗎？")):
            print(f"想之後再試：{SETUP_HINT}")
            return False


def install_ffmpeg(_i: bool) -> bool:
    if has_cmd("ffmpeg"):
        print("✓ ffmpeg 已安裝。")
        return True
    if sys.platform == "darwin" and has_cmd("brew"):
        return subprocess.run(["brew", "install", "ffmpeg"]).returncode == 0
    print("請依系統安裝 ffmpeg：macOS `brew install ffmpeg`；Ubuntu `sudo apt install ffmpeg`；Windows `winget install ffmpeg`；裝好後再執行 " + SETUP_HINT)
    return False


def install_asset_library(interactive: bool, assets_path=None, assets_create=False, assets_disable=False) -> bool:
    py = [sys.executable, str(PROFILE_PY), "assets"]
    if assets_disable:
        return subprocess.run(py + ["disable"]).returncode == 0
    if assets_path:
        return subprocess.run(py + ["set", "--path", assets_path] + (["--create"] if assets_create else [])).returncode == 0
    if interactive and is_tty():
        cfg = detect_assets_config()
        if not yes("是否要使用「通用素材資料夾」（供 AI 與人工共用參考與回寫）？", False):
            return subprocess.run(py + ["disable"]).returncode == 0
        default_path = cfg.get("path") or "~/素材庫"
        chosen = ask(f"請輸入素材資料夾路徑（直接 Enter 使用 {default_path}）：") or default_path
        create = False
        if not Path(chosen).expanduser().is_dir():
            create = yes(f"找不到 {Path(chosen).expanduser()}，要現在建立資料夾與說明 README.md 嗎？", True)
        return subprocess.run(py + ["set", "--path", chosen] + (["--create"] if create else [])).returncode == 0
    print(f"請在終端機執行 {SETUP_HINT} 設定素材資料夾，或由 AI 向使用者確認後執行 --assets-path / --assets-disable。")
    return False


HANDLERS = {"asset-library": install_asset_library, "antigravity": install_antigravity, "gemini-api": install_gemini_api,
            "openai": install_openai, "cloudflare": install_cloudflare, "imgtool-deps": install_imgtool_deps,
            "u2net": install_u2net, "ffmpeg": install_ffmpeg}


# ---------------------------------------------------------------- 顯示與精靈
def tag(c: dict, d: dict, pend_ids: dict) -> str:
    if c["installed"]:
        return "✓ 已就緒"
    m = d["modules"].get(c["id"], {})
    if c["id"] in pend_ids:
        return "★ " + pend_ids[c["id"]]
    if m.get("decision") == "decline":
        return "– 你選擇略過（想要仍可選）"
    if m.get("decision") == "later":
        return "… 稍後再說"
    return "○ 可選用"


def print_report(sw: dict, catalog: list, d: dict | None = None) -> None:
    d = d or load_decisions(); pend = {p["id"]: p["reason"] for p in compute_pending(catalog, d)}
    found = [lab for k, lab in (("app_antigravity", "Antigravity.app"), ("cli_agy", "agy CLI"), ("app_claude", "Claude.app"), ("cli_claude", "claude CLI"),
                                ("app_chatgpt", "ChatGPT.app"), ("cli_codex", "codex CLI"), ("cli_gemini", "gemini CLI"), ("cli_gemini_api", "gemini-api CLI"),
                                ("app_chrome", "Google Chrome"), ("app_draw_things", "Draw Things.app"), ("cli_comfy", "ComfyUI")) if sw.get(k)]
    print(f"=== art-director 環境與整合項目（{platform.system()} {platform.machine()}）===")
    print("偵測到的軟體／CLI：" + ("、".join(found) if found else "無"))
    print("\n項目（輸入編號就會下載／整合；★ 是等你決定的）：")
    for i, c in enumerate(catalog, 1):
        print(f"  {i}. [{tag(c, d, pend)}] {c['id']:<13} {c['name']}")
        print(f"       狀態：{c['detected_note']}　成本：{c['size_or_cost']}")
        print(f"       用途：{c['what_it_does']}")


def parse_ids(raw: str, catalog: list) -> list:
    ids = []
    for tok in raw.replace(",", " ").split():
        if tok.isdigit() and 1 <= int(tok) <= len(catalog):
            ids.append(catalog[int(tok) - 1]["id"])
        elif tok in HANDLERS:
            ids.append(tok)
    return list(dict.fromkeys(ids))


def run_ids(ids: list, interactive: bool, args=None) -> None:
    catalog = build_catalog(detect_software()); done = []
    for cid in ids:
        print(f"\n=== 處理項目：{cid} ===")
        try:
            if cid == "asset-library" and args is not None:
                ok = install_asset_library(interactive, args.assets_path, args.assets_create, args.assets_disable)
            else:
                ok = HANDLERS[cid](interactive)
        except KeyboardInterrupt:
            print(f"\n已中斷。想繼續時隨時執行：{SETUP_HINT}")
            ok = False
        if ok:
            done.append(cid)
    if done:
        record(done, "include", catalog)
    if PROFILE_PY.is_file():
        print("\n=== 重新掃描並更新資源檔 ===")
        subprocess.run([sys.executable, str(PROFILE_PY), "scan"], check=False)


CRED_FILES = {"cloudflare": ["~/.config/cloudflare-ai/account-id", "~/.config/cloudflare-ai/api-token"],
              "openai": ["~/.config/openai/api-key"], "gemini-api": ["~/.config/gemini/api-key"]}


def reset_ids(ids: list) -> list:
    """清掉那幾項已存的金鑰／憑證（例如先前貼錯了），回傳真的清掉的項目。"""
    cleared = []
    for i in ids:
        files = [Path(f).expanduser() for f in CRED_FILES.get(i, [])]
        have = [f for f in files if f.is_file()]
        if not have:
            print(f"{i}：沒有找到本程式存的金鑰檔（若是用環境變數設定的，請自己修改環境變數）。")
            continue
        if yes(f"確定要清掉 {i} 已存的金鑰／憑證，然後重新輸入嗎？", True):
            for f in have:
                f.unlink()
            cleared.append(i)
            print(f"已清掉 {i} 的憑證。")
    return cleared


HELP = """  輸入編號（可多個，例：1,3）  下載／整合那幾項
  reset 5         清掉那一項已存的金鑰或憑證，重新輸入（例如先前貼錯了）
  rec             處理所有 ★ 標記的項目
  skip 2,4        這幾項先略過（之後有新偵測到相關軟體或改版新增時才會再問）
  later           ★ 的項目 14 天後再問
  ?               顯示這段說明
  直接按 Enter    離開（隨時可以再開：bash ~/.config/art-kit/setup）"""


def wizard() -> int:
    ensure_launcher()
    while True:
        sw = detect_software(); catalog = build_catalog(sw); d = load_decisions(); pend = compute_pending(catalog, d)
        print(); print_report(sw, catalog, d)
        print("\n你要做什麼？輸入 ? 看說明。")
        raw = ask("> ").lower()
        if not raw or raw in ("q", "quit", "exit"):
            break
        if raw in ("?", "h", "help"):
            print(HELP); continue
        if raw == "rec":
            ids = [p["id"] for p in pend]
        elif raw.startswith(("skip", "s ")):
            ids = parse_ids(raw.split(None, 1)[1] if " " in raw else "", catalog)
            record(ids, "decline", catalog); print("已記錄略過：" + ("、".join(ids) or "（沒有有效的編號）")); continue
        elif raw.startswith("reset"):
            ids = reset_ids(parse_ids(raw.split(None, 1)[1] if " " in raw else "", catalog))
            if not ids:
                continue
        elif raw in ("later", "l"):
            ids = [p["id"] for p in pend]; record(ids, "later", catalog); print(f"好的，{len(ids)} 項 {SNOOZE_DAYS} 天後再問。"); continue
        else:
            ids = parse_ids(raw, catalog)
        if not ids:
            print("看不懂這個輸入。輸入 ? 看說明；直接按 Enter 離開。"); continue
        by = {c["id"]: c for c in catalog}
        print("\n即將處理：")
        for i in ids:
            print(f"  - {by[i]['name']}　（成本：{by[i]['size_or_cost']}）")
        if not yes("確認開始？", True):
            print("已取消，可以重新選。"); continue
        run_ids(ids, True)
    left = compute_pending(build_catalog(detect_software()), load_decisions())
    if left:
        print(f"\n還有 {len(left)} 項等你決定，沒關係，之後需要時再開：{SETUP_HINT}")
    else:
        print(f"\n設定完成。想再看或再改，隨時執行：{SETUP_HINT}")
    return 0


# ---------------------------------------------------------------- 進入點
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true"); ap.add_argument("--json", action="store_true")
    ap.add_argument("--pending", action="store_true"); ap.add_argument("--brief", action="store_true")
    ap.add_argument("--decide"); ap.add_argument("--install")
    ap.add_argument("--assets-path"); ap.add_argument("--assets-create", action="store_true"); ap.add_argument("--assets-disable", action="store_true")
    ap.add_argument("--keyform", choices=["cloudflare", "openai", "gemini", "status"], help="用瀏覽器表單輸入金鑰（不用終端機）；status＝查最近一次表單的結果")
    ap.add_argument("--wait", action="store_true", help="搭配 --keyform：等使用者送出才回來（預設背景啟動）")
    ap.add_argument("--write-launcher", action="store_true"); ap.add_argument("--yes", "-y", action="store_true")
    args = ap.parse_args()

    ensure_launcher()
    if args.write_launcher:
        print(f"已建立入口：{SETUP_HINT}")
        return 0
    if args.keyform:
        return 0 if keyform_launch(args.keyform, args.wait) else 1
    sw = detect_software(); assets_cfg = detect_assets_config(); catalog = build_catalog(sw, assets_cfg); d = load_decisions()
    pend = compute_pending(catalog, d)

    if args.pending:
        if args.json:
            print(json.dumps({"pending": pend}, ensure_ascii=False, indent=1))
        elif pend:
            if args.brief:
                print(f"有 {len(pend)} 個整合項目等你決定：" + "、".join(f"{p['id']}（{p['reason']}）" for p in pend) + f"。想處理就執行：{SETUP_HINT}")
            else:
                for p in pend:
                    print(f"- {p['id']}：{p['name']}　原因：{p['reason']}")
        elif not args.brief:
            print("目前沒有等你決定的項目。")
        return 0

    if args.decide:
        ids_by = {}
        for part in args.decide.split(","):
            if "=" in part:
                k, v = part.split("=", 1)
                if v.strip() in ("include", "decline", "later"):
                    ids_by.setdefault(v.strip(), []).append(k.strip())
        if not ids_by:
            sys.exit("格式：--decide id=include|decline|later[,id=…]")
        for dec, ids in ids_by.items():
            record(ids, dec, catalog); print(f"已記錄 {dec}：{'、'.join(ids)}")
        return 0

    if args.check:
        if args.json:
            print(json.dumps({"software": sw, "assets_config": assets_cfg, "components": catalog, "pending": pend, "decisions": d["modules"]}, ensure_ascii=False, indent=2))
        else:
            print_report(sw, catalog, d)
            if pend:
                print(f"\n★ 有 {len(pend)} 項等你決定。開啟精靈：{SETUP_HINT}")
        return 0

    if args.install or args.assets_path or args.assets_disable:
        if not args.yes:
            sys.exit("非互動設定必須加上 --yes，確認已徵得使用者的勾選與同意。")
        ids = [x.strip() for x in (args.install or "").split(",") if x.strip() in HANDLERS]
        if (args.assets_path or args.assets_disable) and "asset-library" not in ids:
            ids.insert(0, "asset-library")
        if not ids:
            sys.exit("沒有有效的項目 ID。可用：" + "、".join(HANDLERS))
        run_ids(ids, False, args)
        return 0

    if not is_tty():
        print("目前這裡沒有鍵盤輸入（例如 AI 的指令環境或聊天視窗的 ! 模式），我幫你開一個新的終端機視窗…")
        if os.environ.get("ART_KIT_RELAUNCHED") != "1" and relaunch_in_terminal([sys.executable, os.path.abspath(__file__)]):
            print("已開啟新的終端機視窗，請到那個視窗繼續（金鑰只在那個視窗輸入，不要貼進對話）。")
            return 0
        print("無法自動開啟終端機。請自己開一個終端機，執行：")
        print(f"  {SETUP_HINT}")
        print("（AI 可以用 `--check --json` 讀取清單、`--decide`、`--install ids --yes` 協助，但密碼類的輸入一定要在真正的終端機做。）")
        return 1
    try:
        return wizard()
    finally:
        if os.environ.get("ART_KIT_RELAUNCHED") == "1":
            try:
                os.system("stty echo 2>/dev/null")
                input("\n按 Enter 關閉這個視窗")
            except (EOFError, KeyboardInterrupt):
                pass


if __name__ == "__main__":
    raise SystemExit(main())
