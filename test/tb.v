`default_nettype none
`timescale 1ns / 1ps

/* This testbench just instantiates the module and makes some convenient wires
   that can be driven / tested by the cocotb test.py.
*/
module tb ();

  // Dump the signals to a FST file. You can view it with gtkwave or surfer.
  // Dumping the whole design (including the instruction memories) roughly
  // triples the run time of the suite, so it is opt-in:
  //     make PLUSARGS=+dump
  initial begin
    if ($test$plusargs("dump")) begin
      $dumpfile("tb.fst");
      $dumpvars(0, tb);
    end
    #1;
  end

  // Wire up the inputs and outputs:
  reg clk;
  reg rst_n;
  reg ena;
  reg [7:0] ui_in;
  wire [7:0] uo_out;
  wire [7:0] uio_out;
  wire [7:0] uio_oe;

  // Tiny Tapeout pad model for the bidirectional pins: a bit the design
  // drives reads back its own value, a bit it releases reads what the
  // testbench drives (uio_drv, which also carries external pull-ups).
  // docs/SEMANTICS.md section 3 requires this loopback.
  reg  [7:0] uio_drv;
  wire [7:0] uio_in = (uio_out & uio_oe) | (uio_drv & ~uio_oe);

  // Replace tt_um_example with your module name:
  tt_um_loom user_project (
      .ui_in  (ui_in),    // Dedicated inputs
      .uo_out (uo_out),   // Dedicated outputs
      .uio_in (uio_in),   // IOs: Input path
      .uio_out(uio_out),  // IOs: Output path
      .uio_oe (uio_oe),   // IOs: Enable path (active high: 0=input, 1=output)
      .ena    (ena),      // enable - goes high when design is selected
      .clk    (clk),      // clock
      .rst_n  (rst_n)     // not reset
  );

`ifdef SDF_FILE
  // Gate level with delays (test/Makefile, SDF=<file>): the post-route SDF of
  // one corner onto the netlist instance.
  initial $sdf_annotate(`SDF_FILE, user_project);
`endif

`ifndef GL_TEST
  // Executing an instruction word that was never written is always a test or
  // firmware bug, but RTL simulation hides it: the decoder's `if`s and `case`s
  // take their default branch on X and the slot does something harmless. The
  // gate-level netlist spreads the X instead (BUGS 4). So stop the RTL run at
  // the first valid slot whose D-stage word has an X or Z bit in it.
  always @(posedge clk)
    if (user_project.u_loom.u_core.vd === 1'b1
        && $isunknown(user_project.u_loom.imem_rdata)) begin
      $display("%t tb: a valid slot is decoding an unwritten IMEM word (%b)",
               $time, user_project.u_loom.imem_rdata);
      $fatal(1, "X instruction executed");
    end
`endif

`ifndef GL_TEST
  // The FLOPS fallback build (D-020): a second, independent tt_um_loom with
  // the 256 x 16 flip-flop instruction memory instead of the SRAM macro, on
  // its own pins (same names with a _flops suffix, same pad model). Only
  // test_flops.py drives it; nothing else toggles clk_flops, so the other
  // tests pay only its compile time. The gate-level netlist is the MACRO
  // build, so this instance exists in RTL simulation only.
  reg        clk_flops;
  reg        rst_n_flops;
  reg        ena_flops;
  reg  [7:0] ui_in_flops;
  reg  [7:0] uio_drv_flops;
  wire [7:0] uo_out_flops;
  wire [7:0] uio_out_flops;
  wire [7:0] uio_oe_flops;
  wire [7:0] uio_in_flops = (uio_out_flops & uio_oe_flops)
                            | (uio_drv_flops & ~uio_oe_flops);

  tt_um_loom #(.IMEM_IMPL("FLOPS"), .IMEM_WORDS(256)) user_project_flops (
      .ui_in  (ui_in_flops),
      .uo_out (uo_out_flops),
      .uio_in (uio_in_flops),
      .uio_out(uio_out_flops),
      .uio_oe (uio_oe_flops),
      .ena    (ena_flops),
      .clk    (clk_flops),
      .rst_n  (rst_n_flops)
  );

  // A standalone Ethernet serializer (SEMANTICS 6.12) for test_etx.py's
  // edge-exact unit tests: cocotb drives its write port directly, so a
  // write can commit at any edge, not only on a thread's 4-clock grid.
  // Nothing else toggles clk_etx. RTL only, like the FLOPS instance.
  reg        clk_etx;
  reg        rst_n_etx;
  reg  [4:0] etx_we;       // {STAT, LAST1, LAST, DATA, CFG}
  reg  [15:0] etx_val;
  wire [9:0] etx_cfg_rd;
  wire [4:0] etx_stat_rd;
  wire       etx_busy, etx_rdy, etx_tdp, etx_tdn;

  loom_etx etx_unit (
      .clk(clk_etx), .rst_n(rst_n_etx),
      .w_cfg_we(etx_we[0]), .w_data_we(etx_we[1]), .w_last_we(etx_we[2]),
      .w_last1_we(etx_we[3]), .w_stat_we(etx_we[4]), .w_val(etx_val),
      .cfg_rd(etx_cfg_rd), .stat_rd(etx_stat_rd),
      .busy(etx_busy), .rdy(etx_rdy), .tdp(etx_tdp), .tdn(etx_tdn)
  );

  // A standalone Ethernet receiver (SEMANTICS 6.13) for test_erx.py, the
  // same way: cocotb drives its pads {ui[7], ui[3], ui[2], ui[1], ui[0]}
  // (erx_pad[4:0]) at quarter-cycle points and its access port at any edge.
  // The rising samples come through a loom_sync as on the chip (PIN_IN).
  reg        clk_erx;
  reg        rst_n_erx;
  reg  [4:0] erx_pad;      // {IN4, IN3, IN2, IN1, IN0}
  reg  [2:0] erx_we;       // {pop, STAT, CTRL}
  reg  [15:0] erx_val;
  wire [4:0] erx_sync;
  wire [4:0] erx_ctrl_rd;
  wire [10:0] erx_stat_rd;
  wire [15:0] erx_data_rd;
  wire       erx_nempty, erx_rrdy, erx_rend;

  loom_sync #(.WIDTH(5), .RESET_VAL(1'b0)) erx_sync_u (
      .clk(clk_erx), .rst_n(rst_n_erx), .d(erx_pad), .q(erx_sync));
  loom_erx erx_unit (
      .clk(clk_erx), .rst_n(rst_n_erx),
      .pad_rxd({erx_pad[4], erx_pad[3], erx_pad[2], erx_pad[0]}),
      .sync_in(erx_sync),
      .w_ctrl_we(erx_we[0]), .w_stat_we(erx_we[1]), .w_pop(erx_we[2]),
      .w_val(erx_val),
      .ctrl_rd(erx_ctrl_rd), .stat_rd(erx_stat_rd), .data_rd(erx_data_rd),
      .nempty(erx_nempty), .rrdy(erx_rrdy), .rend(erx_rend)
  );

  // The same unwritten-word check for the FLOPS build.
  always @(posedge clk_flops)
    if (user_project_flops.u_loom.u_core.vd === 1'b1
        && $isunknown(user_project_flops.u_loom.imem_rdata)) begin
      $display("%t tb: a valid slot is decoding an unwritten IMEM word (%b) [FLOPS]",
               $time, user_project_flops.u_loom.imem_rdata);
      $fatal(1, "X instruction executed");
    end
`endif

endmodule
