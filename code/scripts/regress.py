#!/usr/bin/env python3
"""Chay toan bo regression: sinh test -> bien dich -> mo phong (xsim) -> doi chieu.
   python scripts/regress.py --random 500
Yeu cau: xvlog/xelab/xsim co trong PATH (mo 'Vivado Tcl Shell' hoac source settings64)."""
import argparse, os, subprocess, sys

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
    ap = argparse.ArgumentParser()
    ap.add_argument("--random", type=int, default=300)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--dir", default="tests")
    ap.add_argument("--dump", action="store_true")
    ap.add_argument("--skip-gen", action="store_true")
    ap.add_argument("--cg", action="store_true", help="bat covergroup chuan cua XSim")
    a = ap.parse_args()
    py = '"%s"' % sys.executable

    if not a.skip_gen:
        sh("%s model/gen_tests.py --out %s --random %d --seed %d" % (py, a.dir, a.random, a.seed))
        sh("%s model/add_extra_tests.py --tests_dir %s" % (py, a.dir))
    os.makedirs(os.path.join(ROOT, "sim"), exist_ok=True)
    files = " ".join(["rtl/" + f for f in RTL] + ["tb/" + f for f in TB])
    if a.cg:
        files = "-d USE_CG tb/bitblt_covergroup.sv " + files
    rc, out = sh("xvlog -sv %s" % files, "sim/xvlog.log")
    if rc or "ERROR" in out:
        print(out); sys.exit("Bien dich that bai")
    rc, out = sh("xelab -debug typical -timescale 1ns/1ps tb_bitblt -s sim_snap", "sim/xelab.log")
    if rc or "ERROR" in out:
        print(out); sys.exit("Elaborate that bai")
    run = 'xsim sim_snap -R -testplusarg "DIR=%s"' % a.dir + (' -testplusarg "DUMP=1"' if a.dump else "")
    rc, out = sh(run, "sim/xsim.log")
    print("\n".join(l for l in out.splitlines()
                    if any(k in l for k in ("PASS", "FAIL", "COVERAGE", "MISS", "TESTS", "Error", "FATAL"))))
    ok = "ALL TESTS PASSED" in out
    if ok and a.dump:
        rc2, _ = sh("%s model/compare.py %s" % (py, a.dir))
        ok = ok and rc2 == 0
    print("\n==> REGRESSION %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)
