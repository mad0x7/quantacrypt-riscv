"""Capture and verify the standalone firmware transcript on the Arty A7-100T."""
import argparse
from pathlib import Path
import subprocess
import sys
import time

import serial

from build_crypto_selftest import BITSTREAM, OUT, SELFTEST
from crypto_bench_report import MODES, reports, validate


def program_board(cable):
    log = OUT / 'program.log'
    if not BITSTREAM.is_file():
        raise RuntimeError('No standalone FPGA image; run make crypto-bitstream first')
    print(f'Loading the standalone image over JTAG; programming log: {log}', flush=True)
    with log.open('w') as stream:
        subprocess.run([
            'vivado', '-mode', 'batch', '-source', SELFTEST / 'program.tcl', '-tclargs', BITSTREAM, cable,
        ], cwd=OUT, stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=180)


def serial_lines(port, log, timeout):
    deadline = time.monotonic() + timeout
    pending = b''
    while time.monotonic() < deadline:
        received = port.read(port.in_waiting or 1)
        if not received:
            continue
        log.write(received)
        log.flush()
        pending += received
        while b'\n' in pending:
            line, pending = pending.split(b'\n', 1)
            print(line.rstrip(b'\r').decode('ascii', errors='replace'), flush=True)
            yield line


def capture(port, log, timeout, expected=None):
    for report in reports(serial_lines(port, log, timeout)):
        return validate(report, expected)
    raise RuntimeError('No complete benchmark report; check the loaded image and press RESET with UART open')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('port', help='Serial port on the Digilent USB cable')
    parser.add_argument('--program', metavar='DIGILENT_SERIAL', help='Temporarily load the bitstream before listening')
    parser.add_argument('--expect', choices=MODES, help='Require the selected mode to match')
    parser.add_argument('--log', type=Path, default=OUT / 'uart.log')
    parser.add_argument('--timeout', type=float, default=30)
    args = parser.parse_args()
    if not args.port or (args.program is not None and not args.program.isalnum()):
        parser.error('provide a serial port and, for programming, a Digilent cable serial')
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        with serial.Serial(args.port, 115200, timeout=0.25, exclusive=True) as port, args.log.open('wb') as log:
            port.reset_input_buffer()
            if args.program:
                program_board(args.program)
            else:
                print('Listening; press the board’s RESET button now.', flush=True)
            mode = capture(port, log, args.timeout, args.expect)
    except (OSError, subprocess.SubprocessError, RuntimeError, ValueError) as error:
        sys.exit(f'FAIL: {error}')
    print(f'PASS: FPGA verified {MODES[mode].decode()}; UART log: {args.log}')


if __name__ == '__main__':
    main()
