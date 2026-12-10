# Arty A7-100T: Vivado GUI and FPGA run

Use an Artix-7-capable Vivado installation. The board wrapper is `secure_arty_top.sv` and the part is `xc7a100tcsg324-1`; the older standalone or prototype project will not exercise secure boot. `make vivado-files` resolves the pinned RTL files and emits `build/vivado/sources.tcl` with relative references to the actual project sources plus `boot.mem`. There are no exported IP catalogs/block designs to regenerate: the FPGA top instantiates MMCM, BUFG and STARTUPE2 primitives directly.

## No board required

1. In Vivado choose **File → Project → New**. Choose **RTL Project**, select **Do not specify sources at this time**, and set the part to **`xc7a100tcsg324-1`**. Open **Window → Tcl Console** and run `source {/home/shaunak08/Desktop/minorproj_soc/vivado/add_sources.tcl}`. The delivered folder already has the source list and matching ROM/flash image. This adds the design files and constraints to **your** project. If you move the source folder, adjust the Tcl path; if you delete `build/`, run `make vivado-files` to regenerate it. `make vivado-project` remains an optional batch alternative.
2. In **Sources → Design Sources**, expand `secure_arty_top`. Double-click to read it. Choose **RTL Analysis → Open Elaborated Design**. Verify the Ibex SoC, flash reader, boot guard, UART and BRAM NTT appear in the hierarchy and that `boot.mem` is available to synthesis.
3. Choose **Synthesis → Run Synthesis → Open Synthesized Design → Report Utilization**. Inspect the NTT coefficient banks and ROM/RAM independently via hierarchical utilization and RAM utilization. Check the actual inferred memory cells, not the similar-looking schematic boxes. Report memory counts for this build, not the old independent accelerator.
4. Choose **Implementation → Run Implementation → Open Implemented Design**. Open **Report Timing Summary** and **Report DRC**. Verify the 40 ns fabric clock, non-negative setup and hold slack, constrained internal paths, resource fit and no blocking DRCs. Review SPI I/O and reset constraints against the populated flash and PCB; the internal path budgets in `flash.xdc` are not device timing certification.
5. Only then choose **Program and Debug → Generate Bitstream**. For batch use `make bitstream`; it writes reports and (only on a successful run) `build/vivado/reports/secure_arty_top.bit`. Record Vivado version, hash, reports and the paired firmware artifacts. No intermediate prototype bitstream is needed to do this.

If you change firmware, regenerate `make build`/`make vivado-files` before resetting and rerunning synthesis so the bitstream includes the new ROM. If licensing blocks Vivado before project creation, resolve it in a normal licensed installation first; Verilator and the host tests remain available.

## When the board is available

Confirm the Arty A7-100T and actual 16 MiB SPI configuration part against the board revision. Keep the existing known-good standalone images elsewhere. From the new project root, use the actual routed `.bit` and matching flash slot:

```sh
vivado -mode batch -source vivado/make_flash_image.tcl -tclargs \
    build/vivado/reports/secure_arty_top.bit build/firmware/flash-slot.bin
```

For a GUI-generated `.bit`, substitute its actual run path. This places the bitstream at `0x000000` and loads the **data** at `0x800000` into `quantacrypt_flash.mcs`. In **Hardware Manager → Open Target → Auto Connect**, select the FPGA, **Add Configuration Memory Device**, and choose the correct part for the board. Confirm the image and offsets before **Program Configuration Memory Device** (including Verify). This overwrites the target flash contents. JTAG-programming a `.bit` alone does not put the signed payload/record on flash.

Power-cycle or reload from flash with the USB UART open at **115200, 8N1**. The valid transcript ends with `CORRECT FIRMWARE Booted` and LEDs `0010`. Both rejection tests must show LEDs `1111` without `HANDOFF`; restore the valid configuration afterward. Record board revision, flash part, hashes, timing/utilization, UART, LED and reset evidence. If flash is not read, first confirm single-SPI mode, parts/pins and that the data slot was programmed; don't infer a crypto failure from an empty flash read.

## Refresh the flash images after changing firmware

1. Run `make build` in a Linux terminal from the source project root to generate the updated ROM and matching flash fixtures. Open the existing `minorproject_soc_vivado.xpr`; confirm its `boot.mem` source references `build/firmware/boot.mem` in the source project.
2. Save a copy of the previous `secure_arty_top.bit` outside the run directory if needed. In **Design Runs**, right-click `synth_1` → **Reset Runs**, then run synthesis and implementation and **Generate Bitstream**. The ROM contents are in the bitstream, so making only a new flash fixture is not sufficient.
3. Paste this line into the **Vivado Tcl Console** (not the Linux terminal). It packages the new `impl_1` bitstream at `0x000000` and each fixture at `0x800000` without overwriting the older `_uart.mcs` images:

   ```tcl
   source {/home/shaunak08/Desktop/minorproj_soc/vivado/make_uart_test_images.tcl}
   ```

4. Open the same UART port used for the previous tests (for example, `screen /dev/ttyUSB1 115200`) before booting. In **Hardware Manager**, right-click the existing SPI configuration memory device → **Program Configuration Memory Device**. Select one new `.mcs` at a time with **Erase**, **Program**, and **Verify** enabled. After Verify succeeds, right-click the FPGA → **Boot from Configuration Memory Device**. Check the corresponding UART verdict and LED state before programming the next image.

   | `.mcs` file in the project root | Expected UART result |
   | --- | --- |
   | `quantacrypt_bad_digest_trace.mcs` | Version 2 meets the minimum 2. UART reports the payload size, `Checking payload SHA-256`, `SHA-256 mismatch`, and `Manipulated firmware rejected`. |
   | `quantacrypt_rollback_trace.mcs` | Version 1 is below the minimum 2. UART ends with `ROLLBACK detected. Firmware rejected` without attempting the payload SHA-256 check. |
   | `quantacrypt_flash_trace.mcs` | Valid boot ends with `CORRECT FIRMWARE Booted`. Program this file last to restore the working demo. |
