#!/usr/bin/env python3
"""Arty A7 NTT demonstration client. Use only public test data on this interface."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import random
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from reference_model import N, Q, ntt_direct, intt_direct

CONTROL, STATUS, INPUT0, INPUT1, OUTPUT0, OUTPUT1 = 0, 4, 8, 12, 16, 20
READ, WRITE, PING = 1, 2, 3
IDENTITY = 0x4E545431


class ProtocolError(RuntimeError):
    pass


class MMIOError(ProtocolError):
    pass


class PacketRejected(ProtocolError):
    pass


def checksum(data):
    result = 0
    for value in data:
        result ^= value
    return result


def encode_request(opcode, address=0, data=0):
    if opcode not in (READ, WRITE, PING):
        raise ValueError("unknown opcode")
    if not 0 <= address <= 0xFFF or address % 4:
        raise ValueError("address must be an aligned 12-bit byte offset")
    if not 0 <= data <= 0xFFFFFFFF:
        raise ValueError("data must fit an unsigned 32-bit word")
    if opcode == READ and data:
        raise ValueError("READ data must be zero")
    if opcode == PING and (address or data):
        raise ValueError("PING address and data must be zero")
    payload = struct.pack("<BBHI", 0xA5, opcode, address, data)
    return payload + bytes([checksum(payload)])


def decode_response(frame):
    if len(frame) != 7:
        raise ProtocolError(f"expected 7 response bytes, got {len(frame)}")
    if frame[0] != 0x5A or checksum(frame) != 0:
        raise ProtocolError("bad response marker/checksum; reset/reconnect before another command")
    status = frame[1]
    if status == 1:
        raise PacketRejected("FPGA rejected the request packet (status 01)")
    if status == 2:
        raise MMIOError("FPGA rejected the MMIO operation (status 02); inspect STATUS, then ZEROIZE")
    if status:
        raise ProtocolError(f"unknown response status {status:02x}")
    return struct.unpack("<I", frame[2:6])[0]


def validate_coefficients(values, label="coefficients"):
    if not isinstance(values, list) or len(values) != N:
        raise ValueError(f"{label} must be a JSON list of exactly {N} integers")
    if any(type(value) is not int or not 0 <= value < Q for value in values):
        raise ValueError(f"{label} must contain canonical integers 0..{Q - 1}")
    return values


class NTTDevice:
    """One owner, one outstanding command; transport implements write/read/flush."""
    def __init__(self, transport, timeout=3.0):
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be finite and positive")
        self.transport = transport
        self.timeout = timeout
        self.transport_failed = False

    def command(self, opcode, address=0, data=0):
        if self.transport_failed:
            raise ProtocolError("transport is desynchronized; reconnect/reset before further commands")
        frame = encode_request(opcode, address, data)
        try:
            written = self.transport.write(frame)
            if written != len(frame):
                raise ProtocolError("short serial write; command outcome is unknown")
            self.transport.flush()
            deadline = time.monotonic() + self.timeout
            response = bytearray()
            while len(response) < 7:
                if time.monotonic() >= deadline:
                    raise ProtocolError("serial response timed out; command outcome is unknown; no automatic retry")
                response.extend(self.transport.read(7 - len(response)))
            # A well-framed error has a known command outcome and keeps framing.
            if response[0] == 0x5A and checksum(response) == 0 and response[1] in (1, 2):
                return decode_response(response)
            try:
                return decode_response(response)
            except ProtocolError:
                self.transport_failed = True
                raise
        except (MMIOError, PacketRejected):
            raise
        except ProtocolError:
            self.transport_failed = True
            raise
        except (OSError, TimeoutError) as exc:
            self.transport_failed = True
            raise ProtocolError(f"serial I/O failed: {exc}; no automatic retry") from exc

    def read(self, address):
        return self.command(READ, address)

    def write(self, address, value):
        return self.command(WRITE, address, value)

    def ping(self):
        value = self.command(PING)
        if value != IDENTITY:
            raise ProtocolError(f"wrong design identity: 0x{value:08x}, expected 0x{IDENTITY:08x}")
        return value

    def wait_status(self, required, forbidden=0, timeout=3.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            status = self.read(STATUS)
            if status & ((1 << 5) | (1 << 8)):
                raise MMIOError(f"core/MMIO fault: STATUS=0x{status:08x}; ZEROIZE or reset required")
            if status & required == required and not status & forbidden:
                return status
            time.sleep(0.001)
        raise ProtocolError(f"core status timeout waiting for 0x{required:08x}")

    def zeroize(self):
        self.write(CONTROL, 4)
        self.wait_status(1 << 2, (1 << 6) | (1 << 3))

    def transform(self, share0, share1, inverse=False):
        validate_coefficients(share0, "share0")
        validate_coefficients(share1, "share1")
        self.zeroize()
        for a, b in zip(share0, share1):
            self.write(INPUT0, a)
            self.write(INPUT1, b)
        self.wait_status(1 << 1, 1 << 6)
        self.write(CONTROL, 3 if inverse else 1)
        self.wait_status((1 << 3) | (1 << 4))
        out0, out1 = [], []
        for index in range(N):
            if index in (0, N - 1):
                status = self.read(STATUS)
                if not status & (1 << 3) or bool(status & (1 << 7)) != (index == N - 1):
                    raise ProtocolError(f"unexpected output framing at coefficient {index}: {status:#x}")
            out0.append(self.read(OUTPUT0))
            out1.append(self.read(OUTPUT1))
        validate_coefficients(out0, "returned share0")
        validate_coefficients(out1, "returned share1")
        self.wait_status(1 << 2, (1 << 3) | (1 << 6))
        return out0, out1


def assert_equal(actual, expected, label):
    if len(actual) != len(expected):
        raise AssertionError(f"{label}: length mismatch")
    for index, (got, want) in enumerate(zip(actual, expected)):
        if got != want:
            raise AssertionError(f"{label}[{index}]: FPGA={got}, reference={want}")


def check_transform(device, a, b, inverse, name, report):
    oracle = intt_direct if inverse else ntt_direct
    expected0, expected1 = oracle(a), oracle(b)
    started = time.monotonic()
    out0, out1 = device.transform(a, b, inverse)
    elapsed = time.monotonic() - started
    assert_equal(out0, expected0, name + "/share0")
    assert_equal(out1, expected1, name + "/share1")
    combined = [(x + y) % Q for x, y in zip(out0, out1)]
    assert_equal(combined, oracle([(x + y) % Q for x, y in zip(a, b)]), name + "/combined")
    report["checks"].append({"name": name, "status": "PASS", "coefficients_per_share": N,
                             "host_elapsed_seconds": round(elapsed, 4),
                             "output_sha256": hashlib.sha256(struct.pack("<512I", *(out0 + out1))).hexdigest()})
    print(f"PASS {name}: 256 coefficients in each share ({elapsed:.2f}s including serial transfers)", flush=True)
    return out0, out1


def self_test(device, report):
    rng = random.Random(44001)  # Public reproducible test data, NOT cryptographic masks.
    impulse = [1] + [0] * (N - 1)
    ramp = list(range(N))
    mask = [rng.randrange(Q) for _ in range(N)]
    random0 = [rng.randrange(Q) for _ in range(N)]
    random1 = [rng.randrange(Q) for _ in range(N)]
    for name, a, b in [
        ("impulse", impulse, [0] * N),
        ("shared_ramp", [(x - y) % Q for x, y in zip(ramp, mask)], mask),
    ]:
        f0, f1 = check_transform(device, a, b, False, name + "/forward", report)
        r0, r1 = check_transform(device, f0, f1, True, name + "/inverse_roundtrip", report)
        assert_equal(r0, a, name + "/roundtrip0")
        assert_equal(r1, b, name + "/roundtrip1")
    check_transform(device, random0, random1, False, "random/forward", report)
    check_transform(device, random0, random1, True, "random/inverse", report)
    device.zeroize()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", help="Windows COM port (e.g. COM5) or /dev/ttyUSB1")
    parser.add_argument("--list-ports", action="store_true")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--timeout", type=float, default=3.0, help="per-command serial response deadline in seconds")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--self-test", action="store_true", help="six transforms; compare every coefficient and both shares")
    action.add_argument("--input", type=Path, help="JSON list of 256 canonical values, or object with share0/share1 lists")
    action.add_argument("--zeroize", action="store_true", help="discard current accelerator state")
    parser.add_argument("--inverse", action="store_true", help="inverse transform for --input")
    parser.add_argument("--output", type=Path, help="save custom transform result as JSON")
    parser.add_argument("--report", type=Path, help="JSON evidence path; default filename distinguishes self-test/custom/link actions")
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0 or args.baud <= 0:
        parser.error("timeout must be finite and positive; baud must be positive")
    if (args.inverse or args.output) and not args.input:
        parser.error("--inverse/--output require --input")
    try:
        import serial
        from serial.tools import list_ports
    except ImportError:
        parser.error("install the host dependency first: python -m pip install -r fpga/host/requirements.txt")
    if args.list_ports:
        for port in list_ports.comports():
            print(f"{port.device}: {port.description}")
        return 0
    if not args.port:
        parser.error("--port is required unless using --list-ports")
    action_name = "self_test" if args.self_test else "custom" if args.input else "zeroize" if args.zeroize else "link_check"
    if args.report is None:
        args.report = ROOT / "build/fpga" / ("hardware_test_report.json" if args.self_test else f"{action_name}_report.json")
    report = {"scope": "physical_fpga_uart", "status": "RUNNING", "port": args.port,
              "action": action_name,
              "baud": args.baud, "started_utc": datetime.now(timezone.utc).isoformat(),
              "checks": [], "limitation": "Public functional tests; wall times include USB/UART/OS delays. No leakage or maximum-frequency claim."}
    try:
        shares = None
        if args.input:
            payload = json.loads(args.input.read_text(encoding="utf-8"))
            shares = (payload.get("share0"), payload.get("share1")) if isinstance(payload, dict) else (payload, [0] * N)
            validate_coefficients(shares[0], "share0")
            validate_coefficients(shares[1], "share1")
        with serial.Serial(args.port, args.baud, timeout=min(0.1, args.timeout), write_timeout=args.timeout,
                           bytesize=8, parity="N", stopbits=1, xonxoff=False, rtscts=False, dsrdtr=False) as port:
            # Opening the port does not reset the FPGA. Allow stale partial frames to expire.
            time.sleep(0.1)
            port.reset_input_buffer()
            device = NTTDevice(port, args.timeout)
            print(f"Connected: NTT1 identity 0x{device.ping():08x}", flush=True)
            report["checks"].append({"name": "design_identity", "status": "PASS"})
            if args.self_test:
                self_test(device, report)
            elif shares:
                result0, result1 = check_transform(device, *shares, args.inverse, "custom", report)
                output = {"inverse": args.inverse, "share0": result0, "share1": result1,
                          "coefficients": [(x + y) % Q for x, y in zip(result0, result1)]}
                if args.output:
                    args.output.parent.mkdir(parents=True, exist_ok=True)
                    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
                    print(f"Result: {args.output}")
                else:
                    print(json.dumps(output))
            elif args.zeroize:
                device.zeroize()
                print("ZEROIZE complete; ready for 256 new input pairs")
            else:
                print(f"STATUS=0x{device.read(STATUS):08x}")
        report["status"] = "PASS"
        return 0
    except (OSError, ValueError, ProtocolError, AssertionError) as exc:
        report["status"] = "FAIL"
        report["error"] = str(exc)
        print(f"FAIL: {exc}", file=sys.stderr)
        print("Close other serial programs, press the board RESET button, then rerun. Modifying commands are never automatically retried.", file=sys.stderr)
        return 1
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"Report: {args.report}")


if __name__ == "__main__":
    raise SystemExit(main())
