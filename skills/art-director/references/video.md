# 影片用的美術素材

影片的流程與偏好（長度、節奏、風格參考）若有使用者的偏好紀錄，先看影片領域的部分。這裡只放「怎麼做出影片用的圖與鏡頭」。

## 工具

- ffmpeg：需自行安裝（macOS 用 `brew install ffmpeg`，Windows 用 `winget install ffmpeg`），確認 `ffmpeg -version` 能執行；在沙盒 shell 找不到時，把安裝位置補進 PATH。H.264 輸出已在作者環境驗證。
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

## 未驗證，用之前先小量試

- 鏡頭之間轉場：ffmpeg 的 `xfade` 濾鏡。
- 文字、字幕、UI 動畫：Remotion（見 remotion-best-practices），背景用 AI 圖。
- 把多個鏡頭串成一支片：`concat`，再統一輸出 1920×1080、30 fps、yuv420p、`-movflags +faststart`。
- 配色與風格一致性：同一支片的所有圖用同一段風格提示詞、同一模型；成套前先出一張定調圖給使用者確認。

## 做影片前的美術清單

1. 長度與每個鏡頭的秒數（總秒數除以鏡頭數）。
2. 每個鏡頭一張圖：構圖要預留文字位置與鏡頭運動的空間（推進時邊緣會被裁掉）。
3. 需要 LOGO 的鏡頭，用素材庫的版本疊上，不要讓模型畫。
4. 需要系統畫面的鏡頭，用真實錄影或截圖，不用 AI 生成。
