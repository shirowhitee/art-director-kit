# 給 AI 助理

使用者要安裝這個 skill 包時，依 [README.md](README.md) 的「給 AI 助理的安裝指示」操作：

- 先檢查前置條件：`git --version`、`python3 --version`（Windows：`python --version`）。缺的要先告訴使用者並得到同意才裝，細節見 README 的「給 AI 助理的安裝指示」。
- 能在使用者電腦上執行指令：執行 `bash install.sh --web` 打開安裝頁，讓使用者自己勾選（Windows：`python webinstall.py --detach`，細節見 README）。
- 做不到（沙箱、受限、聊天模式）：**不要安裝任何一部分**，請使用者在終端機貼上 README「安裝」段落的那一行。
- 金鑰絕對不要請使用者貼進對話。
