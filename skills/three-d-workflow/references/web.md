# 3D 網站（Three.js）

最小可跑範例：`assets/min-scene.html`（程式生成的物件、無外部模型；已用瀏覽器實測，console 無錯誤）。用法：把 `three.module.js` 與 `three.core.js` 放在同一資料夾（npm 的 `three/build/`），開啟時要走 `http://`（`file://` 會擋 ES module），例如 `python3 -m http.server`。

## 1. 起手式
- 專案型：Vite＋`npm i three`。單檔離線版：複製 three 的 `build/three.module.js`＋`three.core.js`，用 importmap 指過去。
- 載入模型：`GLTFLoader`（`three/examples/jsm/loaders/GLTFLoader.js`）。檔案有 Draco 或 Meshopt 壓縮時要另外接 `DRACOLoader`／`MeshoptDecoder`，沒接會整個載入失敗，console 會有明確錯誤。
- 模型放在網站自己的資料夾，用相對路徑；不要在執行時從別人的網站拉模型（授權與可用性都不受你控制）。

## 2. 場景組成
- **色彩**：`renderer.outputColorSpace = THREE.SRGBColorSpace`；貼圖的色彩貼圖要設成 sRGB，法線、粗糙度等資料貼圖保持線性。
- **燈光**：先一盞主光（`DirectionalLight`）＋一盞環境光（`HemisphereLight`）。要寫實的反光再加 HDR 環境貼圖（`RGBELoader`＋`PMREMGenerator`），貼圖檔很大，先確認值得。
- **鏡頭**：視角 35–45 度較自然；窄螢幕要把鏡頭拉遠，不然模型被切。
- 陰影很貴：只開一盞燈的陰影、陰影貼圖 1024，能用假陰影（一張模糊圓片）就用。

## 3. 互動與捲動
- 滑鼠視差、點擊物件（`Raycaster`）、捲動驅動鏡頭（把捲動比例映到鏡頭位置或模型旋轉）。
- **動態強度沿用 layered-scene 的分級**：標題區、英雄區可以大動（自轉、鏡頭推進）；內容區（要讀字）的 3D 背景只留極小幅度、不持續旋轉或縮放，進場編排只播一次。
- 捲動驅動時，文字與 3D 不要搶同一塊視線：3D 放一側或放在文字之下，且不要改變文字下方的明暗。
- 事件裡只更新目標值，旋轉與位置在 `requestAnimationFrame` 內用 lerp 趨近（範例就是這樣），畫面才不會抖。

## 4. 效能底線
- `renderer.setPixelRatio(Math.min(devicePixelRatio, 2))`。
- 頁面不可見（`document.hidden`）或畫布離開視窗（`IntersectionObserver`）時**暫停渲染**。
- 材質、幾何共用，不要每個物件各 new 一份；用不到的用 `dispose()`。
- 貼圖邊長 2048 以內、優先 JPEG／WebP；大量相同物件用 `InstancedMesh`。
- 單一模型 5 萬面、5 MB 以內是起點，用 `glbcheck.py --target web` 檢查。

## 5. 降級（必做）
- **沒有 WebGL**：偵測 `getContext("webgl2"||"webgl")`，失敗就顯示靜態圖與文字（範例有做）。
- **手機**：窄螢幕拉遠鏡頭、降低像素比與面數；必要時只在桌機載入重模型。
- **`prefers-reduced-motion`**：關掉自轉與鏡頭動畫，只保留靜態畫面或使用者主動操作才動。
- 3D 內容要有對應的文字版（標題、說明），不要把重要資訊只放在 3D 裡。

## 6. 驗證
1. 用瀏覽器實際打開看一次，截圖：模型在畫面內、沒有被切、燈光不過曝或全黑。
2. `read_console_messages` 看有沒有錯誤（載入器、貼圖、CORS 都會在這裡出現）。
3. 窄寬度（約 375 px）與寬螢幕各看一次。
4. 注意：**背景或隱藏的窗格會讓 `requestAnimationFrame` 節流或暫停**，在這種狀態下看到「不動」不代表壞掉；要把頁籤放到前景再判斷。
5. 透過 `file://` 開不起來是 ES module 的限制，不是程式錯誤；要離線交付就附一個啟動說明，或把所有東西內嵌成單檔。

## 7. 常見坑
- `<canvas>` 是替換元素：`position:fixed; inset:0` 不會把它拉滿，要明確寫 `width:100%; height:100%`（不寫會以緩衝區像素大小顯示，畫面像被放大裁切）。
- importmap 的內容是 JSON，不能寫註解。
- 3D 容器內的元素若用 CSS `filter`，在 Safari 可能出問題（見使用者的前端經驗：3D 元素內改用半透明疊層）。
- 模型載入後尺寸可能差很多：用 `Box3` 量邊界，再縮放到固定大小、移到原點。
