#!/usr/bin/env python3
"""Use the installed Ibex sources and FuseSoC; keep all build outputs here."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

from build_firmware import ROOT, build


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("target", choices=["sim", "synth"])
    arguments = parser.parse_args()
    ibex = Path(os.environ.get("IBEX_ROOT", str(Path.home() / "riscv-project/ibex"))).resolve()
    if not (ibex / "ibex_top.core").is_file():
        raise RuntimeError("Ibex sources not found; set IBEX_ROOT to the existing repository")
    candidates = [ibex / ".venv311/bin/fusesoc", ibex / ".venv/bin/fusesoc"]
    fusesoc = next((p for p in candidates if p.is_file()), None)
    if fusesoc is None:
        found = shutil.which("fusesoc")
        if not found:
            raise RuntimeError("FuseSoC not found; activate its Python environment")
        fusesoc = Path(found)
    memory_image = build(simulation=arguments.target == "sim")
    output = ROOT / "build/fusesoc"
    output.mkdir(parents=True, exist_ok=True)
    log = ROOT / "build" / (arguments.target + ".log")
    env = os.environ.copy()
    env["PATH"] = str(fusesoc.parent) + os.pathsep + env.get("PATH", "")
    command = [
        str(fusesoc), "--cores-root=" + str(ibex), "--cores-root=" + str(ROOT),
        "run", "--build-root=" + str(output), "--target=" + arguments.target,
        "--setup", "--build",
    ]
    if arguments.target == "sim":
        command += ["--run"]
    command += ["local:secureboot:minimal_soc:0.1", "--MEM_FILE=" + str(memory_image)]
    print(f"Building {arguments.target}; full output: {log}", flush=True)
    with log.open("w") as stream:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
    lines = log.read_text(errors="replace").splitlines()
    if result.returncode:
        print("\n".join(lines[-100:]), file=sys.stderr)
        raise RuntimeError(f"Build failed; inspect {log}")
    if arguments.target == "sim":
        print("\n".join(lines[-20:]))
    else:
        bitstreams = sorted(output.rglob("*.bit"))
        if not bitstreams:
            raise RuntimeError("Vivado finished but no bitstream was found")
        print("Bitstream generated:")
        for bitstream in bitstreams:
            print(bitstream)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
