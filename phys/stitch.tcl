# Add real supply conductors to OpenDB before extracting the signal RC network.
read_db build/before/route.odb
set b [ord::get_db_block]
set tech [ord::get_db_tech]
set layer [$tech findLayer Metal2]
set cut [$tech findVia Via1_XY]
foreach n {VDPWR VGND} {
    set wire($n) [odb::dbSWire_create [$b findNet $n] ROUTED]
}
set f [open build/bridges.tsv r]
while {[gets $f row] >= 0} {
    lassign $row n x lo hi
    odb::dbSBox_create $wire($n) $layer [expr {$x-130}] [expr {$lo-150}] [expr {$x+130}] [expr {$hi+150}] STRIPE
    for {set y $lo} {$y <= $hi} {incr y 7560} {
        odb::dbSBox_create $wire($n) $cut $x $y STRIPE
    }
}
close $f
write_db build/route.odb
write_def build/route.def
write_verilog -remove_cells {sg13g2_fill_8 sg13g2_fill_4 sg13g2_fill_2 sg13g2_fill_1 sg13g2_antennanp} build/route.v
exit
