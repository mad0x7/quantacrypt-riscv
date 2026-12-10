#!/usr/bin/env python3
"""Run unchanged pin-level UART/clock benches with the BRAM core selected."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'optimized/build/fpga_tests';OUT.mkdir(parents=True,exist_ok=True)
local=ROOT/'build/tools/iverilog/usr'
iv=shutil.which('iverilog') or str(local/'bin/iverilog')
vvp=shutil.which('vvp') or str(local/'bin/vvp')
backend=[] if shutil.which('iverilog') else ['-B','build/tools/iverilog/usr/lib/x86_64-linux-gnu/ivl']
sources=[ROOT/p for p in ['rtl/ntt_pkg.sv','rtl/ntt_modmul.sv','rtl/ntt_twiddle_rom.sv',
 'optimized/rtl/ntt_accelerator.sv','rtl/ntt_mmio.sv']]
sources+=sorted((ROOT/'fpga/rtl').glob('*.sv'))
report={'scope':'Pin-level UART and simplified MMCM/reset simulation','checks':[]}
for top in ['tb_ntt_uart_bridge','tb_ntt_uart_phy','tb_ntt_fpga_clock_reset']:
    exe=OUT/(top+'.vvp')
    commands=[('compile',[iv,'-g2012','-Ibuild/vectors','-s',top,'-o',str(exe)]+backend+list(map(str,sources))+
        [str(ROOT/'fpga/tb/xilinx_clock_sim_models.sv'),str(ROOT/f'fpga/tb/{top}.sv')]),
        ('simulate',[vvp,str(exe)])]
    for stage,cmd in commands:
        result=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=300)
        (OUT/f'{top}_{stage}.log').write_text(result.stdout+result.stderr)
        if result.returncode:raise RuntimeError(top+' '+stage+' failed; see logs')
        if stage=='simulate' and 'PASS' not in result.stdout:raise RuntimeError('Missing explicit PASS')
    print(result.stdout,flush=True);report['checks'].append({'name':top,'status':'PASS'})
report['status']='PASS'
report['source_sha256']={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sources}
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
