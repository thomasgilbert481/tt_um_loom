# D-036 cost study (W-114, 2026-11-08)

Copied unchanged from the agent's working file on 2026-11-15 so the evidence behind
D-036 can be checked. The study recommended no hardware change; Thomas
decided otherwise on 2026-11-08 (D-036, `docs/ETHERNET.md`).

---

# W-114: what hardware 10BASE-T on Loom would cost

Study only. Nothing in a repository was edited. Tags: **[M]** measured in the
repo (file named), **[S]** from a cited source, **[E]** my estimate.

## Answer first

Recommendation: **(a) no hardware change.** Freeze today on the current `src/`.
`git diff fdd16ef 7f22b58 -- src info.yaml macro` is empty [M], so the freeze
run is a re-run of a netlist that has already passed every job (run
37547764383). Ship W-113's link pulses with a written analysis of what a
transmit serializer would need. The cheapest real option, (b), a TX-only
serializer, is technically sound and small, about 700 cells [E]. It would
still cost about 9 to 12 working days [E], it would re-baseline every piece
of freeze evidence, and it would end the "no `src/` change since fdd16ef"
headline that the flexibility case rests on. Receive, (c), cannot be done at a
clock this chip closes at.

What Thomas must decide today: **start the freeze `gds` run on main as
planned.** Picking (b) means holding the freeze today and moving it to about
2026-11-22 [E]. That puts the last hardening in the late-November course
crunch D-030 was written to avoid.

## 1. Clock

| Board clock | Clocks per half bit | Typ corner | Slow corner (1.08 V, 125 C) | Pad and board |
|---|---|---|---|---|
| 50 MHz | 2.5, not exact | +5.49 ns [M] | -3.05 ns, about 43 MHz [M] | shipped |
| 40 MHz | 2 | about +10.5 ns [E] | about +1.95 ns [E]: **closes at every corner** | about 120 MHz sys / 3 on the RP2040 [E] |
| 60 MHz | 3 | about +2.2 ns [E] | fails, needs 23.05 ns [E] | under the 66 MHz pad limit [S: tt_cmos5l_facts section 4] |
| 80 MHz | 4 | fails, needs 14.5 ns [E] | fails | over the 66 MHz pad limit [S] |

The measured numbers are from AREA.md, run 37547764383 at 20 ns. The estimates
take each corner's critical path as fixed (20 ns minus slack), which is a
fair first cut for an unchanged netlist. 80 MHz is out. 60 MHz holds only at
the typical corner. **40 MHz is the clock to use.** It is exact, and it closes
the slow corner, which 50 MHz does not.

A fractional divider at 50 MHz, alternating 2 and 3 clocks a half bit, puts
10 ns of deterministic jitter on every edge. The transmit jitter limits in
IEEE 802.3 clause 14 are single-digit nanoseconds (from memory, not checked
[E]), so this does not meet them.

Effect on the shipped programs: the RTL and model tests count clocks. cocotb's
`CLK_NS = 20` (`test/spi_host.py`) [M] is only the simulator's time scale, so
all 708 CI tests (run 42452506959) [M] would pass unchanged at 40 MHz. What
changes is the real-world rates. 140 of 169 programs set `.tick` [M], and 153
mention "50 MHz" in their headers [M], as do 148 tool test and model files
[M]. At 40 MHz every one of them runs 20 % slower unless the host loads new
ticks. The fix is to keep 50 MHz as the datasheet clock and use 40 MHz only
for an Ethernet demo, with the serializer's half-bit count N held in a CSR.

## 2. Transmit

The smallest workable block, one shared instance (not one per thread):

- **Feed by CSR, not by DMA.** The SRAM macro has one port, and a thread's F
  cycle uses it every clock. Letting the serializer read the SRAM itself would
  mean stealing F cycles. That breaks SCHED-1 and SCHED-2 and the slot grid,
  so it is ruled out. Instead a thread writes each 16-bit word to a new CSR
  `ETX_DATA` (double-buffered: a holding register plus a shift register).
- **Hardware does:** Manchester at N clocks a half bit (N = 2, 3 or 4), the
  56-bit preamble and the SFD, the FCS, TP_IDL at the end of the frame, an
  underrun stop, and output on a pad pair through the existing DIFF idea.
- **CRC-32: the CRC unit is 16 bits** (`CRC` and `CRC_POLY` are 16 bits in
  `isa/isa.yaml`; D-027 closed OPEN-5, CRC-32, as not built) [M]. Doing it in
  firmware is possible but slow. Bit-serial CRC-32 across two registers is
  about 8 slots a bit [E], so 480 bits is about 15,000 clocks, 0.4 ms at 40
  MHz [E], computed before the frame goes out. A hardware CRC-32 inside the
  serializer is about 32 flops and 50 gates [E], and the FAQ prefers the chip
  doing it. Put it in hardware if (b) is built.
- **NLPs** (100 ns every 16 ms) stay in firmware with the deadline latch, as
  W-113 is building them.

**Feed rate.** 10 Mbit/s is one word every 1.6 us. That is 64 clocks at 40
MHz, which is 16 slots of one thread [M: SEMANTICS 2]. The loop `LD` (2 slots,
SEMANTICS 6.11), `CSRW ETX_DATA`, `ADDI`, `BNZ` and `WAITD 1`, with the tick
set to one word time, is about 6 slots of the 16 [E]. A single thread can feed
it with room to spare.

**Memory.** 512 words hold everything: the code of all four threads plus any
data [M]. A minimum frame of 64 bytes is 30 words in memory when the hardware
adds the FCS [E]. In one thread's default quarter (128 words, D-017), less
about 30 words of code, the largest frame is about 190 bytes [E]. With the
other threads idle it is about 900 bytes [E]. A full 1,518-byte frame (757
words) never fits.

## 3. Receive

The answer is no, and the write-up should say so plainly.

- At 40 MHz there are 2 samples a half bit. Edges are quantised to 25 ns,
  against a 50 ns half bit, and that leaves nothing for the cable jitter a
  10BASE-T receiver must tolerate (about +-13.5 ns from memory [E]). Robust
  digital recovery wants 8 to 16 samples a bit, which means 80 to 160 MHz
  [E]. This chip does not close at 80 MHz, and the pad tops out at 66 MHz [S].
- The receiver also needs a differential squelch (a threshold of a few
  hundred mV), which the digital pads cannot provide. That means an external
  comparator.
- Received data would need a writer into the SRAM or a FIFO at one word every
  1.6 us, on a shared write port.

## 4. Size and timing

| Item | Cells |
|---|---|
| Bit engine at M2, `loom_be` | 792 generic [M: AREA.md] |
| Slice A | +686 generic, +1,205 placed [M] |
| Slice B | +593 generic, +861 placed [M] |
| **TX serializer with CRC-32** | about 100 flops, about 400 to 500 generic, about **600 to 900 placed** [E] |

The estimate counts holding plus shift registers (32 flops), CRC-32 (32),
framing counters and state (about 16), and config and status (about 10). That
is about +2 to 3 % on 31,268 cells [M], taking utilisation from 41.1 % to
about 42 % [E].

**Routing.** At 8x4 the global-routing overflow is 48 [M], so there is no
congestion. Routing time now follows the amount of wiring (AREA.md, the 8x4
section). Detailed routing is 2 h 52 min and the `gds` job 4 h 04 min [M]; I
expect about 3 h 00 to 3 h 20 and 4 h 15 to 4 h 40 [E]. That stays inside 6
h with about 1 h 20 min or more spare. Placement variance has been about 30
min [M]. The local-hardening route (D-033 amendment) is the backstop, but it
is not yet proven on cmos5l [M].

**Timing risk: low in the new block, real in what it touches.** The new logic
is shallow, about one XOR deep for the CRC. The risk sits on the paths the
block joins: a new source into every pad output mux in `loom_pins`, and a new
CSR decode on the X/W-stage write bus. Both are the shape of the families that
set the slow corner (AREA.md, after D-031). A new netlist also moves
placement, and the typ slack has swung by 2.4 ns between runs on its own [M].

## 5. Verification that would be redone

| Item | Work | Effort [E] |
|---|---|---|
| SEMANTICS 6.12, cycle-exact text, before any code | new | 0.5 day |
| `isa.yaml` CSR, `gen`, CAPS bit, VERSION 5 | new | in RTL |
| Golden model from the text, a separate agent (METH-1), spec questions | new | 1 day |
| RTL plus L1 unit tests, a separate agent | new | 1.5 days |
| Co-sim generator drives the CSR | update | 0.5 day |
| L3: an 802.3 reference model (decode, SFD, FCS), firmware, model plus RTL | new | 1 day |
| Formal: re-prove SCHED-1 to 4, TIMER, ISO-1 (new shared state needs a precondition), add serializer properties | redo | 1 day |
| Mutation: new module, `loom_pins`, a re-sampled `loom_core`; the last run took 17.5 h wall clock [M] | redo | 1 day |
| Hardening plus precheck plus gl_test, about 7 h; plan for one fix-and-rerun | redo | 2 days calendar |
| PHY-GL-SDF: 120 scenarios on the new netlist [M: 120 of 120] | redo | about 1 day of machine time |
| All 708 CI tests on the new RTL | automatic | hours |
| AREA, datasheet, ARCHITECTURE 8, CAPABILITY, README, report | update | 1 day |

**Total: about 9 to 12 working days [E]** of director and agent time, with
the two hardenings on the critical path.

**The flexibility claim.** README and FLEXIBILITY.md currently say that 154
programs were written after the hardware was complete, with `src/` unchanged
since fdd16ef [M]. If the serializer goes in, that becomes "one peripheral
added after 154 programs, all re-run on the new RTL". Re-running them would
confirm nothing broke. It cannot restore the "no hardware change" statement,
and the judges score flexibility first (D-035). A block built for one
protocol is the opposite of the argument Loom makes. The FAQ's "the more the
chip does, the better" pulls the other way, but only for USB and Ethernet.
Net: it **weakens** the headline, and it strengthens one row of the stretch
list.

## 6. Schedule

| Date | Option (b) [E] |
|---|---|
| 2026-11-08 | hold the freeze; SEMANTICS text |
| by about 11-13 | model, RTL and tests green |
| by about 11-18 | first hardening read; formal and mutation |
| by about 11-22 | final hardening, which is the new freeze; SDF re-run |
| 2026-11-30 | firmware close [M: PLAN.md], with about one week of slack left |
| 2027-01-18 | deadline [M] |

It fits on paper. The firmware batch would lose the last three weeks of
director time.

**Biggest risks:**

1. A bug in the new block found after the new freeze forces a third
   hardening during finals.
2. A placement-driven slow-corner or routing surprise, where one run has
   swung by 4 ns and 35 min [M].
3. The pad-mux change breaks an existing program. The 708 tests should catch
   that, at the cost of a debug cycle.
4. **No bench and no transceiver** (D-024, D-029). The result would be a
   simulation log, and silicon arrives after judging. This is the same
   objection that cut 10 Mbit Manchester in D-029.

## 7. Recommendation

**(a).** Freeze today on main's unchanged `src/`. Ship W-113's NLPs (a real
link light on a switch, done in firmware) together with this analysis in
CAPABILITY.md and the write-up:

- the 40 MHz clock is exact and would close every corner;
- a TX serializer of about 700 cells, fed by CSR, with hardware CRC-32,
  would do the line coding and the FCS;
- receive needs 8x or more oversampling and an analog squelch, which this
  process and pad cannot give.

This is honest about what the chip lacks, and it shows the hardware was
thought through.

(b) is the only alternative worth taking. It needs Thomas's explicit "hold
the freeze" today and acceptance of a freeze around 2026-11-22. (c) is not
feasible.
