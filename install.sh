#!/usr/bin/env bash
# 美術 skill 共享包安裝腳本（macOS／Linux；Windows 請用 Git Bash 或 WSL）
#
#   bash install.sh --list              只列出清單，不安裝
#   bash install.sh                     互動：先裝核心，再逐組詢問要不要裝選用的
#   bash install.sh --core              只裝核心
#   bash install.sh --with video,game   核心 + 指定的選用組（組名見 --list）
#   bash install.sh --all               核心 + 全部選用
#   bash install.sh --dry-run ...       只顯示會做什麼，不實際安裝
#   bash install.sh --with-rmbg ...     同時下載去背模型（約 168 MB）
#   bash install.sh --yes ...           不再逐項詢問（不含下載模型，模型要加 --with-rmbg）
#
# 第三方 skill 都是從作者原本的 GitHub 倉庫用 `npx skills` 安裝，本包不轉載它們的內容。
# 另外會把本包附的 art-director（生圖與後製流程）複製到 ~/.claude/skills/。

KIT="$(cd "$(dirname "$0")" && pwd)"
MANIFEST="$KIT/manifest.tsv"
DEST="$HOME/.claude/skills"
MODEL_DIR="$HOME/.cache/imgtool"
MODEL_URL="https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net.onnx"
MODEL_SIZE=175997641
MODEL_MD5="60024c5c889badc19c04ad937298a77b"

LIST=0; DRY=0; YES=0; ALL=0; CORE_ONLY=0; WITH=""; RMBG=0
while [ $# -gt 0 ]; do
  case "$1" in
    --list) LIST=1;; --dry-run) DRY=1;; --yes|-y) YES=1;; --all) ALL=1;;
    --core) CORE_ONLY=1;; --with) shift; WITH="$1";; --with-rmbg) RMBG=1;;
    -h|--help) sed -n '2,15p' "$0"; exit 0;;
    *) echo "不認得的選項：$1（用 -h 看說明）"; exit 2;;
  esac
  shift
done

label() {
  case "$1" in
    design) echo "視覺設計與 UI";; brand) echo "品牌與標誌";; illustration) echo "插圖與海報";;
    video) echo "影片";; webqa) echo "網頁品質與整修";; diagrams) echo "圖表與架構圖";;
    game) echo "遊戲美術";; misc) echo "其他設計";; *) echo "$1";;
  esac
}

rows() { grep -v '^#' "$MANIFEST" | grep -v '^[[:space:]]*$'; }

echo "美術 Skill 共享包 $(cat "$KIT/VERSION" 2>/dev/null)（開發中，尚未是最終版）｜作者 Benny Lin｜僅限個人使用，不得複製或轉散布"
echo "遇到問題請聯絡 benny940718@gmail.com"
echo

if [ "$LIST" = 1 ]; then
  printf '%-5s %-14s %-28s %s\n' 層級 組別 skill 用途
  rows | while IFS=$'\t' read -r tier group ldir skill repo flags purpose; do
    printf '%-5s %-14s %-28s %s\n' "$tier" "$group" "$ldir" "$purpose"
  done
  echo
  echo "另附（本包自帶）：art-director — 美術總監流程、Cloudflare 多模型生圖與編輯、圖片後製（去背／裁切／合成／拼貼）"
  exit 0
fi

say() { printf '%s\n' "$*"; }
ask() { # ask "問題" -> 0 為是
  [ "$YES" = 1 ] && return 0
  [ -t 0 ] || return 1
  read -r -p "$1 [y/N] " a; case "$a" in y|Y|yes) return 0;; *) return 1;; esac
}

say "=== 1. 環境檢查 ==="
MISSING=0
command -v node >/dev/null 2>&1 && say "  node  $(node -v)" || { say "  ✗ 找不到 node（需要 Node.js 18 以上，https://nodejs.org）"; MISSING=1; }
command -v npx  >/dev/null 2>&1 && say "  npx   OK" || { say "  ✗ 找不到 npx（隨 Node.js 安裝）"; MISSING=1; }
command -v git  >/dev/null 2>&1 && say "  git   OK" || { say "  ✗ 找不到 git（npx skills 需要用它下載）"; MISSING=1; }
PY="$(command -v python3 || command -v python)"
[ -n "$PY" ] && say "  python $("$PY" -V 2>&1 | awk '{print $2}')" || { say "  ✗ 找不到 python3（art-director 的生圖與後製腳本需要）"; MISSING=1; }
command -v ffmpeg >/dev/null 2>&1 && say "  ffmpeg OK（做影片鏡頭用）" || say "  - 沒有 ffmpeg（只有做影片才需要：macOS brew install ffmpeg）"
if [ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ] || command -v google-chrome >/dev/null 2>&1; then
  say "  Chrome OK（HTML 轉圖用）"; else say "  - 沒有 Chrome（用 HTML 排版轉圖才需要）"; fi
if [ "$MISSING" = 1 ] && [ "$DRY" = 0 ]; then say "請先補齊上面標 ✗ 的項目再執行。"; exit 1; fi
say

# 選擇要裝的選用組
SEL=" "
if [ "$CORE_ONLY" = 0 ]; then
  for g in video webqa diagrams game misc; do
    take=0
    if [ "$ALL" = 1 ]; then take=1
    elif [ -n "$WITH" ] && echo ",$WITH," | grep -q ",$g,"; then take=1
    elif [ -z "$WITH" ] && [ "$ALL" = 0 ] && [ "$YES" = 0 ] && [ -t 0 ]; then
      names="$(rows | awk -F'\t' -v g="$g" '$2==g{printf "%s ", $3}')"
      say "選用組「$(label $g)」：$names"
      ask "  要安裝這一組嗎？" && take=1
    fi
    [ "$take" = 1 ] && SEL="$SEL$g "
  done
fi

say "=== 2. 安裝 skill（來源：各作者的 GitHub 倉庫）==="
OK=0; SKIP=0; FAIL=0; FAILED=""
ROWS_FILE="$(mktemp)"; LOG_FILE="$(mktemp)"
rows > "$ROWS_FILE"
# 從檔案讀清單（fd 3），npx 另外接 /dev/null，避免它把清單當鍵盤輸入吞掉
while IFS=$'\t' read -r -u 3 tier group ldir skill repo flags purpose; do
  [ "$flags" = "-" ] && flags=""
  if [ "$tier" = "opt" ] && [ "${SEL#* $group }" = "$SEL" ]; then continue; fi
  if [ -d "$DEST/$ldir" ]; then echo "  略過 $ldir（已安裝）"; SKIP=$((SKIP+1)); continue; fi
  cmd="npx --yes skills add $repo --skill \"$skill\" $flags -g -a claude-code -y"
  if [ "$DRY" = 1 ]; then echo "  [dry-run] $cmd"; continue; fi
  echo "  安裝 $ldir  ←  $repo"
  if ( cd "$HOME" && eval "$cmd" ) </dev/null >"$LOG_FILE" 2>&1 && [ -d "$DEST/$ldir" ]; then
    echo "    OK"; OK=$((OK+1))
  else
    echo "    ✗ 失敗，日誌最後幾行："; tail -5 "$LOG_FILE" | sed 's/^/      /'
    FAIL=$((FAIL+1)); FAILED="$FAILED $ldir"
  fi
done 3< "$ROWS_FILE"
rm -f "$ROWS_FILE" "$LOG_FILE"
if [ "$DRY" = 0 ]; then
  say "  結果：成功 $OK、已安裝略過 $SKIP、失敗 $FAIL${FAILED:+（失敗：$FAILED）}"
  [ "$FAIL" -gt 0 ] && say "  失敗的可以重跑同一個指令，已裝好的會自動略過。"
fi
say

say "=== 3. 安裝 art-director（本包自帶）==="
SRC="$KIT/skills/art-director"
if [ "$DRY" = 1 ]; then
  say "  [dry-run] 複製 $SRC → $DEST/art-director（保留你既有的 notebook.md）"
else
  mkdir -p "$DEST"
  KEEP=""
  if [ -f "$DEST/art-director/notebook.md" ]; then KEEP="$(mktemp)"; cp "$DEST/art-director/notebook.md" "$KEEP"; fi
  mkdir -p "$DEST/art-director"
  cp -R "$SRC/." "$DEST/art-director/"
  [ -n "$KEEP" ] && { cp "$KEEP" "$DEST/art-director/notebook.md"; rm -f "$KEEP"; say "  已更新，並保留你自己的 notebook.md"; } || say "  已安裝"
fi
say

say "=== 4. Python 套件（art-director 的後製工具需要）==="
if [ -n "$PY" ]; then
  if "$PY" -I -c "import PIL, numpy" >/dev/null 2>&1; then say "  Pillow、numpy 已有"; else
    say "  缺少 Pillow／numpy"
    if [ "$DRY" = 1 ]; then say "  [dry-run] $PY -m pip install --user pillow numpy"
    elif ask "  現在用 pip 安裝 pillow numpy？"; then "$PY" -m pip install --user pillow numpy; else say "  略過，之後請自行安裝"; fi
  fi
  if "$PY" -I -c "import onnxruntime" >/dev/null 2>&1; then say "  onnxruntime 已有（去背用）"; else
    say "  去背功能需要 onnxruntime（沒有也能用其他功能）"
    if [ "$DRY" = 1 ]; then say "  [dry-run] $PY -m pip install --user onnxruntime"
    elif ask "  現在用 pip 安裝 onnxruntime？"; then "$PY" -m pip install --user onnxruntime; else say "  略過"; fi
  fi
fi
say

if [ "$RMBG" = 1 ]; then
  say "=== 5. 去背模型 ==="
  say "  檔名：u2net.onnx　來源：$MODEL_URL　大小：約 168 MB（$MODEL_SIZE bytes）　授權：Apache-2.0"
  if [ -f "$MODEL_DIR/u2net.onnx" ]; then say "  已存在，略過"
  elif [ "$DRY" = 1 ]; then say "  [dry-run] 下載到 $MODEL_DIR/u2net.onnx 並驗證大小與 MD5"
  else
    mkdir -p "$MODEL_DIR"
    if curl -fL -o "$MODEL_DIR/u2net.onnx.part" "$MODEL_URL"; then
      got="$(wc -c < "$MODEL_DIR/u2net.onnx.part" | tr -d ' ')"
      if command -v md5sum >/dev/null 2>&1; then sum="$(md5sum "$MODEL_DIR/u2net.onnx.part" | cut -d' ' -f1)"; else sum="$(md5 -q "$MODEL_DIR/u2net.onnx.part")"; fi
      if [ "$got" = "$MODEL_SIZE" ] && [ "$sum" = "$MODEL_MD5" ]; then mv "$MODEL_DIR/u2net.onnx.part" "$MODEL_DIR/u2net.onnx"; say "  下載完成，大小與 MD5 驗證通過"
      else rm -f "$MODEL_DIR/u2net.onnx.part"; say "  ✗ 大小或 MD5 不符，已刪除，不使用這個檔案"; fi
    else say "  ✗ 下載失敗"; fi
  fi
  say
else
  say "（去背模型沒有下載。需要去背時再執行：bash install.sh --with-rmbg）"; say
fi

cat <<EOF
=== 完成。接下來 ===
  1. 重新開啟 Claude Code，新的 skill 才會載入。
  2. 設定生圖憑證（免費 Cloudflare 帳號）：
       bash ~/.claude/skills/art-director/scripts/setup-cloudflare.sh
  3. 想讓 Claude 看到設計任務就自動用這些 skill：把 CLAUDE-snippet.md 的內容
     貼進 ~/.claude/CLAUDE.md。
  4. 其他說明（Canva 連接器、注意事項）見 README.md。
EOF
