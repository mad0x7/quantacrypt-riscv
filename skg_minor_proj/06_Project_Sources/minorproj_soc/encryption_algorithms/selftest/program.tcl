if {[llength $argv] != 2} { error "Usage: program.tcl bitstream Digilent-cable-serial" }
lassign $argv bitstream serial
if {![regexp {^[a-zA-Z0-9]+$} $serial] || ![file isfile $bitstream]} {
    error "A Digilent cable serial and a valid bitstream file are required"
}
open_hw_manager
connect_hw_server
set targets [get_hw_targets -quiet */Digilent/$serial]
if {[llength $targets] != 1} { error "Expected one Digilent JTAG target with serial $serial" }
set target [lindex $targets 0]
current_hw_target $target
open_hw_target
set devices [get_hw_devices -quiet]
if {[llength $devices] != 1} { error "Expected one FPGA on the selected JTAG target" }
set device [lindex $devices 0]
set part [string tolower [get_property PART $device]]
if {$part ni {xc7a100t xc7a100tcsg324-1}} { error "Wrong FPGA part: $part" }
current_hw_device $device
set_property PROGRAM.FILE $bitstream $device
program_hw_devices $device
puts "JTAG_PROGRAMMED: $target $part $bitstream"
close_hw_target
disconnect_hw_server
close_hw_manager
