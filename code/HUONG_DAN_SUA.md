# Các bản sửa và việc còn lại

## 1. Đã sửa (đã chạy bằng Verilator 5.020, CHƯA chạy XSim/Vivado)
| File | Thay đổi |
|---|---|
| rtl/bitblt_ctrl.sv | Cùng stride (kể cả khác base): tự chọn hướng quét, không từ chối. Thanh ghi s_min/d_min để rút ngắn đường tới hạn, không thêm chu kỳ |
| rtl/bitblt_regs.sv | rdata qua thanh ghi, hợp lệ 1 chu kỳ sau rd_en |
| tb/tb_bitblt.sv | reg_read chờ 1 chu kỳ; nối cổng rmw_conflict (assertion 13); gắn covergroup khi bật --cg |
| tb/tb_power.sv | Bật reg_rd_en khi chờ DONE |
| tb/bitblt_covergroup.sv | Mới. Chưa biên dịch thử lần nào (Verilator không hỗ trợ) |
| model/bitblt_ref.py, add_extra_tests.py | Cùng quy tắc như RTL; thêm 66 test chồng lấn khác base |
| scripts/ | 6 lỗi chèn; 4 chiến lược đặt tuyến; sweep.bat; regress.py tự gọi add_extra_tests |

Kết quả: 433/433 PASS, 0 vi phạm SVA, coverage 61/61, pytest 9 passed, CPP giữ nguyên (2408 và 4806 chu kỳ / 2400 pixel).
Chèn lỗi 1..6: FAIL = 231, 64, 31, 289, 80, 309. Riêng ovl_copy_dx2 với lỗi 3: dữ liệu PASS, 152 vi phạm a_no_rw_collision.

## 2. Bạn cần chạy (trong code\bitblt, đã sao lưu / commit trước)
1. Chép đè các thư mục rtl, tb, model, scripts.
set PATH=C:\AMDDesignTools\2026.1\Vivado\bin;%PATH%
set XILINX_VIVADO=C:\AMDDesignTools\2026.1\Vivado
2. python model\gen_tests.py --out tests --random 300 --seed 2026
3. python model\add_extra_tests.py          (count.txt phải là 433)
4. python scripts\regress.py --skip-gen
5. python scripts\run_fault_inject.py       (log rất lớn, không commit sim\)
6. python scripts\regress.py --skip-gen --cg   (tùy chọn; lỗi thì gửi dòng lỗi)
7. vivado -mode batch -source scripts\synth_z020.tcl -tclargs 10.0 none
8. scripts\sweep.bat
9. Chạy SAIF
cd C:\Users\ngoth\Documents\Doan2\newcode\synth\z020_p10.0_ionone
dir impl_funcsim.v
xvlog impl_funcsim.v
xvlog -sv ..\..\tb\tb_power.sv
xvlog %XILINX_VIVADO%\data\verilog\src\glbl.v
xelab -debug typical -L unisims_ver -timescale 1ns/1ps tb_power glbl -s pwr
xsim pwr -tclbatch ..\..\scripts\saif.tcl
dir activity.saif
10. tính công suất
vivado -mode batch -source scripts\power_saif.tcl
type synth\power_saif.rpt
11.
cd ..\..
vivado -mode batch -source scripts\power_saif.tcl
type synth\power_saif.rpt
12.
source ../../scripts/saif.tcl
13.
Script sẽ chạy mô phỏng, ghi SAIF rồi tự thoát về cmd. Đợi đến khi thấy lại C:\...>, rồi gõ:

dir activity.saif
cd ..\..
vivado -mode batch -source scripts\power_saif.tcl
type synth\power_saif.rpt
Lần sau nếu phải chạy lại từ cmd thì dùng lệnh này:

xsim pwr -tclbatch ../../scripts/saif.tcl
13.
cd C:\Users\ngoth\Documents\Doan2\newcode
dir synth\z020_p10.0_ionone\activity.saif
vivado -mode batch -source scripts\power_saif.tcl > synth\power_log.txt
findstr /i "matched ERROR" synth\power_log.txt
14.
python scripts\regress.py --skip-gen > hoiquy.txt
python scripts\run_fault_inject.py > chenloi.txt
python scripts\probe_dx2.py > dx2.txt
python -m pytest tests_py -q > pytest.txt
## 3. Về Fmax
Số cũ: 10,0 ns -> 101,7 MHz; 9,8 ns -> 99,3; 9,5 ns -> 105,7; 9,2 ns -> 104,2.
Vivado tối ưu theo ràng buộc và đặt tuyến bằng heuristic, nên đổi ràng buộc là ra một bố trí khác; WNS không đơn điệu.
Không có một Fmax "duy nhất". Báo cáo khoảng min-max, và khẳng định tần số đạt ở mọi chiến lược.
Vivado không có tùy chọn seed như một số công cụ khác, nên dùng directive (đã có trong script).
Trường hợp trễ I/O 2 ns (WNS -4,467): rdata đã qua thanh ghi nên bỏ được đường tổ hợp addr->rdata,
nhưng chưa chắc đạt vì còn trễ pad và clock khi để lõi nối thẳng ra chân. Chạy:
  vivado -mode batch -source scripts\synth_z020.tcl -tclargs 10.0 2.0
rồi xem synth\z020_p10.0_io2.0\critical_paths.rpt. Khi bọc AXI, các cổng này nằm bên trong chip.

## 4. Báo cáo cần cập nhật
- report/chapter5.tex: đã sửa; điền các ô [..] bằng số Vivado mới.
- Chương 3: listing lst:dir (w_rev_x/w_rev_y không còn), Mệnh đề hướng quét, điều kiện từ chối, giao thức đọc thanh ghi.
- Chương 4: số test 433, bảng chèn lỗi 6 dòng, tài nguyên, timing, công suất, coverage.
- Phụ lục: trình tự lệnh và mã giả COPY (reg_read trễ 1 chu kỳ).

Đoạn chứng minh gợi ý cho Chương 3:
> Khi hai stride bằng S và we <= S, địa chỉ nguồn s(k) tăng nghiêm ngặt theo thứ tự raster k, và d(k) = s(k) + D với D không đổi.
> Nếu D <= 0, quét thuận: mọi ô đã ghi d(j), j < k, nhỏ hơn s(k), nên nguồn chưa đọc không bị ghi đè.
> Nếu D > 0, quét ngược và lập luận đối xứng. Vì địa chỉ đơn điệu nghiêm ngặt nên đọc s(k) và ghi d(k-2) không trùng ô.
