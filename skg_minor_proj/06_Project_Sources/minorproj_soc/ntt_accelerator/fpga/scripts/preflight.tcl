source [file join [file dirname [info script]] common.tcl]
if {[catch {ntt_check_sources} message]} {
    puts stderr "NTT_PREFLIGHT_FAILED: $message"
    exit 1
}
puts "Vivado: [version -short]"
puts "Part available: $ntt_part"
puts "Sources present: [llength $ntt_sources] RTL files and board XDC"
puts "NTT_PREFLIGHT_PASS (no synthesis, simulation, timing, or board programming performed)"
exit 0
