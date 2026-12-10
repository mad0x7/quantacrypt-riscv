#!/usr/bin/env python3
"""Validate all supported ACVP cases for software and model-offload arithmetic."""
import shutil
import sys
import ctypes
import random
from common import *

def main():
    out=ROOT/'build/host';out.mkdir(parents=True,exist_ok=True)
    compiler=shutil.which('gcc') or shutil.which('clang')
    if not compiler: raise RuntimeError('Native C compiler required')
    reports=[]
    for mode in range(3):
        library=out/f'mode{mode}.so'
        flags=['-std=c11','-O2','-fwrapv','-Wall','-Wextra','-Werror',
               '-DBOARD_HOST_MODEL','-DDEFAULT_NTT_MODE='+str(mode)]
        sources=CORE+[MLDSA/'examples/platform.c']
        run([compiler]+flags+INCLUDE_FLAGS+['-shared','-fPIC']+sources+['-o',library])
        lib=ctypes.CDLL(str(library))
        lib.board_canonical.argtypes=[ctypes.c_int32];lib.board_canonical.restype=ctypes.c_uint32
        rng=random.Random(204)
        inputs=[-2147483648,2147483647,-8380417,8380417,-1,0,1]
        inputs += [rng.randrange(-2147483648,2147483648) for _ in range(10000)]
        if any(lib.board_canonical(x)!=x%8380417 for x in inputs):
            raise RuntimeError('Full-width residue conversion mismatch')
        exe=out/f'test{mode}'
        run([compiler]+flags+INCLUDE_FLAGS+sources+[MLDSA/'tests/test_mldsa44.c','-o',exe])
        run([exe])
        # Execute the original validator with only its library/result paths changed.
        text=(MLDSA/'tests/test_acvp.py').read_text()
        text=text.replace('str(ROOT / "build/libmldsa44.so")',repr(str(library)))
        result=out/f'acvp_mode{mode}.json'
        text=text.replace('(ROOT / "build/validation_acvp.json")',f'Path({str(result)!r})')
        script=out/f'acvp_mode{mode}.py'
        text=text.replace('ROOT = Path(__file__).resolve().parents[1]',f'ROOT = Path({str(MLDSA)!r})')
        script.write_text(text)
        run([sys.executable,script])
        reports.append(json.loads(result.read_text()))
    report={'status':'PASS','scope':'Native C API plus all supported NIST ACVP cases in modes 0/1/2',
        'source_sha256':source_hashes(),'modes':reports,
        'limitation':'Modes 1/2 use an independent host transform model; actual MMIO/RTL execution is checked separately.'}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS: all supported ACVP cases in three arithmetic modes')

if __name__=='__main__': main()
