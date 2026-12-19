# Build the GINO backend, and deploy it when called with -Deploy.
#   .\scripts\deploy.ps1            build only, needs Docker but no AWS login
#   .\scripts\deploy.ps1 -Deploy    build, then deploy stack "gino" to ap-south-1
param([switch]$Deploy)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot
$infra = Join-Path $root "infra"

# Only committed counting code may go live; another session may be halfway through an edit.
if ($Deploy) {
    $changes = git -C $root status --porcelain -- core
    if ($LASTEXITCODE -or $changes) { throw "core/ has uncommitted changes: $changes" }
    Write-Host "Deploying core/ from commit: $(git -C $root log -1 --format='%h %s' -- core)"
}

# The Docker build only sees infra/analyze, so give it a fresh copy of core/.
$staged = Join-Path $infra "analyze\core"
if (Test-Path $staged) { Remove-Item $staged -Recurse -Force }
New-Item -ItemType Directory $staged | Out-Null
Copy-Item (Join-Path $root "core\*.py") $staged

Push-Location $infra
try {
    sam build
    if ($LASTEXITCODE) { throw "sam build failed" }
    if ($Deploy) {
        # SAM cannot read "aws login" credentials, so hand it temporary ones. Never print them.
        $vars = aws configure export-credentials --format powershell
        if ($LASTEXITCODE) { throw "No AWS credentials. Run: aws login" }
        $vars | Out-String | Invoke-Expression
        # The stack reads the web push keys from SSM. They are made once and then kept.
        & (Join-Path $root ".venv\Scripts\python.exe") (Join-Path $root "scripts\vapid_keys.py") --aws
        if ($LASTEXITCODE) { throw "The web push key could not be prepared" }
        sam deploy --no-fail-on-empty-changeset
        if ($LASTEXITCODE) { throw "sam deploy failed" }
        # Keep one image only, so that storage stays at a few cents a month.
        $policy = Join-Path $infra "ecr-lifecycle.json"
        $repos = aws ecr describe-repositories --region ap-south-1 --query "repositories[?starts_with(repositoryName, 'gino')].repositoryName" --output text
        foreach ($repo in ($repos -split "\s+" | Where-Object { $_ })) {
            aws ecr put-lifecycle-policy --region ap-south-1 --repository-name $repo --lifecycle-policy-text "file://$policy" --query repositoryName --output text
            if ($LASTEXITCODE) { throw "The image clean-up rule could not be set" }
        }
    }
} finally {
    Pop-Location
    "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "AWS_CREDENTIAL_EXPIRATION" |
        ForEach-Object { Remove-Item "Env:$_" -ErrorAction SilentlyContinue }
}
