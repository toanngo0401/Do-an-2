# PROJECT CONTEXT: 2D BitBLT Graphics Engine (Đồ án 2)

> **Purpose:** Machine-readable & human-readable project handoff document. Paste or attach this file at the start of any AI session to provide complete context on architecture, RTL status, verification results, and FPGA implementation metrics.

---

## 1. Quick Metadata
* **Project Name:** 2D BitBLT (Bit Block Transfer) Hardware Graphics Accelerator
* **Academic Context:** Đồ án 2 (Digital IC / FPGA Design)
* **HDL & Verification Stack:** SystemVerilog (`.sv`), Python 3.12 (`Pillow` for framebuffer image reconstruction)
* **EDA Tool & Flow:** AMD/Xilinx Vivado `2026.1` (XSim Behavioral Simulation + Out-of-Context Synthesis & Implementation)
* **Target FPGA Device:** Xilinx Artix-7 `xc7a200tfbg676-2`
* **Workspace Root:** `C:\Users\ngoth\Documents\Doan2\Project\bitblt_2d`
* **Current Milestone:** RTL Design, Functional/Visual Verification, Post-Implementation Timing/Area/Power Closure **COMPLETED**. Ready for final report writing or SoC/AXI integration.

---

## 2. Hardware Architecture & Module Hierarchy

The design is encapsulated under top-level module `bitblt_top` (`bitblt_2d.srcs/sources_1/imports/rtl/bitblt_top.sv`), synthesized in `-mode out_of_context`:

1. **`bitblt_top` (Top-Level Wrapper):**
   * Integrates control engine, register file, performance counters, and internal framebuffer memory.
2. **`u_ctrl` (`bitblt_ctrl.sv`) — Core BitBLT Engine & Datapath:**
   * **FSM:** Sequential-encoded finite state machine orchestrating command fetch, address generation, Read-Modify-Write (RMW) pipeline, and completion signaling.
   * **Supported 2D Operations:**
     * Solid Color Fill (`FILL`)
     * 2D Block Copy (`COPY`) with automatic scan-direction reversal (`+X/+Y` vs. `-X/-Y`) when source and destination rectangles overlap (`ovl_copy`).
     * Raster Operations (`ROP`): Bitwise logic operations between source and destination pixels (e.g., `DST = SRC ^ DST` for XOR).
     * Color Keying: Transparent pixel skipping based on key color match.
     * Hardware Clipping: 4-edge boundary clipping (`X_MIN`, `X_MAX`, `Y_MIN`, `Y_MAX`) preventing out-of-bounds memory corruption.
   * **Address Generator:** Linear pixel address computation ($Addr = y \times \text{stride} + x$) mapped onto dedicated `DSP48E1` slices.
3. **`u_regs` (`bitblt_regs.sv`) — Configuration & Status Register File:**
   * Stores command opcodes, source/destination coordinates $(x, y)$, block dimensions $(width, height)$, stride, foreground/key colors, ROP codes, clipping window bounds, and start/busy/done status flags.
   * Combinational read interface (`rd_addr` $\rightarrow$ `rd_data`).
4. **`u_perf` (`bitblt_perf.sv`) — Hardware Performance Monitor:**
   * Tracks execution clock cycles and processed pixel counts per BitBLT command for hardware benchmarking.
5. **`u_fb` — Internal Framebuffer Memory:**
   * **Capacity:** $12,288 \times 16\text{-bit} = 192\text{ Kb}$ (organized as 4 frame partitions $\times 64 \times 48$ pixels).
   * **Pixel Format:** `RGB565` (16 bits per pixel).
   * **Physical Inference:** Mapped cleanly to **8 Block RAM Tiles** (`RAMB36E1`, 1-cycle read latency).

---

## 3. Verification & Visual Proof Status

### 3.1 Simulation Environment
* **Testbench:** `tb_bitblt` (`tb_bitblt.sv`) running in Vivado XSim (`bitblt_2d.sim/sim_1/behav/xsim`).
* **Visual Verification Script:** `tests/make_visual.py` (Python 3.12 + `PIL`). Parses pre-execution and post-execution `.hex` memory dumps (stride $64 \times 48$, RGB565), scales images by $6\times$ (nearest-neighbor), and outputs comparison PNGs to `tests/visual_out/`.

### 3.2 Key Verified Testcases
* **`t0026` (`clip_fill_all4` — Fill + 4-Edge Clipping):**
  * **Input:** $64 \times 48$ random RGB565 noise buffer (`t0026_before.png`).
  * **Output:** Draws a solid cyan $54 \times 38$ rectangle at top-left (`t0026_after.png`), cleanly clipping out-of-bounds requests and leaving the rightmost 10 columns and bottom 10 rows intact.
* **`t0050` (`perf_xor` — Bitwise ROP XOR):**
  * **Input:** $64 \times 48$ random noise buffer (`t0050_before.png`).
  * **Output:** Applies bitwise `DST = SRC ^ DST` across a $48 \times 36$ target region (`t0050_after.png`), verifying the Read-Modify-Write pipeline and ROP ALU.
* **`t0033` (`ovl_copy_2d_pp` — Overlapping 2D Block Copy):**
  * Verifies hazard-free memory copy when `SRC` and `DST` regions overlap by dynamically adjusting horizontal/vertical iteration directions.
* **`t0045` (`perf_ck50` — 50% Color Keying Benchmark):**
  * Measures cycle efficiency under 50% transparency hit rate (operates on a non-zero partition offset in the 12,288-word framebuffer).

---

## 4. FPGA Implementation Results (`xc7a200tfbg676-2`)

### 4.1 Timing Closure & Maximum Operating Frequency ($F_{max}$)
* **Constraint (`timing.xdc`):** `create_clock -period 10.000 -name sys_clk [get_ports clk]` ($100\text{ MHz}$ target).
* **Timing Status:** **ALL CONSTRAINTS MET** (`0` failing endpoints across Setup, Hold, and Pulse Width).
  * **Setup:** `WNS = 1.433 ns` | `TNS = 0.000 ns` (`0 / 1,691` endpoints failing)
  * **Hold:** `WHS = 0.156 ns` | `THS = 0.000 ns` (`0 / 1,691` endpoints failing)
  * **Pulse Width:** `WPWS = 4.500 ns` | `TPWS = 0.000 ns` (`0 / 1,121` endpoints failing)
* **Critical Path Delay ($T_{min}$):**
  $$T_{min} = T_{clk} - WNS = 10.000 - 1.433 = 8.567\text{ ns}$$
* **Maximum Clock Frequency ($F_{max}$):**
  $$F_{max} = \frac{1000}{8.567} \approx 116.73\text{ MHz}$$

### 4.2 Post-Implementation Resource Utilization
| Resource Type | `bitblt_top` (Total) | `u_ctrl` | `u_regs` | `u_perf` | Available (`xc7a200t`) | Utilization (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Slice LUTs** | **1,322** | 806 | 195 | 322 | 134,600 | **0.98%** |
| **LUT as Logic** | **1,322** | 806 | 195 | 322 | 134,600 | **0.98%** |
| **Slice Registers (FF)** | **1,103** | 452 | 427 | 224 | 269,200 | **0.41%** |
| **Occupied Slices** | **601** | 304 | 287 | 94 | 33,650 | **1.79%** |
| **Block RAM Tile** | **8** (`u_fb`) | 0 | 0 | 0 | 365 | **2.19%** |
| **DSPs (`DSP48E1`)** | **2** | 2 | 0 | 0 | 740 | **0.27%** |

*(Note: Sum of child LUTs is $806 + 195 + 322 = 1,323$; Vivado merged 1 cross-hierarchy LUT into `1,322` total during physical optimization. Zero latches inferred.)*

### 4.3 Post-Implementation Power & Thermal Analysis
* **Total On-Chip Power:** **0.138 W** ($138\text{ mW}$)
  * **Device Static Power:** `0.122 W` (89%)
  * **Dynamic Power:** `0.015 W` (11%) — Breakdown: BRAM `0.007 W` (45%), Clocks `0.003 W` (22%), Logic `0.002 W` (15%), Signals `0.002 W` (14%), DSP `0.001 W` (4%).
* **Thermal Status:** Junction Temperature = **$25.3^\circ\text{C}$** (Ambient $25.0^\circ\text{C}$), Thermal Margin = **$59.7^\circ\text{C}$** ($31.6\text{ W}$).

### 4.4 Known Non-Critical Warnings (Optional Cleanup)
* `[Synth 8-7137]` (`bitblt_ctrl.sv:99`): `r_cmd_reg` has async reset/set priority notice; functionally safe, can be silenced by assigning constant `'0` under `if (!rst_n)`.
* `[Synth 8-7129]`: `rd_en` port in `bitblt_regs` is unconnected because register reads are purely combinational.
* `[Synth 8-7052]`: `u_fb/mem_reg_0` BRAM omits optional output pipeline register to preserve 1-cycle read latency (timing already passes at $116.73\text{ MHz}$).

---

## 5. Recommended Next Steps for Future AI Sessions
1. **Report Generation (Đồ án 2):** Use the exact tables, formulas, and visual testcases (`t0026`, `t0050`) above to draft the technical report chapters (System Architecture, RTL Implementation, Simulation & Visual Verification, FPGA Synthesis & Implementation Evaluation).
2. **SoC / Board Deployment (If extending):** Wrap `bitblt_regs` with an **AXI4-Lite** slave interface for CPU control (MicroBlaze / Zynq PS) and add a **VGA/HDMI** scanout controller reading from `u_fb` to display live 2D graphics on a physical monitor.