# Findings from the complete supplied NTT report

Reviewed `fpga_run1/NTT_ACCELERATOR_WORK_REPORT.md` in full, including its build,
timing, physical-test, warning and future-work sections, alongside the exported
`utilization_report2211(1).txt`. The Markdown report describes archived evidence on
your friend's Linux machine; those `/home/shaunak08/...` artifacts are not present
here. Its historical claims should be retained with the original logs/bitstream.

| Finding | What it changes for this implementation |
| --- | --- |
| 69,819 LUTs initially; 58,648 after Medium synthesis | Preserve Medium as the matched resource baseline |
| Placed 58,469 LUTs (92.22%), versus synthesized 58,648 (92.50%) | These are different build stages, not conflicting measurements |
| Placed slices 15,210/15,850 (95.96%) | Routing/placement room is tighter than the headline LUT percentage |
| Zero BRAM; exactly 11,776 synchronously reset storage FFs | Rework coefficient storage semantics; an attribute alone cannot fix it |
| Worst cited setup path 30.118 ns, routing 29.054 ns; fanout 1,075 | Large memory/control selection network is a stronger first target than multiplier arithmetic |
| Four DSPs already used; shift/add reducer already implemented | Keep arithmetic; a generic modulo/Barrett rewrite has no demonstrated benefit |
| WNS 9.954 ns, WHS 0.060 ns at 25 MHz | Preserve 25 MHz for first integration; this does not establish a 50 MHz NTT target |
| XDC validation blocks unsupported; LOCKED `-from` invalid | Move validation into build Tcl and use a narrow `-through` exception to reset synchronization cells |
| DSP pipeline and LUTAR warnings remain | Review fresh methodology reports after the memory rewrite; do not suppress their severity |
| Eight hardware transforms/4,096 share coefficients checked | Good standalone functional evidence; still repeat on the changed implementation |
| Approximately 16.5 s UART host time per transform | Use CPU cycle intervals for acceleration comparisons; serial host time is dominated by communication |
| Only 1,472 bytes of coefficient data | The problem is the inferred access circuit, not the size of that dataset |

The new separate variant implements the first two priorities in the report:
two synchronous true-dual-port memories and explicit operand/output buffers. It
keeps both lanes, the fixed reducer, shared public ROM, and one butterfly datapath
per lane. No new LUT percentage or BRAM count is claimed before Vivado reports it.

CPU RAM is provisionally 256 KiB. For 32-bit true-dual-port memory on 7-series,
approximately 64 RAMB36 tiles for CPU RAM plus approximately two for coefficient
lanes is a reasonable mapping budget, **not an inference result**. Width/depth,
byte enables, and mapping options determine the actual count. The target has 135 tiles.

The broader report also requests secure boot, trusted key storage, AES authenticated
storage, ECDSA, and physical leakage/fault evaluation. Those are separate gaps:
executing ML-DSA on writable RAM does not authenticate firmware before execution.
This T1–T8 package establishes the CPU/accelerator/application path first.
