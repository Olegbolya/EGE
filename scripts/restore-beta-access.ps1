# Run once from the Windows account that previously deployed over "ssh bst".
# No private keys are read by this script. Only the check workflow is dispatched.
$ErrorActionPreference = 'Stop'
$repo = 'Olegbolya/EGE'
$environment = 'closed-beta'
$target = '95.105.7.135'
$login = 'deploy'

function Invoke-BetaGitHub {
    $result = & gh @args
    if ($LASTEXITCODE -ne 0) { throw "GitHub refused $($args[0]) $($args[1]). Check gh auth status and repository admin access." }
    return $result
}

function Get-BetaSettings([string]$kind, [string]$suffix) {
    $path = "repos/$repo/$suffix"
    $query = ".$kind[] | @base64"
    $values = @{}
    foreach ($line in (Invoke-BetaGitHub api --paginate $path --jq $query)) {
        $entry = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($line)) | ConvertFrom-Json
        $values[$entry.name] = $entry.value
    }
    return $values
}

$config = & ssh -G bst
if ($LASTEXITCODE -ne 0 -or $config -notcontains "hostname $target" -or
    $config -notcontains "user $login" -or $config -notcontains 'port 22') {
    throw 'Expected existing SSH alias bst for deploy@95.105.7.135 port 22. No changes made.'
}
$public = & ssh -o StrictHostKeyChecking=yes -o UpdateHostKeys=no -o ConnectTimeout=15 -o ForwardAgent=no bst 'test -f "$HOME/ege-beta/current/scripts/beta_backup.sh" && cat /etc/ssh/ssh_host_ed25519_key.pub'
if ($LASTEXITCODE -ne 0 -or @($public).Count -ne 1 -or
    $public -cnotmatch '^ssh-ed25519 (AAAAC3NzaC1lZDI1NTE5AAAAI[A-Za-z0-9+/]{43})( .*)?$') {
    throw 'Trusted beta server or public host key could not be verified. No changes made.'
}
$pin = "$target ssh-ed25519 $($Matches[1])"
$repoVars = Get-BetaSettings variables 'actions/variables'
$envVars = Get-BetaSettings variables "environments/$environment/variables"
$repoSecrets = Get-BetaSettings secrets 'actions/secrets'
$envSecrets = Get-BetaSettings secrets "environments/$environment/secrets"
if (!$repoSecrets.ContainsKey('DEPLOY_SSH_KEY') -and !$envSecrets.ContainsKey('DEPLOY_SSH_KEY')) {
    throw 'Existing DEPLOY_SSH_KEY not found. No changes made.'
}
$required = [ordered]@{DEPLOY_HOST=$target; DEPLOY_USER=$login; DEPLOY_PORT='22'; BETA_BACKUP_ENABLED='true'}
foreach ($name in @($required.Keys) + 'BETA_DEPLOY_ENABLED') {
    $expected = if ($name -eq 'BETA_DEPLOY_ENABLED') { 'true' } else { $required[$name] }
    foreach ($scope in @($repoVars,$envVars)) {
        if ($scope.ContainsKey($name) -and $scope[$name] -cne $expected) {
            throw "Existing $name conflicts with expected configuration. No changes made."
        }
    }
}
if (!$envSecrets.ContainsKey('DEPLOY_KNOWN_HOSTS') -and !$repoSecrets.ContainsKey('DEPLOY_KNOWN_HOSTS')) {
    $pin | & gh secret set DEPLOY_KNOWN_HOSTS --repo $repo --env $environment
    if ($LASTEXITCODE -ne 0) { throw 'Cannot set DEPLOY_KNOWN_HOSTS.' }
}
foreach ($name in $required.Keys) {
    if (!$envVars.ContainsKey($name) -and !$repoVars.ContainsKey($name)) {
        Invoke-BetaGitHub variable set $name --repo $repo --env $environment --body $required[$name]
    }
}
if (!$repoVars.ContainsKey('BETA_DEPLOY_ENABLED')) {
    Invoke-BetaGitHub variable set BETA_DEPLOY_ENABLED --repo $repo --body true
}
Invoke-BetaGitHub workflow run private-beta.yml --repo $repo --ref main -f operation=check -f confirm_private_beta=false
Write-Host 'Configuration check requested. No deployment requested.'
Write-Host "https://github.com/$repo/actions/workflows/private-beta.yml"
