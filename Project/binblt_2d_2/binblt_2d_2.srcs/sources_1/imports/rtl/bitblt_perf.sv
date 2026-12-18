// ============================================================================
// bitblt_perf.sv - bo dem hieu nang. Xoa khi nhan START, giu gia tri sau DONE.
//   CPP = cycle / pixel ; throughput = fclk / CPP
//
// VA LOI: 'clear' la xoa DONG BO. Ban cu viet "if (!rst_n || clear)" trong khoi
// always_ff @(posedge clk or negedge rst_n) nen Vivado suy ra xoa BAT DONG BO
// (FDCE) dieu khien boi tin hieu to hop 'clear' (nguy co glitch, them rang buoc
// recovery/removal). Nay chi rst_n la bat dong bo.
// ============================================================================
module bitblt_perf (
  input  logic        clk,
  input  logic        rst_n,
  input  logic        clear,
  input  logic        busy,
  input  logic        ev_pixel,
  input  logic        ev_src_rd,
  input  logic        ev_dst_rd,
  input  logic        ev_dst_wr,
  input  logic        ev_skip,
  input  logic        ev_stall,
  output logic [31:0] cnt_cycle,
  output logic [31:0] cnt_pixel,
  output logic [31:0] cnt_src_rd,
  output logic [31:0] cnt_dst_rd,
  output logic [31:0] cnt_dst_wr,
  output logic [31:0] cnt_skip,
  output logic [31:0] cnt_stall
);
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      cnt_cycle  <= '0; cnt_pixel <= '0; cnt_src_rd <= '0; cnt_dst_rd <= '0;
      cnt_dst_wr <= '0; cnt_skip  <= '0; cnt_stall  <= '0;
    end else if (clear) begin
      cnt_cycle  <= '0; cnt_pixel <= '0; cnt_src_rd <= '0; cnt_dst_rd <= '0;
      cnt_dst_wr <= '0; cnt_skip  <= '0; cnt_stall  <= '0;
    end else begin
      if (busy)      cnt_cycle  <= cnt_cycle  + 1'b1;
      if (ev_pixel)  cnt_pixel  <= cnt_pixel  + 1'b1;
      if (ev_src_rd) cnt_src_rd <= cnt_src_rd + 1'b1;
      if (ev_dst_rd) cnt_dst_rd <= cnt_dst_rd + 1'b1;
      if (ev_dst_wr) cnt_dst_wr <= cnt_dst_wr + 1'b1;
      if (ev_skip)   cnt_skip   <= cnt_skip   + 1'b1;
      if (ev_stall)  cnt_stall  <= cnt_stall  + 1'b1;
    end
  end
endmodule
