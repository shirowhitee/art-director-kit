#!/usr/bin/env python3
"""本機金鑰表單：用瀏覽器輸入 API 金鑰，不用開終端機，金鑰也不會經過 AI 的對話。

用法：
  python3 keyform.py cloudflare|openai|gemini            開表單並等到你送出（最長 15 分鐘）
  python3 keyform.py cloudflare --detach                  開表單後立刻回來（給 AI 用），之後用 --status 查結果
  python3 keyform.py --status                             顯示最近一次表單的狀態（waiting／saved／cancelled／timeout／error）
  選項：--no-open 不自動開瀏覽器、--timeout 秒數

安全做法：只監聽 127.0.0.1（只有這台電腦連得到）、每次開啟產生一次性的隨機網址、檢查 Host 與 Origin、
金鑰只寫進你自己的 ~/.config 並設成權限 600、送出成功後伺服器立刻關閉。金鑰不會出現在畫面輸出、狀態檔或記錄裡。
結束代碼：0 已儲存、1 你選擇跳過或逾時、2 發生錯誤。
"""
from __future__ import annotations
# Windows：預設編碼不是 UTF-8 時，改用 UTF-8 模式重跑一次
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode and not _os.environ.get("PYTHONUTF8"):
    import subprocess as _sp
    _os.environ["PYTHONUTF8"] = "1"
    raise SystemExit(_sp.call([_sys.executable] + _sys.argv))

import argparse
import contextlib
import html
import http.server
import importlib.util
import io
import json
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE_DIR = Path.home() / ".config" / "art-kit"
STATUS = STATE_DIR / "keyform-status.json"
LOG = STATE_DIR / "keyform.log"
CF_DIR = Path.home() / ".config" / "cloudflare-ai"


def _load_setup():
    spec = importlib.util.spec_from_file_location("art_setup", HERE / "setup.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def set_status(provider: str, state: str, message: str = "") -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATUS.write_text(json.dumps({"provider": provider, "state": state, "message": message, "updated": int(time.time())}, ensure_ascii=False), encoding="utf8")


# ---------------------------------------------------------------- 各服務：說明、欄位、驗證與儲存
def cf_validate_and_store(f: dict, S):
    acct = re.sub(r"\s+", "", f.get("account_id", "")); tok = re.sub(r"\s+", "", f.get("api_token", ""))
    if not re.fullmatch(r"[0-9a-f]{32}", acct):
        return False, f"Account ID 應該是 32 位英數字（你貼的長度是 {len(acct)}）。請回 Cloudflare 的 Workers AI → Use REST API 頁面複製。"
    if len(tok) < 20 or tok == acct:
        return False, f"Token 看起來不對（長度 {len(tok)}，或與 Account ID 相同）。最常見的原因是第二格貼的還是 Account ID；請回 Cloudflare 重新建立 Token，按它旁邊的複製鈕。"
    old = {p: p.read_text(encoding="utf8") for p in (CF_DIR / "account-id", CF_DIR / "api-token") if p.is_file()}
    S.write_secret(CF_DIR / "account-id", acct); S.write_secret(CF_DIR / "api-token", tok)
    try:
        r = subprocess.run([sys.executable, str(HERE / "gen.py"), "--list-models"], capture_output=True, text=True, timeout=90)
        rc = r.returncode
    except Exception:
        rc = 11
    if rc == 0:
        return True, "Cloudflare 確認這組憑證有效，可以開始生圖了。"
    if rc == 11:
        return True, "憑證已存好，但目前連不上 Cloudflare，無法驗證。網路正常後可請 AI 再檢查一次。"
    # 不對：還原成原本的內容（沒有就刪掉），不留下錯誤憑證
    for p in (CF_DIR / "account-id", CF_DIR / "api-token"):
        if p in old:
            S.write_secret(p, old[p])
        else:
            p.unlink(missing_ok=True)
    return False, "Cloudflare 說這組憑證不對，或 Token 缺少 Workers AI 的 Read 與 Edit 權限。剛才送出的沒有被儲存。請確認 Account ID，並重新建立 Workers AI Token（Read＋Edit）。"


def key_provider(label, path, validator):
    def run(f, S):
        key = re.sub(r"\s+", "", f.get("api_key", ""))
        if len(key) < 10:
            return False, f"這串金鑰太短（{len(key)} 個字元），看起來沒貼完整。請回到平台重新複製。"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ok, msg = validator(key)
        note = buf.getvalue().strip()
        if not ok:
            return False, msg.replace("✓ ", "").replace("✗ ", "")
        S.write_secret(path, key + "\n")
        return True, msg.replace("✓ ", "") + ((" " + note.replace("⚠ ", "")) if note else "")
    return run


def providers(S) -> dict:
    return {
        "cloudflare": {
            "title": "設定 Cloudflare Workers AI（免費生圖）",
            "steps": ["註冊或登入 Cloudflare（免費，不用信用卡）。",
                      "登入後左側選單：AI → Workers AI → 點「Use REST API」。",
                      "那一頁會顯示 Account ID（32 碼英數字），複製後貼到下面第一格。",
                      "點「Create a Workers AI API Token」，確認權限有 Workers AI 的 Read 與 Edit，按「Create API Token」，複製 Token 貼到第二格（Token 只會顯示一次）。"],
            "link": ("https://dash.cloudflare.com/?to=/:account/ai/workers-ai", "打開 Cloudflare 的 Workers AI 頁面"),
            "fields": [("account_id", "Account ID（32 碼英數字）", False), ("api_token", "API Token", True)],
            "run": cf_validate_and_store,
        },
        "openai": {
            "title": "設定 OpenAI API 金鑰",
            "steps": ["到 OpenAI 平台建立 API 金鑰（需先設定計費，API 與一般 ChatGPT 訂閱是分開計費的）。", "複製金鑰，貼到下面。"],
            "link": ("https://platform.openai.com/api-keys", "打開 OpenAI 的 API 金鑰頁面"),
            "fields": [("api_key", "OpenAI API 金鑰（通常以 sk- 開頭）", True)],
            "run": key_provider("OpenAI", Path.home() / ".config" / "openai" / "api-key", S.validate_openai),
        },
        "gemini": {
            "title": "設定 Gemini API 金鑰",
            "steps": ["到 Google AI Studio 建立 API 金鑰（圖像生成需要付費方案）。", "複製金鑰，貼到下面。"],
            "link": ("https://aistudio.google.com/apikey", "打開 Google AI Studio 的金鑰頁面"),
            "fields": [("api_key", "Gemini API 金鑰", True)],
            "run": key_provider("Gemini", Path.home() / ".config" / "gemini" / "api-key", S.validate_gemini),
        },
    }


# ---------------------------------------------------------------- 網頁
CSS = """:root{color-scheme:light dark;--bg:#faf8f4;--fg:#1d1b18;--mut:#6b655c;--card:#fff;--line:#ddd6c9;--acc:#b3412d;--ok:#1f7a45;--bad:#b3261e}
@media(prefers-color-scheme:dark){:root{--bg:#1a1816;--fg:#f1ede6;--mut:#a39c90;--card:#24211e;--line:#3a352f;--acc:#e0806a;--ok:#5fcf8b;--bad:#ff8a80}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.65 system-ui,-apple-system,"Noto Sans TC","Microsoft JhengHei",sans-serif}
main{max-width:34rem;margin:0 auto;padding:2rem 1rem 3rem}h1{font-size:1.4rem;margin:.2rem 0 1rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:1.2rem 1.2rem 1.4rem;margin-bottom:1rem}
ol{padding-left:1.3rem;margin:.4rem 0 1rem}li{margin:.35rem 0}a.btn{display:inline-block;margin:.2rem 0 .6rem;color:var(--acc);font-weight:600}
label{display:block;font-weight:600;margin:1rem 0 .3rem}input[type=text],input[type=password]{width:100%;padding:.7rem .8rem;font:inherit;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--fg)}
input:focus{outline:2px solid var(--acc);outline-offset:1px}.row{display:flex;gap:.6rem;margin-top:1.4rem;flex-wrap:wrap}
button{font:inherit;padding:.7rem 1.3rem;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}
button.primary{background:var(--acc);border-color:var(--acc);color:#fff;font-weight:600}.mut{color:var(--mut);font-size:.9rem}
.msg{padding:.8rem 1rem;border-radius:8px;margin-bottom:1rem;border:1px solid}.bad{color:var(--bad);border-color:var(--bad)}.ok{color:var(--ok);border-color:var(--ok)}
.show{font-weight:400;font-size:.9rem;margin:.4rem 0 0}.show input{margin-right:.4rem}"""


def page(body: str, title: str = "美術 Skill 金鑰設定") -> bytes:
    return f"<!doctype html><html lang='zh-Hant'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><meta name='robots' content='noindex'><title>{html.escape(title)}</title><style>{CSS}</style></head><body><main>{body}</main></body></html>".encode("utf8")


def form_page(p: dict, token: str, error: str = "", keep: dict | None = None) -> bytes:
    keep = keep or {}
    steps = "".join(f"<li>{html.escape(s)}</li>" for s in p["steps"])
    fields = ""
    for name, label, secret in p["fields"]:
        val = "" if secret else html.escape(keep.get(name, ""))
        typ = "password" if secret else "text"
        fields += f"<label for='{name}'>{html.escape(label)}</label><input id='{name}' name='{name}' type='{typ}' value='{val}' autocomplete='off' spellcheck='false' required>"
        if secret:
            fields += f"<label class='show'><input type='checkbox' onchange=\"document.getElementById('{name}').type=this.checked?'text':'password'\">顯示輸入的內容</label>"
    err = f"<div class='msg bad'><b>沒成功：</b>{html.escape(error)}<br><span class='mut'>沒關係，輸入錯了可以直接改完再送出一次。</span></div>" if error else ""
    link = f"<a class='btn' href='{html.escape(p['link'][0])}' target='_blank' rel='noopener'>{html.escape(p['link'][1])} ↗</a>"
    body = (f"<h1>{html.escape(p['title'])}</h1>{err}<div class='card'><b>步驟</b><ol>{steps}</ol>{link}"
            f"<form method='post' action='/submit?t={token}'>{fields}<div class='row'><button class='primary' type='submit'>送出並驗證</button>"
            f"<button type='submit' formaction='/cancel?t={token}' formnovalidate>先跳過</button></div></form></div>"
            "<p class='mut'>這個頁面只在你這台電腦上運作，輸入的內容只會存進你自己的設定資料夾，不會傳給 AI，也不會傳給別人。</p>")
    return page(body)


def done_page(msg: str, ok: bool) -> bytes:
    head = "已儲存" if ok else "已跳過"
    return page(f"<h1>{head}</h1><div class='msg {'ok' if ok else 'bad'}'>{html.escape(msg)}</div><p>可以關閉這個分頁，回到 AI 的對話繼續。</p>")


# ---------------------------------------------------------------- 伺服器
def serve(provider: str, timeout: int, open_browser: bool) -> int:
    S = _load_setup(); P = providers(S)[provider]
    token = secrets.token_urlsafe(24)
    result = {"state": "waiting", "msg": ""}
    finished = threading.Event()

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def _ok_request(self) -> bool:
            port = self.server.server_address[1]
            if self.headers.get("Host", "") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
                self._send(403, b"forbidden"); return False
            origin = self.headers.get("Origin")
            if origin and origin not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}"):
                self._send(403, b"forbidden"); return False
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            if not secrets.compare_digest(q.get("t", [""])[0], token):
                self._send(403, b"forbidden"); return False
            return True

        def _send(self, code: int, body: bytes):
            self.send_response(code); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer"); self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'self'; base-uri 'none'")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

        def do_GET(self):
            if urllib.parse.urlsplit(self.path).path != "/":
                self._send(404, b"not found"); return
            if not self._ok_request(): return
            self._send(200, form_page(P, token))

        def do_POST(self):
            if not self._ok_request(): return
            path = urllib.parse.urlsplit(self.path).path
            n = int(self.headers.get("Content-Length") or 0)
            if n > 8192: self._send(413, b"too large"); return
            raw = self.rfile.read(n).decode("utf8", "replace")
            f = {k: v[0] for k, v in urllib.parse.parse_qs(raw).items()}
            if path == "/cancel":
                result.update(state="cancelled", msg="你選擇先跳過，沒有儲存任何東西。")
                self._send(200, done_page(result["msg"], False)); finished.set(); return
            if path != "/submit": self._send(404, b"not found"); return
            try:
                ok, msg = P["run"](f, S)
            except Exception as e:
                ok, msg = False, f"處理時發生錯誤：{type(e).__name__}。可以再試一次。"
            if ok:
                result.update(state="saved", msg=msg)
                self._send(200, done_page(msg, True)); finished.set()
            else:
                self._send(200, form_page(P, token, msg, {k: v for k, v in f.items() if k == "account_id"}))
                set_status(provider, "waiting", "上一次送出沒有成功，表單還開著，等待重新輸入。")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    port = srv.server_address[1]
    url = f"http://127.0.0.1:{port}/?t={token}"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    set_status(provider, "waiting", "表單已開啟，等待使用者送出。")
    print(f"[keyform] URL={url}", flush=True)
    if open_browser:
        try:
            opened = webbrowser.open(url)
        except Exception:
            opened = False
        print("[keyform] 已在瀏覽器開啟表單。" if opened else "[keyform] 無法自動開啟瀏覽器，請把上面的網址貼到瀏覽器。", flush=True)
    code = 1
    if finished.wait(timeout):
        time.sleep(1.0)
        code = 0 if result["state"] == "saved" else 1
        set_status(provider, result["state"], result["msg"])
    else:
        result.update(state="timeout", msg=f"等了 {timeout // 60} 分鐘沒有送出，表單已關閉。")
        set_status(provider, "timeout", result["msg"])
    srv.shutdown()
    print(f"[keyform] {result['state']}: {result['msg']}", flush=True)
    return code


def detach(provider: str, timeout: int, open_browser: bool) -> int:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(Path(__file__).resolve()), provider, "--timeout", str(timeout)] + ([] if open_browser else ["--no-open"])
    kw = {}
    if sys.platform == "win32":
        kw["creationflags"] = 0x00000008 | 0x00000200      # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    LOG.write_text("", encoding="utf8")
    with open(LOG, "ab") as lf:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=lf, stderr=lf, **kw)
    for _ in range(100):
        time.sleep(0.1)
        txt = LOG.read_text(encoding="utf8", errors="replace")
        m = re.search(r"URL=(\S+)", txt)
        if m and ("已在瀏覽器開啟" in txt or "無法自動開啟" in txt or not open_browser):
            print("[keyform] 表單已在背景啟動。" + ("請使用者到瀏覽器填寫並送出。" if "已在瀏覽器開啟" in txt else f"瀏覽器沒有自動開啟，請把這個網址交給使用者貼到瀏覽器：{m.group(1)}"))
            print("[keyform] 使用者說填好後，用 `python3 keyform.py --status` 查結果（state 為 saved 即成功）。")
            return 0
    print("[keyform] 背景啟動逾時，請改用前景方式執行（不加 --detach）。")
    return 2


def show_status() -> int:
    if not STATUS.is_file():
        print(json.dumps({"state": "none", "message": "還沒有開過表單。"}, ensure_ascii=False)); return 1
    print(STATUS.read_text(encoding="utf8"))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("provider", nargs="?", choices=["cloudflare", "openai", "gemini"])
    ap.add_argument("--detach", action="store_true"); ap.add_argument("--status", action="store_true")
    ap.add_argument("--no-open", action="store_true"); ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()
    if a.status:
        return show_status()
    if not a.provider:
        ap.error("請指定要設定的服務：cloudflare、openai 或 gemini")
    if a.detach:
        return detach(a.provider, a.timeout, not a.no_open)
    return serve(a.provider, a.timeout, not a.no_open)


if __name__ == "__main__":
    raise SystemExit(main())
