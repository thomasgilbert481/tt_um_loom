/*
 * loom_iso_erx_lemma: ISO-1 with the receiver, the receiver half (W-206).
 * SPDX-License-Identifier: Apache-2.0
 *
 * Formal only. Two `loom_erx`, A and B, on one clock and one reset, with the
 * pads as one bus (as in iso_miter.v). Their other inputs (`sync_in` and the
 * core's write port) are free per copy, tied together only by RX-IN, the
 * hypothesis that iso_erx.sby:prove_t<n> proves in iso_miter.v under
 * ISO_ERX_SHARED. Both RX-IN and the receiver assertions are the macros of
 * iso_erx_checks.vh, the same text iso_miter.v uses.
 *
 * RX-IN is assumed in its previous-step (Moore) form: the assumption in step
 * k constrains the inputs of step k-1 only (k >= 2, so inputs of steps >= 1,
 * the steps the miter asserts RX-IN in). The assertions of step k therefore
 * rest on RX-IN of the steps before k and never on the inputs of step k, so
 * the circular argument of formal/README.md is time-separated by the proof
 * itself: if loom_erx ever gained a combinational path from an input to an
 * output, this proof would fail instead of the argument silently breaking
 * (review W-209, 2026-12-08).
 *
 * Nothing else is assumed: no thread, no program, no precondition. The
 * step-0 state of both receivers is free and independent, as in iso.sby
 * (FA and the FIFO entry words are not reset).
 *
 * Mutants (negative controls; each must fail, scripts/formal.sh checks on
 * which assertion): receiver B's input is replaced by a free input outside
 * RX-IN -- ISO_ERX_LEMMA_BREAK its w_ctrl_we (iso_erx.sby:lbreak),
 * ISO_ERX_LEMMA_SYNC its sync_in (lsync), ISO_ERX_LEMMA_WVAL its w_val
 * (lwval).
 */

`include "iso_erx_checks.vh"

`default_nettype none

module loom_iso_erx_lemma (
    input wire        clk,
    input wire        rst_n,
    input wire [12:0] pad_in,
    input wire [4:0]  sync_a, sync_b,
    input wire [2:0]  erx_we_a, erx_we_b,
    input wire [15:0] erx_wd_a, erx_wd_b,
    input wire [4:0]  mut_sync,
    input wire        mut_ctrl,
    input wire [15:0] mut_wd
);

  reg f_past_valid = 1'b0;
  always @(posedge clk) f_past_valid <= 1'b1;
  always @(*) if (!f_past_valid) assume (!rst_n);

  // RX-IN about the previous step (Moore form).
  reg        f_pp = 1'b0;
  reg        p_rst;
  reg [4:0]  p_sa, p_sb;
  reg [2:0]  p_wa, p_wb;
  reg [15:0] p_da, p_db;
  always @(posedge clk) begin
    f_pp  <= f_past_valid;
    p_rst <= rst_n;
    p_sa  <= sync_a;   p_sb <= sync_b;
    p_wa  <= erx_we_a; p_wb <= erx_we_b;
    p_da  <= erx_wd_a; p_db <= erx_wd_b;
  end
  always @(*) if (f_pp) begin
    `ISO_ERX_RXIN(assume, p_rst, p_sa, p_sb, p_wa, p_wb, p_da, p_db)
  end

  // Receiver B's inputs, with the mutants' replacements.
`ifdef ISO_ERX_LEMMA_SYNC
  wire [4:0]  sync_bx = mut_sync;
`else
  wire [4:0]  sync_bx = sync_b;
`endif
`ifdef ISO_ERX_LEMMA_BREAK
  wire        ctrl_bx = mut_ctrl;
`else
  wire        ctrl_bx = erx_we_b[0];
`endif
`ifdef ISO_ERX_LEMMA_WVAL
  wire [15:0] wd_bx = mut_wd;
`else
  wire [15:0] wd_bx = erx_wd_b;
`endif

  wire [15:0] erx_data_a, erx_data_b;
  wire [4:0]  erx_ctrl_a, erx_ctrl_b;
  wire [10:0] erx_stat_a, erx_stat_b;
  wire        erx_ne_a, erx_rdy_a, erx_end_a;
  wire        erx_ne_b, erx_rdy_b, erx_end_b;

  loom_erx u_erxa (
      .clk(clk), .rst_n(rst_n),
      .pad_rxd({pad_in[12], pad_in[11], pad_in[10], pad_in[8]}),
      .sync_in(sync_a),
      .w_ctrl_we(erx_we_a[0]), .w_stat_we(erx_we_a[1]), .w_pop(erx_we_a[2]),
      .w_val(erx_wd_a),
      .ctrl_rd(erx_ctrl_a), .stat_rd(erx_stat_a), .data_rd(erx_data_a),
      .nempty(erx_ne_a), .rrdy(erx_rdy_a), .rend(erx_end_a));

  loom_erx u_erxb (
      .clk(clk), .rst_n(rst_n),
      .pad_rxd({pad_in[12], pad_in[11], pad_in[10], pad_in[8]}),
      .sync_in(sync_bx),
      .w_ctrl_we(ctrl_bx), .w_stat_we(erx_we_b[1]), .w_pop(erx_we_b[2]),
      .w_val(wd_bx),
      .ctrl_rd(erx_ctrl_b), .stat_rd(erx_stat_b), .data_rd(erx_data_b),
      .nempty(erx_ne_b), .rrdy(erx_rdy_b), .rend(erx_end_b));

  // The FIFO entries in queue order, as in iso_miter.v.
  wire [16:0] f_eqa [0:3];
  wire [16:0] f_eqb [0:3];
  genvar gq;
  generate for (gq = 0; gq < 4; gq = gq + 1) begin : g_erxq
    wire [1:0] ia = u_erxa.rqh + gq;
    wire [1:0] ib = u_erxb.rqh + gq;
    assign f_eqa[gq] = (ia == 2'd0) ? u_erxa.rq0 : (ia == 2'd1) ? u_erxa.rq1
                     : (ia == 2'd2) ? u_erxa.rq2 : u_erxa.rq3;
    assign f_eqb[gq] = (ib == 2'd0) ? u_erxb.rq0 : (ib == 2'd1) ? u_erxb.rq1
                     : (ib == 2'd2) ? u_erxb.rq2 : u_erxb.rq3;
  end endgenerate

  // iso_miter.v's receiver assertions, the same macro, the same guard.
  always @(*) if (f_past_valid) begin
    `ISO_ERX_STATE
  end

  wire _unused = &{1'b0, pad_in[9:0], mut_sync, mut_ctrl, mut_wd};

endmodule

`default_nettype wire
