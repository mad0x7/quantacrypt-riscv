#!/usr/bin/env python3
"""Build board firmware with identical settings across software/offload modes."""
import argparse
import ctypes
import json
import shutil
import struct
import re
from common import *

def fixtures(directory):
    compiler = shutil.which('gcc') or shutil.which('clang')
    if not compiler: raise RuntimeError('Native gcc/clang is required to generate checked fixtures')
    library = directory/'reference.so'
    run([compiler, '-shared', '-fPIC', '-O2', '-fwrapv', '-DBOARD_HOST_MODEL'] + INCLUDE_FLAGS +
        CORE + [MLDSA/'examples/platform.c', '-o',library])
    lib = ctypes.CDLL(str(library))
    pk,sk,sig = (ctypes.create_string_buffer(n) for n in [1312,2560,2420])
    seed = bytes(range(32)); rnd = bytes(range(0xa0,0xc0))
    message = b'Ibex ML-DSA-44 software baseline: firmware image v1'
    context = b'minor-project'; length = ctypes.c_size_t()
    lib.mldsa44_keypair_from_seed.argtypes = [ctypes.c_void_p]*3
    lib.mldsa44_sign.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), ctypes.c_void_p,
        ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p]
    if lib.mldsa44_keypair_from_seed(pk,sk,seed): raise RuntimeError('Reference keygen failed')
    if lib.mldsa44_sign(sig,ctypes.byref(length),message,len(message),context,len(context),rnd,sk):
        raise RuntimeError('Reference sign failed')
    if length.value != 2420: raise RuntimeError('Reference signature length')
    (directory/'demo_vectors.h').write_text('#include <stdint.h>\n'+array('expected_pk',pk.raw)+
        array('expected_sk',sk.raw)+array('expected_signature',sig.raw))
    (directory/'demo_reference.json').write_text(json.dumps({
        'scope':'Fixed demo, native software arithmetic reference',
        'pk_sha256':hashlib.sha256(pk.raw).hexdigest(), 'sk_sha256':hashlib.sha256(sk.raw).hexdigest(),
        'signature_sha256':hashlib.sha256(sig.raw).hexdigest()},indent=2)+'\n')

def ntt_vectors(directory):
    from importlib.util import spec_from_file_location, module_from_spec
    spec = spec_from_file_location('reference_model',NTT/'tools/reference_model.py')
    mod = module_from_spec(spec); spec.loader.exec_module(mod)
    # Reuse the independent vectors produced and checked by the NTT regression.
    run([shutil.which('python3') or 'python','tools/generate_vectors.py'],cwd=NTT)
    src = NTT/'build/vectors'
    ins = [int(x,16) for x in (src/'input.memh').read_text().split()]
    exp = [int(x,16) for x in (src/'expected.memh').read_text().split()]
    modes = [int(x,16) for x in (src/'modes.memh').read_text().split()]
    (directory/'ntt_vectors.h').write_text('#include <stdint.h>\n#define VECTOR_CASES '+str(len(modes))+'\n'+
        array('vector_modes',modes)+array('vector_inputs',ins,'uint32_t')+array('vector_outputs',exp,'uint32_t'))

def kat_vector(directory,kind,case_id):
    source = MLDSA/f'tests/vectors/ML-DSA-{kind}-FIPS204.json'
    data = json.loads(source.read_text())
    selected = [(g,t) for g in data['testGroups'] for t in g['tests'] if t['tcId']==case_id]
    if len(selected)!=1: raise RuntimeError('tcId is not unique/present')
    group,test = selected[0]
    if kind!='keyGen' and (group.get('externalMu',False) or
       (group['signatureInterface']!='internal' and group['preHash']!='pure')):
        raise RuntimeError('Outside implemented API: prehash/external-mu')
    external = group.get('signatureInterface')=='external'
    values = {k:bytes.fromhex(test.get(k,'')) for k in ['seed','pk','sk','signature','message','context','rnd']}
    if group.get('deterministic',False): values['rnd']=bytes(32)
    if not external: values['context']=b''
    header = '#include <stdint.h>\n'
    header += '#define KAT_KIND '+str(['keyGen','sigGen','sigVer'].index(kind))+'\n'
    header += '#define KAT_EXTERNAL '+str(int(external))+'\n'
    header += '#define KAT_EXPECT_VALID '+str(int(test.get('testPassed',True)))+'\n'
    for k,v in values.items(): header+=f'#define KAT_{k.upper()}_LEN {len(v)}u\n'+array('kat_'+k,v)
    (directory/'kat_vector.h').write_text(header)
    (directory/'kat_case.json').write_text(json.dumps({'kind':kind,'tcId':case_id,'tgId':group['tgId'],
        'interface':group.get('signatureInterface','keygen'),'expected_valid':test.get('testPassed')},indent=2)+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('program',choices=['ntt','baseline','forward','both','compare','kat',
                                    'bus-error-load','bus-error-store'])
    p.add_argument('--mode',type=int,choices=[0,1,2],default=2,help='KAT mode')
    p.add_argument('--kat-kind',choices=['keyGen','sigGen','sigVer'],default='keyGen')
    p.add_argument('--tc-id',type=int,default=1)
    p.add_argument('--cc',default=None)
    p.add_argument('--label',help='Optional separate build directory name for an experiment')
    a=p.parse_args()
    name = a.program if a.program!='kat' else f'kat-{a.kat_kind}-{a.tc_id}-mode{a.mode}'
    if a.label:
        if not re.fullmatch(r'[A-Za-z0-9_-]+',a.label):raise RuntimeError('Label must be one simple directory name')
        name=a.label
    out=ROOT/'build'/name;out.mkdir(parents=True,exist_ok=True)
    cc=a.cc or shutil.which('riscv32-unknown-elf-gcc') or shutil.which('riscv64-unknown-elf-gcc')
    if not cc: raise RuntimeError('RISC-V gcc not found; use --cc or run in WSL')
    objcopy=cc.replace('gcc','objcopy'); size=cc.replace('gcc','size')
    if a.program.startswith('bus-error'):source=ROOT/'sw/bus_error_main.c'
    elif a.program=='ntt': ntt_vectors(out); source=ROOT/'sw/ntt_selftest.c'
    elif a.program=='kat': kat_vector(out,a.kat_kind,a.tc_id);source=ROOT/'sw/kat_main.c'
    else: fixtures(out);source=ROOT/'sw/demo_main.c'
    mode={'baseline':0,'forward':1,'both':2,'compare':0,'ntt':2,'kat':a.mode,
          'bus-error-load':0,'bus-error-store':0}[a.program]
    flags=['-std=c11','-Os','-g','-Wall','-Wextra','-Werror','-fwrapv','-march=rv32imc_zicsr',
        '-mabi=ilp32','-mcmodel=medany','-msmall-data-limit=0','-ffreestanding','-fno-builtin',
        '-ffunction-sections','-fdata-sections','-fstack-usage', '-DMLDSA44_IBEX',
        '-DDEFAULT_NTT_MODE='+str(mode)]
    if a.program=='compare': flags+=['-DBOARD_COMPARE_MODES']
    if a.program.startswith('bus-error'):
        flags+=['-DBOARD_EXPECT_BUS_ERROR='+('5' if a.program=='bus-error-load' else '7')]
    includes=INCLUDE_FLAGS+['-I',str(out)]
    sources=CORE+[ROOT/'sw/board_platform.c',source,ROOT/'sw/start.S']
    objects=[]
    for index,src in enumerate(sources):
        obj=out/f'{index:02}-{src.stem}.o';objects.append(obj)
        run([cc]+flags+includes+['-c',src,'-o',obj])
    elf=out/'program.elf';binary=out/'program.bin';mem=out/'program.mem'
    run([cc]+flags+['-nostdlib','-nostartfiles','-Wl,--gc-sections,--no-relax',
        '-Wl,-Map,'+str(out/'program.map'),'-T',ROOT/'sw/link.ld']+objects+['-lgcc','-o',elf])
    run([objcopy,'-O','binary',elf,binary]);run([size,elf])
    raw=elf.read_bytes()
    if raw[:6]!=b'\x7fELF\x01\x01' or struct.unpack_from('<I',raw,24)[0]!=0x80:
        raise RuntimeError('ELF entry or encoding mismatch')
    payload=binary.read_bytes();ram=json.loads((ROOT/'config.json').read_text())['ram_bytes']
    if len(payload)>0x20000: raise RuntimeError('Initialized bytes overlap reserved stack')
    payload+=bytes(ram-len(payload))
    mem.write_text(''.join(f'{int.from_bytes(payload[i:i+4],"little"):08x}\n' for i in range(0,ram,4)))
    report={'status':'BUILD_SUCCESS','program':name,'config':json.loads((ROOT/'config.json').read_text()),'compiler':cc,
        'flags':flags,'source_sha256':source_hashes(),'elf_sha256':hashlib.sha256(raw).hexdigest(),
        'mem_sha256':hashlib.sha256(mem.read_bytes()).hexdigest(),
        'limitation':'Build only; FPGA function, resource inference and timing remain to be measured.'}
    (out/'build_report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('READY:',mem)

if __name__=='__main__': main()
