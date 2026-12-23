// ============================================================================
// bitblt_sva.sv - Kiểm tra ràng buộc phần cứng (SystemVerilog Assertions)
// ============================================================================
module bitblt_sva #(
  parameter int WFB = 64,
  parameter int HFB = 48,
  parameter int CW  = 20,
  parameter int AW  = 14
)(
  input  logic                 clk,
  input  logic                 rst_n,
  input  logic                 busy,
  input  logic                 busy_eff,
  input  logic                 start_req,
  input  logic                 st_error,
  input  logic                 done,
  input  logic                 c_a_en,
  input  logic                 c_b_en,
  input  logic                 c_b_we,
  input  logic [AW-1:0]        c_a_addr,
  input  logic [AW-1:0]        c_b_addr,
  input  logic                 proc,
  input  logic                 st_wr,
  input  logic                 skip,
  input  logic                 ck_match,
  input  logic                 rmw_conflict, // ghi va doc dich cung chu ky tren Port B (khong duoc xay ra)
  input  logic                 ovl_err,      // xung 1 chu ky khi lenh bi tu choi ERR_OVL_UNSUP
  input  logic signed [CW-1:0] wr_x, wr_y, i_cur, j_cur, i_lo, i_hi, j_lo, j_hi,
  input  logic [AW-1:0]        dbase_q,      // DST_BASE da chot trong ctrl
  input  logic [15:0]          dstride_q,    // DST_STRIDE da chot trong ctrl
  input  logic [31:0]          pix_cnt,
  input  logic [31:0]          total,
  input  logic [95:0]          cfg,
  output int                   viol_cnt
);
  int viol = 0;
  assign viol_cnt = viol;

  wire mem_we = c_b_en && c_b_we;

  // Trường hợp 1: Chặn ghi ngoài biên framebuffer (0 <= x < WFB, 0 <= y < HFB)
  a_no_oob_write: assert property (@(posedge clk) disable iff (!rst_n)
      mem_we |-> (wr_x >= 0 && wr_x < WFB && wr_y >= 0 && wr_y < HFB))
    else begin viol++; $error("[SVA] ghi ngoai framebuffer x=%0d y=%0d", wr_x, wr_y); end

  // Trường hợp 2: Không ghi đè destination khi pixel trùng màu Color Key
  a_ck_no_write: assert property (@(posedge clk) disable iff (!rst_n)
      (st_wr && ck_match) |-> !mem_we)
    else begin viol++; $error("[SVA] ghi destination khi color key match"); end

  // Trường hợp 3: Bộ đếm tọa độ X/Y luôn nằm trong vùng rectangle sau khi clipping
  a_xy_in_rect: assert property (@(posedge clk) disable iff (!rst_n)
      proc |-> (i_cur >= i_lo && i_cur <= i_hi && j_cur >= j_lo && j_cur <= j_hi))
    else begin viol++; $error("[SVA] X/Y vuot rectangle hieu dung (i=%0d j=%0d)", i_cur, j_cur); end

  // Trường hợp 4a: Cờ DONE chỉ bật khi đã xử lý xong đủ tổng số pixel
  a_done_after_last: assert property (@(posedge clk) disable iff (!rst_n)
      done |-> (pix_cnt == total))
    else begin viol++; $error("[SVA] DONE som: pix_cnt=%0d total=%0d", pix_cnt, total); end

  // Trường hợp 4b: Xung DONE chỉ tồn tại đúng 1 chu kỳ xung nhịp
  a_done_one_cycle: assert property (@(posedge clk) disable iff (!rst_n)
      done |=> !done)
    else begin viol++; $error("[SVA] DONE keo dai > 1 chu ky"); end

  // Trường hợp 5a: Từ chối lệnh START khi đang BUSY và bật cờ báo lỗi ERROR
  a_start_busy_error: assert property (@(posedge clk) disable iff (!rst_n)
      (start_req && busy_eff) |=> st_error)
    else begin viol++; $error("[SVA] START khi BUSY khong set ERROR"); end

  // Trường hợp 5b: Giữ nguyên thanh ghi cấu hình hiện tại trong suốt lúc BUSY
  a_cfg_stable: assert property (@(posedge clk) disable iff (!rst_n)
      (busy && $past(busy)) |-> $stable(cfg))
    else begin viol++; $error("[SVA] cau hinh da chup bi doi khi BUSY"); end

  // Trường hợp 6: Pixel bị bỏ qua (skip) tuyệt đối không phát sinh xung ghi bộ nhớ
  a_skip_no_write: assert property (@(posedge clk) disable iff (!rst_n)
      (st_wr && skip) |-> !mem_we)
    else begin viol++; $error("[SVA] pixel skip van ghi"); end

  // Trường hợp 7: Tín hiệu ghi bộ nhớ chỉ bật hợp lệ tại trạng thái ghi (st_wr)
  a_we_only_in_wr: assert property (@(posedge clk) disable iff (!rst_n)
      mem_we |-> (st_wr && busy))
    else begin viol++; $error("[SVA] write enable ngoai trang thai WR"); end

  // Trường hợp 8: Chống xung đột đọc/ghi cùng địa chỉ trên 2 port BRAM trong 1 chu kỳ
  a_no_rw_collision: assert property (@(posedge clk) disable iff (!rst_n)
      (c_a_en && mem_we) |-> (c_a_addr != c_b_addr))
    else begin viol++; $error("[SVA] va cham doc/ghi BRAM cung dia chi"); end

  // Trường hợp 9: Khi rảnh (IDLE), lõi không được phép truy cập bộ nhớ
  a_idle_quiet: assert property (@(posedge clk) disable iff (!rst_n)
      !busy |-> !(c_a_en || c_b_en))
    else begin viol++; $error("[SVA] truy cap memory khi IDLE"); end


  // Truong hop 12: Sau khi bao loi chong lan khac vung dem (ERR_OVL_UNSUP),
  // lenh do khong duoc ghi bat ky o nho nao cho den khi lenh ket thuc.
  logic ovl_flag;
  always_ff @(posedge clk or negedge rst_n)
    if (!rst_n)       ovl_flag <= 1'b0;
    else if (ovl_err) ovl_flag <= 1'b1;
    else if (!busy)   ovl_flag <= 1'b0;

  a_ovl_err_no_write: assert property (@(posedge clk) disable iff (!rst_n)
      (ovl_err || ovl_flag) |-> !mem_we)
    else begin viol++; $error("[SVA] ghi o nho sau khi bao loi chong lan"); end

  // Truong hop 13: khoa gia dinh lich RMW + do tre doc BRAM = 2 chu ky.
  // Trong RTL nhanh "if (write_fire)" che nhanh doc dich; neu lich bi pha vo thi
  // luot doc dich bi nuot am tham. Assertion nay bao loi ngay.
  a_rmw_no_portb_conflict: assert property (@(posedge clk) disable iff (!rst_n)
      !rmw_conflict)
    else begin viol++; $error("[SVA] xung dot doc/ghi Port B (lich RMW)"); end

  // Truong hop 14: dia chi ghi that tren Port B phai khop toa do pixel dich.
  // a_no_oob_write chi xet toa do, khong phat hien duoc loi bo tao dia chi.
  a_wr_addr_match: assert property (@(posedge clk) disable iff (!rst_n)
      mem_we |-> (c_b_addr == AW'(int'(dbase_q) + int'(wr_y) * int'(dstride_q) + int'(wr_x))))
    else begin viol++; $error("[SVA] sai dia chi ghi addr=%0d x=%0d y=%0d", c_b_addr, wr_x, wr_y); end

endmodule