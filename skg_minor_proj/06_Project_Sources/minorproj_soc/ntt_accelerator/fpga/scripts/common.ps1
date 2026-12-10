$ErrorActionPreference = 'Stop'
$NttProjectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))

function Resolve-NttVivado([string]$Requested) {
    if ($Requested) {
        if (-not (Test-Path -LiteralPath $Requested -PathType Leaf)) {
            throw "Vivado executable not found: $Requested"
        }
        return (Resolve-Path -LiteralPath $Requested).Path
    }
    foreach ($name in @('vivado.bat', 'vivado')) {
        $command = Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($command) { return $command.Source }
    }
    throw 'Vivado is not on PATH. Use -Vivado with the full path to your installed bin\vivado.bat, or run from a Vivado command prompt.'
}

function Invoke-NttVivado([string]$Executable, [string]$Script, [string[]]$TclArguments, [string]$LogName) {
    $logDir = Join-Path $NttProjectRoot 'build\fpga\logs'
    New-Item -ItemType Directory -Force -Path $logDir | Out-Null
    $tag = '{0}-{1}-{2}' -f $LogName, [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffZ'), $PID
    $arguments = @('-mode', 'batch', '-source', $Script, '-log', (Join-Path $logDir "$tag.log"), '-journal', (Join-Path $logDir "$tag.jou"))
    if ($TclArguments.Count) { $arguments += @('-tclargs') + $TclArguments }
    Push-Location $NttProjectRoot
    try {
        & $Executable @arguments
        if ($LASTEXITCODE -ne 0) { throw "Vivado exited with code $LASTEXITCODE. See $logDir." }
    } finally { Pop-Location }
}
