# vivado -mode batch -source build.tcl -tclargs full|synth|project
source [file join [file dirname [info script]] common.tcl]
set mode full
if {[llength $argv] > 1} { error "Usage: build.tcl full|synth|project" }
if {[llength $argv] == 1} { set mode [lindex $argv 0] }
if {$mode ni {full synth project}} { error "Unknown build mode: $mode" }

# Each attempt gets its own directory. A failed new build cannot accidentally
# cause program.ps1 to select a bitstream left over from an earlier attempt.
set output_root [file join $ntt_root optimized build fpga]
set run_dir [file join $output_root "[clock format [clock seconds] -gmt 1 -format %Y%m%dT%H%M%SZ]-[pid]"]
file mkdir $run_dir
ntt_write_text [file join $output_root latest_attempt.txt] $run_dir
ntt_write_text [file join $run_dir status.txt] RUNNING
ntt_write_text [file join $run_dir part.txt] $ntt_part
ntt_write_text [file join $run_dir vivado_version.txt] [version]

proc ntt_check_internal_timing {run_dir} {
    set checks {no_clock unconstrained_internal_endpoints}
    set report [check_timing -override_defaults $checks -return_string]
    ntt_write_text [file join $run_dir internal_timing_coverage.rpt] $report
    foreach name $checks {
        set pattern [format {checking\s+%s\s+\(([0-9]+)\)} $name]
        if {![regexp -nocase $pattern $report ignored count]} {
            error "Could not read $name result from check_timing; review internal_timing_coverage.rpt."
        }
        if {$count != 0} { error "$name reported $count problem(s); refusing bitstream." }
    }
}

proc ntt_build {} {
    global ntt_root ntt_part ntt_top ntt_sources ntt_xdc run_dir mode
    ntt_check_sources
    create_project ntt_arty_a7_100t [file join $run_dir project] -part $ntt_part
    set_property target_language Verilog [current_project]
    add_files -norecurse $ntt_sources
    add_files -fileset constrs_1 -norecurse $ntt_xdc
    set_property top $ntt_top [current_fileset]
    update_compile_order -fileset sources_1
    ntt_write_text [file join $run_dir sources.txt] [join [concat $ntt_sources [list $ntt_xdc]] \n]
    if {$mode eq "project"} {
        ntt_write_text [file join $run_dir status.txt] PROJECT_READY
        puts "NTT_PROJECT_READY: [file join $run_dir project ntt_arty_a7_100t.xpr]"
        return
    }
    synth_design -top $ntt_top -part $ntt_part -flatten_hierarchy rebuilt -directive AreaOptimized_medium -control_set_opt_threshold 1
    set rx_pin [get_pins -hier -filter {NAME =~ */rx_meta_q_reg/D}]
    set reset_cells [get_cells -hier -filter {NAME =~ */release_q_reg*}]
    set lock_pin [get_pins -hier -filter {NAME =~ */u_mmcm/LOCKED}]
    if {[llength $rx_pin] != 1 || [llength $reset_cells] != 3 || [llength $lock_pin] != 1} {
        error "Expected UART first-stage pin, three reset cells, one LOCKED pin"
    }
    set_false_path -from [get_ports uart_rx_i] -to $rx_pin
    set_false_path -through $lock_pin -to $reset_cells
    report_ram_utilization -file [file join $run_dir memory.rpt]
    set fabric_pin [get_pins -hier -filter {NAME =~ */u_clock_buf/O}]
    if {[llength $fabric_pin] != 1} { error "Expected exactly one fabric BUFG output pin." }
    set fabric_clocks [get_clocks -of_objects $fabric_pin]
    if {[llength $fabric_clocks] != 1} { error "Expected one generated clock at the fabric BUFG output." }
    set fabric_period [get_property PERIOD [lindex $fabric_clocks 0]]
    if {![string is double -strict $fabric_period] || abs($fabric_period - 40.0) > 0.001} {
        error "Expected 40 ns / 25 MHz fabric clock, got period '$fabric_period'."
    }
    ntt_write_text [file join $run_dir fabric_clock_period_ns.txt] $fabric_period
    write_checkpoint -force [file join $run_dir synthesized.dcp]
    report_utilization -hierarchical -file [file join $run_dir synthesis_utilization.rpt]
    report_timing_summary -delay_type min_max -report_unconstrained -file [file join $run_dir synthesis_timing.rpt]
    if {$mode eq "synth"} {
        ntt_write_text [file join $run_dir status.txt] SYNTHESIS_ONLY
        puts "NTT_SYNTHESIS_ONLY: $run_dir (no routed timing result or bitstream)"
        return
    }
    opt_design
    place_design
    phys_opt_design
    route_design
    write_checkpoint -force [file join $run_dir routed.dcp]
    report_route_status -file [file join $run_dir route_status.rpt]
    report_utilization -hierarchical -file [file join $run_dir utilization.rpt]
    report_clocks -file [file join $run_dir clocks.rpt]
    report_clock_interaction -file [file join $run_dir clock_interaction.rpt]
    report_cdc -file [file join $run_dir cdc.rpt]
    report_exceptions -file [file join $run_dir exceptions.rpt]
    report_timing_summary -delay_type min_max -report_unconstrained -check_timing_verbose -file [file join $run_dir timing_summary.rpt]
    report_drc -file [file join $run_dir drc.rpt]
    report_methodology -file [file join $run_dir methodology.rpt]
    ntt_check_internal_timing $run_dir

    # Check both setup/recovery and hold/removal. Empty/nonnumeric results fail.
    foreach delay {max min} {
        set paths [get_timing_paths -delay_type $delay -max_paths 1 -no_report_unconstrained]
        if {[llength $paths] == 0} { error "No constrained $delay timing path was reported." }
        set slack [get_property SLACK [lindex $paths 0]]
        if {![string is double -strict $slack] || $slack < 0.0} {
            error "$delay timing failed (worst slack $slack ns). See timing_summary.rpt."
        }
        ntt_write_text [file join $run_dir "${delay}_slack_ns.txt"] $slack
    }
    # Do not lower UCIO/NSTD or any other rule's severity. Vivado's bitstream
    # writer runs mandatory DRCs and fails for errors/critical violations.
    # Pulse-width violations are checked in the summary, independent of WNS/WHS.
    set timing_file [open [file join $run_dir timing_summary.rpt] r]
    set timing_text [read $timing_file]
    close $timing_file
    if {![string match {*All user specified timing constraints are met.*} $timing_text]} {
        error "Timing summary does not confirm all constraints met (includes pulse width)."
    }
    write_bitstream -force [file join $run_dir ntt_fpga_top.bit]
    if {![file isfile [file join $run_dir ntt_fpga_top.bit]]} {
        error "Vivado did not create the expected bitstream."
    }
    ntt_write_text [file join $run_dir status.txt] BITSTREAM_READY
    puts "NTT_BITSTREAM_READY: [file join $run_dir ntt_fpga_top.bit]"
}
if {[catch {ntt_build} message options]} {
    ntt_write_text [file join $run_dir status.txt] FAILED
    ntt_write_text [file join $run_dir failure.txt] "$message\n[dict get $options -errorinfo]"
    puts stderr "NTT_BUILD_FAILED: $message\nArtifacts: $run_dir"
    exit 1
}
exit 0
