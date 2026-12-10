# Board and simulation evidence

| Recorded case | Screenshot | Matching flash image |
| --- | --- | --- |
| Valid firmware | [UART capture](../05_Images_and_Videos/01_Project_Screenshots/2026-12/Screenshot%20From%202026-12-08%2016-49-39.png) | [quantacrypt_flash_trace.mcs](../03_Useful_Bitstreams/01_Secure_Boot/01_Final_UART_Trace/quantacrypt_flash_trace.mcs) |
| Changed digest | [UART capture](../05_Images_and_Videos/01_Project_Screenshots/2026-12/Screenshot%20From%202026-12-08%2016-55-56.png) | [quantacrypt_bad_digest_trace.mcs](../03_Useful_Bitstreams/01_Secure_Boot/01_Final_UART_Trace/quantacrypt_bad_digest_trace.mcs) |
| Rollback | [UART capture](../05_Images_and_Videos/01_Project_Screenshots/2026-12/Screenshot%20From%202026-12-08%2016-59-02.png) | [quantacrypt_rollback_trace.mcs](../03_Useful_Bitstreams/01_Secure_Boot/01_Final_UART_Trace/quantacrypt_rollback_trace.mcs) |

- [Final board procedure and results](../06_Project_Sources/minorproj_soc/docs/README-2026-12-08-secure-boot.md)
- [Programming log excerpts](Board_Programming_Record.md)
- [Integrated verification results](../06_Project_Sources/minorproj_soc/results)
- [Routed timing and utilization](../06_Project_Sources/minorproj_soc/minorproject_soc_vivado.runs/impl_1)
- [UART trace simulation](../06_Project_Sources/minorproj_soc/build/uart-trace-simulation.log)
- [Earlier runs and reference results](Earlier_Results)
