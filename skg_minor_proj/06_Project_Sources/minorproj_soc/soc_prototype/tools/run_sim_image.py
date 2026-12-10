#!/usr/bin/env python3
"""Run a new firmware image on an already verified, unchanged SoC model."""
import argparse
import tempfile
from common import *

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('firmware')
    p.add_argument('--model-from',default='compare',help='Completed build_soc.py sim build')
    a=p.parse_args();directory=ROOT/'build'/a.firmware;model=ROOT/'build'/a.model_from
    proof=json.loads((model/'sim_report.json').read_text())
    if proof['status']!='PASS':raise RuntimeError('Source model must have a complete PASS')
    hardware=RTL+[ROOT/'rtl/ibex_ntt_soc.sv',WORKSPACE/'ibex_setup/rtl/uart_tx.sv',ROOT/'sim/sim_main.cpp']
    for source in hardware:
        key=source.relative_to(WORKSPACE).as_posix()
        if hashlib.sha256(source.read_bytes()).hexdigest()!=proof['source_sha256'].get(key):
            raise RuntimeError('Model RTL/harness changed; rebuild full model: '+key)
    ibex=WORKSPACE/'ibex_setup/third_party/ibex'
    expected=json.loads((WORKSPACE/'ibex_setup/dependencies.json').read_text())['ibex']['revision']
    actual=subprocess.check_output(['git','-C',str(ibex),'rev-parse','HEAD'],text=True).strip()
    if actual!=expected:raise RuntimeError('Pinned Ibex revision changed')
    verify_ibex_content(ibex)
    binaries=list((model/'soc_sim').rglob('Vibex_ntt_soc'))
    if len(binaries)!=1:raise RuntimeError('Missing/ambiguous compiled model')
    build=json.loads((directory/'build_report.json').read_text())
    image=directory/'program.mem'
    if hashlib.sha256(image.read_bytes()).hexdigest()!=build['mem_sha256']:raise RuntimeError('Firmware image hash mismatch')
    work=Path(tempfile.mkdtemp(prefix='quantacrypt-image-'))
    import shutil
    shutil.copyfile(binaries[0],work/'Vibex_ntt_soc');(work/'Vibex_ntt_soc').chmod(0o755)
    shutil.copyfile(image,work/'program.mem')
    # Independent attempts never share a writable log, including concurrent runs.
    log=directory/('sim-'+work.name+'.log')
    with log.open('w') as stream:run([work/'Vibex_ntt_soc'],cwd=work,stdout=stream,stderr=subprocess.STDOUT)
    if 'PASS: two successful Ibex boots' not in log.read_text():raise RuntimeError('Missing two-boot PASS')
    shutil.copyfile(log,directory/'sim.log')
    # The reused binary proves RTL, while this build report identifies the new C
    # image. Do not label the original model's firmware hashes as this image's.
    actual_sources=dict(build['source_sha256'])
    for source in hardware:
        key=source.relative_to(WORKSPACE).as_posix()
        actual_sources[key]=proof['source_sha256'][key]
    (directory/'sim_report.json').write_text(json.dumps({'status':'PASS','target':'sim','firmware':a.firmware,
        'model_from':a.model_from,'source_sha256':actual_sources,
        'model_source_sha256':proof['source_sha256'],'firmware_report':build,
        'model_binary_sha256':hashlib.sha256(binaries[0].read_bytes()).hexdigest(),
        'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest(),'ibex_revision':actual,
        'limitation':'RTL simulation; no physical FPGA timing/resource/security claim.'},indent=2)+'\n')
    print(log)

if __name__=='__main__':main()
