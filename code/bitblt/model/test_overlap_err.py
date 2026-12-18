import numpy as np
from bitblt_ref import (
    CMD_COPY, CMD_FILL, CMD_ROP, ROP_NOOP,
    ERR_NONE, ERR_OVL_UNSUP,
    Cmd, init_image, bitblt
)


def test_diff_base_overlap_raises_err3():
    W, H = 64, 48
    mem = init_image(seed=42, imask=0xFFFF, depth=8192)
    c = Cmd(cmd=CMD_COPY, sbase=0, dbase=100, sx=0, sy=0, dx=0, dy=0, w=8, h=4, sstride=64, dstride=64)
    out, st = bitblt(mem, c, W, H)
    assert st.err == 1
    assert st.err_code == ERR_OVL_UNSUP
    assert st.dst_wr == 0
    assert np.array_equal(out, mem)


def test_diff_stride_overlap_raises_err3():
    W, H = 64, 48
    mem = init_image(seed=7, imask=0xFFFF, depth=8192)
    c = Cmd(cmd=CMD_COPY, sbase=0, dbase=0, sx=0, sy=0, dx=1, dy=1, w=8, h=8, sstride=64, dstride=32)
    out, st = bitblt(mem, c, W, H)
    assert st.err == 1
    assert st.err_code == ERR_OVL_UNSUP
    assert np.array_equal(out, mem)


def test_diff_base_disjoint_succeeds():
    W, H = 64, 48
    mem = init_image(seed=99, imask=0xFFFF, depth=8192)
    c = Cmd(cmd=CMD_COPY, sbase=0, dbase=4096, sx=0, sy=0, dx=0, dy=0, w=16, h=16, sstride=64, dstride=64)
    out, st = bitblt(mem, c, W, H)
    assert st.err == 0
    assert st.err_code == ERR_NONE
    assert st.dst_wr == 256


def test_fill_and_noop_ignore_overlap():
    W, H = 64, 48
    mem = init_image(seed=11, imask=0xFFFF, depth=8192)
    c_fill = Cmd(cmd=CMD_FILL, sbase=0, dbase=10, dx=0, dy=0, w=8, h=4, sstride=64, dstride=32, fill=0x1234)
    _, st_fill = bitblt(mem, c_fill, W, H)
    assert st_fill.err == 0

    c_noop = Cmd(cmd=CMD_ROP, rop=ROP_NOOP, sbase=0, dbase=10, sx=0, sy=0, dx=0, dy=0, w=8, h=4, sstride=64, dstride=32)
    _, st_noop = bitblt(mem, c_noop, W, H)
    assert st_noop.err == 0