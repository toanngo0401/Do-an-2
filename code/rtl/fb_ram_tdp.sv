module fb_ram_tdp #(
  parameter int PW    = 16,
  parameter int DEPTH = 12288,
  parameter int AW    = $clog2(DEPTH)
)(
  input  logic          clk,
  // Port A
  input  logic          a_en,
  input  logic [AW-1:0] a_addr,
  output logic [PW-1:0] a_dout = '0,
  // Port B
  input  logic          b_en,
  input  logic          b_we,
  input  logic [AW-1:0] b_addr,
  input  logic [PW-1:0] b_din,
  output logic [PW-1:0] b_dout = '0
);
  (* ram_style = "block" *) logic [PW-1:0] mem [0:DEPTH-1];
  logic [PW-1:0] a_ram_dout = '0;
  logic [PW-1:0] b_ram_dout = '0;

  initial begin
    for (int i = 0; i < DEPTH; i++) mem[i] = '0;
  end

  always_ff @(posedge clk) begin
    if (a_en) a_ram_dout <= mem[a_addr];
    a_dout <= a_ram_dout;
  end

  always_ff @(posedge clk) begin
    if (b_en) begin
      if (b_we) mem[b_addr] <= b_din;
      b_ram_dout <= mem[b_addr];
    end
    b_dout <= b_ram_dout;
  end
endmodule