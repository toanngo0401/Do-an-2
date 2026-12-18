#!/usr/bin/env python3
"""Xuat Before | After(RTL) | After(Golden) | Diff thanh PNG.
   python model/fb2png.py visual/t0000 --width 320 --height 240 [--stride 320]"""
import argparse, os
import numpy as np
from PIL import Image, ImageDraw
from compare import load_hex, golden


def rgb565(a, w, h, stride):
    v = a[:h * stride].reshape(h, stride)[:, :w].astype(np.uint32)
    r, g, b = (v >> 11) & 31, (v >> 5) & 63, v & 31
    rgb = np.stack([(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)], -1)
    return Image.fromarray(rgb.astype(np.uint8), "RGB")


def make(d, w, h, stride, depth):
    before, gold = golden(d, depth)
    panels = [("Before", rgb565(before, w, h, stride))]
    rp = os.path.join(d, "rtl_fb.hex")
    rtl = load_hex(rp, depth) if os.path.exists(rp) else None
    if rtl is not None:
        panels.append(("After (RTL)", rgb565(rtl, w, h, stride)))
    panels.append(("After (golden)", rgb565(gold, w, h, stride)))
    if rtl is not None:
        diff = (rtl[:h * stride].reshape(h, stride)[:, :w] !=
                gold[:h * stride].reshape(h, stride)[:, :w])
        img = np.zeros((h, w, 3), np.uint8)
        img[diff] = (255, 0, 0)
        panels.append(("Diff (red = sai)", Image.fromarray(img)))
    gap, top = 8, 18
    canvas = Image.new("RGB", (len(panels) * (w + gap), h + top), (30, 30, 30))
    dr = ImageDraw.Draw(canvas)
    for k, (title, im) in enumerate(panels):
        canvas.paste(im, (k * (w + gap), top))
        dr.text((k * (w + gap) + 2, 3), title, fill=(255, 255, 255))
    out = os.path.join(d, "compare.png")
    canvas.save(out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--width", type=int, default=64)
    ap.add_argument("--height", type=int, default=48)
    ap.add_argument("--stride", type=int, default=0)
    ap.add_argument("--mem", type=int, default=0)
    a = ap.parse_args()
    depth = a.mem or 4 * a.width * a.height
    print(make(a.dir, a.width, a.height, a.stride or a.width, depth))
