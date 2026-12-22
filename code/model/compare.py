#!/usr/bin/env python3
"""Doi chieu doc lap: rtl_fb.hex (TB chay voi +DUMP) vs golden Python.
   python model/compare.py tests [--mem 12288]"""
import argparse, os, sys
import numpy as np
from bitblt_ref import init_image


def load_hex(path, depth):
    """Doc file hex cua $readmemh/$writememh: bo comment //, ho tro token @dia_chi."""
    a = np.zeros(depth, dtype=np.uint16)
    addr = 0
    with open(path) as f:
        for line in f:
            for tok in line.split("//")[0].split():
                if tok.startswith("@"):
                    addr = int(tok[1:], 16)
                    continue
                if addr < depth:
                    a[addr] = int(tok, 16)
                addr += 1
    return a


def golden(d, depth):
    f = open(os.path.join(d, "cmd.txt")).read().split()
    seed, imask = int(f[15], 16), int(f[16], 16)
    p = os.path.join(d, "init.hex")
    mem = load_hex(p, depth) if os.path.exists(p) else init_image(seed, imask, depth)
    out = mem.copy()
    for line in open(os.path.join(d, "golden.diff")):
        a, v = line.split()
        out[int(a, 16)] = int(v, 16)
    return mem, out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--mem", type=int, default=4 * 64 * 48)
    a = ap.parse_args()
    n = bad = 0
    for t in sorted(os.listdir(a.dir)):
        d = os.path.join(a.dir, t)
        r = os.path.join(d, "rtl_fb.hex")
        if not os.path.exists(r):
            continue
        _, gold = golden(d, a.mem)
        rtl = load_hex(r, a.mem)
        n += 1
        if (gold != rtl).any():
            bad += 1
            print("MISMATCH", t, int((gold != rtl).sum()), "o nho")
    print("compare.py: %d test, %d sai" % (n, bad))
    sys.exit(1 if bad else 0)
