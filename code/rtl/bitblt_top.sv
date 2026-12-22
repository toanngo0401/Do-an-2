// ============================================================================
// bitblt_top.sv - Lop IP BitBLT 2D: regs + ctrl + perf + framebuffer RAM
// ============================================================================
module bitblt_top
  import bitblt_pkg::*;
#(
  parameter int PW        = 16,
  parameter int WFB       = 320,
  parameter int HFB       = 240,
  parameter int MEM_DEPTH = WFB * HFB,
  parameter int ADDR_W    = $clog2(MEM_DEPTH)
)(
  input  logic              clk,
  input  logic              rst_n,
  // bus thanh ghi (CPU)
  input  logic              reg_wr_en,
  input  logic              reg_rd_en,
  input  logic [7:0]        reg_addr,
  input  logic [31:0]       reg_wdata,
  output logic [31:0]       reg_rdata,
  // cong host vao framebuffer
  input  logic              host_en,
  input  logic              host_we,
  input  logic [ADDR_W-1:0] host_addr,
  input  logic [PW-1:0]     host_wdata,
  output logic [PW-1:0]     host_rdata
);

  logic        start_acc, soft_rst, start_req, busy_eff, st_error;
  logic [2:0]  cfg_cmd;
  logic        cfg_ck_en;
  logic [31:0] cfg_src_base, cfg_dst_base, cfg_src_x, cfg_src_y, cfg_dst_x, cfg_dst_y;
  logic [31:0] cfg_width, cfg_height, cfg_src_stride, cfg_dst_stride;
  logic [31:0] cfg_color_key, cfg_fill_color, cfg_rop_mode;

  logic        busy, done, err_pulse, clipped;
  logic [3:0]  err_code;

  logic              c_a_en, c_b_en, c_b_we;
  logic [ADDR_W-1:0] c_a_addr, c_b_addr;
  logic [PW-1:0]     c_b_din, a_dout, b_dout;

  logic ev_pixel, ev_src_rd, ev_dst_rd, ev_dst_wr, ev_skip, ev_stall;
  logic [31:0] cnt_cycle, cnt_pixel, cnt_src_rd, cnt_dst_rd, cnt_dst_wr, cnt_skip, cnt_stall;

  localparam int CW = 20;
  logic                 dbg_proc, dbg_st_wr, dbg_skip, dbg_ck_match;
  logic signed [CW-1:0] dbg_wr_x, dbg_wr_y, dbg_i_cur, dbg_j_cur, dbg_i_lo, dbg_i_hi, dbg_j_lo, dbg_j_hi;
  logic [31:0]          dbg_pix_cnt, dbg_total;
  logic [95:0]          dbg_cfg;

  bitblt_regs u_regs (
    .clk, .rst_n,
    .wr_en(reg_wr_en), .rd_en(reg_rd_en), .addr(reg_addr), .wdata(reg_wdata), .rdata(reg_rdata),
    .busy, .done, .err_pulse, .err_code_in(err_code), .clipped,
    .cnt_cycle, .cnt_pixel, .cnt_src_rd, .cnt_dst_rd, .cnt_dst_wr, .cnt_skip, .cnt_stall,
    .start_acc, .soft_rst, .start_req, .busy_eff, .st_error,
    .cfg_cmd, .cfg_ck_en,
    .cfg_src_base, .cfg_dst_base, .cfg_src_x, .cfg_src_y, .cfg_dst_x, .cfg_dst_y,
    .cfg_width, .cfg_height, .cfg_src_stride, .cfg_dst_stride,
    .cfg_color_key, .cfg_fill_color, .cfg_rop_mode
  );

  bitblt_ctrl #(.PW(PW), .WFB(WFB), .HFB(HFB), .ADDR_W(ADDR_W), .CW(CW)) u_ctrl (
    .clk, .rst_n, .start_acc, .soft_rst,
    .cfg_cmd, .cfg_rop(cfg_rop_mode[3:0]), .cfg_ck_en,
    .cfg_sbase(cfg_src_base[ADDR_W-1:0]), .cfg_dbase(cfg_dst_base[ADDR_W-1:0]),
    .cfg_sx(cfg_src_x[15:0]), .cfg_sy(cfg_src_y[15:0]),
    .cfg_dx(cfg_dst_x[15:0]), .cfg_dy(cfg_dst_y[15:0]),
    .cfg_w(cfg_width[CW-1:0]), .cfg_h(cfg_height[CW-1:0]),
    .cfg_sstride(cfg_src_stride[15:0]), .cfg_dstride(cfg_dst_stride[15:0]),
    .cfg_key(cfg_color_key[PW-1:0]), .cfg_fill(cfg_fill_color[PW-1:0]),
    .busy, .done, .err_pulse, .err_code, .clipped,
    .a_en(c_a_en), .a_addr(c_a_addr), .a_dout,
    .b_en(c_b_en), .b_we(c_b_we), .b_addr(c_b_addr), .b_din(c_b_din), .b_dout,
    .ev_pixel, .ev_src_rd, .ev_dst_rd, .ev_dst_wr, .ev_skip, .ev_stall,
    .dbg_proc, .dbg_st_wr, .dbg_skip, .dbg_ck_match,
    .dbg_wr_x, .dbg_wr_y, .dbg_i_cur, .dbg_j_cur,
    .dbg_i_lo, .dbg_i_hi, .dbg_j_lo, .dbg_j_hi,
    .dbg_pix_cnt, .dbg_total, .dbg_cfg
  );

  bitblt_perf u_perf (
    .clk, .rst_n, .clear(start_acc), .busy,
    .ev_pixel, .ev_src_rd, .ev_dst_rd, .ev_dst_wr, .ev_skip, .ev_stall,
    .cnt_cycle, .cnt_pixel, .cnt_src_rd, .cnt_dst_rd, .cnt_dst_wr, .cnt_skip, .cnt_stall
  );

  (* keep = "true", max_fanout = 4 *) logic              m_a_en, m_b_en, m_b_we;
  (* keep = "true", max_fanout = 4 *) logic [ADDR_W-1:0] m_a_addr, m_b_addr;
  logic [PW-1:0]                                         m_b_din;

  assign m_a_en   = busy_eff ? c_a_en   : (host_en && !host_we);
  assign m_a_addr = busy_eff ? c_a_addr : host_addr;
  assign m_b_en   = busy_eff ? c_b_en   : (host_en &&  host_we);
  assign m_b_we   = busy_eff ? c_b_we   : (host_en &&  host_we);
  assign m_b_addr = busy_eff ? c_b_addr : host_addr;
  assign m_b_din  = busy_eff ? c_b_din  : host_wdata;

  fb_ram_tdp #(.PW(PW), .DEPTH(MEM_DEPTH), .AW(ADDR_W)) u_fb (
    .clk,
    .a_en(m_a_en), .a_addr(m_a_addr), .a_dout(a_dout),
    .b_en(m_b_en), .b_we(m_b_we), .b_addr(m_b_addr), .b_din(m_b_din), .b_dout(b_dout)
  );

  assign host_rdata = a_dout;

endmodule