/*
 * loom_erx_ref: the literal step(v) chain of SEMANTICS 6.13.5, one cycle,
 * for ERX-12 (formal only; never built, need not meet timing).
 * SPDX-License-Identifier: Apache-2.0
 *
 * Written from the text of 6.13.5 (parts (b), (c), (d)) and 6.13.3 only,
 * not from loom_erx.v or 6.13.5a: the samples are applied one by one in
 * time order, each rule reading what the rules before it left, a later
 * write winning. No ERX_CTRL write and no FIFO (ERX-12 is about the line).
 * Draft 0.11 by default; `ERX_012` gives 0.12's lock halving and Q_SFD hit.
 * Inputs are the cycle-k state; outputs the state after the edge.
 * Signed registers are carried as integers.
 */

`default_nettype none

module loom_erx_ref (
    input  wire        oct, foff, ren, cr,
    input  wire [7:0]  sv,          // the cycle's samples, sample 0 first
    input  wire [2:0]  i_rph,
    input  wire        i_rhld,
    input  wire [4:0]  i_rqt,
    input  wire        i_rpv,
    input  wire [4:0]  i_rpos,
    input  wire [5:0]  i_rng,
    input  wire        i_rmc, i_rva,
    input  wire [1:0]  i_radj,
    input  wire [11:0] i_rvote,
    input  wire [13:0] i_rfrq,
    input  wire [4:0]  i_rmn, i_rmx,
    input  wire [3:0]  i_rbk,
    input  wire [4:0]  i_ru0, i_ru1, i_rd0, i_rd1,
    input  wire        i_rup, i_rdn,
    input  wire [8:0]  i_rdo,
    input  wire [4:0]  i_rwlk,
    input  wire [1:0]  i_rev,
    input  wire        i_rbit,
    input  wire [7:0]  i_rsfr,
    output reg  [2:0]  o_rph,
    output reg         o_rhld,
    output reg  [4:0]  o_rqt,
    output reg         o_rpv,
    output reg  [4:0]  o_rpos,
    output reg  [5:0]  o_rng,
    output reg         o_rmc, o_rva,
    output reg  [1:0]  o_radj,
    output reg  [11:0] o_rvote,
    output reg  [13:0] o_rfrq,
    output reg  [4:0]  o_rmn, o_rmx,
    output reg  [3:0]  o_rbk,
    output reg  [4:0]  o_ru0, o_ru1, o_rd0, o_rd1,
    output reg         o_rup, o_rdn,
    output reg  [8:0]  o_rdo,
    output reg  [4:0]  o_rwlk,
    output reg  [1:0]  o_rev,
    output reg         o_rbit,
    output reg  [7:0]  o_rsfr,
    output reg         o_anyx
);

  localparam integer Q_OFF = 0, Q_HUNT = 1, Q_SFD = 2, Q_DATA = 3,
                     Q_E1 = 4, Q_E2 = 5;
  localparam integer NLOCK = 41;

  // 6.13.5 helpers: floor division by 2^s of a signed integer is >>>.
  function integer sat8191;
    input integer x;
    begin sat8191 = (x > 8191) ? 8191 : (x < -8191) ? -8191 : x; end
  endfunction
  function integer imin;  input integer a, b; begin imin = (a < b) ? a : b; end endfunction
  function integer imax;  input integer a, b; begin imax = (a > b) ? a : b; end endfunction
  function integer isgn;  input integer a; begin isgn = (a > 0) ? 1 : (a < 0) ? -1 : 0; end endfunction
  function integer iabs;  input integer a; begin iabs = (a < 0) ? -a : a; end endfunction

  // "Entering Q_HUNT" (6.13.5): RPH, RHLD, RQT, RNG, REV, RPOS, RMC, RADJ,
  // RVOTE, RWLK.
`define ERX_ENTER_HUNT begin ph = Q_HUNT; hld = 1; qt = 0; ng = 0; ev = 0; \
    pos = 0; mc = 0; adj = 0; vote = 0; wlk = 0; end

  integer ph, ph0, hld, qt, pv, pos, ng, mc, va, adj, vote, frq, mn, mx, bk;
  integer u0, u1, d0, d1, fup, fdn, dov, wlk, ev, bt, sfr;
  integer n, spb, pm, pa, pb, nrec, nwalk, i, v, crs, p, ran, mid, err, r;
  integer k, f, vs, upd, t, tu, td, dc, d, hit, blkend, any, lo, hi, m, dl, dh, dm;
  integer cellrules;

  always @(*) begin
    // the cycle-k values
    ph = i_rph; hld = i_rhld; qt = i_rqt; pv = i_rpv; pos = i_rpos;
    ng = i_rng; mc = i_rmc; va = i_rva; adj = $signed(i_radj);
    vote = $signed(i_rvote); frq = $signed(i_rfrq);
    mn = $signed(i_rmn); mx = $signed(i_rmx); bk = i_rbk;
    u0 = $signed(i_ru0); u1 = $signed(i_ru1);
    d0 = $signed(i_rd0); d1 = $signed(i_rd1);
    fup = i_rup; fdn = i_rdn; dov = $signed(i_rdo); wlk = $signed(i_rwlk);
    ev = i_rev; bt = i_rbit; sfr = i_rsfr;
    // mode constants (6.13.3)
    n = oct ? 8 : 2;  spb = oct ? 32 : 8;  pm = oct ? 16 : 4;
    pa = oct ? 8 : 2; pb = oct ? 23 : 5;
    nrec = oct ? 9 : 41;  nwalk = oct ? 33 : 41;
    any = 0; ran = 0;
    // every temporary written before any read (no latch)
    p = 0; mid = 0; err = 0; r = 0; k = 0; f = 0; vs = 0; t = 0; tu = 0;
    td = 0; dc = 0; d = 0; hit = 0; m = 0; dl = 0; dh = 0; dm = 0; v = 0;
    crs = 0; cellrules = 0; upd = 0; lo = 0; hi = 0; blkend = 0;

    // (a) ph0
    ph0 = ph;

    // (b) the registered decision; in every case REV <= 0
    if (ev != 0 && (ph == Q_SFD || ph == Q_DATA)) begin
      if (ev == 2) begin
        if (ph == Q_DATA) ph = Q_E1;            // end of frame, RCAUSE 0
        else `ERX_ENTER_HUNT                     // a false start
      end else if (ev == 1) begin
        if (ph == Q_SFD) begin
          sfr = (bt << 7) | (sfr >> 1);
          if (sfr == 8'hD5) begin ph = Q_DATA; bk = 0; end
        end
      end
    end
    ev = 0;

    // (c) the samples, in time order, each through step(v)
    for (i = 0; i < 8; i = i + 1) if (i < n) begin
      v = sv[i];
      crs = (v != pv);
      if (crs) any = 1;
      cellrules = (ph == Q_SFD) || (ph == Q_DATA) || (ph == Q_HUNT && hld == 0);
      if (cellrules) begin
        p = pos;
        // rule 1
        if (p == pa) va = v;
        // rule 2: a mid crossing runs the detector
        mid = 0;
        if (crs && mc == 0
            && ((ph == Q_HUNT) ? (p >= 1 && p <= spb - 1 && cr && !ran)
                               : (p >= pa + 1 && p <= pb))) begin
          mid = 1; ran = 1; mc = 1;
          err = p - pm;
          r = ng;
          if (ph == Q_HUNT && r >= nrec) begin
            `include "erx_ref_mid.vh"
          end else if (oct && ph != Q_HUNT) begin
            `include "erx_ref_blk.vh"
          end else begin
            `include "erx_ref_vote.vh"
          end
        end
        // rule 3: the chain rule
        if (ph == Q_HUNT && crs) begin
          if (!cr) begin ng = 0; wlk = 0; end
          else if (ng == 0 || !mid) begin
            ng = 1; mc = 1; adj = 0; vote = 0; wlk = 0; va = 1 - v; p = pm;
          end else begin
            ng = ng + 1;
            if (ng == NLOCK) begin
              ph = Q_SFD; sfr = 0; bk = 0;
              if (oct) begin
`ifdef ERX_012
                frq = frq - (frq >>> 1);
`endif
                dl = u0 - d0; dh = u1 - d1;
                if (dl == 0 || dh == 0 || (dl < 0) != (dh < 0)) dm = 0;
                else if (dl > 0) dm = imin(dl, dh);
                else dm = imax(dl, dh);
                dov = 16 * imax(-14, imin(14, dm));
              end
            end
          end
        end
        // rule 4: a decision (RPH as rule 3 left it)
        if ((ph == Q_SFD || ph == Q_DATA) && p == pb) begin
          if (va == v) ev = 2;
          else begin ev = 1; bt = v; end
        end
        // rule 5: the position advances, or the cell ends
        if (p < spb - 1) pos = p + 1;
        else begin
          if (ph == Q_HUNT && mc == 0) begin ng = 0; wlk = 0; end
          if (adj == 0 && wlk != 0) begin
            adj = isgn(wlk); wlk = wlk - isgn(wlk);
          end
          if (adj == 1)       begin pos = spb - 1; adj = 0; end
          else if (adj == -1) begin pos = 1; adj = 0; mc = 0; end
          else                begin pos = 0; mc = 0; end
        end
      end
      pv = v;
    end

    // (d) the cycle rules
    if (ph == Q_SFD && !cr) `ERX_ENTER_HUNT              // 1. a false start
    else if (ph == Q_DATA && !cr) ph = Q_E1;             //    RCAUSE 1
    if (ph0 == Q_HUNT && ph == Q_HUNT && hld == 1) begin // 2. hold-off
      qt = any ? 0 : qt + 1;
      if (qt == 16) begin hld = 0; ng = 0; wlk = 0; end
    end
    if (ph0 == Q_E1) ph = Q_E2;                          // 3.
    if (ph0 == Q_E2) begin                               // 4.
      if (ren) `ERX_ENTER_HUNT
      else ph = Q_OFF;
    end

    o_rph = ph; o_rhld = hld; o_rqt = qt; o_rpv = pv; o_rpos = pos;
    o_rng = ng; o_rmc = mc; o_rva = va; o_radj = adj; o_rvote = vote;
    o_rfrq = frq; o_rmn = mn; o_rmx = mx; o_rbk = bk;
    o_ru0 = u0; o_ru1 = u1; o_rd0 = d0; o_rd1 = d1; o_rup = fup; o_rdn = fdn;
    o_rdo = dov; o_rwlk = wlk; o_rev = ev; o_rbit = bt; o_rsfr = sfr;
    o_anyx = any;
  end

`undef ERX_ENTER_HUNT

endmodule

`default_nettype wire
