// ============================================================================
// bitblt_regs.sv - register file + STATUS + xu ly START
//
// START duoc ghi vao CONTROL[0]. Cau hinh (CMD, CK_EN, ...) duoc cap nhat cung
// canh clock voi START, nen xung start_acc tre 1 chu ky (start_pend) de ctrl
// luon chup duoc gia tri moi. Trong chu ky do BUSY da doc la 1 (busy_eff).
// START khi BUSY: bi bo qua, set ERROR, ERR_CODE = 1.
// ============================================================================
module bitblt_regs
  import bitblt_pkg::*;
(
  input  logic        clk,
  input  logic        rst_n,
  // bus CPU
  input  logic        wr_en,
  input  logic        rd_en,
  input  logic [7:0]  addr,
  input  logic [31:0] wdata,
  output logic [31:0] rdata,
  // tu ctrl
  input  logic        busy,
  input  logic        done,
  input  logic        err_pulse,
  input  logic [3:0]  err_code_in,
  input  logic        clipped,
  // perf counters
  input  logic [31:0] cnt_cycle, cnt_pixel, cnt_src_rd, cnt_dst_rd,
  input  logic [31:0] cnt_dst_wr, cnt_skip, cnt_stall,
  // sang ctrl
  output logic        start_acc,
  output logic        soft_rst,
  output logic        start_req,
  output logic        busy_eff,
  output logic        st_error,
  output logic [2:0]  cfg_cmd,
  output logic        cfg_ck_en,
  output logic [31:0] cfg_src_base, cfg_dst_base,
  output logic [31:0] cfg_src_x, cfg_src_y, cfg_dst_x, cfg_dst_y,
  output logic [31:0] cfg_width, cfg_height, cfg_src_stride, cfg_dst_stride,
  output logic [31:0] cfg_color_key, cfg_fill_color, cfg_rop_mode
);
  logic       start_pend, done_q, error_q;
  logic [3:0] err_code_q;

  wire ctl_wr    = wr_en && (addr == REG_CONTROL);
  assign start_req = ctl_wr && wdata[0];
  assign soft_rst  = ctl_wr && wdata[1];
  assign busy_eff  = busy || start_pend;
  wire   start_now = start_req && !busy_eff && !soft_rst;
  assign start_acc = start_pend;
  assign st_error  = error_q;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      start_pend <= 1'b0; done_q <= 1'b0; error_q <= 1'b0; err_code_q <= '0;
      cfg_cmd <= '0; cfg_ck_en <= 1'b0;
      cfg_src_base <= '0; cfg_dst_base <= '0;
      cfg_src_x <= '0; cfg_src_y <= '0; cfg_dst_x <= '0; cfg_dst_y <= '0;
      cfg_width <= '0; cfg_height <= '0; cfg_src_stride <= '0; cfg_dst_stride <= '0;
      cfg_color_key <= '0; cfg_fill_color <= '0; cfg_rop_mode <= '0;
    end else begin
      start_pend <= start_now;

      if (wr_en) begin
        case (addr)
          REG_CONTROL:    begin cfg_cmd <= wdata[4:2]; cfg_ck_en <= wdata[5]; end
          REG_STATUS:     begin                                    // write-1-to-clear
                            if (wdata[1]) done_q <= 1'b0;
                            if (wdata[2]) begin error_q <= 1'b0; err_code_q <= '0; end
                          end
          REG_SRC_BASE:   cfg_src_base   <= wdata;
          REG_DST_BASE:   cfg_dst_base   <= wdata;
          REG_SRC_X:      cfg_src_x      <= wdata;
          REG_SRC_Y:      cfg_src_y      <= wdata;
          REG_DST_X:      cfg_dst_x      <= wdata;
          REG_DST_Y:      cfg_dst_y      <= wdata;
          REG_WIDTH:      cfg_width      <= wdata;
          REG_HEIGHT:     cfg_height     <= wdata;
          REG_SRC_STRIDE: cfg_src_stride <= wdata;
          REG_DST_STRIDE: cfg_dst_stride <= wdata;
          REG_COLOR_KEY:  cfg_color_key  <= wdata;
          REG_FILL_COLOR: cfg_fill_color <= wdata;
          REG_ROP_MODE:   cfg_rop_mode   <= wdata;
          default: ;
        endcase
      end

      // cac su kien set/clear (dat SAU khoi case de uu tien hon W1C)
      if (soft_rst) begin
        done_q <= 1'b0; error_q <= 1'b0; err_code_q <= '0;
      end else if (start_now) begin
        done_q <= 1'b0; error_q <= 1'b0; err_code_q <= '0;
      end else if (start_req && busy_eff) begin
        error_q <= 1'b1; err_code_q <= ERR_START_BUSY;
      end
      if (done) done_q <= 1'b1;
      if (err_pulse) begin error_q <= 1'b1; err_code_q <= err_code_in; end
    end
  end

  // Doc thanh ghi dong bo: du lieu hop le 1 chu ky sau khi rd_en = 1
  logic [31:0] rd_mux;
  always_ff @(posedge clk or negedge rst_n)
    if (!rst_n)     rdata <= '0;
    else if (rd_en) rdata <= rd_mux;

  always_comb begin
    rd_mux = '0;
    case (addr)
      REG_CONTROL:    rd_mux = {26'b0, cfg_ck_en, cfg_cmd, 2'b0};
      REG_STATUS:     rd_mux = {24'b0, err_code_q, clipped, error_q, done_q, busy_eff};
      REG_SRC_BASE:   rd_mux = cfg_src_base;
      REG_DST_BASE:   rd_mux = cfg_dst_base;
      REG_SRC_X:      rd_mux = cfg_src_x;
      REG_SRC_Y:      rd_mux = cfg_src_y;
      REG_DST_X:      rd_mux = cfg_dst_x;
      REG_DST_Y:      rd_mux = cfg_dst_y;
      REG_WIDTH:      rd_mux = cfg_width;
      REG_HEIGHT:     rd_mux = cfg_height;
      REG_SRC_STRIDE: rd_mux = cfg_src_stride;
      REG_DST_STRIDE: rd_mux = cfg_dst_stride;
      REG_COLOR_KEY:  rd_mux = cfg_color_key;
      REG_FILL_COLOR: rd_mux = cfg_fill_color;
      REG_ROP_MODE:   rd_mux = cfg_rop_mode;
      REG_CNT_CYCLE:  rd_mux = cnt_cycle;
      REG_CNT_PIXEL:  rd_mux = cnt_pixel;
      REG_CNT_SRC_RD: rd_mux = cnt_src_rd;
      REG_CNT_DST_RD: rd_mux = cnt_dst_rd;
      REG_CNT_DST_WR: rd_mux = cnt_dst_wr;
      REG_CNT_SKIP:   rd_mux = cnt_skip;
      REG_CNT_STALL:  rd_mux = cnt_stall;
      default:        rd_mux = '0;
    endcase
  end
endmodule
