module bitblt_ctrl
  import bitblt_pkg::*;
#(
  parameter int PW     = 16,
  parameter int WFB    = 320,
  parameter int HFB    = 240,
  parameter int ADDR_W = 19,
  parameter int CW     = 20
)(
  input  logic                  clk,
  input  logic                  rst_n,
  input  logic                  start_acc,
  input  logic                  soft_rst,
  // cau hinh tu bitblt_regs
  input  logic [2:0]            cfg_cmd,
  input  logic [3:0]            cfg_rop,
  input  logic                  cfg_ck_en,
  input  logic [ADDR_W-1:0]     cfg_sbase,
  input  logic [ADDR_W-1:0]     cfg_dbase,
  input  logic [15:0]           cfg_sx,
  input  logic [15:0]           cfg_sy,
  input  logic [15:0]           cfg_dx,
  input  logic [15:0]           cfg_dy,
  input  logic [CW-1:0]         cfg_w,
  input  logic [CW-1:0]         cfg_h,
  input  logic [15:0]           cfg_sstride,
  input  logic [15:0]           cfg_dstride,
  input  logic [PW-1:0]         cfg_key,
  input  logic [PW-1:0]         cfg_fill,
  // trang thai
  output logic                  busy,
  output logic                  done,
  output logic                  err_pulse,
  output logic [3:0]            err_code,
  output logic                  clipped,
  // giao dien True Dual-Port BRAM
  output logic                  a_en,
  output logic [ADDR_W-1:0]     a_addr,
  input  logic [PW-1:0]         a_dout,
  output logic                  b_en,
  output logic                  b_we,
  output logic [ADDR_W-1:0]     b_addr,
  output logic [PW-1:0]         b_din,
  input  logic [PW-1:0]         b_dout,
  // xung dem hieu nang
  output logic                  ev_pixel,
  output logic                  ev_src_rd,
  output logic                  ev_dst_rd,
  output logic                  ev_dst_wr,
  output logic                  ev_skip,
  output logic                  ev_stall,
  // tin hieu debug cho SVA
  output logic                  dbg_proc,
  output logic                  dbg_st_wr,
  output logic                  dbg_skip,
  output logic                  dbg_ck_match,
  output logic signed [CW-1:0]  dbg_wr_x,
  output logic signed [CW-1:0]  dbg_wr_y,
  output logic signed [CW-1:0]  dbg_i_cur,
  output logic signed [CW-1:0]  dbg_j_cur,
  output logic signed [CW-1:0]  dbg_i_lo,
  output logic signed [CW-1:0]  dbg_i_hi,
  output logic signed [CW-1:0]  dbg_j_lo,
  output logic signed [CW-1:0]  dbg_j_hi,
  output logic [31:0]           dbg_pix_cnt,
  output logic [31:0]           dbg_total,
  output logic [95:0]           dbg_cfg
);

  typedef enum logic [2:0] {
    ST_IDLE  = 3'd0,
    ST_CLIP  = 3'd1,
    ST_SETUP = 3'd2,
    ST_MUL   = 3'd3,
    ST_ADDR  = 3'd4,
    ST_PIPE  = 3'd5,
    ST_DONE  = 3'd6
  } state_t;

  state_t state;

  localparam int YW = $clog2(HFB) + 1;
  localparam int OW = ADDR_W + 2;
  localparam logic signed [CW-1:0] WFB_S = signed'(CW'(WFB));
  localparam logic signed [CW-1:0] HFB_S = signed'(CW'(HFB));

  // Thanh ghi chup cau hinh khi nhan START
  logic [2:0]            r_cmd;
  logic [3:0]            r_rop;
  logic                  r_ck_en;
  logic [ADDR_W-1:0]     r_sbase, r_dbase;
  logic signed [15:0]    r_sx, r_sy, r_dx, r_dy;
  logic [CW-1:0]         r_w, r_h;
  logic [15:0]           r_sstride, r_dstride;
  logic [PW-1:0]         r_key, r_fill;

  // Kiem tra lenh hop le
  logic cmd_invalid;
  assign cmd_invalid = (cfg_cmd > 3'd3) || (cfg_cmd == CMD_ROP && cfg_rop > 4'd8);

  logic use_src, use_dst, use_ck;
  assign use_src = (r_cmd == CMD_COPY) || (r_cmd == CMD_CK) ||
                   (r_cmd == CMD_ROP && rop_needs_src(r_rop));
  assign use_dst = (r_cmd == CMD_ROP) && rop_needs_dst(r_rop);
  assign use_ck  = (r_cmd == CMD_CK) || (r_cmd == CMD_ROP && r_ck_en && use_src);

  // ---------------------------------------------------------------- Clipping
  logic signed [CW-1:0] sx_e, sy_e, dx_e, dy_e, w_e, h_e;
  logic signed [CW-1:0] n_imin, n_imax, n_jmin, n_jmax;

  always_comb begin
    sx_e = use_src ? signed'(CW'(r_sx)) : '0;
    sy_e = use_src ? signed'(CW'(r_sy)) : '0;
    dx_e = signed'(CW'(r_dx));
    dy_e = signed'(CW'(r_dy));
    w_e  = signed'({1'b0, r_w[CW-2:0]});
    h_e  = signed'({1'b0, r_h[CW-2:0]});

    n_imin = '0;
    if (-dx_e > n_imin) n_imin = -dx_e;
    if (-sx_e > n_imin) n_imin = -sx_e;

    n_imax = w_e;
    if ((WFB_S - dx_e) < n_imax) n_imax = WFB_S - dx_e;
    if ((WFB_S - sx_e) < n_imax) n_imax = WFB_S - sx_e;

    n_jmin = '0;
    if (-dy_e > n_jmin) n_jmin = -dy_e;
    if (-sy_e > n_jmin) n_jmin = -sy_e;

    n_jmax = h_e;
    if ((HFB_S - dy_e) < n_jmax) n_jmax = HFB_S - dy_e;
    if ((HFB_S - sy_e) < n_jmax) n_jmax = HFB_S - sy_e;
  end

  logic signed [CW-1:0] imin, imax, jmin, jmax;

  logic signed [CW-1:0] we_s, he_s;
  logic [15:0]          we, he;
  always_comb begin
    we_s = (imax > imin) ? (imax - imin) : '0;
    he_s = (jmax > jmin) ? (jmax - jmin) : '0;
    we   = we_s[15:0];
    he   = he_s[15:0];
  end

  // ---------------------------------------------------------------- Huong quet
  // Khi hai stride bang nhau va we <= stride, dia chi tang nghiem ngat theo thu tu
  // raster va do lech (dich - nguon) la hang so (giong memmove), KE CA khi khac base.
  // => dich nam sau nguon thi quet nguoc (ca hang va cot), nguoc lai quet thuan.
  logic                 lin_ok;      // chot tai ST_MUL
  logic                 w_rev;       // quyet dinh tai ST_ADDR
  logic                 rev_scan;

  logic signed [CW-1:0] i_first, j_first;
  logic [15:0]          r_we, r_he, r_we_m1, r_he_m1;

  // Toan hang phep nhan / cong dia chi & phat hien chong lan khac base/stride
  logic [YW-1:0]        ys_n, yd_n;
  logic [ADDR_W-1:0]    xs_n, xd_n;
  logic [OW-1:0]        s_span, d_span;
  logic [OW-1:0]        s_min_addr, d_min_addr, s_max_addr, d_max_addr;
  logic                 ovl_unsup;

  // s_min_addr / d_min_addr la THANH GHI (chot tai ST_MUL) de cat duong toi han
  // "cong 3 toan hang -> cong span -> so sanh" ma khong ton them chu ky nao.
  assign s_max_addr = s_min_addr + s_span;
  assign d_max_addr = d_min_addr + d_span;
  assign ovl_unsup  = !lin_ok && use_src &&
                      (s_min_addr <= d_max_addr) && (d_min_addr <= s_max_addr);
  assign w_rev      = lin_ok && use_src && (d_min_addr > s_min_addr);

  // ---------------------------------------------------------------- Tang S0 (phat dia chi)
  logic [ADDR_W-1:0]    s_row_addr, d_row_addr;
  logic [ADDR_W-1:0]    s_cur_addr, d_cur_addr;
  logic signed [CW-1:0] cur_i, cur_j;
  logic [15:0]          col_cnt, row_cnt;
  logic                 s0_active, issue_ok;
  logic [1:0]           rmw_cnt;

  // ---------------------------------------------------------------- Tang S1 (doc mang BRAM)
  logic                 s1_valid, s1_is_noop;
  logic [ADDR_W-1:0]    s1_dst_addr;
  logic signed [CW-1:0] s1_i, s1_j;

  // ---------------------------------------------------------------- Tang S2 (chot ngo ra BRAM, ALU & ghi)
  logic                 s2_valid, s2_is_noop;
  logic [ADDR_W-1:0]    s2_dst_addr;
  logic signed [CW-1:0] s2_i, s2_j;

  logic [PW-1:0] alu_out;
  bitblt_rop_alu #(.PW(PW)) u_alu (
    .src_data   (a_dout),
    .dst_data   (b_dout),
    .fill_color (r_fill),
    .cmd        (r_cmd),
    .rop_mode   (r_rop),
    .result     (alu_out)
  );

  logic ck_match, skip_pixel, write_fire;
  assign ck_match   = s2_valid && use_ck && (a_dout == r_key);
  assign skip_pixel = ck_match;
  assign write_fire = s2_valid && !skip_pixel && !s2_is_noop;

  assign issue_ok = s0_active && (!use_dst || !rmw_cnt[1]);

  // Dieu khien cong BRAM
  always_comb begin
    a_en   = (state == ST_PIPE) && issue_ok && use_src;
    a_addr = s_cur_addr;

    b_en   = 1'b0;
    b_we   = 1'b0;
    b_addr = d_cur_addr;
    b_din  = alu_out;

    if (state == ST_PIPE) begin
      if (write_fire) begin
        b_en   = 1'b1;
        b_we   = 1'b1;
        b_addr = s2_dst_addr;
      end else if (issue_ok && use_dst) begin
        b_en   = 1'b1;
        b_we   = 1'b0;
        b_addr = d_cur_addr;
      end
    end
  end

  // ---------------------------------------------------------------- FSM
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      state       <= ST_IDLE;
      busy        <= 1'b0;
      done        <= 1'b0;
      err_pulse   <= 1'b0;
      err_code    <= 4'd0;
      clipped     <= 1'b0;
      s0_active   <= 1'b0;
      s1_valid    <= 1'b0;
      s2_valid    <= 1'b0;
      rmw_cnt     <= 2'd0;
      dbg_pix_cnt <= 32'd0;
      dbg_total   <= 32'd0;
      dbg_cfg     <= 96'd0;
    end else if (soft_rst) begin
      state       <= ST_IDLE;
      busy        <= 1'b0;
      done        <= 1'b0;
      err_pulse   <= 1'b0;
      clipped     <= 1'b0;
      s0_active   <= 1'b0;
      s1_valid    <= 1'b0;
      s2_valid    <= 1'b0;
      rmw_cnt     <= 2'd0;
    end else begin
      done      <= 1'b0;
      err_pulse <= 1'b0;

      case (state)
        ST_IDLE: begin
          s0_active <= 1'b0;
          s1_valid  <= 1'b0;
          s2_valid  <= 1'b0;
          if (start_acc) begin
            dbg_pix_cnt <= 32'd0;
            if (cmd_invalid) begin
              err_pulse <= 1'b1;
              err_code  <= ERR_BAD_CMD;
              done      <= 1'b1;
              clipped   <= 1'b0;
              dbg_total <= 32'd0;
            end else begin
              r_cmd     <= cfg_cmd;
              r_rop     <= cfg_rop;
              r_ck_en   <= cfg_ck_en;
              r_sbase   <= cfg_sbase;
              r_dbase   <= cfg_dbase;
              r_sx      <= signed'(cfg_sx);
              r_sy      <= signed'(cfg_sy);
              r_dx      <= signed'(cfg_dx);
              r_dy      <= signed'(cfg_dy);
              r_w       <= cfg_w;
              r_h       <= cfg_h;
              r_sstride <= cfg_sstride;
              r_dstride <= cfg_dstride;
              r_key     <= cfg_key;
              r_fill    <= cfg_fill;
              dbg_cfg   <= {cfg_cmd, cfg_rop, cfg_ck_en, cfg_sx, cfg_sy, cfg_dx, cfg_dy, cfg_w[15:0], cfg_h[7:0]};
              busy      <= 1'b1;
              clipped   <= 1'b0;
              state     <= ST_CLIP;
            end
          end
        end

        ST_CLIP: begin
          imin  <= n_imin;
          imax  <= n_imax;
          jmin  <= n_jmin;
          jmax  <= n_jmax;
          state <= ST_SETUP;
        end

        ST_SETUP: begin
          dbg_i_lo <= imin;
          dbg_i_hi <= imax - CW'(1);
          dbg_j_lo <= jmin;
          dbg_j_hi <= jmax - CW'(1);

          r_we     <= we;
          r_he     <= he;
          r_we_m1  <= we - 16'd1;
          r_he_m1  <= he - 16'd1;
          clipped  <= (r_w > '0) && (r_h > '0) && ((CW'(we) != r_w) || (CW'(he) != r_h));

          ys_n     <= YW'(sy_e + jmin);
          yd_n     <= YW'(dy_e + jmin);
          xs_n     <= ADDR_W'(sx_e + imin);
          xd_n     <= ADDR_W'(dx_e + imin);

          if (we == 16'd0 || he == 16'd0) begin
            dbg_total <= 32'd0;
            state     <= ST_DONE;
          end else begin
            state     <= ST_MUL;
          end
        end

        ST_MUL: begin
          s_min_addr <= OW'(r_sbase) + OW'(ADDR_W'(ys_n) * ADDR_W'(r_sstride)) + OW'(xs_n);
          d_min_addr <= OW'(r_dbase) + OW'(ADDR_W'(yd_n) * ADDR_W'(r_dstride)) + OW'(xd_n);
          lin_ok     <= (r_sstride == r_dstride) && (r_we <= r_sstride);
          s_span    <= OW'(r_he_m1) * OW'(r_sstride) + OW'(r_we_m1);
          d_span    <= OW'(r_he_m1) * OW'(r_dstride) + OW'(r_we_m1);
          dbg_total <= {16'd0, r_we} * {16'd0, r_he};
          state     <= ST_ADDR;
        end

        ST_ADDR: begin
          // Nap dia chi/bo dem vo dieu kien: ovl_unsup chi con dieu khien FSM va co loi
          s_row_addr <= ADDR_W'(w_rev ? s_max_addr : s_min_addr);
          d_row_addr <= ADDR_W'(w_rev ? d_max_addr : d_min_addr);
          s_cur_addr <= ADDR_W'(w_rev ? s_max_addr : s_min_addr);
          d_cur_addr <= ADDR_W'(w_rev ? d_max_addr : d_min_addr);
          rev_scan   <= w_rev;
          i_first    <= w_rev ? (imax - CW'(1)) : imin;
          j_first    <= w_rev ? (jmax - CW'(1)) : jmin;
          cur_i      <= w_rev ? (imax - CW'(1)) : imin;
          cur_j      <= w_rev ? (jmax - CW'(1)) : jmin;
          col_cnt    <= 16'd0;
          row_cnt    <= 16'd0;
          s1_valid   <= 1'b0;
          s2_valid   <= 1'b0;
          rmw_cnt    <= 2'd0;
          if (ovl_unsup) begin
            err_pulse <= 1'b1;
            err_code  <= ERR_OVL_UNSUP;
            clipped   <= 1'b0;
            dbg_total <= 32'd0;
            state     <= ST_DONE;
          end else begin
            s0_active <= 1'b1;
            state     <= ST_PIPE;
          end
        end

        ST_PIPE: begin
          rmw_cnt <= use_dst ? (rmw_cnt + 2'd1) : 2'd0;

          if (s2_valid) begin
            dbg_pix_cnt <= dbg_pix_cnt + 32'd1;
          end

          // Chuyen du lieu S1 -> S2
          s2_valid    <= s1_valid;
          s2_dst_addr <= s1_dst_addr;
          s2_i        <= s1_i;
          s2_j        <= s1_j;
          s2_is_noop  <= s1_is_noop;

          // Chuyen du lieu S0 -> S1
          s1_valid    <= issue_ok;
          s1_dst_addr <= d_cur_addr;
          s1_i        <= cur_i;
          s1_j        <= cur_j;
          s1_is_noop  <= (r_cmd == CMD_ROP && r_rop == ROP_NOOP);

          if (issue_ok) begin
            if (col_cnt == r_we_m1) begin
              col_cnt <= 16'd0;
              if (row_cnt == r_he_m1) begin
                s0_active <= 1'b0;
              end else begin
                row_cnt    <= row_cnt + 16'd1;
                cur_i      <= i_first;
                cur_j      <= rev_scan ? (cur_j - CW'(1)) : (cur_j + CW'(1));
                s_row_addr <= rev_scan ? (s_row_addr - ADDR_W'(r_sstride)) : (s_row_addr + ADDR_W'(r_sstride));
                d_row_addr <= rev_scan ? (d_row_addr - ADDR_W'(r_dstride)) : (d_row_addr + ADDR_W'(r_dstride));
                s_cur_addr <= rev_scan ? (s_row_addr - ADDR_W'(r_sstride)) : (s_row_addr + ADDR_W'(r_sstride));
                d_cur_addr <= rev_scan ? (d_row_addr - ADDR_W'(r_dstride)) : (d_row_addr + ADDR_W'(r_dstride));
              end
            end else begin
              col_cnt    <= col_cnt + 16'd1;
              cur_i      <= rev_scan ? (cur_i - CW'(1)) : (cur_i + CW'(1));
              s_cur_addr <= rev_scan ? (s_cur_addr - ADDR_W'(1)) : (s_cur_addr + ADDR_W'(1));
              d_cur_addr <= rev_scan ? (d_cur_addr - ADDR_W'(1)) : (d_cur_addr + ADDR_W'(1));
            end
          end

          if (!s0_active && !s1_valid && !s2_valid) begin
            state <= ST_DONE;
          end
        end

        ST_DONE: begin
          busy  <= 1'b0;
          done  <= 1'b1;
          state <= ST_IDLE;
        end

        default: state <= ST_IDLE;
      endcase
    end
  end

  assign ev_pixel     = (state == ST_PIPE) && s2_valid;
  assign ev_src_rd    = a_en;
  assign ev_dst_rd    = b_en && !b_we;
  assign ev_dst_wr    = b_en && b_we;
  assign ev_skip      = (state == ST_PIPE) && skip_pixel;
  assign ev_stall     = (state == ST_PIPE) && s0_active && !issue_ok;

  assign dbg_proc     = ev_pixel;
  assign dbg_st_wr    = ev_pixel;
  assign dbg_skip     = ev_skip;
  assign dbg_ck_match = (state == ST_PIPE) && ck_match;
  assign dbg_i_cur    = s2_i;
  assign dbg_j_cur    = s2_j;
  assign dbg_wr_x     = dx_e + s2_i;
  assign dbg_wr_y     = dy_e + s2_j;

endmodule