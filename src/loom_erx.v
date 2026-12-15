/*
 * loom_erx: the Ethernet receiver (docs/SEMANTICS.md 6.13, D-037).
 * SPDX-License-Identifier: Apache-2.0
 *
 * One shared receive block. It samples the receive line (IN0, and with
 * OCT = 1 the board's delayed copies on IN2, IN3, IN4) on both clock edges,
 * recovers the bit phase, finds the preamble and the SFD, decodes the
 * Manchester bits, checks the CRC-32, finds the end of the frame and
 * delivers the frame as 16-bit words, then one end word, through a 4-entry
 * FIFO that the owner thread reads with CSRR ERX_DATA. It drives no pad and
 * reads no memory. Global state, reset by rst_n only (not by CTRL.RESET, not
 * by the host).
 *
 * Timing contract:
 *   w_ctrl_we, w_stat_we, w_pop and w_val come from loom_core's W stage: a
 *   CSRW (or the CSRR ERX_DATA that pops) with X cycle x is presented during
 *   cycle x+1 and commits here at edge x+2 (6.13.4). They are qualified by
 *   w_valid and dec_ok; at most one is high. w_pop is also qualified by
 *   "RQN > 0 as visible in x" (the core registers `nempty` with the slot).
 *   Every output is a function of this module's registers only (no path from
 *   the write port), so a CSRR, JP, WAITP or IN in X cycle x sees the value
 *   in cycle x:
 *     ctrl_rd = {FOFF, 0, NOCD, OCT, REN}                       (0x1B)
 *     stat_rd = {FALSC, ELOST, OVFL, RCR, RFRM, RLCK, REND, RRDY, RQN} (0x1C)
 *     data_rd = RQD of the head entry if RQN > 0, else 0       (0x1D)
 *     rrdy, rend                       pin_in(15), pin_in(22) (6.13.4)
 *     nempty = RQN > 0, for the core's pop qualifier.
 *
 * The sampler (6.13.2): `pad_rxd` are the raw pads {ui[7], ui[3], ui[2],
 * ui[0]}; `fa` samples them on the falling clock edge (the only flops of the
 * design with no reset and clocked on the falling edge, CLAUDE.md), `fb` and
 * `fc` follow on rising edges with reset, so in cycle k fc = F(k - 1). The
 * rising samples R(k - 1) are the section 3 synchroniser's second flops in
 * loom_pins, given here as `sync_in` = PIN_IN[12:8] = {R7, R3, R2, R1, R0}
 * (they are reused, not duplicated; 6.13.2 asks for one small module of
 * the sampler flops: here they are fa/fb/fc of this module, W-182 Q1).
 * In cycle k the eight samples q0..q7
 * are {F7, F3, F2, F0, R7, R3, R2, R0}(k - 1); with OCT = 0 the cycle's two
 * samples are q3, q7; RXC(k) is R1(k - 1).
 *
 * Draft 0.12 of 6.13 (W-189): RFRQ halved at every lock with OCT = 1, a
 * Q_SFD block end that touched the edge it leans toward is a hit whatever
 * |t|, and RLEN (11 bits, saturating at 1519) feeds the end word's bit 8
 * LONG. Delivery is unchanged by LONG.
 *
 * The line logic (6.13.5) is computed by the closed form of 6.13.5a
 * (CF-1 to CF-6), never as the literal chain of step(v). Names follow
 * 6.13.3 in lower case; 6.13.5a's local names (P, A, M, W, G, V, F, ce, u,
 * st, Ae, We, i1, iz, iv) appear as wires with the same names where they
 * fit Verilog. Encodings (6.13.3 allows any that reproduces the CSRs and the
 * pins): RPH is 3 bits (Q_OFF 0, Q_HUNT 1, Q_SFD 2, Q_DATA 3, Q_E1 4,
 * Q_E2 5); RADJ is 2 bits two's complement; the FIFO is four entries with a
 * 2-bit head pointer (reset 0; the entries are not reset).
 */

`default_nettype none

module loom_erx (
    input  wire        clk,
    input  wire        rst_n,

    // The pads and the synchroniser (6.13.2).
    input  wire [3:0]  pad_rxd,     // raw {ui[7], ui[3], ui[2], ui[0]}
    input  wire [4:0]  sync_in,     // PIN_IN[12:8], {R7, R3, R2, R1, R0}(k-1)

    // W-stage CSR accesses (from loom_core), qualified, at most one high.
    input  wire        w_ctrl_we,   // CSRW ERX_CTRL 0x1B
    input  wire        w_stat_we,   // CSRW ERX_STAT 0x1C
    input  wire        w_pop,       // CSRR ERX_DATA 0x1D that saw RQN > 0
    input  wire [15:0] w_val,

    // Reads and status, functions of the registers only.
    output wire [4:0]  ctrl_rd,
    output wire [10:0] stat_rd,
    output wire [15:0] data_rd,
    output wire        nempty,
    output wire        rrdy,
    output wire        rend
);

  localparam [2:0] Q_OFF = 3'd0, Q_HUNT = 3'd1, Q_SFD = 3'd2, Q_DATA = 3'd3,
                   Q_E1 = 3'd4, Q_E2 = 3'd5;
  localparam [31:0] CRC_POLY = 32'h04C1_1DB7;
  localparam [31:0] CRC_RES  = 32'hC704_DD7B;   // the residue (6.12.3)

  // ------------------------------------------------------------- the sampler
  // FAi: falling edge, no reset (6.13.2; CLAUDE.md's one exception).
  reg [3:0] fa;
  always @(negedge clk) begin
    fa <= pad_rxd;
  end
  reg [3:0] fb, fc;                       // FBi = Fi(e), FCi = Fi(e - 1)
  always @(posedge clk) begin
    if (!rst_n) begin
      fb <= 4'd0; fc <= 4'd0;
    end else begin
      fb <= fa;
      fc <= fb;
    end
  end

  // ---------------------------------------------------------------- registers
  reg        ren, oct, nocd, foff;        // ERX_CTRL
  reg [2:0]  rph;
  reg        rhld;
  reg [4:0]  rqt;
  reg        rpv;
  reg [4:0]  rpos;
  reg [5:0]  rng;
  reg        rmc, rva;
  reg [1:0]  radj;                        // signed -1 .. +1
  reg [11:0] rvote;                       // signed
  reg [13:0] rfrq;                        // signed
  reg [4:0]  rmn, rmx;                    // signed
  reg [3:0]  rbk;
  reg [4:0]  ru0, ru1, rd0, rd1;          // signed
  reg        rup, rdn;
  reg [8:0]  rdo;                         // signed
  reg [4:0]  rwlk;                        // signed
  reg [3:0]  rlow;
  reg [1:0]  rev;
  reg        rbit;
  reg [7:0]  rsfr;
  reg [15:0] rsw;
  reg [3:0]  rwb;
  reg        roct;
  reg [10:0] rlen;                        // octets after the SFD, sat. 1519
  reg [31:0] rcrc;
  reg        rcrcb, rovf;
  reg [1:0]  rcause;
  reg [16:0] rq0, rq1, rq2, rq3;          // {RQE, RQD}, not reset
  reg [1:0]  rqh;                         // head pointer (encoding)
  reg [2:0]  rqn;
  reg        ovfl, elost, falsc;

  // ------------------------------------------- 6.13.2: the cycle's samples
  // q0..q7 = {F7, F3, F2, F0, R7, R3, R2, R0}(k - 1); sv[i] is sample i.
  wire [7:0] q   = {sync_in[0], sync_in[2], sync_in[3], sync_in[4],
                    fc[0], fc[1], fc[2], fc[3]};      // q[j] = qj
  wire       rxc = sync_in[1];
  wire [7:0] sv  = oct ? q : {6'd0, q[7], q[3]};
  wire [7:0] nm  = oct ? 8'hFF : 8'h03;               // i < N
  wire [7:0] prv = {sv[6:0], rpv};                    // v_(i-1)
  wire [7:0] cx  = (sv ^ prv) & nm;                   // c_i
  wire       anyx = |cx;
  wire       vlast = oct ? sv[7] : sv[1];             // v_(N-1)

  // ------------------------------------------------------------- functions
  function [31:0] crc_step;               // 6.12.3, one bit b
    input [31:0] c;
    input        b;
    begin
      crc_step = {c[30:0], 1'b0} ^ ((c[31] ^ b) ? CRC_POLY : 32'd0);
    end
  endfunction

  // The vote of 6.13.5 against limit k (positive): {changed, RADJ, RVOTE}.
  // vs >= K: RADJ +1, RVOTE min(vs - K, K - 1); vs <= -K: RADJ -1,
  // RVOTE max(vs + K, 1 - K); else RVOTE vs and RADJ unchanged (changed 0).
  function [14:0] vote;
    input signed [16:0] vs;
    input        [11:0] k;
    reg   signed [16:0] ks, hi, lo;
    begin
      ks = $signed({5'd0, k});
      hi = vs - ks;
      lo = vs + ks;
      if (vs >= ks)
        vote = {1'b1, 2'b01, (hi > ks - 17'sd1) ? (k - 12'd1) : hi[11:0]};
      else if (vs <= -ks)
        vote = {1'b1, 2'b11, (lo < 17'sd1 - ks) ? (12'd1 - k) : lo[11:0]};
      else
        vote = {1'b0, 2'b00, vs[11:0]};
    end
  endfunction

  // CF-1 of 6.13.5a for cell-end inputs Ae, We: returns
  // {cein, cont, stm1, tv[5:0], rpos_after[5:0], rwlk_after[4:0]}.
  // cein: the cell end (index ce = SPB - 1 - P) is in the cycle; cont: its
  // visits go on into the next cycle; stm1: st == -1; tv = ce + u, the
  // terminal visit. The walk is in closed form (W-182 brief): with
  // d = N - ce - [Ae == +1], We > 0 takes min(We, max(d, 0)) steps, We < 0
  // one step iff d >= 1, none if Ae == -1 or We == 0.
  function [19:0] cf1;
    input [4:0] p;
    input [1:0] ae;
    input [4:0] we;
    input       o;
    reg   [5:0] spb1, n, ce, u, tv, rp;
    reg         aep, aem, wpos, wneg, cein, cont, stm1;
    reg signed [6:0] d, wl;
    begin
      spb1 = o ? 6'd31 : 6'd7;
      n    = o ? 6'd8  : 6'd2;
      ce   = spb1 - {1'b0, p};
      cein = (ce < n);
      aep  = (ae == 2'b01);
      aem  = (ae == 2'b11);
      wpos = ~we[4] & (we != 5'd0);
      wneg = we[4];
      u    = {5'd0, aep} + ((~aem & wpos) ? {1'b0, we} : 6'd0);
      stm1 = aem | wneg;
      tv   = ce + u;
      cont = cein & (tv >= n);
      if (!cein)     rp = {1'b0, p} + n;
      else if (cont) rp = spb1;
      else           rp = n - tv - 6'd1 + {5'd0, stm1};
      d  = $signed({1'b0, n}) - $signed({1'b0, ce}) - $signed({6'd0, aep});
      wl = $signed({{2{we[4]}}, we});
      if (aem || we == 5'd0)
        wl = wl;
      else if (wpos)
        wl = (d <= 7'sd0) ? wl : ((wl > d) ? wl - d : 7'sd0);
      else if (d >= 7'sd1)
        wl = wl + 7'sd1;
      cf1 = {cein, cont, stm1, tv, rp, wl[4:0]};
    end
  endfunction

  function [13:0] sat14;                  // max(-8191, min(8191, x))
    input signed [15:0] x;
    begin
      if (x > 16'sd8191)       sat14 = 14'h1FFF;
      else if (x < -16'sd8191) sat14 = 14'h2001;
      else                     sat14 = x[13:0];
    end
  endfunction

  // ---------------------------------------------------- mode constants (6.13.3)
  wire [5:0] c_n    = oct ? 6'd8  : 6'd2;     // N
  wire [5:0] c_spb1 = oct ? 6'd31 : 6'd7;     // SPB - 1
  wire [5:0] c_pm   = oct ? 6'd16 : 6'd4;     // PM
  wire [5:0] c_pa   = oct ? 6'd8  : 6'd2;     // PA
  wire [5:0] c_pb   = oct ? 6'd23 : 6'd5;     // PB
  wire [5:0] p6     = {1'b0, rpos};

  // ------------------------------------------- (a) carrier, (b) the decision
  wire cr = nocd | ~rlow[3];                  // RLOW < 8 (RLOW <= 8)
  wire b_app  = (rev != 2'd0) & ((rph == Q_SFD) | (rph == Q_DATA));
  wire b_miss = b_app & (rev == 2'd2);
  wire b_bit  = b_app & (rev == 2'd1);
  wire b_fs   = b_miss & (rph == Q_SFD);      // false start
  wire b_eof  = b_miss & (rph == Q_DATA);     // end of frame, RCAUSE 0
  wire [7:0] sfr_b = {rbit, rsfr[7:1]};
  wire b_sfd  = b_bit & (rph == Q_SFD) & (sfr_b == 8'hD5);
  wire b_dbit = b_bit & (rph == Q_DATA);
  wire [31:0] crc_b = crc_step(rcrc, rbit);
  wire b_oct  = b_dbit & (rwb[2:0] == 3'd7);  // an octet is complete
  wire b_push = b_dbit & (rwb == 4'd15);      // a data push
  wire [15:0] rsw_b = rsw | ({15'd0, rbit} << rwb);   // RSW[RWB] <= b ...
  wire [15:0] rsw_bm = rsw & ~(16'd1 << rwb);         // ... as a set/clear
  wire [15:0] rsw_new = rbit ? rsw_b : rsw_bm;

  // The phase the samples see (after part (b)). A false start enters
  // Q_HUNT with RHLD = 1, so no cell rule runs; an end of frame is Q_E1.
  wire s_sfd  = (rph == Q_SFD)  & ~b_fs & ~b_sfd;
  wire s_data = ((rph == Q_DATA) & ~b_eof) | b_sfd;
  wire s_sd   = s_sfd | s_data;               // CF-3
  wire s_hunt = (rph == Q_HUNT) & ~rhld;      // CF-4 / CF-5
  wire [3:0] rbk_b = b_sfd ? 4'd0 : rbk;

  // ----------------------------------------------- per-sample selects (CF-6)
  // i1: the first crossing; iz: the last; x2: a second crossing.
  reg [2:0] i1, iz;
  reg       x2;
  integer   j;
  always @(*) begin
    i1 = 3'd0; iz = 3'd0; x2 = 1'b0;
    for (j = 7; j >= 0; j = j - 1)
      if (cx[j]) i1 = j[2:0];
    for (j = 0; j < 8; j = j + 1)
      if (cx[j]) iz = j[2:0];
    x2 = (cx & (cx - 8'd1)) != 8'd0;
  end

  function [4:0] smin5;
    input [4:0] a, b;
    begin smin5 = ($signed(a) < $signed(b)) ? a : b; end
  endfunction
  function [4:0] smax5;
    input [4:0] a, b;
    begin smax5 = ($signed(a) > $signed(b)) ? a : b; end
  endfunction

  // ------------------------------------------------ CF-1 with Ae = RADJ
  // We is RWLK, or 0 in Q_HUNT after the break (RMC == 0 at the cell end)
  // and, with CR == 0, after a crossing at or before ce (CF-5).
  wire [5:0] ce6 = c_spb1 - p6;
  reg  [7:0] le_ce;                          // index i <= ce
  integer    jj;
  always @(*) begin
    for (jj = 0; jj < 8; jj = jj + 1)
      le_ce[jj] = ({3'd0, jj[2:0]} <= ce6);
  end
  wire x_le_ce = |(cx & le_ce);
  wire       cein0 = (ce6 < c_n);               // the cell end is in the cycle
  wire [4:0] we0 = (s_hunt & cein0 & (~rmc | (~cr & x_le_ce))) ? 5'd0 : rwlk;
  wire [19:0] ev0 = cf1(rpos, radj, we0, oct);
  wire       e0_cein = ev0[19], e0_cont = ev0[18], e0_stm1 = ev0[17];
  wire [5:0] e0_tv   = ev0[16:11];
  wire [4:0] e0_rpos = ev0[9:5], e0_wlk = ev0[4:0];

  // ------------------------------------------------- CF-4: run A at i1
  wire [5:0] i1_6  = {3'd0, i1};
  wire       a_lce = (i1_6 <= ce6);                   // at or before ce
  wire       a_ltv = a_lce | (i1_6 <= e0_tv);         // ... or a visit
  wire [5:0] posA  = a_lce ? (p6 + i1_6)
                   : (~a_ltv ? (i1_6 - e0_tv - 6'd1 + {5'd0, e0_stm1})
                             : c_spb1);
  wire       rmcA  = a_ltv & rmc;                     // RMC entering i1
  wire       rngA  = (rng != 6'd0) & (a_lce | rmc);   // RNG >= 1, no break
  // Run A is a detector run at every RNG, including r >= NWALK where the
  // midrange lock writes nothing (6.13.5 rule 2, draft 0.12; W-181 Q1).
  wire       runA  = s_hunt & cr & anyx & (posA != 6'd0) & ~rmcA & rngA;
  wire [5:0] errA6 = posA - c_pm;                     // -16 .. +15
  wire [4:0] errA  = errA6[4:0];
  wire       upA   = sv[i1];
  wire       votA  = runA & (rng < (oct ? 6'd9 : 6'd41));      // r < NREC
  wire       recA  = runA & oct & (rng >= 6'd9) & (rng < 6'd33);
  wire       r_nrec = (rng == 6'd9);
  wire       r_wlk  = (rng == 6'd32);                 // r == NWALK - 1
  wire       lockA = runA & (rng == 6'd40);           // RNG + 1 == NLOCK
  wire [11:0] kA = (rng <= 6'd1) ? 12'd16 : (rng <= 6'd7) ? 12'd32
                 : (rng <= 6'd15) ? 12'd64 : (rng <= 6'd23) ? 12'd128
                 : 12'd256;
  wire signed [16:0] vsA = $signed({{5{rvote[11]}}, rvote})
                         + $signed({{7{errA6[5]}}, errA6, 4'd0});
  wire [14:0] vA    = vote(vsA, kA);
  wire [1:0]  adjA  = (votA & vA[14]) ? vA[13:12] : radj;  // RADJ after A
  // The midrange record (6.13.5).
  wire [4:0] rmnA = r_nrec ? errA : smin5(rmn, errA);
  wire [4:0] rmxA = r_nrec ? errA : smax5(rmx, errA);
  wire [5:0] tA   = {rmnA[4], rmnA} + {rmxA[4], rmxA};
  wire [5:0] tAp  = tA + 6'd1;
  wire [5:0] tAm  = 6'd1 - tA;
  wire [4:0] mA   = tA[5] ? (5'd0 - {1'b0, tAm[4:1]}) : tAp[5:1];
  wire       frA  = r_nrec | ~(upA ? rup : rdn);      // the pair starts
  wire [4:0] p0A  = frA ? errA : smin5(upA ? ru0 : rd0, errA);
  wire [4:0] p1A  = frA ? errA : smax5(upA ? ru1 : rd1, errA);
  wire [4:0] weA  = (recA & r_wlk) ? mA : rwlk;
  wire [19:0] ev2 = cf1(rpos, adjA, weA, oct);
  wire       e2_cein = ev2[19], e2_cont = ev2[18];
  wire [4:0] e2_rpos = ev2[9:5], e2_wlk = ev2[4:0];

  // CF-5 (CR == 0): a crossing at a repeated visit iv ends the visits there
  // with st = 0. CF-4: every crossing that is not run A and not after a lock
  // is a chain start; the last one, iz, decides.
  reg  [7:0] ivm;
  integer    jm;
  always @(*) begin
    for (jm = 0; jm < 8; jm = jm + 1)
      ivm[jm] = cx[jm] & ~le_ce[jm] & e0_cein & ({3'd0, jm[2:0]} <= e0_tv);
  end
  reg [2:0] iv;
  integer   jv;
  always @(*) begin
    iv = 3'd0;
    for (jv = 7; jv >= 0; jv = jv - 1)
      if (ivm[jv]) iv = jv[2:0];
  end
  wire trunc5 = s_hunt & ~cr & (ivm != 8'd0);
  wire chain  = s_hunt & cr & anyx & (~runA | (~lockA & x2));

  // Q_HUNT results (CF-4, CF-5), used when s_hunt.
  wire [5:0] h_rpos = chain ? (c_pm + c_n - {3'd0, iz})
                    : (runA & a_lce) ? {1'b0, e2_rpos}
                    : trunc5 ? (c_n - {3'd0, iv} - 6'd1)
                    : {1'b0, e0_rpos};
  wire h_rmc  = chain | (runA & ~a_lce)
              | ((runA & a_lce) ? (~e2_cein | e2_cont)
                                : (~trunc5 & rmc & (~e0_cein | e0_cont)));
  wire [1:0] h_radj = chain ? 2'd0
                    : (runA & ~a_lce) ? ((votA & vA[14]) ? vA[13:12] : 2'd0)
                    : e0_cein ? 2'd0 : (runA ? adjA : radj);
  wire [4:0] h_rwlk = chain ? 5'd0
                    : ~cr ? (anyx ? 5'd0 : e0_wlk)
                    : (runA & a_lce) ? e2_wlk
                    : (recA & r_wlk) ? mA : e0_wlk;
  wire [11:0] h_rvote = chain ? 12'd0 : (votA ? vA[11:0] : rvote);
  wire [5:0] h_rng = ~cr ? ((anyx | (e0_cein & ~rmc)) ? 6'd0 : rng)
                   : chain ? 6'd1
                   : (e0_cein & ~rmc & ~(runA & a_lce)) ? 6'd0
                   : rng + {5'd0, runA};
  // The offset load at a lock (6.13.5 chain rule, CF-4), from the pairs.
  wire [5:0] dl = {ru0[4], ru0} - {rd0[4], rd0};
  wire [5:0] dh = {ru1[4], ru1} - {rd1[4], rd1};
  wire       dl_le0 = dl[5] | (dl == 6'd0), dh_le0 = dh[5] | (dh == 6'd0);
  wire       dl_ge0 = ~dl[5], dh_ge0 = ~dh[5];
  wire [5:0] dmm = ((dl_le0 & dh_ge0) | (dh_le0 & dl_ge0)) ? 6'd0
                 : (~dl[5] ? (($signed(dl) < $signed(dh)) ? dl : dh)
                           : (($signed(dl) > $signed(dh)) ? dl : dh));
  wire [5:0] dms = ($signed(dmm) > 6'sd14) ? 6'd14
                 : ($signed(dmm) < -6'sd14) ? 6'h32 : dmm;    // -14 = 6'h32
  wire [8:0] rdo_ld = {dms[4:0], 4'd0};
  // The halving at a lock with OCT = 1 (draft 0.12, W-183 `hdec`; CF-4):
  // RFRQ - (RFRQ >>> 1) = ceil(RFRQ / 2) = (RFRQ >>> 1) + RFRQ[0], from the
  // register only (+8191 -> +4096, -8191 -> -4095, -1 -> 0, +1 -> +1).
  wire [13:0] rfrq_h = {rfrq[13], rfrq[13:1]} + {13'd0, rfrq[0]};

  // --------------------------------------- CF-3: Q_SFD and Q_DATA, one run
  reg [7:0] win;
  integer   jw;
  always @(*) begin
    for (jw = 0; jw < 8; jw = jw + 1)
      win[jw] = cx[jw] & ~rmc & ((p6 + {3'd0, jw[2:0]}) > c_pa)
                & ((p6 + {3'd0, jw[2:0]}) <= c_pb);
  end
  reg [2:0] ir;
  integer   jr;
  always @(*) begin
    ir = 3'd0;
    for (jr = 7; jr >= 0; jr = jr - 1)
      if (win[jr]) ir = jr[2:0];
  end
  wire       runR  = s_sd & (win != 8'd0);
  wire [5:0] errR6 = p6 + {3'd0, ir} - c_pm;
  wire [4:0] errR  = errR6[4:0];
  wire       upR   = sv[ir];
  // f: RFRQ / 2^S rounded, halves up (S = 9 in Q_SFD, 8 in Q_DATA).
  wire [6:0] fS = {{2{rfrq[13]}}, rfrq[13:9]} + {6'd0, rfrq[8]};
  wire [6:0] fD = {rfrq[13], rfrq[13:8]} + {6'd0, rfrq[7]};
  wire [6:0] f7 = s_sfd ? fS : fD;
  wire [11:0] kS = s_sfd ? 12'd1024 : 12'd2048;
  // The block detector (OCT = 1).
  wire       bk0  = (rbk_b == 4'd0);
  wire [4:0] rmnR = bk0 ? errR : smin5(rmn, errR);
  wire [4:0] rmxR = bk0 ? errR : smax5(rmx, errR);
  wire       frR  = bk0 | ~(upR ? rup : rdn);
  wire [4:0] p0R  = frR ? errR : smin5(upR ? ru0 : rd0, errR);
  wire [4:0] p1R  = frR ? errR : smax5(upR ? ru1 : rd1, errR);
  wire [4:0] ru0R = upR ? p0R : ru0, ru1R = upR ? p1R : ru1;
  wire [4:0] rd0R = upR ? rd0 : p0R, rd1R = upR ? rd1 : p1R;
  wire       rupR = bk0 ? upR  : (rup | upR);
  wire       rdnR = bk0 ? ~upR : (rdn | ~upR);
  // Block end as CF-3 states it (RBK == B - 1 before the run; W-182 Q3).
  wire       bend = s_sfd ? (rbk_b == 4'd7) : (rbk_b == 4'd15);
  wire [3:0] rbkR = s_sfd ? {1'b0, rbk_b[2:0] + 3'd1} : (rbk_b + 4'd1);
  wire [5:0] t6   = {rmnR[4], rmnR} + {rmxR[4], rmxR};
  wire [5:0] tU   = {ru0R[4], ru0R} + {ru1R[4], ru1R};
  wire [5:0] tD   = {rd0R[4], rd0R} + {rd1R[4], rd1R};
  wire [11:0] tdf = {{3{tU[5]}}, tU, 3'd0} - {{3{tD[5]}}, tD, 3'd0}
                  - {{3{rdo[8]}}, rdo} + 12'd8;      // 8 (tU - tD) - RDO + 8
  wire [8:0] rdoR = rdo + {tdf[11], tdf[11:4]};      // + floor(tdf / 16)
  wire [9:0] dcs  = {rdo[8], rdo} + 10'd8;
  wire [6:0] dc7  = {{1{dcs[9]}}, dcs[9:4]};         // floor((RDO + 8) / 16)
  wire       two  = rupR & rdnR;
  wire [6:0] t7   = {t6[5], t6};
  wire [6:0] tc   = (s_data & ~two) ? (rupR ? t7 - dc7 : t7 + dc7) : t7;
  wire       clip = ($signed(t6) <= 6'sd6) & ($signed(t6) >= -6'sd6);
  wire       bvot = bend & (s_data | clip);          // the block votes d
  // The hit (draft 0.12, W-183 `sfdnc`): a block end that touched the
  // window edge it leans toward, in both phases and whatever |t|; the clip
  // only zeroes a Q_SFD block's d (bvot above). Gated by OCT: with OCT = 0
  // there is no block detector (RBK is 0 there in every reachable state).
  wire       hit  = oct & bend & ((~tc[6] & (tc != 7'd0) & (rmxR == 5'd7))
                                  | (tc[6] & (rmnR == 5'h19)));  // -7
  wire signed [16:0] dS = bvot ? $signed({{2{tc[6]}}, tc, 8'd0}) : 17'sd0;
  wire signed [16:0] fS17 = $signed({{10{f7[6]}}, f7});
  wire signed [16:0] vS = $signed({{5{rvote[11]}}, rvote}) + fS17
                        + (oct ? dS : $signed({{7{errR6[5]}}, errR6, 4'd0}));
  wire [14:0] vR = vote(vS, kS);
  wire [15:0] frq_add = oct ? {{3{tc[6]}}, tc, 6'd0}
                            : {{10{errR6[5]}}, errR6};
  wire [13:0] rfrqR = sat14($signed({{2{rfrq[13]}}, rfrq}) + $signed(frq_add));
  wire        frqR_we = runR & s_data & ~foff & (~oct | bend);
  wire [1:0] sgnT  = tc[6] ? 2'b11 : 2'b01;
  wire [1:0] s_radj = e0_cein ? 2'd0
                    : ~runR ? radj
                    : hit ? sgnT : (vR[14] ? vR[13:12] : radj);
  wire [11:0] s_rvote = ~runR ? rvote : (hit ? 12'd0 : vR[11:0]);
  wire        s_rmc  = runR | (rmc & (~e0_cein | e0_cont));

  // ------------------------------------------------------ CF-2: rules 1, 4
  wire [5:0] a1 = c_pa - p6, a4 = c_pb - p6;
  wire       r1ok = (p6 <= c_pa) & (a1 < c_n);
  wire       r4ok = (p6 <= c_pb) & (a4 < c_n);
  wire       r1 = (s_sd | s_hunt) & r1ok;
  wire       r4 = r4ok & (s_sd | (lockA & (a4[2:0] >= i1)));
  wire       v1 = sv[a1[2:0]], v4 = sv[a4[2:0]];
  wire       va_n = (s_hunt & chain) ? ~sv[iz] : (r1 ? v1 : rva);

  // ----------------------------------------------- the phase through step 1
  wire [2:0] ph_b = b_fs ? Q_HUNT : b_eof ? Q_E1 : b_sfd ? Q_DATA : rph;
  wire [2:0] ph_c = lockA ? Q_SFD : ph_b;
  wire       cl_fs  = (ph_c == Q_SFD)  & ~cr;          // (d) rule 1
  wire       cl_eof = (ph_c == Q_DATA) & ~cr;
  wire       hold   = (rph == Q_HUNT) & rhld;           // (d) rule 2
  wire [4:0] rqt_n  = anyx ? 5'd0 : (rqt + 5'd1);
  wire       hrel   = hold & (rqt_n == 5'd16);
  wire       ph_e1  = (rph == Q_E1), ph_e2 = (rph == Q_E2);
  wire       fs1    = b_fs | cl_fs;                     // a false start
  wire       hunt1  = fs1 | (ph_e2 & ren);              // entering Q_HUNT
  wire [2:0] ph1 = fs1 ? Q_HUNT : cl_eof ? Q_E1 : ph_e1 ? Q_E2
                 : ph_e2 ? (ren ? Q_HUNT : Q_OFF) : ph_c;
  // Step 3: an ERX_CTRL write restarts the receiver (6.13.6).
  wire       wc_eof = w_ctrl_we & (ph1 == Q_DATA);
  wire       wc_rst = w_ctrl_we & (ph1 != Q_DATA) & (ph1 != Q_E1)
                    & (ph1 != Q_E2);
  wire       oct_chg = w_ctrl_we & (w_val[1] != oct);

  // ======================================================= the line (6.13.5)
  // Written in the order of 6.13.5 and 6.13.6: part (b), part (c) by the
  // closed form, part (d), then step 3's ERX_CTRL write; a later
  // non-blocking assignment wins, as a later rule does in the text.
  always @(posedge clk) begin
    if (!rst_n) begin
      rph <= Q_OFF; rhld <= 1'b0; rqt <= 5'd0; rpv <= 1'b0; rpos <= 5'd0;
      rng <= 6'd0; rmc <= 1'b0; rva <= 1'b0; radj <= 2'd0; rvote <= 12'd0;
      rfrq <= 14'd0; rmn <= 5'd0; rmx <= 5'd0; rbk <= 4'd0;
      ru0 <= 5'd0; ru1 <= 5'd0; rd0 <= 5'd0; rd1 <= 5'd0;
      rup <= 1'b0; rdn <= 1'b0; rdo <= 9'd0; rwlk <= 5'd0; rlow <= 4'd8;
      rev <= 2'd0; rbit <= 1'b0; rsfr <= 8'd0; rcause <= 2'd0;
    end else begin
      // (b) the registered decision
      rev <= 2'd0;
      if (b_bit & (rph == Q_SFD)) rsfr <= sfr_b;
      rbk <= rbk_b;
      if (b_eof) rcause <= 2'd0;
      // (c) the samples
      rpv <= vlast;
      if (s_sd) begin                                     // CF-3
        rpos <= e0_rpos; rmc <= s_rmc; radj <= s_radj; rvote <= s_rvote;
        rwlk <= e0_wlk;
        if (runR & oct) begin
          rmn <= rmnR; rmx <= rmxR; rbk <= rbkR;
          if (s_data) begin
            rup <= rupR; rdn <= rdnR;
            ru0 <= ru0R; ru1 <= ru1R; rd0 <= rd0R; rd1 <= rd1R;
            if (bend & two) rdo <= rdoR;
          end
        end
        if (frqR_we) rfrq <= rfrqR;
      end
      if (s_hunt) begin                                   // CF-4, CF-5
        rpos <= h_rpos[4:0]; rmc <= h_rmc; radj <= h_radj;
        rvote <= h_rvote; rwlk <= h_rwlk; rng <= h_rng;
        if (recA) begin
          rmn <= rmnA; rmx <= rmxA;
          rup <= r_nrec ? upA  : (rup | upA);
          rdn <= r_nrec ? ~upA : (rdn | ~upA);
          if (upA) begin ru0 <= p0A; ru1 <= p1A; end
          else     begin rd0 <= p0A; rd1 <= p1A; end
        end
        if (lockA) begin
          rsfr <= 8'd0; rbk <= 4'd0;
          // OCT = 1: the offset load and the halving; OCT = 0 keeps RFRQ.
          // Step 3's ERX_CTRL write below still wins over both (6.13.6).
          if (oct) begin rdo <= rdo_ld; rfrq <= rfrq_h; end
        end
      end
      if (s_sd | s_hunt) begin                            // CF-2
        rva <= va_n;
        if (r4) begin
          rev <= (rva == v4) ? 2'd2 : 2'd1;
          if (rva != v4) rbit <= v4;
        end
      end
      // (d) the cycle rules
      if (cl_eof) rcause <= 2'd1;
      if (hold) begin
        rqt <= rqt_n;
        if (hrel) begin rhld <= 1'b0; rng <= 6'd0; rwlk <= 5'd0; end
      end
      rlow <= rxc ? 4'd0 : (rlow[3] ? 4'd8 : rlow + 4'd1);
      // Entering Q_HUNT, and an ERX_CTRL restart to Q_OFF with the same
      // clears and RHLD/RQT (6.13.6 since draft 0.12; W-182 Q4). Rule 4's
      // Q_E2 -> Q_OFF (REN = 0) clears nothing (W-181 Q5).
      if (hunt1 | wc_rst) begin                           // the clears
        rhld <= 1'b1; rqt <= 5'd0; rng <= 6'd0; rev <= 2'd0; rpos <= 5'd0;
        rmc <= 1'b0; radj <= 2'd0; rvote <= 12'd0; rwlk <= 5'd0;
      end
      // step 3: the ERX_CTRL write
      if (wc_eof) rcause <= 2'd2;
      if (w_ctrl_we & (oct_chg | w_val[4])) rfrq <= 14'd0;
      if (oct_chg) rdo <= 9'd0;
      rph <= wc_eof ? Q_E1 : wc_rst ? (w_val[0] ? Q_HUNT : Q_OFF) : ph1;
    end
  end

  // ------------------------------------------------------------- ERX_CTRL
  always @(posedge clk) begin
    if (!rst_n) begin
      ren <= 1'b0; oct <= 1'b0; nocd <= 1'b0; foff <= 1'b0;
    end else if (w_ctrl_we) begin
      ren <= w_val[0]; oct <= w_val[1]; nocd <= w_val[2]; foff <= w_val[4];
    end
  end

  // ------------------------------------- the frame: word, CRC, flags (6.13.5)
  wire       push_d = b_push | (ph_e1 & rwb[3]);      // data push
  wire       push_e = ph_e2;                          // end push
  wire       acc_d  = push_d & (rqn < 3'd3);
  wire       acc_e  = push_e & (rqn != 3'd4);
  wire       ref_d  = push_d & ~acc_d;
  // The end word (6.13.6); bit 8 LONG = (RLEN == 1519), draft 0.12.
  wire        long_f = (rlen == 11'd1519);
  wire [15:0] ew = {7'd0, long_f, rcause, rovf, roct & rcrcb, rwb[3],
                    rwb[2:0]};
  wire [16:0] pushv = push_e ? {1'b1, ew}
                    : b_push ? {1'b0, rsw_new}
                    : {1'b0, 8'd0, rsw[7:0]};

  always @(posedge clk) begin
    if (!rst_n) begin
      rsw <= 16'd0; rwb <= 4'd0; roct <= 1'b0; rcrc <= 32'd0;
      rcrcb <= 1'b0; rovf <= 1'b0; rlen <= 11'd0;
    end else begin
      if (b_sfd) begin
        rcrc <= 32'hFFFF_FFFF; rsw <= 16'd0; rwb <= 4'd0; roct <= 1'b0;
        rcrcb <= 1'b0; rovf <= 1'b0; rlen <= 11'd0;
      end
      if (b_dbit) begin
        rsw <= rsw_new; rcrc <= crc_b; rwb <= rwb + 4'd1;
        if (b_oct) begin
          roct <= 1'b1; rcrcb <= (crc_b == CRC_RES);
          // RLEN: +1 a completed octet, saturating at 1519 (draft 0.12).
          if (rlen < 11'd1519) rlen <= rlen + 11'd1;
        end
      end
      if (ref_d) rovf <= 1'b1;
    end
  end

  // ----------------------------------------------------- the FIFO (6.13.6)
  wire       flush = w_ctrl_we & w_val[3];
  wire       pop   = w_pop & (rqn != 3'd0) & ~flush;
  wire [2:0] cmid  = flush ? 3'd0 : (rqn - {2'd0, pop});
  wire [1:0] hnew  = rqh + {1'b0, pop};
  wire [1:0] tail  = hnew + cmid[1:0];
  wire       acc   = acc_d | acc_e;

  always @(posedge clk) begin
    if (acc) begin
      case (tail)
        2'd0: rq0 <= pushv;
        2'd1: rq1 <= pushv;
        2'd2: rq2 <= pushv;
        default: rq3 <= pushv;
      endcase
    end
  end

  wire [2:0] sclr = w_stat_we ? w_val[10:8] : 3'd0;  // {FALSC, ELOST, OVFL}
  always @(posedge clk) begin
    if (!rst_n) begin
      rqh <= 2'd0; rqn <= 3'd0; ovfl <= 1'b0; elost <= 1'b0; falsc <= 1'b0;
    end else begin
      rqh   <= hnew;
      rqn   <= cmid + {2'd0, acc};
      ovfl  <= ref_d | (ovfl & ~sclr[0]);              // set wins over clear
      elost <= (push_e & ~acc_e) | (elost & ~sclr[1]);
      falsc <= fs1 | (falsc & ~sclr[2]);
    end
  end

  // ------------------------------------------------------------------ views
  reg [16:0] head;
  always @(*) begin
    case (rqh)
      2'd0: head = rq0;
      2'd1: head = rq1;
      2'd2: head = rq2;
      default: head = rq3;
    endcase
  end
  assign nempty  = (rqn != 3'd0);
  assign rrdy    = nempty & ~head[16];
  assign rend    = nempty & head[16];
  assign ctrl_rd = {foff, 1'b0, nocd, oct, ren};
  assign stat_rd = {falsc, elost, ovfl, cr, rph == Q_DATA,
                    (rph == Q_SFD) | (rph == Q_DATA), rend, rrdy, rqn};
  assign data_rd = nempty ? head[15:0] : 16'd0;

  // Bits that are architecturally there but read by nothing: w_val's bits
  // the CSRs ignore, RSFR[0] (shifted out before the compare), the carry
  // bits of the closed form's sums, and ev2's fields CF-4 does not need.
  wire _unused = &{1'b0, w_val[15:11], w_val[7:5], rsfr[0], tAp[0],
                   tAm[5], tAm[0], ev0[10], ev2[17:10], h_rpos[5], dms[5],
                   tdf[3:0], dcs[3:0]};

endmodule
