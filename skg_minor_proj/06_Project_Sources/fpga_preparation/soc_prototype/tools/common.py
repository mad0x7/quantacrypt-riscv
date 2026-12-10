from pathlib import Path
import json
import subprocess
import hashlib
import os

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
MLDSA = WORKSPACE / 'mldsa44_ibex/mldsa44_ibex'
NTT = WORKSPACE / 'ntt_accelerator'
CORE = ['src/mldsa44.c', 'src/sign_core.c', 'vendor/dilithium/fips202.c',
        'vendor/dilithium/packing.c', 'vendor/dilithium/poly.c',
        'vendor/dilithium/polyvec.c', 'vendor/dilithium/reduce.c',
        'vendor/dilithium/rounding.c', 'vendor/dilithium/symmetric-shake.c']
CORE = [MLDSA / x for x in CORE] + [ROOT / 'sw/ntt_software.c',
        ROOT / 'sw/ntt_dispatch.c', ROOT / 'sw/board_ntt.c']
INCLUDES = [MLDSA / x for x in ['include', 'src', 'vendor/dilithium', 'examples']]
INCLUDES += [ROOT / 'sw', NTT / 'sw']
INCLUDE_FLAGS = [arg for p in INCLUDES for arg in ['-I', str(p)]]
RTL = [NTT / 'rtl/ntt_pkg.sv', NTT / 'rtl/ntt_modmul.sv',
       NTT / 'rtl/ntt_twiddle_rom.sv', NTT / 'optimized/rtl/ntt_accelerator.sv',
       NTT / 'rtl/ntt_mmio.sv', ROOT / 'rtl/ibex_ntt_bridge.sv']

def run(command, **kwargs):
    print('Running:', ' '.join(map(str, command)), flush=True)
    return subprocess.run(list(map(str, command)), check=True, **kwargs)

def source_hashes():
    paths = list(ROOT.glob('sw/*')) + list(ROOT.glob('rtl/*')) + list(ROOT.glob('tools/*.py'))
    paths += CORE + RTL + [ROOT/'config.json', ROOT/'prototype.core']
    paths += [WORKSPACE/'ibex_setup/rtl/uart_tx.sv', ROOT/'sim/sim_main.cpp']
    paths += [p for folder in ['include','src','vendor/dilithium']
              for p in (MLDSA/folder).rglob('*') if p.suffix in ['.c','.h']]
    paths += [NTT/'sw/ntt_accelerator.h']
    return {p.relative_to(WORKSPACE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths if p.is_file()}

def array(name, value, ctype='uint8_t'):
    data = list(value)
    if not data: data = [0]
    rows = [', '.join(str(v) for v in data[i:i+16]) for i in range(0,len(data),16)]
    return f'static const {ctype} {name}[{len(data)}] = {{\n  ' + ',\n  '.join(rows) + '\n};\n'

def verify_ibex_content(ibex):
    """Compare checkout bytes with HEAD blobs; tolerate Windows CRLF/mode changes.

    This bypasses Windows/WSL index stat-cache differences without ignoring actual
    content edits. Symlink blobs are compared with link targets, not dereferenced.
    """
    tree=subprocess.check_output(['git','-C',str(ibex),'ls-tree','-rz','HEAD'])
    for record in tree.split(b'\0'):
        if not record:continue
        info,name=record.split(b'\t',1);mode,kind,expected=info.split()
        if kind!=b'blob':continue
        path=ibex/os.fsdecode(name)
        data=os.fsencode(os.readlink(path)) if path.is_symlink() else path.read_bytes()
        def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest().encode()
        if blob(data)!=expected and blob(data.replace(b'\r\n',b'\n'))!=expected:
            raise RuntimeError('Ibex tracked content differs from pinned HEAD: '+str(path))
