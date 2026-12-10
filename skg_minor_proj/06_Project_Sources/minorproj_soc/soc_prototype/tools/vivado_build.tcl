# Non-project implementation after FuseSoC resolves and exports dependencies.
# Usage: vivado -mode batch -source vivado_build.tcl -tclargs sources.tcl reports
if {[llength $argv] != 2} { error "Expected source inventory and report directory" }
set inventory [lindex $argv 0]
set reports [lindex $argv 1]
file mkdir $reports
# Preserve an earlier bitstream under a non-.bit suffix before a new attempt.
# A failed run must not leave the previous image looking like its new output.
set bitstream [file join $reports prototype_arty_top.bit]
if {[file isfile $bitstream]} {
  file rename $bitstream "${bitstream}.[clock clicks].previous"
}
set stream [open [file join $reports status.txt] w];puts $stream RUNNING;close $stream
set stream [open [file join $reports vivado_version.txt] w];puts $stream [version];close $stream
source $inventory
synth_design -top prototype_arty_top -part xc7a100tcsg324-1 \
  -flatten_hierarchy rebuilt -directive AreaOptimized_medium -control_set_opt_threshold 1
# Validation belongs in ordinary Tcl, after mapped pins exist.
set lock_pin [get_pins -hier -filter {NAME =~ *u_mmcm/LOCKED}]
set reset_cells [get_cells -hier -filter {NAME =~ *rst_sync_reg*}]
if {[llength $lock_pin] != 1 || [llength $reset_cells] != 3} {
  error "Expected one MMCM LOCKED output and three reset synchronization cells"
}
# LOCKED is a combinational MMCM output, so -through is the relevant selector.
# Limit the exception to the synchronization cells, preserving internal reset timing.
set_false_path -through $lock_pin -to $reset_cells
set clock_pin [get_pins -hier -filter {NAME =~ *u_clock_buf/O}]
set fabric_clock [get_clocks -of_objects $clock_pin]
if {[llength $fabric_clock] != 1 || abs([get_property PERIOD $fabric_clock]-40.0)>0.001} {
  error "Expected 25 MHz fabric clock"
}
write_checkpoint -force [file join $reports synthesized.dcp]
report_utilization -hierarchical -file [file join $reports synthesis_utilization.rpt]
report_ram_utilization -file [file join $reports memory.rpt]
opt_design
place_design
phys_opt_design
route_design
write_checkpoint -force [file join $reports routed.dcp]
report_utilization -hierarchical -file [file join $reports routed_utilization.rpt]
report_timing_summary -delay_type min_max -report_unconstrained -check_timing_verbose \
  -file [file join $reports timing.rpt]
report_drc -file [file join $reports drc.rpt]
report_methodology -file [file join $reports methodology.rpt]
report_route_status -file [file join $reports route_status.rpt]
report_clocks -file [file join $reports clocks.rpt]
report_exceptions -file [file join $reports exceptions.rpt]
set coverage [check_timing -override_defaults {no_clock unconstrained_internal_endpoints} -return_string]
set stream [open [file join $reports timing_coverage.rpt] w];puts $stream $coverage;close $stream
foreach check {no_clock unconstrained_internal_endpoints} {
  set pattern [format {checking\s+%s\s+\(([0-9]+)\)} $check]
  if {![regexp -nocase $pattern $coverage ignored count] || $count != 0} {
    error "Internal timing coverage failed: $check"
  }
}
foreach delay {max min} {
  set paths [get_timing_paths -delay_type $delay -max_paths 1 -no_report_unconstrained]
  if {[llength $paths] != 1 || [get_property SLACK $paths] < 0} {error "$delay timing failed"}
}
set stream [open [file join $reports timing.rpt] r];set timing [read $stream];close $stream
if {![string match {*All user specified timing constraints are met.*} $timing]} {error "Timing constraints failed"}
# Mandatory bitstream DRC remains enabled. No rule severities are lowered.
write_bitstream -force $bitstream
if {![file isfile $bitstream]} {error "Missing generated bitstream"}
set stream [open [file join $reports status.txt] w];puts $stream BITSTREAM_READY;close $stream
puts "PROTOTYPE_BITSTREAM_READY: $bitstream"
