/*
 * loom_erx_props: ERX-2 to ERX-14 and the CSR read laws of SEMANTICS 6.13.4,
 * on loom_erx (docs/SEMANTICS.md 6.13, D-037; proposed IDs of 6.13.11).
 * SPDX-License-Identifier: Apache-2.0
 *
 * Formal only. Bound into loom_erx; never read by synthesis or the TT flow.
 * ERX-1 needs loom_pins beside the block and lives in formal/erx_top.v.
 * Written from the text of 6.13.11 (with 6.13.3 to 6.13.6 for the words it
 * uses), bound to the RTL of draft 0.11 (branch erx). Where a property
 * needs a register no read exposes, the comment names it; where it needs
 * an event of step 1 (a lock, a detector run, a block end) that no
 * register records, it uses the RTL's wire for it (named in the comment),
 * as etx did with `start` and `accept`.
 *
 * Draft 0.12 (W-189) adds RLEN, the end word's LONG and the halving of RFRQ
 * at a lock. Those clauses (ERX-7's halving, ERX-10's RLEN range, ERX-15,
 * ERX-16) are written under `ifdef ERX_012`: "0.12, run after merge".
 * Without it, ERX-7 checks 0.11's rule (no change at a lock).
 *
 * Signed views: f_* = $signed of the register. Mode constants from OCT as
 * visible in the cycle (6.13.3): SPB 8/32, NREC 41/9, NWALK 41/33, NLOCK 41.
 */

// Four assertions need a lock or Q_DATA, 60 to 300 cycles deep, and keep
// abc pdr busy for long; they are compiled only with ERX_DEEP (erx.sby
// task `deep`), so that `prove` closes the rest in minutes.
`ifdef ERX_DEEP
`define ERX_DEEP_ASSERT(x) assert (x);
`else
`define ERX_DEEP_ASSERT(x) begin end
`endif
// ERX-13 (a) alone (erx012.sby task `a13`, W-196): with ERX_13A it is the
// only assertion left after the script turns every other one (each proved
// in `prove`) into an assumption; otherwise it is one of the deep four.
`ifdef ERX_13A
`define ERX_13A_ASSERT(x) assert (x);
`else
`define ERX_13A_ASSERT(x) `ERX_DEEP_ASSERT(x)
`endif

`default_nettype none

module loom_erx_props (
    input wire        clk,
    input wire        rst_n,
    input wire        w_ctrl_we,
    input wire        w_stat_we,
    input wire        w_pop,
    input wire [15:0] w_val,
    input wire [4:0]  ctrl_rd,
    input wire [10:0] stat_rd,
    input wire [15:0] data_rd,
    input wire        nempty,
    input wire        rrdy,
    input wire        rend,
    // 6.13.3 state, RTL encoding (loom_erx.v header)
    input wire        ren, oct, nocd, foff,
    input wire [2:0]  rph,
    input wire        rhld,
    input wire [4:0]  rqt,
    input wire        rpv,
    input wire [4:0]  rpos,
    input wire [5:0]  rng,
    input wire        rmc,
    input wire [1:0]  radj,
    input wire [11:0] rvote,
    input wire [13:0] rfrq,
    input wire [4:0]  rmn, rmx,
    input wire [3:0]  rbk,
    input wire [4:0]  ru0, ru1, rd0, rd1,
    input wire        rup, rdn,
    input wire [8:0]  rdo,
    input wire [4:0]  rwlk,
    input wire [3:0]  rlow,
    input wire [1:0]  rev,
    input wire [15:0] rsw,
    input wire [3:0]  rwb,
    input wire        roct, rcrcb, rovf,
    input wire [1:0]  rcause,
    input wire [16:0] rq0, rq1, rq2, rq3,
    input wire [1:0]  rqh,
    input wire [2:0]  rqn,
    input wire        ovfl, elost, falsc,
    // step-1 events of 6.13.5 that no register records (RTL wires)
    input wire        lockA,       // the run that makes RNG == NLOCK: lock
    input wire        runA,        // a Q_HUNT detector run (rule 2)
    input wire        runR,        // a Q_SFD / Q_DATA detector run
    input wire        recA,        // a midrange-record run (NREC <= r < NWALK)
    input wire        r_wlk,       // r == NWALK - 1
    input wire        chain,       // a chain start in Q_HUNT
    input wire        s_data,      // the samples see Q_DATA (after part (b))
    input wire        s_hunt,      // ... Q_HUNT with RHLD == 0
    input wire        bend,        // the run ends a block (OCT = 1)
    input wire signed [16:0] vsA,  // the Q_HUNT vote sum vs
    input wire        cr,          // the filtered carrier CR
    input wire        anyx         // a crossing among the cycle's samples
`ifdef ERX_012
    , input wire [10:0] rlen,     // 0.12: the octet count
    input wire        b_sfd,      // part (b) found the SFD
    input wire        b_oct       // part (b) completed an octet in Q_DATA
`endif
);

  localparam [2:0] Q_OFF = 3'd0, Q_HUNT = 3'd1, Q_SFD = 3'd2, Q_DATA = 3'd3,
                   Q_E1 = 3'd4, Q_E2 = 3'd5;

  reg f_past_valid = 1'b0;
  always @(posedge clk) f_past_valid <= 1'b1;
  always @(*) if (!f_past_valid) assume (!rst_n);

  // Signed views (6.13.3 gives the signed ranges).
  wire signed [4:0]  s_rmn = rmn, s_rmx = rmx, s_rwlk = rwlk;
  wire signed [4:0]  s_ru0 = ru0, s_ru1 = ru1, s_rd0 = rd0, s_rd1 = rd1;
  wire signed [1:0]  s_radj = radj;
  wire signed [11:0] s_rvote = rvote;
  wire signed [13:0] s_rfrq = rfrq;
  wire signed [8:0]  s_rdo = rdo;

  // The pushes of edge e, from the state of its cycle (6.13.5 part (b),
  // 6.13.6): a data push when a bit decided in Q_DATA is a word's 16th
  // (RWB == 15), or in Q_E1 when RWB >= 8 (the last, one-byte word); an
  // end push in Q_E2.
  wire f_push_d = ((rph == Q_DATA) && rev == 2'd1 && rwb == 4'd15)
                  || (rph == Q_E1 && rwb[3]);
  wire f_push_e = (rph == Q_E2);
  wire f_flush  = w_ctrl_we && w_val[3];
  wire f_pop    = w_pop && rqn != 3'd0;               // removes iff n > 0

  // The FIFO in queue order (head first); RQE is bit 16.
  function [16:0] f_ent;
    input [1:0] i;
    begin
      case (i)
        2'd0: f_ent = rq0;  2'd1: f_ent = rq1;
        2'd2: f_ent = rq2;  default: f_ent = rq3;
      endcase
    end
  endfunction
  wire [16:0] f_q0 = f_ent(rqh), f_q1 = f_ent(rqh + 2'd1);
  wire [16:0] f_q2 = f_ent(rqh + 2'd2), f_q3 = f_ent(rqh + 2'd3);
  // Number of live data entries (RQE == 0).
  wire [2:0] f_nd = ((rqn > 3'd0) && !f_q0[16]) + ((rqn > 3'd1) && !f_q1[16])
                  + ((rqn > 3'd2) && !f_q2[16]) + ((rqn > 3'd3) && !f_q3[16]);

  // What the cycle before the current one presented (edge e ends it).
  reg        p_rst_n;
  always @(posedge clk) p_rst_n <= rst_n;
  wire f_edge = f_past_valid && p_rst_n;              // edge e was not a reset

  // ==================================================================
  // ERX-READ, 6.13.4. ERX_CTRL reads {FOFF, 0, NOCD, OCT, REN} and 0 after
  // reset; ERX_STAT reads {FALSC, ELOST, OVFL, RCR, RFRM, RLCK, REND, RRDY,
  // RQN} and 0 after reset; ERX_DATA reads the head's RQD if RQN > 0, else
  // 0; pin_in(15/22) = RRDY / REND. ERX_CTRL stores bits 4 and 2:0 of a
  // write; an ERX_STAT write clears the sticky bits written as 1, a set at
  // the same edge winning (6.13.6). RCR = CR (RLOW < 8 or NOCD) needs RLOW.
  // ==================================================================
  always @(*) if (f_past_valid) begin
    assert (ctrl_rd == {foff, 1'b0, nocd, oct, ren});
    assert (stat_rd[2:0] == rqn);
    assert (stat_rd[3] == rrdy && stat_rd[4] == rend);
    assert (rrdy == (rqn != 3'd0 && !f_q0[16]));
    assert (rend == (rqn != 3'd0 &&  f_q0[16]));
    assert (stat_rd[5] == (rph == Q_SFD || rph == Q_DATA));
    assert (stat_rd[6] == (rph == Q_DATA));
    assert (stat_rd[7] == (nocd || rlow < 4'd8));
    assert (stat_rd[10:8] == {falsc, elost, ovfl});
    assert (data_rd == ((rqn != 3'd0) ? f_q0[15:0] : 16'd0));
    assert (nempty == (rqn != 3'd0));
  end
  always @(posedge clk) if (f_past_valid && !p_rst_n) begin
    assert (ctrl_rd == 5'd0);
    assert (stat_rd == 11'd0);
  end
  always @(posedge clk) if (f_edge) begin
    if ($past(w_ctrl_we))
      assert ({foff, nocd, oct, ren} == {$past(w_val[4]), $past(w_val[2:0])});
    else
      assert (ctrl_rd == $past(ctrl_rd));
    assert (ovfl  == (($past(f_push_d) && $past(rqn) >= 3'd3)
                      || ($past(ovfl)  && !($past(w_stat_we) && $past(w_val[8])))));
    assert (elost == (($past(f_push_e) && $past(rqn) == 3'd4)
                      || ($past(elost) && !($past(w_stat_we) && $past(w_val[9])))));
    if ($past(w_stat_we) && $past(w_val[10]) && falsc)
      assert ($past(rph) == Q_SFD);                   // set only by a false start
  end

  // ==================================================================
  // ERX-2 (FIFO): "RQN <= 4; at most 3 data entries; RRDY and REND are
  // never both 1; every push is applied or sets OVFL / ELOST at its edge;
  // the head moves only at the commit edge of a CSRR ERX_DATA slot whose X
  // cycle saw RQN > 0, or at a FLUSH." The block sees the pop as w_pop
  // (loom_core's qualified strobe; SCHED-ERX proves the core's half).
  // Applied (6.13.6): the new count is (FLUSH ? 0 : n - pop) + push, the
  // pushed entry at the tail with RQE 0 for data and 1 for the end word.
  // ==================================================================
  always @(*) if (f_past_valid) begin
    assert (rqn <= 3'd4);
    assert (f_nd <= 3'd3);
    assert (!(rrdy && rend));
  end
  // The count and the tail, at edge e (n = RQN before e).
  wire [2:0] f_cmid = f_flush ? 3'd0 : (rqn - {2'd0, f_pop && !f_flush});
  wire       f_acc  = (f_push_d && rqn < 3'd3) || (f_push_e && rqn < 3'd4);
  reg  [2:0] p_cmid;
  reg        p_acc, p_pd, p_pe, p_popm, p_flush;
  reg  [1:0] p_rqh;
  reg  [16:0] p_q0;
  reg  [2:0] p_rqn;
  always @(posedge clk) begin
    p_cmid <= f_cmid; p_acc <= f_acc; p_pd <= f_push_d; p_pe <= f_push_e;
    p_popm <= f_pop && !f_flush; p_flush <= f_flush; p_rqh <= rqh;
    p_q0 <= f_q0; p_rqn <= rqn;
  end
  // The entry at queue position i after e.
  wire [16:0] f_tail = (rqn == 3'd1) ? f_q0 : (rqn == 3'd2) ? f_q1
                     : (rqn == 3'd3) ? f_q2 : f_q3;
  always @(posedge clk) if (f_edge) begin
    assert (!(p_pd && p_pe));                         // ERX-5: one push
    if (p_acc) begin
      assert (rqn == p_cmid + 3'd1);
      assert (f_tail[16] == p_pe);                    // data RQE 0, end 1
    end else begin
      assert (rqn == p_cmid);
      if (p_pd) assert (ovfl && rovf);                // refused data push
      if (p_pe) assert (elost);                       // refused end push
    end
    // The head moves (and an entry leaves) only at a pop or a FLUSH.
    if (!p_popm && !p_flush) begin
      assert (rqh == p_rqh);
      if (p_rqn != 3'd0) assert (f_q0 == p_q0);
    end
  end

  // ==================================================================
  // ERX-5 (one bit a cycle): "at most one decision is recorded in any
  // cycle, and at most one push happens at any edge" (the push half is in
  // the block above). REV holds the one registered decision: 0 none, 1 a
  // bit, 2 a missing transition (6.13.3), never a fourth value.
  // ==================================================================
  always @(*) if (f_past_valid) assert (rev != 2'd3);

  // ==================================================================
  // ERX-6 (the end word follows the data): "between two end words, data
  // words are pushed in line order and the end word is the last push of
  // its frame." Line order: every accepted push goes to the tail (ERX-2)
  // and a word's bits enter RSW in decision order. The last push: after an
  // end push no data push happens until the next SFD (RPH Q_SFD -> Q_DATA,
  // 6.13.5 part (b)); and a data push happens only in a frame (Q_DATA, or
  // Q_E1 for its last byte). The words pushed are the ones 6.13.6 names:
  // a one-byte last word reads RSW[7:0] with bits 15:8 = 0, and the end
  // word is EW from the Q_E2 cycle's state (bit 8 is 0.12's LONG).
  // ==================================================================
  // The SFD match is the only way into Q_DATA (6.13.5): a Q_SFD cycle
  // followed by a Q_DATA one. f_ended2 clears there.
  reg p_sfd;
  always @(posedge clk) p_sfd <= (rph == Q_SFD);
  wire f_newframe = f_past_valid && p_sfd && rph == Q_DATA;
  reg f_ended2;
  always @(posedge clk)
    if (!rst_n)          f_ended2 <= 1'b0;
    else if (f_push_e)   f_ended2 <= 1'b1;
    else if (f_newframe) f_ended2 <= 1'b0;
  always @(*) if (f_past_valid && rst_n) begin
    if (f_push_d) assert (rph == Q_DATA || rph == Q_E1);
    if (f_push_d) assert (!f_ended2 || f_newframe);
  end
  wire [16:0] f_ew = {1'b1, 7'd0,
`ifdef ERX_012
                      (rlen == 11'd1519),
`else
                      1'b0,
`endif
                      rcause, rovf, roct & rcrcb, rwb[3], rwb[2:0]};
  reg [16:0] p_ew, p_lastb;
  always @(posedge clk) begin p_ew <= f_ew; p_lastb <= {9'd0, rsw[7:0]}; end
  reg p_e1;
  always @(posedge clk) p_e1 <= (rph == Q_E1);
  always @(posedge clk) if (f_edge && p_acc) begin
    if (p_pe)          assert (f_tail == p_ew);
    if (p_pd && p_e1)  assert (f_tail == p_lastb);
  end

  // ==================================================================
  // ERX-7 (the frequency term), 6.13.11. RFRQ changes only (i) at an edge
  // whose step 1 ran the phase detector in Q_DATA with FOFF == 0: with
  // OCT = 0 by that run's err, at most 1 in size; with OCT = 1 only at a
  // block end, by 64 t, |64 t| <= 896 at a two-direction block end and
  // <= 1792 at a one-direction one, saturating at +-8191; (ii) [0.12] at a
  // lock with OCT = 1, halved; (iii) to 0 by rst_n or an ERX_CTRL write
  // that changes OCT or writes FOFF = 1, winning over (i) and (ii). Not at
  // a lock with OCT = 0 (in 0.11 at no lock). While FOFF == 1, RFRQ == 0.
  // "Detector run in Q_DATA" and "block end" are step-1 events: RTL wires
  // runR, s_data, bend; two-direction is RUP & RDN after the run.
  // ==================================================================
  wire f_wclr_frq = w_ctrl_we && (w_val[1] != oct || w_val[4]);
  reg  p_wclr_frq, p_runD, p_oct, p_foff, p_bend, p_lock;
  reg  signed [13:0] p_frq;
  always @(posedge clk) begin
    p_wclr_frq <= f_wclr_frq; p_runD <= runR && s_data; p_oct <= oct;
    p_foff <= foff; p_bend <= bend; p_lock <= lockA; p_frq <= s_rfrq;
  end
  wire signed [14:0] f_dfrq = s_rfrq - p_frq;
  wire f_frq_sat = (s_rfrq == 14'sd8191) || (s_rfrq == -14'sd8191);
  always @(*) if (f_past_valid && foff) assert (rfrq == 14'd0);
  always @(posedge clk) if (f_edge) begin
    if (p_wclr_frq) assert (rfrq == 14'd0);
    else if (s_rfrq != p_frq) begin
`ifdef ERX_012
      assert ((p_runD && !p_foff && (!p_oct || p_bend)) || (p_lock && p_oct));
`else
      assert (p_runD && !p_foff && (!p_oct || p_bend));
`endif
      if (p_runD && !p_oct) `ERX_DEEP_ASSERT(f_dfrq >= -15'sd1 && f_dfrq <= 15'sd1)
      if (p_runD && p_oct) begin
        assert (f_frq_sat || f_dfrq[5:0] == 6'd0);
        assert (f_dfrq >= -15'sd1792 && f_dfrq <= 15'sd1792);
        if (rup && rdn) assert (f_dfrq >= -15'sd896 && f_dfrq <= 15'sd896);
      end
    end
`ifdef ERX_012
    // ERX-16 (0.12): the halving at a lock with OCT = 1, no clearing write.
    if (p_lock && p_oct && !p_wclr_frq)
      assert (s_rfrq == p_frq - (p_frq >>> 1));
`else
    if (p_lock && !p_wclr_frq) assert (s_rfrq == p_frq);
`endif
    if (p_lock && !p_oct && !p_wclr_frq) assert (s_rfrq == p_frq);
  end

  // ==================================================================
  // ERX-13 (the distortion offset). RDO changes only (a) at an edge whose
  // step 1 ran, with OCT = 1, a Q_DATA block end with RUP & RDN after the
  // run, by floor((8 (tU - tD) - RDO + 8) / 16), tU = RU0 + RU1 and
  // tD = RD0 + RD1 after the run (at most 28 in size); (b) at an edge whose
  // step 1 locked with OCT = 1, to 16 * max(-14, min(14, minmod(RU0 - RD0,
  // RU1 - RD1))) from the registered pairs, unless (c) applies; (c) to 0 by
  // rst_n or an ERX_CTRL write with w[1] != OCT. At most once an edge.
  // ERX-14: at such a lock, RDO after is a multiple of 16, |RDO| <= 16 *
  // min(|RU0 - RD0|, |RU1 - RD1|), and 0 or of the sign of both.
  // Events from step 1: lockA, runR, s_data, bend (RTL wires).
  // ==================================================================
  wire f_wclr_do = w_ctrl_we && (w_val[1] != oct);
  wire signed [5:0] f_dl = s_ru0 - s_rd0, f_dh = s_ru1 - s_rd1;
  function signed [5:0] f_minmod;
    input signed [5:0] a, b;
    begin
      if (a == 6'sd0 || b == 6'sd0 || (a < 0) != (b < 0)) f_minmod = 6'sd0;
      else if ((a < 0 ? -a : a) < (b < 0 ? -b : b))     f_minmod = a;
      else                                               f_minmod = b;
    end
  endfunction
  wire signed [5:0] f_mm  = f_minmod(f_dl, f_dh);
  wire signed [5:0] f_mms = (f_mm > 6'sd14) ? 6'sd14
                          : (f_mm < -6'sd14) ? -6'sd14 : f_mm;
  wire signed [9:0] f_load = f_mms * 10'sd16;
  reg  signed [9:0] p_load;
  reg  signed [8:0] p_rdo;
  reg  signed [5:0] p_dl, p_dh;
  reg  p_wclr_do;
  always @(posedge clk) begin
    p_load <= f_load; p_rdo <= s_rdo; p_dl <= f_dl; p_dh <= f_dh;
    p_wclr_do <= f_wclr_do;
  end
  wire signed [6:0]  f_tU = s_ru0 + s_ru1, f_tD = s_rd0 + s_rd1;
  wire signed [12:0] f_num = 13'sd8 * (f_tU - f_tD) - p_rdo + 13'sd8;
  wire signed [12:0] f_upd = f_num >>> 4;               // floor(/16)
  wire f_blk2 = p_runD && p_oct && p_bend && rup && rdn;
  always @(posedge clk) if (f_edge) begin
    if (p_wclr_do)              assert (rdo == 9'd0);                 // (c)
    else if (p_lock && p_oct)   `ERX_DEEP_ASSERT(s_rdo == p_load)          // (b)
    else if (f_blk2)            `ERX_13A_ASSERT(s_rdo == p_rdo + f_upd)    // (a)
    else                        assert (s_rdo == p_rdo);
    if (f_blk2 && !p_wclr_do)
      assert (f_upd >= -13'sd28 && f_upd <= 13'sd28);
  end
  // ERX-14, a corollary of (b) by arithmetic; asserted on its own.
  wire signed [6:0] f_al = (p_dl < 0) ? -p_dl : p_dl;
  wire signed [6:0] f_ah = (p_dh < 0) ? -p_dh : p_dh;
  wire signed [6:0] f_amin = (f_al < f_ah) ? f_al : f_ah;
  wire signed [9:0] f_ardo = (s_rdo < 0) ? -s_rdo : s_rdo;
  always @(posedge clk) if (f_edge && p_lock && p_oct) begin
    assert (rdo[3:0] == 4'd0);
    assert (f_ardo <= 10'sd16 * f_amin);
    if (rdo != 9'd0)
      assert ((s_rdo < 0) == (p_dl < 0) && (s_rdo < 0) == (p_dh < 0)
              && p_dl != 0 && p_dh != 0);
  end

  // ==================================================================
  // ERX-10 (the invariants), 6.13.11, in every reachable state. "The
  // phases" are Q_SFD, Q_DATA, and Q_HUNT with RHLD == 0 (cell rules run).
  // Needs RPOS, RADJ, RMC, RVOTE, RWLK, RNG, RBK, RMN, RMX, the pairs, RUP,
  // RDN, RPV, RFRQ, RDO, RPH: 6.13.3 state, none of it read by a CSR.
  // ==================================================================
  wire f_hunt = (rph == Q_HUNT) && !rhld;
  wire f_ph10 = (rph == Q_SFD) || (rph == Q_DATA) || f_hunt;
  wire [4:0] f_spb1 = oct ? 5'd31 : 5'd7;
  wire signed [12:0] f_avote = (s_rvote < 0) ? -s_rvote : s_rvote;
  function f_in7;                                    // -7 <= a <= b <= 7
    input signed [4:0] a, b;
    begin f_in7 = (a >= -5'sd7) && (a <= b) && (b <= 5'sd7); end
  endfunction
  always @(*) if (f_past_valid) begin
    if (f_ph10) begin
      assert (rpos <= f_spb1);
      if (radj != 2'd0) assert (rmc);
      if (rph == Q_SFD)  assert (f_avote < 13'sd1024);
      if (rph == Q_DATA) assert (f_avote < 13'sd2048);
      if (f_hunt) assert (f_avote < (oct ? 13'sd64 : 13'sd256));
      assert (rwlk != 5'h10);                       // |RWLK| <= 15
      if (!oct) assert (rwlk == 5'd0);
      if (f_hunt) assert (rng <= 6'd40);
      if (rph == Q_SFD && oct) assert (rbk <= 4'd7);
      // ERX-10A (W-191, README F-8; in 6.13.11 since W-196): with OCT = 0
      // no block runs, and every way into Q_SFD / Q_DATA clears RBK.
      if ((rph == Q_SFD || rph == Q_DATA) && !oct) assert (rbk == 4'd0);
      if ((rph == Q_SFD || rph == Q_DATA) && oct && rbk != 4'd0)
        assert (f_in7(s_rmn, s_rmx));
      if (rph == Q_DATA && oct && rbk != 4'd0) begin
        assert (rup || rdn);
        if (rup) assert (f_in7(s_ru0, s_ru1));
        if (rdn) assert (f_in7(s_rd0, s_rd1));
      end
      if (f_hunt && oct && rng > 6'd9) begin
        if (rup) assert (s_ru0 <= s_ru1);
        if (rdn) assert (s_rd0 <= s_rd1);
      end
      if (f_hunt && oct && rng == 6'd10) assert (rup == rpv && rdn == !rpv);
      if (f_hunt && oct && rng >= 6'd11) assert (rup && rdn);
    end
    // In every state: the encodings 6.13.3 does not use are never written.
    assert (rmn != 5'h10 && rmx != 5'h10);
    assert (ru0 != 5'h10 && ru1 != 5'h10 && rd0 != 5'h10 && rd1 != 5'h10);
    assert (rfrq != 14'h2000);
    assert (s_rdo >= -9'sd224 && s_rdo <= 9'sd224);
    assert (radj != 2'b10);
    assert (rph <= Q_E2);
    assert (rqt <= 5'd16);                          // RQT 0 .. 16 (6.13.3)
    if (rph == Q_HUNT && rhld) assert (rqt <= 5'd15);
`ifdef ERX_012
    assert (rlen <= 11'd1519);
`endif
  end

  // ==================================================================
  // ERX-8 (one detector run): at most one detector run in a cycle in every
  // phase; in Q_HUNT |vs| <= 303 and no run with CR == 0. The clauses on
  // cell ends within a cycle are facts of the closed form's internals
  // (6.13.5a) with no name in the RTL; they are ERX-12's business.
  // runA, runR, vsA, cr: RTL wires.
  // ==================================================================
  always @(*) if (f_past_valid && rst_n) begin
    assert (!(runA && runR));
    if (runA) assert (cr && vsA >= -17'sd303 && vsA <= 17'sd303);
  end

  // ==================================================================
  // ERX-9 (the midrange lock). With OCT = 0, RWLK == 0 in the phases of
  // ERX-10 (asserted there). With OCT = 1: in Q_HUNT, RWLK != 0 only with
  // RNG >= NWALK (33); across an edge RWLK moves toward 0 by at most N
  // (8), or becomes 0, or is written by the run with r == NWALK - 1; an
  // edge that starts and ends in Q_HUNT with RNG >= NREC (9) and no chain
  // start, no ERX_CTRL write and no lock leaves RVOTE and RFRQ unchanged;
  // in Q_HUNT with RNG > NREC, RADJ == 0. Events: recA, r_wlk, chain,
  // lockA (RTL wires); RHLD, RNG, RWLK, RADJ, RVOTE, RFRQ registers.
  // ==================================================================
  reg        p_hunt9, p_wr_wlk, p_octh;
  reg signed [4:0]  p_wlk;
  reg signed [11:0] p_vote;
  always @(posedge clk) begin
    p_hunt9 <= (rph == Q_HUNT) && rng >= 6'd9 && oct && !chain
               && !w_ctrl_we && !lockA;
    p_wr_wlk <= recA && r_wlk;
    p_wlk <= s_rwlk; p_vote <= s_rvote; p_octh <= oct;
  end
  always @(*) if (f_past_valid && oct && rph == Q_HUNT) begin
    if (rwlk != 5'd0) assert (rng >= 6'd33);
    if (rng > 6'd9)   assert (radj == 2'd0);
  end
  always @(posedge clk) if (f_edge && p_octh && oct) begin
    if (!p_wr_wlk && rwlk != 5'd0)
      assert ((p_wlk > 0 && s_rwlk > 0 && s_rwlk <= p_wlk && p_wlk - s_rwlk <= 8)
           || (p_wlk < 0 && s_rwlk < 0 && s_rwlk >= p_wlk && s_rwlk - p_wlk <= 8));
    if (p_hunt9 && rph == Q_HUNT)
      assert (s_rvote == p_vote && s_rfrq == p_frq);
  end

  // ==================================================================
  // ERX-4 (termination): "in Q_DATA with the line held constant, RPH
  // leaves Q_DATA within two cells and one cycle (... "two cells" is at
  // most 80 samples at OCT = 1), and Q_E1 is followed by Q_E2 and then
  // Q_HUNT or Q_OFF on the next two edges." Held constant: no crossing
  // among the cycle's samples (anyx, RTL wire; c_i of 6.13.5). f_cst counts
  // the Q_DATA cycles of the current constant run. 80 samples are 10
  // cycles at OCT = 1; at OCT = 0 no walk is owed (RWLK == 0, ERX-10) and
  // two cells are at most 2 (SPB + 1) = 18 samples, 9 cycles. Plus one.
  // ==================================================================
  reg [4:0] f_cst;
  always @(posedge clk)
    if (!rst_n || rph != Q_DATA || anyx) f_cst <= 5'd0;
    else if (f_cst != 5'd31)             f_cst <= f_cst + 5'd1;
  always @(*) if (f_past_valid && rph == Q_DATA)
    assert (f_cst <= (oct ? 5'd11 : 5'd10));
  reg p_e1b, p_e2;
  always @(posedge clk) begin p_e1b <= (rph == Q_E1); p_e2 <= (rph == Q_E2); end
  always @(posedge clk) if (f_edge) begin
    if (p_e1b) assert (rph == Q_E2);
    if (p_e2)  assert (rph == Q_HUNT || rph == Q_OFF);
  end

  // ==================================================================
  // ERX-3 (no start from a short burst): "RPH becomes Q_SFD only at a
  // sample that ends a run of 41 consecutive cells each with exactly one
  // crossing, at a position 1 to SPB - 1, with CR == 1 at each of those
  // crossings, after a hold-off of 16 cycles with no crossing". Stated
  // here over cycles, the unit the pads give, as two consequences:
  //  (a) the hold-off ends (RHLD falls in Q_HUNT) only after 16
  //      consecutive cycles with no crossing (f_quiet);
  //  (b) a lock happens only after at least 41 cycles, since the hold-off
  //      ended, that hold a crossing seen with CR == 1 (f_ncx, the lock's
  //      own cycle included): in Q_HUNT rule 2 runs the detector at most
  //      once a cycle ("no detector run has happened earlier in this
  //      cycle", 6.13.5 (c)), so 41 cells whose crossing each made a run
  //      lie in 41 different cycles, each with CR == 1.
  // The cell-level statement (and its corollary that a cell with no
  // crossing among the last 41 forbids a lock) needs the cell grid, which
  // only the closed form computes; it is ERX-12's business.
  // ==================================================================
  reg [4:0] f_quiet;
  reg [5:0] f_ncx;
  wire      f_cx_ok = (rph == Q_HUNT) && !rhld && anyx && cr;
  wire [5:0] f_ncx_now = f_ncx + {5'd0, f_cx_ok};     // through this cycle
  always @(posedge clk) begin
    if (!rst_n || anyx)          f_quiet <= 5'd0;
    else if (f_quiet != 5'd31)   f_quiet <= f_quiet + 5'd1;
    if (!rst_n || rph != Q_HUNT || rhld) f_ncx <= 6'd0;
    else if (f_ncx_now != 6'd63)         f_ncx <= f_ncx_now;
  end
  reg p_rhld, p_hunt, p_ncx41;
  always @(posedge clk) begin
    p_rhld <= rhld; p_hunt <= (rph == Q_HUNT);
    p_ncx41 <= (f_ncx_now >= 6'd41);
  end
  always @(posedge clk) if (f_edge) begin
    if (p_hunt && p_rhld && !rhld && rph == Q_HUNT) assert (f_quiet >= 5'd16);
    if (p_hunt && rph == Q_SFD) `ERX_DEEP_ASSERT(p_ncx41)
  end
  // Induction helper for (b), from the same rules: every chain step (the
  // chain start at RNG <= 1, each run after it) is a counted cycle, so the
  // chain is never longer than the count.
  always @(*) if (f_past_valid && (rph == Q_HUNT) && !rhld)
    assert (rng <= f_ncx);

`ifdef ERX_012
  // ==================================================================
  // ERX-15 (the length report; 0.12, run after merge): RLEN <= 1519
  // (ERX-10); RLEN changes only to 0 at an edge whose part (b) found the
  // SFD, to RLEN + 1 at an edge whose part (b) completed an octet in
  // Q_DATA with RLEN < 1519 before it, or to 0 by rst_n; the end word's
  // bit 8 is RLEN == 1519 in its Q_E2 cycle and bits 15:9 are 0 (ERX-6's
  // f_ew). Events b_sfd, b_oct: RTL wires.
  // ==================================================================
  reg [10:0] p_rlen;
  reg        p_bsfd, p_boct;
  always @(posedge clk) begin p_rlen <= rlen; p_bsfd <= b_sfd; p_boct <= b_oct; end
  always @(posedge clk) if (f_edge) begin
    if (p_bsfd)                             assert (rlen == 11'd0);
    else if (p_boct && p_rlen < 11'd1519)  assert (rlen == p_rlen + 11'd1);
    else                                    assert (rlen == p_rlen);
  end
`endif

  // ------------------------------------------------- cover (anti-vacuity)
  // A frame needs about 300 cycles (hold-off, 41 cells, the SFD, a word),
  // past any cover depth; these reach the hunt's first steps.
  always @(*) if (f_past_valid && rst_n) begin
    cover (p_rhld && !rhld && rph == Q_HUNT);          // hold-off released
    cover (runA);                                      // a hunt run
    cover (chain && rng == 6'd1);                      // a chain start
    cover (rph == Q_HUNT && rng == 6'd4 && oct);       // a chain growing
    cover (rph == Q_HUNT && rhld && rqt == 5'd8);    // the hold-off counting
  end

endmodule

bind loom_erx loom_erx_props u_erx_props (
    .clk(clk), .rst_n(rst_n), .w_ctrl_we(w_ctrl_we), .w_stat_we(w_stat_we),
    .w_pop(w_pop), .w_val(w_val), .ctrl_rd(ctrl_rd), .stat_rd(stat_rd),
    .data_rd(data_rd), .nempty(nempty), .rrdy(rrdy), .rend(rend),
    .ren(ren), .oct(oct), .nocd(nocd), .foff(foff), .rph(rph), .rhld(rhld),
    .rqt(rqt), .rpv(rpv), .rpos(rpos), .rng(rng), .rmc(rmc), .radj(radj),
    .rvote(rvote), .rfrq(rfrq), .rmn(rmn), .rmx(rmx), .rbk(rbk),
    .ru0(ru0), .ru1(ru1), .rd0(rd0), .rd1(rd1), .rup(rup), .rdn(rdn),
    .rdo(rdo), .rwlk(rwlk), .rlow(rlow), .rev(rev), .rsw(rsw), .rwb(rwb),
    .roct(roct), .rcrcb(rcrcb), .rovf(rovf), .rcause(rcause),
    .rq0(rq0), .rq1(rq1), .rq2(rq2), .rq3(rq3), .rqh(rqh), .rqn(rqn),
    .ovfl(ovfl), .elost(elost), .falsc(falsc),
    .lockA(lockA), .runA(runA), .runR(runR), .recA(recA), .r_wlk(r_wlk),
    .chain(chain), .s_data(s_data), .s_hunt(s_hunt), .bend(bend),
    .vsA(vsA), .cr(cr), .anyx(anyx)
`ifdef ERX_012
    , .rlen(rlen), .b_sfd(b_sfd), .b_oct(b_oct)
`endif
);

`default_nettype wire
