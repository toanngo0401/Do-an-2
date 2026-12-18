#!/usr/bin/env python3
"""Anh truc quan 320x240 (Before | After RTL | After golden | Diff).
Chay trong Vivado Tcl Shell tai thu muc du an:
    catch {exec python scripts/run_visual.py} r; puts $r
Buoc 1 (script nay): sinh 8 test -> xsim voi WFB=320,HFB=240 -> visual/tNNNN/rtl_fb.hex
Buoc 2 (PowerShell, Python co Pillow+numpy): dung PNG, xem huong dan in ra cuoi script."""
import os, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RTL = ["bitblt_pkg.sv", "bitblt_rop_alu.sv", "fb_ram_tdp.sv", "bitblt_perf.sv",
       "bitblt_regs.sv", "bitblt_ctrl.sv", "bitblt_top.sv"]
TB = ["bitblt_sva.sv", "bitblt_cov.sv", "tb_bitblt.sv"]


def sh(cmd, log=None):
    print(">", cmd)
    p = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True)
    out = p.stdout + p.stderr
    if log:
        open(os.path.join(ROOT, log), "w", encoding="utf-8").write(out)
    return p.returncode, out


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "sim"), exist_ok=True)
    sh('"%s" model/gen_visual.py --out visual' % sys.executable)
    files = " ".join(["rtl/" + f for f in RTL] + ["tb/" + f for f in TB])
    rc, out = sh("xvlog -sv %s" % files, "sim/vis_xvlog.log")
    if rc or "ERROR" in out:
        print(out); sys.exit("Bien dich that bai")
    rc, out = sh("xelab -debug typical -timescale 1ns/1ps tb_bitblt "
                 '-generic_top "WFB=320" -generic_top "HFB=240" -s sim_vis', "sim/vis_xelab.log")
    if rc or "ERROR" in out:
        print(out); sys.exit("Elaborate that bai")
    rc, out = sh('xsim sim_vis -R -testplusarg "DIR=visual" -testplusarg "DUMP=1"', "sim/vis_xsim.log")
    print("\n".join(l for l in out.splitlines()
                    if any(k in l for k in ("PASS", "FAIL", "TESTS", "FATAL", "Error"))))
    ok = "ALL TESTS PASSED" in out
    print("\n==> MO PHONG TRUC QUAN %s" % ("OK" if ok else "LOI"))
    if ok:
        print("\nBuoc 2 - mo PowerShell tai thu muc du an va chay:")
        print('  Get-ChildItem visual -Directory | ForEach-Object { python model\\fb2png.py $_.FullName --width 320 --height 240 }')
        print("Anh ket qua: visual\\tNNNN\\compare.png")
    sys.exit(0 if ok else 1)