# Crypto-agile secure-boot SoC

![Integrated SoC target architecture with implemented Ibex and NTT blocks, planned boot checks, and authenticated storage](secure-boot-soc-architecture.png)

*Figure 2. Solid teal blocks are part of the integrated RTL simulation. Dashed amber blocks and paths show the targeted secure-boot integration. The red branch is the planned rejection path.*

## Current prototype

The current Ibex RV32IMC prototype starts from a preloaded RAM image. It has 256 KiB of RAM, UART/GPIO, a custom memory-mapped interconnect and an Ibex–NTT bridge. In simulation, Ibex runs ML-DSA-44 in C and can offload its polynomial transforms to the BRAM-compatible NTT core through 32-bit loads and stores. The accelerator returns coefficients to Ibex. The C code performs the rest of signature verification and returns the decision. The integrated FPGA build still needs board verification. [Prototype design](../../06_Project_Sources/minorproj_soc/soc_prototype/docs/IMPLEMENTATION.md) · [Verification record](../../06_Project_Sources/fpga_preparation/soc_prototype/docs/VERIFICATION.md)

## Target boot flow

1. **Reset into the trusted Boot ROM.** Ibex fetches the first boot instructions from on-chip ROM, which holds or anchors the trusted verification keys and profile policy. The Secure Boot Controller holds the application execution gate closed.
2. **Read the signed image from QSPI flash.** Boot code reads the manifest, signature or signatures, and firmware payload through the flash controller. The planned manifest binds the version, payload hash and authentication profile. It should also bind the payload length and entry point so the same verified image is selected for execution. The exact binary format and provisioning mechanism are design work.
3. **Check firmware integrity and version.** Compute SHA-256 over the payload and compare it with the digest in the manifest. Check the manifest version against a minimum accepted version stored in protected persistent state. The boot decision depends on successful authentication of the manifest as well as both checks.
4. **Verify the selected profile.** The Boot ROM policy allows a classical ECDSA P-256 profile, a post-quantum ML-DSA-44 profile, or a hybrid profile that requires both signatures over the same authenticated image metadata. Treat the profile and key identifiers read from flash as untrusted until validated against the ROM policy. In the proposed SoC, Ibex can call the NTT peripheral during ML-DSA verification.
5. **Authorize the verified image or reject it.** After all checks pass, load the verified payload into runtime BRAM and allow execution of those verified bytes at the authorized entry point. The execution gate stays closed until the image is ready. A failed check keeps the application locked and produces a boot status indication. Boot loading must bind approval to the exact bytes placed in execution memory.

## Protected data in QSPI flash

The target also stores encrypted application data in QSPI flash. Ibex reads ciphertext and verifies HMAC-SHA-256 over the ciphertext and the nonce/counter metadata. A valid tag allows AES-128-CTR decryption and release of plaintext. A failed tag causes rejection. Storage encryption and authentication keys require protected provisioning, and counter blocks must be unique under each encryption key. The storage path and the firmware signature decision serve separate purposes. The midterm demonstrated the AES/HMAC flow in Python, and the on-target C integration remains open. [Midterm evaluation](../../01_Reports_and_Presentations/03_Presentations/G6%20Minor%20Project%20-%20Mid%20term%20eval.pdf)

## Evidence for the presentation

| Claim | Evidence |
| --- | --- |
| Standalone NTT and Ibex bring-up ran on the FPGA | Separate board demonstrations |
| Ibex controls the NTT accelerator and runs ML-DSA-44 | Full-system RTL simulation with software-only and accelerated modes |
| The secure-boot chain enforces signatures, rollback and storage integrity | Target behavior. Board evidence is pending for Boot ROM through authenticated BRAM execution, including rejection cases. |

The submitted design defines the security goals. The gate timing, authenticated metadata fields and fail-closed branches in this walkthrough describe intended behavior. [Submitted synopsis](../../01_Reports_and_Presentations/04_Proposal_Synopsis_and_Roadmap/synopsis_final.pdf) · [Integrated simulation results](../../06_Project_Sources/fpga_preparation/soc_prototype/docs/SIMULATION_RESULTS.md) · [Board checklist](../../06_Project_Sources/fpga_preparation/PROTOTYPE_TARGETS.md)
