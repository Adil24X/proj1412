# Builds the image, creates a local kind cluster, and deploys TaskAPI + monitoring.
# Run from the project root:  .\scripts\setup.ps1
$ErrorActionPreference = "Stop"
$Cluster = "devops-demo"

function Invoke-Step([string]$Command) {
    Write-Host ">> $Command" -ForegroundColor Cyan
    Invoke-Expression $Command
    if ($LASTEXITCODE -ne 0) { throw "Command failed: $Command" }
}

foreach ($tool in "docker", "kind", "kubectl") {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        throw "'$tool' is not installed or not on PATH. See README prerequisites."
    }
}

if (-not (kind get clusters 2>$null | Select-String -SimpleMatch $Cluster)) {
    Invoke-Step "kind create cluster --name $Cluster --config k8s/kind-config.yaml"
} else {
    Write-Host "Cluster '$Cluster' already exists - reusing it." -ForegroundColor Yellow
}

Invoke-Step "docker build -t taskapi:local ./app"
Invoke-Step "kind load docker-image taskapi:local --name $Cluster"

Invoke-Step "kubectl apply -f k8s/app/"
Invoke-Step "kubectl apply -f k8s/monitoring/"

Invoke-Step "kubectl rollout status deployment/taskapi --timeout=120s"
Invoke-Step "kubectl rollout status deployment/prometheus -n monitoring --timeout=180s"
Invoke-Step "kubectl rollout status deployment/grafana -n monitoring --timeout=180s"

Write-Host ""
Write-Host "Ready!" -ForegroundColor Green
Write-Host "  TaskAPI     http://localhost:8080/docs"
Write-Host "  Prometheus  http://localhost:9090"
Write-Host "  Grafana     http://localhost:3000   (admin / admin)"
