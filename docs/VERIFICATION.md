# Loom verification plan

Jane Street said verification is the part they care most about as AI-assisted
design becomes common. This plan is built so that a reviewer can see, for every
claim, what checked it and what it would have missed. The plan has eight layers;
each layer has named checks with IDs that tests reference in their docstrings, so
coverage of the plan itself can be scripted (`tools/vplan_status.py` lists
every ID and whether a test or proof exists for it).

## Principles

1. **One golden model, many targets.** `tools/loomsim` is the reference for
   architectural behaviour. RTL simulation and the silicon are both compared
   against it through the same host protocol and the same scripts (the FPGA
   was dropped, D-024).
2. **The ISA has one source.** `isa/isa.yaml` generates the decoder tables, the
   assembler, the model, the docs and the formal decode properties. Spec and
   implementation cannot drift silently.
3. **Every bug gets a line.** `docs/BUGS.md` records each bug found by
   verification: symptom, root cause, the layer that caught it, and the check
   ID that now covers it. This is the evidence for the writeup.
4. **The testbench is tested.** Mutation testing measures whether the suite
   would notice a broken RTL. A high pass rate with a low kill rate is a red
   flag, not a success.
5. **Determinism is a feature under test.** Timing properties (slot exactness,
   deadline behaviour, thread isolation) are checked by formal proof and by
   cycle-exact assertions, not only by "the UART decoded correctly".

## Tooling

| Purpose | Tool | Where |
|---|---|---|
| RTL simulation | Icarus Verilog 14 (default), Verilator 5 (fast co-sim) | WSL `~/oss-cad-suite`, CI |
| Testbench | cocotb 2.x, pytest | `test/` |
| Coverage | cocotb-coverage (functional), Verilator `--coverage` (line/toggle) | `test/coverage/` |
| Formal | SymbiYosys with smtbmc (yices/boolector) and abc pdr | `formal/` |
| Lint | `verilator --lint-only -Wall`, Yosys `synth` sanity | CI `lint` job |
| Gate level | TT `gl_test` action (cmos5l cell models) until 19a5513; for the submission, `scripts/gl/` with typical-corner cell delays, run on NC State's Hazel cluster (L5) | CI, then Hazel |
| Physical | TT `gds` action (LibreLane) until 19a5513; for the submission, LibreLane on Hazel, packaged by TT's custom GDS action with the hosted precheck (`hardening/README.md`) | CI, Hazel |
| FPGA | Yosys + nextpnr-ice40, iCEBreaker (iCE40UP5K), Pico SPI bridge; dropped, the design does not fit (D-024) | `fpga/` |
| Mutation | `tools/mutate` (own, small) | CI nightly |

## Layers and checks

### L0: static

- L0-LINT: Verilator lint clean with `-Wall` (the TT flow runs a linter and
  fails on warnings it considers errors; we hold the stricter bar).
- L0-SYNTH: Yosys generic synth of `tt_um_loom` with no latches inferred
  outside `loom_imem` LATCH option, no undriven signals.
- L0-GEN: generated files match `isa/isa.yaml` (CI regenerates and diffs).
- L0-IFACE: `docs/INTERFACES.md` port lists match the RTL (script).

### L1: unit tests (cocotb, one test module per RTL module)

- L1-REGF: thread-indexed writes never leak across threads; two read ports
  with random addresses; write-then-read in the same thread's next slot.
- L1-ALU: every op against a Python model over 10k random operand pairs plus
  edge cases (0, 0xFFFF, 0x8000, shift amounts 0..15 and >15); flag rules
  from ARCHITECTURE 11.2.
- L1-TIMER-DIV: tick divider integer and fractional; measured mean period over
  4096 ticks equals TICK_INT + TICK_FRAC/256 within one clock; jitter at most one
  clock.
- L1-TIMER-REACH: wrap-safe "reached" over all quadrant cases (NOW and TD near
  0, 0x7FFF, 0x8000, 0xFFFF).
- L1-FIFO: fill, drain, simultaneous push/pop at every occupancy, flags exact.
- L1-SPI: byte framing at SCK = clk/8 and slower, CS deassert mid-byte aborts
  cleanly, back-to-back transactions, MISO turnaround byte.
- L1-PINS: index space mapping for every index 0..31 (reserved reads 0,
  read-only writes ignored), OD mode never drives 1, OE control, group base/count
  including counts of 1 and 16, synchroniser latency exactly as documented.
- L1-BE-ENC: NRZ/NRZI/Manchester encoder and decoder round trip for random bit
  strings; INV.
- L1-BE-STUFF: USB stuffing inserts after six 1s and never counts stuff bits
  in CNT or CRC; CAN stuffing after five equal bits; RX destuff; violation sets
  T exactly once.
- L1-BE-CRC: CRC5/CRC16 USB, CRC15 CAN, CRC8 SMBus against Python `crcmod`
  style references over random messages; left-alignment convention.
- L1-IMEM: all three implementations pass the same read/write test; read
  latency one cycle.
- L1-ERX (D-037, the 10BASE-T receiver `loom_erx`): `test/test_erx.py`,
  25 cocotb tests, against `test/erx_ref.py`, a Python transcription of
  SEMANTICS 6.13. They include random states checked one clock at a time
  against the reference, the CSR read and write laws, the FIFO and its
  overflow, and a chip-level test that each delayed receive input reads
  its own pad. The RTL agent's own unit tests found and fixed two RTL
  bugs before the receiver was merged on its branch.

### L2: ISA co-simulation against the golden model

- L2-DIR: generated directed test per mnemonic (from `isa.yaml`): each test
  runs a short program on RTL and on `loomsim` and compares the full
  architectural state after every retired instruction. Includes every flag
  outcome and every branch taken/not-taken.
- L2-RAND: constrained-random programs. Generator constraints: bounded loops
  (DJNZ counts <= 16), waits only with timeouts or on stimulus the harness
  guarantees, no self-modifying anything (there is none), balanced CALL/RET
  depth <= 2, pins driven by a random stimulus process with recorded values so
  the model sees the same inputs at the same slots. Target: 10k programs per
  CI run on Verilator, 1k on Icarus.
- L2-TRACE: RTL exposes a retire trace (thread, PC, instruction, rd, value,
  flags, NOW) via `$display` in simulation only, which the harness compares to
  the model trace line by line. Any divergence prints the first differing slot.
- L2-COV: functional coverage: every opcode x thread, flag set/clear per
  producer, wait ended by condition vs by timeout, FIFO full/empty stalls, stuff
  insert and violation, CRC preset used, CALL stack overflow, reserved opcode
  hit. Target 100 percent of bins that are reachable.
- L2-SLOT: assertion in the RTL testbench that thread t's PC changes only on
  cycles where `cycle mod 4 == (t + 3) mod 4` (its W stage) and that no
  instruction takes more or less than one slot unless it is a wait or blocking
  FIFO op. This is the simulation twin of SCHED-2.
- L2-DEADLINE: for programs that use `WAITD`, the recorded pin-change
  timestamps match the assembler's predicted schedule exactly (not
  approximately).
- L2-ERX (D-037): the random co-simulation with the receive line driven.
  A line source written from IEEE 802.3, not from SEMANTICS, drives the
  receive pins with frames, jitter, noise and link pulses; in a quarter of
  the seeds the program also writes `ERX_CTRL` at random times. 200 seeds
  (192 of 40,000 clocks, 8 of 130,000), RTL against the golden model every
  clock: 0 divergences (branch `erx` eedd71e). Coverage
  (`test/cosim_coverage_erx.py`): 137 of 154 receiver bins hit; the 17 not
  hit are corners of the receiver's internal state, which the formal
  property ERX-12 covers from every state (L4). The first 200-seed run
  stopped on a bug in the line source, not in the design: a frame's first
  crossing could fall before the last noise toggle (fixed in eedd71e).

### L3: protocol end to end (firmware on RTL vs reference models)

Each firmware program has a test with the same structure: load the program
through the host protocol, configure pins, run, drive or observe with a Python
reference model, check data and timing.

- L3-UART-TX/RX: 9600, 115200, 1M baud; 8N1 and 8E1; framing error detection;
  jitter measured at every edge <= 1 tick.
- L3-SPI-M/S: modes 0..3, 1 to 8 MHz, MSB/LSB first; slave with CS gating;
  master reading a simulated SPI flash JEDEC ID.
- L3-I2C-M: 100k and 400k, START/STOP/repeated START, ACK/NACK, clock
  stretching by the model, timeout via T flag.
- L3-I2C-S: EEPROM emulation (24C02 style) with random reads and page writes
  from a Python master; requires data memory or a register-backed 16-byte
  variant if DMEM is not built.
- L3-WS2812: 800 kHz timing within spec for 8 LEDs, decoded by a timing
  checker that fails on any pulse outside the datasheet window.
- L3-PS2: host receiving scancodes from a PS/2 keyboard model with parity.
- L3-JTAG: TAP state machine walk and IDCODE read from a TAP model.
- L3-SWD: line reset, JTAG-to-SWD sequence, DPIDR read from a model.
- L3-USB-LS (M4): Python low-speed host model: SYNC, PID, token CRC5, data
  CRC16, NRZI, stuffing, EOP, handshake; device enumeration up to SET_ADDRESS
  and a HID report.
- L3-CAN (M4): frame TX and RX loopback with stuffing, CRC15, ACK slot.
- L3-MANCH (M4): Manchester TX/RX loopback at the manual-mode rate (D-029
  cut the 10 Mbit, auto-mode target): 2.083 Mbit/s and 1 Mbit/s at 50 MHz,
  frames of one to four words, a node at a rate offset, an injected
  violation.
- D-035, protocols Loom was not designed for, written after the hardware
  was complete; each reference model is written from the specification,
  not the firmware:
  - L3-IR-NEC: NEC frames and repeat codes out of `ir_nec_tx` decoded by a
    receiver-module model, and into `ir_nec_rx` from an NEC sender, with
    glitches, every window edge and faults; 13 scenarios, 4 on the RTL.
  - L3-ONEWIRE: the 1-Wire master against DS18B20 models (AN126 slots,
    AN187 search, CRC-8) and the device against an AN126 master and one
    at the datasheet's limits; 20 scenarios, 4 on the RTL.
  - L3-LIN: the master against a LIN slave model at three rates and with
    errors, and the auto-baud slave against a master 14 % slow to 14 %
    fast; 30 scenarios, 6 on the RTL.
  - L3-HDLC: the wire loopback and frames from an ISO/IEC 13239 model
    (zero-bit insertion, NRZI, FCS-16 with RFC 1662's check value), with
    errors and a sender's clock offset; 14 scenarios, 6 on the RTL.
  - L3-WIEGAND: `wiegand_reader`'s pulses checked against SIA AC-01's
    windows by a panel model, and `wiegand_panel` fed by a reader model
    with jitter, glitches, both lines low and missing bits; the two
    together on two threads; 27 scenarios, 24 on the RTL.
  - L3-DMX: `dmx_controller`'s packets checked field by field against
    E1.11's transmit column, and `dmx_fixture` fed at the receive
    column's limits, a sender 2 % off, short breaks, short marks and
    framing errors; 14 scenarios, 4 on the RTL.
  - L3-DSHOT: `dshot_tx`'s frames decoded pulse by pulse against windows
    from Betaflight's timing, and `dshot_bidir` against an ESC model that
    answers with GCR telemetry (delay, clock error, bad codes and
    checksums, no reply); 19 scenarios, 12 on the RTL.
- L3-ETH-TX (D-036): `firmware/eth_tx.loom` through the serializer of
  SEMANTICS 6.12, checked at the pads by a reference receiver in
  `tools/protomodels/` written from IEEE 802.3 clauses 3 and 14, not from
  SEMANTICS (`tools/tests/test_fw_eth_tx.py`).
- L3-ETH-RX (D-037): the receiver of SEMANTICS 6.13 with its firmware.
  - `firmware/eth_rx.loom` (59 words) against a reference transmitter
    written from IEEE 802.3, not from the spec
    (`tools/tests/test_fw_eth_rx.py`): 21 of 21 on the RTL and 21 on the
    model, no divergence. The cases: frames of 64 to 800 bytes, frames
    through a line with jitter at the standard's limit, link pulses and
    noise between frames, 1 to 7 dribble bits (extra bits after the last
    whole byte) with good and bad FCS, a bad CRC, a cut frame, FIFO
    overflow, and an 800-byte frame reported as truncated.
  - Loopback: `eth_tx`'s frames sent through a 13.5 ns jitter line into
    `eth_rx`, at 64, 512 and 768 bytes (the `eth_tx` side on the model
    only).
  - `firmware/eth_echo.loom` (receive a frame, send it back):
    `tools/tests/test_fw_eth_echo.py`, 5 of 5 on the RTL.
  - Jitter (D-037 gate 5, on the golden model, run on Hazel). Jitter here
    is how far each line crossing is moved from its ideal time; 802.3
    14.3.1.3.1 asks the receiver to cope with up to +-13.5 ns. The grid:
    one sender at ten corners (250,000 frames a shape a line) and a change
    of sender rate at twenty corners (500,000 a shape a line), with
    uniform, two-level and duty-cycle jitter, random and mixed payloads.
    At 13.5 ns every line lost 0 frames. At 14.0 ns, the margin line,
    every line lost 0 except one: two-level jitter after a change of rate
    with random payloads lost 1 of 500,000. That loss is disclosed in
    SEMANTICS 6.13.7, which also sets what may be claimed: the receiver
    is not claimed to conform to 802.3, because 802.3 7.5.2.2's decoder
    test (18 ns of random jitter) is not met in simulation.
  - Not checked: any board front end (magnetics, termination, the data
    and carrier comparators, the delay line). Nothing ran on hardware.

**Tools finding T-1 (2026-09-24): the deadline checker is optimistic after
`SETD`.** Every program's header says each deadline pair is proved, and
`tools/loomasm/README.md` says a real miss is never missed. That holds for
intervals that start at a `WAITD` (both ends are on the thread's slot
grid, and `floor(k * P / 4) = ceil((k * P - 3) / 4)`), but not for those that
start at `SETD m`: the `SETD` reads `NOW` up to `P - 1` clocks after the tick
that set it, so the deadline can come after `(m + k - 1) * P + 1` clocks, not
`(m + k) * P`. Found by the Manchester program's author (`firmware-m4.md`
item 4). Against the sound bound 15 `SETD` pairs in 8 programs fail, most of
them a `SETD 0` whose first `WAITD` expects a whole tick; what a late first
`WAITD` does is shorten the interval that follows it. No test has failed
on it; whether any test reaches the late case has not been checked. The
checker has had the sound rule since 2026-09-24 (a forward pass bounds each
`SETD`'s phase from the last `WAITD` completion or tick restart, so a `SETD`
that follows a `WAITD` closely keeps most of its budget), and it has been
the default since 2026-09-26, after the six programs that failed it were
fixed on 2026-09-25. The 11 pairs they failed, and what each was at run
time:

- `uart_tx_fifo` (1): a real fault. After an idle gap the start bit came a
  slot late and 4 clocks short on 10 of 64 words. Now a queued word and an
  idle one take different paths, one stop bit back to back as before.
- `jtag_master` (1) and `swd_master` (5): real faults, hidden by a `SETD 0`
  before `RET` that was meant to cut a checker loop that does not exist and
  made the checker count a falling-to-rising path one slot short. JTAG ran
  36/28 clock low/high TCK phases on 26 of the 87 half periods of an IDCODE
  read; SWD had SWCLK high phases of 20 and 28 clocks where 32 were meant,
  and its declared tick was 28 where its loop needs 32.
- `spi_slave` (1): MISO was timed one tick after each sampling edge, which
  after an edge cannot be proved; nothing in SPI needs it, and MISO now
  changes a fixed six or seven slots after the edge.
- `can_loopback` (1) and `usb_ls_device` (1): right at run time (the first
  followed a timed wait that ends on a tick; the second was paired through
  return sites its subroutine never returns to), now written with `SETD 1`,
  which the checker can prove and which changes nothing that matters.

The three real faults each have a test now that measures every edge on the
pads and fails on the old program; before T-1 no test did.

### L4: formal (SymbiYosys)

- SCHED-1: at every cycle exactly one thread is in each pipeline stage and the
  four are distinct (induction).
- SCHED-2: thread t's architectural state (regs, PC, flags, TD, SR, CNT, CRC,
  and from slice A the encoder state of SEMANTICS 6.9.1) changes only in its
  own W stage.
- SCHED-3: a thread with RUN=0 never changes architectural state except through
  host debug writes.
- SCHED-4: a `STEP_REQ` consumed by thread t's F stage is clear in the next
  cycle whatever the host wrote at that edge: the thread wins the
  coincidence SEMANTICS 7 describes (BUGS 6).
- ISO-1: for any two traces that agree on thread t's inputs (its pins, its
  FIFOs, SFLAGS it waits on) thread t's state sequence is identical regardless
  of what other threads do, given that no other thread writes shared state
  (ARCHITECTURE 1's "except through explicit shared state"). Checked as a
  two-copy miter on `loom_core` + `loom_pins`: **proved unbounded** by
  `abc pdr` for each of the four threads, with a depth-24 BMC cross-check
  for thread 0. Since slice B the compared state includes the data-memory
  state and the thread's own stores (formal finding F-7), and the claim
  needs one more precondition: no other thread stores into a word thread t
  reads (SEMANTICS 6.11 lets any thread store anywhere; programs keep to
  their own quarter). The host's
  debug traffic has to be counted among
  thread t's inputs, and even then the claim is false while the host uses the
  debug port, because that port, the register-file write port and the deadline
  latch's staged-write port are shared between the threads: formal finding
  F-4, which `docs/HOST_PROTOCOL.md` already describes for one of the three
  ("a DEBUG write of r0..r7 may wait up to three more clocks for the
  register-file write port"). Two `expect fail` tasks hold the counterexample.
- FIFO-1..3: never overflows or underflows; data out equals data in, in order
  (two-token method); flags correct.
- TIMER-1: the only way `reached(NOW, TD)` falls with `TD` unchanged is
  `NOW - TD` passing `0x7FFF -> 0x8000`, where the half-window wraps. (The
  first wording, "`reached` is monotone: once true it stays true until TD
  changes", is false and was proved false: formal finding F-1, SEMANTICS 4.)
- TIMER-2: thread `t`'s `lat_fire` is high only for an edge at which `NOW`
  ticks or at which `t`'s own slot writes `TD`; a host `TD` write alone never
  raises it, whatever it writes and to whichever thread (D-028).
- SPI-1: with SCK period >= 8 clocks, every MOSI byte is delivered exactly
  once; CS high resets the byte counter. Holds given that the chip is not
  reset in the middle of a transaction; without that assumption a reset
  while SCK is high inserts a phantom edge (formal finding F-3), which is
  why HOST_PROTOCOL tells a host to release CS_n around a reset.
- PIN-1: a BIDIR pin with OD_MASK set never has OE=1 with OUT=1. (Was false
  until D-023 put the mask in the pads: formal finding F-2, BUGS 5.)
- ISA-1: every 16-bit pattern decodes to exactly one instruction class
  (generated from `isa.yaml`); reserved patterns decode to NOP and set the bad
  opcode bit.
- WAIT-1: a timed wait terminates within `TD-NOW` **ticks**, and so within
  `TD-NOW+2` of the thread's slots while a tick is at most one slot
  (`TICK_INT <= 4`; the reset period is 1, SEMANTICS 5). Checked as a
  bounded-liveness counter on all four threads: **bounded, depth 40**, with
  the tick period at its reset value. The original wording, "within
  `TD-NOW+2` slots" with no condition on the period, counts the deadline
  distance in ticks and the budget in slots and is false — a tick is
  `TICK_INT + TICK_FRAC/256` clocks against a slot's 4: formal finding F-5.
- WAIT-1A: the completion rule itself (SEMANTICS 6.4): a `WAITD` is `done`
  exactly when `reached(NOW, TD')`, a re-issue leaves `TD` where the first
  issue put it, and a wait-class slot that stalls leaves `PC` unchanged.
- ETX-1 to ETX-5, ETX-READ, SCHED-ETX (D-036): the Ethernet serializer's
  properties, proved 2026-11-08.
- ERX-1 to ERX-16, ERX-READ, ERX-10A, SCHED-ERX (D-037): the receiver's
  properties of SEMANTICS 6.13.11: with the block present, every pin and
  pad the rest of the chip sees is unchanged except the two status pins;
  the FIFO never loses or invents a word; the state machine's rules and
  invariants; and the CSR strobes come only from a valid slot. Every
  assertion has an unbounded proof on the submitted RTL (draft 0.12 of
  6.13), with cover points against vacuity. ERX-12 is the strongest: from
  every state that meets the invariants ERX-10 and ERX-10A, one clock of
  the RTL equals `formal/erx_ref.v`, a literal reference written from
  6.13.5's sample-by-sample text, in all five cases. The four flops that
  sample on the falling clock edge are modelled as rising-edge flops,
  because the formal tool takes one clock. Formal finding F-8 came from
  this group (below).
- ISO-1 with the receiver (D-037): the single two-copy proof stopped
  closing with a receiver in each copy (a Hazel run of 41,400 s reached 34
  of 125 assertions). It is now two proofs (`formal/iso_erx.sby`): the
  miter with each receiver cut at its ports, plus three assertions that
  the two receivers' inputs agree (112 a thread, `abc pdr`, threads 0 to
  3); and a lemma that two real receivers given the same inputs keep the
  same state (17 assertions, k-induction depth 5). Together, by induction
  over time on the first failing step, they give the 125. Five negative
  controls must fail, and `scripts/formal.sh` checks each fails on its
  intended assertion. A review by a different model found the split
  sound.
- DBG-FP (D-037 amendment of 2026-12-14): the proof behind the one timing
  exception of the sign-off (L5, PHY-STA). On a two-evaluation miter of
  the whole chip's next-state function, the next value of the 16 host
  debug read flops `h_dbg_rdata` never depends on this cycle's
  instruction-memory read data `A_DOUT`: in every state (k-induction depth
  1) and in every state reachable from reset (`abc pdr`). A cover shows a
  debug read completing while the two `A_DOUT` values differ, and two
  mutants of the read logic (`novd`, `noreg`) must fail and do
  (`formal/dbgfp.sby`; CI formal 49629084148 on main 033939f).

Proof depth and engines are recorded per property in `formal/README.md`. A
property that only reaches bounded depth is listed as bounded, not proven.

### L5: physical

The submission (the hardware of main 033939f, D-037) in one place. Each
item is below in its check.

Several commits and cluster jobs name the same build, each from a
different side; the one table of which hash names what, starting with
the submission, is in
[hardening/README.md](../hardening/README.md#which-hash-names-what).

The netlist is `verilog/tt_um_loom.nl.v` at the build and in the
repository; Tiny Tapeout's packaging names it `tt_um_loom.v` in its
`tt_submission` folder. Packaged SHA-256: netlist
`9dcb8c94884aa6ece782e19956611ace421701b74577315a5b0ab71a7062d143`,
GDS `18d9a515d1bb8b2a0720358b18c64ccec46ce529ff641b11b27afd0f6905718c`,
LEF `2589f5077ecd66032474da5aaed82e56c2556b6ae0944f620976740201e56f79`
(`hardening/SHA256SUMS`).

| Check | Result on the submitted netlist | Record |
|---|---|---|
| Build | Hazel job 2790134: LibreLane 3.1.0.dev8, IHP-Open-PDK e73adb40, tt-support-tools 53ac72e, 19.7 h on 20 CPUs | `hardening/README.md` |
| PHY-STA | setup and hold met at all three corners at 22 ns, 0 violations; one proved false path (below) | `hardening/reports/sta/summary.rpt` |
| Route DRC, LVS, antenna | 0, 0 errors, 0 violating nets | `hardening/reports/` |
| PHY-GL-SDF (gate 7) | Hazel job 2790176: 74 of 74 groups, 137 of 137 scenarios | below; [`reviews/d037-gate7.md`](reviews/d037-gate7.md) |
| PHY-GL-SDF (programs added after gate 7, two earlier protocols, four earlier bridges) | 102 groups (q1 to q102), one scenario each, run locally with gate 7's cell-model files: q1 to q37 on 2026-12-20, 37 of 37 passed; q38 to q46 on 2026-12-21, 9 of 9 passed; q47 to q58 on 2026-12-23, 12 of 12 passed, and q55 again on the fixed USB PD program, passed; q59 to q68 on 2026-12-24, 10 of 10 passed; q69 to q78 on 2026-12-25, 10 of 10 passed; q79 to q88 on 2026-12-26, 10 of 10 passed; q89 on 2026-12-28, passed; q90 and q91 on 2026-12-28, 2 of 2 passed; q92 to q94 on 2026-12-28, 3 of 3 passed; q95 to q97 on 2026-12-28, 3 of 3 passed; q98 and q99 on 2026-12-28, 2 of 2 passed; q100 to q102 on 2027-01-02, 3 of 3 passed | below; [`reviews/d037-q-results.txt`](reviews/d037-q-results.txt) |
| PHY-PRECHECK | hosted ttihp27a precheck passed: erx run 49607293025, main runs 49629084110 (033939f) and 49717847542 (e77f058, `info.yaml` pin labels only); packaged files equal the build's (SHA-256) | below |
| PHY-GL (CI `gl_test`) | no longer run; gate 7 stands in for it | below |

- PHY-STA: no setup or hold violations on the final netlist at every
  corner the flow checks. The planned 20 ns became 22 ns (45 MHz) with
  the move to the ttihp27a flow, which signs off every corner (19a5513,
  below). On the submitted build (Hazel 2790134), with `src/loom.sdc` as
  the sign-off constraint file: setup +0.363 ns at the slow corner
  (1.08 V, 125 C), +6.679 ns typical (1.20 V, 25 C), +6.574 ns fast
  (1.32 V, -40 C); hold +0.514, +0.229 and +0.067 ns; 0 setup and 0 hold
  violations at every corner. Sign-off also reports design-rule counts:
  4 max-slew violations (slow corner only), 1 max-fanout violation (each
  corner) and 0 max-capacitance (`hardening/reports/misc/metrics.csv`).
  These are the cell library's limits on input transition time and on how
  many loads one driver should have, not setup or hold failures, and this
  build does not fix them. Delays on a net past such a limit come from the
  edge of the library's tables, so they are less certain than the rest.
  `src/loom.sdc` is LibreLane's base
  constraints plus one setup-only false path: from the 16 read-data pins
  `A_DOUT` of the instruction-memory macro to the 16 host debug read
  flops `h_dbg_rdata`. A false path is a path the logic can never use in
  one clock, so the timer is told to skip it. Hold stays timed on it, and
  the exception is skipped with a warning unless both lists have exactly
  16 members. This path was the only failure of the best routed build:
  the same netlist without the constraint misses the slow corner by
  1.629 ns on four `h_dbg_rdata` endpoints. Why it is false: `A_DOUT`
  reaches `h_dbg_rdata` only through the register-read address of the
  D stage, and in the cycle where that address comes from the
  instruction word, the debug read register holds or loads another
  value. DBG-FP (L4) proves this on the whole chip. Placement and
  routing used the default constraints; only sign-off reads
  `src/loom.sdc` (D-037, amendment of 2026-12-14).
- PHY-AREA: utilisation and cell count tracked per milestone in `docs/AREA.md`.
  The submitted build: 50,136 standard cells (114,989 instances with
  fill and tap cells), utilisation 57.7 per cent
  (`hardening/reports/misc/metrics.csv`).
- PHY-GL: the L3 suite runs on the gate-level netlist through the TT `gl_test`
  job (cell models, functional). This ran in CI on every hardening up to
  19a5513 (the last: 129 tests, 128 passed, 1 skipped). It is no longer
  run. The design with the receiver cannot be hardened inside GitHub's
  six-hour job (an estimated 16.4 h on GitHub's runner), so the GDS is
  hardened on Hazel and `.github/workflows/gds.yaml` only packages the
  committed files with Tiny Tapeout's custom GDS action and runs the
  hosted precheck. That action has no `gl_test`: its `pdk.json` has no
  `PDK_VERSION`, which `gl_test` needs. The organisers' answer of
  2026-12-13 does not require hosted `gl_test` and recommends a
  documented gate-level simulation. Gate 7 below is that simulation,
  with cell delays, on the submitted netlist.
- PHY-GL-SDF: the firmware scenarios run on the gate-level netlist with the
  typical corner's post-route cell delays (`scripts/gl/run.sh` with `SDF=`).
  Done 2026-10-07 on the 8x4 netlist of run 37547764383: one scenario per
  protocol, thirteen programs, plus `test_fw_four_at_once`, 14 of 14 passed
  (25 ms simulated, 58 minutes in four parallel groups). Cell delays only:
  Icarus ignores the timing checks and the wire delays make it tens of times
  slower, so this shows the design working with real cell delays, while STA
  is what says setup and hold are met.
  Extended 2026-10-27 on the same netlist and SDF for D-035 (no RTL
  change since that run): the candidate scenario of each program written
  after the hardware was complete (`ir_nec_tx` `test_tx_leader_and_four_bits`,
  `ir_nec_rx` `test_rx_repeat_code`, `onewire_master`
  `test_master_reset_and_presence`, `onewire_device`
  `test_device_presence_pulse`, `lin_master`
  `test_lin_master_publishes_two_bytes_fast`, `lin_slave` through
  `test_lin_master_and_slave_together` (its own candidate is model only),
  `hdlc_loopback` `test_loopback_fcs_check_vector`) and one scenario of
  each program the common-settings gaps changed (`i2c_master`,
  `spi_master`, `spi_slave`, `uart_tx_fifo`): 11 of 11 passed, 15.8 ms
  simulated, 33 minutes in four parallel groups and 26 for the LIN pair.
  Then 5 of 5 more on the paths the gaps added: `i2c_master` at UM10204
  table 10 in standard (TICK 31 + 64/256) and fast mode (TICK 7),
  `spi_slave` in modes 1 and 2, and `hdlc_loopback`'s stuff bits
  (`test_loopback_short_and_stuff_heavy_frames`); 16 of 16 in all.
  Extended 2026-10-29 for D-035's second batch, same netlist and SDF:
  `wiegand_reader` `test_reader_sends_a_26_bit_card_with_exact_pulses`,
  `dmx_controller` `test_controller_sends_short_packets_timed_to_e111`,
  `dmx_fixture` `test_fixture_keeps_its_window_and_reports_each_packet`,
  `dshot_tx` `test_tx_one_shot_frames_across_the_range_board_600_48MHz`
  and `dshot_bidir` `test_bidir_reply_errors_bad_code_0` (the reply path:
  turnaround, GCR decode, a bad code and a timeout): 5 of 5 passed, 7.0
  ms simulated, 15 to 32 minutes in four parallel groups. Then
  `wiegand_panel` through `test_reader_and_panel_together` (the reader on
  thread 0 wired to the panel on thread 1, as the LIN slave ran with its
  master): 1 of 1, 2.8 ms simulated, 19 minutes. 22 of 22 for D-035 in
  all.
  Extended 2026-11-03 for the programs written after D-035, same netlist
  and SDF: `sent_tx` `test_tx_frames_and_repeat` (three 6-nibble SENT
  frames, every edge judged on the pin): 1 of 1, 1.27 ms simulated, 17
  minutes; `bridge_uart_dmx`
  `test_bridge_frames_reach_the_next_packet_whole` (UART in on thread 0,
  DMX512 out on thread 1): 1 of 1, 4.48 ms simulated, 54 minutes. Then
  `dali_controller` with `dali_gear` `test_controller_sends_and_reads_a_gear`,
  `ir_rc_tx` `test_tx_rc6_frame`, `dcc_station`
  `test_dcc_station_sends_host_packets` and `hot_swap_dshot`
  `test_swap_dshot_for_ws2812_while_three_run` (thread 3's protocol
  replaced while threads 0 to 2 run, every edge of the three on its
  clock): 4 of 4 passed, 11.5 ms simulated, in two parallel groups of 35
  and 74 minutes. Then `modbus_client` with `modbus_server`
  `test_client_and_server_on_one_bus`, `quad_generator`
  `test_generator_edges_are_exact`, `sdi12_recorder` with `sdi12_sensor`
  `test_recorder_and_sensor_together` and `mdio_manager` with `mdio_phy`
  `test_manager_and_phy_together`: 4 of 4 passed, 9.2 ms simulated, two
  parallel groups of 50 and 51 minutes. Then `bridge_wiegand_uart`
  `test_bridge_sends_26_and_34_bit_cards_as_lines` (3.66 ms, 34 minutes)
  and `i2s_tx` `test_i2s_frames_are_decoded_and_timed_board_tick12` (SCK
  at its fastest tick, 0.73 ms, 8 minutes): 2 of 2. 13 of 13 for the
  programs of 2026-11-02/03 that ran (`bridge_ir_ws2812` and
  `test_fw_four_at_once_d035`, 754 k clocks on
  the RTL, were not yet run at gate level on that day; superseded: both
  ran and passed later on the same netlist, `bridge_ir_ws2812` on
  2026-11-05 and `test_fw_four_at_once_d035` on 2026-11-05/06, a few
  paragraphs below, and both are in gate 7 on the submitted netlist,
  `docs/reviews/d037-gate7-results.txt`).
  Extended 2026-11-05 for the fourth batch, same netlist and SDF:
  `sbus_rx` `test_sbus_rx_takes_frames_and_counts_frame_lost` and
  `dht22_host` with `dht22_sensor` `test_host_and_sensor_together` (the
  shared open-drain line, both programs started under one RUN): 2 of 2,
  5.01 ms simulated, 89 minutes beside three other groups.
  Then `bridge_dshot_uart` `test_bridge_prints_one_line_per_reply`
  (bidirectional DShot600 on thread 0, the UART lines on thread 2) and
  `arinc429_tx` with `arinc429_rx` `test_arinc_tx_and_rx_on_two_threads`
  (exact 250-clock pulses, the receiver stamping the same edges): 2 of 2,
  4.83 ms simulated, 95 minutes beside three other groups.
  Then `mil1553_bc` with `mil1553_rt` `test_bc_and_rt_on_one_bus` (1 Mbit/s
  Manchester at TICK 24, the RT answering on time) and `biss_master` with
  `biss_slave` `test_master_reads_slave` in BiSS-C and in SSI with Gray
  code: 3 of 3, 7.05 ms simulated, 101 minutes beside three other groups.
  7 of 7 for the programs written on 2026-11-04.
  Then `ir_sirc_tx` `test_sirc_tx_header_and_four_bits` (the 40 kHz
  carrier and the mark widths, every edge on the pin): 1 of 1, 0.90 ms
  simulated, 17 minutes.
  Then `hx711_host` `test_hx711_host_reads_each_gain` and `tm1637_controller`
  with `tm1637_device` `test_controller_and_device_together` (both open-drain
  lines, the device ACKing each byte): 2 of 2, 3.04 ms simulated, 42 minutes.
  Then `bridge_ir_ws2812`
  `test_bridge_a_frame_and_its_repeat_change_the_strip_as_mapped` (NEC in
  on thread 0, WS2812 out on thread 1): 1 of 1, 7.24 ms simulated, 131
  minutes beside other groups.
  Then `knx_device` `test_nak_on_a_bad_check_byte` (a telegram in, the
  NAK out 15 bit times after it on its tick): 1 of 1, 3.14 ms simulated,
  33 minutes. Then `iolink_master` with `iolink_device`
  `test_iolink_master_wakes_and_reads_the_page_fast` (the wake-up, then
  TYPE_0 reads of Direct Parameter page 1 at the scaled test rate): 1 of
  1, 2.23 ms simulated, 20 minutes. 13 of 13 run on 2026-11-05.
  Then, on the night of 2026-11-05/06, `test_fw_four_at_once_d035`
  `test_four_d035_programs_at_once_land_on_the_same_clocks_as_alone`
  (four programs written after the hardware, one per thread, every pin
  edge of each on the same clock as when it runs alone): 1 of 1, 15.08 ms
  simulated, 136 minutes. Every PHY-GL-SDF candidate named so far has now
  run: 63 of 63, none failing.
  Extended 2026-11-07 for the programs of 2026-11-05/06, same netlist and
  SDF: `adb_device` with `adb_host` `test_device_answers_a_host` (3.22 ms)
  and `irda_sir_tx` `test_tx_3_16_pulses_at_115200` (0.79 ms): 2 of 2, 61
  minutes; `hdq_host` with `hdq_gauge` `test_hdq_host_and_gauge_together`
  (2.45 ms) and `joybus_host` with `joybus_device`
  `test_host_and_device_together` and its GameCube variant
  `test_host_and_device_together_gamecube` (2.18 and 2.26 ms, the 4 us
  cells and the fast reply): 3 of 3, 98 minutes; `cec_initiator`
  `test_initiator_to_model_follower` (2.48 ms): 1 of 1, 39 minutes;
  `hd44780_4bit` `test_init_hello_and_a_second_line` (4.50 ms, the
  power-on sequence and two strings): 1 of 1, 67 minutes; the four groups
  in parallel. 7 of 7, and 70 of 70 in all, none failing.
  Extended 2026-11-07 for the programs of that night, same netlist and
  SDF: `psi5_sensor` `test_sensor_sync_counter`, parity and CRC (2.22 ms
  for the two): 2 of 2, 36 minutes; `cppm_rx`
  `test_cppm_rx_decodes_model_frames` and `bell202_demod`
  `test_bell202_demod_slow_source` (7.53 ms for the two): 2 of 2, 87
  minutes; `ds1302_host` `test_host_single_byte_write_and_read` against
  the model chip (1.11 ms): 1 of 1, 14 minutes; `morse_tx`
  `test_morse_tx_sidetone` and `microwire_host` with `microwire_device`
  `test_microwire_host_and_device_together` (3.49 ms for the two): 2 of
  2, 28 minutes; the groups two at a time beside the tools suite. 7 of 7,
  and 77 of 77 in all, none failing.
  Extended 2026-11-07 (daytime) for the programs written that day, same
  netlist and SDF: `baudot_tx` `test_baudot_tx_to_model` and `x10_tx`
  `test_x10_tx_sends_each_command_as_a_pair` (4.23 ms for the two): 2 of
  2, 36 minutes; `snes_host` `test_snes_host_fastest_clock` and
  `pocsag_tx` `test_pocsag_tx_to_model_decoder` (4.72 ms): 2 of 2, 51
  minutes; `em4100_tag` with `em4100_reader`
  `test_em4100_tag_and_reader_on_one_chip_rate_32` (4.52 ms, the latched
  field clock, the Manchester encoder and the reader on one chip): 1 of
  1, 68 minutes; beside firmware agents and the tools suite. 5 of 5, and
  82 of 82 in all, none failing.
  Then the second and third daytime batches: `hub75`
  `test_hub75_one_row_pair` and `vga_sync`
  `test_vga_sync_vsync_and_display_enable` (4.35 ms): 2 of 2, 64 minutes;
  `lego_pf_tx` `test_lego_tx_message_mode_combo_direct` and `dtmf_gen`
  `test_dtmf_short_tone` (6.87 ms): 2 of 2, 92 minutes; `iec62056_client`
  `test_iec62056_client_reads_model_meter` and `swim_host` with
  `swim_target` `test_swim_host_and_target_together` (9.35 ms): 2 of 2,
  120 minutes; `centronics_host` `test_centronics_host_to_fast_printer`
  and `gpib_device` `test_gpib_controller_reads_from_device_with_eoi`
  (1.93 ms): 2 of 2, 33 minutes; `zxtape_save` `test_zxtape_save_block`
  and `dcf77_rx` `test_dcf77_rx_parity_error` (4.84 ms): 2 of 2, 65
  minutes. 10 of 10, and 92 of 92 in all, none failing.
  Then `cbm_iec_host` with `cbm_iec_device`
  `test_cbm_iec_host_and_device_together` and `irig_b_gen`
  `test_irig_gen_year_end` (6.99 ms): 2 of 2, 81 minutes. 94 of 94 in
  all, none failing.
  Then `ax25_tx` with `ax25_rx` `test_ax25_loopback_short_frame` (a UI
  frame through HDLC, NRZI and the Bell 202 tones and back, 28.85 ms): 1
  of 1, 8 h 08 min. 95 of 95 in all, none failing.
  Night of 2026-11-07/08, the 22 daytime programs after DCF77 and the
  three of that night, same netlist and SDF, up to seven builds at once
  beside agents and the tools suite: `j1850_vpw`
  `test_j1850_tx_to_model` and `kline_tester` with `kline_ecu`
  `test_kline_tester_and_ecu_together` (6.34 ms): 2 of 2, 115 minutes;
  `j1708_node` `test_j1708_node_sends_fast` and `callerid_rx`
  `test_callerid_rx_number_only` (7.31 ms): 2 of 2, 104 minutes;
  `kcs_enc` `test_kcs_enc_cuts` and `bldc_6step`
  `test_bldc_dead_time_on_a_reversal` (3.47 ms): 2 of 2, 41 minutes;
  `ltc_gen` with `ltc_rx` `test_ltc_together` and `lanc_ctrl` with
  `lanc_cam` `test_lanc_ctrl_and_cam_together` (7.31 ms): 2 of 2, 127
  minutes; `mdb_cashless` `test_mdb_cashless_bad_chk_nak` and
  `rdm_responder` `test_rdm_dub_answer_and_turnaround` (5.56 ms): 2 of 2,
  101 minutes; `endat_master` with `endat_encoder`
  `test_endat_master_reads_encoder_delay_2` and `bridge_nmea_lcd`
  `test_nmea_rmc_shows_and_a_bad_checksum_is_ignored` (19.00 ms): 2 of 2,
  235 minutes; `unio_master` `test_unio_master_reads_a_model_device_at_100k`
  and `mbp_tx` with `mbp_rx` `test_mbp_tx_and_rx_together` (5.21 ms): 2 of
  2, 91 minutes; `magstripe_emu` `test_magstripe_emu_to_model` and
  `psk31_tx` `test_psk31_square_text` (9.97 ms): 2 of 2, 122 minutes;
  `wspr_tx` `test_wspr_rtl_prefix` and `feldhell_tx` `test_feldhell_word`
  (6.93 ms): 2 of 2, 112 minutes; `sstv_m1` `test_sstv_vis_and_first_line`
  and `mstp_master`
  `test_mstp_bad_header_crc_ignored_and_host_frame_waits_for_token`
  (12.97 ms): 2 of 2, 156 minutes; `xy2_ctrl`
  `test_xy2_ctrl_frames_reach_the_driver_board_xy2_2mhz` and
  `tlc5940_host` `test_tlc5940_dc_and_two_frames` (4.61 ms): 2 of 2, 56
  minutes; `composite_ntsc`
  `test_composite_vertical_interval_and_first_lines` and `spdif_tx`
  `test_spdif_tx_first_frames` (3.24 ms): 2 of 2, 46 minutes;
  `i3c_controller` with `i3c_target`
  `test_i3c_controller_bad_t_bit_is_refused` (2.49 ms): 1 of 1, 33
  minutes. 25 of 25, and 120 of 120 in all, none failing. Every PHY-GL-SDF
  candidate named for a program on main (7f22b58) has now run.
- PHY-GL-SDF for the 2026-11-08 day programs (seventh nightly run, same
  netlist and SDF, one build beside a mutation run): `stepper_step_dir`
  `test_stepper_moves_forward_then_back` and `tenbaset_link`
  `test_tenbaset_nlp_width_and_period_exact` (1.70 ms simulated): 2 of 2,
  37 minutes (23:16 to 23:53 ET). 122 of 122 in all, none failing. Every
  PHY-GL-SDF candidate named for a program on main (f3935ae) has now run.
- Gate level on the Ethernet netlist (D-036; eighth nightly run,
  2026-11-12/13). CI's `gl_test` on the first hardening of branch `eth`
  (run 42552064139, 35fb307) did not test: the Tiny Tapeout action could
  not download iverilog. The run's `tt_submission` netlist and the
  typical-corner SDF from its `GDS_logs` artifact (cells only, through
  `scripts/gl/sdf_filter.py --cells-only`) were run locally instead, on
  the eth worktree at 069eea9 (no change to `src/`, `info.yaml` or
  `macro/` since 35fb307).
  - The `gl_test` equivalent (`make GATES=yes`, the gate-level module
    list, no SDF): 129 tests, 128 passed, 1 skipped
    (`test_mem_on_the_flops_backend`, as on every netlist since the
    macro), 0 failed; 74 minutes.
  - PHY-GL-SDF, typical corner, cell delays: `eth_tx`
    `test_eth_tx_arp_request_minimum_frame` (929 us simulated, the
    60-byte ARP frame decoded at the pads by the reference receiver):
    1 of 1. `test_etx` chip tests: 5 of 5 passed, but only
    `test_etx_chip_ids_and_csrs` and
    `test_etx_chip_waite_on_status_pins_is_never_true` simulate on a
    netlist; the other three return at once on any netlist, because they
    compare against the standalone `etx_unit` instance that exists only
    in the RTL testbench (`skip_gl` in `test/test_etx.py`). So the
    frame on the gate-level pins is covered by `eth_tx`, not by
    `test_etx`. Making those three compare against `test/etx_ref.py`
    instead would close that (a test change, not an RTL change).
  - PHY-GL-SDF for the existing protocols on the new netlist, 11
    scenarios from 10 programs across six families: DALI
    `test_controller_sends_and_reads_a_gear`, IR `test_tx_rc6_frame`,
    Modbus `test_client_and_server_on_one_bus`, quadrature
    `test_generator_edges_are_exact`, MIL-STD-1553
    `test_bc_and_rt_on_one_bus`, BiSS `test_master_reads_slave` (SSI
    off and on), HUB75 `test_hub75_one_row_pair`, VGA
    `test_vga_sync_vsync_and_display_enable`, ZX tape
    `test_zxtape_save_block`, DCF77 `test_dcf77_rx_parity_error`: 11 of
    11.
  - In all, 17 of 17 SDF tests passed (14 that simulate on a netlist),
    none failing; two builds at a
    time, 23:15 to 02:08 ET. The scripts were kept in a private working
    folder and are not in the repository.
  - PHY-GL-SDF, continued on 2026-11-15 (tenth nightly run) on the same
    netlist, which is also main 060094f's (identical SHA-256), with run
    42552064139's typical-corner SDF: 16 more scenarios in 10 groups,
    16 of 16 passed, none failing. The IR-to-WS2812 bridge (7.24 ms
    simulated), the four post-hardware programs at once (15.08 ms, every
    edge on the clock it has alone), DCC and the hot swap, SDI-12 and
    MDIO, SBUS and DHT22, Sony SIRC, IO-Link, HDQ and joybus (3), the
    Wiegand-to-UART bridge, the DShot-to-UART bridge and ARINC 429.
    These are the groups `b1g2 b2g2 b3g1 n2g1 n2g2 n3a n3c n5 n7 n8b` of
    the fdd16ef runs, with the same filters (`b3g1`'s I2S pattern matches
    no test there either). With the 11 above, 27 of the 122 PHY-GL-SDF
    scenarios have now passed on the Ethernet netlist; the other 95 have
    passed on fdd16ef's netlist only. Not reached because the laptop
    slept from about 03:50 to 13:30: `n4 n6 n8a n8c n8d d1a-d d2b d2c
    d3a d3c` and `b3g2`. The scripts were kept in a private working folder
    and are not in the repository.
  - PHY-GL-SDF, continued on 2026-11-15/16 (eleventh nightly run), same
    netlist and SDF, two builds at a time, 23:12 to 05:01 ET: 21 more
    scenarios in 13 groups, 21 of 21 passed, none failing. HX711 and
    TM1637 (3.04 ms simulated), KNX (3.14 ms), ADB and IrDA SIR
    (4.01 ms), HDMI-CEC (2.48 ms), HD44780 (4.50 ms), Baudot and X10
    (4.23 ms), the SNES pad and POCSAG (4.72 ms), EM4100 (4.52 ms), LEGO
    Power Functions and DTMF (6.87 ms), IEC 62056-21 and SWIM (9.35 ms),
    Centronics and GPIB (1.93 ms), Commodore IEC and IRIG-B (6.99 ms),
    and the I2S board-tick scenario `b3g2` (0.73 ms). With the 27 above,
    48 of the 122 PHY-GL-SDF scenarios have now passed on the Ethernet
    netlist; the other 74 have passed on fdd16ef's netlist only. AX.25
    (`d1d`, 28.85 ms simulated, 8 h 08 min on fdd16ef's netlist) was
    stopped unfinished after 3 h 25 min: it cannot finish inside one
    night's window. The scripts, from two nights' sets, were kept in a
    private working folder and are not in the repository.
  - PHY-GL-SDF, continued on 2026-11-17/18 (thirteenth nightly run), same
    netlist and SDF, up to three builds at a time, 23:15 to 05:08 ET: 35
    more scenarios in 23 groups, 35 of 35 passed, none failing. The
    stepper and the 10BASE-T link pulses, the I3C controller refusing a
    bad T bit, KCS and BLDC dead time, composite video and S/PDIF, XY2-100
    and TLC5940, UNI/O and M-Bus, the PSI5 sync counter, Morse and
    Microwire, DS1302, CPPM and the Bell 202 demodulator, J1708 and
    Caller ID, J1850 and K-Line, the Wiegand reader (26 bit, and with the
    panel), DMX512 (controller to E1.11 timing, fixture window), SENT, MDB
    and RDM, LTC and LANC, magstripe and PSK31, WSPR and Feld Hell. With
    the 48 above, 83 of the 122 PHY-GL-SDF scenarios have now passed on
    the Ethernet netlist; the other 39 have passed on fdd16ef's netlist
    only. The scripts were kept in a private working folder and are not in
    the repository.
  - The three `test_etx` chip tests that return at once on a netlist
    (`skip_gl`, above) were changed on a local branch, `etx-gl` (2c7c428,
    not on `main`, not pushed), to judge the frame from the pads alone
    against `test/etx_ref.py` on any netlist, keeping the retire-record
    replay on the RTL. RTL 17 of 17; gate level without delays on this
    netlist 17 of 17, the three now simulating 297, 220 and 233 us; and
    with typical-corner cell delays all five chip tests, 5 of 5,
    1.156 ms simulated. C10 (the reads in the start and release cycles)
    still needs the retire record and is checked on the RTL only.
- Gate level in CI on the merged `main` (060094f, run 43388136956, the
  freeze candidate, 2026-11-13): `gds`, `precheck`, `gl_test` and
  `viewer` all passed. `gl_test`: 129 tests, 128 passed, 1 skipped
  (`test_mem_on_the_flops_backend`), 0 failed (the run's
  `gatelevel_test_results` artifact). The netlist `tt_um_loom.v` in the
  run's `tt_submission` is byte-identical to run 42552064139's (same
  SHA-256), and all 209 values in `stats/metrics.csv` are equal, so the
  local SDF results above are results on the freeze candidate's netlist.
- Gate level in CI after the action pin went back to @ihp-cmos5l
  (8198bb5, workflows only, same design as 060094f; run 44235579436,
  2026-11-18): `gds`, `precheck`, `gl_test` and `viewer` all passed.
  `gl_test`: 129 tests, 128 passed, 1 skipped, 0 failed, and the five ETX
  chip tests now simulate the frame and judge it at the pads (187 to
  297 us each) instead of returning at once. The run on de4ea1b with
  @ttihp27a (44156905244) stopped in the flow; `docs/AREA.md` has why.
- The ttihp27a netlist (main 19a5513: tt-gds-action @ttihp27a,
  `CLOCK_PERIOD` 22 ns and only LibreLane's design repair after global
  routing, a `src/config.json` change with no RTL change). Trial run
  44431260638 on the same commit passed every job: gds (setup met at
  every corner, slow +1.08 ns, typical +8.91 ns, fast +11.66 ns; hold
  +0.096 ns), precheck, and `gl_test` with 129 tests, 128 passed and
  1 skipped (`test_mem_on_the_flops_backend`), 0 failed. Its netlist
  `tt_um_loom.v` has SHA-256 `86f0d222...d80c`. Main's own gds run
  44475555796 (attempt 2, 2026-11-19; the first attempt reached GitHub's
  6 h job limit) passed gds, precheck, gl_test (129, 128 passed, 1 skipped, 0 failed) and viewer, with the same netlist SHA-256 and byte-identical `metrics.json`: 19a5513, run 44475555796, was the submission from 2026-11-21 to 2026-12-15. Since 2026-12-15 the submission is the hardware of main 033939f, with the receiver (gate 7 below); 19a5513 is kept as the tag `fallback-19a5513`.
  - PHY-GL-SDF on this netlist with run 44431260638's typical-corner SDF
    (cells only, `scripts/gl/sdf_filter.py --cells-only`), run locally
    up to three builds at a time, 2026-11-19 01:55 to 06:40 ET (the
    Hazel link was down): 37 scenarios in 16 groups, 37 of 37 passed,
    none failing. Ethernet first: `eth_tx`
    `test_eth_tx_arp_request_minimum_frame`, and the five `test_etx`
    chip tests (all simulate the frame and judge it at the pads). Then
    the original programs: the four at once, USB and CAN, PS/2, the I2C
    EEPROM, the I2C slave and the Manchester loopback, and UART,
    SPI master and slave, WS2812, JTAG and SWD. Then the first D-035
    batch: HDLC, NEC infrared (two groups), 1-Wire (two groups), LIN
    (three scenarios), I2C at the UM10204 table 10 rates (fast and
    standard), SPI slave modes 1 and 2, DShot600 and its bidirectional
    reply, plus the UART to DMX512 bridge and DALI with the RC-6 frame.
    Two groups (EnDat with NMEA, SSTV with MS/TP) were stopped
    unfinished at 06:40 for the end of the window, and 46 more groups and
    AX.25, have not run on this netlist yet; all of them passed on
    earlier netlists. The scripts were kept in a private working folder and
    are not in the repository.
  - 2026-11-22/23, same set-up (Hazel still down): Modbus RTU client and
    server on one bus and the quadrature generator's edges, 2 of 2
    passed. 39 of 122 on this netlist in all, none failing. EnDat with
    NMEA and SSTV with MS/TP were again stopped unfinished; 45 groups
    and AX.25 remain.
  - 2026-11-23 day: the 48 remaining groups, AX.25 first, were submitted
    to NC State's Hazel cluster as one Slurm job (2057496, 20 cores,
    24 h limit). Results were not yet collected that day; superseded:
    the job's results are two items below (2026-11-24, 48 of 48 groups
    passed), and the current gate-level record on the submitted netlist
    is gate 7 and the groups after it (PHY-GL-SDF below,
    `docs/reviews/d037-gate7-results.txt`,
    `docs/reviews/d037-q-results.txt`).
  - 2026-11-24, with the group list and runner now in the repository
    (`scripts/gl/sdf_groups.txt`, `scripts/gl/sdf_groups.sh`, main
    009ca96), same netlist and SDF, locally: the new `hc595_seg7`
    scenario `test_hc595_seg7_three_digits` (group h1), 1 of 1 passed;
    the runner was also checked by re-running e2 (5 of 5) and k11
    (1 of 1). 40 distinct scenarios on this netlist, none failing.
  - Job 2057496 on Hazel finished on 2026-11-24 (COMPLETED, 8 h 25 min
    on 20 cores): all 48 groups, 84 scenarios, 84 passed, none failing,
    including AX.25 (`test_ax25_loopback_short_frame`, group d1d) and
    the two groups stopped unfinished locally, EnDat with NMEA (u2) and
    SSTV with MS/TP (u3). Counted by name from the `results.xml` files,
    the 84 share none with the 40 above. **All 66 groups of
    `scripts/gl/sdf_groups.txt` have now passed on the submitted
    netlist: 124 distinct scenarios, none failing.** (The total of 123
    given before was one short; this count is by name over every
    group's results.)
  - 2026-11-25: group m1, `test_mfm_write_short_sector` (the MFM floppy
    writer added on 2026-11-24; main eae4c3b adds the group), run
    locally on the same netlist and SDF: 1 of 1 passed in 32 min, every
    WRITE DATA pulse 20 clocks and every flux interval 200, 300 or 400
    clocks. **67 groups, 125 distinct scenarios, none failing.**
  - 2026-11-25: group g1, `test_gen2_query_rn16_miller4` (the EPC Gen2
    tag added on 2026-11-25; main 041b7f3 adds the group), on the same
    netlist and SDF: 1 of 1 passed in 34 min, 216 Miller half cycles,
    each edge on a tick the tag writes at run time from the TRcal it
    measured. **68 groups, 126 distinct scenarios, none failing.**
  - 2026-11-26: group z1, `test_zb868_tx_to_model_decoder` and
    `test_zb868_rx_from_model_source` (the IEEE 802.15.4 868 MHz pair
    added on 2026-11-26), on the same netlist and SDF: 2 of 2 passed in
    107 min (20:32 to 22:19). Every transmitted chip edge is a staged
    edge, checked to the clock against the 150-clock grid. Then group
    r1, `test_rds_dec_syncs_mid_block` (the RDS decoder added on
    2026-11-26): 1 of 1 passed in 38 min (22:19 to 22:57), clock
    recovery from the pin, the syndrome hunt from an arbitrary bit, sync
    and reports. Main 34243f5 adds both groups. **70 groups, 129 distinct
    scenarios, none failing.**
  - 2026-11-27: group f1, `test_nfca_card_reqa_to_sak` (the NFC-A card
    added on 2026-11-27; main bd6dc4d adds the group), on the same
    netlist and SDF: 1 of 1 passed in 22 min (00:56 to 01:19), the
    card's fc/16 subcarrier on staged edges and its answers inside the
    FDT window against the model reader. **71 groups, 130 distinct
    scenarios, none failing.**
- Gate level on the submitted netlist (D-037 gate 7, 2026-12-14/15). The
  netlist is the one in `verilog/` (`tt_um_loom.nl.v`, SHA-256
  `9dcb8c94884aa6ece782e19956611ace421701b74577315a5b0ab71a7062d143`),
  with the typical-corner SDF of build 2501345 reduced to cell delays only, as above
  (that cells-only file: SHA-256 `8fa3c23a...`; the full SDFs of 2501345 and 2790134 differ
  only in their creation-date line; every hash in
  [`reviews/d037-gate7-results.txt`](reviews/d037-gate7-results.txt)). Hazel job 2790176 ran every group of
  `scripts/gl/sdf_groups.txt` on one node with 20 CPUs in 6 h 26 min:
  **74 of 74 groups, 137 of 137 scenarios passed, none failing.** That is
  the 71 groups and 130 scenarios above, re-run on the new netlist, plus
  three receiver groups: e3, `test_erx_chip_ids_csrs_and_a_frame` (the
  receiver's IDs, CSRs and one frame through the pads); e4, five
  `eth_rx` scenarios (frames at the jitter limit, a bad FCS reported, a
  FIFO overflow reported); and e5, `eth_echo` `test_eth_echo_one_frame`.
  The job was submitted on the netlist of the earlier routed build
  (Hazel 2501345). The submitted build, 2790134, has the same placement
  and routing settings and adds only the sign-off constraint file, and
  its netlist came out byte-identical (same SHA-256), so these results
  are on the submitted netlist. The layout is the same too. Three files
  describe it: the `odb` (OpenROAD's own database of the finished
  layout), the DEF (the standard text file of where every cell and wire
  is) and the SPEF (the resistance and capacitance of every wire,
  extracted from the layout). The two builds' final `odb` and DEF are
  byte-identical, and their SPEF and every SDF (the cell and wire
  delays at the fast, typical and slow corners) differ only in the
  one line that holds the file's creation date. So the typical-corner
  delays gate 7 used are the submitted build's delays. The GDS bytes
  differ between the two builds; the LEF is identical.
- Gate level for the programs added after gate 7, and for two
  protocols and four bridges written earlier whose own scenarios had not
  run at gate level (2026-12-20, run on the author's laptop (WSL,
  Icarus Verilog), not on Hazel).
  Same netlist (SHA-256 `9dcb8c94...d143`);
  the delays are the submitted build 2790134's typical-corner SDF reduced
  to cell delays with `scripts/gl/sdf_filter.py --cells-only` (SHA-256
  `b61efeec84465bd5f7f88262c312e28db20cbcdc7275ed61451c9b8949d4d53c`, the
  2790134 file listed in [`reviews/d037-gate7.md`](reviews/d037-gate7.md));
  the IHP cell-model files are gate 7's, those of the build's PDK
  (IHP-Open-PDK e73adb40: `sg13cmos5l_stdcell.v`, `sg13cmos5l_udp.v` and
  `sg13cmos5l_io.v`, hashes and one line per group in
  [`reviews/d037-q-results.txt`](reviews/d037-q-results.txt)). 37 groups
  in `scripts/gl/sdf_groups.txt`, one scenario each, each the PHY-GL-SDF
  candidate the program's author named or another of its RTL
  scenarios, run with `scripts/gl/sdf_groups.sh`: q1 to q32 ten at a
  time, q33 alone, q34 to q37 four at a time, the three runs overlapping.
  q1 to q30 are the programs written from 2026-12-15 to 2026-12-19 and
  the corrected MBP frame check (q23 re-runs gate 7's MBP scenario,
  which group a6 ran on the firmware before the fix in 7e69c73); q31 and
  q32 the PDM microphone and the Sega 6-button pad, whose test modules
  gate 7 ran only for their I2S and SNES scenarios; q33 HP-IL; q34 to
  q37 the four bridges that had no gate-level scenario of their own.
  **37 of 37 passed, none failing.** q1 to q30 had first run on 2026-12-18
  and 2026-12-19 with cell-model files that were not the build PDK's
  (a `sg13cmos5l_stdcell.v` and `sg13cmos5l_io.v` of unrecorded origin);
  they passed then too, with the same simulated times, and those runs
  are kept in the second section of `reviews/d037-q-results.txt`. The
  wall times below are those of the 2026-12-20 runs.
  Five more groups were added for the programs written on 2026-12-20
  and 2026-12-21 and run the same way on 2026-12-21, with the same
  netlist, SDF and cell-model files: q38 to q40 (Z-Wave, Apple LocalTalk
  and the Maple bus) three at a time, then q41 (the SD card host) alone.
  **4 of 4 passed, none failing.** Then q42 (the Apple II Disk II reader)
  alone, and two more groups for the programs written last on
  2026-12-21, q43 (the Nexa receiver) and q44 (the ADS-B receiver), two
  at a time: **3 of 3 passed, none failing.** Two more groups were
  added for the four programs written after those: q45 (the ARINC 717
  transmitter and receiver together) and q46 (the Commodore 64 tape
  loader), run together: **2 of 2 passed, none failing.** Three more
  groups were added for the five programs written on 2026-12-22: q47
  (`eth_ping` answering an ARP request), q48 (the FDX-B tag against a
  model reader) and q49 (the Game Boy Printer and console on two
  threads), run with the same netlist, SDF and cell-model files. q47
  ran on 2026-12-23 from 04:40 to 05:07 UTC, q48 from 05:14 to 05:46 UTC
  and q49 from 05:26 to 05:59 UTC: **3 of 3 passed, none failing.** Two
  more groups were added for the four programs written on 2026-12-23:
  q50 (the line 21 caption encoder sending a pair) and q51 (the FlexRay
  transmitter sending the conformance codeword), run with the same
  netlist, SDF and cell-model files. q50 ran from 06:04 to 06:26 UTC
  and q51 from 06:11 to 06:26 UTC: **2 of 2 passed, none failing.**
  Two more groups were added for the four programs written later on
  2026-12-23: q52 (the NFC-V reader sending INVENTORY and decoding a
  model card's answer, at the doubled carrier rate of its RTL scenario)
  and q53 (the SRXL2 device answering a handshake at 115200 baud), run
  with the same netlist, SDF and cell-model files. q52 ran from 06:52 to
  07:23 UTC and q53 from 07:05 to 07:44 UTC: **2 of 2 passed, none
  failing.** Two more groups were added for the two programs written
  after them: q54 (the quad-SPI flash reader reading the JEDEC ID) ran
  the same way from 07:27 to 07:41 UTC and **passed**, so q47 to q54 are
  8 of 8; q55 (the USB Power Delivery sink given a message with a CRC
  error, which it must not answer) ran from 07:44 to 08:05 UTC and
  **passed**, so q47 to q55 are 9 of 9, none failing. Two more groups
  were added for the three programs written after them: q56 (the VITC
  encoder, line 14 of field 1 with the host's start time, at the real bit
  rate on the 50 MHz board clock) and q57 (the MSF generator sending one
  minute on the scaled tick, `TICK_INT` 2), to run with the same netlist,
  SDF and cell-model files. q56 ran from 08:21 to 08:42 UTC and q57
  from 08:28 to 08:56 UTC: **2 of 2 passed, none failing.** Later that
  day the USB PD sink's timing was checked against the USB PD
  specification (Revision 3.3), which found its GoodCRC going out before
  the 25 us inter-frame gap and TXEN rising too early; after the fix
  (1ac02ba), q55 ran again on the new program and q58 (the GoodCRC reply,
  which runs the fixed send path) was added, both with the same netlist,
  SDF and cell-model files, from 12:02 to 12:32 UTC: **2 of 2 passed.**
  Four more groups were added for the six programs written after them:
  q59 (the TPI programmer entering TPI and reading TPIIR at both guard
  times and the signature), q60 (the TPI target given a parity error, a
  wrong key, a BREAK and a reset), q61 (the DYNAMIXEL servo's stuffed
  WRITE and its READ back, at a scaled 128-clock bit) and q62 (the
  PT2262 receiver decoding the captured EV1527 word, at a scaled
  oscillator period), to run with the same netlist (SHA-256 9dcb8c94),
  SDF and cell-model files as q38 to q58. q59 and q60 ran together on
  2026-12-24 from 05:01 to 05:36 UTC, q61 from 05:23 to 06:03 UTC and
  q62 from 05:36 to 06:02 UTC: **4 of 4 passed, none failing.**
  Three more groups were added for the five programs written after
  them: q63 (the CAN FD transmitter sending four bytes, acknowledged, at
  a 6-clock tick), q64 (the Qi modulator sending a Control Error packet,
  at 72 clocks a half-bit) and q65 (the Wireless M-Bus receiver taking
  the Kamstrup frame at the real 100 kchip/s with a 6-chip word that is
  not a code word), to run with the same netlist (SHA-256 9dcb8c94), SDF
  and cell-model files. q63 ran from 06:38 to 07:01 UTC, q64 from 06:44
  to 07:00 UTC and q65 from 06:58 to 07:21 UTC: **3 of 3 passed, none
  failing.**
  Three more groups were added for the five programs written after
  those: q66 (the T5577 writer writing a block to the model tag and
  reading it back, at a 16-clock field clock), q67 (the IEBus unit
  sending a write that no slave acknowledges, on the scaled bit) and q68
  (the SAME encoder sending the first two preamble bytes after an NNNN
  command, at a scaled bit), to run with the same netlist (SHA-256
  9dcb8c94), SDF and cell-model files. q66 ran from 07:58 to 08:24 UTC,
  q67 from 08:04 to 08:34 UTC and q68 from 08:15 to 08:33 UTC: **3 of 3
  passed, none failing.**
  Three more groups were added for the six programs written after
  those: q69 (the KeeLoq transmitter sending a press held for two code
  words, one cipher run on the chip, at TE 64 clocks), q70 (the NAVTEX
  transmitter sending a header and text after 16 phasing pairs, at 160
  clocks a bit) and q71 (the DCS encoder sending 023, then 754 inverted,
  then a 4-cycle turn-off code, at a 256-clock bit), to run with the same
  netlist (SHA-256 9dcb8c94), SDF and cell-model files. All three
  started at 05:09 UTC on 2026-12-25; q71 ended at 05:28, q70 at 05:43
  and q69 at 05:45 UTC: **3 of 3 passed, none failing.**
  Three more groups were added for the six programs written after
  those: q72 (the CLTU receiver given a CLTU with one error in its start
  sequence, one in a codeword's information and one in another's
  parity, at a bit of 232 clocks), q73 (the JJY generator sending P0, M
  and seconds 1 to 19 of NICT's figure minute, at a 2-clock tick) and q74
  (the SMBus device given a byte with PEC and a bad PEC, at the 400 kHz
  class), to run with the same netlist (SHA-256 9dcb8c94), SDF and
  cell-model files. q72 and q73 started at 06:05 UTC on 2026-12-25 and
  ended at 06:30 and 06:32; q74 ran from 06:20 to 06:45 UTC: **3 of 3
  passed, none failing.**
  Two more groups were added for the four programs written after those:
  q75 (the Bluetooth LE transmitter putting the Core Specification's
  Part C 4.2.1 sample packet on the pin at the real 1 Mbit/s) and q76
  (the IEEE 802.15.4 O-QPSK transmitter sending the 7.2.1.9 example
  frame on both rails at the real 2 Mchip/s, the Q rail 23 clocks behind
  the I rail), to run with the same netlist (SHA-256 9dcb8c94), SDF and
  cell-model files. q75 ran from 07:05 to 07:20 UTC on 2026-12-25 and
  q76 from 07:12 to 07:30 UTC: **2 of 2 passed, none failing.**
  One more group was added for the two programs written after those:
  q77 (the Arm ITM trace source sending a sync, stimulus writes of 1, 2
  and 4 bytes and an overflow as Manchester SWO, every edge on the
  grid; 1,139,085 ns simulated on the RTL), to run with the same
  netlist, SDF and cell-model files. It ran from 07:47 to 07:58 UTC on
  2026-12-25: **passed.**
  One more group was added for the program written after that: q78 (the
  CAN FD receiver acknowledging an eight-byte frame at the proved
  21-clock tick; 1,686,445 ns simulated on the RTL), to run with the same
  netlist, SDF and cell-model files. It ran from 08:53 to 09:06 UTC on
  2026-12-25: **passed.**
  Three more groups were added for the six programs written after
  that, to run with the same netlist (SHA-256 9dcb8c94), typical SDF
  and cell-model files, on the laptop: q79 (the AIS transmitter and
  receiver on one chip, a pyais position report through one slot at the
  scaled bit; 2,931,085 ns simulated) ran from 04:52:19 to 05:25:08 UTC
  on 2026-12-26: **passed**; q80 (the Mode A/C transponder answering a
  Mode A interrogation with its full reply and SPI, every pulse checked
  against the KT 76C windows; 839,145 ns simulated) ran from 04:52:40
  to 05:07:55 UTC: **passed**; q81 (the DSC transmitter's load and
  first three bits at its proved 101-clock tick; 2,472,705 ns simulated
  on the RTL) ran from 05:30:41 to 05:57:24 UTC: **passed**.
  Two more groups were added for the four programs written after
  those, to run with the same netlist (SHA-256 9dcb8c94), typical SDF
  and the build's PDK cell files, on the laptop: q82 (the SGPIO
  initiator sending three four-drive streams bit for bit, every edge
  checked against SFF-8485 Table 5, and reading the drives' SDataIn bits
  back; 1,901,485 ns simulated) ran from 05:44:19 to 06:02:51 UTC on
  2026-12-26: **passed**; q83 (the eBUS master alone sending a one-byte
  broadcast right after the first SYN, at 384 clocks a bit; 2,326,925 ns
  simulated on the RTL) ran from 06:24:31 to 06:42:29 UTC: **passed**.
  Three more groups were added for the six programs written after
  those, to run the same way: q84 (the i-BUS sensor answering a discover
  poll at the real 115200 baud; 1,525,845 ns simulated) ran from
  07:21:53 to 07:39:43 UTC on 2026-12-26: **passed**; q85 (the INSTEON
  transmitter's first packet at the zero crossing, on the scaled line;
  3,189,965 ns simulated on the RTL) ran from 07:35:05 to 08:03:53 UTC:
  **passed**; q86
  (the ACARS transmitter on thread 0 into the receiver on thread 1, a
  short block at a half-bit of 128 clocks; 2,990,605 ns simulated on the
  RTL) ran from 07:45:19 to 08:14:51 UTC: **passed**; q87 (the TPMS
  sensor on thread 0 into the receiver on thread 1, a burst at a
  half-bit of 128 clocks; 1,783,565 ns simulated, 906.88 s) ran from
  08:47:22 to 09:03:16 UTC: **passed**; q88 (the Daikin receiver given
  two two-byte frames, the first with a bad sum, at a 48-clock tick;
  2,606,785 ns simulated on the RTL) ran from 09:04:02 to 09:24:10 UTC:
  **passed**.
  Three more groups were added for the six programs written on the
  night of 2026-12-27/28, to run with the same netlist (SHA-256
  9dcb8c94), typical SDF and the build's PDK cell files, on the laptop:
  q89 (the SARSAT beacon sending C/S T.001 Annex B1's worked message, its
  BCH-1 computed by the firmware and checked against the document's,
  every half on a 64-clock tick; 1,411,085 ns simulated, 902.52 s) ran
  from 05:10:52 to 05:27:18 UTC on 2026-12-28: **passed**; q90 (the FLEX
  transmitter's first 504 bits at 112 clocks a bit, block 0 interleaved;
  3,884,365 ns simulated, 2,084.10 s, 05:31:55 to 06:07:30 UTC): **passed**; q91 (the
  DP AUX source reading the receiver capability bytes from a model sink;
  1,388,365 ns simulated, 1,093.97 s, 05:33:00 to 05:52:26 UTC): **passed**.
  Three more groups were added for the five programs written later on
  2026-12-28, to run the same way: q92 (the Wake-on-LAN listener woken
  by a Magic Packet in an EtherType 0x0842 frame sent to the station,
  WAKE and the report; 1,866,425 ns simulated, 1,186.64 s) ran from
  06:38:33 to 06:59:18 UTC on 2026-12-28: **passed**; q93 (the EnOcean
  switch sending a rocker press at the real 8.000 us bit; 1,669,005 ns
  simulated, 1,305.83 s, 06:58:47 to 07:21:31 UTC): **passed**; q94 (the MAVLink
  ground-station parser dropping a bad CRC and filling a truncated
  payload with zeros at 230400 baud; 3,120,405 ns simulated, 1,797.93 s,
  06:59:59 to 07:31:26 UTC): **passed**.
  Three more groups were added for the six programs written after them
  on 2026-12-28, to run the same way: q95 (the RC-MM sender's 12-bit
  message through a receiver-module model into the receiver on a second
  thread, at the 1.728 MHz board's ticks; 1,551,585 ns simulated on the
  RTL) passed (1,551,585 ns simulated, 1,238.58 s); q96 (the PIC ICSP programmer entering
  with the key bit for bit and reading the device ID from a model PIC;
  1,146,605 ns simulated on the RTL) passed (1,146,605 ns simulated, 1,005.90 s); q97
  (the BDM host and target together on two threads: SYNC, five commands
  and an ACKed read; 2,977,325 ns simulated on the RTL):
  passed (2,977,325 ns simulated, 1,386.09 s).
  Two more groups were added for the four programs written after them
  on 2026-12-28, to run the same way: q98 (the G3RUH receiver alone,
  its unscrambler started in a wrong state, locking within four flags
  and delivering the frame, at a 512-clock bit; 2,941,005 ns simulated
  on the RTL) passed (2,941,005 ns simulated, 1,839.30 s); q99 (the DNP3 master sending
  REQUEST LINK STATUS and reading LINK STATUS back, at a 256-clock bit;
  2,171,085 ns simulated on the RTL) passed (2,171,085 ns simulated, 1,401.53 s).
  Three more groups were added for the six programs written on the
  night of 2027-01-01/02, to run the same way: q100 (the u-blox UBX host
  sending pyubx2's CFG-MSG and reporting pyubx2's ACK-ACK, at a 200-clock
  bit; 2,697,165 ns simulated on the RTL) passed (2,697,165 ns simulated, 4,436.17 s);
  q101 (the OSDP control panel sending a poll, missing the reply and
  sending the same packet again with its sequence number, at 230400
  baud; 3,815,085 ns simulated on the RTL) passed (3,815,085 ns simulated, 4,365.73 s);
  q102 (the IEC 60870-5-101 outstation answering Beckhoff's REQUEST
  STATUS OF LINK with Beckhoff's STATUS OF LINK, at a 256-clock bit;
  2,177,165 ns simulated on the RTL) passed (2,177,165 ns simulated, 3,022.77 s).

| Group | Program (scenario) | Simulated | Wall |
|---|---|---|---|
| q1 | CRSF receiver (`test_crsf_rx_takes_rc_frames_back_to_back_with_telemetry`) | 3.27 ms | 99 min |
| q2 | MIDI out (`test_out_running_status_rules_and_every_edge_in_its_window`) | 4.00 ms | 113 min |
| q3 | ISO/IEC 7816-3 card (`test_card_parity_errors_both_ways`) | 3.70 ms | 102 min |
| q4 | FrSky S.Port sensor (`test_sensor_answers_a_poll_with_stuffing`) | 2.68 ms | 90 min |
| q5 | ccTalk host and device (`test_cctalk_host_and_device_together_poll`) | 1.67 ms | 63 min |
| q6 | Atari SIO device (`test_device_answers_status`) | 8.89 ms | 243 min |
| q7 | M-Bus meter (`test_mbus_meter_acks_snd_nke`) | 1.25 ms | 46 min |
| q8 | Amiga keyboard link (`test_amiga_host_key_down_and_up`) | 1.95 ms | 58 min |
| q9 | PS/2 device (`test_ps2dev_receives_a_command_and_acks`) | 1.84 ms | 65 min |
| q10 | S/PDIF receiver (`test_spdif_rx_audio`) | 1.62 ms | 47 min |
| q11 | PROFIBUS DP slave (`test_profibus_slave_answers_fdl_status`) | 1.07 ms | 45 min |
| q12 | LocoNet node (`test_loconet_sends_gpon_and_speed_fast`) | 2.94 ms | 104 min |
| q13 | IBM PC/XT keyboard (`test_xt_kbd_make_and_break`) | 2.30 ms | 77 min |
| q14 | Maerklin-Motorola central (`test_mm_central_sends_a_packet_twice`) | 1.88 ms | 65 min |
| q15 | PJON node (`test_pjon_receives_with_ack_fast`) | 2.99 ms | 82 min |
| q16 | HART master, receive side (`test_hart_answer_bad_check_flagged`, 1.90 MHz board clock) | 5.48 ms | 161 min |
| q17 | OpenTherm master (`test_master_reads_the_status_answer`, scaled bit time) | 1.60 ms | 65 min |
| q18 | SAE J1850 PWM (`test_pwm_tx_gets_ifr`) | 3.09 ms | 91 min |
| q19 | TI calculator link (`test_tilink_two_loom_threads_exchange_packets`) | 3.10 ms | 87 min |
| q20 | AS-Interface master (`test_master_exchange_parity_and_no_answer`) | 1.31 ms | 55 min |
| q21 | PlayStation host and pad (`test_psx_host_and_pad_on_two_loom_threads`) | 1.91 ms | 75 min |
| q22 | pulse dialing receiver (`test_receiver_reads_a_bouncing_dial`, scaled tick) | 1.85 ms | 74 min |
| q23 | MBP, re-run on the corrected frame check (`test_mbp_tx_and_rx_together`) | 2.51 ms | 90 min |
| q24 | Somfy RTS receiver (`test_somfy_rx_decodes_the_rtl433_capture`, scaled tick) | 1.15 ms | 46 min |
| q25 | Macintosh M0110 keyboard (`test_m0110_kbd_inquiry_with_a_key_waiting`) | 5.69 ms | 147 min |
| q26 | UPDI programmer (`test_updi_writes_a_byte_with_sts_and_reads_it_back`) | 2.35 ms | 85 min |
| q27 | Oregon Scientific v2.1 receiver (`test_oregon_rx_decodes_the_captured_frame`, scaled tick) | 1.60 ms | 52 min |
| q28 | Bell 103 originate into answer receiver (`test_bell103_together`, scaled tick) | 6.47 ms | 210 min |
| q29 | DF1 node (`test_df1_acks_a_good_message_and_naks_a_bad_one`, scaled bit) | 3.38 ms | 92 min |
| q30 | WWVB generator (`test_wwvb_gen_example_minute`, scaled tick) | 3.30 ms | 115 min |
| q31 | PDM microphone receiver (`test_pdm_tone_is_recovered`) | 1.97 ms | 70 min |
| q32 | Sega 6-button host and pad (`test_sega6_host_and_pad_on_two_threads`) | 1.23 ms | 49 min |
| q33 | HP-IL device (`test_hpil_frames_pass_through`) | 1.96 ms | 62 min |
| q34 | S.BUS to servos bridge (`test_bridge_drives_14_servos_from_one_sbus_frame`) | 6.67 ms | 170 min |
| q35 | UART to IrDA SIR bridge (`test_bridge_uart_to_sir_at_115200`) | 1.67 ms | 77 min |
| q36 | UART to LCD bridge (`test_bridge_shows_two_lines_from_the_uart`) | 6.28 ms | 164 min |
| q37 | UART to Baudot bridge (`test_baudot_bridge_mixed`) | 3.45 ms | 121 min |
| q38 | Z-Wave receiver (`test_zwave_rx_flags_a_bad_checksum`) | 3.20 ms | 54 min |
| q39 | LocalTalk node (`test_ltalk_rts_cts_data`) | 2.38 ms | 48 min |
| q40 | Maple bus host (`test_maple_host_get_condition`) | 2.44 ms | 44 min |
| q41 | SD card host (`test_sdcard_reports_a_corrupted_response_crc`, scaled 1.89 MHz SD clock) | 0.88 ms | 15 min |
| q42 | Disk II reader (`test_disk2_read_lost_field`) | 3.31 ms | 34 min |
| q43 | Nexa receiver (`test_nexa_rx_decodes_the_captured_kaku_frame`, scaled tick) | 0.95 ms | 16 min |
| q44 | ADS-B receiver (`test_adsb_rx_decodes_the_riddle_df17`) | 1.34 ms | 19 min |
| q45 | ARINC 717 transmitter and receiver (`test_a717_together`, scaled half-bit) | 2.67 ms | 33 min |
| q46 | Commodore 64 tape loader (`test_c64tape_load_fault`, 1.5 MHz board) | 1.68 ms | 20 min |
| q47 | ARP and ping station (`test_ethping_arp_request_answered`) | 2.21 ms | 25 min |
| q48 | FDX-B tag (`test_fdxb_tag_to_model_reader`, scaled field) | 3.55 ms | 32 min |
| q49 | Game Boy Printer and console (`test_gbprinter_host_and_printer_on_two_loom_threads`, scaled clock) | 3.31 ms | 32 min |
| q50 | Line 21 caption encoder (`test_cc608_line21_pair`, 50 MHz board clock) | 2.27 ms | 21 min |
| q51 | FlexRay transmitter (`test_flexray_tx_codeword`, the real 2.5 Mbit/s) | 1.28 ms | 14 min |
| q52 | NFC-V reader (`test_nfcv_reader_inventory`, doubled carrier rate) | 3.45 ms | 30 min |
| q53 | SRXL2 device (`test_srxl2_handshake_answered`, the real 115200 baud) | 4.32 ms | 38 min |
| q54 | Quad-SPI flash reader (`test_qspi_jedec_id`, `TICK_INT` 16 at 45.45 MHz) | 0.85 ms | 12 min |
| q55 | USB Power Delivery sink (`test_usbpd_crc_error`, the real 300 kbit/s) | 3.00 ms | 19 min |
| q56 | VITC encoder (`test_vitc_line14_field1`, the real bit rate, 50 MHz board clock) | 2.30 ms | 20 min |
| q57 | MSF generator (`test_msf_gen_minute`, scaled tick, `TICK_INT` 2) | 3.25 ms | 27 min |
| q55, again | USB Power Delivery sink after the timing fix (`test_usbpd_crc_error`) | 3.05 ms | 27 min |
| q58 | USB Power Delivery sink's GoodCRC reply (`test_usbpd_source_caps_goodcrc`, the real 300 kbit/s) | 3.33 ms | 29 min |
| q59 | TPI programmer (`test_tpi_enables_reads_tpiir_with_both_guard_times_and_the_signature`, TPICLK 891 kHz at 45.45 MHz) | 1.69 ms | 23 min |
| q60 | TPI target (`test_tpi_target_parity_error_wrong_key_break_and_reset`) | 3.15 ms | 33 min |
| q61 | DYNAMIXEL servo (`test_dxl_stuffed_write_then_read`, scaled 128-clock bit) | 4.23 ms | 38 min |
| q62 | PT2262/EV1527 receiver (`test_pt2262_rx_decodes_the_captured_ev1527_word`, scaled oscillator period) | 2.24 ms | 24 min |
| q63 | CAN FD transmitter (`test_canfd_tx_four_bytes_acked`, a 6-clock tick) | 2.09 ms | 22 min |
| q64 | Qi power receiver's modulator (`test_qi_tx_sends_a_control_error_packet`, 72 clocks a half-bit) | 1.01 ms | 14 min |
| q65 | Wireless M-Bus receiver (`test_wmbus_rx_flags_a_bad_code_word`, the real 100 kchip/s) | 2.96 ms | 22 min |
| q66 | T5577 writer (`test_t5577_write_and_read_back`, a 16-clock field clock) | 2.08 ms | 26 min |
| q67 | IEBus unit (`test_iebus_nak_no_slave`, a 0.25 us tick) | 2.71 ms | 28 min |
| q68 | SAME encoder (`test_same_enc_preamble_start`, a scaled bit) | 1.07 ms | 16 min |
| q69 | KeeLoq transmitter (`test_keeloq_tx_sends_a_held_press`, TE 64 clocks) | 3.06 ms | 36 min |
| q70 | NAVTEX transmitter (`test_navtex_tx_message`, 160 clocks a bit) | 2.56 ms | 34 min |
| q71 | DCS encoder (`test_dcs_tx_codes_and_turn_off`, a 256-clock bit) | 1.02 ms | 19 min |
| q72 | CLTU receiver (`test_cltu_rx_single_errors`, a 232-clock bit) | 2.03 ms | 25 min |
| q73 | JJY generator (`test_jjy_gen_first_seconds`, a 2-clock tick) | 2.23 ms | 27 min |
| q74 | SMBus device (`test_smbus_byte_with_pec_and_a_bad_pec`, the 400 kHz class) | 2.83 ms | 24 min |
| q75 | BLE transmitter (`test_ble_tx_published_packet`, the real 1 Mbit/s) | 1.20 ms | 15 min |
| q76 | O-QPSK transmitter (`test_oqpsk_tx_example_frame`, the real 2 Mchip/s) | 1.68 ms | 18 min |
| q77 | ITM trace source (`test_itm_tx_packets_txmode_1`, Manchester SWO at TICK_INT 40) | 1.14 ms | 11 min |
| q78 | CAN FD receiver (`test_canfd_rx_eight_bytes_acked`, the proved 21-clock tick) | 1.69 ms | 13 min |
| q79 | AIS transmitter and receiver (`test_ais_loopback_vector`, the scaled 200-clock bit) | 2.93 ms | 32 min |
| q80 | Mode A/C transponder (`test_modeac_xpdr_answers_mode_a_with_spi`, the real rate) | 0.84 ms | 14 min |
| q81 | DSC transmitter (`test_dsc_tx_first_bits_n_3`, the proved 101-clock tick) | 2.47 ms | 26 min |
| q82 | SGPIO initiator (`test_sgpio_init_four_drives_bit_for_bit`, the real 99.7 kHz bit rate) | 1.90 ms | 17 min |
| q83 | eBUS master (`test_ebus_master_broadcast_short`, 384 clocks a bit) | 2.33 ms | 17 min |
| q84 | i-BUS sensor (`test_ibus_sensor_answers_a_discover`, the real 115200 baud) | 1.53 ms | 17 min |
| q85 | INSTEON transmitter (`test_insteon_tx_first_packet_at_the_crossing`, the scaled line) | 3.19 ms | 28 min |
| q86 | ACARS transmitter and receiver (`test_acars_loopback_short`, a half-bit of 128 clocks) | 2.99 ms | 28 min |
| q87 | TPMS sensor and receiver (`test_tpms_tx_and_rx_together`, a half-bit of 128 clocks) | 1.78 ms | 15 min |
| q88 | Daikin receiver (`test_daikin_rx_bad_sum_short_frames`, a 48-clock tick) | 2.61 ms | 19 min |
| q89 | SARSAT beacon (`test_sarsat_tx_sends_the_document_example`, a 64-clock half bit) | 1.41 ms | 15 min |
| q90 | FLEX transmitter (`test_flex_tx_block0`, a bit of 112 clocks) | 3.88 ms | 35 min |
| q91 | DP AUX source (`test_dpaux_source_reads_receiver_caps`, the real 24-clock UI) | 1.39 ms | 18 min |
| q92 | Wake-on-LAN listener (`test_wol_ethertype_0842_unicast_wakes`, 10 Mbit/s at 40 MHz) | 1.87 ms | 20 min |
| q93 | EnOcean switch (`test_enocean_tx_sends_a_rocker_press`, the real 8.000 us bit) | 1.67 ms | 22 min |
| q94 | MAVLink ground-station parser (`test_mavlink_gcs_bad_crc_and_truncated_payload`, 230400 baud) | 3.12 ms | 30 min |
| q95 | RC-MM sender into receiver (`test_rcmm_loopback_12bit`, the 1.728 MHz board's ticks) | 1.55 ms | 21 min |
| q96 | PIC ICSP programmer (`test_icsp_enters_with_the_key_bit_for_bit_and_reads_the_device_id`) | 1.15 ms | 17 min |
| q97 | BDM host and target (`test_bdm_host_and_target_together`, a 4 MHz BDC clock) | 2.98 ms | 23 min |
| q98 | G3RUH receiver alone (`test_g3ruh_rx_locks_from_wrong_state`, a 512-clock bit) | 2.94 ms | passed (2,941,005 ns simulated, 1,839.30 s) |
| q99 | DNP3 master (`test_dnp3_master_link_status`, a 256-clock bit) | 2.17 ms | passed (2,171,085 ns simulated, 1,401.53 s) |
| q100 | u-blox UBX host (`test_ubx_host_cfg_msg_acked`, a 200-clock bit) | 2.70 ms | passed (2,697,165 ns simulated, 4,436.17 s) |
| q101 | OSDP control panel (`test_osdp_cp_retry_keeps_the_sqn`, 230400 baud) | 3.82 ms | passed (3,815,085 ns simulated, 4,365.73 s) |
| q102 | IEC 60870-5-101 outstation (`test_iec101_outstation_status`, a 256-clock bit) | 2.18 ms | passed (2,177,165 ns simulated, 3,022.77 s) |

  The ccTalk, M-Bus, LocoNet, Maerklin-Motorola, PJON, OpenTherm,
  pulse dialing, Somfy RTS, Oregon Scientific, Bell 103, DF1, WWVB, SD,
  Nexa, ARINC 717, C64 tape, FDX-B, Game Boy Printer, DYNAMIXEL and
  PT2262 scenarios run their scaled bit times, ticks, fields or clocks,
  as on the RTL, and so do AIS (q79), INSTEON (q85), ACARS (q86), TPMS (q87), Daikin (q88), SARSAT (q89) and FLEX (q90). With
  gate 7 and q47 to q81 that is 155 groups and 219
  scenario runs on the submitted netlist (217 distinct scenarios: q23 is
  a second run of one of gate 7's, and q55 ran twice, before and after
  the USB PD timing fix), none failing. With q82 and q83 that is 157
  groups and 221 scenario runs (219 distinct), none failing. With q84
  that is 158 groups and 222 scenario runs (220 distinct), none
  failing. With q85 and q86 that is 160 groups and 224 scenario runs
  (222 distinct), none failing. With q87 that is 161 groups and 225
  scenario runs (223 distinct), none failing. With q88 that is 162
  groups and 226 scenario runs (224 distinct), none failing. With q89,
  q90 and q91 that is 165 groups and 229 scenario runs (227 distinct), none failing. With q92, q93 and q94 that is 168 groups and 232 scenario runs (230 distinct), none failing. With q95, q96 and q97 that is 171 groups and 235 scenario runs (233 distinct), none failing. With q98 and q99 that is 173 groups and 237 scenario runs (235 distinct), none failing. With q100, q101 and q102 that is 176 groups and 240 scenario runs (238 distinct), none failing. Of the 189 rows of the
  README's post-hardware protocol table, every one has a scenario that
  passed on the netlist.
- PHY-PRECHECK: TT precheck clean on every push to main. For the
  submission, the hosted ttihp27a precheck (Tiny Tapeout's own checks,
  including KLayout DRC) runs on the packaged files:
  - erx 634bd41, gds run 49607293025: packaging, precheck and viewer
    passed.
  - main 033939f, gds run 49629084110: packaging, precheck and viewer
    passed. This was the first packaging run of the submitted files.
  - main e77f058, gds run 49717847542: the workflow runs when
    `info.yaml` changes, and 83e361d changed its pin labels. `gds/`,
    `lef/` and `verilog/` are the same as at 033939f
    (`git diff 033939f e77f058`). Packaging, precheck
    and viewer passed, and the packaged files hash to the same three
    SHA-256 values (checked on the run's `tt_submission` artifact on
    2026-12-16). This run repackaged the same files after a text-only
    `info.yaml` change, so the two runs package identical files
    (`hardening/README.md` lists both).
  - In all three runs the packaged `tt_um_loom.v`, `.gds` and `.lef` have the
    same SHA-256 as Hazel 2790134's final files (`9dcb8c94...d143`,
    `18d9a515...718c`, `2589f507...6f79`; `hardening/SHA256SUMS`).
  - Earlier, a dry run of the packaging on the previous build's files
    passed all ten precheck rows (run 49160951205).
  - Magic DRC in the flow reports 57,924 findings and 12 illegal
    overlaps. The count is the same as on the earlier routed build, whose
    GDS also passed the hosted KLayout precheck. The flow does not treat
    Magic's findings as errors on this PDK (`ERROR_ON_MAGIC_DRC` false,
    `hardening/README.md`); the hosted precheck's KLayout deck is the DRC
    that decides.

#### Gate-level runs q1 to q102, night by night (2026-12-20 to 2027-01-02)

This log stood in the README's results table until 2026-12-27. Each run used
the submitted netlist, its typical-corner SDF reduced to cell delays and gate
7's cell-model files, as in the bullet above that lists q1 to q102.

- 2026-12-20: after gate 7, 37 groups, q1 to q37, one scenario each: the programs written after gate 7 (CRSF, the S/PDIF receiver, MIDI, ISO/IEC 7816-3, the PS/2 device, FrSky S.Port, ccTalk, Atari SIO, M-Bus, the Amiga keyboard link, PROFIBUS DP, LocoNet, the IBM PC/XT keyboard, Maerklin-Motorola, PJON, HART, OpenTherm, SAE J1850 PWM, the TI calculator link, AS-Interface, the PlayStation controller link, pulse dialing, Somfy RTS, the Macintosh M0110 keyboard link, the UPDI programmer, the Oregon Scientific v2.1 receiver, Bell 103, Allen-Bradley DF1, the WWVB generator and HP-IL), MBP again on its corrected frame check, and two protocols and four bridges written earlier whose own scenarios had not run at gate level: the PDM microphone and the Sega 6-button pad (gate 7 ran the I2S and SNES scenarios of their test modules) and the S.BUS-to-servos, UART-to-IrDA SIR, UART-to-LCD and UART-to-Baudot bridges. They ran on 2026-12-20 on the laptop with the same netlist, the submitted build's typical-corner SDF (cells only) and gate 7's cell-model files: 37 of 37 passed ([reviews/d037-q-results.txt](reviews/d037-q-results.txt)).
- 2026-12-21: four more groups ran the same way, q38 to q41: Z-Wave, Apple LocalTalk, the Maple bus and the SD card host, 4 of 4 passed; then q42 to q44: the Disk II reader, the Nexa receiver and the ADS-B receiver, 3 of 3 passed; then q45, ARINC 717 (transmitter and receiver together), and q46, the Commodore 64 tape loader, 2 of 2 passed.
- 2026-12-23: three more ran the same way: q47, `eth_ping` answering an ARP request (2.21 ms simulated, 1,517 s, 04:40 to 05:07 UTC); q48, the FDX-B tag against a model reader (3.55 ms simulated, 1,904 s, 05:14 to 05:46 UTC); and q49, the Game Boy Printer and console on two threads (3.31 ms simulated, 1,921 s, 05:26 to 05:59 UTC); 3 of 3 passed; then q50, the line 21 caption pair (2.27 ms simulated, 1,242 s, 06:04 to 06:26 UTC) and q51, the FlexRay transmitter's conformance codeword (1.28 ms simulated, 830 s, 06:11 to 06:26 UTC), 2 of 2 passed; then q52, the NFC-V reader's INVENTORY (3.45 ms simulated, 1,782 s, 06:52 to 07:23 UTC), q53, the SRXL2 device answering a handshake (4.32 ms simulated, 2,274 s, 07:05 to 07:44 UTC), and q54, the quad-SPI flash reader's JEDEC ID (0.85 ms simulated, 736 s, 07:27 to 07:41 UTC), 3 of 3 passed; then q55, the USB Power Delivery sink given a message with a CRC error (3.00 ms simulated, 1,169 s, 07:44 to 08:05 UTC), passed. Then q56, VITC on line 14 of field 1 (2.30 ms simulated, 1,212 s, 08:21 to 08:42 UTC), and q57, the MSF generator's minute (3.25 ms simulated, 1,610 s, 08:28 to 08:56 UTC), 2 of 2 passed. After the USB Power Delivery sink's timing fix (checked against the USB PD specification), q55 ran again on the new program and q58, its GoodCRC reply, was added: 2 of 2 passed, 12:02 to 12:32 UTC.
- 2026-12-24: q59, the TPI programmer entering TPI and reading TPIIR at both guard times and the signature (1.69 ms simulated, 1,376 s), and q60, the TPI target given a parity error, a wrong key, a BREAK and a reset (3.15 ms simulated, 1,982 s), ran together from 05:01 to 05:36 UTC: 2 of 2 passed. With gate 7 that is 134 groups and 198 scenario runs (196 distinct), none failing. Then q61 (the Dynamixel servo's stuffed WRITE and READ; 4.23 ms simulated, 2,281 s, 05:23 to 06:03 UTC) and q62 (the PT2262 receiver decoding the captured EV1527 word; 2.24 ms simulated, 1,454 s, 05:36 to 06:02 UTC), 2 of 2 passed: 136 groups and 200 scenario runs (198 distinct), none failing. Then q63 (the CAN FD transmitter sending four bytes, acknowledged; 2.09 ms simulated, 1,333 s, 06:38 to 07:01 UTC), q64 (the Qi modulator sending a Control Error packet; 1.01 ms simulated, 851 s, 06:44 to 07:00 UTC) and q65 (the Wireless M-Bus receiver flagging a bad code word; 2.96 ms simulated, 1,318 s, 06:58 to 07:21 UTC), 3 of 3 passed: 139 groups and 203 scenario runs (201 distinct), none failing. Then q66 (the T5577 writer writing a block and reading it back; 2.08 ms simulated, 1,537 s, 07:58 to 08:24 UTC), q67 (the IEBus unit sending a write that no slave acknowledges; 2.71 ms simulated, 1,695 s, 08:04 to 08:34 UTC) and q68 (the SAME encoder starting its preamble; 1.07 ms simulated, 954 s, 08:15 to 08:33 UTC), 3 of 3 passed: 142 groups and 206 scenario runs (204 distinct), none failing.
- 2026-12-25: q69 (the KeeLoq transmitter sending a held press; 3.06 ms simulated, 2,103 s, 05:09 to 05:45 UTC on 2026-12-25), q70 (the NAVTEX transmitter sending a message; 2.56 ms simulated, 1,955 s, 05:09 to 05:43 UTC) and q71 (the DCS encoder sending two codes and the turn-off code; 1.02 ms simulated, 1,078 s, 05:09 to 05:28 UTC), 3 of 3 passed: 145 groups and 209 scenario runs (207 distinct), none failing. Then q72 (the CLTU receiver correcting single errors; 2.03 ms simulated, 1,446 s, 06:05 to 06:30 UTC on 2026-12-25), q73 (the JJY generator's first seconds; 2.23 ms simulated, 1,552 s, 06:05 to 06:32 UTC) and q74 (the SMBus device given a byte with PEC and a bad PEC; 2.83 ms simulated, 1,369 s, 06:20 to 06:45 UTC), 3 of 3 passed: 148 groups and 212 scenario runs (210 distinct), none failing. Then q75 (the BLE transmitter sending the specification's sample packet; 1.20 ms simulated, 838 s, 07:05 to 07:20 UTC on 2026-12-25) and q76 (the 802.15.4 O-QPSK transmitter's example frame; 1.68 ms simulated, 1,001 s, 07:12 to 07:30 UTC), 2 of 2 passed: 150 groups and 214 scenario runs (212 distinct), none failing. Then q77 (the ITM trace source sending a sync, stimulus writes of 1, 2 and 4 bytes and an overflow in Manchester; 1.14 ms simulated, 598 s, 07:47 to 07:58 UTC on 2026-12-25) passed: 151 groups and 215 scenario runs (213 distinct), none failing. Then q78 (the CAN FD receiver acknowledging an eight-byte frame; 1.69 ms simulated, 728 s, 08:53 to 09:06 UTC on 2026-12-25) passed: 152 groups and 216 scenario runs (214 distinct), none failing.
- 2026-12-26: q79 (the AIS transmitter and receiver passing a position report through one slot; 2.93 ms simulated, 1,917 s, 04:52 to 05:25 UTC on 2026-12-26) and q80 (the Mode A/C transponder answering a Mode A interrogation with SPI; 0.84 ms simulated, 849 s, 04:52 to 05:07 UTC), 2 of 2 passed: 154 groups and 218 scenario runs (216 distinct), none failing. Then q81 (the DSC transmitter's first three bits; 2.47 ms simulated, 1,550 s, 05:30 to 05:57 UTC on 2026-12-26) passed: 155 groups and 219 scenario runs (217 distinct), none failing. Then q82 (the SGPIO initiator sending three four-drive streams bit for bit and reading SDataIn back; 1.90 ms simulated, 1,041 s, 05:44 to 06:02 UTC on 2026-12-26) passed: 156 groups and 220 scenario runs (218 distinct), none failing. Then q83 (the eBUS master sending a one-byte broadcast after the first SYN; 2.33 ms simulated, 1,036 s, 06:24 to 06:42 UTC on 2026-12-26) passed: 157 groups and 221 scenario runs (219 distinct), none failing. Then q84 (the i-BUS sensor answering a discover poll; 1.53 ms simulated, 1,014 s, 07:21 to 07:39 UTC on 2026-12-26) passed: 158 groups and 222 scenario runs (220 distinct), none failing. Then q85 (the INSTEON transmitter's first packet at the zero crossing; 3.19 ms simulated, 1,672 s, 07:35 to 08:03 UTC on 2026-12-26) and q86 (the ACARS transmitter into the receiver, a short block; 2.99 ms simulated, 1,707 s, 07:45 to 08:14 UTC), 2 of 2 passed: 160 groups and 224 scenario runs (222 distinct), none failing. Then q87 (the TPMS sensor into the receiver on one chip, a burst at a 128-clock half-bit; 1.78 ms simulated, 907 s, 08:47 to 09:03 UTC on 2026-12-26) passed: 161 groups and 225 scenario runs (223 distinct), none failing. Then q88 (the Daikin receiver given two short frames, the first with a bad sum; 2.61 ms simulated, 1,168 s, 09:04 to 09:24 UTC on 2026-12-26) passed: 162 groups and 226 scenario runs (224 distinct), none failing.
- 2026-12-28: q89 (the SARSAT beacon sending C/S T.001 Annex B1's worked message, its BCH-1 checked against the document's; 1.41 ms simulated, 902.52 s, 05:10:52 to 05:27:18 UTC on 2026-12-28) passed. Then q90 (the FLEX transmitter's first 504 bits, block 0 interleaved) passed (3,884,365 ns simulated, 2,084.10 s, 05:31:55 to 06:07:30 UTC on 2026-12-28); and q91 (the DP AUX source reading the receiver capability bytes) passed (1,388,365 ns simulated, 1,093.97 s, 05:33:00 to 05:52:26 UTC on 2026-12-28). With q89 to q91 that is 165 groups and 229 scenario runs (227 distinct), none failing. Then q92 (the Wake-on-LAN listener woken by an EtherType 0x0842 frame sent to the station) passed (1,866,425 ns simulated, 1,186.64 s, 06:38:33 to 06:59:18 UTC on 2026-12-28); q93 (the EnOcean switch sending a rocker press) passed (1,669,005 ns simulated, 1,305.83 s, 06:58:47 to 07:21:31 UTC on 2026-12-28); q94 (the MAVLink ground-station parser dropping a bad CRC and filling a truncated payload) passed (3,120,405 ns simulated, 1,797.93 s, 06:59:59 to 07:31:26 UTC on 2026-12-28). With q92 to q94 that is 168 groups and 232 scenario runs (230 distinct), none failing. Then q95 (the RC-MM sender's 12-bit message into the receiver on a second thread) passed (1,551,585 ns simulated, 1,238.58 s); q96 (the PIC ICSP programmer entering with the key and reading the device ID) passed (1,146,605 ns simulated, 1,005.90 s); q97 (the BDM host and target together, an ACKed read) passed (2,977,325 ns simulated, 1,386.09 s). With q95 to q97 that is 171 groups and 235 scenario runs (233 distinct), none failing. Then q98 (the G3RUH receiver locking from a wrong unscrambler state, only four flags before the frame; 2,941,005 ns simulated on the RTL) passed (2,941,005 ns simulated, 1,839.30 s); q99 (the DNP3 master sending REQUEST LINK STATUS and reading LINK STATUS back; 2,171,085 ns simulated on the RTL) passed (2,171,085 ns simulated, 1,401.53 s). With q98 and q99 that is 173 groups and 237 scenario runs (235 distinct).
- 2027-01-02: q100 (the u-blox UBX host sending pyubx2's CFG-MSG byte for byte and reporting pyubx2's ACK-ACK; 2,697,165 ns simulated on the RTL) passed (2,697,165 ns simulated, 4,436.17 s); q101 (the OSDP control panel resending a poll with the same sequence number after a missing reply; 3,815,085 ns simulated on the RTL) passed (3,815,085 ns simulated, 4,365.73 s); q102 (the IEC 60870-5-101 outstation answering Beckhoff's REQUEST STATUS OF LINK with Beckhoff's STATUS OF LINK; 2,177,165 ns simulated on the RTL) passed (2,177,165 ns simulated, 3,022.77 s). With q100 to q102 that is 176 groups and 240 scenario runs (238 distinct).

### L6: FPGA and bench

**Not done, by decision (D-024, 2026-09-21).** The full design does not fit
the iCEBreaker's iCE40UP5K (7,732 LUT4 against 5,280), and the project will
not buy a larger board. Nothing runs on hardware before the Tiny Tapeout
silicon, which arrives after the submission deadline; these IDs stay listed
so the report shows them as open, and they become the chip's bring-up plan.

- FPGA-BUILD: iCEBreaker bitstream from the same RTL, imem in block RAM,
  host over the Pico SPI bridge.
- FPGA-COSIM: `loomhost` single-steps a random program on the FPGA and
  compares every step to `loomsim`. Same script as L2 with a different
  transport.
- BENCH-UART, BENCH-SPI, BENCH-I2C: real USB-UART adapter, real SPI flash,
  real I2C EEPROM on the PMODs, captured on a logic analyser.
- BENCH-USB (stretch): enumeration on a PC with the FPGA behind 1.5 kOhm
  pull-up and series resistors.

### L7: mutation testing

- MUT-RUN: `tools/mutate` generates mutants of `src/*.v` (operator swaps,
  constant edits, condition inversions, stuck-at on control bits, off-by-one on
  comparators), runs L1 + L2-DIR on each, and reports killed / survived.
- MUT-TARGET: at least 90 percent killed on the core, timer, pins, BE, FIFO,
  SPI modules. Every survivor is either an equivalent mutant (documented) or a
  new check ID.

### L8: methodology record

- METH-1: `docs/VERIFICATION_REPORT.md` states what was generated by AI
  (RTL, tests, models), what was reviewed by a human, and what the independent
  checks were (the golden model and RTL were written in separate sessions from
  the spec, never from each other; the mutation tool and formal properties were
  written from the spec, not from the RTL).
- METH-2: the bug ledger with per-layer counts.

## CI matrix

| Job | Trigger | Content | Time budget |
|---|---|---|---|
| `test` (TT template) | push | Icarus, cocotb: L1 + L2-DIR + L3 required protocols | < 15 min |
| `lint` | push | L0-LINT, L0-SYNTH, L0-GEN, L0-IFACE | < 3 min |
| `cosim` | push | Verilator: L2-RAND 10k programs, coverage upload | < 20 min |
| `formal-quick` | push | bounded runs of every property, depth 20 | < 15 min |
| `formal-full` | nightly | full induction / pdr | hours |
| `mutation` | nightly | L7 | hours |
| `gds` (TT) | push of `gds/`, `lef/`, `verilog/`, `info.yaml` or the workflow | until 19a5513: hardening, precheck, GL test, viewer. Since the receiver (`gds.yaml` f0162cb): packaging of the committed GDS, LEF and netlist with the custom GDS action, hosted precheck, viewer; no hardening, no GL test | the hardening itself runs on Hazel (19.7 h for the submission) |
| `fpga` | manual | bitstream artefact | minutes |

The Python tests of the tools and the golden model (`tools/tests/`) run
in the `lint` job (`python -m pytest -q tools`; `lint` 49629084119
passed on main 033939f) and locally. Locally, on the merge 033939f
before the push, in eight shards: 3,726 passed and 1 skipped. One more test failed there:
`test_mutate_rekey` has a case that fails only when it runs in a git
worktree, as that run did, and it passes from the main checkout (10 of
10).

## Where the checks live, 2026-09-19

The plan above is the target; this is what exists and where, so a reader can
run it.

| Check | Implemented in | State |
|---|---|---|
| L0 static | `scripts/check_all.sh`, CI `lint` | Verilator `-Wall` on the TT top and the generated decoder |
| L1 unit | `test/test_{host,alu,ctrl,pins,timing,uart,fifo,irq,be,setpd,mem}.py` | 92 cocotb tests (8 added with slice A, `test_be.py`, whose reference is a Python transcription of SEMANTICS 6.9.1; 14 with slice B, `test_mem.py`), all of which also run on the netlist in CI's `gl_test` |
| L2-RAND, L2-TRACE, L2-SLOT | `tools/loomgen` + `test/test_cosim.py` | lockstep on every cycle: retire record, pads, `HOST_IRQ`, guard registers, periodic full state. Both sides built from `CTRL.CAPS`, so the M2 features (FIFOs, bit engine, `SETP ... D`) are exercised, and two seeds drive the host port throughout the run. Slice A (2026-09-22): the generator drives `ENC`, `STUFF` and `DIFF` in a build with `CAPS[9]`; the default run and a 36 + 4 seed sweep at seed base 1000 (`LOOM_COSIM_SEEDS=36 LOOM_COSIM_SEED_BASE=1000 LOOM_COSIM_SPI_SEEDS=4`) both end with zero divergences between the two independently written implementations of 6.9.1, with every one of the 25 slice A bins hit. Slice B (the same day): the generator emits `LD`/`ST` into a per-thread data window in a build with `CAPS[5]`; the default run and a 36 + 4 seed sweep at seed base 2000 end with zero divergences between the two implementations of 6.11, all five `LD`/`ST` bins hit |
| L2-COV | `test/cosim_coverage.py`, `test/cosim_coverage_m2.py`, `test/cosim_coverage_etx.py` | 578 bins (25 added with slice A: the encoder, stuffer and DIFF each shift ran with, `SHI` leaving T set, the `BE_CFG` fields written), 33 empty at the default run, each listed with its reason; with the Ethernet serializer (D-036) an `etx` group of 104 bins from SEMANTICS 6.12.9: 99 hit on the RTL over seeds 1 to 200 and SPI seeds 5001 to 5004 (966,844 cycles, no divergence), 5 unreachable with one writer, each listed with its reason |
| L2-DEADLINE | `test/test_timing.py`, `test/test_setpd.py`, the assembler's checker | |
| L3-UART-TX/RX, L3-SPI-M, L3-SPI-S, L3-I2C-M, from 2026-09-22 L3-WS2812, L3-PS2, L3-JTAG, L3-SWD, from 2026-09-23 L3-USB-LS, L3-I2C-S, L3-CAN, from 2026-09-24 L3-MANCH, and from 2026-10-12 to 2026-10-29 (D-035) L3-IR-NEC, L3-ONEWIRE, L3-LIN, L3-HDLC, L3-WIEGAND, L3-DMX, L3-DSHOT | `tools/tests/test_fw_*.py` (golden model) and `test/test_fw.py` through `test/rtl_bench.py` (RTL) | the same test bodies and the same `tools/protomodels` models on both sides; 883 scenarios on the model, 384 on the RTL (2026-11-07 at 84723d0, 58 modules; 275 and 166 on 2026-10-29 in twenty-one modules, 109 and 95 before D-035), from 2026-10-06 including `test_fw_four_at_once` (four programs on four threads, every pin edge of each on the same clock as alone) (the rest marked `model_only` with the reason; all 14 of those pass on the RTL too with `LOOM_FW_SET=model_only`: 2026-09-24, 351 s, and again on 2026-09-26 at 2c8fa48 after the T-1 firmware fixes, 256 s), no divergence between the sides |
| L4 formal | `formal/` (9 groups, `scripts/formal.sh`) | 22 properties: SCHED-1..3, FIFO-1..3, PIN-1, PIN-2, TIMER-1B/C, TIMER-2, ISA-1, ISA-2, SPI-1A..C, ISO-1, WAIT-1, WAIT-1A; unbounded where the engine closes it, k-induction otherwise, each recorded in `formal/README.md` with engine and depth. The two-copy miter `iso` is proved unbounded by `abc pdr` for all four threads with the debug port quiet, with a depth-24 BMC cross-check; `wait` is bounded at depth 40 at the reset tick period. Nothing in the list is unattempted. Four findings: F-1 (the TIMER-1 wording, corrected above), F-2 (PIN-1, a real bug, D-023), F-4 (the ISO-1 wording and the shared debug / register-file / staged-write ports) and F-5 (the WAIT-1 bound's unit); two harness findings came with slice B, F-6 (properties that took the LD/ST completion slot for an instruction) and F-7 (ISO-1 not comparing slice B's state or a thread's stores) |
| L7 mutation | `tools/mutate` (operators, runner, report; `make SRC_DIR=<mutated copy>` under it) | M2 full pass: 823 mutants, 99.7 per cent killed with the 44 equivalents set aside; freeze-time run on d1ea0ac (2026-09-29): 911 mutants, 99.9 per cent with 60 equivalents set aside, eleven holes closed by new tests, one open survivor that is a bug (BUGS 11); on 19a5513's RTL (2026-11-25): `loom_core` and `loom_pins` again, 385 mutants, 100 per cent with 26 equivalents set aside, none open; the three results sections below |
| Receiver (D-037), every layer | `test/test_erx.py`, `test/erx_ref.py`, `test/cosim_coverage_erx.py`, `tools/tests/test_fw_eth_rx.py`, `tools/tests/test_fw_eth_echo.py`, `formal/erx*.sby`, `formal/iso_erx.sby`, `formal/dbgfp.sby`, `tools/mutate` | L1 25 tests; L2 200 seeds, 0 divergences, 137 of 154 bins; L3 `eth_rx` 21 of 21 and `eth_echo` 5 of 5 on the RTL, the gate 5 jitter grid on the model; L4 every ERX assertion proved unbounded, ISO-1 as a split proof, DBG-FP; L7 1,363 + 71 mutants, 0 open; L5 gate 7, 74 of 74 groups. Each is described in its layer above |
| L5 physical, L6 FPGA | `hardening/` (the Hazel build record), `scripts/gl/` (gate level), CI `gds` (packaging and hosted precheck) | L5 was the CI `gds` run (DRC, LVS, antenna, precheck, gate-level tests) up to 19a5513; for the submission it is the Hazel build 2790134, gate 7 (Hazel 2790176) and the hosted precheck (runs 49607293025, 49629084110); L6 is not done, by decision (D-024): nothing runs on hardware before silicon |

## Mutation testing results (L7), 2026-09-21

`tools/mutate` generates one-line faults in a copy of `src/`, runs a cheap-first
ladder (Verilator lint, a short co-simulation, then the unit modules) and stops
at the first check that fails. The full pass covered all of `loom_timer`,
`loom_pins`, `loom_be`, `loom_fifo` and `loom_spi_host` and a stratified 300 of
`loom_core`'s 2,014 mutants: **823 mutants, 68 CPU-hours of checks**, about seven
hours of wall clock at twelve jobs. Most of that is the survivors, which run
the whole ladder (45 minutes each against two minutes for a killed mutant).

| Module | Mutants | Killed by the pass | Killed by the new tests | Equivalent | Open | Kill rate, equivalents excluded |
|---|---|---|---|---|---|---|
| `loom_be` | 181 | 181 | 0 | 0 | 0 | 100 % |
| `loom_core` | 301 | 288 | 0 | 13 | 0 | 100 % |
| `loom_fifo` | 36 | 32 | 0 | 4 | 0 | 100 % |
| `loom_pins` | 82 | 75 | 2 | 5 | 0 | 100 % |
| `loom_spi_host` | 57 | 36 | 2 | 19 | 0 | 100 % |
| `loom_timer` | 166 | 156 | 5 | 3 | 2 | 98.8 % |
| **all** | **823** | **768** | **9** | **44** | **2** | **99.7 %** |

Raw, before equivalents are set aside, the pass killed 93.3 per cent and every
module but `loom_spi_host` (63.2) met the 90 per cent MUT-TARGET. The table's
right-hand column is the honest one only because each equivalent carries its
reason in `tools/mutate/equivalents.json`, in one of two kinds:
**by construction** (no input sequence can tell the mutant from the design:
the SPI byte layer rewrites its state on every clock while CS_n is high, so its
reset values are dead; payload registers whose consumers are gated by a valid
bit that resets to 0; loop bounds past the end of a vector; a lint sink wire),
or **under a documented constraint** (the difference needs an input that
HOST_PROTOCOL or the reset sequence rules out: a host transaction across a
reset, a debug command inside the three clocks after RUN clears, MISO during
the command byte, a deadline at the far edge of `reached()`'s half window).

**What the mutants taught the suite.** Across the two rounds, eight groups of
survivors were real holes, each a promise no test compared, and each is now a
test that kills the mutants that named it (proved one mutant at a time with
`--only`). The first three were written after round 1's partial pass and were
in the ladder for the full pass, so their kills are inside its 768; the other
five came out of the full pass and account for the "new tests" column:

| Test | Hole | Mutants it kills |
|---|---|---|
| `test_host.test_debug_register_cross_talk` | a debug write reaching the wrong register, thread or an unused alias (0x1A, 0x1B) | 7 |
| `test_ctrl.test_csr_tick_frac_readback` | `CSRR TICK_FRAC` never compared (L2-COV had the bin empty) | 2 |
| `test_be.test_be_cfg_fields_readback` | `CSRR BE_CFG`'s CRC_EN bit: the old test wrote 0xFFFF | 1 |
| `test_host.test_miso_idles_low` | MISO driven 0 while CS_n is high (HOST_PROTOCOL) | 1 |
| `test_host.test_cs_rising_mid_byte_voids_the_byte` | CS_n rising mid-byte resets the framing; a word cut short is not written (formal SPI-1C proves it, no simulation checked it) | 1 |
| `test_pins.test_pin_csrs` (new asserts) | `PIN_IN[15:13]` read 0: the test read the register and never checked it | 2 |
| `test_timing.test_tick_int_zero_is_one`, `test_long_tick_period` | `TICK_INT = 0` means 1; ticks of 32,768 clocks and more (the accumulator's top bit) | 4 |
| `test_host.test_reset_sets_td_to_now` | CTRL.RESET sets TD := NOW | 1 |

**No survivor is open** (two until 2026-09-22, one until 2026-09-24). The
first, at the old `loom_timer.v:112`, let a host debug write to *another*
thread's TD (or any host write to this thread) feed this thread's
deadline-latch compare, so a staged `SETP ... D` could fire early if that
value happened to equal `NOW + 1` at a tick. D-028 removed the host terms
from that compare, so the line and its mutant no longer exist, and TIMER-2
proves what the mutant exposed: a thread's latch fire depends only on the
tick and its own TD writes. The second (`loom_timer_L0146C023_stuck_79d2`,
the `td` register's commit branch taken by every commit, not only a TD
write) was thought to differ only when CTRL.RESET hits a *running* thread,
which SEMANTICS 7 leaves undefined, and so to be an equivalent. Slice B made
that stale: an `LD`/`ST` completion slot runs its data word through the X
stage's decode, the word can encode `SETD`, and the TD value W carries is
then `NOW + imm8`; only the decode gate on the TD write enable keeps it out
of TD, which is the gate the mutant removes. So a legal program kills it,
and `test_mem.test_a_loaded_setd_word_never_moves_td` (with its model twin)
does. It had survived the re-check on 2026-09-24 only because the mutation
ladder's module list predated slice B and never ran `test_mem`; it does now
(`tools/mutate/runner.py`). Two lessons for the freeze re-run: an
equivalent's reason can be broken by a later feature, so every reason is
re-checked, not copied, and the ladder must list every L1 module.

Cost for the next pass: a run that skips the 44 recorded equivalents saves
about 33 CPU-hours of the 68, because an equivalent is a survivor and pays for
the whole ladder.

## Mutation testing results (L7), freeze-time run, 2026-09-29

The run D-033 allows before the freeze, on d1ea0ac's `src/` (tree 18a484a,
unchanged since: D-032), with the M2 pass's selection: `tools.mutate run
--jobs 12 --core-sample 300 --seed 1`, every mutant of the five small modules
and a stratified 300 of `loom_core`'s 2,252. That is **911 mutants**: slice A
grew `loom_be` from 181 to 279, and `loom_core`'s sample is a different 300
because its lines moved. The 44 equivalents were re-keyed first
(`tools.mutate rekey`, all carried) and their reasons re-read; 34 of them fall
inside this sample. The check sequence is longer than in M2 (about 19 minutes
in series against 5, with the slice A and B tests), so a survivor costs more:
the run took 17.5 hours of wall clock, about 11 of them with the laptop
asleep, and 740,000 s of check time. Results are in
`/home/homa/loom_m4_full.jsonl` on the development machine; the table is the
tool's report with the analysis below applied.

| Module | Mutants | Killed by the run | Killed by the new tests | Equivalent | Open | Kill rate, equivalents excluded |
|---|---|---|---|---|---|---|
| `loom_be` | 279 | 277 | 2 | 0 | 0 | 100 % |
| `loom_core` | 299 | 261 | 8 | 29 | 1 | 99.6 % |
| `loom_fifo` | 36 | 32 | 0 | 4 | 0 | 100 % |
| `loom_pins` | 82 | 77 | 0 | 5 | 0 | 100 % |
| `loom_spi_host` | 57 | 38 | 0 | 19 | 0 | 100 % |
| `loom_timer` | 158 | 154 | 1 | 3 | 0 | 100 % |
| **all** | **911** | **839** | **11** | **60** | **1** | **99.9 %** |

Raw, the run killed 92.1 per cent, and `loom_core` alone (88.2 per cent with
only the carried equivalents set aside) missed MUT-TARGET. Its 38 new
survivors, one by one:

- **26 equivalents**, each with its reason in `equivalents.json`: 16 reset
  values of X- and W-stage payload registers that are reloaded on every
  clock and reach state only through `w_valid` (SCHED-2); two lint sinks;
  the debug read register's reset value, which the host only ever takes at
  a read's acknowledge; a redundant `valid_f` in the step-request clear
  (`valid_f` is `run_r | step_req_r`); three mutants of pin index 13's edge
  detection, which is not a pin and reads 0 on both sides; `busy_f` and
  `infl`'s reset value, under the SPI-timing constraint the `infl`
  equivalents already carry; and a loop bound one past the end of every
  per-thread vector the loop assigns.
- **11 holes**, promises no test compared, now each a test that kills the
  mutants that named it (proved one mutant at a time with `--only`):

| Test | Hole | Mutants it kills |
|---|---|---|
| `test_mem.test_ld_and_st_on_every_thread` | `ST` and `LD` from threads 1 to 3: every earlier test used thread 0, so an offset mistake in the per-thread held store word passed | 2 |
| `test_mem.test_mem_debug_0x28_is_per_thread` | debug 0x28 of threads 1 to 3, read and write | 2 |
| `test_ctrl.test_ctrl_reset_clears_flags_and_depth_of_its_thread_only` | what `CTRL.RESET` clears (flags, `DEPTH`) and that it clears nothing of another thread's | 3 |
| `test_ctrl.test_imem_access_is_refused_at_every_phase_while_a_thread_runs` | a host IMEM write while one thread runs, at each of the four clock phases: a busy term that lost `RUN` refused three in four | 1 |
| `test_be.test_be_reload_write_stays_in_its_thread` | a thread's `CSRW BE_RELOAD` writing every thread's | 1 |
| `test_be.test_host_be_cfg_write_clears_only_its_threads_encoder_state` | a host `BE_CFG` write clearing every thread's encoder state | 1 |
| `test_setpd.test_setpd_csrw_td_across_the_half_window` | rule 2 for a `CSRW TD` 20,000 ticks ahead of or behind NOW (only deadlines between 2^14 and 2^15 ticks away tell bit 14 from bit 15) | 1 |

- **1 open, and it is a bug** (BUGS 11). `loom_core_L1417` changes the
  reset value of `mem_we_all`, a hidden per-thread copy of the access type.
  Reading why it survived showed that the RTL decides whether a completion
  stores from that copy, which a host write of debug 0x28 does not touch,
  where SEMANTICS 6.11 and the golden model decide it from `MEM_LD`; and
  that an `LD` overwrites the held store word, which 6.11 holds for `ST`
  only. So a pending store the host writes at debug 0x28 does not store.
  `test_mem.test_mem_forged_pending_store_follows_mem_ld` fails on the RTL
  and its twin in `tools/tests/test_loomsim_mem.py` passes on the model.
  Fixed on 2026-10-05 (BUGS 11): the completion stores when `MEM_LD` is 0,
  only an `ST` replaces the held word, and `mem_we_all` and its mutant are
  gone. The fix's six new mutants (the changed `imem_we` line, the new
  `if (w_mem_st)`, the rewritten store-word line) were run with `--only`,
  and the 70 equivalents were re-keyed to the fixed source
  (`tools.mutate rekey --from-rev`, all carried).

What this run adds to the M2 lessons: seven of the eleven holes are thread
1 to 3 or cross-thread behaviour that the suite had only ever checked on
thread 0 (the rest are the whole effect of a reset, a clock phase and a far
deadline), and the one bug sat in state the host can write but not fully
restore. Check the other threads, and read every surviving reset value.

## Mutation testing results (L7), on 19a5513's RTL, 2026-11-24/25

The freeze-time run above is on d1ea0ac's `src/`. Since then `loom_core`
changed (the BUGS 11 fix, the Ethernet serializer's CSRs) and so did
`loom_pins`. So the two changed MUT-TARGET modules were run again on the
RTL then submitted (19a5513's `src/`, identical at main 457800c), with the same
selection as before: `tools.mutate run --modules loom_core,loom_pins
--core-sample 300 --seed 1 --jobs 12`, every `loom_pins` mutant and a
stratified 300 of `loom_core`'s. The other four modules did not change
and keep the freeze-time result. `loom_etx` has its own run (368 mutants,
D-036, above).

**385 mutants, 2 h 07 min of wall clock (23:19 to 01:26 ET), 83,526 s of
check time.** The linter caught 163. Of the 222 it did not catch, 196 were
killed in simulation (133 by the short co-simulation).

| Module | Mutants | Killed | Equivalent | Open | Kill rate, equivalents excluded |
|---|---|---|---|---|---|
| `loom_core` | 300 | 279 | 21 | 0 | 100 % |
| `loom_pins` | 85 | 80 | 5 | 0 | 100 % |
| **all** | **385** | **359** | **26** | **0** | **100 %** |

Raw, 93.2 per cent. Seven survivors were already documented (carried by
`rekey`). The 19 new ones were read one by one against the RTL, and all 19
are equivalent. Their reasons are in `equivalents.json` (main eb70635):

- 15 reset values of W-stage registers and one of a D-stage register
  (`pcd`). Each is reloaded on every clock after reset. It reaches
  state only through a commit gated by `w_valid` (the timer and bit
  engine through `cm_sel`, the pins through `cw_valid`, the register file
  through `w_rf_write`, the per-thread strobes through `cw_aux`), or
  through the trace port, which the chip top does not use. This is the
  same class as the freeze-time run's 16.
- One bit in a lint sink wire, `_unused_cnt`.
- Two clamps of the IN/OUT group count. `> 15` in place of `> 16` gives
  16 at 16 either way. `> 17` lets a count of 17 through, and that builds
  the mask `(1 << 17) - 1`, whose low 16 bits, the only ones used, are
  all ones, the same as 16.

No hole and no bug this time. The freeze-time run found eleven holes and
BUGS 11. The tests added then, and since, kill every non-equivalent
mutant in this sample. The results file is kept with the director's
notes (`director/n17/loom_m5_19a5513.jsonl`, not in the repository).
The receiver (next section) changed `loom_core`, `loom_pins`, the
decoder and the top level again; those changed lines have their own
run there.

## Mutation testing results (L7), the receiver, 2026-12-05 to 2026-12-07

D-037's gate 4, on branch `erx`, run on Hazel. Two runs.

**`loom_erx.v`, every mutant: 1,363.** The first pass killed 1,155. Each
of the 208 survivors was read against the RTL and the spec. 36 were
killed by six new unit tests in `test/test_erx.py`; 172 are equivalent,
each with its written reason in `tools/mutate/equivalents.json`. Final:
1,363 = 1,191 killed + 172 equivalent, 0 open, no RTL bug found (merged
as 2da9943).

**The receiver's wiring: 71 mutants** on the 94 lines it changed in
`loom_core` (31), the decoder (12), `loom_pins` (6) and the top level
(22). 65 killed, 6 equivalent (reset values of write enables that are
only read together with a valid bit), 0 open, no RTL bug. Two survivors
made two delayed receive inputs read the same pad; a new chip-level test
(`test_erx_chip_oct1_pads_w197`) kills them (merged as 82ff407).

## What "done" means for a check

A check is done when: a test or proof references its ID; it passes in CI; the
first failure it ever produced is either in `docs/BUGS.md` or the check was
shown to catch a mutant. Checks that have never failed and kill no mutant are
listed separately in the report as "unproven checks", because that is what
they are.
