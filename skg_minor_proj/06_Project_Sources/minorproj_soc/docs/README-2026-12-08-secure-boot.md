# QuantaCrypt-RISC-V — December 8, 2026 Work Log

**Result:** The team ran all three secure-boot cases on the Arty A7-100T. The valid image booted, the modified payload was rejected at the SHA-256 check, and the signed older image was rejected at the version check. These are physical board results, not just predicted UART output. The last recorded flash programming restored the valid demo image.

This log separates the firmware and simulation work done by Codex from the team's Vivado and FPGA work. The [December 7 work log](2026-12-07-secure-boot-work-log.md) covers the original integration, constraints, and BRAM reset fix; those changes were the starting point for December 8.

## 1. From the first UART verdicts to the final demo

We started with the integrated Ibex + BRAM NTT SoC. The initial board checks distinguished `PAYLOAD PASS` from `REJECT DIGEST`, but the UART terminal sometimes appeared blank and the old lines did not consistently start at the left edge. The December 8 12:43 screenshot shows `SECURE BOOT` followed by the indented `REJECT DIGEST`. It proves the modified image was rejected, but does not show which steps led there.

The first UART revision changed the success and digest lines to `CORRECT FIRMWARE Booted` and `Manipulated FIRMWARE REJECTED`, and used carriage return plus line feed (CRLF) so the terminal starts each line at the left edge. The team confirmed those two cases worked. We then packaged the existing signed version-1 test fixture for the board and confirmed the short `REJECT ROLLBACK` verdict. These earlier flash packages are the `_uart.mcs` files; the final demo uses the `_trace.mcs` files.

For the final revision, the goal was to show **why** each image was accepted or rejected, not to change the secure-boot policy or redesign the hardware.

## 2. What Codex changed and tested

| File or artifact | Change and reason |
| --- | --- |
| [Boot ROM firmware](../software/boot/main.c) | Reports reading the manifest from SPI flash, prints the image's declared version and the ROM's minimum, and shows the version verdict. A version-1 image stops here. If the version is allowed, the ROM prints the payload length and announces the SHA-256 check. A mismatch is reported before `Manipulated firmware rejected`. |
| [UART output](../soc_prototype/sw/board_platform.c), [payload](../software/payload/main.c), and [firmware build](../tools/build_secure.py) | The secure-boot build uses CRLF for readable, left-aligned logs. The verified payload prints `CORRECT FIRMWARE Booted` after checking the recovered demo record. The final trace change kept that success message. |
| [Verilator test harness](../simulation/sim_main.cpp) | Checks the order and contents of the rejection lines, including the version and, for digest rejection, the actual payload size from the fixture. It also checks CRLF. A rejection must leave execution locked, the record output buffer cleared, and must never print `HANDOFF`. |
| [Vivado Tcl helper](../vivado/make_uart_test_images.tcl) | Creates all three flash packages from one routed bitstream and three different firmware test files. It checks for missing inputs and rejects a bitstream older than `boot.mem`. The `_trace` names leave the earlier `_uart` packages alone. |
| [Firmware build log](../build/firmware/build.log) and [backup](../build/fpga-before-uart-trace.JoeMR8/) | Rebuilt `boot.mem`, the valid flash slot, and the negative-test files with `make -B build`. Before the rebuild, saved the earlier working `.bit`, `_uart.mcs`, and matching `.prm` files. |

The final change added diagnostic messages; it did **not** change the order of the checks, the minimum version, the signature algorithms, the hardware execution guard, the Ibex core, or the NTT design. The version printed at the start is a field read from the image manifest. `Version check passed` means the number meets the minimum; it does not mean the firmware is authenticated yet.

### Integrated RTL simulation

Codex ran `valid`, `rollback`, `digest`, and `format` in a clean working copy with Verilator. All four showed the intended result. Codex then reran the three board-demo cases with the exact rebuilt Desktop ROM and flash files; all three passed again. The [four-case simulation transcript](../build/uart-trace-simulation.log) is saved in the project. A harness `PASS` on a negative test means the SoC **correctly rejected** the image. The logged clock counts are simulation counts, not measured board boot times.

To repeat the four-case check on the same workstation, run this in a Linux terminal:

```bash
cd /home/shaunak08/Desktop/minorproj_soc
CASES='valid rollback digest format' FUSESOC="$HOME/riscv-project/ibex/.venv311/bin/fusesoc" make sim
```

## 3. What the team did in the Vivado GUI

1. **Reused the existing project.** The project was [`minorproject_soc_vivado.xpr`](../minorproject_soc_vivado.xpr), with `secure_arty_top` as the top module and `xc7a100tcsg324-1` as the part. The project references the regenerated [`boot.mem`](../build/firmware/boot.mem). The new UART messages live in this on-chip ROM, so replacing only the external firmware would not have changed them.
2. **Reset `synth_1`, reran synthesis and implementation, and generated the bitstream.** Synthesis read `boot.mem` successfully. Implementation placed and routed the mapped logic, so the routed reports, not the schematic or the synthesis timing estimate, give the final timing result for this build. Vivado wrote [`secure_arty_top.bit`](../minorproject_soc_vivado.runs/impl_1/secure_arty_top.bit) at approximately **16:44 IST**.
3. **Packaged the flash images.** In the **Vivado Tcl Console**, the team ran the command below. It produced three `.mcs` files and companion `.prm` maps at approximately **16:45 IST**. The maps show the same bitstream at `0x000000` and a different firmware test slot at `0x800000` in each file. The format was `SPIx1` for the 16 MiB flash. This is why all three tests run the same boot ROM while presenting it with different firmware. A `.bit` programmed over JTAG by itself would not replace the firmware in the flash slot.

   ```tcl
   source {/home/shaunak08/Desktop/minorproj_soc/vivado/make_uart_test_images.tcl}
   ```

### Final Vivado results for the integrated SoC

| Check | Recorded result |
| --- | --- |
| [Synthesis log](../minorproject_soc_vivado.runs/synth_1/runme.log) | Synthesis completed; it read `boot.mem` and reported 0 errors and 0 critical warnings. Nonfatal synthesis warnings still exist. |
| [Routed timing summary](../minorproject_soc_vivado.runs/impl_1/secure_arty_top_timing_summary_routed.rpt) | The SoC clock is **25 MHz** (40 ns period). Overall routed worst setup slack (**WNS**) was **+6.444 ns** and worst hold slack (**WHS**) was **+0.058 ns**, with zero failing setup or hold endpoints. Vivado reported that all user-specified timing constraints were met. |
| [Routed DRC](../minorproject_soc_vivado.runs/impl_1/secure_arty_top_drc_routed.rpt) | **21 DSP pipelining warnings**: 11 input, 5 `PREG` output, 5 `MREG` output. There were no blocking DRC errors. The earlier BRAM reset warning was not present in this report. The 21 figure is for this DRC report, not a count of every Vivado message. |
| [Placed utilization](../minorproject_soc_vivado.runs/impl_1/secure_arty_top_utilization_placed.rpt) and [implementation log](../minorproject_soc_vivado.runs/impl_1/runme.log) | The full SoC used 4,404 LUTs, 2,536 registers, 82 BRAM tiles, and 5 DSPs. Bitstream generation completed successfully. These are integrated SoC numbers, not standalone NTT numbers. |

## 4. What the team tested on the FPGA

For each case, the team selected the existing SPI flash device in **Hardware Manager**, used **Program Configuration Memory Device** with **Erase**, **Program**, and **Verify** enabled, then used **Boot from Configuration Memory Device** on the FPGA. The serial terminal was open at **115200 baud, 8N1** on `/dev/ttyUSB1`, using `screen /dev/ttyUSB1 115200`. Vivado logged successful Program/Verify operations for all three files. Flash Verify proves the file was written correctly; the subsequent UART transcript shows how the SoC handled the firmware.

| Test and file | Observed board result | UART screenshot filename |
| --- | --- | --- |
| **Valid** — [`quantacrypt_flash_trace.mcs`](../quantacrypt_flash_trace.mcs), [flash map](../quantacrypt_flash_trace.prm) | Version **2** met minimum **2**. The **216-byte** payload passed SHA-256, ECDSA P-256, and ML-DSA-44. `NTT_STATS` showed 9 forward and 4 inverse calls. `HMAC AND AES OK` reported a successful authenticated record read and decryption. The ROM printed `HANDOFF` and the payload printed `CORRECT FIRMWARE Booted`. | `Screenshot From 2026-12-08 16-49-39.png` |
| **Modified payload** — [`quantacrypt_bad_digest_trace.mcs`](../quantacrypt_bad_digest_trace.mcs), [flash map](../quantacrypt_bad_digest_trace.prm) | Version **2** passed. The ROM read the **216-byte** payload, reported `SHA-256 mismatch`, and printed `Manipulated firmware rejected`. There was no `HANDOFF` in the capture. | `Screenshot From 2026-12-08 16-55-56.png` |
| **Rollback** — [`quantacrypt_rollback_trace.mcs`](../quantacrypt_rollback_trace.mcs), [flash map](../quantacrypt_rollback_trace.prm) | The older, signed test image declared version **1**, below the ROM minimum of **2**. The ROM printed `ROLLBACK detected. Firmware rejected` before reading or hashing the payload. There was no `HANDOFF` in the capture. | `Screenshot From 2026-12-08 16-59-02.png` |

The screenshots are in `~/Pictures/Screenshots/` on the lab workstation. The GUI record is `~/vivado_683087.backup.log` (flash file generation and the three `Program/Verify Operation successful` entries). The later `~/vivado_830103.backup.log` records restoring `quantacrypt_flash_trace.mcs`, verifying it, and requesting boot from flash again. The UART screenshots do not show the LEDs; the RTL bench separately checked `0010` for a successful boot and `1111` for rejection.

### Why the two failures look different

The digest test changes the payload while keeping the allowed version. It reaches the SHA-256 check and fails because the bytes do not match the digest recorded in the manifest. The rollback test instead uses an older signed package and fails the version policy before the ROM loads the payload or checks the signatures. Neither case can hand control to the payload. The valid case shows the full progression through hash, signatures, record authentication and decryption, then execution.

### Troubleshooting notes

- **Blank UART:** This was an earlier symptom, not proof of a boot failure. Open the board's actual serial port before triggering boot, then reboot from flash to see the startup lines. The captured successful runs used `/dev/ttyUSB1`. If the USB connection was reopened or the device moved, check the port again.
- **Columns drifted to the right:** The old line endings did not reliably return the cursor to column one in the terminal. The CRLF revision fixed that display problem; the final board captures show aligned lines.
- **`invalid command name` in Vivado:** A documentation reference ending in `README.md:28` was pasted into the Tcl Console. A file-and-line reference is not Tcl. Read the Markdown file separately and paste the `source {...}` command for the `.tcl` file. Use the Linux terminal for `make` or `screen`.
- **Old UART wording after a change:** Check that the board booted the intended `_trace.mcs` package and that its `.prm` map lists the new bitstream. If the ROM was rebuilt afterward, reset synthesis and make a new `.bit` and matching `.mcs` files. For a replay with the already tested, unchanged packages, no new build is needed.

## 5. Standalone checks from the same day

These used separate FPGA designs. They are useful evidence for the individual blocks, but they are **not** substitutes for the integrated secure-boot tests.

- **Standalone BRAM NTT in the Vivado GUI:** Behavioral simulation in the separate `Optimized_NTT_Accelerator.xpr` initially could not open `build/vectors/input.memh`, `expected.memh`, and `modes.memh` from XSim's working directory. The vectors were made available under the run directory's `build/vectors`, then the simulation was relaunched and run to completion with `run all`. Warnings about arrays too large to add to the waveform viewer affected display, not the checks. The final testbench reported **33 complete transforms** and passed the reset-during-writeback check. `Screenshot From 2026-12-08 15-29-26.png` shows the result. The local XSim transcript is `~/Desktop/Optimized_NTT_Accelerator.sim/sim_1/behav/xsim/simulate.log`.
- **Standalone BRAM NTT on the Arty:** The host UART tool read the `NTT1` identity and passed six forward, inverse, and round-trip tests covering impulse, shared ramp, and random inputs, checking 256 coefficients in each share. See the [board self-test](../ntt_accelerator/optimized/build/board_selftest.json) and the [GUI-driven repeat](../ntt_accelerator/optimized/build/arty_selftest.json). The reported wall times include serial transfers and are not NTT core latency.
- **Standalone four-algorithm Ibex firmware:** The [pass-only UART capture](../build/crypto/uart.log) reported `ALL CRYPTO TESTS PASSED`. The separate 50 MHz timing demo then reported `CRYPTO BENCH PASSED` for AES-128-CTR, SHA-256, HMAC-SHA-256, and ECDSA P-256 in the [all-mode UART capture](../build/crypto_bench/aes.log). Despite its filename, that log says `MODE: ALL`. Some early single-mode attempts printed `Switch selection mismatch` because `--expect aes` did not match the board's selected mode. Match the switches and `--expect` using the [standalone crypto guide](../encryption_algorithms/README.md#standalone-fpga-self-test). These operation timings are from the standalone 50 MHz build, not the 25 MHz secure-boot SoC.

## 6. What to share and what the demo proves

For the report and presentation, use the three UART screenshots in the table, the routed timing and DRC reports, and the simulation transcript. Present **valid boot → digest rejection → rollback rejection**, then restore the valid flash image. Keep a copy of the tested `.mcs` files and their `.prm` maps together. Do not include local demo signing keys when sharing evidence.

The demonstrated feature is **rejection of an image below a fixed ROM version floor**, not a persistent anti-rollback counter that automatically advances after an update. The demo assumes the FPGA configuration and ROM are trusted and uses test keys. It does not establish a production key-management scheme, protected FPGA configuration, or validation of every negative case on hardware.

Suggested reading order: this work log → [architecture and boot flow](architecture.md) → [Vivado replay guide](../vivado/README.md#refresh-the-flash-images-after-changing-firmware) → [presentation test checklist](presentation_tests.md). Use the [earlier verification report](verification.md) for the older simulation matrix and BRAM reset evidence; its board-pending note describes that earlier run.
