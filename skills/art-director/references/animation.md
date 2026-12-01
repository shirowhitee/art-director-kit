# 動畫與影片製作流程

流程：**拆解參考 → 選定風格 → 製作 → 配樂與字幕 → 匯出**。每一步標明用什麼、是否在這台機器上實測過。「已驗證」是單次實測；「未驗證」用之前先小量試。

偏好（來自使用者的常設原則）：參考別人的動畫或設計時，**只學時間結構、節奏與機制，不抄他們的美術、內容與排版**；開始前先確認目標長度與風格參考；節奏寧快勿慢。

## 各階段

| 階段 | 要做什麼 | 用什麼 | 狀態 |
|---|---|---|---|
| 1. 拆解參考 | 看懂參考動畫的時間結構：每個鏡頭多長、轉場在哪、動作順序 | `ffmpeg` 抽格加 `imgtool.py grid` 拼成對照表，再用 `scripts/scenes.py` 量出轉場時間與每個鏡頭多長（配方見下） | 已驗證 |
| 2. 動態原則 | 決定時長、緩動曲線、進出場順序、多元素編排 | **motion-design skill**（已安裝時先載入；純文字，涵蓋時長表、緩動表、編排與品質檢查表） | 已安裝並讀過目錄，實際使用效果未驗證 |
| 3. 風格 | 一支片所有畫面用同一段風格描述、同一模型 | art-director 的 prompting.md | 系列一致性未驗證 |
| 4. 製作 | 靜態圖加鏡頭運動；需要文字與 UI 動畫用 Remotion | ffmpeg `zoompan`（已驗證）；Remotion（`remotion-*` skills，本流程未驗證）；`cinetic`（可選，見評估表） | 見各項 |
| 5. 配樂與音效 | 找可用的音樂與音效並記錄授權 | `scripts/openverse.py`（Openverse API，免金鑰） | 已驗證搜尋與下載 |
| 6. 字幕 | 時間軸對齊的字幕 | `remotion-captions`；或自己寫 SRT 再用 ffmpeg 燒進去（配方見下） | SRT 燒錄中文已驗證；remotion-captions 未驗證 |
| 7. 匯出 | 合併畫面與音軌，輸出可上傳的 MP4 | ffmpeg（配方見下） | 已驗證 |

## 已驗證的配方

### 抽格與量測轉場（拆解參考）

```bash
mkdir frames && ffmpeg -i ref.mp4 -vf "fps=2,scale=480:-1" frames/%02d.png          # 每 0.5 秒一格
python3 $A/imgtool.py grid contact.png $(ls frames/*.png | head -12) --cols 4 --cell 480x270 --gap 6   # 對照表
python3 $A/scenes.py ref.mp4          # 列出每次轉場的起訖時間、硬切或漸變、每個鏡頭多長
```

**不要用固定門檻找轉場**：ffmpeg 的場景分數看畫面內容而定，淡入淡出的尖峰很小（實測最大只有 0.004～0.011，背景平均 0.0001～0.0003），昨天用 `0.012` 在一組測試圖上會整個漏掉。`scenes.py` 改成找「比這支影片自己的中位數高 10 倍以上」的尖峰，並把相近的尖峰合併成一次轉場。實測三種情況都對：淡入淡出抓到 3.43–4.00 與 6.83–7.40 秒（設定為 3.4–4.0 與 6.8–7.4）、硬切抓到 4.00 與 8.00 秒（設定相同）、單一鏡頭回報沒有轉場。轉場很輕微時，加 `--min-ratio 5` 放寬。

### 兩個鏡頭加轉場、配樂、匯出

```bash
# 1) 每張圖做成 4 秒鏡頭（細節見 video.md）
# 2) 轉場：offset = 第一段長度 - 轉場長度
ffmpeg -i c1.mp4 -i c2.mp4 -filter_complex "[0:v][1:v]xfade=transition=fade:duration=0.6:offset=3.4,format=yuv420p[v]" -map "[v]" -c:v libx264 -crf 22 -r 30 joined.mp4
# 3) 配樂（淡出 1 秒），音軌比影片短或長都用 -shortest 對齊
ffmpeg -i joined.mp4 -i music.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -shortest -movflags +faststart final.mp4
```

實測結果：7.4 秒、1920×1080、H.264 加 AAC、1.7 MB，轉場中間畫面確實是兩張圖在交疊。多段串接的 `offset`：第 i 個轉場的 offset = 前 i 段長度合計 − i × 轉場長度。三段實測（4 秒鏡頭、0.6 秒轉場）offset 為 3.4、6.8，總長 10.8 秒，與預期一致；寫成 `[0:v][1:v]xfade=…:offset=3.4[a];[a][2:v]xfade=…:offset=6.8`，後面的轉場接前一段的輸出。

### 直接串接（硬切，不重新壓縮）

```bash
printf "file 'c1.mp4'\nfile 'c2.mp4'\nfile 'c3.mp4'\n" > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4
```

前提是每段的編碼、解析度、幀率都相同。實測三段 4 秒串成 12 秒，切點在 4.00 與 8.00 秒。

### 字幕燒進影片（含中文）

```bash
ffmpeg -i in.mp4 -vf "subtitles=sub.srt:fontsdir=/System/Library/Fonts:force_style='FontName=STHeiti Medium,FontSize=34,PrimaryColour=&HFFFFFF&,OutlineColour=&H66000000&,BorderStyle=3,Outline=1,Shadow=0,MarginV=60'" -c:v libx264 -crf 22 -pix_fmt yuv420p out.mp4
```

在 macOS 實測中文字正確、底下有半透明深色底板。`fontsdir` 與 `FontName` 要換成你系統上有的中文字型（macOS 的 `STHeiti Medium` 在 `/System/Library/Fonts`；Windows、Linux 的字型位置不同，未驗證）。這個 ffmpeg 有 `subtitles`、`ass`、`drawtext` 三個濾鏡；沒有的話要換有 libass 的版本。

### 找音樂與音效，並留下授權紀錄

```bash
python3 $A/openverse.py search --type audio --q "ambient" --license commercial --min-sec 30 --max-sec 180
python3 $A/openverse.py get <ID> --type audio --out assets/music/ambient.mp3     # 下載前先問使用者：檔名、來源、大小
```

- `--license cc0` 只留公眾領域；預設 `commercial` 排除非商用授權，但 **CC BY 仍要署名**，`get` 會把署名文字寫進同資料夾的 `來源.md`，請放進片尾或頁面頁尾。
- 匿名額度約每分鐘 100 次、每天 1,000 次。英文關鍵字結果較多。

## 工具評估（2026-11-30，社群貼文的 16 項）

貼文來自社群媒體，我逐一查證 GitHub 專案（存在、授權、維護、內容），並掃描有腳本的專案（只讀、不執行）。

| 項目 | 實際是什麼（已查證） | 結論 | 理由 |
|---|---|---|---|
| motion-design-skill | 純文字 skill（MIT，LottieFiles），無腳本 | **已安裝** | 零風險，直接補上動態原則；已併入共享包 |
| Openverse | 開放授權素材搜尋；API 匿名可用 | **已併入** | 用 API，不下載它 1.5 GB 的專案；做成 `openverse.py` |
| FFmpeg | 影片處理 | 已有 | 匯出流程已實測 |
| Remotion Skills | Remotion 官方 AI skill | 已在清單 | 影片組已有 4 個 |
| cinetic | 用 Remotion 做產品發表影片的套件與導演指引（MIT，近期有更新） | 可選，未預裝 | 最貼近產品介紹影片，但與現有 Remotion skills 重疊，需要 Node 22+、Chromium，會從素材網站抓檔；要試再裝 |
| reanimate | 把網頁或影片的動畫逐格拆解並重建成程式碼（MIT） | 暫不裝 | 預設會複製參考對象，含「像素級 1:1」模式，與「只學機制」衝突；需要 Bun 加約 250 MB 的 Chromium 與 ffmpeg；會用瀏覽器開任意網址。基本的拆解用上面的 ffmpeg 配方即可 |
| anidoodle | 用程式碼畫插畫、影片、3D，32 種風格，含配樂與旁白（Apache-2.0） | 不裝 | 偏藝術創作，與 lemo-opuscar、Remotion 重疊；約 1,300 個檔案、23 MB；會讀 Figma、OpenAI、ElevenLabs 金鑰（使用者自備） |
| motionmaxxing | 動態影片導演與評審 skill（Apache-2.0，標示早期版本） | 不裝 | 早期版本；內含作者個人的「被拒絕清單」，與你自己的偏好會互相打架；完整功能要 ElevenLabs 金鑰 |
| librosa | Python 音訊分析，找節拍（ISC） | 選用，未預裝 | 只有「畫面對拍」才需要；會連帶裝 numba、scipy 等大型依賴（大小未量測）。需要時：`python3 -m pip install --user librosa` |
| WhisperX | 語音轉文字含逐字時間（BSD-2） | 不裝 | 需要 PyTorch 與模型，很重；字幕已有 remotion-captions 可用 |
| Manim | Python 數學動畫（MIT） | 不需要 | 用於數學與教學動畫，需要 LaTeX、Cairo 等 |
| blender-skills | 28 個 Blender 5.3 工作流 skill（MIT） | 不需要 | 只有做 3D 建模與渲染才用，要先裝 Blender |
| three.quarks、react-postprocessing | Three.js 粒子特效、React Three Fiber 後製特效函式庫 | 不需要 | 是函式庫，不是 skill；寫 Three.js 場景時由專案自己引用 |
| Tweakpane | 即時調參數的小面板函式庫 | 不需要 | 需要時在專案裡用 npm 加 |
| EffectCraft | 貼文說是 Rust 動態圖像合成工具 | 無法查證 | 貼文沒給連結，只找到他人的外掛與翻譯分支，找不到原作者的專案 |
