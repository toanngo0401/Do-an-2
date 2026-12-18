@echo off
rem Chay tay (Windows, trong Vivado Tcl Shell):  scripts\run_sim.bat [thu_muc_test]
set DIR=%1
if "%DIR%"=="" set DIR=tests
if not exist sim mkdir sim
xvlog -sv rtl/bitblt_pkg.sv rtl/bitblt_rop_alu.sv rtl/fb_ram_tdp.sv rtl/bitblt_perf.sv rtl/bitblt_regs.sv rtl/bitblt_ctrl.sv rtl/bitblt_top.sv tb/bitblt_sva.sv tb/bitblt_cov.sv tb/tb_bitblt.sv || exit /b 1
xelab -debug typical -timescale 1ns/1ps tb_bitblt -s sim_snap || exit /b 1
xsim sim_snap -R -testplusarg DIR=%DIR%
