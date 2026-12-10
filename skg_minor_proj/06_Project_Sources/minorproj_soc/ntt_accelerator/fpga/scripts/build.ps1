param(
    [string]$Vivado,
    [switch]$SynthOnly,
    [switch]$ProjectOnly
)
. (Join-Path $PSScriptRoot 'common.ps1')
if ($SynthOnly -and $ProjectOnly) { throw 'Choose either -SynthOnly or -ProjectOnly.' }
$exe = Resolve-NttVivado $Vivado
$mode = 'full'
if ($SynthOnly) { $mode = 'synth' }
if ($ProjectOnly) { $mode = 'project' }
Invoke-NttVivado $exe (Join-Path $PSScriptRoot 'build.tcl') @($mode) 'build'
$runDir = (Get-Content -LiteralPath (Join-Path $NttProjectRoot 'build\fpga\latest_attempt.txt') -Raw).Trim()
$status = (Get-Content -LiteralPath (Join-Path $runDir 'status.txt') -Raw).Trim()
$expected = @{full='BITSTREAM_READY'; synth='SYNTHESIS_ONLY'; project='PROJECT_READY'}[$mode]
if ($status -ne $expected) { throw "Expected $expected; build status is $status." }
Write-Host "Status: $status"
Write-Host "Artifacts: $runDir"
