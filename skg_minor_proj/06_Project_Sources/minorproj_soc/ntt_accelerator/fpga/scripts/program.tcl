# Volatile JTAG configuration only. This script never creates/programs cfgmem.
# Arguments: build_directory, optional exact target name, optional device name.
source [file join [file dirname [info script]] common.tcl]
proc ntt_read_text {path} {
    set channel [open $path r]
    set value [string trim [read $channel]]
    close $channel
    return $value
}
proc ntt_program {} {
    global argv ntt_root ntt_part
    if {[llength $argv] > 3} { error "Usage: program.tcl build_directory ?target_name? ?device_name?" }
    set run_dir ""
    set target_name ""
    set device_name ""
    if {[llength $argv] >= 1} { set run_dir [lindex $argv 0] }
    if {[llength $argv] >= 2} { set target_name [lindex $argv 1] }
    if {[llength $argv] >= 3} { set device_name [lindex $argv 2] }
    if {$target_name eq "__AUTO__"} { set target_name "" }
    if {$device_name eq "__AUTO__"} { set device_name "" }
    if {$run_dir eq ""} { set run_dir [ntt_read_text [file join $ntt_root build fpga latest_attempt.txt]] }
    if {[ntt_read_text [file join $run_dir status.txt]] ne "BITSTREAM_READY"} {
        error "Selected build is not BITSTREAM_READY: $run_dir. Run a successful full build first."
    }
    if {[ntt_read_text [file join $run_dir part.txt]] ne $ntt_part} { error "Selected build has the wrong FPGA part." }
    set bitstream [file join $run_dir ntt_fpga_top.bit]
    if {![file isfile $bitstream]} { error "Bitstream missing: $bitstream" }

    open_hw_manager
    connect_hw_server
    set targets [get_hw_targets]
    if {$target_name ne ""} {
        set selected {}
        foreach target $targets { if {[get_property NAME $target] eq $target_name} { lappend selected $target } }
        set targets $selected
    }
    if {[llength $targets] != 1} {
        error "Expected one JTAG target; found [llength $targets]. Disconnect extra boards or specify an exact -Target from Hardware Manager."
    }
    current_hw_target [lindex $targets 0]
    open_hw_target
    set devices [get_hw_devices]
    if {$device_name ne ""} {
        set selected {}
        foreach device $devices { if {[get_property NAME $device] eq $device_name} { lappend selected $device } }
        set devices $selected
    }
    if {[llength $devices] != 1} {
        error "Expected one FPGA device; found [llength $devices]. Specify an exact -Device only after inspecting Hardware Manager."
    }
    set device [lindex $devices 0]
    set actual [string tolower [get_property PART $device]]
    # JTAG identifies device density, not package/speed grade. Those are
    # verified against the board and fixed in build.tcl's synthesis part.
    if {$actual ni {xc7a100t xc7a100tcsg324-1}} {
        error "Wrong JTAG device '$actual'; expected xc7a100t for Arty A7-100T."
    }
    current_hw_device $device
    refresh_hw_device $device
    set_property PROGRAM.FILE $bitstream $device
    puts "Programming volatile FPGA configuration: $device <- $bitstream"
    program_hw_devices $device
    refresh_hw_device $device
    close_hw_target
    disconnect_hw_server
    close_hw_manager
    puts "NTT_JTAG_PROGRAMMED: $bitstream"
}
if {[catch {ntt_program} message]} {
    puts stderr "NTT_PROGRAM_FAILED: $message"
    catch {close_hw_target}
    catch {disconnect_hw_server}
    catch {close_hw_manager}
    exit 1
}
exit 0
