# 美術 Skill 共享包 Windows 啟動器
# 注意：作者沒有 Windows 環境，這支腳本只有同事回報的一次實測（1.0.2 修正了編碼問題），仍可能有其他問題。
# 本檔必須存成「UTF-8 含 BOM」，否則 Windows PowerShell 5.1 會把中文讀成亂碼而無法執行；請不要用編輯器改成無 BOM。如果你試了有問題，請回報給作者。
#
# 它做的事：檢查 Git、Python → 缺的用 winget 安裝（會先問你）→ 用 Git Bash 執行 install.sh。
# Node.js 不是必要的；只有選了需要 npx 的 AI 工具時，install.sh 才會另外問你。
# 用法：在 PowerShell 裡執行   .\install.cmd   （它會用只對這一次放行的方式呼叫本檔，不用改系統設定）
# 直接執行 .\install.ps1 會被 Windows 預設的「指令碼已停用」擋下；若要直接跑：powershell -ExecutionPolicy Bypass -File .\install.ps1
# 其餘參數會原樣傳給 install.sh，例如： .\install.ps1 --with ppt,web

param([Parameter(ValueFromRemainingArguments = $true)] $Rest)

# 讓畫面與 Python 都用 UTF-8，避免中文亂碼（繁中 Windows 預設是 cp950）
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8; $OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'

Write-Host "美術 Skill 共享包（Windows 啟動器；尚未實測）"
Write-Host "作者 Benny Lin｜問題請聯絡 benny940718@gmail.com｜僅限個人使用，不得複製或轉散布"
Write-Host ""

function Have($cmd) { [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}
function Python-Ok {
  foreach ($c in 'python', 'python3') {
    try {
      & $c -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" 2>$null
      if ($LASTEXITCODE -eq 0) { return $true }
    } catch { }
  }
  return $false
}

$need = @()
if (-not (Have 'git'))  { $need += [pscustomobject]@{ Name = 'Git for Windows'; Id = 'Git.Git' } }
if (-not (Python-Ok))   { $need += [pscustomobject]@{ Name = 'Python 3';         Id = 'Python.Python.3.12' } }

if ($need.Count -gt 0) {
  Write-Host ("缺少：" + (($need | ForEach-Object { $_.Name }) -join '、'))
  if (-not (Have 'winget')) {
    Write-Host "找不到 winget。請到 Microsoft Store 安裝「應用程式安裝程式 (App Installer)」，或手動安裝上面的軟體後再執行本腳本。"
    exit 1
  }
  $ans = Read-Host "要用 winget 自動安裝嗎？（會從官方來源下載）[y/N]"
  if ($ans -notmatch '^(y|Y)') { Write-Host "已取消。請自行安裝後再執行。"; exit 1 }
  foreach ($n in $need) {
    Write-Host ("安裝 " + $n.Name + " …")
    winget install --id $n.Id -e --accept-package-agreements --accept-source-agreements
  }
  Refresh-Path
}

$bashCandidates = @(
  (Join-Path $env:ProgramFiles 'Git\bin\bash.exe'),
  (Join-Path ${env:ProgramFiles(x86)} 'Git\bin\bash.exe'),
  (Join-Path $env:LOCALAPPDATA 'Programs\Git\bin\bash.exe')
)
$bash = $bashCandidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $bash) {
  Write-Host "找不到 Git Bash。請確認 Git for Windows 已安裝，然後關掉這個視窗、重新開一個 PowerShell 再執行。"
  exit 1
}

$script = (Join-Path $PSScriptRoot 'install.sh') -replace '\\', '/'
Write-Host "用 Git Bash 執行 install.sh …"
Write-Host ""
& $bash $script @Rest
exit $LASTEXITCODE
