#!/usr/bin/env python3
import shutil
import sys
from common import *

def main():
    out=ROOT/'build/bridge';out.mkdir(parents=True,exist_ok=True)
    local=NTT/'build/tools/iverilog/usr'
    iv=shutil.which('iverilog') or str(local/'bin/iverilog')
    vvp=shutil.which('vvp') or str(local/'bin/vvp')
    backend=[] if shutil.which('iverilog') else ['-B','build/tools/iverilog/usr/lib/x86_64-linux-gnu/ivl']
    exe=out/'tb_bridge.vvp'
    logs={}
    commands=[('compile',[iv,'-g2012','-s','tb_bridge','-o',exe]+backend+RTL+[ROOT/'tb/tb_bridge.sv']),
              ('simulate',[vvp,exe])]
    for name,cmd in commands:
        with (out/(name+'.log')).open('w') as stream:
            run(cmd,cwd=NTT,stdout=stream,stderr=subprocess.STDOUT)
        logs[name]=(out/(name+'.log')).read_text()
    if 'PASS tb_bridge' not in logs['simulate']: raise RuntimeError('Bridge PASS missing')
    report={'status':'PASS','scope':'Full-address decoder, exactly-once response, errors and checked transforms',
            'source_sha256':source_hashes(),'logs':logs}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(logs['simulate'])

if __name__=='__main__': main()
