"""Validate the benchmark transcript from either Verilator or board UART."""
import re

START = b'CRYPTO BENCH START'
PASSED = b'CRYPTO BENCH PASSED'
FAILED = b'CRYPTO BENCH FAILED'
CLOCK_HZ = 50_000_000
BENCHMARKS = {
    'aes': (b'AES-128-CTR', (b'AES encrypt 64 B', b'AES decrypt 64 B')),
    'sha': (b'SHA-256', (b'SHA-256 hash 3 B', b'SHA-256 stream 56 B (13 + 43)')),
    'hmac': (b'HMAC-SHA-256', (b'HMAC tag 8 B (20 B key)', b'HMAC tag 54 B (131 B key)')),
    'ecdsa': (b'ECDSA P-256', (b'ECDSA verify 1 signature (precomputed 32 B digest)',)),
}
MODES = {**{key: name for key, (name, _) in BENCHMARKS.items()}, 'all': b'ALL'}
MEASUREMENT = re.compile(rb'  MEASURE (.+): ([1-9][0-9]*) cycles \(([0-9]+)\.([0-9]{2}) us\)')


def reports(lines):
    report = None
    for raw in lines:
        line = raw.rstrip(b'\r\n')
        if line == START:
            report = [line]
        elif report is not None:
            report.append(line)
            if line in (PASSED, FAILED):
                yield report
                report = None


def validate(report, expected=None):
    if len(report) < 4:
        raise ValueError('The benchmark report is incomplete')
    if report[1] == b'MODE: INVALID':
        raise ValueError('Invalid switch setting; use SW2:SW1:SW0 = 000 through 100')
    if report[-1] != PASSED:
        raise ValueError('One or more crypto checks failed')
    mode = next((key for key, name in MODES.items() if report[1] == b'MODE: ' + name), None)
    if mode is None or (expected is not None and mode != expected):
        raise ValueError(f'Switch selection mismatch: expected {expected or "a valid mode"}, got {mode}')
    if report[2] != b'CLOCK_HZ: ' + str(CLOCK_HZ).encode():
        raise ValueError('Missing or incorrect Ibex clock frequency')

    selected = tuple(BENCHMARKS) if mode == 'all' else (mode,)
    expected_tests = [b'TEST ' + BENCHMARKS[key][0] for key in selected]
    expected_results = [b'RESULT ' + BENCHMARKS[key][0] + b': PASS' for key in selected]
    if ([line for line in report if line.startswith(b'TEST ')] != expected_tests or
            [line for line in report if line.startswith(b'RESULT ')] != expected_results or
            any(line.startswith(b'  CHECK ') and line.endswith(b': FAIL') for line in report)):
        raise ValueError('The report did not pass exactly the selected checks')

    expected_operations = [operation for key in selected for operation in BENCHMARKS[key][1]]
    operations = []
    for line in report:
        if not line.startswith(b'  MEASURE '):
            continue
        match = MEASUREMENT.fullmatch(line)
        if match is None:
            raise ValueError(f'Invalid timing line: {line.decode(errors="replace")}')
        operation, cycles, microseconds, hundredths = match.groups()
        if int(microseconds) * 100 + int(hundredths) != int(cycles) * 100_000_000 // CLOCK_HZ:
            raise ValueError(f'Cycle count and latency disagree for {operation.decode()}')
        operations.append(operation)
    if operations != expected_operations:
        raise ValueError('A measurement is missing or was reported for the wrong operation')
    return mode
