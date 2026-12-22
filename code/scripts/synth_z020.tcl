# vivado -mode batch -source scripts/synth_z020.tcl -tclargs <chu_ky_ns> <io_delay_ns|none> [default|explore|timing|spread]
# Cau hinh tong hop: tham so mac dinh cua bitblt_top (WFB=320, HFB=240, MEM_DEPTH=76800, ADDR_W=17).
set period 10.0
set iod none
set strat default
if {$argc > 0} { set period [lindex $argv 0] }
if {$argc > 1} { set iod    [lindex $argv 1] }
if {$argc > 2} { set strat  [lindex $argv 2] }
# Chien luoc dat tuyen: {place  phys_opt  route}
array set S {
  default {Default             none              Default}
  explore {Explore             AggressiveExplore AggressiveExplore}
  timing  {ExtraTimingOpt      AggressiveExplore Explore}
  spread  {AltSpreadLogic_high AggressiveExplore AggressiveExplore}
}
lassign $S($strat) d_place d_phys d_route
set tag "z020_p${period}_io${iod}"
if {$strat ne "default"} { append tag "_$strat" }
set out synth/$tag
file mkdir $out
create_project -in_memory -part xc7z020clg484-1
read_verilog -sv [list rtl/bitblt_pkg.sv rtl/bitblt_rop_alu.sv rtl/fb_ram_tdp.sv \
                       rtl/bitblt_perf.sv rtl/bitblt_regs.sv rtl/bitblt_ctrl.sv rtl/bitblt_top.sv]
set fh [open $out/clk.xdc w]
puts $fh "create_clock -period $period -name sys_clk \[get_ports clk\]"
if {$iod ne "none"} {
  puts $fh "set_input_delay  -clock sys_clk $iod \[get_ports -filter {DIRECTION == IN && NAME != clk}\]"
  puts $fh "set_output_delay -clock sys_clk $iod \[get_ports -filter {DIRECTION == OUT}\]"
}
close $fh
read_xdc $out/clk.xdc
synth_design -top bitblt_top -part xc7z020clg484-1
opt_design
place_design -directive $d_place
if {$d_phys ne "none"} { phys_opt_design -directive $d_phys }
route_design -directive $d_route
report_utilization -hierarchical -file $out/util_impl.rpt
report_timing_summary             -file $out/timing_impl.rpt
report_timing -max_paths 3        -file $out/critical_paths.rpt
report_power                      -file $out/power_vectorless.rpt
write_checkpoint -force $out/impl.dcp
write_verilog   -force -mode funcsim $out/impl_funcsim.v
set wns [get_property SLACK [get_timing_paths -max_paths 1 -setup]]
set whs [get_property SLACK [get_timing_paths -max_paths 1 -hold]]
set fp [open synth/sweep_v2.csv a]
puts $fp "$period,$iod,$strat,$wns,$whs,[format %.1f [expr {1000.0/($period-$wns)}]]"
close $fp
puts "XONG: period=$period iod=$iod WNS=$wns WHS=$whs"
