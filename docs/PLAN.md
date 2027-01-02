# Loom project plan

Owner: Thomas Gilbert. Direction: Fable 5.1 (this document, the architecture,
the verification plan, milestone reviews). Implementation: Opus 5 sessions in
this repo, following `CLAUDE.md`. Written 2026-09-15.

Hard deadline: **2027-01-18** (Jane Street submission). Internal deadline:
**2027-01-11**. Shuttle: Tiny Tapeout IHP CMOS5L, March 2027.

## Calendar constraints

- The owner is a full-time student. Course deadlines cluster in late November
  and finals are in the first week of December, so RTL is frozen before then.
- Any overlap with coursework needs the instructor's written approval first;
  by default this project and course projects are separate deliverables.
- Winter break (about Dec 12 to Jan 10) is the writing and polish window, not
  the RTL window.

## Milestones

Each milestone has an exit criterion that a reviewer can check without asking.
Dates are Sundays. Slips are allowed; scope cuts happen at the review, not
silently.

### M0: flow proven (by 2026-09-21)

Exit: CI green on GitHub for the trivial design, local sim works in WSL.

- [x] 2026-09-17, Thomas: Jane Street sign-up form submitted.
- [x] 2026-09-17: public repo `thomasgilbert481/tt_um_loom` created and pushed
      (Apache-2.0; first commit is the untouched template, second is Loom),
      GitHub Pages enabled with the workflow build type for the viewer job.
- [x] Template imported from `ttihp-verilog-template@cmos5l`
      (upstream commit b86a2a7). `info.yaml`: tiles **6x4**, top `tt_um_loom`.
      `8x4` is not a valid size in the cmos5l flow yet (largest is 6x4; see
      `docs/tt_cmos5l_facts.md`), and the live blog post now says 6x4 is the
      current maximum with 8x4 in progress.
- [x] 2026-09-17, Thomas: sent; awaiting reply, follow up 2026-09-29. Was:
      email asic-competition@janestreet.com with two questions: will
      `8x4` be enabled in the cmos5l flow before the deadline, and are IHP SRAM
      macros acceptable in a submission for the March 2027 shuttle. The M2
      memory decision needs the second answer. Draft and a matching Tiny
      Tapeout Discord post are in the vault under `60-applications/outreach/`
      (drafted 2026-09-15, follow up 2026-09-25 if no reply).
- [x] `src/tt_um_loom.v` M0 version = hard-wired UART transmitter that
      sends "LOOM\r\n" at 115200 baud on OUT0 whenever IN0 is high, with a
      cocotb test that decodes it. This is the blog's own "start by getting a
      UART transmitter out of a pin" step and it exercises the whole flow.
- [x] 2026-09-17, first CI run (35244479499): `test`, `lint`, `docs`, `gds`
      hardening on 6x4, precheck and viewer all pass. `gl_test` failed on a
      template bug, not the design: the GL Makefile omitted the PDK primitives
      file `sg13cmos5l_udp.v` (BUGS #2). Fixed and verified locally at gate
      level on the CI netlist (2 of 2 pass). Second CI run (35248880086) is
      fully green: gds, precheck, gl_test, viewer, test, lint, docs. Baseline
      numbers in `docs/AREA.md`.
- [x] WSL dev loop documented in `CLAUDE.md` and working (`make` in `test/`,
      Verilator lint, `make GATES=yes` with a scratch copy of the cell models).
      `test/requirements.txt` stays at the template's cocotb 2.0.1, which CI
      uses; the tests pass on 2.0.1 (CI) and 2.1-dev (WSL).

### M0.5: SRAM smoke test on cmos5l (by 2026-09-28, runs alongside the start of M1)

Exit: a minimal design containing `RM_IHPSG13_1P_512x16_c2_bm_bist` has been
pushed through the TT `gds` workflow on branch `sram-smoke`, and the full
precheck output is posted in the Tiny Tapeout Discord thread, pass or fail.

Why now: on 2026-09-16 Matt Venn (Tiny Tapeout) said TT should be able to
handle macros, that precheck DRC issues still exist on SG13G2, and that he has
not tried CMOS5L. Any fix on their side takes calendar time, so the first
failing run has to exist in September, not at the October gate. Being the
first public cmos5l SRAM example is also worth doing in its own right.

- [x] (2026-09-17, on `sram-smoke`) Opus: branch `sram-smoke`. Vendor the macro views (GDS, LEF, the three
      lib corners, CDL, Verilog model) from the pinned IHP-Open-PDK commit named
      in `docs/tt_cmos5l_facts.md` into `macro/`, with a README naming the
      commit. Port names come from the macro's Verilog model, not from memory.
- [x] (2026-09-17, on `sram-smoke`) Opus: `src/loom_imem_macro.v` wrapping the macro behind the `loom_imem`
      interface (this file becomes the MACRO backend later), BIST and bit-mask
      pins tied off as the model requires, plus a pin-level test top that can
      write and read every word through the TT pins.
- [x] (2026-09-17, on `sram-smoke`, 5 of 5 pass) Opus: cocotb test against the macro's Verilog model: walking ones,
      address uniqueness, full 512 x 16 sweep.
- [x] (2026-09-17, on `sram-smoke`) Opus: `src/config.json` macro keys from the `tt_um_urish_sram_test` recipe
      (`MACROS`, `PDN_MACRO_CONNECTIONS`, `PDN_CFG` with the Metal4 connection,
      `MAGIC_EXT_ABSTRACT_CELLS`, `ERROR_ON_MAGIC_DRC: false`) with the PDN
      stripe pitch matched to the macro's power pins. Allowed on this branch
      only, under D-015.
- [x] 2026-09-18: hardened and prechecked on the eighth CI run (565673f, run
      35377845679): gds, all nine precheck checks, gl_test and viewer pass.
      Recipe in `docs/tt_cmos5l_facts.md` section 11, decision D-020.
- [ ] Thomas: post the outcome in the Discord thread (draft in the vault
      outreach note), record the outcome in `docs/AREA.md` and in
      `docs/tt_cmos5l_facts.md` section 9.
- [ ] If Ken's config becomes public, diff it against ours before a second try.

Timebox: two sessions. If it fails for reasons on Tiny Tapeout's side, stop,
report, and wait for their fix. M1 proceeds on the flop memory regardless, and
the M2 gate rules do not change.

### M1: core runs firmware (by 2026-10-05)

Exit: a UART TX written in Loom assembly runs on the RTL core, decoded by the
same cocotb UART model as M0; first synthesis numbers recorded.

- [x] 2026-09-17: `docs/SEMANTICS.md`, the cycle-exact contract for RTL and
      golden model (slot timing, visibility rules, ticks, waits, pins, run
      control, retire record).
- [ ] `isa/isa.yaml` v1.0 frozen. Every mnemonic, encoding, flag effect, and
      timing class from `docs/ARCHITECTURE.md` section 11. Frozen means changes
      need a `DECISIONS.md` entry. (Now 0.4.0: 64 instructions, no overlaps,
      75.8 percent of the encoding space used; 0.4.0 added `SETP ... D`.)
- [x] 2026-09-17: `tools/loomisa`, the only parser of `isa.yaml`: encode,
      decode, overlap check, and generators for `src/loom_decode.v` (the
      decoder module itself, so RTL never hand-decodes), `src/loom_isa.vh` and
      `docs/ISA.md`. 29 tests. CI job `isa-and-tools` fails on stale files.
- [x] 2026-09-17: `tools/loomasm`: two-pass assembler (labels, expressions,
      `.thread/.org/.equ/.pins/.word/.csr/.tick/.deadline_check`, pseudo-ops,
      symbolic operand names taken from `isa.yaml` enums), JSON image, listing,
      disassembler, and the deadline checker (interprocedural through
      CALL/RET; infeasible = error, unbounded = warning; `SETD m` credited;
      `WAITD 0` transparent; limits in `tools/loomasm/README.md`). 232 tests.
      `firmware/uart_hello.loom` (M1 acceptance program) and `uart_tx.loom`
      both prove feasible with 410 clocks of worst-case slack.
- [x] 2026-09-17: `tools/loomsim`: cycle-accurate Python golden model written
      from `docs/SEMANTICS.md` alone (its author was not allowed to read the
      RTL): pipeline and slot validity, shared-state visibility with a pending
      commit list, SFLAGS forwarding, tick generators, waits and timeouts, pin
      index space and synchroniser, run control, host actions, retire record,
      FIFOs behind a feature flag, CLI. 318 tests, including four that pin the
      slot-grid timing property over 101 edges. Its twelve spec questions are
      resolved in `docs/spec-questions/loomsim.md` and folded into SEMANTICS,
      D-016 and D-017.
- [x] 2026-09-17: M1 RTL, written from `docs/SEMANTICS.md` alone (its author
      was not allowed to read the golden model): `loom_core` (barrel pipeline,
      SFLAGS forwarding, waits, run control, retire record), `loom_regfile`,
      `loom_alu`, `loom_timer`, `loom_pins`, `loom_imem` (flops, macro-ready
      ports), `loom_spi_host`, `loom_host_ctl` (CTRL, IMEM, DEBUG, STEP),
      `loom_top`, pad-map-only `tt_um_loom`. Every decode signal comes from the
      generated `loom_decode`. 42 cocotb tests, all driven through the pins
      over SPI so they also run at gate level; `firmware`-style UART program
      sends "LOOM" with frame starts exactly 4340 clocks apart. Verilator
      `-Wall` clean, Yosys `check -assert` clean. Interfaces in
      `docs/INTERFACES.md`; its spec questions in `docs/spec-questions/rtl.md`.
- [ ] Verification L1 unit tests for regfile, ALU, timer, pins; L2 directed
      tests generated from `isa.yaml` (at least one per mnemonic) passing on
      Icarus; first constrained-random co-sim run (1000 programs) passing.
      Progress 2026-09-18: co-simulation is in (`tools/loomgen`, 120 generator
      tests; `test/test_cosim.py` compares RTL and golden model on every cycle:
      retire record, pads, guards, slot-grid PC rule, periodic full state).
      Default run: 12 backdoor seeds x 4000 cycles plus 2 SPI-loaded seeds, 24 s,
      **zero divergences** between the independently written RTL and model.
      Fault injection: an inverted SUB carry and a one-step-late tick were both
      caught in the first seed. Still open: 1000-program run, coverage holes
      (57 reachable bins: per-thread mnemonic bins, ten flag outcomes, BNC not
      taken, CSRW NOW, WAITS over CLR; unbuilt instructions should be marked
      unreachable rather than counted).
- [ ] `firmware/uart_tx.loom` passes the L3 UART test at 115200 and 1 Mbaud.
- [x] 2026-09-18: first hardening of the M1 core (CI run 35272974272): DRC,
      LVS and antenna clean, precheck and gate-level test pass, but 78.8
      percent utilisation, +1.45 ns setup slack at the typical corner and
      -9.9 ns at the slow corner. Numbers in `docs/AREA.md`; critical path and
      the planned fix in D-019; CI cost fix in D-018.
- [ ] Fable review: ISA freeze, area numbers, decide FIFO depth.

### M2: host interface and the three required protocols (by 2026-10-19)

Exit: UART RX/TX, SPI master and slave, I2C master all pass their L3 tests with
data moving through the SPI host port. (The original criterion also asked for an
FPGA prototype running the same tests; D-024 dropped it on 2026-09-21.)
**Met 2026-09-21.**

- [x] 2026-09-18: D-019 built. Four self-rotating one-hot rings replace the
      decoded W-stage thread (Yosys merges identical flops, so the replicas
      are independent rings). Generic netlist: thread-select cone depth 22 to
      5 cells, worst fanout 308 to 33; core 7,807 to 6,512 cells. Co-sim still
      zero divergences (plus 40 extra seeds). Real slack comes from the next
      hardening. Area and timing before features (M1 left 79 percent
      utilisation and +1.45 ns typical slack); then re-harden. M2 features (FIFOs, bit
      engines, about 80-100K um2) do not fit until the memory decision frees
      area, so the memory gate below is also the area gate.
- [x] 2026-09-18: `docs/SEMANTICS.md` M2 text: FIFOs with blocking PUSH/POP
      and host-side rules (6.7), WAITB, the host interrupt (6.8), bit engine
      manual mode with NRZ, INV, DIR, CNT-as-loop-counter and serial CRC
      (6.9), deadline-latched `SETP ... D` (6.10), CAPS and BADOP bits. The
      ISA 0.4.0 edits it needs (SETP `D` field, SHO/SHI set Z, canonical CRC
      presets) land together with the M2 RTL. Auto mode, NRZI, Manchester and
      stuffing are specified before M3.
- [x] `loom_spi_host` + `loom_host_ctl`: full `docs/HOST_PROTOCOL.md` including
      the debug space, single-step, IRQ. 2026-09-18: FIFO space and IRQ
      built. Every host write now commits at edge E+4 after the word's last
      SCK rise is sampled (measured on twenty paths; IRQ_EN/IRQ_EN2 were one
      edge early and are fixed); rule written into HOST_PROTOCOL; `test_irq`
      5 of 5.
- [x] 2026-09-18: `loom_fifo` x 8, `PUSH`/`POP`, `WAITB`, host FIFO space
      (peek at load, pop at word end), BADOP[14], CTRL.RESET emptying: 8 cocotb
      tests. Generic netlist +2,274 cells, +619 flops.
- [x] 2026-09-18: bit engine manual mode (`loom_be.v`): `SHO`/`SHI`, SR/CNT
      with Z, left-aligned serial CRC matching the catalogue check values for
      the USB CRC5/CRC16, CAN CRC15 and SMBus CRC-8 presets, NRZ only.
- [x] 2026-09-18: deadline-latched `SETP ... D` (SEMANTICS 6.10, D-016): at a
      433.5-clock tick every edge lands exactly on a tick edge (gaps 433 and
      434 only), where plain `SETP` stays on the 4-clock slot grid; 8 tests.
      CAPS reports FIFO, bit engine and SETP D; VERSION 0x0002. 73 cocotb
      tests. Co-simulation still avoids the M2 instructions until the golden
      model's M2 branch is merged.
- [x] 2026-09-18: `tools/loomhost`: protocol encoder, `Loom` API, transports
      (`ModelTransport` over the golden model as an executable reference of
      the host protocol, `PicoTransport`, `TTBoardTransport` using the RP2040's
      SPI0), MicroPython side in `tools/loomhost/micropython/`, CLI.
      2026-09-19: `SimTransport` too, which moves host bytes over the RTL's
      own SPI pads as one more pin model of the cocotb bench, so the host
      library drives the RTL exactly as it drives the model.
- [x] Firmware: `uart_rx`, `spi_master`, `spi_slave`, `i2c_master`. Each with an
      L3 test against a Python reference model, including error cases (framing
      error, NACK, clock stretching). 2026-09-18: `uart_tx_fifo`, `uart_rx`,
      `spi_master`, `i2c_master` pass end to end on the golden model with
      `tools/protomodels` (framing error, NACK and clock stretching
      included). The short start bit after idle in `uart_tx.loom` (firmware
      spec question 8) is fixed. 2026-09-19: `spi_slave.loom` (modes 0 and 3,
      MSB first, 50 words, `.tick 32`) and **the same test bodies on the
      RTL**: `test/rtl_bench.py` gives the RTL the interface of the model's
      bench, so the unchanged scenarios and the unchanged `tools/protomodels`
      models run on both, with the program and the data going through the SPI
      pads (`SimTransport`). 37 scenarios on the model, 29 of them on the RTL
      (the 8 left out are slow 115200-baud and mode-sweep cases, marked with
      the reason); no divergence between the two sides.
- [x] ~~FPGA: `fpga/icebreaker/` build with Yosys + nextpnr, host over Pico SPI,
      L3 tests re-run on hardware through `loomhost` (same scripts). The
      macro does not exist on the FPGA: build `tt_um_loom` with
      `IMEM_IMPL "FLOPS"` (or add an iCE40 block-RAM backend to `loom_imem`).
      2026-09-19: confirmed that the template's own `fpga` workflow cannot do
      it (run 35478423175: it reads the `info.yaml` source list with no
      defines and stops at "Module `RM_IHPSG13_1P_512x16_c2_bm_bist`
      referenced in module `loom_imem_macro`"), so the FPGA build is ours to
      write, with a top that sets `IMEM_IMPL`. Hardware time needs Thomas.
      2026-09-21: **the full design does not fit the iCEBreaker.** Synthesis
      for the iCE40UP5K needs 7,732 LUT4 against 5,280 (the instruction memory
      does go to block RAM; the gap is logic, and no build knob closes it),
      so `fpga/icebreaker/` stays as the measured attempt and the pin-map
      template. The same RTL on an ECP5-25F uses 32 per cent of the LUTs and
      closes at 47 MHz.~~ **Dropped 2026-09-21 (D-024, Thomas's call):** no
      FPGA before silicon; verification rests on co-simulation, gate level,
      formal and mutation, and the write-up says so.
- [x] Memory decision taken early, 2026-09-18 (D-020): the 512x16 SRAM macro,
      with the latch array as fallback. Remaining conditions: Tiny Tapeout's
      view of the overlap waiver and power-script wrapper, and Jane Street's
      answer on macros. The third, a 6x4 hardening of the real core with the
      macro, is met (2026-09-19, run 35419160398: precheck pass, 51.5 percent,
      +6.21 ns typical).
      2026-09-18: integrated on branch `macro-core` (D-021): `loom_imem`
      `IMPL "MACRO"` by default, FLOPS kept and tested (`test_flops.py`),
      the recipe in `src/config.json` with the macro FS at (12, 40); Yosys
      generic 33,425 -> 19,456 cells, 7,138 -> 3,027 flops. The first 6x4
      hardening with the macro was started from that branch.
      Original gate text, kept for the record: trial hardening of
      `RM_IHPSG13_1P_512x16_c2_bm_bist` (16 bits wide, 236.80 x 191.34 um)
      following the `tt_um_urish_sram_test` recipe (`MACROS`, custom
      `pdn_cfg.tcl` with the Metal4 macro connection, `MAGIC_EXT_ABSTRACT_CELLS`,
      `ERROR_ON_MAGIC_DRC: false`) with the PDN stripe pitch tuned to the
      macro's power-pin pitch (the approach a community member reportedly has
      working on cmos5l; ask "Ken" on the TT Discord for his config once
      public), alongside the FLOPS-256 run. The gate is only passed by a run
      that also clears the TT **precheck**, which macros currently fail; if
      precheck is still failing at the gate, take the latch array (option 3 in
      ARCHITECTURE 12, about 140K um2 smaller than the M1 flops) rather than
      FLOPS, and keep the macro branch alive until M4. Results in
      `docs/AREA.md`; Jane Street's answer on macro acceptance in hand; record
      the pick in `docs/DECISIONS.md`.
- [x] 2026-09-22, Fable review (`docs/reviews/m2-review.md`, architect's
      answer): M2 met. Decisions D-025 to D-030; M3 and M4 below rewritten.

### M3: bit engine encoders, data memory, the M3 protocols (by 2026-11-01)

Rewritten at the M2 review (2026-09-22, D-025 to D-030). The original exit's
formal and mutation items were met in M2. Every hardware change below is one
slice, hardened alone and judged by D-025 (detailed routing under 4 hours,
Metal3 overflow the early warning).

Exit: slices A and B hardened inside the D-025 budget; `ws2812`, `ps2_host`,
`jtag_master`, `swd_master`, `i2c_slave_eeprom` and `usb_ls_device` pass
their L3 tests on the golden model and on the RTL; ISO-1 attempted and its
result recorded, bounded or proved.

- [x] D-028 (the host's TD write leaves rule 2; Thomas delegated the call,
      Fable took it 2026-09-22). Done the same day: SEMANTICS 6.10,
      HOST_PROTOCOL, model, `loom_timer`, regression tests on both sides,
      formal TIMER-2 proved. Open: its hardening, which is the slow-corner
      measurement and sets the baseline the slices are read against: run
      35773244433 was cancelled at 54 minutes by a push that carried a local
      commit touching `src/loom_isa.vh` (the trap is now in CLAUDE.md); run
      35779039938 on e64f18a, the same netlist, started 20:15 UTC and passed
      every job on 2026-09-23: routing 2 h 57 min, Metal3 overflow 1,248
      (the lowest yet), typ +3.56 ns, slow -6.36 ns on a new worst path
      (host debug thread select to `pin_oe_reg[6]`); D-031 proposed.
- [x] ~~One session: can LibreLane run locally (the Docker image in `CLAUDE.md`,
      the pinned PDK) to the end of global routing and stop? Record the answer
      in `docs/tt_cmos5l_facts.md`. If yes, every slice reads its overflow
      there before it goes to CI.~~ **Dropped 2026-09-27 (D-032):** with slice
      C not built no slice is left to pre-check; kept only for a bug fix
      after the freeze, should one need it. What it takes, from
      `tt-gds-action@ihp-cmos5l`:
      `pip install librelane==3.1.0.dev3`, tt-support-tools branch
      `ihp-sg13cmos5l`, the PDK from the action's `install_sg13cmos5l.sh`,
      and Docker reachable from WSL for LibreLane's container; then
      LibreLane's `--to` on the config `tt_tool.py --harden --ihp` writes.
- [x] 2026-09-22: SEMANTICS 6.9.1 (D-026 slice A): NRZI, Manchester as two
      `SHO` per bit, USB and CAN stuffing and destuffing with a uniform run
      rule, the T flag, the differential output bit, the encoder state at
      debug 0x27, `CAPS[9]`. ARCHITECTURE 8.1 kept in step.
- [x] Slice A: 2026-09-22, RTL and golden model written from that text by
      two agents that never saw each other's code (spec questions and
      rulings in `docs/spec-questions/{rtl,loomsim}-m3a.md`); L1-BE-ENC and
      L1-BE-STUFF on both sides (8 cocotb, 67 model tests); the
      co-simulation generator drives `ENC`, `STUFF` and `DIFF` with 25 new
      coverage bins and finds no divergence; generic synthesis +686 cells,
      +61 flops, longest path unchanged (`docs/AREA.md`). Hardened
      2026-09-23 (run 35812463112): every job passed, routing 3 h 27 min,
      Metal3 overflow 2,924, typ +4.80 ns, slow -4.04 ns; stays under D-025.
- [x] 2026-09-22: firmware with no RTL, by an agent in parallel with slice A:
      `ws2812` (`SETP ... D` pulses, every edge clock-exact), `ps2_host`,
      `jtag_master` (IDCODE read), `swd_master` (DPIDR read, bidirectional
      turnaround), each with a `protomodels` model and an L3 test on the
      model and on the RTL: 23 new RTL scenarios, no divergence anywhere.
      The checker gained `.bounded "<reason>"` for a `PUSH`/`POP` the author
      has discharged by hand (ws2812's byte fetch inside a frame; the listing
      prints the declaration, `docs/spec-questions/firmware-m3.md` item 1).
- [x] 2026-09-22: ISO-1 (thread isolation) **proved unbounded** by `abc pdr`
      (35 min) on a two-copy miter of `loom_core` + `loom_pins`, thread 0's
      whole state compared every cycle, with the host debug port quiet;
      depth-24 BMC cross-check, 9 cover points. WAIT-1A (the completion
      rule) proved, WAIT-1's bound checked to depth 40. Findings F-4 and F-5
      are wording corrections (`formal/README.md`); BUGS 6 is an
      observation from the same work. One formal agent, one run.
      2026-09-23, F-7: the miter predated slice B and compared none of its
      state or a thread's stores; extended (99 assertions, 11 covers) and
      proved for all four threads, thread 0 in 33 min.
- [x] 2026-09-22: SEMANTICS 6.11 and `isa.yaml` for D-027: `LD`/`ST` as
      two-slot instructions on the instruction memory through the thread's
      own fetch cycle (text in 6.11, state in section 5, debug 0x28, the
      completion slot's retire record in section 8); `isa.yaml` timing class
      `two_slot`, the deadline checker prices them at two slots (test added),
      generated files refreshed. Data placement uses the existing `.org` and
      `.word`; the host's existing IMEM commands load and dump an image.
- [x] Slice B: 2026-09-22, RTL and model written from 6.11 by two agents
      (per-thread held access after the model author's question 1; 14
      cocotb and 47 model tests; the generator addresses a data window;
      generic synthesis +593 cells, +136 flops in `loom_core`). Hardened
      2026-09-23 (run 35871222851 on 54ebaa1): every job passed, routing
      3 h 29 min, Metal3 overflow 2,252, typ +3.56 ns, slow -6.08 ns,
      54.7 per cent; stays under D-025, and meets the bar below for slice C.
      Two formal properties (ISA-2A/2C, WAIT-1A) had to learn that the
      completion slot decodes nothing; the design was right.
- [x] D-031 (Fable's proposal after D-028's reading): the host's debug
      thread select becomes a one-hot register in `loom_host_ctl`, so the
      timers' host write enables are ANDs with a flop instead of a 2-bit
      compare in the slow-corner cone. Built 2026-09-23 (generic synthesis
      -156 cells, +2 flops; check_all and the whole formal suite green).
      Hardened 2026-09-24 (run 35940928210): every job passed, routing
      3 h 54 min, Metal3 overflow 1,945, typ +5.38 ns, slow -3.53 ns (from
      -6.08); stays. The gds job took 5 h 02 min, the longest yet.
- [x] Firmware on slice A and B: `i2c_slave_eeprom` (24C02-style, 256 bytes
      in an unused quarter, L3-I2C-S), `usb_ls_device` in manual mode with a
      Python host model, enumeration to SET_ADDRESS and one HID report
      (L3-USB-LS), `can_loopback` with stuffing and CRC15 (L3-CAN). Done
      2026-09-23 by two agents, on both backends with no divergence.
      `usb_ls_device` enumerates as a HID boot mouse (device, configuration
      and report descriptors, SET_ADDRESS after its status stage,
      SET_CONFIGURATION, interrupt IN with host-pushed reports, STALL for
      the rest) and meets every USB 2.0 limit it is checked against
      (response 4.56 to 4.74 bit times of 2 to 6.5), in 511 of the 512
      words, so it runs alone in thread 0. `i2c_slave_eeprom` (239 words
      with its data) at 100 and 400 kHz with no clock stretching;
      `can_loopback` (TX thread 0, RX thread 1 that ACKs and reports CRC,
      stuff, form and no-ACK errors) at 125 and 500 kbit/s. Spec questions
      8 to 16 of `docs/spec-questions/firmware-m3.md` ruled; the text fixes
      (SEMANTICS 4, 6.9, 6.9.1, `CRCI` in `isa.yaml`) came with them.
- [x] 2026-11-01, slice C decided by the numbers: auto mode in the
      slot-injected shape (D-026) only if slice B's hardening shows Metal3
      overflow under 3,500 and detailed routing under 3 h 45 min, and Thomas
      wants it. If built: SEMANTICS text, model, RTL, co-simulation,
      hardening, all before 2026-11-08. Input from the firmware: slice B's
      numbers meet the bar, and USB low speed, the stretch protocol D-029
      kept, meets its timing in manual mode (firmware-m3 item 10), so no
      program on the plan needs auto mode. **Decided 2026-09-27 by Thomas:
      not built (D-032).** D-031's run is the baseline now and routed in 3 h
      54 min, over the bar, and no program needs auto mode. The hardware is
      complete.
- [x] Fable review, M3: the slices' numbers, ISO-1's state, the freeze commit.
      Brief written 2026-09-27 (`docs/reviews/m3-review.md`: state, numbers,
      six questions, recommendations); Thomas starts the session. Done
      2026-09-28 in the directing session at Thomas's request, so not an
      independent second opinion (the review says so): M3 met and closed;
      D-033 (freeze date kept, early evidence, final-run fallback order,
      no pinning, release assets) and D-034 (8x4 on the organisers'
      confirmation, proposed); two new items, the four-protocol demo below
      and the v3 host transfer before submission.

### M4: RTL freeze and the evidence (freeze 2026-11-08; by 2026-12-01)

Exit: RTL frozen on 2026-11-08 and the final `gds` run of the freeze commit
finished inside six hours; the L3 suite passes at gate level on that netlist;
`docs/VERIFICATION_REPORT.md` complete in draft.

- [ ] 2026-11-08: RTL freeze (D-030). Final `gds` run by hand on the freeze
      commit; if it does not finish inside six hours, re-run it once, then
      run the same flow locally (Tiny Tapeout's local hardening guide), and
      only then take D-031 out (D-033 as amended 2026-10-11; its old second
      step, 8x4, is taken). Record
      the action and tools commits the run used. After the freeze, RTL changes only for a bug found
      by verification, each with a re-hardening. Measured 2026-09-28 (run
      36366875261, the unchanged design again): the flow is deterministic,
      every metric identical, and the runner's speed moved the `gds` job to
      5 h 11 min, 49 minutes inside six hours (`docs/AREA.md`, "The same
      netlist twice"). Its artefacts expire on 2026-12-27, so the freeze run
      is still needed for the submission.
- [x] Manchester loopback at the manual-mode rate (L3-MANCH, in place of the
      10 Mbit target, D-029). Done 2026-09-24 by an agent (finished by the
      director after two stalls): `manchester_loopback.loom`, TX thread 0 and
      RX thread 1, 173 words, 2.083 Mbit/s (TICK 12, the fastest the checker
      proves) and 1 Mbit/s, on both backends; five spec questions ruled in
      `docs/spec-questions/firmware-m4.md`.
- [x] Tools finding T-1 (`docs/VERIFICATION.md`). The checker's sound rule
      (a `SETD` pair's budget less the `SETD`'s phase, bounded by a forward
      pass; 10 tests), 2026-09-24; the six programs that failed it fixed one
      at a time and retested on both backends, and the rule made the
      default, 2026-09-25. Three of the six had real timing faults, each now
      caught by a new test that measures every edge (`uart_tx_fifo`,
      `jtag_master`, `swd_master`); `spi_slave` no longer keeps a schedule;
      `can_loopback` and `usb_ls_device` were right at run time and now say
      so in a form the checker can prove.
- [ ] Firmware and tools continue to 2026-12-01 (no hardening, D-018): the
      remaining L3 cases, the slow 115200-baud and mode-sweep scenarios on
      the RTL (done 2026-09-24: all 14 `model_only` scenarios pass on the
      RTL with `LOOM_FW_SET=model_only` in `test/test_fw.py`, 351 s; repeated
      2026-09-26 at 2c8fa48, after the T-1 firmware fixes: 14 of 14, 256 s),
      the two open timer mutants closed (done: one by D-028, the
      other killed 2026-09-24 by a `test_mem` check once slice B made it
      reachable, with `test_mem` added to the mutation ladder).
      Two tools items from the M3 firmware rulings, both done 2026-09-24:
      the model backend fails a scenario that fetches or `LD`s a word the
      image never loaded (firmware-m3 item 9, the check `test/tb.v` makes
      on the RTL), and the assembler's listing marks a thread whose reset
      vector holds another section's word or data (item 16).
- [x] Mutation re-run on the freeze commit. The 99.7 per cent in M2 was
      measured on the M2 RTL; slices A and B, D-028 and D-031 have changed
      `loom_core`, `loom_timer`, `loom_be` and `loom_host_ctl` since, and a
      mutant's id carries its line number (`tools/mutate/operators.py`), so
      every recorded equivalent below a changed line in `loom_core` is
      already keyed to the wrong line. Re-run the campaign on the frozen RTL,
      re-key `equivalents.json` (each reason re-checked, not copied), and
      quote that score in the report. Keys done 2026-09-27: `python -m
      tools.mutate rekey` against the M2 pass's saved results carried all 44
      by exact line text to d1ea0ac's `src/` (28 same, 16 moved in
      `loom_core` and `loom_timer`, none dropped), which D-032 makes the
      final RTL unless a bug fix changes it. Every reason re-read the same
      day against that source and each still holds: the 16 moved ones (the
      `infl` gate, W-stage payload reset values read only through `w_valid`,
      a lint sink, the latch's far half-window edge, `TICK_SEEN`'s reset
      value) and the 28 in `loom_fifo`, `loom_pins` and `loom_spi_host`,
      whose files are unchanged since the pass and whose outside assumptions
      (`loom_host_ctl` acting on `byte_done` only inside a transaction, the
      FIFO parameters) still hold. Run 2026-09-29 (D-033, on d1ea0ac): 911
      mutants, 99.9 per cent killed with 60 equivalents set aside; 26 new
      equivalents documented, eleven holes closed by new tests (seven about
      threads 1 to 3), and one open survivor that led to BUGS 11, a real
      RTL/spec divergence at debug 0x28 (`docs/VERIFICATION.md`,
      freeze-time run). Fixed 2026-10-05 at Thomas's go-ahead (the RTL
      follows `MEM_LD`; four flops fewer), re-verified on both backends and
      in formal, and hardened by the fix's own `gds` run (37475045879:
      every job passed, gate level 109 of 109, detailed routing 3 h 25 min,
      the job 4 h 43 min, slow corner still about 42 MHz). e52759a's `src/`
      is the new freeze candidate; that run's artefacts expire on
      2027-01-04, so the freeze or M6 run is still the one the submission
      points at.
- [ ] `docs/VERIFICATION_REPORT.md` drafted from what exists: the bug ledger,
      the mutation table, the formal findings, the routing budget, D-024's
      statement that nothing ran on hardware and what stands in for it.
      Started 2026-09-22: sections 1 to 3 and 5 to 7 describe `main` after
      the M2 review; sections 4 (evidence by layer) and 8 (what the AI did)
      are outlines to fill at the freeze; updated with each slice.
- [x] If the `gds` artefact includes SDF (checked 2026-09-24: it does, the
      `GDS_logs` artifact carries `runs/wokwi/final/sdf/` for all three
      corners, run 35940928210): one timing-annotated gate-level run of the
      L3 suite at the typical corner, recorded as PHY-GL-SDF. Checked
      2026-09-24: Icarus annotates the cells (not the SRAM macro, which
      `scripts/gl/sdf_filter.py` drops), ignores timing checks, and runs about
      1.9 s per simulated microsecond with cell delays, so the whole L3 suite
      (181 ms) would take days; a smoke test passed (`test_mem`, 330 us, 11
      min; `docs/tt_cmos5l_facts.md` section 12). What remains is a chosen
      subset: one scenario per protocol, run overnight on the freeze netlist.
      Done 2026-10-07 on the 8x4 netlist (run 37547764383, the freeze
      candidate): 14 of 14 passed, one scenario per protocol plus the
      four-at-once demo, in 58 minutes (PHY-GL-SDF, VERIFICATION L5).
- [ ] Timing as stated in the datasheet: 50 MHz at the typical corner and the
      measured slow-corner clock, both with their slack.
- [x] Four protocols at once (M3 review): four programs on four threads,
      pins remapped so they do not collide, each protocol's timing checked
      on the RTL against its single-thread run. The claim that one thread
      cannot disturb another's timing is proved (ISO-1) and tested with
      synthetic loops, but no test runs real protocols side by side. Before
      the firmware freeze; no hardware change. Done 2026-10-06:
      `tools/tests/test_fw_four_at_once.py`, UART TX, SPI master, I2C master
      and WS2812 on threads 0 to 3, each the shipped program with only its
      thread and pins changed; every run makes the same host transactions
      and differs only in the RUN mask, and each protocol's edges are the
      same clocks with all four running as alone, on the model and on the
      RTL (70 s).
- [x] 8x4, when the organisers confirm it for the shuttle (D-034, adopted 2026-10-06 by Thomas, who took the organisers' 2026-09-28 answer as the confirmation; switched on main the same day; run 37547764383 passed every job, overflow 48, routing 2 h 52 min, the job 4 h 04 min, slow corner about 43 MHz; fdd16ef is the freeze candidate, its artefacts expire 2027-01-04): a DECISIONS entry
      and the `tiles` line on main (with the stale comment above it in
      `info.yaml`); the branch run 36427897067 already passed every job at
      8x4 with the macro and stripe keys unchanged. Its datasheet numbers
      (clock at the slow corner) and AREA's current row change with it.
- [ ] When Tiny Tapeout publishes its 8x4 template for cmos5l: compare the
      tools' 8x4 tile with d66cf17, the version runs 36427897067 and
      37547764383 used (still the latest on 2026-10-11). If anything
      changed, Thomas starts a hardening of main before the freeze, so the
      freeze run holds no surprise. The design passes at 6x4 too (run
      37475045879), so a 6x4 limit is met either way.
- [x] D-035, protocols Loom was not designed for, each to the shipped
      programs' bar (`--strict`, a reference model from the specification,
      L3 on both backends, a PHY-GL-SDF scenario, a README row, a header
      saying when it was written and what hardware it reuses): 1-Wire
      master and device; LIN master and auto-baud slave; NEC infrared
      transmitter and receiver; HDLC transmitter and receiver. Then, as
      time allows, DShot600, DMX512 and Wiegand. Started 2026-10-11, one
      agent per protocol in its own worktree. Done 2026-10-27: all four
      integrated (7daa439, fd74668, d38284c, 2c09f1a), the README section
      on them, PHY-GL-SDF 16 of 16 with the changed common programs
      (VERIFICATION L5). DShot600, DMX512 and Wiegand were not started
      then; they are the next item.
- [x] D-035, second batch, to the same bar: a DShot600 transmitter (and
      bidirectional telemetry if it fits); a DMX512 controller and fixture
      (ANSI E1.11); a Wiegand reader and panel. Thomas asked for them on
      2026-10-28; one agent per protocol in its own worktree
      (`tt_um_loom_fw7_{dshot,dmx,wieg}`, from acf8487), run by the nightly
      task, then integrated with the README section, the recounts and
      PHY-GL-SDF as the first batch was. Before the firmware freeze.
      Done 2026-10-29 in one nightly run: Wiegand (589cc04), DMX512
      (1357da1) and DShot600 with bidirectional telemetry (e1bc73e), each
      green on both backends within 0.6 h of its agent's start; the
      README section, info.md and the recounts; PHY-GL-SDF 6 of 6 on the
      8x4 netlist (VERIFICATION L5).
- [x] D-035, the common-settings gaps: the SPI slave in modes 1 and 2; the
      I2C master at exactly 100 and 400 kHz, checked against UM10204's
      timing; a UART baud-rate table; builds of the UART, SPI and I2C
      programs for Tiny Tapeout's recommended Pmod pinouts. Done
      2026-10-11: the SPI slave in all four modes (a falling-edge copy of
      its loop, picked with r5 = 1; BUGS 12 found on the way); the I2C
      master meets every UM10204 table 10 bound at 100 kHz in standard mode
      and at 390.6 kHz in fast mode (r5 = 1), measured on the pins on both
      backends (BUGS 13; 400 kHz itself needs a 125-clock period, which
      the 4-clock slot grid cannot give); the UART rate table, from
      `tools.loomhost.rates.tick`, swept on the model from 9600 baud to
      1 Mbaud (transmitter) and 460800 baud (receiver); the Pmod builds:
      the assembler's `--pin NAME=PIN` moves a program's `.pins` without
      editing it, `pin()`, `min()` and `max()` let a program derive what
      depends on its pins, `uart_tx_fifo`, `i2c_master` and `spi_master`
      now do, and `tools/tests/test_fw_pmod.py` runs UART on the demo
      board's own link and the UART Pmod, I2C on the I2C Pmod and the SPI
      master reading a flash's JEDEC ID on the SPI Pmod, on both backends.
      The PHY-GL-SDF scenarios of the changed programs are re-run with the
      D-035 programs at the end.
- [ ] Firmware freeze 2026-12-01.

### M5: documentation and submission package (by 2026-12-20)

- [x] `docs/info.md` (Tiny Tapeout datasheet page) complete with pinout,
      how-to-test, external hardware. Rewritten 2026-09-26 for the design as
      built; the pinout lives in `info.yaml` and is current. The design is
      complete (D-032); revisit at the freeze only if a bug fix changes it.
- [x] Host transfer for the v3 demo board (RP2350B): its pin map is not the
      RP2040's, so the SPI0 function set of D-012 does not carry over
      (`docs/tt_cmos5l_facts.md` section 5). Done 2026-10-07: `tt_helper.py`
      reads the pins from the firmware's `GPIOMap`, keeps SPI0 on the RP2040
      board and bit-bangs SPI mode 0 on v3 (GP40, MISO, is an SPI1 pin).
      Tested in simulation only: 15 tool tests against a checking SPI slave,
      and `test_ttboard_helper_v3_bitbang` / `_rp2040_spi0` in
      `test/test_host.py` run the helper's own code against the RTL host port
      at the protocol's minimum timing. A first run on a real v3 board is
      still wanted when one is available.
- [x] `README.md`: architecture, why it is different, results table (area,
      clock, protocols, coverage, mutation score, formal properties), how to
      build, how to program, honest limitations. Rewritten 2026-12-15 for the
      adopted receiver; not yet published to `main`.
- [x] `docs/VERIFICATION_REPORT.md`: numbers, bug ledger, what AI did and how
      it was checked (with `docs/writeup/AI_USE.md`). Not yet published to `main`.
- [x] Demo material (no FPGA, D-024): the assembler listing with slot
      annotations, waveforms from the RTL L3 runs (the 433- and 434-clock
      `SETP ... D` edges at a 433.5-clock tick), the gate-level log, the
      mutation table. In `docs/demo/` (LISTINGS, WAVES, the receiver's frame
      trace), `docs/reviews/d037-gate7-results.txt` and `docs/VERIFICATION.md` L7.
- [ ] Tag `v1.0-rc1`; final `gds` run archived as a release asset (D-033:
      `tt_submission`, `gds_render`, `precheck_reports`,
      `gatelevel_test_results` and the metrics the report quotes, as soon as
      the freeze run passes; the M6 run's the same way at `v1.0`).

### M6: submit (by 2027-01-11)

- [ ] Fresh clone builds green: `test`, `gds`, `docs`, precheck, `gl_test`.
- [ ] Submit through the Jane Street form when it appears (they said it will
      be added to the blog page), and to Tiny Tapeout as instructed.
- [ ] Tag `v1.0`. Buffer until 2027-01-18.

## Roles

- **Thomas**: owner. Signs up, owns the GitHub repo and CI, runs the FPGA and
  bench work, reviews every ISA change, writes the human parts of the writeup,
  makes the M2 memory decision, does all Tiny Tapeout and Jane Street
  communication (`asic-competition@janestreet.com`).
- **Opus 5 sessions**: implement RTL, tools, firmware, tests, formal, in the
  order above. Read `CLAUDE.md` first every session. Never change
  `isa/isa.yaml` after M1 without a DECISIONS entry. Log every bug found by
  verification in `docs/BUGS.md` with the layer that caught it.
- **Fable 5.1**: milestone reviews (M1, M2, M3), architecture changes,
  disputes. Ask for a review by opening a session with "Loom Mx review".
- **Team**: none. Thomas is working solo (decided 2026-09-15, D-013). Jane
  Street recommends teams, so the plan compensates by keeping the AI split
  strict, cutting scope at reviews rather than late, and treating every
  stretch protocol as optional. If help appears later it goes on firmware and
  bench work first.

## Risks and what we do about them

| Risk | Likelihood | Mitigation |
|---|---|---|
| Instruction memory too large in flops | high | M1 synth numbers early; three imem options behind one wrapper; 128-entry fallback |
| SRAM macro on cmos5l: reportedly working in the community with a macro-matched PDN, but macros currently fail the TT precheck and no cmos5l example is public | closed 2026-09-28 | decided by M2 gate from a real hardening run that includes precheck, plus Jane Street's answer; FLOPS fallback stays live until macros pass precheck; not assumed anywhere in the core. Closed: every hardening since 2026-09-19 passes precheck with the macro, and the organisers confirmed on 2026-09-28 that a design with it can go on the shuttle (D-020). Left: compare Tiny Tapeout's macro reference template with D-021's recipe when it is public |
| Solo project: no second pair of hands for bench work or reviews | certain | milestones small and green at every session end; scope cut at reviews, never late; stretch protocols optional; Fable reviews are the second opinion |
| Area is 6x4, not the 8x4 the brief first described (about 25 percent less) | certain today | budget written for 6x4; 8x4 is a one-line upgrade if it appears. The organisers' guidance (2026-09-28): keep designing to 6x4 and treat 8x4 as an upgrade if Tiny Tapeout enables it. If it lands before the freeze, harden the unchanged design at 8x4 on a branch and switch only if everything passes with more routing margin (M3 review, question 7). Measured 2026-09-28 (run 36427897067, branch `exp-8x4`): every job passed, `gds` job 4 h 02 min against 5 h 11, overflow 3 against 2,019, slow corner -1.14 ns against -3.53 (`docs/AREA.md`). Switch main when the organisers confirm |
| One fewer routing layer than SG13G2 (`RT_MAX_LAYER = Metal4`) | medium | keep density at or below 60 percent; check congestion at M1 hardening |
| Register-file read mux limits clock | medium | close at 60 MHz target in STA; if needed, split X into two cycles per slot (5-stage, still hazard-free with 4 threads only if we add one bubble; prefer shrinking to 6 registers per thread instead) |
| LibreLane linter (Verilator) rejects code | medium | `verilator --lint-only -Wall` in CI from day one |
| Host SPI sampling errors at high SCK | low | spec SCK <= clk/8; formal SPI-1; test at the limit |
| Scope creep on stretch protocols | high | RTL freeze 2026-11-08 (D-030); USB LS is the only stretch with a fixed slot; slice C not built (D-032), decided under D-025's numbers |
| Semester crunch (564 project, finals) | high | RTL frozen 2026-11-08, before the crunch; November is firmware and the report; December is docs; buffer week before the deadline |
| Model rate limits stall sessions | medium | milestones are small; every session ends with a committed, green state; `CLAUDE.md` explains how to resume |
| TT precheck failures (pin hygiene, unused signals, `ena`) | medium | run precheck on every push from M0 |
| Verification looks impressive but is hollow | medium | mutation testing and a public bug ledger; reviewers can see what was caught and by what |

## Deliverables at submission

1. Public repo, Apache-2.0, green CI, GDS built by the TT action.
2. `docs/info.md` datasheet, README with results, `docs/ARCHITECTURE.md`,
   `docs/ISA.md`, `docs/HOST_PROTOCOL.md`, `docs/VERIFICATION_REPORT.md`,
   `docs/DECISIONS.md`, `docs/BUGS.md`.
3. Tools: assembler with deadline checker, golden model, host library with
   sim/Pico/TT-board transports, mutation tool, codegen.
4. Firmware library: UART, SPI, I2C (master and slave), WS2812, PS/2, JTAG,
   SWD, plus USB LS and CAN as far as they got, each with tests.
5. The iCEBreaker attempt as measured (`fpga/icebreaker/`, D-024); no FPGA
   build and no video.

## Session log

Newest at the bottom. One line per session: date, model, what changed, next step.

- 2026-09-14/15, Fable 5.1: project started. Template imported, architecture
  v0.1, plan, verification plan, host protocol, decision log, ISA seed,
  `CLAUDE.md`, M0 UART-TX RTL + cocotb test (passing in WSL, Verilator lint
  clean), `lint` workflow, `firmware/uart_tx.loom`. Nothing committed yet.
  Next: Thomas signs up and creates the GitHub repo; first Opus session
  confirms M0 in CI and starts M1 with `tools/gen` from `isa/isa.yaml`.
- 2026-09-15, Fable 5.1 (research agent on Opus): `docs/tt_cmos5l_facts.md`
  written from primary sources. Consequences applied: tiles 6x4 (8x4 invalid in
  the flow today), host SPI moved to ui_in[4..6] to match the RP2040's SPI0,
  memory options rewritten with real macro sizes, budget rewritten for 6x4 and
  the Metal4 routing limit. Nothing committed yet.
- 2026-09-17, Fable 5.1: Discord thread outcome recorded (community macro
  reportedly working; Matt Venn: TT should handle macros, precheck DRC issues
  remain on SG13G2, CMOS5L untried). Added M0.5 SRAM smoke test and D-013,
  D-014, D-015. Solo entry noted. Repo still has no commits and no GitHub
  remote: M0 push is the next action, due 2026-09-21.
- 2026-09-17, Fable 5.1: published the repo through Thomas's account at his
  request. First CI run green except `gl_test` (template Makefile missing the
  PDK UDP file, BUGS #2); fixed, verified locally at gate level, pushed. M0
  baseline: 214 synthesised cells, 33 flops, 0.52 percent utilisation on 6x4,
  +13.2 ns setup slack at 20 ns, DRC/LVS/antenna 0, precheck pass. Remaining
  M0 items are Thomas's: sign-up form and the Jane Street email. Next session
  (Opus): M0.5 SRAM smoke test branch, then M1 from `isa/isa.yaml`.
- 2026-09-17, Fable 5.1: Thomas submitted the sign-up form and sent the Jane
  Street email, and asked Fable to continue the work. Wrote
  `docs/SEMANTICS.md` and `tools/loomisa` with the generated decoder (commit
  97a508a). Launched four Opus agents in parallel, each confined to its own
  paths: golden model (`tools/loomsim`), assembler (`tools/loomasm` plus
  `firmware/uart_hello.loom`), M1 RTL (`src/`, `test/`), and the M0.5 SRAM
  smoke test in the worktree `../tt_um_loom_sram` on branch `sram-smoke`. The
  model and RTL agents may not read each other's code. Director integrates,
  reviews and commits; spec questions land in `docs/spec-questions/`.
- 2026-09-17 (later), Fable 5.1: integrated all three. Assembler d39a5c8,
  golden model d37b6a6, M1 RTL 03a1bca (42 pin-level cocotb tests, 615 tool
  tests, lint clean). 21 spec questions from the agents resolved into
  SEMANTICS, HOST_PROTOCOL, D-016 (deadline-latched pin writes, M2) and D-017
  (reset vectors). First synthesis: 27.7K generic cells, half of it the flop
  memory. `sram-smoke`: three fast failures understood (instance path, then
  pdngen cannot stripe a Metal4-pin macro on cmos5l); run 4 without a macro
  grid got past PDN generation. Launched the co-simulation agent
  (`tools/loomgen`, `test/test_cosim.py`): RTL vs model, slot by slot, on
  constrained-random programs, with a rule that every divergence is decided by
  quoting SEMANTICS and logged in `docs/BUGS.md`.
- 2026-09-18, Opus 5 (the owner switched models as planned; the session had
  also hit a usage limit overnight): the co-simulation agent had been killed
  by the limit mid-task; relaunched with its partial files and a progress
  note. M1 core hardened overnight: tape-out clean, 78.8 percent full, +1.45
  ns typical slack (D-019 has the critical path), 4 h 39 min hardening plus
  3 h 27 min precheck (D-018 limits hardening to hardware changes and cancels
  superseded runs). `sram-smoke` run 4 was killed by GitHub's 6-hour limit in
  detailed routing: all 108 macro signal pins are on Metal2 along the macro's
  bottom edge, which the placement put 6 um from the die floor, and the custom
  power script left every standard-cell rail unconnected (654 PSM-0038
  warnings; the standard flow has none). Next: SRAM agent fixes both, with a
  capped router so failures end fast.
- 2026-09-18 (afternoon), Opus 5: all three agents died together to a stream
  stall. Co-simulation was nearly done, so the director finished it (0812cc7:
  generator tests, Makefile wiring, fault-injection proof; zero divergences;
  CI green on GitHub's Icarus). ISA 0.4.0 landed early (c26d022: `SETP ... D`
  encoding with assembler token `D`, SHO/SHI set Z, canonical CRC presets;
  RTL decodes `D` as a plain SETP until M2). Relaunched the SRAM and firmware
  agents with progress-file-first instructions, and started the M2 RTL agent:
  D-019 timing fix first, then FIFOs, host interrupt, manual bit engine and
  deadline-latched SETP, with co-simulation kept green by a generator flag
  until the golden model gets its M2 update. M2 hardening is deliberately
  deferred to the memory decision: at M1 density plus M2 features the block
  would be near 87 percent full.
- 2026-09-18 (night), Opus 5, macro agent on branch `macro-core` (from main
  52ee9f8): the SRAM macro in the real core (D-020, D-021). The views, the
  wrapper, `pdn_cfg.tcl` and the blackbox came over byte-exact from
  `sram-smoke`; `loom_imem` gained `IMPL` (`"MACRO"` by default, the wrapper's
  enable driven by `en` so bubbles do not access the macro; `"FLOPS"` kept);
  `src/config.json` got the recipe with the instance at
  `u_loom.u_imem.g_macro.u_macro.sram`, FS at (12, 40), on the 67.44 um
  stripe grid (the 6x4 core origin is the 2x2's). Yosys generic: 33,425 ->
  19,456 cells, 7,138 -> 3,027 flops; the FLOPS 256 variant still gives
  exactly main's numbers. Tests: 512-word expectations (CAPS 0x909A, reset
  vectors 0/128/256/384, walking-one IMEM addressing), co-simulation on the
  macro model, and `test_flops.py` on a second, FLOPS instance in `tb.v`;
  `check_all.sh` green (75 cocotb tests, zero co-simulation divergences).
  Next: read the first 6x4 hardening with the macro (utilisation, the
  macro's 3.7 ns typical / 6.25 ns slow clock-to-output on the D-stage paths,
  illegal-overlap count 5, precheck), then merge `macro-core` into `main`.
- 2026-09-19, Opus 5: the first 6x4 hardening with the macro in the core
  (run 35419160398, `macro-core` d41fe34) passed gds, precheck and viewer:
  utilisation 51.5 percent (was 78.8), setup +6.21 ns typical and +11.07 ns
  fast, -2.07 ns at the slow corner on 23 endpoints (was -9.95 ns on 1,084),
  hold clean everywhere, DRC, LVS and antenna 0 (AREA.md). The macro's slow
  clock-to-output does not matter: its worst path has +2.07 ns at the slow
  corner. The illegal-overlap count read 10, not 5; they are the same four
  stripe crossings as the smoke test, each reported as two boxes (facts 12).
  `gl_test` failed 1 of 15, which was a test bug, not a netlist bug (BUGS 4):
  `test_other_threads_do_not_move_the_edges` never reset thread 1 after
  setting its RESET_PC, so in the 512-word build the thread ran unwritten
  memory at 0x80; RTL decoded the X words quietly, the netlist spread them into
  the pin register. Found by reproducing the job locally (netlist from the
  run, cell models from IHP-Open-PDK at CI's commit) and diffing 982 named
  nets between RTL and gate level clock by clock (facts 12). The test now
  resets the thread and checks the loop ran, and `tb.v` stops any RTL run
  whose valid slot decodes an X word. Merged `macro-core` into `main`.
  The slow-corner group is the deadline-latch fire logic: the host debug
  thread decode fanned out ahead of a 16-bit subtract (D-022 restructures it,
  proven equivalent with Yosys `equiv_*`). The remaining -0.26 ns path is
  `tx_th` fanout through a chain of six `buf_1`; the flow signs off at the
  typical corner only (`TIMING_VIOLATION_CORNERS` `*typ*`), so slow-corner
  closure stays a stretch item with the flow knobs in AREA.md.
- 2026-09-19 (evening), Opus 5, two agents in worktrees: **co-simulation over
  the M2 features** and **the L3 firmware tests on the RTL**, both landed on
  `main` after the director re-ran every check. Co-simulation now builds the
  model from `CTRL.CAPS` instead of generating around the M2 features (the
  `m2_built` flag is gone), generates FIFO, bit-engine and `SETP ... D` code
  with a static no-deadlock rule, drives the host port throughout the two SPI
  seeds (pushes, pops, CTRL writes, all mirrored into the model at the cycle
  the RTL commits them) and compares `HOST_IRQ` every cycle. Coverage 553
  bins, 33 empty, each with a reason. Four of five hand-written M2 mutants die
  at seed 1 (FIFO full off by one, bit-engine shift direction, the `SETP D`
  rule-2 compare, host-side INQ full); the fifth is documented as equivalent
  in practice. Zero divergences. The firmware side gives the RTL the golden
  model's bench interface (`test/rtl_bench.py` + `SimTransport`), so the same
  test bodies and the same `tools/protomodels` models run on both: 37
  scenarios on the model, 29 on the RTL, no divergence, plus the new
  `spi_slave.loom`. Suite 104 cocotb tests and 1,293 tool tests. Two spec
  items came out of it: SEMANTICS 6.7 now names the edge the next FIFO read
  word is loaded at, and the model gained `host_fifo_error()`. M2's exit
  criterion is met except the FPGA box.
- 2026-09-20 (night), Opus 5: the L4 formal agent landed `formal/` (7 sby
  groups, 18 properties, `scripts/formal.sh`, a `formal` CI job) and two of
  the L4 properties turned out to be false. **PIN-1 was a real bug**: an
  open-drain pin could drive high if `OD_MASK` was set after the pin was
  driven, or if `OEP` wrote the enable afterwards, which on a shared bus is an
  electrical fault. Fixed in D-023 by applying the mask at the pads, in RTL,
  model and SEMANTICS 3 together, with regression tests on both sides; the
  property is proved now. TIMER-1 was a wording bug (the deadline compare is a
  half window, so it is not monotone): VERIFICATION and SEMANTICS 4 corrected,
  and SPI-1 gained the assumption it needs (no chip reset inside a host
  transaction, now in HOST_PROTOCOL). Yosys's own Verilog frontend ignores
  `bind` silently, so every proof reads the design through the `slang` plugin.
  **D-022 was reverted**: its hardening (run 35470401774) was killed at
  GitHub's six-hour limit inside detailed routing, and against the run before
  it the two per cent of extra cells had tripled the global router's Metal3
  overflow (1,768 -> 5,776) and taken routing from 3 h 03 min to over 5 h 15
  min. Six hours is a hard budget because Tiny Tapeout re-runs the flow at
  submission, and the slow corner is not a sign-off corner, so the design goes
  back to the shape that hardened in 3 h 53 min (AREA.md has the numbers and
  the cheaper shape to try if slow-corner closure is ever wanted). Also
  confirmed that the template's `fpga` workflow cannot build this design.
- 2026-09-20 (evening), Opus 5: the hardening of that state (run 35524275302,
  main f081f4a) **passed every job**: gds 4 h 45 min, precheck 1 h 47 min,
  `gl_test` 71 of 71 on the widened list in 12.7 minutes, viewer. DRC, LVS and
  antenna 0; the Magic overlap count is still the 10 boxes D-021 watches; typ
  +5.98 ns, slow -2.48 ns on the same 23 endpoints. Detailed routing took
  3 h 37 min with 3,169 Metal3 overflow, against 3 h 03 min and 1,768 for a
  design seventeen cells away, so placement variance alone is worth half an
  hour of routing and the margin under the six-hour limit is one to two hours,
  not three (AREA.md). Mutation round 2 closed the three holes round 1 found
  (`test_debug_register_cross_talk`, `test_csr_tick_frac_readback`,
  `test_be_cfg_fields_readback`: ten mutants that had survived now die), and
  the full pass is running.
  Next: the FPGA prototype (brief written), then the M2 review with Fable
  (`docs/reviews/m2-review.md`) before M3 starts.
- 2026-09-22, Fable 5.1, M2 review (`docs/reviews/m2-review.md`, architect's
  answer): M2 met. Routing time gates every hardware change, one per
  hardening (D-025). The bit engine is built encoders-and-stuffing first, in
  manual mode, and auto mode, if at all, acts in the thread's slot on the
  shared datapath (D-026); data memory is `LD`/`ST` on the instruction memory
  through the thread's own fetch cycle (D-027); taking the host's TD write
  out of rule 2 is proposed to Thomas as the slow-corner fix (D-028); USB LS
  stays, CAN is firmware, 10 Mbit Manchester is cut as a target (D-029); RTL
  freeze moved to 2026-11-08 and the verification report starts now (D-030).
  M3 and M4 rewritten, ARCHITECTURE 8, 8.1 and 15 updated. Next: Thomas
  answers D-028; the implementer starts with the local global-routing check
  and the SEMANTICS 6.9 M3 text, then slice A.
- 2026-09-22 (later), Fable 5.1: Thomas delegated the three open calls of the
  review ("proceed based off your best judgement"): D-028 taken, the
  2026-11-08 freeze kept, slice C by the numbers with no as the default.
  D-028 implemented in RTL, model, both test suites and formal (TIMER-2
  proved, 7 covers); `check_all` green; pushed so the hardening runs. Next:
  read that run against the slow corner (-2.48 ns before) and the D-025
  routing numbers; then the SEMANTICS 6.9 M3 text for slice A and 6.11 for
  slice B, and the local global-routing check.
- 2026-09-22 (night), Fable 5.1 as director: slice A landed from two agents
  that wrote the golden model and the RTL from SEMANTICS 6.9.1 without
  seeing each other's code; the readings in their spec-question files agree
  everywhere they overlap, and the co-simulation with the generator driving
  ENC, STUFF and DIFF finds no divergence. `CAPS[9]` added for slice A at
  integration. Suite: 121 cocotb, 1,451 tool tests, lint clean. Committed
  locally and NOT pushed: run 35779039938 (D-028's measurement) is still
  going and a src push would cancel it. Firmware agent (ws2812, ps2_host,
  then jtag/swd) still running. Next: read run 35779039938 (AREA.md, D-028
  outcome), push, and its follow-on hardening is slice A's D-025 reading.
- 2026-09-23 (small hours), Fable 5.1: the D-028 hardening passed and was
  read (AREA.md); the slow corner did not close and the typical margin
  dropped to +3.56 ns on a logic deletion, so D-031 (registered one-hot
  host thread select) is proposed for after the slices. Six agents'
  work integrated in one night: slice A (RTL + model, cosim 40 seeds
  clean), slice B (RTL + model, per-thread held access, cosim 40 seeds
  clean), four M3 firmware programs with models and tests plus the
  `.bounded` declaration, ISO-1 proved unbounded, WAIT-1A proved, SCHED-2
  extended and SCHED-4 added (BUGS 6). Pushed up to 8c487cc (slice A's
  hardware only): run 35812463112 is slice A's D-025 reading. Slice B
  (b32c152) and later docs stay local until that run finishes; then push
  b32c152 for slice B's reading. Next: read 35812463112; push slice B;
  then D-031; then the USB LS, CAN and I2C EEPROM firmware on the slices.
- 2026-09-23 (evening) to 2026-09-24, Opus 5.5 as director: slice B's
  hardening passed (run 35871222851: routing 3 h 29 min, typical +3.56 ns,
  slow -6.08 ns) and slice B stays; the formal properties that took the
  LD/ST completion slot for an instruction were fixed (F-6). D-031 built,
  verified and hardened (run 35940928210: every job passed, routing 3 h
  54 min, six minutes inside D-025; typical +5.38 ns, slow -3.53 ns, about
  42 MHz) and stays. F-7: ISO-1 extended to slice B's state and a thread's
  own stores, proved for all four threads. The M3 firmware landed
  (`usb_ls_device`, `i2c_slave_eeprom`, `can_loopback`) and M4's
  `manchester_loopback` (L3-MANCH, D-029); spec rulings 9 and 16 built; the
  last mutant killed, so no survivor is open; the 14 model-only scenarios
  passed on the RTL; an opt-in SDF gate-level mode. Tools finding T-1: the
  deadline checker was optimistic after a `SETD`.
- 2026-09-25 to 2026-09-26, Opus 5.5: T-1 closed. The six programs that
  failed the sound rule were fixed one at a time; three were real timing
  faults (`uart_tx_fifo`, `jtag_master`, `swd_master`), each now with a test
  that measures every edge, and the sound rule is the default. The
  documents were brought to the design as built: `docs/info.md` (the
  datasheet), `README.md`, `ARCHITECTURE.md`, VERIFICATION_REPORT section
  6 and BUGS rows 7 to 10. The 14 model-only scenarios pass on the RTL
  again after the fixes. New M5 item: a host transfer for the v3 demo board
  (RP2350B). Next: Thomas's slice C decision on 2026-11-01 (recommended:
  do not build it), then the RTL freeze on 2026-11-08.
- 2026-09-27, Thomas and Opus 5.5: slice C decided early, not built
  (D-032): D-031's run is the baseline and routed over D-025's stacking bar,
  and no program needs auto mode. The hardware is complete; the RTL changes
  from here only for a bug that verification finds. ARCHITECTURE 8 and 8.1,
  SEMANTICS 6.9, the README and the report say so. The Jane Street
  follow-up went out the same day (Thomas). Next: the M3 review with Fable
  (the slices' numbers, ISO-1, the freeze commit), then M4.
- 2026-09-28, Opus 5.5: Jane Street answered: the SRAM macro can go on the
  shuttle (D-020's last condition), 6x4 until 8x4 is confirmed. The
  unchanged design hardened twice identically (the flow is deterministic;
  the runner moved the job 5 h 02 to 5 h 11 min), and once at 8x4 on a
  branch with Thomas's yes (every job passed, `gds` job 4 h 02 min, slow
  corner -1.14 ns). The M3 review was done in this session at Thomas's
  request: M3 closed, D-033 and D-034 (proposed), the four-protocol demo
  added. Next: 8x4 when the organisers confirm it, the mutation run and the
  SDF subset on idle nights, the four-protocol demo.
- 2026-10-05 to 2026-10-06, Opus 5.5: BUGS 11 fixed at Thomas's go-ahead.
  `loom_core` stores when `MEM_LD` is 0 and only an `ST` replaces the held
  word; `mem_we_all` is gone. SEMANTICS 6.11 says it outright. Verified: the
  BUGS 11 test passes without `expect_fail`, the full RTL suite (209
  tests), every formal group as recorded, ISO-1 re-proved for all four
  threads, the fix's six new mutants, and the equivalents re-keyed with the
  new `rekey --from-rev`. Pushing the fix starts its 6x4 hardening, which is
  the check D-025 and D-033 ask for.
- 2026-10-06, Opus 5.5: Thomas said to begin all three remaining items and
  to treat 8x4 as confirmed. Main moves to 8x4 (D-034 adopted) on the BUGS
  11 fix's design, so the hardening changes the block only; then the
  four-protocol demo, and the timing-annotated gate-level subset on the
  8x4 netlist once that run is in.
- 2026-10-07, Opus 5.5: all three done. The 8x4 hardening (37547764383 on
  fdd16ef) passed every job: gate level 109 of 109, overflow 48, detailed
  routing 2 h 52 min, the job 4 h 04 min, slow corner about 43 MHz (the
  branch's 47 was placement variance); fdd16ef is the freeze candidate.
  The four-protocol demo passes on the model and the RTL (51ef88b), and
  PHY-GL-SDF passes 14 of 14 on that netlist (a8b7749). Counts: 210 cocotb
  tests in CI (run 37584500872), 1,677 tool tests. `CLAUDE.md` and
  ARCHITECTURE follow 8x4. Next: nothing is planned in `src/`. On
  2026-11-08 Thomas starts the freeze run by hand; record the action and
  tools commits, put its timing with slack in the datasheet, archive the
  release assets at `v1.0-rc1`, and fill VERIFICATION_REPORT sections 4
  and 8. The v3 demo-board host transfer must land before submission; M5
  demo material after that.
- 2026-10-07 (later), Opus 5.5: the v3 demo-board host transfer. The
  pico-sdk's RP2350 `io_bank0.h` shows GP21..23 as SPI0 but GP40 (MISO) as
  SPI1 RX, so no SPI block fits. `tt_helper.py` now reads Loom's pins from
  the firmware's `GPIOMap`, keeps hardware SPI0 on the RP2040 board and
  bit-bangs SPI mode 0 elsewhere, with every SCK phase and the CS_n setup,
  hold and gap at least half an SCK period by construction; it raises CS_n
  and lowers SCK before the project reset. `TTBoardTransport` refuses SCK
  above clk / 8. `tools/loomhost/ttboard_sim.py` runs the helper itself in
  CPython: 15 new tool tests against a checking SPI slave (1,692 in all),
  and two new cocotb tests in `test_host` run a whole host session through
  it on the RTL at the 4-clock minimums, one per board (212 in all, CI run
  37622171783; the
  next `gl_test` will have 111). Eight hand-made faults in the helper were
  caught by the tool tests; on the RTL, three of four were caught, and the
  fourth (sampling MISO just after the SCK rise) is harmless on Loom, which
  moves MISO only after the fall. Not run on a real board. Next: the
  2026-11-08 freeze run as planned; README final pass and M5 demo
  material; a first run on a v3 board when one is available.
- 2026-10-11, Opus 5.5: the organisers' update to entrants of 2026-10-09,
  checked against the design. The prize board is Tiny Tapeout's ETR board,
  which their firmware names demo board v3: the RP2350B board the host
  transfer already targets. The tools' 8x4 tile is unchanged since
  d66cf17, the version both 8x4 runs used; an M4 item now watches for the
  8x4 template. D-033 amended: local hardening comes before taking D-031
  out. The datasheet says what each program needs on a Pmod (3.3 V I/O,
  level shifting for WS2812 data and PS/2) and that the programs must be
  loaded again after Loom is selected again. Ken Pettit's independent
  cmos5l SRAM walkthrough agrees with D-021's recipe where it matters,
  `A_DLY` tied to 1 and every macro supply fed included (facts section
  11). Next: proposals for Thomas (new firmware for protocols Loom was
  not designed for, SPI slave modes 1 and 2, builds for Tiny Tapeout's
  Pmod pinouts); the freeze run on 2026-11-08 as planned.
- 2026-10-24 to 2026-10-25 (nightly D-035 run), Opus 5.5: the NEC infrared
  programs had been integrated on 2026-10-12 (7daa439). Tonight the 1-Wire,
  LIN and HDLC agents finished their last steps (the green checks and
  summaries; no source changes). Integrated, each verified in main:
  1-Wire master and DS18B20-style device (fd74668: --strict clean, model
  24 passed, RTL 4 of 4, check_all quick 1,784 tool tests) and LIN master
  and auto-baud slave (d38284c: model 30 passed, RTL 6 of 6, check_all
  quick 1,814). Director decisions in `docs/spec-questions/firmware-d035.md`;
  the LIN model's figures are marked as not yet checked against the LIN
  2.2A text. The laptop slept from about 00:20 to 06:14, so HDLC, finished
  and reviewed (decisions drafted in the director's scratch), was not
  integrated. Next: integrate HDLC (`tt_um_loom_fw6_hdlc`, branch
  `fw6-hdlc`); then the README section on the D-035 protocols, the
  info.md program list and the recounts, and PHY-GL-SDF on the 8x4
  netlist of run 37547764383 for the new programs' candidates and the
  changed i2c_master, spi_master, spi_slave and uart_tx_fifo.
- 2026-10-27 to 2026-10-28 (nightly D-035 run), Opus 5.5: HDLC
  integrated (2c09f1a: --strict clean, 279 words; model 16 passed; RTL 6
  of 6; check_all quick all passed, 1,830 tool tests with
  test_mutate_rekey; decisions in `docs/spec-questions/firmware-d035.md`,
  the shared-flag limit also in the header); worktree and branch removed.
  CI on it: test 243 of 243 (run 40627932146). README section on the
  protocols written after the hardware was complete, docs/info.md's
  program list and Pmod notes, the recounts (215 scenarios on the model,
  126 on the RTL; 243 cocotb; 1,830 tool tests). PHY-GL-SDF on the 8x4
  netlist of run 37547764383, typical-corner cell delays: 16 of 16 (each
  D-035 program's scenario, the LIN slave through the master-and-slave
  test because its own candidate is model only, and one each of
  i2c_master, spi_master, spi_slave and uart_tx_fifo, then the gaps'
  new paths: I2C table 10 in both modes, SPI slave modes 1 and 2, HDLC
  stuff bits). The D-035 protocol
  item is checked; DShot600, DMX512 and Wiegand were not started. Next:
  Thomas decides on those three; the freeze run on 2026-11-08 as planned.
- 2026-10-28, Opus 5.5: Thomas chose to go on with DShot600, DMX512 and
  Wiegand. A new PLAN M4 item; briefs and shared rules in
  `.loom_agent_scratch/fw7_*` (the first batch's lessons added: writes of
  at most about 120 lines, background jobs instead of setsid, the time
  window, cited sources); worktrees `tt_um_loom_fw7_{dshot,dmx,wieg}` on
  branches `fw7-*` from acf8487. No agent started in the day. Next: the
  nightly task runs the three agents and integrates them.
- 2026-10-28 to 2026-10-29 (nightly D-035 run), Opus 5.5: the three
  second-batch agents started at 23:12 and each was green on both
  backends within 0.6 h. Integrated, each verified in main (--strict
  clean, the module on the model and the RTL, check_all quick with
  test_mutate_rekey): Wiegand reader and panel (589cc04: model 30
  passed, RTL 24 of 24, 1,860 tool tests), DMX512 controller and fixture
  (1357da1: model 14, RTL 4 of 4, 1,874), DShot600 transmitter and
  bidirectional DShot with eRPM telemetry (e1bc73e: model 31, RTL 12 of
  12, 1,905). Director decisions in
  `docs/spec-questions/firmware-d035.md` (SIA AC-01 and ANSI E1.11 were
  not read, their figures rest on secondary sources and are marked; the
  DShot telemetry checksum inverted, as Betaflight and Bluejay have it).
  CI on e1bc73e: test 283 of 283 (run 40821101047). README section,
  info.md's program and hardware lists and the recounts (275 scenarios on
  the model, 166 on the RTL; 1,905 tool tests). PHY-GL-SDF on the 8x4
  netlist of run 37547764383: 6 of 6 (one scenario per new program; the
  Wiegand panel with the reader), 22 of 22 for D-035. Worktrees and
  branches removed; the second-batch M4 item is checked, so every D-035
  item is. Next: the freeze run on 2026-11-08 as planned; the optional M5
  video.
- 2026-11-02 to 2026-11-03 (first nightly win-routine run), Opus 5.5 as
  director: ranked backlog (`.loom_agent_scratch/win/BACKLOG.md`) and a
  fresh-agent judge pass (31 of 40: flexibility 8, protocols 8,
  architecture 7, verification 8; the AI-use account "required but not
  met"). Fifteen agents (fourteen firmware, one audit) and the judge, at
  most six at once, every firmware item green on both backends; integrated in main one commit per item, each verified there
  (--strict, the module on the model and the RTL, check_all quick all
  passed, batched where the commits say): SENT 36f7dea, UART-to-DMX512
  bridge 92caf2d, four at once from D-035 programs only 37e3e96, live
  reprogramming (thread 3 swapped from DShot to WS2812 while threads 0
  to 2 keep every edge) f96733c, DALI 38ac581, RC-5/RC-6 5d9cf41, NMRA
  DCC b741d74, Modbus RTU 16b1b77, SDI-12 c198b58, quadrature 31bb5e4,
  MDIO bf0f641, I2S and PDM with their limits 4490aa5, Wiegand-to-UART
  bridge cba30db, IR remote to WS2812 bridge 6479523. An audit agent (W-037) found the onewire master and
  device under one RUN losing an OD_MASK bit in three of four start
  phases (BUGS 14), fixed in firmware (676f641); and that the deadline checker's
  grace is one clock short for staged `SETP ... D` edges (ir_rc_tx
  measured a clock late at one phase), left for Thomas. PHY-GL-SDF on
  the 8x4 netlist of run 37547764383: 13 of 13 (the IR-to-WS2812 bridge
  and four at once from D-035 programs not yet run).
  On this branch only: FLEXIBILITY.md, the AI-use draft, the firmware
  README text, the GL records. Next: a regression test for the race;
  the AI-use section into README and VERIFICATION_REPORT 8; the
  capability table; reconcile the counts; judge pass 2026-11-07.
- 2026-11-03 to 2026-11-04 (second nightly win-routine run), Opus 5.5 as
  director: six firmware agents launched at 00:46 for protocols in no
  design document (ARINC 429, MIL-STD-1553B, BiSS-C and SSI, S.BUS with a
  bridge to 14 servo outputs, DHT22) and the DShot-telemetry-to-UART
  bridge. The laptop slept from about 01:12 to 05:09, and after it woke
  WSL refused new sessions, so no item could be verified in main and
  nothing was pushed. Green on both backends before the sleep, waiting
  for the whole-suite checks: the DShot-to-UART bridge (model 7, RTL 3),
  ARINC 429 (model 26, RTL 8), DHT22 (model 51, RTL 3). On this branch:
  SOURCES.md (what each model's figures rest on) and CAPABILITY.md (the
  slot envelope and what is out of reach). Found: two open-drain programs
  that both set their OD_MASK bit first still race at every start phase
  (DHT22), so BUGS 14's fix pattern needs a read-back; dshot_bidir's
  shortest frame interval is 59 bit periods, not 54. A regression test
  for BUGS 14 (fails at three phases on the old device) waits for
  check_all.
- 2026-11-04 to 2026-11-05 (third nightly win-routine run), Opus 5.5 as
  director: the six items left by the sleep finished green and eleven
  protocol items went to main, each verified again in main before its commit:
  the BUGS 14 four-phase regression test 22569f5, dshot_bidir's shortest
  interval corrected to 59 bit periods 20c30b0, DShot telemetry to UART
  6603564, ARINC 429 3230174, MIL-STD-1553B db19f7e (at 50 MHz the zero
  crossings miss +-25 ns; 48 MHz is exact), BiSS-C and SSI 10540a5,
  S.BUS with a bridge to 14 servos e931303, DHT22 b2c39f6, then the
  night's new ones: HX711 eadfcdd, TM1637 3043da6, Sony SIRC 4c8c9a0 and
  a KNX TP1 device 6e6edde (its specification not read, every figure
  marked unchecked) and IO-Link COM2 6e230f7 (checked against the v1.1.3
  specification). Tools suite 2341 tests at the end. PHY-GL-SDF on
  the 8x4 netlist: 13 of 13 run tonight (the 2026-11-04 programs 7,
  HX711 and TM1637 2, SIRC 1, KNX 1, IO-Link 1, the IR-to-WS2812 bridge 1). Found: BUGS
  14's set-first pattern fails when both programs use it, so the DHT22
  and TM1637 pairs read their bit back; an agent's `pkill` and the UTC
  `date` cost an hour, and serial check_all under six agents ran three
  times slower, so the tools suite now runs in eight shards. Next: four at
  once from D-035 programs at gate level, the judge pass 2026-11-07, then
  the write-up items.
- 2026-11-05 to 2026-11-07 (fourth and fifth nightly win-routine runs),
  Opus 5.5 as director: the fourth night's session stopped at about 01:05
  with six agents at their Green step and was resumed in the day; it put
  Apple Desktop Bus e06a5cc, IrDA SIR with a UART bridge 142afcf, TI HDQ
  a2e16f8, the N64/GameCube controller bus 4dc0075, HDMI-CEC e921476 (bit
  timings checked against Linux cec-pin.c) and an HD44780 LCD controller
  with a UART bridge 37bf638 on main. CI's full RTL run then refused two
  scenarios of the same name in different modules, which per-module runs
  had not loaded together; fixed in e370a14 (460 of 460 in CI), and every
  push now checks names across all modules. The fifth night (2026-11-07,
  run beside the resumed session, the work split by message) ran the
  weekly judge pass (34 of 40, was 31: the README front page was stale and
  the AI-use account unfinished) and added PSI5 ed76d0c, CPPM 69a9faf, a
  Bell 202 FSK modem 5213a75, the DS1302 RTC interface dc82564, Morse code
  to ITU-R M.1677-1 a23c190 and a Microwire 93C46 EEPROM 84723d0 (its data
  sheet unreadable here, every figure marked unchecked). 96 programs, 81
  written after the hardware for 39 protocols; 883 scenarios on the model
  and 384 on the RTL in 58 modules; 2609 tool tests. PHY-GL-SDF on the
  8x4 netlist: 14 of 14 for the twelve items, 77 of 77 in all. The README
  front page, info.md, AI_USE, SOURCES and the counts were brought up to
  date and the drift check is clean. Next: CI on 84723d0; the RTL freeze
  run (Thomas, 2026-11-08); the annotated listings; more protocols until
  the firmware freeze on 2026-11-30.
- 2026-11-07/08 (sixth nightly win-routine run), Opus 5.5 as director:
  the weekly judge pass scored the win worktree 33 of 40 (flexibility 9,
  protocols 8, architecture 7, verification 9; AI use 8), held back by
  stale counts, programs without a gate-level run, no grouping of the
  programs and a draft ARCHITECTURE.md; public main alone it put near 26.
  Pushed: tools/waves.py with scripts/waves.sh 5a68aa9 (the demo pictures
  regenerate byte for byte), tools/counts.py d51ab80, monochrome composite
  video 9bc7cf9, S/PDIF at 32 kHz 1137959 (12 clocks a half-cell on a
  49.152 MHz clock; 44.1 and 48 kHz out of reach) and MIPI I3C Basic with
  ENTDAA 7f22b58 (the specification is not public; values not read are
  marked). Each was verified in main; tools suite 3,197 passed in eight
  shards; CI test 708 of 708 (run 42452506959). Write-up: docs/FAMILIES.md
  (92 protocols in 12 line-discipline families), the README protocol table
  complete, counts from tools/counts.py, ARCHITECTURE.md as built, AI_USE
  with scale and the human share, the briefs and the judge prompt
  archived. PHY-GL-SDF 25 of 25, 120 of 120 in all. Next: Thomas's freeze
  run today; publishing this branch is his call and the judge's first
  change; recount at the freeze.
- 2026-11-08/09 (seventh nightly win-routine run), Opus 5.5 as director:
  a short night beside the daytime Ethernet session, which owns branch eth
  and its mutation and formal runs. No judge pass (the last was
  2026-11-08), no agents launched and nothing pushed to main: the backlog
  had no open item, the judge asked for new protocols only with new
  idioms, and CI's single `test` job already takes 3 h 07 min of GitHub's
  6 h, so more RTL scenarios wait for the job split. On this branch: main
  f3935ae merged (the quickstart, the scaffold, the stepper and the
  10BASE-T link pulses); their firmware/README rows and sections; every
  count from tools/counts.py at 0b585d1 (172 programs, 157 post-hardware,
  94 protocols in 12 families, 1,406 scenarios on the model and 599 on the
  RTL in 103 modules; CI test 716 of 716, run 42507885699); PHY-GL-SDF 2
  of 2 for the stepper and the link pulses, 122 of 122 in all. Next: the
  CI test-job split and publishing this branch (Thomas); recount at the
  freeze; write-up interleaved from 2026-11-20.
- 2026-11-12/13 (eighth nightly win-routine run), Opus 5.5 as director:
  the D-036 plan. Gate level on the Ethernet netlist of run 42552064139,
  run locally because CI's gl_test could not download iverilog: 128 of
  128 run tests pass, and 17 of 17 typical-corner SDF tests (the eth_tx
  ARP frame, the ETX chip tests, 11 scenarios of 10 older programs); three
  ETX chip tests return at once at gate level (RTL-only reference). The
  hardening's timing and area went into AREA on eth (fc65770). Branch eth
  merged into main (060094f, no conflict) after the tools suite (3,381
  passed, 1 skipped), both lints, the ISA check, test_etx and test_cosim
  passed on the merge; pushed, which started gds run 43388136956, the new
  freeze candidate if it passes (Thomas declares the freeze). Main did not
  merge into this branch: docs/ARCHITECTURE.md conflicts, left for a hand
  resolution. On this branch: the README front page ("Loom in one
  minute"), docs/ETHERNET.md, the flexibility claim restated for the
  Ethernet RTL, AI_USE and VERIFICATION_REPORT for the D-036 method and its
  failures, counts from tools/counts.py at 060094f. The template check
  (action tag ttihp27a against our ihp-cmos5l branch) and a one-question
  email draft are in the night log. Next: the gds, precheck and gl_test
  result; the ARCHITECTURE merge; eth_tx in FAMILIES, FLEXIBILITY and
  info.md; the CI test-job split (4 h 45 min of 6 h on eth).
- 2026-11-13/14 (ninth nightly win-routine run), Opus 5.5 as director:
  the freeze candidate's result. Run 43388136956 on main 060094f passed
  every job: gds 3 h 03 min, gl_test 129 tests (128 passed, the
  flop-backend memory test skipped, 0 failed) in 56 min, precheck
  2 h 17 min, viewer; test 43388136808, formal, lint and docs passed on
  the same commit. Its netlist is byte-identical to run 42552064139's and
  all 209 metrics are equal, so the local SDF results apply to it.
  "Freeze candidate 060094f, run 43388136956" is recorded for Thomas, who
  declares the freeze. Main into this branch: the ARCHITECTURE conflict
  still stops the routine's merge, so the merge was done on a separate
  local branch, `win-merge-main`, with this branch's text kept and main's
  ETX edits added (8.1, 8.2), plus 15.5 corrected (the serializer computes
  the FCS). On that branch: VERIFICATION, AREA and the README status for
  the freeze candidate; the serializer and eth_tx in info.md; eth_tx
  stated outside FAMILIES' count and outside FLEXIBILITY's table, with
  the re-run on the Ethernet RTL. `win` itself is unchanged; adopting the
  branch is a fast-forward. No firmware, no push. Next: Thomas reviews
  and fast-forwards `win`, declares the freeze; the CI test-job split
  (4 h 49 min of 6 h on main); judge pass due from 2026-11-15.
- 2026-11-14/15 (tenth nightly win-routine run), Opus 5.5 as director,
  on `win-merge-main` again (`win` unchanged, nothing pushed). The weekly
  judge pass (a fresh agent with only the criteria and this worktree):
  34 of 40, AI use 8 of 10. Its stale numbers were fixed: 94 protocols,
  41 MHz with the serializer, 29 formal properties, the
  VERIFICATION_REPORT counts at 2151ec0, AI_USE for D-036 (the four
  changed areas named, 372 commits, Thomas obtained IEEE 802.3-2022);
  CAPABILITY and ARCHITECTURE no longer call 10BASE-T transmit out of
  reach; two limitation caveats (ETX ownership under ISO-1, the sampled
  core mutants). New: a block diagram and the four-at-once waveform in
  the README, a glossary, `loom_etx` in ARCHITECTURE 14, and the D-036
  evidence (W-114 cost study, W-115 review, spec questions) under
  docs/. PHY-GL-SDF on the Ethernet netlist: 16 more scenarios, 16 of
  16, 27 of 122 there in all. The laptop slept from about 03:50 to
  13:30, so 13 groups did not run. Next: the rest of the PHY-GL-SDF
  groups on the Ethernet netlist; the three `skip_gl` ETX chip tests
  against etx_ref.py (a test change on main); Thomas adopts this branch
  and declares the freeze.
- 2026-11-15/16 (eleventh nightly win-routine run), Opus 5.5 as director,
  on `win-merge-main` again (`win` unchanged, nothing pushed). README
  ordered for a first reading (the judge's item 8): the idea and the
  comparison before the results, the flexibility paragraph split in
  three, the seven worked examples before the 94-row table, session
  times and a commit note dropped (cc4666d). New
  docs/FLEXIBILITY_SOURCES.md quotes the PROGRESS.md log line behind
  every FLEXIBILITY time (153 of 157 rows by script, four explained; the
  wspr_tx row now notes 43 minutes from its session start; 78fb129).
  PHY-GL-SDF on the Ethernet netlist: 21 more, 21 of 21, 48 of 122 there
  in all; AX.25 (8 h on fdd16ef's netlist) stopped unfinished. W-123, an
  agent on the local branch `etx-gl` (2c7c428, from main 060094f, not
  pushed): the three `skip_gl` ETX chip tests now judge the frame from
  the pads against etx_ref.py on a netlist; RTL 17/17, gate level 17/17,
  with cell delays 5/5. Pushing it to main would start a new gds run on a
  new hash next to the undeclared freeze candidate, so it waits for
  Thomas. Next: Thomas adopts this branch, declares the freeze on
  060094f and decides on etx-gl; AX.25 at PHY-GL-SDF needs a daytime or
  Hazel run; firmware closes 2026-11-30.
- 2026-11-17/18 (thirteenth nightly win-routine run), Opus 5.5 as
  director, on `win` after the freeze. Hardening run 44156905244 on
  de4ea1b with tt-gds-action @ttihp27a (design identical to 060094f)
  failed in the flow: that flow signs off every corner and the slow corner
  misses setup by 1.78 ns on one SRAM-output path, and Magic DRC reports
  57,924 findings (route DRC, LVS and antenna clean). The action pin went
  back to @ihp-cmos5l in one commit (8198bb5, workflows only), and the
  submission hash stays 060094f (run 43388136956). Run 44235579436 on
  8198bb5: every job passed (gds, precheck, gl_test, viewer), the five ETX chip tests now checking
  the frame at the pads. info.md gained the block diagram and the
  four-at-once waveform as PNGs. PHY-GL-SDF on the Ethernet netlist: 35
  more, 35 of 35, 83 of 122 there in all. Next: find out whether the
  ttihp27a shuttle needs an @ttihp27a build (if so, the slow corner is a
  hardware question before 2026-12-31); the last 39 PHY-GL-SDF scenarios;
  the judge pass from 2026-11-22.
- 2026-11-18/19 (fourteenth nightly win-routine run), Opus 5.5 as
  director, on `win`. The two config-only ttihp27a trials: t27-repair
  (c0b399d, 20 ns, run 44431260603) failed gds, missing setup at the slow
  corner by 1.24 ns on two endpoints; t27-clk22 (19a5513, 22 ns, run
  44431260638) passed every job (slow-corner setup +1.08 ns, hold
  +0.096 ns, gl_test 128 passed and 1 skipped, power 12.6 mW). main was
  fast-forwarded to 19a5513 and pushed, both trial branches deleted.
  Main's own gds run 44475555796 was still running at the end of the
  window, so the submission hash stays 060094f until it passes and its
  netlist matches the trial's (SHA-256 86f0d222...d80c). The docs now
  give 45 MHz signed off at every corner and 50 MHz at the typical
  corner. PHY-GL-SDF on the new netlist, run locally because the Hazel
  link was down: 37 of 37 in 16 groups. Next: check run 44475555796 and
  record the submission hash; the rest of the 122 scenarios (AX.25 on
  Hazel).
- 2026-11-19 (day, with Thomas). Ben Devlin answered the one-question
  email: judges might try a protocol of their own, in simulation. The
  quickstart passed in 15 s from a fresh public clone, and an agent playing
  a judge ported a 74HC595 driver from `docs/TRY_IT.md` alone to RTL green
  in about 5 minutes; it found that `--strict` passes a staged edge that
  lands up to 3 clocks late when the pair's slack is under 3 clocks, now in
  TRY_IT (W-124 is the assembler warning). Main's gds run 44475555796 on
  19a5513 reached GitHub's 6 h job limit; Thomas chose a plain rerun, and
  attempt 2 passed every job with the trial's netlist (SHA-256
  86f0d222...d80c) and byte-identical metrics: submission hash 19a5513,
  run 44475555796.
- 2026-11-22/23 (fifteenth nightly run; the laptop slept about 11 h, so
  it ended at 12:45 ET). Weekly judge pass: 34 of 40 (9, 9, 7, 9), AI-use
  8, a stranger's own protocol from the docs 7 of 10. Its findings fixed
  here: README status and gate-level counts, TRY_IT links ISA.md and has a
  receive-side section, info.md says `eth_tx` is not one of the 157,
  AI_USE lists the passes. PHY-GL-SDF on the 19a5513 netlist: Modbus and
  quadrature 2 of 2, 39 of 122 in all, none failing (Hazel down). W-124,
  the `--staged-edges` assembler check, is done on a local branch, not yet
  on main: the bound is 5 clocks, not 3, and 19 shipped programs have
  pairs with less slack (worst case over slot phase), so it is off by
  default until they are checked.
- 2026-11-23/24 (night): the `--staged-edges` check went to main
  (b4167f8). Measured on the golden model (W-125), of the nine programs
  it flags up to 5 clocks, five put every edge on its tick in their own
  tests; i2s_tx and pdm_rx are late by a constant 3 or 4 clocks, as their
  headers already said and within their tolerances; xy2_ctrl at 2 MHz is
  1 to 5 clocks late, inside its test's 3.5-clock grid band, and its header
  now says so (main 5034737, comments only). The ten one-clock programs
  are exact. The 74HC595 judge-style port is in the tree as `hc595_seg7`
  (main 205ac17) with its datasheet figures checked against TI SCLS041J
  and the late tail fixed (W-126). The PHY-GL-SDF groups and a runner are
  in the repository (`scripts/gl/sdf_groups.*`, main 009ca96); hc595_seg7
  passed with cell delays on the submitted netlist. Docs here: the 5-clock
  bound in TRY_IT and AI_USE, how the three time measures nest (README),
  counts at 205ac17. The Hazel link was cold all night, so job 2057496's
  results were not collected.
  Later the same night: the weekly judge pass scored 34 of 40 (9, 9, 7,
  9), AI-use 8, and a stranger's own protocol 8 of 10 from this branch but
  about 4 of 10 from the public main, so the write-up has to be published
  with the entry. Its fixes are in (W-128), as are the 2026-11-22 pass's
  remaining changes (W-127). `loomnew` now writes a test that assembles
  with `--staged-edges`, and `--rx` writes a receiver, a pin model that
  drives it and a test (main 457800c). Every CI run on main passed.
- 2026-11-24 (day): Thomas warmed the Hazel link and job 2057496 was
  collected: COMPLETED in 8 h 25 min, 48 groups, 84 scenarios, all
  passed, AX.25, EnDat with NMEA and SSTV with MS/TP included. With the
  40 run locally, every one of the 66 PHY-GL-SDF groups has passed on the
  submitted netlist (19a5513): 124 distinct scenarios by name, none
  failing (the earlier total of 123 was one short).
- 2026-11-24/25 (seventeenth night): mutation testing on the submitted
  RTL. The two MUT-TARGET modules changed since the freeze-time run,
  `loom_core` (the same stratified 300) and `loom_pins` (all), ran again
  on 19a5513's `src/`: 385 mutants, 359 killed, 26 equivalent, none
  open. The 19 new survivors were read against the RTL; all are
  equivalent (W- and D-stage reset values committed only with
  `w_valid`, a lint-sink bit, two group-count clamps equal on every
  input), with their reasons in `equivalents.json` (main eb70635). Two
  protocols with idioms no earlier program had: MFM floppy write and
  read (main cd4c2e5: a code with one bit of memory, a sync mark with a
  clock missing, a software data separator) and an EPC Gen2 RFID tag and
  reader (main d6545f2: the tag calibrates its decoder and its own reply
  rate from the reader's preamble; FM0 and Miller replies). Each pair's
  RTL scenario also passed on the submitted netlist with cell delays
  (main eae4c3b, 041b7f3): 68 groups, 126 scenarios, none failing.
  Counts: 178 programs, 161 for protocols not designed for, 96
  protocols. Docs here: the mutation section, both pairs in every
  table, the Tests list. The Hazel link was cold; nothing needed it.
- 2026-11-26/27 (eighteenth night), Opus 5.5, two director sessions
  (one started early at Thomas's request, one by the schedule). Three
  protocols with idioms no earlier program had, each written on the
  submitted RTL: an IEEE 802.15.4 868 MHz BPSK PHY at chip level (main
  2e0f83d: direct-sequence spreading, despreading by correlation, so a
  bit decides right with up to 7 of 15 chips wrong), RDS/RBDS (main
  13c1c11: block sync by syndrome at every bit position, no sync word,
  burst correction by error trapping) and ISO/IEC 14443 Type A (main
  0462a35: the reader sees a collision inside a Manchester bit and
  splits the cards bit by bit). The NFC-A reader first missed edges when
  two cards answered at the two ends of their timing window, so it
  counts high runs instead. Each pair's RTL scenario also passed on the
  submitted netlist with cell delays (main 34243f5, bd6dc4d): 71 groups,
  130 scenarios, none failing. Tools suite 3,527 passed at 0462a35.
  Counts: 184 programs, 167 for protocols not designed for, 99
  protocols. Docs here: all three pairs in every table, with their
  limits (baseband only; NFC-A figures the ISO text alone gives are
  marked unchecked). Next: CI tests on the five new hashes; the judge
  pass due 2026-12-01.
- 2026-11-29/30 (nineteenth night), Opus 5.5, scheduled director. Work
  on D-037, a 10BASE-T receiver in hardware, spec only: the timing
  margin does not close at 40 MHz on both clock edges, so nothing was
  built. The receive spec (SEMANTICS 6.13, draft 0.5, kept outside the
  repo until adoption) now runs a second-order phase loop with a
  frequency register. It was checked by sweeps of 400 frames over every
  clock phase, at 0 and +-200 ppm and five jitter shapes, and reviewed
  twice by a different model (Fable 5.2). With a delayed copy of the
  line on a second input it decodes uniform jitter at 13.5 ns but not
  every jitter shape 802.3 allows; a second decoder chosen by the FCS
  was tried and rejected (still short, and it needs a frame buffer).
  Whether to build it on that narrower claim is Thomas's decision. The
  2026-11-30 judge pass scored 34/40, AI use 8/10. From it: stale
  figures fixed (6153fd6), and a golden-model study of USB low speed
  across clocks put in Limitations (f0d8e3c): it needs a 50 MHz clock
  and fails at 45 MHz. Main unchanged; CI green on every main hash.
- 2026-11-30/12-01 (twentieth night), Opus 5.5, scheduled director. D-037
  receive, gate 1 (spec only, nothing built). The in-frame loop of draft
  0.7 was redesigned (draft 0.8): the preamble hunt makes at most one
  timing vote a clock, and in the SFD search and the frame the phase
  error is taken once a block of cells as the midpoint of the smallest
  and largest error, which drops the frequency-term decay. In the model
  it lost no frame at 14.0 ns jitter at the worst corner (one sender, and
  after a change of sender, 25,000 frames a shape a direction) and none
  at 13.5 ns on all ten corners for one sender (25,000 a shape a
  corner). A transcription of the closed form, written from the text,
  equals the step function on 1,000,020 random states a mode. A
  throwaway synthesis puts it at 8.3 ns slow corner before wires (9,582
  cells), under the 9 ns target. Still open in gate 1: the
  consolidated spec, a review by a different model, and the full gate 5
  sweep. Main and erx unchanged.
- 2026-12-01 (day session at Thomas's request), Opus 5.5, director. D-037
  receive, gate 1, still spec and model only. Draft 0.8 was consolidated
  and checked against the model (a transcription from the text equals
  the step function on 1,000,020 random states a mode). The full gate 5
  sweep on Hazel failed by one frame in 25,000 at 14.0 ns; saturating the
  vote when a block leans on the window edge fixed it, and every line
  then passed with random payloads. A review by a different model (Fable
  5.2) found that frames with long runs of equal bits, such as broadcast
  addresses and zero padding, are lost under duty-cycle distortion
  (about three quarters of them); two-level and uniform jitter are clean
  on them. Two fixes were tried and rejected on a sweep of those
  patterns. Next: a duty-cycle offset learned over many blocks. Main and
  erx unchanged.
- 2026-12-01/02 (twenty-first night), Opus 5.5, scheduled director. D-037
  receive, gate 1 (spec and model only, nothing built). The Hazel link
  was down, so one gate 5 line ran on the laptop: the learned duty-cycle
  offset of draft 0.9 lost none of 500,000 frames with real frame
  patterns at 14.0 ns duty-cycle jitter. Two reviews by a different model
  (Fable 5.2) each found a real failure the sweeps could not see. First,
  after a change to a sender whose distortion is the mirror image, frames
  of equal bits were lost (up to 760 of 800), because the offset was
  learned slowly per line; the fix loads the offset at each frame's lock
  from the preamble, where both crossing directions are seen (draft
  0.10; 0 lost on every mirrored and cold-start line). Second, that load
  was noisy under two-level jitter (3 to 8 lost in 14,000); taking the
  smaller of the two limit differences (draft 0.11) lost none of 140,000
  frames on those lines and none of 500,000 on two gate 5 lines at 14.0
  ns. A third review asked only for text: with a real offset plus
  two-level jitter, about 2 in 100,000 equal-octet frames are estimated
  lost, disclosed and not part of the pass rule. Throwaway timing: an
  identical-result rewrite of the cell-end walk brings the closed form
  to 7.3 ns slow before wires (was 9.0). Transcriptions from the text
  equal the step function on 1,000,020 random states a mode for every
  draft. Still open in gate 1: gate 5's eight lines on Hazel, then the
  erx docs commit. Main and erx unchanged.
- 2026-12-02/03 (twenty-second night), Opus 5.5, scheduled director.
  D-037 receive, gate 1. The Hazel link was down. The docs edit of D-037
  was prepared on erx (SEMANTICS 6.13 and the edits it names, isa.yaml
  0.6.0 with the generated decode, D-037 in DECISIONS) but not checked or
  committed, and the model and RTL briefs for gate 2 were written. The
  laptop went into standby at 00:26 and stayed there until 09:02, so the
  checks, the gate 2 agents and the remaining gate 5 lines did not run.
  Decision: gate 1 does not wait for the model-level gate 5 grid, since
  the same pass rule is applied again at gate 5 on the model and the RTL.
  Main and erx commits unchanged.
- 2026-12-03/04 (twenty-third night), Opus 5.5, scheduled director.
  D-037 receive, gates 1 and 2. The Hazel link was down. Gate 1 was
  committed on erx (4581c35, the D-037 docs at spec draft 0.11 with ISA
  0.6.0; e62f32d, the formal ISA properties) after the tools suite: the
  only real failure was the random-program generator's stream for builds
  without the receiver, which moved because three CSR numbers stopped
  being undefined; the generator now treats them as undefined in such a
  build. Gate 2: a model agent and an RTL agent built the receiver from
  6.13 in parallel without reading each other. The model passes 73 unit
  tests and matches the closed form on 1,000,000 random states; the RTL
  passes 10 unit tests, including 12,500 random states against a
  transcription of the per-rule text, which found two RTL bugs before
  integration. Merged on erx (a985cdc, a1a0019, f4de5cc), lints clean,
  every cocotb unit module passes, co-simulation of random programs
  with the receiver built (and idle) agrees on 47,265 retired slots. The
  RTL adds about 3,300 generic cells and 270 flops, more than the study
  estimated. The agents found one gap in the spec: no "frame too long"
  bit, which the goal asks for. Draft 0.12 adds it, adopts W-183's fix
  for the frames lost after a change of sender (one sender at 14.0 ns
  lost none of 1,500,000 with it), discloses the remaining two-level
  loss as a second limit, and writes the agents' readings into the text;
  a Fable 5.2 review asked for four text fixes, all applied. Main
  unchanged; erx not pushed yet.
- 2026-12-04/05 (twenty-fourth night), Opus 5.5, scheduled director.
  D-037 receive, gate 2 at draft 0.12 and most of gate 3. The Hazel link
  was cold. The mutation list was re-keyed to the RTL with the receiver
  (7ed18ba). Model (W-188) and RTL (W-189), each blind to the other, took
  the 0.12 delta: lock halving, the Q_SFD edge hit and the RLEN/LONG "too
  long" bit; 127 model tests, closed form against step 0 of 1,000,000
  differ, test_erx 16/16, lints clean, loom_erx 279 flops; merged
  (df4a9a4, b018844), tools suite 3,677 passed. W-190 drives the RX pins
  in co-simulation with a 10BASE-T line source written from 802.3 and
  6.13 only (jitter shapes to 14.0 ns, sender changes, carrier dips, long
  frames) and adds receiver coverage. Gate 3 co-simulation: 200 seeds
  (192 at 40,000 cycles, 8 at 130,000) agree with the model on every
  cycle, 137 of 154 receiver bins hit; the first attempt stopped on a
  line-generator bug (a frame's first jittered crossing could precede the
  last line event), fixed in eedd71e. Formal (W-191, on 0.11): receiver
  properties proved unbounded (ERX-1..14, ERX-12 against a reference
  written from 6.13.5), SCHED-ERX proved, every older group passes with
  the receiver in; the 0.12 properties (erx012) proved unbounded on the
  0.12 RTL in 166 s, and ERX-12 holds against the 0.12 reference in
  all five cases. One finding, F-8: an unreachable OCT=0 state not
  excluded by ERX-10, now covered by ERX-10A. ISO-1 is not yet re-proved
  unbounded with the receiver (four threads at the 3 h limit, no
  counterexample). The first erx gds run failed at power-grid generation:
  the newer LibreLane in the ttihp27a action (3.1.0.dev8) adds a short
  check that flags the SRAM macro's blocked band, which the D-021 stripes
  cross on purpose; 19a5513 would fail the same way under that flow. The
  fix gives the band under each stripe to the macro's array supply pin as
  pin geometry (src/pdn_cfg.tcl, 6012bcb, pushed); its gds run got past
  that step (the failed run stopped there after 5 minutes) and was
  still building after 3.5 hours at the end of the night. Main
  unchanged; 19a5513 stays the submission.
- 2026-12-05 day and 2026-12-05/06 (twenty-fifth night), Opus 5.5,
  director (day session with Thomas, then the night run). D-037 receive,
  gate 4 done and gate 5 groundwork. GitHub's gds job on erx hit the
  6 h limit, so chip builds moved to Hazel, using the same LibreLane image,
  PDK and config as the gds action. A Hazel rebuild of 19a5513
  reproduced the submission netlist exactly. The erx build (6696264,
  job 2342030) passed power-grid generation under the newer flow and
  reached detailed routing. ISO-1 with the receiver was submitted as one
  12 h job (2342041). Neither has been collected; the link went cold.
  The 0.12 jitter grid on Hazel (W-193, 24 jobs) lost no frame at
  13.5 ns on any line. Gate 4: all 1,363 mutants of loom_erx.v ran on
  Hazel (test_erx joined the ladder, 5f3a03c): 1,155 killed and 208
  survived. W-194 triaged every survivor against 6.13: six new test_erx
  checks kill 36 (hold-off count, false start, carrier filter, state
  rules, pop after flush, closed-form vote corners), 172 are equivalent
  with written reasons (reset values never read, sign bits, equal
  branches, unread values), no RTL bug, 0 open; test_erx 22 tests in
  52 s. W-195 wrote the receive firmware (firmware/eth_rx.loom, 59
  words), an 802.3 reference transmitter and L3 tests: 10/10 on the RTL,
  including loopback through 13.5 ns jitter. Both merged into erx
  (78b33f9, pushed); on the merge test_erx 22/22, eth_rx firmware 10/10,
  mutate tests 98 of 99 (the rekey test cannot read a worktree's
  Windows git path from WSL). Main unchanged; 19a5513 stays the
  submission.
- 2026-12-06/07 (twenty-sixth night), Opus 5.5, director. D-037
  receive, gates 3, 4 and 5 closed except ISO-1. The Hazel link was cold
  all night (not asked: finals), so the work was local. W-196 wired the
  draft 0.12 formal groups into formal.sh and ran them from there
  (erx012 prove, bmc and cover; ERX-12 against the 0.12 reference in
  all five cases; all pass), then proved ERX-13 (a) on its own, so every
  receiver assertion on 0.12 has an unbounded proof. Rulings written
  into 6.13: ERX-10A is a stated, proved invariant (no RTL change), and
  a frame that just stops reads CAUSE 0. W-201 checked 6.13.5a's closed
  form from the text against the algorithm: 0 of 1,000,020 states
  differ in each mode, and both negative controls differ. W-197 mutated
  the wiring lines the receiver changed outside loom_erx.v: 71 mutants,
  65 killed, 6 equivalent, 0 open. W-198 finished the firmware tests:
  eth_rx 21/21 on the RTL (512, 768 and 800 bytes, loopback from eth_tx
  with link pulses and noise, dribble bits), a new echo program
  (eth_echo, receive and transmit on one chip, 5/5 on the RTL) and a
  fix to the shared benches' falling-edge input. Gate 5 is judged at
  13.5 ns, the standard's figure, where nothing was lost; the one
  14.0 ns frame stays disclosed. Tools suite 3,710 passed on erx
  752b467; CI formal, lint and docs passed on 9a16f50; erx pushed at
  73faa1f. The weekly judge pass scored 34 of 40 (36 if the receiver is
  adopted); W-202 fixed the items the repository can settle, and the
  cocotb count is now 757 from CI. Open: ISO-1, gate 6 (Hazel build
  2342030, uncollected), gate 7, gate 8. Main unchanged; 19a5513 stays
  the submission.
- 2026-12-07 (day): Hazel link warm. The erx build (2342030) missed
  timing at the slow corner, worst setup -5.91 ns on 34 paths from the
  instruction memory into decode, and hold by 0.012 ns on one path at the
  fast corner. erx 1fba210 turns on timing repair after routing (off
  before only for GitHub's 6 h limit); rebuild is Hazel job 2371930.
  ISO-1 with the receiver timed out (pdr stalled at 34 proved), so it
  needs a new proof setup. 19a5513 stays the submission.
- 2026-12-07/08 (night): gate 3 passed. ISO-1 with the receiver is now
  two proofs: the miter with each receiver cut at its ports and three
  assertions that the receivers' inputs agree (abc pdr, threads 0 to 3,
  about 41 to 44 min each on the laptop), and a lemma that two real
  receivers fed the same inputs one step earlier keep the 17 receiver
  properties (k-induction, 14 s). A review by a different model found it
  sound; its four suggestions were applied (erx 4e5da76, formal CI pass).
  Gate 6 analysis (W-207): the first erx build failed on long detoured
  wires the flow's estimates did not see; four config-only variants are
  staged for Hazel. On main: `--strict` now runs the staged-edge check,
  with a `.staged_late` declaration and reason in 19 programs (510858a),
  and 14 firmware headers now give the tick from which every edge is
  exact (1183f86, 0de5295; images unchanged). 19a5513 stays the
  submission.
- 2026-12-08/09 night: the Hazel link was cold, so gate 6 could not be
  collected or rebuilt, and a local build was ruled out (no OpenROAD or
  LibreLane image on the laptop, 15 GB of memory against the 96 GB the
  Hazel job used). The fix variants were staged instead: W-207's four
  (flow version, RC calibration, wire length, margins) and W-211's macro
  move, which puts the instruction SRAM at (686.40, 40) FS, mid-die, and
  checks it against the PDN stripe rule (v4, and v5 = v4 plus the RC
  calibration). One script now collects 2371930 when the link is warm and,
  if it misses timing, submits v0, v1, v2 and v5. Gates 1 to 5 stand;
  19a5513 stays the submission.
- 2026-12-09/10 night: the Hazel link was cold, so the four fix builds
  (v0, v1, v2, v5) could not be collected. Gate 7 was staged instead: one
  set of scripts takes a passing build's netlist and typical-corner SDF and
  runs all 74 gate-level groups as one Hazel job (about 10 hours). It was
  proved on the laptop with an earlier erx netlist (2342030, which missed
  setup at the slow corner): k10 and the three receiver groups e3, e4 (5
  tests) and e5 all passed with SDF delays. That is a risk check, not gate
  7. Gates 1 to 5 stand; 19a5513 stays the submission.
- 2026-12-10/11 night: the Hazel link was cold again, so the four fix
  builds could not be collected. Gate 8 was rehearsed instead: erx merged
  into main on a local branch with no conflicts and no fixes, and every
  check passed on the merge (186 programs under `--strict`, the tools
  suite 3,726 passed with the one known worktree failure, the RTL test
  job 808 of 808, lint). The weak buffer tree on one thread-id flop
  (tx_th[1], 296 loads through mostly buf_1 cells) explains 16 of the 34
  slow-corner misses, so a sixth build that caps signal transition time
  is staged, and a register-copy RTL fix is written as a diff. Gates 1 to
  5 stand; 19a5513 stays the submission.
- 2026-12-11/12 night: the Hazel link was cold for a third night, so the
  fix builds are still unread. Two checks that need no cluster: the
  register-copy RTL fix was proven sequentially equivalent to the receiver
  design (Yosys induction over every matched register, 9,197 of 9,197
  cells; a planted bug fails) and passed the RTL test list (808 of 808),
  the ISO-1 split proof and a mutation run on the changed lines (118
  killed, 6 justified), all off-branch and uncommitted. A runtime study
  of the GitHub gds job found the receiver design needs about 16 hours on
  GitHub's runner (estimate from matched per-iteration CPU times), and the
  shuttle's action moved to LibreLane 3.1.0rc1 on 2026-12-08, so adoption
  depends on the organisers accepting a locally hardened GDS. Gates 1 to 5
  stand; 19a5513 stays the submission.
- 2026-12-12/13 night: three receiver builds are routing on Hazel (two
  with more pessimistic wire models, one with the stale-guide fix). Two
  fixes for the four remaining slow-corner misses were made ready. The
  misses are all on the host debug read register, on a path that cannot
  carry data (the register file is addressed by the debug request, not
  the instruction, whenever that register loads). Fix D declares that
  path false in a project SDC, which the Tiny Tapeout flow supports:
  replaying the best build's own timing with it gives +0.363 ns at the
  slow corner, and a build with it was submitted. Fix C changes the RTL
  so the debug read completes a cycle later from a register; off-branch
  it passed a new formal property (proved unbounded, with a planted bug
  caught), 200 co-simulation seeds, the scheduler and ISO-1 proofs, and
  a mutation run on the changed lines. Gates 1 to 5 stand; 19a5513
  stays the submission.
- 2026-12-13/14 night: the Hazel link was cold, so the four receiver
  builds still running there (the last one, v15, is the best routing
  config plus the debug-path SDC and the router guide fix) stay unread.
  The adoption steps are now scripts: one commit for the build's config,
  one for its layout files and build record (proven by rebuilding the
  packaging dry run's files byte for byte from the same build), then the
  push, the hosted precheck, the netlist SHA-256 check and the Hazel
  gate-level runs. The receiver draft now covers the December builds,
  and a judge pass (35 of 40) led to fixes in the try-it guide (the
  strict check does run the late staged-edge check), the Ethernet
  gate-level row, the README timing claim and the AI-use page. Gates 1
  to 5 stand; 19a5513 stays the submission.
- 2026-12-14 day: finals over, the Hazel link was warmed. The three
  receiver builds with heavier wire models (v11, v12, v14) ran out of
  their 30 hours in detailed routing, and v15 was cancelled at about
  routing iteration 61 of 64 with 722 violations. The receiver keeps
  v2's clean layout and closes timing with a sign-off constraint that
  marks the debug-read path false; that path is proved false formally
  and the proof runs in erx's formal suite (CI passed on 61d2da8). v16
  (v2 plus the sign-off constraint, Hazel 2790134) and gate 7 on v2's
  netlist (Hazel 2790176, 74 groups) were submitted.
- 2026-12-14/15 night: the Hazel link was cold again, so v16 and gate 7
  stay uncollected. The choice between the three outcomes (v16 equals
  v2's netlist, v16 differs, v16 fails) is now one script with the next
  commands for each, including a sign-off timing rerun of v2's build
  with the constraint if v16 fails. The receiver draft now covers the
  12-14 builds and the false-path proof. Gates 1 to 5 stand; 19a5513
  stays the submission.
- 2026-12-15 day: the Hazel link was warm. v16 (Hazel 2790134) passed
  gate 6: every corner meets setup and hold with the sign-off constraint,
  LVS 0, and its netlist is byte-identical to v2's. Gate 7 on that
  netlist (Hazel 2790176) passed 74 of 74 groups and 137 of 137
  scenarios. v16's files were committed on erx (634bd41; gds run
  49607293025 passed packaging and the hosted precheck) and merged to
  main as 033939f (gds run 49629084110; test 49629084090 808 of 808).
  D-037 is adopted: the receiver is in the submission, and 19a5513 is
  kept as the tag fallback-19a5513. The write-up was then rewritten for
  TX and RX together (judge passes 34, 35 and 36 of 40).
- 2026-12-15/16 night: the chip was not touched; the packaged netlist,
  GDS and LEF on main still hash to the submitted values. A table in
  `hardening/README.md` and `docs/VERIFICATION.md` now maps every hash
  that names the build. The receiver's pins are labelled in `info.yaml`
  (gds run 49717847542: packaging and hosted precheck passed, packaged
  files unchanged). `scripts/try_eth_rx.sh` runs the receiver firmware
  on the golden model with a frame and prints the decoded frame (main
  e77f058). The README front, the Ethernet pages and the review trail
  for gate 7 were tightened after an internal judge pass (35 of 40).
  Seven new post-hardware programs went to main for four protocols:
  CRSF (2fcc25d), an S/PDIF receiver (f95266d), MIDI 1.0 (ff0fcdf) and
  ISO/IEC 7816-3 T=0 (33d8d47), each assembled with `--strict` and
  tested on the model and the RTL; none has run on the gate-level
  netlist. Counts on every page were recounted: 193 programs, 174 after
  the hardware, 102 protocols.
- 2026-12-16/17 night: the chip was not touched; the packaged netlist,
  GDS and LEF on main still hash to the submitted values. Eleven
  post-hardware programs went to main: the device side of PS/2
  (03fb11f) and pairs for five new protocols, FrSky S.Port (232f508), ccTalk (abfb6fa),
  Atari SIO (82db5ed), M-Bus (c95914e) and the Amiga keyboard link
  (cdbcb95), each pair assembled with `--strict`, tested on the model
  and on the RTL, and re-run on the RTL after each merge. ccTalk's and
  M-Bus's RTL scenarios use a scaled bit time; neither standard's own
  text was read. None has run on the gate-level netlist. Counts on
  every page were recounted with `tools/counts.py` at f3eb607: 204
  programs, 185 for protocols Loom was not designed for, 107 protocols.
- 2026-12-17/18 night: the chip was not touched; the packaged netlist,
  GDS and LEF on main still hash to the submitted values. Six new
  protocols went to main in firmware: PROFIBUS DP (763f54e), LocoNet
  (1f9cfea), the IBM PC/XT keyboard link (63939c5), Maerklin-Motorola
  (1cfe920), PJON SoftwareBitBang (24b9914) and a HART master over Bell
  202 (5f3a91e), each assembled with `--strict`, tested on the model and
  the RTL, and re-run on the RTL after each merge. Write-ups and counts
  went with them (cf7b98f, 6120109, 9206d7c): 213 programs, 194 for
  protocols Loom was not designed for, 113 protocols. The programs added
  since gate 7 were run on the submitted netlist with the submitted
  build's typical-corner cell delays, on this laptop: 16 of 16 groups passed, one for each
  new protocol (with gate 7, 90 groups and 153 scenarios, none failing;
  dbadf41, 6120109, 9206d7c, 4e669cc).
- 2026-12-18/19 night: the chip was not touched; the packaged netlist,
  GDS and LEF on main still hash to the submitted values. Twenty-one
  programs for thirteen new protocols went to main in firmware: SAE
  J1850 PWM (1d260c7), OpenTherm (961b155), the TI calculator link
  (f25bf1f), AS-Interface (30714e6), the PlayStation controller link
  (7069c27), rotary pulse dialing (a726022), Somfy RTS (fb2750a), the
  Macintosh M0110 keyboard link (8ad549c), a Microchip UPDI programmer
  (22d3ac6), Oregon Scientific v2.1 (3168148), Bell 103 (3a5ab61),
  Allen-Bradley DF1 (2513e18) and a WWVB time code generator (819dd09), each assembled with `--strict`, tested on
  the model and the RTL, and re-run on the RTL after each merge. A source
  check of the shipped MBP pair found its frame check written from memory
  with the wrong polynomial; it was corrected to the IEC 61158-2 CRC
  (0x1DCF) and recorded as BUGS row 15 (7e69c73). Two new modules shared
  a scenario name and CI's test job failed at collection on 4cde6b9; the
  AS-i scenario was renamed (1b5a3d5) and every push since checks that
  `test/test_fw.py` loads all modules. Write-ups and counts went with them
  (8dcab5a, 4cde6b9, 70d7fdb, 4785424, fd4de94, 2a6e6c7): 234 programs, 215
  for protocols Loom was not designed for, 126 protocols. Gate level on the
  submitted netlist with the submitted build's typical-corner cell
  delays, on this laptop: q17 to q30 passed, one group for each new
  protocol plus the corrected MBP pair (with gate 7, 104 groups and 167
  scenario runs, none failing), so every protocol has a scenario run at
  gate level. An HP-IL loop device was written and
  tested but held back: its pulse timing has no source yet. The README summary's gate-level
  count and the block diagram's clock note were also corrected (32d0264).
- 2026-12-19/20 night: the chip was not touched; the packaged netlist,
  GDS and LEF on main still hash to the submitted values. A judge pass on
  a clean checkout of main (77be7cf) scored 35 of 40. It found the
  gate-level claim too strong: the PDM microphone, the Sega 6-button pad
  and four bridges had no scenario of their own on the netlist. Hashing
  the files for a gate-level results record showed that the runs of
  groups q1 to q30 had used standard-cell and I/O model files that are
  not the build PDK's. Every q group was run again with the files gate 7
  used (IHP-Open-PDK e73adb40), with new groups for the PDM microphone,
  the Sega pad, HP-IL and the four bridges: 37 of 37 passed, so with gate
  7 there are 111 groups and 174 scenario runs, and every protocol row
  has a passing scenario (docs/reviews/d037-q-results.txt; e904ae4). The
  held HP-IL program was checked against HP's interface specification
  (82166-90017): its rest between bits was below the 1.9 us minimum, a
  ringing pulse was rejected and a frame ended on a quiet gap. It was
  corrected to frame by the sync and ignore a ringing pulse (7362eb3),
  tested on the model and the RTL, and merged (43cfdb5): 235 programs,
  127 protocols. Nine scenario names were defined in two modules, so
  `LOOM_FW_SET=all` did not load; the uncited copies were renamed
  (444ef07). From the judge's list: a "Ten to look at first" table
  replaced the README's dated batch tables, the Ethernet wording now
  agrees with ETHERNET.md, the later gds run 49717847542 is in the hash
  table, CI test run 50479032433 (909 of 909) is cited, and AI_USE.md
  covers 2026-12-16 to 12-19 (0922bc4).
- 2026-12-20/21 night: the chip was not touched; the packaged netlist,
  GDS and LEF on main still hash to the submitted values. The judge's two
  remaining small items were done: docs/info.md lists the post-hardware
  programs by date instead of one long sentence, and docs/TRY_IT.md says
  the scenario-naming rule dates from 2026-12-19 (96d43c6). Nine
  protocols were added in firmware, each assembled with `--strict`,
  tested on the golden model and the RTL, and run at gate level on the
  submitted netlist with typical-corner cell delays and the build PDK's
  cell models: Apple LocalTalk (a node and a sender), the Dreamcast Maple
  bus (host and controller), Z-Wave at baseband (R2 and R1), an SD card
  host in SD bus mode (card identification), the Apple II Disk II DOS 3.3
  sector format (writer and reader), a Nexa / HomeEasy remote and
  receiver, a Mode S / ADS-B receiver, an ARINC 717 flight data recorder
  link and the Commodore 64 tape format (saver and loader). The ARINC 717
  sync marks and bit order were first taken from the night's brief and
  were checked against the Holt HI-3717 data sheet before merging. Groups
  q38 to q46 all passed, so with gate 7 there are 120 groups and 183
  scenario runs, and every one of the 136 protocol rows has a passing
  gate-level scenario (docs/reviews/d037-q-results.txt). Counts at
  767c0f4: 251 programs, 232 written after the hardware for protocols,
  136 protocols.
- 2026-12-22/23 night: the chip was not touched; the packaged netlist,
  GDS and LEF on main still hash to the submitted values, and CI on
  96d43c6, cc8bdd9 and d5012a1 passed. Eleven protocols (18 programs) were added in
  firmware, each assembled with `--strict`, tested on the golden model
  and the RTL, and run at gate level on the submitted netlist with
  typical-corner cell delays and the build PDK's cell models: an
  Ethernet station that answers ARP and ping by itself (RFC 826, 792,
  1624), the ISO 11784/11785 FDX-B animal tag and reader, the Game Boy
  link port with the Game Boy Printer protocol, line 21 closed captions
  on the composite NTSC output, FlexRay frame coding at 2.5 Mbit/s,
  ISO/IEC 15693 (NFC-V) card and reader, the Spektrum SRXL2 receiver
  link, a quad-SPI flash reader, a USB Power Delivery sink on CC (BMC,
  4b5b, a software CRC-32 and the GoodCRC reply), vertical interval time
  code on the composite output and the UK MSF time code. Every constant
  the night's briefs gave from memory was checked against a document
  the program cites; two were corrected or completed that way (the
  NFC-V CRC's catalogue name, and USB PD's bit-rate window and
  end-of-message drive, which come from a TI transceiver data sheet;
  tTransmit stays marked unchecked). Groups q47 to q57 all passed, so
  with gate 7 there are 131 groups and 194 scenario runs, and every one
  of the 147 protocol rows has a passing gate-level scenario
  (docs/reviews/d037-q-results.txt). Counts at 3bf8b7b: 269 programs,
  250 written after the hardware, 147 protocols.
- 2026-12-23 (day): the USB Power Delivery Specification, Revision 3.3,
  Version 1.0, was downloaded from usb.org and the `usbpd_sink` timing
  checked against it. tTransmit is at most 195 us (Table 7.10), and
  requiring all four SOP K-codes is what 5.3.2.2 recommends, so both
  open items are settled. The check also found two faults: the GoodCRC
  went out 18 to 19 us after the source's last bit, under the 25 us
  tInterFrameGap that 5.3.4.9 requires before a reply, and TXEN rose
  2.4 to 3.9 us before the first edge, beyond tStartDrive (1 us). Fixed
  in firmware (1ac02ba): a 26.7 us gap before every frame, and TXEN
  raised as the first edge. The reply now comes 45.5 to 47.1 us after
  the message on the model, at 270, 300 and 330 kbit/s. New tests check
  both windows and the gap after the sink's own GoodCRC; they fail 6 of
  9 model tests on the first version. The RTL passed 3 of 3. At gate
  level on the submitted netlist, q55 ran again on the new program and
  q58 (the GoodCRC reply) was added: 2 of 2 passed, so there are 132
  groups and 196 scenario runs (docs/reviews/d037-q-results.txt). The
  chip was not touched.
- 2026-12-23/24 (night): the RTL test job had outgrown GitHub's
  six-hour limit (4 h 48 min at a103fdc; cancelled at six hours on
  ae376f8 and 2729070; on 7178b25 the runner lost contact). The `test`
  workflow now runs as seven parallel jobs, the hardware modules and six
  shards of the firmware scenarios chosen by `LOOM_FW_SHARD` (1fb9a5e);
  its first run (51508443105) passed all seven, the longest in 1 h 21
  min. The tools tests in the `lint` workflow (2 h 06 min to 3 h 14 min
  in one job) now run as four parallel jobs by test file (8d89e15).
  Then nine protocols Loom was not designed for, in three batches,
  15 programs: the AVR Tiny Programming Interface (programmer and
  target), DYNAMIXEL Protocol 2.0 (servo and controller), the PT2262 and
  EV1527 433 MHz remote codes, a CAN FD transmitter with bit-rate
  switching (Bosch's frame; no receiver, and the write-up says why), Qi
  wireless-power packets (both sides), Wireless M-Bus mode T1 (3-of-6
  chips), a T5577 tag writer and tag, an IEBus (Toyota AVC-LAN) node,
  and NOAA SAME / EAS headers (encoder and decoder). Each was written
  from documents the program cites; where none exists (IEBus bit
  timing) the figures are marked unchecked, and where a program falls
  short of its specification (the Wireless M-Bus receiver's 91 to 106
  kchip/s against 88 to 112; the TPI target's answer 20 ns past tCLOV)
  the write-up says so. Gate level on the submitted netlist: q59 to q68,
  one scenario per new protocol, 10 of 10 passed, so with gate 7 there
  are 142 groups and 206 scenario runs and every one of the 156 protocol
  rows has a passing gate-level scenario
  (docs/reviews/d037-q-results.txt). Counts at a1005e8: 285 programs,
  266 written after the hardware, 156 protocols. The chip was not
  touched.
- 2026-12-24/25 (night): nine more protocols Loom was not designed for,
  in four batches, 18 programs, and a receiver for CAN FD: KeeLoq
  rolling codes (the 528-round cipher computed on the chip, encoder and
  receiver with the counter window), NAVTEX (SITOR-B time diversity),
  DCS squelch codes (Golay(23,12) with a 23-rotation search), JJY,
  SMBus (PEC, clock-low timeout and ARP with UDID arbitration between
  two Loom devices), CCSDS telecommand CLTUs (BCH(63,56) single-error
  correction), Bluetooth LE advertising at 1 Mbit/s, the 2.4 GHz
  IEEE 802.15.4 O-QPSK PHY (the transmitter at the full 2 Mchip/s on
  three threads), Arm ITM trace on SWO, and a one-thread CAN FD
  receiver. Each cites the documents it was written from and reproduces
  their published examples where they exist (the Bluetooth sample
  packet, NICT's JJY minutes, all 83 DCS codewords of ETSI TS 103 236,
  the Yamcs CLTU vectors). Where a program falls short the write-up
  says so with numbers: the O-QPSK receiver runs at 214 kchip/s (no
  hardware correlator); the CAN FD receiver reaches 541 kbit/s data, not
  2 Mbit/s, and does not check CRC-21 (a full-rate three-thread design
  came to about 910 words of the 512 by count and was not finished).
  Gate level on the submitted netlist: q69 to q78, one scenario each, 10
  of 10 passed, so with gate 7 there are 152 groups and 216 scenario runs
  and every one of the 165 protocol rows has a passing gate-level
  scenario (docs/reviews/d037-q-results.txt). Counts at f98f923: 304
  programs, 285 written after the hardware, 165 protocols. The chip was
  not touched.
- 2026-12-25/26 (night): ten more protocols Loom was not designed for,
  in four batches, 20 programs: AIS (the ship identification burst, ITU-R
  M.1371-6, on the NRZI encoder and CRC unit, in a 256-bit slot), SSR
  Mode A/C (a transponder that times the P1 to P3 interrogation, honours
  P2 suppression and answers after 3 us, and a reply decoder), VHF
  Digital Selective Calling (ITU-R M.493-16: 1200 bit/s AFSK, time
  diversity, ECC), SGPIO (SFF-8485 drive-bay LED streams, initiator and
  backplane target) and eBUS (the heating-system bus: two Loom masters
  arbitrating on the address byte after SYN, escaping and the eBUS
  CRC-8, master and slave), FlySky i-BUS (servo receiver and a sensor on
  the half-duplex telemetry bus), INSTEON (the 131.65 kHz BPSK carrier
  made on the chip, each packet placed 800 us before a measured mains
  zero crossing, and a receiver) and ACARS (aircraft datalink: the
  phase-continuous MSK turns out to be biphase mark, so neither side
  needs a phase accumulator), a Toyota tyre-pressure sensor and its
  receiver (differential Manchester and CRC-8, from rtl_433's
  reverse-engineering) and a Daikin air-conditioner IR remote (the whole
  35-byte state in three frames with sums, and a receiver). Each cites the documents it was written
  from and reproduces published examples where they exist (pyais's
  position report for AIS, two captured telegrams from the ebusd wiki
  for eBUS, IBusBM's servo frame and ArduPilot's sensor packets for
  i-BUS, two rtl_433_tests recordings for the TPMS sensor, two
  IRremoteESP8266 sender outputs for Daikin). Where a document could not be read it says so: Mode A/C's
  windows come from a transponder installation manual, not ICAO Annex
  10 or RTCA DO-181; ACARS was written without ARINC 618; INSTEON's CRC
  comes from a published reverse-engineering and is unchecked on
  powerline. Where a program falls short the write-up says so:
  AIS has no UTC slot sync; DSC is VHF only and fills all 512 words
  with its decoder; eBUS dropped the lock counter and stop-bit checks to
  fit two masters. Gate level on the submitted netlist: q79 to q88, one
  scenario each, 10 of 10 passed, so with gate 7 there are 162 groups
  and 226 scenario runs and every one of the 175 protocol rows has a
  passing gate-level scenario (docs/reviews/d037-q-results.txt). Counts
  at 92343e5: 324 programs, 305 written after the hardware, 175
  protocols.
  The chip was not touched.
- 2026-12-27/28 (night): the weekly AI judge pass on a clean checkout of
  main df71210 scored 35/40 (flexibility 9, protocols 9, architecture 8,
  verification 9) and the AI-use page 6/10, because that page stopped at
  2026-12-19. Its top items were applied in 76510f5: the README's
  gate-level cell went from 8,325 characters to three sentences (the
  night-by-night log moved to docs/VERIFICATION.md L5), the 58-line
  protocol paragraph and the Protocols cell were cut to counts, the CI
  test run on df71210 is cited (51927851039, 1,081 of 1,081 passed in
  seven jobs), docs/writeup/AI_USE.md covers the nights to 2026-12-26,
  FAMILIES and FLEXIBILITY give their history as tables, and a new tool,
  `python -m tools.gl_coverage`, maps every row of the protocol table to
  the gate-level group and scenario that passed for it
  (docs/reviews/gl-coverage.md). Then three more protocols Loom was not
  designed for: the COSPAS-SARSAT 406 MHz distress beacon message (C/S
  T.001; the model reproduces the document's two worked BCH examples),
  FLEX paging at 1600 bit/s (from multimon-ng; the ARIB/TIA standard was
  not read) and the DisplayPort AUX channel, source and sink (VESA
  DisplayPort 1.1a; a finding: an exact 0.5 us UI would vary by up to
  66 ns on a 4-clock slot, so the UI is 24 clocks, 0.528 us). A fourth,
  SSI, turned out to ship already inside the BiSS programs. Gate level
  on the submitted netlist: q89 to q91, 3 of 3 passed, so with gate 7
  there are 165 groups and 229 scenario runs and all 178 protocol rows
  are covered. Counts at a79f1b0: 330 programs, 311 written after the
  hardware, 178 protocols. A second batch added a Wake-on-LAN listener
  on the 10BASE-T receiver (it scans each frame for the magic packet as
  the words stream in, with no frame buffer, and wakes only on a good
  FCS; AMD's 1995 white paper), MAVLink 2 (a flight-controller node and
  a ground-station parser that share one receiver to fit in 500 of 512
  words) and EnOcean radio telegrams (ERP1; the preamble and start of
  frame turn out to be the 8/12 code of one byte, so they go through the
  data loop). Gate level q92 to q94, 3 of 3 passed: with gate 7, 168
  groups and 232 scenario runs, and all 181 protocol rows covered.
  Counts at f58f760: 335 programs, 316 written after the hardware, 181
  protocols. A third batch added Philips RC-MM infrared (the space after
  each mark carries two bits), a Microchip PIC low-voltage ICSP
  programmer and device (the programming specification overruled four
  of the brief's constants; as a device Loom answers 220 ns after the
  clock edge against an 80 ns limit, a stated finding) and the HCS08
  single-wire Background Debug Mode host and target (the target keeps up
  only to a 5 MHz BDC clock, stated). Gate level q95 to q97, 3 of 3
  passed: with gate 7, 171 groups and 235 scenario runs, and all 184
  protocol rows covered. Counts at b868795: 341 programs, 322 written
  after the hardware, 184 protocols. A fourth batch added the DNP3
  serial data link layer, master and outstation (CRC-16/DNP after every
  16-byte block; opendnp3's published frames matched byte for byte; IEEE
  1815 could not be read) and 9600 baud G3RUH packet radio carrying
  AX.25 (the scrambler runs on its own thread and the receiver's
  unscrambler locks by itself after 17 bits). Gate level q98 and q99,
  2 of 2 passed: with gate 7, 173 groups and 237 scenario runs, and all
  186 protocol rows covered. Counts at a54a5b0: 345 programs, 326
  written after the hardware, 186 protocols. The chip was not touched.
- 2027-01-01/02 (night): three more protocols Loom was not designed
  for, one batch. The IEC 60870-5-101 link layer (FT 1.2), master and
  outstation: the serial telecontrol link of European grids, beside
  DNP3; the IEC parts were not read, so it follows lib60870, Wireshark
  and Beckhoff's TF6500 telegrams (three checked byte for byte), and to
  fit 510 of 512 words user data is cut to 8 bytes each way. OSDP, the
  RS-485 successor to Wiegand, control panel and reader: the SIA
  specification was not read, so it follows LibOSDP (five of its test
  packets reproduced byte for byte); a finding: OSDP's CRC runs most
  significant bit first on a UART that sends least significant bit
  first, so both programs compute it from the packet buffer; no secure
  channel. The u-blox UBX GNSS protocol, host and receiver stand-in
  (u-blox UBX-13003221 R28, pyubx2's frames byte for byte): the host
  picks UBX frames out of a mixed NMEA stream and keeps the Fletcher
  checksum in firmware, because the CRC unit computes CRCs only. Gate
  level q100 to q102, 3 of 3 passed: with gate 7, 176 groups and 240
  scenario runs, and all 189 protocol rows covered. Counts at 86ce33c:
  351 programs, 332 written after the hardware, 189 protocols. The chip
  was not touched.
