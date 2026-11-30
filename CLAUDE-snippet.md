# 貼到 ~/.claude/CLAUDE.md 的自動調用規則（美術部分）

這段讓 Claude Code 在遇到設計任務時，先載入對應的 skill，不用你每次手動指定。已安裝哪些就保留哪些列，沒裝的刪掉。

```markdown
## 美術 skill 自動調用

任務符合下表時，先用 Skill 工具載入對應 skill 再動手，不要因為任務看起來簡單就跳過。多個符合時先載入 Primary。

| 任務 | Primary | Also |
|---|---|---|
| 網站、簡報、影片、產品頁、海報等任何要自製視覺素材（插圖、背景、情境圖、封面、影片鏡頭）；生圖、改圖、去背、裁切、疊圖合成、拼貼 | art-director | frontend-design、canvas-design |
| 做或改前端頁面、UI、landing page、dashboard、元件 | frontend-design | ui-ux-pro-max（配色／字體／風格）、impeccable（審查／潤飾） |
| 審查 UI、UX review、檢查無障礙 | web-design-guidelines | improve-ui、fixing-accessibility |
| UI 快速拋光、間距／層級／字體小修 | baseline-ui | |
| 從現有網站或專案反推設計系統、DESIGN.md | create-design-md | impeccable |
| 品牌識別、logo 方向、視覺識別 | brand-identity | svg-logo-designer |
| 做 logo、icon、視覺標誌（SVG） | svg-logo-designer | brand-identity |
| SVG 插圖、示意圖 | create-svg-illustrations | |
| 海報、藝術視覺、靜態設計稿（PNG／PDF） | canvas-design | |
| 流程圖、時序圖、ER 圖 | mermaid-diagrams | |
| 架構圖、C4 | c4-architecture | mermaid-diagrams |
| 用 React／Remotion 做影片 | remotion-best-practices | remotion-create、remotion-render、remotion-captions |
| 剪輯真實影片素材、切片、ffmpeg 後製 | video-editing | |
| 用程式做指定風格的短片 | lemo-opuscar | |
| 動畫卡頓、jank | fixing-motion-performance | |
| meta tag、Open Graph、SEO 標籤 | fixing-metadata | |

## 美術素材的共用原則

- 做任何網站、簡報或影片需要素材時，先找團隊或個人的素材庫，沒有再上網找或自己做；公司與產品的官方 LOGO 只用官方檔案，不重畫、不生成、不從網路抓。
- 生圖模型不負責精確的東西：圖上的文字、LOGO、系統畫面、流程圖與圖表一律用 HTML／SVG／截圖／官方檔案。
- 生圖的提示詞會送到第三方服務，不放客戶名稱、內部資料或未去識別化的內容。
```
