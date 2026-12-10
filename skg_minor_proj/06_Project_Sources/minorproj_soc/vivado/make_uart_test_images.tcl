set project_dir [file dirname [file dirname [file normalize [info script]]]]
set firmware_dir [file join $project_dir build firmware]
set bit_file [file join [get_property DIRECTORY [get_runs impl_1]] secure_arty_top.bit]
set rom_file [file join $firmware_dir boot.mem]
set images {
    flash-slot.bin quantacrypt_flash_trace.mcs
    flash/digest.bin quantacrypt_bad_digest_trace.mcs
    flash/rollback.bin quantacrypt_rollback_trace.mcs
}

foreach input [list $bit_file $rom_file] {
    if {![file isfile $input]} {error "Missing input: $input"}
}
if {[file mtime $bit_file] < [file mtime $rom_file]} {
    error "The bitstream predates boot.mem. Rerun synthesis, implementation and bitstream generation."
}
foreach {slot output} $images {
    set slot_file [file join $firmware_dir $slot]
    if {![file isfile $slot_file]} {error "Missing firmware fixture: $slot_file"}
}
foreach {slot output} $images {
    write_cfgmem -force -format mcs -size 16 -interface SPIx1 \
        -loadbit [list up 0x000000 $bit_file] \
        -loaddata [list up 0x800000 [file join $firmware_dir $slot]] \
        -file [file join $project_dir $output]
}
