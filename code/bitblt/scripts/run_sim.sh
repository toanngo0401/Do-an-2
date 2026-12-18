#!/bin/sh
# Chay tay (Linux/WSL):  sh scripts/run_sim.sh [thu_muc_test]
DIR=${1:-tests}
mkdir -p sim && cd "$(dirname "$0")/.." || exit 1
xvlog -sv rtl/bitblt_pkg.sv rtl/bitblt_rop_alu.sv rtl/fb_ram_tdp.sv rtl/bitblt_perf.sv \
       rtl/bitblt_regs.sv rtl/bitblt_ctrl.sv rtl/bitblt_top.sv \
       tb/bitblt_sva.sv tb/bitblt_cov.sv tb/tb_bitblt.sv || exit 1
xelab -debug typical -timescale 1ns/1ps tb_bitblt -s sim_snap || exit 1
xsim sim_snap -R -testplusarg DIR="$DIR"
# xem waveform: xsim sim_snap -gui -testplusarg DIR="$DIR"
# anh truc quan 320x240: them  -generic_top WFB=320 -generic_top HFB=240 vao xelab
