# Decision log

Append-only. One entry per decision that changes the architecture, the ISA, the
verification plan, or the schedule. Newest at the bottom. Format: id, date,
who, decision, why, alternatives rejected, consequences.

## D-001 2026-09-15 Fable: barrel-threaded single pipeline, 4 threads

Decision: four hardware threads round-robin on one 4-stage pipeline, one
instruction per thread per 4 clocks, no hazards, no forwarding.
Why: four independent protocol engines for roughly 1.3x the area of one core;
timing determinism by construction; trivially formalisable scheduler.
Rejected: four PIO-style state machines with a shared flop instruction memory
(read-port muxes scale badly beyond 32 entries); one fast single-threaded core
(only one protocol at a time, and interrupt-free multiplexing is fragile);
8 threads (register file doubles, per-thread rate halves to 6.25 MIPS which is
too slow for USB low-speed framing).
Consequences: per-thread instruction rate is 12.5 MIPS at 50 MHz; anything
faster than about 2 Mbit/s per thread needs the bit engine.

## D-002 2026-09-15 Fable: 16-bit datapath, 16-bit instructions, 8 registers

Why: protocol data is bytes and short words; 16-bit instructions halve memory,
the dominant area item; 8 registers x 3-bit fields fit three-operand ALU ops.
Rejected: 32-bit instructions (memory cost), 4 registers (too few for framing
code with counters, data, masks, temporaries).

## D-003 2026-09-15 Fable: deadline-based timing (`WAITD`) with fractional ticks

Why: jitter-free periodic scheduling regardless of code path; removes PIO's
balanced-path burden; timed waits with timeout fall out of the same register.
Rejected: per-instruction delay field (costs 3 to 5 bits in every instruction;
kept `DLY` as an instruction instead); cycle counting by hand.

## D-004 2026-09-15 Fable: SPI slave host port on fixed pins, single clock domain

Why: every host (RP2040 on the TT board, Pico, FTDI, Raspberry Pi) has SPI;
sampling SCK keeps one clock domain, which simplifies STA and formal.
Rejected: UART host port (slower, framing ambiguity for binary data); parallel
bus (eats too many pins); SCK as a real clock (CDC everywhere).
Consequences: SCK <= clk/8; five pads reserved for the host.

## D-005 2026-09-15 Fable: instruction memory behind a wrapper with three options

Decision: `loom_imem.v` with MACRO / FLOPS-256 / FLOPS-128 options, decided at
the M2 gate from real hardening numbers.
Why: whether an SRAM macro exists for `ihp-sg13cmos5l` is unknown today; the
core must not depend on the answer.

## D-006 2026-09-15 Fable: per-thread bit engine with CRC-16, encoders, stuffing

Why: USB and CAN need NRZI/stuffing/CRC at bit rate; Manchester at 10 Mbit
needs an autonomous shifter; a 16-bit programmable CRC covers every target
except Ethernet FCS.
Rejected: shared single bit engine (threads would contend); CRC-32 per thread
(area); doing stuffing in firmware (too slow for USB at one slot per 8 bits).

## D-007 2026-09-15 Fable: `isa/isa.yaml` is the single source of truth

Decision: decoder constants, assembler tables, golden-model tables, ISA docs and
decode-completeness formal properties are generated from one file; CI fails on
stale generated files.
Why: the biggest AI-assisted design risk is silent drift between spec, model,
RTL and tests. Generation makes the drift impossible for the encoding layer.

## D-008 2026-09-15 Fable: verification layers L0..L8 with IDs, bug ledger, mutation testing

Why: reviewers should be able to see what each claim was checked by and what
the suite would miss. Mutation score is the honesty check on the testbench.

## D-009 2026-09-15 Fable: Verilog-2005 subset, cocotb, SymbiYosys, no Hardcaml

Why: Thomas's existing flow (TT template, cocotb, OSS CAD Suite in WSL,
iic-osic-tools Docker), the TT LibreLane linter, and Opus reliability all favour
plain Verilog. Hardcaml is acknowledged in the README as Jane Street's tool of
choice, and the generated-ISA approach gets some of the same benefit (one
description, many artefacts) without an OCaml toolchain on Windows.
Rejected: Amaranth (adds a generator layer to debug on top of the TT flow),
SystemVerilog features beyond what Yosys parses natively.

## D-010 2026-09-15 Fable: schedule anchored to the semester

Decision: RTL complete by 2026-11-30, feature freeze 2026-12-01, docs in
December, submit by 2027-01-11.
Why: ECE 464/564 final project and finals land in late November and Dec 3.

## D-011 2026-09-15 Fable: design to 6x4 tiles, not 8x4

Decision: `info.yaml` says `6x4`; the area budget in ARCHITECTURE section 13 is
written for 1289.28 x 710.64 um.
Why: the cmos5l flow's `tile_sizes.yaml` has no `8x4` entry and `project_info.py`
rejects unknown sizes; the blog post as fetched on 2026-09-15 says 6x4 is the
current maximum and 8x4 is being worked on. The copy Thomas pasted on
2026-09-14 said 8x4, so the page was edited after the announcement.
Rejected: waiting for 8x4 (blocks CI), designing for 8x4 and hoping (a design
that only fits in a size that may never exist).
Consequences: about 25 percent less area than first assumed; the SRAM macro
path matters more; upgrading to 8x4 later is a one-line change plus a re-budget.
Source: `docs/tt_cmos5l_facts.md` sections 2 and 6.

## D-012 2026-09-15 Fable: host SPI on ui_in[4] CS_n, ui_in[5] SCK, ui_in[6] MOSI, uo_out[7] MISO

Decision: moved from the v0.1 assignment (ui_in[7] SCK, ui_in[6] MOSI,
ui_in[5] CS_n). IN4 becomes ui_in[7] (pin index 12 unchanged).
Why: on the Tiny Tapeout demo board those pads are RP2040 GP17, GP18, GP19 and
GP16, which is exactly the SPI0 CSn/SCK/TX/RX function set, so the demo board
can drive Loom with the hardware SPI peripheral instead of PIO or bit-banging.
Costs nothing in the design.
Consequences: the v3 demo board (RP2350B) has a different map and uses PIO or
bit-bang; `PIN_IN` bit 12 comes from ui_in[7]. The M0 RTL is unaffected.
Source: `docs/tt_cmos5l_facts.md` section 5.

## D-013 2026-09-15 Thomas: solo entry, no teammates

Decision: Thomas works alone with the AI split (Fable directs, Opus implements).
Why: his call. Jane Street recommends teams, so the plan compensates: small
milestones that end green, scope cut at reviews rather than late, every
stretch protocol optional, USB low-speed the only stretch with a fixed slot.
Consequences: bench work and FPGA time are the scarce resource; the M2 gate
and the M4 freeze are hard dates, not aspirations.

## D-014 2026-09-15 Fable: SRAM macro path stays preferred, gated on precheck

Decision: after a Tiny Tapeout Discord reply reporting a community cmos5l
SRAM macro working with a macro-matched PDN, the macro remains the preferred
instruction memory, but the M2 gate now requires a hardening run that also
clears the TT precheck, which macros currently fail.
Why: the technique is credible and the organisers mention SRAM, so the
issues are likely to be resolved; but "likely" is not a submission. The
flop fallback stays live until a macro build passes precheck.
Source: `docs/tt_cmos5l_facts.md` section 9 (unverified community report).

## D-015 2026-09-17 Fable: SRAM trial pulled forward as M0.5 on branch `sram-smoke`

Decision: a standalone 512x16 macro smoke test runs through the TT flow by
2026-09-28, a month before the M2 gate. On that branch only, `src/config.json`
may gain the macro keys (`MACROS`, `PDN_MACRO_CONNECTIONS`, `PDN_CFG`,
`MAGIC_EXT_ABSTRACT_CELLS`, `ERROR_ON_MAGIC_DRC`, PDN pitch), which the
CLAUDE.md rule otherwise forbids.
Why: Matt Venn (Tiny Tapeout) said on 2026-09-16 that TT should handle
macros, that SG13G2 still has precheck DRC issues, and that CMOS5L is untried.
The open risk is the precheck, fixes on TT's side take calendar time, and only
a real failing run gives them something to fix.
Rejected: waiting for the M2 gate (leaves TT about ten weeks less), waiting
for Ken's config (may never be public).
Consequences: two sessions of effort in September; the wrapper written for the
smoke test becomes the MACRO backend of `loom_imem.v`; `main` stays on the
untouched template config until the M2 decision.

## D-016 2026-09-17 Fable: deadline-latched pin writes at M2

Finding (golden model, independent of the RTL): a thread acts only every 4
clocks, so a firmware-driven edge lands 0 to 3 clocks after its `WAITD`
deadline. There is no drift, and the edges are exactly periodic when
`k * period` is a multiple of 4 clocks, but at a 434-clock tick UART bit edges
alternate 432 and 436 clocks. The v0.1 documents claimed "zero jitter"; that
was wrong and has been corrected in SEMANTICS section 2 and ARCHITECTURE
section 6.
Decision: at M2, bit 0 of `SETP` (today a don't-care) becomes `D`. `SETP pin,
v, D` stages one pin write per thread (valid, pin, value); the hardware applies
it on the exact clock at which `NOW` becomes the deadline set by the thread's
next `WAITD` (immediately, if that deadline is already past when the `WAITD`
is first issued). `SETP TX, v, D` followed by `WAITD 1` then gives clock-exact
edges for any tick period, fractional ones included. Cost: about 7 flops and
one 16-bit equality per thread.
Rejected: making every pin write clock-exact (would need per-clock thread
execution, which is what the barrel pipeline trades away); a deferred `OUT`
group (32 more flops per thread; the bit engine covers multi-pin exactness).
Until M2: firmware that wants exact edges picks a tick period that is a
multiple of 4 clocks (432 or 436 for 115200 baud at 50 MHz, both within 0.5
percent).

## D-017 2026-09-17 Fable: default reset vectors are t * IMEM_WORDS / 4

Finding (golden model): `t * 0x100` masked to the memory size puts all four
threads at address 0 in the 256-word flop build.
Decision: `RESET_PC[t]` resets to `t * (IMEM_WORDS / 4)`. The assembler's
`.thread N` default origin follows the same rule through an `--imem-words`
option (default 1024, so existing programs are unchanged).

## D-018 2026-09-18 Opus 5: hardening runs only when the hardware changes

Finding: the first hardening of the real M1 core took 4 h 39 min, and the TT
precheck on it another 3 h 27 min, because the 6x4 block is 79 percent full
and detailed routing has only Metal1 to Metal4. Every push to any branch
started that eight-hour pipeline, including documentation and Python-only
commits.
Decision: `.github/workflows/gds.yaml` gains a `paths` filter (`src/**`,
`info.yaml`, `macro/**`, the workflow itself; `test/**` was in the first
version and was dropped the same day, because a test-only commit re-ran the
whole hardening of an unchanged design) and a `concurrency`
group that cancels a superseded run on the same branch. The jobs themselves are
the unchanged Tiny Tapeout template. This is the one sanctioned edit to that
file; `CLAUDE.md` says so.
Consequence: a commit that touches none of those paths has no GDS of its own.
Before submission, run the `gds` workflow manually (`workflow_dispatch`) on the
exact commit being submitted.

## D-019 2026-09-18 Opus 5: M1 critical path is the W-stage thread decode

Finding (post-route STA of CI run 35272974272): at the typical corner the
worst setup path is 17.8 ns of a 20 ns clock (+1.45 ns slack); at the slow
corner (1.08 V, 125 C) it fails by 9.9 ns on 1,084 endpoints. The worst path
starts at the W-stage thread register (`tr_thread`), is decoded through
NAND/NOR levels into per-thread write enables, and fans out to every piece of
per-thread state before a MUX4 into the destination flop. Several weak `_1`
gates on it drive large loads (one NOR3 alone takes 3.65 ns).
Decision (M2, after co-simulation lands so the two edits do not collide):
replace the decode with a one-hot ring counter for the W stage, which needs
no decode because the slot order is fixed, and replicate it per consumer
(register file, timers, PC/flags, pins) so no single net fans out to all
per-thread state. Target: +4 ns slack at the typical corner and a slow-corner
failure under 3 ns before M2 features are added. Re-measure after the change;
the flop instruction memory's 256:1 read mux is the next suspect.

## D-020 2026-09-18 Opus 5: instruction memory is the 512x16 SRAM macro (early M2 gate)

Evidence: the smoke test on branch `sram-smoke` (commit 565673f, Actions run
35377845679) takes `RM_IHPSG13_1P_512x16_c2_bm_bist` through the whole Tiny
Tapeout cmos5l pipeline: hardening, all nine precheck checks (the KLayout
SG13CMOS5L deck over the full macro hierarchy reports 0 violations), gate-level
test and viewer. Timing at 20 ns is clean at every corner. The recipe and its
two non-default pieces are in `docs/tt_cmos5l_facts.md` section 11: a power
script that releases the macro only while pdngen builds full-height stripes
through its power columns, and `ERROR_ON_ILLEGAL_OVERLAPS false` for five
Magic overlaps where those stripes cross a LEF obstruction that has no metal
behind it in the GDS.
Decision: the core's instruction memory becomes the macro (512 words, twice
the M1 flops, 45K um2 instead of about 350K um2 of flops and read mux), taken
through the existing `loom_imem` interface, as soon as the M2 RTL work frees
`src/`. The 256x16 latch array (ARCHITECTURE 12, option 3) stays as the
fallback behind the same interface, not built unless needed.
Why now rather than on 2026-10-26: the precheck risk the gate was waiting on
is retired, and every other M2 decision (area, timing, CI time) depends on
the memory.
Open conditions, tracked in PLAN: Tiny Tapeout's view of the waiver and the
power-script wrapper (question in the Discord thread), Jane Street's answer on
macros (email of 2026-09-17), and one 6x4 hardening of the real core with the
macro, placed on the stripe grid (macro x = 12 + 67.44k um, pin edge facing
free rows). If Tiny Tapeout rejects the waiver, the fallback is the latch array.
Condition met 2026-09-28: the organisers answered the email of 2026-09-17 (a
follow-up went out on 2026-09-27): a design with the IHP SRAM macro can go on
the shuttle, and Tiny Tapeout is preparing a reference template for macros
on CMOS5L. The 6x4 hardening condition was met on 2026-09-19 and every
hardening since has passed precheck with the macro. What stays open is only
a comparison: when that reference template is public, check its placement
and PDN recipe against D-021's.

## D-021 2026-09-18 Opus 5: the core's hardening config takes the macro recipe (under D-020)

Decision: `src/config.json` of the real core (branch `macro-core`, for `main`)
gains the `sram-smoke` recipe (`docs/tt_cmos5l_facts.md` section 11), adapted
to the 6x4 block:
- `MACROS`: `RM_IHPSG13_1P_512x16_c2_bm_bist`, instance named by its flattened
  path `u_loom.u_imem.g_macro.u_macro.sram` (tt_um_loom, loom_top, loom_imem,
  its `g_macro` generate block, loom_imem_macro; checked with Yosys reading the
  sources as LibreLane does), orientation FS at (12, 40), libs keyed
  `*_typ_*`, `*_fast_*`, `*_slow_*`, the port blackbox as `nl`, the CDL as
  `spice`.
- `PDN_MACRO_CONNECTIONS` on the same path (`VDD!` and `VDDARRAY!` to VPWR,
  `VSS!` to VGND); `PDN_CFG` = `src/pdn_cfg.tcl`, the pdngen wrapper,
  unchanged from the smoke test.
- `MAGIC_MACRO_STD_CELL_SOURCE` PDK, `ERROR_ON_MAGIC_DRC` false,
  `ERROR_ON_ILLEGAL_OVERLAPS` false, `MAGIC_EXT_ABSTRACT_CELLS`
  `["RM_IHPSG13_.*"]`.
- Stripe grid: `FP_PDN_VPITCH` 50 -> 67.44, new `FP_PDN_VSPACING` 3.52 and
  `FP_PDN_VOFFSET` 26.36; `FP_PDN_VWIDTH` stays 2.1.
- `DRT_OPT_ITERS` is not carried over (the smoke test's cap of 12 was for a
  tiny design); every other key is the template's, unchanged.

Why: D-020 puts the macro in the core, and the CLAUDE.md rule on this file
allows only `CLOCK_PERIOD` and `PL_TARGET_DENSITY_PCT` without a decision
(D-015 covered `sram-smoke` only). The placement repeats the smoke test's
geometry relative to the core origin: the 6x4 floorplan
(`tt_block_6x4_pgvdd.def` on tt-support-tools `ihp-sg13cmos5l`: 186 rows of
2674 sites from (2.88, 3.78), die 1289.28 x 710.64) has the same core origin
as the 2x2, so the POWER stripes at 29.24 + 67.44 n (19 pairs across the core)
put four stripes per supply through the macro's same-net power columns exactly
as in CI run 35377845679, and the FS pin edge (y 231.34) faces 123 free rows.
The arithmetic is in the comments of `src/config.json`.
Rejected: another k in x = 12 + 67.44 k (valid for the stripes, but k = 0
keeps the whole right side and the top 475 um free and is the verified
geometry); y = 10 (would only move the 6 short rows under the macro to above
it, a negligible gain, on an untested placement).
Consequences: these keys now fall under the same rule as the rest of the file
(change only with a DECISIONS entry); the CLAUDE.md sentence on
`src/config.json` should say so. The illegal-overlap waiver would hide a new
overlap, so each hardening's `magic__illegal_overlap__count` must stay at the
smoke test's 5. The pitch goes from 50 to 67.44 um for the whole block (about
a quarter fewer stripes; IR drop is not checked by the flow). The macro's
A_DOUT clock-to-output (3.73 ns typical, 6.25 ns at the slow corner, against
roughly 0.5 ns for the M1 flop) now starts the D-stage paths; the first 6x4
hardening with the macro shows whether that matters at 20 ns.
Outcome (2026-09-19, run 35419160398): it does not; the worst path the macro
launches has +2.07 ns at the slow corner. The overlap count read 10, and the
rule is restated: what must not change is the set of crossings, not the
count. All 10 are the four POWER stripes crossing the macro's `obsm4` band at
y 186.1-192.3 um (x 28.2, 95.6, 163.1, 230.5 um, the 67.44 pitch), each
reported as two boxes split at y 190.95, the same crossings the smoke test
waived (facts 12). A hardening whose Magic feedback shows any other box
needs a look before the waiver covers it.

## D-022 2026-09-19 Opus 5: the deadline-latch fire logic picks among finished differences

Decision: `loom_timer` computes `lat_fire` (SEMANTICS 6.10 rules 1 and 2)
from three 16-bit differences per thread, `NOW - cm_td`, `NOW - h_wdata` and
`NOW - TD`, each straight from registers, and uses the TD write strobes
(commit, then host) and `tick` only as the selects of a final 1-bit mux. The
old code muxed TD' first (commit value, host value or TD) and subtracted
once.
Why: 22 of the 23 slow-corner setup violations of the first macro hardening
(worst -2.07 ns) start at `h_dbg_thread` and end at the pin registers: the
host write strobe `h_mine` (a thread-number compare) fanned out through
`buf_1` buffers with slews up to 1.85 ns into the 16-bit TD' mux, then the
subtract, the 15-bit AND and the staged pin write. Now the decode and `tick`
(itself a 25-bit compare) arrive at the last mux, in parallel with the
subtractors.
Evidence: Yosys `equiv_make`/`equiv_simple`/`equiv_induct` proves the new
module equivalent to the old one (964 `$equiv` cells, `lat_fire` included,
0 unproven); the RTL suite and co-simulation are unchanged.
Rejected: registering the host write strobes (moves the host TD write by a
clock, which HOST_PROTOCOL's E+4 rule fixes); leaving it to the flow's
resizer (it did not fix it, and the typical corner already passes, so the
flow has no reason to try).
Consequences: eight more 16-bit subtractors: Yosys generic synthesis of the
merged tree goes from 19,493 to 19,921 cells (+2.2 per cent), flops
unchanged at 3,028, longest path 62 -> 60 generic cells. Behaviour is
unchanged, so SEMANTICS, the model and the tests are untouched. The next
hardening shows what it buys at the slow corner.

**Outcome 2026-09-20: reverted, on routing cost.** The hardening of a33c403
(run 35470401774) never reached a slow-corner number: GitHub cancelled the
job at its six-hour limit, inside detailed routing. Against the same design
without D-022 (run 35419160398) the two per cent more cells tripled the
global router's congestion: Metal3 overflow 1,768 -> 5,776, total 1,804 ->
5,883, Metal4 usage 29.8 -> 35.0 per cent, and detailed routing went from
3 h 03 min (a 3 h 53 min gds job) to 5 h 15 min for the first pass alone,
with the antenna-repair pass still to run when the job died. Twelve 16-bit
subtractors per block, each tapping the shared `cm_td` and `h_wdata` buses,
is a lot of wire in one corner of the floorplan.
Tiny Tapeout re-runs this flow on submission, so a design that does not
harden inside six hours is a submission risk. The slow corner is not a
sign-off corner in this flow (`TIMING_VIOLATION_CORNERS` is `*typ*`) and the
typical corner passes with +6.21 ns, so the trade went the other way:
`src/loom_timer.v` is back to the one-subtraction version and the design is
back to the shape that hardened in 3 h 53 min.
If slow-corner closure is ever wanted, the cheaper shape to try first is two
subtractors per thread rather than three (`NOW - TD` for rule 1, and
`NOW - (w_cm ? cm_td : h_wdata)` for rule 2, so the host thread compare and
its fanout still stay out of the wide path and only a 2:1 mux driven by the
W-stage ring goes in front of the subtractor), together with cell padding or
a lower `PL_TARGET_DENSITY_PCT`, and one hardening to measure each step.

## D-023 2026-09-19 Opus 5: the pads apply OD_MASK, so an open-drain pin never drives high

Decision: `loom_pins` drives `uio_out = PIN_OUT[7:0] & ~OD_MASK` and
`uio_oe = PIN_OE & ~(OD_MASK & PIN_OUT[7:0])`. A BIDIR pin in open-drain mode
pulls low when its `PIN_OUT` bit is 0 and its `PIN_OE` bit is 1, and is
released otherwise. SEMANTICS 3 states the rule, the golden model applies it
in the same place, and the register views still read back what was written.
Why: the formal property PIN-1 ("an open-drain BIDIR pin never drives high",
VERIFICATION.md L4) was false (BUGS 5, formal finding F-2). SEMANTICS 6.3
makes every *pin write* open-drain-safe, but `OEP` and the host's `PIN_OE`
write carry no open-drain qualification and `OD_MASK` can be set after a pin
was driven high, so three ordinary slots (`SETP pin, 1`; `CSRW OD_MASK`;
`OEP pin, 1`) leave an open-drain pin driving high. On a shared bus that is
an electrical fault, not a firmware inconvenience: this chip exists to
bit-bang I2C and similar buses, and `firmware/i2c_master.loom` drives SDA and
SCL open drain.
Rejected: clearing `PIN_OUT` on the bits a write to `OD_MASK` turns on (a
later `CSRW PIN_OUT` sets them again, so the guarantee would still depend on
the order); leaving the silicon and weakening the property (the property is
the one a user of the chip needs).
Consequences: sixteen gates on a non-critical path. Firmware that switches a
pin into open-drain mode no longer has to clear `PIN_OUT` first. PIN-1,
PIN-1CORE and PIN-1R are ordinary proofs in `formal/pins.sby` now, and the
property that the pads are the plain register views (which they were) is
replaced by the gated rule. A hardening after this change should show the
same area to within a few cells.

## D-024 2026-09-21 Thomas: M2 drops its FPGA half; verification rests on simulation, gate level, formal and mutation

Decision: the FPGA prototype leaves M2's exit criterion and the plan. There is
no FPGA build of the full design before the submission, and L6 (FPGA and
bench) is out of scope until the Tiny Tapeout silicon arrives, which is after
the 2027-01-18 deadline.
Why: the full design does not fit the board on hand. Synthesis for the
iCEBreaker's iCE40UP5K needs 7,732 LUT4 against 5,280 (`fpga/icebreaker/`),
and no build knob or small trim closes the gap. A board that fits exists (an
ECP5-25F uses 32 per cent of its LUTs and closes at 47 MHz; the iCESugar-Pro
costs about $60 and ships from China, the ULX3S does not ship before December),
but it would buy a bench demonstration, not a check the project lacks: the
same RTL is already exercised by lockstep co-simulation against an
independent golden model, by 71 gate-level tests on the hardened netlist, by
18 formal properties, and by a mutation pass that kills 99.7 per cent of the
non-equivalent mutants.
Rejected: buying the ECP5 board (cost and a delivery that would push the
milestone for a demonstration); an FPGA-only reduced build, such as two
threads, which is an RTL change that stops the FPGA running the silicon's
design.
Consequences: M2 is complete. The write-up says plainly that nothing has run
on hardware before silicon and names the checks that stand in for a bench.
`fpga/icebreaker/` stays as the measured attempt and the pin-map template if a
board is bought later; the L6 check IDs stay in VERIFICATION.md, marked not
done, so the report lists them as open rather than dropping them silently.
The silicon, when it arrives, is the first hardware test: the bench scripts
L6 describes become the chip's bring-up plan.

## D-025 2026-09-22 Fable: every hardware change is gated by routing time, one change per hardening

Decision: an RTL change is accepted only if the hardening after it finishes
detailed routing in under 4 hours; the global-routing report's Metal3
overflow is the early warning, and a value above about 4,000 marks a change
that will not make it. One hardware change per hardening. Before a further
change is stacked on the design (slice C of D-026), the baseline must show
Metal3 overflow under 3,500 and detailed routing under 3 h 45 min. One
session is spent finding out whether LibreLane runs locally (the Docker image
in `CLAUDE.md`, the pinned PDK) to the end of global routing; if it does,
that run is the pre-check for every slice.
Why: GitHub kills a job at six hours and Tiny Tapeout re-runs the flow at
submission (`docs/AREA.md`, "Routing time is the binding constraint"). The
three measured points (Metal3 overflow 1,768, 3,169 and 5,776 against
routing of 3 h 03 min, 3 h 37 min and more than 5 h 15 min) with 50 to 70
minutes of non-routing work per job and about half an hour of placement
variance leave one to two hours of margin, so a change is judged by what it
does to routing, not to cell count.
Rejected: judging by cell count (D-022 was +2.2 per cent of cells and tripled
the overflow); raising `PL_TARGET_DENSITY_PCT` or adding cell padding ahead
of a need (each is a `src/config.json` change and its own six-hour reading).
Consequences: M3 is built as slices, each hardened alone (PLAN M3). Wide
buses tapped by per-thread logic are the pattern to avoid; narrow per-thread
control state and shared X-stage logic are the pattern to use. The final
`gds` run on the freeze commit is the last gate (D-030).

## D-026 2026-09-22 Fable: the bit engine is built as encoders and stuffing in manual mode first; auto mode, if built, acts in the thread's slot

Decision: the M3 bit-engine work is two slices. Slice A, built first: NRZI
and Manchester encoding on `SHO` and decoding on `SHI`, USB and CAN
stuffing and destuffing with the pending-stuff rule of ARCHITECTURE 8.1, the
stuffing-violation T flag, and a differential output bit (one `SHO` drives
`BE_PINS.out` and the next pin index complementary, through the group-write
path) for USB D+/D-. One copy of the logic in the X stage next to the
shifter and CRC, selected by `xsel`; per thread only the narrow state the
encoder needs. Manchester in manual mode is two `SHO` per bit with the engine
tracking the half-bit phase. Slice C, optional and last: auto mode in which
the engine acts in the thread's own slot when `MODE` and `TICK_SEEN` are set,
as an implicit `SHO`/`SHI` alongside the slot's instruction through the same
X-stage logic; the transmit edge goes through the thread's deadline latch
with the next tick edge as a third fire condition; the receive sample is the
slot's X-cycle read; `AUTOPULL`/`AUTOPUSH` use the thread's own FIFO port.
The PHASE field (BE_CFG 12:10) is dropped; its bits hold the differential
bit. Slice C is built only under D-025's stacking condition, before the
D-030 freeze, and if Thomas wants it.
Why: USB low-speed at 1.5 Mbit/s is eight slots per bit and the manual loop
is three, so the protocols the stretch list names need the encoder and the
stuffer, not an engine that runs by itself; without hardware NRZI and
stuffing the per-bit firmware is nine or ten slots. An autonomous per-thread
engine is four copies of the X-stage datapath, a third writer on every SR,
CNT and CRC flop and a second requester on every FIFO port: the wiring
pattern D-025 forbids, and it would falsify SCHED-2 as proved. The
slot-injected shape keeps every proved property and costs control bits.
Rejected: auto mode as specified in ARCHITECTURE 8 (per-thread autonomous
engines); a half-period tick for Manchester's mid-bit edge (a 24-bit compare
per thread, the wide pattern again).
Consequences: one engine action per slot, so 12.5 Mbit/s NRZ and about
6 Mbit/s Manchester at 50 MHz at most; 10 Mbit Manchester is not reachable
(D-029). SEMANTICS 6.9 gets the slice A text before any RTL, ARCHITECTURE 8
and 8.1 are updated, and `BE_CFG.MODE` reads 0 until slice C exists, as the
CAPS convention already provides.

Implemented, slice A, 2026-09-22 (Fable as director): the cycle-exact text is
SEMANTICS 6.9.1; the golden model and the RTL were written from it the same
evening by two agents in separate worktrees, neither allowed to open the
other's code (`docs/spec-questions/loomsim-m3a.md`, eight questions, and
`rtl-m3a.md`, nine; the readings agree everywhere they overlap and the
architect's rulings are appended to each). Slice A reports as `CAPS[9]`
(added at integration so the co-simulation harness builds the model from
CAPS as before) and `VERSION` 3. Model: 67 new tests; RTL: 8 new pin-level
tests with a Python transcription of 6.9.1 as the reference; the whole
suite is green (121 cocotb, 1,451 tool tests) and the co-simulation, whose
generator now drives ENC, STUFF and DIFF, finds no divergence between the
two implementations. Generic synthesis +686 cells (+3.6 per cent) and +61
flops, longest path unchanged (`docs/AREA.md`); the hardening after run
35779039938 is the D-025 reading, and slice A stays only if it routes
inside four hours.

Outcome 2026-09-23 (run 35812463112 on 8c487cc, `docs/AREA.md`): every
job passed; detailed routing 3 h 27 min, Metal3 overflow 2,924, gds 4 h 36
min, typ +4.80 ns, slow -4.04 ns, gate-level tests including the slice A
ones. Under D-025 slice A stays, and its baseline (under 3,500 overflow and
3 h 45 min of routing) lets slice B stack on it.

## D-027 2026-09-22 Fable: data memory is the instruction memory, reached by LD/ST through the thread's own fetch cycle

Decision: `LD` and `ST` are built as two-slot instructions on the 512-word
instruction memory. The first slot computes `ra + imm5` in X, holds PC, and
at its W edge loads one shared holding register (valid, write, 9-bit
address, 16-bit data); the thread's next F cycle, which is the cycle after
its W edge, presents that address (and write) to the memory instead of PC;
the D cycle receives the word; the second slot writes `rd` for `LD` and
advances PC. `isa.yaml` moves them from `one_slot` to a two-slot timing
class, the assembler's deadline checker counts two, and the assembler gains a
data directive. Data lives in instruction words a program does not use; the
host loads and dumps it through the IMEM space it already has.
Why: the device-emulation claim in ARCHITECTURE's differentiator table needs
memory a register-backed variant cannot supply (a 24C02 is 256 bytes), and
the two obvious implementations are out: a second macro repeats the PDN and
precheck risk of D-020 and a flop array is thousands of cells of the wiring
D-025 forbids. Because a thread's F cycle immediately follows its own W edge,
one holding register serves all four threads, no other thread's slot is
used, and SCHED-1, SCHED-2 and the host's halted-only IMEM rule hold
unchanged.
Rejected: a second SRAM macro; a flop or latch array; register-backed
16-byte emulation (too small to demonstrate anything).
Consequences: SEMANTICS 6.11 is written before the RTL; the cost is one
holding register, a wider mux at the macro port and one more source in the
register write mux, at the macro's pin edge, so its hardening is read under
D-025. OPEN-3 is resolved; OPEN-2 (FIFO depth) stays at 4; OPEN-4 (boot ROM)
and OPEN-5 (group-match wait, CRC-32) are closed as not built.

Amended 2026-09-22 at the model's spec question (`loomsim-m3b.md` item 1):
the held address and store word are **per thread** (26 flops each, 104 in
all, a 4:1 select of 26 bits at the port), not one shared register, and the
access is made in the F cycle of the thread's next **valid** slot. A shared
register is sound only while the access is consumed the cycle after it is
loaded, which is true of a running thread and false of one the host steps
through the first slot, and SEMANTICS 7 promises that stepping is
observably identical to running. For a running thread nothing changes: the
next valid slot starts at x+2. Also ruled with it: `tr_done` is 0 for the
first slot; the completion slot is a valid slot for `STEPS`, `TICK_SEEN` and
`PREV_PINS`; a debug write of 0x28 sets the three bits only; `CTRL.RESET`
and a debug PC write clear `MEM_PEND` only; HOST_PROTOCOL's space 2 is
reserved (the earlier dual-ported DMEM text predates this decision);
`VERSION` reads 4 whenever slice B is built.

Implemented, slice B, 2026-09-22 (Fable as director): golden model and RTL
from SEMANTICS 6.11 by two agents that never saw each other's code
(`docs/spec-questions/loomsim-m3b.md`, ten questions; `rtl-m3b.md`, nine),
the model's first question settled the held-access design above before the
RTL was finished. `CAPS[5]`, `VERSION` 4, debug 0x28. Model: 47 new tests;
RTL: 14 new pin-level tests, one of them a thread stepped across an access
while another streams `LD`/`ST`. The co-simulation generator gives every
running thread a data window of 8 words at the top of its region and emits
`LD`/`ST` into it, so the two implementations of 6.11 meet on random
programs from the first seed. Generic synthesis +593 cells and +136 flops in
`loom_core`, longest path unchanged (`docs/AREA.md`). Its hardening follows
slice A's; slice B stays only if it routes inside four hours (D-025).

Outcome 2026-09-23 (run 35871222851 on 54ebaa1, `docs/AREA.md`): every job
passed; detailed routing 3 h 29 min, Metal3 overflow 2,252 (below slice A's
2,924, which says as much about placement variance as about slice B), gds
4 h 38 min, typ +3.56 ns, slow -6.08 ns on 93 endpoints, utilisation 54.7 per
cent. Under D-025 slice B stays. It also meets the bar PLAN set for slice C
(Metal3 overflow under 3,500 and routing under 3 h 45 min), so slice C is
open to decide on 2026-11-01 on the merits and on Thomas's interest, not
ruled out by the budget. The formal job on the same commit failed, and that
was the properties, not the design: ISA-2A/2C and WAIT-1A still took
`!bad_op` to mean "an instruction is in X", which slice B's completion slot
(a data word that decodes to nothing) made false; fixed by qualifying them
with `w_mem_done` and `dec_ok` (`formal/README.md`).

## D-028 2026-09-22 Fable: the host's TD write leaves rule 2 of the deadline latch

Decision (proposed to Thomas at the M2 review; Thomas delegated the call the
same day, "proceed based off your best judgement"): SEMANTICS 6.10 rule 2 becomes
"TD is written at e by the thread (a `WAITD` first issue, `SETD` or
`CSRW TD`) and `reached(NOW', TD')` holds". A host debug write to `TD` still
writes `TD` but no longer fires a staged pin write; rule 1 (NOW ticks to
exactly TD) is unchanged and still fires on the new value at the exact tick.
In `loom_timer`, `td_new` and `td_w` lose their `h_mine && h_td_we` terms.
Why: 22 of the 23 slow-corner violations (-2.48 ns, run 35524275302) start
at the host thread decode and go through `h_mine`, its buffer chain and the
`td_new` mux into the subtractor (D-022's analysis). Removing the host term
takes the thread compare and `h_wdata` out of that cone and leaves a mux
selected by the D-019 ring. It deletes logic, so under D-025 it cannot cost
routing; it can only fail to close the corner, and one hardening says which.
It also settles the open mutation survivor at `loom_timer.v` line 112 by
construction and makes "a thread's staged write fires only on its own TD
writes" a provable property. The cost is a debug-only corner: a host `TD`
write while the thread is halted no longer applies a staged write.
Rejected: the flow knobs in `docs/AREA.md` (DELAY synthesis, post-GRT
resizer timing, timing-driven placement), each a whole-design change in cell
selection and a six-hour reading, for a corner that is not sign-off;
D-022's two-subtractor shape (still eight subtractors on shared buses).
Consequences: SEMANTICS 6.10, HOST_PROTOCOL's note on 0x0A and 0x25, the
golden model, `loom_timer`, a regression test, a formal property, and one
hardening, done first in M3 so the slices are read against the lower
baseline. Whatever the result, the datasheet states both clocks: 50 MHz at
the typical corner and the measured slow-corner clock.

Implemented 2026-09-22 (Fable, RTL and model in one commit as D-023 was):
`loom_timer` loses the host terms of `td_w` and `td_new` (a pure deletion;
rule 1 at a host write's own edge compares against the TD before the edge,
which the text now says); the golden model treats a host TD write as a plain
write and evaluates rule 1 against the pre-edge TD; `test_setpd.
test_setpd_debug_latch_and_host_td` now shows a reached and an unreached
host TD write both leaving the staged write in place and a host-written
deadline landing by rule 1 on the tick edge (`w + 8000` at 4000 clocks per
tick); `test_loomsim_setpd` gains `test_a_host_td_write_is_not_a_rule_2_write`
and re-pins the loading-edge reading through rule 1; formal TIMER-2 proved
(`timer.sby:prove`, k-induction, 1 s) with three new cover points. The
hardening of this commit is the slow-corner measurement.

Outcome 2026-09-23 (run 35779039938, `docs/AREA.md`): the change did what
it promised for the latch-fire cone (its 22 slow-corner endpoints are gone)
and routed fastest of any run so far (Metal3 overflow 1,248, detailed
routing 2 h 57 min, gds 4 h 05 min), but the corner did not close: the
worst path is now host debug thread select to `pin_oe_reg[6]` through a
weakly buffered chain, -6.36 ns at the slow corner and +3.56 ns at the
typical one (was +5.98 for a netlist that only lost logic, so the earlier
margin was partly placement luck). The datasheet states both clocks, 50
MHz at the typical corner and 38 MHz over every corner, and D-031 below is
the structural follow-up.

## D-029 2026-09-22 Fable: stretch scope: USB low-speed stays, CAN is firmware, 10 Mbit Manchester is cut as a target

Decision: USB low-speed device keeps its slot, in manual mode at 1.5 Mbit/s
on slice A, with a Python host model and enumeration to SET_ADDRESS plus one
HID report in simulation. CAN is firmware after slice A (loopback with
stuffing and CRC15); if the CAN stuffer variant costs more than a handful of
cells, the hardware variant is dropped and firmware stuffs. 10 Mbit
Manchester at 60 MHz is no longer a target; the Manchester encoder stays and
`L3-MANCH` becomes a loopback at the manual-mode rate. 10 Mbit Ethernet is
not attempted. WS2812, PS/2 host, JTAG master, SWD master and the I2C slave
EEPROM (on D-027) stay as M3 firmware.
Why: 10 Mbit Manchester was the one protocol that needed the autonomous
engine D-026 rejects, it needs a transceiver the project does not have, and
with D-024 there is no bench for it either; it would have been a number in a
simulation log. USB low-speed is the brief's named stretch and slice A is
exactly its hardware. The four firmware-only protocols are cheap and are the
evidence for the "reprogrammable after fabrication" claim.
Rejected: keeping 10 Mbit Manchester as a reason to build the autonomous
engine; dropping CAN (it costs nothing once the USB stuffer exists).
Consequences: PLAN M3 and M4 rewritten; the write-up lists Ethernet and
10 Mbit Manchester as not attempted and says why.

## D-030 2026-09-22 Fable: RTL freeze 2026-11-08; the write-up starts now

Decision: the RTL is frozen on 2026-11-08 instead of 2026-12-01. The final
`gds` run is made by hand on the freeze commit and must finish inside six
hours; if it does not, the last slice comes out and the run repeats. After
the freeze, RTL changes only for a bug found by verification, each with a
re-hardening. Firmware, tests, tools and docs continue to 2026-12-01 (they
trigger no hardening, D-018). `docs/VERIFICATION_REPORT.md` is started now
as a living document whose first section is D-024's statement. ISO-1 is
attempted in M3, timeboxed to two sessions on a reduced configuration, and
reported as bounded if that is what it is. If the `gds` artefact includes
SDF, one timing-annotated gate-level run of the L3 suite at the typical
corner is added to the report (unverified that it does; check first).
Why: the plan's calendar puts course deadlines in late November and finals in
the first week of December, so a 2026-12-01 freeze lands the last hardening
where there is least time to react to a killed run; M2 finished four weeks
early, so 2026-11-08 still leaves seven weeks for M3's slices; with no bench
the write-up is the evidence and must describe one netlist; and the RTL
freeze does not stop the protocol list growing.
Rejected: keeping 2026-12-01 and spending the difference on another protocol
(after D-029 there is no RTL-bearing protocol left to spend it on).
Consequences: PLAN M3 ends 2026-11-01 with the slice C decision, M4 is the
freeze and the evidence, M5's demo material is listings, waveforms, the
gate-level log and the mutation table, with no video.
Amended 2026-09-28 by D-033: a final run over six hours is re-run once,
then moved to 8x4 if the organisers have confirmed it, and only then does
the last change (D-031) come out.

## D-031 2026-09-23 Fable, proposed; built 2026-09-23 by Opus 5.5: a registered one-hot thread select for the host debug port

Proposal (after slices A and B have their D-025 readings; one hardening of
its own): the host side stops decoding `h_dbg_thread` with a 2-bit compare
on every per-thread write enable and every debug read select, and instead
loads a one-hot `h_sel[3:0]` register from the ADDR byte cycles before the
data word's write strobe, the host-side twin of D-019's W-stage rings.
Why: after D-028 the worst path at both corners still starts at
`h_dbg_thread` (`docs/AREA.md`, the slow corner after D-028), and the
typical corner's margin is down to +3.56 ns with two slices of logic still
to harden. Four flops and less fanout; the E+4 commit rule of
HOST_PROTOCOL is unchanged because the thread field is known long before
the strobe. Rejected for now: flow knobs (each a whole-design change in
cell selection); doing it inside the slice A or B hardening (D-025 wants
one change per reading).

Built 2026-09-23 after slices A and B had their D-025 readings, under
Thomas's standing "proceed on your best judgement". `loom_host_ctl` now
drives `h_dbg_sel[3:0]` instead of `h_dbg_thread[1:0]`: reset `0001`, loaded
`0001 << addr[9:8]` at exactly the two edges that loaded the binary field, so
every host request keeps its edges and the E+4 rule is untouched by
construction. `loom_core` takes only the one-hot input and derives the binary
field internally (two OR gates) for the read side, which is not timing
critical: the per-thread read muxes, the register-file read port, and debug
0x1C. The write side uses the one-hot select directly: `dbg_running` is
`|(thread_busy & h_dbg_sel)`, the debug write enables and the register-file
write select are ANDs with it, and each timer's `h_mine` is `h_we && h_sel[t]`
instead of a 2-bit compare, which takes the compare and its fanout out of the
`acc_clr -> tick -> NOW / lat_fire -> pin` cone that the slow-corner paths
ran through. Generic synthesis 20,547 -> 20,391 cells, 3,225 -> 3,227 flops.
The formal harnesses at `loom_core` level (sched, wait, iso) assume the
select is one-hot, which is what `loom_host_ctl` makes; without it their
host-legality assumptions, phrased on the binary field, would stop covering
the threads a non-one-hot select writes. (Written out as `s != 0 && (s &
(s - 1)) == 0`: the slang frontend has no `$onehot`.) The ISO-1 miter keeps
the host's binary thread field and hands each copy `0001 << thread`, and the
timer harness binds `h_sel`.

Outcome (2026-09-24, run 35940928210 on d1ea0ac): every job passed and D-031
stays. Detailed routing 3 h 54 min with Metal3 overflow 1,945, under D-025's
four hours by six minutes on less congestion than slice B's run (placement
variance); the `gds` job took 5 h 02 min. Timing: typical +5.38 ns (+3.56
before), fast +10.60, slow -3.53 ns (-6.08 before) with the negative slack
halved (-135.6 ns from -293.8), 96 endpoints. No path in the slow corner's
report starts at the debug thread select any more; the two families left
(the X stage's thread number into the W-stage result, and the host's debug
register address into `NOW` and the pin registers) are in `docs/AREA.md`,
"The slow corner after D-031", with the fix each would take and the reason
neither is planned.

## D-032 2026-09-27 Thomas: slice C (bit-engine auto mode) is not built; the hardware is complete

Decision: the bit engine stays in manual mode. Slice C of D-026 is not
built: `BE_CFG`'s `MODE` (bit 0), `RXTX` (bit 2), `AUTOPULL` (bit 8) and
bits 12:11 keep reading 0 and ignoring writes, `CAPS[8]` stays 0, and
`BE_RELOAD` stays a register that nothing reads. No further hardware change
is planned. Until the freeze on 2026-11-08 (D-030), and after it, the RTL
changes only for a bug that verification finds.
Why: the numbers close the gate. D-025 lets a change stack on the design
only when the baseline shows Metal3 overflow under 3,500 and detailed
routing under 3 h 45 min. Slice B's run met that bar, but D-031 was built
after it, and the baseline is now D-031's run (35940928210): overflow 1,945,
routing 3 h 54 min, over the bar and six minutes inside D-025's four hours,
with the `gds` job at 5 h 02 min of GitHub's six. And nothing on the plan
needs auto mode. USB low speed, the stretch protocol D-029 kept, meets its
timing in manual mode (`docs/spec-questions/firmware-m3.md` item 10), and
so do CAN and the Manchester loopback. The director recommended this on
2026-09-26; Thomas took it on 2026-09-27, ahead of the 2026-11-01 date in
PLAN M3.
Rejected: building slice C anyway, a hardening that the routing numbers
say is unlikely to finish in time, for a feature no program uses; a reduced
auto mode, still a stacked change on a baseline over the bar.
Consequences: PLAN M3's slice C item is closed. The local LibreLane
session of D-025 has no slice left to pre-check and is dropped, unless a
bug fix after the freeze needs it. ARCHITECTURE 8 and 8.1 and SEMANTICS 6.9
say "not built" where they said "until slice C". The limit it leaves is
the one manual mode has: every bit costs its thread at least one slot, and
the fastest rate a shipped program is tested at is the Manchester
loopback's 2.083 Mbit/s. The comments in `src/` that still say "until
slice C" are left alone: a `src/` change starts a hardening, and the
behaviour they describe is now permanent.

## D-033 2026-09-28 Opus 5.5 (M3 review): the freeze keeps its date, its evidence may come early, and the final run's fallback is re-run, then 8x4, then D-031 out

Decision: the RTL freeze stays on 2026-11-08 (D-030). The freeze commit is
the last commit before that date that touches `src/`, `info.yaml` or
`macro/`, and its `gds` run is started by hand. Freeze-time evidence (the
mutation run, the SDF subset) may be produced before the date on d1ea0ac's
`src/`; it stands for the freeze while `src/` is unchanged, the report names
the commit it was produced on, and the SDF subset is redone if the block
changes. If the final run passes GitHub's six hours: re-run it once; if that
also fails and the organisers have confirmed 8x4, move to 8x4 (D-034); only
then revert D-031. The action and its tools stay unpinned on main. The
freeze run and the M6 run record the action and tools commits they used,
and each one's passing artefacts go up as release assets (`v1.0-rc1`,
`v1.0`).
Why: run 36366875261 showed the flow is deterministic: identical inputs,
identical metrics, and a runner 3 per cent slower. A timeout of an unchanged
design is the runner, so a re-run is the cheap first answer. Removing D-031
buys time only through a different netlist (slice B's routed in 3 h 29 min)
and costs 2.5 ns at the slow corner, while 8x4 measured 4 h 02 min (run
36427897067). Unpinned CI warns of an upstream change before submission,
where Tiny Tapeout's current flow is the one that counts. Artefacts live 90
days, so the M6 run is the one the submission points at.
Rejected: freezing now (nothing to gain, and it closes the bug window);
pinning the action now (it would hide an upstream change until submission);
keeping D-030's "the last slice comes out" as the first fallback.
Consequences: D-030's fallback clause is replaced by the order above; PLAN
M4's freeze item and M5's release item carry it. The M3 review is
`docs/reviews/m3-review.md`. It was not independent: Thomas asked for it in
the directing session, which also wrote its brief.
Amended 2026-10-11: Tiny Tapeout's local hardening guide
(<https://tinytapeout.com/guides/local-hardening/>) runs the same
`tt_tool.py --harden` flow in Docker, off GitHub and its six-hour job
limit, and the organisers told entrants on 2026-10-09 that this is the
route for a design that hits the limit. It keeps the design unchanged, so
it becomes the second step: re-run once, then harden locally, and only then
take D-031 out. 8x4, the old second step, is already taken (D-034). Not yet
tried here: the guide covers sky130, gf180 and ihp-sg13g2 but not cmos5l,
and leaves out precheck and submission.

## D-034 2026-09-28 Opus 5.5 (M3 review), proposed; adopted 2026-10-06 by Thomas: 8x4

Proposal: when the organisers confirm 8x4 for the shuttle, main moves to
it: `tiles: "8x4"` and the stale comment above it in `info.yaml`, one
hardening, and the datasheet, AREA, the README and the report updated from
that run. It is a physical change, not an RTL one, so it is allowed after
the freeze too, up to M6. Needs Thomas's yes, given ahead of time or on
the day.
Why: the unchanged design at 8x4 (run 36427897067, branch `exp-8x4`):
every job passed; the macro placement and the stripe keys carried over
unchanged; Magic's twelve overlaps are the four stripe crossings D-021
watches, at the same places as at 6x4; utilisation 40.8 per cent;
global-routing overflow 3 against 2,019; the `gds` job 4 h 02 min against
5 h 11; setup slack typical +6.78 and slow -1.14 ns against +5.38 and
-3.53. It turns the six-hour risk from 49 minutes of margin into almost two
hours and leaves one slow-corner path family instead of two.
Rejected: switching before the organisers confirm; they asked for 6x4 until
then.
Consequences: branch `exp-8x4` stays as the evidence and is not merged; the
switch is its own commit on main. The SDF subset is produced on whichever
block is final.
Adopted 2026-10-06 by Thomas, who reads the organisers' answer of
2026-09-28 (keep to 6x4 and treat 8x4 as an upgrade) as their
confirmation. Main switches now rather than waiting
for the announcement: `tiles: "8x4"`, with the stale comment above it in
`info.yaml` rewritten. The design is e52759a's (the BUGS 11 fix), whose
6x4 hardening passed every job, so this commit's hardening changes the
block only, one change as D-025 asks. If the organisers end up not
taking 8x4, the `tiles` line goes back: the 6x4 result is known
(run 37475045879).
Outcome (2026-10-07, run 37547764383 on fdd16ef): every job passed, gate
level 109 of 109; global-routing overflow 48 against 2,131 at 6x4,
detailed routing 2 h 52 min, the `gds` job 4 h 04 min (1 h 56 min inside
six hours); slack typical +5.49, fast +10.64, slow -3.05 ns on 24
endpoints, so the datasheet's slow-corner clock is about 43 MHz. 8x4
stays.


## D-035 2026-10-11 Opus 5.5, delegated by Thomas: firmware for protocols Loom was not designed for, and the common-settings gaps

Decision: before the firmware freeze (2026-12-01), and with no change to
`src/`, write firmware for protocols that were never design targets:

1. 1-Wire, master and device (a DS18B20-style emulation): one open-drain
   pin, microsecond time slots, presence detection, the ROM search, CRC-8 on
   the CRC unit.
2. LIN, master and a slave that measures the master's sync field and sets
   its own tick from it (auto-baud), with the protected identifier and the
   enhanced checksum.
3. NEC infrared: a transmitter that makes the 38 kHz carrier itself with the
   deadline latch on a fractional tick, and a receiver for a demodulated
   input.
4. HDLC framing (ISO/IEC 13239), transmitter and receiver: NRZI from the
   encoder built for USB, the FCS-16 on the CRC unit, and the zero-bit
   insertion, which the stuffing hardware does not know, done by firmware.

Then, as time allows, short ones: DShot600, DMX512, Wiegand. And close the
gaps against common settings: the SPI slave in modes 1 and 2, the I2C master
at exactly 100 and 400 kHz against UM10204's timing, a UART baud-rate table,
and builds of the UART, SPI and I2C programs for Tiny Tapeout's recommended
Pmod pinouts.

Why: the organisers' guidance to entrants (2026-10-09) puts flexibility
first: support for protocols the chip was not designed for. Every shipped
program was a target while the hardware was being designed (the blog's list
plus WS2812 and the EEPROM), so none of them answers that directly. Programs
written after the hardware was complete (D-032) do, the more so when they
reuse hardware built for something else (USB's NRZI, the CRC unit, the
deadline latch) and firmware covers what the hardware lacks. Each new
program meets the shipped ones' bar: `--strict` with every deadline pair
proved, a reference model written from the protocol's specification, L3
tests on the model and the RTL, a PHY-GL-SDF scenario on the freeze netlist,
a firmware README row, and a header that says when it was written and which
hardware it reuses.
Rejected: 10BASE-T (20 M half-bits per second is beyond the manual mode,
D-029); any hardware change (D-030, D-032); protocols picked for the count
rather than for a different physical layer or coding.
Consequences: four firmware agents in worktrees and the director on the
gaps and the integration; L3 grows, with slow scenarios marked `model_only`
as before; the firmware freeze date is unchanged.


## D-036 2026-11-08 Thomas: a 10BASE-T transmit serializer is built; fdd16ef stays the fallback

Decision: Loom gains one hardware block, the Ethernet serializer of
SEMANTICS 6.12: a shared transmit block fed by CSR writes from one thread
(`ETX_CFG`, `ETX_DATA`, `ETX_LAST`, `ETX_LAST1`, `ETX_STAT` at 0x16 to
0x1A), with Manchester coding at N clocks a half bit (N = 2 at a 40 MHz
board clock is exact 10 Mbit/s), the preamble and SFD, the CRC-32 FCS,
TP_IDL, and two status pins (`pin_in(13)` ready, `pin_in(14)` busy). It
drives TD+ and TD- on `uo_out[0]` and `uo_out[1]` while a frame is on the
line and gives them back to `PIN_OUT` between frames, where W-113's
firmware sends the link pulses. No receive, no auto-negotiation in
hardware, no host register, no memory change (W-115 `MEMORY.md`). The
datasheet clock stays 50 MHz; Ethernet runs at 40 MHz. `CAPS[10]`
(`CAPS` 0x96BA, today's 0x92BA with bit 10 set), `VERSION` 5, ISA 0.5.0.
Thomas approved every recommendation of W-115 `QUESTIONS.md` on
2026-11-08 (hold the freeze; TD+/TD- on OUT0/OUT1; status pins 13 and 14;
the underrun rule; no memory change now; 50 MHz main clock, 40 MHz for
Ethernet). The spec is W-115 `SPEC.md` v2, after an independent review
(`REVIEW.md`, Fable 5.1: 4 must-fix and 12 should-fix, all applied).
This supersedes D-029's "10 Mbit Ethernet is not attempted" and D-035's
rejection of 10BASE-T, for transmit only, and D-032's "the hardware is
complete".

Why: the organisers name 10 Mbit Ethernet as a stretch protocol and say
that for USB and Ethernet "the more of the protocol work the chip does
itself (line coding, CRC, clock recovery), the better" (FAQ, 2026-10-09).
Firmware cannot do it: a half bit is 2.5 clocks at 50 MHz and a thread acts
every 4 (W-114, D-029). The block is small, about 100 flops and 600 to 900
placed cells, +2 to 3 per cent on 31,268 (W-114 section 4), and 8x4 has the
room: overflow 48, detailed routing 2 h 52 min, the `gds` job 4 h 04 min
(run 37547764383). At 40 MHz the slow corner closes with about +1.95 ns
(W-114 section 1, an estimate from that run's paths), which 50 MHz does
not. The feed is by CSR because the one SRAM port carries a fetch every
clock (SEMANTICS 2, 6.11): a block that read memory would take F cycles
and break SCHED-1 and SCHED-2. One thread feeds a word every 16 of its
slots with about 6 slots of work (SPEC section B).
Rejected: no hardware change (W-114's recommendation (a); Thomas chose
otherwise on 2026-11-08); a receiver (2 samples a half bit at 40 MHz and no
analog squelch, W-114 section 3); a DMA feed from the shared macro (above);
a second SRAM macro or a bigger one in the same change (D-025, one change
per hardening; MEMORY.md); a fractional divider at 50 MHz (10 ns of
deterministic jitter); a selectable pad pair (a new source in every pad
output mux, the slow-corner family of `docs/AREA.md`).

Fallback: **fdd16ef** (the BUGS 11 fix on 8x4, run 37547764383, every job
passed, `src/` unchanged since 2026-10-06) is the submission unless the
Ethernet RTL meets every gate below by 2026-12-20. Two things keep it
usable: the tag `fallback-fdd16ef` (pushed 2026-11-08), and its artefacts
kept past GitHub's 90 days,
which for a run of 2026-10-07 end about 2027-01-05, before the deadline
(as release assets, D-033's `v1.0-rc1`, or by re-running the deterministic
flow on the tag, which D-033 showed reproduces every number).

Plan, in order, each step done before the next starts:

1. **Spec review** (done 2026-11-08: Thomas's answers and the independent
   review, applied in SPEC v2). IEEE 802.3 14.3.1.2.1, Figure 14-10 and the
   transmit clock tolerance could not be read before the docs commit; the
   TP_IDL figure and the tolerance are marked unchecked in SEMANTICS 6.12.2,
   and Thomas reads them before the new freeze, fixing `IDL`'s reset value
   and range if they differ (`IDL` is a register, so only the reset value
   would change). Pins 13 and 14 are `dir: status` in `isa.yaml`: named, no
   pad, refused as a `--pin` target. Then SEMANTICS 6.12
   and the edits SPEC 6.12.8 lists (SEMANTICS 2, 3, 5, 6.6; ARCHITECTURE
   3.1, 5.1, 7, 8.2), and the `isa.yaml` CSRs, pins and version, in one
   docs commit (no hardening, D-018).
2. **Golden model and RTL by two agents in separate worktrees**, neither
   opening the other's code (METH-1), each logging spec questions in
   `docs/spec-questions/loomsim-etx.md` and `rtl-etx.md`, ruled by the
   director and appended. Both briefs say that 6.12.4 and 6.12.5 are
   normative and 6.12.6 is derived, so a disagreement is a spec question,
   not a local fix. Model: the feature `ETX` from 6.12. RTL: a new module
   `loom_etx`, the generated `csr_etx_*` selects at the W-stage write bus,
   `pin_in` 13 and 14, two bits of the pad mux in `loom_pins` (a mux of
   registers, not re-registered); L1 tests with a Python transcription of
   6.12 as the reference.
3. **Co-simulation**: the generator drives the ETX CSRs from one thread
   with the bins SPEC 6.12.9 lists (every N, `PRE`, `FCS`, `IDL`, each
   window end and one edge either side, underruns, refused writes, clears
   at the edge of a set). The harness already compares the pads every
   cycle, so the model's `uo_out[1:0]` is checked from the first frame.
4. **Formal**: ETX-1 to ETX-5 (SPEC 6.12.10), and SCHED-1..4, TIMER-1B/C,
   TIMER-2, PIN-1, PIN-2 and ISO-1 re-proved, ISO-1 with the precondition
   that one thread owns the ETX CSRs.
5. **Mutation**: `loom_etx`, `loom_pins` and a re-sampled `loom_core` (the
   last full run took 17.5 h wall clock, W-114).
6. **Firmware**: `eth_tx` (an ARP request and a UDP frame from data memory,
   with the NLP timer of W-113 in the same thread) and a **reference
   receiver** in `tools/protomodels/` written from IEEE 802.3 clauses 3 and
   14, not from SEMANTICS (SFD, Manchester decode, FCS residue 0xC704DD7B);
   L3 tests on the model and the RTL; a PHY-GL-SDF scenario.
7. **Hardening at 8x4**: one hardening for the block alone (D-025). Gate:
   every job passes, the `gds` job inside six hours with at least an hour
   spare, detailed routing under 3 h 45 min, typical slack positive at
   20 ns, slow-corner slack positive at 25 ns (40 MHz). A fix round means a
   second hardening; that one is the new freeze commit.
8. **Gate level**: `gl_test` in CI and the SDF subset (120 of 120
   scenarios today, W-114) re-run on the new netlist.
9. **The whole firmware suite on the new RTL**: all 708 CI tests and every
   program's L3 tests on the model and the RTL, unchanged except `CAPS`,
   `VERSION` and any program that read pin index 13 or 14 (an assembler
   audit first: those indices read 0 today).
10. **Docs**: AREA, the datasheet (two clocks: 50 MHz, and 40 MHz for
    Ethernet), ARCHITECTURE 8, CAPABILITY, README, FLEXIBILITY,
    VERIFICATION_REPORT, the board note for a TD+/TD- Pmod.

Schedule [E]: spec review by 2026-11-10; model, RTL and L1 green by 11-13;
co-simulation, firmware and the first hardening by 11-15; formal, mutation
and fixes by 11-19; the new freeze hardening and the SDF re-run by 11-22;
the whole suite re-verified by 11-29; the firmware freeze stays 2026-12-01
(D-030). About 9 to 12 working days (W-114 section 5). Last date to switch
to the fallback with no rush: 2026-12-20; the deadline is 2027-01-18.

How the flexibility claim is restated: "N programs were written and
verified on the unchanged RTL of fdd16ef, after the hardware was declared
complete (D-032). One peripheral was then added for one protocol the
organisers named, 10BASE-T transmit, and every one of those programs was
re-verified, unchanged, on the new RTL." The count N comes from
FLEXIBILITY.md on the day (154 in W-114's count). The claim that `src/` has
not changed since fdd16ef is withdrawn, not reworded. The Ethernet program
is listed as the one program that needed hardware, with the reason
(20 M half bits a second against one action per slot) and the line that
the block also works as a generic Manchester framer with CRC-32 at
f_clk / 2N.

Consequences: PLAN M4 gains these steps and the freeze moves from
2026-11-08 to about 2026-11-22; the final `gds` run of D-033 is made on the
new freeze commit; D-033's fallback order (re-run, local hardening, then
D-031 out) applies to it, and if all of that fails the submission is
fdd16ef. Open questions are in W-115 `QUESTIONS.md`.

Note added 2026-12-15: the serializer was adopted. The submission became
main 060094f (the merge, 2026-11-13), then 19a5513 (the same RTL with a
`src/config.json` change for the ttihp27a flow, run 44475555796), and on
2026-12-15 main 033939f, which adds D-037's receiver (D-037, Outcome).
fdd16ef stays tagged `fallback-fdd16ef`.

## D-037 2026-11-30 Thomas: a 10BASE-T receiver is built; 19a5513 stays the fallback

Decision: Loom gains a second hardware block, the Ethernet receiver of
SEMANTICS 6.13: a shared receive block read by CSR from one thread
(`ERX_CTRL`, `ERX_STAT`, `ERX_DATA` at 0x1B to 0x1D) and two status pins
(`pin_in(15)` a data word at the FIFO head, `pin_in(22)` the end word). It
samples the receive line, recovers the bit phase with a digital PLL, finds
the preamble and the SFD, decodes the Manchester bits, checks the CRC-32,
finds the end of the frame and delivers the frame as 16-bit words through
a 4-entry FIFO, then one end word that says how the frame ended. It drives
no pad, reads no memory and has no host register. Two modes: `OCT = 1`
takes 8 samples a clock, RXD on IN0 and three copies delayed on the board
by about 3.125, 6.25 and 9.375 ns on IN2 to IN4, each sampled on both
clock edges; `OCT = 0` takes 2 a clock, RXD on IN0 on both edges, for a
board without the delay line. The carrier (squelch) comparator is on IN1
unless `NOCD`. The analog front end (magnetics, termination, the data and
carrier comparators, the tapped delay) is on the board, as the line
driver is for 6.12. `CAPS[11]` (`CAPS` 0x9EBA, 0x96BA with bit 11 set),
`VERSION` 6, ISA 0.6.0. The clock stays 40 MHz for Ethernet (D-036).
This supersedes D-036's "No receive" and the receiver it rejected (W-114
section 3).

History: Thomas asked on 2026-11-29 ("lets aim for that hardware change to
get tx and rx"); the director's study the same day is W-139 `STUDY.md`.
Its first margin was wrong. Redone that night from W-140 and W-141
(STUDY section 0), the margin did not close at 40 MHz dual-edge on one
input for any decoder (12.5 ns grid; measured 8 ns uniform, 6 ns
two-level against 13.5 ns required), and with one delayed copy it closed
for uniform jitter only. Q13 (2026-11-30, Thomas): build it, improved to
meet 13.5 ns, not the narrower claim. The design then moved to 8 samples a
clock (`OCT = 1`, above), with `OCT = 0` kept. Q15 (2026-11-30, Thomas,
"Make it stricter") set gate 5's pass rule, quoted from 6.13.7: "zero
frames lost in 25,000 per jitter shape (uniform, two-level, duty-cycle)
at 13.5 ns at each corner (duty 45/50/55 %, taps +-1 ns, +-200 and 0
ppm), both for one sender and for a change of sender, and zero lost in
25,000 at 14.0 ns at the worst corner of each shape." The spec reached
draft 0.11 and was reviewed by Fable 5.2 three times on
its last drafts (W-166 on 0.9, W-171 on 0.10, W-176 on 0.11), every
must-fix applied (W-176: one must-fix, text only, applied by W-177).
Draft 0.12 (2026-12-04, W-185) amends it after draft 0.11's gate 5
grid: the frequency term is halved at every lock with `OCT = 1`, a
`Q_SFD` block that touched the window edge it leans toward votes
whatever `|t|` (W-183's `c1n`, which keeps the two `uni` frames draft
0.11 lost at 14.0 ns after a change of sender), the end word gains bit
8 `LONG` (more than 1518 octets after the SFD; delivery unchanged),
and gate 2's questions are answered in the text; Fable 5.2 reviewed it
(W-186: four must-fixes, text only, applied by W-185). The
802.3 figures were checked against IEEE 802.3-2022 7.5.2.2 and 14.3.1.3
(W-140 `IEEE_7522.md`): 14.3.1.3.1 is the front end's +-13.5 ns per
crossing, the receiver's target; 7.5.2.2's decoder test (18 ns of random
jitter) is not met in simulation, so 6.13.7 forbids "conforms to 802.3",
"compliant" and "meets 14.3.1.3.1" in either mode.

Why: the organisers name 10 Mbit Ethernet as a stretch protocol, and with
D-036 Loom sends it; a receiver turns "10BASE-T transmit" into "10BASE-T
send and receive", the protocol as they named it (W-139 section 7).
Firmware cannot receive it for the reason it cannot send it (a half bit is
50 ns, a thread acts every 4 clocks, D-029). W-114's three reasons for no
receiver each have an answer (W-139 section 1): more samples (both clock
edges, and in `OCT = 1` the board's delayed copies), a carrier comparator
on the board for squelch, and a FIFO read by CSR instead of a memory port
(the one SRAM port carries a fetch every clock, SEMANTICS 2, 6.11). A word
arrives every 1.6 us, 16 slots of one thread at 40 MHz, the pace `eth_tx`
keeps on transmit.
Rejected: keep 19a5513 transmit only (Thomas chose otherwise, Q13); build
on the narrower claim "uniform jitter up to 13.5 ns" (Q13); one input at
40 MHz dual-edge alone (does not close, STUDY section 0); 50 or 60 MHz (the
transmitter needs 40 MHz, and 60 MHz is outside the 45 MHz sign-off); an
edge-to-edge timer instead of a PLL (counts two edges' jitter, W-139
section 1); a block that writes data memory (above); a looser gate 5 rule
(at most 1 lost in 1,000; Thomas asked for zero, Q15).

Fallback: **19a5513** (run 44475555796, every job passed; tag
`fallback-19a5513`, pushed 2026-11-29) is the submission unless every gate
below passes by **2026-12-20**, the go or no-go date; the deadline is
2027-01-18. Trying costs nothing on the chip side. (Note added
2026-12-15: every gate passed and the receiver was adopted; the
submission is main 033939f. See Outcome at the end of this entry.)

Gates, in order, all by 2026-12-20 (W-139 section 4):

1. **Spec**: SEMANTICS 6.13 from IEEE 802.3 clause 14 receive and 7.5.2.2,
   every figure checked, reviewed by a different model; with the edits
   6.13.9 lists (SEMANTICS 3, 5, 6.6, 10; ARCHITECTURE 3.1, 5.1, 7, 8;
   CLAUDE.md's Verilog subset; ETHERNET.md) and `isa.yaml` 0.6.0, in one
   docs commit. This entry is part of it.
2. **Golden model and RTL** by separate agents from 6.13, neither reading
   the other (METH-1).
3. **Co-simulation** at random, every clock, no divergence; **formal**:
   ERX-1 to ERX-14 (6.13.11) and the re-proofs it lists (SCHED-1..4,
   TIMER-1B/C, TIMER-2, PIN-1, PIN-2, ETX-1..5, ISO-1 with the new
   precondition).
4. **Mutation** of the changed RTL, every mutant killed or justified.
5. **An 802.3 loopback on the model**: Q15's rule above, with random and
   mixed payloads (6.13.7), plus `eth_tx` frames through a line model at
   the standard's limit and a reference transmitter written from 802.3,
   not from the spec.
6. **A build** that passes every job (gds, precheck, gl_test) with setup
   and hold met at every corner at 40 MHz. The risk is build time:
   19a5513's `gds` job took 5 h 09 min of 6 h (W-139 section 3), and the
   throwaway syntheses of the receiver's datapath gave 2,356 to 12,293
   cells by form and a post-route estimate near the 25 ns period [E: ABC,
   no wires; W-151, W-155, W-170, W-172]. The local hardening route is
   tried beside the first CI run.
7. **Every PHY-GL-SDF group** re-run on the new netlist, plus receiver
   groups. All pass.
8. **The whole tools suite and CI** pass on the new RTL.

Where gate 5 stands at this commit (6.13.7's table): draft 0.11's grid
(Hazel, W-173 `run9.sh` jobs 1 to 16, per-corner seeds) lost 0 on every
13.5 ns line, so Q15's 13.5 ns rule passes on the model for draft 0.11,
and 3 frames at 14.0 ns after a change of rate (`uni` mixed 2 of
500,000, `two` random 1 of 500,000), so its 14.0 ns rule does not pass
as written. Draft 0.12 keeps the two `uni` frames (0 of 75,000 a line on
the three hub corners run, W-183) and loses the `two` frame, which
6.13.7 discloses as a second limit (a run of one sign in the preamble
under two-level jitter; 1 of 2,000,000 two-level 14.0 ns frames on
draft 0.11's grid, no small fix). Draft 0.12's own grid has run only the
one-sender 14.0 ns lines (mixed payloads 0 of 250,000 a shape, random
payloads 0 of 250,000 a shape; W-184) and is otherwise pending; its lines
were recorded as they finished; every line run is in `docs/reviews/d037-grid.md`.
Gate 5 closes on draft 0.12's grid with the 13.5 ns lines at 0; whether
the 14.0 ns rule is met with the second limit disclosed is the
director's decision [pending at this commit; ruled on 2026-12-07, see
Outcome]. The two-level-plus-shift line (W-176
MF-1) is measured and disclosed in 6.13.7, not part of the pass rule
(director's decision, 2026-12-02).

What it does not fix (W-139 section 6): still no bench, transceiver or
board (D-024, D-029), so the proof is simulation, as for transmit; half
duplex only, no collision detection, jabber or auto-negotiation in
hardware (the link-pulse programs stay); frames up to the data memory's
room; the board needs magnetics, termination, two fast comparators and,
for `OCT = 1`, a tapped delay line.

Consequences: the firmware freeze of 2026-12-01 stays for everything but
the receive program and its tests; the nightly firmware batch stops and
its time goes to these gates. `docs/ETHERNET.md` loses "No receive" in
its own commit (6.13.9 item 7), and quotes the receive tolerances only in
the words of 6.13.7 "What may be claimed", with its caveats. `loom_pins.v`'s
comment and `pin_in_vec` (6.13.9 item 6), `CAPS` and `VERSION` change in
the RTL commit.

Amended 2026-12-14 (director, delegated by Thomas): the hardening route
of gates 6 to 8, and how gate 6 closes timing.

Hardening route. GitHub's `gds` job cannot harden the design with the
receiver inside its six-hour limit: both erx `gds` runs on GitHub were
cancelled at six hours, and the estimate for a whole run on GitHub's
runner is about 16 h (W-216). D-033's amendment of 2026-10-11 already made
local hardening the step for a design over the limit. The builds run on
NC State's Hazel cluster (Slurm), with the Tiny Tapeout flow
(`tt_tool.py`, tt-support-tools 53ac72e) driving LibreLane 3.1.0.dev8 in
its container, PDK ihp-sg13cmos5l at IHP-Open-PDK e73adb40, the commit the
hosted precheck pins. The organisers' answer of 2026-12-13 (to Thomas's
question of 2026-12-12) set the rest:

- a locally hardened GDS with its matching LEF and Verilog netlist,
  committed to the repo and packaged by Tiny Tapeout's custom GDS action
  (`TinyTapeout/tt-gds-action/custom_gds@ttihp27a`, as in
  `TinyTapeout/ttihp-analog-template`), is accepted, with the local build
  scripts and configuration, the tool and PDK versions, and the timing
  and LVS reports committed beside it (`hardening/`);
- the hosted ttihp27a precheck on the packaged artifact must pass on
  GitHub; hosted `gl_test` is not required, and a gate-level simulation
  (on GitHub or local) is strongly recommended and documented;
- no flow commit is locked: the current ttihp27a flow and PDK, and a
  passing hosted precheck. They recommend LibreLane 3.1.0.dev4 with the
  IHP SRAM macros because of a false-positive IR-drop short check in
  dev6 and later; `src/pdn_cfg.tcl` (6012bcb) already answers that check,
  and the dev4 build (v0, Hazel 2501338) missed setup by 6.37 ns.

So `.github/workflows/gds.yaml` (f0162cb) packages `gds/`, `lef/` and
`verilog/` with the custom GDS action and runs the hosted precheck and the
viewer on the result; it never runs LibreLane and has no `gl_test` (the
custom action's `pdk.json` has no `PDK_VERSION`, which `gl_test` needs).
The packaging dry run on the v2 build's files passed: run 49160951205,
packaging and all ten precheck rows, with the packaged netlist and GDS
SHA-256 equal to Hazel 2501345's. The gates read accordingly. Gate 6: a
Hazel build of the adopted configuration, routing DRC-clean, LVS and
antenna clean, setup and hold met at every corner at sign-off, and the
hosted precheck passing on its packaged GDS. Gate 7: every PHY-GL-SDF
group plus the receiver groups, run on Hazel against that build's
netlist and SDF; it stands in for hosted `gl_test`. Gate 8: the build's
GDS, LEF and netlist and its `hardening/` record committed, the packaged
netlist's SHA-256 equal to the build's, hosted precheck passing, and the
tools suite and CI green, then the merge to main.

Timing closure. Of the gate 6 variants (W-207, W-211, W-219, W-221,
W-222), only v2 (repair of wires over 600 um after placement and 400 um
after global routing; Hazel 2501345) routed clean: DRC-clean routing, LVS
0 errors, antenna 0. It missed setup at `nom_slow_1p08V_125C` by 1.629 ns
on four endpoints, all host debug read data flops `h_dbg_rdata[8,7,2,1]`,
through the imem macro's read data `A_DOUT` (W-218). Every later variant
(v11, v12 and v14 timed out at 30 h in detailed routing; v15 was cancelled
at about iteration 61 of 64 with 722 violations) failed to route, so the
adopted build keeps v2's placement and routing exactly. The miss is on a
false path: `A_DOUT` reaches `h_dbg_rdata` only through the register-A
address of the D stage (`rf_ra_addr = vd ? d_f_ra : h_dbg_reg[2:0]`), and
when `vd = 1` the debug read register either holds or loads
`dbg_rd_other`, never `rf_rd_a` (W-218). `src/loom.sdc` (W-221) is
LibreLane's base SDC plus a setup-only false path from the 16 `A_DOUT`
pins to the 16 `h_dbg_rdata` flops; hold stays timed, and the exception
is skipped with a warning unless both counts are 16. It is the sign-off
SDC only (`SIGNOFF_SDC_FILE`); placement and routing keep the default SDC,
as v2 did. Evidence:

- STA replay of v2's final netlist and SPEF with `loom.sdc` (W-221, Hazel
  2756461 and 2756503; the control without it reproduces -1.629 ns):
  setup +0.363 ns at nom_slow (next path to `op_a[2]`), +6.679 at typ,
  +6.574 at fast; hold +0.514, +0.229, +0.067.
- Formal proof on the RTL (W-228, `formal/dbgfp.sby`, formal/README.md
  DBG-FP): a two-evaluation miter of the whole chip's next-state function
  shows the next value of `h_dbg_rdata` never depends on the current
  cycle's `A_DOUT`, in every state (k-induction depth 1) and from reset
  (abc pdr), with a cover that a debug read of r0..r7 completes while the
  two `A_DOUT` values differ, and two mutants of the read logic as
  negative controls that fail. The SDC's object lists in v2's netlist are
  exactly the 16 `A_DOUT` pins and the 16 `h_dbg_rdata` flops.

Build v16 (Hazel 2790134) is v2's configuration plus `SIGNOFF_SDC_FILE`
and nothing else, so the flow's own sign-off uses `loom.sdc`; if routing
is deterministic it reproduces v2's netlist [pending at this commit; it
did, see Outcome]. Gate 7 runs on v2's netlist (Hazel 2790176) [pending
at this commit; passed, see Outcome].
Rejected: the SDC for placement and routing as well (v14, v15: it moved
the routing into non-convergence); the RTL change W-218 calls option C
(the debug read of r0..r7 completes from `op_a` a cycle later, pre-verified
off-branch by W-220), kept as the fallback because it needs a new build
and its full verification before 2026-12-20; a multicycle path (the path
is false, not slow).

Outcome, 2026-12-15: **adopted**. The submission is main 033939f, which
is main 0de5295 with branch `erx` (head 634bd41) merged by `git merge
--no-ff`; gds run 49629084110 was the first packaging run of the
submitted files. Later, gds run 49717847542 (main e77f058) repackaged the
same files after a text-only `info.yaml` change (pin labels, 83e361d);
its packaged netlist, GDS and LEF have the same SHA-256 (checked on
2026-12-16; `hardening/README.md`). 19a5513 stays as the tag
`fallback-19a5513`. Every gate passed before 2026-12-20. Gate 1: SEMANTICS
6.13 to draft 0.12, eight reviews by a different model (Fable 5.2), 23
must-fix problems (4 in draft 0.1, which stopped that design; 19 in drafts 0.4 to 0.12, all
applied; `docs/reviews/d037-spec-review.md`). Gate 2: model and RTL by separate agents,
neither reading the other. Gate 3: 200 co-simulation seeds with the
receive line driven, 0 divergences; every receiver assertion proved
unbounded on draft 0.12, and ISO-1 re-proved as a split proof that a
different model reviewed as sound. Gate 4: 1,363 mutants of `loom_erx.v`
(1,191 killed, 172 equivalent with reasons, 0 open) and 71 of the
wiring (65 killed, 6 equivalent, 0 open). Gate 5: ruled by the director
on 2026-12-07: passed at 13.5 ns, where no line of draft 0.12's grid lost
a frame; the 14.0 ns line is not met on one shape and corner (two-level
jitter after a change of rate, 1 of 500,000) and that is disclosed in
6.13.7; `eth_rx` passes 21 of 21 and `eth_echo` 5 of 5 on the RTL.
Gate 6: Hazel build 2790134 (v16: v2's configuration plus
`SIGNOFF_SDC_FILE` only) meets setup and hold at every corner at 22 ns
(slow +0.363 / +0.514 ns, typical +6.679 / +0.229, fast +6.574 /
+0.067, 0 violations), route DRC 0, LVS 0 errors, antenna 0; its netlist
is byte-identical to v2's (SHA-256 9dcb8c94...d143), and so are its
final layout database and DEF; its SPEF and SDF differ from v2's only in
the creation-date line. Sign-off also lists 4 max-slew (slow corner) and
1 max-fanout design-rule violations, not fixed. Gate 7: Hazel 2790176, on that netlist with its
typical-corner SDF, 74 of 74 groups and 137 of 137 scenarios. Gate 8:
the build's GDS, LEF and netlist and its `hardening/` record committed on
erx (634bd41); the hosted precheck passed on erx (run 49607293025) and on
main (run 49629084110), with the packaged netlist, GDS and LEF equal to
the build's by SHA-256; on the merge before the push, `loomasm --strict`
186 of 186 programs, the ISA check, the lints, and the tools suite 3,726
passed, 1 skipped (the one failure is a test that fails only in a git
worktree); CI formal 49629084148 and docs 49629084092 passed on main, and so did CI test 49629084090 (808 of 808) and lint 49629084119.
Evidence: `docs/VERIFICATION.md` (each layer), `docs/ETHERNET.md`,
`docs/ETHERNET_BUILD.md`, `hardening/README.md`. Since the receiver is
in, `docs/ETHERNET.md` no longer says "No receive" (6.13.9 item 7).
Nothing has run on silicon, and no board front end was built.
