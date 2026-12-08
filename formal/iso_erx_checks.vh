// iso_erx_checks.vh: the receiver's part of ISO-1, written once (W-206,
// after review W-209). Included by iso_miter.v (asserted) and by
// iso_erx_lemma.v (RX-IN assumed, the state asserted), so the two files
// cannot drift apart. SPDX-License-Identifier: Apache-2.0
//
// ISO_ERX_RXIN(CHK, ...): RX-IN, "the two receivers' inputs agree".
//   PIN_IN[12:8] (`sync_in`) agrees; while rst_n is high the three write
//   strobes agree, and `w_val` agrees whenever w_ctrl_we or w_stat_we is up
//   (loom_erx.v reads w_val only then). The pads are one bus by wiring.
//   CHK is `assert` in iso_miter.v and `assume` in the lemma.
// ISO_ERX_STATE: the receiver's views and state compared, copies A and B
//   named u_erxa/u_erxb and erx_*_a/erx_*_b, FIFO entries in queue order
//   f_eqa/f_eqb and only where live (6.13.6: entries are not reset). The 16
//   assertions of D-037 plus RLEN (W-209 note; 17 since 2026-12-08).
// Labels name the assertions the expect-fail tasks must fail on
// (scripts/formal.sh, EXPECT_AT).

`ifndef ISO_ERX_CHECKS_VH
`define ISO_ERX_CHECKS_VH

`define ISO_ERX_RXIN(CHK, RST, SA, SB, WA, WB, DA, DB) \
    rxin_sync: CHK (SA == SB); \
    if (RST) begin \
      rxin_we: CHK (WA == WB); \
      if (WA[1:0] != 2'b00) begin \
        rxin_wd: CHK (DA == DB); \
      end \
    end

`define ISO_ERX_STATE \
    erx_v_cs: assert (erx_ctrl_a == erx_ctrl_b && erx_stat_a == erx_stat_b); \
    erx_v_dn: assert (erx_data_a == erx_data_b && erx_ne_a == erx_ne_b); \
    erx_v_re: assert (erx_rdy_a  == erx_rdy_b  && erx_end_a == erx_end_b); \
    erx_s_f: assert (u_erxa.fa == u_erxb.fa && u_erxa.fb == u_erxb.fb \
            && u_erxa.fc == u_erxb.fc); \
    erx_s_ph: assert (u_erxa.rph == u_erxb.rph && u_erxa.rhld == u_erxb.rhld \
            && u_erxa.rqt == u_erxb.rqt && u_erxa.rpv == u_erxb.rpv); \
    erx_s_pos: assert (u_erxa.rpos == u_erxb.rpos && u_erxa.rng == u_erxb.rng \
            && u_erxa.rmc == u_erxb.rmc && u_erxa.rva == u_erxb.rva); \
    erx_s_adj: assert (u_erxa.radj == u_erxb.radj && u_erxa.rvote == u_erxb.rvote \
            && u_erxa.rfrq == u_erxb.rfrq && u_erxa.rwlk == u_erxb.rwlk); \
    erx_s_mn: assert (u_erxa.rmn == u_erxb.rmn && u_erxa.rmx == u_erxb.rmx \
            && u_erxa.rbk == u_erxb.rbk && u_erxa.rdo == u_erxb.rdo); \
    erx_s_ud: assert (u_erxa.ru0 == u_erxb.ru0 && u_erxa.ru1 == u_erxb.ru1 \
            && u_erxa.rd0 == u_erxb.rd0 && u_erxa.rd1 == u_erxb.rd1 \
            && u_erxa.rup == u_erxb.rup && u_erxa.rdn == u_erxb.rdn); \
    erx_s_low: assert (u_erxa.rlow == u_erxb.rlow && u_erxa.rev == u_erxb.rev \
            && u_erxa.rbit == u_erxb.rbit && u_erxa.rsfr == u_erxb.rsfr); \
    erx_s_sw: assert (u_erxa.rsw == u_erxb.rsw && u_erxa.rwb == u_erxb.rwb \
            && u_erxa.roct == u_erxb.roct && u_erxa.rcrc == u_erxb.rcrc \
            && u_erxa.rcrcb == u_erxb.rcrcb && u_erxa.rovf == u_erxb.rovf \
            && u_erxa.rcause == u_erxb.rcause); \
    erx_s_q: assert (u_erxa.rqh == u_erxb.rqh && u_erxa.rqn == u_erxb.rqn \
            && u_erxa.ovfl == u_erxb.ovfl && u_erxa.elost == u_erxb.elost \
            && u_erxa.falsc == u_erxb.falsc); \
    erx_s_len: assert (u_erxa.rlen == u_erxb.rlen); \
    if (u_erxa.rqn > 3'd0) begin erx_q0: assert (f_eqa[0] == f_eqb[0]); end \
    if (u_erxa.rqn > 3'd1) begin erx_q1: assert (f_eqa[1] == f_eqb[1]); end \
    if (u_erxa.rqn > 3'd2) begin erx_q2: assert (f_eqa[2] == f_eqb[2]); end \
    if (u_erxa.rqn > 3'd3) begin erx_q3: assert (f_eqa[3] == f_eqb[3]); end

`endif
