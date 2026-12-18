import os
import numpy as np
from bitblt_ref import *

W, H = 320, 240
MEM = 4 * W * H
R1 = 2 * W * H

def make_demo_mem():
    mem = np.zeros(MEM, dtype=np.uint16)
    # 1. Tô nền Destination (R1) màu xanh dương đậm (RGB565: 0x0015) + lưới trắng mờ
    for y in range(H):
        for x in range(W):
            mem[R1 + y * W + x] = 0x0843 if (x % 20 == 0 or y % 20 == 0) else 0x0015

    # 2. Vẽ Sprite ở Source (base 0) kích thước 80x80: nền đen (0x0000 - Color Key),
    #    ở giữa là hình tròn đỏ (0xF800) và viền vuông vàng (0xFFE0)
    for y in range(80):
        for x in range(80):
            color = 0x0000  # Màu trong suốt (Color Key)
            if x < 5 or x >= 75 or y < 5 or y >= 75:
                color = 0xFFE0  # Viền vàng
            elif (x - 40)**2 + (y - 40)**2 <= 25**2:
                color = 0xF800  # Hình tròn đỏ ở tâm
            mem[y * W + x] = color
    return mem

def save_case(outdir, idx, name, c, mem):
    d = os.path.join(outdir, f"t{idx:04d}")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "init.hex"), "w") as f:
        for v in mem:
            f.write(f"{int(v):04x}\n")
    out, st = bitblt(mem, c, W, H)
    fields = [c.cmd, c.rop, c.ck_en, c.sbase, c.dbase,
              c.sx & 0xFFFF, c.sy & 0xFFFF, c.dx & 0xFFFF, c.dy & 0xFFFF,
              c.w, c.h, c.sstride, c.dstride, c.key & 0xFFFF, c.fill & 0xFFFF,
              0, 0xFFFF, 0]
    with open(os.path.join(d, "cmd.txt"), "w") as f:
        f.write(" ".join(f"{v:x}" for v in fields) + "\n")
    with open(os.path.join(d, "expect.txt"), "w") as f:
        f.write(f"{st.pixel} {st.skip} {st.src_rd} {st.dst_rd} {st.dst_wr} {st.clipped} {st.err}\n")
    with open(os.path.join(d, "golden.diff"), "w") as f:
        for a in np.nonzero(out != mem)[0]:
            f.write(f"{a:x} {out[a]:04x}\n")
    with open(os.path.join(d, "name.txt"), "w") as f:
        f.write(name + "\n")

if __name__ == "__main__":
    out_dir = r"C:/Users/ngoth/Documents/Doan2/Project/bitblt_2d/bitblt_2d.sim/sim_1/behav/xsim/demo_tests"
    os.makedirs(out_dir, exist_ok=True)
    mem = make_demo_mem()

    cases = [
        # 1. COPY khối 80x80 (kèm cả nền đen của sprite)
        ("demo_copy", Cmd(cmd=CMD_COPY, sbase=0, dbase=R1, sx=0, sy=0, dx=40, dy=40, w=80, h=80, sstride=W, dstride=W)),
        # 2. COLORKEY_COPY (lọc bỏ nền đen 0x0000, chỉ hiện viền vàng + tròn đỏ đè lên lưới xanh)
        ("demo_colorkey", Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=R1, sx=0, sy=0, dx=160, dy=40, w=80, h=80, sstride=W, dstride=W, key=0x0000)),
        # 3. FILL tô hình chữ nhật màu xanh lá (0x07E0)
        ("demo_fill", Cmd(cmd=CMD_FILL, sbase=0, dbase=R1, dx=40, dy=140, w=100, h=60, sstride=W, dstride=W, fill=0x07E0)),
        # 4. CLIPPING (copy sprite tràn ra góc dưới-phải màn hình)
        ("demo_clip_br", Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=R1, sx=0, sy=0, dx=270, dy=190, w=80, h=80, sstride=W, dstride=W, key=0x0000)),
    ]

    for i, (name, c) in enumerate(cases):
        save_case(out_dir, i, name, c, mem)
    with open(os.path.join(out_dir, "count.txt"), "w") as f:
        f.write(f"{len(cases)}\n")
    print("Da tao xong 4 test minh hoa tai:", out_dir)