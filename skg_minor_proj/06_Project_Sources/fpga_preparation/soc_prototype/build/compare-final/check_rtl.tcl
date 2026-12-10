set build_dir [file dirname [file normalize [info script]]]
set work_dir [file join $build_dir soc_synth local_quantacrypt_ntt_soc_0.1 synth-vivado]
set image [file join $build_dir program.mem]
if {![file isfile $image]} {error "Missing comparison firmware: $image"}

cd $work_dir
source [file join $work_dir local_quantacrypt_ntt_soc_0.1.tcl]
set_property verilog_define {SYNTHESIS=1 FPGA_XILINX=1} [get_filesets sources_1]
set_property generic [list "MEM_FILE=$image"] [get_filesets sources_1]
synth_design -rtl -name rtl_1 -top prototype_arty_top -part xc7a100tcsg324-1

set report [open [file join $build_dir rtl_analysis.rpt] w]
puts $report "Top: prototype_arty_top"
puts $report "Part: xc7a100tcsg324-1"
puts $report "Firmware: $image"
foreach instance {u_soc u_soc/u_ibex u_soc/u_ntt_bridge u_soc/u_ntt_bridge/u_mmio/u_core} {
  set cell [get_cells -quiet $instance]
  if {[llength $cell] != 1} {
    close $report
    error "Missing elaborated instance: $instance"
  }
  puts $report "$instance: [get_property REF_NAME $cell]"
}
puts $report "PASS: integrated RTL elaboration"
close $report
puts "PASS: integrated RTL elaboration"
