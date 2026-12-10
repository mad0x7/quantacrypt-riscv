# Behavioral XSim with explicit success-marker checks. Generate vectors first.
# Minimal MMCM/BUFG test models do not model analog lock or routed timing.
source [file join [file dirname [info script]] common.tcl]
set sim_root [file join $ntt_root build fpga_sim]
file mkdir $sim_root
ntt_write_text [file join $sim_root status.txt] RUNNING
proc ntt_simulate {} {
    global argv ntt_root ntt_sources sim_root
    set mode fpga
    if {[llength $argv] == 1} { set mode [lindex $argv 0] }
    if {[llength $argv] > 1 || $mode ni {fpga all}} { error "Usage: simulate.tcl fpga|all" }
    if {![file isfile [file join $ntt_root build vectors vector_count.svh]]} {
        error "Generate test vectors first: python tools/generate_vectors.py"
    }
    set tests {tb_ntt_uart_phy tb_ntt_uart_bridge tb_ntt_fpga_clock_reset}
    if {$mode eq "all"} { set tests [concat {tb_modmul tb_ntt_accelerator tb_mmio} $tests] }
    create_project ntt_fpga_sim [file join $sim_root project] -part xc7a100tcsg324-1 -force
    add_files -norecurse $ntt_sources
    set tb_sources {}
    foreach test $tests {
        set path [file join $ntt_root fpga tb "${test}.sv"]
        if {![file isfile $path]} { set path [file join $ntt_root tb "${test}.sv"] }
        if {![file isfile $path]} { error "Testbench missing: $test" }
        lappend tb_sources $path
    }
    # These behavioral modules are local simulation sources. No UNISIM library
    # binding is requested. They must never be added to the synthesis fileset.
    lappend tb_sources [file join $ntt_root fpga tb xilinx_clock_sim_models.sv]
    add_files -fileset sim_1 -norecurse $tb_sources
    set_property include_dirs [list [file join $ntt_root build vectors]] [get_filesets sim_1]
    set_property xsim.simulate.runtime all [get_filesets sim_1]
    foreach test $tests {
        set_property top $test [get_filesets sim_1]
        update_compile_order -fileset sim_1
        set work_dir [file join $sim_root project ntt_fpga_sim.sim sim_1 behav xsim]
        set vector_dir [file join $work_dir build vectors]
        file mkdir $vector_dir
        foreach vector [glob -directory [file join $ntt_root build vectors] *] {
            if {[file isfile $vector]} {
                file copy -force $vector [file join $vector_dir [file tail $vector]]
            }
        }
        # Remove only the two previous test's console logs, never directories,
        # so an old PASS cannot make a failed new simulation look successful.
        foreach name {simulate.log xsim.log} {
            set prior [file join $work_dir $name]
            if {[file isfile $prior]} { file delete $prior }
        }
        launch_simulation -simset sim_1 -mode behavioral
        close_sim
        set combined ""
        foreach name {simulate.log xsim.log} {
            set candidate [file join $work_dir $name]
            if {[file isfile $candidate]} {
                set channel [open $candidate r]
                append combined [read $channel] \n
                close $channel
            }
        }
        ntt_write_text [file join $sim_root "${test}.log"] $combined
        if {![string match "*PASS $test*" $combined] || [regexp -nocase {(^|\n)\s*(fatal:|error:|FAIL\y)} $combined]} {
            error "$test did not finish with a clean explicit PASS. Inspect [file join $sim_root ${test}.log]"
        }
        puts "NTT_SIM_PASS: $test"
    }
    ntt_write_text [file join $sim_root status.txt] PASS
}
if {[catch {ntt_simulate} message options]} {
    ntt_write_text [file join $sim_root status.txt] FAIL
    ntt_write_text [file join $sim_root failure.txt] "$message\n[dict get $options -errorinfo]"
    puts stderr "NTT_SIM_FAILED: $message"
    exit 1
}
exit 0
