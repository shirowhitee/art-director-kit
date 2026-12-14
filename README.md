# 美術 Skill 共享包

> 版本號看 [VERSION](VERSION)。已知限制見下方「已實測與未實測」：Windows 網頁版剛加入、尚未在真的 Windows 實測；Linux 與 OpenAI 轉接器尚未實測。
> 作者：Benny Lin　｜　遇到問題請聯絡：benny940718@gmail.com
> 授權：**僅限個人使用，不得複製或轉散布**，詳見 [LICENSE.md](LICENSE.md)。

給 AI 程式助理用的美術工具組。一次裝好設計、簡報、網站設計、影片相關的 skill，再加上一套「自己規劃要哪些圖、用免費模型生圖、後製合成」的流程（`art-director`）。

- **不只支援 Claude。** 安裝時可以選要裝進哪些 AI 工具：Claude Code、OpenAI Codex、Cursor、Gemini CLI、GitHub Copilot、Windsurf 等約 70 種（由 `npx skills` 支援）。
- **安裝時勾選要哪些。** 共 40 個第三方 skill，加 2 個本包自帶的選配 skill，另有 2 個只顯示說明的「手動設定」項目（預設只勾 4 個美術與品牌），簡報（PPT）、網站設計、影片等都是延伸，由你勾選。
- **不一定要 Node.js。** 用 Claude Code、Codex、Cursor 時，預設用輕量方式（git 直接下載），不需要、也不會下載 Node.js；只有選了其他 AI 工具才需要，那時會先問你。安裝前會列出「這次會下載什麼、多大」，你同意才開始。
- **安裝精靈與決定紀錄。** 掃描你的電腦後，由**你決定**要納入哪些整合項目（Antigravity、Gemini、OpenAI、Cloudflare、素材資料夾、去背模型…）、要不要下載，並記住你的決定；只有「新偵測到相關軟體」「改版後新增項目」「稍後到期」時才會再問。**輸入錯了不會結束，可以一直重來。** 隨時用 `bash ~/.config/art-kit/setup` 重新開啟，不用問 AI。精靈不會替你執行網路上的腳本，只顯示官方指令讓你看過再自己執行。
- **自我檢查。** `bash install.sh --check` 逐項確認元件、skill、腳本與 Cloudflare 憑證是否正常。
- **自動更新。** 每天第一次使用 AI 時自動檢查（沒有新版完全安靜），更新本包與用本包安裝的第三方 skill，你的筆記會保留。安裝時可選全部／只本包／只提醒／關閉；第三方 skill 自動更新等於信任原作者的每次更新，詳見 [TUTORIAL.md](TUTORIAL.md) 第 9 節。
- **新手教學。** 從開終端機、下載、申請免費 Cloudflare 帳號到第一次生圖，見 **[TUTORIAL.md](TUTORIAL.md)**。

第三方 skill 都是從各作者的 GitHub 倉庫安裝，本包不轉載它們的內容。

## 開始之前：要先有什麼

這個包是用**指令**安裝的，所以電腦要先有下面這些。沒有的話，安裝指令會跑不起來。

1. **一個能讀 skill 資料夾的 AI 工具（命令列版或桌面版皆可）**：[Claude Code](https://code.claude.com/docs/en/quickstart)、[OpenAI Codex](https://developers.openai.com/codex/cli)、[Cursor](https://cursor.com/download) 等。ChatGPT 或 Claude 的網頁聊天視窗讀不到電腦上的資料夾，沒辦法用。安裝方式以各家官方頁面為準。
2. **終端機**：macOS 用內建的「終端機」，Windows 用 PowerShell。
3. **git**（必要）和 **Python 3.8 以上**（必要）。在終端機貼下面兩行，有顯示版本號就代表有：

```bash
git --version
python3 --version
```

Windows 的第二行改成 `python --version`。如果跳出「找不到指令」：

- macOS：第一次用 git 時系統會問要不要安裝「命令列開發人員工具」，按「安裝」，裝完再試一次。
- Windows：`winget install --id Git.Git -e` 裝 git，`winget install --id Python.Python.3.12 -e` 裝 Python，裝完**關掉 PowerShell 重開**。
- 不確定怎麼辦：把這段貼給任何 AI 聊天視窗，請它一步一步帶你裝。

## 安裝：貼一行，用網頁勾選

macOS／Linux：打開「終端機」（macOS：按 `Cmd + 空白鍵`，輸入 `Terminal`，按 Enter），貼上這一行再按 Enter。Windows 請看下面的「Windows（PowerShell）」：

```bash
git clone -q https://github.com/shirowhitee/art-director-kit.git ~/art-director-kit 2>/dev/null || git -C ~/art-director-kit pull -q --ff-only; bash ~/art-director-kit/install.sh --web
```

瀏覽器會打開**安裝頁**：

1. 勾選要哪些能力（整組勾，或展開挑單一項目）、裝給哪些 AI 工具、要不要自動更新。
2. 按「開始安裝」，頁面會顯示進度。
3. 完成頁告訴你下一步、可以直接複製給 AI 的例句，最後問你要不要串接生圖模型（偵測 Antigravity、ChatGPT／OpenAI、Cloudflare，並給步驟）。裝過的人再次打開會先到首頁，可以直接設定 API／串接、加裝 skill 或改自動更新方式。注意：ChatGPT 訂閱不能串接，OpenAI 要另外用 API 金鑰付費。

- **只下載不會自動安裝**，要執行上面這一行，安裝頁才會出現。
- 瀏覽器沒有自動打開時，把終端機顯示的 `http://127.0.0.1:…` 網址貼到瀏覽器。
- 安裝頁只在你這台電腦上運作。安裝完成前不要關掉終端機視窗。
- 第一次用 git 時，macOS 可能跳出「安裝命令列開發人員工具」，按「安裝」，裝完再貼一次同一行。
- 之後想加裝，再貼一次同一行即可。

### Windows（PowerShell）

**注意：Windows 版作者沒有環境可以實測**，網頁版只在 Mac 上模擬測過判斷邏輯，真的 Windows 上還沒跑過；遇到問題請回報。

電腦沒有 Git 的話，先執行 `winget install --id Git.Git -e`，裝完**關掉 PowerShell 重開**。然後貼這一行：

```powershell
if (Test-Path "$HOME\art-director-kit") { git -C "$HOME\art-director-kit" pull -q --ff-only } else { git clone -q https://github.com/shirowhitee/art-director-kit.git "$HOME\art-director-kit" }; & "$HOME\art-director-kit\install.cmd"
```

- 一樣會打開安裝頁。缺 Python 時它會問你要不要用 winget 安裝。想用終端機文字選單：`& "$HOME\art-director-kit\install.cmd" --menu`。
- 不要直接跑 `install.ps1`（Windows 預設禁止執行 PowerShell 指令碼）；`install.cmd` 會只對這一次放行。
- 之後想加裝或更新，再貼一次同一行。

### 只有 ChatGPT（GPT）的人

這個包要裝進「能讀電腦上 skill 資料夾的 AI 工具」。**ChatGPT 的網頁版或桌面版做不到**，裝了也讀不到。用 ChatGPT 帳號的話，請改裝 **OpenAI Codex**（OpenAI 的程式助理，App 或指令列版都可以，登入與方案以 OpenAI 的說明為準），再貼上面那一行安裝。

- 安裝頁會偵測到 Codex，用輕量方式安裝，不需要 Node.js。
- 電腦上一個支援的工具都偵測不到時，安裝頁不會預先勾選，也不會悄悄裝給別的工具，要自己勾一個。
- **生圖**：ChatGPT 訂閱不能拿來生圖。可以用免費的 Cloudflare（建議），或另外申請 OpenAI API 金鑰（按用量計費；這個轉接器還沒用真金鑰實測）。Codex 自己能不能生圖，art-director 第一次使用時會自檢，不事先假設。

## 或者：請 AI 幫你開安裝頁

AI 必須是**能在你電腦上執行指令**的版本（例如 Claude Code）。聊天視窗或權限受限的 AI 做不到，請改用上面那一行。

```
請幫我安裝這個 skill 包：https://github.com/shirowhitee/art-director-kit
```

<details>
<summary><b>給 AI 助理的安裝指示</b>（使用者只貼了這個網址時，照這段做；使用者自己不用讀）</summary>

**先判斷你做不做得到。** 你必須能在使用者的電腦上執行指令，而且能寫入他的家目錄。只要有一項做不到（沙箱、聊天模式、受保護的資料夾、使用者看不到你開的網頁），就**不要安裝任何一部分**，也不要只複製某個資料夾。直接告訴使用者「我這個環境裝不了」，請他打開終端機貼上這一行，到此為止：

```
git clone -q https://github.com/shirowhitee/art-director-kit.git ~/art-director-kit 2>/dev/null || git -C ~/art-director-kit pull -q --ff-only; bash ~/art-director-kit/install.sh --web
```

**先檢查前置條件，再安裝。** 在使用者電腦上執行 `git --version` 與 `python3 --version`（Windows：`python --version`，沒有就試 `py --version`）。缺 git 或 Python 時：先用一句話告訴使用者缺什麼、要怎麼裝，**得到同意才裝**；macOS 缺 git 時系統會跳出安裝視窗，請使用者按「安裝」並等它完成；Windows 用 `winget install --id Git.Git -e`、`winget install --id Python.Python.3.12 -e`，裝完要請使用者關掉 PowerShell 重開才找得到。不要用 `sudo`，不要替使用者下載或執行官方管道以外的安裝腳本。如果你自己是聊天版、沒辦法在使用者電腦執行指令，不要嘗試安裝；把上面「開始之前：要先有什麼」整段和安裝那一行交給使用者，並告訴他需要先裝一個能讀 skill 資料夾的 AI 工具（Claude Code、OpenAI Codex、Cursor），官方安裝頁連結都在那一段。

做得到的話（macOS／Linux）：

1. 用一句話告訴使用者你要下載這個包並打開安裝頁。
2. 下載到 `~/art-director-kit`（已經有就 `git pull --ff-only`）。先讀 `install.sh` 檔頭說明與 `webinstall.py`；沒讀過的腳本不要執行。
3. 執行 `bash ~/art-director-kit/install.sh --web`。它會在背景啟動安裝頁後立刻回來。把輸出裡的網址也給使用者，以免瀏覽器沒有自動打開。
4. 告訴使用者在瀏覽器勾選並按「開始安裝」，**不要替他選**，也不要另外在對話裡問一輪。
5. 使用者說裝好了，執行 `bash ~/art-director-kit/install.sh --check --quick`，用白話說明結果和下一步（重開 AI 工具，然後直接交代工作）。

Windows（你能在 PowerShell 執行指令時）：下載到 `$HOME\art-director-kit` 後，先讀 `install.ps1`、`webinstall.py`，再執行 `python "$HOME\art-director-kit\webinstall.py" --detach`（沒有 `python` 就用 `py`），它會在背景打開安裝頁並立刻回來；把輸出的網址也給使用者。缺 Git 或 Python 時，請使用者自己貼上面那一行（`install.cmd` 會問要不要用 winget 補裝）。**不要替使用者選**。

使用者明確要求不要用網頁時：先執行 `bash install.sh --list`（Windows：`.\install.cmd --list`）把**完整清單**給使用者看（不要只問「核心或全部」），問清楚要裝哪些與自動更新方式，再用 `bash install.sh --yes --skills <名稱,名稱> --agents <工具代號> --auto-update <kit|all|notify|off>`（Windows 把 `bash install.sh` 換成 `.\install.cmd`，參數相同）。工具代號見 `bash install.sh --detect-agents`。會下載 Node.js 的工具要先取得同意。

界線：API 金鑰絕對不要請使用者貼進對話（安裝完成頁的「串接生圖模型」可以開金鑰表單；或執行 `bash ~/.config/art-kit/setup --keyform cloudflare`）。不要用 `sudo`、不要繞過錯誤、不要把網路上的腳本用管線直接交給 bash 執行。

</details>

## 命令列選項

在 `~/art-director-kit` 裡執行：`--web` 開安裝頁、`--list` 看清單、`--check` 健檢、`--core` 只裝核心、`--with ppt,web` 指定延伸組、`--skills 名稱,名稱` 指定單項、`--all` 全部、`--agents claude-code,codex` 指定 AI 工具、`--detect-agents` 列出偵測到的 AI 工具、`--light` 不使用 Node.js、`--auto-update all|kit|notify|off` 設定自動更新、`--with-rmbg` 下載去背模型、`--dry-run` 只顯示會做什麼。不帶選項是終端機裡的文字選單。完整說明 `bash install.sh -h`，圖文步驟見 [TUTORIAL.md](TUTORIAL.md)。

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
| `layered-scene` | 層次感動畫：場景分成多層、鏡頭推進時各層以不同速度與方向動；輸出網頁（CSS 3D）或 PowerPoint（Morph）；含漫畫風首頁／章節標題頁樣板 | 本包自帶（見下） |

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

**3D 與遊戲素材**（組名 `3d`，全部預設不勾）

| skill | 用途 | 來源 |
|---|---|---|
| `three-d-workflow` | 3D 工作流：選模型路線、整理成 GLB、放進 Three.js 網站或遊戲，附 GLB 檢查腳本 | 本包自帶（見下） |
| `threejs-fundamentals` | Three.js 基礎：場景、鏡頭、渲染器、燈光 | [cloudai-x/threejs-skills](https://github.com/cloudai-x/threejs-skills) |
| `threejs-asset-pipeline` | Three.js 模型最佳化流程（會建議執行 `npx @gltf-transform/cli`） | [cloudai-x/threejs-skills](https://github.com/cloudai-x/threejs-skills) |
| `threejs-performance` | Three.js 效能調校 | [cloudai-x/threejs-skills](https://github.com/cloudai-x/threejs-skills) |
| `meshy-3d-generation` | 用 Meshy 生成 3D 模型。**需要 Meshy 帳號與點數，會另外全域安裝含原生執行檔的 `meshy-cli`，skills.sh 的 Snyk 掃描為 Fail**（2026-12-14 審查） | [meshy-dev/meshy-3d-agent](https://github.com/meshy-dev/meshy-3d-agent) |
| `forma-mcp` | 【手動設定】精確建模 MCP（Forma，GPL-3.0）；MCP 寫檔無路徑限制 | 不安裝，只提供說明（`manual/forma.md`） |
| `blender-mcp` | 【手動設定】讓 AI 控制 Blender；**能執行任意 Python，權限最大** | 不安裝，只提供說明（`manual/blender-mcp.md`） |

**「手動設定」項目**：本包**不會**安裝它們，也不會寫入你的任何 MCP 或工具設定；選到它們只會顯示說明、警語與設定片段，要不要用由你決定。`--all`、`--with` 不會帶入這類項目，只有明確點名才會顯示說明。每項都標了審查日期，更新後請重新審查。

**其他設計**（組名 `misc`）

| skill | 用途 | 來源 |
|---|---|---|
| `baoyu-infographic` | 資訊圖表（需要點陣圖生成後端，見 README 注意事項） | [jimliu/baoyu-skills](https://github.com/jimliu/baoyu-skills) |
| `sleek-design-mobile-apps` | 行動 App 介面設計（Sleek） | [sleekdotdesign/agent-skills](https://github.com/sleekdotdesign/agent-skills) |

### 本包自帶：`art-director`（美術總監流程）

不是從網路下載，而是放在 `skills/art-director/`，安裝時一定會裝。內容：

- **通用素材資料夾（選填）**：路徑由你設定、存在本機成長區，AI 設計前先到裡面找現成素材，做完把可重用的放回去；官方 LOGO 只用裡面的版本。
  在安裝網頁的「5. 素材資料夾」可以直接按鈕選擇現有資料夾或新建（會自動分好六個分類），頁面上有為什麼需要、怎麼用的說明；完整教學見 [TUTORIAL.md](TUTORIAL.md) 的 5-B。
- **美術分工與資源自檢**：把不同的生圖、改圖、審稿模型與本機工具編成分工工作流，不綁死某一個服務。規劃階段先自檢（掃描電腦、宿主 AI 回報自己的能力），宿主自帶的美術模型與 Cloudflare 等外部模型可以交叉使用；都沒有時才引導申請。Cloudflare 是選填。結果存在 `~/.config/art-kit/profile/`，自動更新不會覆蓋。
- **流程**：先規劃整個成品要哪些圖，再替每張選製作路線、做樣稿、自己看圖審稿、後製、放進實際頁面驗證。
- **路線決策表**：需要精確的東西（圖上文字、LOGO、系統畫面、流程圖）不交給生圖模型，改用 HTML／SVG／截圖；要質感才生圖。
- **模型矩陣**：Cloudflare Workers AI 上 6 個生圖模型的實測比較（速度、尺寸、繁中文字、擅長與弱點）。
- **腳本**：`gen.py`（多模型生圖與單張參考圖編輯）、`imgtool.py`（去背、裁切、縮放、疊圖、拼貼、圓角、轉檔）、`bench.py`（新模型出現時重新比較）、`setup-cloudflare.sh`（引導設定憑證）。
- **動畫與影片流程**：拆解參考 → 選定風格 → 製作 → 配樂與字幕 → 匯出，附已實測的 ffmpeg 配方（轉場、混音、匯出 MP4），以及社群常見的 16 項 AI 動畫工具的評估。
- **素材搜尋**：`openverse.py` 從 Openverse 找開放授權的音樂、音效與圖片，下載時把授權與署名文字記進 `來源.md`。
- **筆記**：`notebook.md` 是會自己成長的經驗筆記，AI 每次做完任務會把實測過的技術發現寫進去。

### 本包自帶的選配 skill：`three-d-workflow`（3D 工作流）

放在 `skills/three-d-workflow/`，**不是預設勾選**，在安裝頁的「3D 與遊戲素材」組勾選。

- **路線決策表**：模型從哪來——程式直接畫、免費素材庫、AI 生成、精確建模；預設由快而安全的往下排，並註明授權風險與費用。
- **共用驗收**：`scripts/glbcheck.py` 唯讀檢查 GLB（面數、頂點、貼圖、大小、壓縮、授權欄位），超標標紅；只用標準庫、不連網。授權要另記入 `來源.md`。
- **兩份參考**：`references/web.md`（Three.js 3D 網站：燈光、互動、效能、降級、驗證）、`references/game.md`（遊戲資產規格、整理流程、各引擎匯入）；`assets/min-scene.html` 是最小可跑範例。
- 不教 Meshy、Blender 的操作細節（那些屬於各自的 skill）；本包不內嵌任何第三方程式碼或模型。

### 本包自帶的選配 skill：`layered-scene`（層次感動畫）

放在 `skills/layered-scene/`，**不是預設勾選**，要用再在安裝頁勾選（動態設計組）。安裝時直接從本包複製，不需要網路；之後的自動更新會跟著本包更新它。

- **兩條路線**：多張透明 PNG 圖層（分層生成或去背補背景）組成網頁或 PowerPoint；或用 CSS／SVG 程式畫圖層的漫畫風樣板，做簡報式網頁的首頁與章節標題頁（不需要任何圖）。
- **不需要 Nano Banana 3**：圖層可以用 art-director 的生圖與去背取得；有能一張拆多層的工具時也可以接上。
- **動畫編排**：進場編排、步驟切換的橫移與轉角、常駐微動，時間表與驗證方法在 `references/choreography.md`。
- **腳本**：`scripts/layered.py`（`key` 去背、`check` 檢查、`web` 輸出網頁、`pptx` 輸出 PowerPoint、`scaffold` 複製樣板）。其中 `pptx` 需要另外安裝 `pptx-animate` skill 才能寫入 Morph 換頁，本包沒有附。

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
- **已實測與未實測**：作者在 macOS 實測過：設定精靈的決定紀錄與各種再次詢問條件、輸入錯誤重來（含真終端機的隱藏輸入）、Antigravity 在 `--sandbox` 模式下生圖與改圖、沒有 Node.js 的環境用輕量方式安裝（結果與 npx 逐檔比對相同）、需要 Node.js 時自動下載並驗證、勾選介面、多 AI 工具安裝、Python 3.9 環境下的後製工具、健檢腳本、自動更新（用本機假倉庫測了 22 種情況，另以真實 GitHub 驗證版本比對）。**尚未實測**：OpenAI 轉接器（沒有金鑰）、Windows（網頁版與 `install.ps1` 只在 Mac 上模擬測過判斷邏輯；先前只有同事一次文字模式試跑）、Linux、真實的 Codex 環境（只做過「只有 Codex」的隔離測試）、自動開啟新終端機視窗（組出的指令已檢查，實際開窗需要系統授權）、以及新版 `gen.py` 的實際生圖（Cloudflare 免費額度當天用完，待額度重置後驗證）。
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
webinstall.py / .html   瀏覽器安裝頁（macOS／Linux；實際安裝仍由 install.sh 執行）
install.cmd / install.ps1   Windows 啟動器（install.cmd 負責繞過指令碼禁用；預設打開安裝頁；尚未在真的 Windows 實測）
manifest.tsv            清單（安裝腳本與本文件的資料來源，要增減 skill 改這裡）
TUTORIAL.md             新手教學
RULES-snippet.md        貼進 AI 工具全域指示檔的自動調用規則
LICENSE.md              授權與使用條款
skills/art-director/    自帶的美術總監流程與腳本
skills/layered-scene/   自帶的選配 skill：層次感動畫
skills/three-d-workflow/ 自帶的選配 skill：3D 工作流
manual/                 「手動設定」項目的說明與警語（不會被自動安裝）
```
