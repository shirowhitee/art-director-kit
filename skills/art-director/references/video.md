# 影片用的美術素材

影片的流程與偏好（長度、節奏、風格參考）若有使用者的偏好紀錄，先看影片領域的部分。這裡只放「怎麼做出影片用的圖與鏡頭」。

## 工具

- ffmpeg：需自行安裝（macOS 用 `brew install ffmpeg`，Windows 用 `winget install ffmpeg`），確認 `ffmpeg -version` 能執行；若裝在 `~/.local/bin` 之類不在預設 PATH 的位置，沙盒 shell 要先補 PATH。H.264 輸出已在作者環境驗證。
- 帳號內沒有圖生影片模型。Google 的影片服務是付費的，未測。所以影片素材走「靜態圖加鏡頭運動」或「真實錄影」。

## 靜態圖變鏡頭（已驗證）

緩慢推進，5 秒、1920×1080、30 fps，約 1 MB：

```bash
ffmpeg -y -loop 1 -i still.jpg \
  -vf "scale=3840:-1,zoompan=z='min(zoom+0.0012,1.25)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=150:s=1920x1080:fps=30,format=yuv420p" \
  -t 5 -c:v libx264 -crf 22 -movflags +faststart shot.mp4
```

先放大到 2 倍再 zoompan，畫面才不會抖。來源圖建議 1536 寬以上。

要點：一個鏡頭 3 到 6 秒；推進幅度 1.15 到 1.3 倍；有構圖重心的圖，把 x、y 改成朝重心移動。

## 轉場與配樂（已驗證）

`xfade` 淡入淡出轉場（兩段、三段都已驗證）、`concat` 硬切串接、混入音軌、中文字幕燒錄、匯出 MP4 的配方與實測結果都在 `animation.md`，整個動畫流程（拆解參考、配樂、字幕、匯出）也在那份文件。

## 用程式碼做整支短片（不靠生圖）

整支片的畫面與聲音都用程式合成（動畫、粒子、像素、shader、旁白式短片）時，不走上面「靜態圖變鏡頭」的路線，改載入 **make-the-film**（另一個 skill，作者 JamesDimachkie，Apache-2.0；沒裝就請使用者用 `npx skills add JamesDimachkie/make-the-film` 或共享包的 `--with video` 安裝）。它只管做事的順序，不規定風格；指定風格（水墨、水彩、浮世繪等）時改用 lemo-opuscar。兩者搭配時：風格交給 lemo-opuscar，流程交給 make-the-film，需要生成的圖與素材（背景、角色、LOGO）才回到本流程。

make-the-film 的流程重點，加上本流程的驗收清單：
1. 先用兩句話說出片子：「這件事發生，所以那件事發生」，而且前後順序不能對調。主體要是會動、會互相影響的東西，不是一個會旋轉的好看物件。
2. 對最沒把握的一段先做最小的測試，看過再決定怎麼做；不要先把全部做完。
3. 盡早做出「整支從頭到尾、有聲音」的粗剪（workprint，例如 960x540），保留它當基準，之後每一輪修改都拿它比對；給使用者確認後再渲染正式版。
4. 逐處檢查：第一格、最後一格、每個接合處兩側、最快的動作（用實際大小看）、需要讀的小字。看到問題先說出「觀眾會漏看或誤解什麼」，再改造成它的原因。
5. 交付前對「交付的那個檔」做兩種檢查，因為回答的是不同問題：
   - 量測：能完整解碼、長度正確、聲音與畫面對齊、聲音有餘裕（沒削波）。
   - 肉眼：從交付檔解出的畫格，看第 4 點那些位置。聽不到聲音時要直說「沒聽過」。

量測指令（已在 macOS 用 ffmpeg 驗證過會執行）：

```bash
ffprobe -v error -show_entries format=duration -show_entries stream=codec_type,duration -of default=nw=1 film.mp4   # 長度，影音各一
ffmpeg -v error -xerror -i film.mp4 -map 0:v:0 -map 0:a:0 -f null -                                              # 沒有輸出＝完整解碼無誤
ffmpeg -hide_banner -i film.mp4 -af volumedetect -vn -f null - 2>&1 | grep -E "max_volume|mean_volume"           # 峰值要低於 0 dB
```

沒有 NVIDIA GPU 的機器（例如多數 Mac）：2D、像素、剪紙風格用 CPU 就夠；3D 光影或體積效果會慢到無法反覆修改，先確認機器能跑再選這類風格。make-the-film 另附 `TOOLING.md`（渲染、編碼、聲音的實測小抄），遇到具體問題再讀。

## 未驗證，用之前先小量試

- 文字、字幕、UI 動畫：Remotion（見 remotion-best-practices），背景用 AI 圖。
- 配色與風格一致性：同一支片的所有圖用同一段風格提示詞、同一模型；成套前先出一張定調圖給使用者確認。

## 做影片前的美術清單

1. 長度與每個鏡頭的秒數（總秒數除以鏡頭數）。
2. 每個鏡頭一張圖：構圖要預留文字位置與鏡頭運動的空間（推進時邊緣會被裁掉）。
3. 需要 LOGO 的鏡頭，用素材庫的版本疊上，不要讓模型畫。
4. 需要系統畫面的鏡頭，用真實錄影或截圖，不用 AI 生成。
