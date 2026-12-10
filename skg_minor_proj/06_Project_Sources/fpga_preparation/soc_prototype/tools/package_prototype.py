#!/usr/bin/env python3
"""Freeze an explicit firmware/bitstream/report set with a SHA-256 manifest."""
import argparse
import datetime
import zipfile
from common import *

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--firmware',required=True,help='directory name under soc_prototype/build')
    p.add_argument('--bitstream',type=Path,required=True)
    p.add_argument('--reports',type=Path,required=True)
    p.add_argument('--milestone',required=True,choices=['P1','P2','P3'])
    p.add_argument('--performance-met',action='store_true')
    a=p.parse_args()
    if not a.bitstream.is_file() or a.bitstream.suffix!='.bit': raise RuntimeError('Provide actual bitstream')
    if not a.reports.is_dir(): raise RuntimeError('Provide actual report directory')
    firmware=ROOT/'build'/a.firmware
    required=[firmware/n for n in ['program.elf','program.bin','program.mem','program.map','build_report.json']]
    if not all(p.is_file() for p in required): raise RuntimeError('Missing firmware artifacts')
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    release=ROOT/'releases'/stamp;release.mkdir(parents=True,exist_ok=False)
    archive=release/'prototype.zip';manifest={}
    def add(z,path,name):
        if name in manifest: raise RuntimeError('Duplicate archive entry: '+name)
        z.write(path,name);manifest[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for directory in [ROOT,NTT,MLDSA,WORKSPACE/'ibex_setup']:
            for f in sorted(directory.rglob('*')):
                relative=f.relative_to(directory)
                if not f.is_file() or any(part in ['.git','build','releases','__pycache__'] for part in relative.parts):continue
                if f.name.startswith('.env'):continue
                if directory.name=='ibex_setup' and relative.parts[:2]==('third_party','ibex'):
                    add(z,f,'dependency_snapshot/ibex/'+Path(*relative.parts[2:]).as_posix())
                else: add(z,f,'source/'+f.relative_to(WORKSPACE).as_posix())
        artifacts=required+list(firmware.glob('*.su'))
        artifacts += [firmware/name for name in ['demo_reference.json','kat_case.json']
                      if (firmware/name).is_file()]
        for f in artifacts:add(z,f,'firmware/'+f.name)
        add(z,a.bitstream,'fpga/'+a.bitstream.name)
        for f in sorted(a.reports.rglob('*')):
            if f.is_file():add(z,f,'evidence/'+f.relative_to(a.reports).as_posix())
        for name in ['PROJECT_LEARNING_GAPS.md','PROTOTYPE_TARGETS.md']:
            add(z,WORKSPACE/name,'source/'+name)
        summary={'created_utc':stamp,'milestone_claimed':a.milestone,'performance_claimed':a.performance_met,
                 'files':manifest,'scope':'Evidence-backed laboratory prototype; see run guide for pass criteria'}
        z.writestr('manifest.json',json.dumps(summary,indent=2)+'\n')
    (release/'manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(archive);print('Archive SHA256:',hashlib.sha256(archive.read_bytes()).hexdigest())

if __name__=='__main__':main()
