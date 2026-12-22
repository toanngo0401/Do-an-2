# Chay trong xsim: bo qua giai doan nap anh (~240 us), chi ghi hoat dong khi chay cac lenh
run 245 us
open_saif activity.saif
log_saif [get_objects -r /tb_power/dut/*]
run 1100 us
close_saif
exit
