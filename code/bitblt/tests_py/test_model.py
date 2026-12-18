"""Chay: python -m pytest tests_py   (hoac: python tests_py/test_model.py)"""
import os, sys, subprocess, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "model"))
from bitblt_ref import *
import gen_tests as g

W, H, MEM = g.W, g.H, g.MEM


def run(c, seed=1, imask=0xFFFF):
    mem = init_image(seed, imask, MEM)
    out, st = bitblt(mem, c, W, H)
    return mem, out, st


def test_copy_1x1():
    c = Cmd(cmd=CMD_COPY, sx=2, sy=3, dx=10, dy=11, w=1, h=1, sstride=W, dstride=W)
    mem, out, st = run(c)
    assert out[11 * W + 10] == mem[3 * W + 2]
    assert st.pixel == 1 and st.dst_wr == 1 and st.src_rd == 1 and st.dst_rd == 0
    assert (out != mem).sum() <= 1


def test_fill_no_src_read():
    c = Cmd(cmd=CMD_FILL, dx=5, dy=6, w=4, h=3, fill=0xABCD, sstride=W, dstride=W)
    mem, out, st = run(c)
    assert st.src_rd == 0 and st.dst_rd == 0 and st.dst_wr == 12
    assert all(out[(6 + j) * W + 5 + i] == 0xABCD for j in range(3) for i in range(4))


def test_colorkey_all_match_no_write():
    c = Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=g.R1, sstride=W, dstride=W, w=8, h=8, key=0)
    mem = init_image(1, 0, MEM)
    out, st = bitblt(mem, c, W, H)
    assert st.skip == 64 and st.dst_wr == 0 and (out == mem).all()


def test_rop_xor_counts():
    c = Cmd(cmd=CMD_ROP, rop=ROP_XOR, sx=0, sy=0, dx=30, dy=20, w=5, h=5, sstride=W, dstride=W)
    mem, out, st = run(c)
    assert st.src_rd == 25 and st.dst_rd == 25 and st.dst_wr == 25
    assert out[20 * W + 30] == mem[0] ^ mem[20 * W + 30]


def test_clip_flags():
    c = Cmd(cmd=CMD_FILL, dx=-5, dy=0, w=10, h=2, sstride=W, dstride=W)
    _, _, st = run(c)
    assert st.clipped == 1 and st.pixel == 10          # 5 cot x 2 hang
    c = Cmd(cmd=CMD_COPY, sx=0, sy=0, dx=W + 5, dy=0, w=4, h=4, sstride=W, dstride=W)
    _, _, st = run(c)
    assert st.clipped == 1 and st.pixel == 0
    c = Cmd(cmd=CMD_COPY, w=0, h=5, sstride=W, dstride=W)
    _, _, st = run(c)
    assert st.clipped == 0 and st.pixel == 0


def test_no_access_outside_fb():
    """Moi dia chi duoc ghi nam trong vung framebuffer hop le."""
    rng = np.random.default_rng(5)
    for _ in range(200):
        c, mem = g.rand_cmd(rng)
        out, st = bitblt(mem, c, W, H)
        for a in np.nonzero(out != mem)[0]:
            row, col = divmod(int(a) - c.dbase, c.dstride)
            assert 0 <= row < H and 0 <= col < W


def test_hw_scan_equals_snapshot():
    """Quy tac chon huong quet cua RTL cho ket qua == snapshot (ke ca overlap)."""
    rng = np.random.default_rng(7)
    n_overlap = 0
    for _ in range(600):
        c, mem = g.rand_cmd(rng)
        a, _ = bitblt(mem, c, W, H)
        b = bitblt_hw_scan(mem, c, W, H)
        assert (a == b).all(), c
        if c.sbase == c.dbase and abs(c.dx - c.sx) < c.w and abs(c.dy - c.sy) < c.h:
            n_overlap += 1
    assert n_overlap > 50


def test_wrong_direction_would_fail():
    """Test co suc nang: quet sai huong cho ket qua sai."""
    c = Cmd(cmd=CMD_COPY, sx=10, sy=8, dx=13, dy=8, w=30, h=5, sstride=W, dstride=W)
    mem = init_image(3, 0xFFFF, MEM)
    good, _ = bitblt(mem, c, W, H)
    bad = mem.copy()
    for j in range(5):
        for i in range(30):           # luon quet trai->phai (SAI khi dst > src)
            bad[(8 + j) * W + 13 + i] = bad[(8 + j) * W + 10 + i]
    assert (good != bad).any()


def test_generator_smoke():
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "t")
        subprocess.check_call([sys.executable, os.path.join(HERE, "..", "model", "gen_tests.py"),
                               "--out", out, "--random", "5"], stdout=subprocess.DEVNULL)
        n = int(open(os.path.join(out, "count.txt")).read())
        assert n == len(g.directed()) + 5
        assert len(open(os.path.join(out, "t0000", "cmd.txt")).read().split()) == 18


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn(); print("PASS", name)
            except Exception as e:
                fails += 1; print("FAIL", name, repr(e))
    sys.exit(1 if fails else 0)
