#!/usr/bin/env bash
# 第一次設定 Cloudflare Workers AI 憑證（免費帳號即可）。
# 憑證只存在你自己電腦的 ~/.config/cloudflare-ai/（權限 600），不會寫進專案或 skill。
# 用法：bash setup-cloudflare.sh
# 注意：要在真正的終端機裡執行，不能在 Claude 聊天框的 ! 模式（那裡收不到鍵盤輸入）。

CFG="$HOME/.config/cloudflare-ai"
HERE="$(cd "$(dirname "$0")" && pwd)"

cat <<'EOF'
=== Cloudflare Workers AI 設定 ===
需要兩樣東西：Account ID 與 API Token。步驟：
  1. 到 https://dash.cloudflare.com/sign-up 註冊（免費，不用信用卡）。
  2. 登入後左側選單：AI → Workers AI → 點「Use REST API」。
  3. 那一頁會顯示 Account ID（32 碼英數字）。
  4. 點「Create a Workers AI API Token」，確認權限是 Workers AI 的 Read 與 Edit，建立。
     Token 只會顯示一次，請先別關掉頁面。
免費方案每天有 10,000 neurons 的額度，所有模型共用。
EOF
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
  echo "請回 Cloudflare 重新建立 Token 並複製，再執行一次。"; exit 1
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
"$PY" -I "$HERE/gen.py" --list-models
RC=$?
if [ "$RC" = 0 ]; then
  echo "驗證成功：憑證有效，上面是你的帳號目前可用的生圖模型。"
elif [ "$RC" = 10 ]; then
  rm -f "$CFG/account-id" "$CFG/api-token"
  echo "已移除剛才存的憑證（它們不能用）。請回 Cloudflare 確認 Account ID，並重新建立 Workers AI Token（Read＋Edit），再執行一次。"
  exit 1
elif [ "$RC" = 11 ]; then
  echo "憑證已存好，但目前連不上 Cloudflare，無法驗證。網路正常後可再執行："
  echo "  python3 -I \"$HERE/gen.py\" --list-models"
  exit 1
else
  echo "驗證時發生未預期的錯誤（代碼 $RC）。"; exit 1
fi
