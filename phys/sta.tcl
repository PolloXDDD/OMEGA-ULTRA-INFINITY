# Core timing analysed at 3 standard-cell corners, same nominal OpenRCX wire RC.
set sc $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell
set tag $::env(CORNER)
set lib [dict get {tt typ_1p20V_25C ff fast_1p32V_m40C ss slow_1p08V_125C} $tag]
read_liberty $sc/lib/sg13g2_stdcell_${lib}.lib
if {[info exists ::env(ESTIMATE)]} {
    read_db build/grt.odb
} else {
    read_db build/route.odb
}
read_sdc config/core.sdc
set_propagated_clock [all_clocks]
if {[info exists ::env(ESTIMATE)]} {
    set_wire_rc -clock -layer Metal4
    set_wire_rc -signal -layer Metal3
    estimate_parasitics -placement
} else {
    read_spef build/route.spef
    report_parasitic_annotation
}
puts "CHECKS ON DIGITAL PARTITION $tag"
check_setup -verbose
report_clock_skew -setup -digits 4
report_clock_skew -hold -digits 4
report_checks -path_delay min_max -group_count 3 -fields {capacitance slew input_pin net} -digits 4
report_checks -path_delay max -from [get_ports {sense_n[*]}] -digits 4
report_checks -path_delay min_max -to [get_ports {bank_en[*] excite}] -digits 4
report_worst_slack -max -digits 5
report_worst_slack -min -digits 5
report_tns -digits 5
report_check_types -violators -max_slew -max_fanout -max_capacitance -min_period -min_pulse_width -digits 5
report_design_area
if {$tag=="tt" && ![info exists ::env(ESTIMATE)]} {
    check_power_grid -net VDPWR -error_file build/vdd.err
    check_power_grid -net VGND -error_file build/vss.err
}
exit
