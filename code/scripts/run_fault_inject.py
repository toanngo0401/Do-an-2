#!/usr/bin/env python3
"""Chen lan luot 6 loi vao RTL, chay hoi quy XSim, luu log, LUON khoi phuc.
Chay tu thu muc code/bitblt:   python scripts\\run_fault_inject.py
Yeu cau: xvlog/xelab/xsim trong PATH va tests/ da sinh (gen_tests + add_extra_tests)."""
import re, shutil, subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
RTL, SIM = ROOT / "rtl", ROOT / "sim"

FAULTS = {
  1: ("bo cat bien", "bitblt_ctrl.sv", [
      (r"imin\s*<=\s*n_imin;", "imin <= '0;"), (r"imax\s*<=\s*n_imax;", "imax <= w_e;"),
      (r"jmin\s*<=\s*n_jmin;", "jmin <= '0;"), (r"jmax\s*<=\s*n_jmax;", "jmax <= h_e;")]),
  2: ("bo chan ghi khi trung color key", "bitblt_ctrl.sv", [
      (r"s2_valid\s*&&\s*!skip_pixel\s*&&\s*!s2_is_noop", "s2_valid && !s2_is_noop")]),
  3: ("luon quet thuan", "bitblt_ctrl.sv", [
      (r"assign\s+w_rev\s*=[^;]*;", "assign w_rev = 1'b0;")]),
  4: ("ong dan: sai dia chi ghi o tang S2", "bitblt_ctrl.sv", [
      (r"s2_dst_addr\s*<=\s*s1_dst_addr;", "s2_dst_addr <= d_cur_addr;")]),
  5: ("bo dem: CNT_CYCLE bo qua chu ky stall", "bitblt_perf.sv", [
      (r"if \(busy\)", "if (busy && !ev_stall)")]),
  6: ("FSM: ket thuc khi ong dan chua rong", "bitblt_ctrl.sv", [
      (r"!s0_active\s*&&\s*!s1_valid\s*&&\s*!s2_valid", "!s0_active")]),
}

def run_regress(tag):
    xlog = SIM / "xsim.log"
    if xlog.exists():
        xlog.unlink()
    r = subprocess.run([sys.executable, "scripts/regress.py", "--skip-gen"],
                       cwd=ROOT, capture_output=True, text=True)
    if xlog.exists():
        shutil.copyfile(xlog, SIM / f"{tag}.log")
        body = xlog.read_text(encoding="utf8", errors="ignore")
    else:
        body = r.stdout + r.stderr
        (SIM / f"{tag}.log").write_text(body, encoding="utf8", errors="ignore")
    return [l for l in body.splitlines() if any(k in l for k in
            ("[SVA]", "[FAIL]", "TESTS:", "ALL TESTS", "ERROR"))]

def main():
    SIM.mkdir(exist_ok=True)
    for n, (title, fname, subs) in FAULTS.items():
        path = RTL / fname
        orig = path.read_bytes()
        try:
            src = orig.decode("utf8")
            for pat, rep in subs:
                src, k = re.subn(pat, rep, src)
                if k == 0:
                    raise RuntimeError(f"Loi {n}: khong tim thay mau {pat!r}")
            path.write_text(src, encoding="utf8")
            keep = run_regress(f"fault_{n}")
        finally:
            path.write_bytes(orig)
        print(f"=== Loi {n} ({title}) ===")
        for l in keep[:6] + [l for l in keep if "TESTS:" in l][-1:]:
            print(l)
    print("=== Ban sach sau khoi phuc ===")
    for l in run_regress("fault_clean")[-3:]:
        print(l)

if __name__ == "__main__":
    main()
