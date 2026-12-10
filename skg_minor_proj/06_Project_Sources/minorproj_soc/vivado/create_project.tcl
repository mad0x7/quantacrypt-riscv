set script_dir [file dirname [file normalize [info script]]]
create_project -force minorproj_soc project -part xc7a100tcsg324-1
set_property target_language Verilog [current_project]
source [file join $script_dir add_sources.tcl]
puts "GUI_PROJECT: [file normalize project/minorproj_soc.xpr]"
