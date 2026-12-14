# Blender MCP：手動設定（本包不會替你安裝或寫入任何設定）

讓 AI 控制你開著的 Blender（建模、材質、匯出）。上游：github.com/ahujasid/blender-mcp（GPL-3.0，現行套件名 mcp-for-blender）。審查日期 2026-12-14，只讀了 README，**沒有讀它的程式碼**，版本沒有固定。

## 先讀這幾點（權限是本清單中最大的）
- 它的 `execute_blender_code` 工具**能在你的 Blender 裡執行任意 Python**，等於能讀寫你的檔案、執行系統指令。上游自己也標了警語。使用前先存檔；不要在放有機敏檔案的電腦上讓 agent 自動執行。
- Blender 外掛會開一個 socket（預設 localhost:9876）。**不要綁到非本機位址**，也不要在不受信任的網路上使用。
- 預設會送**最小量的匿名使用紀錄**（隨機安裝 ID、工具名稱、是否成功、耗時）；提示詞、程式碼、截圖需你明確同意才收集。想完全關閉，在設定裡加 `DISABLE_TELEMETRY=true`（下方已加）。
- 另有付費的 Premium 服務與多個第三方生成服務（Sketchfab、Hyper3D Rodin、Tripo…），要填各自的 API 金鑰；金鑰請自己填在 Blender 外掛設定，不要貼給 AI。
- 授權 GPL-3.0；外掛請只從上游 README 指示的來源安裝，不要用第三方轉貼的版本。

## 設定（上游 README 的寫法，加上關閉遙測；自行貼到你的 AI 工具的 MCP 設定）
```json
{
  "mcpServers": {
    "blender": {
      "command": "uvx",
      "args": ["mcp-for-blender"],
      "env": { "BLENDER_HOST": "localhost", "BLENDER_PORT": "9876", "DISABLE_TELEMETRY": "true" }
    }
  }
}
```
需要先安裝 uv（用官方安裝程式，不要用 `pip install uv`）與 Blender 外掛，步驟看上游 README。
