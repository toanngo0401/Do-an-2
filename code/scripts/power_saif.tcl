# vivado -mode batch -source scripts/power_saif.tcl
open_checkpoint synth/z020_p10.0_ionone/impl.dcp
read_saif -file synth/z020_p10.0_ionone/activity.saif -strip_path tb_power/dut
report_power -file synth/power_saif.rpt
