# 美術分工工作流：資源自檢、媒合與成長區

這個 skill 的目的，是把「不同的模型與工具」編成一條分工的美術工作流，而不是綁死某一個生圖服務。每個環境手上的資源不同：有的宿主 AI（例如 Gemini、GPT 系列、Claude 加連接器）自帶生圖或看圖能力，有的只有本機工具，有的有 API 金鑰。**規劃階段先自檢，看手上有什麼，再決定每一段交給誰**，缺的才引導使用者去補。

## 資源的四種來源

| 來源 | 例子 | 誰能偵測 |
|---|---|---|
| 宿主 AI 自帶 | 生圖、看圖、影片生成、Canva 這類連接器 | **只有宿主 AI 自己知道**，由它回報 |
| 已安裝的 skill | canvas-design、frontend-design、remotion、motion-design… | 腳本掃描 skill 資料夾 |
| 本機工具 | ffmpeg、Chrome、Pillow／numpy、去背模型、顯卡 | 腳本偵測 |
| API 服務 | Cloudflare Workers AI（選填）、Gemini、OpenAI、Openverse | 腳本偵測金鑰「有沒有」（只記有無，不讀內容） |

規則寫在 `scripts/resources.json`：每個資源能擔任哪個階段、偏好順序、定稿或草稿等級、成本、怎麼申請。這份會隨 skill 更新。

## 規劃階段的自檢流程

在列圖片清單之前做一次；環境沒變可以略過掃描，但每個新的宿主 session 都要重新回報自己的能力。

1. **掃描電腦**：`python3 $A/profile.py scan`。距離上次超過 7 天，或使用者說環境變了，就重掃。
2. **宿主如實回報自己**：看自己的工具清單，不要憑印象。內建生圖？能看圖？能生影片？有 Canva 或其他設計連接器？不確定就標 `unknown`，經使用者同意後用一次小呼叫實測，再更新回報。
   ```bash
   python3 $A/profile.py agent set --host <claude-code|codex|gemini-cli|cursor|other> \
     image_generation=yes|no|unknown vision=yes|no video_generation=yes|no canva_connector=yes|no
   ```
3. **媒合**：`python3 $A/profile.py plan --type website|deck|video|poster|brand|generic --host <宿主>`。它依規則與偵測結果，列出每個階段由誰負責、誰做草稿、備案、缺口。結果會自動存進成長區，有變動才記一筆。
4. **依判斷調整**：媒合只是起點。專案有特殊要求（品牌、預算、客戶資料不能外送）就改。大專案把媒合表給使用者看一次。
5. **缺口處理**：見下面「沒有生圖資源時」。
6. **做完回頭記一筆**：這次分工哪裡有效、哪裡踩雷，`profile.py log "…" --kind lesson`。

## 交叉使用的原則

- **精確的東西不交給生成**：文字、LOGO、UI、圖表一律 HTML／SVG／截圖／官方檔案，與有沒有生圖資源無關。
- **定稿與草稿分開**：定稿（主視覺、寫實、構圖複雜）交給品質最好的資源，通常是宿主自帶生圖或付費 API；草稿、批次、探索構圖交給免費或便宜的（例如 Cloudflare 的小模型）。
- **生圖與審稿盡量不同家**：同一家的模型容易有同樣的盲點。`plan` 會在有可直接呼叫的不同家選項時自動挑；沒有時會提示「想交叉審稿可以自己接 X」，並提醒審稿要逐項對照清單，不要只說「看起來不錯」。
- **同一專案同一階段盡量用同一個資源**，風格才一致；換資源前先各出一張看圖風差異。
- **注意成本與額度**：有額度限制的（Canva、Cloudflare 免費層）留給需要它的階段，不要拿來做大量探索。
- **本機確定性工具負責後製與合成**，不要靠模型「把 A 放進 B」（已實測會變形）。
- **與其他 skill 相容**：`plan` 會列出建議先載入的 skill（例如網頁用 frontend-design、動態先讀 motion-design、影片用 remotion）。原則類的 skill 先載入，再回到這個 skill 處理素材；不重複它們已經涵蓋的事。

## 沒有生圖資源時：引導使用者申請

當 `plan` 回報生圖階段沒有可用資源（宿主沒有自帶、沒有金鑰、沒設 Cloudflare），**在美術階段開始前**停下來，向使用者說明選項並帶著做，不要默默改成低品質替代：

| 選項 | 成本 | 本包支援 | 怎麼做 |
|---|---|---|---|
| 宿主自帶生圖 | 含在你的 AI 方案或另計 | 不用接，AI 直接呼叫 | 看你的 AI 工具是否提供，開啟即可 |
| **Cloudflare Workers AI（選填）** | 免費方案每天 10,000 neurons，不用信用卡 | **有轉接器**（`gen.py`，6 個模型，含改圖） | 執行 `bash $A/setup-cloudflare.sh`，約 5 分鐘 |
| Gemini API | 文字有免費層；**圖像生成需付費方案**（已查官方定價頁） | 沒有轉接器（可當審稿用，看圖能力未實測） | Google AI Studio 建立金鑰 |
| OpenAI API | 按量計費（定價未查證） | 沒有轉接器 | OpenAI 平台建立金鑰並設定計費 |
| 其他（本機顯卡跑模型等） | 依硬體 | 沒有 | 需自行設定 |

使用者都不想申請，就走**非生成路線**：Openverse 找開放授權圖片、SVG 或 HTML 繪製、截圖、素材庫。把使用者的選擇記進成長區（`--kind setup`）。申請與輸入金鑰要在**真正的終端機**做（見 `setup-cloudflare.sh`，聊天框的 `!` 模式收不到輸入），金鑰不要貼進對話。

## 成長區：存在哪、存什麼、為什麼不會被更新覆蓋

位置：`~/.config/art-kit/profile/`（環境變數 `ART_KIT_PROFILE_DIR` 可改）。

| 檔案 | 內容 | 誰寫 |
|---|---|---|
| `machine.json` | 這台電腦的資源掃描結果 | `profile.py scan` |
| `agent.json` | 各宿主自己回報的能力 | `profile.py agent set` |
| `matching.json` | 每個宿主、每種專案類型的媒合結果 | `profile.py plan`（有變動才更新） |
| `growth.md` | 成長紀錄：媒合變動、踩雷、設定選擇 | `plan` 自動記、`profile.py log` 手動記 |

**它在 skill 資料夾之外。** skill 自動更新會整個取代 skill 資料夾（只保留 `notebook.md`，並在取代前把舊版備份到 `~/.cache/art-kit/backup/`），所以放在外面才不會被蓋掉；重新安裝或移除 skill 也不會影響它。你自己加的檔案也請放在 `~/.config/art-kit/`，不要放進 skill 資料夾。

兩種紀錄的分別：`notebook.md` 放**通用的技術事實**（模型行為、參數、配方，隨 skill 發行），成長區放**這個環境專屬的東西**（這台電腦與宿主有什麼、誰負責哪一段、這邊踩過什麼雷）。技術事實的寫入規則（只寫實測、單次標單次、兩次才算已驗證）照 SKILL.md「自我迭代」。

## 擴充資源（你自己的服務或 skill）

要讓媒合認得新的服務、本機工具或 skill，把它寫在成長區的 `~/.config/art-kit/profile/resources.local.json`（格式與 `scripts/resources.json` 相同，只寫新增或要改的項目，會疊在內建規則上）。因為它在 skill 資料夾之外，**自動更新不會覆蓋它**；內建的 `resources.json` 則會隨更新取代。

```json
{
  "resources": {
    "my-comfyui": {
      "name": "我的本機 ComfyUI", "kind": "tool", "family": "local", "detect": "cmd:comfy",
      "cost": "免費，本機", "adapter": "自己的腳本", 
      "serves": {"raster": {"pref": 8, "role": "any", "note": "本機顯卡，批次出圖"}}
    }
  }
}
```

可用的偵測方式：`cmd:程式名`、`pyimport:模組名`、`file:路徑`、`env:變數名`、`app:應用程式名`、`skill:skill 名`、`agent:能力名`、`always`，並可用 `{"all": [...]}`、`{"any": [...]}` 組合。
