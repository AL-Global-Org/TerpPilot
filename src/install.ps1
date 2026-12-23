<#
Sets TerpPilot up. Everything goes into this folder (.venv, src/shell/node_modules, data/), except programs you say yes to and the speech
models, which go where their own makers put them. Running it again repairs or changes a setup.

  install.cmd                                            asks what you want
  install.cmd -Brain claude -Voice chatgpt -Yes          your Claude and ChatGPT plans, no questions
  install.cmd -Brain local -Voice local -Yes             nothing leaves this PC. Finds Ollama, LM Studio, llama.cpp or vLLM by itself
  install.cmd -Brain local -Model qwen3.6:35b -Address http://127.0.0.1:11434/v1 -Voice local -Yes
  install.cmd -Brain api -Address https://openrouter.ai/api/v1 -Key OPENROUTER_API_KEY -Model vendor/model -Voice local -Yes

  -Yes        no questions; also installs the missing programs below. Never accepts anything for you beyond that
  -Gpu        on, off or auto: speech recognition on an NVIDIA card (about 1.3 GB more to download)
  -Shortcut   puts TerpPilot on your desktop
  -Keep       leaves data/setup.toml as it is
#>
param(
    [ValidateSet('', 'claude', 'chatgpt', 'api', 'local')][string]$Brain = '',
    [ValidateSet('', 'chatgpt', 'local', 'none')][string]$Voice = '',
    [string]$Model = '', [string]$Address = '', [string]$Key = '', [ValidateSet('', 'anthropic', 'openai')][string]$Maker = '',
    [ValidateSet('auto', 'on', 'off')][string]$Gpu = 'auto',
    [switch]$Yes, [switch]$Shortcut, [switch]$Keep
)
$ErrorActionPreference = 'Continue'
$Root = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $Root '.venv\Scripts\python.exe'
Set-Location $Root
$env:PYTHONUTF8 = '1'

function Say($text) { Write-Host ''; Write-Host "  $text" -ForegroundColor Green }
function Note($text) { Write-Host "    $text" -ForegroundColor DarkGray }
function Stop-Here($text) { Write-Host ''; Write-Host "  $text" -ForegroundColor Yellow; Write-Host ''; exit 1 }
function Ask-Yes($text) {
    if ($Yes) { return $true }
    return (Read-Host "    $text [Y/n]") -notmatch '^\s*n'
}
function Update-Path {      # a program that was installed a moment ago is not on this window's path yet. Each folder once: cmd ignores a path that is too long
    $all = (@([Environment]::GetEnvironmentVariable('Path', 'Machine'), [Environment]::GetEnvironmentVariable('Path', 'User'), $env:Path) -join ';') -split ';'
    $env:Path = ($all | Where-Object { $_ } | ForEach-Object { $_.TrimEnd('\') } | Select-Object -Unique) -join ';'
}
function Get-Program($id, $name) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { return $false }
    if (-not (Ask-Yes "$name is missing. Install it with winget?")) { return $false }
    winget install -e --id $id --accept-source-agreements --accept-package-agreements | Out-Host
    Update-Path
    return $true
}
function Find-Python {
    foreach ($v in '3.11', '3.12', '3.13', '3.14') {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            $exe = & py "-$v" -c 'import struct, sys; print(sys.executable if struct.calcsize(''P'') == 8 else str())' 2>$null
            if ($LASTEXITCODE -eq 0 -and $exe) { return "$exe".Trim() }
        }
        $exe = Join-Path $env:LOCALAPPDATA ('Programs\Python\Python' + $v.Replace('.', '') + '\python.exe')
        if (Test-Path $exe) { return $exe }
    }
    return $null
}

Write-Host ''
Write-Host '  TerpPilot' -ForegroundColor Green -NoNewline; Write-Host '  Talk to your PC. It does the rest.'

# ---- Python and its packages ----
if (-not (Test-Path $Py)) {
    $found = Find-Python
    if (-not $found) { $null = Get-Program 'Python.Python.3.11' 'Python 3.11'; $found = Find-Python }
    if (-not $found) { Stop-Here 'Python 3.11 or newer (64-bit) is needed: https://www.python.org/downloads/. Install it, then run this again.' }
    Say 'Making a Python of its own, in .venv'
    & $found -m venv (Join-Path $Root '.venv')
    if (-not (Test-Path $Py)) { Stop-Here 'That did not work. The lines above say why.' }
}
Say 'Python packages'
& $Py -m pip install --disable-pip-version-check -q -r (Join-Path $Root 'requirements.txt')
if ($LASTEXITCODE -ne 0) { Stop-Here 'A package could not be installed. The lines above say which. Check the internet connection and run this again.' }
Note 'done'

# ---- its hands ----
$driver = Join-Path $env:LOCALAPPDATA 'Programs\Cua\cua-driver\bin\cua-driver.exe'
if (-not (Test-Path $driver)) {
    Say 'Cua Driver: it does the clicking and typing (open source, by Cua)'
    if (Ask-Yes 'Run its official installer from https://cua.ai/driver/install.ps1?') {
        $told = Join-Path ([IO.Path]::GetTempPath()) 'terppilot-cua.txt'
        powershell -NoProfile -ExecutionPolicy Bypass -Command 'irm https://cua.ai/driver/install.ps1 | iex' *> $told
        if (Test-Path $driver) {
            Note 'done. By its own defaults it starts with Windows and sends Cua anonymous usage counts, never what is on your screen. To stop that:'
            Note 'cua-driver telemetry disable    and    cua-driver autostart disable'
        }
        else { Get-Content $told -Tail 25 | Out-Host; Note "It is not there yet. All it said is in $told" }
    }
}

# ---- its window ----
$shell = Join-Path $Root 'src\shell'
$have = Join-Path $shell 'node_modules\electron\dist\version'         # an update may ask for a newer one, for its security fixes
$want = (Get-Content (Join-Path $shell 'package.json') -Raw | ConvertFrom-Json).devDependencies.electron
if (-not (Test-Path (Join-Path $shell 'node_modules\electron\dist\electron.exe')) -or "$(Get-Content $have -ErrorAction SilentlyContinue)".Trim().TrimStart('v') -ne "$want".TrimStart('^', '~')) {
    Say 'The window (Electron)'
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { $null = Get-Program 'OpenJS.NodeJS.LTS' 'Node.js' }
    if (Get-Command npm -ErrorAction SilentlyContinue) {
        Push-Location $shell
        cmd /c 'npm install --no-fund --no-audit --loglevel=error && npx install-electron' | Out-Host
        Pop-Location
    }
    if (Test-Path (Join-Path $shell 'node_modules\electron\dist\electron.exe')) { Note 'done' }
    else { Note 'Skipped. TerpPilot will open in Edge instead: it works, but without drawing on the screen.' }
}

# ---- which parts ----
if (-not $Keep) {
    Say 'What it runs on'
    $choice = @()
    foreach ($p in @{ brain = $Brain; voice = $Voice; model = $Model; address = $Address; key = $Key; maker = $Maker }.GetEnumerator()) {
        if ($p.Value) { $choice += "--$($p.Key)"; $choice += $p.Value }
    }
    if ($Yes) { $choice += '--yes' }
    & $Py (Join-Path $Root 'src\configure.py') @choice
    if ($LASTEXITCODE -ne 0) { Stop-Here 'Nothing was changed in data/setup.toml. Fix that and run this again: what is installed stays installed.' }
}
$uses = (& $Py (Join-Path $Root 'src\configure.py') --uses) -split '\s+'

# ---- programs those parts need ----
if ($uses -contains 'claude' -and -not (Test-Path "$HOME\.local\bin\claude.exe") -and -not (Get-Command claude -ErrorAction SilentlyContinue)) {
    Say 'Claude Code: your Claude plan is reached through it'
    if (Ask-Yes 'Run its official installer from https://claude.ai/install.ps1?') {
        powershell -NoProfile -ExecutionPolicy Bypass -Command 'irm https://claude.ai/install.ps1 | iex' | Out-Host
        Update-Path
    }
}
if ($uses -contains 'chatgpt' -and -not (Get-Command codex -ErrorAction SilentlyContinue)) {
    Say 'Codex CLI: your ChatGPT plan and the live voice are reached through it'
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { Note 'It needs Node.js, or get it from https://learn.chatgpt.com/docs/codex/cli' }
    elseif (Ask-Yes 'Install it with npm install -g @openai/codex?') {
        foreach ($wait in 0, 15, 45) {          # a version that came out a minute ago can be listed before it can be downloaded
            if ($wait) { Note "That did not work. Once more in $wait seconds"; Start-Sleep $wait }
            cmd /c 'npm install -g @openai/codex' | Out-Host
            Update-Path
            if (Get-Command codex -ErrorAction SilentlyContinue) { break }
        }
    }
}

# ---- signing in ----
if (-not $Yes) {        # with -Yes nobody is there to do it. The app itself asks then, with a button
    foreach ($who in 'claude', 'chatgpt') {
        if ($uses -notcontains $who) { continue }
        $name = @{ claude = 'Claude'; chatgpt = 'ChatGPT' }[$who]
        if ("$(& $Py (Join-Path $Root 'src\accounts.py') $who)" -notin 'out', 'key') { continue }
        Say "Your $name account"
        if (Ask-Yes "Sign in to $name now? It opens your browser, and only $(@{ claude = 'Claude Code'; chatgpt = 'Codex' }[$who]) sees the sign-in") { & $Py (Join-Path $Root 'src\accounts.py') $who --sign-in }
    }
}

# ---- its ears ----
if ($uses -contains 'ears') {
    $card = $Gpu -eq 'on'
    if ($Gpu -eq 'auto' -and (Get-Command nvidia-smi -ErrorAction SilentlyContinue)) {
        $mb = 0; $null = [int]::TryParse("$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>$null | Select-Object -First 1)".Trim(), [ref]$mb)
        $card = $mb -ge 6000 -and (Ask-Yes 'Hear with your NVIDIA card? More accurate, about 1.3 GB more to download and 2.5 GB of its memory')
    }
    if ($card) {
        Say 'Libraries for speech recognition on your NVIDIA card'
        & $Py -m pip install --disable-pip-version-check -q nvidia-cublas-cu12 'nvidia-cudnn-cu12>=9,<10'
        $card = $LASTEXITCODE -eq 0
        if ($card) { Note 'done' }
    }
    Say 'Speech recognition models (from Hugging Face)'
    if ($card) { & $Py (Join-Path $Root 'src\configure.py') --ears gpu } else { & $Py (Join-Path $Root 'src\configure.py') --ears cpu }
}

if ($Shortcut) {
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'TerpPilot.lnk'))
    $link.TargetPath = Join-Path $Root '.venv\Scripts\pythonw.exe'
    $link.Arguments = '"' + (Join-Path $Root 'src\app.py') + '"'
    $link.WorkingDirectory = $Root
    $link.IconLocation = Join-Path $Root 'src\terppilot.ico'
    $link.Save()
}

Say 'Health check'
& $Py (Join-Path $Root 'src\doctor.py')
$ok = $LASTEXITCODE -eq 0
Write-Host ''
if ($ok) { Write-Host '  Ready. Run start.cmd, then press Ctrl+Alt+L and talk.' -ForegroundColor Green }
else { Write-Host '  Almost. Do what stands behind FIX above. A missing sign-in can wait: run start.cmd and click Sign in.' -ForegroundColor Yellow }
Write-Host ''
if (-not $ok) { exit 1 }
