"""Build one standalone Ibex image for Verilator and the Arty A7-100T."""
import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess

from crypto_bench_report import BENCHMARKS, PASSED, reports, validate

ROOT = Path(__file__).resolve().parents[1]
CRYPTO = ROOT / 'encryption_algorithms'
SELFTEST = CRYPTO / 'selftest'
IBEX = ROOT / 'ibex_setup'
OUT = ROOT / 'build/crypto_bench'
MEM = OUT / 'program.mem'
BITSTREAM = OUT / 'crypto_bench.bit'
RAM_BYTES = 64 * 1024


def firmware():
    prefix = os.environ.get('RISCV_PREFIX', 'riscv64-unknown-elf-')
    p256 = CRYPTO / 'vendor/p256-m'
    sw = IBEX / 'sw'
    elf = MEM.with_suffix('.elf')
    binary = MEM.with_suffix('.bin')
    sources = [sw / 'start.S', SELFTEST / 'main.c', *sorted(CRYPTO.glob('*/src/*.c')), p256 / 'p256-m.c']
    subprocess.run([
        prefix + 'gcc', '-std=c11', '-O2', '-g', '-Wall', '-Wextra', '-Werror',
        '-march=rv32imc_zicsr', '-mabi=ilp32', '-mcmodel=medany', '-msmall-data-limit=0',
        '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-ffunction-sections', '-fdata-sections',
        '-DMUL64_IS_CONSTANT_TIME', '-nostdlib', '-Wl,--gc-sections,--no-relax',
        f'-Wl,-Map,{elf.with_suffix(".map")}', '-T', sw / 'link.ld',
        '-I', sw, '-I', CRYPTO / 'include', '-I', p256, *sources, '-lgcc', '-o', elf,
    ], check=True)
    subprocess.run([prefix + 'objcopy', '-O', 'binary', elf, binary], check=True)
    payload = binary.read_bytes()
    if not 0x80 < len(payload) <= RAM_BYTES:
        raise ValueError(f'Invalid firmware size: {len(payload)} bytes')
    words = struct.iter_unpack('<I', payload.ljust(RAM_BYTES, b'\0'))
    MEM.write_text(''.join(f'{word:08x}\n' for word, in words))
    print(f'Standalone firmware: {len(payload)} bytes, {MEM}')


def fusesoc(flow):
    simulation = flow == 'sim'
    executable = os.environ.get('FUSESOC', 'fusesoc')
    if executable == 'fusesoc' and (ROOT / '.venv/bin/fusesoc').is_file():
        executable = str(ROOT / '.venv/bin/fusesoc')
    found = shutil.which(os.path.expanduser(executable))
    if not found:
        raise RuntimeError('FuseSoC not found; activate its environment or set FUSESOC')
    executable = Path(found).absolute()
    env = os.environ.copy()
    env['PATH'] = str(executable.parent) + os.pathsep + env.get('PATH', '')
    target = 'sim' if simulation else 'synth'
    core = 'local:quantacrypt:crypto_selftest:0.1' if simulation else 'local:secureboot:minimal_soc:0.1'
    work = OUT / flow
    command = [
        executable, f'--cores-root={IBEX}', f'--cores-root={SELFTEST}', 'run',
        f'--target={target}', f'--build-root={work}', '--setup',
        *(['--build', '--run'] if simulation else []), core, f'--MEM_FILE={MEM}',
    ]
    log = OUT / f'{flow}.log'
    print(f'Running {flow}; full log: {log}', flush=True)
    try:
        with log.open('w') as stream:
            kwargs = dict(env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)
            subprocess.run(command, cwd=ROOT, **kwargs)
            if not simulation:
                project, = work.rglob('local_secureboot_minimal_soc_0.1.tcl')
                candidate = project.parent / BITSTREAM.name
                subprocess.run([
                    'vivado', '-mode', 'batch', '-source', SELFTEST / 'build.tcl', '-tclargs',
                    project, candidate, OUT / 'reports',
                ], cwd=project.parent, **kwargs)
                shutil.copyfile(candidate, BITSTREAM)
    except (OSError, ValueError, subprocess.CalledProcessError):
        print('\n'.join(log.read_text(errors='replace').splitlines()[-80:]))
        raise
    if simulation:
        results = [report for report in reports(log.read_bytes().splitlines()) if report[-1] == PASSED]
        if [validate(report) for report in results] != ['all', *BENCHMARKS]:
            raise RuntimeError('Expected the all-algorithm run and four independent benchmark runs')
        for report in results[1:]:
            for line in report:
                if line.startswith((b'MODE: ', b'  MEASURE ', b'RESULT ')):
                    print(line.decode())
        print('PASS: all four independent modes and their cycle/time reports validated')
    else:
        print('\n'.join(log.read_text(errors='replace').splitlines()[-24:]))
        print(f'Standalone bitstream: {BITSTREAM}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('flow', choices=['firmware', 'sim', 'bitstream'])
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.flow == 'firmware':
        firmware()
    else:
        fusesoc(args.flow)


if __name__ == '__main__':
    main()
