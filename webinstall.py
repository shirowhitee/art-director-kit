#!/usr/bin/env python3
"""瀏覽器安裝頁：勾選要裝的項目，實際安裝仍由 install.sh 執行。

用法（一般不用直接跑這支，執行 bash install.sh --web 即可）：
  python3 webinstall.py            開啟安裝頁，頁面上按「結束」或閒置 30 分鐘後關閉
  python3 webinstall.py --detach   在背景開啟後立刻回來（給 AI 助理用）
  選項：--no-open 不自動開瀏覽器

安全做法與 keyform.py 相同：只監聽 127.0.0.1、一次性隨機網址、檢查 Host 與 Origin。
送來的項目名稱只接受清單內的值，安裝指令以參數陣列執行，不經過 shell。
"""
from __future__ import annotations

import argparse
import http.server
import importlib.util
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

KIT = Path(__file__).resolve().parent
HOME = Path.home()
SCRIPTS = KIT / "skills" / "art-director" / "scripts"
IDLE_LIMIT = 30 * 60
UPDATE_MODES = ("kit", "all", "notify", "off")
IS_WIN = os.name == "nt"


def find_bash() -> str:
    """找 bash。Windows 上一定要用 Git for Windows 的 bash：PATH 裡的 bash.exe 常是 WSL 的，家目錄與路徑都不同，會裝到錯的地方。"""
    given = os.environ.get("ART_KIT_BASH")
    if given and Path(given).is_file():
        return given
    if not IS_WIN:
        return shutil.which("bash") or ""
    roots = [os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)")]
    cands = [Path(r) / "Git" / "bin" / "bash.exe" for r in roots if r]
    if os.environ.get("LOCALAPPDATA"):
        cands.append(Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Git" / "bin" / "bash.exe")
    git = shutil.which("git")
    if git:   # …\Git\cmd\git.exe 或 …\Git\mingw64\bin\git.exe
        for up in (2, 3):
            cands.append(Path(git).resolve().parents[up - 1] / "bin" / "bash.exe")
    return next((str(c) for c in cands if c.is_file()), "")


BASH = find_bash()


def bash_path(p) -> str:
    """交給 bash 的路徑。Windows 要用 C:/… 斜線寫法，反斜線會被 bash 吃掉（install.ps1 也是這樣做）。"""
    return Path(p).as_posix() if IS_WIN else str(p)


def manifest() -> list:
    out = []
    for line in (KIT / "manifest.tsv").read_text("utf8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        r = line.split("\t")
        desc = r[6].replace("（純文字，無腳本）", "").replace("（需要點陣圖生成後端，見 README 注意事項）", "（需另外的生圖後端）")
        item = {"tier": r[0], "g": r[1], "id": r[2], "d": desc}
        if r[4].startswith("manual:"):   # 手動設定：只顯示說明，網頁不提供安裝按鈕
            nf = KIT / "manual" / (r[4][7:] + ".md")
            item["manual"] = True
            item["note"] = nf.read_text("utf8") if nf.is_file() else "找不到說明檔。"
        out.append(item)
    return out


# 各 AI 工具存放 skill 的資料夾（要與 install.sh 的 SKILL_ROOTS 一致）。只選 Antigravity 等工具時，skill 只會在它自己的資料夾。
SKILL_ROOTS = (".agents/skills", ".claude/skills", ".gemini/config/skills", ".codeium/windsurf/skills",
               ".kiro/skills", ".trae/skills", ".qwen/skills")


def installed(name: str) -> bool:
    return any((HOME / base / name).exists() for base in SKILL_ROOTS)


def installed_version() -> str:
    for base in SKILL_ROOTS:
        p = HOME / base / "art-director" / "SKILL.md"
        if p.is_file():
            m = re.search(r'^\s*version:\s*"?([0-9][0-9.]*)', p.read_text("utf8", "replace"), re.M)
            if m:
                return m.group(1)
    return ""


def page_data() -> dict:
    run = subprocess.run([BASH, bash_path(KIT / "install.sh"), "--detect-agents"], capture_output=True, text=True, encoding="utf8", errors="replace", stdin=subprocess.DEVNULL)
    agents, node = [], False
    for line in run.stdout.splitlines():
        if line.startswith("node="):
            node = line == "node=yes"
        parts = line.split("\t")
        if len(parts) == 4:
            agents.append({"id": parts[0], "name": parts[1], "kind": parts[2], "found": True})
    no_agent = not agents
    if no_agent:   # 沒有任何能讀 skill 的工具：列出輕量方式支援的三個，全都不預先勾，讓使用者自己決定（不要悄悄裝給一個他沒有的工具）
        agents = [{"id": i, "name": n, "kind": "light", "found": False} for i, n in (("claude-code", "Claude Code"), ("codex", "OpenAI Codex"), ("cursor", "Cursor"))]
    update, update_set = "kit", False
    cfg = HOME / ".config" / "art-kit" / "config"
    if cfg.is_file():
        m = re.search(r"^AUTO=(\w+)", cfg.read_text("utf8", "replace"), re.M)
        if m and m.group(1) in UPDATE_MODES:
            update, update_set = m.group(1), True
    skills = manifest()
    for s in skills:
        s["have"] = installed(s["id"])
    kit = str(KIT)
    if IS_WIN:   # PowerShell 的寫法
        reopen = f'& "{kit}\\install.cmd" --web'
    else:
        if kit.startswith(str(HOME) + os.sep) and " " not in kit:
            kit = "~" + kit[len(str(HOME)):]
        else:
            kit = "'" + kit.replace("'", "'\\''") + "'"
        reopen = f"bash {kit}/install.sh --web"
    chatgpt = any(p.is_dir() for p in (Path("/Applications/ChatGPT.app"), HOME / "Applications" / "ChatGPT.app"))
    return {"skills": skills, "agents": agents, "node": node, "update": update, "reopen": reopen, "win": IS_WIN,
            "noAgent": no_agent, "chatgpt": chatgpt,
            "kit": str(KIT), "returning": installed("art-director"), "updateSet": update_set,
            "haveVersion": installed_version(), "version": (KIT / "VERSION").read_text("utf8").strip()}


class Job:
    """跑一次 install.sh，邊讀輸出邊記錄每一項的狀態。"""

    def __init__(self):
        self.lock = threading.Lock()
        self.state = "idle"      # idle / running / done
        self.items: dict = {}
        self.current = ""
        self.stage = ""
        self.log: list = []
        self.notes: list = []
        self.code = None

    def snapshot(self) -> dict:
        with self.lock:
            return {"state": self.state, "items": dict(self.items), "stage": self.stage, "log": self.log[-400:], "notes": list(self.notes), "code": self.code}

    def reset(self) -> bool:
        with self.lock:
            if self.state == "running":
                return False
            self.state, self.items, self.log, self.notes, self.code = "idle", {}, [], [], None
            return True

    def start(self, skills: list, agents: list, update: str, rmbg: bool) -> bool:
        with self.lock:
            if self.state == "running":
                return False
            self.state, self.stage, self.current, self.log, self.notes, self.code = "running", "準備中", "", [], [], None
            self.items = {name: "wait" for name in skills + ["art-director"]}
        cmd = [BASH, bash_path(KIT / "install.sh"), "--yes", "--skills", ",".join(skills) or "none", "--agents", ",".join(agents), "--auto-update", update]
        if rmbg:
            cmd.append("--with-rmbg")
        threading.Thread(target=self._run, args=(cmd,), daemon=True).start()
        return True

    def _run(self, cmd: list):
        try:
            proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            for raw in proc.stdout:
                self.feed(raw.decode("utf8", "replace").rstrip("\n").split("\r")[-1])
            code = proc.wait()
        except OSError as e:
            self.feed(f"✗ 無法執行安裝程式：{e}")
            code = 1
        self.finish(code)

    def feed(self, line: str):
        with self.lock:
            self.log.append(line)
            text = line.strip()
            m = re.match(r"=== \d+\. (.+)", text)
            if m:
                self.stage = m.group(1).split("（")[0].strip(" =")
                self.current = ""
                if self.stage.startswith("安裝 art-director"):
                    self.current = "art-director"
                    self.items["art-director"] = "now"
                return
            m = re.match(r"安裝 (\S+)\s+←", text)
            if m and m.group(1) in self.items:
                self.current = m.group(1)
                self.items[self.current] = "now"
                return
            m = re.match(r"略過 (\S+?)（已安裝", text)
            if m and m.group(1) in self.items:
                self.items[m.group(1)] = "had"
                return
            if self.current:
                if text == "OK" or (self.current == "art-director" and (text == "已安裝" or text.startswith("已更新"))):
                    self.items[self.current] = "ok"
                elif text.startswith("✗"):
                    self.items[self.current] = "fail"
            if (text.startswith("✗") or text.startswith("提醒：")) and text not in self.notes:
                self.notes.append(text)

    def finish(self, code: int):
        with self.lock:
            for name, st in self.items.items():
                if st in ("wait", "now"):
                    self.items[name] = "fail"
            self.code, self.state = code, "done"


def validate(body: dict, data: dict):
    known = [s["id"] for s in data["skills"]]
    agent_ids = [a["id"] for a in data["agents"]]
    skills, agents, update = body.get("skills"), body.get("agents"), body.get("update")
    if not isinstance(skills, list) or not all(isinstance(x, str) and x in known for x in skills):
        return None, "項目清單不正確。"
    if not isinstance(agents, list) or not agents or not all(isinstance(x, str) and x in agent_ids for x in agents):
        return None, "請至少選一個 AI 工具。"
    if update not in UPDATE_MODES:
        return None, "更新方式不正確。"
    return ([k for k in known if k in skills], agents, update, body.get("rmbg") is True), ""


def keyform_script() -> Path:
    for base in SKILL_ROOTS:
        p = HOME / base / "art-director" / "scripts" / "keyform.py"
        if p.is_file():
            return p
    return SCRIPTS / "keyform.py"


LINKABLE = ("antigravity", "openai", "cloudflare")
KEYFORMS = ("openai", "cloudflare")


def providers() -> dict:
    """偵測生圖模型相關的軟體與金鑰「有沒有」（只看檔案和指令在不在，不讀內容）。"""
    spec = importlib.util.spec_from_file_location("art_setup", SCRIPTS / "setup.py")
    setup = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(setup)
    sw = setup.detect_software()
    return {
        "antigravity": {"app": bool(sw["app_antigravity"]), "cli": bool(sw["cli_agy"]) or (HOME / ".local" / "bin" / "agy").exists(), "url": setup.AGY_INSTALL_URL},
        "openai": {"app": bool(sw["app_chatgpt"]), "codex": bool(sw["cli_codex"]), "key": bool(sw["cred_openai"])},
        "cloudflare": {"key": bool(sw["cred_cloudflare"])},
    }


def run_script(args: list):
    return subprocess.run([sys.executable] + args, capture_output=True, text=True, encoding="utf8", errors="replace", stdin=subprocess.DEVNULL, timeout=60)


BAD_NAME_CHARS = set('\\/:*?"<>|')
SKIP_AT_HOME = {"Library", "AppData", "Applications"}   # 家目錄底下對挑素材沒用、又很長的資料夾，瀏覽時略過


def inside_home(p: Path) -> bool:
    try:
        p.resolve().relative_to(HOME.resolve())
        return True
    except (ValueError, OSError):
        return False


def load_profile():
    spec = importlib.util.spec_from_file_location("art_profile", SCRIPTS / "profile.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def asset_status() -> dict:
    mod = load_profile()
    st = mod.get_assets_status()
    st.update({"home": str(HOME.resolve()), "suggest": str(HOME.resolve() / "素材庫"), "defaultDirs": list(mod.DEFAULT_ASSET_DIRS)})
    return st


def browse(raw: str) -> dict:
    """列出某個資料夾底下的子資料夾。只允許家目錄以內，只回傳資料夾名稱。"""
    p = Path(raw).expanduser() if raw else HOME
    try:
        p = p.resolve()
    except OSError:
        raise ValueError("路徑不正確")
    if not inside_home(p) or not p.is_dir():
        raise ValueError("只能瀏覽你個人資料夾底下的位置")
    home = HOME.resolve()
    dirs = []
    try:
        for e in sorted(os.scandir(p), key=lambda x: x.name.lower()):
            if e.name.startswith(".") or (p == home and e.name in SKIP_AT_HOME):
                continue
            try:
                if e.is_dir() and inside_home(Path(e.path)):
                    dirs.append({"name": e.name, "path": str(p / e.name)})
            except OSError:
                continue
            if len(dirs) >= 500:
                break
    except PermissionError:
        raise ValueError("沒有權限開啟這個資料夾")
    return {"path": str(p), "parent": None if p == home else str(p.parent), "dirs": dirs, "home": str(home), "truncated": len(dirs) >= 500}


def clean_name(name) -> str:
    n = name.strip() if isinstance(name, str) else ""
    if not n or len(n) > 60 or n in (".", "..") or n.startswith(".") or n.endswith(".") or any(c in BAD_NAME_CHARS or ord(c) < 32 for c in n):
        return ""
    return n


def asset_set(path: str, create: bool = False):
    """把素材資料夾路徑寫進設定（skill 之後都讀這個設定，不寫死路徑）。回傳 (ok, 訊息)。"""
    p = Path(path)
    if not p.is_absolute() or not inside_home(p.parent if create else p):
        return False, "只能選你個人資料夾底下的位置"
    if create:
        if p.exists():
            return False, "這個名稱已經有東西了，請換一個名稱"
    elif not p.is_dir():
        return False, "找不到這個資料夾"
    args = [str(SCRIPTS / "profile.py"), "assets", "set", "--path", str(p)] + (["--create"] if create else [])
    r = run_script(args)
    return r.returncode == 0, (r.stdout.strip() or r.stderr.strip())[-300:]


def serve(open_browser: bool) -> int:
    token = secrets.token_urlsafe(24)
    job = Job()
    data = page_data()
    last = [time.time()]
    stop = threading.Event()

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code: int, body: bytes, kind: str = "application/json"):
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code: int = 200):
            self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf8"))

        def _allowed(self):
            port = self.server.server_address[1]
            hosts = (f"127.0.0.1:{port}", f"localhost:{port}")
            origin = self.headers.get("Origin")
            parts = urllib.parse.urlsplit(self.path)
            given = urllib.parse.parse_qs(parts.query).get("t", [""])[0]
            if self.headers.get("Host", "") not in hosts or (origin and origin not in tuple("http://" + h for h in hosts)) \
                    or not secrets.compare_digest(given.encode(), token.encode()):
                self._send(403, b"forbidden", "text/plain")
                return None
            last[0] = time.time()
            return parts.path

        def do_GET(self):
            path = self._allowed()
            if path is None:
                return
            if path == "/":
                data.update(page_data())
                blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
                html = (KIT / "webinstall.html").read_text("utf8").replace("/*DATA*/null", blob)
                self._send(200, html.encode("utf8"), "text/html")
            elif path == "/status":
                self._json(job.snapshot())
            elif path == "/assets":
                try:
                    self._json(asset_status())
                except Exception as e:
                    self._json({"error": f"讀取素材資料夾設定失敗：{type(e).__name__}"}, 500)
            elif path == "/providers":
                try:
                    self._json(providers())
                except Exception as e:
                    self._json({"error": f"偵測失敗：{type(e).__name__}"}, 500)
            else:
                self._send(404, b"not found", "text/plain")

        def do_POST(self):
            path = self._allowed()
            if path is None:
                return
            n = int(self.headers.get("Content-Length") or 0)
            if n > 16384:
                self._json({"error": "內容太大"}, 413)
                return
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                body = None
            if not isinstance(body, dict):
                self._json({"error": "格式不正確"}, 400)
                return
            if path == "/start":
                args, err = validate(body, data)
                if err:
                    self._json({"error": err}, 400)
                elif not job.start(*args):
                    self._json({"error": "正在安裝中"}, 409)
                else:
                    self._json({"ok": True})
            elif path == "/keyform":
                provider = body.get("provider")
                if provider not in KEYFORMS:
                    self._json({"error": "不認得的服務"}, 400)
                    return
                r = run_script([str(keyform_script()), provider, "--detach"])
                self._json({"ok": r.returncode == 0, "message": r.stdout.strip()})
            elif path == "/decide":
                item, decision = body.get("id"), body.get("decision")
                if item not in LINKABLE or decision not in ("include", "decline"):
                    self._json({"error": "選擇不正確"}, 400)
                    return
                r = run_script([str(SCRIPTS / "setup.py"), "--decide", f"{item}={decision}"])
                self._json({"ok": r.returncode == 0})
            elif path == "/update":
                mode = body.get("mode")
                script = next((p for p in (HOME / b / "art-director" / "scripts" / "update.sh" for b in SKILL_ROOTS) if p.is_file()), None)
                if mode not in UPDATE_MODES or script is None:
                    self._json({"error": "更新方式不正確，或還沒安裝本包"}, 400)
                    return
                r = subprocess.run([BASH, bash_path(script), "--config", mode], capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
                if r.returncode == 0:
                    self._json({"ok": True})
                else:
                    self._json({"error": "設定沒有寫入"}, 500)
            elif path == "/browse":
                try:
                    self._json(browse(body.get("path") or ""))
                except ValueError as e:
                    self._json({"error": str(e)}, 400)
            elif path == "/assets/set":
                ok, msg = asset_set(str(body.get("path") or ""))
                self._json({"ok": ok, "message": msg, "status": asset_status()} if ok else {"error": msg}, 200 if ok else 400)
            elif path == "/assets/new":
                parent, name = Path(str(body.get("parent") or "")), clean_name(body.get("name"))
                if not name:
                    self._json({"error": "資料夾名稱不能空白，也不能含 \\ / : * ? \" < > |"}, 400)
                elif not parent.is_dir():
                    self._json({"error": "找不到要建立在哪個位置"}, 400)
                else:
                    ok, msg = asset_set(str(parent.resolve() / name), create=True)
                    self._json({"ok": ok, "message": msg, "status": asset_status()} if ok else {"error": msg}, 200 if ok else 400)
            elif path == "/assets/disable":
                r = run_script([str(SCRIPTS / "profile.py"), "assets", "disable"])
                self._json({"ok": r.returncode == 0, "status": asset_status()})
            elif path == "/reset":
                if not job.reset():
                    self._json({"error": "還在安裝中"}, 409)
                else:
                    self._json({"ok": True})
            elif path == "/quit":
                if job.snapshot()["state"] == "running":
                    self._json({"error": "還在安裝中"}, 409)
                else:
                    self._json({"ok": True})
                    stop.set()
            else:
                self._send(404, b"not found", "text/plain")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={token}"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"[webinstall] URL={url}", flush=True)
    opened = False
    if open_browser:
        try:
            opened = webbrowser.open(url)
        except Exception:
            opened = False
    print("[webinstall] 已在瀏覽器開啟安裝頁。" if opened else "[webinstall] 沒有自動開啟瀏覽器，請把上面的網址貼到這台電腦的瀏覽器。", flush=True)
    print("[webinstall] 安裝完成前請不要關掉這個視窗（按 Ctrl+C 可以結束）。", flush=True)
    try:
        while not stop.wait(5):
            if job.snapshot()["state"] != "running" and time.time() - last[0] > IDLE_LIMIT:
                break
    except KeyboardInterrupt:
        pass
    time.sleep(0.5)
    srv.shutdown()
    print("[webinstall] 安裝頁已關閉。", flush=True)
    return 0


def detach(open_browser: bool) -> int:
    fd, name = tempfile.mkstemp(prefix="art-kit-webinstall-", suffix=".log")
    cmd = [sys.executable, str(Path(__file__).resolve())] + ([] if open_browser else ["--no-open"])
    # 脫離目前的終端機：POSIX 用 start_new_session，Windows 用 creationflags（start_new_session 在 Windows 沒作用）
    opts = {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} if IS_WIN else {"start_new_session": True}
    with os.fdopen(fd, "wb") as lf:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=lf, stderr=lf, **opts)
    for _ in range(300):
        time.sleep(0.1)
        txt = Path(name).read_text("utf8", "replace")
        if "按 Ctrl+C" in txt:
            print(txt.strip())
            print("[webinstall] 安裝頁在背景執行中。請使用者在瀏覽器勾選並按「開始安裝」。")
            return 0
    print("[webinstall] 背景啟動逾時。請使用者在終端機執行 bash install.sh --web")
    return 2


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--detach", action="store_true")
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    # 讓這支程式與它啟動的 Python 子程序都用 UTF-8：繁中 Windows 主控台預設是 cp950，印到 ✓ ✗ 這類字元會出錯
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    if not BASH:
        print("[webinstall] 找不到 Git Bash。請先安裝 Git for Windows（winget install --id Git.Git -e），裝完關掉視窗重開再執行。" if IS_WIN else "[webinstall] 找不到 bash。")
        return 2
    return detach(not a.no_open) if a.detach else serve(not a.no_open)


if __name__ == "__main__":
    raise SystemExit(main())
