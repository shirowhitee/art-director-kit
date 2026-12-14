---
name: layered-scene
description: 做有「層次感動畫」的畫面：把場景分成最遠到最近的多層，鏡頭推進時各層以不同速度與方向動，並有進場編排與常駐微動。兩條路線：①多張透明 PNG 圖層（分層生成、去背補背景）輸出網頁 CSS 3D 或 PowerPoint Morph；②程式（CSS／SVG）畫圖層的漫畫風樣板，用於簡報式網頁的首頁與章節標題頁。不需要 Nano Banana 3 的拆層功能。使用者說「多層次、圖層、視差、parallax、層次感動畫、景深、鏡頭推進、一張圖拆成多層會動、標題頁動畫、首頁重新設計成有動畫感」，或覺得「只有放大沒有動畫感」時使用。
---

# 分層場景（layered-scene）

核心想法來自一則公開貼文：一個場景拆成約 10 層，排進同一個 3D 空間，鏡頭從第一層推到最後一層，近的層動得多、遠的層動得少，眼睛就讀出景深。我們沒有 Nano Banana 3 的拆層，所以**圖層**改由下面的路線取得，**組裝與輸出**由本 skill 負責。

## 先選路線

| 情境 | 路線 | 工具 |
|---|---|---|
| 要的是插畫／照片式的景深（山、樹、房子，一層一層） | **PNG 圖層**：分層生成或去背補背景，再組成網頁或 PowerPoint | `scripts/layered.py`，圖層來源見 `references/layer-sources.md` |
| 簡報式網頁的首頁、章節標題頁、封面，圖形化風格（漫畫風、幾何風） | **程式畫圖層**：CSS／SVG 畫每一層，不需要任何圖 | `layered.py scaffold` 複製 `assets/manga-scene/`，編排見 `references/choreography.md` |
| 要在 PowerPoint 播 | PNG 圖層 → 多頁＋Morph | `layered.py pptx` |

不確定時，標題頁與封面走「程式畫圖層」（最快、最清楚、沒有授權問題），內容有插畫景深才走 PNG 圖層。

## 動畫感從哪來（最常見的失敗：只有放大）

鏡頭推近只會讓整張圖放大。要有動畫感，三件事要同時有：

1. **進場編排**：各層從不同方向、依「遠的先、近的後」的節奏飛進來，標題逐塊斬進、近景最後砸入。
2. **步驟切換不只推進**：鏡頭同時橫移、轉一個小角度，讓前後層錯開；近景碎片掃過鏡頭飛出。
3. **常駐微動**：網點漂移、放射線慢轉、斜條輕晃、碎片飄浮（只用在標題頁；內容頁要降級，見下一節）。

時間表、深度與縮放對照、驗證方法都在 `references/choreography.md`，做之前先讀。

## 動態強度分級（重要）

**標題頁、封面、章節頁**可以有大幅度的背景動態（放射線旋轉、整層位移、鏡頭推進）；**內容頁**（觀眾要閱讀、截圖、拍照的頁面）背景**不可以持續大幅度移動**，旋轉、縮放、整片位移都不行，因為視線邊緣被拉走會影響閱讀。

- 內容頁的常駐動作限於極小幅度：位移幾像素到十來像素、週期 10 秒以上、不旋轉、不縮放、不改變文字底下的明暗。進場編排可以保留一次，播完就靜下來。
- 例外：**緩慢、平滑、低對比、位在文字之下的流動型背景**（例如飄動的緞帶、緩流的漸層）可以連續運動；它不改變文字下方的明暗與位置，所以不干擾閱讀。
- 判斷標準：觀眾在讀字時，餘光有沒有被背景拉走。有，就降級。
- 樣板做法：內容頁加 `calm`（`scene.calm`；`LayerScene.content()` 搭配 `play` 的 `calm: true`），自動拿掉旋轉與紅色大色塊、縮小微動。

## 路線一：PNG 圖層

```bash
L=~/.claude/skills/layered-scene/scripts/layered.py
python3 $L key   layers/3-fg-green.png layers/3-fg.png      # 綠底去背並去掉色邊
python3 $L check layers/1-bg.png layers/2-mid.png layers/3-fg.png
python3 $L web   out/scene.html --layers 1-bg.png 2-mid.png 3-fg.png --auto --captions "遠方|山後|眼前"
python3 $L pptx  out/scene.pptx --layers 1-bg.png 2-mid.png 3-fg.png --stops 2 --captions "遠方|山後|眼前"
```

`--layers` 一律由**最遠到最近**；`--depths 0,0.4,1` 自訂各層距離。`key` 可調 `--tol`、`--soft`、`--erode`（有綠邊就加）、`--feather`。

- **網頁（`web`）**：單一離線 HTML，CSS 3D；進度條、滑鼠視角微晃，尊重 `prefers-reduced-motion`。`--travel` 0.2 柔和到 0.5 強烈。
- **PowerPoint（`pptx`）**：`--stops` + 1 頁，第 2 頁起 Morph 換頁（需要 `pptx-animate` skill 寫入）。圖層物件命名為 `!!layer-N` 讓 Morph 強制配對。PowerPoint 365／2019 以上才有；Google Slides 與 Keynote 變淡入。**沒有真機放映過，就要告訴使用者只驗過檔案結構。**
- 影片（mp4）沒做；要的話把網頁逐格錄製，或交給 remotion-best-practices。

## 路線二：程式畫圖層（漫畫風樣板）

```bash
python3 $L scaffold my-scene      # 得到 demo.html、scene.css、scene.js
```

`scene.js` 提供 `cover()`、`chapter()`、`play()`：改 `demo.html` 裡的文字與步驟數即可，獨立可跑，不需要任何簡報引擎。要放進既有的點擊推進簡報，取 `layers()` 產生的 HTML 與 `scene.css` 的 `.lay*` 規則，把 `.scene` 選擇器換成引擎的頁面 class（`is-active`、`st-N`）。

樣板是黑／紅／白漫畫風（斜切色塊、半色調網點、放射線）。換配色改 `:root` 變數；換風格要重畫圖層形狀（`.l-slash`、`.l-band`、`.l-shard`），深度、鏡頭與編排的做法不變。

## 驗收

1. 最終步驟截圖看過，**四周至少留 40px，沒有被切的字**（推進量太大會切左邊）；每一步都能獨立呈現，倒退與跳頁一致。
2. 進頁動畫用抽樣方式看過幾個時間點（做法見 choreography.md），不要只看最後一格。
3. PNG 圖層：`check` 通過；網頁拖到最前、最後各看一次，沒有露出黑邊或洞；前景邊緣沒有綠邊、白邊。
4. 近的層確實動得比遠的多（否則 `--depths` 排錯）。
5. 內容頁的背景沒有旋轉、縮放或大幅位移（用 `getAnimations()` 列出無限循環的動畫看一下）。

## 已知限制

- 平面圖層的位移與縮放不是真 3D：推太遠會露出邊或縫。
- 半透明物件用綠幕去背效果差。
- 實際放映手感（節奏快慢）要真人看過才算數；調整時間表時以使用者的感受為準。
