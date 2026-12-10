#!/usr/bin/env python3
"""Package prepared sources/images for the FPGA machine before physical testing."""
import datetime
import zipfile
from common import *

def main():
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    release=ROOT/'releases'/('source-handoff-'+stamp)
    release.mkdir(parents=True,exist_ok=False)
    archive=release/'fpga_preparation.zip'
    manifest={}
    def add(z,path):
        name=path.relative_to(WORKSPACE).as_posix()
        if name in manifest:raise RuntimeError('Duplicate entry: '+name)
        z.write(path,name)
        manifest[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for directory in [ROOT,NTT,MLDSA,WORKSPACE/'ibex_setup']:
            for path in sorted(directory.rglob('*')):
                relative=path.relative_to(directory)
                if not path.is_file() or any(part in ['.git','build','releases','__pycache__','third_party']
                                             for part in relative.parts):continue
                if path.name.startswith('.env'):continue
                add(z,path)
        for name in ['baseline','forward','both','compare-final','ntt',
                     'kat-keyGen-1-mode2','bus-error-load','bus-error-store']:
            directory=ROOT/'build'/name
            build=json.loads((directory/'build_report.json').read_text())
            for leaf,key in [('program.elf','elf_sha256'),('program.mem','mem_sha256')]:
                if hashlib.sha256((directory/leaf).read_bytes()).hexdigest()!=build[key]:
                    raise RuntimeError('Image identity mismatch: '+name+'/'+leaf)
            for path in sorted(directory.iterdir()):
                if path.is_file() and (path.suffix in ['.elf','.bin','.mem','.map','.su','.json'] or
                                      path.name=='sim.log'):
                    add(z,path)
        for directory in [ROOT/'build/host',ROOT/'build/bridge',NTT/'optimized/build']:
            for path in sorted(directory.rglob('*.json')):add(z,path)
        add(z,ROOT/'build/delivery_check.json')
        for leaf in ['PROTOTYPE_TARGETS.md','PROJECT_LEARNING_GAPS.md']:add(z,WORKSPACE/leaf)
        introduction='''# FPGA preparation handoff

This archive contains source, prepared firmware and local simulation evidence.
It contains no FPGA bitstream or claimed new FPGA utilization/timing result.
Unzip into a new directory; keep the included folder layout intact.

Start with soc_prototype/docs/FPGA_RUN_GUIDE.md and soc_prototype/README.md.
The prepared final comparison is soc_prototype/build/compare-final.

Install Git, Python and requirements, plus the HDL/RISC-V/Vivado tools described
in the README. Fetch the pinned upstream dependency from the extracted root:

    python3 -m pip install -r soc_prototype/requirements.txt
    python3 ibex_setup/tools/fetch_ibex.py
    python3 soc_prototype/tools/check_config.py

The QuantaCrypt setup is included; its Ibex Git dependency is fetched separately.
Private WSL tooling and Git metadata are omitted. Prepared images contain public
fixed test seeds/randomness and are demonstration firmware.

Run the standalone BRAM NTT experiment, then baseline, CPU NTT and matched ML-DSA
comparison. Save fresh routed reports and physical UART results before marking
the remaining FPGA milestones complete. T9/T10 instructions are in the guide.
'''
        z.writestr('HANDOFF_README.md',introduction)
        manifest['HANDOFF_README.md']=hashlib.sha256(introduction.encode()).hexdigest()
        summary={'status':'PREPARED_FOR_FPGA_TESTING','created_utc':stamp,'files':manifest,
                 'scope':'Sources, prepared firmware and local evidence; upstream Git dependency/toolchain required.',
                 'physical_fpga_test_performed':False}
        z.writestr('handoff_manifest.json',json.dumps(summary,indent=2)+'\n')
    (release/'handoff_manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:raise RuntimeError('Archive integrity failed')
        for name,expected in manifest.items():
            if hashlib.sha256(z.read(name)).hexdigest()!=expected:raise RuntimeError('Archive hash failed: '+name)
    print(archive)
    print('Archive SHA256:',hashlib.sha256(archive.read_bytes()).hexdigest())
    print('Files:',len(manifest),'Bytes:',archive.stat().st_size)

if __name__=='__main__':main()
