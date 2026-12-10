#!/usr/bin/env python3
"""Build a standalone RV32IMC image and a full 64 KiB, little-endian word MEM file."""
import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
RAM_BYTES = 64 * 1024


def build(simulation=False):
    toolchain = Path(os.environ.get(
        "IBEX_TOOLCHAIN_BIN",
        str(Path.home() / "riscv-project/lowrisc-toolchain-rv32imcb-x86_64-20260913-1/bin"),
    ))
    compiler = toolchain / "riscv32-unknown-elf-clang"
    objcopy = toolchain / "riscv32-unknown-elf-objcopy"
    clang = compiler.is_file()
    if not clang:
        found = shutil.which("riscv64-unknown-elf-gcc") or shutil.which("riscv32-unknown-elf-gcc")
        if not found:
            raise RuntimeError("No RISC-V compiler found; set IBEX_TOOLCHAIN_BIN")
        compiler = Path(found)
    if not objcopy.is_file():
        found = shutil.which("riscv64-unknown-elf-objcopy") or shutil.which("riscv32-unknown-elf-objcopy")
        if not found:
            raise RuntimeError("No RISC-V objcopy found")
        objcopy = Path(found)

    out = ROOT / "build/firmware"
    out.mkdir(parents=True, exist_ok=True)
    name = "program_sim" if simulation else "program"
    elf, binary, mem = (out / (name + suffix) for suffix in (".elf", ".bin", ".mem"))
    args = [str(compiler)]
    if clang:
        args += ["--target=riscv32-unknown-elf"]
    args += [
        "-march=rv32imc_zicsr", "-mabi=ilp32", "-mcmodel=medany", "-Os", "-g",
        "-Wall", "-Wextra", "-Werror", "-ffreestanding", "-fno-builtin",
        "-fno-stack-protector", "-msmall-data-limit=0", "-nostdlib",
        "-Wl,--no-relax", "-Wl,-T," + str(ROOT / "sw/link.ld"),
        "-Wl,-Map," + str(out / (name + ".map")),
    ]
    if simulation:
        args += ["-DBLINK_CYCLES=10000u"]
    args += [str(ROOT / "sw/start.S"), str(ROOT / "sw/main.c"), "-o", str(elf)]
    subprocess.run(args, check=True)
    subprocess.run([str(objcopy), "-O", "binary", str(elf), str(binary)], check=True)
    elf_data = elf.read_bytes()
    if elf_data[:6] != b"\x7fELF\x01\x01" or struct.unpack_from("<I", elf_data, 24)[0] != 0x80:
        raise RuntimeError("Expected ELF32 little-endian firmware with entry 0x80")
    payload = binary.read_bytes()
    if len(payload) > RAM_BYTES:
        raise RuntimeError("Firmware binary exceeds 64 KiB")
    payload += bytes(RAM_BYTES - len(payload))
    with mem.open("w") as stream:
        for offset in range(0, RAM_BYTES, 4):
            stream.write(f"{int.from_bytes(payload[offset:offset + 4], 'little'):08x}\n")
    print(f"Firmware built: {binary.stat().st_size} initialized bytes; entry 0x80", flush=True)
    print(f"RAM image: {mem}", flush=True)
    return mem


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--simulation", action="store_true")
    arguments = parser.parse_args()
    build(arguments.simulation)
