// Covergroup chuan SystemVerilog (chi bien dich khi regress.py --cg).
// Bo sung cho bitblt_cov.sv: de simulator tu tinh va in ti le coverage.
module bitblt_covergroup (
  input logic       clk,
  input logic       smp,
  input logic       report,
  input logic [2:0] cmd,
  input logic [3:0] rop,
  input logic       clipped_f,
  input logic       err_f,
  input logic [3:0] err_code
);
  covergroup cg_cmd;
    option.per_instance = 1;
    cp_cmd  : coverpoint cmd iff (!err_f) { bins c[] = {[0:3]}; }
    cp_rop  : coverpoint rop iff (!err_f && cmd == 3'd3) { bins r[] = {[0:8]}; }
    cp_clip : coverpoint clipped_f iff (!err_f);
    cp_err  : coverpoint err_code iff (err_f) { bins e[] = {[1:3]}; }
    cx_cmd_clip : cross cp_cmd, cp_clip;
  endgroup

  cg_cmd cg = new();

  always @(posedge clk) begin
    if (smp)    cg.sample();
    if (report) $display("COVERGROUP cg_cmd : %0.1f%%", cg.get_inst_coverage());
  end
endmodule
