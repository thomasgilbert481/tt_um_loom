/*
 * loom_top: everything below the Tiny Tapeout wrapper. All parameters live
 * here (docs/ARCHITECTURE.md section 14).
 * SPDX-License-Identifier: Apache-2.0
 *
 * Timing contract: this module only wires submodules together and owns the
 * single-port arbitration for the instruction memory. The host wins the port
 * whenever it asks for it, which it is only allowed to do while `core_busy`
 * is low (RUN == 0 and no step in flight), so a core fetch is never lost.
 * All pad outputs are registers inside loom_pins or loom_spi_host.
 *
 * The retire record (tr_*) is simulation and debug only; it is exported so a
 * testbench can reach it, and left unconnected in tt_um_loom.
 *
 * VERSION reads 6 with the Ethernet receiver (SEMANTICS 6.13, D-037),
 * loom_erx, which sits beside loom_etx and is wired the same way: loom_core
 * feeds it the W-stage ERX_CTRL/ERX_STAT writes and the ERX_DATA pop and
 * reads its three CSRs back; loom_pins takes RRDY and REND for pin_in(15)
 * and pin_in(22). It reads the raw pads ui_in[0], [2], [3], [7] for its
 * falling-edge samples and PIN_IN[12:8] for the rising ones.
 *
 * VERSION read 5 with the Ethernet serializer (SEMANTICS 6.12, D-036),
 * loom_etx, which sits here beside loom_pins: loom_core feeds it the
 * W-stage writes of the ETX CSRs and reads ETX_CFG and ETX_STAT back into
 * its X-stage CSR mux, and loom_pins takes its status for pin_in(13/14)
 * and its pad pair for uo_out[1:0] while it is busy.
 *
 * VERSION read 4 from M3 slice B (SEMANTICS 6.11): the data memory is
 * the instruction memory, reached by LD/ST through the thread's own fetch
 * cycle. Slice A (VERSION 3) added the NRZI and Manchester encoders, USB and
 * CAN stuffing and the DIFF bit.
 *
 * Instruction-memory port arbitration with slice B: the core now drives a
 * write as well (an ST, `core_imem_we`/`core_imem_wdata`, presented in the
 * F cycle of the thread's completion slot). The host still wins the port
 * whenever it asks, which it may only do while `core_busy` is low, so the
 * two writers never meet.
 *
 * Instruction memory (D-020): IMEM_IMPL "MACRO" (default) is the 512 x 16
 * IHP SRAM macro and needs IMEM_WORDS 512; "FLOPS" is the flip-flop array of
 * any power-of-two size (see loom_imem). IMEM_WORDS sets the address width,
 * the default reset vectors t * IMEM_WORDS / 4 and CAPS[15:12].
 */

`default_nettype none

module loom_top #(
    parameter         IMEM_IMPL  = "MACRO",
    parameter [15:0]  IMEM_WORDS = 16'd512,
    parameter integer FIFO_DEPTH = 4,
    parameter [15:0]  ID_VALUE   = 16'h4C4D,
    parameter [15:0]  VERSION    = 16'h0006
) (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       clk,
    input  wire       rst_n,

    // Retire record (docs/SEMANTICS.md section 8), valid during W.
    output wire       tr_valid,
    output wire [1:0] tr_thread,
    output wire [9:0] tr_pc,
    output wire [15:0] tr_ir,
    output wire       tr_done,
    output wire       tr_we,
    output wire [2:0] tr_rd,
    output wire [15:0] tr_val,
    output wire [2:0] tr_flags,
    output wire [9:0] tr_next_pc
);

  localparam integer IMEM_AW = $clog2(IMEM_WORDS);
  localparam [31:0]  IMEM_LOG2 = $clog2(IMEM_WORDS);
  localparam [31:0]  FIFO_LOG2 = $clog2(FIFO_DEPTH);
  // CAPS (docs/SEMANTICS.md 5): [15:12] log2(IMEM_WORDS),
  // [11] Ethernet receiver (6.13, D-037),
  // [10] Ethernet serializer (6.12, D-036),
  // [9] bit-engine encoders, stuffing and DIFF (M3 slice A, 6.9.1),
  // [8] bit engine auto mode, [7] deadline-latched SETP, [6] boot ROM,
  // [5] data memory, [4] bit engine (manual mode), [3] FIFOs,
  // [2:0] log2(FIFO_DEPTH).
  localparam [15:0]  CAPS_VAL = {IMEM_LOG2[3:0],
                                 1'b1,    // [11] Ethernet receiver (6.13)
                                 1'b1,    // [10] Ethernet serializer (6.12)
                                 1'b1,    // [9] encoders, stuffing, DIFF (slice A)
                                 1'b0,    // [8] bit engine auto mode (M3)
                                 1'b1,    // [7] deadline-latched SETP
                                 1'b0,    // [6] boot ROM
                                 1'b1,    // [5] data memory (slice B, 6.11)
                                 1'b1,    // [4] bit engine, manual mode
                                 1'b1,    // [3] FIFOs
                                 FIFO_LOG2[2:0]};

  // --------------------------------------------------------------- host SPI
  wire       cs_active, byte_done, miso;
  wire [7:0] rx_byte, tx_byte;

  loom_spi_host u_spi (
      .clk(clk), .rst_n(rst_n),
      .cs_n_pad(ui_in[4]), .sck_pad(ui_in[5]), .mosi_pad(ui_in[6]),
      .miso(miso), .cs_active(cs_active),
      .byte_done(byte_done), .rx_byte(rx_byte), .tx_byte(tx_byte)
  );

  // ------------------------------------------------------------------- pins
  wire [31:0] pin_in_vec;
  wire [15:0] pin_in_reg, pin_out_reg;
  wire [7:0]  pin_oe_reg, od_mask_reg;
  wire        cw_valid, cw_od_we;
  wire [13:0] cw_out_mask, cw_out_data;
  wire [7:0]  cw_oe_mask, cw_oe_data, cw_od;
  wire [13:0] lw_out_mask, lw_out_data;
  wire [7:0]  lw_oe_mask, lw_oe_data;
  wire        h_pout_we, h_poe_we, h_od_we;
  wire [15:0] h_pout;
  wire [7:0]  h_poe, h_od;
  wire [5:0]  out_pins;
  wire [4:0]  etx_we;
  wire [15:0] etx_wdata;
  wire [9:0]  etx_cfg_rd;
  wire [4:0]  etx_stat_rd;
  wire        etx_rdy, etx_busy, etx_tdp, etx_tdn;
  wire [2:0]  erx_we;
  wire [15:0] erx_wdata, erx_data_rd;
  wire [4:0]  erx_ctrl_rd;
  wire [10:0] erx_stat_rd;
  wire        erx_nempty, erx_rdy, erx_end;

  loom_pins u_pins (
      .clk(clk), .rst_n(rst_n),
      .pad_in({ui_in[7], ui_in[3:0], uio_in}),
      .cw_valid(cw_valid), .cw_out_mask(cw_out_mask), .cw_out_data(cw_out_data),
      .cw_oe_mask(cw_oe_mask), .cw_oe_data(cw_oe_data),
      .cw_od_we(cw_od_we), .cw_od(cw_od),
      .lw_out_mask(lw_out_mask), .lw_out_data(lw_out_data),
      .lw_oe_mask(lw_oe_mask), .lw_oe_data(lw_oe_data),
      .h_out_we(h_pout_we), .h_out(h_pout),
      .h_oe_we(h_poe_we), .h_oe(h_poe),
      .h_od_we(h_od_we), .h_od(h_od),
      .etx_rdy(etx_rdy), .etx_busy(etx_busy),
      .etx_tdp(etx_tdp), .etx_tdn(etx_tdn),
      .erx_rdy(erx_rdy), .erx_end(erx_end),
      .pin_in_vec(pin_in_vec), .pin_in_reg(pin_in_reg),
      .pin_out_reg(pin_out_reg), .pin_oe_reg(pin_oe_reg),
      .od_mask_reg(od_mask_reg),
      .uio_out(uio_out), .uio_oe(uio_oe), .out_pins(out_pins)
  );

  // ------------------------------------------------- Ethernet serializer
  loom_etx u_etx (
      .clk(clk), .rst_n(rst_n),
      .w_cfg_we(etx_we[0]), .w_data_we(etx_we[1]), .w_last_we(etx_we[2]),
      .w_last1_we(etx_we[3]), .w_stat_we(etx_we[4]), .w_val(etx_wdata),
      .cfg_rd(etx_cfg_rd), .stat_rd(etx_stat_rd),
      .busy(etx_busy), .rdy(etx_rdy), .tdp(etx_tdp), .tdn(etx_tdn)
  );

  // --------------------------------------------------- Ethernet receiver
  // The raw data pads for its falling-edge samples, and the synchroniser's
  // second flops of IN4..IN0 (PIN_IN[12:8]) for the rising ones (6.13.2).
  loom_erx u_erx (
      .clk(clk), .rst_n(rst_n),
      .pad_rxd({ui_in[7], ui_in[3], ui_in[2], ui_in[0]}),
      .sync_in(pin_in_reg[12:8]),
      .w_ctrl_we(erx_we[0]), .w_stat_we(erx_we[1]), .w_pop(erx_we[2]),
      .w_val(erx_wdata),
      .ctrl_rd(erx_ctrl_rd), .stat_rd(erx_stat_rd), .data_rd(erx_data_rd),
      .nempty(erx_nempty), .rrdy(erx_rdy), .rend(erx_end)
  );

  // ------------------------------------------------------ instruction memory
  wire [IMEM_AW-1:0] core_imem_addr, h_imem_addr;
  wire               core_imem_en, core_imem_we, h_imem_req, h_imem_we;
  wire [15:0]        imem_rdata, h_imem_wdata, core_imem_wdata;

  loom_imem #(.IMPL(IMEM_IMPL), .WORDS(IMEM_WORDS), .AW(IMEM_AW)) u_imem (
      .clk(clk),
      .en   (h_imem_req | core_imem_en),
      .we   (h_imem_req ? h_imem_we    : core_imem_we),
      .addr (h_imem_req ? h_imem_addr  : core_imem_addr),
      .wdata(h_imem_req ? h_imem_wdata : core_imem_wdata),
      .rdata(imem_rdata)
  );

  // ------------------------------------------------------------------- core
  wire        h_run_we, h_step_we, h_rpc_we, h_sfset_we, h_sfclr_we;
  wire        h_badop_clr_we, h_badop_set15, h_swirq_clr_we;
  wire [3:0]  h_run, h_reset, h_step, h_swirq_clr;
  wire [1:0]  h_rpc_sel;
  wire [9:0]  h_rpc;
  wire [7:0]  h_sfset, h_sfclr;
  wire [15:0] h_badop_clr;
  wire        h_dbg_req, h_dbg_wr, h_dbg_ack;
  wire [3:0]  h_dbg_sel;
  wire [7:0]  h_dbg_reg;
  wire [15:0] h_dbg_wdata, h_dbg_rdata;
  wire [3:0]  run, halted, swirq;
  wire [15:0] badop;
  wire [7:0]  sflags;
  wire [39:0] resetpc_all;
  wire        core_busy, irq;
  wire [3:0]  h_inq_push, h_outq_pop;
  wire [15:0] h_fifo_wdata;
  wire        h_badop_set14;
  wire [47:0] fifo_stat;
  wire [63:0] outq_head, outq_next;

  loom_core #(.IMEM_AW(IMEM_AW), .IMEM_WORDS(IMEM_WORDS),
              .FIFO_DEPTH(FIFO_DEPTH)) u_core (
      .clk(clk), .rst_n(rst_n),
      .imem_addr(core_imem_addr), .imem_en(core_imem_en),
      .imem_we(core_imem_we), .imem_wdata(core_imem_wdata),
      .imem_rdata(imem_rdata),
      .pin_in_vec(pin_in_vec), .pin_in_reg(pin_in_reg),
      .pin_out_reg(pin_out_reg), .pin_oe_reg(pin_oe_reg),
      .od_mask_reg(od_mask_reg),
      .cw_valid(cw_valid), .cw_out_mask(cw_out_mask), .cw_out_data(cw_out_data),
      .cw_oe_mask(cw_oe_mask), .cw_oe_data(cw_oe_data),
      .cw_od_we(cw_od_we), .cw_od(cw_od),
      .lw_out_mask(lw_out_mask), .lw_out_data(lw_out_data),
      .lw_oe_mask(lw_oe_mask), .lw_oe_data(lw_oe_data),
      .etx_we(etx_we), .etx_wdata(etx_wdata),
      .etx_cfg_rd(etx_cfg_rd), .etx_stat_rd(etx_stat_rd),
      .erx_we(erx_we), .erx_wdata(erx_wdata),
      .erx_ctrl_rd(erx_ctrl_rd), .erx_stat_rd(erx_stat_rd),
      .erx_data_rd(erx_data_rd), .erx_nempty(erx_nempty),
      .h_run_we(h_run_we), .h_run(h_run), .h_reset(h_reset),
      .h_step_we(h_step_we), .h_step(h_step),
      .h_rpc_we(h_rpc_we), .h_rpc_sel(h_rpc_sel), .h_rpc(h_rpc),
      .h_sfset_we(h_sfset_we), .h_sfset(h_sfset),
      .h_sfclr_we(h_sfclr_we), .h_sfclr(h_sfclr),
      .h_badop_clr_we(h_badop_clr_we), .h_badop_clr(h_badop_clr),
      .h_badop_set15(h_badop_set15),
      .h_swirq_clr_we(h_swirq_clr_we), .h_swirq_clr(h_swirq_clr),
      .h_inq_push(h_inq_push), .h_fifo_wdata(h_fifo_wdata),
      .h_outq_pop(h_outq_pop), .h_badop_set14(h_badop_set14),
      .fifo_stat(fifo_stat), .outq_head(outq_head), .outq_next(outq_next),
      .h_dbg_req(h_dbg_req), .h_dbg_wr(h_dbg_wr),
      .h_dbg_sel(h_dbg_sel), .h_dbg_reg(h_dbg_reg),
      .h_dbg_wdata(h_dbg_wdata), .h_dbg_ack(h_dbg_ack),
      .h_dbg_rdata(h_dbg_rdata),
      .run(run), .halted(halted), .badop(badop), .sflags(sflags),
      .swirq(swirq), .resetpc_all(resetpc_all), .core_busy(core_busy),
      .tr_valid(tr_valid), .tr_thread(tr_thread), .tr_pc(tr_pc), .tr_ir(tr_ir),
      .tr_done(tr_done), .tr_we(tr_we), .tr_rd(tr_rd), .tr_val(tr_val),
      .tr_flags(tr_flags), .tr_next_pc(tr_next_pc)
  );

  // ------------------------------------------------------------ host layer
  loom_host_ctl #(
      .IMEM_AW(IMEM_AW), .ID_VALUE(ID_VALUE), .VERSION(VERSION), .CAPS(CAPS_VAL)
  ) u_host (
      .clk(clk), .rst_n(rst_n),
      .cs_active(cs_active), .byte_done(byte_done),
      .rx_byte(rx_byte), .tx_byte(tx_byte),
      .h_imem_req(h_imem_req), .h_imem_we(h_imem_we),
      .h_imem_addr(h_imem_addr), .h_imem_wdata(h_imem_wdata),
      .h_imem_rdata(imem_rdata),
      .h_run_we(h_run_we), .h_run(h_run), .h_reset(h_reset),
      .h_step_we(h_step_we), .h_step(h_step),
      .h_rpc_we(h_rpc_we), .h_rpc_sel(h_rpc_sel), .h_rpc(h_rpc),
      .h_sfset_we(h_sfset_we), .h_sfset(h_sfset),
      .h_sfclr_we(h_sfclr_we), .h_sfclr(h_sfclr),
      .h_badop_clr_we(h_badop_clr_we), .h_badop_clr(h_badop_clr),
      .h_badop_set15(h_badop_set15),
      .h_swirq_clr_we(h_swirq_clr_we), .h_swirq_clr(h_swirq_clr),
      .h_inq_push(h_inq_push), .h_fifo_wdata(h_fifo_wdata),
      .h_outq_pop(h_outq_pop), .h_badop_set14(h_badop_set14),
      .fifo_stat(fifo_stat), .outq_head(outq_head), .outq_next(outq_next),
      .h_dbg_req(h_dbg_req), .h_dbg_wr(h_dbg_wr),
      .h_dbg_sel(h_dbg_sel), .h_dbg_reg(h_dbg_reg),
      .h_dbg_wdata(h_dbg_wdata), .h_dbg_ack(h_dbg_ack),
      .h_dbg_rdata(h_dbg_rdata),
      .h_pout_we(h_pout_we), .h_pout(h_pout),
      .h_poe_we(h_poe_we), .h_poe(h_poe),
      .h_od_we(h_od_we), .h_od(h_od),
      .run(run), .halted(halted), .badop(badop), .sflags(sflags),
      .swirq(swirq), .resetpc_all(resetpc_all), .core_busy(core_busy),
      .pin_out_reg(pin_out_reg), .pin_oe_reg(pin_oe_reg),
      .od_mask_reg(od_mask_reg), .pin_in_reg(pin_in_reg),
      .irq(irq)
  );

  assign uo_out = {miso, irq, out_pins};

endmodule
