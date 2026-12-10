# RTL simulation

`make sim` compiles real Ibex, the existing BRAM NTT, the final bus, ROM, guard and SPI RTL with Verilator. The C++ bench speaks SPI mode 0 to the RTL pins, loads generated fixtures, decodes UART at the expected bit timing and checks LEDs and the hardware commit bit. Simulation bypasses only FPGA-specific clock/configuration primitives. It does not use a mock CPU or bypass flash MMIO.

```sh
make test-crypto             # four C/Python groups; independent software oracles
make test-guard              # Icarus: alignment, range, write protection, reset
make test-ntt                # existing reference, arithmetic, BRAM core, MMIO tests
make test-baseline           # bridge and original Ibex + NTT modes on two boots
make sim                     # entire secure SoC suite with retained RAM between boots
CASES='valid digest rollback' make sim
CASES=format WAVE=1 make sim
```

The default matrix runs two good boots, including a valid → tampered storage → valid reset sequence, plus changed image/digest, malformed header/length, changed ECDSA and ML-DSA signatures, authentic below-floor and wrong-profile cases, and changed storage counter, ciphertext, tag and length. Each rejection must keep the execution gate locked and leave the entire record output zero. For digest and rollback, the bench also checks the exact UART progress through the point of failure, including the image version and, for digest, the payload size. Use a short case for tracing: open `build/sim/local_quantacrypt_secure_soc_1.0/sim-verilator/secure.fst` in GTKWave. A full boot trace is very large. Inspect `boot_unlocked_o`, `spi_cs_no`, `spi_sck_o`, `spi_mosi_o`, `spi_miso_i`, `uart_tx_o` and `led_o`.

Generated fixtures live under `build/firmware/flash/`. The simulator produces `build/sim/run.log`; preserved baseline and NTT regressions write their existing local logs. For observed evidence, see the [verification report](../docs/verification.md).
