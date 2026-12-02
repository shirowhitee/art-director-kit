#!/usr/bin/env python3
"""Search and fetch openly-licensed images and audio from Openverse (https://openverse.org). Stdlib only.

  python3 openverse.py search --type audio --q "ambient" [--license commercial|cc0|all] [--n 8] [--min-sec 10] [--max-sec 180]
  python3 openverse.py get <ID> --type audio --out /path/to/file.mp3

`get` downloads one file and appends its licence + attribution to 來源.md next to it.
The anonymous API allows about 100 requests/minute and 1000/day; no key is needed.

Licence notes (the script prints each result's licence; you still have to follow it):
- CC0 / public domain: no attribution required.
- CC BY / CC BY-SA: attribution required (put the printed attribution in the credits or page footer).
- "commercial" (default) excludes NonCommercial licences. "cc0" keeps only CC0 and public-domain marks.
Ask the user before downloading anything: say the file, the source and the size.
"""
# Windows：預設編碼不是 UTF-8 時（例如繁中 Windows 的 cp950），改用 UTF-8 模式重跑一次，避免中文亂碼或讀檔失敗
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode and not _os.environ.get("PYTHONUTF8"):
    import subprocess as _sp
    _os.environ["PYTHONUTF8"] = "1"
    raise SystemExit(_sp.call([_sys.executable] + _sys.argv))
import argparse, json, os, sys, time, urllib.error, urllib.parse, urllib.request

API = "https://api.openverse.org/v1"
UA = "art-director-openverse/0.1"


def call(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 429:
            sys.exit("Openverse 匿名額度用完了（每分鐘約 100 次、每天約 1000 次）。稍後再試。")
        sys.exit(f"Openverse 回應錯誤 HTTP {e.code}")
    except (urllib.error.URLError, TimeoutError) as e:
        sys.exit(f"連不上 Openverse：{e}")


def lic_label(r):
    lic = (r.get("license") or "").upper()
    ver = r.get("license_version") or ""
    return f"CC {lic} {ver}".strip() if lic not in ("CC0", "PDM") else lic


def cmd_search(a):
    q = {"q": a.q, "page_size": max(a.n * 3, 20) if (a.min_sec or a.max_sec) else a.n, "mature": "false"}
    if a.license == "commercial":
        q["license_type"] = "commercial"
    elif a.license == "cc0":
        q["license"] = "cc0,pdm"
    d = call(f"{API}/{a.type}/?{urllib.parse.urlencode(q)}")
    shown = 0
    print(f"符合的結果很多（API 最多回報 {d.get('result_count')} 筆），顯示前 {a.n} 筆\n")
    for r in d.get("results", []):
        sec = (r.get("duration") or 0) / 1000
        if a.type == "audio":
            if a.min_sec and sec < a.min_sec: continue
            if a.max_sec and sec > a.max_sec: continue
            size = f"{sec:.0f} 秒" + (f"、{r['filesize'] and int(r['filesize']) / 1048576:.1f} MB" if r.get("filesize") else "")
        else:
            size = f"{r.get('width')}×{r.get('height')}" + (f"、{int(r['filesize']) / 1048576:.1f} MB" if r.get("filesize") else "")
        shown += 1
        print(f"[{shown}] {r.get('title') or '(無標題)'}  —  {r.get('creator') or '未知作者'}")
        print(f"    ID：{r['id']}　授權：{lic_label(r)}　{size}　來源：{r.get('source') or r.get('provider')}")
        print(f"    頁面：{r.get('foreign_landing_url')}")
        print(f"    署名：{(r.get('attribution') or '').strip()[:200]}")
        if shown >= a.n: break
    if shown == 0:
        print("沒有符合條件的結果，試試其他關鍵字（英文通常結果較多）或放寬授權／長度。")


def cmd_get(a):
    r = call(f"{API}/{a.type}/{a.id}/")
    url = r.get("url")
    if not url:
        sys.exit("這筆資料沒有可下載的檔案網址。")
    host = urllib.parse.urlparse(url).netloc
    print(f"將下載：{r.get('title')}（{lic_label(r)}，{r.get('creator') or '未知作者'}）")
    print(f"  來源主機：{host}　目標：{a.out}")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp, open(a.out, "wb") as f:
            total = 0
            while True:
                chunk = resp.read(1 << 16)
                if not chunk: break
                f.write(chunk); total += len(chunk)
                if total > a.max_mb * 1048576:
                    f.close(); os.remove(a.out); sys.exit(f"檔案超過 {a.max_mb} MB 上限，已中止並刪除。要放寬請加 --max-mb。")
    except (urllib.error.URLError, TimeoutError) as e:
        if os.path.exists(a.out): os.remove(a.out)
        sys.exit(f"下載失敗：{e}")
    print(f"下載完成：{total / 1048576:.2f} MB")
    note = os.path.join(os.path.dirname(os.path.abspath(a.out)), "來源.md")
    line = (f"- {os.path.basename(a.out)}｜{r.get('title')}｜{r.get('creator') or '未知作者'}｜{lic_label(r)}"
            f"｜{r.get('license_url')}｜{r.get('foreign_landing_url')}｜{time.strftime('%Y-%m-%d')}｜{(r.get('attribution') or '').strip()}\n")
    new = not os.path.exists(note)
    with open(note, "a", encoding="utf8") as f:
        if new: f.write("# 素材來源與授權\n\n格式：檔名｜標題｜作者｜授權｜授權連結｜來源頁面｜下載日期｜署名文字\n\n")
        f.write(line)
    print(f"已記錄授權資訊到 {note}")
    if (r.get("license") or "").lower() not in ("cc0", "pdm"):
        print("注意：這個授權要求署名，請把上面的署名文字放進成品的字幕、片尾或頁面頁尾。")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search")
    s.add_argument("--type", choices=["audio", "images"], default="audio")
    s.add_argument("--q", required=True); s.add_argument("--n", type=int, default=8)
    s.add_argument("--license", choices=["commercial", "cc0", "all"], default="commercial")
    s.add_argument("--min-sec", type=float); s.add_argument("--max-sec", type=float)
    s.set_defaults(fn=cmd_search)
    g = sp.add_parser("get")
    g.add_argument("id"); g.add_argument("--type", choices=["audio", "images"], default="audio")
    g.add_argument("--out", required=True); g.add_argument("--max-mb", type=float, default=50)
    g.set_defaults(fn=cmd_get)
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
