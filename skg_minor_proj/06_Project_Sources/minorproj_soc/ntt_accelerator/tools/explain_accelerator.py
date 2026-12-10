#!/usr/bin/env python3
"""Executable explanation of the ML-DSA NTT accelerator built in this project.

Run from any directory:
    python tools/explain_accelerator.py
    python tools/explain_accelerator.py --demo
    python tools/explain_accelerator.py --demo --json
    python tools/explain_accelerator.py --clock-mhz 100 --demo

This program explains existing hardware and demonstrates its mathematics in
Python. Real RTL verification is performed separately by tools/run_tests.py.
The clock option estimates time from simulated cycle counts; it does not
establish a clock frequency achievable on the selected FPGA.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys

# Locate the project relative to this script, rather than the working directory.
PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from reference_model import (
    N, Q, ROOT as NTT_ROOT, INV_N, MONT_R, MONT_R_INV, ZETAS,
    ntt, intt, ntt_direct, negacyclic_schoolbook, reduce_product_folds,
)

FORWARD_CYCLES = 6144
INVERSE_CYCLES = 7680
SCRUB_CYCLES = 256

# Each entry names a real deliverable and explains its function and boundaries.
COMPONENTS = [
    {
        'file': 'rtl/ntt_pkg.sv',
        'purpose': 'Field arithmetic shared by the hardware modules.',
        'details': [
            'add_mod computes (a+b) mod q for canonical 23-bit inputs.',
            'sub_mod computes (a-b) mod q with a fixed correction path.',
            'reduce_product accepts a full unsigned 46-bit product.',
            'Three folds use 2^23 = 8191 mod q, then one conditional subtraction.',
            'The RTL uses shift/add/subtract logic and fixed widths, without a divider or variable correction loop.',
        ],
    },
    {
        'file': 'rtl/ntt_modmul.sv',
        'purpose': 'Four-stage pipelined standard-domain modular multiplier.',
        'details': [
            'Stage 1 registers the 23x23-bit product in 46 bits.',
            'Stage 2 registers the first fold in 36 bits.',
            'Stage 3 registers the second fold in 27 bits.',
            'Stage 4 registers the final fold/correction as a canonical 23-bit result.',
            'A four-bit valid pipeline tracks transactions; clear cancels and erases in-flight work.',
            'The multiplier can accept one operand pair per clock; the current core issues one butterfly every six clocks.',
        ],
    },
    {
        'file': 'rtl/ntt_twiddle_rom.sv',
        'purpose': 'The public twiddle constants used by the transform.',
        'details': [
            'zeta[k] = 1753^BitRev8(k) mod 8380417.',
            'Entries 1 through 255 are used; entry 0 is a defined unused value.',
            'The case-based ROM is generated reproducibly by generate_vectors.py.',
            'Values are ordinary field residues, rather than Montgomery-encoded constants.',
        ],
    },
    {
        'file': 'rtl/ntt_accelerator.sv',
        'purpose': 'Complete 256-coefficient forward and normalized inverse NTT.',
        'details': [
            'Stores two input shares in separate 256x23-bit coefficient arrays.',
            'Runs one multiplier and separate operand registers per share, simultaneously.',
            'Forward butterfly: t=zeta*v; outputs are u+t and u-t modulo q.',
            'Inverse butterfly: outputs are u+v and (-zeta)*(u-v) modulo q, using the reverse twiddle sequence.',
            'Eight stages perform 1024 butterflies per lane.',
            'Inverse finishes with 256 multiplications per lane by 8347681, the inverse of 256 modulo q.',
            'Mode is captured at START; later changes of the live mode pin do not change the operation.',
            'Ready/valid streaming permits input gaps and output stalls.',
            'Reset, ZEROIZE, faults, and output completion use deterministic memory erasure.',
        ],
    },
    {
        'file': 'rtl/ntt_mmio.sv',
        'purpose': 'Generic synchronous 32-bit memory-mapped control interface.',
        'details': [
            'Allows a CPU to stage and commit input pairs, start either transform, poll status, and read output pairs.',
            'Samples one request per rising edge and produces its registered response after that edge.',
            'Checks alignment, full-word write strobes, coefficient ranges, access direction, and share order.',
            'Rejected requests preserve staged input and do not consume valid output.',
            'An adapter and address decoder for the selected Ibex SoC bus remain to be implemented.',
            'The ordinary shared CPU/bus path is outside the separate-share masking boundary.',
        ],
    },
    {
        'file': 'sw/ntt_accelerator.h',
        'purpose': 'C register definitions and a bounded polling driver example.',
        'details': [
            'Provides register offsets, commands, status bits, and error return codes.',
            'Validates canonical input shares and polls with a finite limit.',
            'Loads 256 pairs, requests the transform, drains 256 pairs, and waits for final scrubbing.',
            'Requests ZEROIZE after failures during a transaction.',
            'Actual device mapping, memory ordering/barriers, and ML-DSA call-site integration remain platform work.',
        ],
    },
    {
        'file': 'tools/reference_model.py',
        'purpose': 'Software models and independent mathematical correctness oracles.',
        'details': [
            'Implements forward/inverse butterfly models in ordinary modular arithmetic.',
            'Separately evaluates polynomials at the odd roots using Horner evaluation.',
            'Separately interpolates the inverse without using the butterfly schedule.',
            'Provides direct negacyclic schoolbook multiplication and a reduction model.',
            'These models are verification code; their execution time is not a hardware timing guarantee.',
        ],
    },
    {
        'file': 'tools/generate_vectors.py',
        'purpose': 'Reproducible test vectors and twiddle-ROM generation.',
        'details': [
            'Produces 24 cases: 12 input families, each tested forward and inverse.',
            'Families include zero, one, q-1, impulses, a ramp, alternating extremes, signed eta=2 coefficients, and seeded random data.',
            'Expected results come from independent evaluation/interpolation and are cross-checked with the butterfly models.',
            'Writes memh files, a case-count include, and a manifest with hashes.',
        ],
    },
    {
        'file': 'tb/tb_modmul.sv',
        'purpose': 'Arithmetic and multiplier pipeline testbench.',
        'details': [
            'Checks modular addition/subtraction and full-width reduction against widened arithmetic with modulo.',
            'Checks result order, pipeline valid timing, bubbles, and cancellation by clear.',
            'Covers boundary operands and deterministic random cases.',
        ],
    },
    {
        'file': 'tb/tb_ntt_accelerator.sv',
        'purpose': 'Full core correctness, timing, and lifecycle testbench.',
        'details': [
            'Checks each output share separately and the reconstructed polynomial.',
            'Checks external independent vectors, fresh sharings, and a zero-second-share functional case.',
            'Checks a real RTL round trip and X^255 * X = -1 via forward/pointwise/inverse composition.',
            'Compares public state/address traces and the exact computation cycle counts.',
            'Exercises stalls, ignored busy traffic, invalid inputs, partial-load aborts, reset, and zeroization.',
            'Inspects erased coefficient arrays and transient/pipeline registers.',
        ],
    },
    {
        'file': 'tb/tb_mmio.sv',
        'purpose': 'Memory-mapped interface testbench using the real core.',
        'details': [
            'Checks forward/inverse results through register reads and writes.',
            'Checks responses, repeated requests, strobe/alignment/range errors, and input/output ordering.',
            'Checks recovery and erasure during loading, computation, and output.',
        ],
    },
    {
        'file': 'tests/test_reference.py',
        'purpose': 'Independent mathematics and pinned Dilithium C comparisons.',
        'details': [
            'Checks roots, normalization, round trips, share linearity, reduction, vector integrity, and ROM generation.',
            'Checks random polynomial products against schoolbook multiplication.',
            'Compiles the included pinned upstream C NTT when GCC/Clang is available.',
            'Accounts for the extra Montgomery factor in upstream invntt_tomont.',
        ],
    },
    {
        'file': 'tools/run_tests.py',
        'purpose': 'Automated verification and evidence collection.',
        'details': [
            'Generates vectors, runs Python tests, compiles each testbench, and runs actual Icarus simulations.',
            'Writes commands, logs, source hashes, and a JSON report under build/.',
            'Returns a failing exit status if a required step fails.',
            'Runs optional Verilator lint and a C header syntax check when the tools exist.',
        ],
    },
    {
        'file': 'verify.ps1',
        'purpose': 'Windows entry point for the regression through WSL.',
        'details': [
            'Runs the Python verification program in the project directory.',
            'The optional -Setup switch invokes tools/setup_iverilog.sh.',
            'Setup extracts an official distribution Icarus package locally under build/tools without a system package installation.',
        ],
    },
    {
        'file': 'docs/SECURITY.md',
        'purpose': 'Masking assumptions, erasure behavior, and limits of RTL evidence.',
        'details': [
            'Requires fresh independent uniform field masks from a protected cryptographic producer.',
            'Explains why separate logical lanes require synthesis/layout and power/EM evaluation.',
            'Explains why ordinary shared MMIO does not preserve the protected share-path boundary.',
            'Explains that multiplying two secret-shared operands needs a dedicated masked multiplication construction.',
        ],
    },
    {
        'file': 'docs/VERIFICATION.md',
        'purpose': 'Human-readable record of the completed regression and its scope.',
        'details': [
            'Records passing reference, arithmetic, full-core, and MMIO results.',
            'Lists checks still absent, including synthesis, board measurements, physical leakage testing, and complete SoC validation.',
        ],
    },
]

STATES = [
    ('S_SCRUB', 'Clear one coefficient pair per clock for 256 clocks; input stays unavailable.'),
    ('S_INPUT', 'Accept exactly 256 canonical input pairs in coefficient order.'),
    ('S_READY', 'Wait for START and capture the public forward/inverse mode.'),
    ('S_READ', 'Read the current butterfly operands from both separate arrays.'),
    ('S_ISSUE', 'Launch both share-local modular multiplications.'),
    ('S_WAIT', 'Wait for the fixed pipeline completion, write results, and advance public loop counters.'),
    ('S_OUTPUT', 'Hold each result pair until accepted; clear consumed locations, then scrub again.'),
    ('S_FAULT', 'Block further work after the fault scrub until reset or ZEROIZE.'),
]

REGISTERS = [
    {'offset': '0x00', 'name': 'CONTROL', 'access': 'W',
     'meaning': 'START=1, INVERSE selection=2, ZEROIZE=4; write 1 for forward, 3 for inverse, or 4 to erase.'},
    {'offset': '0x04', 'name': 'STATUS', 'access': 'R',
     'meaning': 'Busy, start-ready, input-ready, output-valid, done, core error, staged input, last output, protocol error.'},
    {'offset': '0x08', 'name': 'INPUT_SHARE0', 'access': 'W',
     'meaning': 'Stage share 0 of the next coefficient.'},
    {'offset': '0x0c', 'name': 'INPUT_SHARE1', 'access': 'W',
     'meaning': 'Commit the staged share 0 together with share 1.'},
    {'offset': '0x10', 'name': 'OUTPUT_SHARE0', 'access': 'R',
     'meaning': 'Read share 0 without advancing; enables share 1 read for this pair.'},
    {'offset': '0x14', 'name': 'OUTPUT_SHARE1', 'access': 'R',
     'meaning': 'Read share 1 and consume the output pair.'},
]


def saved_verification():
    """Read actual saved evidence; never replace missing evidence with a claim."""
    report_path = PROJECT / 'build/verification_report.json'
    if not report_path.exists():
        return {'saved_report': 'unavailable', 'note': 'Run tools/run_tests.py to generate evidence.'}
    report = json.loads(report_path.read_text(encoding='utf-8'))
    entries = report.get('source_sha256', {})
    missing, changed = [], []
    for name, expected in entries.items():
        # Only inspect source files inside this project, even for a modified report.
        path = (PROJECT / name).resolve()
        if PROJECT not in path.parents or not path.is_file():
            missing.append(name)
        elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            changed.append(name)
    logs = {}
    for filename in ('reference.log', 'simulate_tb_modmul.log',
                     'simulate_tb_ntt_accelerator.log', 'simulate_tb_mmio.log'):
        path = PROJECT / 'build/logs' / filename
        if path.exists():
            lines = path.read_text(encoding='utf-8').splitlines()
            logs[filename] = [line for line in lines if line.startswith('PASS tb_') or line.startswith('Ran ') or line.startswith('OK')]
    return {
        'saved_report': str(report_path.relative_to(PROJECT)),
        'recorded_status': report.get('status', 'unknown'),
        'recorded_scope': report.get('scope', 'unknown'),
        'current_source_files_checked': len(entries),
        'current_source_changes_since_run': changed,
        'current_source_files_missing': missing,
        'checks': [{'name': check['name'], 'status': check['status']} for check in report.get('checks', [])],
        'observed_log_summaries': logs,
        'note': 'This reads the earlier saved run; it does not launch RTL simulation.',
    }


def mathematical_demo():
    """Runnable demonstrations, independently checked against direct arithmetic."""
    a, b = [0]*N, [0]*N
    a[:3], b[:2] = [1, 2, 3], [4, 5]
    transformed = ntt(a)
    if transformed != ntt_direct(a):
        raise RuntimeError('Direct polynomial evaluation disagrees with the NTT model.')
    roundtrip = intt(transformed)
    if roundtrip != a:
        raise RuntimeError('Forward/inverse model round trip failed.')
    product = intt([x*y % Q for x, y in zip(transformed, ntt(b))])
    expected_product = negacyclic_schoolbook(a, b)
    if product != expected_product or product[:4] != [4, 13, 22, 15]:
        raise RuntimeError('Transform-domain product disagrees with schoolbook.')

    # Fixed test data makes the walkthrough reproducible. A real signer must use
    # fresh cryptographic field masks and protected software/hardware share paths.
    rng = random.Random(44)
    share0 = [rng.randrange(Q) for _ in range(N)]
    share1 = [(value-mask) % Q for value, mask in zip(a, share0)]
    result0, result1 = ntt(share0), ntt(share1)
    reconstructed = [(x+y) % Q for x, y in zip(result0, result1)]
    if reconstructed != transformed:
        raise RuntimeError('Independent share transforms did not reconstruct.')

    reduction_input = (Q-1)*(Q-1)
    value, folds = reduction_input, []
    for stage in range(1, 4):
        value = (value & ((1<<23)-1)) + 8191*(value >> 23)
        folds.append({'stage': stage, 'value': value})
    reduced = reduce_product_folds(reduction_input)
    if reduced != reduction_input % Q or reduced != 1:
        raise RuntimeError('Three-fold reduction example failed.')

    u, v, zeta = 12345, 67890, ZETAS[1]
    t = v*zeta % Q
    edge_a, edge_b = [0]*N, [0]*N
    edge_a[255], edge_b[1] = 1, 1
    edge_product = intt([x*y % Q for x,y in zip(ntt(edge_a), ntt(edge_b))])
    if edge_product != [Q-1]+[0]*(N-1):
        raise RuntimeError('Negacyclic wraparound example failed.')
    return {
        'kind': 'Python mathematics demonstration; not hardware execution',
        'polynomial_a': '1 + 2*X + 3*X^2',
        'polynomial_b': '4 + 5*X',
        'forward_first_eight': transformed[:8],
        'forward_matches_independent_evaluation': True,
        'inverse_restores_input': True,
        'product_first_eight': product[:8],
        'product_expression': '4 + 13*X + 22*X^2 + 15*X^3',
        'product_matches_schoolbook': True,
        'negacyclic_example': 'X^255 * X = -1 modulo X^256+1',
        'negacyclic_example_constant_residue': edge_product[0],
        'separate_share_transforms_reconstruct': True,
        'share_fixture_warning': 'Seeded demonstration data only; not deployment randomness.',
        'reduction_example': {'input': reduction_input, 'folds': folds, 'result': reduced},
        'forward_butterfly_example': {'u': u, 'v': v, 'zeta': zeta, 't': t,
                                      'out_u': (u+t) % Q, 'out_v': (u-t) % Q},
    }


def build_explanation(args):
    components = [dict(component, exists=(PROJECT/component['file']).is_file()) for component in COMPONENTS]
    timing = {
        'forward_compute_clocks': FORWARD_CYCLES,
        'inverse_compute_clocks': INVERSE_CYCLES,
        'scrub_clocks': SCRUB_CYCLES,
        'butterflies_per_lane': 1024,
        'clocks_per_butterfly': 6,
        'inverse_extra_normalization_products_per_lane': 256,
        'note': 'Compute clocks exclude load, output transfer, scrub, bus overhead, and host stalls.',
    }
    if args.clock_mhz is not None:
        timing['illustrative_clock_mhz'] = args.clock_mhz
        timing['illustrative_forward_microseconds'] = FORWARD_CYCLES/args.clock_mhz
        timing['illustrative_inverse_microseconds'] = INVERSE_CYCLES/args.clock_mhz
        timing['illustrative_scrub_microseconds'] = SCRUB_CYCLES/args.clock_mhz
        timing['frequency_caveat'] = 'An estimate at the supplied clock; achievable frequency remains unmeasured.'
    explanation = {
        'project': 'ML-DSA NTT accelerator for the Ibex project',
        'board': {
            'selected_family': 'Digilent Arty',
            'user_board_description': 'Digilent Arty A7-100T',
            'exact_variant': args.board_variant or 'Arty A7-100T',
            'fpga_part': args.fpga_part or 'xc7a100tcsg324-1',
            'status': 'UART board wrapper, pin/clock constraints, and Vivado scripts are prepared in fpga/. See docs/FPGA_READINESS.md for verification status.',
        },
        'mathematics': {
            'algorithm_use': 'Polynomial transforms used by ML-DSA-44; the transform parameters are also shared by ML-DSA-65/87.',
            'n': N, 'q': Q, 'primitive_512th_root': NTT_ROOT,
            'coefficient_range': [0, Q-1],
            'coefficient_bits': 23,
            'polynomial_ring': 'Z_q[X] / (X^256 + 1)',
            'forward_input_order': 'Natural coefficient order',
            'forward_output_order': 'Bit-reversed odd-root evaluation order',
            'forward_stage_lengths': [128, 64, 32, 16, 8, 4, 2, 1],
            'inverse_stage_lengths': [1, 2, 4, 8, 16, 32, 64, 128],
            'inverse_normalization': INV_N,
            'representation': 'Canonical unsigned standard-domain residues',
            'montgomery_integration': f'Upstream invntt_tomont has an extra R={MONT_R}; R inverse is {MONT_R_INV}. Account for this when replacing the software inverse.',
        },
        'components': components,
        'controller_states': [{'state': state, 'action': action} for state,action in STATES],
        'protocol': [
            'Reset or ZEROIZE -> scrub 256 coefficient pairs.',
            'Wait for input-ready -> accept exactly 256 input pairs.',
            'Wait for start-ready -> START captures forward/inverse mode.',
            'Compute on both lanes using a fixed public schedule.',
            'DONE pulses -> output-valid remains asserted while results are drained.',
            'Read 256 pairs -> clear consumed locations -> full scrub before the next polynomial.',
            'An accepted out-of-range core input -> scrub -> sticky fault until reset or ZEROIZE.',
        ],
        'mmio_registers': REGISTERS,
        'timing': timing,
        'share_design': {
            'relation': 'a[i] = (share0[i] + share1[i]) mod q',
            'linearity': 'NTT(share0) + NTT(share1) = NTT(a) modulo q; the inverse has the same property.',
            'coefficient_storage_bits': 2*N*23,
            'storage_caveat': 'Coefficient data only; this does not include other registers or establish BRAM/resource inference.',
            'implemented': [
                'Separate coefficient arrays, operand registers, and multiplier state for both shares.',
                'No recombination inside the streaming core.',
                'Public fixed operation schedule and addresses for canonical inputs.',
                'Output data gated when unavailable; stalled valid outputs remain stable.',
                'Deterministic coefficient and pipeline erasure.',
            ],
            'remaining_security_work': [
                'Protected fresh uniform cryptographic mask generation and share producer/consumer paths.',
                'A protected interface when handling signing secrets; the convenience shared CPU/MMIO path can leak.',
                'Synthesis/layout inspection and physical power/EM measurements.',
            ],
            'claim_limit': 'Structural mitigations and tested digital behavior; no measured physical leakage resistance or certification.',
        },
        'saved_verification': saved_verification(),
        'remaining_targets_for_your_role': [
            'Run the prepared FPGA wrapper simulations and Vivado build for Arty A7-100T; follow docs/FPGA_QUICKSTART.md.',
            'Synthesize and place/route; inspect memory inference, LUT/FF/DSP/BRAM use, and timing.',
            'Implement the selected Ibex SoC bus adapter/address decoder and processor-driven integration tests.',
            'Hook the C driver into ML-DSA NTT/inverse call sites with correct coefficient/scaling conversions.',
            'Check complete ML-DSA keygen/sign/verify with the hardware offload and reference vectors.',
            'Run the FPGA demonstration and measure total latency including CPU/bus transfers.',
            'Benchmark against software on Ibex and optimize measured memory/controller/arithmetic bottlenecks.',
            'Evaluate physical leakage and produce the final architecture, results, and trade-off report.',
        ],
        'scope_boundaries': [
            'The accelerator currently exposes NTT and inverse NTT; pointwise multiplication is exercised in tests but has no hardware command.',
            'There is no complete ML-DSA signer, onboard entropy generator, or masked secret-by-secret multiplication gadget in this folder.',
            'There is no completed Arty bitstream, board demonstration, or actual Ibex bus integration yet.',
        ],
    }
    if args.demo:
        explanation['mathematical_demo'] = mathematical_demo()
    return explanation


def text_walkthrough(explanation):
    """Render the structured explanation as readable terminal output."""
    lines = [explanation['project'], '='*72,
             'Selected board family: ' + explanation['board']['selected_family'],
             'Exact variant: ' + explanation['board']['exact_variant'],
             'FPGA part: ' + explanation['board']['fpga_part'], '']
    lines.append('WHAT THE HARDWARE COMPUTES')
    for key,value in explanation['mathematics'].items():
        lines.append(f'  {key}: {value}')
    lines.extend(['', 'WHAT EACH FILE DOES'])
    for component in explanation['components']:
        lines.append(f"  {component['file']} ({'present' if component['exists'] else 'missing'})")
        lines.append('    ' + component['purpose'])
        lines.extend('    - ' + detail for detail in component['details'])
    lines.extend(['', 'CONTROLLER AND DATA FLOW'])
    lines.extend(f"  {item['state']}: {item['action']}" for item in explanation['controller_states'])
    lines.extend(['', 'HOST TRANSACTION SEQUENCE'])
    lines.extend(f'  {index}. {step}' for index,step in enumerate(explanation['protocol'], 1))
    lines.extend(['', 'MEMORY-MAPPED REGISTERS'])
    lines.extend(f"  {reg['offset']} {reg['name']} [{reg['access']}]: {reg['meaning']}" for reg in explanation['mmio_registers'])
    lines.extend(['', 'TIMING'])
    lines.extend(f'  {key}: {value}' for key,value in explanation['timing'].items())
    lines.extend(['', 'TWO-SHARE DESIGN AND ITS LIMITS'])
    share = explanation['share_design']
    lines.extend(['  ' + share['relation'], '  ' + share['linearity'],
                  f"  Coefficient storage: {share['coefficient_storage_bits']} bits across both arrays.",
                  '  ' + share['storage_caveat']])
    lines.extend('  Implemented: ' + item for item in share['implemented'])
    lines.extend('  Remaining: ' + item for item in share['remaining_security_work'])
    lines.append('  ' + share['claim_limit'])
    lines.extend(['', 'SAVED VERIFICATION EVIDENCE'])
    lines.extend('  ' + line for line in json.dumps(explanation['saved_verification'], indent=2).splitlines())
    if 'mathematical_demo' in explanation:
        lines.extend(['', 'RUNNABLE PYTHON MATHEMATICS EXAMPLES'])
        lines.extend('  ' + line for line in json.dumps(explanation['mathematical_demo'], indent=2).splitlines())
    lines.extend(['', 'REMAINING WORK FOR YOUR ROLE'])
    lines.extend(f'  {index}. {item}' for index,item in enumerate(explanation['remaining_targets_for_your_role'], 1))
    lines.extend(['', 'CURRENT SCOPE'])
    lines.extend('  - ' + item for item in explanation['scope_boundaries'])
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--demo', action='store_true', help='Execute and check the mathematical examples.')
    parser.add_argument('--json', action='store_true', help='Print structured JSON instead of the terminal walkthrough.')
    parser.add_argument('--output', type=Path, help='Also save the selected output format to this file.')
    parser.add_argument('--clock-mhz', type=float, help='Estimate compute time at an illustrative clock frequency.')
    parser.add_argument('--board-variant', help='Exact board name from the label, such as Arty A7-35T.')
    parser.add_argument('--fpga-part', help='Exact FPGA part from the board documentation; no part is assumed.')
    args = parser.parse_args()
    if args.clock_mhz is not None and (not math.isfinite(args.clock_mhz) or args.clock_mhz <= 0):
        parser.error('--clock-mhz must be a finite positive number')
    explanation = build_explanation(args)
    output = json.dumps(explanation, indent=2) if args.json else text_walkthrough(explanation)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + '\n', encoding='utf-8')
    print(output)


if __name__ == '__main__':
    main()
