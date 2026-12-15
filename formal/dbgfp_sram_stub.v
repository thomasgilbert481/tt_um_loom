// W-228 (formal only): the IHP SRAM macro as a black box whose read data
// A_DOUT is a free value every cycle. A_DOUT is left undriven here;
// dbgfp_prep.ys exposes it as an input of the everted next-state function.
// Every other macro pin is ignored. Never read by synthesis.
`default_nettype none
module RM_IHPSG13_1P_512x16_c2_bm_bist (
    input  wire        A_CLK,
    input  wire        A_MEN,
    input  wire        A_WEN,
    input  wire        A_REN,
    input  wire [8:0]  A_ADDR,
    input  wire [15:0] A_DIN,
    input  wire        A_DLY,
    output wire [15:0] A_DOUT,
    input  wire [15:0] A_BM,
    input  wire        A_BIST_CLK,
    input  wire        A_BIST_EN,
    input  wire        A_BIST_MEN,
    input  wire        A_BIST_WEN,
    input  wire        A_BIST_REN,
    input  wire [8:0]  A_BIST_ADDR,
    input  wire [15:0] A_BIST_DIN,
    input  wire [15:0] A_BIST_BM
);
  (* keep *) wire [15:0] dbgfp_a_dout;
  assign A_DOUT = dbgfp_a_dout;
endmodule
`default_nettype wire
