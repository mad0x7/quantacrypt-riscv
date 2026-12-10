lassign $argv project bitstream reports
source $project
file mkdir $reports
launch_runs impl_1 -to_step route_design -jobs 4
wait_on_run impl_1
if {![string match "route_design Complete*" [get_property STATUS [get_runs impl_1]]]} {
    error "Standalone design did not finish routing"
}
open_run impl_1
report_utilization -file [file join $reports utilization.rpt]
report_timing_summary -delay_type min_max -report_unconstrained -file [file join $reports timing.rpt]
report_drc -file [file join $reports drc.rpt]
set clocks [get_clocks -of_objects [get_pins u_clock_buf/O]]
if {[llength $clocks] != 1 || abs([get_property PERIOD $clocks] - 20.0) > 0.001} {
    error "Expected the minimal SoC's 50 MHz clock"
}
foreach delay {max min} {
    set paths [get_timing_paths -delay_type $delay -max_paths 1 -no_report_unconstrained]
    if {[llength $paths] != 1 || [get_property SLACK $paths] < 0} {
        error "Standalone design failed $delay timing"
    }
    puts "TIMING $delay slack: [get_property SLACK $paths] ns"
}
write_bitstream -force $bitstream
