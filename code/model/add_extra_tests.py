import os
import argparse
import numpy as np
from bitblt_ref import (
    CMD_COPY, CMD_CKCOPY, CMD_ROP, ROP_XOR,
    Cmd, init_image, bitblt
)

W, H = 320, 240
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
        ("ovl_base_rev_copy",   Cmd(cmd=CMD_COPY, sbase=0, dbase=100, sx=0, sy=0, dx=0, dy=0, w=120, h=40, sstride=W, dstride=W, seed=501)),
        ("ovl_diff_stride_err", Cmd(cmd=CMD_COPY, sbase=0, dbase=0, sx=0, sy=0, dx=1, dy=1, w=8, h=8, sstride=W, dstride=2*W, seed=502)),
        ("ovl_diff_base_ok",    Cmd(cmd=CMD_COPY, sbase=0, dbase=R1,  sx=0, sy=0, dx=0, dy=0, w=8, h=4, sstride=W, dstride=W, seed=503)),
        # 2. Bao phu Cross Coverage (CKCOPY & ROP voi Vertical / 2D Overlap)
        ("ovl_ck_v",            Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=0, sx=4, sy=4, dx=4, dy=6, w=12, h=8, sstride=W, dstride=W, key=0, imask=0x0003, seed=504)),
        ("ovl_ck_2d",           Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=0, sx=4, sy=4, dx=6, dy=6, w=12, h=8, sstride=W, dstride=W, key=0, imask=0x0003, seed=505)),
        ("ovl_rop_h",           Cmd(cmd=CMD_ROP, rop=ROP_XOR, sbase=0, dbase=0, sx=4, sy=4, dx=6, dy=4, w=12, h=8, sstride=W, dstride=W, seed=506)),
        ("ovl_rop_v",           Cmd(cmd=CMD_ROP, rop=ROP_XOR, sbase=0, dbase=0, sx=4, sy=4, dx=4, dy=6, w=12, h=8, sstride=W, dstride=W, seed=507)),
        # 3. COPY dich phai dung 2 pixel (II=1): neu quet thuan sai, Port B ghi pixel k vao x_s+k+2
        #    dung chu ky Port A doc nguon pixel k+2 -> a_no_rw_collision kich hoat
        ("ovl_copy_dx2",        Cmd(cmd=CMD_COPY, sbase=0, dbase=0, sx=10, sy=10, dx=12, dy=10, w=40, h=4, sstride=W, dstride=W, seed=508)),
        # 4. Duong loi lenh khong hop le (ERR_CODE = 2): truoc day chua co test nao
        ("err_bad_cmd",         Cmd(cmd=5, sbase=0, dbase=R1, sx=0, sy=0, dx=10, dy=10, w=8, h=8, sstride=W, dstride=W, seed=530)),
        ("err_bad_rop",         Cmd(cmd=CMD_ROP, rop=9, sbase=0, dbase=R1, sx=0, sy=0, dx=10, dy=10, w=8, h=8, sstride=W, dstride=W, seed=531)),
        # 5. START khi BUSY tren cac loai lenh khac (extra_start=1)
        ("start_busy_copy",     Cmd(cmd=CMD_COPY, sbase=0, dbase=R1, sx=0, sy=0, dx=40, dy=0, w=30, h=20, sstride=W, dstride=W, seed=521, extra_start=1)),
        ("start_busy_xor",      Cmd(cmd=CMD_ROP, rop=ROP_XOR, sbase=0, dbase=R1, sx=0, sy=0, dx=60, dy=0, w=30, h=20, sstride=W, dstride=W, seed=522, extra_start=1)),
        # 6. ERR_OVL_UNSUP voi ROP va COLORKEY_COPY (khac base, khoang dia chi giao nhau)
        ("ovl_err_rop",         Cmd(cmd=CMD_ROP, rop=ROP_XOR, sbase=0, dbase=100, sx=0, sy=0, dx=0, dy=0, w=8, h=4, sstride=W, dstride=W+1, seed=523)),
        ("ovl_err_ck",          Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=100, sx=0, sy=0, dx=0, dy=0, w=8, h=4, sstride=W, dstride=W+1, key=0, imask=0x0003, seed=524)),
        # 7. Color Key khop toan bo kem cat bien; 1x1 voi RMW + Color Key
        ("ck_all_match_clip",   Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=R1, sx=0, sy=0, dx=-10, dy=-5, w=30, h=20, sstride=W, dstride=W, key=0, imask=0, seed=525)),
        ("rop_xor_ck_1x1",      Cmd(cmd=CMD_ROP, rop=ROP_XOR, ck_en=1, sbase=0, dbase=R1, sx=3, sy=3, dx=3, dy=3, w=1, h=1, sstride=W, dstride=W, key=0, imask=0, seed=526)),
    ]

    # 8. Chong lan giua hai base KHAC nhau, cung stride (truoc day bi tu choi)
    for nm, sb, db, kw in [
            ("fwd_copy",  100, 0,     dict(cmd=CMD_COPY)),
            ("dx2",       0,   2,     dict(cmd=CMD_COPY)),
            ("vert",      0,   3 * W, dict(cmd=CMD_COPY)),
            ("rev_xor",   0,   101,   dict(cmd=CMD_ROP, rop=ROP_XOR)),
            ("fwd_xor",   101, 0,     dict(cmd=CMD_ROP, rop=ROP_XOR)),
            ("rev_ck",    0,   101,   dict(cmd=CMD_CKCOPY, key=1, imask=3))]:
        extra_cases.append(("ovl_base_" + nm, Cmd(sbase=sb, dbase=db, w=60, h=30,
                            sstride=W, dstride=W, seed=600 + len(extra_cases), **kw)))

    # 9. 60 ca ngau nhien chong lan khac base (seed co dinh, tai lap duoc)
    rng = np.random.default_rng(777)
    for k in range(60):
        cmd = int(rng.choice([0, 2, 3]))
        w, h = int(rng.integers(1, 48)), int(rng.integers(1, 24))
        base = int(rng.integers(0, 2000))
        delta = int(rng.integers(-3, 4)) if k % 2 else int(rng.integers(-900, 901))
        extra_cases.append(("ovl_base_rand%02d" % k, Cmd(
            cmd=cmd, rop=int(rng.integers(0, 6)) if cmd == CMD_ROP else 0,
            ck_en=int(rng.integers(0, 2)) if cmd == CMD_ROP else 0,
            sbase=base + 1000, dbase=base + 1000 + delta,
            sx=int(rng.integers(0, 40)), sy=int(rng.integers(0, 20)),
            dx=int(rng.integers(0, 40)), dy=int(rng.integers(0, 20)),
            w=w, h=h, sstride=W, dstride=W, key=1, imask=3, seed=10000 + k)))

    for name, c in extra_cases:
        append_test(args.tests_dir, idx, name, c)
        idx += 1

    with open(cnt_path, "w") as f:
        f.write(f"{idx}\n")
    print(f"Da them {len(extra_cases)} test moi. Tong so test hien tai: {idx}")