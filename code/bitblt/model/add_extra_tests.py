import os
import argparse
import numpy as np
from bitblt_ref import (
    CMD_COPY, CMD_CKCOPY, CMD_ROP, ROP_XOR,
    Cmd, init_image, bitblt
)

W, H = 64, 48
MEM = 4 * W * H
R1 = 2 * W * H

def append_test(tests_dir, idx, name, c):
    d = os.path.join(tests_dir, f"t{idx:04d}")
    os.makedirs(d, exist_ok=True)
    mem = init_image(c.seed, c.imask, MEM)
    out, st = bitblt(mem, c, W, H)

    fields = [
        c.cmd, c.rop, c.ck_en, c.sbase, c.dbase,
        c.sx & 0xFFFF, c.sy & 0xFFFF, c.dx & 0xFFFF, c.dy & 0xFFFF,
        c.w, c.h, c.sstride, c.dstride, c.key & 0xFFFF, c.fill & 0xFFFF,
        c.seed, c.imask, c.extra_start
    ]
    with open(os.path.join(d, "cmd.txt"), "w") as f:
        f.write(" ".join(f"{v:x}" for v in fields) + "\n")

    err_val = st.err_code if st.err else 0
    with open(os.path.join(d, "expect.txt"), "w") as f:
        f.write(f"{st.pixel} {st.skip} {st.src_rd} {st.dst_rd} {st.dst_wr} {st.clipped} {err_val}\n")

    with open(os.path.join(d, "golden.diff"), "w") as f:
        for a in np.nonzero(out != mem)[0]:
            f.write(f"{a:x} {out[a]:04x}\n")

    with open(os.path.join(d, "name.txt"), "w") as f:
        f.write(name + "\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests_dir", default="tests")
    args = ap.parse_args()

    cnt_path = os.path.join(args.tests_dir, "count.txt")
    with open(cnt_path, "r") as f:
        idx = int(f.read().strip())

    extra_cases = [
        # 1. Kiem thu phat hien chong lan khong hop le (ERR_CODE = 3)
        ("ovl_diff_base_err",   Cmd(cmd=CMD_COPY, sbase=0, dbase=100, sx=0, sy=0, dx=0, dy=0, w=8, h=4, sstride=W, dstride=W, seed=501)),
        ("ovl_diff_stride_err", Cmd(cmd=CMD_COPY, sbase=0, dbase=0,   sx=0, sy=0, dx=1, dy=1, w=8, h=8, sstride=W, dstride=32, seed=502)),
        ("ovl_diff_base_ok",    Cmd(cmd=CMD_COPY, sbase=0, dbase=R1,  sx=0, sy=0, dx=0, dy=0, w=8, h=4, sstride=W, dstride=W, seed=503)),
        # 2. Bao phu Cross Coverage (CKCOPY & ROP voi Vertical / 2D Overlap)
        ("ovl_ck_v",            Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=0, sx=4, sy=4, dx=4, dy=6, w=12, h=8, sstride=W, dstride=W, key=0, imask=0x0003, seed=504)),
        ("ovl_ck_2d",           Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=0, sx=4, sy=4, dx=6, dy=6, w=12, h=8, sstride=W, dstride=W, key=0, imask=0x0003, seed=505)),
        ("ovl_rop_h",           Cmd(cmd=CMD_ROP, rop=ROP_XOR, sbase=0, dbase=0, sx=4, sy=4, dx=6, dy=4, w=12, h=8, sstride=W, dstride=W, seed=506)),
        ("ovl_rop_v",           Cmd(cmd=CMD_ROP, rop=ROP_XOR, sbase=0, dbase=0, sx=4, sy=4, dx=4, dy=6, w=12, h=8, sstride=W, dstride=W, seed=507)),
    ]

    for name, c in extra_cases:
        append_test(args.tests_dir, idx, name, c)
        idx += 1

    with open(cnt_path, "w") as f:
        f.write(f"{idx}\n")
    print(f"Da them {len(extra_cases)} test moi. Tong so test hien tai: {idx}")