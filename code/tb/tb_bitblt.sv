// ============================================================================
// tb_bitblt.sv - Testbench self-checking cho lõi 2D BitBLT
// ============================================================================
`timescale 1ns/1ps

module tb_bitblt;
  import bitblt_pkg::*;

  // Tham số cấu hình kích thước framebuffer và bộ nhớ
  parameter int PW        = 16;
  parameter int WFB       = 320;
  parameter int HFB       = 240;
  parameter int MEM_DEPTH = 4 * WFB * HFB;
  localparam int ADDR_W   = $clog2(MEM_DEPTH);
  localparam int CW       = 20;

  // Tạo xung clock 100 MHz (chu kỳ 10ns) và tín hiệu reset
  logic clk = 1'b0;
  logic rst_n = 1'b0;
  always #5 clk = ~clk;

  // Giao tiếp thanh ghi cấu hình CPU và cổng truy cập trực tiếp framebuffer
  logic              reg_wr_en = 0, reg_rd_en = 0;
  logic [7:0]        reg_addr  = 0;
  logic [31:0]       reg_wdata = 0;
  wire  [31:0]       reg_rdata;
  logic              host_en = 0, host_we = 0;
  logic [ADDR_W-1:0] host_addr = 0;
  logic [PW-1:0]     host_wdata = 0;
  wire  [PW-1:0]     host_rdata;

  // Khởi tạo DUT (Design Under Test)
  bitblt_top #(.PW(PW), .WFB(WFB), .HFB(HFB), .MEM_DEPTH(MEM_DEPTH)) dut (
    .clk, .rst_n,
    .reg_wr_en, .reg_rd_en, .reg_addr, .reg_wdata, .reg_rdata,
    .host_en, .host_we, .host_addr, .host_wdata, .host_rdata
  );

  // Kết nối bộ kiểm tra SystemVerilog Assertions (giám sát vi phạm thời gian thực)
  int viol;
  bitblt_sva #(.WFB(WFB), .HFB(HFB), .CW(CW), .AW(ADDR_W)) u_sva (
    .clk, .rst_n,
    .busy(dut.busy), .busy_eff(dut.busy_eff), .start_req(dut.start_req),
    .st_error(dut.st_error), .done(dut.done),
    .c_a_en(dut.c_a_en), .c_b_en(dut.c_b_en), .c_b_we(dut.c_b_we),
    .c_a_addr(dut.c_a_addr), .c_b_addr(dut.c_b_addr),
    .proc(dut.dbg_proc), .st_wr(dut.dbg_st_wr), .skip(dut.dbg_skip), .ck_match(dut.dbg_ck_match),.ovl_err(dut.err_pulse && (dut.err_code == 4'd3)),
    .rmw_conflict(dut.u_ctrl.write_fire && dut.u_ctrl.issue_ok && dut.u_ctrl.use_dst),
    .dbase_q(dut.u_ctrl.r_dbase), .dstride_q(dut.u_ctrl.r_dstride),
    .wr_x(dut.dbg_wr_x), .wr_y(dut.dbg_wr_y), .i_cur(dut.dbg_i_cur), .j_cur(dut.dbg_j_cur),
    .i_lo(dut.dbg_i_lo), .i_hi(dut.dbg_i_hi), .j_lo(dut.dbg_j_lo), .j_hi(dut.dbg_j_hi),
    .pix_cnt(dut.dbg_pix_cnt), .total(dut.dbg_total), .cfg(dut.dbg_cfg),
    .viol_cnt(viol)
  );

  // Kết nối bộ thu thập Functional Coverage (đo độ bao phủ kịch bản)
  logic        cov_smp = 0, cov_rep = 0;
  logic [2:0]  cv_cmd;  logic [3:0] cv_rop;  logic cv_ck;
  int cv_sbase, cv_dbase, cv_sx, cv_sy, cv_dx, cv_dy, cv_w, cv_h, cv_ss, cv_ds, cv_px, cv_skip;
  logic cv_clip, cv_err;
  logic [3:0] cv_err_code;
  bitblt_cov #(.WFB(WFB), .HFB(HFB)) u_cov (
    .clk, .smp(cov_smp), .report(cov_rep),
    .cmd(cv_cmd), .rop(cv_rop), .ck_en(cv_ck),
    .sbase(cv_sbase), .dbase(cv_dbase),
    .sx(cv_sx), .sy(cv_sy), .dx(cv_dx), .dy(cv_dy), .w(cv_w), .h(cv_h),
    .sstride(cv_ss), .dstride(cv_ds), .px(cv_px), .skip_cnt(cv_skip),
    .clipped_f(cv_clip), .err_f(cv_err), .err_code(cv_err_code)
  );

`ifdef USE_CG
  bitblt_covergroup u_cg (
    .clk, .smp(cov_smp), .report(cov_rep), .cmd(cv_cmd), .rop(cv_rop),
    .clipped_f(cv_clip), .err_f(cv_err), .err_code(cv_err_code)
  );
`endif

  // Task mô phỏng CPU ghi thanh ghi cấu hình
  task automatic reg_write(input logic [7:0] a, input logic [31:0] d);
    begin
      reg_wr_en <= 1'b1; reg_addr <= a; reg_wdata <= d;
      @(posedge clk);
      #1 reg_wr_en <= 1'b0;
    end
  endtask

  // Task mô phỏng CPU đọc thanh ghi trạng thái / hiệu năng
  task automatic reg_read(input logic [7:0] a, output logic [31:0] d);
    begin
      reg_addr <= a; reg_rd_en <= 1'b1;
      @(posedge clk);          // doc dong bo: tre 1 chu ky
      #1 d = reg_rdata;
      reg_rd_en <= 1'b0;
    end
  endtask

  // Task ghi trực tiếp dữ liệu vào BRAM qua cổng Host
  task automatic host_write(input logic [ADDR_W-1:0] a, input logic [PW-1:0] d);
    begin
      host_en <= 1'b1; host_we <= 1'b1; host_addr <= a; host_wdata <= d;
      @(posedge clk);
      #1 begin host_en <= 1'b0; host_we <= 1'b0; end
    end
  endtask

  // Task đọc trực tiếp dữ liệu từ BRAM qua cổng Host
  task automatic host_read(input logic [ADDR_W-1:0] a, output logic [PW-1:0] d);
    begin
      host_en <= 1'b1; host_we <= 1'b0; host_addr <= a;
      @(posedge clk);
      #1 host_en <= 1'b0;
      @(posedge clk);
      #1 d = host_rdata;
    end
  endtask

  logic [PW-1:0] exp_mem [0:MEM_DEPTH-1];
  string base_dir = "tests";
  int    ntests, n_pass = 0, n_fail = 0, csv;
  bit    dump_en, verbose;

  // Khởi tạo dữ liệu framebuffer ban đầu (từ file init.hex hoặc sinh ngẫu nhiên theo seed)
  task automatic load_init(input string dir, input logic [31:0] seed, input logic [15:0] imask);
    int fd;
    logic [31:0] s;
    string p;
    begin
      p = {dir, "/init.hex"};
      for (int i = 0; i < MEM_DEPTH; i++) dut.u_fb.mem[i] = '0;
      fd = $fopen(p, "r");
      if (fd != 0) begin
        $fclose(fd);
        $readmemh(p, dut.u_fb.mem);
      end else begin
        s = seed;
        for (int i = 0; i < MEM_DEPTH; i++) begin
          s = s * 32'd1664525 + 32'd1013904223;
          dut.u_fb.mem[i] = s[31:16] & imask;
        end
      end
      for (int i = 0; i < MEM_DEPTH; i++) exp_mem[i] = dut.u_fb.mem[i];
    end
  endtask

  // Nạp kết quả chuẩn từ Python reference model (golden.diff) vào bộ nhớ kỳ vọng
  task automatic apply_golden(input string dir);
    int fd;
    logic [31:0] a, v;
    begin
      fd = $fopen({dir, "/golden.diff"}, "r");
      if (fd == 0) begin
        $display("FATAL: khong mo duoc %s/golden.diff", dir);
        $finish;
      end
      while ($fscanf(fd, "%h %h", a, v) == 2) begin
        if (a < MEM_DEPTH) exp_mem[a] = v[PW-1:0];
      end
      $fclose(fd);
    end
  endtask

  // Thực thi và tự động kiểm tra 1 test case
  task automatic run_test(input int idx);
    string dir, name;
    int fd, n, tfail, mism, timeout_n, cyc, first_bad;
    logic [31:0] f_cmd, f_rop, f_ck, f_sbase, f_dbase, f_sx, f_sy, f_dx, f_dy, f_w, f_h;
    logic [31:0] f_ss, f_ds, f_key, f_fill, f_seed, f_imask, f_extra;
    int e_pix, e_skip, e_src, e_dst, e_wr, e_clip, e_err;
    logic [31:0] st, c_cycle, c_pix, c_src, c_dstrd, c_wr, c_skip;
    logic [31:0] c_stall;
    int  e_cyc, e_stall;
    bit  is_rmw;
    logic [31:0] ctl;
    logic [3:0]  exp_ecode;
    bit timed_out;
    begin
      dir = $sformatf("%s/t%04d", base_dir, idx);
      tfail = 0;

      // 1. Đọc tham số lệnh từ cmd.txt
      fd = $fopen({dir, "/cmd.txt"}, "r");
      if (fd == 0) begin $display("FATAL: thieu %s/cmd.txt", dir); $finish; end
      n = $fscanf(fd, "%h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h",
                  f_cmd, f_rop, f_ck, f_sbase, f_dbase, f_sx, f_sy, f_dx, f_dy,
                  f_w, f_h, f_ss, f_ds, f_key, f_fill, f_seed, f_imask, f_extra);
      $fclose(fd);
      if (n != 18) begin $display("FATAL: cmd.txt sai dinh dang (%0d truong) %s", n, dir); $finish; end

      // 2. Đọc các giá trị kỳ vọng
      fd = $fopen({dir, "/expect.txt"}, "r");
      if (fd == 0) begin $display("FATAL: thieu %s/expect.txt", dir); $finish; end
      n = $fscanf(fd, "%d %d %d %d %d %d %d", e_pix, e_skip, e_src, e_dst, e_wr, e_clip, e_err);
      $fclose(fd);

      name = "?";
      fd = $fopen({dir, "/name.txt"}, "r");
      if (fd != 0) begin n = $fscanf(fd, "%s", name); $fclose(fd); end

      // 3. Khởi tạo framebuffer trước khi chạy và cập nhật bộ nhớ chuẩn
      load_init(dir, f_seed, f_imask[15:0]);
      apply_golden(dir);

      // 4. Ghi cấu hình vào các thanh ghi của BitBLT và kích hoạt START
      reg_write(REG_SRC_BASE,   f_sbase);
      reg_write(REG_DST_BASE,   f_dbase);
      reg_write(REG_SRC_X,      {16'h0, f_sx[15:0]});
      reg_write(REG_SRC_Y,      {16'h0, f_sy[15:0]});
      reg_write(REG_DST_X,      {16'h0, f_dx[15:0]});
      reg_write(REG_DST_Y,      {16'h0, f_dy[15:0]});
      reg_write(REG_WIDTH,      f_w);
      reg_write(REG_HEIGHT,     f_h);
      reg_write(REG_SRC_STRIDE, f_ss);
      reg_write(REG_DST_STRIDE, f_ds);
      reg_write(REG_COLOR_KEY,  f_key);
      reg_write(REG_FILL_COLOR, f_fill);
      reg_write(REG_ROP_MODE,   f_rop);
      ctl = {26'b0, f_ck[0], f_cmd[2:0], 1'b0, 1'b1};
      reg_write(REG_CONTROL, ctl);

      // Trường hợp đặc biệt: kiểm thử ghi đè lệnh START khi accelerator đang BUSY
      if (f_extra != 0) begin
        repeat (5) @(posedge clk);
        reg_write(REG_CONTROL, ctl);
      end

      // 5. Chờ cờ DONE (có cơ chế timeout chống treo mô phỏng)
      timeout_n = 0;
      timed_out = 1'b0;
      cyc = 8 * f_w * f_h + 2000;
      do begin
        @(posedge clk);
        reg_read(REG_STATUS, st);
        timeout_n++;
      end while (!st[1] && timeout_n < cyc);
      if (!st[1]) begin timed_out = 1'b1; tfail++; $display("[FAIL] t%04d %s: TIMEOUT cho DONE", idx, name); end

      // 6. Kiểm tra thanh ghi STATUS (BUSY=0, ERROR, ERR_CODE, CLIPPED)
      reg_read(REG_STATUS, st);
      if (st[0])               begin tfail++; $display("[FAIL] t%04d %s: BUSY van = 1 sau DONE", idx, name); end
      if (st[2] !== (e_err != 0)) begin tfail++; $display("[FAIL] t%04d %s: ERROR=%0b ky vong %0d", idx, name, st[2], e_err); end
      if (e_err != 0) begin
        exp_ecode = (e_err >= 2) ? e_err[3:0] :
                    (f_extra != 0) ? ERR_START_BUSY :
                    ((f_cmd > 3 || (f_cmd == CMD_ROP && f_rop > 8)) ? ERR_BAD_CMD : ERR_OVL_UNSUP);
        if (st[7:4] != exp_ecode) begin
          tfail++;
          $display("[FAIL] t%04d %s: ERR_CODE=%0d ky vong %0d", idx, name, st[7:4], exp_ecode);
        end
      end
      if (st[3] !== e_clip[0]) begin tfail++; $display("[FAIL] t%04d %s: CLIPPED=%0b ky vong %0d", idx, name, st[3], e_clip); end

      // 7. Kiểm tra các bộ đếm hiệu năng
      reg_read(REG_CNT_CYCLE,  c_cycle);
      reg_read(REG_CNT_PIXEL,  c_pix);
      reg_read(REG_CNT_SRC_RD, c_src);
      reg_read(REG_CNT_DST_RD, c_dstrd);
      reg_read(REG_CNT_DST_WR, c_wr);
      reg_read(REG_CNT_SKIP,   c_skip);
      reg_read(REG_CNT_STALL,  c_stall);
      // Kiem tra tu dong CNT_CYCLE va CNT_STALL theo mo hinh chu ky (bao cao muc 3.10)
      if (e_err == 0 && c_pix > 0) begin
        is_rmw  = (f_cmd == CMD_ROP) && rop_needs_dst(f_rop[3:0]);
        e_cyc   = is_rmw ? (2*c_pix + 6 + (c_pix % 2)) : (c_pix + 8);
        e_stall = is_rmw ? (c_pix - 2 + (c_pix % 2)) : 0;
        if (c_cycle != e_cyc) begin
          tfail++; $display("[FAIL] t%04d %s: cycle=%0d ky vong %0d", idx, name, c_cycle, e_cyc);
        end
        if (c_stall != e_stall) begin
          tfail++; $display("[FAIL] t%04d %s: stall=%0d ky vong %0d", idx, name, c_stall, e_stall);
        end
      end
      if (c_pix != e_pix)    begin tfail++; $display("[FAIL] t%04d %s: pixel=%0d ky vong %0d", idx, name, c_pix, e_pix); end
      if (c_skip != e_skip)  begin tfail++; $display("[FAIL] t%04d %s: skip=%0d ky vong %0d", idx, name, c_skip, e_skip); end
      if (c_src != e_src)    begin tfail++; $display("[FAIL] t%04d %s: src_rd=%0d ky vong %0d", idx, name, c_src, e_src); end
      if (c_dstrd != e_dst)  begin tfail++; $display("[FAIL] t%04d %s: dst_rd=%0d ky vong %0d", idx, name, c_dstrd, e_dst); end
      if (c_wr != e_wr)      begin tfail++; $display("[FAIL] t%04d %s: dst_wr=%0d ky vong %0d", idx, name, c_wr, e_wr); end

      // 8. Đối chiếu từng ô nhớ trong framebuffer RTL với golden framebuffer
      mism = 0; first_bad = -1;
      for (int i = 0; i < MEM_DEPTH; i++) begin
        if (dut.u_fb.mem[i] !== exp_mem[i]) begin
          if (mism == 0) first_bad = i;
          mism++;
        end
      end
      if (mism != 0) begin
        tfail++;
        $display("[FAIL] t%04d %s: %0d o nho sai, dau tien @%0d (RTL=%04h, ky vong=%04h)",
                 idx, name, mism, first_bad, dut.u_fb.mem[first_bad], exp_mem[first_bad]);
      end

      // 9. Xuất dữ liệu framebuffer ra file hex và ghi log CSV
      if (dump_en) $writememh({dir, "/rtl_fb.hex"}, dut.u_fb.mem);
      if (csv != 0)
        $fwrite(csv, "%0d,%s,%0d,%0d,%0d,%0d,%0d,%0d\n",
                idx, name, f_cmd, f_rop, f_ck[0], c_pix, c_cycle, c_skip);

      // 10. Kích hoạt lấy mẫu Functional Coverage cho test case hiện tại
      cv_cmd = f_cmd[2:0]; cv_rop = f_rop[3:0]; cv_ck = f_ck[0];
      cv_sbase = f_sbase; cv_dbase = f_dbase;
      cv_sx = $signed(f_sx[15:0]); cv_sy = $signed(f_sy[15:0]);
      cv_dx = $signed(f_dx[15:0]); cv_dy = $signed(f_dy[15:0]);
      cv_w = f_w; cv_h = f_h; cv_ss = f_ss; cv_ds = f_ds;
      cv_px = c_pix; cv_skip = c_skip; cv_clip = st[3]; cv_err = st[2]; cv_err_code = st[7:4];
      cov_smp <= 1'b1; @(posedge clk); #1 cov_smp <= 1'b0;

      // 11. Tổng hợp kết quả PASS/FAIL
      if (tfail == 0) begin
        n_pass++;
        if (verbose || (name.len() >= 4 && name.substr(0, 3) == "perf"))
          $display("[PASS] t%04d %-22s pixel=%0d cycles=%0d CPP=%s", idx, name, c_pix, c_cycle,
                   (c_pix > 0) ? $sformatf("%0.2f", real'(c_cycle) / real'(c_pix)) : "n/a");
      end else begin
        n_fail++;
      end
    end
  endtask

  // Luồng thực thi chính của Testbench
  logic [PW-1:0] hrd;
  int fdc;
  initial begin
    void'($value$plusargs("DIR=%s", base_dir));
    dump_en = $test$plusargs("DUMP");
    verbose = $test$plusargs("VERBOSE");

    fdc = $fopen({base_dir, "/count.txt"}, "r");
    if (fdc == 0) begin $display("FATAL: khong thay %s/count.txt (chay gen_tests.py truoc)", base_dir); $finish; end
    void'($fscanf(fdc, "%d", ntests));
    $fclose(fdc);

    csv = $fopen({base_dir, "/results.csv"}, "w");
    if (csv != 0) $fwrite(csv, "idx,name,cmd,rop,ck,pixel,cycles,skip\n");

    // Reset toàn hệ thống
    rst_n = 1'b0;
    repeat (5) @(posedge clk);
    #1 rst_n = 1'b1;
    repeat (3) @(posedge clk);

    // Kiểm tra cơ bản cổng đọc/ghi trực tiếp từ Host vào Framebuffer
    host_write(ADDR_W'(5), 16'hBEEF);
    host_read (ADDR_W'(5), hrd);
    if (hrd !== 16'hBEEF) begin n_fail++; $display("[FAIL] host port: doc lai %04h, ky vong BEEF", hrd); end
    else $display("[PASS] host port write/read");

    // Chạy tuần tự toàn bộ kịch bản kiểm thử
    for (int t = 0; t < ntests; t++) run_test(t);

    // Xuất báo cáo Functional Coverage và tổng kết nghiệm thu
    if (csv != 0) $fclose(csv);
    cov_rep <= 1'b1; @(posedge clk); #1 cov_rep <= 1'b0;
    repeat (2) @(posedge clk);

    $display("------------------------------------------------------------");
    $display("TESTS: %0d  PASS: %0d  FAIL: %0d  SVA violations: %0d", ntests, n_pass, n_fail, viol);
    if (n_fail == 0 && viol == 0) $display("ALL TESTS PASSED");
    else                          $display("SOME TESTS FAILED");
    $finish;
  end
endmodule