#!/usr/bin/env python3
"""Find shot changes and transitions in a video (for breaking down a reference animation). Needs ffmpeg.

  python3 scenes.py ref.mp4 [--min-ratio 10] [--merge-sec 0.8]

How it works: ffmpeg scores every frame by how much it differs from the previous one. A hard cut gives one big
spike; a dissolve gives small spikes at its start and end. There is no universal threshold (it depends on the
footage), so spikes are found relative to the video's own typical score: anything at least --min-ratio times the
median (and above a tiny floor) counts. Spikes closer than --merge-sec are grouped into one transition.
Prints each transition's start/end, then the length of every shot between them.
"""
# Windows：預設編碼不是 UTF-8 時（例如繁中 Windows 的 cp950），改用 UTF-8 模式重跑一次，避免中文亂碼或讀檔失敗
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode and not _os.environ.get("PYTHONUTF8"):
    import subprocess as _sp
    _os.environ["PYTHONUTF8"] = "1"
    raise SystemExit(_sp.call([_sys.executable] + _sys.argv))
import argparse, os, re, shutil, statistics, subprocess, sys, tempfile


def find_ffmpeg():
    p = shutil.which("ffmpeg") or os.path.expanduser("~/.local/bin/ffmpeg")
    if not p or not os.path.exists(p):
        sys.exit("找不到 ffmpeg。macOS：brew install ffmpeg；Windows：winget install ffmpeg。")
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--min-ratio", type=float, default=10, help="尖峰要比中位數高幾倍，預設 10")
    ap.add_argument("--merge-sec", type=float, default=0.8, help="這個秒數內的尖峰合併成一次轉場，預設 0.8")
    a = ap.parse_args()
    if not os.path.exists(a.video):
        sys.exit(f"找不到影片：{a.video}")
    ff = find_ffmpeg()
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "scores.txt")
        r = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-i", a.video, "-vf",
                            f"select='gte(scene,0)',metadata=print:key=lavfi.scene_score:file={out}", "-an", "-f", "null", "-"],
                           capture_output=True, text=True)
        if not os.path.exists(out):
            sys.exit("ffmpeg 分析失敗：" + r.stderr.strip()[-200:])
        txt = open(out).read()
    pts = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", txt)]
    sc = [float(x) for x in re.findall(r"scene_score=([0-9.]+)", txt)]
    if len(sc) < 3:
        sys.exit("影片太短，無法分析。")
    dur = pts[-1]
    med = statistics.median(sc)
    thr = max(med * a.min_ratio, 0.002)
    spikes = [(p, s) for p, s in zip(pts, sc) if s >= thr]
    events = []
    for p, s in spikes:
        if events and p - events[-1]["end"] <= a.merge_sec:
            events[-1]["end"] = p; events[-1]["peak"] = max(events[-1]["peak"], s)
        else:
            events.append({"start": p, "end": p, "peak": s})
    print(f"影片長度約 {dur:.2f} 秒；分數中位數 {med:.5f}；尖峰門檻 {thr:.5f}（中位數×{a.min_ratio:g}）")
    if not events:
        print("沒有偵測到轉場（可能是單一鏡頭，或轉場變化很小：試 --min-ratio 5）。")
        return
    print(f"偵測到 {len(events)} 次轉場：")
    for i, e in enumerate(events, 1):
        kind = "硬切" if e["end"] - e["start"] < 0.1 else f"漸變（約 {e['end'] - e['start']:.2f} 秒）"
        print(f"  {i}. {e['start']:.2f}–{e['end']:.2f} 秒　{kind}　峰值 {e['peak']:.4f}")
    bounds = [0.0] + [(e["start"] + e["end"]) / 2 for e in events] + [dur]
    print("各鏡頭長度（以轉場中點為界）：" + "、".join(f"{bounds[i + 1] - bounds[i]:.1f}s" for i in range(len(bounds) - 1)))


if __name__ == "__main__":
    main()
