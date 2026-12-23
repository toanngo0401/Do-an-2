# Đồ án Môn học 2: Lõi tăng tốc đồ họa 2D BitBLT (SystemVerilog)

Sinh viên: Ngô Thiện Toàn (23119114). Giảng viên hướng dẫn: TS. Huỳnh Thế Thiện.

## Cấu trúc
| Thư mục | Nội dung |
|---|---|
| `code/rtl` | RTL của lõi, module đỉnh `bitblt_top` |
| `code/tb` | Testbench, assertion, coverage |
| `code/model` | Mô hình tham chiếu Python, sinh test, xuất ảnh |
| `code/tests_py` | Kiểm thử mô hình Python (pytest) |
| `code/scripts` | Hồi quy, chèn lỗi, tổng hợp, công suất |
| `code/sim`, `code/synth` | Log mô phỏng và báo cáo Vivado |
| `baocao` | Đề cương, mã LaTeX và PDF báo cáo |

## Công cụ
Vivado v2026.1 (XSim), thiết bị xc7z020clg484-1. Python 3 với `numpy`, `pillow`, `matplotlib`, `pytest`.

## Cách chạy (Command Prompt, đã gọi `settings64.bat`)
```
cd code
python scripts\regress.py
python -m pytest tests_py -q
python scripts\run_fault_inject.py
python model\gen_visual.py --out visual
python scripts\run_visual.py
vivado -mode batch -source scripts/synth_z020.tcl -tclargs 10.0 none
scripts\sweep.bat
```

Biên dịch báo cáo: `cd baocao\report` rồi `latexmk -xelatex main.tex`.
