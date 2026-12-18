import os
import numpy as np
from bitblt_ref import *

W, H = 320, 240
MEM = 4 * W * H
R1 = 2 * W * H  # Base của vùng nhớ thứ hai

def make_rich_canvas():
    """Tạo bộ nhớ mẫu có họa tiết rõ nét:
       - Base 0 (Source): Chứa sprite 80x80 (viền vàng, tròn đỏ, nền đen 0x0000)
         và một khối họa tiết sọc màu tại (120, 40) để test Overlap trực tiếp.
       - Base R1 (Destination): Nền xanh dương đậm (0x0015) có lưới ô vuông 20x20
         kèm một dải màu lục lam (0x07FF) ở giữa để thấy rõ hiệu ứng các phép ROP (AND, OR, XOR).
    """
    mem = np.zeros(MEM, dtype=np.uint16)

    # 1. Vẽ nền Destination (R1): Lưới xanh dương + thanh ngang màu lục lam (Cyan) ở vùng giữa
    for y in range(H):
        for x in range(W):
            if 100 <= x <= 220 and 70 <= y <= 170:
                mem[R1 + y * W + x] = 0x07FF  # Vùng nền Cyan sáng để test ROP
            elif x % 20 == 0 or y % 20 == 0:
                mem[R1 + y * W + x] = 0x18E3  # Đường kẻ lưới xám sáng
            else:
                mem[R1 + y * W + x] = 0x0012  # Nền xanh dương đậm

    # 2. Vẽ Sprite chuẩn tại Source (0, 0) kích thước 80x80
    for y in range(80):
        for x in range(80):
            color = 0x0000  # Màu khóa trong suốt (Đen)
            if x < 5 or x >= 75 or y < 5 or y >= 75:
                color = 0xFFE0  # Viền vuông màu vàng
            elif (x - 40)**2 + (y - 40)**2 <= 24**2:
                color = 0xF800  # Hình tròn màu đỏ ở tâm
            mem[y * W + x] = color

    # 3. Vẽ Sprite bàn cờ xen kẽ 1-0-1-0 tại Source (100, 0) kích thước 80x80
    for y in range(80):
        for x in range(80):
            is_key = ((x // 4) + (y // 4)) % 2 == 0
            mem[y * W + (100 + x)] = 0x0000 if is_key else 0xF81F  # Đen xen kẽ Hồng cánh sen

    # 4. Vẽ đối tượng mẫu ngay trên R1 tại (60, 60) kích thước 70x70 (để test Overlap cùng buffer)
    for y in range(70):
        for x in range(70):
            c = 0x07E0  # Nền xanh lá
            if x < 6 or x >= 64 or y < 6 or y >= 64:
                c = 0xFFFF  # Viền trắng
            elif abs(x - 35) < 8 or abs(y - 35) < 8:
                c = 0xF800  # Chữ thập đỏ ở giữa (rất dễ nhận biết nếu bị ghi đè sai hướng!)
            mem[R1 + (60 + y) * W + (60 + x)] = c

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
    out_dir = r"C:/Users/ngoth/Documents/Doan2/Project/bitblt_2d/bitblt_2d.sim/sim_1/behav/xsim/visual_suite"
    os.makedirs(out_dir, exist_ok=True)
    mem = make_rich_canvas()

    cases = [
        # --- 1. COPY & STRIDE ---
        ("01_copy_block",      Cmd(cmd=CMD_COPY, sbase=0, dbase=R1, sx=0, sy=0, dx=180, dy=20, w=80, h=80, sstride=W, dstride=W)),
        ("02_copy_diff_stride",Cmd(cmd=CMD_COPY, sbase=0, dbase=R1, sx=0, sy=0, dx=180, dy=130, w=80, h=40, sstride=2*W, dstride=W)),

        # --- 2. FILL ---
        ("03_fill_rect",       Cmd(cmd=CMD_FILL, sbase=0, dbase=R1, dx=180, dy=140, w=110, h=70, sstride=W, dstride=W, fill=0xFD20)), # Màu cam

        # --- 3. COLOR KEYING ---
        ("04_ck_transparent",  Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=R1, sx=0, sy=0, dx=180, dy=20, w=80, h=80, sstride=W, dstride=W, key=0x0000)),
        ("05_ck_no_match",     Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=R1, sx=0, sy=0, dx=180, dy=20, w=80, h=80, sstride=W, dstride=W, key=0x1234)),
        ("06_ck_checkerboard", Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=R1, sx=100, sy=0, dx=180, dy=80, w=80, h=80, sstride=W, dstride=W, key=0x0000)),

        # --- 4. RASTER OPERATIONS (ROP) trên vùng giao nền Cyan (0x07FF) ---
        ("07_rop_and",         Cmd(cmd=CMD_ROP, rop=ROP_AND,     sbase=0, dbase=R1, sx=0, sy=0, dx=130, dy=80, w=80, h=80, sstride=W, dstride=W)),
        ("08_rop_or",          Cmd(cmd=CMD_ROP, rop=ROP_OR,      sbase=0, dbase=R1, sx=0, sy=0, dx=130, dy=80, w=80, h=80, sstride=W, dstride=W)),
        ("09_rop_xor",         Cmd(cmd=CMD_ROP, rop=ROP_XOR,     sbase=0, dbase=R1, sx=0, sy=0, dx=130, dy=80, w=80, h=80, sstride=W, dstride=W)),
        ("10_rop_not_src",     Cmd(cmd=CMD_ROP, rop=ROP_NOT_SRC, sbase=0, dbase=R1, sx=0, sy=0, dx=130, dy=80, w=80, h=80, sstride=W, dstride=W)),
        ("11_rop_not_dst",     Cmd(cmd=CMD_ROP, rop=ROP_NOT_DST, sbase=0, dbase=R1, sx=0, sy=0, dx=130, dy=80, w=80, h=80, sstride=W, dstride=W)),
        ("12_rop_clear",       Cmd(cmd=CMD_ROP, rop=ROP_CLEAR,   sbase=0, dbase=R1, sx=0, sy=0, dx=130, dy=80, w=80, h=80, sstride=W, dstride=W)),

        # --- 5. CLIPPING 4 BIÊN ---
        ("13_clip_left",       Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=R1, sx=0, sy=0, dx=-35, dy=80,  w=80, h=80, sstride=W, dstride=W, key=0x0000)),
        ("14_clip_right",      Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=R1, sx=0, sy=0, dx=275, dy=80,  w=80, h=80, sstride=W, dstride=W, key=0x0000)),
        ("15_clip_top",        Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=R1, sx=0, sy=0, dx=140, dy=-35, w=80, h=80, sstride=W, dstride=W, key=0x0000)),
        ("16_clip_bottom",     Cmd(cmd=CMD_CKCOPY, sbase=0, dbase=R1, sx=0, sy=0, dx=140, dy=195, w=80, h=80, sstride=W, dstride=W, key=0x0000)),
        ("17_clip_all4",       Cmd(cmd=CMD_FILL,   sbase=0, dbase=R1, dx=-20, dy=-20, w=W+40, h=H+40, sstride=W, dstride=W, fill=0xF81F)),

        # --- 6. OVERLAPPING RECTANGLE (Cùng buffer R1, di chuyển khối chữ thập tại (60,60)) ---
        ("18_ovl_h_after",     Cmd(cmd=CMD_COPY, sbase=R1, dbase=R1, sx=60, sy=60, dx=85, dy=60, w=70, h=70, sstride=W, dstride=W)),
        ("19_ovl_v_after",     Cmd(cmd=CMD_COPY, sbase=R1, dbase=R1, sx=60, sy=60, dx=60, dy=85, w=70, h=70, sstride=W, dstride=W)),
        ("20_ovl_2d_pp",       Cmd(cmd=CMD_COPY, sbase=R1, dbase=R1, sx=60, sy=60, dx=85, dy=85, w=70, h=70, sstride=W, dstride=W)),
        ("21_ovl_2d_mm",       Cmd(cmd=CMD_COPY, sbase=R1, dbase=R1, sx=60, sy=60, dx=35, dy=35, w=70, h=70, sstride=W, dstride=W)),
    ]

    for i, (name, c) in enumerate(cases):
        save_case(out_dir, i, name, c, mem)
    with open(os.path.join(out_dir, "count.txt"), "w") as f:
        f.write(f"{len(cases)}\n")
    print(f"Da sinh xong {len(cases)} kich ban truc quan tai: {out_dir}")