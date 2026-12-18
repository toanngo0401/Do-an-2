# BitBLT 2D accelerator - RTL v1 (FSM) + moi truong kiem chung

## Cau truc
- `rtl/`    : bitblt_pkg, regs, ctrl (clip + addrgen + FSM + datapath), rop_alu, perf, fb_ram_tdp, top
- `tb/`     : tb_bitblt (self-checking), bitblt_sva (SVA), bitblt_cov (functional coverage)
- `model/`  : bitblt_ref.py (golden), gen_tests.py, gen_visual.py, compare.py, fb2png.py, perf_plot.py
- `tests_py/`: pytest cho chinh golden model (da chay PASS)
- `scripts/`: regress.py, run_sim.sh/.bat, synth.tcl, clk.xdc

## Chay nhanh (trong Vivado Tcl Shell hoac terminal da source settings64)
    pip install numpy pillow matplotlib pytest
    python tests_py/test_model.py                   # kiem tra golden model
    python scripts/regress.py --random 500          # sinh test + xsim + tong ket PASS/FAIL
    python scripts/regress.py --random 500 --dump   # them doi chieu doc lap bang compare.py

## Anh truc quan
    python model/gen_visual.py --out visual
    # sua run_sim: xelab ... -generic_top WFB=320 -generic_top HFB=240 ; xsim ... -testplusarg DIR=visual -testplusarg DUMP
    python model/fb2png.py visual/t0002 --width 320 --height 240

## Hieu nang
    python model/perf_plot.py tests/results.csv --fclk 100

## Synthesis
    vivado -mode batch -source scripts/synth.tcl -tclargs 10.0
Fmax ~= 1000 / (period - WNS) MHz.

## Thiet ke v1 - CPP ky vong (tu FSM)
FILL = 1 ; COPY / COLORKEY / NOT_SRC / NOT_DST / AND / OR / XOR = 2 (RD roi WR) + overhead setup.
Pipeline v2 (COPY, FILL, NOT_SRC, NOT_DST = 1; AND/OR/XOR = 2) la buoc tiep theo (ngay 8-9 cua ke hoach).

## Luu y
- RTL CHUA duoc chay tren simulator trong luc viet (moi truong khong co xsim). Neu xvlog/xelab bao loi cu phap,
  sua theo thong bao - cac loi thuong gap: ten cong, kieu signed, cu phap `.name` port.
- Coverage dung bo dem bin thu cong (khong can covergroup) nen chay duoc tren xsim moi phien ban.
- Overlap chi bao dam khi cung base va cung stride (xem ke hoach, muc 3.3).
