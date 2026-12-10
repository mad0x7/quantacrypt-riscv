.PHONY: firmware simulate bitstream

firmware:
	python3 tools/build_firmware.py

simulate:
	python3 tools/build_soc.py sim

bitstream:
	python3 tools/build_soc.py synth
