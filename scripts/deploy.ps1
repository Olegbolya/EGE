# Deploy site/ (including site/app/) and portable Docker backend to bst-server (/var/www/ege + /opt/ege).
# Usage:  powershell -File scripts/deploy.ps1          (requires clean, pushed main)
#         powershell -File scripts/deploy.ps1 -Force   (skip git checks)
#         powershell -File scripts/deploy.ps1 -Rollback (restore latest site backup)
param([switch]$Force, [switch]$Rollback)
$ErrorActionPreference = 'Stop'
$root   = Split-Path -Parent $PSScriptRoot
$site   = Join-Path $root 'site'
$remote = 'bst'
$web    = '/var/www/ege'
$opt    = '/opt/ege'
$url    = 'http://95.105.7.135:8088/'

function Run($cmd) { Write-Host "> $cmd" -ForegroundColor DarkGray; & cmd /c $cmd; if ($LASTEXITCODE) { throw "Failed: $cmd" } }

if ($Rollback) {
    Run "ssh $remote ""f=`$(ls -1t ~/backups/ege-*.tgz | head -1); echo restoring `$f; sudo rm -rf $web.new && sudo mkdir $web.new && sudo tar -xzf `$f -C $web.new && sudo chown -R root:root $web.new && sudo find $web.new -type d -exec chmod 755 {} + && sudo find $web.new -type f -exec chmod 644 {} + && sudo rm -rf $web.old && sudo mv $web $web.old && sudo mv $web.new $web"""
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
    $siteTgz = Join-Path $env:TEMP "ege-site-$ts.tgz"
    $apiTgz  = Join-Path $env:TEMP "ege-api-$ts.tgz"

    # 1. Pack static site (landing + /app/)
    Run "tar -czf ""$siteTgz"" -C ""$site"" ."
    Run "scp -q ""$siteTgz"" ${remote}:/tmp/ege-site.tgz"

    # 2. Pack portable backend + compose + nginx config + migrate script
    Run "tar -czf ""$apiTgz"" -C ""$root"" --exclude=""__pycache__"" --exclude=""*.pyc"" --exclude=""*.db"" docker-compose.yml .env.example backend deploy scripts/vps-migrate.sh"
    Run "scp -q ""$apiTgz"" ${remote}:/tmp/ege-api.tgz"

    # 3. Deploy static site with backup (keep 10)
    $shSite = "set -e; mkdir -p ~/backups; sudo tar -czf ~/backups/ege-$ts.tgz -C $web .; sudo chown `$USER ~/backups/ege-$ts.tgz; " +
              "ls -1t ~/backups/ege-*.tgz | tail -n +11 | xargs -r rm; " +
              "sudo rm -rf $web.new; sudo mkdir $web.new; sudo tar -xzf /tmp/ege-site.tgz -C $web.new; " +
              "echo $rev | sudo tee $web.new/version.txt >/dev/null; sudo chown -R root:root $web.new; " +
              "sudo find $web.new -type d -exec chmod 755 {} +; sudo find $web.new -type f -exec chmod 644 {} +; " +
              "sudo rm -rf $web.old; sudo mv $web $web.old; sudo mv $web.new $web; rm /tmp/ege-site.tgz"
    Run "ssh $remote ""$shSite"""

    # 4. Sync backend into /opt/ege, preserve existing .env, update nginx, rebuild & test
    $shApi = "set -e; sudo mkdir -p $opt; sudo chown `$USER:`$USER $opt; " +
             "rm -rf $opt/backend $opt/deploy $opt/scripts; " +
             "tar -xzf /tmp/ege-api.tgz -C $opt; rm /tmp/ege-api.tgz; " +
             "chmod +x $opt/scripts/vps-migrate.sh; " +
             "if [ ! -f $opt/.env ]; then " +
             "  PG=`$(openssl rand -hex 24); JWT=`$(openssl rand -hex 32); " +
             "  printf 'POSTGRES_USER=ege\nPOSTGRES_DB=ege\nPOSTGRES_PASSWORD=%s\nDATABASE_URL=postgresql+psycopg://ege:%s@db:5432/ege\nJWT_SECRET=%s\nENABLE_DEMO_LOGIN=true\nLLM_BASE_URL=\nLLM_API_KEY=\nLLM_MODEL=\nLLM_FALLBACK_BASE_URL=\nLLM_FALLBACK_API_KEY=\nLLM_FALLBACK_MODEL=\n' \"`$PG\" \"`$PG\" \"`$JWT\" > $opt/.env; " +
             "  chmod 600 $opt/.env; echo 'Created initial /opt/ege/.env'; " +
             "fi; " +
             "sudo cp $opt/deploy/nginx/ege.conf /etc/nginx/conf.d/ege.conf; " +
             "sudo nginx -t && sudo systemctl reload nginx; " +
             "cd $opt && docker compose up -d --build; " +
             "ok=0; for i in `$(seq 1 30); do if curl -sf http://127.0.0.1:8089/api/health >/dev/null; then ok=1; break; fi; sleep 1; done; " +
             "if [ `$ok -ne 1 ]; then echo 'API failed healthcheck'; docker compose logs --tail 60 api; exit 1; fi; " +
             "docker compose exec -T api pytest -q"
    Run "ssh $remote ""$shApi"""

    Remove-Item $siteTgz, $apiTgz -ErrorAction SilentlyContinue

    # 5. External smoke checks
    $v = (Invoke-WebRequest -UseBasicParsing "${url}version.txt").Content.Trim()
    if ($v -ne $rev) { throw "Verification failed: server version '$v' != '$rev'" }
    $h = (Invoke-WebRequest -UseBasicParsing "${url}api/health").Content.Trim()
    $appCode = (Invoke-WebRequest -UseBasicParsing "${url}app/").StatusCode
    Write-Host "Deployed $rev -> $url | health: $h | /app/: HTTP $appCode" -ForegroundColor Green
} finally { Pop-Location }
