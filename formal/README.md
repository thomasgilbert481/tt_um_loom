# Formal properties (VERIFICATION.md L4)

SymbiYosys proofs of the L4 property list. Run them all with

```bash
bash scripts/formal.sh          # from the repo root, in the WSL dev shell
bash scripts/formal.sh quick    # skips bounded runs an unbounded proof subsumes
bash scripts/formal.sh fifo     # one group
```

`scripts/formal.sh` exits non-zero if any group ends in a state other than the
one recorded here, including a property that is recorded as failing and starts
passing.

## How the properties reach the design

Properties live in `formal/props/*.v` and never in `src/`. Each file ends in a
SystemVerilog `bind` statement that instantiates the property module inside the
design module, so the property module's ports are elaborated in the design's
scope and can read internal registers without a port being added to the RTL.
Synthesis and the Tiny Tapeout flow never read these files.

**Yosys's built-in Verilog frontend silently ignores `bind`.** It reports no
error: the property module is simply dropped as unused, every assertion
disappears and the proof passes vacuously. The first version of the FIFO proof
did exactly that. Every `.sby` here therefore reads the design through the
bundled `slang` plugin, which implements `bind` properly:

```
[script]
plugin -i slang
read_slang --top <module> <design files> <property file>
prep -top <module>
```

Two habits guard against vacuity, and both are part of the harness:

- every group has a `cover` task whose statements exercise the states the
  assertions talk about. A cover task that fails means an assumption is too
  strong or the properties were optimised away;
- assumptions are written only where a sentence of `docs/SEMANTICS.md` or
  `docs/HOST_PROTOCOL.md` puts the duty on the other side of the interface,
  and each one quotes that sentence. Where an assumption stands in for a
  caller's obligation it is discharged by a property on the caller (FIFO-1
  below).

`prove` means the property holds for all reachable states, with no depth
bound: `abc pdr` (property-directed reachability) or k-induction in
`smtbmc`. `bmc` means it holds up to the depth given and no further.

## Results

Recorded 2026-09-19 (TIMER-2 added 2026-09-22 with D-028, ISO-1 the same day;
ISO-1 extended to slice B's state and run for all four threads 2026-09-23,
F-7),
OSS CAD Suite: SBY 0.63, Yosys 0.63+161, yices 2.6, btormc (boolector), abc
pdr. Times are wall clock on the laptop. `scripts/formal.sh quick` is 21 sby
tasks in about 5 minutes, the slowest single task being `iso:cover` at about 30 s —
inside the `formal-quick` budget of the CI matrix in `docs/VERIFICATION.md`.
The runs `quick` leaves out are the `formal-full` nightly's work and take
one to two hours between them, nearly all of it `iso:prove` (about
33 minutes for thread 0 since F-7, 35 before) and `iso:bmc` (14 to
37). The F-7 times were taken with the laptop running other proofs
beside them, so they are upper bounds.

Re-run whole on 2026-11-08 for D-036 (the Ethernet serializer, W-120):
every group as recorded, with the `etx` group new. `etx` adds 19 tasks and
about 10 minutes to `quick` (the sixteen ETX-3 tasks, 9 to 68 s each on a
loaded laptop), so `quick` is now about 15 minutes; split `etx:t*` into the
nightly if the `formal-quick` budget needs it.

Re-run on 2026-12-05 for D-037 (the Ethernet receiver, W-191, `erx` at
7ed18ba, draft 0.11): the `erx` and `erx12` groups are new; the harness
port lists of `etx_top.v` and `iso_miter.v` gained the receiver's ports,
`iso_miter.v` a `loom_erx` per copy, and `loom_iso_props.v` 6.13.8's
precondition. `quick` gains `erx:prove`, `erx:cover`, `erx12:c0..c4` and
`erx12:cover`, about 21 minutes (`c1` and `c3` are 8 minutes each); move
`erx12:c1`, `c3` to the nightly if the budget needs it. Every group other
than ISO-1's unbounded proof ended as recorded; ISO-1 is below.

Re-run on 2026-12-06 for draft 0.12 (W-196, branch `w196` from 78b33f9,
where `loom_erx.v` is 0.12): `scripts/formal.sh` now runs `erx012` and
`erx12_d012` in place of `erx` and `erx12`, which state 0.11's rules
(ERX-7 with no change at a lock, the end word's bit 8 always 0) and are
kept as the 0.11 record, not run on 0.12. `erx012.sby` gained `erx.sby`'s
`deep` task (and its `bmc` now compiles `ERX_DEEP`, as `erx.sby`'s
does). Run from `formal.sh` (full): `erx012:prove` 134 s, `bmc` 58 s,
`cover` 13 s; `erx12_d012:c0` 20 s, `c1` 460 s, `c2` 89 s, `c3` 432 s,
`c4` 17 s, `cover` 19 s, all PASS; `quick` skips `erx012:bmc`,
`erx012:deep`, `erx12_d012:c1` and `c3` (`formal.sh quick erx12_d012`:
PASS, 2.5 minutes). `erx012:deep`: 90 of 91 proved, ERX-13 (a) open at 117 minutes; ERX-13 (a) is proved alone by `erx012:a13` (k-induction with the `prove` set assumed, 1 s, in `quick`; see the ERX section).

Added on 2026-12-14 (W-228, moved into the repo by W-229, erx b406b54's
RTL, which is f0162cb's): the `dbgfp` group, DBG-FP, the proof behind the
sign-off SDC's false path (section "DBG-FP" below). `formal.sh full
dbgfp` 457 s, every task as recorded; `quick` runs the generator and five
tasks in about a minute and skips the two `_pdr` controls (about 200 s
each).

| ID | Property | File / task | Mode | Engine | Depth | Result | Time |
|---|---|---|---|---|---|---|---|
| ISA-1A | every 16-bit pattern matches at most one instruction of `isa.yaml` | `isa.sby:prove` | prove | smtbmc yices | comb. | **proved** | 1 s |
| ISA-1B | `loom_decode`'s `is_*` strobes are exactly those matches | `isa.sby:prove` | prove | smtbmc yices | comb. | **proved** | 1 s |
| ISA-1C | `is_reserved` is exactly "no instruction matches" | `isa.sby:prove` | prove | smtbmc yices | comb. | **proved** | 1 s |
| — | 66 cover points: every instruction encoding, and a reserved word | `isa.sby:cover` | cover | smtbmc yices | 1 | 66/66 | 4 s |
| ISA-2A | a reserved word retires as a NOP: `done`, no register write, `PC <= next` | `isacore.sby:prove` | prove | abc pdr | unbounded | **proved** | 10 s |
| ISA-2C | it sets `BADOP[t]` at its commit edge, and `BADOP` is sticky until the host clears it | `isacore.sby:prove` | prove | abc pdr | unbounded | **proved** | 10 s |
| ISA-2 | same, bounded cross-check | `isacore.sby:bmc` | bmc | btor btormc | 24 | pass | 4 s |
| — | 4 cover points | `isacore.sby:cover` | cover | smtbmc yices | 20 | 4/4 | 8 s |
| FIFO-1 | occupancy stays in `0 .. DEPTH`; `wp == rp + count` | `fifo.sby:prove` | prove | smtbmc yices (k-ind.) | 12 | **proved** | 3 s |
| FIFO-2 | data out equals data in, in order (two-token) | `fifo.sby:prove` | prove | smtbmc yices (k-ind.) | 12 | **proved** | 3 s |
| FIFO-3 | count law `count + push - pop`, `clr` empties, reset to 0 | `fifo.sby:prove` | prove | smtbmc yices (k-ind.) | 12 | **proved** | 3 s |
| FIFO-1B | the caller never pushes into a full FIFO or pops an empty one | `sched.sby:prove` | prove | abc pdr | unbounded | **proved** | 26 s |
| — | 7 cover points | `fifo.sby:cover` | cover | smtbmc yices | 20 | 7/7 | 1 s |
| SCHED-1 | exactly one thread in each pipeline stage, the four distinct, every commit ring one-hot on the W thread | `sched.sby:prove` | prove | abc pdr | unbounded | **proved** | 26 s |
| SCHED-2 | thread `t`'s regs, PC, flags, TD, SR, CNT, CRC and, from slice A (2026-09-22), its encoder state of 6.9.1 change only in its own W stage (or by a host write) | `sched.sby:prove` | prove | abc pdr | unbounded | **proved** (21 s with the encoder state) | 26 s |
| SCHED-3 | a thread the host has neither run nor stepped for four cycles changes nothing | `sched.sby:prove` | prove | abc pdr | unbounded | **proved** | 26 s |
| SCHED-4 | a `STEP_REQ` consumed by thread `t`'s F stage is clear in the next cycle whatever the host wrote at that edge (SEMANTICS 7, "the thread wins"; BUGS 6, added 2026-09-22) | `sched.sby:prove` | prove | abc pdr | unbounded | **proved** | 26 s |
| SCHED-1..4, FIFO-1B | bounded cross-check | `sched.sby:bmc` | bmc | btor btormc | 24 | pass | 39 s |
| — | 9 cover points (the five before, plus the SCHED-4 coincidence itself, per thread) | `sched.sby:cover` | cover | smtbmc yices | 20 | 9/9 | 7 s |
| PIN-2 | pin commits are bit-masked; core beats staged beats host | `pins.sby:prove` | prove | smtbmc yices (k-ind.) | 12 | **proved** | 7 s |
| **PIN-1** | an open-drain BIDIR pin never drives high | `pins.sby:prove` | prove | smtbmc yices (k-ind.) | 12 | **proved** (was FAILS, step 2, before D-023: finding F-2) | 3 s |
| PIN-1CORE | same, firmware only (no host pin write in the trace) | `pins.sby:prove` | prove | smtbmc yices (k-ind.) | 12 | **proved** (was F-2) | 3 s |
| PIN-1R | the pads never carry a one on an open-drain pin: `OD_MASK & uio_out == 0` | `pins.sby:prove` | prove | smtbmc yices (k-ind.) | 12 | **proved** (was F-2, as the register claim `OD_MASK & PIN_OUT == 0`) | 3 s |
| — | 6 cover points | `pins.sby:cover` | cover | smtbmc yices | 16 | 6/6 | 1 s |
| ETX-1 | while `BUSY`, `uo_out[0] != uo_out[1]`, and `(1, 0)` in `P_TAIL`; while not `BUSY`, `uo_out[1:0] == PIN_OUT[9:8]`; the first half bit is `(~v, v)` and only a data write starts a frame (SEMANTICS 6.12.7, 6.12.3; D-036, added 2026-11-08) | `etx.sby:prove` | prove | abc pdr | unbounded | **proved** | 62 s |
| ETX-2 | while `BUSY` the pad pair changes only at `s + i N`, `BUSY` falls only there, and every bit has its mid transition outside the tail | `etx.sby:prove` | prove | abc pdr | unbounded | **proved** | 62 s |
| ETX-3 | `BUSY` falls within `2 N (64 + 16 + 32) + N IDL` clocks of the start or the last accepted data write | `etx.sby:t0` .. `t15` | prove | smtbmc yices (k-ind.) | 4 | **proved**, one task per `HALFN` (all 16) | 9 to 94 s each |
| ETX-4 | every data write is stored where 6.12.4 puts it or sets `REF`; ETX-4B: a word in `HOLD` is given up only to `SH` at a load | `etx.sby:prove` | prove | abc pdr | unbounded | **proved** | 62 s |
| ETX-5 | against a second `loom_pins` with the block absent: `PIN_OUT`, `PIN_OE`, `OD_MASK`, `PIN_IN`, `uio_out`, `uio_oe`, `uo_out[7:2]` and `pin_in` other than 13 and 14 identical; `uo_out[1:0]` identical while not `BUSY`; `pin_in(13/14) = RDY, BUSY` | `etx.sby:prove` | prove | abc pdr | unbounded | **proved** | 62 s |
| ETX-READ | `ETX_CFG` 0x01B1 and `ETX_STAT` 0x0002 after reset, `ETX_CFG` written only while idle (else `REF`), `ETX_STAT[1:0] = {RDY, BUSY}`, the `FDONE` set/clear law; and 6.12.1's `POS < IDL` in `P_TAIL` | `etx.sby:prove` | prove | abc pdr | unbounded | **proved** | 62 s |
| SCHED-ETX | `loom_core`'s ETX write strobes: at most one high, only with a valid slot in W (the caller's half of 6.12.2, assumed by the ETX harness) | `sched.sby:prove` | prove | abc pdr | unbounded | **proved** | 44 s |
| ERX-1 | against a second `loom_pins` with the block absent: `PIN_OUT`, `PIN_OE`, `OD_MASK`, `PIN_IN` (bits 15:13 read 0), `uio_out`, `uio_oe`, `uo_out` identical; `pin_in` identical except 15 and 22, which are `RRDY`, `REND` (SEMANTICS 6.13.11, 6.13.8; D-037, added 2026-12-05) | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-READ | the 6.13.4 read laws: `ERX_CTRL` = `{FOFF, 0, NOCD, OCT, REN}`, `ERX_STAT`'s eleven bits, `ERX_DATA` = head or 0, both 0 after reset; `ERX_CTRL` stores bits 4, 2:0; the `OVFL`, `ELOST` set/clear laws (set wins), `FALSC` set only from `Q_SFD` | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-2 | `RQN <= 4`; at most 3 data entries; never `RRDY` and `REND`; every push accepted (count `(FLUSH ? 0 : n - pop) + 1`, tail entry with the right `RQE`) or `OVFL` + `ROVF` / `ELOST` set; the head and its entry move only at a pop or a `FLUSH` | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-3 (a) | `RHLD` falls in `Q_HUNT` only after 16 consecutive cycles with no crossing | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-3 (b) | a lock (`Q_HUNT` to `Q_SFD`) only after >= 41 cycles since the hold-off with a crossing seen with `CR == 1` (one run a cycle, 6.13.5 rule 2); helper `RNG <=` that count (proved in `prove`) | `erx.sby:deep` | prove | abc pdr | unbounded | **proved** | within 55 min (stopped then, see below) |
| ERX-4 | in `Q_DATA` with no crossing, `RPH` leaves within 11 cycles (`OCT = 1`: 80 samples + 1) / 10 (`OCT = 0`: 18 samples + 1); `Q_E1` -> `Q_E2` -> `Q_HUNT` or `Q_OFF` on the next two edges | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-5 | `REV` never 3 (one decision a cycle); never a data and an end push at one edge | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-6 | a data push only in `Q_DATA` or `Q_E1` and never between an end push and the next SFD; the pushed words are those of 6.13.6 (the one-byte last word `{0, 8'h00, RSW[7:0]}`, the end word `EW` of the `Q_E2` cycle, bits 15:8 0 in 0.11) | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-7 | `RFRQ` changes only at a `Q_DATA` detector run with `FOFF == 0` (with `OCT = 1` only at a block end, by a multiple of 64 or to the saturation, `\|step\| <= 1792`, `<= 896` at a two-direction block end), else to 0 by a write that changes `OCT` or sets `FOFF` (winning); unchanged at a lock (0.11); `FOFF -> RFRQ == 0` | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-7 (`OCT = 0` step) | at an `OCT = 0` `Q_DATA` run, `\|step\| <= 1` | `erx.sby:deep` | prove | abc pdr | unbounded | **proved** | within 55 min (stopped then, see below) |
| ERX-8 | at most one detector run a cycle (`runA`, `runR`); a `Q_HUNT` run only with `CR == 1` and `\|vs\| <= 303`. The cell-end clauses are internal to 6.13.5a and covered by ERX-12 | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-9 | with `OCT = 1`: in `Q_HUNT` `RWLK != 0` only with `RNG >= 33`, `RADJ == 0` with `RNG > 9`; `RWLK` moves toward 0 by at most 8 an edge, becomes 0, or is written by the `r == NWALK - 1` run; a `Q_HUNT` edge with `RNG >= 9`, no chain start, write or lock leaves `RVOTE`, `RFRQ` | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-10 | every invariant of 6.13.11's list (the phases' `RPOS`, `RADJ`/`RMC`, `RVOTE` limits, `RWLK`, `RNG`, `RBK`, the record and block pairs, `RUP`/`RDN`; in every state the unused encodings never written, `RDO` in +-224), plus `RQT <= 16` (<= 15 in the hold-off) | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-10A | `OCT = 0` and `RPH` in `Q_SFD`, `Q_DATA` imply `RBK == 0` (W-191, finding F-8; in SEMANTICS 6.13.11 since W-196) | `erx.sby:prove` (0.11); `erx012.sby:prove` (0.12) | prove | abc pdr | unbounded | **proved** | 137 s; 134 s (whole `prove` task) |
| ERX-12 | from every state meeting ERX-10 and ERX-10A, one edge of `loom_erx` (no write, no reset) equals `erx_ref.v`, the literal `step(v)` chain written from 6.13.5's text, on all 22 registers 6.13.11 lists plus `RHLD`, `RQT`, `anyx` (`RMN`, `RMX` where listed); five cases | `erx12.sby:c0`..`c4` (0.11) | bmc from a free state | smtbmc yices | 2 (= proof) | **proved** (was F-8 before ERX-10A) | c0 39 s, c1 478 s, c2 103 s, c3 444 s, c4 28 s |
| ERX-12 (draft 0.12) | the same against the 0.12 reference (`-DERX_012`: the lock halving and the `Q_SFD` hit), run from `scripts/formal.sh` (W-196, 2026-12-06) | `erx12_d012.sby:c0`..`c4` | bmc from a free state | smtbmc yices | 2 (= proof) | **proved** | c0 20 s, c1 460 s, c2 89 s, c3 432 s, c4 17 s |
| ERX-13 (c), rest | `RDO` to 0 by a write that changes `OCT`, else unchanged except at a lock with `OCT = 1` or a two-direction `Q_DATA` block end; the update at most 28 in size | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-13 (a), (b) | the update value `floor((8 (tU - tD) - RDO + 8) / 16)`; the lock's load `16 * clamp(minmod(dl, dh))` | `erx.sby:deep` | prove | abc pdr | unbounded | **(b) proved** in `deep` (55 min); **(a) proved** in the first all-in-one `prove` run (3 min, 2026-12-04 23:36), open when `deep` was stopped at 55 min (pdr is not deterministic across assertion sets) |  |
| ERX-13 (a) (draft 0.12) | the `Q_DATA` update value, alone: every other assertion of the `prove` compile (each proved unbounded by `erx012.sby:prove`) assumed, ERX-13 (a) the one assertion left (`ERX_13A`, `chformal -assert2assume` of the rest; W-196, 2026-12-07) | `erx012.sby:a13` | prove | smtbmc yices (k-ind.) | 4 | **proved** (a copy with `+ 1` in the expected value fails induction: not vacuous); abc pdr on the same one output was open at 14 min | 1 to 2 s |
| ERX-14 | at a lock with `OCT = 1`, `RDO` a multiple of 16, `\|RDO\| <= 16 min(\|dl\|, \|dh\|)`, 0 or of the sign of both | `erx.sby:prove` | prove | abc pdr | unbounded | **proved** | 137 s |
| ERX-1..14 | bounded cross-check from reset, every assertion including `deep`'s | `erx.sby:bmc` | bmc | smtbmc yices | 40 | pass | 68 s |
| — | 5 cover points (hold-off counting and released, a hunt run, a chain start, a chain of 4) | `erx.sby:cover` | cover | smtbmc yices | 40 | 5/5 | 21 s |
| — | 2 cover points (a lock, a `Q_DATA` block end at `OCT = 1`, both sides) | `erx12.sby:cover` | cover | smtbmc yices | 2 | 2/2 | 33 s |
| ERX-15, ERX-16 | (draft 0.12) `RLEN <= 1519` and its change law, the end word's bit 8 = `LONG`; the halving `RFRQ - (RFRQ >>> 1)` at a lock with `OCT = 1`; with ERX-7's 0.12 wording and ERX-10's `RLEN` range | `erx012.sby:prove` | prove | abc pdr | unbounded | **proved** (W-196, from `scripts/formal.sh`) | 134 s |
| ERX-1..16 (0.12) | bounded cross-check from reset, `deep`'s assertions included | `erx012.sby:bmc` | bmc | smtbmc yices | 40 | pass | 58 s |
| — | the 5 cover points of `erx.sby:cover`, on 0.12 | `erx012.sby:cover` | cover | smtbmc yices | 40 | 5/5 | 13 s |
| — | the 2 cover points of `erx12.sby:cover`, on 0.12 | `erx12_d012.sby:cover` | cover | smtbmc yices | 2 | 2/2 | 19 s |
| SCHED-ERX | `loom_core`'s ERX strobes: at most one high, only with a valid slot in W, each after the X cycle of its CSRW / CSRR, the pop only for a CSRR of `ERX_DATA` that saw `RQN > 0` (the caller's half of 6.13.4) | `sched.sby:prove` | prove | abc pdr | unbounded | **proved** | 37 s |
| — | 10 cover points (start, load-edge accept, a refusal setting `REF`, the tail, a release, an underrun end, a pin write mid-frame, `PIN_OUT` back on the pad, a half-bit boundary at N = 3) and `tcover` (a frame of the case under test) | `etx.sby:cover`, `etx.sby:tcover` | cover | smtbmc yices | 40 / 8 | 9/9 (the two tail covers are one signal after `opt`), 1/1 | 39 s, 3 s |
| **TIMER-1** | `reached` is monotone: once true it stays true until TD changes | `timer.sby:xfail` | bmc | smtbmc yices | 16 | **FAILS, step 4, all four threads** — finding F-1 | 1 s |
| TIMER-1B | the only way `reached` falls with TD unchanged is `NOW - TD` going `0x7FFF -> 0x8000` | `timer.sby:prove` | prove | smtbmc yices (k-ind.) | 12 | **proved** | 2 s |
| TIMER-1C | `NOW` only ever advances by one | `timer.sby:prove` | prove | smtbmc yices (k-ind.) | 12 | **proved** | 2 s |
| TIMER-2 | a thread's `lat_fire` needs a tick at the closing edge or a TD write by its own slot; a host TD write alone never raises it (D-028, added 2026-09-22) | `timer.sby:prove` | prove | smtbmc yices (k-ind.) | 12 | **proved** | 1 s |
| — | 7 cover points (the four above, rule 1 fired, rule 2 fired, a host TD write on a quiet edge with no fire) | `timer.sby:cover` | cover | smtbmc yices | 16 | 7/7 | 1 s |
| SPI-1A | `byte_done` only pulses for a byte the pads completed and that is unreported | `spi.sby:prove` | prove | abc pdr | unbounded | **proved** | 10 s |
| SPI-1B | `rx_byte` is that byte, MSB first | `spi.sby:prove` | prove | abc pdr | unbounded | **proved** | 10 s |
| SPI-1C | a completed byte is reported before the next SCK rise and before `CS_n` is released; `CS_n` high voids a partial byte | `spi.sby:prove` | prove | abc pdr | unbounded | **proved** | 10 s |
| SPI-1 | bounded cross-check (one full byte plus margin) | `spi.sby:bmc` | bmc | smtbmc yices | 70 | pass | 19 s |
| SPI-1 | same, without "the chip is not reset mid-transaction" | `spi.sby:xfail` | bmc | smtbmc yices | 80 | **FAILS, steps 63-76** — finding F-3 | 16 s |
| — | 5 cover points, including two bytes in one transaction | `spi.sby:cover` | cover | smtbmc yices | 140 | 5/5 | 65 s |
| **ISO-1** | two traces that agree on thread 0's inputs keep thread 0's whole architectural state identical, whatever the other three threads run (two-copy miter, no host debug traffic); since F-7 the state includes `MEM` and the held access, and thread 0's stores are compared | `iso.sby:prove` | prove | abc pdr | unbounded | **proved** | 1 953 s; 5 496 s on 2026-11-08 with the serializer (120 assertions, D-036) |
| ISO-1 | the same for threads 1, 2 and 3 (`-DISO_T=<n>` on the `read_slang` lines) | `iso.sby:prove` | prove | abc pdr | unbounded | **proved** | 2 125 / 2 117 / 3 456 s; with the serializer 8 086 / 6 544 / 7 001 s |
| ISO-1 (D-037) | the same with each copy's `loom_erx` (wired as in `loom_top`), 6.13.8's precondition (no other thread reads or writes `ERX_*`) and the receiver's views and state compared: 125 assertions | `iso.sby:prove`, threads 0..3 | prove | abc pdr (+ smtbmc boolector k-ind. 12) | unbounded | **does not close as one run** (W-191, 2026-12-05: 3 h limit, 33-34/125 outputs; Hazel 2342041: 41,400 s, 34/125 within ~5 h and no more). k-induction fails induction on the core's state. Superseded by the split proof below; `formal.sh` no longer runs it | 10 803 s each (limit) |
| **ISO-1 (D-037)** | the receiver-in assertions above (125; 126 since `iso.sby` also compares RLEN), proved in two parts (W-206, 2026-12-08; argument under "ISO-1 with the receiver: the split proof"): the 109 that are not about the receiver plus RX-IN (3, the receivers' inputs agree) on the miter with the receivers cut at their ports (`-DISO_ERX_SHARED`), 112 assertions | `iso_erx.sby:prove_t0` .. `prove_t3` | prove | abc pdr | unbounded | **proved**, all four threads, 112/112 outputs each, in three runs | 3 346 / 3 542 / 3 386 / 3 167 s; re-run from commit 47bd8c6: 2 530 / 2 657 / 2 340 / 3 559 s; with the shared `iso_erx_checks.vh` (W-209 fixes, commit 5b9b0f1): 2 524 / 2 469 / 2 645 / 2 475 s (four at once each time, timeout 6 h) |
| **ISO-1 (D-037)** | and the 17 receiver assertions (`ISO_ERX_STATE`: the 16 of D-037 and RLEN) on two `loom_erx` under RX-IN, assumed in its previous-step form | `iso_erx.sby:lemma` | prove | smtbmc yices | k-induction 5 | **proved** | 14 s (depth 4 with RX-IN on the same step: 14-39 s) |
| — | 14 cover points of `iso.sby:cover` on the cut miter, thread 0 | `iso_erx.sby:cover` | cover | smtbmc yices | 20 | 14/14 (last at step 13) | 49 s |
| ISO-1 (D-037) | negative control: `prove_t0`'s miter without 6.13.8's precondition (`-DISO_ERX_NOPRE`) | `iso_erx.sby:nopre` | bmc | smtbmc yices | 16 | **FAILS, step 5**, `rxin_we`, as required | 8 s |
| ISO-1 (D-037) | negative control: `prove_t0`'s miter, copy B's receiver outputs never tied to A's (`-DISO_ERX_NEVER_SHARED`) | `iso_erx.sby:never` | bmc | smtbmc yices | 14 | **FAILS, step 8**, `rxin_we`, as required | 17 s |
| ISO-1 (D-037) | negative controls: the lemma with receiver B's `w_ctrl_we` / `sync_in` / `w_val` outside RX-IN | `iso_erx.sby:lbreak` / `lsync` / `lwval` | bmc | smtbmc yices | 8 | **FAIL, step 2**, `erx_s_ph` / `erx_s_ph` / `erx_v_cs`, as required | 2 s each |
| ISO-1 (D-037) | diagnostic: `prove_t0`'s miter by k-induction | (scratch, not kept) | prove | smtbmc boolector | 12 | basecase pass, induction fails at `iso_miter.v` lines 523 (`s_pp`) and 526 (`s_steps`), the core's state, as before D-037 | 1 588 s |
| ISO-1 (D-037) | bounded cross-check with the receiver | `iso.sby:bmc` | bmc | btor btormc | 24 (thread 0); 19 (thread 1) and 20 (thread 2) when their 1 h limit stopped them, 14 (thread 3, stopped at the session's end) | pass | 2 198 s; 3 604 s, 3 602 s (limit) |
| ISO-1 | same, bounded cross-check | `iso.sby:bmc` | bmc | btor btormc | 24 | pass | 2 201 s; 2 188 s with the serializer |
| ISO-1 | same, with the host's whole debug traffic identical in the two traces | `iso.sby:dbg` | bmc | btor btormc | 16 | **FAILS, step 5** — finding F-4 | 23 s |
| ISO-1 | same, with only the debug transactions addressed to thread 0 identical (the L4 wording taken literally) | `iso.sby:xfail` | bmc | btor btormc | 16 | **FAILS, step 5** — finding F-4 | 20 s |
| — | 11 cover points: the other thread's PCs parted, it decodes a different word in the two copies, thread 0 advances / stalls / blocks on SFLAGS / fires a WAITS / commits a pin write / applies a deadline-latched write with the other thread diverged, both pipes full, and (F-7) thread 0 stores and loads with the other thread diverged; the same 11 for threads 1 to 3 | `iso.sby:cover` | cover | smtbmc yices | 20 | 11/11; 13/13 with the serializer (12: thread T starts a frame, 13: it reads `ETX_STAT` mid-frame, the other thread diverged); 14/14 with the receiver (14: thread 0's `ERX_CTRL` write enabling it commits, the other thread diverged) | 73 s; 103 s; 128 s |
| WAIT-1A | a `WAITD` is `done` exactly when `reached(NOW, TD')`; a re-issue leaves `TD` where the first issue put it; a wait-class slot that stalls leaves `PC` alone | `wait.sby:prove` | prove | abc pdr (k-induction at 12 also closes it) | unbounded | **proved** | 11 s |
| **WAIT-1** | a timed wait retires within `TD - NOW + 2` of the thread's slots, all four threads, at the reset tick period (`TICK_INT = 1`, `TICK_FRAC = 0`), for deadlines up to 8 ticks away | `wait.sby:bmc` | bmc | btor btormc | 40 | pass | 163 s |
| WAIT-1 | the same bound with the tick period free | `wait.sby:xfail` | bmc | btor btormc | 40 | **FAILS, step 17, thread 1** — finding F-5 | 23 s |
| — | 15 cover points (per thread: a wait pending, a wait that re-issues, a wait that retires; plus a `WAITD` that stalls, one that fires, a stall with `WAIT_ACTIVE` already set) | `wait.sby:cover` | cover | smtbmc yices | 32 | 15/15 | 32 s |
| DBG-FP | the next value of the 16 `h_dbg_rdata` flops does not depend on this cycle's imem `A_DOUT`, in every state of the whole chip (the false path of `src/loom.sdc`) | `dbgfp.sby:comb` | prove | smtbmc yices (k-ind.) | 1 | **proved** | 9 s |
| DBG-FP | the same in every state reachable from reset | `dbgfp.sby:prove` | prove | abc pdr | unbounded | **proved** | 12 s |
| — | a debug read of r0..r7 completes while the two `A_DOUT` values differ | `dbgfp.sby:cover` | cover | smtbmc yices | 1 | 1/1 | 8 s |
| DBG-FP | negative controls: `dbg_rd_done`'s `~vd` term made 1 (`novd`); `rf_ra_addr = d_f_ra` always (`noreg`) | `dbgfp.sby:novd` / `noreg` | prove | smtbmc yices (k-ind.) | 1 | **FAIL, basecase**, `dbgfp_same`, as required | 7 s / 6 s |
| DBG-FP | the same controls from reset | `dbgfp.sby:novd_pdr` / `noreg_pdr` | prove | abc pdr | unbounded | **FAIL**, steps 305 / 142, `dbgfp_same`, as required (the step can move between runs; EXPECT_AT matches only the assertion) | 196 s / 202 s |

`spi.sby:prove` is proved by `abc pdr`; k-induction at depth 20 does not close
it (the byte counter needs a deeper invariant than 20 cycles), which is why the
group lists two engines and takes the first conclusive answer.

**ISO-1 is proved, unbounded**, by `abc pdr`, for each of the four threads (with the receiver of D-037 since W-206, 2026-12-08, as a split proof, `iso_erx.sby`, 39 to 59 minutes a thread with four at once; see "ISO-1 with the receiver: the split proof"). Up to D-036:
since D-036 (2026-11-08) 120 assertions, the 21 new ones the serializer's views and state, with each copy carrying its own `loom_etx`; 1.5 to 2.3 h per thread, run four at once beside the rest of the set on a loaded laptop (upper bounds). Before that:
99 assertions since F-7 (89 before, 35 minutes for thread 0) over a design
of two `loom_core`s and two `loom_pins`, thread 0 in 33 min. The two
assertions `pdr` closes last are the OUTQ head and next-entry comparisons,
which F-7 did not touch; the ten it added close well before them. k-induction at depth
12 does not close it (`smtbmc boolector` passes the base case and fails the
induction step on six assertions, the register-file write port among them),
which is why the group lists two engines and takes the first conclusive
answer, as `spi` does. `iso:bmc` at depth 24 is the bounded cross-check and
is the only ISO-1 run cheap enough to keep in a nightly if `prove` ever
stops closing.

**WAIT-1 is bounded too**, and its L4 wording is wrong in the unit: see
finding F-5. `wait.sby:bmc` holds to depth 40 with the tick period at its
reset value; `wait.sby:xfail` reproduces the counterexample with the period
free. Nothing in the L4 list is now unattempted.

## Findings

Five findings. Four are properties of the L4 list that do not hold as worded;
the other is a condition SPI-1 needs that the L4 wording does not mention.
None has been weakened: each is kept in the harness exactly as
`docs/VERIFICATION.md` words it, under a task that carries `expect fail`, so
the counterexample is reproduced on every run and the harness turns red if the
behaviour ever changes silently.
F-8 (2026-12-05) is different: a gap in SEMANTICS 6.13.11's ERX-10, closed
by a proved invariant (ERX-10A) that ERX-12 then assumes; it has no
`expect fail` task.

### F-1 `TIMER-1` is false: `reached` is not monotone across the half-range wrap

`timer.sby:xfail`, `props/loom_timer_props.v` line 55, all four threads, BMC
step 4.

`SEMANTICS` 4 defines `reached(a, b) = ((a - b) mod 2^16) < 2^15`. With `TD`
fixed, `NOW - TD` grows by one per tick, so `reached` is true exactly while
`NOW - TD` is in `0 .. 0x7FFF` and goes false on the tick that takes it to
`0x8000`. "Once true it stays true until TD changes" can therefore only hold
for a window of 2^15 ticks.

Counterexample (thread 2; the other three are identical):

| cycle | what happens | `NOW` | `TD` | `NOW-TD` | `reached` |
|---|---|---|---|---|---|
| edge 0 | `rst_n` low: reset, `TICK_INT = 1` so one tick per clock | 0 | 0 | 0 | true |
| 1 | a slot commits a TD write for thread 2 (`cm_sel=4'b0100`, `cm_td_we=1`, `cm_td=0x8002`): a `SETD`, a `CSRW TD` or a first-issue `WAITD`. A tick fires at the same edge | 0 -> 1 | 0 -> 0x8002 | | |
| 2 | nothing writes thread 2's TD; a tick fires at edge 2 | 1 -> 2 | 0x8002 | 0x7FFF | **true** |
| 3 | — | 2 | 0x8002 | 0x8000 | **false** |

`TD` did not change between cycle 2 and cycle 3.

TIMER-1B (proved) says this is the *only* way it can happen, and TIMER-1C
(proved) says `NOW` never jumps, so the window is exactly 2^15 ticks wide.

The RTL computes `reached` exactly as SEMANTICS 4 defines it, so this reads as
a wording bug in `docs/VERIFICATION.md` rather than an RTL bug. The property
that is true is TIMER-1B, or TIMER-1 with an explicit "within 2^15 ticks of
the TD write" hypothesis. The firmware consequence is worth a line in
SEMANTICS 6.4: a deadline more than 2^15 ticks in the past reads as *not*
reached again, so `WAITD` against a very stale `TD` blocks instead of
completing at once.

### F-2 `PIN-1` was false: enabling open drain did not stop a pin already driving high

**Fixed 2026-09-19 in D-023 (BUGS 5), by option 1 below.** The three
assertions are now part of `pins:prove` and hold; what follows is the
record of the finding, because a property that was once false and is now
proved is worth more than one that was always proved.

SEMANTICS 6.3 makes every *pin write* open-drain-safe ("i in 0..7 with
`OD_MASK[i] == 1`: `PIN_OUT[i] <= 0; PIN_OE[i] <= ~b`"), and PIN-2 (proved)
confirms `loom_pins` implements the masking and the priority faithfully. But
nothing clears `PIN_OUT[i]` when `OD_MASK[i]` is *set*, and `OEP pin, v`
writes `PIN_OE[i]` with no open-drain qualification. So a `PIN_OUT[i] = 1`
set before the pin became open drain survives, and the pad drives high.

Shortest counterexample, firmware only, one edge:

| cycle | port activity | `OD_MASK[7]` | `PIN_OUT[7]` | `PIN_OE[7]` |
|---|---|---|---|---|
| 0 | `rst_n` low: reset | 0 | 0 | 0 |
| 1 | a slot in W commits `CSRW OD_MASK` (`cw_valid=1, cw_od_we=1, cw_od=8'h80`) while the same thread's staged `SETP pin7, 1, D` fires at that edge (`lw_out_mask[7]=1, lw_out_data[7]=1, lw_oe_mask[7]=1, lw_oe_data[7]=1`) | 0 | 0 | 0 |
| 2 | — | **1** | **1** | **1** |

The solver picks the one-edge race because it is shortest. The same bug over
three ordinary slots needs no simultaneity: `SETP pin7, 1` while `OD_MASK[7]`
is 0, then `CSRW OD_MASK, 0x80`, then `OEP pin7, 1`. PIN-1R failing is exactly
that: `OD_MASK[i] & PIN_OUT[i]` is reachable. The host path
(`CTRL.PIN_OUT` then `CTRL.OD_MASK`) does it too, which is the counterexample
sby produced before PIN-1CORE was added to separate the two.

Three ways out were on the table; the director took the first (D-023):

1. **taken:** gate the pads. `loom_pins` now drives
   `uio_out = pin_out[7:0] & ~od_mask` and
   `uio_oe = pin_oe & ~(od_mask & pin_out[7:0])`, so an open-drain pin pulls
   low or lets go and never drives high, whatever order the registers were
   written in; SEMANTICS 3 states the rule and the golden model applies it in
   the same place. Sixteen gates on a non-critical path, and the register
   views still read back what was written;
2. have a write to `OD_MASK` clear `PIN_OUT` on the bits it turns on (a change
   to SEMANTICS 6.6 for `CSRW OD_MASK` and to the CTRL space for the host).
   Rejected: a later `CSRW PIN_OUT` can set the bit again, so the guarantee
   would depend on the order after all;
3. keep the silicon and correct `docs/VERIFICATION.md` L4 to the property that
   was true. Rejected: the chip exists to bit-bang shared buses, where a pin
   that drives high against another device's low is an electrical fault, not a
   firmware inconvenience.

### F-3 a reset while SCK is high inserts a phantom SCK edge, shifting the byte framing

`spi.sby:xfail`, four assertions, from BMC step 63.

SPI-1 holds — SPI-1A, SPI-1B and SPI-1C are proved unbounded — *given* that
the chip is not reset in the middle of a transaction. Drop that one assumption
and the property fails.

`loom_spi_host` detects SCK edges on the synchronised level:
`sck_rise = sck_s & ~sck_q`, and both the `loom_sync` stages and `sck_q` reset
to 0. If SCK is high while `rst_n` is low, the synchroniser holds 0; when reset
is released the high level walks through the two stages and `sck_rise` fires
two clocks later although no edge happened at the pad. If `CS_n` is already low
(the transaction is in progress) the phantom edge is counted as a bit, so the
byte boundary is one bit early for the rest of that `CS_n` low period:
`byte_done` pulses after seven real rising edges, with `rx_byte` holding a
shifted byte. `CS_n` going high resets the counter and the next transaction is
clean.

Counterexample (`CS_n` low throughout):

| cycle | `rst_n` | `SCK` pad | what happens |
|---|---|---|---|
| 0-3 | 0 | 0 | reset held; the SCK synchroniser is 0 |
| 4-5 | 1 | 1 | a normal SCK high phase |
| 6 | **0** | 1 | a reset pulse while SCK is high: both `loom_sync` stages and `sck_q` are forced to 0 |
| 7 | 1 | 1 | reset released, SCK still high at the pad |
| 9 | 1 | 1 | `sck_s` reaches 1 with `sck_q` still 0: **`sck_rise` fires with no pad edge**, `bit_cnt` counts a bit that was never shifted in |
| 12, 20, ... 60 | 1 | rises | the seven remaining real edges of the byte |
| 63 | | | `byte_done` with only seven MOSI bits taken from the pads |

The same mechanism fires if `CS_n` is asserted with SCK already high, which is
a CPOL=0 violation and is ruled out by the `docs/HOST_PROTOCOL.md`
"Electrical" assumptions.

For the director: the host is not expected to reset the chip mid-transaction,
so this may be filed as a documented limitation. If it is worth closing, the
cheap fix is to hold the edge detector off until the synchroniser has settled
after reset — for instance by resetting `sck_q` to 1 instead of 0, which makes
the first post-reset comparison see no edge whatever the pad level, or by
ignoring SCK edges until `cs_active` has been high for two clocks. Either way
`docs/HOST_PROTOCOL.md` should state whether "one transaction per `CS_n` low
period" also means "no reset inside one".

### F-4 `ISO-1` is false while the host's debug port is in use: the port, the register-file write port and the staged-write port are shared

`iso.sby:dbg` and `iso.sby:xfail`, `iso_miter.v` line 417
(`rf_we_oh[t]`), BMC step 5, btor btormc.

ISO-1 says thread `t`'s state sequence is identical "for any two traces that
agree on thread `t`'s inputs (its pins, its FIFOs, SFLAGS it waits on)". That
list is missing the host's debug traffic, and adding it is not enough: the
debug port is one resource for all four threads and its *timing* depends on
what the other three are doing.

- `iso:bmc` and `iso:prove`, with no debug transaction in either trace,
  **pass**; `iso:prove` closes it unbounded with `abc pdr`.
- `iso:xfail`, with only the transactions addressed to `t` held identical,
  fails at step 5.
- `iso:dbg`, with the host's *whole* debug traffic held identical — same
  commands, same cycles, both traces — **still fails at step 5**, on the same
  assertion. So it is not which transactions the host issues; it is the port.

Three mechanisms were found, in this order:

1. **The register-file write port** (the one that survives). `loom_core`
   defers a debug write of `r0..r7` while any thread's slot is writing a
   register: `dbg_rf_wr_go` carries `& ~(w_valid & w_reg_we)` and
   `dbg_wr_done` carries the same term, so no `h_dbg_ack` is raised and the
   host's word retries next clock. Whether a slot is writing a register in
   that cycle is another thread's business, so `rf_we_oh[t]` — thread `t`'s
   register write — lands at a different edge in the two traces.
   `docs/HOST_PROTOCOL.md`, "Transaction format", already says so: "a DEBUG
   write of `r0..r7` may wait up to three more clocks for the register-file
   write port (the thread is halted, so it cannot tell)", and SEMANTICS 7
   gives the reason: "the register file ports are borrowed during that
   thread's bubble slots".
2. **The debug handshake.** `dbg_wr_done` and `dbg_rd_done` both carry
   `& ~h_dbg_ack`, and a debug *read* of `r0..r7` is additionally held off
   while `vd` is high. Both make the ack for one thread's transaction land at
   a cycle that depends on the other threads, and the next transaction — to
   `t` — is gated by that ack. The miter's first counterexample was this one,
   at step 2, with two host commands in consecutive core clocks. The SPI bit
   layer cannot produce that (HOST_PROTOCOL's electrical rules put at least
   eight clocks between SCK edges), so the harness now assumes a well-formed
   host: no new debug transaction in the cycle in which the previous one is
   acknowledged.
3. **Debug register 0x25 is a pin-writing register.** It is
   `{LAT_VALID, LAT_VAL, LAT_PIN}` (SEMANTICS 6.10), so a host write of it
   *stages a pin write* for the target thread, and the staged-write port
   `lw_*` is the OR of all four threads' staged writes. A host write of 0x25
   to a thread other than `t` therefore reaches the pins, at an edge given by
   that thread's `lat_fire`, which diverges with the thread. This was the
   counterexample at step 4 on `lw_out_mask`. It is not a bug either: it is
   the host writing shared state on another thread's behalf, the same
   category as `CSRW PIN_OUT`, and unlike the other shared-state host writes
   it cannot be handled by holding the command equal in the two traces
   because the *edge* is the target thread's. The harness excludes it, with
   the reasoning in `props/loom_iso_props.v`.

**For the director.** None of this is an RTL bug, and (1) is a deliberate
area trade: a second register-file write port to make a debug write
cycle-transparent would cost far more than the three clocks it saves, and the
thread is halted while it happens, so no program can observe it. The change
the finding asks for is to `docs/VERIFICATION.md`'s wording of ISO-1: thread
`t`'s inputs are its pins, its FIFOs, the SFLAGS it waits on **and the host's
debug traffic**, and even then the claim is about thread `t`'s state as a
*sequence of committed values*, not about the exact edge at which a host
debug write lands. The property that is true, and proved unbounded, is
ISO-1 with a quiet debug port.

### F-5 `WAIT-1`'s bound counts the deadline distance in ticks and the budget in slots

`wait.sby:xfail`, `props/loom_wait_props.v` line 183, thread 1, BMC step 17.

L4 says "a timed wait terminates within `TD-NOW+2` slots". `TD - NOW` is a
number of **ticks** (SEMANTICS 4: `NOW` counts ticks, one every
`TICK_INT + TICK_FRAC/256` clocks), and a slot is **4 clocks** (SEMANTICS 2).
The two are the same unit only while a tick is at most one slot, that is
`TICK_INT <= 4` — which the reset period, `TICK_INT = 1`, satisfies
(SEMANTICS 5). Set a longer period and the bound is wrong by the ratio.

Counterexample (`wait.sby:xfail`, thread 1; `TICK_INT` reaches 0x2000 through
an ordinary debug write of 0x10 while the thread is halted, and a `CSRW
TICK_INT` would do the same):

| slot | what happens | `TICK_INT[1]` | `TD - NOW` at the first issue | `slots` | bound |
|---|---|---|---|---|---|
| step 2 | the host sets `TICK_INT[1] = 0x2000`: one tick per 8192 clocks, i.e. per 2048 slots | 0x2000 | | | |
| step 5 | thread 1's `WAITD` first-issues one tick short of its deadline and stalls | 0x2000 | 1 | 1 | 3 |
| step 9 | thread 1's next slot: no tick yet, it re-issues | | | 2 | 3 |
| step 13 | and again | | | 3 | 3 |
| step 17 | and again: **`slots` is 4 against a bound of 3** | | | 4 | 3 |

`NOW` does not tick until 8192 clocks after the write, so the wait cannot
retire for another 2044 slots.

`wait.sby:bmc` is the same property with the tick period held at its reset
value, and it passes to depth 40 for all four threads. So the statement that
is true is one of:

- **in ticks:** a timed wait retires within `TD - NOW` ticks plus at most one
  more slot (the wait completes in the first X cycle at or after
  `reached(NOW, TD)` becomes true, SEMANTICS 2's slot-grid paragraph); or
- **in slots, with the period fixed:** within `TD - NOW + 2` slots while
  `TICK_INT <= 4`, and at the reset period `TICK_INT = 1` the wait is much
  earlier than that, retiring within `ceil((TD - NOW) / 4) + 1` slots because
  `NOW` advances four times per slot.

Neither is an RTL bug: WAIT-1A (`wait.sby:prove`) shows the completion rule
is exactly SEMANTICS 6.4's, and TIMER-1C (proved) shows `NOW` never jumps.
This is a wording correction to `docs/VERIFICATION.md`, like F-1.

### F-6 the properties went stale when slice B added a slot that decodes nothing

Not a design finding, and recorded because it is the failure mode to watch for
whenever the pipeline gains a new kind of slot. ISA-2A/2C (generated) and
WAIT-1A (hand-written) took `!bad_op` to mean "an instruction is in X".
Slice B's LD/ST completion slot (SEMANTICS 6.11) carries the *data* word
through D and X and decodes none of it; the RTL gates every decode effect
with `dec_ok = xins & ~bad_op`, and `bad_op` is itself qualified by `xins`,
so it reads 0 there. A data word that happened to look like a reserved word
or a `WAITD` therefore satisfied each property's antecedent in a slot that
executes no instruction, and the CI run on 54ebaa1 (35871222710) failed both
at depth 4 and 5. ISA-2A/2C now exclude `w_mem_done` (the completion slot in
W; `formal/gen_isa_props.py`) with a new cover showing the exclusion is
reachable, and WAIT-1A uses `dec_ok`. The co-simulation had covered LD/ST all
along and found no divergence: the design was right and the proofs were the
thing that had not been told.

### F-7 ISO-1 did not compare slice B's state or a thread's stores

Found on 2026-09-23 while connecting the miter to D-031's new port, not by a
failing run, and recorded for the reason F-6 is: the pipeline gained state
and one harness was not told. The miter and its view were written on
2026-09-22 (8c487cc), before slice B's RTL (b32c152), and were not revisited
when it landed. The view named no `MEM_PEND`, `MEM_LD` or `MEM_RD` (SEMANTICS
5 since 6.11) and none of the held access (address, store word, write bit),
and the miter left the core's new store port (`imem_we`, `imem_wdata`)
unconnected, which slang reported in four warnings on every run. ISO-1
stayed green on the slice B RTL but no longer covered thread `t`'s whole
state: a bug that let another thread disturb `t`'s held store address or
store word would have passed, because the store lands in a memory the miter
models as an input and nothing compared it.

The view now compares `MEM` and the held access (all reset, so unguarded)
and thread `t`'s use of the memory port in its own F cycle: enable, write,
address and store word, masked outside that cycle. The cover task gains
two points, `t` storing and `t` loading while another thread has diverged,
and the warnings are gone. Result: 99 assertions (89 before), proved
unbounded by `abc pdr` for each of the four threads, thread 0 in 33 min;
the depth-24 cross-check and all 11 cover points pass. `iso.sby:prove`'s
timeout is now 3 hours (it was 1). What slice B changes about the claim
itself is under "What is outside the miter" below.

### F-8 ERX-10 does not exclude a stale block in `Q_SFD` / `Q_DATA` at `OCT = 0`, and the RTL's block end is not gated by `OCT`

Found on 2026-12-05 (W-191) by the first ERX-12 run, in 9 s. SEMANTICS
6.13.11 states ERX-12 for "every state meeting the invariants of ERX-10",
and ERX-10's list says nothing about `RBK`, `RMN`, `RMX` with `OCT = 0`.
In `loom_erx.v` (draft 0.11) `bend` and `hit` read `RBK`, `RMN`, `RMX`
whatever `OCT` is, so from a state with `OCT = 0`, `RPH = Q_SFD`, `RBK =
7`, `RMX = 7` and a mid crossing the RTL took a block-end hit (`RADJ <=
+1`, `RVOTE <= 0`) where 6.13.5's proportional detector (`OCT = 0` has no
block detector) votes `RADJ <= -1`. The state is not reachable: with `OCT
= 0` no run writes `RBK`, the lock and the SFD match clear it, and an
`ERX_CTRL` write that changes `OCT` in `Q_SFD` restarts the hunt and in
`Q_DATA` ends the frame. So no CSR or pin differs, but ERX-12 is false
over ERX-10's states as worded. Recorded rather than weakened: the
invariant it needs is proved as **ERX-10A** (`OCT = 0` and `RPH` in
`Q_SFD`, `Q_DATA` imply `RBK == 0`, `erx.sby:prove`) and ERX-12 assumes
ERX-10 plus ERX-10A. For the text: add ERX-10A to ERX-10's list (or gate
`bend` by `OCT` in the RTL, which is a one-gate change). The 0.12 RTL
should be re-run against it (`erx12.sby`).

Resolved 2026-12-06 (W-196, director's ruling): no RTL change; ERX-10A
is a stated invariant in SEMANTICS 6.13.11 next to ERX-10, and ERX-12 is
stated over states meeting both. Draft 0.12 gates the hit by `OCT` but
not `bend`. On the 0.12 RTL ERX-10A is proved by `erx012.sby:prove` and
assumed by `erx12_d012.sby` (results in the table).

## ETX: the Ethernet serializer (D-036, SEMANTICS 6.12.10)

Added 2026-11-08 (W-120) for `src/loom_etx.v` at 2ef9be2. The properties
are written from SEMANTICS 6.12 over what 6.12.1 calls observable: the pads
`uo_out[1:0]`, `ETX_CFG` (`cfg_rd`), `ETX_STAT` (`stat_rd`), `pin_in(13)`
and `pin_in(14)`, and `PIN_OUT[9:8]`.

- **Harness.** `etx_top.v` (`loom_etx_fv`) wires `loom_etx` beside
  `loom_pins` as `loom_top` does, plus a second `loom_pins` (`u_ref`) on the
  same inputs with the block's four outputs held at 0, the reference for
  ETX-5. The ETX write port, the three pin write ports and the pads are free.
  The one assumption is 6.12.2's "at most one ETX write commits at any
  edge", which SCHED-ETX proves of `loom_core`. `props/loom_etx_props.v`,
  bound into `loom_etx`, holds ETX-3, ETX-4 and ETX-READ.
- **Internal registers, and why.** No read tells `P_TAIL` from the bit
  phases, the first half of a bit from the second, or where a word went, so:
  ETX-1 and ETX-2(c) read `EPH` (`busy_r`, `eph`) for "in `P_TAIL`"; ETX-2
  ties its own half-bit counter to `HB` and `DIV` (the induction needs it);
  ETX-4 reads `HOLD`, `HV`, `HL`, `H1`, `SH` (`sh` and `txb`), `SL`, `S1`
  to say the word was stored; ETX-3 counts from the RTL's own `start` /
  `accept` (the one place 6.12.4's decision is made; a refused write does
  not restart the count, the stronger reading) and its strengthening reads
  `EPH`, `DIV`, `HB`, `POS`, `SL`, `S1`, `HV`, `HL`, `H1`. Three helper
  invariants from the text sit with ETX-READ: `POS < IDL` in `P_TAIL`
  (6.12.1), nothing held while idle or in the tail, no pending last word
  while idle (6.12.5, "enter the tail", "release").
- **ETX-3 as sixteen tasks.** The bound is a bounded response, made a
  safety property by a 13-bit counter. Plain `abc pdr` proved every other
  ETX assertion in about a minute and left ETX-3 open after 15 minutes. The
  `term` group adds the remaining time to the release, computed from the
  6.12.1 state by 6.12.5: T1, it falls by exactly one every busy cycle
  without a start or accept and is 1 before the release; T2, count +
  remaining <= bound; T3, the shape facts it needs. That closes by
  k-induction in seconds once N is a constant, and not at all with N free
  (the products `N * x`; boolector, bitwuzla, suprove and pdr were tried).
  So `t<h>` checks every frame sent with `HALFN = h`; nothing is assumed
  about the other frames, so `t0` .. `t15` together cover all of them.
  The `term` tasks free the CRC, `SH`, `HOLD` and `TXB` every cycle
  (`cutpoint`), an over-approximation: 6.12.5 decides timing from none of
  them. `tcover` shows the guarded case is reachable.

## ERX: the Ethernet receiver (D-037, SEMANTICS 6.13.11)

Added 2026-12-05 (W-191) for `src/loom_erx.v` on `erx` at 7ed18ba (draft
0.11). The properties are written from the text of 6.13.11, with 6.13.3 to
6.13.6 for the words it uses, over what 6.13.4 calls observable
(`ERX_CTRL` = `ctrl_rd`, `ERX_STAT` = `stat_rd`, `ERX_DATA` = `data_rd`,
`pin_in(15/22)` = `rrdy`, `rend`), with the 6.13.3 state where a claim is
about it.

- **Harness.** `erx_top.v` (`loom_erx_fv`) wires `loom_erx` beside
  `loom_pins` as `loom_top` does (raw pads `pad_in[12, 11, 10, 8]`, the
  synchroniser's `PIN_IN[12:8]`, `rrdy` / `rend` into `pin_in(15/22)`),
  plus a second `loom_pins` with the block absent, the reference for
  ERX-1. The ERX write port, the pin write ports and the pads are free;
  the one assumption is 6.13.4's "at most one ERX write or one ERX pop
  commits at any edge", which SCHED-ERX proves of `loom_core` (with: the
  strobes only with a valid W slot, a CSRW of that CSR in the X cycle
  before, and the pop only for a CSRR of `ERX_DATA` that saw `RQN > 0`).
  `props/loom_erx_props.v`, bound into `loom_erx`, holds ERX-2 to ERX-10,
  ERX-13, ERX-14 and ERX-READ.
- **The falling-edge flops.** Yosys refuses a clock used on both edges
  outside `multiclock on`, so the `.sby` files set `FA`'s clock polarity
  to rising (`setparam`), which is 6.13.11's own reading of the default
  single-clock mode ("`FAi` behaves as one more rising stage"); no proof
  covers the half-cycle path (W-141 N-4). `iso.sby` does the same.
- **Step-1 events.** A lock, a detector run, a block end, a chain start
  and `vs` happen inside one cycle and no register records them, so the
  properties that speak of them read the RTL's wires (`lockA`, `runA`,
  `runR`, `recA`, `r_wlk`, `chain`, `s_data`, `bend`, `vsA`, `anyx`), as
  ETX-3 read `start` and `accept`. The values they check come from the
  registers before and after the edge.
- **`rcrc` is freed** every cycle (`cutpoint`): only `RCRCB` reads it and
  no property reads its value, so this over-approximates soundly.
- **`prove` and `deep`.** One `abc pdr` run of every assertion proved all
  but three in about 3 minutes and was still open on those after 17
  (ERX-3 (b), ERX-7's `OCT = 0` step, ERX-13 (b): each needs a lock or
  `Q_DATA`, 60 to 300 cycles from reset). They, with ERX-13 (a), which
  `pdr` proved in that run but not in the next, are compiled only with
  `ERX_DEEP` (task `deep`); `prove` closes the other 83 in about 2
  minutes. On 2026-12-05 `deep` (all 87, beside three ISO-1 runs) proved
  86 within 55 minutes and was stopped there with ERX-13 (a) open, so
  every ERX assertion has an unbounded proof, ERX-13 (a)'s from the
  first run. `bmc` checks every assertion, `deep`'s included, from reset
  to depth 40, which reaches no lock: it is a harness check, not a bound
  on the deep ones.
- **ERX-12** is `erx12.sby`: `erx_ref.v` is the literal `step(v)` chain,
  written from 6.13.5's text (parts (b), (c), (d); no CSR write, no
  FIFO), never from `loom_erx.v` or 6.13.5a. `erx_cf.v` starts
  `loom_erx` from a free state meeting ERX-10 and ERX-10A (both proved
  in `erx`), applies one edge with free samples and compares every
  register 6.13.11 lists. Two steps are the whole claim, so the depth-2
  `bmc` is a proof; it is split in five cases by `OCT` and phase to keep
  each SAT call small (the unsplit run had not finished in 5 minutes).
  Its first run found F-8.
- **Draft 0.12.** ERX-7's halving, ERX-10's `RLEN`, ERX-15, ERX-16 and
  the end word's `LONG` are written under `ifdef ERX_012` and run by
  `erx012.sby`, which does not elaborate on 0.11. Since W-196
  (2026-12-06, 0.12 RTL merged at 78b33f9) `scripts/formal.sh` runs
  `erx012.sby` (prove, bmc, cover, and `deep` as in `erx.sby`) and
  `erx12_d012.sby` (`erx12.sby` with `-DERX_012`, which switches the
  reference to 0.12's halving and `Q_SFD` hit); `erx.sby` and
  `erx12.sby` are the 0.11 record. All passed from `formal.sh`, times
  in the table and under Results. `erx012:deep` on 0.12 (W-196, from `formal.sh`, beside other agents' runs): 90 of 91 assertion outputs proved within 62 minutes; the last (aiger output 39, by position ERX-13 (a), the one 0.11's `deep` left open at 55 minutes) was still open at 117 minutes, when it was stopped (`formal.sh` reports `erx012:deep FAIL` for a stopped run). ERX-13 (a) has no unbounded proof on 0.12 yet; 0.11's came from an all-in-one `prove` run, and `pdr` is not deterministic across assertion sets. ERX-13 (a) on 0.12 is proved alone instead (W-196, 2026-12-07, task `a13`): the assertions `prove` proves are assumed (sound, each has its own unbounded proof), ERX-13 (a) is the one assertion left, and k-induction at depth 4 closes it in seconds, since with those invariants it is a one-step fact; `abc pdr` on that single output was still open after 14 minutes. A copy with the expected value off by one fails induction, so the proof is not vacuous. So every ERX assertion on 0.12 has an unbounded proof.
- **ISO-1 with the receiver** (6.13.8). Each copy of the miter has its own
  `loom_erx` on the shared pad bus; `loom_iso_props.v` adds "no other
  thread reads or writes `ERX_*`" (a `CSRR`/`CSRW` of 0x1B..0x1D in a
  valid X slot) to the precondition, and the miter compares the views,
  the 6.13.3 state, the sampler flops and the live FIFO entries (125
  assertions). The cover task reaches 14/14 and `bmc` passes to 24 for
  thread 0, but on 2026-12-05 no unbounded run closed: all four threads
  reached `iso.sby:prove`'s 3 h limit with about 34 outputs proved and no
  counterexample, on a laptop loaded by other work until 01:45 and then
  running four at once. The receiver adds about 600 flops to a miter
  `pdr` needed 1.5 to 2.3 h for at D-036. Hazel job 2342041 then ran
  all four threads for 41,400 s: 34 outputs proved per thread within
  about 5 h and nothing more in the next 10 h. ISO-1 with the receiver
  is now proved in two parts by `iso_erx.sby` (W-206, below).

## ISO-1 with the receiver: the split proof (`iso_erx.sby`, W-206)

`iso.sby:prove` asks one `pdr` run to find, at once, the invariants that
tie the two cores together and those that tie the two receivers together.
The receiver needs no help from the cores beyond its inputs: it is a
deterministic machine whose inputs are the pads, `sync_in` (PIN_IN[12:8])
and the core's write port (`w_ctrl_we`, `w_stat_we`, `w_pop`, `w_val`).
So the proof is cut at those ports, in two tasks. RX-IN and the receiver
assertions are written once, as the macros `ISO_ERX_RXIN` and
`ISO_ERX_STATE` of `iso_erx_checks.vh`, and both files include them
(review W-209), so the miter and the lemma cannot drift apart.

- **`prove_t<n>`** (`iso_miter.v` with `-DISO_ERX_SHARED`): the two
  `loom_erx` are removed and their outputs (`ctrl_rd`, `stat_rd`,
  `data_rd`, `nempty`, `rrdy`, `rend`) become free inputs, independent per
  copy in the first time step and one value for both copies from the
  second on. The 109 assertions of `iso.sby` that are not about the
  receiver are asserted unchanged, and three new ones, **RX-IN**
  (`rxin_sync`, `rxin_we`, `rxin_wd`), state that the receivers' inputs
  agree: PIN_IN[12:8] agrees (from the second step), and while `rst_n` is
  high the three strobes agree and `w_val` agrees whenever `w_ctrl_we` or
  `w_stat_we` is up (the only times `loom_erx.v` reads it). 112
  assertions, `abc pdr`.
- **`lemma`** (`iso_erx_lemma.v`): two `loom_erx` with the pads as one bus
  and every other input free per copy, with `rst_n` low in step 0 and free
  after, as in the miter. RX-IN is assumed in its *previous-step* form:
  the assumption of step k constrains the inputs of step k-1 (for k-1 >=
  1), never those of step k. It asserts `ISO_ERX_STATE`, the receiver
  assertions of `iso.sby` (the 16 of D-037 and, since 2026-12-08, RLEN,
  which only the lemma compared before). k-induction closes it at depth 5.

**Why the two together prove `iso.sby`'s receiver-in assertions** (125, 126
with RLEN). Take any trace of the `iso.sby` miter and suppose some
assertion fails; let n be the first step where one does. By induction over
steps 1..n: if RX-IN held at every step from 1 to k-1, the two receivers'
input sequences satisfy the lemma's assumptions up to step k (each of
which reads only inputs of steps 1..k-1; step 0 is free), so by the lemma
their outputs agree at step k; hence the trace with the receivers removed
and their outputs fed from copy A (each copy's own at step 0) is a trace
of the `prove_t<n>` miter up to step k, and `prove_t<n>` gives RX-IN at
step k. So RX-IN and the receiver outputs' agreement hold through step n,
the 109 core assertions hold at n by `prove_t<n>` (their values depend on
the receivers only through those outputs), and the receiver assertions
hold at n by the lemma. That contradicts the choice of n. The induction is
well-founded because the lemma's assertions at step k rest only on inputs
of earlier steps, and the previous-step form makes the lemma's proof
itself establish that: if `loom_erx.v` ever gained a combinational path
from an input to an output (today every output is built from flops only,
`rqn`, `rqh` and the FIFO words, `rph`, `rlow`, `ovfl`, `elost`, `falsc`
and the `ERX_CTRL` bits), the lemma would fail rather than the argument
quietly breaking. Free outputs are an over-approximation of any receiver,
so nothing about the receiver's own behaviour is assumed in `prove_t<n>`.

**Controls.** Every one is an `expect fail` task, and `scripts/formal.sh`
(`EXPECT_AT`) checks that each fails on its intended assertion and step,
not merely that it fails:

- `nopre`: `prove_t0`'s miter without 6.13.8's precondition
  (`-DISO_ERX_NOPRE` removes that one `assume` from `loom_iso_props.v`):
  another thread may read or write `ERX_*` in one copy only. Fails at step
  5 on `rxin_we`.
- `never`: `prove_t0`'s miter with copy B's receiver outputs never tied to
  copy A's (`-DISO_ERX_NEVER_SHARED`). Fails at step 8 on `rxin_we`: the
  tie, which the lemma pays for, is needed.
- `lbreak`, `lsync`, `lwval`: the lemma with receiver B's `w_ctrl_we`,
  `sync_in` or `w_val` replaced by a free input outside RX-IN. Each fails
  at step 2, on `erx_s_ph`, `erx_s_ph` and `erx_v_cs` respectively.

`cover` runs `iso.sby`'s 14 cover points on the cut miter (thread 0): all
14 are reached by step 13, so the model `prove_t<n>` runs on is not
vacuous.

**Results** (2026-12-08, laptop, four `prove_t<n>` at once): every
`prove_t<n>` PASS by `abc pdr`, 112/112 outputs, in three runs: 3 346,
3 542, 3 386, 3 167 s; 2 530, 2 657, 2 340, 3 559 s (commit 47bd8c6); and
on the shared-macro miter of commit 5b9b0f1 2 524, 2 469, 2 645, 2 475 s
(threads 0..3). `lemma` PASS by k-induction at depth 5 in 14 to 45 s;
`cover` 14/14 in 49 to 76 s; every control fails where it must.
`iso.sby:bmc` (thread 0, 126 assertions with RLEN) passes to depth 24 in
1 501 s.
Details are in the table (ISO-1 (D-037) rows).

## ISO-1: what the miter assumes

ISO-1 is the one L4 property that is a relation between two traces, so it is
the one harness that is not a property module bound into a single design.
`formal/iso_miter.v` instantiates two `loom_core`s (A and B), each with its
own `loom_pins` and (since D-036) its own `loom_etx`, on one clock and one reset, and asserts that thread `t`'s
architectural state is the same in both at every cycle. `t` is `ISO_T`,
0 by default; re-run the group for another thread with
`-DISO_T=<n>` on the `read_slang` line. `props/loom_iso_props.v` holds
`loom_iso_view`, bound into each `loom_core`, which names thread `t`'s state
once (one `s_*` wire per line of SEMANTICS 5's table) and carries the two
assumption groups. The comparison is in the wrapper because an assertion over
two copies has to be written where both are in scope.

### The hypothesis is wiring, not `assume`

Everything the two traces must agree on is *the same wire*; everything else is
two independent free inputs. A hypothesis built this way cannot be vacuous and
cannot accidentally constrain a state variable.

| Agrees in the two copies | Why | Free per copy |
|---|---|---|
| the pads (`pad_in`, one 13-bit input driving both `loom_pins`) | SEMANTICS 3: "`pin_in(i)` for index 0..12: the pad value sampled at edge x-1" | — |
| the instruction word in every cycle whose D slot belongs to `t` | SEMANTICS 2: "D, k+1: `IR = imem[PC[t]]`" — thread `t`'s program words are among its inputs | the word in every other cycle, i.e. the other three threads' programs |
| the `RUN`, `STEP` and `RESET` bits for `t`; pushes into `INQ[t]` with their data; pops of `OUTQ[t]` | SEMANTICS 7: "The host changes `RUN`, `STEP_REQ`, `RESET`, `RESET_PC`, `SFLAGS`, pin registers, and (while the target thread is halted) debug state" | the same bits for the other three threads |
| the debug port, as `ISO_DBG_FREE` says: 0 tied off in both copies (`bmc`, `prove`, `cover`), 2 the whole port shared (`dbg`), 1 only the transactions addressed to `t` (`xfail`) | finding F-4: the port is shared, so mode 1 and mode 2 both fail and mode 0 is the property that holds | in mode 1, the other threads' transactions |
| the host's `SFLAGS` set/clear and `PIN_OUT` / `PIN_OE` / `OD_MASK` writes | SEMANTICS 2's shared state visibility rule names exactly these as shared | — |
| the `RESET_PC` write port, whole | over-constraint, see below | — |
| the `RUN` and `STEP` write strobes | one write hits all four bits at once (SEMANTICS 7, "`CTRL.RUN` write: `RUN <= value`"), so only the value bits can differ | the value bits for the other threads |

### The four assumptions

Three are in `props/loom_iso_props.v` and one in `iso_miter.v`, each with the
sentence that puts the duty on the other side.

1. **The ARCHITECTURE 1 precondition.** In a valid slot, a thread other than
   `t` never decodes an instruction that writes shared state: `SETP` (plain
   or deadline-latched, 6.10), `OEP`, `OUT`, `SHO` (6.9, which drives a pin,
   and a second one with `DIFF`), `SIG`, `CLR`, `WAITS` (a test-and-clear,
   6.5) and `CSRW` of `SFLAGS` / `PIN_OUT` / `PIN_OE` / `OD_MASK` /
   `HOST_IRQ` (6.6), and since D-036 `CSRW` of any `ETX_*` CSR (SEMANTICS
   6.12.7: "ISO-1's precondition gains 'no other thread writes `ETX_*`'";
   reads of the ETX CSRs and of `pin_in(13/14)` stay free), and since D-037
   `CSRR` or `CSRW` of any `ERX_*` CSR (SEMANTICS 6.13.8: "ISO-1's
   precondition gains 'no other thread reads or writes `ERX_*`'", reads
   included because reading `ERX_DATA` pops; `pin_in(15/22)` stay free).
   This is the
   "except through explicit shared state" of
   ARCHITECTURE 1 and of SEMANTICS 2's shared state visibility rule, and it
   is what makes the property say something: a thread that writes `SFLAGS` or
   a pin is *meant* to be visible to the others. Nothing constrains thread
   `t`, and nothing constrains the other threads' ALU, branch, FIFO, timer or
   bit-engine-register work.
2. **The same precondition on the host's side of the deadline latch.** The
   host does not write debug register 0x25 of a thread other than `t`. That
   register is `{LAT_VALID, LAT_VAL, LAT_PIN}` (6.10), so writing it stages a
   *pin* write for the target thread on a port all four threads share: it is
   a write to shared state, like `CSRW PIN_OUT`, and unlike the other
   shared-state host writes it cannot be handled by holding the command equal
   in the two traces, because the edge at which the staged write applies is
   the target thread's `lat_fire`, which diverges with that thread. Vacuous
   in the `bmc`, `prove` and `cover` tasks, where the debug port is tied off.
3. **The two host legality conditions of SEMANTICS 7**, exactly as
   `loom_sched_props.v` assumes them: "The host must only reset a halted
   thread; resetting a running thread is undefined", and a debug write needs
   the target thread halted. The harness reads the RTL's own `thread_busy`
   for "halted", which SCHED-1 (proved, unbounded) shows is exactly
   SEMANTICS 7's definition.
4. **A well-formed host**, in `iso_miter.v`: no new debug transaction in the
   cycle in which the previous one is acknowledged. HOST_PROTOCOL's
   electrical rules put at least eight clocks between two SCK edges and
   "every effect of the word is registered at edge E + 4", so
   `loom_host_ctl` cannot present two debug commands in consecutive core
   clocks. It is deliberately not gated on `rst_n`, because the solver's
   first move was to drop `rst_n` for one cycle to switch it off. Vacuous
   with the debug port tied off.

### What is asserted

Thread `t`'s `PC`, `{T,C,Z}`, `WAIT_ACTIVE`, `RS0`/`RS1`/`DEPTH`,
`PREV_PINS`, `OUTGRP`, `INGRP`, `STEPS`, `RESET_PC`, `RUN`, `HALTED`,
`STEP_REQ`, its `BADOP` and `SWIRQ` bits; `r0..r7` through the register
file's storage, plus the write port as it reaches `t`; `NOW`, `TD`, `DT`,
`ACC`, `TICK_SEEN`, `TICK_INT`, `TICK_FRAC` and `lat_fire`; `SR`, `CNT`,
`CRC`, `BE_CFG`, `BE_PINS`, `BE_RELOAD`, `CRC_POLY`, `CRC_INIT` and the
6.9.1 encoder state; `LAT_VALID`/`LAT_PIN`/`LAT_VAL`; `INQ_CNT`, `OUTQ_CNT`
and the FIFO head words; `SFLAGS` whole; thread `t`'s pin-write commit
(masks and data, ordinary and staged), the three shared pin registers and
the three pad buses; the serializer's views (`ETX_CFG`, `ETX_STAT`, `RDY`,
`BUSY`, the pad pair) and its 6.12.1 state, thread `t` being its owner
(D-036); the receiver's views (`ERX_CTRL`, `ERX_STAT`, `ERX_DATA`,
`pin_in(15/22)`) and its 6.13.3 state with the sampler flops and the live
FIFO entries, thread `t` being its owner (D-037, 6.13.8; the pads, and so
the falling samples of IN0, IN2, IN3, IN4, are one bus for both copies); thread `t`'s retire record; and, to localise a failure
early, `t`'s own D, X and W pipeline registers. The slot grid (`ph`) is
asserted against SEMANTICS 1 in both copies.

Two fields are compared under a guard, because SEMANTICS defines them only
under that guard, and the unguarded version fails:

- `tr_val` and `tr_rd` only when `tr_we`. SEMANTICS 8 lists them as
  "register write, *if any*". A `POP` of an empty `INQ` still routes the INQ
  head into `tr_val`, and "entries are not reset" (SEMANTICS 5), so that word
  is free, and free independently in the two copies. Unguarded this is the
  one assertion of the set that fails, at BMC step 8.
- the `INQ`/`OUTQ` head words only while the count says they hold something
  pushed, for the same reason.

### What is outside the miter, and the two ways it is not the real chip

`loom_imem`, `loom_host_ctl` and `loom_spi_host` are not in the miter.

- **Over-approximations** (they make the result stronger, and a `cover`
  trace weaker): `imem_rdata` is a free input per copy rather than a read of
  a constant array, so the proof covers every memory image whose thread-`t`
  quarter is the same in the two traces, and also images that change under
  the reader; the host port can act on every cycle, where the SPI bit layer
  needs tens of clocks per word (HOST_PROTOCOL, "Transaction format"). An
  assertion proved here holds for the real, narrower environment. A `cover`
  trace need not correspond to one constant memory or to a reachable SPI
  command sequence.
- **Shared memory, since slice B.** The words thread `t` reads in its own
  slots now include its `LD` data, and every thread can `ST` to any
  address (SEMANTICS 6.11 takes the address modulo `IMEM_WORDS`). The
  hypothesis that `t` reads the same words in the two traces therefore
  holds on the chip only if no other thread stores into a word `t` reads.
  That is a placement rule for programs (one quarter of the memory per
  thread, `.org`), not something the hardware enforces: a store by another
  thread into `t`'s words is a write to shared state, outside the claim
  exactly as a `CSRW PIN_OUT` is. Thread `t`'s own stores are compared
  (F-7).
- **Over-constraints** (they make the result weaker, and are the honest
  limits of this run): the `RESET_PC` write port is shared, so the other
  three threads' `RESET_PC` is also the same in the two traces — only thread
  `t`'s is load-bearing, and the other threads have four other ways to
  diverge, which the cover task exercises; the `RUN` and `STEP` write strobes
  are simultaneous in the two traces; and thread `t`'s pads are the same
  input vector in both copies rather than a BIDIR loopback of what each copy
  drives.

## DBG-FP: the sign-off SDC's false path (`dbgfp.sby`, W-228)

The adopted build (D-037, amended 2026-12-14) signs off with `src/loom.sdc`,
LibreLane's base SDC plus one setup-only false path from the imem macro's
read data `A_DOUT` (16 pins) to the 16 `h_dbg_rdata` flops. DBG-FP is the
proof that this path is false: no value `A_DOUT` takes in a cycle can
change what `h_dbg_rdata` captures at the end of that cycle. The argument
(`loom.sdc`'s header, W-218): `A_DOUT` reaches `h_dbg_rdata` only through
the D stage's register-A address, `rf_ra_addr = vd ? d_f_ra :
h_dbg_reg[2:0]`; when `vd = 1` the flops either hold or load
`dbg_rd_other`, never `rf_rd_a`. The proof does not rely on that
argument: it covers the whole chip.

`dbgfp_gen.sh` builds the model from `src/` each run (about 15 s, before
the tasks; `scripts/formal.sh` runs it). `dbgfp_prep.ys` reads
`tt_um_loom` with the macro replaced by `dbgfp_sram_stub.v`, whose
`A_DOUT` is undriven, flattens it, makes the receiver's falling-edge flop
one more rising stage (as `iso.sby` does), and everts every flop
(`expose -evert-dff`): the result, `dbgfp_step`, is the chip's next-state
function, with the state, the pads, `A_DOUT` and the 34 bits of former x
constants as inputs. `dbgfp_gen_top.py` checks that the `A_DOUT` inputs
are exactly the stub's 16 bits and writes `dbgfp_top.v`: one register per
flop group (666 groups, 6,460 bits at erx f0162cb), and two copies of
`dbgfp_step` on the same state, pads and x bits, with two independent
`A_DOUT` values. `dbgfp_same` asserts that the two next values of
`h_dbg_rdata` are equal. `dbgfp_check.ys` checks that no undriven net
reaches logic (`check -assert`), so no hidden free value can make the
copies differ or agree.

- `comb`: every state, reachable or not, by k-induction at depth 1 (with
  no initial state, the base case alone is every state).
- `prove`: every state reachable after a reset, by `abc pdr`.
- `cover`: a state in which a debug read of r0..r7 completes while the two
  `A_DOUT` values differ, so the assertion is not vacuous where it matters.
- Negative controls, `expect fail`, generated from `src/loom_core.v` by
  `dbgfp_gen.sh` (which stops if the mutated line is not found exactly
  once): `novd` makes `dbg_rd_done`'s `~vd` term 1, so a read of r0..r7
  can complete while `rf_ra_addr` comes from `A_DOUT`; `noreg` makes
  `rf_ra_addr = d_f_ra` always. Both fail in `comb` (tasks `novd`,
  `noreg`) and from reset (`novd_pdr`, `noreg_pdr`, minutes, skipped by
  `quick`). EXPECT_AT in `scripts/formal.sh` requires the failure to be
  `dbgfp_same`.

Limits. The property is about the value the flops capture, not glitches:
the masking conditions come from flops and pins, and hold stays timed. It
is proved on the RTL; the netlist is the RTL's by synthesis, LVS and the
gate-level simulations. The SDC's object lists were checked against v2's
netlist by hand (W-228): `-through` matches the 16 `A_DOUT` pins and `-to`
the 16 flops `_68435_` to `_68450_` that drive `h_dbg_rdata[0..15]`, and
`loom.sdc` skips the exception with a warning unless both counts are 16.

## Files

| File | What |
|---|---|
| `isa.sby`, `props/loom_isa_props.v` | ISA-1 on `loom_decode` |
| `isacore.sby`, `props/loom_isa_core_props.v` | ISA-2 (reserved -> NOP + BADOP) on `loom_core` |
| `gen_isa_props.py` | writes both of the above from `isa/isa.yaml` through `tools.loomisa`; `--check` fails if they are stale |
| `fifo.sby`, `props/loom_fifo_props.v` | FIFO-1..3 on `loom_fifo` |
| `sched.sby`, `props/loom_sched_props.v` | SCHED-1..3 and FIFO-1B on `loom_core` |
| `pins.sby`, `props/loom_pin_props.v` | PIN-1 (fails) and PIN-2 on `loom_pins` |
| `timer.sby`, `props/loom_timer_props.v` | TIMER-1 (fails), TIMER-1B, TIMER-1C on `loom_timer` |
| `spi.sby`, `props/loom_spi_props.v` | SPI-1 on `loom_spi_host` |
| `iso.sby`, `iso_miter.v`, `props/loom_iso_props.v` | ISO-1, the two-copy thread-isolation miter: two `loom_core` and two `loom_pins` |
| `iso_erx.sby`, `iso_erx_lemma.v`, `iso_erx_checks.vh` | ISO-1 with the receiver (D-037) as a split proof (W-206): `prove_t0..3` on `iso_miter.v` with `-DISO_ERX_SHARED` (receivers cut at their ports, RX-IN asserted), `lemma` on two `loom_erx` under RX-IN, `cover` on the cut miter, five `expect fail` controls (`nopre`, `never`, `lbreak`, `lsync`, `lwval`); RX-IN and the receiver assertions are the macros of `iso_erx_checks.vh`, shared by `iso_miter.v` and the lemma |
| `wait.sby`, `props/loom_wait_props.v` | WAIT-1 (bounded liveness of a timed wait) and WAIT-1A (the completion rule of SEMANTICS 6.4) on `loom_core` |
| `etx.sby`, `etx_top.v`, `props/loom_etx_props.v` | ETX-1..5 and ETX-READ, the Ethernet serializer (SEMANTICS 6.12) beside `loom_pins` |
| `erx.sby`, `erx_top.v`, `props/loom_erx_props.v` | ERX-1..10, 10A, 13, 14 and ERX-READ, the Ethernet receiver (SEMANTICS 6.13) beside `loom_pins`; task `deep` adds the four assertions that need a lock or `Q_DATA`. `erx.sby` itself is the draft 0.11 record (W-191) and no longer matches the RTL: `scripts/formal.sh` runs `erx012.sby` |
| `erx12.sby`, `erx_cf.v`, `erx_ref.v`, `erx_ref_*.vh` | ERX-12: `loom_erx`'s cycle against the literal `step(v)` chain of 6.13.5 (`erx_ref.v`, written from the text; formal only, never built). `erx12.sby` itself is the draft 0.11 record: `scripts/formal.sh` runs `erx12_d012.sby` |
| `erx012.sby` | the same as `erx.sby` with `ERX_012` (draft 0.12, the RTL since 78b33f9): ERX-7's halving, ERX-10's `RLEN`, ERX-15, ERX-16, `LONG`; tasks `prove`, `bmc`, `cover` and `deep` as in `erx.sby`, and `a13`, ERX-13 (a) alone with the `prove` set assumed (W-196). In `scripts/formal.sh` |
| `dbgfp.sby`, `dbgfp_gen.sh`, `dbgfp_prep.ys`, `dbgfp_gen_top.py`, `dbgfp_check.ys`, `dbgfp_sram_stub.v` | DBG-FP (W-228), the sign-off SDC's false path, on the whole chip: the generator writes `dbgfp_gen/{rtl,novd,noreg}/` (not committed) from `src/`, two of them mutants for the `expect fail` controls. In `scripts/formal.sh` |
| `erx12_d012.sby` | the same as `erx12.sby` with `ERX_012` (the reference's 0.12 lock halving and `Q_SFD` hit), cases `c0`..`c4` and `cover`. In `scripts/formal.sh` |

The two ISA property files are generated. Everything else is hand-written from
`docs/SEMANTICS.md`; each property carries the sentence it encodes in a comment
above it, and the RTL was read only for signal names.

## Harnesses and what is free

| Group | Top | Free inputs |
|---|---|---|
| `fifo` | `loom_fifo` | everything, minus the SEMANTICS 6.7 caller contract, discharged by FIFO-1B |
| `sched`, `isacore` | `loom_core` | `imem_rdata` (so the proof covers every instruction stream, including words no assembler emits), pads, and the whole host port minus the two legality conditions of SEMANTICS 7 (only a halted thread is reset, only a halted thread takes a debug write) |
| `wait` | `loom_core` | the same, minus two more: a stalled wait re-issues the *same* instruction word (SEMANTICS 7, "Host IMEM reads and writes are valid only while `RUN == 0` and no step in flight", so the word at a running thread's PC cannot change), and the deadline distance the monitor arms on is at most 8 ticks, to keep the BMC depth small |
| `pins` | `loom_pins` | everything, minus "open drain is applied upstream" (SEMANTICS 6.3, the documented `loom_core` -> `loom_pins` contract) |
| `timer` | `loom_timer` | everything: any sequence of TD, DT, TICK_INT and TICK_FRAC writes |
| `spi` | `loom_spi_host` | the three pads, minus the HOST_PROTOCOL electrical rules (SCK period >= 8 clocks, CPOL 0, `CS_n` low 4 clocks before the first edge and 4 after the last) |
| `isa` | `loom_decode` | `ir`: all 2^16 words |
| `etx` | `loom_etx_fv` (`loom_etx` + two `loom_pins`); `loom_etx` alone for `t0`..`t15` | the ETX write port minus "one ETX write per edge" (6.12.2, discharged by SCHED-ETX), the pin write ports, the pads |
| `erx012` (`erx`, the 0.11 record) | `loom_erx_fv` (`loom_erx` + two `loom_pins`) | the ERX write port minus "one ERX write or pop per edge" (6.13.4, discharged by SCHED-ERX), the pin write ports, the pads; `rcrc` freed every cycle |
| `erx12_d012` (`erx12`, the 0.11 record) | `loom_erx_cf` (`loom_erx` and `loom_erx_ref`) | the whole state at step 0 within ERX-10 and ERX-10A (both proved in `erx012`), the pads; `rst_n` held 1, no ERX write or pop |
| `iso` | `loom_iso_miter` (two `loom_core` + two `loom_pins`, `IMEM_WORDS = 512`, `FIFO_DEPTH = 4`) | `imem_rdata` and the whole host port, per copy and independently, minus what the ISO-1 hypothesis ties together and the assumptions listed below |
| `iso_erx` | `loom_iso_miter` with `ISO_ERX_SHARED` (as `iso`, no `loom_erx`); `loom_iso_erx_lemma` (two `loom_erx`) | as `iso`, plus the receivers' outputs (per copy in step 0, shared after); the lemma: `sync_in` and the write port per copy, tied only by the RX-IN assumption |
| `dbgfp` | `dbgfp_top`: two evaluations of the whole chip's next-state function (`tt_um_loom`, flattened, every flop everted) on one state | the state (`comb`, `cover`: any; `prove`: from reset), the pads, the former x constants (one value for both evaluations), and `A_DOUT`, free and independent in the two evaluations |

`loom_fifo` is proved at `DEPTH = 4`, the build parameter of `loom_top`; the
`bind` has to name the entry words one by one, so a different depth needs the
bind widened.
