#!/usr/bin/env bash
# 設定 Cloudflare Workers AI 憑證（選填，免費帳號即可）。
# 憑證只存在你自己電腦的 ~/.config/cloudflare-ai/（權限 600），不會寫進專案或 skill。
#
# 用法：bash setup-cloudflare.sh
# 輸入錯了不會結束：會告訴你哪裡不對，按 Enter 就能重新輸入，輸入 q 才離開。
# 想隨時重來（不用問 AI）：bash ~/.config/art-kit/setup
# 如果在沒有鍵盤輸入的地方執行（例如 AI 工具的聊天視窗），腳本會自動開一個新的終端機視窗接手。

CFG="$HOME/.config/cloudflare-ai"
HERE="$(cd "$(dirname "$0")" && pwd)"
SELF="$HERE/$(basename "$0")"
HINT="bash ~/.config/art-kit/setup"

is_tty() { [ "${ART_KIT_INTERACTIVE:-0}" = 1 ] || [ -t 0 ]; }

relaunch_in_terminal() {
  local cmd esc t
  cmd="ART_KIT_RELAUNCHED=1 $(printf '%q ' "$@")"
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

open_url() {
  case "$(uname -s)" in
    Darwin) open "$1" >/dev/null 2>&1;;
    Linux) xdg-open "$1" >/dev/null 2>&1;;
    MINGW*|MSYS*|CYGWIN*) start "" "$1" >/dev/null 2>&1 || explorer "$1" >/dev/null 2>&1;;
    *) return 1;;
  esac
}

if ! is_tty; then
  echo "這裡不是可以打字的終端機（例如在聊天視窗的 ! 模式），我幫你開一個新的終端機視窗…"
  if relaunch_in_terminal bash "$SELF"; then
    echo "已開啟新的終端機視窗，請到那個視窗繼續。"; exit 0
  fi
  echo "無法自動開啟終端機。請自己開一個終端機（作法見 TUTORIAL.md 的「開啟終端機」），再執行："
  echo "  $HINT"
  exit 1
fi

# 結束時一定把終端機的回顯恢復；從自動開啟的視窗執行時，再停一下，免得視窗一閃就關掉、看不到訊息
cleanup() {
  stty echo 2>/dev/null
  if [ "${ART_KIT_RELAUNCHED:-0}" = 1 ]; then echo; read -r -p "按 Enter 關閉這個視窗" _; fi
}
trap cleanup EXIT

PY="$(command -v python3 || command -v python)"

cat <<'EOF'
=== Cloudflare Workers AI 設定（選填，免費，不用信用卡）===
需要兩樣東西：Account ID 與 API Token。步驟：
  1. 註冊或登入 Cloudflare（https://dash.cloudflare.com/sign-up）。
  2. 登入後左側選單：AI → Workers AI → 點「Use REST API」。
  3. 那一頁會顯示 Account ID（32 碼英數字），先複製起來。
  4. 點「Create a Workers AI API Token」，確認權限有 Workers AI 的 Read 與 Edit，按「Create API Token」。
     Token 只會顯示一次，請先別關掉頁面。
免費方案每天有 10,000 neurons 的額度，所有模型共用。

輸入錯了沒關係：我會告訴你哪裡不對，按 Enter 就能重新輸入，輸入 q 才會離開。
EOF
echo

if [ -f "$CFG/account-id" ] && [ -f "$CFG/api-token" ]; then
  echo "你已經設定過 Cloudflare 憑證。"
  read -r -p "要重新設定嗎？（例如先前貼錯了）[y/N] " a
  case "$a" in y|Y|yes) ;; *) echo "保留原本的設定。"; exit 0;; esac
fi

read -r -p "要我幫你打開 Cloudflare 登入頁嗎？[Y/n] " a
case "$a" in n|N|no|NO) ;; *)
  open_url "https://dash.cloudflare.com/?to=/:account/ai/workers-ai" || echo "（無法自動開啟瀏覽器，請自己開啟上面的網址）"
  echo "如果登入後沒有直接跳到 Workers AI，請從左側選單：AI → Workers AI。"
  echo;;
esac
echo "貼上的小技巧：macOS 用 Cmd+V；Windows（Git Bash）用 Shift+Insert 或在視窗上按右鍵；Linux 用 Ctrl+Shift+V。"
echo "貼上 Token 時畫面不會顯示任何字，這是正常的；貼完會告訴你收到幾個字元，再按 Enter。"

retry_or_quit() { # $1 = 訊息
  echo "✗ $1"
  echo "  沒關係，輸入錯了可以重來。"
  read -r -p "  按 Enter 重新輸入，輸入 q 離開： " r
  case "$r" in q|Q) echo "已離開。想繼續時隨時執行：$HINT"; exit 1;; esac
}

while true; do
  echo
  read -r -p "1/2 貼上 Account ID 後按 Enter（會顯示出來；輸入 q 離開）: " ACCT
  case "$ACCT" in q|Q) echo "已離開。想繼續時隨時執行：$HINT"; exit 1;; esac
  ACCT="$(printf '%s' "$ACCT" | tr -d '[:space:]')"
  if ! printf '%s' "$ACCT" | grep -Eq '^[0-9a-f]{32}$'; then
    retry_or_quit "Account ID 應該是 32 位英數字（你貼的長度是 ${#ACCT}）。請回 Cloudflare 的 Workers AI → Use REST API 頁面複製。"; continue
  fi
  # 先關掉回顯再顯示提示：就算在提示出現之前就貼上，Token 也不會被顯示在畫面上
  stty -echo 2>/dev/null
  printf '%s' "2/2 貼上 API Token 後按 Enter（貼上時不會顯示）: "
  read -r TOKEN; echo
  stty echo 2>/dev/null
  TOKEN="$(printf '%s' "$TOKEN" | tr -d '[:space:]')"
  echo "  已收到 ${#TOKEN} 個字元（結尾 …${TOKEN: -4}）"
  if [ "${#TOKEN}" -lt 20 ] || [ "$TOKEN" = "$ACCT" ]; then
    retry_or_quit "Token 看起來不對（長度 ${#TOKEN}，或與 Account ID 相同）。最常見的原因是第二次貼的還是 Account ID；請回 Cloudflare 重新建立 Token，按它旁邊的複製鈕。"; continue
  fi

  umask 077
  mkdir -p "$CFG"; chmod 700 "$CFG" 2>/dev/null
  printf '%s' "$ACCT" > "$CFG/account-id"
  printf '%s' "$TOKEN" > "$CFG/api-token"
  chmod 600 "$CFG/account-id" "$CFG/api-token"
  unset TOKEN
  echo "已儲存到 ${CFG}（權限 600）。驗證中…"

  if [ -z "$PY" ]; then echo "找不到 python3，略過驗證。"; exit 0; fi
  "$PY" "$HERE/gen.py" --list-models
  RC=$?
  if [ "$RC" = 0 ]; then
    echo "✓ 驗證成功：憑證有效，上面是你的帳號目前可用的生圖模型。"
    exit 0
  elif [ "$RC" = 10 ]; then
    rm -f "$CFG/account-id" "$CFG/api-token"
    retry_or_quit "Cloudflare 說這組憑證不對，或 Token 缺少 Workers AI 的 Read／Edit 權限。剛才存的已經移除。請確認 Account ID，並重新建立 Workers AI Token（Read＋Edit）。"; continue
  elif [ "$RC" = 11 ]; then
    echo "憑證已存好，但目前連不上 Cloudflare，無法驗證。網路正常後可再執行：$HINT"
    exit 0
  else
    echo "驗證時發生未預期的錯誤（代碼 ${RC}）。憑證已存好；可以稍後再執行 $HINT 檢查。"; exit 1
  fi
done
