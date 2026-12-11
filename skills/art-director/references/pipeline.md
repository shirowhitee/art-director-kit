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

## 分功能偵測、勾選整合與下載（AI 必讀流程）

當 `plan` 回報生圖／後製／影片階段缺資源，或使用者初次啟用／想整合電腦上的其他 AI 軟體時，**不要擅自下載或靜默降級**，照以下流程帶使用者**分功能勾選**：

1. **先偵測裝置軟體與現況**：執行 `python3 $A/setup.py --check --json`。腳本會自動偵測裝置上是否已裝 `Antigravity.app`、`agy` CLI、`Claude.app`、`claude` CLI、`ChatGPT.app`、`codex` CLI、`gemini` / `gemini-api` CLI、`Google Chrome`、`ffmpeg`、`Pillow/numpy`、`u2net.onnx` 與各家金鑰有無（只記有無，不讀內容）。
2. **向使用者呈報可勾選清單**：把偵測到的軟體與各功能模組整理成多選題（用宿主的多選詢問工具或條列勾選），每個項目寫明「已偵測到什麼」、「整合後做什麼」、「來源／檔案大小／費用或額度」。

| ID | 整合／下載項目 | 偵測軟體 | 成本與來源 | 轉接器／用途 |
|---|---|---|---|---|
| `asset-library` | 通用素材資料夾 | `assets.json`／路徑偵測 | 本機資料夾（免下載；可選路徑／新建／停用） | 存於學習區 `assets.json`；供人工與 AI 依情境子資料夾共同維護共用素材 |
| `antigravity` | Antigravity 生圖橋接 | `Antigravity.app` / `agy` | 免費裝 `agy` CLI；用 Antigravity 帳號額度（免 API Key） | `scripts/agy_gen.py`（給 Claude Code／Codex 等外部宿主呼叫定稿生圖與改圖） |
| `gemini-api` | Google Gemini / Nano Banana | `gemini` / `gemini-api` CLI | CLI 免費；Nano Banana 生圖依 Gemini API 計費 | `gemini-api image -m gemini-nano-banana-2.1`（生圖／改圖／看圖／影片） |
| `openai` | OpenAI / GPT 生圖 | `ChatGPT.app` / `codex` CLI | 腳本已內建；OpenAI API 按量計費 | `scripts/openai_gen.py`（呼叫 `gpt-image-1` 生圖／改圖） |
| `cloudflare` | Cloudflare Workers AI | — | 免費每天 10,000 neurons（免信用卡） | `scripts/gen.py`（6 個模型，最適合大量草稿探索） |
| `imgtool-deps` | Pillow + numpy | Python | 免費開源（pip `--user`） | `scripts/imgtool.py` 裁切、疊圖、去純色 |
| `u2net` | U²-Net 去背模型 | — | 約 168 MB、Apache-2.0（MD5 驗證） | `scripts/imgtool.py rmbg` 任意背景去背 |
| `ffmpeg` | ffmpeg | Homebrew | 免費開源 | 靜態圖鏡頭、轉場、混音、字幕燒錄 |

3. **只下載／整合使用者勾選的項目**：取得確認後執行 `python3 $A/setup.py --install <id1>,<id2>,... --yes`。
4. **引導安全完成認證**：需要 API Key（OpenAI、Gemini、Cloudflare）或 OAuth 登入（第一次用 `agy`）的項目，依 `setup.py` 輸出的終端機指令引導使用者在**真正的終端機**輸入或登入；**嚴禁請使用者把金鑰貼進對話**。
5. **重跑掃描與媒合**：完成後執行 `python3 $A/profile.py scan` 與 `profile.py plan --type <類型> --host <宿主>`，即可看到整合後的多模型 Pipeline 分工。

使用者都不想申請，就走**非生成路線**：Openverse 找開放授權圖片、SVG 或 HTML 繪製、截圖、素材庫。把使用者的選擇記進成長區（`--kind setup`）。

## 多資源整合 Pipeline 原則

當一台電腦同時有多家可用資源（例如本機同時有 Cloudflare + Antigravity + OpenAI + Chrome + ffmpeg），**不要只依賴單一模型**，讓 `profile.py plan` 依強項串成管線：
- **探索與批次草稿** → 交給免費或高速模型（如 Cloudflare `schnell`／`k4`／`phoenix`）。
- **主視覺與寫實定稿** → 交給高畫質模型（如 `Antigravity`、`OpenAI gpt-image-1`、`Gemini Nano Banana`），並把備用廠家列為額度／畫風備援鏈。
- **跨廠家審稿** → 用不同廠家的視覺模型看圖檢查（例如 Google 系出圖 → Claude 審稿；OpenAI 出圖 → Gemini／Claude 審稿）。
- **確定性收尾** → Chrome 無頭模式處理精確文字／UI + `imgtool.py` 疊圖去背 + `ffmpeg` 動態鏡頭。

## 通用素材資料夾（可選，路徑存於學習區）

每台電腦的使用習慣不同，**通用素材資料夾的路徑絕不寫死在 skill 裡**，而是記在學習區 `~/.config/art-kit/profile/assets.json`。

1. **初次設定／安裝勾選時詢問**：
   - 先詢問使用者：「是否有要搭配使用的通用素材資料夾？」
   - 若選**否**：執行 `python3 $A/setup.py --assets-disable --yes`（或 `profile.py assets disable`），**完全不納入 pipeline**，也不假設本機有素材庫。
   - 若選**是**：讓使用者選擇／輸入路徑（例如 `~/素材庫` 或其他資料夾）。若該路徑尚不存在，**詢問使用者是否要建立該資料夾與初始分類說明 `README.md`**，確認後加上 `--assets-create` 執行：
     ```bash
     python3 $A/setup.py --assets-path "<使用者路徑>" [--assets-create] --yes
     ```
   - 使用者也可以在安裝網頁的「5. 素材資料夾」用按鈕選擇現有資料夾或新建（新建會自動分好六個分類並寫入 README.md），效果等同上面的指令；兩種方式寫的都是同一份 `assets.json`，所以 skill 只要讀設定、永遠不要假設固定路徑。
2. **結構與分類方式（人工與 AI 共同維護）**：
   - 素材資料夾內**依使用情境創立第一層子資料夾分類**（例如：`公司/`、`LOGO類型/`、`網頁/`、`簡報/`、`背景圖/`、`圖示/` 等），不要把檔案雜亂堆在根目錄。
3. **AI 怎麼用（讀取 → 參考／取用 → 沉澱回寫）**：
   - **開工前先找**：查過 `profile.py assets show` 確認啟用後，先讀該資料夾的 `README.md`（若有）與對應情境子資料夾，看有沒有現成的品牌 LOGO、畫面、背景或風格參考。取用時「複製一份進當前專案」，保持專案可攜。
   - **設計後把通用素材放回來**：若 AI 在本次美術設計中有產出**未來其他情境也能共用的素材**（例如乾淨背景、去背物件、通用圖示或新版成品），依照情境放到對應子資料夾（沒有該情境就新建一個分類子資料夾），移除機敏／客戶資料，並在該子資料夾記一筆 `來源.md`（工具、日期、提示詞／授權）；舊版進 `_舊版/`，不直接覆蓋。

## 成長區：存在哪、存什麼、為什麼不會被更新覆蓋

位置：`~/.config/art-kit/profile/`（環境變數 `ART_KIT_PROFILE_DIR` 可改）。

| 檔案 | 內容 | 誰寫 |
|---|---|---|
| `assets.json` | 通用素材資料夾是否啟用與本機路徑 | `setup.py` / `profile.py assets` |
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

## 安裝精靈：決定紀錄與再次詢問

`scripts/setup.py` 是安裝精靈。掃描這台電腦後，由**使用者決定**每個整合項目要不要納入、要不要下載；決定記在成長區的 `decisions.json`（同樣在 skill 資料夾之外，自動更新不會覆蓋）。隨時可以重新開啟，不用問 AI：

```bash
bash ~/.config/art-kit/setup            # 互動精靈；輸入錯了會回到選單，不會直接結束
python3 "$A/setup.py" --pending         # 列出等你決定的項目（--brief 只印一行，--json 給 AI 讀）
python3 "$A/setup.py" --decide id=include|decline|later,…     # 只記錄決定，不安裝
python3 "$A/setup.py" --install id --yes                      # 安裝或整合（必須先徵得使用者同意）
```

**什麼時候會再問一次**（其他時候不會一直問）：

| 情況 | 理由 |
|---|---|
| 你選了「略過」，但後來電腦上新出現了相關軟體 | 新偵測到 X（你之前略過時還沒有） |
| 這個 skill 改版後新增了整合項目（`CATALOG_VERSION` 增加） | 改版後新增的整合項目 |
| 你選了「稍後」，過了 14 天 | 你之前選擇稍後，現在再問一次 |
| 你選了「納入」，但沒有完成 | 你選擇納入，但還沒完成 |
| 第一次、還沒決定過，而且有相關軟體或建議整合 | 偵測到 X／尚未決定 |

**輸入錯誤怎麼辦：** 金鑰類的輸入（Cloudflare、OpenAI、Gemini）貼錯時，精靈會說明哪裡不對、顯示收到幾個字元（貼上時畫面不會顯示內容，所以用這個確認有貼上），再讓你重貼；錯的金鑰不會被儲存。已經存了才發現貼錯，在精靈裡輸入 `reset 編號` 清掉重來。直接按 Enter 或輸入 q 才會離開，之後隨時可以再開。

**不會替你執行網路上的腳本：** Antigravity（`agy`）與 Gemini CLI 的安裝，精靈只顯示官方指令與「先看過內容再執行」的步驟，由你自己在終端機執行，完成後回精靈按 Enter 重新偵測。pip 套件與去背模型（下載後驗證大小與 MD5）則在你選取後由精靈處理。

