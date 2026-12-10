"""Export the pinned source graph for Verilator simulation or Vivado."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]
FW = ROOT / 'build/firmware'
CASES = {'valid': 'PASS', 'digest': 'DIGEST', 'format': 'FORMAT', 'length': 'FORMAT',
         'ecdsa': 'ECDSA', 'mldsa': 'MLDSA', 'rollback': 'ROLLBACK', 'policy': 'POLICY',
         'storage': 'STORAGE', 'counter': 'STORAGE', 'tag': 'STORAGE', 'record-length': 'STORAGE'}


def run(command, cwd, log_path):
    print('Running:', ' '.join(map(str, command)), flush=True)
    with log_path.open('a') as log:
        log.write('Running: ' + ' '.join(map(str, command)) + '\n')
        log.flush()
        with subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True) as process:
            for line in process.stdout:
                print(line, end='', flush=True)
                log.write(line)
                log.flush()
            if process.wait():
                raise subprocess.CalledProcessError(process.returncode, command)


def tcl_path(path):
    value = path.as_posix()
    if '{' in value or '}' in value or '\\' in value:
        raise ValueError(f'Unsupported Tcl path: {value}')
    return '{' + value + '}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('flow', choices=['sim', 'vivado'])
    args = parser.parse_args()
    out = ROOT / 'build' / args.flow
    if args.flow == 'sim' and any(char.isspace() for char in str(out)):
        raise ValueError('Verilator requires a project path without spaces')
    out.mkdir(parents=True, exist_ok=True)
    target = 'sim' if args.flow == 'sim' else 'synth'
    log = out / 'run.log'
    log.write_text('')
    fusesoc = os.environ.get('FUSESOC', 'fusesoc')
    if fusesoc == 'fusesoc' and (ROOT / '.venv/bin/fusesoc').is_file():
        fusesoc = str(ROOT / '.venv/bin/fusesoc')
    (ROOT / 'build/FUSESOC_IGNORE').touch()
    run([fusesoc, '--cores-root=' + str(ROOT), 'run', '--target=' + target, '--build-root=' + str(out),
         '--setup', *(['--no-export'] if target == 'synth' else []),
         'local:quantacrypt:secure_soc:1.0'], ROOT, log)
    edam, = out.rglob('local_quantacrypt_secure_soc_1.0.eda.yml')
    work = edam.parent
    if target == 'sim':
        shutil.copyfile(FW / 'boot.mem', work / 'boot.mem')
        run(['make'], work, log)
        names = os.environ.get('CASES', 'valid storage valid digest format length ecdsa mldsa rollback policy counter tag record-length')
        cases = [part for name in names.split() for part in (FW / f'flash/{name}.bin', CASES[name])]
        if not cases:
            raise ValueError('Select at least one case')
        run([work / 'Vsecure_sim_top', *cases], work, log)
    else:
        files = yaml.safe_load(edam.read_text())['files']
        rtl, xdc, includes = [], [], set()
        for item in files:
            path = Path(os.path.relpath(work / item['name'], out))
            if not (out / path).is_file():
                raise FileNotFoundError(path)
            if item.get('is_include_file'):
                includes.add(path.parent)
            elif item.get('file_type') in ['systemVerilogSource', 'verilogSource']:
                rtl.append(path)
            elif item.get('file_type') == 'xdc':
                xdc.append(path)
        with (out / 'sources.tcl').open('w') as stream:
            print(f'set boot_mem {tcl_path(Path(os.path.relpath(FW / "boot.mem", out)))}', file=stream)
            for name, paths in [('rtl', rtl), ('xdc', xdc), ('includes', sorted(includes))]:
                print(f'set {name} [list ' + ' '.join(tcl_path(path) for path in paths) + ']', file=stream)
        print(f'Vivado source inventory: {len(rtl)} RTL, {len(xdc)} XDC, {len(includes)} include dirs')


if __name__ == '__main__':
    main()
