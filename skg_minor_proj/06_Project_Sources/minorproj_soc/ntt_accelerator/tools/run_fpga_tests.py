#!/usr/bin/env python3
"""Run software + pin-level FPGA wrapper regressions using a real Icarus simulator."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
CORE = [line.strip() for line in (ROOT / 'rtl/files.f').read_text().splitlines() if line.strip()]
UART = ['fpga/rtl/ntt_uart_rx.sv', 'fpga/rtl/ntt_uart_tx.sv', 'fpga/rtl/ntt_uart_bridge.sv']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iverilog', default=os.environ.get('IVERILOG'))
    parser.add_argument('--vvp', default=os.environ.get('VVP'))
    parser.add_argument('--ivl-root')
    parser.add_argument('--skip-core', action='store_true', help='wrapper tests only; explicitly recorded in report')
    parser.add_argument('--only', choices=['tb_ntt_uart_bridge', 'tb_ntt_uart_phy', 'tb_ntt_fpga_clock_reset'],
                        help='run one FPGA testbench; save a separate subset report, without repeating passing core/host tests')
    args = parser.parse_args()
    if args.only:
        args.skip_core = True
    os.chdir(ROOT)
    build = ROOT / 'build/fpga'
    logs = build / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    report = {'scope': 'fpga_wrapper_rtl_subset' if args.only else 'fpga_wrapper_rtl',
              'selected_testbench': args.only, 'status': 'RUNNING', 'core_regression_included': not args.skip_core,
              'started_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'checks': [],
              'limitation': 'Simulation only. Clock primitive models are simplified. No Vivado implementation or physical-board validation.',
              'source_sha256': {}}
    for folder in ['rtl', 'fpga', 'tools']:
        for path in sorted((ROOT / folder).rglob('*')):
            if path.is_file() and path.suffix in ('.sv', '.py', '.xdc', '.tcl', '.ps1'):
                report['source_sha256'][path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()

    def run(name, command, marker=None, timeout=300):
        print(f'Running {name}', flush=True)
        started = time.monotonic()
        completed = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, timeout=timeout)
        (logs / (name + '.log')).write_text(completed.stdout, encoding='utf-8')
        passed = completed.returncode == 0 and (not marker or marker in completed.stdout)
        report['checks'].append({'name': name, 'status': 'PASS' if passed else 'FAIL',
                                 'returncode': completed.returncode,
                                 'command': command, 'seconds': round(time.monotonic() - started, 3),
                                 'log': f'build/fpga/logs/{name}.log'})
        print(completed.stdout, flush=True)
        if not passed:
            raise RuntimeError(f'{name}: exit code {completed.returncode}; failed or missing PASS marker')

    try:
        if not args.only:
            run('host_unit_tests', [sys.executable, '-m', 'unittest', 'discover', '-s', 'fpga/host/tests', '-v'])
        iverilog, vvp, backend = args.iverilog or shutil.which('iverilog'), args.vvp or shutil.which('vvp'), args.ivl_root
        local = ROOT / 'build/tools/iverilog/usr'
        if not iverilog and (local / 'bin/iverilog').exists() and os.name != 'nt':
            iverilog, vvp = str(local / 'bin/iverilog'), vvp or str(local / 'bin/vvp')
            backend = backend or next((path.parent.relative_to(ROOT).as_posix()
                                      for path in (local / 'lib').rglob('ivl') if path.is_file()), None)
        if not iverilog or not vvp:
            raise RuntimeError('Icarus/vvp unavailable. Use verify_fpga.ps1 with WSL, or the Vivado simulate.ps1 flow.')
        compiler_args = ['-B', backend] if backend else []
        run('iverilog_version', [iverilog] + compiler_args + ['-V'])
        if not args.skip_core:
            core_command = [sys.executable, 'tools/run_tests.py', '--iverilog', iverilog, '--vvp', vvp]
            if backend:
                core_command += ['--ivl-root', backend]
            run('core_regression', core_command, timeout=600)
        elif not args.only or args.only == 'tb_ntt_uart_bridge':
            run('generate_vectors', [sys.executable, 'tools/generate_vectors.py'])
        report['source_sha256']['rtl/ntt_twiddle_rom.sv'] = hashlib.sha256(
            (ROOT / 'rtl/ntt_twiddle_rom.sv').read_bytes()).hexdigest()
        suites = {
            'tb_ntt_uart_bridge': CORE + UART,
            'tb_ntt_uart_phy': UART[:2],
            'tb_ntt_fpga_clock_reset': CORE + UART + ['fpga/rtl/ntt_fpga_clock_reset.sv',
                'fpga/rtl/ntt_fpga_top.sv', 'fpga/tb/xilinx_clock_sim_models.sv'],
        }
        for top, sources in suites.items():
            if args.only and top != args.only:
                continue
            output = f'build/fpga/{top}.vvp'
            run('compile_' + top, [iverilog, '-g2012', '-Wall', '-Ibuild/vectors', '-s', top,
                                  '-o', output] + compiler_args + sources + [f'fpga/tb/{top}.sv'])
            run('simulate_' + top, [vvp, output], marker='PASS ' + top, timeout=600)
        report['status'] = 'PASS'
        return 0
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        report['status'] = 'FAIL'
        report['error'] = str(exc)
        print('FAIL:', exc, file=sys.stderr)
        return 1
    finally:
        report['finished_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        path = build / (f'fpga_verification_{args.only}.json' if args.only else 'fpga_verification_report.json')
        path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print('Report:', path)


if __name__ == '__main__':
    raise SystemExit(main())
