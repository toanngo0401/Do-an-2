# Them tin hieu vao cua so song roi chay het testbench
set T /tb_bitblt
set D /tb_bitblt/dut
set C /tb_bitblt/dut/u_ctrl

add_wave_divider "Clock / CPU"
add_wave $T/clk $T/rst_n $T/reg_wr_en $T/reg_rd_en
add_wave -radix hex $T/reg_addr $T/reg_wdata $T/reg_rdata

add_wave_divider "Trang thai"
add_wave $D/busy $D/done $D/start_req $D/st_error $D/clipped
add_wave -radix unsigned $D/err_code $C/state

add_wave_divider "Cat bien / chong lan"
add_wave -radix dec $C/imin $C/imax $C/jmin $C/jmax
add_wave $C/lin_ok $C/rev_scan

add_wave_divider "Ong dan"
add_wave $C/s0_active $C/issue_ok $C/s1_valid $C/s2_valid
add_wave -radix unsigned $C/rmw_cnt
add_wave $C/ck_match $C/skip_pixel $C/write_fire

add_wave_divider "Port A - doc nguon"
add_wave $D/c_a_en
add_wave -radix unsigned $D/c_a_addr
add_wave -radix hex $D/a_dout

add_wave_divider "Port B - dich"
add_wave $D/c_b_en $D/c_b_we
add_wave -radix unsigned $D/c_b_addr
add_wave -radix hex $D/c_b_din $D/b_dout

run all
