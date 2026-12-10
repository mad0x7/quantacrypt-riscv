# How to test and present the secure SoC

No board or Vivado license is required for the functional tests. Use the Linux terminal from this folder:

```bash
cd /home/shaunak08/Desktop/minorproj_soc
export FUSESOC="$HOME/riscv-project/ibex/.venv311/bin/fusesoc"
make test-crypto test-guard test-ntt
CASES='valid storage digest rollback' make sim
```

The `FUSESOC` line uses the existing installation on this workstation. On another computer, install the dependencies from the main README and run `make setup` instead. Try the live demo before presenting: the first run compiles the RTL and an ECDSA check consumes tens of millions of simulated clocks. To run everything at once, use `make test` without a `CASES` override.

## What to show

| Evidence | What it demonstrates |
| --- | --- |
| `make test-crypto`: four test groups report `ok` | The native C implementations and Python references match independent vectors and oracles. |
| NTT log: `33 complete transforms`; `17,466 checked responses` | The existing BRAM accelerator and MMIO still work. |
| `valid`: `SHA256 OK`, `ECDSA OK`, `MLDSA OK`, `NTT_STATS`, `HMAC AND AES OK`, `CORRECT FIRMWARE Booted` | Real Ibex RTL accepts both signatures, uses both NTT directions and runs the verified image. The payload compares the recovered record bytes. |
| `storage`: `REJECT STORAGE` followed by harness `PASS` | A changed ciphertext was rejected after a prior good boot; the hardware stayed locked and the entire plaintext buffer was zero. |
| `digest`: version check passed, `SHA-256 mismatch`, `Manipulated firmware rejected`, then harness `PASS` | The version was allowed, but the payload bytes did not match the digest in the manifest. Execution stayed locked. |
| `rollback`: `image=1, minimum=2`, `ROLLBACK detected. Firmware rejected`, then harness `PASS` | The older image failed the ROM's fixed version policy before payload loading or hashing. |

Use [the recorded UART and case verdicts](../results/secure-boot.log) if there is no time for a live run. Those earlier captures show `PAYLOAD PASS` and `REJECT DIGEST`, the previous wording for the same outcomes. The [verification table](verification.md) links the simulation outputs. For a Vivado screenshot, use **RTL Analysis → Open Elaborated Design** on `secure_arty_top` after [adding the sources](../vivado/README.md); this shows hierarchy, not a functional test or physical board result.

Suggested slide wording: **“The integrated Ibex + NTT secure-boot SoC passed RTL simulation: two valid handoffs and eleven expected rejections. On the Arty A7-100T, we demonstrated valid firmware execution and rejection of a modified firmware image.”** Rerun the valid, digest and rollback cases on the board with the [revised UART build](../vivado/README.md#refresh-the-flash-images-after-changing-firmware) before presenting a capture of the new wording.
