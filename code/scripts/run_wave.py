#!/usr/bin/env python3
"""Mo song XSim cho MOT kich ban.  Chay trong thu muc code/ cua kho:
     python scripts/run_wave.py perf_xor
"""
import glob, os, shutil, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FILES = ["rtl/" + f for f in ["bitblt_pkg.sv", "bitblt_rop_alu.sv", "fb_ram_tdp.sv",
         "bitblt_perf.sv", "bitblt_regs.sv", "bitblt_ctrl.sv", "bitblt_top.sv"]]
FILES += ["tb/" + f for f in ["bitblt_sva.sv", "bitblt_cov.sv", "tb_bitblt.sv"]]


def sh(cmd):
    print(">", cmd)
    if subprocess.run(cmd, shell=True, cwd=ROOT).returncode:
        sys.exit("Lenh bi loi, xem thong bao phia tren.")


def find(name):
    for f in glob.glob(os.path.join(ROOT, "tests", "t*", "name.txt")):
        with open(f, encoding="utf-8") as fh:
            if fh.read().strip() == name:
                return os.path.dirname(f)
    sys.exit("Khong co kich ban '%s' trong tests/" % name)


if len(sys.argv) != 2:
    sys.exit(__doc__)
name = sys.argv[1]
src = find(name)
out = os.path.join(ROOT, "waves", name)
shutil.copytree(src, os.path.join(out, "t0000"), dirs_exist_ok=True)
with open(os.path.join(out, "count.txt"), "w") as fh:
    fh.write("1\n")

sh("xvlog -sv " + " ".join(FILES))
sh("xelab -debug typical -timescale 1ns/1ps tb_bitblt -s wave_snap")
sh('xsim wave_snap -gui -wdb waves/%s/%s.wdb -testplusarg "DIR=waves/%s" '
   '-tclbatch scripts/wave.tcl' % (name, name, name))
