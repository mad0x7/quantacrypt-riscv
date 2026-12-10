#!/usr/bin/env python3
"""Create a portable Arty lab ZIP from an explicit source-folder allowlist."""
import argparse
import hashlib
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = ('rtl', 'fpga', 'tb', 'sw', 'tools', 'tests', 'docs')
EVIDENCE = ('build/verification_report.json', 'build/reference_report.json',
            'build/fpga/fpga_verification_report.json', 'build/fpga/preparation_report.json',
            'build/fpga/fpga_verification_tb_ntt_fpga_clock_reset.json',
            'build/fpga/logs/host_unit_tests.log',
            'build/logs/simulate_tb_modmul.log', 'build/logs/simulate_tb_ntt_accelerator.log',
            'build/logs/simulate_tb_mmio.log', 'build/logs/reference.log',
            'build/fpga/logs/simulate_tb_ntt_uart_bridge.log',
            'build/fpga/logs/simulate_tb_ntt_uart_phy.log',
            'build/fpga/logs/simulate_tb_ntt_fpga_clock_reset.log')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'build/fpga/ntt_arty_a7_100t_lab.zip')
    args = parser.parse_args()
    files = [ROOT / name for name in ('README.md', 'verify.ps1', 'verify_fpga.ps1')]
    for name in SOURCE_DIRS:
        for path in (ROOT / name).rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts and path.suffix not in ('.pyc', '.zip'):
                files.append(path)
    files.extend(ROOT / path for path in EVIDENCE if (ROOT / path).is_file())
    for name in ('docs/FPGA_QUICKSTART.md', 'docs/FPGA_READINESS.md',
                 'fpga/rtl/ntt_fpga_top.sv', 'fpga/scripts/build.tcl'):
        if ROOT / name not in files:
            raise RuntimeError('Required package file missing: ' + name)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    manifest = []
    with zipfile.ZipFile(args.output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(set(files)):
            content = path.read_bytes()
            name = 'ntt_accelerator/' + path.relative_to(ROOT).as_posix()
            archive.writestr(name, content)
            manifest.append(hashlib.sha256(content).hexdigest() + '  ' + name)
        archive.writestr('ntt_accelerator/MANIFEST.sha256', '\n'.join(manifest) + '\n')
    with zipfile.ZipFile(args.output) as archive:
        damaged = archive.testzip()
        if damaged:
            raise RuntimeError('Archive integrity failure: ' + damaged)
    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    args.output.with_suffix('.zip.sha256').write_text(digest + '  ' + args.output.name + '\n', encoding='ascii')
    print(f'Packaged {len(manifest)} files: {args.output}')
    print(f'SHA256: {digest}')
    print('Source/scripts/evidence only. No Vivado, simulator binary, bitstream, or physical hardware result is bundled.')


if __name__ == '__main__':
    main()
