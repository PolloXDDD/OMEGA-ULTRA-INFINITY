# Extra interface checks. Enumerate all sampler clock endpoints and drive ports.
set sc $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell
set tag $::env(CORNER)
set lib [dict get {tt typ_1p20V_25C ff fast_1p32V_m40C ss slow_1p08V_125C} $tag]
read_liberty $sc/lib/sg13g2_stdcell_${lib}.lib
read_db build/route.odb
read_sdc config/core.sdc
set_propagated_clock [all_clocks]
read_spef build/route.spef
report_parasitic_annotation -report_unannotated
# Bound the settled response separately from the original synthesis constraints.
set_load -min 0.014 [get_ports {bank_en[*]}]
set_load -max 0.045 [get_ports {bank_en[*]}]
set_input_delay -clock clk -max 100.0 [get_ports {sense_n[*]}]
set_input_transition -max 2.5 [get_ports {sense_n[*]}]
report_checks -from [get_ports {sense_n[*]}] -path_delay min -group_count 1000 -format json > build/${tag}_rx.json
report_checks -to [get_ports {bank_en[*] excite}] -path_delay min -group_count 22 -format json > build/${tag}_arm.json
report_checks -to [get_ports {bank_en[*] excite}] -path_delay max -group_count 22 -format json > build/${tag}_ready.json
report_checks -from [get_ports {sense_n[*]}] -path_delay max -group_count 1 -digits 5
exit
