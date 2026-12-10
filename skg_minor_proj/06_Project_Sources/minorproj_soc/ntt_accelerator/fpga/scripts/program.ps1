param(
    [string]$Vivado,
    [string]$BuildDirectory,
    [string]$Target,
    [string]$Device
)
. (Join-Path $PSScriptRoot 'common.ps1')
$exe = Resolve-NttVivado $Vivado
if (-not $BuildDirectory) {
    $pointer = Join-Path $NttProjectRoot 'build\fpga\latest_attempt.txt'
    if (-not (Test-Path -LiteralPath $pointer -PathType Leaf)) { throw 'No build found. Run build.ps1 first.' }
    $BuildDirectory = (Get-Content -LiteralPath $pointer -Raw).Trim()
}
$BuildDirectory = (Resolve-Path -LiteralPath $BuildDirectory).Path
# Empty arguments can be discarded by Windows batch launch. Tcl translates
# this explicit sentinel to the default auto-selection behavior.
if (-not $Target) { $Target = '__AUTO__' }
if (-not $Device) { $Device = '__AUTO__' }
Invoke-NttVivado $exe (Join-Path $PSScriptRoot 'program.tcl') @($BuildDirectory, $Target, $Device) 'program'
