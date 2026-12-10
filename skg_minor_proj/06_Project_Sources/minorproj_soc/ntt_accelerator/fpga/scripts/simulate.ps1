param(
    [string]$Vivado,
    [string]$Python = 'python',
    [switch]$IncludeCoreTests
)
. (Join-Path $PSScriptRoot 'common.ps1')
$exe = Resolve-NttVivado $Vivado
$simRoot = Join-Path $NttProjectRoot 'build\fpga_sim'
New-Item -ItemType Directory -Force -Path $simRoot | Out-Null
Push-Location $NttProjectRoot
try {
    & $Python 'tools\generate_vectors.py'
    if ($LASTEXITCODE -ne 0) { throw 'Reference vector generation failed.' }
    $mode = 'fpga'
    if ($IncludeCoreTests) { $mode = 'all' }
    Invoke-NttVivado $exe (Join-Path $PSScriptRoot 'simulate.tcl') @($mode) 'simulate'
    $status = (Get-Content -LiteralPath (Join-Path $simRoot 'status.txt') -Raw).Trim()
    if ($status -ne 'PASS') { throw "FPGA simulation status: $status" }
} finally { Pop-Location }
