#!/usr/bin/env bash
# art-director 健檢：確認核心運作的元件都正常，並告訴你缺什麼、怎麼補。
#
#   bash check.sh            完整檢查（會連一次 Cloudflare 驗證憑證，不耗生圖額度）
#   bash check.sh --quick    不連網路
#   bash check.sh --live     另外真的生一張小圖，驗證整條生圖流程（會用掉一點每日額度）
#
# ✓ 正常　- 選用或可忽略　✗ 有問題（會附修正方式）。有 ✗ 時結束碼為 1。

HERE="$(cd "$(dirname "$0")" && pwd)"
QUICK=0; LIVE=0
for a in "$@"; do case "$a" in --quick) QUICK=1;; --live) LIVE=1;; -h|--help) sed -n '2,9p' "$0"; exit 0;; esac; done
PASS=0; WARN=0; FAIL=0
ok()   { printf '  ✓ %s\n' "$*"; PASS=$((PASS+1)); }
warn() { printf '  - %s\n' "$*"; WARN=$((WARN+1)); }
bad()  { printf '  ✗ %s\n' "$*"; FAIL=$((FAIL+1)); }

PY=""
for c in python3 python; do
  command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)' >/dev/null 2>&1 && { PY="$c"; break; }
done

echo "=== 核心運作的元件 ==="
if [ -n "$PY" ]; then ok "Python $("$PY" -V 2>&1 | awk '{print $2}')（生圖與後製腳本要用，必要）"
else bad "找不到 Python 3.8 以上（必要）→ macOS：xcode-select --install；Windows：winget install Python.Python.3.12"; fi
if [ -n "$PY" ] && "$PY" -c "import PIL, numpy" >/dev/null 2>&1; then
  ok "Pillow $("$PY" -c 'import PIL;print(PIL.__version__)')、numpy $("$PY" -c 'import numpy;print(numpy.__version__)')（後製工具，必要）"
else bad "缺少 Pillow／numpy（必要）→ ${PY:-python3} -m pip install --user pillow numpy"; fi
command -v git >/dev/null 2>&1 && ok "git（只在安裝或更新 skill 時需要）" || warn "沒有 git：不影響使用，但無法安裝或更新 skill"
if command -v node >/dev/null 2>&1 && command -v npx >/dev/null 2>&1; then ok "Node.js $(node -v)（只用於 npx 安裝或更新第三方 skill，art-director 本身不需要）"
else warn "沒有 Node.js：沒關係，art-director 照常運作；只是不能用 npx 安裝或更新第三方 skill"; fi
if [ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ] || command -v google-chrome >/dev/null 2>&1 || command -v chrome >/dev/null 2>&1; then ok "Chrome（HTML 排版轉圖用，選用）"
else warn "沒有 Chrome：只有用 HTML 排版轉圖時才需要"; fi
command -v ffmpeg >/dev/null 2>&1 && ok "ffmpeg（做影片鏡頭用，選用）" || warn "沒有 ffmpeg：只有做影片才需要"
MODEL="$HOME/.cache/imgtool/u2net.onnx"
if [ -f "$MODEL" ] && [ -n "$PY" ] && "$PY" -c "import onnxruntime" >/dev/null 2>&1; then ok "去背模型與 onnxruntime（選用）"
elif [ -f "$MODEL" ]; then warn "有去背模型但缺 onnxruntime → $PY -m pip install --user onnxruntime"
else warn "沒有去背模型（選用；要去除任意背景才需要，安裝時勾選「去背模型」）"; fi

echo; echo "=== skill 安裝位置 ==="
ROOTS=".agents/skills .claude/skills .gemini/config/skills .codeium/windsurf/skills .kiro/skills .trae/skills .qwen/skills"
AD=""
for r in $ROOTS; do
  d="$HOME/$r/art-director"
  [ -f "$d/SKILL.md" ] && { AD="$(cd "$d" && pwd)"; break; }
done
[ -n "$AD" ] || { [ -f "$HERE/../SKILL.md" ] && AD="$(cd "$HERE/.." && pwd)"; }
if [ -n "$AD" ] && [ -f "$AD/scripts/gen.py" ] && [ -f "$AD/scripts/imgtool.py" ]; then ok "art-director 在 $AD"
else bad "找不到完整的 art-director → 重新執行共享包的 bash install.sh --core"; fi
N=0; for r in $ROOTS; do for d in "$HOME/$r"/*; do
  [ -f "$d/SKILL.md" ] && case "$(basename "$d")" in art-director) ;; *) N=$((N+1));; esac
done; done
ok "另外已安裝的 skill 資料夾：約 $N 個（含連結，重複計算）"

echo; echo "=== 腳本自我測試（本機，不耗額度）==="
if [ -n "$PY" ] && "$PY" -c "import PIL, numpy" >/dev/null 2>&1 && [ -n "$AD" ]; then
  TMP="$(mktemp -d)"
  "$PY" - "$TMP/t.png" <<'EOF'
import sys
from PIL import Image, ImageDraw
im = Image.new("RGB", (200, 200), "white"); ImageDraw.Draw(im).ellipse((60, 60, 140, 140), fill=(220, 40, 40)); im.save(sys.argv[1])
EOF
  T="$PY $AD/scripts/imgtool.py"
  if $T keyout "$TMP/t.png" "$TMP/k.png" >/dev/null 2>&1 && $T trim "$TMP/k.png" "$TMP/tr.png" >/dev/null 2>&1 \
     && $T crop "$TMP/tr.png" "$TMP/c.png" --square >/dev/null 2>&1 && $T grid "$TMP/g.png" "$TMP/t.png" "$TMP/c.png" --cols 2 --cell 100x100 >/dev/null 2>&1; then
    ok "imgtool 去純色背景、裁邊、裁切、拼貼都正常"
  else bad "imgtool 執行失敗 → 手動執行：$PY $AD/scripts/imgtool.py -h 看錯誤訊息"; fi
  if "$PY" "$AD/scripts/gen.py" --help >/dev/null 2>&1; then ok "gen.py 可以執行"; else bad "gen.py 無法執行"; fi
  if [ -f "$MODEL" ] && "$PY" -c "import onnxruntime" >/dev/null 2>&1; then
    if $T rmbg "$TMP/t.png" "$TMP/r.png" >/dev/null 2>&1; then ok "imgtool 任意背景去背正常"; else bad "去背模型有問題 → 重新執行 bash install.sh --with-rmbg --force"; fi
  fi
  rm -rf "$TMP"
else warn "略過（缺 Python 或 Pillow／numpy，見上面第 1 節）"; fi

echo; echo "=== Cloudflare 生圖憑證 ==="
CF="$HOME/.config/cloudflare-ai"
if [ -f "$CF/account-id" ] && [ -f "$CF/api-token" ]; then
  perm="$(stat -f '%Lp' "$CF/api-token" 2>/dev/null || stat -c '%a' "$CF/api-token" 2>/dev/null)"
  if [ "$perm" = "600" ] || [ -z "$perm" ]; then ok "憑證檔存在，權限正確"; else warn "憑證檔權限是 ${perm}，建議 chmod 600 $CF/api-token"; fi
  if [ "$QUICK" = 1 ]; then warn "（--quick）略過連線驗證"
  elif [ -n "$PY" ] && [ -n "$AD" ]; then
    OUT="$("$PY" "$AD/scripts/gen.py" --list-models 2>&1)"; RC=$?
    if [ "$RC" = 0 ]; then ok "憑證有效，帳號可用 $(printf '%s\n' "$OUT" | grep -c '@cf/') 個生圖模型"
    elif [ "$RC" = 10 ]; then bad "憑證無效 → 重新執行 setup-cloudflare.sh（路徑：$AD/scripts/）"
    else warn "連不上 Cloudflare，無法驗證（網路或公司代理？）"; fi
  fi
  if [ "$LIVE" = 1 ] && [ -n "$PY" ] && [ -n "$AD" ]; then
    LT="$(mktemp -d)"; OUT="$("$PY" "$AD/scripts/gen.py" "a simple red circle on a white background" --model k9 --size 512x512 --out "$LT/live.jpg" 2>&1)"
    if [ -s "$LT/live.jpg" ]; then ok "實際生圖成功（k9，512×512）：整條生圖流程正常"
    elif printf '%s' "$OUT" | grep -q "額度"; then warn "今天的免費額度用完了，無法做生圖測試，明天再試"
    else bad "實際生圖失敗：$(printf '%s' "$OUT" | tail -1 | cut -c1-120)"; fi
    rm -rf "$LT"
  fi
else warn "還沒設定 Cloudflare 憑證（要用生圖才需要）→ bash $HERE/setup-cloudflare.sh"; fi

echo; echo "=== 美術分工與成長區 ==="
PD="${ART_KIT_PROFILE_DIR:-$HOME/.config/art-kit/profile}"
if [ -f "$PD/machine.json" ]; then ok "已做過資源自檢（$(sed -n 's/.*"scanned_at": "\([^"]*\)".*/\1/p' "$PD/machine.json" | head -1)）"
else warn "還沒做資源自檢 → ${PY:-python3} ${AD:-$HERE/..}/scripts/profile.py scan（第一次使用時 AI 也會替你做）"; fi
if [ -f "$PD/agent.json" ]; then ok "宿主 AI 已回報過自己的能力：$(grep -o '^ "[a-z-]*"' "$PD/agent.json" | tr -d ' "' | tr '\n' ' ')"
else warn "宿主 AI 還沒回報過內建能力（腳本看不到，要由 AI 自己回報）"; fi
if [ -f "$PD/matching.json" ]; then ok "已有美術分工媒合紀錄；成長紀錄 $(grep -c '^- \[' "$PD/growth.md" 2>/dev/null || echo 0) 筆（在 skill 資料夾之外，自動更新不會覆蓋）"
else warn "還沒有媒合紀錄（AI 規劃階段執行 profile.py plan 後會產生）"; fi

if [ -n "$PY" ] && [ -f "${AD:-$HERE/..}/scripts/setup.py" ]; then
  PN="$("$PY" "${AD:-$HERE/..}/scripts/setup.py" --pending --brief 2>/dev/null)"
  if [ -n "$PN" ]; then warn "$PN"; else ok "沒有等你決定的整合項目（想再看：bash ~/.config/art-kit/setup）"; fi
fi

echo; echo "=== 自動更新 ==="
UCFG="$HOME/.config/art-kit/config"; UM="$(sed -n 's/^AUTO=//p' "$UCFG" 2>/dev/null | head -1)"
if [ -f "$HERE/update.sh" ]; then
  case "$UM" in
    all) ok "自動更新：全部（本包＋第三方 skill），每天最多檢查一次";;
    kit) ok "自動更新：只更新本包";;
    notify) ok "自動更新：只提醒，不自動更新";;
    off) warn "自動更新已關閉 → 手動更新：bash $HERE/update.sh";;
    *) warn "還沒設定自動更新 → bash $HERE/update.sh --config all（或 kit、notify、off）";;
  esac
else warn "找不到 update.sh（舊版安裝）→ 重新執行共享包的 bash install.sh --core"; fi

echo; echo "=== 結果：✓ ${PASS}　- ${WARN}　✗ $FAIL ==="
[ "$FAIL" -gt 0 ] && { echo "有 ✗ 的項目請先處理（上面都附了修正方式）。"; exit 1; }
echo "必要的元件都正常。標 - 的是選用或可忽略的。"; exit 0
