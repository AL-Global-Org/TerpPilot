<#
Gets TerpPilot, or the newest version of it, and sets it up. In PowerShell:

  irm https://raw.githubusercontent.com/OnlyTerp/TerpPilot/main/get.ps1 | iex

It goes to a folder called TerpPilot in your user folder ($env:TERPPILOT_HOME chooses another one) and then asks what you want to run on
($env:TERPPILOT_INSTALL = '-Brain local -Voice local -Yes' answers that beforehand, for scripts and agents). Run inside an existing copy, which is what
update.cmd does, it brings that copy up to date. Your settings, sign-ins and history in data/ and your own add-ons in addons/ are left alone.
#>
& {
    param($Here)
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    $repo = 'https://github.com/OnlyTerp/TerpPilot'
    function Say($text) { Write-Host ''; Write-Host "  $text" -ForegroundColor Green }
    function Stop-Here($text) { Write-Host ''; Write-Host "  $text" -ForegroundColor Yellow; Write-Host ''; $global:LASTEXITCODE = 1 }
    function Get-Zip($to) {         # the newest version, unpacked into $to
        $temp = Join-Path ([IO.Path]::GetTempPath()) ('terppilot-' + [Guid]::NewGuid().ToString('N'))
        $null = New-Item -ItemType Directory $temp
        try {
            [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -UseBasicParsing "$repo/archive/refs/heads/main.zip" -OutFile (Join-Path $temp 'it.zip')
            Expand-Archive (Join-Path $temp 'it.zip') $temp
            $null = New-Item -ItemType Directory -Force $to
            Get-ChildItem -LiteralPath (Join-Path $temp 'TerpPilot-main') -Force | Copy-Item -Destination $to -Recurse -Force
            return $true
        }
        catch { Write-Host "    $($_.Exception.Message)" -ForegroundColor DarkGray; return $false }
        finally { Remove-Item -LiteralPath $temp -Recurse -Force -ErrorAction SilentlyContinue }
    }
    $offline = 'That did not get through. Check the internet connection, and that https://github.com opens in your browser: some company networks block it. Then run this again.'
    if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') { return Stop-Here 'Whoever manages this PC has limited PowerShell, and this cannot work with that. Ask them to allow it, or use another PC.' }

    $new = -not ($Here -and (Test-Path -LiteralPath (Join-Path $Here 'src\app.py')))
    # not $HOME: on some company PCs that is a network drive
    $to = if (-not $new) { $Here } elseif ($env:TERPPILOT_HOME) { $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($env:TERPPILOT_HOME).TrimEnd('\') } else { Join-Path $env:USERPROFILE 'TerpPilot' }
    if ($new -and (Test-Path -LiteralPath (Join-Path $to 'src\app.py'))) { $new = $false }
    if ($new -and (Test-Path -LiteralPath $to) -and (Get-ChildItem -LiteralPath $to -Force | Select-Object -First 1)) {
        return Stop-Here "$to is there already and is not a whole TerpPilot. Rename or delete that folder, or choose another place, for example: `$env:TERPPILOT_HOME = '$to-2'. Then run this again."
    }
    $running = Get-Process python, pythonw -ErrorAction SilentlyContinue | Where-Object { "$($_.Path)".StartsWith((Join-Path $to '.venv\'), 'OrdinalIgnoreCase') }
    if ($running) { return Stop-Here 'TerpPilot is running, or another app such as Claude or Codex is using it. Right-click its icon next to the clock and choose Quit, or close that app, then run this again.' }
    try { [Net.WebRequest]::DefaultWebProxy.Credentials = [Net.CredentialCache]::DefaultNetworkCredentials } catch {}        # a company's proxy often wants the Windows sign-in

    $git = Get-Command git -ErrorAction SilentlyContinue
    if (-not $new -and (Test-Path -LiteralPath (Join-Path $to '.git'))) {
        if (-not $git) { return Stop-Here 'This copy was made with git, and git is not on this PC any more. Get it from https://git-scm.com/download/win and run this again.' }
        Say "Bringing $to up to date"
        $ErrorActionPreference = 'Continue'
        git -C $to fetch --quiet
        if ($LASTEXITCODE -ne 0) { return Stop-Here $offline }
        git -C $to merge --ff-only '@{u}'
        if ($LASTEXITCODE -ne 0) {
            if (git -C $to status --porcelain --untracked-files=no) { return Stop-Here 'You changed files that the new version changes too. Commit them, or put them aside with: git stash. Then run this again.' }
            if ("$(git -C $to log '@{u}..' --oneline)") { return Stop-Here 'This copy has commits of its own, so it cannot simply take the new version. Bring them together with: git pull --rebase' }
            return Stop-Here 'Git could not update it. The lines above say what is in the way. Move that, then run this again.'
        }
    }
    else {
        Say "Getting TerpPilot into $to"
        # A new one arrives next to its place and is moved there when it is whole, so a cut-off download never stands in the way
        $part = if ($new) { "$to.part" } else { $to }
        if ($new) { Remove-Item -LiteralPath $part -Recurse -Force -ErrorAction SilentlyContinue }
        $got = $false
        if ($new -and $git) {
            $ErrorActionPreference = 'Continue'
            git clone --quiet --depth 1 "$repo.git" $part
            $got = $LASTEXITCODE -eq 0
            $ErrorActionPreference = 'Stop'
        }
        if (-not $got) { $got = Get-Zip $part }
        if (-not $got) { return Stop-Here $offline }
        if ($new) {
            try { if (Test-Path -LiteralPath $to) { Remove-Item -LiteralPath $to }; Move-Item -LiteralPath $part $to }
            catch { return Stop-Here "It could not be moved to $to : $($_.Exception.Message) Close what uses that folder and run this again." }
        }
    }
    $ErrorActionPreference = 'Continue'
    $kept = -not $new -and (Test-Path -LiteralPath (Join-Path $to 'data\setup.toml'))
    $choice = @(if ($kept) { '-Keep' } elseif ($env:TERPPILOT_INSTALL) { -split $env:TERPPILOT_INSTALL } else { '-Shortcut' })          # an update asks before it installs a program that is missing
    $was = $env:PSModulePath; $env:PSModulePath = $null         # PowerShell 7 would send the older one to the wrong place
    powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $to 'src\install.ps1') @choice
    $code = $LASTEXITCODE; $env:PSModulePath = $was
    if ($new) { Write-Host "  It is in $to. start.cmd in there starts it, install.cmd repairs or changes it, remove.cmd takes it away." -ForegroundColor Green; Write-Host '' }
    $global:LASTEXITCODE = $code
} $PSScriptRoot
if ($PSScriptRoot) { exit $LASTEXITCODE }
