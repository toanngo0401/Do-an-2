package bitblt_pkg;
  // Dia chi thanh ghi (byte offset)
  localparam logic [7:0] REG_CONTROL    = 8'h00;
  localparam logic [7:0] REG_STATUS     = 8'h04;
  localparam logic [7:0] REG_SRC_BASE   = 8'h08;
  localparam logic [7:0] REG_DST_BASE   = 8'h0C;
  localparam logic [7:0] REG_SRC_X      = 8'h10;
  localparam logic [7:0] REG_SRC_Y      = 8'h14;
  localparam logic [7:0] REG_DST_X      = 8'h18;
  localparam logic [7:0] REG_DST_Y      = 8'h1C;
  localparam logic [7:0] REG_WIDTH      = 8'h20;
  localparam logic [7:0] REG_HEIGHT     = 8'h24;
  localparam logic [7:0] REG_SRC_STRIDE = 8'h28;
  localparam logic [7:0] REG_DST_STRIDE = 8'h2C;
  localparam logic [7:0] REG_COLOR_KEY  = 8'h30;
  localparam logic [7:0] REG_FILL_COLOR = 8'h34;
  localparam logic [7:0] REG_ROP_MODE   = 8'h38;
  localparam logic [7:0] REG_CNT_CYCLE  = 8'h40;
  localparam logic [7:0] REG_CNT_PIXEL  = 8'h44;
  localparam logic [7:0] REG_CNT_SRC_RD = 8'h48;
  localparam logic [7:0] REG_CNT_DST_RD = 8'h4C;
  localparam logic [7:0] REG_CNT_DST_WR = 8'h50;
  localparam logic [7:0] REG_CNT_SKIP   = 8'h54;
  localparam logic [7:0] REG_CNT_STALL  = 8'h58;

  // Ma lenh CMD
  localparam logic [2:0] CMD_COPY   = 3'd0;
  localparam logic [2:0] CMD_FILL   = 3'd1;
  localparam logic [2:0] CMD_CK     = 3'd2;
  localparam logic [2:0] CMD_CKCOPY = 3'd2;
  localparam logic [2:0] CMD_ROP    = 3'd3;

  // Ma phep toan ROP
  localparam logic [3:0] ROP_COPY    = 4'd0;
  localparam logic [3:0] ROP_AND     = 4'd1;
  localparam logic [3:0] ROP_OR      = 4'd2;
  localparam logic [3:0] ROP_XOR     = 4'd3;
  localparam logic [3:0] ROP_NOT_SRC = 4'd4;
  localparam logic [3:0] ROP_NOT_DST = 4'd5;
  localparam logic [3:0] ROP_CLEAR   = 4'd6;
  localparam logic [3:0] ROP_SET     = 4'd7;
  localparam logic [3:0] ROP_NOOP    = 4'd8;

  // Ma loi STATUS.ERR_CODE
  localparam logic [3:0] ERR_NONE        = 4'd0;
  localparam logic [3:0] ERR_START_BUSY  = 4'd1;
  localparam logic [3:0] ERR_BAD_CMD     = 4'd2;
  localparam logic [3:0] ERR_INVALID_CMD = 4'd2;
  localparam logic [3:0] ERR_OVL_UNSUP   = 4'd3;

  function automatic logic rop_needs_src(input logic [3:0] rop);
    return (rop == ROP_COPY || rop == ROP_AND || rop == ROP_OR ||
            rop == ROP_XOR  || rop == ROP_NOT_SRC);
  endfunction

  function automatic logic rop_needs_dst(input logic [3:0] rop);
    return (rop == ROP_AND || rop == ROP_OR || rop == ROP_XOR || rop == ROP_NOT_DST);
  endfunction
endpackage