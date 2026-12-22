yosys -import
set lib $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib
read_liberty -lib -ignore_miss_func $lib
read_verilog -sv rtl/omega_core.v
hierarchy -check -top omega_core
synth -top omega_core -noabc -flatten
dfflibmap -liberty $lib
abc -D 5000 -liberty $lib -dont_use sg13g2_sighold -dont_use sg13g2_lgcp_1 -dont_use sg13g2_slgcp_1
hilomap -hicell sg13g2_tiehi L_HI -locell sg13g2_tielo L_LO
splitnets
opt_clean -purge
check -assert
stat -liberty $lib
write_verilog -noexpr -noattr -nodec -nohex build/core.v
write_json build/core.json
