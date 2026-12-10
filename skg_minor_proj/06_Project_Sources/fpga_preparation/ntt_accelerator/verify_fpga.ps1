param([switch]$Setup)
$ErrorActionPreference = 'Stop'
$projectLinux = (& wsl.exe wslpath -a $PSScriptRoot).Trim()
if ($LASTEXITCODE -ne 0) { throw 'WSL could not resolve this folder. Use fpga/scripts/simulate.ps1 on the Vivado PC instead.' }
if ($Setup) {
    & wsl.exe --cd $projectLinux -e sh tools/setup_iverilog.sh
    if ($LASTEXITCODE -ne 0) { throw 'Icarus setup failed.' }
}
& wsl.exe --cd $projectLinux -e python3 tools/run_fpga_tests.py
if ($LASTEXITCODE -ne 0) { throw 'FPGA regression failed; inspect build/fpga/logs and fpga_verification_report.json.' }
