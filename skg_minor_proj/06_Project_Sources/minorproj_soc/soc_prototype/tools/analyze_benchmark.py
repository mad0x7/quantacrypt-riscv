#!/usr/bin/env python3
"""Parse measured UART/simulation BENCH lines; never substitutes compute-only time."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs',nargs='+',type=Path)
    p.add_argument('--scope',required=True,choices=['rtl_simulation','physical_fpga'])
    p.add_argument('--build-report',required=True,type=Path)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();groups={}
    pattern=r'BENCH mode=([0-9a-f]+) op=([a-z_]+) cycles=(0x[0-9a-f]+)'
    for path in a.logs:
        text=path.read_text(errors='replace')
        if '\x00' in text:raise RuntimeError('Incomplete or corrupted log: '+str(path))
        if 'ALL TESTS PASSED' not in text or re.search(r'\b(?:FAIL:|TRAP\b)',text):
            raise RuntimeError('Incomplete/failed firmware log: '+str(path))
        for mode,op,cycles in re.findall(pattern,text):
            value=int(cycles,16)
            if value<=0: raise RuntimeError('Invalid cycle interval')
            groups.setdefault((int(mode,16),op),[]).append(value)
    build=json.loads(a.build_report.read_text());hz=build['config']['clock_hz']
    rows=[]
    for (mode,op),values in sorted(groups.items()):
        rows.append({'mode':mode,'operation':op,'samples':len(values),'cycles':values,
            'mean_cycles':statistics.mean(values),'min_cycles':min(values),'max_cycles':max(values),
            'mean_ms':statistics.mean(values)*1000/hz})
    comparisons=[]
    for op in ['keygen','sign','verify']:
        baseline=groups.get((0,op))
        for mode in [1,2]:
            accelerated=groups.get((mode,op))
            if baseline and accelerated:
                speedup=statistics.mean(baseline)/statistics.mean(accelerated)
                comparisons.append({'operation':op,'mode':mode,'speedup':speedup,
                    'latency_reduced':speedup>1})
    for mode in [1,2]:
        for prefix in ['ntt','intt']:
            sw=groups.get((mode,prefix+'_software'));hw=groups.get((mode,prefix+'_offload_total'))
            if sw and hw:
                speedup=statistics.mean(sw)/statistics.mean(hw)
                comparisons.append({'operation':prefix,'mode':mode,'speedup':speedup,'latency_reduced':speedup>1})
    if not comparisons: raise RuntimeError('No matched baseline/offload measurements')
    report={'scope':a.scope,'clock_hz':hz,'firmware_build':build,'measurements':rows,
        'comparisons':comparisons,'log_sha256':{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in a.logs},
        'boundary':'Caller intervals include conversion, transfer, polling, inverse mapping, software clearing and driver scrub; printing follows each timed interval.',
        'limitation':'Simulation cycles require a matching timing-passing routed FPGA build before claiming board latency.' if a.scope=='rtl_simulation' else
            'Pair with routed utilization/timing/DRC and exact bitstream identity; fixed-input signing samples do not describe all messages.'}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n')
    for row in comparisons: print(f"{row['operation']} mode {row['mode']}: {row['speedup']:.3f}x")

if __name__=='__main__':main()
