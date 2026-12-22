@echo off
rem Chay tu code\bitblt:  scripts\sweep.bat   (12 lan, vai phut moi lan)
if not exist synth mkdir synth
for %%P in (10.0 9.5 9.0) do for %%S in (default explore timing spread) do call vivado -mode batch -nojournal -nolog -source scripts\synth_z020.tcl -tclargs %%P none %%S
type synth\sweep_v2.csv
