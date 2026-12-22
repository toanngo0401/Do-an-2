// ============================================================================
// bitblt_cov.sv - Functional Coverage (36 Single Bins + 24 Cross Bins)
// ============================================================================
module bitblt_cov
  import bitblt_pkg::*;
#(
  parameter int WFB = 64,
  parameter int HFB = 48
)(
  input  logic       clk,
  input  logic       smp,
  input  logic       report,
  input  logic [2:0] cmd,
  input  logic [3:0] rop,
  input  logic       ck_en,
  input  int         sbase,
  input  int         dbase,
  input  int         sx,
  input  int         sy,
  input  int         dx,
  input  int         dy,
  input  int         w,
  input  int         h,
  input  int         sstride,
  input  int         dstride,
  input  int         px,
  input  int         skip_cnt,
  input  logic       clipped_f,
  input  logic       err_f,
  input  logic [3:0] err_code = 4'd0
);

  // 1. Single Bins (37 bins)
  int b_cmd [0:3];
  int b_rop [0:8];
  int b_ck  [0:2];   // 0: no_match, 1: partial_match, 2: all_match
  int b_sz  [0:4];   // 0: 1x1, 1: multi_row, 2: multi_col, 3: zero, 4: bigger_fb
  int b_clp [0:4];   // 0: left, 1: right, 2: top, 3: bottom, 4: none
  int b_ovl [0:5];   // 0: none, 1: horiz, 2: vert, 3: 2d, 4: dst_after, 5: dst_before
  int b_str [0:1];   // 0: same, 1: diff
  int b_err [0:2];   // 0: ERR_START_BUSY (1), 1: ERR_OVL_UNSUP (3), 2: ERR_INVALID_CMD (2)

  // 2. Cross Coverage Bins (24 bins)
  int cx_cmd_clip [0:3][0:1]; // [cmd 0..3][0: no_clip, 1: clipped] -> 8 bins
  int cx_cmd_ovl  [0:2][0:3]; // [0:COPY, 1:CK, 2:ROP][0:none, 1:h, 2:v, 3:2d] -> 12 bins
  int cx_ck_clip  [0:1];      // [0: ck_no_clip, 1: ck_clipped] -> 2 bins
  int cx_rmw_ovl  [0:1];      // [0: rmw_no_ovl, 1: rmw_ovl] -> 2 bins

  logic has_src, is_rmw, ck_used, is_zero, same_buf, rect_ovl;
  logic c_left, c_right, c_top, c_bottom;
  int   ovl_kind, cmd_src_idx;

  always_comb begin
    has_src  = (cmd == CMD_COPY) || (cmd == CMD_CK) ||
               (cmd == CMD_ROP && rop_needs_src(rop));
    is_rmw   = (cmd == CMD_ROP) && rop_needs_dst(rop);
    ck_used  = has_src && ((cmd == CMD_CK) || (cmd == CMD_ROP && ck_en));
    is_zero  = (w == 0) || (h == 0);

    c_left   = (dx < 0) || (has_src && (sx < 0));
    c_right  = ((dx + w) > WFB) || (has_src && ((sx + w) > WFB));
    c_top    = (dy < 0) || (has_src && (sy < 0));
    c_bottom = ((dy + h) > HFB) || (has_src && ((sy + h) > HFB));

    same_buf = (sbase == dbase) && (sstride == dstride);
    rect_ovl = same_buf && has_src && !is_zero &&
               ((dx - sx) < w) && ((sx - dx) < w) &&
               ((dy - sy) < h) && ((sy - dy) < h);

    if (!rect_ovl)
      ovl_kind = 0;
    else if ((dy == sy) && (dx != sx))
      ovl_kind = 1;
    else if ((dx == sx) && (dy != sy))
      ovl_kind = 2;
    else
      ovl_kind = 3;

    case (cmd)
      CMD_COPY: cmd_src_idx = 0;
      CMD_CK:   cmd_src_idx = 1;
      default:  cmd_src_idx = 2;
    endcase
  end

  int single_hit, cross_hit, total_hit;

  always_ff @(posedge clk) begin
    if (smp) begin
      if (err_f) begin
        if      (err_code == ERR_OVL_UNSUP)  b_err[1]++;
        else if (err_code == ERR_INVALID_CMD) b_err[2]++;
        else                                 b_err[0]++;
      end else begin
        // Command
        if (cmd <= 3'd3) b_cmd[cmd]++;

        // ROP mode
        if (cmd == CMD_ROP && rop <= 4'd8) b_rop[rop]++;

        // Color Key
        if (ck_used && px > 0) begin
          if (skip_cnt == 0)       b_ck[0]++;
          else if (skip_cnt == px) b_ck[2]++;
          else                     b_ck[1]++;
        end

        // Size
        if (is_zero)                     b_sz[3]++;
        else if (w == 1 && h == 1)       b_sz[0]++;
        if (!is_zero && h > 1)           b_sz[1]++;
        if (!is_zero && w > 1)           b_sz[2]++;
        if (!is_zero && (w > WFB || h > HFB)) b_sz[4]++;

        // Clipping
        if (!is_zero) begin
          if (!clipped_f) b_clp[4]++;
          if (c_left)     b_clp[0]++;
          if (c_right)    b_clp[1]++;
          if (c_top)      b_clp[2]++;
          if (c_bottom)   b_clp[3]++;
        end

        // Overlap
        if (has_src && !is_zero) begin
          b_ovl[ovl_kind]++;
          if (rect_ovl) begin
            if ((dy > sy) || ((dy == sy) && (dx > sx))) b_ovl[4]++;
            else                                        b_ovl[5]++;
          end
        end

        // Stride
        if (has_src) begin
          if (sstride == dstride) b_str[0]++;
          else                    b_str[1]++;
        end

        // Cross Coverage
        if (!is_zero && cmd <= 3'd3) begin
          cx_cmd_clip[cmd][clipped_f ? 1 : 0]++;
          if (has_src)
            cx_cmd_ovl[cmd_src_idx][ovl_kind]++;
          if (ck_used)
            cx_ck_clip[clipped_f ? 1 : 0]++;
          if (is_rmw)
            cx_rmw_ovl[rect_ovl ? 1 : 0]++;
        end
      end
    end

    if (report) begin
      single_hit = 0;
      cross_hit  = 0;
      for (int i = 0; i < 4; i++) if (b_cmd[i] > 0) single_hit++;
      for (int i = 0; i < 9; i++) if (b_rop[i] > 0) single_hit++;
      for (int i = 0; i < 3; i++) if (b_ck[i]  > 0) single_hit++;
      for (int i = 0; i < 5; i++) if (b_sz[i]  > 0) single_hit++;
      for (int i = 0; i < 5; i++) if (b_clp[i] > 0) single_hit++;
      for (int i = 0; i < 6; i++) if (b_ovl[i] > 0) single_hit++;
      for (int i = 0; i < 2; i++) if (b_str[i] > 0) single_hit++;
      for (int i = 0; i < 3; i++) if (b_err[i] > 0) single_hit++;

      for (int c = 0; c < 4; c++)
        for (int k = 0; k < 2; k++)
          if (cx_cmd_clip[c][k] > 0) cross_hit++;
      for (int c = 0; c < 3; c++)
        for (int o = 0; o < 4; o++)
          if (cx_cmd_ovl[c][o] > 0) cross_hit++;
      for (int k = 0; k < 2; k++) begin
        if (cx_ck_clip[k] > 0) cross_hit++;
        if (cx_rmw_ovl[k] > 0) cross_hit++;
      end

      total_hit = single_hit + cross_hit;

      $display("============================================================");
      $display("FUNCTIONAL COVERAGE REPORT");
      $display("  Command (4)    : COPY=%0d FILL=%0d CK=%0d ROP=%0d", b_cmd[0], b_cmd[1], b_cmd[2], b_cmd[3]);
      $display("  ROP (9)        : COPY=%0d AND=%0d OR=%0d XOR=%0d ~S=%0d ~D=%0d CLR=%0d SET=%0d NOP=%0d",
               b_rop[0], b_rop[1], b_rop[2], b_rop[3], b_rop[4], b_rop[5], b_rop[6], b_rop[7], b_rop[8]);
      $display("  ColorKey (3)   : no_match=%0d partial=%0d all_match=%0d", b_ck[0], b_ck[1], b_ck[2]);
      $display("  Size (5)       : 1x1=%0d m_row=%0d m_col=%0d zero=%0d >FB=%0d", b_sz[0], b_sz[1], b_sz[2], b_sz[3], b_sz[4]);
      $display("  Clipping (5)   : L=%0d R=%0d T=%0d B=%0d none=%0d", b_clp[0], b_clp[1], b_clp[2], b_clp[3], b_clp[4]);
      $display("  Overlap (6)    : none=%0d H=%0d V=%0d 2D=%0d dst_after=%0d dst_before=%0d",
               b_ovl[0], b_ovl[1], b_ovl[2], b_ovl[3], b_ovl[4], b_ovl[5]);
      $display("  Stride (2)     : same=%0d diff=%0d", b_str[0], b_str[1]);
      $display("  Error (3)      : START_BUSY=%0d OVL_UNSUP=%0d INVALID_OP=%0d", b_err[0], b_err[1], b_err[2]);
      $display("  Single Bins    : %0d / 37 (%0.1f%%)", single_hit, real'(single_hit)*100.0/37.0);
      $display("  Cross Bins     : %0d / 24 (%0.1f%%)", cross_hit,  real'(cross_hit)*100.0/24.0);
      $display("  TOTAL COVERAGE : %0d / 61 (%0.1f%%)", total_hit,  real'(total_hit)*100.0/61.0);
      $display("============================================================");
    end
  end
endmodule