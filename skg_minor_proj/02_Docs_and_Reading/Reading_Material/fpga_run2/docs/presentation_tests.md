# How to test and present the secure SoC

No board or Vivado license is required for the functional tests. Use the Linux terminal from this folder:

```bash
cd /home/shaunak08/Desktop/minorproj_soc
export FUSESOC="$HOME/riscv-project/ibex/.venv311/bin/fusesoc"
make test-crypto test-guard test-ntt
CASES='valid storage digest' make sim
```

The `FUSESOC` line uses the existing installation on this workstation. On another computer, install the dependencies from the main README and run `make setup` instead. Try the live demo before presenting: the first run compiles the RTL and an ECDSA check consumes tens of millions of simulated clocks. To run everything at once, use `make test` without a `CASES` override.

## What to show

| Evidence | What it demonstrates |
| --- | --- |
| `make test-crypto`: four test groups report `ok` | The native C implementations and Python references match independent vectors and oracles. |
| NTT log: `33 complete transforms`; `17,466 checked responses` | The existing BRAM accelerator and MMIO still work. |
| `valid`: `SHA256 OK`, `ECDSA OK`, `MLDSA OK`, `NTT_STATS`, `HMAC AND AES OK`, `PAYLOAD PASS` | Real Ibex RTL accepts both signatures, uses both NTT directions and runs the verified image. The payload compares the recovered record bytes. |
| `storage`: `REJECT STORAGE` followed by harness `PASS` | A changed ciphertext was rejected after a prior good boot; the hardware stayed locked and the entire plaintext buffer was zero. |
| `digest`: `REJECT DIGEST` followed by harness `PASS` | Modified firmware was rejected without opening execution. Rejecting it is the expected success condition. |

Use [the recorded UART and case verdicts](../../../../06_Project_Sources/minorproj_soc/results/secure-boot.log) if there is no time for a live run. The [verification table](../../../../06_Project_Sources/minorproj_soc/docs/verification.md) links all the actual outputs. For a Vivado screenshot, use **RTL Analysis → Open Elaborated Design** on `secure_arty_top` after [adding the sources](../../../../06_Project_Sources/minorproj_soc/vivado/README.md); this shows hierarchy, not a functional test or physical board result.

Suggested slide wording: **“The integrated Ibex + NTT secure-boot SoC passed RTL simulation: two valid handoffs and eleven expected rejections. The four crypto implementations passed host tests. FPGA implementation and board validation are pending.”**
