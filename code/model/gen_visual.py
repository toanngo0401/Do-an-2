#!/usr/bin/env python3
"""Sinh 9 kich ban kiem chung truc quan 320x240 cho tb_bitblt.
   python model/gen_visual.py --out visual"""
import argparse, os
import numpy as np
from bitblt_ref import (CMD_COPY, CMD_FILL, CMD_CKCOPY, CMD_ROP, ROP_XOR,
                        ROP_NOT_DST, Cmd, bitblt)

W, H = 320, 240
MEM = 4 * W * H
SPR = 2 * W * H          # vung dem chua sprite 64x64
KEY = 0xF81F             # magenta


def pack(r, g, b):
    return (((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)).astype(np.uint16)


def paint(img, mask, rgb):
    img[mask] = rgb


def background():
    y, x = np.mgrid[0:H, 0:W]
    img = np.stack([x * 255 // (W - 1), y * 255 // (H - 1),
                    255 - (x * 255 // (W - 1) + y * 255 // (H - 1)) // 2], -1)
    for cx, cy, r, c in [(80, 70, 40, (255, 255, 0)), (230, 150, 55, (255, 255, 255)),
                         (150, 190, 25, (0, 0, 0))]:
        paint(img, (x - cx) ** 2 + (y - cy) ** 2 <= r * r, c)
    band = (x >= 10) & (x < 310) & (y >= 10) & (y < 30)
    paint(img, band & (x % 2 == 0), (0, 0, 0))
    paint(img, band & (x % 2 == 1), (64, 64, 64))
    return pack(img[..., 0], img[..., 1], img[..., 2])


def sprite():
    y, x = np.mgrid[0:64, 0:64]
    img = np.zeros((64, 64, 3), dtype=np.int64)
    img[:] = (255, 0, 255)
    paint(img, (x - 32) ** 2 + (y - 32) ** 2 <= 28 ** 2, (255, 200, 0))
    for ex in (22, 42):
        paint(img, (x - ex) ** 2 + (y - 24) ** 2 <= 16, (0, 0, 0))
    paint(img, (x >= 19) & (x < 46) & (y >= 41) & (y < 46), (200, 0, 0))
    return pack(img[..., 0], img[..., 1], img[..., 2])


def cmd(**kw):
    return Cmd(sstride=W, dstride=W, **kw)


CASES = [   # thu tu va tham so khop chu thich Hinh trong chuong 4
    ("copy",    cmd(cmd=CMD_COPY, sx=20, sy=20, dx=180, dy=120, w=100, h=80)),
    ("fill",    cmd(cmd=CMD_FILL, dx=200, dy=30, w=80, h=60, fill=0xF800)),
    ("ck",      cmd(cmd=CMD_CKCOPY, sbase=SPR, dx=120, dy=100, w=64, h=64, key=KEY)),
    ("nokey",   cmd(cmd=CMD_COPY, sbase=SPR, dx=120, dy=100, w=64, h=64)),
    ("xor",     cmd(cmd=CMD_ROP, rop=ROP_XOR, dx=60, dy=50, w=150, h=100)),
    ("clip",    cmd(cmd=CMD_FILL, dx=-40, dy=190, w=120, h=80, fill=0x07E0)),
    ("overlap", cmd(cmd=CMD_COPY, dx=10, dy=8, w=300, h=200)),
    ("notdst",  cmd(cmd=CMD_ROP, rop=ROP_NOT_DST, dx=100, dy=60, w=120, h=90)),
    ("clip_rt", cmd(cmd=CMD_FILL, dx=260, dy=-30, w=100, h=80, fill=0x07E0)),
]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="visual")
    a = ap.parse_args()
    mem = np.zeros(MEM, dtype=np.uint16)
    mem[:W * H] = background().reshape(-1)
    for row, line in enumerate(sprite()):
        mem[SPR + row * W: SPR + row * W + 64] = line
    for idx, (name, c) in enumerate(CASES):
        d = os.path.join(a.out, "t%04d" % idx)
        os.makedirs(d, exist_ok=True)
        out, st = bitblt(mem, c, W, H)
        f = [c.cmd, c.rop, c.ck_en, c.sbase, c.dbase, c.sx & 0xFFFF, c.sy & 0xFFFF,
             c.dx & 0xFFFF, c.dy & 0xFFFF, c.w, c.h, c.sstride, c.dstride,
             c.key & 0xFFFF, c.fill & 0xFFFF, c.seed, c.imask, c.extra_start]
        with open(os.path.join(d, "cmd.txt"), "w") as fp:
            fp.write(" ".join("%x" % v for v in f) + "\n")
        with open(os.path.join(d, "expect.txt"), "w") as fp:
            fp.write("%d %d %d %d %d %d %d\n" % (st.pixel, st.skip, st.src_rd, st.dst_rd,
                     st.dst_wr, st.clipped, st.err_code if st.err else 0))
        np.savetxt(os.path.join(d, "init.hex"), mem, fmt="%04x")
        with open(os.path.join(d, "golden.diff"), "w") as fp:
            for k in np.nonzero(out != mem)[0]:
                fp.write("%x %04x\n" % (k, out[k]))
        with open(os.path.join(d, "name.txt"), "w") as fp:
            fp.write("vis_" + name + "\n")
    with open(os.path.join(a.out, "count.txt"), "w") as fp:
        fp.write("%d\n" % len(CASES))
    print("Da sinh %d kich ban trong %s/" % (len(CASES), a.out))
