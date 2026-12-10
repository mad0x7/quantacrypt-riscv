set qc_scripts [file dirname [file normalize [info script]]]
set qc_inventory [file normalize [file join $qc_scripts .. build vivado]]
if {[get_property PART [current_project]] ne "xc7a100tcsg324-1"} {
  error "Create or open a Vivado RTL project for xc7a100tcsg324-1 first"
}
if {![file isfile [file join $qc_inventory sources.tcl]]} {
  error "Run make vivado-files from the QuantaCrypt project folder first"
}
source [file join $qc_inventory sources.tcl]

foreach source_file [concat $rtl [list $boot_mem]] {
  set path [file normalize [file join $qc_inventory $source_file]]
  if {![file isfile $path]} {error "Missing design source: $path"}
  add_files -fileset sources_1 -norecurse $path
}
foreach constraint $xdc {
  add_files -fileset constrs_1 -norecurse [file normalize [file join $qc_inventory $constraint]]
}
set reset_xdc [file join $qc_scripts reset_impl.xdc]
add_files -fileset constrs_1 -norecurse $reset_xdc
set_property USED_IN_SYNTHESIS false [get_files $reset_xdc]
set_property PROCESSING_ORDER LATE [get_files $reset_xdc]
set_property FILE_TYPE {Memory Initialization Files} [get_files [file normalize [file join $qc_inventory $boot_mem]]]
set design_sources [get_filesets sources_1]
set_property include_dirs [lmap path $includes {file normalize [file join $qc_inventory $path]}] $design_sources
set_property verilog_define {SYNTHESIS FPGA_XILINX} $design_sources
set_property top secure_arty_top $design_sources
update_compile_order -fileset sources_1
puts "QuantaCrypt sources added. Top: secure_arty_top (Ibex + NTT + secure boot)"
