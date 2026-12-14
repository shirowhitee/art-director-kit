---
name: art-director
description: 美術總監工作流。做網站、簡報、影片、產品頁、海報、封面等任何需要自製視覺素材（插圖、背景、情境圖、示意圖、影片鏡頭）的任務時使用：先自己想清楚需要哪些圖，再為每張選製作路線（素材庫、AI 生圖、AI 編輯、SVG、HTML 排版轉圖、截圖、ffmpeg 影片），生成、挑選、後製（裁切、去背、合成、拼貼）、放進實際成品驗證，先用資源自檢看這個環境有哪些生圖、看圖、影片與本機資源，把不同模型與工具編成美術分工工作流（宿主 AI 自帶的美術模型可與 Cloudflare 等外部模型交叉使用；都沒有就引導使用者申請），並把驗證過的經驗寫回筆記持續進化。使用者說「生圖、畫圖、做背景、補素材、去背、裁切、拼圖、合成、美術設計、視覺」或任何設計任務缺圖時，都要用。內含資源自檢與媒合腳本、圖片後製工具，以及選填的 Cloudflare Workers AI 多模型生圖腳本。
license: 專有授權，僅限個人使用，不得複製或轉散布（見 LICENSE.md）
metadata:
  author: Benny Lin
  version: "1.8.0"
  status: 已知限制見 README
  contact: benny940718@gmail.com
---

# 美術總監

這個 skill 的目的是**建立美術分工工作流**：把不同的生圖、改圖、審稿模型，加上本機工具與其他 skill，編成各有分工的角色，而不是綁死某一個生圖服務。**我是總監**，負責想要什麼、選資源、寫規格、審稿、驗收；**生圖模型是美工**，擅長質感與場景；**確定性工具是後製**（裁切、去背、合成、HTML 排版、ffmpeg），負責精確。文字、LOGO、UI、圖表這類需要精確的東西，生圖模型做不好，要換路線，不是反覆重抽。

**不要預設宿主 AI 沒有或有生圖能力。** 有的宿主（例如 Gemini、GPT 系列、接了 Canva 的 Claude）自帶美術模型，有的沒有。所以規劃階段先做**資源自檢**，看這個環境有什麼，再決定每一段交給誰：宿主自帶的與 Cloudflare 這類外部模型可以交叉使用（定稿、草稿、審稿分開），都沒有才引導使用者去申請。細節在 `references/pipeline.md`。Cloudflare Workers AI 只是其中一個**選填**的供應商。

## 流程

**0. 開工前**
- 讀 `notebook.md`（已驗證的經驗與待驗證項目）和 `references/models.md`（模型矩陣）。
- 若有記錄使用者偏好的 skill 或檔案（例如 lessons-learned 或專案的 CLAUDE.md），讀對應領域，當作常設偏好。
- 檢查學習區的通用素材資料夾設定（`python3 "$A/profile.py" assets show`，設定檔在 `~/.config/art-kit/profile/assets.json`，**不寫死路徑在 skill 裡**）：
  - 若**已啟用**：先讀該資料夾的 `README.md` 與對應情境子資料夾（如 `公司/`、`LOGO類型/`、`網頁/` 等），找有沒有現成素材或風格參考；取用時複製進當前專案。
  - 若**已停用**：不納入本次 pipeline，不假設本機存在素材庫。
  - 若**尚未設定**：在下一步 `1.5` 連同功能勾選一起詢問使用者是否要設定路徑（或建立資料夾／停用）。
- 要大量生圖，或 notebook 的模型清單超過一個月沒更新：先跑 `gen.py --list-models`，看有沒有新模型或模型消失。

**1. 簡報（Brief）**：用途、放在哪、尺寸與比例、風格與色票（從專案現有設計取，不另起爐灶）、禁忌（LOGO、客戶資料）。能從專案推得出來的就不問使用者。

**1.5 資源自檢、分功能勾選整合與多模型媒合**（規劃階段，列圖片清單之前；環境沒變可略過掃描，但每個新的宿主 session 都要重新回報自己的能力）
1. `python3 "$A/profile.py" scan`：掃描電腦已安裝的 AI 軟體（Antigravity、Claude、ChatGPT/Codex、Gemini、Chrome 等）、工具、skill、金鑰有無、顯卡（距上次超過 7 天就重掃）。
2. 如實回報**你自己**這個宿主的內建能力：看自己的工具清單，不要憑印象；不確定就標 `unknown`，經使用者同意後用一次小呼叫實測。`python3 "$A/profile.py" agent set --host <antigravity|claude-code|codex|gemini-cli|cursor|other> image_generation=… vision=… video_generation=… canva_connector=…`
3. `python3 "$A/profile.py" plan --type website|deck|video|poster|brand|generic --host <宿主>`：依本機全部可用資源編排**多模型分工 Pipeline**（探索草稿、主視覺定稿、備援鏈、局部改圖、跨廠家審稿、精確排版、後製），不單獨依賴單一廠家；結果自動存進成長區。
4. **等你決定的整合項目**：`scan` 輸出（或 `python3 "$A/setup.py" --pending`）若列出 ★ 等你決定的項目（新偵測到的軟體、改版後新增的整合項目、之前選「稍後」已到期、選了納入但沒完成），**一次向使用者列出清單**（用途、來源、大小與費用），讓他逐項選：納入、略過、稍後。把答案記下來：`python3 "$A/setup.py" --decide id=include|decline|later,…`；要納入而且需要下載或整合的，**經使用者同意後**才執行 `python3 "$A/setup.py" --install <id> --yes`。**每項只問一次**，沒回答的記成 `later`（14 天後才會再問），不要反覆追問。需要金鑰的（Cloudflare、OpenAI、Gemini），執行 `bash ~/.config/art-kit/setup --keyform cloudflare|openai|gemini`：會在**瀏覽器開一個本機小表單**讓使用者貼上並驗證（不用開終端機、金鑰不經過對話）；使用者說送出後，用 `--keyform status` 查結果（state 為 saved 才算成功）。輸入錯了表單會說明並讓他直接重填，**不必回頭問你**。使用者想用文字版精靈，才請他在終端機執行 `bash ~/.config/art-kit/setup`。Antigravity 與 Gemini CLI 的安裝指令由使用者看過內容後自己執行，不要替他用 `curl | bash` 執行。細節見 `references/pipeline.md`。

**2. 圖片清單**：先把整個成品需要的每一張圖列出來，再動手。每張寫：編號｜用途與位置｜製作路線｜模型｜尺寸｜後製步驟｜驗收標準。大專案把清單給使用者看一次；小任務放在心裡就好。先想「這張圖要幫頁面說什麼」，再想畫什麼。

**3. 選路線**：照 `references/routes.md` 的決策表。核心判斷：要精確（文字、LOGO、UI、數字、流程）就不用生圖模型；要質感與氛圍才用。

**4. 做樣稿**：先用便宜或免費的資源小批探索（每種構想 2 到 3 張），挑定方向再用定稿等級的資源出圖；誰做草稿、誰做定稿，照資源自檢的媒合結果。用 Cloudflare 時：免費額度每天只有約 10,000 neurons、各模型共用，一輪比較就能用光，所以草稿用 schnell、k4、phoenix，定稿用 dev。

**5. 審稿**：自己打開並看每一張圖（用你的工具讀取圖片檔），逐項檢查，不合格就改規格重生，最多三輪，並說清楚每輪改了什麼：
- 文字：有沒有亂碼字（即使提示詞寫 no text，螢幕和看板仍常出現亂碼）。
- 形體：手、臉、物件結構是否畸形。
- 一致：同一系列的風格、色調、線條粗細是否一致，色彩是否貼近專案色票。
- 構圖：要疊文字的位置是否乾淨、主體有沒有被裁到。
- 邊緣與雜訊：浮水印、奇怪的邊、去背殘留。

**6. 加工**：用 `scripts/imgtool.py` 串後製（裁切、縮放、去背、疊圖、拼貼、圓角）。模型用在重新著色、改風格、延伸一張既有的圖；**把已有的主體放進場景要用 overlay，不要靠多參考圖**（實測會變形）。文字與 LOGO 一律事後用 HTML 或素材庫疊上去。

**7. 整合與驗證**：放進真正的頁面、簡報或影片，截圖看最終效果（含窄寬度），不是只看單張圖好不好看。圖在上下文裡不協調就回到第 4 或第 6 步。

**8. 收尾與迭代**：
- 若已啟用「通用素材資料夾」且本次產出了**可跨專案重用**的素材（如通用背景、去背後的主體、標準圖示、成品視覺），依情境放進對應子資料夾（沒有合適分類可依情境新建子資料夾，不要全塞在根目錄），並更新 `來源.md`（工具、日期、提示詞／授權；舊版移進 `_舊版/` 不覆蓋）。一次性的圖留在專案裡就好。
- 寫筆記（下節）、報告做了什麼和下一步建議。

## 多角色分工

| 角色 | 由誰擔任 | 工作 |
|---|---|---|
| 美術總監、審稿 | 我 | 規劃清單、選路線、寫規格、看圖驗收 |
| 美工（點陣圖） | 由資源自檢媒合：宿主自帶生圖、Cloudflare、其他 API（見 pipeline.md、models.md） | 生圖與單張圖編輯 |
| 審稿 | 宿主看圖能力；盡量與生圖不同家 | 交叉檢查亂碼字、畸形、風格不一致 |
| 排版與向量 | 我寫 HTML／SVG，Chrome 無頭模式截圖 | 精確文字、UI、圖表、流程圖 |
| 後製 | `imgtool.py`、ffmpeg | 去背、合成、拼貼、影片鏡頭 |
| 初篩、提示詞變體（未驗證） | Cloudflare 文字或視覺模型 | 批次產生變體、自動初篩；先小量實測再依賴 |

原則：能用確定性工具就不用模型；角色之間只傳「檔案加規格」，不傳模糊的口頭描述。

## 自我迭代

筆記是這個 skill 會進化的部分，規則如下，目的是讓它越用越準，又不被雜訊或單次運氣污染：

- **寫進 `notebook.md` 的**：我自己實測並用眼睛看過結果的技術事實（模型行為、參數、提示詞配方、流程陷阱、失敗原因），格式見檔內說明。任務結束時直接寫，並向使用者報告本次新增或修改了哪幾條，使用者可以否決。
- **證據分級**：單次測試標「單次」，同樣結論兩次獨立實測才升級為「已驗證」；被後來結果推翻就改寫或刪除，不留矛盾。
- **來源**：只用自己的實測與使用者的話。網頁文章、模型自己的說明都不當事實，要實測過才進筆記。
- **不寫進筆記的**：使用者的品味與偏好（例如喜歡哪種風格）、某個專案專屬的決定。這些另外記在使用者的偏好紀錄（例如 lessons-learned 這類 skill，或專案的 CLAUDE.md）：整理成通則、先給使用者看、同意後才寫。
- **新模型與老模型**：`--list-models` 發現新模型，先用最小題組測再登錄進 models.md；模型消失就標記移除。
- **每次打開筆記順手整理**：合併重複、刪除過時、把待驗證項目有機會就測掉。
- **本機專屬的資源與媒合**（這台電腦有什麼、宿主自帶什麼能力、誰負責哪一段、這邊踩過的雷）寫進成長區 `~/.config/art-kit/profile/`：媒合由 `plan` 自動記，其他用 `profile.py log "…" --kind match|lesson|setup`。成長區在 skill 資料夾**之外**，**skill 自動更新不會覆蓋它**（更新只會取代 skill 資料夾，並保留 `notebook.md`，取代前還會備份舊版）。`notebook.md` 放通用的技術事實，成長區放這個環境專屬的東西。自己的資源或 skill 要讓媒合認得，寫在成長區的 `resources.local.json`，也不會被更新覆蓋。

## 邊界

- 若已啟用通用素材資料夾，公司／品牌／產品既有的正式 LOGO 只用素材庫裡的版本，不重畫、不生成、不從網路抓。
- 提示詞會送到外部生圖服務（Cloudflare、其他 API，或宿主的雲端模型），不放客戶名稱、內部資料或未去識別化的內容。
- 生成圖的商用授權未確認；用於對外成品前請使用者確認。放進素材庫要在 `來源.md` 註明工具、日期、提示詞。
- 不生成真人肖像或名人。

## 設定與工具

**生圖資源全部選填**：宿主自帶生圖或已有其他金鑰就不需要 Cloudflare。以下是 Cloudflare（選填）的設定。輸入金鑰或憑證時若貼錯，不用問 AI：表單會告訴你哪裡不對並讓你直接重填；要重開表單，請 AI 執行 `bash ~/.config/art-kit/setup --keyform cloudflare`（文字版精靈：`bash ~/.config/art-kit/setup`）。憑證在 `~/.config/cloudflare-ai/account-id` 與 `api-token`（權限 600）。不要顯示、不要寫進專案檔或對話。重新設定：Cloudflare 後台 AI → Workers AI → Use REST API，取得 Account ID 並建立 Workers AI API Token（Read＋Edit），用上面的瀏覽器表單輸入（或在真正的終端機用 `setup-cloudflare.sh`，貼上時不會顯示）。聊天視窗的 `!` 模式收不到鍵盤輸入；從那裡執行 `setup-cloudflare.sh` 時，腳本會自動開一個新的終端機視窗。

```bash
# 本 skill 的 scripts 位置依 AI 工具而異（Claude Code 用 ~/.claude/skills，Antigravity 用 ~/.gemini/config/skills，其他用 ~/.agents/skills），先找到它：
A=$(ls -d ~/.claude/skills/art-director/scripts ~/.gemini/config/skills/art-director/scripts ~/.agents/skills/art-director/scripts 2>/dev/null | head -1)
python3 $A/setup.py --check --json                                        # 偵測裝置軟體與可勾選下載／整合項目（終端機互動可直接跑 python3 $A/setup.py）
python3 $A/profile.py scan                                                # 資源自檢；另有 agent set、plan、log、show，見 references/pipeline.md
python3 $A/agy_gen.py "prompt" --out out.jpg [--ref a.jpg]                # 外部宿主（Claude Code/Codex）透過 agy 呼叫 Antigravity 生圖
python3 $A/openai_gen.py "prompt" --out out.png [--ref a.png]             # OpenAI gpt-image-1 生圖／改圖（OPENAI_API_KEY 或 ~/.config/openai/api-key）
python3 $A/gen.py "prompt" --out out.jpg --model k9 --size 1536x864       # Cloudflare Workers AI 生圖；--ref a.jpg 做編輯；--n 3 多張
python3 $A/gen.py --list-models                                           # Cloudflare 帳號目前有哪些模型
python3 $A/imgtool.py -h                                                  # 後製指令：rmbg keyout trim crop fit overlay grid round convert
python3 $A/bench.py --models k9 phoenix --prompts flat                    # 實測題組，會耗額度，先看 references/models.md
python3 $A/openverse.py search --type audio --q "ambient"                 # 找開放授權的音樂、音效、圖片（API，免金鑰）；下載用 get，授權會記進 來源.md
```

額度用完時 `gen.py` 會明確說明並停止；等隔天再生，不要用迴圈硬打。去背需要本機模型 `~/.cache/imgtool/u2net.onnx`（約 168 MB），不存在時見 `references/models.md` 的下載說明，下載前要先取得使用者同意。

## 檔案地圖

- `notebook.md`：活的經驗筆記與待驗證清單。
- `references/pipeline.md`：美術分工工作流、資源自檢與媒合、交叉使用原則、沒有生圖資源時怎麼引導、成長區。
- `references/models.md`：Cloudflare 模型矩陣、呼叫格式、額度。
- `references/routes.md`：需求對應製作路線。
- `references/prompting.md`：怎麼向模型提要求。
- `references/video.md`：從靜態圖與素材做影片鏡頭；整支片用程式碼合成時的流程與交付驗收（搭配 make-the-film）。
- `references/animation.md`：動畫與影片的完整流程、已驗證的配方、社群 16 項工具的評估。
- `layered-scene`（本包自帶的選配 skill，安裝頁勾選）：層次感動畫。場景拆成最遠到最近的多層，網頁或 PowerPoint 做視差推進；圖層用本 skill 的生圖與去背取得。有裝才用，沒裝就略過。
- `three-d-workflow`（本包自帶的選配 skill，安裝頁「3D 與遊戲素材」組勾選）：3D 模型與遊戲資產。做 3D 網站、遊戲模型、GLB 時使用：先選取得路線（程式畫、素材庫、AI 生成、精確建模），再整理驗收並記錄授權。有裝才用，沒裝就略過。
- `scripts/`：`profile.py` 與 `resources.json`（資源自檢與媒合）、`verify_models.py`（驗證你帳號上各生圖模型的實際行為，會耗額度）、`gen.py`、`imgtool.py`、`bench.py`、`openverse.py`、`scenes.py`（量參考影片的轉場）。

## 作者與授權

作者：Benny Lin。
授權：僅限個人使用，不得複製或轉散布。遇到問題請聯絡 benny940718@gmail.com。
