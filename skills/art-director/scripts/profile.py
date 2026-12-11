#!/usr/bin/env python3
"""art-director 的資源自檢與美術分工媒合。只用標準函式庫。

  python3 profile.py scan                      偵測這台電腦的工具、skill、金鑰（只記有沒有，不記內容）、顯卡
  python3 profile.py agent set --host claude-code image_generation=no vision=yes canva_connector=yes
  python3 profile.py agent show
  python3 profile.py plan --type website|deck|video|poster|brand|generic --host claude-code
  python3 profile.py log "文字" [--kind match|lesson|setup]   寫一筆成長紀錄
  python3 profile.py show                      顯示目前資料與最近的成長紀錄

資料存在 ~/.config/art-kit/profile/（可用環境變數 ART_KIT_PROFILE_DIR 改位置），不在 skill 資料夾裡，
所以 skill 自動更新不會覆蓋它。規則檔 resources.json 在這支腳本旁邊，會隨 skill 更新。
宿主 AI 自帶的能力（生圖、看圖、影片、Canva 這類連接器）腳本看不到，要由 AI 自己回報（agent set）。
"""
# Windows：預設編碼不是 UTF-8 時（例如繁中 Windows 的 cp950），改用 UTF-8 模式重跑一次，避免中文亂碼或讀檔失敗
import os as _os, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode and not _os.environ.get("PYTHONUTF8"):
    import subprocess as _sp
    _os.environ["PYTHONUTF8"] = "1"
    raise SystemExit(_sp.call([_sys.executable] + _sys.argv))
import argparse, hashlib, importlib.util, json, os, platform, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "resources.json")
PDIR = os.environ.get("ART_KIT_PROFILE_DIR") or os.path.expanduser("~/.config/art-kit/profile")
SKILL_DIRS = ["~/.agents/skills", "~/.claude/skills", "~/.codex/skills", "~/.cursor/skills", "~/.gemini/skills"]
STALE_DAYS = 7


_RULES = None


def rules():
    global _RULES
    if _RULES is None:
        _RULES = _load_rules()
    return _RULES


def _load_rules():
    """內建規則（隨 skill 更新）＋ 成長區裡的 resources.local.json（使用者自己的，更新不會覆蓋，疊在上面）。"""
    R = json.load(open(RULES_PATH, encoding="utf8"))
    try:
        L = json.load(open(os.path.join(PDIR, "resources.local.json"), encoding="utf8"))
    except FileNotFoundError:
        return R
    except Exception as e:
        print(f"⚠ resources.local.json 讀不進來，已忽略：{e}", file=sys.stderr)
        return R
    for k in ("resources", "stages", "project_types", "gaps", "host_family"):
        if isinstance(L.get(k), dict):
            R.setdefault(k, {}).update(L[k])
    if isinstance(L.get("optional_stages"), list):
        R["optional_stages"] = sorted(set(R.get("optional_stages", [])) | set(L["optional_stages"]))
    return R


def pfile(name):
    return os.path.join(PDIR, name)


def load(name, default):
    try:
        return json.load(open(pfile(name), encoding="utf8"))
    except Exception:
        return default


def save(name, data):
    os.makedirs(PDIR, exist_ok=True)
    tmp = pfile(name) + ".tmp"
    json.dump(data, open(tmp, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    os.replace(tmp, pfile(name))


def today():
    return time.strftime("%Y-%m-%d")


# ---------------- 偵測 ----------------
def installed_skills():
    names = set()
    for d in SKILL_DIRS:
        d = os.path.expanduser(d)
        if not os.path.isdir(d):
            continue
        for n in os.listdir(d):
            if os.path.isfile(os.path.join(d, n, "SKILL.md")):
                names.add(n)
    return sorted(names)


def mcp_names():
    out = set()
    def from_json(path, *keys):
        try:
            d = json.load(open(os.path.expanduser(path), encoding="utf8"))
        except Exception:
            return
        def walk(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if k == "mcpServers" and isinstance(v, dict):
                        out.update(v.keys())
                    else:
                        walk(v)
            elif isinstance(x, list):
                for v in x: walk(v)
        walk(d)
    for p in ("~/.claude.json", "~/.claude/settings.json", "~/.cursor/mcp.json", "~/.gemini/settings.json"):
        from_json(p)
    try:
        for line in open(os.path.expanduser("~/.codex/config.toml"), encoding="utf8"):
            line = line.strip()
            if line.startswith("[mcp_servers.") and line.endswith("]"):
                out.add(line[len("[mcp_servers."):-1].strip('"'))
    except Exception:
        pass
    return sorted(out)


def gpu_info():
    try:
        if sys.platform == "darwin":
            r = subprocess.run(["system_profiler", "SPDisplaysDataType", "-json"], capture_output=True, text=True, timeout=20)
            d = json.loads(r.stdout).get("SPDisplaysDataType", [])
            return [x.get("sppci_model") or x.get("_name") for x in d if x]
        if shutil.which("nvidia-smi"):
            r = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True, timeout=15)
            return [l.split(":", 1)[-1].strip() for l in r.stdout.splitlines() if l.strip()]
    except Exception:
        pass
    return []


def check_token(tok, ctx):
    kind, _, val = tok.partition(":")
    if tok == "always":
        return True
    if kind == "cmd":
        return bool(shutil.which(val)) or os.path.exists(os.path.expanduser("~/.local/bin/" + val))
    if kind == "pyimport":
        try:
            return importlib.util.find_spec(val) is not None
        except Exception:
            return False
    if kind == "file":
        return os.path.exists(os.path.expanduser(val))
    if kind == "env":
        return bool(os.environ.get(val))
    if kind == "app":
        return os.path.isdir(f"/Applications/{val}.app") or os.path.isdir(os.path.expanduser(f"~/Applications/{val}.app"))
    if kind == "skill":
        return val in ctx["skills"]
    if kind == "agent":
        return str(ctx["agent"].get(val, "")).lower() in ("yes", "true", "1")
    return False


def available(spec, ctx):
    if isinstance(spec, str):
        return check_token(spec, ctx)
    if "all" in spec:
        return all(available(s, ctx) for s in spec["all"])
    if "any" in spec:
        return any(available(s, ctx) for s in spec["any"])
    return False


def make_ctx(host):
    m = load("machine.json", {})
    agents = load("agent.json", {})
    return {"skills": set(m.get("skills", [])), "agent": agents.get(host, {})}, m, agents


# ---------------- 指令 ----------------
DEFAULT_ASSET_DIRS = ("公司", "LOGO類型", "網頁", "簡報", "背景圖", "圖示")   # 新建素材資料夾時預先建立的第一層分類

ASSET_README_TEMPLATE = """# 通用素材庫

做網站、簡報、影片、提案時共用的視覺與影音素材。可由人工與 AI 共同維護與寫入。

## 分類建議（依情境創立子資料夾）

第一層依情境、主題或類型建立子資料夾，不要把大量檔案直接散放在根目錄，例如：

- `公司/`：公司品牌 LOGO、標準字、色票、識別元素
- `LOGO類型/`：各產品或合作夥伴標誌（向量 `.svg` 或透明底 `.png` 優先）
- `網頁/`：網站常用背景、Hero 情境圖、元件截圖
- `簡報/`：簡報封面、章節底圖、通用圖示
- `背景圖/`：可跨專案重用的純淨背景、材質、紋理
- `圖示/`：通用圖示、示意圖元件

## 使用與維護原則

1. **生成／設計前先來這裡找**：先看對應情境子資料夾有沒有現成素材或風格參考，有的話複製進當前專案使用，不重複生圖。
2. **正式品牌 LOGO 不重畫**：庫裡已有公司或產品 LOGO 時，一律直接取用原檔，不讓生圖模型重繪。
3. **設計完成後沉澱共用素材**：AI 在專案中產出可跨情境重用的通用素材（如去背主體、通用背景、圖示）時，依情境放進對應子資料夾。
4. **去識別化與來源紀錄**：放入庫內的檔案需去除客戶機敏資料；生成或第三方素材建議在該子資料夾附上 `來源.md`（工具、日期、提示詞或授權）；舊版移進 `_舊版/`，不直接覆蓋。
"""


def get_assets_status():
    cfg = load("assets.json", None)
    if not isinstance(cfg, dict):
        return {"configured": False, "enabled": False, "path": None, "exists": False, "categories": []}
    enabled = bool(cfg.get("enabled"))
    raw_path = cfg.get("path")
    if not enabled or not raw_path:
        return {"configured": True, "enabled": False, "path": None, "exists": False, "categories": []}
    p = os.path.expanduser(raw_path)
    exists = os.path.isdir(p)
    cats = []
    if exists:
        cats = sorted(
            d for d in os.listdir(p)
            if not d.startswith(".") and not d.startswith("_") and os.path.isdir(os.path.join(p, d))
        )
    return {"configured": True, "enabled": True, "path": p, "exists": exists, "categories": cats}


def detect_ai_software():
    checks = [
        ("Antigravity.app", "app:Antigravity"),
        ("agy CLI", "cmd:agy"),
        ("Claude.app", "app:Claude"),
        ("claude CLI", "cmd:claude"),
        ("ChatGPT.app", "app:ChatGPT"),
        ("codex CLI", "cmd:codex"),
        ("gemini CLI", "cmd:gemini"),
        ("gemini-api CLI", "cmd:gemini-api"),
        ("Draw Things.app", "app:Draw Things"),
    ]
    found = [label for label, tok in checks if check_token(tok, {"skills": set(), "agent": {}})]
    if os.path.isdir(os.path.expanduser("~/ComfyUI")) or check_token("cmd:comfy", {}):
        found.append("ComfyUI")
    return found


def cmd_scan(a):
    R = rules()
    creds = {}
    for rid, r in R["resources"].items():
        if r.get("kind") == "api":
            creds[rid] = available(r["detect"], {"skills": set(), "agent": {}}) if r["detect"] != "always" else True
    software = detect_ai_software()
    assets = get_assets_status()
    machine = {
        "scanned_at": time.strftime("%Y-%m-%d %H:%M"), "os": f"{platform.system()} {platform.release()}", "arch": platform.machine(),
        "python": platform.python_version(), "gpu": gpu_info(), "skills": installed_skills(), "mcp": mcp_names(),
        "software": software,
        "assets_library": assets,
        "tools": {t: bool(shutil.which(t) or os.path.exists(os.path.expanduser("~/.local/bin/" + t))) for t in ("ffmpeg", "node", "git", "blender", "bun")},
        "chrome": any(check_token(t, {}) for t in ("app:Google Chrome", "cmd:google-chrome", "cmd:chrome")),
        "pillow_numpy": all(check_token(f"pyimport:{m}", {}) for m in ("PIL", "numpy")),
        "api_credentials_present": creds,
    }
    save("machine.json", machine)
    ctx = {"skills": set(machine["skills"]), "agent": {}}
    print(f"=== 這台電腦的資源（{machine['scanned_at']}）===")
    print(f"系統：{machine['os']} {machine['arch']}　Python {machine['python']}　顯卡：{', '.join(g for g in machine['gpu'] if g) or '未偵測到'}")
    print(f"偵測到的 AI 軟體／CLI：{'、'.join(software) if software else '無'}")
    if not assets["configured"]:
        print("通用素材資料夾：尚未設定（可執行 setup.py 或 profile.py assets 設定）")
    elif not assets["enabled"]:
        print("通用素材資料夾：未啟用（不納入 pipeline）")
    elif assets["exists"]:
        cats = "、".join(assets["categories"]) if assets["categories"] else "尚無子資料夾"
        print(f"通用素材資料夾：{assets['path']}（分類：{cats}）")
    else:
        print(f"通用素材資料夾：{assets['path']}（⚠ 資料夾尚不存在）")
    print("\n不需要宿主 AI 回報就能偵測的資源：")
    for rid, r in R["resources"].items():
        if r["kind"] == "agent" or r["kind"] == "connector":
            continue
        ok = available(r["detect"], ctx)
        print(f"  {'✓' if ok else '-'} {r['name']}" + ("" if ok else f"　（{r.get('setup') or '未安裝'}）"))
    print(f"\n已安裝的 skill：{len(machine['skills'])} 個");
    print(f"設定過的 MCP／連接器名稱（僅名稱）：{', '.join(machine['mcp']) or '無'}")
    print("\n金鑰：只記錄「有沒有」，不會讀取或儲存內容。")
    print("分功能勾選下載／整合：python3 scripts/setup.py --check（或直接執行 python3 scripts/setup.py）")
    _sp = os.path.join(HERE, "setup.py")
    if os.path.exists(_sp):
        _r = subprocess.run([sys.executable, _sp, "--pending", "--brief"], capture_output=True, text=True)
        if _r.stdout.strip():
            print("\n★ " + _r.stdout.strip())
    print("\n下一步：宿主 AI 請如實回報自己內建的能力（腳本看不到）：")
    print("  python3 profile.py agent set --host <antigravity|claude-code|codex|gemini-cli|cursor|other> image_generation=yes|no|unknown vision=yes|no video_generation=yes|no canva_connector=yes|no")


def cmd_agent(a):
    agents = load("agent.json", {})
    if a.sub == "show":
        if not agents:
            print("還沒有任何宿主回報。請宿主 AI 執行：profile.py agent set --host … image_generation=… vision=…"); return
        for h, v in agents.items():
            print(f"[{h}] " + "　".join(f"{k}={x}" for k, x in v.items()))
        return
    host = a.host or "other"
    entry = agents.get(host, {})
    for kv in a.pairs:
        if "=" not in kv:
            sys.exit(f"格式要是 key=value：{kv}")
        k, v = kv.split("=", 1)
        entry[k.strip()] = v.strip()
    entry["reported_at"] = time.strftime("%Y-%m-%d %H:%M")
    agents[host] = entry
    save("agent.json", agents)
    print(f"已記錄 {host} 的能力：" + "　".join(f"{k}={x}" for k, x in entry.items() if k != "reported_at"))
    print("提醒：不確定的請標 unknown，經使用者同意後用一次小呼叫實測，再把結果更新上來。")


def pick(stage, ctx, R, host=None):
    cands = []
    for rid, r in R["resources"].items():
        if host == "antigravity" and rid == "antigravity-image":
            continue
        s = r.get("serves", {}).get(stage)
        if not s or not available(r["detect"], ctx):
            continue
        pref = s["pref"] - (3 if str(r.get("adapter", "")).startswith("本包尚無") else 0)
        cands.append((pref, rid, r, s))
    cands.sort(key=lambda x: -x[0])
    return cands


def family_of(r, host, R):
    return R["host_family"].get(host, "unknown") if r.get("family") == "host" else r.get("family")


def cmd_plan(a):
    R = rules()
    if not os.path.exists(pfile("machine.json")):
        print("（第一次使用，先自動掃描這台電腦…）\n"); cmd_scan(argparse.Namespace())
        print("\n" + "-" * 50 + "\n")
    ctx, machine, agents = make_ctx(a.host)
    age = None
    try: age = (time.time() - time.mktime(time.strptime(machine.get("scanned_at", ""), "%Y-%m-%d %H:%M"))) / 86400
    except Exception: pass
    if age is not None and age > STALE_DAYS:
        print(f"⚠ 掃描結果已是 {age:.0f} 天前的，環境可能變了，建議先執行 profile.py scan。\n")
    host_known = a.host in agents
    if not host_known:
        print(f"⚠ 宿主 {a.host} 還沒回報過內建能力，下面只依電腦上的資源媒合。請先執行 agent set 如實回報，再重新 plan。\n")
    stages = R["project_types"][a.type]
    plan, gaps = {}, []
    cross_hint = None
    nongen_fallback = {}
    gen_family = None
    for st in stages:
        cands = pick(st, ctx, R, a.host)
        if st in ("raster", "edit", "videogen") and not any(c[3].get("generative", True) for c in cands):
            nongen = [R["resources"][c[1]]["name"] for c in cands]
            gaps.append(st); plan[st] = None; nongen_fallback[st] = nongen; continue
        if not cands:
            gaps.append(st); plan[st] = None; continue
        primary = cands[0]
        finals = [c for c in cands if c[3].get("role") == "final"]
        if primary[3].get("role") != "final" and finals:   # 有真正定稿等級的資源就由它負責定稿
            primary = finals[0]
        draft = None
        if primary[3].get("role") != "draft":   # 草稿與批次交給便宜的（標為 draft 的）資源
            draft = next((c for c in cands if c[3].get("role") == "draft" and c[1] != primary[1]), None)
        if st == "review":
            gen = plan.get("raster", {}).get("primary_family") if plan.get("raster") else None
            diff = [c for c in cands if gen and family_of(c[2], a.host, R) != gen]
            ready = [c for c in diff if not str(c[2].get("adapter", "")).startswith("本包尚無")]
            if ready:
                primary = ready[0]
            elif diff:
                cross_hint = R["resources"][diff[0][1]]["name"]
        plan[st] = {"primary": primary[1], "primary_family": family_of(primary[2], a.host, R),
                    "draft": draft[1] if draft else None, "rest": [c[1] for c in cands if c[1] not in (primary[1], draft[1] if draft else None)]}
    print(f"=== {a.type} 專案的美術分工（宿主：{a.host}）===")
    for st in stages:
        p = plan[st]
        label = R["stages"][st] + ("（選用）" if st in R["optional_stages"] and "選用" not in R["stages"][st] else "")
        if not p:
            print(f"- {label}\n    ✗ 沒有可用的{'生圖' if st in nongen_fallback else ''}資源 → {R['gaps'][st]}")
            if st in nongen_fallback: print("    非生成的備案：" + "、".join(nongen_fallback[st]))
            continue
        r = R["resources"][p["primary"]]; s = r["serves"][st]
        line = f"- {label}\n    負責：{r['name']}" + (f"（{s['note']}）" if s.get("note") else "")
        if p["draft"]:
            d = R["resources"][p["draft"]]; line += f"\n    草稿與批次：{d['name']}"
        if p["rest"]:
            line += "\n    備案：" + "、".join(R["resources"][x]["name"] for x in p["rest"][:3])
        if str(r.get("adapter", "")).startswith("本包尚無"):
            line += "\n    ⚠ 本包沒有這個服務的轉接器，需要自行呼叫它的 API"
        print(line)
    rs = plan.get("review"); rg = plan.get("raster")
    assets = get_assets_status()
    if rg or assets["enabled"]:
        print("\n=== 多資源整合 Pipeline 分工（不單押單一模型）===")
        step_no = 1
        if assets["enabled"]:
            if assets["exists"]:
                cats = "、".join(assets["categories"]) if assets["categories"] else "依情境自建子資料夾"
                print(f"  0. 通用素材庫參考與沉澱：{assets['path']}（現有分類：{cats}）— 先查庫裡有無可複用素材，完成後把通用新品存回對應子資料夾")
            else:
                print(f"  0. 通用素材庫（尚未建立資料夾）：{assets['path']} — 可執行 `profile.py assets set --path \"{assets['path']}\" --create` 建立")
        if rg:
            gen_chain = [rg["primary"]]
            if rg["draft"]:
                gen_chain.append(rg["draft"])
            for x in rg["rest"]:
                if R["resources"][x].get("serves", {}).get("raster", {}).get("generative", True):
                    gen_chain.append(x)
            if rg["draft"]:
                print(f"  {step_no}. 構圖探索／批次草稿：{R['resources'][rg['draft']]['name']}（{R['resources'][rg['draft']]['adapter']}）"); step_no += 1
                print(f"  {step_no}. 主視覺定稿：{R['resources'][rg['primary']]['name']}（{R['resources'][rg['primary']]['adapter']}）"); step_no += 1
            else:
                print(f"  {step_no}. 構圖與定稿：{R['resources'][rg['primary']]['name']}（{R['resources'][rg['primary']]['adapter']}）"); step_no += 1
            fb = [R["resources"][x]["name"] for x in gen_chain if x not in (rg["primary"], rg["draft"])]
            if fb:
                print(f"  {step_no}. 畫風互補／額度備援：{' → '.join(fb)}"); step_no += 1
            if plan.get("edit"):
                ed = plan["edit"]
                print(f"  {step_no}. 局部改圖（--ref）：{R['resources'][ed['primary']]['name']}"); step_no += 1
            if rs:
                print(f"  {step_no}. 看圖審稿：{R['resources'][rs['primary']]['name']}")
    if not assets["configured"]:
        print("\nℹ 尚未設定是否有「通用素材資料夾」：可執行 `python3 scripts/setup.py` 或 `profile.py assets` 設定（若不用可設為 disable）。")
    if rs and rg:
        if rs["primary_family"] == rg["primary_family"] and rs["primary_family"] not in ("local", "unknown"):
            print("\n⚠ 生圖與審稿都來自同一家（" + str(rs["primary_family"]) + "），容易有同樣的盲點：審稿要逐項對照清單，不要只說「看起來不錯」。")
        elif rs["primary_family"] != rg["primary_family"]:
            print("\n✓ 生圖與審稿來自不同家，可以交叉檢查。")
        if cross_hint and rs["primary_family"] == rg["primary_family"]:
            print(f"  想要交叉審稿：可以自己接 {cross_hint} 的 API（本包尚無轉接器），讓審稿與生圖不同家。")
    def skill_of(r):
        spec = r["detect"]
        toks = [spec] if isinstance(spec, str) else (spec.get("all") or spec.get("any") or [])
        return next((t.split(":", 1)[1] for t in toks if t.startswith("skill:")), None)
    used = sorted({skill_of(R["resources"][p["primary"]]) for p in plan.values() if p and R["resources"][p["primary"]]["kind"] == "skill"} - {None})
    also = sorted({skill_of(R["resources"][x]) for p in plan.values() if p for x in p["rest"] if R["resources"][x]["kind"] == "skill"} - {None} - set(used))
    if used: print("\n建議先載入的 skill：" + "、".join(used))
    if also: print(("也可搭配的 skill：" if used else "\n可搭配的 skill：") + "、".join(also))
    if gaps:
        print("\n缺口：" + "、".join(R["stages"][g].split("（")[0] for g in gaps) + "。上面每一項都附了怎麼補，或可以走非生成路線。")
    print("\n若要新增或勾選整合其他 AI 生圖／去背模型／ffmpeg，執行：python3 scripts/setup.py --check")
    # 媒合結果存進成長區；有變動才記一筆
    sig = {st: [p["primary"], p["draft"]] if p else None for st, p in plan.items()}
    match = load("matching.json", {})
    prev = match.get(a.host, {}).get(a.type, {}).get("signature")
    if a.save and prev != sig:
        match.setdefault(a.host, {})[a.type] = {"signature": sig, "saved_at": time.strftime("%Y-%m-%d %H:%M")}
        save("matching.json", match)
        brief = "；".join(f"{st}={'/'.join(x for x in (v[0], v[1]) if x)}" if v else f"{st}=缺" for st, v in sig.items())
        append_growth(f"[match] 宿主 {a.host}、{a.type}：{brief}")
        print("\n（已把這次媒合存進成長區 " + pfile("matching.json") + "）")
    elif a.save:
        print("\n（媒合結果與上次相同，沒有新增紀錄）")


def append_growth(text, kind=None):
    os.makedirs(PDIR, exist_ok=True)
    new = not os.path.exists(pfile("growth.md"))
    with open(pfile("growth.md"), "a", encoding="utf8") as f:
        if new:
            f.write("# 美術工作流成長紀錄（只存在這台電腦，skill 更新不會覆蓋）\n\n格式：- [日期] [類型] 內容\n\n")
        f.write(f"- [{today()}] {text}\n")


def cmd_log(a):
    text = a.text if not a.kind else f"[{a.kind}] {a.text}"
    append_growth(text)
    print("已記錄到 " + pfile("growth.md"))


def cmd_assets(a):
    if a.sub == "show":
        st = get_assets_status()
        if not st["configured"]:
            print("通用素材資料夾：尚未設定（執行 setup.py 或 profile.py assets set --path <路徑> / assets disable）")
            return
        if not st["enabled"]:
            print("通用素材資料夾：已停用（不納入 pipeline）")
            return
        print(f"通用素材資料夾：已啟用 → {st['path']}")
        print(f"資料夾存在：{'是' if st['exists'] else '否'}")
        if st["exists"]:
            print("現有情境分類子資料夾：" + ("、".join(st["categories"]) if st["categories"] else "尚無"))
        return
    if a.sub == "disable":
        save("assets.json", {"enabled": False, "path": None, "updated_at": time.strftime("%Y-%m-%d %H:%M")})
        append_growth("[setup] 停用通用素材資料夾（不納入 pipeline）")
        print("已設為停用通用素材資料夾（不納入 pipeline）。")
        return
    if a.sub == "set":
        p = os.path.abspath(os.path.expanduser(a.path))
        created = False
        if not os.path.isdir(p):
            if a.create:
                os.makedirs(p, exist_ok=True)
                readme = os.path.join(p, "README.md")
                if not os.path.exists(readme):
                    with open(readme, "w", encoding="utf8") as f:
                        f.write(ASSET_README_TEMPLATE)
                for d in DEFAULT_ASSET_DIRS:
                    os.makedirs(os.path.join(p, d), exist_ok=True)
                created = True
            else:
                print(f"⚠ 路徑尚不存在：{p}（若確定要建立資料夾與初始 README.md，請加 --create）")
        save("assets.json", {"enabled": True, "path": p, "updated_at": time.strftime("%Y-%m-%d %H:%M")})
        append_growth(f"[setup] 設定通用素材資料夾：{p}" + ("（新建）" if created else ""))
        print(f"已設定通用素材資料夾：{p}" + ("（已建立資料夾、六個分類子資料夾與初始 README.md）" if created else ""))


def cmd_show(a):
    print(f"成長區位置：{PDIR}")
    m = load("machine.json", {})
    print(f"最近掃描：{m.get('scanned_at', '從未')}　已安裝 skill {len(m.get('skills', []))} 個")
    st = get_assets_status()
    if not st["configured"]:
        print("通用素材資料夾：尚未設定")
    elif not st["enabled"]:
        print("通用素材資料夾：未啟用（不納入 pipeline）")
    else:
        cats = "、".join(st["categories"]) if st["categories"] else "尚無子資料夾"
        print(f"通用素材資料夾：{st['path']}（{'存在：' + cats if st['exists'] else '⚠ 尚不存在'}）")
    for h, v in load("agent.json", {}).items():
        print(f"宿主 {h}：" + "　".join(f"{k}={x}" for k, x in v.items() if k != "reported_at") + f"（{v.get('reported_at')}）")
    for h, d in load("matching.json", {}).items():
        print(f"已存的媒合：{h} → {', '.join(d.keys())}")
    if os.path.exists(pfile("growth.md")):
        lines = [l for l in open(pfile("growth.md"), encoding="utf8") if l.startswith("- [")]
        print(f"\n成長紀錄（最近 {min(len(lines), a.n)} 筆）：")
        for l in lines[-a.n:]: print("  " + l.rstrip())
    else:
        print("\n還沒有成長紀錄。")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("scan").set_defaults(fn=cmd_scan)
    g = sp.add_parser("agent"); gs = g.add_subparsers(dest="sub", required=True)
    g1 = gs.add_parser("set"); g1.add_argument("--host", default="other"); g1.add_argument("pairs", nargs="*")
    gs.add_parser("show"); g.set_defaults(fn=cmd_agent)
    ax = sp.add_parser("assets"); axs = ax.add_subparsers(dest="sub", required=True)
    ax1 = axs.add_parser("set"); ax1.add_argument("--path", required=True); ax1.add_argument("--create", action="store_true")
    axs.add_parser("disable"); axs.add_parser("show"); ax.set_defaults(fn=cmd_assets)
    p = sp.add_parser("plan"); p.add_argument("--type", default="generic", choices=list(rules()["project_types"]))
    p.add_argument("--host", default="other"); p.add_argument("--no-save", dest="save", action="store_false"); p.set_defaults(fn=cmd_plan)
    l = sp.add_parser("log"); l.add_argument("text"); l.add_argument("--kind", choices=["match", "lesson", "setup"]); l.set_defaults(fn=cmd_log)
    s = sp.add_parser("show"); s.add_argument("-n", type=int, default=15); s.set_defaults(fn=cmd_show)
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
