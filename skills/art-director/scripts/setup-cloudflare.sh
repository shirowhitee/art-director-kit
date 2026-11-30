#!/usr/bin/env bash
# 第一次設定 Cloudflare Workers AI 憑證（免費帳號即可）。
# 憑證只存在你自己電腦的 ~/.config/cloudflare-ai/（權限 600），不會寫進專案或 skill。
#
# 用法：bash setup-cloudflare.sh
# 如果在沒有鍵盤輸入的地方執行（例如 AI 工具的聊天視窗），腳本會自動開一個新的終端機視窗接手。

CFG="$HOME/.config/cloudflare-ai"
HERE="$(cd "$(dirname "$0")" && pwd)"
SELF="$HERE/$(basename "$0")"

is_tty() { [ "${ART_KIT_INTERACTIVE:-0}" = 1 ] || [ -t 0 ]; }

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
  echo "  bash \"$SELF\""
  exit 1
fi

cat <<'EOF'
=== Cloudflare Workers AI 設定（免費，不用信用卡）===
需要兩樣東西：Account ID 與 API Token。步驟：
  1. 註冊或登入 Cloudflare（https://dash.cloudflare.com/sign-up）。
  2. 登入後左側選單：AI → Workers AI → 點「Use REST API」。
  3. 那一頁會顯示 Account ID（32 碼英數字），先複製起來。
  4. 點「Create a Workers AI API Token」，確認權限有 Workers AI 的 Read 與 Edit，按「Create API Token」。
     Token 只會顯示一次，請先別關掉頁面。
免費方案每天有 10,000 neurons 的額度，所有模型共用。
EOF
echo
read -r -p "要我幫你打開 Cloudflare 登入頁嗎？[Y/n] " a
case "$a" in n|N|no|NO) ;; *)
  open_url "https://dash.cloudflare.com/?to=/:account/ai/workers-ai" || echo "（無法自動開啟瀏覽器，請自己開啟上面的網址）"
  echo "如果登入後沒有直接跳到 Workers AI，請從左側選單：AI → Workers AI。"
  echo;;
esac
echo "貼上的小技巧：macOS 用 Cmd+V；Windows（Git Bash）用 Shift+Insert 或在視窗上按右鍵；Linux 用 Ctrl+Shift+V。"
echo "貼上 Token 時畫面不會顯示任何字，這是正常的，貼完直接按 Enter。"
echo
read -r -p "1/2 貼上 Account ID 後按 Enter（會顯示出來）: " ACCT
read -r -s -p "2/2 貼上 API Token 後按 Enter（貼上時不會顯示）: " TOKEN
echo
ACCT="$(printf '%s' "$ACCT" | tr -d '[:space:]')"
TOKEN="$(printf '%s' "$TOKEN" | tr -d '[:space:]')"

if ! printf '%s' "$ACCT" | grep -Eq '^[0-9a-f]{32}$'; then
  echo "沒有儲存：Account ID 應該是 32 位英數字（目前長度 ${#ACCT}）。請重新執行。"; exit 1
fi
if [ "${#TOKEN}" -lt 20 ] || [ "$TOKEN" = "$ACCT" ]; then
  echo "沒有儲存：Token 看起來不對（長度 ${#TOKEN}，或與 Account ID 相同）。"
  echo "最常見的原因：第二次貼的還是 Account ID。請回 Cloudflare 重新建立 Token、按它的複製鈕，再執行一次。"; exit 1
fi

umask 077
mkdir -p "$CFG"
printf '%s' "$ACCT" > "$CFG/account-id"
printf '%s' "$TOKEN" > "$CFG/api-token"
chmod 600 "$CFG/account-id" "$CFG/api-token"
unset ACCT TOKEN
echo "已儲存到 $CFG（權限 600）。"

echo "驗證中…"
PY="$(command -v python3 || command -v python)"
if [ -z "$PY" ]; then echo "找不到 python3，略過驗證。"; exit 0; fi
"$PY" "$HERE/gen.py" --list-models
RC=$?
if [ "$RC" = 0 ]; then
  echo "驗證成功：憑證有效，上面是你的帳號目前可用的生圖模型。"
elif [ "$RC" = 10 ]; then
  rm -f "$CFG/account-id" "$CFG/api-token"
  echo "已移除剛才存的憑證（它們不能用）。請回 Cloudflare 確認 Account ID，並重新建立 Workers AI Token（Read＋Edit），再執行一次。"
  exit 1
elif [ "$RC" = 11 ]; then
  echo "憑證已存好，但目前連不上 Cloudflare，無法驗證。網路正常後可再執行："
  echo "  python3 \"$HERE/gen.py\" --list-models"
  exit 1
else
  echo "驗證時發生未預期的錯誤（代碼 $RC）。"; exit 1
fi
