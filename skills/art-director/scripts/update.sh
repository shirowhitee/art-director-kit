#!/usr/bin/env bash
# 美術 Skill 共享包 更新程式：更新 art-director（本包），以及用本包安裝的第三方 skill。
#
#   bash update.sh                  手動更新（顯示詳細過程）
#   bash update.sh --check          只檢查有哪些可以更新，不更新
#   bash update.sh --auto           自動模式：依設定、每天最多檢查一次，安靜執行，有更新才輸出一行
#   bash update.sh --force          忽略「每天一次」的間隔（可搭配 --auto）
#   bash update.sh --status         顯示自動更新設定與上次檢查時間
#   bash update.sh --config MODE    設定自動更新：all（本包＋第三方）、kit（只有本包）、notify（只提醒）、off（關閉）
#
# 更新的是「GitHub 上的最新版」。第三方 skill 含腳本，自動更新等於信任原作者每一次的更新；
# 如果你的公司要求先審查再更新，請設為 kit、notify 或 off。
# 設定檔：~/.config/art-kit/config　紀錄：~/.config/art-kit/state　快取：~/.cache/art-kit/

# ---- 重新用暫存副本執行，因為更新過程會覆蓋本檔自己 ----
if [ -z "$ART_UPDATE_CHILD" ]; then
  _tmp="$(mktemp)"; cp "$0" "$_tmp"
  ART_UPDATE_CHILD=1 ART_UPDATE_SELF="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")" exec bash "$_tmp" "$@"
fi
trap 'rm -f "$0" 2>/dev/null' EXIT

CFG_DIR="$HOME/.config/art-kit"; CFG="$CFG_DIR/config"; STATE="$CFG_DIR/state"; LAST="$CFG_DIR/last-check"
CACHE="$HOME/.cache/art-kit"; REPO_DIR="$CACHE/repo"; LOCK="$CACHE/lock.d"
GIT_BASE="${ART_KIT_GIT_BASE:-https://github.com/}"
KIT_REPO="${ART_KIT_REPO:-shirowhitee/art-director-kit}"
# 各 AI 工具存放 skill 的資料夾（要與 install.sh 的 SKILL_ROOTS 一致）。只選 Antigravity 等工具時，skill 只會在它自己的資料夾，不在 ~/.agents/skills。
ROOTS=".agents/skills .claude/skills .gemini/config/skills .codeium/windsurf/skills .kiro/skills .trae/skills .qwen/skills"
real_dirs() { # real_dirs 名稱 [tp]：印出該 skill 在各資料夾的「真實資料夾」（跳過連結）；tp=1 是第三方 skill：~/.claude 只在 Windows（那裡是複製的）才算
  local r d
  for r in $ROOTS; do
    d="$HOME/$r/$1"
    [ -d "$d" ] && [ ! -L "$d" ] || continue
    [ "$2" = 1 ] && [ "$r" = ".claude/skills" ] && [ "$WIN" != 1 ] && continue
    printf '%s\n' "$d"
  done
}
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) WIN=1;; *) WIN=0;; esac
export GIT_TERMINAL_PROMPT=0 GIT_HTTP_LOW_SPEED_LIMIT=1000 GIT_HTTP_LOW_SPEED_TIME=15

AUTO=0; CHECK=0; FORCE=0; STATUS=0; SETMODE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --auto) AUTO=1;; --check) CHECK=1;; --force) FORCE=1;; --status) STATUS=1;;
    --config) shift; SETMODE="${1:-show}";;
    -h|--help) sed -n '2,13p' "$ART_UPDATE_SELF"; exit 0;;
    *) echo "不認得的選項：$1"; exit 2;;
  esac
  shift
done

cfg_get() { sed -n "s/^$1=//p" "$CFG" 2>/dev/null | head -1; }
cfg_set() { # cfg_set KEY VALUE
  mkdir -p "$CFG_DIR"
  { grep -v "^$1=" "$CFG" 2>/dev/null; printf '%s=%s\n' "$1" "$2"; } > "$CFG.new" && mv "$CFG.new" "$CFG"
}
state_get() { awk -F'\t' -v k="$1" '$1==k{print $2}' "$STATE" 2>/dev/null | head -1; }
state_set() {
  mkdir -p "$CFG_DIR"
  { awk -F'\t' -v k="$1" '$1!=k' "$STATE" 2>/dev/null; printf '%s\t%s\n' "$1" "$2"; } > "$STATE.new" && mv "$STATE.new" "$STATE"
}

MODE="$(cfg_get AUTO)"; INTERVAL_H="$(cfg_get INTERVAL_H)"; [ -n "$INTERVAL_H" ] || INTERVAL_H=24
CONF_REPO="$(cfg_get KIT_REPO)"; [ -n "$CONF_REPO" ] && [ -z "$ART_KIT_REPO" ] && KIT_REPO="$CONF_REPO"

if [ -n "$SETMODE" ]; then
  case "$SETMODE" in
    all|kit|notify|off) cfg_set AUTO "$SETMODE"; [ -n "$(cfg_get INTERVAL_H)" ] || cfg_set INTERVAL_H 24
      echo "自動更新已設為：$SETMODE";;
    show) echo "目前自動更新：${MODE:-尚未設定（等於 off）}";;
    *) echo "模式請用 all、kit、notify、off"; exit 2;;
  esac
  case "$SETMODE" in
    all) echo "  每天最多檢查一次，自動更新本包與你用本包安裝的第三方 skill。";;
    kit) echo "  每天最多檢查一次，只自動更新本包（art-director）。";;
    notify) echo "  只在有新版時提醒你，不會自動更新。要更新時執行：bash update.sh";;
    off) echo "  不會自動檢查。你仍可隨時手動執行：bash update.sh";;
  esac
  exit 0
fi

if [ "$STATUS" = 1 ]; then
  echo "自動更新模式：${MODE:-尚未設定（等於 off）}　檢查間隔：每 $INTERVAL_H 小時"
  if [ -f "$LAST" ]; then echo "上次檢查：$(date -r "$(cat "$LAST")" '+%Y-%m-%d %H:%M' 2>/dev/null || date -d "@$(cat "$LAST")" '+%Y-%m-%d %H:%M' 2>/dev/null)"; else echo "上次檢查：從未"; fi
  echo "本包上次安裝的版本紀錄：$(state_get __kit__ | cut -c1-10)"
  echo "追蹤的第三方倉庫數：$(grep -vc '^__kit__' "$STATE" 2>/dev/null || echo 0)"
  exit 0
fi

# ---- 自動模式：沒設定、設為 off、或還沒到期就直接結束（完全安靜）----
now="$(date +%s)"
if [ "$AUTO" = 1 ]; then
  case "$MODE" in all|kit|notify) ;; *) exit 0;; esac
  if [ "$FORCE" = 0 ] && [ -f "$LAST" ]; then
    last="$(cat "$LAST" 2>/dev/null)"; case "$last" in ''|*[!0-9]*) last=0;; esac
    [ $((now - last)) -lt $((INTERVAL_H * 3600)) ] && exit 0
  fi
fi
RUNMODE="$MODE"; [ "$AUTO" = 0 ] && RUNMODE=all     # 手動執行一律更新全部
[ "$CHECK" = 1 ] && RUNMODE=notify

say() { [ "$AUTO" = 1 ] || printf '%s\n' "$*"; }
command -v git >/dev/null 2>&1 || { say "找不到 git，無法檢查更新。"; exit 0; }

# ---- 鎖：避免兩個視窗同時更新 ----
mkdir -p "$CACHE"
if ! mkdir "$LOCK" 2>/dev/null; then
  if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +30 2>/dev/null)" ]; then rm -rf "$LOCK"; mkdir "$LOCK" 2>/dev/null || exit 0
  else say "另一個更新正在進行，稍後再試。"; exit 0; fi
fi
TMP="$(mktemp -d)"
trap 'rm -rf "$LOCK" "$TMP"; rm -f "$0" 2>/dev/null' EXIT

head_of() { git ls-remote "${GIT_BASE}$1.git" HEAD 2>/dev/null | awk 'NR==1{print $1}'; }
lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }
find_skill_dir() { # find_skill_dir 倉庫路徑 skill名稱
  local repo="$1" want f nm best="" blen=99999 len
  want="$(lower "$2")"
  while IFS= read -r f; do
    nm="$(awk 'BEGIN{n=0} /^---[ \t\r]*$/{n++; if(n==2) exit; next} n==1 && /^name:/{sub(/^name:[ \t]*/,""); gsub(/\r/,""); gsub(/^["'\''"]|["'\''"]$/,""); print; exit}' "$f")"
    if [ "$(lower "$nm")" = "$want" ]; then len=${#f}; if [ "$len" -lt "$blen" ]; then best="$(dirname "$f")"; blen=$len; fi; fi
  done < <(find "$repo" -name SKILL.md -not -path '*/.git/*' -not -path '*/node_modules/*' 2>/dev/null)
  [ -n "$best" ] && printf '%s' "$best"
}
replace_dir() { # replace_dir 新內容資料夾 目標資料夾（先複製到暫存再換，避免做到一半壞掉）
  local src="$1" dst="$2" n="$TMP/new.$RANDOM"
  cp -R "$src" "$n" && rm -rf "$dst" && mv "$n" "$dst"
}
differs() { [ -n "$(diff -rq -x .git -x notebook.md "$1" "$2" 2>&1 | head -1)" ]; }

ensure_cache() { # 確保 $REPO_DIR 是遠端最新的本包內容
  if [ -d "$REPO_DIR/.git" ] && [ "$(git -C "$REPO_DIR" rev-parse HEAD 2>/dev/null)" = "$1" ]; then return 0; fi
  if [ -d "$REPO_DIR/.git" ]; then
    git -C "$REPO_DIR" fetch -q --depth 1 origin HEAD </dev/null 2>/dev/null && git -C "$REPO_DIR" reset -q --hard FETCH_HEAD 2>/dev/null && return 0
  fi
  rm -rf "$REPO_DIR"; git clone -q --depth 1 "${GIT_BASE}$KIT_REPO.git" "$REPO_DIR" </dev/null 2>/dev/null
}

UPDATED=""; AVAIL=""; ERRORS=""

# ---- 1. 本包（art-director）----
KIT_NEW=0
remote="$(head_of "$KIT_REPO")"
if [ -z "$remote" ]; then ERRORS="$ERRORS 連不上本包來源"; say "  ✗ 連不上本包的來源（${KIT_REPO}），稍後再試。"
else
  ensure_cache "$remote"   # 第三方 skill 的清單在這份快取裡，所以不論本包有沒有新版都要確保它存在且是最新
  if [ "$remote" != "$(state_get __kit__)" ]; then
    if [ -f "$REPO_DIR/skills/art-director/SKILL.md" ]; then
      src="$REPO_DIR/skills/art-director"; changed=0
      while IFS= read -r d; do
        [ -n "$d" ] || continue
        if differs "$src" "$d"; then
          changed=1
          if [ "$RUNMODE" = notify ]; then AVAIL="$AVAIL art-director"; break; fi
          keep=""; [ -f "$d/notebook.md" ] && { keep="$TMP/notebook.keep"; cp "$d/notebook.md" "$keep"; }
          # 取代前先備份舊版（保留最近 3 份），萬一有人把自己的檔案放進 skill 資料夾還找得回來
          mkdir -p "$CACHE/backup"; cp -R "$d" "$CACHE/backup/art-director-$(date +%Y%m%d-%H%M%S)-$RANDOM" 2>/dev/null
          ls -1dt "$CACHE"/backup/art-director-* 2>/dev/null | tail -n +4 | while IFS= read -r old; do rm -rf "$old"; done
          replace_dir "$src" "$d" && { [ -n "$keep" ] && cp "$keep" "$d/notebook.md"; }
        fi
      done < <(real_dirs art-director)
      ver="$(cat "$REPO_DIR/VERSION" 2>/dev/null)"
      if [ "$RUNMODE" != notify ]; then
        state_set __kit__ "$remote"
        if [ "$changed" = 1 ]; then UPDATED="$UPDATED art-director(${ver})"; KIT_NEW=1; say "  ✓ 本包（art-director）已更新到 ${ver}，你自己的 notebook.md 已保留"
        else say "  ✓ 本包沒有需要更新的內容"; fi
      else [ "$changed" = 1 ] && say "  • 本包有新版（${ver}）" || say "  ✓ 本包已是最新"; fi
    else ERRORS="$ERRORS 取得本包失敗"; say "  ✗ 取得本包的新版失敗。"; fi
  else say "  ✓ 本包已是最新"; fi
fi

# ---- 1b. 本包附帶的 skill（manifest 裡 repo 欄為 kit:名稱；內容跟著本包走）----
if [ -n "$remote" ] && [ -f "$REPO_DIR/manifest.tsv" ] && { [ "$RUNMODE" = all ] || [ "$RUNMODE" = notify ]; }; then
  while IFS=$'\t' read -r tier group ldir skill repo flags purpose; do
    case "$repo" in kit:*) ;; *) continue;; esac
    ksrc="$REPO_DIR/skills/${repo#kit:}"
    [ -f "$ksrc/SKILL.md" ] || continue
    kstale=0; kfail=0
    while IFS= read -r d; do
      [ -n "$d" ] || continue
      differs "$ksrc" "$d" || continue
      kstale=1
      [ "$RUNMODE" = notify ] && break
      replace_dir "$ksrc" "$d" || kfail=1
    done < <(real_dirs "$ldir" 1)
    [ "$kstale" = 1 ] || continue
    if [ "$RUNMODE" = notify ]; then AVAIL="$AVAIL $ldir"; say "  • $ldir 有新版"; continue; fi
    [ "$kfail" = 0 ] || { ERRORS="$ERRORS $ldir"; continue; }
    UPDATED="$UPDATED $ldir"; say "  ✓ $ldir 已更新"
  done < "$REPO_DIR/manifest.tsv"
fi

# ---- 2. 第三方 skill（只更新「由本包清單安裝、在各 AI 工具資料夾裡的真實資料夾」；連結不動）----
if [ "$RUNMODE" = all ] || [ "$RUNMODE" = notify ]; then
  MANI="$REPO_DIR/manifest.tsv"
  if [ "$RUNMODE" = notify ] && [ ! -f "$MANI" ]; then
    git clone -q --depth 1 "${GIT_BASE}$KIT_REPO.git" "$TMP/kit" 2>/dev/null && MANI="$TMP/kit/manifest.tsv"
  fi
  if [ -f "$MANI" ]; then
    : > "$TMP/rows"; : > "$TMP/repos"
    while IFS=$'\t' read -r tier group ldir skill repo flags purpose; do
      case "$tier" in '#'*|'') continue;; esac
      case "$repo" in kit:*|manual:*) continue;; esac
      if [ -n "$(real_dirs "$ldir" 1)" ]; then
        printf '%s\t%s\t%s\n' "$ldir" "$skill" "$repo" >> "$TMP/rows"; echo "$repo" >> "$TMP/repos"
      fi
    done < "$MANI"
    sort -u "$TMP/repos" > "$TMP/repos.u"
    mkdir -p "$TMP/heads"
    while IFS= read -r r; do ( head_of "$r" > "$TMP/heads/$(printf '%s' "$r" | tr '/' '_')" ) & done < "$TMP/repos.u"
    wait
    TP_UPD=0
    while IFS= read -r r; do
      h="$(cat "$TMP/heads/$(printf '%s' "$r" | tr '/' '_')" 2>/dev/null)"
      [ -n "$h" ] || { say "  - 連不上 ${r}，略過"; continue; }
      [ "$h" = "$(state_get "$r")" ] && continue
      rd="$TMP/clone.$(printf '%s' "$r" | tr '/' '_')"
      git clone -q --depth 1 "${GIT_BASE}$r.git" "$rd" </dev/null 2>/dev/null || { say "  - 下載 $r 失敗，略過"; continue; }
      while IFS=$'\t' read -r ldir skill repo; do
        [ "$repo" = "$r" ] || continue
        sdir="$(find_skill_dir "$rd" "$skill")"
        [ -n "$sdir" ] || continue
        # 同一個 skill 可能在好幾個 AI 工具的資料夾裡各有一份真實資料夾（含 Windows 上 Claude Code 的複製），全部一起換
        stale=0; failed=0
        while IFS= read -r d; do
          [ -n "$d" ] || continue
          differs "$sdir" "$d" || continue
          stale=1
          [ "$RUNMODE" = notify ] && break
          replace_dir "$sdir" "$d" || failed=1
        done < <(real_dirs "$ldir" 1)
        [ "$stale" = 1 ] || continue
        if [ "$RUNMODE" = notify ]; then AVAIL="$AVAIL $ldir"; say "  • $ldir 有新版"; continue; fi
        [ "$failed" = 0 ] || { ERRORS="$ERRORS $ldir"; continue; }
        UPDATED="$UPDATED $ldir"; TP_UPD=$((TP_UPD+1)); say "  ✓ $ldir 已更新"
      done < "$TMP/rows"
      [ "$RUNMODE" = notify ] || state_set "$r" "$h"
    done < "$TMP/repos.u"
    [ "$TP_UPD" = 0 ] && [ -z "$AVAIL" ] && say "  ✓ 第三方 skill 都是最新（共追蹤 $(wc -l < "$TMP/rows" | tr -d ' ') 個）"
  else say "  - 找不到本包清單，略過第三方 skill 的更新。"; fi
fi

echo "$now" > "$LAST" 2>/dev/null

# ---- 結果 ----
PN=""
if [ "$KIT_NEW" = 1 ]; then   # 本包有更新：看看新版有沒有新的整合項目要問使用者
  PYC=""; for c in python3 python py; do   # 逐一試跑：Windows 的 python3 常是會跳到商店的假檔
    command -v "$c" >/dev/null 2>&1 && "$c" -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" >/dev/null 2>&1 && { PYC="$c"; break; }
  done
  for r in $ROOTS; do
    d="$HOME/$r/art-director"
    if [ -n "$PYC" ] && [ -f "$d/scripts/setup.py" ]; then PN="$("$PYC" "$d/scripts/setup.py" --pending --brief 2>/dev/null)"; "$PYC" "$d/scripts/setup.py" --write-launcher >/dev/null 2>&1; break; fi
  done
fi
if [ "$AUTO" = 1 ]; then
  [ -n "$UPDATED" ] && echo "【自動更新】已更新：$(printf '%s' "$UPDATED" | sed 's/^ //;s/ /、/g')。請重新開啟 AI 工具後生效。"
  [ -n "$PN" ] && [ -n "$UPDATED" ] && echo "【等你決定】$PN"
  [ -n "$AVAIL" ] && echo "【更新提醒】有新版可更新：$(printf '%s' "$AVAIL" | sed 's/^ //;s/ /、/g')。要更新請執行：bash $ART_UPDATE_SELF"
  exit 0
fi
say
if [ -n "$UPDATED" ]; then say "已更新：$(printf '%s' "$UPDATED" | sed 's/^ //;s/ /、/g')。請重新開啟 AI 工具後生效。"
elif [ -n "$AVAIL" ]; then say "有新版可更新：$(printf '%s' "$AVAIL" | sed 's/^ //;s/ /、/g')。執行 bash $ART_UPDATE_SELF 即可更新。"
else say "沒有需要更新的項目。"; fi
[ -n "$PN" ] && say "$PN"
[ -n "$ERRORS" ] && say "（過程中有問題：${ERRORS}）"
exit 0
