# Deploy site/ to production (nginx :8088, /var/www/ege) via SSH alias "bst".
# Usage:  powershell -File scripts/deploy.ps1          (requires clean, pushed main)
#         powershell -File scripts/deploy.ps1 -Force   (skip git checks)
#         powershell -File scripts/deploy.ps1 -Rollback (restore latest backup)
param([switch]$Force, [switch]$Rollback)
$ErrorActionPreference = 'Stop'
$root   = Split-Path -Parent $PSScriptRoot
$site   = Join-Path $root 'site'
$remote = 'bst'
$web    = '/var/www/ege'
$url    = 'http://95.105.7.135:8088/'

function Run($cmd) { Write-Host "> $cmd" -ForegroundColor DarkGray; & cmd /c $cmd; if ($LASTEXITCODE) { throw "Failed: $cmd" } }

if ($Rollback) {
    Run "ssh $remote ""f=`$(ls -1t ~/backups/ege-*.tgz | head -1); echo restoring `$f; sudo rm -rf $web.new && sudo mkdir $web.new && sudo tar -xzf `$f -C $web.new && sudo rm -rf $web.old && sudo mv $web $web.old && sudo mv $web.new $web"""
    exit 0
}

Push-Location $root
try {
    if (-not $Force) {
        if (git status --porcelain) { throw 'Working tree is dirty. Commit first (or use -Force).' }
        git fetch -q origin
        if ((git rev-parse HEAD) -ne (git rev-parse origin/main)) { throw 'HEAD != origin/main. Push first (or use -Force).' }
    }
    $rev = (git rev-parse --short HEAD)
    $ts  = Get-Date -Format 'yyyyMMdd-HHmmss'
    $tgz = Join-Path $env:TEMP "ege-site-$ts.tgz"
    Run "tar -czf ""$tgz"" -C ""$site"" ."
    Run "scp -q ""$tgz"" ${remote}:/tmp/ege-site.tgz"
    # backup current -> ~/backups (keep 10), unpack new into .new, atomic-ish swap
    $sh = "set -e; mkdir -p ~/backups; sudo tar -czf ~/backups/ege-$ts.tgz -C $web .; sudo chown `$USER ~/backups/ege-$ts.tgz; " +
          "ls -1t ~/backups/ege-*.tgz | tail -n +11 | xargs -r rm; " +
          "sudo rm -rf $web.new; sudo mkdir $web.new; sudo tar -xzf /tmp/ege-site.tgz -C $web.new; " +
          "echo $rev | sudo tee $web.new/version.txt >/dev/null; sudo chown -R root:root $web.new; sudo find $web.new -type d -exec chmod 755 {} +; sudo find $web.new -type f -exec chmod 644 {} +; " +
          "sudo rm -rf $web.old; sudo mv $web $web.old; sudo mv $web.new $web; rm /tmp/ege-site.tgz"
    Run "ssh $remote ""$sh"""
    Remove-Item $tgz
    $v = (Invoke-WebRequest -UseBasicParsing "${url}version.txt").Content.Trim()
    if ($v -ne $rev) { throw "Verification failed: server version '$v' != '$rev'" }
    Write-Host "Deployed $rev -> $url" -ForegroundColor Green
} finally { Pop-Location }
