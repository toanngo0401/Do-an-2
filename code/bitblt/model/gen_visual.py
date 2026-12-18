#!/usr/bin/env python3
"""Sinh bo test truc quan 320x240 (anh RGB565 that) -> visual/tNNNN/.
Chay TB voi:  xelab ... -generic_top WFB=320 -generic_top HFB=240
              xsim ... -testplusarg DIR=visual -testplusarg DUMP
Sau do: python model/fb2png.py visual/t0000 --width 320 --height 240"""
import argparse, os
import numpy as np
from bitblt_ref import *
from gen_tests import cmd_line


def c565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def make_images(W, H, MEM):
    mem = np.zeros(MEM, dtype=np.uint16)
    yy, xx = np.mgrid[0:H, 0:W]
    r, g, b = xx * 255 // W, yy * 255 // H, 255 - (xx + yy) * 255 // (W + H)
    img = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
    for cx, cy, rad, col in [(80, 70, 40, c565(255, 255, 0)), (230, 150, 55, c565(255, 255, 255)),
                             (150, 190, 25, c565(0, 0, 0))]:
        img[(xx - cx) ** 2 + (yy - cy) ** 2 < rad * rad] = col
    img[10:30, 10:W - 10:2] = c565(0, 0, 0)
    mem[:W * H] = img.reshape(-1)
    # sprite 64x64 (stride 64) o vung 2: nen magenta = color key
    R1 = 2 * W * H
    key = c565(255, 0, 255)
    sp = np.full((64, 64), key, dtype=np.uint16)
    s_y, s_x = np.mgrid[0:64, 0:64]
    sp[(s_x - 32) ** 2 + (s_y - 32) ** 2 < 28 ** 2] = c565(255, 200, 0)
    sp[(s_x - 22) ** 2 + (s_y - 24) ** 2 < 16] = 0
    sp[(s_x - 42) ** 2 + (s_y - 24) ** 2 < 16] = 0
    sp[(s_y > 40) & (s_y < 46) & (s_x > 18) & (s_x < 46)] = c565(200, 0, 0)
    mem[R1:R1 + 64 * 64] = sp.reshape(-1)
    return mem, key, R1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="visual")
    ap.add_argument("--width", type=int, default=320)
    ap.add_argument("--height", type=int, default=240)
    a = ap.parse_args()
    W, H = a.width, a.height
    MEM = 4 * W * H
    mem, key, R1 = make_images(W, H, MEM)
    ops = [
        ("copy", Cmd(cmd=CMD_COPY, sx=20, sy=20, dx=180, dy=120, w=100, h=80)),
        ("fill", Cmd(cmd=CMD_FILL, dx=200, dy=30, w=80, h=60, fill=0xF800)),
        ("sprite_colorkey", Cmd(cmd=CMD_CKCOPY, sbase=R1, sstride=64, sx=0, sy=0, dx=120, dy=100,
                                w=64, h=64, key=key)),
        ("sprite_no_key", Cmd(cmd=CMD_COPY, sbase=R1, sstride=64, sx=0, sy=0, dx=120, dy=100, w=64, h=64)),
        ("xor", Cmd(cmd=CMD_ROP, rop=ROP_XOR, sx=0, sy=0, dx=60, dy=50, w=150, h=100)),
        ("clip_4_sides", Cmd(cmd=CMD_FILL, dx=-40, dy=190, w=120, h=80, fill=0x07E0)),
        ("overlap_scroll", Cmd(cmd=CMD_COPY, sx=0, sy=0, dx=10, dy=8, w=300, h=200)),
        ("not_dst", Cmd(cmd=CMD_ROP, rop=ROP_NOT_DST, dx=100, dy=60, w=120, h=90)),
    ]
    os.makedirs(a.out, exist_ok=True)
    for idx, (name, c) in enumerate(ops):
        c.sstride = c.sstride if c.sbase else W
        c.dstride = W
        d = os.path.join(a.out, "t%04d" % idx)
        os.makedirs(d, exist_ok=True)
        out, st = bitblt(mem, c, W, H)
        with open(os.path.join(d, "init.hex"), "w") as f:
            f.write("\n".join("%04x" % v for v in mem) + "\n")
        with open(os.path.join(d, "cmd.txt"), "w") as f:
            f.write(cmd_line(c) + "\n")
        with open(os.path.join(d, "expect.txt"), "w") as f:
            f.write("%d %d %d %d %d %d %d\n" % (st.pixel, st.skip, st.src_rd, st.dst_rd,
                                                st.dst_wr, st.clipped, st.err))
        with open(os.path.join(d, "golden.diff"), "w") as f:
            for ad in np.nonzero(out != mem)[0]:
                f.write("%x %04x\n" % (ad, out[ad]))
        open(os.path.join(d, "name.txt"), "w").write(name + "\n")
    open(os.path.join(a.out, "count.txt"), "w").write("%d\n" % len(ops))
    print("Da sinh %d test truc quan vao %s/ (%dx%d)" % (len(ops), a.out, W, H))


if __name__ == "__main__":
    main()
