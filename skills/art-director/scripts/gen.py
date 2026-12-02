#!/usr/bin/env python3
"""Generate or edit images with Cloudflare Workers AI. Multi-model, stdlib only.

  python3 gen.py "prompt" --out out.jpg [--model k9] [--size 1536x864] [--ref a.jpg] [--n 3]
  python3 gen.py --list-models          # what the account offers now (flags models not in MODELS)

Credentials: ~/.config/cloudflare-ai/{account-id,api-token}. Never printed.
Model facts live in ../references/models.md (verified by benchmark); keep MODELS below in sync.
"""
# Windows：預設編碼不是 UTF-8 時（例如繁中 Windows 的 cp950），改用 UTF-8 模式重跑一次，避免中文亂碼或讀檔失敗
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode and not _os.environ.get("PYTHONUTF8"):
    import subprocess as _sp
    _os.environ["PYTHONUTF8"] = "1"
    raise SystemExit(_sp.call([_sys.executable] + _sys.argv))
import argparse, base64, json, os, sys, time, uuid, urllib.request, urllib.error, urllib.parse

CFG = os.path.expanduser("~/.config/cloudflare-ai")

# alias -> (model id, kind, supports custom size, supports negative prompt, supports seed)
MODELS = {
    "k9":     ("@cf/black-forest-labs/flux-2-klein-9b", "multipart", True, False, False),
    "k4":     ("@cf/black-forest-labs/flux-2-klein-4b", "multipart", True, False, False),
    "dev":    ("@cf/black-forest-labs/flux-2-dev",      "multipart", True, False, False),
    "phoenix": ("@cf/leonardo/phoenix-1.0",             "json-binary", True, True, True),
    "lucid":  ("@cf/leonardo/lucid-origin",             "json-b64", True, False, True),
    "schnell": ("@cf/black-forest-labs/flux-1-schnell", "json-b64", False, False, False),
}
DEFAULT = "k9"


def secret(name):
    p = os.path.join(CFG, name)
    try:
        return open(p).read().strip()
    except OSError:
        sys.exit(f"找不到 {p}。請先執行這個 skill 資料夾裡的 scripts/setup-cloudflare.sh（例如：bash ~/.agents/skills/art-director/scripts/setup-cloudflare.sh）")


def multipart(fields, files):
    b = uuid.uuid4().hex
    out = []
    for k, v in fields.items():
        out.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, path in files.items():
        data = open(path, "rb").read()
        out.append((f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{os.path.basename(path)}"\r\n'
                    f'Content-Type: application/octet-stream\r\n\r\n').encode() + data + b"\r\n")
    out.append(f"--{b}--\r\n".encode())
    return b"".join(out), f"multipart/form-data; boundary={b}"


def request(url, token, body, ctype, timeout=150):
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except (urllib.error.URLError, TimeoutError) as e:
        return 0, json.dumps({"errors": [{"message": str(e)}]}).encode()


def build(alias, a):
    model, kind, can_size, can_neg, can_seed = MODELS[alias]
    prompt = a.prompt
    if kind == "multipart":
        fields = {"prompt": prompt}
        if a.size:
            fields["width"], fields["height"] = a.size.lower().split("x")
        for k in ("steps", "guidance", "seed"):
            if getattr(a, k) is not None:
                fields[k] = str(getattr(a, k))
        files = {f"input_image_{i}": p for i, p in enumerate(a.ref or [])}
        body, ctype = multipart(fields, files)
        return body, ctype
    if a.ref:
        sys.exit(f"{alias} 不支援參考圖。要編輯圖片請用 k9／k4／dev。")
    p = {"prompt": prompt}
    if a.size and can_size:
        p["width"], p["height"] = (int(v) for v in a.size.lower().split("x"))
    if alias == "schnell":
        p["steps"] = a.steps or 4
    else:
        if a.steps is not None:
            p["num_steps"] = a.steps
        if a.guidance is not None:
            p["guidance"] = a.guidance
        if a.seed is not None and can_seed:
            p["seed"] = a.seed
        if a.negative and can_neg:
            p["negative_prompt"] = a.negative
    return json.dumps(p).encode(), "application/json"


def decode(kind, raw):
    if kind == "json-binary" and raw[:2] == b"\xff\xd8":
        return raw, ""
    try:
        d = json.loads(raw)
    except Exception:
        return None, raw[:200].decode("utf8", "ignore")
    img = (d.get("result") or {}).get("image")
    if img:
        return base64.b64decode(img), ""
    return None, "; ".join(e.get("message", "") for e in d.get("errors", [])) or str(d)[:200]


def save(data, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if path.lower().endswith(".png") and data[:2] == b"\xff\xd8":
        try:
            import io
            from PIL import Image
            Image.open(io.BytesIO(data)).save(path)
            return
        except ImportError:
            pass
    open(path, "wb").write(data)


def list_models():
    acct, tok = secret("account-id"), secret("api-token")
    known = {v[0] for v in MODELS.values()}
    url = (f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/models/search?"
           + urllib.parse.urlencode({"task": "Text-to-Image", "per_page": 50}))
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}"})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=40))
    except urllib.error.HTTPError as e:
        print(f"驗證失敗（HTTP {e.code}）：Account ID 或 API Token 不對，或 Token 缺少 Workers AI 的 Read／Edit 權限。")
        sys.exit(10)
    except (urllib.error.URLError, TimeoutError) as e:
        print(f"連不上 Cloudflare（{e}）。請檢查網路或公司代理設定。")
        sys.exit(11)
    now = {m["name"] for m in d.get("result", [])}
    for n in sorted(now):
        print(("  已登錄 " if n in known else "  【新】  ") + n)
    for n in sorted(known - now):
        print(f"  【消失】 {n}（已不在帳號可用清單）")
    if now - known or known - now:
        print("→ 清單有變：先用 bench 題組測新模型，再更新 MODELS 與 references/models.md。")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--model", default=DEFAULT, choices=list(MODELS))
    ap.add_argument("--size", help="WxH, e.g. 1536x864（schnell 不支援）")
    ap.add_argument("--ref", action="append", help="參考圖（編輯用），可重複，僅 k9/k4/dev")
    ap.add_argument("--negative")
    ap.add_argument("--steps", type=int)
    ap.add_argument("--guidance", type=float)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--n", type=int, default=1, help="張數，每張一次呼叫；檔名加 -1、-2")
    ap.add_argument("--list-models", action="store_true")
    a = ap.parse_args()
    if a.list_models:
        return list_models()
    if not a.prompt or not a.out:
        ap.error("需要 prompt 與 --out")
    if len(a.prompt) > 2048:
        sys.exit("提示詞超過 2048 字元")
    alias = a.model
    model, kind, can_size, can_neg, can_seed = MODELS[alias]
    if a.size and not can_size:
        print(f"注意：{alias} 不支援自訂尺寸，輸出固定 1024x1024", file=sys.stderr)
    if a.negative and not can_neg:
        print(f"注意：{alias} 沒有反向提示詞，已忽略（改在正向提示詞用肯定句描述）", file=sys.stderr)
    if a.seed is not None and not can_seed:
        print(f"注意：{alias} 的 seed 未確認有效", file=sys.stderr)
    acct, tok = secret("account-id"), secret("api-token")
    url = f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/{model}"
    root, ext = os.path.splitext(a.out)
    ext = ext or ".jpg"
    for i in range(1, a.n + 1):
        path = f"{root}{ext}" if a.n == 1 else f"{root}-{i}{ext}"
        body, ctype = build(alias, a)
        for attempt in range(3):
            code, raw = request(url, tok, body, ctype)
            data, err = decode(kind, raw) if code == 200 else (None, "")
            if data:
                save(data, path)
                print(f"OK {path} ({alias})")
                break
            if not err:
                try:
                    err = "; ".join(e.get("message", "") for e in json.loads(raw).get("errors", []))
                except Exception:
                    err = raw[:200].decode("utf8", "ignore")
            low = err.lower()
            if code in (401, 403):
                sys.exit(f"驗證失敗（{code}）：token 或 Account ID 不對或權限不足。{err}")
            if code == 429 or "neurons" in low or "daily" in low or "quota" in low:
                sys.exit(f"今天的免費額度可能用完了（已完成 {i - 1}/{a.n} 張）。{err}")
            if code == 400:
                sys.exit(f"參數被拒（400）：{err}")
            if attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            sys.exit(f"失敗（{code}）：{err}")


if __name__ == "__main__":
    main()
