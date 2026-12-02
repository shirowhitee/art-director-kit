#!/usr/bin/env python3
"""Generate or edit images with OpenAI Images API (gpt-image-1). Stdlib only.

  python3 openai_gen.py "prompt" --out out.png [--size 1536x1024] [--quality medium] [--ref a.png]

Credentials: OPENAI_API_KEY env var or ~/.config/openai/api-key. Never printed.
"""
from __future__ import annotations
# Windows：預設編碼不是 UTF-8 時（例如繁中 Windows 的 cp950），改用 UTF-8 模式重跑一次，避免中文亂碼或讀檔失敗
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode and not _os.environ.get("PYTHONUTF8"):
    import subprocess as _sp
    _os.environ["PYTHONUTF8"] = "1"
    raise SystemExit(_sp.call([_sys.executable] + _sys.argv))

import argparse
import base64
import io
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

KEY_FILE = Path.home() / ".config" / "openai" / "api-key"
API_BASE = "https://api.openai.com/v1/images"


def get_api_key() -> str:
    env_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if env_key:
        return env_key
    if KEY_FILE.is_file():
        val = KEY_FILE.read_text(encoding="utf8").strip()
        if val:
            return val
    sys.exit(
        f"找不到 OpenAI API Key。請設定 OPENAI_API_KEY 環境變數，或透過 setup.py 將金鑰存到 {KEY_FILE}。"
    )


def multipart_form(fields: dict[str, str], files: list[tuple[str, Path]]) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    chunks: list[bytes] = []
    for k, v in fields.items():
        chunks.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
        )
    for field_name, path in files:
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        data = path.read_bytes()
        chunks.append(
            (
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field_name}\"; "
                f"filename=\"{path.name}\"\r\nContent-Type: {ctype}\r\n\r\n"
            ).encode()
            + data
            + b"\r\n"
        )
    chunks.append(f"--{boundary}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def post_request(url: str, api_key: str, body: bytes, content_type: str, timeout: int = 180) -> dict:
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": content_type,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf8", errors="replace")
        sys.exit(f"OpenAI Images API 錯誤（HTTP {e.code}）：{detail}")
    except (urllib.error.URLError, TimeoutError) as e:
        sys.exit(f"OpenAI Images API 連線失敗：{e}")


def write_output(raw_bytes: bytes, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ext = out_path.suffix.lower()
    if ext in {".jpg", ".jpeg", ".webp"}:
        try:
            from PIL import Image  # type: ignore

            with Image.open(io.BytesIO(raw_bytes)) as img:
                if ext in {".jpg", ".jpeg"} and img.mode in {"RGBA", "LA", "P"}:
                    img = img.convert("RGB")
                img.save(out_path)
                return
        except ImportError:
            pass
    out_path.write_bytes(raw_bytes)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompt", help="生圖或改圖提示詞")
    ap.add_argument("--out", "-o", required=True, help="輸出圖片路徑")
    ap.add_argument("--ref", "-i", action="append", default=[], help="參考圖路徑（可重複，使用 /edits 端點）")
    ap.add_argument("--model", "-m", default="gpt-image-1", help="OpenAI 影像模型（預設 gpt-image-1）")
    ap.add_argument("--size", default="auto", help="尺寸，如 1024x1024、1536x1024、1024x1536、auto")
    ap.add_argument("--quality", default="medium", choices=["low", "medium", "high", "auto"], help="品質")
    a = ap.parse_args()

    api_key = get_api_key()
    out_path = Path(a.out).expanduser().resolve()

    if a.ref:
        refs: list[Path] = []
        for raw in a.ref:
            p = Path(raw).expanduser().resolve()
            if not p.is_file():
                sys.exit(f"找不到參考圖：{p}")
            refs.append(p)
        fields = {"model": a.model, "prompt": a.prompt, "size": a.size, "quality": a.quality}
        field_key = "image[]" if len(refs) > 1 else "image"
        body, ctype = multipart_form(fields, [(field_key, p) for p in refs])
        res = post_request(f"{API_BASE}/edits", api_key, body, ctype)
    else:
        payload = {"model": a.model, "prompt": a.prompt, "size": a.size, "quality": a.quality}
        body = json.dumps(payload).encode("utf8")
        res = post_request(f"{API_BASE}/generations", api_key, body, "application/json")

    items = res.get("data") or []
    if not items:
        sys.exit(f"OpenAI 未回傳圖片資料：{res}")

    item = items[0]
    if item.get("b64_json"):
        raw_bytes = base64.b64decode(item["b64_json"])
    elif item.get("url"):
        with urllib.request.urlopen(item["url"], timeout=60) as r:
            raw_bytes = r.read()
    else:
        sys.exit(f"OpenAI 回應中找不到圖片內容：{item}")

    write_output(raw_bytes, out_path)
    print(str(out_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
