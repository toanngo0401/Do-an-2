import os
import argparse
import numpy as np
from PIL import Image
from bitblt_ref import Cmd, init_image, bitblt

W, H = 320, 240
MEM = 4 * W * H

def to_s16(val):
    """Chuyển giá trị hex 16-bit không dấu (0..65535) sang số nguyên có dấu (-32768..32767)."""
    val &= 0xFFFF
    return val - 0x10000 if (val & 0x8000) else val

def rgb565_to_rgb888(buf_1d, base_addr=0, stride=W):
    """Chuyển vùng nhớ 1D định dạng RGB565 thành ảnh mảng RGB888 (H x W x 3)."""
    img = np.zeros((H, W, 3), dtype=np.uint8)
    for y in range(H):
        row_start = base_addr + y * stride
        row_pixels = buf_1d[row_start : row_start + W]
        r = ((row_pixels >> 11) & 0x1F) * 255 // 31
        g = ((row_pixels >> 5)  & 0x3F) * 255 // 63
        b = (row_pixels         & 0x1F) * 255 // 31
        img[y, :, 0] = r
        img[y, :, 1] = g
        img[y, :, 2] = b
    return img

def load_rtl_hex(hex_path):
    """Đọc file rtl_fb.hex do Vivado xuất ra (bỏ qua dòng comment //)."""
    vals = []
    with open(hex_path, "r") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("//") or s.startswith("@"):
                continue
            vals.append(int(s, 16))
    return np.array(vals[:MEM], dtype=np.uint16)

def render_test(test_dir, out_dir):
    cmd_path = os.path.join(test_dir, "cmd.txt")
    hex_path = os.path.join(test_dir, "rtl_fb.hex")
    name_path = os.path.join(test_dir, "name.txt")

    if not os.path.exists(hex_path):
        print(f"Bỏ qua {test_dir}: chưa có rtl_fb.hex")
        return

    with open(name_path, "r") as f:
        tname = f.read().strip()

    # Đọc tham số lệnh từ cmd.txt
    with open(cmd_path, "r") as f:
        vals = [int(x, 16) for x in f.read().split()]

    c = Cmd(
        cmd=vals[0], rop=vals[1], ck_en=vals[2],
        sbase=vals[3], dbase=vals[4],
        sx=to_s16(vals[5]), sy=to_s16(vals[6]),
        dx=to_s16(vals[7]), dy=to_s16(vals[8]),
        w=vals[9], h=vals[10], sstride=vals[11], dstride=vals[12],
        key=vals[13], fill=vals[14], seed=vals[15], imask=vals[16],
        extra_start=vals[17]
    )

    # 1. Tái tạo ảnh ban đầu (Before)
    init_hex = os.path.join(test_dir, "init.hex")
    if os.path.exists(init_hex):
        mem_before = load_rtl_hex(init_hex)
    else:
        mem_before = init_image(c.seed, c.imask, MEM)

    # 2. Chạy mô hình chuẩn Python (Golden)
    mem_golden, _ = bitblt(mem_before, c, W, H)

    # 3. Đọc kết quả từ RTL (After)
    mem_rtl = load_rtl_hex(hex_path)

    # Chuyển đổi tại vùng nhớ đích (dbase) sang ảnh RGB
    img_before = rgb565_to_rgb888(mem_before, base_addr=c.dbase)
    img_rtl    = rgb565_to_rgb888(mem_rtl,    base_addr=c.dbase)
    img_golden = rgb565_to_rgb888(mem_golden, base_addr=c.dbase)

    # Ghép ngang 3 ảnh: [Before | RTL Output | Python Golden] với vạch phân cách trắng
    sep_line = np.full((H, 4, 3), 255, dtype=np.uint8)
    combined = np.concatenate([img_before, sep_line, img_rtl, sep_line, img_golden], axis=1)

    os.makedirs(out_dir, exist_ok=True)
    tid = os.path.basename(test_dir)
    out_img = os.path.join(out_dir, f"{tid}_{tname}.png")
    Image.fromarray(combined).save(out_img)
    print(f"Đã xuất ảnh: {out_img}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests_dir", required=True, help="Đường dẫn thư mục tests chứa rtl_fb.hex")
    ap.add_argument("--out", default="visual_results", help="Thư mục lưu ảnh PNG")
    ap.add_argument("--ids", nargs="+", type=int, default=[1, 4, 6, 8, 12, 19, 25],
                    help="Danh sách số thứ tự test muốn xuất ảnh")
    args = ap.parse_args()

    for idx in args.ids:
        tdir = os.path.join(args.tests_dir, f"t{idx:04d}")
        render_test(tdir, args.out)