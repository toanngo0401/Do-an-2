# vivado -mode batch -source scripts/synth.tcl -tclargs 10.0   (chu ky muc tieu, ns)
set period 10.0
if {$argc > 0} { set period [lindex $argv 0] }
file mkdir synth
create_project -in_memory -part xc7a35tcpg236-1
read_verilog -sv [list rtl/bitblt_pkg.sv rtl/bitblt_rop_alu.sv rtl/fb_ram_tdp.sv \
                       rtl/bitblt_perf.sv rtl/bitblt_regs.sv rtl/bitblt_ctrl.sv rtl/bitblt_top.sv]
set fh [open synth/clk.xdc w]
puts $fh "create_clock -period $period -name clk \[get_ports clk\]"
close $fh
read_xdc synth/clk.xdc
# 320x240x16 bit = 1.23 Mbit; MEM_DEPTH = 76800 (mot framebuffer, vua Artix-7 35T)
synth_design -top bitblt_top -mode out_of_context \
  -generic {WFB=320 HFB=240 MEM_DEPTH=76800}
report_utilization    -file synth/util_synth.rpt
report_timing_summary -file synth/timing_synth.rpt
opt_design
place_design
route_design
report_utilization    -file synth/util_impl.rpt
report_timing_summary -file synth/timing_impl.rpt
report_timing -max_paths 3 -file synth/critical_paths.rpt
puts "Fmax ~= 1000/(period - WNS) MHz : xem WNS trong synth/timing_impl.rpt"
