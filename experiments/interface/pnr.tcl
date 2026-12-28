# OpenROAD hardens a digital block. Its east edge is an internal interface.
set pdk $::env(PDK_ROOT)/ihp-sg13g2
set sc $pdk/libs.ref/sg13g2_stdcell
set phase [lindex $::argv 0]
if {[info exists ::env(PHASE)]} {set phase $::env(PHASE)}
if {$phase==""} {set phase place}
read_liberty $sc/lib/sg13g2_stdcell_typ_1p20V_25C.lib
if {$phase=="place"} {
    read_lef -tech $sc/lef/sg13g2_tech.lef
    read_lef -library $sc/lef/sg13g2_stdcell.lef
    read_verilog build/protected.v
    link_design omega_core
    initialize_floorplan -die_area {0 0 762.24 710.64} -core_area {2.88 3.78 759.36 706.86} -site CoreSite
    foreach m {Metal1 Metal2 Metal3 Metal4 Metal5} {
        make_tracks $m -x_pitch 0.48 -y_pitch 0.42 -x_offset 0.48 -y_offset 0.42
    }
    make_tracks TopMetal1 -x_pitch 3.28 -y_pitch 3.28 -x_offset 1.64 -y_offset 1.64
    make_tracks TopMetal2 -x_pitch 4 -y_pitch 4 -x_offset 2 -y_offset 2
    source build/pins.tcl
    add_global_connection -net VDPWR -pin_pattern {^VDD$} -power
    add_global_connection -net VGND -pin_pattern {^VSS$} -ground
    global_connect
    set_voltage_domain -name CORE -power VDPWR -ground VGND
    define_pdn_grid -name rails -voltage_domains CORE -pins {TopMetal1} -starts_with POWER
    add_pdn_stripe -grid rails -layer Metal1 -width 0.44 -followpins
    add_pdn_stripe -grid rails -layer TopMetal1 -width 2.2 -pitch 49.92 -spacing 4.04 -offset 10.56
    add_pdn_stripe -grid rails -layer Metal5 -width 1.2 -pitch 113.4 -spacing 2.58 -offset 13.23
    add_pdn_connect -grid rails -layers {Metal1 TopMetal1}
    add_pdn_connect -grid rails -layers {Metal5 TopMetal1}
    pdngen -failed_via_report build/via_fails.rpt
    write_def build/initial.def
    write_db build/initial.odb
} else {
    set prev [dict get {cts place route cts extract route} $phase]
    read_db build/$prev.odb
}
read_sdc config/core.sdc
set_dont_use {sg13g2_lgcp_1 sg13g2_sighold sg13g2_slgcp_1 sg13g2_sdfbbp_1 sg13g2_dfrbp_2}
set_wire_rc -signal -layer Metal3
set_wire_rc -clock -layer Metal4
set_routing_layers -signal Metal2-Metal5 -clock Metal2-Metal5
set_global_routing_layer_adjustment Metal2-Metal5 0.10
if {$phase=="place"} {
    set_max_fanout 7 [current_design]
    global_placement -density 0.82 -routability_driven -disable_timing_driven -pad_left 1 -pad_right 0
    estimate_parasitics -placement
    repair_design -cap_margin 10 -slew_margin 10 -max_wire_length 600
    set_placement_padding -global -left 1 -right 0
    detailed_placement
    check_placement -verbose
    global_connect
    report_design_area
    write_db build/place.odb
    write_def build/place.def
} elseif {$phase=="cts"} {
    source phys/protect.tcl
    omega_input_protection detach
    repair_clock_inverters
    clock_tree_synthesis -buf_list {sg13g2_buf_4 sg13g2_buf_8 sg13g2_buf_16} -root_buf sg13g2_buf_16 -distance_between_buffers 125 -sink_clustering_enable -sink_clustering_size 16 -sink_clustering_max_diameter 65
    omega_input_protection reattach
    set_propagated_clock [all_clocks]
    detailed_placement
    estimate_parasitics -placement
    repair_timing -hold -hold_margin 0.13 -max_buffer_percent 25
    detailed_placement
    check_placement
    global_connect
    report_cts
    report_design_area
    write_db build/cts.odb
    write_def build/cts.def
} elseif {$phase=="route"} {
    set_propagated_clock [all_clocks]
    global_route -guide_file build/core.guide -congestion_iterations 60 -congestion_report_file build/congestion.rpt -verbose
    estimate_parasitics -global_routing
    # External ports have explicit antenna diodes. Check the complete macro with the PDK antenna deck.
    global_connect
    check_placement
    write_db build/grt.odb
    write_def build/grt.def
    detailed_route -output_drc build/drt.rpt -output_maze build/maze.log -drc_report_iter_step 1 -droute_end_iter 64 -verbose 1
    check_antennas -report_file build/antennas.rpt
    write_db build/drt.odb
    filler_placement {sg13g2_fill_8 sg13g2_fill_4 sg13g2_fill_2 sg13g2_fill_1}
    global_connect
    check_placement
    write_db build/route.odb
    write_def build/route.def
    write_verilog -remove_cells {sg13g2_fill_8 sg13g2_fill_4 sg13g2_fill_2 sg13g2_fill_1 sg13g2_antennanp} build/route.v
    write_cdl -masters "$sc/cdl/sg13g2_stdcell.cdl" build/route.cdl
} elseif {$phase=="extract"} {
    define_process_corner -ext_model_index 0 X
    extract_parasitics -ext_model_file $pdk/libs.tech/librelane/openrcx/IHP_rcx_patterns.rules
    write_spef build/route.spef
}
exit
