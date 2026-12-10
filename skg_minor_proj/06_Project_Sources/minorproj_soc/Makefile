PYTHON ?= python3
HOST_CC ?= gcc
IVERILOG ?= iverilog
VVP ?= vvp
FUSESOC ?= fusesoc
export FUSESOC

CRYPTO := encryption_algorithms
ALG_C := $(wildcard $(CRYPTO)/*/src/*.c) $(CRYPTO)/vendor/p256-m/p256-m.c
FW_SRC := $(ALG_C) $(wildcard $(CRYPTO)/include/*.h) $(wildcard software/boot/* software/payload/*) \
          $(wildcard soc_prototype/sw/* soc_prototype/tools/common.py) \
          $(shell find mldsa44_ibex -type f \( -name '*.c' -o -name '*.h' \))

.PHONY: setup build sim test test-crypto test-ntt test-guard test-baseline vivado-files vivado-project bitstream
.PHONY: crypto-firmware crypto-sim crypto-bitstream crypto-board

setup:
	$(PYTHON) -m venv .venv
	.venv/bin/python -m pip install -r requirements.txt

build: build/firmware/.stamp

build/firmware/.stamp: tools/build_secure.py $(FW_SRC)
	mkdir -p build/firmware
	bash -o pipefail -c '$(PYTHON) tools/build_secure.py 2>&1 | tee build/firmware/build.log'
	touch $@

sim: build
	$(PYTHON) tools/build_rtl.py sim

test: test-crypto test-guard test-ntt test-baseline sim

test-crypto:
	mkdir -p build/host
	$(HOST_CC) -std=c11 -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections -fPIC -shared -Wl,--gc-sections,--version-script=$(CRYPTO)/tests/api.map -I$(CRYPTO)/include -I$(CRYPTO)/vendor/p256-m $(ALG_C) -o build/host/crypto.so
	PYTHONPATH=$(CRYPTO)/sha256/python $(PYTHON) $(CRYPTO)/tests/test_crypto.py

crypto-firmware:
	$(PYTHON) tools/build_crypto_selftest.py firmware

crypto-sim: crypto-firmware
	$(PYTHON) tools/build_crypto_selftest.py sim

crypto-bitstream: crypto-firmware
	$(PYTHON) tools/build_crypto_selftest.py bitstream

crypto-board:
	$(PYTHON) tools/verify_crypto_uart.py "$(PORT)" --program "$(CABLE)"

test-ntt:
	$(PYTHON) ntt_accelerator/optimized/tools/run_tests.py --iverilog "$(IVERILOG)" --vvp "$(VVP)"

test-guard:
	mkdir -p build/guard
	$(IVERILOG) -g2012 -s tb_boot_guard -o build/guard/tb soc_prototype/rtl/boot_guard.sv simulation/tb_boot_guard.sv
	$(VVP) build/guard/tb

test-baseline:
	$(PYTHON) soc_prototype/tools/test_bridge.py
	$(PYTHON) soc_prototype/tools/build_firmware.py compare
	$(PYTHON) soc_prototype/tools/build_soc.py sim compare

vivado-files: build
	$(PYTHON) tools/build_rtl.py vivado

vivado-project: vivado-files
	cd build/vivado && vivado -mode batch -source ../../vivado/create_project.tcl

bitstream: vivado-project
	cd build/vivado && vivado -mode batch -source ../../vivado/build.tcl
