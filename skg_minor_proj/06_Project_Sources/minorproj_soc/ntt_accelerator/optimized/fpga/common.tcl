# Common paths and source inventory; safe to source from any working directory.
# Taking parent directories preserves the supplied path even on redirected
# Windows Desktop folders; no assumption about the caller's working directory.
set ntt_root [file dirname [file dirname [file dirname [info script]]]]
if {[file pathtype $ntt_root] ne "absolute"} { set ntt_root [file join [pwd] $ntt_root] }
set ntt_part xc7a100tcsg324-1
set ntt_top ntt_fpga_top
set ntt_sources {}
set source_list [open [file join $ntt_root rtl files.f] r]
foreach line [split [read $source_list] \n] {
    set line [string trim $line]
    if {$line ne "" && ![string match {#*} $line]} {
        if {$line eq "rtl/ntt_accelerator.sv"} {set line "optimized/rtl/ntt_accelerator.sv"}
        lappend ntt_sources [file join $ntt_root $line]
    }
}
close $source_list
foreach name {ntt_uart_rx.sv ntt_uart_tx.sv ntt_uart_bridge.sv ntt_fpga_clock_reset.sv ntt_fpga_top.sv} {
    lappend ntt_sources [file join $ntt_root fpga rtl $name]
}
set ntt_xdc [file join $ntt_root optimized fpga arty_a7_100t.xdc]

proc ntt_write_text {path value} {
    set channel [open $path w]
    puts $channel $value
    close $channel
}
proc ntt_check_sources {} {
    global ntt_sources ntt_xdc ntt_part
    foreach path [concat $ntt_sources [list $ntt_xdc]] {
        if {![file isfile $path]} { error "Required source is missing: $path" }
    }
    if {[llength [get_parts -quiet $ntt_part]] != 1} {
        error "Part $ntt_part is unavailable. Add Artix-7 device support using the Vivado installer."
    }
}
