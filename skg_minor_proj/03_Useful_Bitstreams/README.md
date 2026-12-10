# FPGA programming library

13 byte-distinct `.bit` files. Repeated exports have been removed. Distinct builds with the same filename remain separate.

## Start with the final secure-boot demo

For the Arty A7-100T, use [Final UART Trace](01_Secure_Boot/01_Final_UART_Trace). The team recorded these three board outcomes on December 8, 2026:

- [quantacrypt_flash_trace.mcs](01_Secure_Boot/01_Final_UART_Trace/quantacrypt_flash_trace.mcs) · [matching map](01_Secure_Boot/01_Final_UART_Trace/quantacrypt_flash_trace.prm) — Valid firmware: handoff and `CORRECT FIRMWARE Booted`.
- [quantacrypt_bad_digest_trace.mcs](01_Secure_Boot/01_Final_UART_Trace/quantacrypt_bad_digest_trace.mcs) · [matching map](01_Secure_Boot/01_Final_UART_Trace/quantacrypt_bad_digest_trace.prm) — Changed payload: SHA-256 mismatch, rejected; no handoff.
- [quantacrypt_rollback_trace.mcs](01_Secure_Boot/01_Final_UART_Trace/quantacrypt_rollback_trace.mcs) · [matching map](01_Secure_Boot/01_Final_UART_Trace/quantacrypt_rollback_trace.prm) — Older signed version: rejected at the version check; no handoff.

The `.bit` configures the FPGA fabric; programming it alone does not replace the firmware slot in flash. Keep the `.mcs` and `.prm` of the same stem together. See the [original board procedure and results](../06_Project_Sources/minorproj_soc/docs/README-2026-12-08-secure-boot.md). The 35T-only Ibex build is not for the 100T board.

## Build shelf

| Build | FPGA device in file | Header date and time | Purpose |
| --- | --- | --- | --- |
| [Final UART Trace](01_Secure_Boot/01_Final_UART_Trace/secure_arty_top.bit) | `7a100tcsg324` | 2026-12-08 16:44:42 | Integrated secure boot; final trace used for the three recorded board tests. |
| [Earlier UART](01_Secure_Boot/02_Earlier_UART/secure_arty_top.bit) | `7a100tcsg324` | 2026-12-08 13:37:52 | Earlier secure boot with short UART verdicts; retained before the trace revision. |
| [Pre UART Demo](01_Secure_Boot/03_Pre_UART_Demo/secure_arty_top.bit) | `7a100tcsg324` | 2026-12-08 12:29:13 | Earlier secure-boot build; valid and changed-digest flash packages. |
| [Optimized SoC Tree](02_NTT/01_Optimized_SoC_Tree/ntt_fpga_top.bit) | `7a100tcsg324` | 2026-12-08 14:02:02 | Optimized standalone NTT; December 8 scripted build also kept in the Desktop bitstream collection. |
| [Optimized Desktop GUI](02_NTT/02_Optimized_Desktop_GUI/ntt_fpga_top.bit) | `7a100tcsg324` | 2026-12-08 15:49:20 | Standalone NTT from the separate Desktop Vivado GUI project. |
| [Optimized Preparation](02_NTT/03_Optimized_Preparation/ntt_fpga_top.bit) | `7a100tcsg324` | 2026-12-07 01:45:54 | Earlier optimized NTT from FPGA preparation; also found loose in the integrated project. |
| [Original Arty Lab](02_NTT/04_Original_Arty_Lab/ntt_fpga_top.bit) | `7a100tcsg324` | 2026-11-16 18:26:41 | Original standalone NTT lab build; also preserved with the November evidence. |
| [Four Algorithm Selftest](03_Crypto/01_Four_Algorithm_Selftest/crypto_selftest.bit) | `7a100tcsg324` | 2026-12-08 13:12:59 | Standalone four-algorithm pass/fail demo. Its UART transcript is in the test collection. |
| [Four Algorithm Benchmark](03_Crypto/02_Four_Algorithm_Benchmark/crypto_bench.bit) | `7a100tcsg324` | 2026-12-08 13:25:15 | Standalone crypto timing demo; separate from the integrated secure-boot design. |
| [Original UART](04_Ibex/01_Original_UART/ibex_arty_a7_100t_uart.bit) | `7a100tcsg324` | 2026-11-15 17:22:07 | Original Arty A7-100T Ibex UART image. |
| [Custom C](04_Ibex/02_Custom_C/arty_top.bit) | `7a100tcsg324` | 2026-11-16 16:55:30 | Ibex custom-C firmware build; also archived with the November evidence. |
| [Standalone Bringup](04_Ibex/03_Standalone_Bringup/arty_top.bit) | `7a100tcsg324` | 2026-11-14 10:45:31 | Standalone bring-up implementation; keep separate from the GUI export. |
| [35T ONLY Early Implementation](04_Ibex/04_35T_ONLY_Early_Implementation/ibex_imp1.bit) | `7a35ticsg324` | 2026-11-07 16:14:59 | Early 35T implementation, not a 100T image. No board result is inferred. |

## What was checked

Each `.bit` has a complete Xilinx header and payload. Each of the 8 flash images passed Intel HEX record checksums; its FPGA bytes match the associated `.bit` payload byte-for-byte, and its firmware range matches the `.prm` map. Two raw configuration `.bin` files also matched their companion `.bit` payloads. Ordinary CPU firmware `.bin` files remain with their workspaces, not on the FPGA programming shelf.

Checks here establish file identity and correct pairing, not a fresh hardware run. Build timestamps come from the files, not copy times. Some byte-distinct `.bit` files can contain the same configuration payload; both hashes are in `Builds.tsv`.
