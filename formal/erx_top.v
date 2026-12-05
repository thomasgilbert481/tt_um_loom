/*
 * loom_erx_fv: harness for ERX-1 (SEMANTICS 6.13.11), the receiver beside
 * the pins as loom_top wires it (D-037).
 * SPDX-License-Identifier: Apache-2.0
 *
 * Formal only. u_erx and u_pins are wired as in loom_top: the block's
 * pad_rxd are the raw pads {ui[7], ui[3], ui[2], ui[0]} = pad_in[12, 11,
 * 10, 8], its sync_in is PIN_IN[12:8] of loom_pins, and its rrdy and rend
 * go into loom_pins as pin_in(15) and pin_in(22). u_ref is a second
 * loom_pins on the same inputs with the block absent (erx_rdy and erx_end
 * held at 0, as in a build without ERX, 6.13): ERX-1 says the block
 * changes nothing the reference does not also show. Everything else (the
 * three pin write ports, the pads, the ERX write port) is a free input;
 * loom_core is not here. Its side of the write port is SCHED-ERX
 * (props/loom_sched_props.v), and thread state sees the block only through
 * the three CSRs and pin_in(15/22), all free in sched.sby (SCHED-2/3).
 * props/loom_erx_props.v, bound into loom_erx, holds ERX-2 to ERX-14.
 */

`default_nettype none

module loom_erx_fv (
    input wire        clk,
    input wire        rst_n,
    input wire        w_ctrl_we, w_stat_we, w_pop,
    input wire [15:0] w_val,
    input wire [12:0] pad_in,
    input wire        cw_valid,
    input wire [13:0] cw_out_mask, cw_out_data,
    input wire [7:0]  cw_oe_mask, cw_oe_data,
    input wire        cw_od_we,
    input wire [7:0]  cw_od,
    input wire [13:0] lw_out_mask, lw_out_data,
    input wire [7:0]  lw_oe_mask, lw_oe_data,
    input wire        h_out_we,
    input wire [15:0] h_out,
    input wire        h_oe_we,
    input wire [7:0]  h_oe,
    input wire        h_od_we,
    input wire [7:0]  h_od
);

  reg f_past_valid = 1'b0;
  always @(posedge clk) f_past_valid <= 1'b1;
  always @(*) if (!f_past_valid) assume (!rst_n);

  // 6.13.4: "At most one ERX write or one ERX pop commits at any edge (one
  // slot is in W)." The caller's duty; SCHED-ERX proves loom_core keeps it.
  wire [1:0] f_nw = w_ctrl_we + w_stat_we + w_pop;
  always @(*) assume (f_nw <= 2'd1);

  wire [4:0]  ctrl_rd;
  wire [10:0] stat_rd;
  wire [15:0] data_rd;
  wire        nempty, rrdy, rend;
  wire [31:0] piv, piv_r;
  wire [15:0] pir, pir_r, por, por_r;
  wire [7:0]  poe, poe_r, odm, odm_r, uo, uo_r, uoe, uoe_r;
  wire [5:0]  op, op_r;

  loom_erx u_erx (
      .clk(clk), .rst_n(rst_n),
      .pad_rxd({pad_in[12], pad_in[11], pad_in[10], pad_in[8]}),
      .sync_in(pir[12:8]),
      .w_ctrl_we(w_ctrl_we), .w_stat_we(w_stat_we), .w_pop(w_pop),
      .w_val(w_val),
      .ctrl_rd(ctrl_rd), .stat_rd(stat_rd), .data_rd(data_rd),
      .nempty(nempty), .rrdy(rrdy), .rend(rend));

  loom_pins u_pins (
      .clk(clk), .rst_n(rst_n), .pad_in(pad_in),
      .cw_valid(cw_valid), .cw_out_mask(cw_out_mask), .cw_out_data(cw_out_data),
      .cw_oe_mask(cw_oe_mask), .cw_oe_data(cw_oe_data),
      .cw_od_we(cw_od_we), .cw_od(cw_od),
      .lw_out_mask(lw_out_mask), .lw_out_data(lw_out_data),
      .lw_oe_mask(lw_oe_mask), .lw_oe_data(lw_oe_data),
      .h_out_we(h_out_we), .h_out(h_out), .h_oe_we(h_oe_we), .h_oe(h_oe),
      .h_od_we(h_od_we), .h_od(h_od),
      .etx_rdy(1'b0), .etx_busy(1'b0), .etx_tdp(1'b0), .etx_tdn(1'b0),
      .erx_rdy(rrdy), .erx_end(rend),
      .pin_in_vec(piv), .pin_in_reg(pir), .pin_out_reg(por),
      .pin_oe_reg(poe), .od_mask_reg(odm),
      .uio_out(uo), .uio_oe(uoe), .out_pins(op));
  loom_pins u_ref (
      .clk(clk), .rst_n(rst_n), .pad_in(pad_in),
      .cw_valid(cw_valid), .cw_out_mask(cw_out_mask), .cw_out_data(cw_out_data),
      .cw_oe_mask(cw_oe_mask), .cw_oe_data(cw_oe_data),
      .cw_od_we(cw_od_we), .cw_od(cw_od),
      .lw_out_mask(lw_out_mask), .lw_out_data(lw_out_data),
      .lw_oe_mask(lw_oe_mask), .lw_oe_data(lw_oe_data),
      .h_out_we(h_out_we), .h_out(h_out), .h_oe_we(h_oe_we), .h_oe(h_oe),
      .h_od_we(h_od_we), .h_od(h_od),
      .etx_rdy(1'b0), .etx_busy(1'b0), .etx_tdp(1'b0), .etx_tdn(1'b0),
      .erx_rdy(1'b0), .erx_end(1'b0),
      .pin_in_vec(piv_r), .pin_in_reg(pir_r), .pin_out_reg(por_r),
      .pin_oe_reg(poe_r), .od_mask_reg(odm_r),
      .uio_out(uo_r), .uio_oe(uoe_r), .out_pins(op_r));

  // ==================================================================
  // ERX-1 (no outputs), 6.13.8: "The block writes none of PIN_OUT, PIN_OE,
  // OD_MASK, uo_out, uio_out, uio_oe", and it is observed only through the
  // three CSRs and pin_in(15) = RRDY, pin_in(22) = REND (6.13.4, as visible
  // in the cycle, no synchroniser). Against u_ref: every pin register, the
  // pad view and every output identical; pin_in identical except 15 and
  // 22. Thread state: loom_core sees the block only through these reads
  // and the three CSRs, and SCHED-2 / SCHED-3 hold with all of them free
  // (sched.sby), as ETX-5 argues for the serializer.
  // ==================================================================
  always @(*) if (f_past_valid) begin
    assert (por == por_r && poe == poe_r && odm == odm_r && pir == pir_r);
    assert (uo == uo_r && uoe == uoe_r && op == op_r);
    assert (piv[31:23] == piv_r[31:23] && piv[21:16] == piv_r[21:16]);
    assert (piv[14:0] == piv_r[14:0]);
    assert (piv[15] == rrdy && piv[22] == rend);
    // PIN_IN (CSR 0x13) "keeps reading 0 in bits 15:13" (6.13.4).
    assert (pir[15:13] == 3'd0);
  end


endmodule

`default_nettype wire
