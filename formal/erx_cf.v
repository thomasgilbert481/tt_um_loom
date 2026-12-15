/*
 * loom_erx_cf: ERX-12 (SEMANTICS 6.13.11), the RTL's cycle against the
 * literal step(v) chain of 6.13.5 (formal/erx_ref.v), one edge from any
 * state meeting ERX-10's invariants.
 * SPDX-License-Identifier: Apache-2.0
 *
 * Formal only. rst_n is held at 1 and the ERX write port at 0 (ERX-12 is
 * about the line: step 1, with no step-3 write and no FIFO), so the
 * block's registers start from free values at step 0. They are assumed to
 * meet ERX-10 (proved in erx.sby), plus the 6.13.3 ranges that 6.13.11
 * says "the harness excludes" (REV != 3, the spare RPH codes, RQT <=
 * 16). The samples are the RTL's own `sv` (the sampler of 6.13.2 maps the
 * pads to them; ERX-12 is about the line logic from the samples on), and
 * CR is NOCD | (RLOW < 8) from the registers. At step 1 every register
 * ERX-12 lists equals the reference's result: RPH, RPV, RPOS, RNG, RMC,
 * RVA, RADJ, RVOTE, RFRQ, RWLK, REV, RBIT, RSFR, RBK, RUP, RDN, RU0, RU1,
 * RD0, RD1, RDO and anyx; RMN, RMX when RPH is Q_HUNT with RNG > NREC, or
 * Q_SFD / Q_DATA with OCT = 1 and RBK != 0, after the cycle. RHLD and RQT
 * (part (d)) are compared too.
 */

`default_nettype none

module loom_erx_cf (
    input wire        clk,
    input wire [3:0]  pad_rxd,
    input wire [4:0]  sync_in
);

  reg f_step = 1'b0;                     // 0 in the first step only
  always @(posedge clk) f_step <= 1'b1;

  wire [4:0]  ctrl_rd;
  wire [10:0] stat_rd;
  wire [15:0] data_rd;
  wire        nempty, rrdy, rend;
  loom_erx u_erx (
      .clk(clk), .rst_n(1'b1), .pad_rxd(pad_rxd), .sync_in(sync_in),
      .w_ctrl_we(1'b0), .w_stat_we(1'b0), .w_pop(1'b0), .w_val(16'd0),
      .ctrl_rd(ctrl_rd), .stat_rd(stat_rd), .data_rd(data_rd),
      .nempty(nempty), .rrdy(rrdy), .rend(rend));

  wire        oct  = u_erx.oct;
  wire [2:0]  rph  = u_erx.rph;
  wire        rhld = u_erx.rhld;
  wire        f_cr = u_erx.nocd | (u_erx.rlow < 4'd8);

  // ---------------------------------------- step 0: ERX-10's states only
  wire signed [4:0]  s_rmn = u_erx.rmn, s_rmx = u_erx.rmx;
  wire signed [4:0]  s_ru0 = u_erx.ru0, s_ru1 = u_erx.ru1;
  wire signed [4:0]  s_rd0 = u_erx.rd0, s_rd1 = u_erx.rd1;
  wire signed [11:0] s_rvote = u_erx.rvote;
  wire signed [8:0]  s_rdo = u_erx.rdo;
  wire signed [12:0] f_avote = (s_rvote < 0) ? -s_rvote : s_rvote;
  wire f_hunt = (rph == 3'd1) && !rhld;
  wire f_ph10 = (rph == 3'd2) || (rph == 3'd3) || f_hunt;
  wire [5:0] rng = u_erx.rng;
  wire [3:0] rbk = u_erx.rbk;
  wire rup = u_erx.rup, rdn = u_erx.rdn;
  function f_in7;
    input signed [4:0] a, b;
    begin f_in7 = (a >= -5'sd7) && (a <= b) && (b <= 5'sd7); end
  endfunction
  always @(*) if (!f_step) begin
    if (f_ph10) begin
      assume (u_erx.rpos <= (oct ? 5'd31 : 5'd7));
      if (u_erx.radj != 2'd0) assume (u_erx.rmc);
      if (rph == 3'd2) assume (f_avote < 13'sd1024);
      if (rph == 3'd3) assume (f_avote < 13'sd2048);
      if (f_hunt) assume (f_avote < (oct ? 13'sd64 : 13'sd256));
      assume (u_erx.rwlk != 5'h10);
      if (!oct) assume (u_erx.rwlk == 5'd0);
      if (f_hunt) assume (rng <= 6'd40);
      if (rph == 3'd2 && oct) assume (rbk <= 4'd7);
      if ((rph == 3'd2 || rph == 3'd3) && !oct) assume (rbk == 4'd0);  // ERX-10A
      if ((rph == 3'd2 || rph == 3'd3) && oct && rbk != 4'd0)
        assume (f_in7(s_rmn, s_rmx));
      if (rph == 3'd3 && oct && rbk != 4'd0) begin
        assume (rup || rdn);
        if (rup) assume (f_in7(s_ru0, s_ru1));
        if (rdn) assume (f_in7(s_rd0, s_rd1));
      end
      if (f_hunt && oct && rng > 6'd9) begin
        if (rup) assume (s_ru0 <= s_ru1);
        if (rdn) assume (s_rd0 <= s_rd1);
      end
      if (f_hunt && oct && rng == 6'd10) assume (rup == u_erx.rpv && rdn == !u_erx.rpv);
      if (f_hunt && oct && rng >= 6'd11) assume (rup && rdn);
    end
    assume (u_erx.rmn != 5'h10 && u_erx.rmx != 5'h10);
    assume (u_erx.ru0 != 5'h10 && u_erx.ru1 != 5'h10);
    assume (u_erx.rd0 != 5'h10 && u_erx.rd1 != 5'h10);
    assume (u_erx.rfrq != 14'h2000);
    assume (s_rdo >= -9'sd224 && s_rdo <= 9'sd224);
    assume (u_erx.radj != 2'b10 && u_erx.rev != 2'd3 && rph <= 3'd5);
    assume (u_erx.rqt <= 5'd16);
    if (rph == 3'd1 && rhld) assume (u_erx.rqt <= 5'd15);
    if (u_erx.foff) assume (u_erx.rfrq == 14'd0);
    // The cases, one task each (erx12.sby), to keep each SAT call small;
    // together they cover every state.
`ifdef ERX12_CASE
    case (`ERX12_CASE)
      0: assume (!oct);
      1: assume (oct && rph == 3'd1);
      2: assume (oct && rph == 3'd2);
      3: assume (oct && rph == 3'd3);
      default: assume (oct && rph != 3'd1 && rph != 3'd2 && rph != 3'd3);
    endcase
`endif
  end

  // ------------------------------------------------- the reference, step 0
  wire [2:0] o_rph; wire o_rhld; wire [4:0] o_rqt; wire o_rpv;
  wire [4:0] o_rpos; wire [5:0] o_rng; wire o_rmc, o_rva; wire [1:0] o_radj;
  wire [11:0] o_rvote; wire [13:0] o_rfrq; wire [4:0] o_rmn, o_rmx;
  wire [3:0] o_rbk; wire [4:0] o_ru0, o_ru1, o_rd0, o_rd1; wire o_rup, o_rdn;
  wire [8:0] o_rdo; wire [4:0] o_rwlk; wire [1:0] o_rev; wire o_rbit;
  wire [7:0] o_rsfr; wire o_anyx;
  // The cycle's samples: N of them, sample 0 first (6.13.2).
  wire [7:0] f_sv = u_erx.sv;
  loom_erx_ref u_ref (
      .oct(oct), .foff(u_erx.foff), .ren(u_erx.ren), .cr(f_cr), .sv(f_sv),
      .i_rph(rph), .i_rhld(rhld), .i_rqt(u_erx.rqt), .i_rpv(u_erx.rpv),
      .i_rpos(u_erx.rpos), .i_rng(rng), .i_rmc(u_erx.rmc), .i_rva(u_erx.rva),
      .i_radj(u_erx.radj), .i_rvote(u_erx.rvote), .i_rfrq(u_erx.rfrq),
      .i_rmn(u_erx.rmn), .i_rmx(u_erx.rmx), .i_rbk(rbk),
      .i_ru0(u_erx.ru0), .i_ru1(u_erx.ru1), .i_rd0(u_erx.rd0), .i_rd1(u_erx.rd1),
      .i_rup(rup), .i_rdn(rdn), .i_rdo(u_erx.rdo), .i_rwlk(u_erx.rwlk),
      .i_rev(u_erx.rev), .i_rbit(u_erx.rbit), .i_rsfr(u_erx.rsfr),
      .o_rph(o_rph), .o_rhld(o_rhld), .o_rqt(o_rqt), .o_rpv(o_rpv),
      .o_rpos(o_rpos), .o_rng(o_rng), .o_rmc(o_rmc), .o_rva(o_rva),
      .o_radj(o_radj), .o_rvote(o_rvote), .o_rfrq(o_rfrq), .o_rmn(o_rmn),
      .o_rmx(o_rmx), .o_rbk(o_rbk), .o_ru0(o_ru0), .o_ru1(o_ru1),
      .o_rd0(o_rd0), .o_rd1(o_rd1), .o_rup(o_rup), .o_rdn(o_rdn),
      .o_rdo(o_rdo), .o_rwlk(o_rwlk), .o_rev(o_rev), .o_rbit(o_rbit),
      .o_rsfr(o_rsfr), .o_anyx(o_anyx));

  reg [2:0] e_rph; reg e_rhld; reg [4:0] e_rqt; reg e_rpv; reg [4:0] e_rpos;
  reg [5:0] e_rng; reg e_rmc, e_rva; reg [1:0] e_radj; reg [11:0] e_rvote;
  reg [13:0] e_rfrq; reg [4:0] e_rmn, e_rmx; reg [3:0] e_rbk;
  reg [4:0] e_ru0, e_ru1, e_rd0, e_rd1; reg e_rup, e_rdn; reg [8:0] e_rdo;
  reg [4:0] e_rwlk; reg [1:0] e_rev; reg e_rbit; reg [7:0] e_rsfr;
  reg e_anyx, e_rtl_anyx;
  always @(posedge clk) begin
    e_rph <= o_rph; e_rhld <= o_rhld; e_rqt <= o_rqt; e_rpv <= o_rpv;
    e_rpos <= o_rpos; e_rng <= o_rng; e_rmc <= o_rmc; e_rva <= o_rva;
    e_radj <= o_radj; e_rvote <= o_rvote; e_rfrq <= o_rfrq; e_rmn <= o_rmn;
    e_rmx <= o_rmx; e_rbk <= o_rbk; e_ru0 <= o_ru0; e_ru1 <= o_ru1;
    e_rd0 <= o_rd0; e_rd1 <= o_rd1; e_rup <= o_rup; e_rdn <= o_rdn;
    e_rdo <= o_rdo; e_rwlk <= o_rwlk; e_rev <= o_rev; e_rbit <= o_rbit;
    e_rsfr <= o_rsfr; e_anyx <= o_anyx; e_rtl_anyx <= u_erx.anyx;
  end

  // ------------------------------------------------- step 1: ERX-12
  reg f_once = 1'b0;                     // 1 in the second step only
  always @(posedge clk) f_once <= !f_step;
  wire c_rmnx = (u_erx.rph == 3'd1 && u_erx.rng > 6'd9)
             || ((u_erx.rph == 3'd2 || u_erx.rph == 3'd3) && u_erx.oct
                 && u_erx.rbk != 4'd0);
  always @(*) if (f_once) begin
    assert (u_erx.rph  == e_rph);
    assert (u_erx.rhld == e_rhld && u_erx.rqt == e_rqt);
    assert (u_erx.rpv  == e_rpv);
    assert (u_erx.rpos == e_rpos);
    assert (u_erx.rng  == e_rng);
    assert (u_erx.rmc  == e_rmc && u_erx.rva == e_rva);
    assert (u_erx.radj == e_radj);
    assert (u_erx.rvote == e_rvote);
    assert (u_erx.rfrq == e_rfrq);
    assert (u_erx.rwlk == e_rwlk);
    assert (u_erx.rev  == e_rev && u_erx.rbit == e_rbit);
    assert (u_erx.rsfr == e_rsfr);
    assert (u_erx.rbk  == e_rbk);
    assert (u_erx.rup  == e_rup && u_erx.rdn == e_rdn);
    assert (u_erx.ru0  == e_ru0 && u_erx.ru1 == e_ru1);
    assert (u_erx.rd0  == e_rd0 && u_erx.rd1 == e_rd1);
    assert (u_erx.rdo  == e_rdo);
    assert (e_rtl_anyx == e_anyx);
    if (c_rmnx) assert (u_erx.rmn == e_rmn && u_erx.rmx == e_rmx);
  end

  always @(*) if (f_once) begin
    cover (u_erx.rph == 3'd2 && e_rph == 3'd2);        // a lock, both sides
    cover (u_erx.rbk == 4'd0 && u_erx.rph == 3'd3 && u_erx.oct);
  end

endmodule

`default_nettype wire
