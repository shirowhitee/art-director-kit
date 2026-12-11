# 新手教學：從下載到第一次生圖

> 作者：Benny Lin｜問題請聯絡 benny940718@gmail.com｜僅限個人使用，不得複製或轉散布（見 [LICENSE.md](LICENSE.md)）。

整個流程約 15 到 20 分鐘，其中申請 Cloudflare 約 5 分鐘。你只需要會複製貼上，其餘由安裝腳本處理，而且**它會先告訴你要下載什麼、多大**。

流程總覽：**開終端機 → 下載 → 執行安裝 → 申請 Cloudflare 並取得兩串密碼 → 貼進去 → 第一次使用**

---

## 開始之前：先確認這三樣

安裝是用指令跑的，電腦要先有：

1. **一個能讀 skill 資料夾的 AI 工具**：[Claude Code](https://code.claude.com/docs/en/quickstart)、[OpenAI Codex](https://developers.openai.com/codex/cli)、[Cursor](https://cursor.com/download) 等，安裝方式看各家官方頁面。ChatGPT 或 Claude 的網頁聊天視窗讀不到電腦上的資料夾，不能用。
2. **git**。
3. **Python 3.8 以上**。

在終端機貼 `git --version` 和 `python3 --version`（Windows 第二個用 `python --version`），兩個都有顯示版本號就可以往下。找不到指令的話：macOS 會自動問你要不要安裝開發人員工具，按「安裝」；Windows 用 `winget install --id Git.Git -e` 和 `winget install --id Python.Python.3.12 -e`，裝完關掉 PowerShell 重開。不確定怎麼辦，把這一段貼給任何 AI 聊天視窗，請它帶你一步一步裝。

## 0. 最簡單：貼一行，用網頁安裝

照第 1 節打開終端機，貼上這一行按 Enter：

**macOS／Linux：**

```bash
git clone -q https://github.com/shirowhitee/art-director-kit.git ~/art-director-kit 2>/dev/null || git -C ~/art-director-kit pull -q --ff-only; bash ~/art-director-kit/install.sh --web
```

**Windows（PowerShell）**，電腦沒有 Git 的話先執行 `winget install --id Git.Git -e`，裝完關掉 PowerShell 重開：

```powershell
if (Test-Path "$HOME\art-director-kit") { git -C "$HOME\art-director-kit" pull -q --ff-only } else { git clone -q https://github.com/shirowhitee/art-director-kit.git "$HOME\art-director-kit" }; & "$HOME\art-director-kit\install.cmd"
```

瀏覽器會打開安裝頁：勾選要的能力與 AI 工具 → 按「開始安裝」→ 照完成頁的「下一步」做。完成頁最後會問要不要串接生圖模型（Antigravity、OpenAI、Cloudflare）；需要金鑰的會開本機表單（申請步驟寫在表單上），金鑰只存在你的電腦，**不要貼進 AI 對話**。

看到安裝頁並裝完的話，下面第 2、3 節可以略過。以下是終端機文字選單的做法。

> **只有 ChatGPT 的話**：ChatGPT 的網頁版或桌面版讀不到電腦上的 skill 資料夾，沒辦法直接用這個包。請先裝 **OpenAI Codex**（OpenAI 的程式助理），再做上面的安裝；安裝頁會偵測到它。生圖不能用 ChatGPT 訂閱，改用免費的 Cloudflare，或另外申請 OpenAI API 金鑰（按用量計費）。

---

## 1. 開啟終端機

終端機是一個可以輸入文字指令的視窗。下面任選一種。

| 你的環境 | 怎麼開 |
|---|---|
| **macOS** | 按 `Cmd + 空白鍵` 開啟 Spotlight，輸入 `Terminal`，按 Enter。 |
| **Windows** | 開始選單搜尋 **PowerShell** 開啟，第一次安裝用它。安裝完成後，也可以搜尋 **Git Bash**（Git 附的終端機）開啟，設定 Cloudflare 時用它比較方便。 |
| **Claude 桌面 App** | Code 分頁旁邊有 **Terminal（終端機）** 面板（依版本而定），可以直接在裡面輸入指令，不用另外開視窗。找不到就用上面系統的終端機。 |
| **VS Code、Cursor** | 內建終端機：選單 View → Terminal，或按 `` Ctrl + ` ``。 |

### 兩個重要提醒

- **不要在 AI 聊天框裡用 `!` 開頭的模式輸入密碼或 Token。** 那個模式沒有鍵盤輸入功能，貼上去的內容收不到，只會讓腳本卡住或存錯東西。需要輸入密碼的步驟，一律在真正的終端機裡做。
- 如果你不小心在那種地方執行了安裝或設定腳本，**腳本會自動幫你開一個新的終端機視窗**（macOS 與常見的 Linux 桌面；macOS 第一次可能會跳出授權詢問，請按允許）。到新視窗裡繼續就好。這個自動開窗的功能作者還沒有在所有環境實測，如果沒有跳出視窗，請照上面的表自己開一個。

---

## 2. 下載

在終端機輸入（這是一行，可以直接複製）：

```bash
git clone https://github.com/shirowhitee/art-director-kit.git
cd art-director-kit
```

- **Windows 還沒有 git**：在 PowerShell 先執行 `winget install --id Git.Git -e`，裝完**關掉 PowerShell 再重開**，再執行上面的指令。或者到 GitHub 頁面按 **Code → Download ZIP**，解壓縮後用 `cd` 進入那個資料夾（Windows 的 `install.ps1` 之後會幫你補裝 git）。
- **macOS** 第一次使用 git 時，如果提示要安裝「命令列開發人員工具」，按「安裝」，裝完重新執行即可。

---

## 3. 執行安裝

### macOS、Linux

```bash
bash install.sh
```

### Windows

在 PowerShell 裡進入下載的資料夾後執行：

```powershell
.\install.cmd
```

預設會**打開瀏覽器安裝頁**（和 macOS 一樣）。想用終端機文字選單的話執行 `.\install.cmd --menu`。缺 Git 或 Python 時，它會問你要不要用 winget 安裝。

`install.cmd` 會用「只對這一次放行」的方式執行 `install.ps1`，不會更改你電腦的安全設定。**請不要直接執行 `.\install.ps1`**：Windows 預設禁止執行 PowerShell 指令碼，會顯示「因為這個系統上已停用指令碼執行」。你也可以直接在檔案總管裡對 `install.cmd` 按兩下。

要帶參數時照加，例如 `.\install.cmd --with ppt,web`（有帶參數就不開網頁，直接用文字模式安裝）。

> Windows 版作者沒有環境可以測試：網頁版只在 Mac 上模擬測過判斷邏輯，真的 Windows 上還沒跑過；先前只有同事回報的一次試跑（已修正當時的亂碼與指令碼被禁用兩個問題）。仍可能有其他問題，請回報，謝謝。

### 安裝時會看到什麼

安裝腳本會一步一步做，**會先告訴你要下載什麼、多大，你按 Enter 同意才開始**。需要你回答的地方，答 `y` 再按 Enter 表示同意。

1. **檢查核心運作的元件。** 列出 Python、git、Node.js、Pillow／numpy、Chrome、ffmpeg 的狀態：`✓` 有、`-` 沒有但可以不用、`✗` 必要但缺少（會告訴你怎麼補）。每一項是什麼、要不要裝，見下面的 3-A。
2. **選擇要裝進哪些 AI 工具。** 偵測到的（例如你電腦上有 Claude Code、Codex、Cursor）會自動打勾。輸入編號可以切換，直接按 Enter 確認。
3. **勾選要安裝的 skill。** 像這樣：

   ```
   [A] 美術與品牌
     [x]  1  brand-identity     品牌視覺識別簡報…
     [x]  2  svg-logo-designer  由描述產出多版本 SVG 標誌
   [B] 簡報（PPT）
     [ ]  5  pptx               建立、讀取、編輯 PowerPoint 簡報
   [C] 網站設計
     [ ]  6  frontend-design    …
   ```

   - `[x]` 是已勾選，`[ ]` 是沒勾。**美術與品牌**預設勾選，其他都是延伸，由你決定。
   - 輸入**編號**切換單項：`5`，可以一次輸入多個：`5 6 7`，也可以用範圍：`6-9`。
   - 輸入**字母**切換整組：`B` 勾選整個簡報組，`C` 勾選整個網站設計組，再輸入一次就取消。
   - `all` 全選、`none` 全不選、`reset` 回到預設。
   - 想要去背功能，勾最底下的「去背模型」（約 168 MB）。
   - 選好後**直接按 Enter**。

4. **安裝方式與下載清單。** 例如：

   ```
   安裝方式：輕量（用 git 直接下載，不需要 Node.js，也不會下載 Node.js）
   這次可能會下載：
     • 第三方 skill：5 個，來自 4 個 GitHub 倉庫（純文字與腳本，每個倉庫約數 MB）
     • Python 套件 Pillow、numpy（約數十 MB，pip 下載）
   開始安裝嗎？ [Y/n]
   ```

   看一眼，同意就按 Enter。
5. **安裝。** 每個 skill 會顯示 `OK` 或 `✗`。失敗的重新執行同一個指令即可，已裝好的會自動略過。
6. **安裝 art-director，以及 Python 套件**（會問你要不要用 pip 安裝 `pillow numpy`，答 `y`）。
7. **安裝後自我檢查。** 自動跑一次健檢，確認剛裝的東西都正常（詳見 5-A）。

最後看到「完成。接下來」就成功了。**請把 AI 工具重新開啟**，新的 skill 才會載入。

想要跳過所有詢問、直接裝好：

```bash
bash install.sh --with ppt,web --agents claude-code,codex --yes
```

---

## 3-A. 核心運作的元件：裝了什麼、為什麼、多大

這個包需要的東西都列在這裡，安裝腳本不會偷偷多裝別的。

| 元件 | 用在哪 | 必要嗎 | 大小 | 怎麼取得 |
|---|---|---|---|---|
| **Python 3.8 以上** | 生圖與後製腳本（`art-director` 的核心） | **必要** | macOS 已內建 | macOS：執行 `xcode-select --install`；Windows：`winget install Python.Python.3.12`；Linux：`sudo apt install python3 python3-pip` |
| **Pillow、numpy** | 後製工具：裁切、合成、拼貼、摳背景 | **必要** | 約數十 MB（pip 下載） | 安裝腳本詢問後自動安裝 |
| **git** | 下載本包，以及下載第三方 skill | **必要** | 通常電腦已有 | macOS 第一次用時會提示安裝；Windows：`winget install Git.Git` |
| **Node.js** | **只用於「npx 安裝方式」**：由 `npx skills` 自動安裝與更新第三方 skill | **選用** | 約 40 MB | 見下面的說明，多數人**不需要裝** |
| Cloudflare 免費帳號 | 生圖 | 要生圖才需要 | 雲端，不佔電腦 | 第 4 節 |
| onnxruntime + 去背模型 | 去除任意背景 | 選用 | 約 168 MB 加數十 MB | 安裝時勾選「去背模型」 |
| ffmpeg | 把靜態圖做成影片鏡頭、剪輯 | 做影片才需要 | 約數十 MB | 見第 8 節常見問題 |
| Google Chrome | 用 HTML 排版再轉成圖（精確文字用） | 選用 | 通常電腦已有 | 官方網站下載 |

### Node.js 是必要的嗎？

**不是。** `art-director` 本身完全不需要 Node.js，它只是 Python 腳本。Node.js 唯一的用途是跑 `npx skills`，那是一個「自動把 skill 裝進各種 AI 工具」的工具。

- 如果你用的是 **Claude Code、Codex、Cursor**（多數人），安裝腳本會用**輕量方式**：直接用 git 把 skill 的檔案複製到位。**不需要 Node.js，也不會下載它。** 結果和用 npx 裝的完全相同（作者逐檔比對過，差異 0 處）。
- 只有在你選了**其他 AI 工具**（例如 Gemini CLI、Windsurf、Cline…），或你自己指定 `--npx` 時，才需要 Node.js。這時腳本會先說明，並問你要不要從官方網站下載（約 40 MB，驗證檔案沒被動過，不需要管理員密碼）。
- 想強制不用 Node.js：`bash install.sh --light`。

---

## 4. 申請 Cloudflare 並取得 API（選填）

> **這一節是選填。** 如果你的 AI 工具自帶生圖能力（例如部分 Gemini、GPT 系列的方案，或已接上 Canva），可以不申請 Cloudflare。第一次做美術任務時，AI 會先做「資源自檢」，看你的環境有什麼，再告訴你需不需要申請；真的沒有任何生圖資源時，它會在美術階段帶你做這一節。

生圖用的是 Cloudflare 的 Workers AI，**免費、不用信用卡**。你需要拿到兩串東西：**Account ID** 與 **API Token**。

### 4-1. 註冊或登入

1. 開啟 <https://dash.cloudflare.com/sign-up>。
2. 輸入 Email 和密碼，到信箱點驗證連結。
3. 如果問你要選方案，選 **Free**。

### 4-2. 找到 Workers AI 的 REST API 頁面

登入後，在左側選單點 **AI → Workers AI**，頁面上有一個 **Use REST API** 按鈕，點它。（下一步的腳本也會嘗試幫你直接打開，如果沒有跳到這一頁，就從左側選單自己點。）

### 4-3. 複製 Account ID

那一頁會顯示 **Account ID**，是 32 個英文字母和數字。把它複製起來，先放著。

### 4-4. 建立 API Token

1. 點 **Create a Workers AI API Token**。
2. 畫面會自動填好設定。請確認：
   - **Token name**：`Workers AI`（可以不改）。
   - **Permissions** 有兩列，都是 `Account` / `Workers AI`，一列等級是 **Read**，另一列是 **Edit**。
   - **Account Resources**：`Include` 你自己的帳號。
3. 按最下面的 **Create API Token**。
4. 下一頁會顯示 Token，旁邊有 **Copy** 按鈕。**這串只會顯示一次，關掉頁面就看不到了。** 先不要關。

### 4-5. 保管好

- Token 等於你帳號的鑰匙。**不要貼進 AI 對話、不要傳給別人、不要上傳到任何地方。** 每個人請用自己的帳號申請自己的。
- 萬一外洩，回 Cloudflare 的 API Tokens 頁面刪掉它再建一個新的。

---

## 5. 設定精靈：決定要納入哪些項目、輸入金鑰

在**真正的終端機**執行（macOS、Linux、Git Bash 都一樣）。這個指令很短、位置固定，**之後任何時候想重來或再改，都用它，不用問 AI**：

```bash
bash ~/.config/art-kit/setup
```

精靈會掃描你的電腦，列出可以納入的項目（Antigravity 生圖、Gemini、OpenAI、Cloudflare、素材資料夾、去背模型、ffmpeg…），每項都寫了**用途、成本、要不要下載**。**由你決定**要不要納入：

- 輸入**編號**（例如 `5`）：下載或整合那一項。
- 輸入 `skip 3`：這項先略過。
- 輸入 `later`：14 天後再問。
- 輸入 `?`：看說明。直接按 **Enter**：離開。

### 精靈會記住你的決定，只在需要時再問

它不會一直煩你。只有這幾種情況才會再問一次，並且把原因寫給你看：

| 情況 | 精靈顯示的理由 |
|---|---|
| 你選了「略過」，但後來電腦上新出現了相關的軟體（例如之後才裝了 Antigravity） | 新偵測到 X（你之前略過時還沒有） |
| 這個 skill 更新後新增了整合項目 | 改版後新增的整合項目 |
| 你選了「稍後」，已經過了 14 天 | 你之前選擇稍後，現在再問一次 |
| 你選了「納入」但沒有完成 | 你選擇納入，但還沒完成 |

AI 在規劃美術任務時如果發現有等你決定的項目，也會列出來問你一次；而且**每項只問一次**。更新後如果有新的整合項目，自動更新的通知裡也會提醒你。

### 它不會替你執行網路上的腳本

Antigravity 和 Gemini CLI 的安裝，精靈**只會顯示官方的指令**，並提醒你「先用 `less` 看過內容再執行」，由你自己在另一個終端機視窗執行；裝好後回精靈按 Enter，它會重新偵測。pip 套件、去背模型（下載後驗證大小與 MD5）則是你選了才由精靈處理。

### Cloudflare 的輸入流程

選 Cloudflare 後，精靈會帶你：

1. 問你要不要幫你打開 Cloudflare 登入頁（按 Enter 就會打開）。
2. 請你貼上 **Account ID**，按 Enter。這一欄會顯示出來，你可以核對。
3. 請你貼上 **API Token**。**這一欄貼上時畫面不會顯示任何字，這是正常的**；貼完它會告訴你**收到幾個字元**（讓你知道貼上有成功），再按 Enter。
4. 自動連到 Cloudflare 驗證，成功會列出你的帳號可用的生圖模型。

OpenAI、Gemini 的金鑰也是同樣的流程，而且會直接向對方確認這串金鑰有沒有效。

### 怎麼貼上

| 系統 | 貼上的方法 |
|---|---|
| macOS 終端機 | `Cmd + V` |
| Windows Git Bash | `Shift + Insert`，或在視窗上按滑鼠右鍵 |
| Linux 終端機 | `Ctrl + Shift + V` |

### 輸入錯了怎麼辦：不會結束，可以一直重來

**輸入錯誤不會讓程式結束。** 它會告訴你哪裡不對，然後讓你重新輸入：

- 看到「**按 Enter 重新輸入，輸入 q 離開**」：直接按 **Enter** 就能重貼；輸入 `q` 才會離開。
- 錯誤的金鑰**不會被儲存**。
- 如果已經存了、事後才發現貼錯：在精靈裡輸入 `reset 編號`（例如 `reset 5`），清掉那一項重新輸入。
- 離開後想再回來：`bash ~/.config/art-kit/setup`，隨時都可以。

| 訊息 | 原因與處理 |
|---|---|
| Account ID 應該是 32 位英數字 | 複製到的不是 Account ID，或多複製了別的字。回 4-3 重新複製，按 Enter 重貼。 |
| Token 看起來不對 | **最常見原因是第二次貼的還是 Account ID。** 回 Cloudflare 確認剪貼簿裡是 Token，按 Enter 重貼。 |
| Cloudflare 說這組憑證不對 | Account ID 或 Token 不對，或 Token 缺少 Workers AI 的 Read 和 Edit 權限。剛存的錯誤憑證已自動移除；回 4-4 重新建立 Token，按 Enter 重貼。 |
| OpenAI／Google 回應 401、403 | 這串金鑰不對或已失效。按 Enter 重貼。 |
| 連不上 Cloudflare／OpenAI／Google | 網路或公司代理問題。金鑰已先存好，網路正常後執行 `bash ~/.config/art-kit/setup` 或 `bash ~/.config/art-kit/setup --check` 確認。 |

> 如果你是從 AI 工具的聊天視窗用 `!` 開頭執行，那裡**沒有鍵盤輸入**。程式會自動幫你開一個新的終端機視窗接手（macOS 與常見的 Linux 桌面）；沒有跳出視窗就請自己開終端機，再執行上面的指令。從自動開啟的視窗執行時，結束前會停住等你按 Enter，視窗不會一閃就關掉。

---

## 5-A. 檢查一切是否正常

隨時可以做健檢，它會逐項確認並告訴你缺什麼、怎麼補：

```bash
bash install.sh --check            # 完整檢查（會連 Cloudflare 驗證憑證，不耗生圖額度）
bash install.sh --check --quick    # 不連網路
bash install.sh --check --live     # 另外真的生一張小圖，驗證整條生圖流程（會用掉一點每日額度）
```

或直接執行 skill 裡的檢查腳本：`bash ~/.agents/skills/art-director/scripts/check.sh`。你也可以直接對 AI 說：「幫我跑 art-director 的 check.sh 檢查」，它會替你執行並解釋結果。

它會檢查：

| 區塊 | 檢查什麼 |
|---|---|
| 核心運作的元件 | Python、Pillow／numpy、git、Node.js、Chrome、ffmpeg、去背模型 |
| skill 安裝位置 | `art-director` 是否裝好、檔案是否完整、另外裝了多少 skill |
| 腳本自我測試 | 在本機真的跑一次去背、裁邊、裁切、拼貼（不耗額度）；有去背模型就一併測去背 |
| Cloudflare 生圖憑證 | 憑證檔是否存在、權限是否正確、憑證是否有效（`--live` 才會真的生圖） |

結果符號：`✓` 正常、`-` 選用或可忽略、`✗` 有問題（旁邊會附修正方式）。有 `✗` 時代表必要的元件有問題，請先處理。安裝完成時，腳本也會自動跑一次 `--quick` 版。

---

## 5-B. 素材資料夾（選填）：讓 AI 先找現成的，不要每次重做

### 為什麼要有這個資料夾

AI 做簡報、網頁、影片時，常常需要 LOGO、背景、圖示。沒有素材資料夾，它每次都得重新生成，或上網另外找，結果是：

- 比較慢，而且生圖會用掉額度。
- 每次畫出來都不一樣，整份作品的風格不一致。
- 公司 LOGO 容易被畫錯。

有了它，AI 動手前會先到這裡找現成的；做完會把能重複使用的素材放回去，越用越多。你的官方 LOGO 只會用這裡的原檔，不會重畫、不會生成、不會從網路抓。

不設定也能正常使用，之後隨時可以補。

### 怎麼設定（用網頁，不用打指令）

1. 打開安裝頁（第 0 章貼的那一行，或之後「想加裝或檢查」那一行），找到「5. 素材資料夾（選填）」，按「了解並設定」。
2. 想用你已經有的資料夾：按「選擇現有資料夾」，在清單裡一層一層點進去，到了就按「選這個資料夾」。
3. 還沒有資料夾：按「新建資料夾」，先點進你要建在哪個位置（建議放在個人資料夾底下），名稱預設是「素材庫」，按「在這裡建立」。會自動建好分類子資料夾和說明檔。
4. 不想用：按「暫時不用」。不會刪除任何檔案，之後隨時能再設定。

網頁為了安全，只能選你個人資料夾底下的位置，而且只會列出資料夾名稱。想放在外接硬碟之類的地方，用頁面最下面「想放在個人資料夾以外的地方」那一段指令。

### 資料夾長什麼樣子

新建的資料夾會有這六個分類，你可以自己增減，原則是**依用途分類**，不要把檔案全堆在最外層：

```
素材庫/
├── README.md        分類與使用原則（AI 會先讀這份）
├── 公司/            公司 LOGO、標準字、色票
├── LOGO類型/        各產品或合作夥伴的標誌（SVG 或透明底 PNG 優先）
├── 網頁/            常用背景、主視覺、元件截圖
├── 簡報/            封面、章節底圖、通用圖示
├── 背景圖/          能跨專案重用的純淨背景、材質
└── 圖示/            通用圖示、示意圖元件
```

每個子資料夾裡建議放一份 `來源.md`，一行記一個檔案：檔名、來源（哪個工具生成、哪個網站、誰提供）、日期、授權或提示詞。日後要確認能不能商用，就靠這份。範例：

```
- logo-主色.svg｜官方提供｜2026-12-01｜公司內部使用
- hero-藍色漸層.png｜AI 生成（Cloudflare）｜2026-12-05｜提示詞：抽象藍色漸層背景，無文字
- 展場照片-01.jpg｜自行拍攝｜2026-11-20｜無限制
```

### 平常怎麼用

你只要：

- 把常用的 LOGO、背景、截圖丟進對應的子資料夾。
- 客戶的機密資料、合約、個資**不要**放進來。

其餘交給 AI：請它做簡報或網頁時，它會先讀 `README.md`、到對應子資料夾找；用到時是「複製一份進專案」，不會動到原檔。做完如果產生了能重複使用的東西（去背後的主體、乾淨背景、通用圖示），它會放回對應子資料夾並補上 `來源.md`；舊版會移到 `_舊版/`，不直接覆蓋。

### 怎麼確認 AI 找得到

在終端機執行（路徑換成你的 art-director 所在位置，預設在 `~/.claude/skills/art-director`）：

```bash
python3 ~/.claude/skills/art-director/scripts/profile.py assets show
```

會顯示目前設定的路徑和現有分類。設定存在 `~/.config/art-kit/profile/assets.json`，skill 每次都讀這個設定，所以在網頁上換位置之後不用改任何 skill。

## 6. 第一次使用

重新開啟你的 AI 工具，直接用口語下指令。不需要記任何指令，skill 會自己被載入。

第一次做美術任務時，AI 會先做**資源自檢**：掃描你的電腦有哪些工具與 skill、回報它自己內建了哪些能力（生圖、看圖等），再把不同的模型與工具編成分工（例如定稿交給品質最好的、草稿交給免費的、審稿盡量與生圖不同家），並存進本機的成長區 `~/.config/art-kit/profile/`。這個成長區在 skill 資料夾之外，**自動更新不會覆蓋它**。

先確認它裝好了：

> 你現在有哪些美術相關的 skill？

然後試試看：

> 幫我替一個「智能報價系統」的產品介紹頁做三張情境插圖，風格是乾淨的扁平向量、藍綠色系。先給我看樣稿再定稿。

它會先規劃要哪幾張圖、選模型、做樣稿給你挑，你選定後再做定稿，過程中會自己看圖、檢查有沒有亂碼字或變形。

更多範例：

- 「把這張圖的主體去背，放到另一張背景的右下角。」
- 「做一張有準確中文標題的簡報封面。」（AI 生背景，標題用 HTML 排版，字才會正確。）
- 「幫我做一份 10 頁的產品介紹簡報，每頁配圖。」（需要勾選簡報組 `pptx`。）

---

## 7. 額度與用量

- Cloudflare 免費方案**每天 10,000 neurons**，所有模型共用。作者實測，一輪 6 個模型各出 3 張、再加幾個測試（約 26 張）就用完了。
- 所以流程設計成**便宜的模型先出樣稿，確定方向才用貴的模型出定稿**。
- 額度用完時，腳本會明確告訴你「今天的免費額度可能用完了」並停止。隔天再用，不要反覆重試。
- 哪個模型每張花多少，作者還沒量。

---

## 8. 常見問題

| 狀況 | 處理 |
|---|---|
| 說找不到 `node`、`npx` | 多數情況不需要 Node.js（見 3-A）。若你選的 AI 工具需要它，重新執行 `bash install.sh`，腳本會問你要不要下載；裝好後**新開一個終端機**。 |
| 安裝 skill 時失敗、卡住、逾時 | 多半是網路或公司代理擋了 GitHub。換網路試試，或請 IT 協助放行 `github.com` 與 `nodejs.org`。重新執行同一個指令，已裝好的會略過。 |
| 說 `No module named 'PIL'` | 缺 Python 套件。執行 `python3 -m pip install --user pillow numpy`。 |
| pip 說 `externally-managed-environment` | 你的 Python 受系統管理。安裝腳本會問你要不要加 `--break-system-packages`（只裝到你的使用者目錄）。 |
| 去背說找不到模型 | 沒有勾選或沒下載去背模型。執行 `bash install.sh --with-rmbg`。 |
| 生圖回 `HTTP 400` | 參數被拒，多半是尺寸或模型名稱。請 AI 把完整錯誤訊息給你看。 |
| 回 `503` 或逾時 | 該模型暫時忙碌，換一個模型或等幾分鐘。 |
| AI 好像沒有用到 skill | 1. 重新開啟 AI 工具。 2. 把 `RULES-snippet.md` 的內容貼進你的 AI 工具的全域指示檔，讓它遇到設計任務時自動載入。 |
| 需要用 HTML 轉圖，找不到 Chrome | 安裝 Google Chrome；Windows 的路徑通常是 `C:\Program Files\Google\Chrome\Application\chrome.exe`。 |
| 想做影片但沒有 ffmpeg | macOS：`brew install ffmpeg`；Windows：`winget install ffmpeg`；Linux：`sudo apt install ffmpeg`。 |

---

## 9. 更新與移除

### 自動更新（不用每次自己打指令）

安裝時會問你要不要開啟自動更新，四個選項：

| 選項 | 做什麼 |
|---|---|
| **1. 全部自動更新**（建議） | 每天最多檢查一次，自動更新本包（`art-director`）和你用本包安裝的第三方 skill |
| 2. 只自動更新本包 | 第三方 skill 由你自己決定何時更新 |
| 3. 只提醒 | 有新版時告訴你，但不會自動更新 |
| 4. 關閉 | 不自動檢查 |

**它怎麼運作：** 每天第一次使用 AI 時，AI 會依 skill 裡的指示（以及你貼進全域指示檔的 `RULES-snippet.md`）靜默執行一次 `update.sh --auto`。今天已經檢查過、沒有新版、或你選了關閉，都**完全安靜**；有更新時只會出現一行通知。更新完要**重新開啟 AI 工具**，新版才會載入。

**更新的是什麼：**
- 本包：重新取得最新版 `art-director`，**你自己的 `notebook.md` 會保留**。
- 第三方 skill：只更新「用本包安裝的」那些，內容有變才會換，沒變的不動。

**請知道的風險：** 選 1 表示第三方作者每推出新版，你的電腦就會自動套用，而 skill 可能含腳本。你等於信任每一位原作者的每一次更新。如果你的公司要求先審查再更新，請選 2 或 3。

**限制：** 觸發靠的是「你使用 AI 的時候」，不是系統排程。如果好幾天沒開 AI，就不會更新，下次使用時才會補上。

常用指令（路徑也可以是 `~/.claude/skills/art-director/scripts/`）：

```bash
bash ~/.agents/skills/art-director/scripts/update.sh                 # 現在就手動更新（顯示過程）
bash ~/.agents/skills/art-director/scripts/update.sh --check         # 只看有哪些可以更新，不更新
bash ~/.agents/skills/art-director/scripts/update.sh --config notify # 改成只提醒（all／kit／notify／off）
bash ~/.agents/skills/art-director/scripts/update.sh --status        # 看目前設定與上次檢查時間
```

### 其他

```bash
git pull                              # 更新你下載的這個資料夾（安裝腳本與教學本身）
npx skills update -g                  # 如果你是用 npx 方式安裝，也可以用它更新第三方 skill
```

移除某個 skill：

```bash
npx skills remove <skill 名稱> -g     # 用 npx 安裝的
rm -r ~/.agents/skills/<skill 名稱>   # 輕量方式安裝的（Claude Code 的連結 ~/.claude/skills/<skill 名稱> 也一併刪）
```

移除 Cloudflare 憑證：刪掉資料夾 `~/.config/cloudflare-ai`。移除自動更新設定：刪掉 `~/.config/art-kit`。

---

## 10. 遇到問題

請連同**完整的錯誤訊息**（可以把終端機畫面複製下來）寄給作者 Benny Lin：benny940718@gmail.com。請**不要**把 Account ID 或 API Token 附上去。
