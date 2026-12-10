# FPGA preparation handoff

This archive contains source, prepared firmware and local simulation evidence.
It contains no FPGA bitstream or claimed new FPGA utilization/timing result.
Unzip into a new directory; keep the included folder layout intact.

Start with soc_prototype/docs/FPGA_RUN_GUIDE.md and soc_prototype/README.md.
The prepared final comparison is soc_prototype/build/compare-final.

Install Git, Python and requirements, plus the HDL/RISC-V/Vivado tools described
in the README. Fetch the pinned upstream dependency from the extracted root:

    python3 -m pip install -r soc_prototype/requirements.txt
    python3 ibex_setup/tools/fetch_ibex.py
    python3 soc_prototype/tools/check_config.py

The QuantaCrypt setup is included; its Ibex Git dependency is fetched separately.
Private WSL tooling and Git metadata are omitted. Prepared images contain public
fixed test seeds/randomness and are demonstration firmware.

Run the standalone BRAM NTT experiment, then baseline, CPU NTT and matched ML-DSA
comparison. Save fresh routed reports and physical UART results before marking
the remaining FPGA milestones complete. T9/T10 instructions are in the guide.
