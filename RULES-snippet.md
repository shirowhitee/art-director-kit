# 讓 AI 看到設計任務就自動用這些 skill（規則範本）

AI 工具不一定會主動想到要載入 skill。把下面這段貼進你的 AI 工具的**全域指示檔**，它遇到對應任務時就會先載入 skill 再動手。已安裝哪些就保留哪些列，沒裝的刪掉。

## 貼到哪裡

| AI 工具 | 常見位置（以各工具官方說明為準） |
|---|---|
| Claude Code | `~/.claude/CLAUDE.md` |
| OpenAI Codex | `~/.codex/AGENTS.md` |
| Gemini CLI | `~/.gemini/GEMINI.md` |
| Cursor | 設定 → Rules → User Rules |
| 其他 | 找該工具的「全域指示／Rules／Memory」設定 |

沒有那個檔案就新建一個，直接把下面的內容貼進去。

## 範本

```markdown
## 美術 skill 自動調用

任務符合下表時，先載入對應 skill 再動手，不要因為任務看起來簡單就跳過。多個符合時先載入 Primary。

| 任務 | Primary | Also |
|---|---|---|
| 網站、簡報、影片、產品頁、海報等任何要自製視覺素材（插圖、背景、情境圖、封面、影片鏡頭）；生圖、改圖、去背、裁切、疊圖合成、拼貼 | art-director | frontend-design、canvas-design |
| 簡報、PowerPoint、.pptx、deck | pptx | art-director（要自製插圖或背景時） |
| 做或改前端頁面、UI、landing page、dashboard、元件 | frontend-design | ui-ux-pro-max（配色／字體／風格）、impeccable（審查／潤飾） |
| 審查 UI、UX review、檢查無障礙 | web-design-guidelines | improve-ui、fixing-accessibility |
| UI 快速拋光、間距／層級／字體小修 | baseline-ui | |
| 從現有網站或專案反推設計系統、DESIGN.md | create-design-md | impeccable |
| shadcn、元件庫 | shadcn | |
| React／Next.js 效能 | vercel-react-best-practices | |
| meta tag、Open Graph、SEO 標籤 | fixing-metadata | seo-audit |
| SEO 稽核、排名、Core Web Vitals | seo-audit | fixing-metadata |
| 動畫卡頓、jank | fixing-motion-performance | |
| 動畫、轉場、緩動曲線、微互動、動態設計；用 AI 做動畫或影片的流程 | motion-design | art-director、frontend-design、remotion-best-practices |
| 多層次、圖層、視差、鏡頭推進、一張圖拆成多層會動（需已安裝 layered-scene） | layered-scene | art-director、motion-design |
| 3D、GLB、模型、Three.js、3D 網站、遊戲資產（需已安裝 three-d-workflow） | three-d-workflow | art-director、threejs-fundamentals |
| 品牌識別、logo 方向、視覺識別 | brand-identity | svg-logo-designer |
| 做 logo、icon、視覺標誌（SVG） | svg-logo-designer | brand-identity |
| SVG 插圖、示意圖 | create-svg-illustrations | |
| 海報、藝術視覺、靜態設計稿（PNG／PDF） | canvas-design | |
| 流程圖、時序圖、ER 圖 | mermaid-diagrams | |
| 架構圖、C4 | c4-architecture | mermaid-diagrams |
| 用 React／Remotion 做影片 | remotion-best-practices | remotion-create、remotion-render、remotion-captions |
| 剪輯真實影片素材、切片、ffmpeg 後製 | video-editing | |
| 用程式做指定風格的短片 | lemo-opuscar | |

## 自動更新

- 每天第一次對話（或第一次使用美術相關 skill）時，靜默執行一次：`bash ~/.agents/skills/art-director/scripts/update.sh --auto`（只裝了 Claude Code 的話，路徑也可以是 `~/.claude/skills/art-director/scripts/update.sh`）。
- 它自己判斷今天是否已檢查過，沒有新版時不會輸出任何東西。如果輸出一行「【自動更新】」或「【更新提醒】」，把那一行轉告使用者，並說明需要重新開啟 AI 工具才會載入新版。

## 美術素材的共用原則

- 做任何網站、簡報或影片需要素材時，先找團隊或個人的素材庫，沒有再上網找或自己做；公司與產品的官方 LOGO 只用官方檔案，不重畫、不生成、不從網路抓。
- 做美術任務前先做資源自檢（`profile.py scan` → `agent set` 回報自己的能力 → `plan`），依這個環境有的資源分工；有宿主自帶的美術模型就交叉使用，都沒有才引導使用者申請 API。
- 做美術任務前，資源自檢若列出「等你決定」的整合項目（新偵測到的軟體、改版後新增的項目），一次列給使用者，讓他逐項選納入、略過、稍後，記下答案（`setup.py --decide`）；每項只問一次，不要反覆追問。輸入金鑰要請使用者在真正的終端機執行 `bash ~/.config/art-kit/setup`，不要貼進對話。
- 生圖模型不負責精確的東西：圖上的文字、LOGO、系統畫面、流程圖與圖表一律用 HTML／SVG／截圖／官方檔案。
- 生圖的提示詞會送到第三方服務，不放客戶名稱、內部資料或未去識別化的內容。
```
