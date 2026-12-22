#!/usr/bin/env python3
"""Ve bieu do CPP / throughput tu results.csv do TB xuat.
   python model/perf_plot.py tests/results.csv --fclk 100"""
import argparse, csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from bitblt_ref import CMD_NAMES, ROP_NAMES


def label(cmd, rop, ck):
    if cmd == 3:
        return "ROP " + ROP_NAMES[rop] + ("+CK" if ck else "")
    return CMD_NAMES[cmd]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--fclk", type=float, default=100.0, help="MHz")
    ap.add_argument("--out", default="perf.png")
    a = ap.parse_args()
    rows = [r for r in csv.DictReader(open(a.csv)) if r["name"].startswith("perf_")]
    names = [r["name"][5:] for r in rows]
    cpp = [int(r["cycles"]) / int(r["pixel"]) for r in rows]
    thr = [a.fclk / c for c in cpp]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].bar(names, cpp); ax[0].set_ylabel("cycles / pixel"); ax[0].set_title("CPP")
    ax[1].bar(names, thr); ax[1].set_ylabel("Mpixel/s @ %g MHz" % a.fclk); ax[1].set_title("Throughput")
    for x in ax:
        x.tick_params(axis="x", rotation=45)
    plt.tight_layout(); plt.savefig(a.out, dpi=150)
    print("%-10s %8s %10s" % ("op", "CPP", "Mpix/s"))
    for n, c, t in zip(names, cpp, thr):
        print("%-10s %8.3f %10.2f" % (n, c, t))
