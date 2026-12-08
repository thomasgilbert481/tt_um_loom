/*
 * loom_iso_erx_lemma: ISO-1 with the receiver, the receiver half (W-206).
 * SPDX-License-Identifier: Apache-2.0
 *
 * Formal only. Two `loom_erx`, A and B, on one clock and one reset, with the
 * pads as one bus (as in iso_miter.v). Their other inputs (`sync_in` and the
 * core's write port) are free per copy, tied together only by RX-IN, the
 * hypothesis that iso_erx.sby:prove_t<n> proves in iso_miter.v under
 * ISO_ERX_SHARED:
 *   from the second time step on, sync_in agrees; and while rst_n is high
 *   the write strobes agree, and w_val agrees whenever w_ctrl_we or
 *   w_stat_we is up.
 * Under RX-IN this file asserts the sixteen receiver assertions of
 * iso_miter.v, copied word for word (the instance and wire names are the
 * same), plus RLEN, which iso_miter.v does not list, as a proved
 * strengthening. Nothing else is assumed: no thread, no program, no
 * precondition. The step-0 state of both receivers is free and independent,
 * as in iso.sby (FA and the FIFO entry words are not reset).
 *
 * ISO_ERX_LEMMA_BREAK (iso_erx.sby:lbreak, a negative control) drops the
 * ERX_CTRL strobe from RX-IN: B may take a CSRW ERX_CTRL that A does not.
 * It must fail.
 */

`default_nettype none

module loom_iso_erx_lemma (
    input wire        clk,
    input wire        rst_n,
    input wire [12:0] pad_in,
    input wire [4:0]  sync_a, sync_b,
    input wire [2:0]  erx_we_a, erx_we_b,
    input wire [15:0] erx_wd_a, erx_wd_b
);

  reg f_past_valid = 1'b0;
  always @(posedge clk) f_past_valid <= 1'b1;
  always @(*) if (!f_past_valid) assume (!rst_n);

  // RX-IN, exactly as iso_miter.v asserts it under ISO_ERX_SHARED.
  always @(*) if (f_past_valid) begin
    assume (sync_a == sync_b);
    if (rst_n) begin
`ifdef ISO_ERX_LEMMA_BREAK
      assume (erx_we_a[2:1] == erx_we_b[2:1]);
`else
      assume (erx_we_a == erx_we_b);
`endif
      if (erx_we_a[1:0] != 2'b00) assume (erx_wd_a == erx_wd_b);
    end
  end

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
      .sync_in(sync_b),
      .w_ctrl_we(erx_we_b[0]), .w_stat_we(erx_we_b[1]), .w_pop(erx_we_b[2]),
      .w_val(erx_wd_b),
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

  always @(*) if (f_past_valid) begin
    // strengthening, proved here (not part of ISO-1's list)
    assert (u_erxa.rlen == u_erxb.rlen);
    // ---- iso_miter.v's sixteen receiver assertions, verbatim
    assert (erx_ctrl_a == erx_ctrl_b && erx_stat_a == erx_stat_b);
    assert (erx_data_a == erx_data_b && erx_ne_a == erx_ne_b);
    assert (erx_rdy_a  == erx_rdy_b  && erx_end_a == erx_end_b);
    assert (u_erxa.fa == u_erxb.fa && u_erxa.fb == u_erxb.fb
            && u_erxa.fc == u_erxb.fc);
    assert (u_erxa.rph == u_erxb.rph && u_erxa.rhld == u_erxb.rhld
            && u_erxa.rqt == u_erxb.rqt && u_erxa.rpv == u_erxb.rpv);
    assert (u_erxa.rpos == u_erxb.rpos && u_erxa.rng == u_erxb.rng
            && u_erxa.rmc == u_erxb.rmc && u_erxa.rva == u_erxb.rva);
    assert (u_erxa.radj == u_erxb.radj && u_erxa.rvote == u_erxb.rvote
            && u_erxa.rfrq == u_erxb.rfrq && u_erxa.rwlk == u_erxb.rwlk);
    assert (u_erxa.rmn == u_erxb.rmn && u_erxa.rmx == u_erxb.rmx
            && u_erxa.rbk == u_erxb.rbk && u_erxa.rdo == u_erxb.rdo);
    assert (u_erxa.ru0 == u_erxb.ru0 && u_erxa.ru1 == u_erxb.ru1
            && u_erxa.rd0 == u_erxb.rd0 && u_erxa.rd1 == u_erxb.rd1
            && u_erxa.rup == u_erxb.rup && u_erxa.rdn == u_erxb.rdn);
    assert (u_erxa.rlow == u_erxb.rlow && u_erxa.rev == u_erxb.rev
            && u_erxa.rbit == u_erxb.rbit && u_erxa.rsfr == u_erxb.rsfr);
    assert (u_erxa.rsw == u_erxb.rsw && u_erxa.rwb == u_erxb.rwb
            && u_erxa.roct == u_erxb.roct && u_erxa.rcrc == u_erxb.rcrc
            && u_erxa.rcrcb == u_erxb.rcrcb && u_erxa.rovf == u_erxb.rovf
            && u_erxa.rcause == u_erxb.rcause);
    assert (u_erxa.rqh == u_erxb.rqh && u_erxa.rqn == u_erxb.rqn
            && u_erxa.ovfl == u_erxb.ovfl && u_erxa.elost == u_erxb.elost
            && u_erxa.falsc == u_erxb.falsc);
    if (u_erxa.rqn > 3'd0) assert (f_eqa[0] == f_eqb[0]);
    if (u_erxa.rqn > 3'd1) assert (f_eqa[1] == f_eqb[1]);
    if (u_erxa.rqn > 3'd2) assert (f_eqa[2] == f_eqb[2]);
    if (u_erxa.rqn > 3'd3) assert (f_eqa[3] == f_eqb[3]);
  end

endmodule

`default_nettype wire
