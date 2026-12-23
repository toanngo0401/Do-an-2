#!/usr/bin/env python3
"""Chay 9 kich ban truc quan tren XSim va xuat anh. Chay tu code/bitblt:
   python model/gen_visual.py --out visual
   python scripts/run_visual.py
Anh ket qua: visual/figs/vis_*.png"""
import os, shutil, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "model"))
from regress import RTL, TB, sh
from fb2png import make

if __name__ == "__main__":
    vis = os.path.join(ROOT, "visual")
    os.makedirs(os.path.join(ROOT, "sim"), exist_ok=True)
    os.makedirs(os.path.join(vis, "figs"), exist_ok=True)
    n = int(open(os.path.join(vis, "count.txt")).read())
    for i in range(n):                       # xoa ket qua cu
        old = os.path.join(vis, "t%04d" % i, "rtl_fb.hex")
        if os.path.exists(old):
            os.remove(old)
    files = " ".join(["rtl/" + f for f in RTL] + ["tb/" + f for f in TB])
    for cmd, log in [("xvlog -sv " + files, "sim/vis_xvlog.log"),
                     ("xelab -debug typical -timescale 1ns/1ps tb_bitblt -s vis_snap", "sim/vis_xelab.log"),
                     ('xsim vis_snap -R -testplusarg "DIR=visual" -testplusarg "DUMP=1" '
                      '-testplusarg "VERBOSE=1"', "sim/vis_xsim.log")]:
        rc, out = sh(cmd, log)
        if rc or (log != "sim/vis_xsim.log" and "ERROR" in out):
            print(out)
            sys.exit("Loi khi chay: " + cmd)
    print("\n".join(l for l in out.splitlines() if "PASS" in l or "FAIL" in l or "TESTS" in l))
    if "ALL TESTS PASSED" not in out:
        sys.exit("Co test FAIL, xem sim/vis_xsim.log")
    for i in range(n):
        d = os.path.join(vis, "t%04d" % i)
        if not os.path.exists(os.path.join(d, "rtl_fb.hex")):
            sys.exit("Thieu rtl_fb.hex trong " + d)
        name = open(os.path.join(d, "name.txt")).read().strip()
        png = make(d, 320, 240, 320, 4 * 320 * 240)
        shutil.copyfile(png, os.path.join(vis, "figs", name + ".png"))
    print("Xong: %d anh trong visual/figs/" % n)
