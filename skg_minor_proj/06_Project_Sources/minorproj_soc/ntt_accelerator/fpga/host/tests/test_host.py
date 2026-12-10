"""Offline transport/driver tests. These deliberately do not claim FPGA verification."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ntt_fpga as host
from reference_model import ntt, intt


def reply(value=0, status=0):
    body = bytes([0x5A, status]) + struct.pack("<I", value)
    return body + bytes([host.checksum(body)])


class RegisterDevice:
    """Fake serial peripheral checks driver order; arithmetic here is software only."""
    def __init__(self):
        self.pending = bytearray()
        self.requests = []
        self.input0, self.input1 = [], []
        self.output0, self.output1 = [], []
        self.staged = None
        self.seen = False
        self.completed = False

    def write(self, packet):
        assert len(packet) == 9 and host.checksum(packet) == 0
        assert not self.pending, "driver sent a command before draining the response"
        magic, op, address, data = struct.unpack("<BBHI", packet[:8])
        assert magic == 0xA5
        self.requests.append((op, address, data))
        value = 0
        if op == host.PING:
            value = host.IDENTITY
        elif op == host.READ:
            if address == host.STATUS:
                value = (int(len(self.input0) < 256 and not self.output0) << 2 |
                         int(len(self.input0) == 256 and not self.output0) << 1 |
                         int(bool(self.output0)) << 3 | int(self.completed) << 4 |
                         int(self.staged is not None) << 6 | int(len(self.output0) == 1) << 7)
            elif address == host.OUTPUT0:
                assert self.output0
                self.seen = True
                value = self.output0[0]
            elif address == host.OUTPUT1:
                assert self.seen and self.output1
                self.seen = False
                self.output0.pop(0)
                value = self.output1.pop(0)
                if not self.output0:
                    self.input0, self.input1 = [], []
            else:
                raise AssertionError("unexpected read")
        elif address == host.CONTROL:
            if data == 4:
                self.input0, self.input1 = [], []
                self.output0, self.output1 = [], []
                self.staged = None
                self.seen = self.completed = False
            else:
                assert data in (1, 3) and len(self.input0) == len(self.input1) == 256
                operation = intt if data == 3 else ntt
                self.output0 = operation(self.input0)
                self.output1 = operation(self.input1)
                self.completed = True
        elif address == host.INPUT0:
            assert self.staged is None and len(self.input0) < 256
            self.staged = data
        elif address == host.INPUT1:
            assert self.staged is not None
            self.input0.append(self.staged)
            self.input1.append(data)
            self.staged = None
        else:
            raise AssertionError("unexpected write")
        self.pending.extend(reply(value))
        return len(packet)

    def read(self, count):
        # Deliberately fragment replies as USB/serial reads are not packet reads.
        result = bytes(self.pending[:min(count, 2)])
        del self.pending[:len(result)]
        return result

    def flush(self):
        pass


class FixedResponse:
    def __init__(self, payload=b"", short_write=False):
        self.payload = bytearray(payload)
        self.writes = 0
        self.short_write = short_write

    def write(self, packet):
        self.writes += 1
        return 2 if self.short_write else len(packet)

    def flush(self):
        pass

    def read(self, count):
        result = bytes(self.payload[:count])
        del self.payload[:count]
        return result


class HostTests(unittest.TestCase):
    def test_packet_wire_examples(self):
        self.assertEqual(host.encode_request(host.PING).hex(), "a503000000000000a6")
        self.assertEqual(host.encode_request(host.READ, 4).hex(), "a501040000000000a0")
        self.assertEqual(host.encode_request(host.WRITE, 0, 4).hex(), "a502000004000000a3")
        self.assertEqual(reply(host.IDENTITY).hex(), "5a003154544e25")
        self.assertEqual(host.decode_response(reply(host.IDENTITY)), host.IDENTITY)

    def test_fragmented_reply_and_complete_transaction_order(self):
        serial = RegisterDevice()
        device = host.NTTDevice(serial)
        self.assertEqual(device.ping(), host.IDENTITY)
        a, b = list(range(256)), [host.Q - 1] * 256
        f0, f1 = device.transform(a, b)
        self.assertEqual(f0, host.ntt_direct(a))
        self.assertEqual(f1, host.ntt_direct(b))
        self.assertEqual(device.transform(f0, f1, inverse=True), (a, b))
        self.assertEqual(sum(op == host.WRITE and addr == host.INPUT1 for op, addr, _ in serial.requests), 512)

    def test_timeout_no_retry_and_transport_locks(self):
        serial = FixedResponse()
        device = host.NTTDevice(serial, timeout=0.002)
        with self.assertRaisesRegex(host.ProtocolError, "timed out"):
            device.write(host.INPUT0, 123)
        with self.assertRaisesRegex(host.ProtocolError, "desynchronized"):
            device.ping()
        self.assertEqual(serial.writes, 1)

    def test_corruption_and_short_write_lock_transport(self):
        corrupted = bytearray(reply())
        corrupted[3] ^= 1
        for serial in [FixedResponse(corrupted), FixedResponse(short_write=True), FixedResponse(reply(status=99))]:
            device = host.NTTDevice(serial)
            with self.assertRaises(host.ProtocolError):
                device.ping()
            self.assertTrue(device.transport_failed)
            self.assertEqual(serial.writes, 1)

    def test_mmio_and_packet_rejections_are_not_retried(self):
        for status, exception in [(1, host.ProtocolError), (2, host.MMIOError)]:
            serial = FixedResponse(reply(status=status))
            device = host.NTTDevice(serial)
            with self.assertRaises(exception):
                device.write(host.CONTROL, 1)
            self.assertFalse(device.transport_failed)
            self.assertEqual(serial.writes, 1)

    def test_validation_before_serial_side_effects(self):
        device = host.NTTDevice(FixedResponse())
        for invalid in [[0] * 255, [0] * 255 + [host.Q], [0] * 255 + [-1], [0] * 255 + [True]]:
            with self.assertRaises(ValueError):
                device.transform(invalid, [0] * 256)
        self.assertEqual(device.transport.writes, 0)
        for op, addr, value in [(4, 0, 0), (1, 1, 0), (1, 4096, 0), (1, 4, 1), (3, 4, 0), (2, 8, -1)]:
            with self.assertRaises(ValueError):
                host.encode_request(op, addr, value)

    def test_response_validation(self):
        for frame in [b"", reply()[:-1], bytes(7)]:
            with self.assertRaises(host.ProtocolError):
                host.decode_response(frame)

    def test_nonfinite_timeout_rejected(self):
        for timeout in (float('nan'), float('inf'), -1, 0):
            with self.assertRaises(ValueError):
                host.NTTDevice(FixedResponse(), timeout=timeout)


if __name__ == "__main__":
    unittest.main()
