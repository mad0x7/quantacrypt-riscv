param([string]$Vivado)
. (Join-Path $PSScriptRoot 'common.ps1')
$exe = Resolve-NttVivado $Vivado
Invoke-NttVivado $exe (Join-Path $PSScriptRoot 'preflight.tcl') @() 'preflight'
Write-Host 'Next: run simulate.ps1, then build.ps1. Python/pyserial are needed for the PC hardware test.'
