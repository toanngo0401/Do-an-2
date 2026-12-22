#!/usr/bin/env python3
"""Sinh bộ kịch bản kiểm thử (directed + random + performance) cho BitBLT TB.

Mỗi test case lưu tại tests/tNNNN/ gồm:
  cmd.txt     : 18 trường hex cấu hình thanh ghi CPU
  expect.txt  : pixel skip src_rd dst_rd dst_wr clipped err (thập phân)
  golden.diff : các dòng "addr value" (hex) của ô nhớ thay đổi
  name.txt    : tên kịch bản kiểm thử
"""
import argparse
import os
import numpy as np
from bitblt_ref import *

# Kích thước Framebuffer phải khớp đồng bộ với tham số WFB, HFB trong tb_bitblt.sv
W, H = 320, 240
MEM = 4 * W * H
R1 = 2 * W * H            # Địa chỉ nền (base) của vùng nhớ thứ hai


def cmd_line(c):
    f = [c.cmd, c.rop, c.ck_en, c.sbase, c.dbase,
         c.sx & 0xFFFF, c.sy & 0xFFFF, c.dx & 0xFFFF, c.dy & 0xFFFF,
         c.w, c.h, c.sstride, c.dstride, c.key & 0xFFFF, c.fill & 0xFFFF,
         c.seed, c.imask, c.extra_start]
    return " ".join(format(v, "x") for v in f)


def absent_key(mem):
    present = set(int(v) for v in mem[:W * H])
    for v in range(0x10000):
        if v not in present:
            return v
    return 0


def write_test(outdir, idx, name, c, W=W, H=H, mem_depth=MEM, init=None):
    d = os.path.join(outdir, "t%04d" % idx)
    os.makedirs(d, exist_ok=True)
    mem = init if init is not None else init_image(c.seed, c.imask, mem_depth)
    if init is not None:
        # Lưu init.hex cho các test dùng mẫu pixel tự tạo (ví dụ pattern xen kẽ)
        with open(os.path.join(d, "init.hex"), "w") as f:
            for v in mem:
                f.write("%04x\n" % int(v))
    if c.key == -1:
        c.key = absent_key(mem)
    out, st = bitblt(mem, c, W, H)
    with open(os.path.join(d, "cmd.txt"), "w") as f:
        f.write(cmd_line(c) + "\n")
    with open(os.path.join(d, "expect.txt"), "w") as f:
        f.write("%d %d %d %d %d %d %d\n" % (st.pixel, st.skip, st.src_rd, st.dst_rd,
                                            st.dst_wr, st.clipped, st.err))
    with open(os.path.join(d, "golden.diff"), "w") as f:
        for a in np.nonzero(out != mem)[0]:
            f.write("%x %04x\n" % (a, out[a]))
    with open(os.path.join(d, "name.txt"), "w") as f:
        f.write(name + "\n")
    return st


def sb(**kw):
    """Cấu hình Source và Destination trên cùng framebuffer (base=0, stride=W)."""
    return Cmd(sstride=W, dstride=W, **kw)


def sep(**kw):
    """Cấu hình Source và Destination ở 2 vùng nhớ tách rời (base 0 và R1)."""
    kw.setdefault("sstride", W)
    kw.setdefault("dstride", W)
    return Cmd(sbase=0, dbase=R1, **kw)


# ============================================================================
# 1. DIRECTED TESTS - Bao phủ đầy đủ các kịch bản trong Mục 4 Đề cương
# ============================================================================
def directed():
    t = []
    a = t.append

    # --- Nhóm 1: COPY cơ bản & khác Stride ---
    # Kịch bản: COPY rectangle 1x1
    a(("copy_1x1", sb(cmd=CMD_COPY, sx=2, sy=3, dx=10, dy=11, w=1, h=1, seed=11)))
    # Kịch bản: COPY rectangle nhiều hàng/cột
    a(("copy_multi", sb(cmd=CMD_COPY, sx=2, sy=3, dx=30, dy=20, w=17, h=9, seed=12)))
    # Kịch bản: Source và Destination có stride khác nhau
    a(("copy_diff_stride", Cmd(cmd=CMD_COPY, sbase=0, dbase=R1, sstride=W, dstride=W + 13,
                               sx=1, sy=2, dx=3, dy=4, w=25, h=12, seed=13)))
    a(("copy_stride_2w", Cmd(cmd=CMD_COPY, sbase=0, dbase=R1, sstride=2 * W, dstride=W,
                             sx=0, sy=0, dx=0, dy=0, w=W, h=H, seed=14)))

    # --- Nhóm 2: FILL ---
    # Kịch bản: Tô màu rectangle nhiều pixel và 1x1 tại góc biên
    a(("fill", sb(cmd=CMD_FILL, dx=5, dy=6, w=20, h=10, fill=0xABCD, seed=15)))
    a(("fill_1x1", sb(cmd=CMD_FILL, dx=W - 1, dy=H - 1, w=1, h=1, fill=0x1234, seed=16)))

    # --- Nhóm 3: Transparent Color Keying ---
    # Kịch bản: Color Key với toàn bộ pixel match (bỏ qua 100%)
    a(("ck_all_match", sep(cmd=CMD_CKCOPY, sx=4, sy=4, dx=4, dy=4, w=20, h=10,
                           key=0, imask=0, seed=17)))
    # Kịch bản: Color Key không có pixel nào match (ghi 100%)
    a(("ck_no_match", sep(cmd=CMD_CKCOPY, sx=4, sy=4, dx=4, dy=4, w=20, h=10,
                          key=-1, seed=18)))
    # Kịch bản: Color Key với pattern match/non-match xen kẽ (bàn cờ 1-0-1-0)
    checker_mem = init_image(19, 0xFFFF, MEM)
    for y in range(4, 14):
        for x in range(4, 24):
            checker_mem[y * W + x] = 0x0000 if ((x + y) % 2 == 0) else 0xF800
    a(("ck_mixed", sep(cmd=CMD_CKCOPY, sx=4, sy=4, dx=4, dy=4, w=20, h=10,
                       key=0x0000, imask=0xFFFF, seed=19), checker_mem))

    # --- Nhóm 4: Raster Operations (ROP) ---
    # Kịch bản: Kiểm thử đủ 9 phép toán ROP (COPY, AND, OR, XOR, NOT_SRC, NOT_DST, CLEAR, SET, NOOP)
    for op in range(9):
        a(("rop_%s" % ROP_NAMES[op], sb(cmd=CMD_ROP, rop=op, sx=2, sy=2, dx=30, dy=20,
                                        w=13, h=7, seed=30 + op)))
    # Kết hợp ROP với Color Key
    a(("rop_xor_ck", sep(cmd=CMD_ROP, rop=ROP_XOR, ck_en=1, sx=0, sy=0, dx=0, dy=0,
                         w=16, h=16, key=1, imask=3, seed=40)))
    a(("rop_and_ck_allmatch", sep(cmd=CMD_ROP, rop=ROP_AND, ck_en=1, sx=0, sy=0, dx=0,
                                  dy=0, w=8, h=8, key=0, imask=0, seed=41)))

    # --- Nhóm 5: Clipping & Boundary Protection ---
    # Kịch bản: Clipping biên trái, biên phải, biên trên, biên dưới
    a(("clip_left", sep(cmd=CMD_COPY, sx=0, sy=0, dx=-5, dy=5, w=20, h=10, seed=50)))
    a(("clip_right", sep(cmd=CMD_COPY, sx=0, sy=0, dx=W - 4, dy=5, w=10, h=10, seed=51)))
    a(("clip_top", sep(cmd=CMD_COPY, sx=0, sy=0, dx=5, dy=-3, w=10, h=10, seed=52)))
    a(("clip_bottom", sep(cmd=CMD_COPY, sx=0, sy=0, dx=5, dy=H - 2, w=10, h=6, seed=53)))
    a(("clip_src_left", sep(cmd=CMD_COPY, sx=-4, sy=0, dx=10, dy=5, w=12, h=6, seed=54)))
    a(("clip_src_bottom", sep(cmd=CMD_COPY, sx=3, sy=H - 3, dx=10, dy=5, w=12, h=8, seed=55)))
    # Kịch bản: Rectangle lớn hơn framebuffer (tràn cả 4 biên và vượt kích thước WxH)
    a(("clip_fill_all4", sep(cmd=CMD_FILL, dx=-10, dy=-10, w=W + 20, h=H + 20,
                             fill=0x5555, seed=56)))
    a(("clip_bigger_than_fb", sep(cmd=CMD_COPY, sx=0, sy=0, dx=0, dy=0, w=W + 40, h=H + 40, seed=57)))
    a(("clip_fully_outside", sep(cmd=CMD_COPY, sx=0, sy=0, dx=W + 5, dy=0, w=10, h=10, seed=58)))

    # --- Nhóm 6: Overlapping Rectangle Handling ---
    # Kịch bản: Horizontal/Vertical/2D overlap; Dst nằm sau Src (quét ngược) và Dst nằm trước Src (quét xuôi)
    ov = [("h_dst_after", 3, 0), ("h_dst_before", -3, 0), ("v_dst_after", 0, 4),
          ("v_dst_before", 0, -4), ("2d_pp", 5, 4), ("2d_mm", -5, -4),
          ("2d_pm", 5, -4), ("2d_mp", -5, 4)]
    for k, (nm, ddx, ddy) in enumerate(ov):
        a(("ovl_copy_" + nm, sb(cmd=CMD_COPY, sx=10, sy=8, dx=10 + ddx, dy=8 + ddy,
                                w=30, h=20, seed=60 + k)))
    a(("ovl_xor_2d", sb(cmd=CMD_ROP, rop=ROP_XOR, sx=10, sy=8, dx=15, dy=12, w=30, h=20, seed=70)))
    a(("ovl_ck_h", sb(cmd=CMD_CKCOPY, sx=10, sy=8, dx=13, dy=8, w=30, h=20,
                      key=1, imask=3, seed=71)))
    a(("ovl_same_place", sb(cmd=CMD_COPY, sx=10, sy=8, dx=10, dy=8, w=30, h=20, seed=72)))

    # --- Nhóm 7: Biên & Xử lý lỗi ---
    # Kịch bản: Width=0, Height=0, và phát lệnh START khi đang BUSY
    a(("zero_width", sb(cmd=CMD_COPY, sx=0, sy=0, dx=5, dy=5, w=0, h=10, seed=80)))
    a(("zero_height", sb(cmd=CMD_FILL, dx=5, dy=5, w=10, h=0, fill=0xFFFF, seed=81)))
    a(("start_while_busy", sb(cmd=CMD_FILL, dx=5, dy=5, w=20, h=20, fill=0x7777,
                              seed=82, extra_start=1)))

    # --- Nhóm 8: Đánh giá hiệu năng (Đo CPP cho từng loại operation) ---
    for nm, kw in [("perf_fill", dict(cmd=CMD_FILL, fill=0x1111)),
                   ("perf_copy", dict(cmd=CMD_COPY)),
                   ("perf_ck50", dict(cmd=CMD_CKCOPY, key=0, imask=1)),
                   ("perf_not_src", dict(cmd=CMD_ROP, rop=ROP_NOT_SRC)),
                   ("perf_not_dst", dict(cmd=CMD_ROP, rop=ROP_NOT_DST)),
                   ("perf_and", dict(cmd=CMD_ROP, rop=ROP_AND)),
                   ("perf_or", dict(cmd=CMD_ROP, rop=ROP_OR)),
                   ("perf_xor", dict(cmd=CMD_ROP, rop=ROP_XOR))]:
        a((nm, sep(sx=0, sy=0, dx=0, dy=0, w=60, h=40, seed=90, **kw)))
    return t


# ============================================================================
# 2. RANDOMIZED TESTS - Tọa độ, kích thước, màu, stride và ROP ngẫu nhiên
# ============================================================================
def rand_dim(rng, full):
    r = rng.random()
    if r < 0.04:
        return 0
    if r < 0.14:
        return 1
    if r < 0.80:
        return int(rng.integers(1, full // 2 + 1))
    return int(rng.integers(full // 2, int(1.6 * full)))


def rand_coord(rng, full):
    if rng.random() < 0.7:
        return int(rng.integers(0, full))
    return int(rng.integers(-full // 2, full + full // 2))


def rand_cmd(rng):
    cmd = int(rng.choice([0, 1, 2, 3], p=[0.25, 0.2, 0.2, 0.35]))
    rop = int(rng.integers(0, 9)) if cmd == CMD_ROP else 0
    ck = int(cmd == CMD_ROP and rng.random() < 0.4)
    imask = int(rng.choice([0xFFFF, 0xFFFF, 0xFF, 0x3, 0x1]))
    w, h = rand_dim(rng, W), rand_dim(rng, H)
    sx, sy, dx, dy = rand_coord(rng, W), rand_coord(rng, H), rand_coord(rng, W), rand_coord(rng, H)
    if rng.random() < 0.6:                       # Cùng framebuffer (ép các ca overlap)
        st = int(rng.choice([W, W, W + 8, 2 * W]))
        c = Cmd(cmd=cmd, rop=rop, ck_en=ck, sbase=0, dbase=0, sstride=st, dstride=st)
        if rng.random() < 0.6:
            mode = rng.integers(0, 4)
            ddx = int(rng.integers(-w - 1, w + 2))
            ddy = int(rng.integers(-h - 1, h + 2))
            dx = sx + (0 if mode == 1 else ddx)
            dy = sy + (0 if mode == 0 else ddy)
    else:                                        # Hai vùng nhớ tách rời
        c = Cmd(cmd=cmd, rop=rop, ck_en=ck, sbase=0, dbase=R1,
                sstride=int(rng.integers(W, 2 * W + 1)),
                dstride=int(rng.integers(W, 2 * W + 1)))
    c.sx, c.sy, c.dx, c.dy, c.w, c.h = sx, sy, dx, dy, w, h
    c.imask = imask
    c.seed = int(rng.integers(1, 2 ** 31))
    c.fill = int(rng.integers(0, 1 << 16))
    mem = init_image(c.seed, imask, MEM)
    if rng.random() < 0.7:
        c.key = int(mem[int(rng.integers(0, W * H))])
    else:
        c.key = int(rng.integers(0, 1 << 16)) & imask
    return c, mem


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="tests")
    ap.add_argument("--random", type=int, default=300)
    ap.add_argument("--seed", type=int, default=2026)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    idx = 0
    for item in directed():
        name, c = item[0], item[1]
        init = item[2] if len(item) > 2 else None
        write_test(a.out, idx, name, c, init=init)
        idx += 1
    rng = np.random.default_rng(a.seed)
    for k in range(a.random):
        c, mem = rand_cmd(rng)
        write_test(a.out, idx, "random_%04d" % k, c, init=mem)
        idx += 1
    with open(os.path.join(a.out, "count.txt"), "w") as f:
        f.write("%d\n" % idx)
    print("Da sinh %d test vao %s/ (directed=%d, random=%d)" % (idx, a.out, len(directed()), a.random))


if __name__ == "__main__":
    main()