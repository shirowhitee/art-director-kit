#!/usr/bin/env bash
# 美術 Skill 共享包 安裝腳本（macOS／Linux；Windows 請用 install.ps1，或在 Git Bash 執行本檔）
#
#   bash install.sh --web           開啟瀏覽器安裝頁（勾選、安裝、看結果，建議；Windows 請用 .\install.cmd）
#   bash install.sh                 互動模式：檢查元件 → 選擇 AI 工具 → 勾選要裝的 skill → 確認下載清單 → 安裝 → 自我檢查
#   bash install.sh --list          只列出清單，不安裝
#   bash install.sh --check         只做健檢（元件、skill、腳本、Cloudflare 憑證）；加 --quick 不連網、--live 真的生一張圖
#   bash install.sh --core          不詢問，只裝核心（art-director + 美術與品牌）
#   bash install.sh --with ppt,web  核心 + 指定的組（組名見 --list）
#   bash install.sh --all           核心 + 全部
#   bash install.sh --skills a,b    只裝指定的第三方 skill（名稱見 --list；none＝只裝 art-director）
#   bash install.sh --agents claude-code,codex   指定要裝進哪些 AI 工具（預設：偵測到的）
#   bash install.sh --detect-agents 列出這台電腦偵測到的 AI 工具（不安裝）
#   bash install.sh --light         不使用 Node.js：用 git 直接下載 skill（只支援 Claude Code、Codex、Cursor）
#   bash install.sh --npx           使用 npx skills 安裝（需要 Node.js；支援約 70 種 AI 工具）
#   bash install.sh --with-rmbg     同時下載去背模型（約 168 MB）
#   bash install.sh --auto-update all   設定自動更新：all（本包＋第三方）、kit（只有本包）、notify（只提醒）、off（關閉）
#   bash install.sh --force         已安裝的也重裝
#   bash install.sh --dry-run ...   只顯示會做什麼，不實際執行
#   bash install.sh --yes ...       遇到詢問一律同意（能用輕量方式就不下載 Node.js；但用 --agents 指定了需要 Node.js 的工具時會下載它；去背模型需另加 --with-rmbg）
#
# 第三方 skill 都是從作者原本的 GitHub 倉庫安裝，本包不轉載它們的內容。
# 本包自帶的 art-director（生圖與後製流程）會一併安裝到你選的 AI 工具。

KIT="$(cd "$(dirname "$0")" && pwd)"
MANIFEST="$KIT/manifest.tsv"
CHECK_SH="$KIT/skills/art-director/scripts/check.sh"
VERSION="$(cat "$KIT/VERSION" 2>/dev/null)"
MODEL_DIR="$HOME/.cache/imgtool"
MODEL_URL="https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net.onnx"
MODEL_SIZE=175997641
MODEL_MD5="60024c5c889badc19c04ad937298a77b"
NODE_BASE="https://nodejs.org/dist/latest-v24.x"
LIGHT_AGENTS="claude-code codex cursor"   # 輕量方式（不用 Node）支援的 AI 工具，已實測

DETECT=0; LIST=0; DRY=0; YES=0; ALL=0; CORE_ONLY=0; WITH=""; RMBG=0; FORCE=0; AGENTS_ARG=""; MODE_ARG=""; CHECK=0; CHECK_ARGS=""; AUTO_ARG=""; FALLBACK=0; WEB=0; SKILLS_ARG=""
ORIG_ARGS=("$@")
while [ $# -gt 0 ]; do
  case "$1" in
    --list) LIST=1;; --dry-run) DRY=1;; --yes|-y) YES=1;; --all) ALL=1;;
    --core) CORE_ONLY=1;; --detect-agents) DETECT=1;; --with) shift; WITH="$1";; --with-rmbg) RMBG=1;;
    --web) WEB=1;; --skills) shift; SKILLS_ARG="$1";;
    --force) FORCE=1;; --agents) shift; AGENTS_ARG="$1";;
    --light) MODE_ARG=light;; --npx) MODE_ARG=npx;; --auto-update) shift; AUTO_ARG="$1";;
    --check) CHECK=1;; --quick|--live) CHECK_ARGS="$CHECK_ARGS $1";;
    -h|--help) sed -n '2,27p' "$0"; exit 0;;
    *) echo "不認得的選項：$1（用 -h 看說明）"; exit 2;;
  esac
  shift
done

case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) WIN=1;; *) WIN=0;; esac
say() { printf '%s\n' "$*"; }
is_tty() { [ "${ART_KIT_INTERACTIVE:-0}" = 1 ] || [ -t 0 ]; }
ask() { # ask "問題" → 0 為是（預設否）
  [ "$YES" = 1 ] && return 0
  is_tty || return 1
  read -r -p "$1 [y/N] " a; case "$a" in y|Y|yes|YES) return 0;; *) return 1;; esac
}
ask_yes() { # ask_yes "問題" → 0 為是（預設是，按 Enter 就同意）
  [ "$YES" = 1 ] && return 0
  is_tty || return 0
  read -r -p "$1 [Y/n] " a; case "$a" in n|N|no|NO) return 1;; *) return 0;; esac
}
lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }
label() {
  case "$1" in
    art) echo "美術與品牌";; ppt) echo "簡報（PPT）";; web) echo "網站設計";; motion) echo "動態設計";; video) echo "影片";;
    diagrams) echo "圖表與架構圖";; game) echo "遊戲美術";; 3d) echo "3D 與遊戲素材";; misc) echo "其他設計";; *) echo "$1";;
  esac
}
# ---------- AI 工具定義與偵測 ----------
# 格式：agent 名稱|顯示名稱|指令（空白分隔）|macOS 應用程式|家目錄下的資料夾|它自己的全域 skill 資料夾（空白＝直接讀 ~/.agents/skills）
# 任一指令、應用程式或資料夾存在就算偵測到。gemini-cli 只看指令：~/.gemini 常常是 Antigravity 建的。
AGENT_DEFS="claude-code|Claude Code|claude||.claude|.claude/skills
codex|OpenAI Codex|codex|Codex|.codex|
cursor|Cursor|cursor|Cursor|.cursor|
antigravity|Antigravity|agy|Antigravity|.gemini/antigravity .gemini/antigravity-cli|.gemini/config/skills
gemini-cli|Gemini CLI|gemini|||
github-copilot|GitHub Copilot|copilot||.copilot|
windsurf|Windsurf|windsurf|Windsurf|.codeium/windsurf|.codeium/windsurf/skills
opencode|opencode|opencode||.config/opencode|
cline|Cline|cline||.cline|
kiro-cli|Kiro|kiro-cli|Kiro|.kiro|.kiro/skills
trae|Trae|trae|Trae|.trae|.trae/skills
qwen-code|Qwen Code|qwen||.qwen|.qwen/skills"
is_light_agent() { case " $LIGHT_AGENTS " in *" $1 "*) return 0;; *) return 1;; esac; }
agent_evidence() { # agent_evidence "指令" "應用程式" "資料夾" → 印出偵測到的依據（沒偵測到就印空）
  local x out=""
  for x in $1; do { command -v "$x" >/dev/null 2>&1 || [ -x "$HOME/.local/bin/$x" ]; } && out="${out}、指令 $x"; done
  [ -n "$2" ] && { [ -d "/Applications/$2.app" ] || [ -d "$HOME/Applications/$2.app" ]; } && out="${out}、應用程式 ${2}"
  if [ "$WIN" = 1 ] && [ -n "$2" ] && [ -n "$LOCALAPPDATA" ]; then   # Windows：安裝在 %LOCALAPPDATA%\Programs\<名稱>（資料夾名稱大小寫不分）
    x="$(cygpath -u "$LOCALAPPDATA" 2>/dev/null || printf '%s' "$LOCALAPPDATA")"
    [ -d "$x/Programs/$2" ] && out="${out}、應用程式 ${2}"
  fi
  for x in $3; do [ -d "$HOME/$x" ] && [ -n "$(ls -A "$HOME/$x" 2>/dev/null | grep -vxE 'skills|\.DS_Store')" ] && out="${out}、資料夾 ~/$x"; done
  printf '%s' "${out#、}"
}
detect_agents() { # 每行：agent 名稱<TAB>顯示名稱<TAB>light|node<TAB>偵測依據
  local n d cmds app dirs own ev kind
  while IFS='|' read -r n d cmds app dirs own; do
    ev="$(agent_evidence "$cmds" "$app" "$dirs")"; [ -n "$ev" ] || continue
    kind=node; is_light_agent "$n" && kind=light
    printf '%s\t%s\t%s\t%s\n' "$n" "$d" "$kind" "$ev"
  done <<EOF
$AGENT_DEFS
EOF
}

rows() { grep -v '^#' "$MANIFEST" | grep -v '^[[:space:]]*$'; }
GROUP_ORDER="art ppt web motion video diagrams game 3d misc"

say "美術 Skill 共享包 ${VERSION}｜作者 Benny Lin｜僅限個人使用，不得複製或轉散布"
say "遇到問題請聯絡 benny940718@gmail.com"
say

if [ "$CHECK" = 1 ]; then
  [ -f "$CHECK_SH" ] || { say "找不到 $CHECK_SH"; exit 1; }
  # shellcheck disable=SC2086
  exec bash "$CHECK_SH" $CHECK_ARGS
fi

if [ "$LIST" = 1 ]; then
  for g in $GROUP_ORDER; do
    rows | awk -F'\t' -v g="$g" '$2==g' | head -1 | grep -q . || continue
    say "【$(label $g)】組名 $g"
    rows | awk -F'\t' -v g="$g" '$2==g{printf "  %-30s %s%s\n", $3, $7, ($1=="core"?"  ← 預設勾選":"")}'
  done
  say
  say "另附（本包自帶，一定會裝）：art-director — 美術總監流程、Cloudflare 多模型生圖與編輯、圖片後製（去背／裁切／合成／拼貼）"
  exit 0
fi

if [ "$DETECT" = 1 ]; then   # 只列出偵測到的 AI 工具，不安裝、不連網
  if command -v node >/dev/null 2>&1 && command -v npx >/dev/null 2>&1; then echo "node=yes"; else echo "node=no"; fi
  detect_agents; exit 0
fi

if [ "$WEB" = 1 ]; then   # 瀏覽器安裝頁
  PYORDER="python3 python"; [ "$WIN" = 1 ] && PYORDER="python py python3"   # Windows 的 python3 常是會跳到商店的假檔，放最後
  for c in $PYORDER; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)' >/dev/null 2>&1; then
      if [ -t 0 ]; then exec "$c" "$KIT/webinstall.py"; else exec "$c" "$KIT/webinstall.py" --detach; fi
    fi
  done
  if [ "$WIN" = 1 ]; then say "需要 Python 3.8 以上才能開安裝頁。請先執行 winget install --id Python.Python.3.12 -e，裝完關掉視窗重開，再執行一次。"
  else say "需要 Python 3.8 以上才能開安裝頁。macOS 請先執行 xcode-select --install，裝完再貼一次同樣的指令。"; fi
  exit 1
fi

# ---------- 沒有終端機可互動時，自動開一個新的終端機視窗 ----------
relaunch_in_terminal() {
  local cmd esc t
  cmd="$(printf '%q ' "$@")"
  case "$(uname -s)" in
    Darwin)
      esc="${cmd//\\/\\\\}"; esc="${esc//\"/\\\"}"
      /usr/bin/osascript -e 'tell application "Terminal" to activate' \
        -e "tell application \"Terminal\" to do script \"$esc\"" >/dev/null 2>&1 ;;
    Linux)
      for t in x-terminal-emulator gnome-terminal konsole xfce4-terminal xterm; do
        if command -v "$t" >/dev/null 2>&1; then
          case "$t" in
            gnome-terminal|xfce4-terminal) "$t" -- bash -c "$cmd; echo; read -r -p '按 Enter 關閉'" >/dev/null 2>&1 & return 0;;
            *) "$t" -e bash -c "$cmd; echo; read -r -p '按 Enter 關閉'" >/dev/null 2>&1 & return 0;;
          esac
        fi
      done; return 1 ;;
    *) return 1 ;;
  esac
}
NEEDS_CHOICE=1
{ [ "$CORE_ONLY" = 1 ] || [ "$ALL" = 1 ] || [ -n "$WITH" ] || [ -n "$SKILLS_ARG" ] || [ "$YES" = 1 ] || [ "$DRY" = 1 ]; } && NEEDS_CHOICE=0
if [ "$NEEDS_CHOICE" = 1 ] && ! is_tty; then
  say "目前這裡不是可以打字互動的終端機（例如在聊天視窗的 ! 模式）。"
  if relaunch_in_terminal bash "$0" "${ORIG_ARGS[@]}"; then
    say "已在新的終端機視窗開始安裝，請到那個視窗操作。"; exit 0
  fi
  say "無法自動開啟終端機，改為不詢問、只安裝核心。要自己選擇請在終端機執行：bash install.sh"
  CORE_ONLY=1; FALLBACK=1
fi

# ---------- 工具函式 ----------
sha256() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }
node_ok() {
  command -v node >/dev/null 2>&1 && command -v npx >/dev/null 2>&1 || return 1
  [ "$(node -p 'parseInt(process.versions.node)' 2>/dev/null || echo 0)" -ge 18 ]
}
find_python() {
  local c order="python3 python"
  [ "$WIN" = 1 ] && order="python py python3"   # Windows 的 python3 常是會跳到商店的假檔
  for c in $order; do
    command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)' >/dev/null 2>&1 && { echo "$c"; return 0; }
  done; return 1
}
persist_path() { # 把 ~/.local/node/bin 加進 shell 設定檔（要先同意）
  local rc line='export PATH="$HOME/.local/node/bin:$PATH"  # 美術 Skill 共享包加入（Node.js）'
  case "$SHELL" in *zsh) rc="$HOME/.zshrc";; *) rc="$HOME/.bashrc"; [ "$(uname -s)" = Darwin ] && rc="$HOME/.bash_profile";; esac
  if [ -f "$rc" ] && grep -qF '.local/node/bin' "$rc"; then return 0; fi
  if ask "  要把 Node.js 的路徑加進 $rc 嗎？（不加的話，之後開新終端機會找不到 node）"; then
    printf '\n%s\n' "$line" >> "$rc"; say "  已寫入 ${rc}；新開的終端機才會生效。"
  else say "  沒有寫入。之後每次使用前請先執行：export PATH=\"\$HOME/.local/node/bin:\$PATH\""; fi
}
install_node() {
  if [ "$WIN" = 1 ]; then   # Windows：用 winget 裝官方 Node.js LTS（系統可能跳出授權視窗）
    command -v winget >/dev/null 2>&1 || { say "  找不到 winget。請到 https://nodejs.org 下載 LTS 安裝，裝完關掉視窗重開再執行。"; return 1; }
    ask "  用 winget 安裝 Node.js LTS 嗎？（官方來源，約 30 MB，會跳出系統授權視窗）" || { say "  略過。"; return 1; }
    [ "$DRY" = 1 ] && { say "  [dry-run] winget install -e --id OpenJS.NodeJS.LTS"; return 0; }
    winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements </dev/null || { say "  ✗ winget 安裝失敗"; return 1; }
    export PATH="/c/Program Files/nodejs:$PATH"
    node_ok && { say "  Node.js $(node -v) 安裝完成"; return 0; }
    say "  Node.js 已安裝，但這個視窗還找不到它。請關掉視窗重開，再執行一次。"; return 1
  fi
  command -v curl >/dev/null 2>&1 || { say "  需要 curl 才能自動下載，請自行安裝 Node.js 18+：https://nodejs.org"; return 1; }
  if command -v brew >/dev/null 2>&1 && ask "  偵測到 Homebrew，用它安裝 Node.js 嗎？"; then
    [ "$DRY" = 1 ] && { say "  [dry-run] brew install node"; return 0; }
    brew install node && return 0 || say "  brew 安裝失敗，改用官方下載。"
  fi
  local os arch sums file sha dir line
  case "$(uname -s)" in Darwin) os=darwin;; Linux) os=linux;; *) say "  不支援的系統，請自行安裝 Node.js"; return 1;; esac
  case "$(uname -m)" in x86_64|amd64) arch=x64;; arm64|aarch64) arch=arm64;; *) say "  不支援的 CPU 架構 $(uname -m)"; return 1;; esac
  say "  將從 nodejs.org 官方下載 Node.js LTS（約 40 MB，驗證 SHA256），安裝到 ~/.local/node，不需要管理員密碼。"
  ask "  要這樣做嗎？" || { say "  略過。"; return 1; }
  [ "$DRY" = 1 ] && { say "  [dry-run] 下載 $NODE_BASE/…-$os-$arch.tar.gz 並驗證 SHA256"; return 0; }
  sums="$(curl -fsSL "$NODE_BASE/SHASUMS256.txt")" || { say "  ✗ 連不上 nodejs.org（公司網路或代理？）"; return 1; }
  line="$(printf '%s\n' "$sums" | grep -E " node-v[0-9.]+-$os-$arch\.tar\.gz$" | head -1)"
  sha="${line%% *}"; file="${line##* }"
  [ -n "$file" ] || { say "  ✗ 找不到對應的安裝檔"; return 1; }
  mkdir -p "$HOME/.local" && curl -fL --progress-bar -o "$HOME/.local/$file" "$NODE_BASE/$file" || { say "  ✗ 下載失敗"; return 1; }
  if [ "$(sha256 "$HOME/.local/$file")" != "$sha" ]; then rm -f "$HOME/.local/$file"; say "  ✗ SHA256 不符，已刪除，不使用"; return 1; fi
  say "  SHA256 驗證通過"
  dir="${file%.tar.gz}"
  tar -xzf "$HOME/.local/$file" -C "$HOME/.local" && rm -f "$HOME/.local/$file" || { say "  ✗ 解壓縮失敗"; return 1; }
  rm -rf "$HOME/.local/node" && ln -s "$HOME/.local/$dir" "$HOME/.local/node"
  export PATH="$HOME/.local/node/bin:$PATH"
  persist_path
  node_ok && say "  Node.js $(node -v) 安裝完成" || { say "  ✗ 安裝後仍找不到 node"; return 1; }
}

# ---------- 1. 檢查核心運作的元件 ----------
say "=== 1. 檢查核心運作的元件 ==="
PY="$(find_python)"
HAVE_GIT=0; command -v git >/dev/null 2>&1 && HAVE_GIT=1
HAVE_NODE=0; node_ok && HAVE_NODE=1
PREREQ_FAIL=0
if [ -n "$PY" ]; then say "  ✓ Python $("$PY" -V 2>&1 | awk '{print $2}')　　必要　生圖與後製腳本要用"; else
  say "  ✗ Python 3.8 以上　　必要　生圖與後製腳本要用"
  case "$(uname -s)" in Darwin) say "      macOS：執行 xcode-select --install 會一併裝好，或到 https://www.python.org 下載。";;
    Linux) say "      Linux：sudo apt install python3 python3-pip。";; *) say "      請到 https://www.python.org 安裝，勾選 Add to PATH。";; esac
  PREREQ_FAIL=1
fi
if [ "$HAVE_GIT" = 1 ]; then say "  ✓ git　　　　　　　　必要　下載第三方 skill"; else
  say "  ✗ git　　　　　　　　必要　下載第三方 skill"
  case "$(uname -s)" in Darwin) say "      macOS：在終端機執行 xcode-select --install，裝完再執行本腳本。";;
    Linux) say "      Linux：sudo apt install git。";; *) say "      請安裝 Git for Windows：https://git-scm.com";; esac
fi
if [ "$HAVE_NODE" = 1 ]; then say "  ✓ Node.js $(node -v)　　選用　只用於 npx 安裝方式；沒有也能用輕量方式安裝"
else say "  - Node.js　　　　　　選用　只用於 npx 安裝方式；沒有也能用輕量方式安裝（不需要下載它）"; fi
command -v ffmpeg >/dev/null 2>&1 && say "  ✓ ffmpeg　　　　　　　選用　做影片用" || say "  - ffmpeg　　　　　　　選用　只有做影片才需要"
{ [ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ] || command -v google-chrome >/dev/null 2>&1 || command -v chrome >/dev/null 2>&1; } \
  && say "  ✓ Chrome　　　　　　　選用　HTML 排版轉圖用" || say "  - Chrome　　　　　　　選用　用 HTML 排版轉圖才需要"
if [ -n "$PY" ] && "$PY" -c "import PIL, numpy" >/dev/null 2>&1; then say "  ✓ Pillow、numpy　　　必要　後製工具"; else say "  - Pillow、numpy　　　必要　後製工具（稍後會問你要不要安裝）"; fi
if [ "$PREREQ_FAIL" = 1 ] && [ "$DRY" = 0 ]; then say; say "請先補齊上面標 ✗ 的 Python，再重新執行 bash install.sh。"; exit 1; fi
say

# ---------- 2. 選擇 AI 工具 ----------
choose_agents() {
  local names=() disp=() chk=() found=() i=0 n d rest any=0 extra="" input tok total mark det hits
  hits=" $(detect_agents | cut -f1 | tr '\n' ' ')"
  while IFS='|' read -r n d rest; do
    names[$i]="$n"; disp[$i]="$d"; chk[$i]=0; found[$i]=0
    case "$hits" in *" $n "*) chk[$i]=1; found[$i]=1; any=1;; esac
    i=$((i+1))
  done <<EOF
$AGENT_DEFS
EOF
  total=$i
  [ "$any" = 0 ] && chk[0]=1
  if [ -n "$AGENTS_ARG" ]; then SEL_AGENTS="$(printf '%s' "$AGENTS_ARG" | tr ',' ' ')"; return; fi
  if ! is_tty || [ "$YES" = 1 ]; then
    SEL_AGENTS=""; for ((i=0;i<total;i++)); do
      [ "${chk[$i]}" = 1 ] || continue
      # 沒有人可以同意時，不選會讓腳本去下載 Node.js 的工具
      [ "$HAVE_NODE" = 1 ] || is_light_agent "${names[$i]}" || continue
      SEL_AGENTS="$SEL_AGENTS ${names[$i]}"
    done
    SEL_AGENTS="${SEL_AGENTS# }"; return
  fi
  while true; do
    say "要把 skill 安裝到哪些 AI 工具？（偵測到的已預先勾選）"
    for ((i=0;i<total;i++)); do
      mark=" "; [ "${chk[$i]}" = 1 ] && mark="x"
      det=""; [ "${found[$i]}" = 1 ] && det="  ← 已偵測到"
      printf '  [%s] %2d  %s%s\n' "$mark" "$((i+1))" "${disp[$i]}" "$det"
    done
    [ -n "$extra" ] && say "  其他已加入：$extra"
    say "  輸入編號切換勾選（可多個，例：1 3），輸入 +名稱 加入清單以外的工具（例：+roo），直接按 Enter 確認。"
    read -r -p "> " input || input=""
    [ -z "$input" ] && break
    for tok in $(printf '%s' "$input" | tr ',' ' '); do
      case "$tok" in
        +*) extra="$extra ${tok#+}";;
        *[!0-9]*|"") say "  看不懂：$tok";;
        *) if [ "$tok" -ge 1 ] && [ "$tok" -le "$total" ]; then
             i=$((tok-1)); if [ "${chk[$i]}" = 1 ]; then chk[$i]=0; else chk[$i]=1; fi
           else say "  沒有編號 $tok"; fi;;
      esac
    done
    say
  done
  SEL_AGENTS=""; for ((i=0;i<total;i++)); do [ "${chk[$i]}" = 1 ] && SEL_AGENTS="$SEL_AGENTS ${names[$i]}"; done
  SEL_AGENTS="$(printf '%s %s' "$SEL_AGENTS" "$extra" | tr -s ' ' | sed 's/^ //;s/ $//')"
}
say "=== 2. 選擇要裝進哪些 AI 工具 ==="
choose_agents
[ -n "$SEL_AGENTS" ] || SEL_AGENTS="claude-code"
say "  將安裝到：$SEL_AGENTS"
if [ -z "$AGENTS_ARG" ] && [ -z "$(detect_agents)" ]; then
  say "  ⚠ 沒有偵測到可以讀 skill 的 AI 工具（Claude Code、Codex、Cursor、Antigravity…）。上面是預設值，不代表你有裝它。"
  say "    實際用的是別的工具的話，請裝好它之後重新執行，或用 --agents 指定（見 --detect-agents）。"
  if [ -d "/Applications/ChatGPT.app" ] || [ -d "$HOME/Applications/ChatGPT.app" ]; then
    say "    ChatGPT 的網頁版或桌面版讀不到電腦上的 skill 資料夾；用 ChatGPT 帳號的話，請改裝 OpenAI Codex。"
  fi
fi
say

# ---------- 3. 勾選要安裝的 skill ----------
IT_LDIR=(); IT_SKILL=(); IT_REPO=(); IT_FLAGS=(); IT_PURPOSE=(); IT_GRP=(); IT_CHK=(); IT_DEF=()
n=0
for g in $GROUP_ORDER; do
  while IFS=$'\t' read -r tier group ldir skill repo flags purpose; do
    [ "$group" = "$g" ] || continue
    [ "$flags" = "-" ] && flags=""
    IT_LDIR[$n]="$ldir"; IT_SKILL[$n]="$skill"; IT_REPO[$n]="$repo"; IT_FLAGS[$n]="$flags"
    IT_PURPOSE[$n]="$purpose"; IT_GRP[$n]="$group"
    if [ "$tier" = "core" ]; then IT_DEF[$n]=1; else IT_DEF[$n]=0; fi
    IT_CHK[$n]="${IT_DEF[$n]}"; n=$((n+1))
  done < <(rows)
done
NSK=$n
RMBG_IDX=$NSK
IT_LDIR[$RMBG_IDX]="__rmbg__"; IT_PURPOSE[$RMBG_IDX]="去背模型 u2net（約 168 MB，從 GitHub 下載並驗證；用來去除任意背景）"
IT_GRP[$RMBG_IDX]="extra"; IT_DEF[$RMBG_IDX]=0; IT_CHK[$RMBG_IDX]=$RMBG
TOTAL=$((NSK+1))

apply_flags() {
  local i g
  for ((i=0;i<NSK;i++)); do
    g="${IT_GRP[$i]}"
    if [ -n "$SKILLS_ARG" ]; then   # 指定清單：清單以外的一律不裝
      IT_CHK[$i]=0; case ",$SKILLS_ARG," in *",${IT_LDIR[$i]},"*) IT_CHK[$i]=1;; esac
    elif case "${IT_REPO[$i]}" in manual:*) true;; *) false;; esac; then :   # 手動設定項目（權限大的 MCP）不會被 --all／--with 帶進來，只能明確點名
    elif [ "$ALL" = 1 ]; then IT_CHK[$i]=1
    elif [ -n "$WITH" ] && echo ",$WITH," | grep -q ",$g,"; then IT_CHK[$i]=1; fi
  done
}
group_letter() { local idx=0 g; for g in $GROUP_ORDER extra; do [ "$g" = "$1" ] && { printf "\\$(printf '%03o' $((65+idx)))"; return; }; idx=$((idx+1)); done; }
group_of_letter() {
  local want idx=0 g up
  up="$(printf '%s' "$1" | tr '[:lower:]' '[:upper:]')"; want=$(( $(printf '%d' "'$up") - 65 ))
  for g in $GROUP_ORDER extra; do [ "$idx" = "$want" ] && { echo "$g"; return; }; idx=$((idx+1)); done
}
show_menu() {
  local i g last="" mark
  for ((i=0;i<TOTAL;i++)); do
    g="${IT_GRP[$i]}"
    if [ "$g" != "$last" ]; then
      if [ "$g" = extra ]; then say "[$(group_letter extra)] 額外下載"; else say "[$(group_letter $g)] $(label $g)"; fi; last="$g"
    fi
    mark=" "; [ "${IT_CHK[$i]}" = 1 ] && mark="x"
    if [ "$g" = extra ]; then printf '  [%s] %2d  %s\n' "$mark" "$((i+1))" "${IT_PURPOSE[$i]}"
    else printf '  [%s] %2d  %-28s %s\n' "$mark" "$((i+1))" "${IT_LDIR[$i]}" "${IT_PURPOSE[$i]}"; fi
  done
}
toggle_group() {
  local g="$1" i anyoff=0
  for ((i=0;i<TOTAL;i++)); do [ "${IT_GRP[$i]}" = "$g" ] && [ "${IT_CHK[$i]}" = 0 ] && anyoff=1; done
  for ((i=0;i<TOTAL;i++)); do
    if [ "${IT_GRP[$i]}" = "$g" ]; then if [ "$anyoff" = 1 ]; then IT_CHK[$i]=1; else IT_CHK[$i]=0; fi; fi
  done
}
choose_skills() {
  local input tok a b i g
  while true; do
    say "要安裝哪些 skill？（art-director 一定會裝；已勾選的有 [x]）"
    show_menu
    say "  輸入編號切換勾選（可多個或範圍，例：5 7-9）、輸入字母切換整組（例：B）、"
    say "  all 全選、none 全不選、reset 回到預設。直接按 Enter 確認。"
    read -r -p "> " input || input=""
    [ -z "$input" ] && break
    for tok in $(printf '%s' "$(lower "$input")" | tr ',' ' '); do
      case "$tok" in
        all) for ((i=0;i<NSK;i++)); do IT_CHK[$i]=1; done;;
        none) for ((i=0;i<TOTAL;i++)); do IT_CHK[$i]=0; done;;
        reset) for ((i=0;i<TOTAL;i++)); do IT_CHK[$i]="${IT_DEF[$i]}"; done;;
        [0-9]*-[0-9]*) a="${tok%-*}"; b="${tok#*-}"
          for ((i=a;i<=b;i++)); do
            if [ "$i" -ge 1 ] && [ "$i" -le "$TOTAL" ]; then
              if [ "${IT_CHK[$((i-1))]}" = 1 ]; then IT_CHK[$((i-1))]=0; else IT_CHK[$((i-1))]=1; fi
            fi
          done;;
        [0-9]*) if [ "$tok" -ge 1 ] 2>/dev/null && [ "$tok" -le "$TOTAL" ]; then
                  i=$((tok-1)); if [ "${IT_CHK[$i]}" = 1 ]; then IT_CHK[$i]=0; else IT_CHK[$i]=1; fi
                else say "  沒有編號 $tok"; fi;;
        [a-z]) g="$(group_of_letter "$tok")"; if [ -n "$g" ]; then toggle_group "$g"; else say "  沒有組別 $tok"; fi;;
        *) say "  看不懂：$tok";;
      esac
    done
    say
  done
}
say "=== 3. 選擇要安裝的 skill ==="
if [ "$CORE_ONLY" = 0 ]; then apply_flags; fi
if [ "$CORE_ONLY" = 0 ] && [ "$ALL" = 0 ] && [ -z "$WITH" ] && [ -z "$SKILLS_ARG" ] && [ "$YES" = 0 ] && is_tty; then choose_skills; fi
[ "$RMBG" = 1 ] && IT_CHK[$RMBG_IDX]=1
cnt=0; NKIT=0; NMAN=0; REPOS=""
for ((i=0;i<NSK;i++)); do
  if [ "${IT_CHK[$i]}" = 1 ]; then
    case "${IT_REPO[$i]}" in manual:*) NMAN=$((NMAN+1)); continue;; esac
    cnt=$((cnt+1))
    case "${IT_REPO[$i]}" in kit:*) NKIT=$((NKIT+1));; *) echo "$REPOS" | grep -qx "${IT_REPO[$i]}" || REPOS="$REPOS
${IT_REPO[$i]}";; esac
  fi
done
NREPO="$(printf '%s\n' "$REPOS" | grep -c .)"
say "  已選 $cnt 個 skill（其中 $NKIT 個是本包自帶），加上 art-director。"
[ "$NMAN" -gt 0 ] && say "  另有 $NMAN 個「手動設定」項目：只會顯示說明與警語，不會安裝，也不會寫入你的任何設定。"
say

# ---------- 4. 決定安裝方式，並列出這次會下載的東西 ----------
agents_light_ok() { local a; for a in $SEL_AGENTS; do case " $LIGHT_AGENTS " in *" $a "*) ;; *) return 1;; esac; done; return 0; }
MODE=npx
if [ "$cnt" = 0 ] && { agents_light_ok || [ "$HAVE_NODE" = 1 ]; }; then MODE=none
elif [ "$MODE_ARG" = light ]; then
  agents_light_ok && MODE=light || { say "  --light 只支援 ${LIGHT_AGENTS}；你選的工具需要 Node.js，改用 npx 方式。"; MODE=npx; }
elif [ "$MODE_ARG" = npx ]; then MODE=npx
elif [ "$HAVE_NODE" = 1 ]; then MODE=npx
elif agents_light_ok; then MODE=light
else MODE=npx; fi

say "=== 4. 安裝方式與下載清單 ==="
case "$MODE" in
  none) say "  這次沒有選第三方 skill，只會安裝 art-director。";;
  light) say "  安裝方式：輕量（用 git 直接下載，不需要 Node.js，也不會下載 Node.js）";;
  npx) say "  安裝方式：npx skills（需要 Node.js；支援你選的 AI 工具）";;
esac
if [ "$MODE" = npx ] && [ "$HAVE_NODE" = 0 ]; then say "  ⚠ 你的電腦沒有 Node.js，而你選的 AI 工具（或 --npx）需要它，所以會先下載安裝 Node.js。"; fi
say "  這次可能會下載："
[ "$((cnt-NKIT))" -gt 0 ] && say "    • 第三方 skill：$((cnt-NKIT)) 個，來自 $NREPO 個 GitHub 倉庫（純文字與腳本，每個倉庫約數 MB）"
[ "$MODE" = npx ] && [ "$HAVE_NODE" = 0 ] && say "    • Node.js 約 40 MB（官方網站，驗證 SHA256，裝在你的使用者資料夾，不需要管理員密碼）"
if [ -z "$PY" ] || ! "$PY" -c "import PIL, numpy" >/dev/null 2>&1; then say "    • Python 套件 Pillow、numpy（約數十 MB，pip 下載）"; fi
[ "${IT_CHK[$RMBG_IDX]}" = 1 ] && say "    • 去背模型 u2net 約 168 MB，另外還有 Python 套件 onnxruntime（約數十 MB）"
say "    以上都是下載到你自己的電腦，只在你同意的情況下進行。"
if [ "$MODE" = npx ] && [ "$HAVE_NODE" = 0 ] && [ "$DRY" = 0 ]; then
  say
  if agents_light_ok; then
    say "  提醒：你選的 AI 工具其實可以用輕量方式（不用 Node.js）。"
    ask_yes "  改用輕量方式，不下載 Node.js 嗎？" && MODE=light
  fi
  if [ "$MODE" = npx ]; then
    say "  需要先安裝 Node.js："
    install_node || { say "  ✗ 沒有 Node.js 無法用 npx 方式安裝。可以改選 Claude Code／Codex／Cursor 並使用 --light。"; exit 1; }
    HAVE_NODE=1
  fi
fi
if ! ask_yes "  開始安裝嗎？"; then say "已取消。"; exit 0; fi
say

# ---------- 5. 安裝第三方 skill ----------
# 各 AI 工具存放 skill 的資料夾（家目錄底下）。npx skills 會把 skill 裝進「你選的工具」自己的資料夾，
# 例如只選 Antigravity 時只會有 ~/.gemini/config/skills，不會有 ~/.agents/skills。要與 AGENT_DEFS 最後一欄、webinstall.py、update.sh 保持一致。
SKILL_ROOTS=".agents/skills .claude/skills .gemini/config/skills .codeium/windsurf/skills .kiro/skills .trae/skills .qwen/skills"
installed_anywhere() { local r; for r in $SKILL_ROOTS; do [ -e "$HOME/$r/$1" ] && return 0; done; return 1; }
ad_first_dir() { # 印出已安裝的 art-director 資料夾（找不到就印預設位置），給提示文字用
  local r; for r in $SKILL_ROOTS; do [ -f "$HOME/$r/art-director/scripts/update.sh" ] && { printf '%s' "$HOME/$r/art-director"; return 0; }; done
  printf '%s' "$HOME/.agents/skills/art-director"
}
installed_for_selected() { # 每個選到的工具都看得到才算已安裝
  local a own
  installed_anywhere "$1" || return 1
  for a in $SEL_AGENTS; do
    [ "$MODE" = light ] && [ "$a" != claude-code ] && continue
    own="$(printf '%s\n' "$AGENT_DEFS" | awk -F'|' -v a="$a" '$1==a{print $6}')"
    [ -z "$own" ] || [ -e "$HOME/$own/$1" ] || return 1
  done
}
want_claude() { case " $SEL_AGENTS " in *" claude-code "*) return 0;; *) return 1;; esac; }
link_for_claude() { # link_for_claude 名稱：讓 Claude Code 看得到 ~/.agents/skills/<名稱>
  want_claude || return 0
  mkdir -p "$HOME/.claude/skills"
  if [ -e "$HOME/.claude/skills/$1" ] && [ ! -L "$HOME/.claude/skills/$1" ]; then return 0; fi   # 已有真實資料夾就不動它
  rm -f "$HOME/.claude/skills/$1"
  if [ "$WIN" = 1 ]; then cp -R "$HOME/.agents/skills/$1" "$HOME/.claude/skills/$1"
  else ln -s "$HOME/.agents/skills/$1" "$HOME/.claude/skills/$1"; fi
}
record_state() { # 記錄每個倉庫安裝時的版本，給自動更新比對用
  mkdir -p "$HOME/.config/art-kit"; local f="$HOME/.config/art-kit/state"
  { awk -F'\t' -v k="$1" '$1!=k' "$f" 2>/dev/null; printf '%s\t%s\n' "$1" "$2"; } > "$f.new" && mv "$f.new" "$f"
}
CACHE_DIR=""
fetch_repo() { # fetch_repo owner/repo → 印出本機路徑
  local repo="$1" d
  d="$CACHE_DIR/$(printf '%s' "$repo" | tr '/' '_')"
  if [ ! -d "$d" ]; then
    GIT_TERMINAL_PROMPT=0 git clone --depth 1 -q "${ART_KIT_GIT_BASE:-https://github.com/}$repo.git" "$d" </dev/null >/dev/null 2>&1 || return 1
    record_state "$repo" "$(git -C "$d" rev-parse HEAD 2>/dev/null)"
  fi
  printf '%s' "$d"
}
find_skill_dir() { # find_skill_dir 倉庫路徑 skill名稱 → 印出該 skill 資料夾（比對 SKILL.md 開頭的 name）
  local repo="$1" want f nm best="" blen=99999 len
  want="$(lower "$2")"
  while IFS= read -r f; do
    nm="$(awk 'BEGIN{n=0} /^---[ \t\r]*$/{n++; if(n==2) exit; next} n==1 && /^name:/{sub(/^name:[ \t]*/,""); gsub(/\r/,""); gsub(/^["'\''"]|["'\''"]$/,""); print; exit}' "$f")"
    if [ "$(lower "$nm")" = "$want" ]; then
      len=${#f}; if [ "$len" -lt "$blen" ]; then best="$(dirname "$f")"; blen=$len; fi
    fi
  done < <(find "$repo" -name SKILL.md -not -path '*/.git/*' -not -path '*/node_modules/*' 2>/dev/null)
  [ -n "$best" ] && printf '%s' "$best"
}
direct_install() { # direct_install ldir skill repo
  local ldir="$1" skill="$2" repo="$3" rdir sdir
  rdir="$(fetch_repo "$repo")" || { say "    ✗ 下載倉庫失敗（網路或公司代理？）"; return 1; }
  sdir="$(find_skill_dir "$rdir" "$skill")"
  [ -n "$sdir" ] || { say "    ✗ 在倉庫裡找不到名為「${skill}」的 skill"; return 1; }
  mkdir -p "$HOME/.agents/skills"
  rm -rf "$HOME/.agents/skills/$ldir"; cp -R "$sdir" "$HOME/.agents/skills/$ldir" || return 1
  link_for_claude "$ldir"
}
kit_install() { # kit_install ldir 本包內的資料夾名 → 從本包複製（不需要網路、git）
  local ldir="$1" name="$2" sdir="$KIT/skills/$2" log
  [ -d "$sdir" ] || { say "    ✗ 本包裡找不到 skills/$name"; return 1; }
  if agents_light_ok; then
    mkdir -p "$HOME/.agents/skills"; rm -rf "$HOME/.agents/skills/$ldir"
    cp -R "$sdir" "$HOME/.agents/skills/$ldir" && link_for_claude "$ldir"
  elif node_ok; then
    log="$(mktemp)"; ( cd "$HOME" && eval "npx --yes skills add \"$sdir\" -g -a $SEL_AGENTS -y" ) </dev/null >"$log" 2>&1; local rc=$?
    [ "$rc" = 0 ] || tail -5 "$log" | sed 's/^/      /'; rm -f "$log"; return $rc
  else say "    ✗ 你選的 AI 工具需要 Node.js 才能安裝。"; return 1; fi
}
say "=== 5. 安裝第三方 skill（來源：各作者的 GitHub 倉庫；標「本包自帶」的直接從本包複製）==="
OK=0; SKIP=0; FAIL=0; FAILED=""; LOG_FILE="$(mktemp)"
[ "$MODE" = light ] && CACHE_DIR="$(mktemp -d)"   # 輕量方式：同一個倉庫只 clone 一次
NOGIT=0
if [ "$((cnt-NKIT))" -gt 0 ] && [ "$HAVE_GIT" = 0 ]; then
  say "  ✗ 沒有 git，無法下載第三方 skill。請先安裝 git 再重新執行；這次只會安裝 art-director" "${NKIT:+和本包自帶的 skill}。"
  NOGIT=1
fi
for ((i=0;i<NSK;i++)); do
  [ "$cnt" -gt 0 ] || break
  [ "${IT_CHK[$i]}" = 1 ] || continue
  ldir="${IT_LDIR[$i]}"
  case "${IT_REPO[$i]}" in manual:*) continue;; esac
  case "${IT_REPO[$i]}" in kit:*) ISKIT=1;; *) ISKIT=0;; esac
  [ "$ISKIT" = 0 ] && [ "$NOGIT" = 1 ] && continue
  if [ "$FORCE" = 0 ] && installed_for_selected "$ldir"; then say "  略過 ${ldir}（已安裝；要重裝請加 --force）"; SKIP=$((SKIP+1)); continue; fi
  if [ "$ISKIT" = 1 ]; then
    if [ "$DRY" = 1 ]; then say "  [dry-run] 從本包複製 skills/${IT_REPO[$i]#kit:} → ~/.agents/skills/$ldir"; continue; fi
    say "  安裝 $ldir  ←  本包自帶"
    if kit_install "$ldir" "${IT_REPO[$i]#kit:}" && installed_anywhere "$ldir"; then say "    OK"; OK=$((OK+1)); else FAIL=$((FAIL+1)); FAILED="$FAILED $ldir"; fi
    continue
  fi
  if [ "$MODE" = light ]; then
    if [ "$DRY" = 1 ]; then say "  [dry-run] git clone --depth 1 https://github.com/${IT_REPO[$i]}.git → 取出「${IT_SKILL[$i]}」→ ~/.agents/skills/$ldir"; continue; fi
    say "  安裝 $ldir  ←  ${IT_REPO[$i]}"
    if direct_install "$ldir" "${IT_SKILL[$i]}" "${IT_REPO[$i]}" && installed_anywhere "$ldir"; then say "    OK"; OK=$((OK+1)); else FAIL=$((FAIL+1)); FAILED="$FAILED $ldir"; fi
  else
    cmd="npx --yes skills add ${IT_REPO[$i]} --skill \"${IT_SKILL[$i]}\" ${IT_FLAGS[$i]} -g -a $SEL_AGENTS -y"
    if [ "$DRY" = 1 ]; then say "  [dry-run] $cmd"; continue; fi
    say "  安裝 $ldir  ←  ${IT_REPO[$i]}"
    if ( cd "$HOME" && eval "$cmd" ) </dev/null >"$LOG_FILE" 2>&1 && installed_anywhere "$ldir"; then
      say "    OK"; OK=$((OK+1))
    else
      say "    ✗ 失敗，日誌最後幾行："; tail -5 "$LOG_FILE" | sed 's/^/      /'
      FAIL=$((FAIL+1)); FAILED="$FAILED $ldir"
    fi
  fi
done
rm -f "$LOG_FILE"; [ -n "$CACHE_DIR" ] && rm -rf "$CACHE_DIR"
for ((i=0;i<NSK;i++)); do   # 手動設定項目：只顯示說明，不安裝、不寫任何設定檔
  [ "${IT_CHK[$i]}" = 1 ] || continue
  case "${IT_REPO[$i]}" in manual:*) ;; *) continue;; esac
  say; say "=== 手動設定：${IT_LDIR[$i]}（本包不會替你安裝，也沒有寫入任何設定）==="
  if [ -f "$KIT/manual/${IT_REPO[$i]#manual:}.md" ]; then cat "$KIT/manual/${IT_REPO[$i]#manual:}.md"; else say "  找不到說明檔 manual/${IT_REPO[$i]#manual:}.md"; fi
done
if [ "$DRY" = 0 ] && [ "$cnt" -gt 0 ]; then
  say "  結果：成功 ${OK}、已安裝略過 ${SKIP}、失敗 $FAIL${FAILED:+（失敗：${FAILED}）}"
  [ "$FAIL" -gt 0 ] && say "  失敗的可以重跑同一個指令，已裝好的會自動略過。"
fi
say

# ---------- 6. 安裝 art-director ----------
say "=== 6. 安裝 art-director（本包自帶）==="
AD_SRC="$KIT/skills/art-director"
if [ "$DRY" = 1 ]; then
  say "  [dry-run] 安裝 $AD_SRC 到 ${SEL_AGENTS}（保留你既有的 notebook.md）"
else
  KEEP=""
  for r in $SKILL_ROOTS; do
    d="$HOME/$r/art-director"
    if [ -f "$d/notebook.md" ] && [ -z "$KEEP" ]; then KEEP="$(mktemp)"; cp "$d/notebook.md" "$KEEP"; fi
  done
  AD_OK=0
  if agents_light_ok; then   # 不需要 Node.js：直接複製
    mkdir -p "$HOME/.agents/skills"; rm -rf "$HOME/.agents/skills/art-director"
    cp -R "$AD_SRC" "$HOME/.agents/skills/art-director" && { link_for_claude art-director; AD_OK=1; }
  elif node_ok; then
    AD_LOG="$(mktemp)"
    ( cd "$HOME" && eval "npx --yes skills add \"$AD_SRC\" -g -a $SEL_AGENTS -y" ) </dev/null >"$AD_LOG" 2>&1 && AD_OK=1
    [ "$AD_OK" = 0 ] && { say "  ✗ 失敗，日誌最後幾行："; tail -5 "$AD_LOG" | sed 's/^/      /'; }
    rm -f "$AD_LOG"
  else say "  ✗ 你選的 AI 工具需要 Node.js 才能安裝 art-director。"; fi
  if [ "$AD_OK" = 1 ] && installed_anywhere art-director; then
    if [ -n "$KEEP" ]; then
      for r in $SKILL_ROOTS; do
        d="$HOME/$r/art-director"
        [ -d "$d" ] && [ ! -L "$d" ] && cp "$KEEP" "$d/notebook.md"
      done
      rm -f "$KEEP"; say "  已更新，並保留你自己的 notebook.md"
    else say "  已安裝"; fi
  fi
fi
say

# ---------- 7. Python 套件 ----------
say "=== 7. Python 套件（art-director 的後製工具需要）==="
pip_install() { # pip_install 套件…
  if [ "$DRY" = 1 ]; then say "  [dry-run] $PY -m pip install --user $*"; return 0; fi
  local out; out="$("$PY" -m pip install --user "$@" 2>&1)" && return 0
  if printf '%s' "$out" | grep -q "externally-managed-environment"; then
    say "  這個 Python 受系統管理，不允許直接裝套件。"
    if ask "  要用 --break-system-packages 只裝到你的使用者目錄嗎？"; then
      "$PY" -m pip install --user --break-system-packages "$@" && return 0
    fi
  else printf '%s\n' "$out" | tail -3 | sed 's/^/    /'; fi
  return 1
}
if [ -n "$PY" ] && "$PY" -c "import PIL, numpy" >/dev/null 2>&1; then say "  Pillow、numpy 已有"; else
  say "  缺少 Pillow／numpy"
  if ask_yes "  現在用 pip 安裝 pillow numpy 嗎？"; then
    pip_install pillow numpy && say "  安裝完成" || say "  ✗ 安裝失敗，請自行執行：$PY -m pip install --user pillow numpy"
  else say "  略過。之後請自行執行：python3 -m pip install --user pillow numpy"; fi
fi
if [ "${IT_CHK[$RMBG_IDX]}" = 1 ]; then
  if [ -n "$PY" ] && "$PY" -c "import onnxruntime" >/dev/null 2>&1; then say "  onnxruntime 已有（去背用）"; else
    if ask_yes "  去背需要 onnxruntime，現在用 pip 安裝嗎？"; then pip_install onnxruntime && say "  安裝完成" || say "  ✗ 安裝失敗"; else say "  略過"; fi
  fi
fi
say

# ---------- 8. 去背模型與影片工具 ----------
if [ "${IT_CHK[$RMBG_IDX]}" = 1 ]; then
  say "=== 8. 去背模型 ==="
  say "  檔名：u2net.onnx　來源：${MODEL_URL}　大小：約 168 MB（$MODEL_SIZE bytes）　授權：Apache-2.0"
  if [ -f "$MODEL_DIR/u2net.onnx" ]; then say "  已存在，略過"
  elif [ "$DRY" = 1 ]; then say "  [dry-run] 下載到 $MODEL_DIR/u2net.onnx 並驗證大小與 MD5"
  else
    mkdir -p "$MODEL_DIR"
    if curl -fL --progress-bar -o "$MODEL_DIR/u2net.onnx.part" "$MODEL_URL"; then
      got="$(wc -c < "$MODEL_DIR/u2net.onnx.part" | tr -d ' ')"
      if command -v md5sum >/dev/null 2>&1; then sum="$(md5sum "$MODEL_DIR/u2net.onnx.part" | cut -d' ' -f1)"; else sum="$(md5 -q "$MODEL_DIR/u2net.onnx.part")"; fi
      if [ "$got" = "$MODEL_SIZE" ] && [ "$sum" = "$MODEL_MD5" ]; then mv "$MODEL_DIR/u2net.onnx.part" "$MODEL_DIR/u2net.onnx"; say "  下載完成，大小與 MD5 驗證通過"
      else rm -f "$MODEL_DIR/u2net.onnx.part"; say "  ✗ 大小或 MD5 不符，已刪除，不使用這個檔案"; fi
    else say "  ✗ 下載失敗"; fi
  fi
  say
fi
for ((i=0;i<NSK;i++)); do
  if [ "${IT_CHK[$i]}" = 1 ] && [ "${IT_GRP[$i]}" = video ] && ! command -v ffmpeg >/dev/null 2>&1; then
    say "提醒：你選了影片相關的 skill，但電腦沒有 ffmpeg。"
    case "$(uname -s)" in
      Darwin) command -v brew >/dev/null 2>&1 && say "  macOS：brew install ffmpeg" || say "  macOS：先安裝 Homebrew（https://brew.sh）再 brew install ffmpeg，或到 https://evermeet.cx/ffmpeg/ 下載。";;
      Linux) say "  Linux：sudo apt install ffmpeg";; *) say "  Windows：winget install ffmpeg";;
    esac
    say; break
  fi
done

# ---------- 9. 自動更新設定 ----------
say "=== 9. 自動更新 ==="
AU_CFG="$HOME/.config/art-kit/config"
AU_CUR="$(sed -n 's/^AUTO=//p' "$AU_CFG" 2>/dev/null | head -1)"
AU_MODE=""
if [ -n "$AUTO_ARG" ]; then AU_MODE="$AUTO_ARG"
elif [ "$FALLBACK" = 1 ]; then AU_MODE="${AU_CUR:-kit}"
elif [ "$YES" = 1 ] || ! is_tty; then AU_MODE="${AU_CUR:-all}"
else
  say "  skill 常常有新版，不想每次自己輸入更新指令？可以讓它自動更新："
  say "    1) 全部自動更新：本包（art-director）＋你用本包安裝的第三方 skill　← 建議"
  say "    2) 只自動更新本包（第三方 skill 由你自己決定何時更新）"
  say "    3) 不自動更新，只在有新版時提醒我"
  say "    4) 關閉"
  say "  每天最多檢查一次，沒有新版時完全安靜；更新後要重新開啟 AI 工具才會生效。"
  say "  注意：選 1 表示第三方作者推出新版就會自動套用（含腳本）。如果你的公司要求先審查再更新，請選 2 或 3。"
  case "$AU_CUR" in all) def=1;; kit) def=2;; notify) def=3;; off) def=4;; *) def=1;; esac
  read -r -p "  請選擇 [1-4，預設 $def]: " ans
  case "${ans:-$def}" in 1) AU_MODE=all;; 2) AU_MODE=kit;; 3) AU_MODE=notify;; 4) AU_MODE=off;; *) AU_MODE="${AU_CUR:-all}";; esac
fi
case "$AU_MODE" in all|kit|notify|off) ;; *) say "  --auto-update 只接受 all、kit、notify、off，略過設定。"; AU_MODE="";; esac
if [ -n "$AU_MODE" ]; then
  if [ "$DRY" = 1 ]; then say "  [dry-run] 自動更新設為 $AU_MODE"
  else
    mkdir -p "$HOME/.config/art-kit"
    { grep -v '^AUTO=' "$AU_CFG" 2>/dev/null; printf 'AUTO=%s\n' "$AU_MODE"; grep -q '^INTERVAL_H=' "$AU_CFG" 2>/dev/null || printf 'INTERVAL_H=24\n'; } > "$AU_CFG.new" && mv "$AU_CFG.new" "$AU_CFG"
    [ -d "$KIT/.git" ] && record_state __kit__ "$(git -C "$KIT" rev-parse HEAD 2>/dev/null)"
    case "$AU_MODE" in
      all) say "  已設定：全部自動更新（每天最多檢查一次）。";;
      kit) say "  已設定：只自動更新本包。";;
      notify) say "  已設定：只在有新版時提醒。";;
      off) say "  已關閉自動更新。";;
    esac
    AD_HOME="$(ad_first_dir)"
    say "  之後要改：bash \"$AD_HOME/scripts/update.sh\" --config all|kit|notify|off；現在就更新：bash \"$AD_HOME/scripts/update.sh\""
  fi
fi
say

# ---------- 10. 安裝後自我檢查 ----------
for r in $SKILL_ROOTS; do
  d="$HOME/$r/art-director"
  if [ "$DRY" = 0 ] && [ -n "$PY" ] && [ -f "$d/scripts/setup.py" ]; then "$PY" "$d/scripts/setup.py" --write-launcher >/dev/null 2>&1; break; fi
done
if [ "$DRY" = 0 ]; then
  AD_DIR=""; for r in $SKILL_ROOTS; do d="$HOME/$r/art-director"; [ -f "$d/scripts/check.sh" ] && { AD_DIR="$d"; break; }; done
  if [ -n "$AD_DIR" ]; then say "=== 10. 安裝後自我檢查 ==="; bash "$AD_DIR/scripts/check.sh" --quick; say; fi
fi

cat <<'EOF'
=== 完成。接下來 ===
  1. 重新開啟你的 AI 工具（Claude Code、Codex、Cursor…），新的 skill 才會載入。
  2. 設定生圖憑證（免費 Cloudflare 帳號，約 5 分鐘）。最簡單：重新開啟 AI 後跟它說「幫我設定生圖」，
     它會在瀏覽器開一個小表單讓你貼金鑰（不用終端機，金鑰不經過對話）。自己動手的話：
       bash ~/.config/art-kit/setup --keyform cloudflare     （瀏覽器表單）
       bash ~/.config/art-kit/setup                          （文字版設定精靈；輸入錯了可以重來）
  3. 想讓 AI 看到設計任務就自動用這些 skill：把 RULES-snippet.md 的內容貼進你的 AI 工具的全域指示檔。
  4. 隨時可以檢查一切是否正常：bash install.sh --check（或加 --live 真的生一張小圖）。
  5. 更新：已設定自動更新的話不用做任何事；手動更新：重新貼一次安裝指令（會先抓最新版），或用上面「之後要改」那行的更新指令。
  6. 完整圖文步驟（開終端機、申請 Cloudflare、第一次使用、常見問題）見 TUTORIAL.md。
EOF
