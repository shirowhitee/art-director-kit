# 模型矩陣（Cloudflare Workers AI 生圖）

作者實測日期 2026-11-30，Cloudflare 免費帳號。你的帳號可用的模型可能不同，先跑 `gen.py --list-models`。同一組三道題、全部 16:9（1536×864）、每題每模型各跑一次。**每個結論都是單次實測**，看圖判斷，不是統計結果。

題目：`text` 封面標題（英文 Acme＋中文 智能報價決策系統（題組已把原本的產品名換成 Acme，重跑結果以你的為準））、`flat` 扁平向量插圖（團隊看報價儀表板）、`photo` 寫實辦公室會議室。

## 比較

| 別名 | 模型 | 實測速度 | 自訂尺寸 | 圖片編輯 | 英文字 | 繁中字 | 擅長 | 弱點 |
|---|---|---|---|---|---|---|---|---|
| `schnell` | flux-1-schnell | 2 s | 否（固定 1024²） | 否 | 字距有誤（單字被拆成兩個） | 亂碼 | 最快最省，抽象背景、草稿 | 只有方圖、細節少 |
| `phoenix` | leonardo/phoenix-1.0 | 4–5 s | 是（至 2048） | 否 | 全部轉大寫 | 亂碼 | 構圖豐富、對比強、人物多；有反向提示詞 | 文字不聽話 |
| `k4` | flux-2-klein-4b | 5–8 s | 是 | 是（未實測） | 正確 | 亂碼 | **寫實照片感最好**；速度快 | 中文不行 |
| `k9` | flux-2-klein-9b | 6–9 s | 是（1536×864 成功） | **是（單張改色成功）** | 正確 | 近似但錯字 | 乾淨扁平、通用預設、編輯 | 細節偏少 |
| `lucid` | leonardo/lucid-origin | 8 s | 是（至 2500） | 否 | 正確 | 亂碼 | **白底乾淨的扁平插圖（好去背）**、景深漂亮 | 色彩偏淺 |
| `dev` | flux-2-dev | 14–15 s（首次曾 46 s） | 是 | 是（未實測） | 正確 | **正確（短句，單次）** | 最精緻、UI 與儀表板最像樣、唯一寫對中文 | 最慢，可能最耗額度 |

預設用 `k9`。探索用 `schnell`／`k4`／`phoenix`，定稿用 `dev` 或 `k9`。

## 所有模型共同的行為

- 即使提示詞寫了 no text，畫面裡的螢幕、看板、書本仍會出現亂碼字（flat 題六個模型都有）。螢幕內容不重要就接受、裁掉或遮糊；要清楚就用 HTML 重畫再疊上去。
- 單張參考圖編輯可行：把盾牌圖示從藍改紅，形狀、鎖孔、風格都保留（k9，4 秒）。
- **兩張參考圖合成物件會變形**（k9，盾牌被畫歪）。要合成請用 `imgtool.py overlay`。

## 呼叫格式（`gen.py` 已封裝，這裡留給排錯）

端點：`POST https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}`，`Authorization: Bearer <token>`。

| 模型 | 請求 | 回應 |
|---|---|---|
| flux-2 三款 | `multipart/form-data`：`prompt`、`width`、`height`、`input_image_0..N`（編輯用） | JSON `result.image`（base64 JPEG） |
| phoenix | JSON：`prompt`、`width`、`height`、`num_steps`(1–50)、`guidance`(2–10)、`seed`、`negative_prompt` | **直接是 JPEG 二進位** |
| lucid | JSON：`prompt`、`width`、`height`（至 2500）、`steps`／`num_steps`(1–40)、`guidance`(0–10)、`seed` | JSON `result.image`（base64） |
| schnell | JSON：`prompt`（至 2048 字元）、`steps`（至 8） | JSON `result.image`（base64） |

flux-2 的 multipart 欄位文件沒寫，是用試的找出來的：`prompt`、`width`、`height`、`input_image_0` 已確認有效；`steps`、`guidance` 被接受（效果未比較）；**`seed` 在 k9 沒有被遵守**（同 seed 兩次結果不同），phoenix 與 lucid 則可重現；參考圖張數上限尚未確認。

## 額度

- 免費方案每天 10,000 neurons，所有模型共用。實測：約 26 張（混合模型，含 3 張 flux-2-dev 1536×864）後用光，API 回「you have used up your daily free allocation of 10,000 neurons」。
- 各模型每張耗多少 neurons 還沒量；dev 最慢，推測最貴。重置約為滾動 24 小時（2026-11-30 約 14:20 用光、12-01 14:35 才恢復），不是固定的 UTC 00:00。
- 規劃：一個任務的探索階段用便宜模型；定稿的貴模型張數先算好。

## 其他模型（帳號內可用，尚未測）

- 視覺（看圖）：moondream3.1、llama-3.2-11b-vision、gemma-4、llama-4-scout 等，可能用於批次初篩。
- 文字：qwen3.8-27b、glm-5.3、gpt-oss-120b、llama-3.3-70b 等，可能用於批次產提示詞變體。
- 沒有圖生影片、圖生圖（非 flux-2 編輯）的專用模型；影片走 ffmpeg，見 video.md。

## 去背模型

`imgtool.py rmbg` 需要 `~/.cache/imgtool/u2net.onnx`：約 168 MB、U²-Net、Apache-2.0（可商用）、MD5 `60024c5c889badc19c04ad937298a77b`。不存在時：向使用者說明檔名、來源、大小並取得同意，再從 `https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net.onnx` 下載，驗證大小 175997641 bytes 與 MD5 後才放入。不要改用授權不明的模型（例如 RMBG 系列為非商用）。
