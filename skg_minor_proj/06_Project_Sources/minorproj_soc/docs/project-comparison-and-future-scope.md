# QuantaCrypt-RISC-V: Differentiation, Evidence, and Future Scope

**Evidence snapshot: December 8, 2026.** This comparison uses the integrated Arty A7-100T build, earlier controlled Ibex benchmark runs, and selected public specifications and research papers. It is not an exhaustive survey or a worldwide novelty claim.

## What Sets the Project Apart

QuantaCrypt's contribution is **an end-to-end, FPGA-tested integration**: a standard Ibex RISC-V core, hybrid firmware authentication, memory-mapped acceleration for ML-DSA-44 polynomial transforms, and an authenticated storage read before the hardware releases the verified payload for execution. The board demo shows three distinct outcomes with the same boot ROM: accept good firmware, reject a modified payload, and reject a signed but disallowed version. None of the underlying algorithms is new, and hybrid secure boot is not unique to QuantaCrypt.

| Design choice | What it gives us | What it does not prove |
| --- | --- | --- |
| **Both signatures are required.** The boot ROM checks ECDSA P-256 and ML-DSA-44 over the same manifest, which binds the version, length, boot profile, and SHA-256 digest of the payload. Verification keys are built into the ROM. | A matching hash alone is not authorization. Neither a classical-only nor a post-quantum-only image is accepted by this ROM. | This is one fixed hybrid policy, not configurable crypto-agility, nor proof of production security or certification. |
| **Acceleration without custom CPU instructions.** The Ibex firmware sends forward and inverse NTT work to a BRAM-backed peripheral via memory-mapped I/O (MMIO). | The project keeps the existing Ibex instruction set and ordinary RISC-V compiler. We can compare software and the offload path on the same CPU model. | SHAKE, pointwise arithmetic, signature parsing, and the final ML-DSA decision remain in software. The complete ML-DSA verifier is not a hardware block. |
| **One guarded handoff for code and a data record.** The ROM authenticates the record header and ciphertext with HMAC-SHA-256 before AES-128-CTR decryption. The instruction/data guard locks candidate execution on reset, opens only the committed image range after the checks, and blocks writes to that committed range. | The accepted payload executes the RAM copy that was checked. It also verifies the recovered demo record. In RTL tests, rejected boots keep execution locked and the record output clear. | This is one predefined encrypted data record, not firmware encryption or a general-purpose secure storage system. It uses demo keys and has no authenticated writer or replay protection. |
| **Observable pass and rejection paths on hardware.** UART shows the image version, minimum version, and the check that stopped boot. | The team can demonstrate why a correctly signed old image fails differently from a changed payload. That is stronger evidence than only showing a valid boot or a standalone NTT result. | The board runs cover three cases, not every negative test. The version floor of 2 is built into ROM; it does not advance after an update. |

Implementation evidence: [architecture and trust model](architecture.md), [boot ROM](../software/boot/main.c), [execution guard RTL](../soc_prototype/rtl/boot_guard.sv), and [board and UART work log](README-2026-12-08-secure-boot.md).

## What We Achieved Better, With Numbers

### Measured improvement over our software-only Ibex baseline

The earlier comparison firmware used the same simulated Ibex SoC, build settings, and fixed test inputs for the software and offload paths. The transform tests checked numerical equivalence and timed the call from the CPU, **including** the MMIO transfers, polling, conversion, and cleanup. The full verification row compares software mode 0 with mode 2 (both NTT directions offloaded). The raw cycle counts repeated on two simulated boots.

| Operation | Software cycles | Offload cycles | Cycle reduction | Speedup |
| --- | ---: | ---: | ---: | ---: |
| One forward NTT | 79,548 | 53,144 | **33.19%** | 1.497× |
| One inverse NTT | 86,152 | 65,432 | **24.05%** | 1.317× |
| Complete ML-DSA-44 signature verification | 5,158,599 | 4,834,935 | **6.27%** | 1.067× |

Source: [preserved benchmark log](../results/baseline-sim.log), [benchmark code](../soc_prototype/sw/demo_main.c), and [measurement method](../soc_prototype/docs/SIMULATION_RESULTS.md). Cycle reduction is `(software − offload) / software`; speedup is `software / offload`. The transform gains are larger than the whole-verifier gain because other parts of verification stay in software. These are **controlled RTL simulation results from the earlier Ibex + NTT benchmark**, not measured FPGA boot times or a comparison against another team's software. They do not establish a speedup for the whole secure-boot flow, which also reads flash and performs ECDSA, SHA-256, and record checks.

### Physical FPGA results and implementation cost

| Evidence | Recorded result |
| --- | --- |
| **Valid image on the board** | Version **2**, minimum **2**, and a **216-byte** payload. UART showed SHA-256, ECDSA, ML-DSA, and storage success, then `HANDOFF` and `CORRECT FIRMWARE Booted`. The boot reported **9 forward and 4 inverse** NTT calls, showing the accelerator path was used. |
| **Modified and rollback images on the board** | The modified version-2 image stopped at `SHA-256 mismatch`. The signed version-1 image stopped at the version check before payload loading. Neither capture showed `HANDOFF`. |
| **Routed design** | The Arty A7-100T build met its **25 MHz** fabric constraint. Overall routed worst setup slack was **+6.444 ns** and worst hold slack **+0.058 ns**, with zero failing setup or hold endpoints. This is timing closure at the target, not a measured maximum frequency. |
| **Device utilization** | **4,404 / 63,400 LUTs (6.95%)**, **2,536 / 126,800 slice registers (2.00%)**, **82 / 135 BRAM tiles (60.74%)**, and **5 / 240 DSPs (2.08%)**. The SoC fits, but BRAM is the main resource pressure. These counts are for the entire design. |
| **Routing checks and simulation coverage** | The routed DRC had **21 DSP pipelining warnings** and no errors; the earlier BRAM reset warning was absent. The December 7 RTL regression passed **13 cases** (two accepts, eleven expected rejects); the later UART revision passed the targeted **four-case** simulation. Do not report either count as physical board tests. |

Evidence: [board captures and flash results](README-2026-12-08-secure-boot.md#4-what-the-team-tested-on-the-fpga), [Vivado timing](../minorproject_soc_vivado.runs/impl_1/secure_arty_top_timing_summary_routed.rpt), [Vivado utilization](../minorproject_soc_vivado.runs/impl_1/secure_arty_top_utilization_placed.rpt), [Vivado DRC](../minorproject_soc_vivado.runs/impl_1/secure_arty_top_drc_routed.rpt), [full earlier regression](../results/bram-reset/secure-boot.log), and [final trace regression](../build/uart-trace-simulation.log).

## Comparison With Published Projects

| Reference | What the published design does | QuantaCrypt's difference and the trade-off |
| --- | --- | --- |
| **OpenTitan Earl Grey** ([secure-boot specification][opentitan]) | Its ROM requires ECDSA P-256 on `ROM_EXT` and also requires ML-DSA-87 when enabled and applicable to the lifecycle state. OTBN accelerates ML-DSA-87 verification. The design documents OTP-managed creator keys and two `ROM_EXT` slots with fallback. | The closest overlap: classical plus post-quantum boot on RISC-V already exists. We use ML-DSA-44, a dedicated MMIO NTT peripheral, and a teaching demo that requires one authenticated record before handoff. We do not match OpenTitan's key lifecycle or recovery infrastructure. |
| **CHIPS Alliance Caliptra 2.0** ([system specification][caliptra], [core hardware specification][caliptra-rtl]) | A silicon root-of-trust design for SoCs, with a VeeR EL2 RISC-V core, ECDSA P-384 hardware, Adams Bridge ML-DSA acceleration, and documented firmware authentication, measurements, and fuse-based version policy. | Our target is a single FPGA SoC that students can trace from flash to execution, not a silicon trust service. Caliptra documents device-level trust and resiliency features we have not implemented. Its area and timing are not comparable to our Arty resource numbers. |
| **MCUboot** ([design specification][mcuboot]) | Its documented update workflows include testing a new image, confirming it, or reverting to a working image. An optional hardware-based downgrade check compares a signed security counter with trusted nonvolatile state supplied by the target. | Our fixed-floor test is simpler and demonstrates rejection of an older image, but it does not implement updates, confirmation, or recovery. Our project adds a specific Ibex/NTT hardware and storage integration; the useful lesson from MCUboot is how to make updates survivable. |
| **RISQ-V** ([Fritzmann, Sigl, and Sepúlveda, 2020][risqv]) | This academic project adds 29 RISC-V instructions and tightly couples accelerators to the CPU pipeline. Its published benchmarks cover NewHope, Kyber, and Saber. | We attach one peripheral to unmodified Ibex, so the approach does not require custom ISA instructions. That is a simpler CPU integration choice, not a proven speed advantage. The workload and acceleration boundary are different, so its speedups cannot be compared to our ML-DSA-44 verify row. |

**One cross-design size advantage we can quantify:** [NIST FIPS 204, Tables 1 and 2][fips204] specify a **2,420-byte** ML-DSA-44 signature and a **4,627-byte** ML-DSA-87 signature. Our parameter choice saves **2,207 bytes (47.70%) per post-quantum signature** relative to ML-DSA-87. This is a signature-size comparison only, not a whole-image, boot-time, or hardware-area comparison. The parameter sets target different NIST security categories (2 and 5, respectively); this size saving is a trade-off, not an equivalent-security result.

**Defensible claims:** We measured fewer NTT and ML-DSA-44 verification cycles than our own software baseline, used a smaller standardized PQ signature than ML-DSA-87, and demonstrated three real boot outcomes in an integrated FPGA design. **Unsupported claims:** “world first,” “faster than OpenTitan or Caliptra,” “FIPS-certified,” “side-channel resistant,” or “production-grade anti-rollback.” We did not run a matched outside benchmark, collect power data, or certify the project. In the current public-data verification path, the NTT driver's second input share is zero; a two-share interface by itself does not prove masking security.

## Future Scope and How to Verify It

| Priority | What to build or measure | Evidence required before claiming success |
| --- | --- | --- |
| **1. Strengthen the board evidence** | Re-run matched software-only and offloaded secure-boot builds on the same board, toolchain, clock, key set, and images. Time flash load, SHA-256, ECDSA, ML-DSA, storage, and total handoff separately. Add board cases for each bad signature, wrong profile, and altered storage. | Archive raw cycle captures and repeated cold-boot measurements, and report the phase-by-phase numbers separately from UART latency. Preserve the build identity, routed reports, and outcome of every negative test. |
| **2. Protect the root of trust** | Use a target with a supported authenticated FPGA configuration flow or an external/hardened trust anchor. Replace public demo keys with controlled provisioning and protected key storage, and define debug policy and key revocation. | Show that an untrusted configuration or revoked signer cannot replace or bypass the intended boot policy. Document the threat model, provisioning lifecycle, and recovery route before describing the device as deployment-ready. |
| **3. Add safe updates and persistent rollback protection** | Design a trusted monotonic security version, signed A/B firmware updates, trial boot and confirmation, and an authorized recovery image. Add a protected record writer with unique AES-CTR counter management and replay prevention, or adopt a reviewed authenticated-storage design. Use [NIST SP 800-193][sp800193] as a roadmap for protection, detection, and recovery. | Test power loss during update and recovery. A confirmed security version must survive resets, disallowed old images must still fail, and the device must retain an authorized recovery path. Replayed or altered records must not release plaintext. |
| **4. Improve performance and area based on profiling** | Profile MMIO transfer and conversion overhead, and only then evaluate wider or buffered transfers, additional cryptographic acceleration, or a smaller ROM/RAM layout. Review the DSP pipelining suggestions and assess BRAM use starting from **82 of 135 tiles**. | Compare both designs on the same part and toolchain. Show cycle savings or a smaller resource count while retaining positive setup/hold slack and the same functional and rejection results. If new bus masters are added, reverify the execution and write guard for every path. |
| **5. Harden and extend the platform** | Prove guard properties for reset, commit, and post-commit writes; expand malformed-image and cryptographic vector tests. Explore measured boot and attestation, protected update signing, and portability to a second board. Evaluate side-channel and fault behavior before introducing secret-key operations on the accelerated path. | Keep a distinction between formal properties, simulation, FPGA measurements, and any future independent security validation. Do not convert a test-vector or timing pass into a certification claim. |

For the next project review, prioritize the matched board benchmark and additional negative tests. For deployment, establish the protected root of trust and a recoverable update design before making stronger security claims.

## Suggested Presentation Wording

> QuantaCrypt-RISC-V is an Arty A7-100T prototype that requires both ECDSA P-256 and ML-DSA-44 before running signed firmware. Its Ibex core offloads polynomial transforms to a BRAM-backed NTT peripheral without adding CPU instructions. On hardware, valid firmware booted, a modified payload was rejected, and a signed older version was rejected. In a separate same-design RTL benchmark, offload reduced forward NTT cycles by 33.19% and full ML-DSA-44 verification cycles by 6.27% versus software. The next steps are matched board timing, protected key provisioning, and recoverable updates with a persistent version counter.

## Primary Sources

- [OpenTitan, Earl Grey Secure Boot][opentitan] — ROM signature policy, OTBN, key lifecycle, and image slots.
- [CHIPS Alliance, Caliptra 2.0 System Specification][caliptra] and [Core Hardware Specification v2.0.1][caliptra-rtl] — firmware authentication, version policy, and processor/accelerator architecture. The latter is a reference for the documented core architecture, not a release recommendation.
- [MCUboot Design][mcuboot] — test/confirm/revert and optional hardware-assisted downgrade prevention.
- [Fritzmann, Sigl, and Sepúlveda, *RISQ-V: Tightly Coupled RISC-V Accelerators for Post-Quantum Cryptography*, TCHES 2020(4), 239–280][risqv] — accelerator and ISA-extension design and evaluated workloads.
- [NIST FIPS 204][fips204], August 13, 2024 — ML-DSA parameter sets and signature sizes. [NIST SP 800-193][sp800193], May 2018 — platform firmware resiliency guidance, not evidence of project compliance.

[opentitan]: https://opentitan.org/book/doc/security/specs/secure_boot/#rom
[caliptra]: https://chipsalliance.github.io/Caliptra/2.0/specification/HEAD/
[caliptra-rtl]: https://github.com/chipsalliance/caliptra-rtl/blob/v2.0.1/docs/CaliptraHardwareSpecification.md
[mcuboot]: https://docs.mcuboot.com/design.html
[risqv]: https://doi.org/10.46586/tches.v2020.i4.239-280
[fips204]: https://doi.org/10.6028/NIST.FIPS.204
[sp800193]: https://doi.org/10.6028/NIST.SP.800-193
