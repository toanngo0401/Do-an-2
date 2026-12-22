#!/usr/bin/env python3
"""scripts/probe_dx2.py
Chay RIENG test ovl_copy_dx2 tren RTL da chen loi 3 (luon quet thuan) de biet
assertion a_no_rw_collision co kich hoat boi dung test nay hay khong.
Chay tu code/bitblt:   python scripts\\probe_dx2.py
"""
import re, shutil, subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CTRL = ROOT / "rtl" / "bitblt_ctrl.sv"
BAK  = ROOT / "rtl" / "bitblt_ctrl.sv.orig"
SIM  = ROOT / "sim"
SRC  = ROOT / "tests"
ONE  = ROOT / "tests_dx2"

def find_test(name):
    for d in sorted(SRC.glob("t[0-9][0-9][0-9][0-9]")):
        if (d / "name.txt").read_text().strip() == name:
            return d
    raise SystemExit(f"Khong thay test {name} trong tests/")

def main():
    d = find_test("ovl_copy_dx2")
    shutil.rmtree(ONE, ignore_errors=True)
    shutil.copytree(d, ONE / "t0000")
    (ONE / "count.txt").write_text("1\n")
    SIM.mkdir(exist_ok=True)
    shutil.copyfile(CTRL, BAK)
    try:
        src = BAK.read_text(encoding="utf8")
        for pat, rep in [(r"assign\s+w_rev\s*=[^;]*;", "assign w_rev = 1'b0;")]:
            src, k = re.subn(pat, rep, src)
            if k == 0:
                raise RuntimeError(f"khong tim thay mau {pat!r}")
        CTRL.write_text(src, encoding="utf8")
        xlog = SIM / "xsim.log"
        if xlog.exists():
            xlog.unlink()
        subprocess.run([sys.executable, "scripts/regress.py", "--skip-gen", "--dir", "tests_dx2"],
                       cwd=ROOT, capture_output=True, text=True)
        body = xlog.read_text(encoding="utf8", errors="ignore") if xlog.exists() else "(khong co xsim.log)"
        (SIM / "probe_dx2.log").write_text(body, encoding="utf8")
    finally:
        shutil.copyfile(BAK, CTRL)
        BAK.unlink(missing_ok=True)
    lines = [l for l in body.splitlines() if "[SVA]" in l or "[FAIL]" in l or "TESTS:" in l]
    n_sva = sum("[SVA]" in l for l in lines)
    print(f"So dong [SVA]: {n_sva}")
    for l in lines[:8]:
        print(l)
    print("Log day du: sim/probe_dx2.log. RTL da duoc khoi phuc (kiem tra: git diff --stat rtl\\).")

if __name__ == "__main__":
    main()
