import bitblt_pkg::*;

module bitblt_rop_alu #(
    parameter PW = 16
)(
    input  logic [PW-1:0] src_data,
    input  logic [PW-1:0] dst_data,
    input  logic [PW-1:0] fill_color,
    input  logic [2:0]    cmd,
    input  logic [3:0]    rop_mode,
    output logic [PW-1:0] result
);
    always_comb begin
        if (cmd == CMD_FILL) begin
            result = fill_color;
        end else if (cmd == CMD_COPY || cmd == CMD_CK) begin
            result = src_data;
        end else begin
            case (rop_mode)
                ROP_COPY:    result = src_data;
                ROP_AND:     result = src_data & dst_data;
                ROP_OR:      result = src_data | dst_data;
                ROP_XOR:     result = src_data ^ dst_data;
                ROP_NOT_SRC: result = ~src_data;
                ROP_NOT_DST: result = ~dst_data;
                ROP_CLEAR:   result = '0;
                ROP_SET:     result = '1;
                ROP_NOOP:    result = dst_data;
                default:     result = src_data;
            endcase
        end
    end
endmodule