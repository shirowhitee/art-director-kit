# 美術 Skill 共享包

> **版本 1.1.1。** 已知限制見下方「已實測與未實測」：Windows 只有一次同事試跑、Linux 與 OpenAI 轉接器尚未實測。
> 作者：Benny Lin　｜　遇到問題請聯絡：benny940718@gmail.com
> 授權：**僅限個人使用，不得複製或轉散布**，詳見 [LICENSE.md](LICENSE.md)。

給 AI 程式助理用的美術工具組。一次裝好設計、簡報、網站設計、影片相關的 skill，再加上一套「自己規劃要哪些圖、用免費模型生圖、後製合成」的流程（`art-director`）。

- **不只支援 Claude。** 安裝時可以選要裝進哪些 AI 工具：Claude Code、OpenAI Codex、Cursor、Gemini CLI、GitHub Copilot、Windsurf 等約 70 種（由 `npx skills` 支援）。
- **安裝時勾選要哪些。** 共 36 個第三方 skill（預設只勾 4 個美術與品牌），簡報（PPT）、網站設計、影片等都是延伸，由你勾選。
- **不一定要 Node.js。** 用 Claude Code、Codex、Cursor 時，預設用輕量方式（git 直接下載），不需要、也不會下載 Node.js；只有選了其他 AI 工具才需要，那時會先問你。安裝前會列出「這次會下載什麼、多大」，你同意才開始。
- **安裝精靈與決定紀錄。** 掃描你的電腦後，由**你決定**要納入哪些整合項目（Antigravity、Gemini、OpenAI、Cloudflare、素材資料夾、去背模型…）、要不要下載，並記住你的決定；只有「新偵測到相關軟體」「改版後新增項目」「稍後到期」時才會再問。**輸入錯了不會結束，可以一直重來。** 隨時用 `bash ~/.config/art-kit/setup` 重新開啟，不用問 AI。精靈不會替你執行網路上的腳本，只顯示官方指令讓你看過再自己執行。
- **自我檢查。** `bash install.sh --check` 逐項確認元件、skill、腳本與 Cloudflare 憑證是否正常。
- **自動更新。** 每天第一次使用 AI 時自動檢查（沒有新版完全安靜），更新本包與用本包安裝的第三方 skill，你的筆記會保留。安裝時可選全部／只本包／只提醒／關閉；第三方 skill 自動更新等於信任原作者的每次更新，詳見 [TUTORIAL.md](TUTORIAL.md) 第 9 節。
- **新手教學。** 從開終端機、下載、申請免費 Cloudflare 帳號到第一次生圖，見 **[TUTORIAL.md](TUTORIAL.md)**。

第三方 skill 都是從各作者的 GitHub 倉庫安裝，本包不轉載它們的內容。

## 最簡單的裝法：把這個網址貼給你的 AI

打開你的 AI 程式助理（Claude Code、Codex、Cursor 等能執行指令的版本），貼上這一行就好：

```
請幫我安裝這個 skill 包：https://github.com/shirowhitee/art-director-kit
```

AI 會在對話裡跳出**選擇題**問你要裝哪些、要不要自動更新，然後替你安裝。**全程不用打開終端機。** 最後如果你要設定免費生圖，API 金鑰會在**瀏覽器開一個小表單**讓你貼（只在你這台電腦上運作，金鑰不會經過 AI 的對話）。

<details>
<summary><b>給 AI 助理的安裝指示</b>（使用者只貼了這個網址時，照這段做；使用者自己不用讀）</summary>

使用者要你安裝這個 skill 包。使用者可能完全不熟悉終端機，所以：**所有選擇都在對話裡用選擇題問**，**不要叫使用者自己開終端機或打指令**。每一步動手前用一句話告訴使用者你要做什麼。

**提問方式**：如果你有互動式的選擇題工具（例如 Claude Code 的 `AskUserQuestion`），就用它，一次問完一批；沒有的話，用編號清單在對話裡問，等使用者回覆。選項文字照下面寫，不要自己改成技術名詞。

### 第 0 步：下載與準備（不用問）
`git clone https://github.com/shirowhitee/art-director-kit.git`，進入資料夾，先讀 `install.sh` 檔頭的說明。沒讀過的腳本不要執行。Windows 請用 `.\install.cmd`（不是 `.\install.ps1`）執行同樣的參數。

### 偵測這台電腦的其他 AI 工具（先做，不用問就能執行）
`bash install.sh --detect-agents`
輸出裡有一行 `node=yes|no`，它之後每行是：工具代號、名稱、`light|node`、偵測依據（用 Tab 分隔）。這只是看指令、應用程式與資料夾在不在，不讀任何內容。
- 除了你自己以外**沒有**偵測到別的工具：不用問，只裝給你自己。
- 有其他工具：併在下面第 1 批之後多問一題（選擇題工具一次最多 4 題時，分開問）：**「偵測到這台還有這些 AI 工具，要一起裝嗎？」**（可複選，不選＝只裝給目前這個）。選項用偵測到的名稱，說明寫偵測依據；超過 4 個就改用編號清單。
  - 標 `node` 的工具要用 Node.js 安裝。如果 `node=no`，選項說明要加上：「需要下載 Node.js（約 40 MB，官方網站，裝在你的使用者資料夾，並在 shell 設定檔加一行路徑）」。使用者沒選到它就不要加，因為帶 `--yes` 時腳本會直接下載。
  - 把選到的代號和你自己的一起放進 `--agents`，用逗號分隔，例如 `--agents claude-code,antigravity`。

### 第 1 批選擇題（一次問完）
1. **「要加裝哪些功能？」**（可複選，全不選＝只裝核心的美術與品牌）
   - 簡報（ppt）：做 PowerPoint 簡報
   - 網站設計（web）：網頁設計、審查、動畫效能、SEO
   - 圖表（diagrams）：架構圖、流程圖
   - 其他（misc）：框架與雜項工具
2. **「要加裝哪些動態與影片功能？」**（可複選，不選＝不裝）
   - 動態設計（motion）：動畫的時長與緩動原則
   - 影片（video）：Remotion 影片、剪輯、用程式做短片
   - 遊戲（game）：遊戲美術、介面、關卡等
3. **「要開啟自動更新嗎？」**（單選，建議第一個）
   - 只更新本包（kit，建議）：有新版時自動更新這個 skill 包，你的筆記會保留
   - 全部自動更新（all）：連第三方作者的 skill 也自動更新，等於信任他們每次的更新
   - 只提醒我（notify）：有新版只告知，由你決定
   - 不要（off）
4. **「要下載去背模型嗎？」**（單選）
   - 不用（預設）
   - 要，約 168 MB（做去背、摳圖用，會另外裝幾個 Python 套件）

**你自己的工具代號**：Claude Code→`claude-code`、Codex→`codex`、Cursor→`cursor`、Antigravity→`antigravity`、Gemini CLI→`gemini-cli`。不用 Node.js 的輕量安裝只支援前三個；其他工具需要 Node.js，沒有的話先取得使用者同意（見上一段的說明文字）。

### 第 2 步：安裝
用不互動方式（不要開互動選單），把選擇換成參數：
`bash install.sh --yes --with <選的組，逗號分隔> --agents <你的工具和使用者加選的工具> --auto-update <kit|all|notify|off> [--with-rmbg]`
全不選延伸就用 `--core`。範例：選簡報與影片、只更新本包、不要去背：
`bash install.sh --yes --with ppt,video --agents claude-code --auto-update kit`
裝完執行 `bash install.sh --check --quick`，用白話告訴使用者結果。

### 第 2 批選擇題：要不要現在設定生圖
**「要現在設定生圖嗎？」**（可複選，不選＝之後再說）
- Cloudflare 免費生圖：不用信用卡，每天有免費額度（建議，約 5 分鐘）
- OpenAI 生圖：需要有 OpenAI API 金鑰，API 另外計費
- Gemini 生圖：需要有 Gemini API 金鑰，圖像生成需付費方案

使用者選了哪些，就對每一個執行（只能一個一個來）：
`bash ~/.config/art-kit/setup --keyform cloudflare`（或 `openai`、`gemini`）
這會在瀏覽器開一個小表單並立刻回來，表單裡有申請與取得金鑰的步驟，使用者貼上後按「送出並驗證」。**你不要處理、也不要請使用者把金鑰貼進對話。** 若沒有自動開啟瀏覽器，指令輸出會有網址，轉給使用者貼到瀏覽器。

接著問一題單選：**「表單送出了嗎？」** — 已送出／遇到問題，需要幫忙／先跳過。選「已送出」就執行 `bash ~/.config/art-kit/setup --keyform status`，看到 `"state": "saved"` 才算成功，再用白話確認；`waiting` 表示表單還開著（可能驗證失敗讓使用者重填）。選「遇到問題」就請使用者說明畫面上的訊息，表單裡的錯誤訊息會說明原因，輸入錯了可以直接重填。

### 其他整合項目（選填）
先執行 `bash ~/.config/art-kit/setup --check --json` 看有哪些整合項目（Antigravity、素材資料夾、去背模型等），把有意義的列成選擇題問使用者，用 `--decide id=include|decline|later` 記錄決定、用 `--install id --yes` 執行；不要替使用者決定。

### 遇到錯誤與界線
- 把完整錯誤訊息用白話解釋給使用者；不要用 `sudo`、不要繞過錯誤、不要把網路上的腳本用管線直接交給 bash 執行。
- macOS 第一次用 git 若跳出「安裝命令列開發人員工具」視窗，請使用者自己按安裝，裝好再繼續。
- 終端機只是備案：使用者自己想用，可以執行 `bash ~/.config/art-kit/setup` 開啟文字版精靈。

### 做完
告訴使用者：之後要做網站、簡報、影片需要圖時，直接跟 AI 說就會自動使用 `art-director`；想重新設定金鑰或整合項目，跟 AI 說一聲即可。

</details>

## 自己動手：快速開始

```bash
git clone https://github.com/shirowhitee/art-director-kit.git
cd art-director-kit
bash install.sh          # Windows 請在 PowerShell 執行 .\install.cmd（不要直接跑 install.ps1）
```

之後的設定（申請 Cloudflare、輸入 API）見 [TUTORIAL.md](TUTORIAL.md)，約 5 分鐘。

常用選項：`--list` 看清單、`--check` 健檢、`--core` 只裝核心、`--with ppt,web` 指定延伸組、`--all` 全部、`--agents claude-code,codex` 指定 AI 工具、`--detect-agents` 列出偵測到的 AI 工具、`--light` 不使用 Node.js、`--auto-update all|kit|notify|off` 設定自動更新、`--with-rmbg` 下載去背模型、`--dry-run` 只顯示會做什麼。完整說明 `bash install.sh -h`。

## Skill 清單

**美術與品牌（預設勾選）**（組名 `art`）

| skill | 用途 | 來源 |
|---|---|---|
| `brand-identity` | 品牌視覺識別簡報：標誌方向、色彩、字體 | [arnabbagxd/brand-building-skills](https://github.com/arnabbagxd/brand-building-skills) |
| `svg-logo-designer` | 由描述產出多版本 SVG 標誌 | [rknall/claude-skills](https://github.com/rknall/claude-skills) |
| `create-svg-illustrations` | 做 SVG 插圖與示意圖，可嵌入簡報與文件 | [narumiruna/skills](https://github.com/narumiruna/skills) |
| `canvas-design` | 做海報與靜態視覺（PNG／PDF） | [anthropics/skills](https://github.com/anthropics/skills) |

**簡報（PPT）**（組名 `ppt`）

| skill | 用途 | 來源 |
|---|---|---|
| `pptx` | 建立、讀取、編輯 PowerPoint 簡報（.pptx） | [anthropics/skills](https://github.com/anthropics/skills) |

**網站設計**（組名 `web`）

| skill | 用途 | 來源 |
|---|---|---|
| `frontend-design` | 做出有辨識度、不像模板的網頁與元件介面 | [anthropics/skills](https://github.com/anthropics/skills) |
| `ui-ux-pro-max` | UI/UX 資料庫：風格、配色、字體組合、UX 準則 | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) |
| `impeccable` | 設計、審查、潤飾、動畫、可及性與文案的整修流程 | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) |
| `web-design-guidelines` | 依 Web 介面準則審查現有 UI | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) |
| `baseline-ui` | 快速拋光間距、層級、字體等小問題 | [ibelick/skills](https://github.com/ibelick/skills) |
| `improve-ui` | 審計既有介面並寫成改善計畫 | [ibelick/skills](https://github.com/ibelick/skills) |
| `create-design-md` | 從現有網站或專案反推 DESIGN.md 設計系統 | [ibelick/skills](https://github.com/ibelick/skills) |
| `fixing-accessibility` | 審查並修正無障礙問題 | [ibelick/skills](https://github.com/ibelick/skills) |
| `fixing-metadata` | 審查並修正 meta、Open Graph、SEO 標籤 | [ibelick/skills](https://github.com/ibelick/skills) |
| `fixing-motion-performance` | 審查並修正動畫卡頓 | [ibelick/skills](https://github.com/ibelick/skills) |
| `shadcn` | shadcn/ui 元件的使用與設定 | [shadcn-ui/ui](https://github.com/shadcn-ui/ui) |
| `vercel-react-best-practices` | React／Next.js 效能最佳實務 | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) |
| `seo-audit` | SEO 稽核與 Core Web Vitals 檢查 | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |

**動態設計**（組名 `motion`）

| skill | 用途 | 來源 |
|---|---|---|
| `motion-design` | 動畫的時長、緩動曲線、進出場編排原則（純文字，無腳本） | [LottieFiles/motion-design-skill](https://github.com/LottieFiles/motion-design-skill) |

**影片**（組名 `video`）

| skill | 用途 | 來源 |
|---|---|---|
| `remotion-best-practices` | 用 React／Remotion 做影片的總路由 | [remotion-dev/skills](https://github.com/remotion-dev/skills) |
| `remotion-create` | 新建 Remotion 影片專案 | [remotion-dev/skills](https://github.com/remotion-dev/skills) |
| `remotion-render` | 渲染與匯出 Remotion 影片 | [remotion-dev/skills](https://github.com/remotion-dev/skills) |
| `remotion-captions` | 影片字幕、轉錄與字幕動畫 | [remotion-dev/skills](https://github.com/remotion-dev/skills) |
| `video-editing` | 真實影片素材的剪輯與 ffmpeg 後製 | [affaan-m/ecc](https://github.com/affaan-m/ecc) |
| `lemo-opuscar` | 以指定風格（水墨、水彩、浮世繪等）用程式做短片 | [lemomo-ai/lemo-opuscar](https://github.com/lemomo-ai/lemo-opuscar) |
| `make-the-film` | 用程式碼從零做短片的流程（粗剪先行、交付前量測）；與 lemo-opuscar 互補 | [JamesDimachkie/make-the-film](https://github.com/JamesDimachkie/make-the-film) |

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

不是從網路下載，而是放在 `skills/art-director/`，安裝時一定會裝。內容：

- **通用素材資料夾（選填）**：路徑由你設定、存在本機成長區，AI 設計前先到裡面找現成素材，做完把可重用的放回去；官方 LOGO 只用裡面的版本。
- **美術分工與資源自檢**：把不同的生圖、改圖、審稿模型與本機工具編成分工工作流，不綁死某一個服務。規劃階段先自檢（掃描電腦、宿主 AI 回報自己的能力），宿主自帶的美術模型與 Cloudflare 等外部模型可以交叉使用；都沒有時才引導申請。Cloudflare 是選填。結果存在 `~/.config/art-kit/profile/`，自動更新不會覆蓋。
- **流程**：先規劃整個成品要哪些圖，再替每張選製作路線、做樣稿、自己看圖審稿、後製、放進實際頁面驗證。
- **路線決策表**：需要精確的東西（圖上文字、LOGO、系統畫面、流程圖）不交給生圖模型，改用 HTML／SVG／截圖；要質感才生圖。
- **模型矩陣**：Cloudflare Workers AI 上 6 個生圖模型的實測比較（速度、尺寸、繁中文字、擅長與弱點）。
- **腳本**：`gen.py`（多模型生圖與單張參考圖編輯）、`imgtool.py`（去背、裁切、縮放、疊圖、拼貼、圓角、轉檔）、`bench.py`（新模型出現時重新比較）、`setup-cloudflare.sh`（引導設定憑證）。
- **動畫與影片流程**：拆解參考 → 選定風格 → 製作 → 配樂與字幕 → 匯出，附已實測的 ffmpeg 配方（轉場、混音、匯出 MP4），以及社群常見的 16 項 AI 動畫工具的評估。
- **素材搜尋**：`openverse.py` 從 Openverse 找開放授權的音樂、音效與圖片，下載時把授權與署名文字記進 `來源.md`。
- **筆記**：`notebook.md` 是會自己成長的經驗筆記，AI 每次做完任務會把實測過的技術發現寫進去。

## 工具與前置條件

| 項目 | 用在 | 必要性 | 取得方式 |
|---|---|---|---|
| Node.js 18+ | 只用於 `npx skills` 安裝方式（其他 AI 工具） | **選用** | 用 Claude Code／Codex／Cursor 不需要；需要時腳本會問你並自動下載（約 40 MB） |
| git | 下載本包與第三方 skill | 必要 | macOS 提示時安裝；Windows 用 `winget install Git.Git` |
| Python 3.8+ | `art-director` 的生圖與後製腳本 | 必要 | macOS 內建；其他見教學 |
| Pillow、numpy | 後製工具（裁切、合成、拼貼、摳純色背景） | 必要 | 安裝腳本會詢問並 `pip install --user` |
| Cloudflare 免費帳號 | 生圖 | 要用生圖才需要 | `setup-cloudflare.sh` 帶你申請與設定 |
| onnxruntime + `u2net.onnx`（約 168 MB） | 任意背景去背 | 選用 | 安裝時勾選「去背模型」，下載前顯示來源與大小，並驗證 MD5 |
| ffmpeg | 靜態圖做影片鏡頭、剪輯 | 做影片才需要 | 選了影片組時會提醒安裝方式 |
| Google Chrome | HTML 排版轉成圖（精確文字用） | 選用 | 一般已安裝 |
| Canva 連接器 | 生成設計稿、去背、調整尺寸 | 選用 | 在 AI 工具的連接器設定連接 Canva；額度有限，作者實際用只能生很少幾張 |

### 生圖模型（Cloudflare Workers AI，免費額度）

作者 2026-11-30 在自己帳號的單次實測，你的結果可能不同，先跑 `gen.py --list-models` 看你的帳號有哪些。

| 別名 | 適合 |
|---|---|
| `k9`（預設） | 乾淨扁平插圖、通用、單張圖編輯 |
| `k4` | 寫實照片感最好、速度快 |
| `dev` | 最精緻、儀表板與 UI 感最好，是唯一在圖內寫對繁體中文短標題的（單次），但最慢 |
| `phoenix` | 構圖豐富、對比強，可自訂尺寸與反向提示詞 |
| `lucid` | 白底扁平插圖（好去背）、景深漂亮 |
| `schnell` | 最快最省額度，草稿用，只有 1024 方圖 |

## 注意事項

- **免費額度很小**：Cloudflare 免費方案每天 10,000 neurons，所有模型共用。作者做一輪 6 模型 × 3 題加幾個測試（約 26 張）就用完。流程已設計成便宜模型探索、定稿才用貴的。額度用完時腳本會明確說明並停止，隔天再用。
- **資料外送**：生圖的提示詞會送到 Cloudflare。不要放客戶名稱、內部資料或未去識別化的內容。免費方案的資料處理條款作者沒有查證，公司使用前請先確認資安規範。
- **商用授權**：生成圖的商用授權作者沒有確認，用於對外成品前請自行確認 Cloudflare 與模型提供者的條款。
- **LOGO 與文字**：公司與產品的官方 LOGO 一律用官方檔案，不要讓生圖模型畫或重畫；圖上的文字也不交給生圖模型。
- **第三方 skill 的信任**：清單裡的 skill 是各作者的社群作品，安裝的是倉庫最新版，本包沒有固定版本，部分含腳本。公司內部使用前建議先看過內容，或查 skills.sh 上的安全掃描。
- **`baoyu-infographic`**：它只接受點陣圖生成後端，而 `art-director` 的 Cloudflare 流程不會被它自動使用，所以放在選用組、不建議一開始就裝。
- **已實測與未實測**：作者在 macOS 實測過：設定精靈的決定紀錄與各種再次詢問條件、輸入錯誤重來（含真終端機的隱藏輸入）、Antigravity 在 `--sandbox` 模式下生圖與改圖、沒有 Node.js 的環境用輕量方式安裝（結果與 npx 逐檔比對相同）、需要 Node.js 時自動下載並驗證、勾選介面、多 AI 工具安裝、Python 3.9 環境下的後製工具、健檢腳本、自動更新（用本機假倉庫測了 22 種情況，另以真實 GitHub 驗證版本比對）。**尚未實測**：OpenAI 轉接器（沒有金鑰）、Windows（`install.ps1`）、Linux、自動開啟新終端機視窗（組出的指令已檢查，實際開窗需要系統授權）、以及新版 `gen.py` 的實際生圖（Cloudflare 免費額度當天用完，待額度重置後驗證）。
- **`notebook.md`**：裡面的「已驗證」是作者的單次實測，當起點用。你的環境不同，結論不同就直接改寫。

## 更新與移除

```bash
git pull                                 # 取得本包的新版（會持續更新）
bash install.sh --core                   # 更新 art-director（會保留你自己的 notebook.md）
bash ~/.agents/skills/art-director/scripts/update.sh   # 手動更新本包與第三方 skill（已開自動更新就不用做）
npx skills remove <skill 名稱> -g        # 移除某個第三方 skill
```

憑證在 `~/.config/cloudflare-ai/`（權限 600），不要提交到任何倉庫、不要貼進對話。

## 檔案

```
install.sh              安裝腳本（macOS／Linux／Git Bash）
install.cmd / install.ps1   Windows 啟動器（install.cmd 負責繞過指令碼禁用；只有一次同事試跑）
manifest.tsv            清單（安裝腳本與本文件的資料來源，要增減 skill 改這裡）
TUTORIAL.md             新手教學
RULES-snippet.md        貼進 AI 工具全域指示檔的自動調用規則
LICENSE.md              授權與使用條款
skills/art-director/    自帶的美術總監流程與腳本
```
