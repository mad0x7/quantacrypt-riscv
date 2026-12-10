if {[llength $argv] != 2} {error "Usage: pass the routed .bit and matching flash-slot.bin"}
lassign $argv bit_file slot_file
set bit_file [file normalize $bit_file]
set slot_file [file normalize $slot_file]
if {![file isfile $bit_file] || ![file isfile $slot_file]} {error "Missing input file"}
write_cfgmem -force -format mcs -size 16 -interface SPIx1 \
    -loadbit [list up 0x000000 $bit_file] -loaddata [list up 0x800000 $slot_file] \
    -file quantacrypt_flash.mcs
