# The resizer and CTS can insert buffers between an input and its antenna
# diode. Preserve the placement, then reconnect to the actual port net.
proc omega_input_protection {mode} {
    set block [ord::get_db_block]
    set names {ena rst_n clk}
    foreach bus {ui_in uio_in} {
        for {set i 0} {$i<8} {incr i} {lappend names [format {%s[%d]} $bus $i]}
    }
    set k 0
    foreach name $names {
        set inst [$block findInst input_protection_$k]
        set iterm [$inst findITerm A]
        set newnet [[$block findBTerm $name] getNet]
        if {$mode=="detach"} {
            $iterm disconnect
        } else {
            if {[$iterm getNet]!="NULL"} {$iterm disconnect}
            $iterm connect $newnet
        }
        incr k
    }
}
