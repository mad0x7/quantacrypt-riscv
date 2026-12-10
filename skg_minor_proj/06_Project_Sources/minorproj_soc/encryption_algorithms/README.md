# Teammate cryptographic algorithms

The four folders contain one original C implementation each and corresponding educational Python. The shared C API is `include/qc_crypto.h`. HMAC and ECDSA call the common SHA-256 implementation; ECDSA uses the pinned `vendor/p256-m` backend. `make test-crypto` builds the C sources on the host and checks both languages. `make build` links the same C implementations into the boot ROM; `make sim` exercises their actual Ibex and SPI integration. No Python becomes hardware.

See [SHA-256](sha256/README.md), [ECDSA P-256](ecdsa_p256/README.md), [AES-128-CTR](aes128_ctr/README.md), and [HMAC-SHA-256](hmac_sha256/README.md).

## Standalone FPGA self-test

This image runs the four C implementations on the minimal Ibex SoC. It starts
in FPGA block RAM and does not include the secure-boot ROM, SPI flash controller,
or NTT accelerator. You can run a single test with the board's switches or run
all four. HMAC uses the shared SHA-256 primitive; ECDSA verifies a supplied digest
so its timing excludes hashing.

| Check | Timing and output worth showing |
| --- | --- |
| AES-128-CTR | Encrypt and decrypt 64 B; display the first ciphertext block while checking all four against NIST SP 800-38A F.5.1. Also check 63 B in-place and counter wrap rejection. |
| SHA-256 | Hash `abc` (3 B) and stream 56 B across two updates; display the 32-byte `abc` digest and check both known digests. |
| HMAC-SHA-256 | Generate tags with a 20 B key and a 131 B key (RFC 4231 cases 1 and 6). Display the first 32-byte tag and show that the known tag is accepted while a modified tag is rejected. |
| ECDSA P-256 | Verify one RFC 6979 A.2.5 signature using a precomputed 32 B digest. Show that a valid signature is accepted, and a zero signature and a changed digest are rejected. |

UART displays Ibex CPU cycles and latency based on the nominal 50 MHz clock.
Measurements bracket each listed operation, including its API overhead, not
startup, UART printing, or additional correctness checks. They are fixed-input
latencies, not bulk throughput or constant-time evidence. All four algorithms
share one CPU, so Vivado utilization is for the whole design, not per algorithm.

From the `minorproj_soc` root, with the RISC-V compiler, FuseSoC and Verilator
available (set `RISCV_PREFIX` or `FUSESOC` if needed):

```sh
make crypto-sim        # Real Ibex RTL: all modes, timing fields, and reset/LED checks
make crypto-bitstream  # Vivado implementation and timing checks for the Arty A7-100T
```

Both targets use `build/crypto_bench/program.mem`. The new bitstream is
`build/crypto_bench/crypto_bench.bit`; Vivado timing and utilization reports are
in `build/crypto_bench/reports/`. The old pass-only image and the secure-boot
build are separate.

In Vivado Hardware Manager, select **Program Device** (not **Program
Configuration Memory Device**) and load the new `.bit` once. This writes only the
volatile FPGA configuration. Set the switches before pressing the red RESET
button. Switch `SW3` is ignored.

| `SW2:SW1:SW0` | Test | `--expect` argument |
| --- | --- | --- |
| `000` | All four tests | `all` |
| `001` | AES-128-CTR | `aes` |
| `010` | SHA-256 | `sha` |
| `011` | HMAC-SHA-256 | `hmac` |
| `100` | ECDSA P-256 | `ecdsa` |

On Linux with Python `pyserial` installed, start the verifier before pressing
RESET. Use the board's current serial port and a different log for each mode:

```sh
python3 tools/verify_crypto_uart.py /dev/ttyUSB1 --expect aes --log build/crypto_bench/aes.log
```

The verifier opens UART at 115200 baud, 8N1, and does not program the board.
Require the right `MODE`, a `RESULT …: PASS` for each selected algorithm, and
`CRYPTO BENCH PASSED`. Success lights the first and third monochrome user LEDs;
all four lit means a failed check, invalid switch selection, or a CPU trap.
Repeat the command with a new `--expect` and `--log` for each switch setting.
