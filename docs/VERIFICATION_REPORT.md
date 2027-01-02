# Loom verification report

A living document, started 2026-09-22 (D-030) and finished at the RTL freeze.
It describes `main` as of the date in the changelog at the bottom; at the
freeze it is pinned to the commit the final `gds` run was made from. Every
number here has a source in the repository (`docs/VERIFICATION.md`,
`docs/AREA.md`, `docs/BUGS.md`, `formal/README.md`, `docs/DECISIONS.md`), and
the commands in section 9 reproduce them.

The submission is main 033939f (2026-12-15, D-037): the chip with the
10BASE-T serializer (transmit) and receiver, hardened on NC State's
Hazel cluster as job 2790134 and packaged by gds run 49629084110. The
earlier submission, 19a5513 (run 44475555796), is kept as the tag
`fallback-19a5513`. Sections 4, 6 and 7 say which netlist each result is
on.

## 1. What this chip is, and what "verified" means here

Loom is a protocol emulator: a four-thread barrel-pipelined I/O processor
with deadline-based timing, per-thread bit engines and a host port, meant to
be reprogrammed for a protocol after fabrication (`docs/ARCHITECTURE.md`).
The claim to be verified is therefore not "a UART came out", but that the
cycle-exact contract in `docs/SEMANTICS.md` holds on the hardened netlist:
that every instruction does what the text says, on the clock it says, and
that a thread's timing does not depend on what the other threads do.

The evidence is organised in the layers of `docs/VERIFICATION.md`, L0 to
L8, each with named checks. This report says, for each layer, what exists,
what it found, and what it would miss.

## 2. Nothing has run on hardware before silicon

The plan included an FPGA prototype. It was dropped on 2026-09-21 (D-024):
the full design needs 7,732 LUT4 and the board on hand, an iCEBreaker
(iCE40UP5K), has 5,280; the project did not buy a larger board. So nothing
in this report comes from a bench. The Tiny Tapeout silicon, if the design
is selected, is the first hardware, and the L6 bench checks in
`docs/VERIFICATION.md` are the chip's bring-up plan, listed as open.

What stands in for a bench is the combination below. None of these is a
substitute for silicon on its own; together they cover what a bench would
have shown, except analogue behaviour of the pads, which the flow's sign-off
covers by construction.

| Layer | What runs | Where the numbers come from |
|---|---|---|
| L2 co-simulation | the RTL and an independently written golden model, in lockstep on every cycle, on constrained-random programs with the host port driven during the run | `test/test_cosim.py`, `tools/loomgen` |
| L3 protocol tests | the firmware programs (UART TX/RX, SPI master and slave, I2C master and a 24C02-style I2C EEPROM slave, WS2812, PS/2 host, JTAG and SWD masters, a CAN 2.0A node, a USB low-speed HID device, a Manchester loopback) against Python protocol models, the same test bodies on the model and on the RTL through the real SPI pads | `tools/tests/test_fw_*.py`, `test/test_fw.py` |
| L5 gate level | the firmware scenarios on the hardened netlist with the foundry's cell models and typical-corner cell delays; up to 19a5513 also the whole cocotb suite in CI (`gl_test`), which the submission's packaging-only workflow no longer runs | `scripts/gl/`, on Hazel for the submission (job 2790176); `gl_test` job up to 19a5513 |
| L4 formal | properties on the scheduler, FIFOs, timer, pins, SPI port, decoder, thread isolation, the Ethernet serializer and the Ethernet receiver, and the proof behind the one sign-off timing exception, unbounded where the engine closes them (section 4) | `formal/`, `scripts/formal.sh` |
| L7 mutation | one-line faults in the RTL, each run against the suite until something fails: 823 in the M2 pass, 911 in the freeze-time run, 385 on 19a5513's RTL, 1,363 + 71 on the receiver and its wiring | `tools/mutate` |

## 3. Method: one contract, two independent implementations

- `docs/SEMANTICS.md` is the contract. `src/` (the RTL) and `tools/loomsim`
  (the golden model) were written from it in separate sessions, and the
  author of each was not allowed to open the other (`docs/VERIFICATION.md`,
  METH-1). Tests may read both.
- `isa/isa.yaml` is the only place an encoding lives; `tools/loomisa`
  generates the decoder module, the constants header, the ISA document and
  the formal decode properties from it, and CI fails if any is stale.
- Every bug found by a test, a proof or a mutant is a row in `docs/BUGS.md`
  with the check that caught it and the check that now covers it.
- Verification code was written by AI (Claude, directed from `docs/PLAN.md`)
  under the owner's direction (`docs/writeup/AI_USE.md` says what he did
  and did not review); the split above is what keeps the two sides
  from agreeing by construction. Where a divergence between model and RTL
  was decided by quoting `docs/SEMANTICS.md`, the spec question and its
  resolution are in `docs/spec-questions/`.

## 4. Evidence by layer

The state at the submission (main 033939f, built as Hazel 2790134) and
at main 77be7cf (2026-12-19), which adds firmware, tests and documents
but leaves `src/` as it was at 033939f. The counts in this section are
those of section 9's Counts table, which gives each one's source and
date: some are measured with `python -m tools.counts`, some are given
from a CI run or a local run, and some are counted by hand. Where a
layer below keeps an older figure (the L2 coverage bins, the earlier
mutation passes), its date is given with it. This section was first
written on 2026-11-05 at main 6e230f7 and refreshed on 2026-11-15; its
counts from then (739 cocotb tests, 3,527 Python tests) are replaced
here.

- L0 static: Verilator `-Wall` lint on the TT top and the generated decoder;
  Yosys synthesis sanity; generated-file freshness; interface lists checked.
- L1 unit: CI's `test` job runs every cocotb test on the RTL: the unit
  and integration modules (`test_alu`, `test_be`, `test_ctrl`,
  `test_fifo`, `test_flops`, `test_host`, `test_irq`, `test_mem`,
  `test_pins`, `test_setpd`, `test_timing`, `test_uart`), the
  co-simulation tests, the firmware scenarios and the Ethernet
  serializer's and receiver's chip tests. On the submission, 808 of 808
  passed (run 49629084090, main 033939f); on main 77be7cf, 909 of 909
  passed (run 50479032433, 2026-12-19). The tools and the golden model
  have 3,726 Python tests that passed, 1 skipped, on 033939f before the
  push (eight shards; one more fails only when run in a git worktree and
  passes from the main checkout). Section 9 (Counts) gives the source of
  each of these numbers.
- L2 co-simulation: lockstep on every cycle (retire record, pads, `HOST_IRQ`,
  guard registers, periodic full state), both sides built from `CTRL.CAPS`
  so every built feature is exercised; 578 coverage bins, 33 empty with a
  recorded reason each; four of five hand-written mutants killed at the first
  seed.
- L3 protocol: 2,622 scenarios on the model and 985 of them on the RTL in
  every CI run, in 205 test modules over 351 programs (counted at 86ce33c,
  with the HP-IL loop device and the LocalTalk, Maple bus, Z-Wave, SD
  card host, Disk II, Nexa, ADS-B, ARINC 717, C64 tape, `eth_ping`,
  FDX-B, Game Boy Printer, line 21 caption, FlexRay, NFC-V, SRXL2,
  quad-SPI flash, USB Power Delivery, VITC, MSF, TPI, DYNAMIXEL,
  PT2262/EV1527, CAN FD, Qi, Wireless M-Bus, T5577, IEBus, SAME, DCS,
  NAVTEX, KeeLoq, CCSDS CLTU, JJY, SMBus, Bluetooth LE, O-QPSK, ITM
  trace, CAN FD receiver, AIS, Mode A/C, DSC, SGPIO, eBUS, i-BUS, INSTEON, ACARS, TPMS, Daikin, COSPAS-SARSAT, FLEX, DP AUX, Wake-on-LAN, EnOcean, MAVLink, RC-MM, PIC ICSP, HCS08 BDM, G3RUH, DNP3, u-blox UBX, IEC 60870-5-101 and OSDP programs merged,
  on 2027-01-02 by `tools/counts.py`; 351 includes `eth_tx`,
  `eth_rx` and `eth_echo`, the three programs for new hardware, and
  `hc595_seg7`, the 2026-11-19 judge-style trial;
  15 written with the
  hardware, two of them small UART demos, and 332 after it was complete for protocols Loom was not designed
  for: D-035 and the backlog since, `docs/FLEXIBILITY.md`). Two runs four
  programs at once, one per thread, and checks that each one's pin edges
  fall on the same clock as when it runs alone (`test_fw_four_at_once`
  with design targets, `test_fw_four_at_once_d035` with post-hardware
  programs only: ISO-1 on the pins). The 1,637 left out of the routine RTL
  run are slow cases, each marked with the reason: 115200-baud UART reception, most of the SPI mode
  sweep, the longest PS/2 frames, the USB host at +-0.25 per cent of the bit
  rate, the 257-byte EEPROM read, and the long cases of the later programs;
  the 14 there were before D-035 all pass on the RTL in a separate run,
  last repeated on 2026-09-26 after the T-1 firmware fixes), with
  no divergence between the sides, including error cases
  (framing error, NACK, clock stretching, CAN CRC, stuff and form errors and
  a missing ACK, USB retries and STALL). The USB device meets every USB 2.0
  low-speed timing limit it is checked against in the bit engine's manual
  mode.
- L4 formal: 29 properties before the Ethernet receiver, and the
  receiver's ERX properties and DBG-FP on top (the receiver bullet below;
  `formal/README.md`). The 29 are the 22 before D-036 and the Ethernet
  serializer's 7 (ETX-1 to ETX-5, ETX-READ, SCHED-ETX, proved 2026-11-08;
  `formal/README.md` has engine, depth and time per property); SCHED-1..3, FIFO-1B and SPI-1A..C proved unbounded by `abc pdr`,
  the rest by k-induction or exhaustively; every group has cover points
  against vacuity; SCHED-2 was extended to the slice A encoder state on
  2026-09-22 and re-proved; ISO-1, thread isolation, proved unbounded the
  same day by `abc pdr` on a two-copy miter with the host debug port quiet
  (thread 0's whole state compared every cycle, whatever the other three
  threads run; a depth-24 BMC cross-check), extended on 2026-09-23 to slice
  B's data-memory state and the thread's own stores (F-7) and proved for all
  four threads; WAIT-1's completion
  rule proved and its bound checked to depth 40. The L4 list has nothing
  unattempted. Two more findings, F-4 and F-5, are wording corrections.
- M3 slice A (2026-09-22) as a worked example of the method: the golden
  model and the RTL of the bit-engine encoders, stuffing and differential
  output were written from one paragraph of SEMANTICS (6.9.1) by two agents
  that never saw each other's code; each recorded its spec questions (eight
  and nine) and the readings agree everywhere they overlap; the
  co-simulation, with the generator driving the new configuration bits,
  found no divergence in the default run or in a 40-seed sweep, with all 25
  new coverage bins hit.
- L5 physical, the submission (main 033939f, `hardening/README.md`):
  Hazel build 2790134, setup and hold met at every corner at 22 ns
  (slow +0.363 ns, typical +6.679, fast +6.574; hold +0.514, +0.229,
  +0.067; 0 violations), with one setup-only false path, from the
  instruction memory's read data to the host debug read flops, proved
  false on the whole chip (DBG-FP); route DRC 0, LVS 0 errors, antenna
  0. Gate level with typical-corner cell delays on the submitted
  netlist (Hazel 2790176): 74 of 74 groups, 137 of 137 scenarios; 37
  groups q1 to q37 on 2026-12-20, on the same netlist and SDF and gate
  7's cell-model files, 37 of 37 passed; four more, q38 to q41 on
  2026-12-21 (Z-Wave, LocalTalk, the Maple bus, the SD card host), 4 of
  4 passed; and q42 to q44 (the Disk II reader, the Nexa receiver, the
  ADS-B receiver), 3 of 3 passed; and q45 and q46 (ARINC 717, the
  Commodore 64 tape loader), 2 of 2 passed; and q47 on 2026-12-23
  (`eth_ping` answering an ARP request; 2.21 ms simulated, 1,517 s,
  04:40 to 05:07 UTC, on the same netlist, SDF and cell-model files as
  q38 to q46), passed; and q48 (the FDX-B tag against a model reader;
  3.55 ms simulated, 1,904 s, 05:14 to 05:46 UTC) and q49 (the Game Boy
  Printer and console on two threads; 3.31 ms simulated, 1,921 s, 05:26
  to 05:59 UTC), run the same way, passed: q47 to q49, 3 of 3; and q50 (the line 21 caption pair; 2.27 ms
  simulated, 1,242 s) and q51 (the FlexRay transmitter's conformance
  codeword; 1.28 ms simulated, 830 s), 2 of 2; and q52 (the NFC-V
  reader's INVENTORY; 3.45 ms simulated, 1,782 s, 06:52 to 07:23 UTC),
  q53 (the SRXL2 device answering a handshake; 4.32 ms simulated,
  2,274 s, 07:05 to 07:44 UTC) and q54 (the quad-SPI flash reader's
  JEDEC ID; 0.85 ms simulated, 736 s, 07:27 to 07:41 UTC), 3 of 3
  (q47 to q54, 8 of 8); and q55 (the USB Power Delivery sink given a
  message with a CRC error; 3.00 ms simulated, 1,169 s, 07:44 to 08:05
  UTC) passed; and q56 (the VITC encoder on line 14 of field 1; 2.30 ms
  simulated, 1,212 s) and q57 (the MSF generator's minute; 3.25 ms
  simulated, 1,610 s), 2 of 2; and, after the USB PD sink's timing fix
  (checked against the USB PD specification), q55 again and q58 (its
  GoodCRC reply), 2 of 2; and on 2026-12-24 q59 (the TPI programmer's
  enable, both guard times and the signature; 1.69 ms simulated, 1,376 s)
  and q60 (the TPI target's parity error, wrong key, BREAK and reset;
  3.15 ms simulated, 1,982 s), run together from 05:01 to 05:36 UTC, 2
  of 2; and q61 (the DYNAMIXEL servo's stuffed WRITE and READ; 4.23 ms
  simulated, 2,281 s) and q62 (the PT2262 receiver decoding the captured
  EV1527 word; 2.24 ms simulated, 1,454 s), 2 of 2; and q63 (the CAN FD
  transmitter sending four bytes, acknowledged; 2.09 ms simulated,
  1,333 s), q64 (the Qi modulator sending a Control Error packet;
  1.01 ms simulated, 851 s) and q65 (the Wireless M-Bus receiver
  flagging a bad code word; 2.96 ms simulated, 1,318 s), 3 of 3; and q66
  (the T5577 writer writing a block and reading it back; 2.08 ms
  simulated, 1,537 s), q67 (the IEBus unit sending a write that no slave
  acknowledges; 2.71 ms simulated, 1,695 s) and q68 (the SAME encoder
  starting its preamble; 1.07 ms simulated, 954 s), 3 of 3; and q69
  (the KeeLoq transmitter sending a held press; 3.06 ms simulated,
  2,103 s), q70 (the NAVTEX transmitter sending a message; 2.56 ms
  simulated, 1,955 s) and q71 (the DCS encoder sending two codes and the
  turn-off code; 1.02 ms simulated, 1,078 s), 3 of 3; and q72
  (the CLTU receiver correcting single errors; 2.03 ms simulated, 1,446 s), q73
  (the JJY generator's first seconds; 2.23 ms simulated, 1,552 s) and q74
  (the SMBus device given a byte with PEC and a bad PEC; 2.83 ms simulated, 1,369 s), 3 of 3; and q75
  (the BLE transmitter sending the specification's sample packet; 1.20 ms simulated, 838 s) and q76
  (the 802.15.4 O-QPSK transmitter's example frame; 1.68 ms simulated, 1,001 s), 2 of 2; and q77
  (the ITM trace source sending a sync, stimulus writes of 1, 2 and 4 bytes and an overflow in Manchester; 1.14 ms simulated, 598 s), passed; and q78
  (the CAN FD receiver acknowledging an eight-byte frame; 1.69 ms simulated, 728 s), passed; and q79
  (the AIS transmitter and receiver passing a position report through one slot; 2.93 ms simulated, 1,917 s) and q80
  (the Mode A/C transponder answering a Mode A interrogation with SPI; 0.84 ms simulated, 849 s), 2 of 2; and q81 (the DSC transmitter's first three bits; 2.47 ms simulated, 1,550 s, 05:30 to 05:57 UTC on 2026-12-26) passed; and q82 (the SGPIO initiator sending three four-drive streams bit for bit and reading SDataIn back; 1.90 ms simulated, 1,041 s, 05:44 to 06:02 UTC on 2026-12-26) passed; and q83 (the eBUS master sending a one-byte broadcast after the first SYN; 2.33 ms simulated, 1,036 s, 06:24 to 06:42 UTC on 2026-12-26) passed; and q84 (the i-BUS sensor answering a discover poll; 1.53 ms simulated, 1,014 s, 07:21 to 07:39 UTC on 2026-12-26) passed; and q85 (the INSTEON transmitter's first packet at the zero crossing; 3.19 ms simulated, 1,672 s, 07:35 to 08:03 UTC on 2026-12-26) and q86 (the ACARS transmitter into the receiver, a short block; 2.99 ms simulated, 1,707 s, 07:45 to 08:14 UTC), 2 of 2; and q87 (the TPMS sensor into the receiver on one chip; 1.78 ms simulated, 907 s, 08:47 to 09:03 UTC on 2026-12-26) passed; and q88 (the Daikin receiver given two short frames, the first with a bad sum; 2.61 ms simulated, 1,168 s, 09:04 to 09:24 UTC on 2026-12-26) passed; so 162
  groups and 226 scenario runs in all (224
  distinct:
  q23 re-runs a gate 7 scenario on the corrected MBP firmware, and q55
  ran before and after the fix), none
  failing. Then q89 (the SARSAT beacon sending the document's example message; 1.41 ms simulated, 902.52 s, 05:10 to 05:27 UTC on 2026-12-28) passed; q90 (the FLEX transmitter's block 0) passed (3.88 ms simulated, 2,084 s) and q91 (the DP AUX source reading the receiver capabilities) passed (1.39 ms simulated, 1,094 s), 05:31 to 06:07 UTC; with them 165 groups and 229 scenario runs (227 distinct), none failing. Then q92 (the Wake-on-LAN listener woken by an EtherType 0x0842 frame; 1.87 ms simulated, 1,187 s, 06:38 to 06:59 UTC on 2026-12-28) passed; q93 (the EnOcean switch sending a rocker press) passed (1.67 ms simulated, 1,306 s); q94 (the MAVLink ground-station parser dropping a bad CRC) passed (3.12 ms simulated, 1,798 s); with them 168 groups and 232 scenario runs (230 distinct), none failing. Then q95 (the RC-MM sender into the receiver, 12 bits; 1.55 ms simulated on the RTL) passed (1,551,585 ns simulated, 1,238.58 s); q96 (the PIC ICSP programmer entering with the key and reading the device ID; 1.15 ms simulated on the RTL) passed (1,146,605 ns simulated, 1,005.90 s); q97 (the BDM host and target together; 2.98 ms simulated on the RTL) passed (2,977,325 ns simulated, 1,386.09 s); with them 171 groups and 235 scenario runs (233 distinct), none failing. Then q98 (the G3RUH receiver locking from a wrong unscrambler state; 2.94 ms simulated on the RTL) passed (2,941,005 ns simulated, 1,839.30 s); q99 (the DNP3 master requesting link status; 2.17 ms simulated on the RTL) passed (2,171,085 ns simulated, 1,401.53 s); with them 173 groups and 237 scenario runs (235 distinct). Then q100 (the UBX host sending a CFG-MSG and taking its ACK-ACK; 2.70 ms simulated on the RTL) passed (2,697,165 ns simulated, 4,436.17 s); q101 (the OSDP control panel resending a poll with the same sequence number; 3.82 ms simulated on the RTL) passed (3,815,085 ns simulated, 4,365.73 s); q102 (the IEC 101 outstation answering a link status request; 2.18 ms simulated on the RTL) passed (2,177,165 ns simulated, 3,022.77 s); with them 176 groups and 240 scenario runs (238 distinct). Of
  the README's 189 post-hardware protocol rows, every one
  has a scenario that passed at gate level. The
  hosted precheck passed on the packaged files (erx run 49607293025,
  main run 49629084110), whose SHA-256 equal the build's.
- L5 physical, earlier netlists: DRC, LVS and antenna clean; precheck clean; `gl_test` 109 of
  109 on the last full hardening (run 37547764383, the BUGS 11 fix at 8x4;
  the one test of the flop-memory build is skipped there). With that run's
  typical-corner cell delays (PHY-GL-SDF), one firmware scenario per
  protocol and the four-at-once demo, 14 of 14, passed on the netlist;
  on 2026-10-27, 16 of 16 more: each D-035 program, and each program the
  common-settings gaps changed; 22 of 22 for D-035 by 2026-10-29; 13 of 13
  for the programs of 2026-11-02/03 and 13 of 13 run on 2026-11-05 (those
  of 2026-11-04/05 and `bridge_ir_ws2812`), and the post-hardware
  four-at-once demo on 2026-11-06, and the later batches through
  2026-11-07, each candidate scenario named in
  `docs/VERIFICATION.md` (PHY-GL-SDF): 122 of 122 in all, none failing
  (that section's running total, 2026-11-08 at 7f22b58).
- The Ethernet receiver (D-037, `loom_erx.v`), the one hardware change
  since 19a5513, at every layer (`docs/VERIFICATION.md` has each in its
  layer). Spec: SEMANTICS 6.13, twelve drafts, eight reviews by a
  different model (Fable 5.2) that found 23 must-fix problems (4 stopped draft 0.1; the 19 later ones all
  applied; `docs/reviews/d037-spec-review.md`). L1: 25 unit tests (`test/test_erx.py`). L2: model and RTL by
  separate agents; 200 co-simulation seeds with the receive line driven
  by a line source written from IEEE 802.3, 0 divergences, 137 of 154
  coverage bins. L3: `eth_rx` 21 of 21 and `eth_echo` 5 of 5 on the RTL;
  on the model, at the standard's 13.5 ns of jitter every line of the
  grid lost 0 frames, and at 14.0 ns one line lost 1 of 500,000,
  disclosed. L4: every receiver assertion proved unbounded (ERX-12: one
  clock of the RTL equals a literal reference from every state meeting
  the invariants); thread isolation ISO-1 re-proved with the receiver as
  a split proof. L7: 1,363 mutants of `loom_erx.v` (1,191 killed, 172
  equivalent with reasons, 0 open) and 71 of its wiring (65 killed, 6
  equivalent, 0 open). L5: below.
- L7 mutation: the M2 pass, 823 mutants, 99.7 per cent killed with 44
  documented equivalents set aside (`tools/mutate/equivalents.json` gives
  each its reason). The freeze-time run on d1ea0ac (2026-09-29, D-033): 911
  mutants, 99.9 per cent killed with 60 equivalents set aside, every module
  at 99.6 per cent or better, after eleven holes it found were closed by new
  tests; its one open survivor led to a real bug, BUGS 11, fixed on
  2026-10-05 (section 5).
  On 19a5513's RTL (run 2026-11-24/25): the two modules
  changed since then, `loom_core` (300 sampled) and `loom_pins` (all), 385
  mutants, 359 killed and 26 equivalent, none open, 100 per cent with the
  equivalents set aside.

## 5. What verification found

The ledger in `docs/BUGS.md` has fifteen rows (the last 2026-12-19, the
IEC 61158-2 MBP programs' frame check, shipped wrong and corrected); the formal
findings are F-1 to F-7 in `formal/README.md`; the M2 mutation pass found
eight holes in the test suite and the freeze-time run eleven more and one
bug. Per layer:

| Found by | What | Where recorded |
|---|---|---|
| L0 lint (CI) | width warnings in the M0 top | BUGS 1 |
| L5 gate-level (CI) | the template's gate-level Makefile omitted the PDK primitives file | BUGS 2 |
| RTL review against the spec, confirmed by a unit test | the `TICK_SEEN` rule lost a tick landing between a slot's X cycle and its commit (a spec bug: RTL, model and text fixed together) | BUGS 3, SEMANTICS 4 |
| L5 gate-level (CI), RTL-vs-netlist net diff | a test that never reset thread 1 ran unwritten memory; the netlist spread the X into a pin register where the RTL had hidden it | BUGS 4 |
| L4 formal, PIN-1 | **a real bug**: an open-drain pin could drive high on a shared bus, depending on the order three registers were written in | BUGS 5, D-023, F-2 |
| L4 formal, TIMER-1 | the property as worded was false: `reached` is a half-window compare, not monotone | F-1, SEMANTICS 4 |
| L4 formal, SPI-1 | a reset while SCK is high inserts a phantom edge; the host protocol now says to release CS_n around a reset | F-3, HOST_PROTOCOL |
| Deadline checker, T-1 | the budget after a `SETD` assumed the `SETD` ran on its tick; three programs had real timing faults it hid (a UART start bit 4 clocks short after some idle gaps, JTAG TCK at 36/28 clocks on 26 of 87 half periods, SWD high phases of 20 and 28 clocks where 32 were meant) | T-1, VERIFICATION.md; each program fixed with an edge-by-edge test |
| L7 mutation | eight promises no test compared (debug-register cross-talk, `CSRR TICK_FRAC`, `BE_CFG` readback, MISO idle level, CS_n rising mid-byte, `PIN_IN[15:13]`, `TICK_INT = 0` and long periods, `CTRL.RESET` setting TD) | VERIFICATION.md L7 table |
| L7 mutation, freeze-time run | eleven more, seven of them about threads 1 to 3 or another thread's state (`LD`/`ST` and debug 0x28 on threads 1 to 3, what `CTRL.RESET` clears per thread, per-thread bit-engine CSRs, host IMEM access at every clock phase, a `CSRW TD` far from NOW) | VERIFICATION.md L7, freeze-time run |
| L7 mutation, freeze-time run | **a real bug**: a pending store the host writes at debug 0x28 does not store, because the RTL keeps a hidden copy of the access type (reachable only through that debug write) | BUGS 11, fixed 2026-10-05 |

No mutant survives without a documented reason. The last one, in
`loom_timer`, had been read as reachable only through a CTRL.RESET of a
running thread, which the host protocol calls undefined; slice B made it
reachable by a legal program (an `LD` of a word that encodes `SETD`), and a
new `test_mem` check kills it. It had gone unnoticed because the mutation
ladder's module list predated slice B and never ran `test_mem`. The other
survivor of the first pass was removed by D-028, which deleted the logic it
lived in, and TIMER-2 now proves the property it exposed.

## 6. Physical results

**The submission: Hazel build 2790134 (2026-12-14/15).** The design with
the receiver cannot be hardened inside GitHub's six-hour `gds` job (an
estimated 16.4 h on GitHub's runner). The organisers accepted, on
2026-12-13, a GDS hardened elsewhere with its LEF and netlist committed
to the repo, packaged by Tiny Tapeout's custom GDS action, with the build
scripts, configuration, versions and timing and LVS reports beside it;
only the hosted precheck has to pass on GitHub. `hardening/README.md` is
that record. The build ran the Tiny Tapeout flow (LibreLane 3.1.0.dev8,
IHP-Open-PDK e73adb40, tt-support-tools 53ac72e) on 20 CPUs for 19.7 h:
50,136 standard cells, utilisation 57.7 per cent, die area 1.22526e6
um^2. At 22 ns (45 MHz), every corner meets setup and hold: slow corner
+0.363 ns setup and +0.514 ns hold, typical +6.679 and +0.229, fast
+6.574 and +0.067, 0 violations. Route DRC 0, LVS 0 errors, antenna 0.
Magic DRC reports 57,924 findings and 12 illegal overlaps, the same as
the earlier routed build whose GDS passed the hosted KLayout precheck;
the flow does not treat them as errors (below). The hosted precheck
passed on the packaged files in erx run 49607293025 and main run
49629084110, and the packaged netlist, GDS and LEF have the same SHA-256
as the build's.

Timing closed with one exception, stated in `src/loom.sdc` and used at
sign-off only: a setup-only false path from the 16 read-data pins of
the instruction-memory macro to the 16 host debug read flops. Without
it the same netlist misses the slow corner by 1.629 ns on four of those
flops. The path cannot carry a value in one clock: when the register
read address comes from the instruction word, the debug read register
does not load the register file's output. Formal property DBG-FP proves
this on the whole chip's RTL, with two broken variants of the read logic
that must fail and do (`formal/README.md`). Before this build, several
settings were tried; the ones that changed placement or routing missed
timing, stopped on a router error, or did not finish routing in 30 h (D-037, amendment of
2026-12-14). The submitted build keeps the routing settings of the one
build that routed clean and adds only the sign-off constraint file; its
netlist is byte-identical to that build's.

**Earlier hardenings.** From `docs/AREA.md`, the last full hardening (run 37547764383, `main`
fdd16ef, 2026-10-07: the BUGS 11 fix's design on the 8x4 block, D-034):
31,268 standard cells plus one 512x16 SRAM macro on an 8x4 Tiny Tapeout
block (utilisation 41.1 per cent), DRC, LVS and antenna clean, precheck
clean, gate-level tests 109 of 109 (the one test of the flop-memory build
is skipped). Timing at 20 ns: +5.49 ns setup at the typical corner (the
flow's sign-off corner), +10.64 ns fast, and -3.05 ns at the slow corner
(1.08 V, 125 C) on 24 endpoints, so the datasheet states 50 MHz at the
typical corner and about 43 MHz over every corner. Detailed routing took
2 h 52 min and the `gds` job 4 h 04 min. The same design at 6x4 (run
37475045879, e52759a) passed every job too, with +5.16, +10.44 and -3.65
ns and a 4 h 43 min job, and is the fallback if 8x4 is withdrawn. Before
the fix, D-031's run (35940928210) had +5.38, +10.60 and -3.53 ns, and a
second hardening of that unchanged design on 2026-09-28 (run 36366875261)
reproduced every one of its numbers exactly: the flow is deterministic for
identical inputs, and only the runner's speed changed the time (the `gds`
job took 5 h 11 min against 5 h 02 min).

The Ethernet serializer's first hardening (run 42552064139, branch `eth`
35fb307, 2026-11-09): 32,231 standard cells (+963, +3.1 per cent), 42.1
per cent utilisation, DRC, LVS and antenna clean, precheck clean. Timing
at 20 ns: +4.73 ns typical, +10.10 ns fast, -4.24 ns slow on 71 endpoints
(about 41 MHz at that corner; Ethernet runs at 40 MHz). Hold +0.09 ns
worst, no violations. Global-routing overflow 740, detailed routing
1 h 56 min, the `gds` job 2 h 50 min. CI's `gl_test` could not download
its simulator; the netlist was run locally: 128 of 128 run tests pass,
and 17 of 17 typical-corner SDF tests (`docs/VERIFICATION.md` L5). The
hardening of the merged `main` (060094f, run 43388136956) passed every job.

The shuttle's own flow. The Tiny Tapeout template and the shuttle moved to
tt-gds-action @ttihp27a, which signs off setup at every corner, not the
typical corner alone. On it, 060094f's design missed the slow corner by
1.78 ns on one SRAM-output path (run 44156905244). Only `src/config.json`
was changed after that (RTL, `info.yaml` and the macro untouched). At
20 ns with LibreLane's design repair after global routing the miss
narrowed to 1.24 ns on two endpoints (run 44431260603). At 22 ns with the
same repair every job passed (run 44431260638, later `main` 19a5513):
setup +1.08 ns slow, +8.91 ns typical, +11.66 ns fast; hold +0.10 ns
worst, no violations; route DRC, LVS and antenna clean; precheck clean;
`gl_test` 128 of 128 run tests (1 skipped); the `gds` job 5 h 15 min.
So the chip is signed off at every corner at 45 MHz and holds 50 MHz at
the typical corner; Ethernet's 40 MHz is inside the every-corner sign-off.
This flow's Magic DRC deck reports 57,924 findings (30,721 Metal2
minimum area, 25,944 layer overlap, the rest SRAM and latch-up rules, the
same count on every ttihp27a run of this design); the flow does not treat
them as errors, and precheck passes.

The slow corner was worked on twice. The run of 2026-09-20 (35524275302)
missed it by 2.48 ns on 23 endpoints behind the deadline-latch fire logic.
D-028 (run 35779039938) deleted the host's thread decode from that path,
and the worst path became the host debug thread select fanned out into a
pin register through weakly buffered logic (-6.36 ns). D-031, a registered
one-hot debug thread select, took that family off the list: -6.08 to
-3.53 ns against the run before it. The 96 endpoints left are two families
of the same shape, the X stage's thread number and the host's debug
register address into the tick logic; their fixes are known and not planned
(`docs/AREA.md`, "The slow corner after D-031"). That a netlist which only
lost logic (D-028) also lost 2.4 ns of typical margin is itself a finding
about the flow's placement variance.

Routing time, not area, bounds the design: a two per cent increase in cells
in one corner of the floorplan tripled the global router's Metal3 overflow
and pushed detailed routing past GitHub's six-hour job limit (D-022, run
35470401774), which matters because Tiny Tapeout re-runs the flow at
submission. The design was returned to the shape that routes in under four
hours and every hardware change since is judged by that rule (D-025).
D-031's run routed in 3 h 54 min, six minutes inside it. The move to 8x4
(D-034) took the pressure off: global-routing overflow 48 against about
2,000, routing 2 h 52 min, and the `gds` job 4 h 04 min, 1 h 56 min inside six hours.

## 7. Known limitations and open items

- No hardware before silicon (section 2). L6 open.
- ISO-1 is proved for each of the four threads with the host debug port
  quiet. Since slice B it also takes as given that no other thread stores
  into memory the thread reads: the hardware lets any thread store
  anywhere (SEMANTICS 6.11), and keeping to one quarter per thread is the
  programs' job. With the debug port in use the property is false by design
  (F-4: the port, the register-file write port and the staged-write port
  are shared, as HOST_PROTOCOL already states). WAIT-1's bound is bounded
  at depth 40, not proved unbounded.
- The chip is signed off at every corner at 45 MHz (22 ns, section 6),
  with one proved false path. Ethernet runs at 40 MHz, inside that.
- 10 Mbit Ethernet, transmit and receive, is done by two hardware blocks
  with firmware feeding and reading them (D-036, D-037,
  `docs/ETHERNET.md`). The receive tolerance is checked in simulation
  only: 0 frames lost at the standard's 13.5 ns of jitter on every line
  of the grid, 1 of 500,000 lost at 14.0 ns on one line, and the
  receiver is not claimed to conform to 802.3 (SEMANTICS 6.13.7). The
  analog front end (magnetics, termination, the data and carrier
  comparators, the receive delay line) is on the board and was neither
  built nor simulated. Half duplex only; no collision detection, jabber
  or auto-negotiation in hardware. 10 Mbit Manchester from firmware
  alone is not attempted (D-029).
- Hosted `gl_test` no longer runs: the packaging-only workflow cannot
  run it. The gate-level evidence for the submission is gate 7, run on
  Hazel (section 4, L5).
- The bit-engine encoders (slice A) and data memory (slice B) are built and
  hardened, and the M3 firmware passes on both backends; auto mode (slice C)
  is not built (D-032): every bit costs its thread at least one slot, and
  the fastest tested rate is the Manchester loopback's 2.083 Mbit/s. The USB
  device fills the
  whole instruction memory, so it runs alone in thread 0; `can_loopback`
  hard-synchronises on each start of frame only, so a sender must be within
  about 0.2 per cent of the bit rate.

## 8. What the AI did and how it was checked (METH-1, METH-2)

Draft of 2026-11-05; the long form, with commits, is
`docs/writeup/AI_USE.md`.

**Who did what.** Loom is a solo entry (D-013). Almost all of the design,
code, tests and documents were written by Claude models, as a directing
session plus background agents each confined to its own paths. Fable 5.1
set the architecture, the plan and `docs/SEMANTICS.md` (2026-09-14 to
2026-09-17) and reviewed M2; Opus 5 implemented from 2026-09-18; Opus 5.5
directed from 2026-09-23, did the M3 review and the firmware written after
the hardware was complete. Thomas Gilbert made the owner's calls (D-013
solo, D-024 no FPGA, D-028 delegated, D-032 no slice C, D-034 8x4, D-035),
and every commit and push went through his account.

**How METH-1 was enforced.** The golden model and the RTL were written by
separate agents from SEMANTICS, under briefs that forbade reading the other
side; spec questions went to `docs/spec-questions/` and were closed by a
ruling that quotes or amends SEMANTICS, never by reading the other code;
every co-simulation divergence was decided the same way and logged.
Formal properties, the mutation tool and the protocol models were written
from the specification and the standards, never from the RTL or the
firmware, and test expectations come from the standards, never from a
backend's output.

**What went wrong in the method.** T-1: the deadline checker's own rule
was unsound after `SETD` (BUGS 7) and three shipped programs had real
timing faults (BUGS 8 to 10), found by a firmware author, not a test. F-6
and F-7: formal harnesses went stale when slice B added state. The ladder
never ran the last mutant against `test_mem`. BUGS 4 was a test bug that
only the gate level exposed. Lint CI was red from 950cafd to c5e7ca1. The
M3 review ran in the directing session, so it was not independent. BUGS 14:
a race between two threads' open-drain setup passed its shipped test
because the test hit the one start phase that works; an audit found it.

**The Ethernet serializer (D-036).** The one change after the hardware
was complete followed the same method, with one addition: the spec was
reviewed by a different model (Fable 5.1, 4 must-fix and 12 should-fix
findings, all applied) before any code. Model and RTL came from separate
agents; co-simulation over 200 seeds, formal ETX-1 to ETX-5, 368 mutants
and an IEEE-based reference receiver checked them. Failures: IEEE figures
went into the spec unread and were checked only afterwards (069eea9);
ETX-3 closes only as 16 cases; CI's gate-level job never ran on the new
netlist, and three Ethernet chip tests do not simulate at gate level
(`docs/writeup/AI_USE.md`, "The Ethernet serializer").

**The Ethernet receiver (D-037).** Thomas chose to build it on
2026-11-29 and set its bar (meet the standard's 13.5 ns, zero frames lost
in the jitter grid). The method was the serializer's, larger: twelve spec
drafts with eight reviews by a different model, model and RTL by
separate agents, and checks that trust neither. Several design changes
came from checks that failed: reviews found payloads and a test switch
that the sweeps had missed, and the full jitter grid lost three frames
on one draft, two of them fixed and one disclosed. The RTL agent's own
unit tests found two RTL bugs before the merge, and formal found a state
where the RTL and the text differed (F-8, unreachable, now stated as the
invariant ERX-10A). These were found and fixed on the receiver's branch
before it was merged, so they are not rows in `docs/BUGS.md`
(`docs/writeup/AI_USE.md`, "The receiver").

**METH-2, the bug ledger by what found each bug** (`docs/BUGS.md`, 14 rows
on 2026-11-05, still 14 at 15c77bd, 15 since 2026-12-19): a firmware author's question about the checker, 4 (T-1 and
the three faults it exposed); review, 3 (the RTL implementation review, the
ISO-1 miter's author, the review of the organisers' common settings);
gate-level simulation, 2; lint, 1; formal, 1; mutation, 1; a protocol test,
1; an audit, 1; a check of a program's figures against its sources, 1
(row 15, the MBP frame check).

## 9. Reproducing the numbers

```
bash scripts/check_all.sh                    # every local check, from the repo root
bash scripts/formal.sh                       # in the WSL dev shell, from the repo root
python -m tools.mutate --help                # tools/mutate/README.md has the full pass recipe
bash scripts/harden_report.sh <run id>       # reads a CI hardening
```

### Counts

This table was on the README's front page until 2026-11-24.

Every count in the README, `docs/info.md` and this report comes from one
script, `python -m tools.counts`, which measures the tree; the rows marked
"given" are not in the tree and are given with their source. The rows
marked "measured, 2026-12-15" were re-counted on the submission's tree
(`win` at ab4c70f, which holds main 033939f's `firmware/`, `test/` and
`docs/BUGS.md`) with `ls` and `grep` using the script's rules; the rows
marked "86ce33c" were measured on 2027-01-02 with `python -m tools.counts`
at 86ce33c (branch n0101, which holds the HP-IL loop
device, the LocalTalk, Maple bus, Z-Wave, SD card host, Disk II, Nexa
and ADS-B programs, the ARINC 717 and C64 tape programs, the `eth_ping`,
FDX-B, Game Boy Printer, line 21 caption and FlexRay programs, and the
NFC-V, SRXL2, quad-SPI flash, USB Power Delivery, VITC and MSF programs
and the TPI, DYNAMIXEL and PT2262/EV1527 programs and the CAN FD, Qi
and Wireless M-Bus programs, the T5577, IEBus and SAME programs and
the DCS, NAVTEX and KeeLoq programs and the CCSDS CLTU, JJY and SMBus
programs, the Bluetooth LE and O-QPSK
programs (commits 90563ab and df75141), the ITM trace programs
(commit d2b02db), the CAN FD receiver (commit de56742), the AIS,
Mode A/C and DSC programs (commits 8150977, 7754597 and a2f8c92) and
the SGPIO and eBUS programs (commits 5af4b9c and 87a982c) and the
i-BUS, INSTEON and ACARS programs (commits ddec299, 5bd1255 and 563efe0)
and the TPMS and Daikin programs (commits b38bca8 and ade48e3) and the
COSPAS-SARSAT, FLEX and DP AUX programs (commits 6a9fcab, 20e876b and
c1d87de) and the Wake-on-LAN, EnOcean and MAVLink programs (commits
a9b51ad, 6821452 and 3cc4f16) and the RC-MM, PIC ICSP and HCS08 BDM
programs (commits 987608d, b73e80a and 07c7b31) and the G3RUH and DNP3
programs (commits e0226c0 and 505ae91) and the u-blox UBX, IEC
60870-5-101 and OSDP programs (commits 009df60, 27b175c and 4c6ee4e)
merged),
after the ten programs of
2026-12-15/16, the eight of 2026-12-17, the thirteen of 2026-12-18,
the eighteen of 2026-12-19, the sixteen of 2026-12-20/21, the five of 2026-12-22, the thirteen of 2026-12-23, the six of 2026-12-23/24, the five of 2026-12-24, five more of 2026-12-24, six more written late on 2026-12-24, six of 2026-12-25, four more of 2026-12-25, two more after them on 2026-12-25, one more after those on 2026-12-25, six late on 2026-12-25, four on 2026-12-26, six later on 2026-12-26, four after them on 2026-12-26, six on 2026-12-27/28, five more on 2026-12-28, six after them on 2026-12-28, four after those on 2026-12-28 and six on 2027-01-01/02 were added (its `src/` is the submission's). The script counts every program
that is not one of the fifteen design targets as written after the
hardware (336); the 332 for protocols Loom was not designed for are those minus
`eth_tx`, `eth_rx`, `eth_echo` and `hc595_seg7`, a split made by hand
from `docs/FLEXIBILITY.md`.

| What | Count | Source |
|---|---|---|
| `.loom` programs in `firmware/` | 351 | 86ce33c |
| written with the hardware (13 design targets and two M1 UART demos) | 15 | 86ce33c |
| written after the hardware was complete | 336 in all: 332 for protocols Loom was not designed for (157 for D-035 on the unchanged fdd16ef RTL; `mfm_write`, `mfm_read`, `gen2_tag`, `gen2_reader`, `zb868_tx`, `zb868_rx`, `rds_enc`, `rds_dec`, `nfca_card` and `nfca_reader` on 19a5513; and `crsf_rx`, `crsf_tx`, `spdif_rx`, `midi_in`, `midi_out`, `iso7816_card`, `iso7816_reader`, `sport_sensor`, `sport_poller`, `ps2_device`, `cctalk_host`, `cctalk_device`, `sio_device`, `sio_computer`, `amiga_kbd`, `amiga_host`, `mbus_master`, `mbus_meter`, `profibus_master`, `profibus_slave`, `loconet_node`, `mm_central`, `mm_decoder`, `xt_kbd`, `xt_host`, `pjon_node`, `hart_master`, `j1850_pwm`, `opentherm_master`, `opentherm_slave`, `tilink_node`, `asi_master`, `asi_slave`, `psx_pad`, `psx_host`, `pulse_dial_tx`, `pulse_dial_rx`, `somfy_tx`, `somfy_rx`, `m0110_kbd`, `m0110_host`, `updi_host`, `oregon_tx`, `oregon_rx`, `bell103_orig`, `bell103_answer_rx`, `df1_node`, `wwvb_gen`, `hpil_device`, `ltalk_node`, `ltalk_send`, `maple_host`, `maple_dev`, `zwave_tx`, `zwave_rx`, `sd_host`, `disk2_write`, `disk2_read`, `nexa_tx`, `nexa_rx`, `adsb_rx`, `a717_tx`, `a717_rx`, `c64tape_save`, `c64tape_load`, `eth_ping`, `fdxb_tag`, `fdxb_reader`, `gbprinter_dev`, `gbprinter_host`, `cc608_enc`, `cc608_dec`, `flexray_tx`, `flexray_rx`, `nfcv_card`, `nfcv_reader`, `srxl2_device`, `srxl2_master`, `qspi_flash`, `usbpd_sink`, `vitc_enc`, `msf_gen`, `msf_rx`, `tpi_host`, `tpi_target`, `dxl_servo`, `dxl_master`, `pt2262_tx`, `pt2262_rx`, `canfd_tx`, `qi_rx_tx`, `qi_decode`, `wmbus_t_tx`, `wmbus_t_rx`, `t5577_writer`, `t5577_tag`, `iebus_node`, `same_enc`, `same_dec`, `dcs_tx`, `dcs_rx`, `navtex_tx`, `navtex_rx`, `keeloq_tx`, `keeloq_rx`, `cltu_tx`, `cltu_rx`, `jjy_gen`, `jjy_rx`, `smbus_device`, `smbus_host`, `ble_adv_tx`, `ble_adv_rx`, `oqpsk_tx`, `oqpsk_rx`, `itm_swo_tx`, `itm_swo_rx`, `canfd_rx`, `ais_tx`, `ais_rx`, `modeac_xpdr`, `modeac_rx`, `dsc_tx`, `dsc_rx`, `sgpio_init`, `sgpio_target`, `ebus_master`, `ebus_slave`, `ibus_servo_rx`, `ibus_sensor`, `insteon_tx`, `insteon_rx`, `acars_tx`, `acars_rx`, `tpms_tx`, `tpms_rx`, `daikin_tx`, `daikin_rx`, `sarsat_tx`, `sarsat_rx`, `flex_tx`, `flex_rx`, `dpaux_source`, `dpaux_sink`, `eth_wol`, `enocean_tx`, `enocean_rx`, `mavlink_node`, `mavlink_gcs`, `rcmm_tx`, `rcmm_rx`, `icsp_prog`, `icsp_device`, `bdm_host`, `bdm_target`, `g3ruh_tx`, `g3ruh_rx`, `dnp3_master`, `dnp3_outstation`, `ubx_host`, `ubx_gnss`, `iec101_master`, `iec101_outstation`, `osdp_cp` and `osdp_pd` on the submitted RTL; `ps2_device` is the device side of the design-target PS/2 protocol), plus `eth_tx` for the Ethernet serializer, `eth_rx` and `eth_echo` for the receiver, and `hc595_seg7`, the 2026-11-19 judge-style trial | 86ce33c |
| firmware test modules in `test/test_fw.py` MODULES (each on model and RTL) | 205 | 86ce33c |
| L3 scenarios on the model | 2,622 | 86ce33c |
| of them on the RTL in every CI run | 985 | 86ce33c |
| on the model only (`model_only`, each with its reason) | 1,637 | 86ce33c |
| `.bounded` declarations | 215 | 86ce33c |
| programs using `.bounded` | 131 | 86ce33c |
| `.staged_late` declarations (one a program) | 19 | measured, 2026-12-15 |
| rows in `docs/BUGS.md` | 15 | 86ce33c (row 15 added 2026-12-19) |
| cocotb tests in CI's `test` job | 808 of 808 on the dry run of the merge (main 0de5295 + `erx`, 2026-12-10/11, run locally); 808 of 808 in CI `test` run 49629084090 on main 033939f; 909 of 909 in CI `test` run 50479032433 on main 77be7cf (2026-12-19, the run's `TESTS=909 PASS=909 FAIL=0 SKIP=0` line), which holds every program counted at 819dd09; since 1fb9a5e the job runs as seven parallel jobs (CI `test` run 51508443105 on 1fb9a5e passed all seven) | given |
| Python tests in the `tools` suite | 3,726 passed, 1 skipped, on the merge 033939f before the push (eight shards); the one failure is a test that fails only in a git worktree and passes from the main checkout | given, 2026-12-15 |
| PHY-GL-SDF scenarios passed on the netlist with cell delays | 137 of 137 in 74 groups on the submitted netlist (Hazel job 2790176), 37 of 37 in 37 groups q1 to q37 run on 2026-12-20, 9 of 9 in groups q38 to q46 run on 2026-12-21 and 5 of 5 in q47 to q51 (`eth_ping`, FDX-B, the Game Boy Printer, the line 21 captions and FlexRay) run on 2026-12-23, with the same netlist, SDF and cell-model files, and 4 of 4 in q52 to q55 (NFC-V, SRXL2, the quad-SPI flash reader and the USB Power Delivery sink) run on 2026-12-23 the same way: and 2 of 2 in q56 and q57 (VITC and MSF), and 2 of 2 in q55 again and q58 after the USB PD sink's timing fix, and 4 of 4 in q59 to q62 (the TPI programmer and target, the DYNAMIXEL servo, the PT2262/EV1527 receiver) and 3 of 3 in q63 to q65 (CAN FD, Qi and Wireless M-Bus) and 3 of 3 in q66 to q68 (T5577, IEBus and SAME) run on 2026-12-24 the same way: 206 scenario runs in 142 groups, 204 distinct scenarios (q23 re-runs a gate 7 scenario on the corrected MBP firmware, and q55 ran before and after the fix); q69 to q71 (KeeLoq, NAVTEX and DCS) 3 of 3 on 2026-12-25; q72 to q74 (CCSDS CLTU, JJY and SMBus) 3 of 3 on 2026-12-25; q75 and q76 (Bluetooth LE and O-QPSK) 2 of 2 on 2026-12-25; q77 (ITM trace) passed on 2026-12-25; q78 (the CAN FD receiver) passed on 2026-12-25; q79 (AIS), q80 (SSR Mode A/C) and q81 (VHF DSC) 3 of 3 on 2026-12-26; q82 (SGPIO) and q83 (eBUS) 2 of 2 on 2026-12-26; q84 (i-BUS), q85 (INSTEON) and q86 (ACARS) 3 of 3 on 2026-12-26; q87 (TPMS) and q88 (Daikin) 2 of 2 on 2026-12-26, so 162 groups and 226 scenario runs (224 distinct); q89 (COSPAS-SARSAT) passed on 2026-12-28; q90 (FLEX) and q91 (DP AUX) passed on 2026-12-28; with them 165 groups and 229 scenario runs (227 distinct); q92 (Wake-on-LAN) passed on 2026-12-28, q93 (EnOcean) and q94 (MAVLink) passed on 2026-12-28, 168 groups and 232 scenario runs (230 distinct); q95 (RC-MM), q96 (PIC ICSP) and q97 (HCS08 BDM) passed on 2026-12-28; with them 171 groups and 235 scenario runs (233 distinct); q98 (G3RUH) passed (2,941,005 ns simulated, 1,839.30 s) and q99 (DNP3) passed (2,171,085 ns simulated, 1,401.53 s); with them 173 groups and 237 scenario runs (235 distinct); q100 (u-blox UBX) passed (2,697,165 ns simulated, 4,436.17 s), q101 (OSDP) passed (3,815,085 ns simulated, 4,365.73 s) and q102 (IEC 60870-5-101) passed (2,177,165 ns simulated, 3,022.77 s); with them 176 groups and 240 scenario runs (238 distinct); before it, 130 in 71 groups on 19a5513's, 83 on the Ethernet netlist (060094f), 122 on fdd16ef's; none failing | `docs/VERIFICATION.md` |
| protocols (a transmitter and its receiver count once) | 189 (10 design targets, 179 post-hardware) | `docs/FAMILIES.md`, by hand |
| line-discipline families | 12 (5 with no design target) | `docs/FAMILIES.md`, by hand |

## 10. Changelog

- 2026-09-22: started (D-030). Sections 1, 2, 3, 5, 6 and 7 describe `main`
  after the M2 review; sections 4 and 8 are outlines to be filled at the
  freeze.
- 2026-09-23 to 2026-09-26: F-7 (ISO-1 for all four threads with slice B),
  T-1 (the deadline checker's rule after a `SETD`) and the last mutation
  survivor added to sections 4, 5 and 7; section 6 and the L5 line follow
  the D-031 hardening.
- 2026-09-27: section 7 records D-032, slice C not built.
- 2026-09-28: section 6 records the same-netlist run, 36366875261.
- 2026-09-29: sections 2, 4, 5 and 7 record the freeze-time mutation run
  and BUGS 11.
- 2026-10-06: BUGS 11 fixed in the RTL; sections 4, 5 and 7 follow, and
  section 6 and the L5 line describe the fix's hardening, 37475045879.
- 2026-10-07: section 6 and the L5 line describe the 8x4 hardening,
  37547764383, and the L5 line the SDF subset on its netlist.
- 2026-10-27: the L3 and L5 lines follow D-035 (seven programs, the recounts, PHY-GL-SDF 16 of 16).
- 2026-11-08: the L1, L3 and L5 counts refreshed from `python -m tools.counts`
  at 15c77bd and CI run 42429178441 (W-106).
- 2026-11-13: D-036 recorded: section 6 the Ethernet hardening (run
  42552064139) and its local gate-level runs, section 7 the Ethernet
  limits, section 8 the method and its failures.
- 2026-11-24: the Counts table moved here from the README (section 9).
- 2026-12-15: the receiver adopted (D-037), submission main 033939f.
  Header, sections 2, 4, 6, 7 and 8 and the Counts table describe the
  submitted build: Hazel 2790134, gate 7 (Hazel 2790176), the hosted
  precheck runs 49607293025 and 49629084110, the sign-off false path and
  its proof, and why CI's `gl_test` no longer runs.
