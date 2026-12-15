/*
 * loom_pins: the pin index space, input synchronisers and the three global
 * pin registers (PIN_OUT, PIN_OE, OD_MASK).
 * SPDX-License-Identifier: Apache-2.0
 *
 * Index space (docs/ARCHITECTURE.md 3.1, isa/isa.yaml `pins`):
 *    0..7   BIDIR0..7  uio, readable, writable, per-pin OE and open drain
 *    8..11  IN0..3     ui_in[3:0], read only
 *    12     IN4        ui_in[7],   read only
 *    13     ETX_RDY    the Ethernet serializer's RDY (SEMANTICS 6.12.7)
 *    14     ETX_BUSY   the Ethernet serializer's BUSY
 *    15     ERX_RDY    the Ethernet receiver's RRDY (SEMANTICS 6.13.4)
 *    16..21 OUT0..5    uo_out[5:0], write; reads return the driven value
 *    22     ERX_END    the Ethernet receiver's REND (SEMANTICS 6.13.4)
 *    23..31 reserved, read 0
 * Register views: PIN_OUT[7:0] = uio_out, PIN_OUT[13:8] = uo_out[5:0],
 * PIN_OE[7:0] = uio_oe, PIN_IN = {3'b0, IN4, IN3..IN0, BIDIR7..0}.
 *
 * Timing contract:
 *   `pin_in_vec` is combinational from the synchroniser outputs and from
 *   PIN_OUT, so during cycle x it holds exactly what SEMANTICS section 3 says
 *   an instruction in its X stage sees: pads as sampled at edge x-1 and, for
 *   indices 16..21, the PIN_OUT bit visible in cycle x.
 *   The core write port is driven from the W stage; a pin write in a slot
 *   with X cycle x therefore lands on the pad register at edge x+2.
 *   Writes are bit-masked: only the bits whose mask bit is set change.
 *   On a bit written by both the core and the host at the same edge the core
 *   (thread) wins (SEMANTICS 7). Open drain is applied by loom_core before
 *   the write reaches this module.
 *   The staged-write port (lw_*) carries the deadline-latched pin writes
 *   that apply at this edge (SEMANTICS 6.10), open drain already applied.
 *   It sits between the two: an ordinary pin write of a slot in W wins on
 *   every bit it writes, and a staged write wins over the host.
 *   Ethernet serializer (6.12.7, D-036): `etx_rdy` and `etx_busy` are
 *   pin_in(13) and pin_in(14), as visible in cycle x (no synchroniser, like
 *   16..21); PIN_IN does not show them. While `etx_busy`, uo_out[1:0] are
 *   the serializer's {etx_tdn, etx_tdp} instead of PIN_OUT[9:8]: a 2:1 mux
 *   of registers, the last thing before the port and not registered again
 *   (MF-3). PIN_OUT itself, its writes and pin_in(16/17) are unchanged.
 *   Ethernet receiver (6.13.4, D-037): `erx_rdy` and `erx_end` are
 *   pin_in(15) and pin_in(22), as visible in cycle x, no synchroniser.
 *   PIN_IN does not show them.
 */

`default_nettype none

module loom_pins (
    input  wire        clk,
    input  wire        rst_n,

    // Raw pads: {IN4, IN3..IN0, BIDIR7..BIDIR0}
    input  wire [12:0] pad_in,

    // Core (W stage) write port.
    input  wire        cw_valid,
    input  wire [13:0] cw_out_mask,
    input  wire [13:0] cw_out_data,
    input  wire [7:0]  cw_oe_mask,
    input  wire [7:0]  cw_oe_data,
    input  wire        cw_od_we,
    input  wire [7:0]  cw_od,

    // Staged (deadline-latched) write port, bit-masked, open drain applied.
    input  wire [13:0] lw_out_mask,
    input  wire [13:0] lw_out_data,
    input  wire [7:0]  lw_oe_mask,
    input  wire [7:0]  lw_oe_data,

    // Host write port (CTRL space).
    input  wire        h_out_we,
    input  wire [15:0] h_out,
    input  wire        h_oe_we,
    input  wire [7:0]  h_oe,
    input  wire        h_od_we,
    input  wire [7:0]  h_od,

    // Ethernet serializer status and pad pair (registers of loom_etx).
    input  wire        etx_rdy,
    input  wire        etx_busy,
    input  wire        etx_tdp,
    input  wire        etx_tdn,

    // Ethernet receiver status (registers of loom_erx and logic on them).
    input  wire        erx_rdy,
    input  wire        erx_end,

    // Views
    output wire [31:0] pin_in_vec,
    output wire [15:0] pin_in_reg,
    output wire [15:0] pin_out_reg,
    output wire [7:0]  pin_oe_reg,
    output wire [7:0]  od_mask_reg,

    // Pads out
    output wire [7:0]  uio_out,
    output wire [7:0]  uio_oe,
    output wire [5:0]  out_pins
);

  wire [12:0] pad_sync;
  loom_sync #(.WIDTH(13), .RESET_VAL(1'b0)) u_sync (
      .clk(clk), .rst_n(rst_n), .d(pad_in), .q(pad_sync));

  reg [13:0] pin_out;
  reg [7:0]  pin_oe;
  reg [7:0]  od_mask;

  wire [13:0] h_out_mask = {14{h_out_we}};
  wire [13:0] core_out_m = cw_out_mask & {14{cw_valid}};
  wire [7:0]  core_oe_m  = cw_oe_mask  & {8{cw_valid}};

  integer b;
  always @(posedge clk) begin
    if (!rst_n) begin
      pin_out <= 14'd0;
      pin_oe  <= 8'd0;
      od_mask <= 8'd0;
    end else begin
      for (b = 0; b < 14; b = b + 1) begin
        if (core_out_m[b])       pin_out[b] <= cw_out_data[b];
        else if (lw_out_mask[b]) pin_out[b] <= lw_out_data[b];
        else if (h_out_mask[b])  pin_out[b] <= h_out[b];
      end
      for (b = 0; b < 8; b = b + 1) begin
        if (core_oe_m[b])        pin_oe[b] <= cw_oe_data[b];
        else if (lw_oe_mask[b])  pin_oe[b] <= lw_oe_data[b];
        else if (h_oe_we)        pin_oe[b] <= h_oe[b];
      end
      if (cw_valid && cw_od_we) od_mask <= cw_od;
      else if (h_od_we)         od_mask <= h_od;
    end
  end

  assign pin_in_vec  = {9'd0, erx_end, pin_out[13:8], erx_rdy, etx_busy, etx_rdy,
                        pad_sync};
  assign pin_in_reg  = {3'd0, pad_sync};
  assign pin_out_reg = {2'd0, pin_out};
  assign pin_oe_reg  = pin_oe;
  assign od_mask_reg = od_mask;

  // The pads apply OD_MASK (SEMANTICS 3, D-023). A pin write under open drain
  // already stores a 0 and releases through PIN_OE (6.3), but OD_MASK can be
  // set after the bit was driven high, and OEP and the host write PIN_OE with
  // no open-drain qualification, so without this gate an open-drain pin could
  // drive high (BUGS 5, found by the formal property PIN-1). Under OD_MASK a
  // 1 in PIN_OUT means "released", as it does in the 6.3 write rules.
  assign uio_out  = pin_out[7:0] & ~od_mask;
  assign uio_oe   = pin_oe & ~(od_mask & pin_out[7:0]);
  assign out_pins = {pin_out[13:10],
                     etx_busy ? etx_tdn : pin_out[9],
                     etx_busy ? etx_tdp : pin_out[8]};

endmodule
