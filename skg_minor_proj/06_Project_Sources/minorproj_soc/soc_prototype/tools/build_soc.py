#!/usr/bin/env python3
"""Build the integrated SoC using a previously built, identified firmware image."""
import argparse
import shutil
import sys
import tempfile
import os
from common import *

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('target',choices=['sim','synth'])
    p.add_argument('firmware',help='Build directory name, e.g. ntt, baseline, compare, kat-...')
    a=p.parse_args()
    directory=ROOT/'build'/a.firmware
    image=directory/'program.mem'
    if not image.is_file(): raise RuntimeError('Build firmware first: '+str(image))
    firmware_proof=json.loads((directory/'build_report.json').read_text())
    if hashlib.sha256(image.read_bytes()).hexdigest()!=firmware_proof['mem_sha256']:
        raise RuntimeError('Firmware image hash mismatch')
    frozen_sources=source_hashes()
    expected=json.loads((WORKSPACE/'ibex_setup/dependencies.json').read_text())['ibex']['revision']
    ibex=WORKSPACE/'ibex_setup/third_party/ibex'
    archive = ibex.parent/'ibex.sha256'
    if archive.is_file():
        head = (ibex.parent/'ibex.revision').read_text().strip()
        run(['sha256sum', '--check', '--quiet', archive], cwd=ibex)
    else:
        head = subprocess.check_output(['git','-C',str(ibex),'rev-parse','HEAD'],text=True).strip()
        verify_ibex_content(ibex)
    if head!=expected: raise RuntimeError('Pinned Ibex revision mismatch')
    fusesoc=shutil.which(os.environ.get('FUSESOC','fusesoc'))
    if not fusesoc and (WORKSPACE/'.venv/bin/fusesoc').is_file():
        fusesoc = str(WORKSPACE/'.venv/bin/fusesoc')
    if not fusesoc: raise RuntimeError('Install FuseSoC/Edalize first (see README)')
    saved_out=directory/('soc_'+a.target)
    # GNU Make/Verilator explicitly reject spaces in the build directory.
    out=Path(tempfile.mkdtemp(prefix='quantacrypt-sim-')) if a.target=='sim' else saved_out
    out.mkdir(exist_ok=True)
    log=directory/(a.target+'.log')
    base=[fusesoc,'--cores-root='+str(ibex),'--cores-root='+str(ROOT),'run',
          '--build-root='+str(out),'--target='+a.target]
    core=['local:quantacrypt:ntt_soc:0.1','--MEM_FILE=program.mem']
    try:
        with log.open('w') as stream:
            run(base+['--setup']+core,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
            shutil.copyfile(image,out/'program.mem')
            metadata=list(out.rglob('*.eda.yml'))
            for item in metadata: shutil.copyfile(image,item.parent/'program.mem')
            if a.target=='sim':
                if len(metadata)!=1: raise RuntimeError('Ambiguous simulator work directory')
                work=metadata[0].parent
                run(['verilator','--version'],stdout=stream,stderr=subprocess.STDOUT)
                make=['make']
                if os.environ.get('PROTO_CXX'):
                    make+=['CXX='+os.environ['PROTO_CXX'],'LINK='+os.environ['PROTO_CXX'],
                           'LDFLAGS=-fno-use-linker-plugin']
                run(make,cwd=work,stdout=stream,stderr=subprocess.STDOUT)
                run([work/'Vibex_ntt_soc'],cwd=work,stdout=stream,stderr=subprocess.STDOUT)
            else:
                import yaml
                if len(metadata)!=1: raise RuntimeError('Ambiguous Vivado work directory')
                work=metadata[0].parent
                edam=yaml.safe_load(metadata[0].read_text())
                def quote(value):
                    value=str(value).replace('\\','/')
                    if '{' in value or '}' in value: raise RuntimeError('Unsupported brace in source path')
                    return '{'+value+'}'
                sources=[];includes=set();constraints=[]
                for item in edam['files']:
                    path=work/item['name']
                    if item.get('is_include_file'): includes.add(path.parent)
                    elif item.get('file_type') in ['systemVerilogSource','verilogSource']:sources.append(path)
                    elif item.get('file_type')=='xdc': constraints.append(path)
                inventory=work/'sources.tcl'
                text='create_project -in_memory -part xc7a100tcsg324-1\n'
                text+='read_verilog -sv -define {SYNTHESIS FPGA_XILINX} -include_dirs [list '+\
                    ' '.join(quote(x) for x in sorted(includes))+'] [list '+\
                    ' '.join(quote(x) for x in sources)+']\n'
                for constraint in constraints: text+='read_xdc '+quote(constraint)+'\n'
                inventory.write_text(text)
                run(['vivado','-mode','batch','-source',ROOT/'tools/vivado_build.tcl',
                     '-tclargs',inventory,directory/'fpga_reports'],cwd=work,stdout=stream,stderr=subprocess.STDOUT)
    finally:
        if a.target=='sim': shutil.copytree(out,saved_out,dirs_exist_ok=True)
    if a.target=='sim' and 'PASS: two successful Ibex boots' not in log.read_text():
        raise RuntimeError('Missing full-system two-boot PASS')
    report={'status':'PASS','target':a.target,'firmware':a.firmware,'ibex_revision':head,
        'source_sha256':frozen_sources,'firmware_report':firmware_proof,
        'log':str(log),'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest(),
        'limitation':'RTL simulation is not FPGA utilization, timing or physical testing.'}
    if a.target=='synth':
        report['bitstreams']=[str(x) for x in (directory/'fpga_reports').glob('*.bit')]
        if not report['bitstreams']: raise RuntimeError('No bitstream produced')
        report['bitstream_sha256']={str(x):hashlib.sha256(x.read_bytes()).hexdigest()
                                   for x in (directory/'fpga_reports').glob('*.bit')}
        report['limitation']='Inspect routed timing/DRC and resources before programming; no physical test performed.'
    (directory/(a.target+'_report.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(log)

if __name__=='__main__': main()
