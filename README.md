# 美術 Skill 共享包

> **開發中（0.1.0-dev），尚未是最終版。** 內容與介面可能隨時變動，請不要當成定稿。
> 作者：Benny Lin　｜　遇到問題請聯絡：benny940718@gmail.com
> 授權：**僅限個人使用，不得複製或轉散布**，詳見 [LICENSE.md](LICENSE.md)。

給 Claude Code 用的美術工具組：一次裝好設計、品牌、插圖、影片相關的 skill，再加上一套「自己規劃要哪些圖、用免費模型生圖、後製合成」的流程（`art-director`）。

包含 **8 個核心 skill + 22 個選用 skill + 1 個自帶的 `art-director`**。第三方 skill 都是從作者的 GitHub 倉庫安裝，本包不轉載它們的內容。

## 三步上手

需要先有 Node.js 18+、git、python3（macOS／Linux；Windows 用 Git Bash 或 WSL，未測）。

```bash
git clone https://github.com/shirowhitee/art-director-kit.git
cd art-director-kit
bash install.sh --list          # 先看清單，不安裝
bash install.sh                 # 裝核心，再逐組詢問要不要裝選用的
bash ~/.claude/skills/art-director/scripts/setup-cloudflare.sh   # 設定免費生圖帳號（約 5 分鐘）
```

裝完重新開啟 Claude Code。想讓 Claude 看到設計任務就自動用這些 skill，把 [CLAUDE-snippet.md](CLAUDE-snippet.md) 的內容貼進 `~/.claude/CLAUDE.md`。

常用選項：`--core` 只裝核心、`--with video,game` 指定選用組、`--all` 全部、`--dry-run` 只顯示會做什麼、`--with-rmbg` 同時下載去背模型。

## Skill 清單

### 核心（預設安裝）

**視覺設計與 UI**（組名 `design`）

| skill | 用途 | 來源 |
|---|---|---|
| `frontend-design` | 做出有辨識度、不像模板的網頁與元件介面 | [anthropics/skills](https://github.com/anthropics/skills) |
| `ui-ux-pro-max` | UI/UX 資料庫：風格、配色、字體組合、UX 準則 | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) |
| `impeccable` | 設計、審查、潤飾、動畫、可及性與文案的整修流程 | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) |
| `web-design-guidelines` | 依 Web 介面準則審查現有 UI | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) |

**品牌與標誌**（組名 `brand`）

| skill | 用途 | 來源 |
|---|---|---|
| `brand-identity` | 品牌視覺識別簡報：標誌方向、色彩、字體 | [arnabbagxd/brand-building-skills](https://github.com/arnabbagxd/brand-building-skills) |
| `svg-logo-designer` | 由描述產出多版本 SVG 標誌 | [rknall/claude-skills](https://github.com/rknall/claude-skills) |

**插圖與海報**（組名 `illustration`）

| skill | 用途 | 來源 |
|---|---|---|
| `create-svg-illustrations` | 做 SVG 插圖與示意圖，可嵌入簡報與文件 | [narumiruna/skills](https://github.com/narumiruna/skills) |
| `canvas-design` | 做海報與靜態視覺（PNG／PDF） | [anthropics/skills](https://github.com/anthropics/skills) |

### 選用（依需要安裝）

**影片**（組名 `video`）

| skill | 用途 | 來源 |
|---|---|---|
| `remotion-best-practices` | 用 React／Remotion 做影片的總路由 | [remotion-dev/skills](https://github.com/remotion-dev/skills) |
| `remotion-create` | 新建 Remotion 影片專案 | [remotion-dev/skills](https://github.com/remotion-dev/skills) |
| `remotion-render` | 渲染與匯出 Remotion 影片 | [remotion-dev/skills](https://github.com/remotion-dev/skills) |
| `remotion-captions` | 影片字幕、轉錄與字幕動畫 | [remotion-dev/skills](https://github.com/remotion-dev/skills) |
| `video-editing` | 真實影片素材的剪輯與 ffmpeg 後製 | [affaan-m/ecc](https://github.com/affaan-m/ecc) |
| `lemo-opuscar` | 以指定風格（水墨、水彩、浮世繪等）用程式做短片 | [lemomo-ai/lemo-opuscar](https://github.com/lemomo-ai/lemo-opuscar) |

**網頁品質與整修**（組名 `webqa`）

| skill | 用途 | 來源 |
|---|---|---|
| `baseline-ui` | 快速拋光間距、層級、字體等小問題 | [ibelick/ui-skills](https://github.com/ibelick/ui-skills) |
| `improve-ui` | 審計既有介面並寫成改善計畫 | [ibelick/ui-skills](https://github.com/ibelick/ui-skills) |
| `create-design-md` | 從現有網站或專案反推 DESIGN.md 設計系統 | [ibelick/ui-skills](https://github.com/ibelick/ui-skills) |
| `fixing-accessibility` | 審查並修正無障礙問題 | [ibelick/ui-skills](https://github.com/ibelick/ui-skills) |
| `fixing-metadata` | 審查並修正 meta、Open Graph、SEO 標籤 | [ibelick/ui-skills](https://github.com/ibelick/ui-skills) |
| `fixing-motion-performance` | 審查並修正動畫卡頓 | [ibelick/ui-skills](https://github.com/ibelick/ui-skills) |

**圖表與架構圖**（組名 `diagrams`）

| skill | 用途 | 來源 |
|---|---|---|
| `mermaid-diagrams` | 流程圖、時序圖、ER 圖等 Mermaid 圖 | [softaworks/agent-toolkit](https://github.com/softaworks/agent-toolkit) |
| `c4-architecture` | C4 架構圖（情境、容器、元件） | [softaworks/agent-toolkit](https://github.com/softaworks/agent-toolkit) |

**遊戲美術**（組名 `game`）

| skill | 用途 | 來源 |
|---|---|---|
| `pixel-art-sprites` | 像素美術與 sprite 動畫 | [omer-metin/skills-for-antigravity](https://github.com/omer-metin/skills-for-antigravity) |
| `create-game-assets` | 遊戲美術素材規劃、風格聖經、tileset | [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) |
| `game-ui-design` | 遊戲 HUD 與選單介面設計 | [omer-metin/skills-for-antigravity](https://github.com/omer-metin/skills-for-antigravity) |
| `game-ui-ux` | 遊戲介面的版面、導覽與縮放 | [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) |
| `game-feel` | 打擊感、畫面震動等遊戲手感 | [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) |
| `shader-programming` | Shader 特效 | [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) |

**其他設計**（組名 `misc`）

| skill | 用途 | 來源 |
|---|---|---|
| `baoyu-infographic` | 資訊圖表（需要點陣圖生成後端，見 README 注意事項） | [jimliu/baoyu-skills](https://github.com/jimliu/baoyu-skills) |
| `sleek-design-mobile-apps` | 行動 App 介面設計（Sleek） | [sleekdotdesign/agent-skills](https://github.com/sleekdotdesign/agent-skills) |

### 本包自帶：`art-director`（美術總監流程）

不是從網路下載，而是放在 `skills/art-director/`。內容：

- **流程**：先規劃整個成品要哪些圖，再替每張選製作路線、做樣稿、自己看圖審稿、後製、放進實際頁面驗證。
- **路線決策表**：需要精確的東西（圖上文字、LOGO、系統畫面、流程圖）不交給生圖模型，改用 HTML／SVG／截圖；要質感才生圖。
- **模型矩陣**：Cloudflare Workers AI 上 6 個生圖模型的實測比較（速度、尺寸、繁中文字、擅長與弱點）。
- **腳本**：`gen.py`（多模型生圖與單張參考圖編輯）、`imgtool.py`（去背、裁切、縮放、疊圖、拼貼、圓角、轉檔）、`bench.py`（新模型出現時重新比較）。
- **筆記**：`notebook.md` 是會自己成長的經驗筆記，Claude 每次做完任務會把實測過的技術發現寫進去。

## 工具與前置條件

| 項目 | 用在 | 必要性 | 取得方式 |
|---|---|---|---|
| Node.js 18+、git | 安裝第三方 skill（`npx skills`） | 必要 | nodejs.org、git-scm.com |
| python3 | `art-director` 的生圖與後製腳本 | 必要 | python.org |
| Pillow、numpy | 後製工具（裁切、合成、拼貼、摳純色背景） | 必要 | 安裝腳本會詢問並 `pip install --user` |
| Cloudflare 免費帳號 | 生圖 | 要用生圖才需要 | 設定腳本會帶你申請 Account ID 與 Token |
| onnxruntime + `u2net.onnx` 模型（約 168 MB） | 任意背景去背 | 選用 | `bash install.sh --with-rmbg`，下載前會顯示來源與大小，並驗證 MD5 |
| ffmpeg | 靜態圖做影片鏡頭、剪輯 | 做影片才需要 | macOS：`brew install ffmpeg` |
| Google Chrome | HTML 排版轉成圖（精確文字用） | 選用 | 一般已安裝 |
| Canva 連接器 | 生成設計稿、去背、調整尺寸 | 選用 | 在 Claude 的連接器設定裡連接 Canva；額度有限，作者實際用只能生很少幾張 |

### 生圖模型（Cloudflare Workers AI，免費額度）

作者 2026-11-30 在自己帳號的單次實測，你的結果可能不同，先跑 `python3 -I ~/.claude/skills/art-director/scripts/gen.py --list-models` 看你的帳號有哪些。

| 別名 | 適合 |
|---|---|
| `k9`（預設） | 乾淨扁平插圖、通用、單張圖編輯 |
| `k4` | 寫實照片感最好、速度快 |
| `dev` | 最精緻、儀表板與 UI 感最好，是唯一在圖內寫對繁體中文短標題的（單次），但最慢 |
| `phoenix` | 構圖豐富、對比強，可自訂尺寸與反向提示詞 |
| `lucid` | 白底扁平插圖（好去背）、景深漂亮 |
| `schnell` | 最快最省額度，草稿用，只有 1024 方圖 |

## 使用方式範例

- 「幫我的產品介紹頁做三張情境插圖，風格跟頁面配色一致」→ `art-director` 先列圖片清單、選模型與尺寸、做樣稿給你挑、去背合成、放進頁面截圖驗證。
- 「把這張圖的主體去背，放到另一張背景的右下角」→ `imgtool.py rmbg` 加 `overlay`。
- 「做一張有準確中文標題的封面」→ AI 生背景，標題由 HTML 排版，Chrome 截圖。

## 注意事項

- **免費額度很小**：Cloudflare 免費方案每天 10,000 neurons，所有模型共用。作者做一輪 6 模型 × 3 題加幾個測試（約 26 張）就用完。流程已設計成便宜模型探索、定稿才用貴的。額度用完時腳本會明確說明並停止，隔天再用。
- **資料外送**：生圖的提示詞會送到 Cloudflare。不要放客戶名稱、內部資料或未去識別化的內容。免費方案的資料處理條款作者沒有查證，公司使用前請先確認資安規範。
- **商用授權**：生成圖的商用授權作者沒有確認，用於對外成品前請自行確認 Cloudflare 與模型提供者的條款。
- **LOGO 與文字**：公司與產品的官方 LOGO 一律用官方檔案，不要讓生圖模型畫或重畫；圖上的文字也不交給生圖模型。
- **第三方 skill 的信任**：清單裡的 skill 是各作者的社群作品，安裝的是倉庫最新版，本包沒有固定版本，部分含腳本。公司內部使用前建議先看過內容，或查 skills.sh 上的安全掃描。
- **`baoyu-infographic`**：它只接受點陣圖生成後端，而 `art-director` 的 Cloudflare 流程不會被它自動使用，所以預設放在選用組、不建議一開始就裝。
- **平台**：作者只在 macOS 測過。Windows 的 Chrome 路徑與 `ffmpeg` 安裝方式不同，相關說明已寫在 `art-director` 的 references，但沒有實測。
- **`notebook.md`**：裡面的「已驗證」是作者的單次實測，當起點用。你的環境不同，結論不同就直接改寫。

## 更新與移除

```bash
git pull                                 # 取得本包的新版（開發中，會持續更新）
npx skills update -g                     # 更新第三方 skill 到最新版
bash install.sh --core                   # 更新 art-director（會保留你自己的 notebook.md）
npx skills remove <skill 名稱> -g        # 移除某個第三方 skill
rm -r ~/.claude/skills/art-director      # 移除 art-director
```

憑證在 `~/.config/cloudflare-ai/`（權限 600），不要提交到任何倉庫、不要貼進對話。

## 檔案

```
install.sh              安裝腳本
manifest.tsv            清單（安裝腳本與本文件的資料來源，要增減 skill 改這裡）
CLAUDE-snippet.md       貼進 ~/.claude/CLAUDE.md 的自動調用規則
skills/art-director/    自帶的美術總監流程與腳本
```
