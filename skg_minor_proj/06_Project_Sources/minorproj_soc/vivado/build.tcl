file mkdir reports
set status [open reports/status.txt w]; puts $status RUNNING; close $status
set bitstream [file normalize reports/secure_arty_top.bit]
if {[file exists $bitstream]} {file rename $bitstream "$bitstream.[clock clicks].previous"}
open_project project/minorproj_soc.xpr
launch_runs synth_1 -jobs 4
wait_on_run synth_1
if {![string match {*Complete*} [get_property STATUS [get_runs synth_1]]]} {error "Synthesis failed"}
open_run synth_1
report_utilization -hierarchical -file reports/synthesis_utilization.rpt
report_ram_utilization -file reports/memory.rpt
close_design
launch_runs impl_1 -to_step route_design -jobs 4
wait_on_run impl_1
if {![string match {*Complete*} [get_property STATUS [get_runs impl_1]]]} {error "Routing failed"}
open_run impl_1
report_utilization -hierarchical -file reports/routed_utilization.rpt
report_timing_summary -delay_type min_max -report_unconstrained -check_timing_verbose -file reports/timing.rpt
report_clocks -file reports/clocks.rpt
report_drc -file reports/drc.rpt
report_route_status -file reports/route_status.rpt
set clock_pins [get_pins -hier -filter {NAME =~ *u_clock_buf/O}]
set fabric_clocks [get_clocks -of_objects $clock_pins]
if {[llength $fabric_clocks] != 1 || abs([get_property PERIOD $fabric_clocks] - 40.0) > 0.001} {
  error "Expected the 25 MHz fabric clock"
}
set coverage [check_timing -override_defaults {no_clock unconstrained_internal_endpoints} -return_string]
set output [open reports/timing_coverage.rpt w]; puts $output $coverage; close $output
foreach check {no_clock unconstrained_internal_endpoints} {
  set pattern [format {checking\s+%s\s+\(([0-9]+)\)} $check]
  if {![regexp -nocase $pattern $coverage match count] || $count != 0} {error "Timing coverage: $check"}
}
foreach delay {max min} {
  set paths [get_timing_paths -delay_type $delay -max_paths 1 -no_report_unconstrained]
  if {[llength $paths] != 1 || [get_property SLACK $paths] < 0} {error "Failed $delay timing"}
}
write_bitstream -force $bitstream
set status [open reports/status.txt w]; puts $status BITSTREAM_READY; close $status
