# 需求對應製作路線

「已驗證」指在這台機器上實測過一次以上；「未驗證」是合理推論，用之前先小量試。

| 需要什麼 | 路線 | 備註 |
|---|---|---|
| 公司／產品既有 LOGO | 若已啟用通用素材資料夾（`profile.py assets show`），只用那裡的版本 | 不重畫、不生成、不從網路抓 |
| 系統畫面、操作截圖 | 真實截圖（Chrome 無頭模式或瀏覽器工具），已去識別化 | 絕不用生圖模型假造系統畫面 |
| 圖上要精確的文字、數字、中文 | **HTML 或 SVG 排版，Chrome 無頭模式截成 PNG**；背景用 AI 圖 | 已驗證：中文字完全正確。見下方指令 |
| 流程圖、架構圖、關係圖 | SVG／Mermaid／HTML（create-svg-illustrations、mermaid-diagrams、c4-architecture） | 生圖模型畫不出可靠的結構 |
| 資料圖表 | dataviz skill 或 HTML | |
| 向量 icon、LOGO 標誌（新品牌） | svg-logo-designer、brand-identity | |
| 情境插圖、扁平向量風 | `lucid`（白底乾淨，易去背）、`k9`、`dev`、`phoenix`，看 models.md | 先 2–3 張樣稿再定稿 |
| 寫實照片風背景、氛圍圖 | `k4`（最寫實）、`dev`、`phoenix` | 要疊文字就在提示詞預留乾淨區域（未驗證效果） |
| 抽象或漸層背景、草稿 | `schnell`、`k4` | 最省額度 |
| 改色、換風格、延伸一張既有的圖 | `k9` 或 `dev` 加單張 `--ref` | 已驗證（k9 改色成功） |
| 把主體放進另一個場景 | `imgtool overlay`，主體先 `rmbg` 或 `keyout` | 多參考圖合成會變形，已驗證失敗 |
| 去背 | 純色背景且主體沒有陰影用 `keyout`；背景複雜、是照片、或主體有陰影用 `rmbg` | 已驗證；`keyout --shrink` 去不掉陰影，只能去薄邊；人像毛髮效果未測 |
| 同風格的多張拼成一張 | `imgtool fit` 統一尺寸再 `grid` | 已驗證 |
| 影片鏡頭（由靜態圖）、轉場、配樂、匯出 | ffmpeg `zoompan`、`xfade`、混音，見 video.md 與 animation.md | 已驗證（轉場只驗證過兩段） |
| 找開放授權的音樂、音效、圖片 | `scripts/openverse.py`（Openverse API，免金鑰） | 已驗證搜尋與下載；CC BY 要署名，下載前先問使用者 |
| 動畫的時長、緩動曲線、進出場編排 | motion-design skill（已安裝時先載入）；流程見 animation.md | 純文字 skill |
| 影片裡的文字與 UI 動畫 | Remotion（remotion-best-practices） | 未在本流程驗證 |
| 海報、藝術視覺 | canvas-design，或 AI 背景加 HTML 排版 | Canva 連接器額度有限，已知用不了幾張 |
| 像素或遊戲素材 | pixel-art-sprites、create-game-assets | |
| 圖生影片 | 帳號內沒有此類模型；Google 付費服務未測 | 先用 ffmpeg 鏡頭運動做 |

## 判斷順序

1. 素材庫有沒有？有就用。
2. 需要精確（文字、LOGO、UI、數字、結構）？是 → 不用生圖模型，走 HTML／SVG／截圖／素材庫。
3. 要質感與氛圍？是 → 生圖，再後製。
4. 同一頁混合：AI 負責背景與插圖，HTML 負責文字，素材庫負責 LOGO，最後合成。

## 指令：HTML 轉圖

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu \
  --hide-scrollbars --window-size=1920,1080 --screenshot="$PWD/out.png" "file://$PWD/page.html"
```

Windows 的 Chrome 路徑通常是 `C:\Program Files\Google\Chrome\Application\chrome.exe`，Linux 是 `google-chrome`（兩者未驗證，參數相同）。頁面尺寸用 CSS 固定成與視窗相同（`html,body{width:1920px;height:1080px;overflow:hidden}`），背景圖用相對路徑。終端機會印出 CVDisplayLink 等 ERROR，是無害雜訊，只要輸出檔存在且大小正常就沒問題。中文字體用 `"PingFang TC"`。要透明背景，加 `--default-background-color=00000000` 並且頁面不要設背景（未驗證）。

## 範例：AI 背景加準確文字

1. `gen.py` 用 `dev` 生一張有大片乾淨區域的 16:9 背景。
2. HTML：背景圖滿版，加一層由左到右的深色漸層保證文字對比，標題與副標用 CSS 排版。
3. Chrome 截圖。實測結果：中文標題銳利正確，背景是模型生成的會議室。
