#!/usr/bin/env python3
"""Generate or edit images via Antigravity CLI (`agy`) headless mode. Stdlib only.

  python3 agy_gen.py "prompt" --out out.jpg [--ref a.jpg] [--aspect 16:9]

Intended for external hosts (e.g. Claude Code, Codex, terminal scripts) that do not
have Antigravity's built-in `image-generator` subagent directly available.
"""
from __future__ import annotations
# Windows：預設編碼不是 UTF-8 時（例如繁中 Windows 的 cp950），改用 UTF-8 模式重跑一次，避免中文亂碼或讀檔失敗
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode and not _os.environ.get("PYTHONUTF8"):
    import subprocess as _sp
    _os.environ["PYTHONUTF8"] = "1"
    raise SystemExit(_sp.call([_sys.executable] + _sys.argv))

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# 預設在 agy 的沙盒模式執行（實測生圖可行）。只有明確設定 ART_AGY_UNSAFE=1 才會改用「略過所有權限確認」，不建議。
AGY_PERM_FLAG = "--dangerously-skip-permissions" if os.environ.get("ART_AGY_UNSAFE") == "1" else "--sandbox"


IMAGE_EXT_RE = re.compile(r"(/[^\s\"'`<>]+\.(?:jpg|jpeg|png|webp))", re.IGNORECASE)


def find_agy() -> str:
    found = shutil.which("agy")
    if found:
        return found
    fallback = Path.home() / ".local" / "bin" / "agy"
    if fallback.is_file() and os.access(fallback, os.X_OK):
        return str(fallback)
    sys.exit(
        "找不到 `agy` CLI。請不要直接執行網路上的腳本；請使用者自己在終端機執行 `bash ~/.config/art-kit/setup` 選擇 Antigravity，\n"
        "或依官方方式「先下載、看過內容、再執行」：\n"
        "  curl -fsSL https://antigravity.google/cli/install.sh -o /tmp/agy-install.sh\n"
        "  less /tmp/agy-install.sh      # 先看過內容，按 q 離開\n"
        "  bash /tmp/agy-install.sh"
    )


def build_prompt(prompt: str, out_path: Path, refs: list[Path], aspect: str | None) -> str:
    parts = ["Use the `image-generator` subagent to complete this image task."]
    if refs:
        parts.append(
            "Pass these reference image file path(s) to `image-generator`: "
            + ", ".join(str(r) for r in refs)
            + "."
        )
    parts.append(f"Image brief: {prompt.strip()}")
    if aspect:
        parts.append(f"Target aspect ratio: {aspect}.")
    parts.append(
        f"Wait for `image-generator` to finish, then copy or convert the generated image file "
        f"directly to `{out_path}` (overwrite if it exists). "
        f"Verify the file exists at `{out_path}` and reply with ONLY `{out_path}`."
    )
    return " ".join(parts)


def convert_or_copy(src: Path, dst: Path) -> None:
    if src.resolve() == dst.resolve():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() == dst.suffix.lower():
        shutil.copy2(src, dst)
        return
    try:
        from PIL import Image  # type: ignore

        with Image.open(src) as img:
            if dst.suffix.lower() in {".jpg", ".jpeg"} and img.mode in {"RGBA", "LA", "P"}:
                img = img.convert("RGB")
            img.save(dst)
    except ImportError:
        shutil.copy2(src, dst)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompt", help="生圖或改圖提示詞")
    ap.add_argument("--out", "-o", required=True, help="輸出圖片路徑")
    ap.add_argument("--ref", "-i", action="append", default=[], help="參考圖路徑（可重複）")
    ap.add_argument("--aspect", help="長寬比提示（例如 16:9、1:1、4:3、9:16）")
    ap.add_argument("--model", "-m", default=None, help="選填 Antigravity 編排模型（例如 gemini-4-hydrogen-low）")
    ap.add_argument("--timeout", default="180s", help="逾時時間（預設 180s）")
    ap.add_argument("--allow-nested", action="store_true", help="允許在 Antigravity 內部呼叫")
    a = ap.parse_args()

    if os.environ.get("ANTIGRAVITY_AGENT") and not a.allow_nested:
        sys.exit(
            "目前已經在 Antigravity 環境內（偵測到 ANTIGRAVITY_AGENT），請直接呼叫內建 `image-generator` 子代理，"
            "不需要透過 agy_gen.py；若確定要巢狀測試請加 --allow-nested。"
        )

    agy_bin = find_agy()
    out_path = Path(a.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    refs: list[Path] = []
    for raw_ref in a.ref:
        rp = Path(raw_ref).expanduser().resolve()
        if not rp.is_file():
            sys.exit(f"找不到參考圖：{rp}")
        refs.append(rp)

    add_dirs = sorted({str(out_path.parent), *(str(r.parent) for r in refs)})
    cmd = [
        agy_bin,
        "-p",
        build_prompt(a.prompt, out_path, refs, a.aspect),
        AGY_PERM_FLAG,
        "--disable-slash-commands",
        "--output-format",
        "json",
        "--print-timeout",
        a.timeout,
    ]
    if a.model:
        cmd.extend(["--model", a.model])
    for d in add_dirs:
        cmd.extend(["--add-dir", d])

    existed = out_path.exists()
    prev_mtime = out_path.stat().st_mtime if existed else None

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        msg = proc.stderr.strip() or proc.stdout.strip() or f"agy 結束碼 {proc.returncode}"
        sys.exit(f"agy 執行失敗：{msg}")

    payload = {}
    try:
        payload = json.loads(proc.stdout.strip())
    except json.JSONDecodeError:
        pass

    status = payload.get("status")
    if status and status != "SUCCESS":
        sys.exit(f"agy 回傳失敗（status={status}）：{payload.get('error') or payload.get('response')}")

    fresh = out_path.is_file() and out_path.stat().st_size > 0 and (
        not existed or out_path.stat().st_mtime != prev_mtime
    )
    if not fresh:
        resp_text = payload.get("response", "") or proc.stdout
        candidates = [Path(m) for m in IMAGE_EXT_RE.findall(resp_text)]
        existing = [c for c in candidates if c.is_file() and c.stat().st_size > 0]
        if existing:
            convert_or_copy(existing[-1], out_path)
            fresh = out_path.is_file() and out_path.stat().st_size > 0

    if not fresh:
        sys.exit(
            f"未產生預期輸出檔 {out_path}。\n"
            f"agy 回應：{str(payload.get('response', proc.stdout)).strip()}"
        )

    print(str(out_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
