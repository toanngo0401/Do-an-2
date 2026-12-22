#!/usr/bin/env python3
"""Mo hinh tham chieu BitBLT (golden model) - PW = 16.

Ngu nghia: ket qua = ket qua cua viec sao chep tu SNAPSHOT cua framebuffer ban dau
(tuong duong memmove). Memory la mang 1-D, pixel-addressed:
    A(x, y) = base + y * stride + x
"""
from dataclasses import dataclass
import numpy as np

CMD_COPY, CMD_FILL, CMD_CKCOPY, CMD_ROP = 0, 1, 2, 3
(ROP_COPY, ROP_AND, ROP_OR, ROP_XOR, ROP_NOT_SRC,
 ROP_NOT_DST, ROP_CLEAR, ROP_SET, ROP_NOOP) = range(9)
ERR_NONE, ERR_START_BUSY, ERR_BAD_CMD, ERR_OVL_UNSUP = 0, 1, 2, 3
MASK = 0xFFFF
CMD_NAMES = {0: "COPY", 1: "FILL", 2: "CKCOPY", 3: "ROP"}
ROP_NAMES = {0: "COPY", 1: "AND", 2: "OR", 3: "XOR", 4: "NOT_SRC",
             5: "NOT_DST", 6: "CLEAR", 7: "SET", 8: "NOOP"}


@dataclass
class Cmd:
    cmd: int = CMD_COPY
    rop: int = ROP_COPY
    ck_en: int = 0
    sbase: int = 0
    dbase: int = 0
    sx: int = 0
    sy: int = 0
    dx: int = 0
    dy: int = 0
    w: int = 0
    h: int = 0
    sstride: int = 64
    dstride: int = 64
    key: int = 0          # -1 : generator tu chon mot mau KHONG co trong anh
    fill: int = 0
    seed: int = 1
    imask: int = 0xFFFF
    extra_start: int = 0  # 1: TB phat them START khi BUSY (kiem tra ERROR)


@dataclass
class Stats:
    pixel: int = 0
    skip: int = 0
    src_rd: int = 0
    dst_rd: int = 0
    dst_wr: int = 0
    clipped: int = 0
    err: int = 0
    err_code: int = 0


# ---------------------------------------------------------------- decode
def needs_src(c):
    if c.cmd == CMD_FILL:
        return False
    if c.cmd in (CMD_COPY, CMD_CKCOPY):
        return True
    return c.rop in (ROP_COPY, ROP_AND, ROP_OR, ROP_XOR, ROP_NOT_SRC)


def needs_dst(c):
    return c.cmd == CMD_ROP and c.rop in (ROP_AND, ROP_OR, ROP_XOR, ROP_NOT_DST)


def eff_rop(c):
    return c.rop if c.cmd == CMD_ROP else ROP_COPY


def ck_eff(c):
    return needs_src(c) and (c.cmd == CMD_CKCOPY or (c.cmd == CMD_ROP and c.ck_en))


def is_noop(c):
    return c.cmd == CMD_ROP and c.rop == ROP_NOOP


def rop_apply(op, s, d):
    return {ROP_COPY: s, ROP_AND: s & d, ROP_OR: s | d, ROP_XOR: s ^ d,
            ROP_NOT_SRC: ~s & MASK, ROP_NOT_DST: ~d & MASK,
            ROP_CLEAR: 0, ROP_SET: MASK, ROP_NOOP: d}[op]


# ---------------------------------------------------------------- image
def init_image(seed, imask, depth):
    """LCG 32 bit - TB (SystemVerilog) sinh y het cung day so."""
    out = np.empty(depth, dtype=np.uint16)
    s = seed & 0xFFFFFFFF
    for i in range(depth):
        s = (s * 1664525 + 1013904223) & 0xFFFFFFFF
        out[i] = (s >> 16) & imask
    return out


# ---------------------------------------------------------------- clipping
def clip(c, W, H):
    """Tra ve (imin, we, jmin, he): rectangle hieu dung theo offset trong rect yeu cau."""
    sx, sy = (c.sx, c.sy) if needs_src(c) else (0, 0)
    imin = max(0, -sx, -c.dx)
    imax = min(c.w, W - sx, W - c.dx)
    jmin = max(0, -sy, -c.dy)
    jmax = min(c.h, H - sy, H - c.dy)
    return imin, max(0, imax - imin), jmin, max(0, jmax - jmin)


def clipped_flag(c, we, he):
    if c.w == 0 or c.h == 0:
        return 0
    return int(we != c.w or he != c.h)


def linear_ok(c, we):
    """Hai stride bang nhau va khong tu gap dia chi => xu ly nhu memmove."""
    return c.sstride == c.dstride and we <= c.sstride


def _start_addr(c, W, H):
    imin, we, jmin, he = clip(c, W, H)
    s_min = c.sbase + (c.sy + jmin) * c.sstride + (c.sx + imin)
    d_min = c.dbase + (c.dy + jmin) * c.dstride + (c.dx + imin)
    return s_min, d_min, we, he


def is_unsupported_overlap(c, W, H):
    """Chi tu choi khi khoang dia chi giao nhau VA khong the dung quy tac memmove."""
    if not needs_src(c):
        return False
    s_min, d_min, we, he = _start_addr(c, W, H)
    if we == 0 or he == 0 or linear_ok(c, we):
        return False
    s_max = s_min + (he - 1) * c.sstride + (we - 1)
    d_max = d_min + (he - 1) * c.dstride + (we - 1)
    return (s_min <= d_max) and (d_min <= s_max)


# ---------------------------------------------------------------- golden
def _pixel_result(c, s, d):
    """Tra ve (ghi_hay_khong, gia_tri, skip)."""
    if ck_eff(c) and s == c.key:
        return False, 0, True
    if is_noop(c):
        return False, 0, False
    if c.cmd == CMD_FILL:
        return True, c.fill & MASK, False
    return True, rop_apply(eff_rop(c), s, d), False


def bitblt(mem, c, W, H):
    """Golden: doc tu snapshot. Tra ve (mem_moi, Stats)."""
    snap = mem.copy()
    out = mem.copy()
    st = Stats()
    if c.cmd > 3 or (c.cmd == CMD_ROP and c.rop > 8):
        st.err = 1
        st.err_code = ERR_BAD_CMD
        return out, st
    if is_unsupported_overlap(c, W, H):
        st.err = 1
        st.err_code = ERR_OVL_UNSUP
        return out, st
    if c.extra_start:
        st.err = 1
        st.err_code = ERR_START_BUSY
    imin, we, jmin, he = clip(c, W, H)
    st.clipped = clipped_flag(c, we, he)
    ns, nd = needs_src(c), needs_dst(c)
    for j in range(jmin, jmin + he):
        for i in range(imin, imin + we):
            d_addr = c.dbase + (c.dy + j) * c.dstride + (c.dx + i)
            s = int(snap[c.sbase + (c.sy + j) * c.sstride + (c.sx + i)]) if ns else 0
            d = int(snap[d_addr]) if nd else 0
            wr, val, skip = _pixel_result(c, s, d)
            st.pixel += 1
            st.src_rd += int(ns)
            st.dst_rd += int(nd)
            if skip:
                st.skip += 1
            elif wr:
                st.dst_wr += 1
                out[d_addr] = val
    return out, st


def scan_direction(c, W=320, H=240):
    """Quy tac chon huong quet (giong RTL): dich nam sau nguon thi quet nguoc."""
    s_min, d_min, we, he = _start_addr(c, W, H)
    rev = bool(needs_src(c) and we and he and linear_ok(c, we) and d_min > s_min)
    return rev, rev


def bitblt_hw_scan(mem, c, W, H):
    """Mo phong DUNG thuat toan RTL: quet tuan tu, doc/ghi truc tiep tren memory.
    Dung de chung minh quy tac huong quet == snapshot (xem test_model.py)."""
    m = mem.copy()
    if is_unsupported_overlap(c, W, H):
        return m
    imin, we, jmin, he = clip(c, W, H)
    rev_x, rev_y = scan_direction(c, W, H)
    js = range(jmin + he - 1, jmin - 1, -1) if rev_y else range(jmin, jmin + he)
    is_ = list(range(imin + we - 1, imin - 1, -1)) if rev_x else list(range(imin, imin + we))
    ns, nd = needs_src(c), needs_dst(c)
    for j in js:
        for i in is_:
            d_addr = c.dbase + (c.dy + j) * c.dstride + (c.dx + i)
            s = int(m[c.sbase + (c.sy + j) * c.sstride + (c.sx + i)]) if ns else 0
            d = int(m[d_addr]) if nd else 0
            wr, val, _ = _pixel_result(c, s, d)
            if wr:
                m[d_addr] = val
    return m