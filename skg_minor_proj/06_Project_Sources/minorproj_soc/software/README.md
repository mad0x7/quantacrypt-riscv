# Secure SoC firmware

`boot/` links at address zero in trusted ROM and uses the original reset vector and bare-metal platform support under `soc_prototype/sw/`. It alone decides whether to commit execution. `payload/` links at `0x20000000`, receives the authenticated storage result in RAM and reports PASS only if all expected bytes match. It has no writable globals and reuses the initialized machine-mode stack.

`make build` produces separate ELFs, link maps, a ROM initialization image, the paired flash slot and rejection fixtures. OpenSSL signs fixtures on the host with local test keys; the deployed image only contains ECDSA and ML-DSA public keys, and public demo storage keys. See the [byte format and constraints](../docs/architecture.md).
