#!/usr/bin/env python3
"""Capture board firmware output with its build and bitstream identity."""
import argparse
import time
import serial
from common import *

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--build-report',type=Path,required=True)
    p.add_argument('--bitstream',type=Path,required=True)
    p.add_argument('--timeout',type=float,default=300)
    p.add_argument('--runs',type=int,default=1)
    a=p.parse_args()
    if a.runs<1 or a.timeout<=0:raise RuntimeError('Invalid capture limits')
    build=json.loads(a.build_report.read_text())
    bit_hash=hashlib.sha256(a.bitstream.read_bytes()).hexdigest()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    received=bytearray();started=time.monotonic();success=False
    connection=serial.Serial(port=None,baudrate=build['config']['uart_baud'],timeout=0.2)
    connection.port=a.port;connection.dtr=False;connection.rts=False
    print('Opening UART. Press the board reset button after the port opens.',flush=True)
    try:
        connection.open()
        with a.output.open('wb') as stream:
            while time.monotonic()-started<a.timeout:
                data=connection.read(4096)
                if data:
                    stream.write(data);stream.flush();received.extend(data)
                    print(data.decode('ascii',errors='replace'),end='',flush=True)
                if b'FAIL:' in received or b'TRAP' in received:break
                if received.count(b'ALL TESTS PASSED\n')>=a.runs:success=True;break
    finally:connection.close()
    report={'status':'PASS' if success else 'FAIL_OR_TIMEOUT','scope':'physical_fpga_uart',
        'port':a.port,'runs_required':a.runs,'seconds':time.monotonic()-started,
        'firmware_build':build,'bitstream_sha256':bit_hash,
        'uart_sha256':hashlib.sha256(received).hexdigest(),
        'limitation':'UART assertions must be associated with the programmed bitstream; resource/timing/security evidence is separate.'}
    a.output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    if not success:raise RuntimeError('No complete passing board output; inspect capture')

if __name__=='__main__':main()
