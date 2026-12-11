# 10BASE-T receive on Loom (draft)

> **Status: draft, not adopted.** This page describes the receiver of
> D-037, which lives on branch `erx`. It becomes part of the submission
> only if gates 6 (build), 7 (gate level) and 8 pass and the switch is
> made by 2026-12-20. Until then the submission is 19a5513 and
> `docs/ETHERNET.md` is right to say "No receive". On adoption this text
> moves into `docs/ETHERNET.md` as its receive section. Lines marked
> **[pending: ...]** are gates that have not passed; they are not results.
> Figures carry the marks the study used: **[E: ...]** is an estimate,
> with where it comes from; **[U]** is a figure that is not known or not
> checked, with why after the colon when given; **[S]** (not used on this
> page) is a figure from a cited source.
>
> **Records cited.** Repository paths on this page (`src/loom_erx.v`,
> `firmware/eth_rx.loom`, `firmware/eth_echo.loom`, `docs/SEMANTICS.md`
> 6.13, D-037 in `docs/DECISIONS.md`, `formal/README.md`) exist on branch
> `erx`, not yet on the submission branch. W-numbers (W-139 to W-198) are
> items in the project's internal work item log, and Q13 and Q15 are
> questions answered by Thomas; neither is in the repository, but D-037
> and SEMANTICS 6.13 record what they decided. "The study" is W-139's
> `STUDY.md`, also internal; D-037 summarises it. Hazel job numbers are
> runs on the NC State cluster, kept in the same log.

The receive path has eight samples a clock, from a delay line on the
board, so the board does part of the clock recovery (taps within +-0.5
ns, an estimate; see "What it does not do"). The four falling-edge
sampler flops are the new risk, and so far they have RTL simulation
evidence only: formal models them as rising flops, and gate-level
evidence is [pending: gate 7] (see "Eight samples a clock").

Loom sends 10BASE-T with one hardware block, the serializer of D-036.
Receiving needs a second block, the receiver (`src/loom_erx.v` on `erx`).
This section says why firmware cannot do it, what the block does and
what firmware does, what it does not do, and how it was built and
checked. The full contract is `docs/SEMANTICS.md` section 6.13 (draft
0.12). The decision, its history and its alternatives are D-037 in
`docs/DECISIONS.md`.

## Why firmware alone cannot receive 10BASE-T

The reason is the one that stops firmware from sending it. A 10BASE-T
half bit is 50 ns, and a Loom thread acts once every 4 clocks. At the
40 MHz Ethernet clock a thread cannot even look at every half bit, let
alone measure where in it the line changed (D-029, D-037).

Receive is also harder than send. The sender decides when its line
changes. The receiver has to find out, from a line that is not on its
clock:

- **Manchester coding.** Every bit has a crossing in its middle. A rising
  middle crossing is a 1, a falling one a 0. The crossings at bit
  boundaries carry nothing. The receiver must lock on to the middle
  crossings and tell them from the others.
- **Two clocks.** Each end's clock may be 100 ppm off, so the two may be
  200 ppm apart. The receiver must keep tracking the sender's phase
  through the whole frame.
- **Jitter.** 802.3 asks the front end to pass crossings moved by up to
  +-13.5 ns (14.3.1.3.1, read in IEEE 802.3-2022 by W-140). Three shapes
  of jitter are used in every test here: **uniform** (each crossing moved
  by a random amount up to +-J), **two-level** (each crossing at +J or -J
  at random) and **duty-cycle** (pulse-width distortion: every rising
  crossing at one limit and every falling one at the other).

### Why 40 MHz makes it hard

Transmit needs a 40 MHz clock (D-036), and 50 or 60 MHz was rejected
(60 MHz is outside the 45 MHz sign-off). At 40 MHz one sample a clock is
25 ns apart, which W-114 judged too coarse: its "no receive" stands in
`docs/ETHERNET.md` today.

The first plan (the study, W-139; summarised in D-037) sampled the line on both clock edges,
a sample every 12.5 ns. Its margin was redone the same night and did not
close for any decoder: two legal waveforms can give the same samples.
Measured on a model with a phase-tracking loop, it held 8 ns of uniform
and 6 ns of two-level jitter against the 13.5 ns needed. One extra copy
of the line, delayed 6.25 ns on the board, held 13.5 ns uniform but only
12.5 ns two-level (the study's section 0, cited in D-037).

Thomas chose to build the receiver and improve it to meet 13.5 ns,
rather than ship a narrower claim (Q13, 2026-11-30, recorded in D-037). A sweep (W-149)
found that the 6.25 ns grid itself was the limit. With eight samples a
clock, 3.125 ns apart, uniform and duty-cycle jitter lost 0 of 400
frames up to 14.5 ns at every corner of duty and +-200 ppm. That is the
design that was built.

A simple timer that measures from one crossing to the next was rejected:
it counts two crossings' jitter against one bit (W-139 section 1). The
receiver instead tracks the middle of the bit, averaged over many bits,
so each crossing's jitter counts once.

## The hardware/firmware split

One new block, the Ethernet receiver (`src/loom_erx.v`), does the parts
that must happen every sample. Firmware does the rest.

The receive path, from SEMANTICS 6.13.1 to 6.13.6:

```
 board              chip: the receiver (src/loom_erx.v)                    a thread
 -----              -----------------------------------                    --------
 RXD  -> IN0 ui[0] -+
 RXD1 -> IN2 ui[2] -+  sampler: each input on the     phase loop:
 RXD2 -> IN3 ui[3] -+  rising and falling edge,  -->  hunt, lock (midrange),
 RXD3 -> IN4 ui[7] -+  8 samples a clock              blocks, RDO, RFRQ
                       (OCT = 0: 2, IN0 both edges)          |
                                                             v
                                                   Manchester decision
                                                   (sample before and
                                                    after the middle)
                                                             |
                                                             v
                                                   SFD search, then
                                                   16-bit words + CRC-32,
                                                   end word (CAUSE)
                                                             |
                                                             v
                                                   FIFO, 4 entries     --> CSRR ERX_DATA
                                                             |               (pops the head)
                                                             +--> pin_in(15) RRDY: data word at head
                                                             +--> pin_in(22) REND: end word at head
 RXC  -> IN1 ui[1] --> carrier filter CR (RXC high in the last 8 clocks):
                       qualifies a start, ends a frame (CAUSE 1); off with NOCD
```

`ERX_CTRL` (enable, `OCT`, `NOCD`, `FOFF`, `FLUSH`) and `ERX_STAT` are
the thread's other two CSRs (below).

| Part of the job | Done by |
|---|---|
| Sampling the line, eight samples a clock (two in the fallback mode) | receiver |
| Finding a preamble and locking to the middle of each bit | receiver |
| Tracking the sender's phase and rate through the frame | receiver |
| Measuring the line's duty-cycle offset and removing it | receiver |
| Start-of-frame delimiter (SFD) search | receiver |
| Manchester decoding into 16-bit words | receiver |
| CRC-32 check (the transmitter's polynomial, its own register) | receiver |
| End of frame, and an end word that says how it ended | receiver |
| A 4-entry FIFO, read by `CSRR ERX_DATA` | receiver |
| Copying words into data memory, frame length, frame status | firmware (`eth_rx`) |
| Dropping the four FCS octets; anything above the frame | firmware |
| Link pulse detection (`tenbaset_link_rx`, on the carrier pin) | firmware |
| Magnetics, termination, receive filter, comparators, delay line | board |

Why a FIFO and not memory writes: the one SRAM port carries an
instruction fetch every clock, so the receiver reads and writes no
memory, for the same reason the serializer reads none (SEMANTICS 2 and
6.11). A word arrives every 1.6 us, which is 16 slots of one thread at
40 MHz, the pace `eth_tx` already keeps on transmit. The receive
program `firmware/eth_rx.loom` (59 words) spends 7 slots a word, 11 at
worst [from its listing, not measured] (W-195).

A second program, `firmware/eth_echo.loom`, shows receive and transmit
working together on one chip. One thread receives a frame and another
sends it back with the two MAC addresses swapped (two threads, 105 and
128 words). It passes 5 tests on the model and 5 of 5 on the RTL, and
its 10 deadline pairs are proved (W-198). It has one buffer and no
address filter.

### Pins

The receiver reads up to five dedicated inputs and drives none. The
analog front end is on the board, as the line driver is for transmit.

| Pin | Pad | Board signal | Used |
|---|---|---|---|
| IN0 | `ui[0]` | RXD, the data comparator: 1 while RD+ is above RD- | always |
| IN1 | `ui[1]` | RXC, the carrier (squelch) comparator | unless `NOCD` |
| IN2 | `ui[2]` | RXD delayed about 3.125 ns on the board | only with `OCT = 1` |
| IN3 | `ui[3]` | RXD delayed about 6.25 ns | only with `OCT = 1` |
| IN4 | `ui[7]` | RXD delayed about 9.375 ns | only with `OCT = 1` |

`OCT = 0` is the fallback mode for a board without the delay line: it
reads IN0 and IN1 only and leaves IN2 to IN4 free.

### Registers and status pins

| CSR | Name | What it does |
|---|---|---|
| 0x1B | `ERX_CTRL` | enable (`REN`), eight samples (`OCT`), ignore carrier (`NOCD`), hold the rate term (`FOFF`); bit 3 `FLUSH` empties the FIFO. Every write restarts the receiver |
| 0x1C | `ERX_STAT` | FIFO count, word ready, end word ready, locked, in frame, carrier, and three sticky bits: a data word dropped, an end word dropped, a false start |
| 0x1D | `ERX_DATA` | the word at the FIFO head; reading it pops it |

Two status pins let a thread wait on the receiver like any pin:
`pin_in(15)` is 1 when a data word is at the FIFO head, and `pin_in(22)`
when the end word is. `CAPS[11]` reads 1 and `VERSION` reads 6 when the
receiver is built (`CAPS` 0x9EBA).

## How the receiver works

The receiver moves through phases: off, **hunt** (looking for a
preamble), **SFD** (locked, looking for the start-of-frame delimiter),
**data** (decoding the frame), and two end cycles that push the last
words. Everything below is for `OCT = 1`, the mode the figures are for.

### Eight samples a clock

Each clock the block takes eight samples of the line, 3.125 ns apart.
It gets them from four inputs (RXD and its three delayed copies), each
sampled on both clock edges:

| Sample | Taken from | Line time, with the last rising edge at 0 |
|---|---|---|
| `q0` | RXD3, falling edge | `-t_lo - d3` |
| `q1` | RXD2, falling edge | `-t_lo - d2` |
| `q2` | RXD1, falling edge | `-t_lo - d1` |
| `q3` | RXD, falling edge | `-t_lo` |
| `q4` | RXD3, rising edge | `-d3` |
| `q5` | RXD2, rising edge | `-d2` |
| `q6` | RXD1, rising edge | `-d1` |
| `q7` | RXD, rising edge | `0` |

The same table as a picture of one clock (50 % duty, nominal taps),
oldest sample on the left:

```
 line time   q0    q1    q2    q3    q4    q5    q6    q7
             |     |     |     |     |     |     |     |
 clock      ___________________                        _____
                               |_______________________|
                               ^ falling edge          ^ rising edge k - 1
                                 (time -t_lo)            (time 0)
 input      RXD3  RXD2  RXD1  RXD   RXD3  RXD2  RXD1  RXD
            '--- flops clocked on ---' '-- flops clocked on --'
                 the falling edge          the rising edge
             |<--->|  each step 3.125 ns: 8 a clock, 32 a bit
```

`d1`, `d2`, `d3` are the delays of the copies and `t_lo` is the clock's
low time. At 50 % duty and nominal taps the spacings are all 3.125 ns,
so a bit is 32 samples. The order stays right for any taps with `0 <
d1 < d2 < d3` below the clock's high and low times; the figures below
are stated for duty 45 to 55 % and each tap within +-1 ns, at the
sampling flops.

The cell library has no falling-edge flop, so synthesis puts four
rising flops behind a clock inverter. They are the only flops in the
design with no reset and clocked on the falling edge. Each sample then
passes a second flop against metastability, as the rising samples
already do. Where clock tree synthesis puts that inverter moves the
falling samples against the rising ones, exactly as a duty error does,
which is why the duty corners matter and why the build checks it.

What evidence exists for the falling-edge samples today:

- **Co-simulation** drives the receive pads at quarter points of the
  clock and gives the golden model the falling-edge value explicitly, so
  the RTL's falling sample and the model's agree with no race (W-190).
  The firmware test benches do the same (gate 5 row, below).
- **Formal** models the four falling-edge flops as rising flops: the
  tool takes one clock, so the `.sby` files set their clock polarity to
  rising. This is 6.13.11's own single-clock reading ("`FAi` behaves as
  one more rising stage"; `formal/README.md`, W-191). No proof covers the
  half-cycle path.
- **Gate level and timing**: [pending: gate 7, the gate-level runs on
  the new netlist] and [pending: gate 6, STA of the half-cycle path].
  As an early risk check only, the three receiver gate-level groups
  were run on the netlist of build 2342030 (the receiver's first build,
  which met timing at the typical corner and missed it at the slow
  corner) with its typical-corner delays: e3 1 of 1, e4 5 of 5 and e5
  1 of 1 passed (W-212, 2026-12-09/10). That netlist is not the one
  that will be built, so this is not gate 7's evidence.

The design moved from STUDY's two samples a clock (both edges of one
input) to eight for the reason above: two did not close for any
decoder, and the 6.25 ns grid of one delayed copy was the measured
limit (W-149). The two-sample mode is kept as `OCT = 0` for a board
without the delay line, with weaker figures (6.13.7).

### Finding a preamble: the midrange lock

A preamble is 56 alternating bits, so its middle crossings come one bit
apart, alternately rising and falling. In the hunt the block counts a
**chain** of bit cells, each with exactly one crossing in a wide window
around where the middle should be. A crossing elsewhere starts a new
chain. Each time the hunt starts, it first waits for 16 quiet clocks
(400 ns), so that a frame cut short is not hunted again inside its own
payload.

The chain's first crossing sets the phase, and crossings 2 to 9 pull
it in with a simple proportional vote. Then the block stops voting and
**records**: for crossings 10 to 33 it keeps the smallest and largest
phase error, and the smallest and largest for rising and falling
crossings apart (12 of each, since a preamble alternates). The phase is
then walked to the midpoint of the smallest and largest error by
lengthening or shortening the next bit cells, and the 41st crossing of
the chain **locks**.

Why the midpoint of the extremes and not the mean: under two-level
jitter a run of crossings at one limit moves a mean as if the phase had
moved. The midrange is exact once both limits have appeared, and
limited only by the sample grid for uniform and duty-cycle jitter
(W-150).

### Two things learned at the lock

**The duty-cycle offset.** A line with pulse-width distortion puts every
rising crossing early and every falling one late (or the other way).
The block keeps this offset in a register, `RDO`, in sixteenths of a
sample. At the lock it **loads** `RDO` from the hunt's record: it
compares the rising and falling minima, and the rising and falling
maxima, and takes whichever difference is nearer zero (zero if they
disagree in sign). So every frame starts with its own sender's offset,
measured on 12 crossings each way.

Why a load at every lock and not one learned value: an earlier draft
learned the offset during data only and kept it from frame to frame.
After a change to a sender whose distortion is mirrored, a frame that
started with a run of equal bits (a broadcast address) was corrected
the wrong way before the offset could move: 440 to 760 of 800 broadcast
frames lost at 13.5 ns (draft 0.9, W-166 MF-1). With the load, the
same lines lost none (W-167).

Why the nearer-zero difference and not the mean of the two: under
two-level jitter about 1 preamble in 1,024 has all 12 crossings of one
direction at one limit. The mean of the two differences is then a whole
jitter amplitude off, and a frame of equal bits never relearns it
(draft 0.10 lost all-ones frames this way on a plain two-level line,
W-171 MF-1).
The nearer-zero rule takes the right difference in that case when the
line has no real offset. With a real offset it can load too little,
which is the first disclosed limit (below).

**The rate term.** `RFRQ` (14 bits) holds the drift between the
sender's clock and Loom's, learned during data and kept between frames.
At every lock it is **halved**. Without the halving, the first frame
after a change of sender started with the old sender's term, of the
wrong sign, working against the phase votes; draft 0.11's grid lost two
such frames at 14.0 ns (W-183). The halving keeps both.

### Finding the SFD

Once locked, the block decodes bits and shifts them into an 8-bit
register until it reads the SFD (10101011 in line order). There is no
limit on the bits searched. A missing transition before the SFD is a
**false start**: the block sets a sticky bit and hunts again.

During this phase the phase error is judged in **blocks** of 8
crossings. At each block's end the block's smallest and largest error
are added (`t`, in samples) and that sum votes on the phase, but only
if it is within +-6: a block outside that saw only one limit of
two-level jitter and is ignored. One exception: a block whose extreme
touched the edge of the window it leans toward always corrects one
sample (a **hit**). Such a crossing is one sample from a missing
transition, and leaving it unvoted lost a frame in draft 0.11's grid
(W-183).

### Tracking through the frame: the block detector

In the data phase the blocks are 16 crossings long. Each block's end
votes with the midpoint of its smallest and largest error, and the
same value feeds the rate term. A correction moves the bit cell by one
sample (3.125 ns), at the cell's end. Every crossing also adds a small
vote from the rate term, so a steady drift is followed between block
ends.

Why blocks: the midpoint of a block's extremes carries almost none of
each crossing's own jitter, where a vote at every crossing does. Moving
from per-crossing votes to blocks removed the losses draft 0.7 had at
14.0 ns after a change of sender (W-156).

**Runs of equal bits.** In a run of equal bits every middle crossing
goes the same way. Under duty-cycle distortion they then all sit at
one limit, and a block of them looks like a phase error. Without a
correction, draft 0.8 lost 214 of 4,000 frames that start with the
broadcast address (48 equal bits) at 13.5 ns, and frames padded with
zero octets were lost at 12 ns and above (W-160 MF-1). Every test
before that review had used random payloads. The fix uses the offset
from the lock:

- a block with crossings of both directions measures the offset itself
  (the difference of its rising and falling midpoints), and `RDO`
  follows it a sixteenth of the way each such block;
- a block with crossings of one direction only subtracts `RDO` before
  it votes and before it teaches the rate term.

Since then every gate 5 line has been run with random payloads and,
separately, with **mixed** payloads: broadcast then random, 46 zero
octets of padding, all ones and all zeros, in turn frame by frame.

### Deciding a bit

Each bit cell has a sample about a quarter bit before the middle and a
decision sample about a quarter bit after it. If the two differ, the
bit is the value after the middle. If they are equal, there was no middle
crossing: a **missing transition**. In the data phase that is the
normal end of a frame, since the line goes idle (TP_IDL) after the
last bit. The decision is registered and applied a clock later, which
keeps the CRC, the SFD compare and the FIFO off the timing path through
the samples.

### One clock in closed form

Eight samples arrive every clock, and the rules above are written one
sample at a time. Done literally, eight steps in series did not fit a
25 ns clock: 37.1 ns at the slow corner in a throwaway synthesis
(W-151). So 6.13.5a states the same clock in **closed form**: what
eight samples do to the state, computed in parallel, and the RTL must
use it. The golden model has both forms, and they agreed on 1,000,000
random states (W-188, draft 0.12); the formal proof ERX-12 shows the RTL's clock equals a literal reference
written from 6.13.5 (below). Throwaway syntheses of the closed form
for draft 0.10 gave 7.30 to 9.02 ns flop to flop at the slow corner,
without wires [E: ABC, W-170, W-172]; the draft 0.12 RTL's receiver,
mapped to the slow-corner cells, has 9.62 ns of logic without wires
[E: W-189]. Whether it meets
40 MHz after placement and routing is gate 6.

### CRC, end of frame and the end word

After the SFD, each bit goes into a 16-bit word and through the CRC-32
of the transmitter (its own register). At every octet boundary the
block notes whether the CRC register holds the good-frame residue. The
FCS octets are delivered as data like the rest, and firmware drops the
last four.

A frame ends in one of three ways, and the end word says which:

| `CAUSE` | Ending |
|---|---|
| 0 | a missing transition: the normal end, the line gone idle |
| 1 | the carrier lost (RXC low for 8 clocks), unless `NOCD` |
| 2 | firmware wrote `ERX_CTRL` during the frame |

After the end the block pushes the last word if it holds one byte, then
the **end word**, then hunts again (after its 400 ns hold-off) or stops
if disabled.

| Bits | Field | Meaning |
|---|---|---|
| 2:0 | `DRIB` | bits after the last whole octet (dropped) |
| 3 | `ONE` | the last data word holds one byte, in bits 7:0 |
| 4 | `FCSOK` | the CRC residue matched at the last octet boundary |
| 5 | `WLOST` | a data word of this frame was dropped (FIFO full) |
| 7:6 | `CAUSE` | how the frame ended (above) |
| 8 | `LONG` | more than 1518 whole octets after the SFD (a report only) |

A frame that just stops reads `CAUSE` 0, not 1: the missing transition
ends it before the carrier falls, and the cut shows in `DRIB` and
`FCSOK` (6.13.6). Dribble bits follow 802.3's rule, applied by `eth_rx`:
cut the frame to its last whole octet and check the FCS there. A good
FCS is received; a bad one is an alignment error if bits were cut, and
a frame check error if not [U: 802.3 4.2.4.2.1 and 4.2.9, from memory]
(W-198).

### The FIFO

Four 16-bit entries, each marked data or end. A data word is accepted
only while fewer than three entries are full, so there is always room
for the end word: a slow reader loses data words (`WLOST` and the
sticky `OVFL`) but still learns where the frame ended. A refused end
word sets the sticky `ELOST`. Reading `ERX_DATA` pops the head. Only a
thread's `CSRR` pops; the host's debug window cannot reach it, and no
tool may read it just to display it, since that would take a word from
the program.

## What it does not do

- **No analog front end.** Magnetics, termination, the receive filter,
  the data and carrier comparators and the tapped delay line are the
  board's, and out of scope for the submission, as the line driver is
  for transmit. The board's share of the timing budget is an estimate:
  a 40 MHz oscillator at 48 to 52 % duty and within +-100 ppm, and taps
  within +-0.5 ns [E, until gate 6]. The data comparator must have no
  offset: 50 mV of offset is about 2.7 ns on every crossing at the
  smallest signal 802.3 allows [E: W-141]. The skew between the TT
  input pads is not known [U].
- **Nothing has run on hardware.** Every figure on this page is
  simulation.
- **Not a conformance claim.** +-13.5 ns is the standard's figure for
  what the front end must pass on (14.3.1.3.1). 14.0 ns is margin that
  Thomas asked for (Q15), not a requirement. 802.3's decoder test
  (7.5.2.2: random jitter up to 18 ns on the frame, 12 ns on the
  preamble) is not met: in a model of it drafts 0.10 and 0.11 lost 1 of
  4,000 frames at 16.5 ns and 12 of 4,000 at 18 ns (6.13.7). So this page
  does not say "conforms to 802.3", "compliant" or "meets 14.3.1.3.1".
- **Two disclosed limits**, both found by testing and neither fixed:
  1. *A real duty-cycle offset plus two-level jitter* (W-176). About 1
     preamble in 2,048 makes the offset load come out short. On a line
     with 6.75 ns of two-level jitter and 6.75 ns of shift each way that
     should cost about 2 in 100,000 frames of equal octets [E: from
     forced-event lines, not run at a count that could show it]. Gate
     5's lines are pure shapes and cannot see this case; it is measured
     and disclosed, not part of the pass rule (director, 2026-12-02).
  2. *A long run of one sign under two-level jitter at 14.0 ns*
     (W-183). A run of about 18 preamble crossings all at the same limit
     looks like a phase step, two SFD blocks move the sample point, and
     the SFD is missed. Seen once: 1 of 500,000 frames on the
     change-of-rate (hub) line at 14.0 ns, the same frame on drafts 0.8,
     0.10, 0.11 and 0.12. None of 2,000,000 two-level frames at 13.5 ns
     on draft 0.11's grid was lost, but the mechanism is not excluded
     there [U]. A smaller vote clip removes it but loses a frame the
     current one keeps, so there is no small fix. This is the one
     frame that keeps the 14.0 ns margin line from being met; gate 5
     was ruled passed at 13.5 ns with it disclosed (below).
- **Other line shapes.** The preamble and data at opposite limits, and
  the alternating pulse widths of the IEEE 802.3d test signal, are
  decoded only to +-9.5 and +-8.5 ns (draft 0.8; later drafts no worse,
  W-167). Any receiver that locks on the preamble is bounded at about
  10.9 ns on them [E: W-149].
- **The two-sample mode** (`OCT = 0`) is weaker (it cannot close the
  margin, above; its measured figures are from draft 0.6 and older) and
  was not run at gate 5's counts. A change of sender is not measured in
  it, so a hub in that mode sets `FOFF = 1`.
- **Not simulated at gate 5's counts:** the carrier input in use (the
  grid ignores it, `NOCD = 1`), the rate term switched off (`FOFF = 1`),
  frames longer than 64 octets, and two threads reading the FIFO.
- Half duplex only: no collision detection, no jabber function, no
  auto-negotiation in hardware (the link-pulse programs stay).
- `eth_rx` keeps frames up to 768 bytes, limited by data memory; a
  longer frame is reported truncated. `LONG` is a report, not a filter.

## How it was built and checked

The serializer's method, again: spec first, then two independent
implementations, then checks that trust neither. The receiver is far
larger, so the spec went through twelve drafts, and several real
failures were found only by a review or by a new kind of payload.
Gate numbers are D-037's.

| Gate | Step | Result |
|---|---|---|
| 1 | Spec | SEMANTICS 6.13, drafts 0.1 to 0.12. Seven reviews by a different model (Fable 5.2) on drafts 0.4, 0.6, 0.8, 0.9, 0.10, 0.11 and 0.12 found 5, 5, 2, 1, 1, 1 and 4 must-fix problems, 19 in all; every one was applied. From draft 0.6 on, each draft's closed form was checked against its sample-by-sample rules by code written from the text alone (draft 0.11: 0 of 1,000,020 random states a mode differ). Committed on `erx` as 4581c35 and e62f32d (draft 0.11, ISA 0.6.0) and be7f449 (draft 0.12). Later text with no change of behaviour (W-196, 8206dfc): the `CAUSE` 0 case in 6.13.6, W-193's counts in 6.13.7, and ERX-10A in 6.13.11 |
| 2 | Golden model and RTL | written by separate agents from 6.13, neither allowed to read the other (METH-1): model 77f4c27 and RTL 75dda03 on draft 0.11, then the draft 0.12 change by two fresh agents, model df4a9a4 and RTL b018844, merged as 27738d1. The RTL agent's own unit tests found and fixed 2 RTL bugs before the merge. Lints clean; tools suite 3,677 passed, 1 skipped, 1 expected failure (a rekey test that does not run in a local worktree) |
| 3 | Random co-simulation | 200 seeds (192 of 40,000 clocks, 8 of 130,000), RTL against model every clock, with the receive line driven by a line source written from 802.3 (jitter, noise, link pulses, and in a quarter of the seeds unguarded `ERX_CTRL` writes): 0 divergences, on `erx` eedd71e. 137 of 154 reachable receiver bins hit; the 17 not hit are corners of internal state that ERX-12 covers formally |
| 3 | Formal | receiver properties proved unbounded on draft 0.11's RTL (83 assertions in one group, 86 of 87 plus ERX-13 (a) in another) and again on draft 0.12's (`erx012`, and ERX-12 in all five cases). ERX-12 proves the RTL's clock equal to a literal reference written from 6.13.5's sample-by-sample text, from any state that meets the invariants ERX-10 and ERX-10A. The scheduler property SCHED-ERX and every older group (ISA, FIFO, timer, pins, ETX, SPI, scheduler, wait) pass with the receiver in. The four falling-edge sampler flops are modelled as rising flops in these runs, since the formal tool takes one clock. Merged as 6696264; the runs are listed in `formal/README.md` on `erx`. The draft 0.12 groups now run from `scripts/formal.sh` (W-196, ac01c05): `erx012` prove, bmc and cover 5 of 5, and `erx12_d012` cases c0 to c4 and cover 2 of 2, all pass. ERX-13 (a), the one assertion `erx012:deep` left open, is proved alone on draft 0.12 with the other proved assertions assumed (task `a13`, f41d33c; a copy with an off-by-one fails). Every receiver assertion on draft 0.12 has an unbounded proof (merged as 9a16f50) |
| 4 | Mutation | 1,363 mutants of `loom_erx.v`, run on Hazel: 1,155 killed at first; the 208 survivors were each killed by one of six new unit tests (36) or justified as equivalent with a written reason (172). Final: 1,363 = 1,191 killed + 172 equivalent, no RTL bug found. Merged as 2da9943. Then the receiver's wiring (W-197): 71 mutants on the 94 changed lines of `loom_core` (31), the decoder (12), the pins (6) and the top level (22). 65 killed and 6 equivalent (reset values of write enables that are only read together with a valid bit), 0 open, no RTL bug. Two survivors that made two taps read the same pad were killed by a new chip-level test. Merged as 82ff407 |
| 5 | Model grid (Hazel) | draft 0.12, Q15's rule: one sender at ten corners (250,000 frames a shape a line) and a change of rate at twenty corners (500,000 a shape a line), uniform, two-level and duty-cycle jitter, random and mixed payloads. At 13.5 ns every line lost 0. At 14.0 ns every line lost 0 except the two-level change-of-rate line with random payloads, 1 of 500,000: the second disclosed limit. Mirrored-sender, broadcast, zero-padded and cold-start lines, and the plain two-level lines, lost 0 (W-193). Ruling (director, 2026-12-07): gate 5 passes. At 13.5 ns, the standard's figure, no frame was lost. The 14.0 ns margin line is not met: it loses 1 of 500,000 on one shape and one corner (two-level, change of rate, corner 20), and that loss is disclosed. Thomas can overrule |
| 5 | Firmware | `firmware/eth_rx.loom` (59 words) and a reference transmitter written from 802.3, not from the spec. On the model 14 receive tests pass (frames of 42 to 768 bytes, both jitter shapes, bad FCS, cut frames, carrier loss, overflow, 800 bytes truncated). On the RTL 10 of 10 pass with no divergence, including `eth_tx`'s frames through a 13.5 ns jitter line into `eth_rx` (W-195, merged as 78b33f9). Then on the RTL too (W-198): frames of 512 and 768 bytes under both jitter shapes, 800 bytes reported truncated, link pulses and noise between frames, `eth_tx` looped back into `eth_rx` at 64, 512 and 768 bytes (the `eth_tx` side on the model only), and 1 to 7 dribble bits with good and bad FCS. 21 of 21 pass on the RTL (about 1.32 million clocks) and 21 on the model, with no divergence. The shared test benches now take a separate pad value for the falling edge, written a quarter clock off each edge, so there is no race; every bench user was re-run (model 104 passed, RTL 40 of 40). Merged as 752b467 |
| - | CI on `erx` 78b33f9 | test (47632704606), lint with the full tools suite (47632704630) and docs (47632704666): all pass |
| - | Tools suite on `erx` 752b467 | 3,710 passed, 1 skipped, 1 failed (the expected rekey test that does not run in a local worktree) |
| 3 | ISO-1 with the receiver (W-206) | The single proof stopped closing with a receiver in each copy (four threads ran 41,400 s on Hazel, job 2342041, stuck at 34 of 125 properties). It is now two proofs. (a) The two-copy miter with each receiver cut out at its ports: the receivers' outputs become one free value shared by both copies, and three new assertions (RX-IN) say the two receivers' inputs agree, so 109 + 3 = 112 assertions a thread, proved by `abc pdr` for threads 0 to 3 in 2,469 to 2,645 s each on the laptop. (b) A lemma with two real receivers on the same pads, their other inputs free and tied only by RX-IN at the previous step: the 17 receiver assertions hold, by k-induction at depth 5 in 14 s. Because RX-IN is assumed only one step back, a combinational path from a receiver input to its output would make (b) fail rather than pass. Induction over time on the first failing step gives all 125 original assertions. Five controls must fail, and `formal.sh` checks each fails on its intended assertion: without 6.13.8's precondition (step 5), without the shared outputs (step 8), and three lemma mutants (step 2). A review by a different model (W-209) found the split sound, with no must-fix; its four suggestions were applied. Merged as 4e5da76 |

### Size and build time: the risk

The receiver is not small. Generic synthesis of the draft 0.11 RTL adds
3,290 cells (+15.8 %) and 270 flops to Loom [E: Yosys generic cells,
W-182]. Mapped alone to the slow-corner cells, `loom_erx` was 4,065
cells with 9.54 ns of logic, no wires (W-182); the draft 0.12 receiver
has 279 flops and 9.62 ns (W-189). These are estimates before placement,
not results.

Build time is the larger risk. The GitHub gds job on `erx` (run
47493913935, on 6012bcb) was cancelled at GitHub's 6 h job limit, still
building, on 2026-12-05. So builds of the receiver moved to the Hazel
cluster. Hazel is trusted for this because it rebuilt the submission
19a5513 (job 2314884) and produced exactly the submission's netlist. The
receiver's first Hazel build (job 2342030, 9.2 h) missed setup timing at
the slow corner by 5.9 ns: long, detoured wires on weak drivers in a
more crowded layout (horizontal routing 93 % used, against 80 % for the
submission), which the flow's wire estimates did not see. The logic did
not change; build settings are being tried. A second build with the
flow's timing repair after global routing turned on (job 2371930, erx
1fba210) ran out of its 16 h limit in detailed routing, at the antenna
repair pass with 394 violations left, so it gave no timing answer. Four
settings were then built side by side on 2026-12-09, each with a 30 h
limit: the older flow version the submission used (2501338), wire
capacitance raised to match sign-off (2501342), a shorter limit on wire
length before a repeater (2501345), and the instruction memory macro
moved with the raised capacitance (2501352). The passing build is
[pending: gate 6, the Hazel build of `erx`]. Whether a
build with the receiver can finish inside GitHub's 6 h limit is not
known [U].

Not passed yet:

- [pending: gate 6, a build that passes gds, precheck and gl_test with
  setup and hold met at every corner at 40 MHz; final cell count and
  area for `docs/AREA.md`.]
- [pending: gate 7, every PHY-GL-SDF group re-run on the new netlist,
  plus receiver groups.]
- [pending: gate 8, the whole tools suite and CI on the final RTL.]
- [pending: adoption, the switch from 19a5513 by 2026-12-20 (D-037).]

### What the checks found

Many of the receiver's design changes came from a check that failed,
not from the first plan:

- **Payloads.** Every sweep before draft 0.8's review used random
  bytes. The review (W-160) tried a broadcast address and zero padding,
  and draft 0.8 lost frames on both. That led to the learned offset.
- **A test that did not test.** A sweep reported that a sender with
  mirrored distortion lost nothing. The next review (W-166) found the
  switch had flipped the sampler's duty, not the line's; really
  mirrored, draft 0.9 lost most broadcast frames. That led to the load
  at every lock.
- **A noisy load.** The first load used the mean of the two
  differences; the review of draft 0.10 (W-171) showed 1 preamble in
  1,024 makes it wrong. That led to the nearer-zero rule.
- **The full grid.** Draft 0.11's Hazel grid lost 3 frames at 14.0 ns.
  W-183 traced each to its bit: two were fixed (the halving and the SFD
  hit), one is the second disclosed limit.
- **The RTL.** Its own unit tests found 2 bugs before the merge, and
  formal found a state at `OCT = 0` where the RTL and the text differ
  (F-8). The state is unreachable, and the proved invariant ERX-10A
  says so. ERX-10A is now written into 6.13.11, with no change of
  behaviour, and ERX-12 is stated over states that meet it (W-196).
- **The test bench.** The first 200-seed run stopped on a bug in the
  line source (a frame's first crossing could fall before the last
  noise toggle). It was fixed in eedd71e; the seeds that had run showed
  no divergence.

## How AI was used for the receiver

Thomas set the goal on 2026-11-29 ("lets aim for that hardware change
to get tx and rx") and made the two calls that shaped it: build the
receiver and improve it to meet 13.5 ns rather than ship a narrower
claim (Q13), and a stricter gate 5 rule with zero frames lost (Q15,
"Make it stricter"). He also opened the Hazel cluster link and approved
its use. The rest was done by AI under the Loom delegation. A
director session wrote the study, ran every gate, launched each agent
with its own brief, and made the rulings the records mark as the
director's (for example, that the offset-plus-two-level case is
disclosed rather than added to the pass rule). Agents wrote the spec
drafts; agents and the director ran the sweeps. The golden model and
the RTL were written by separate agents from the spec, neither allowed
to read the other (METH-1), and the draft 0.12 change was made the same
way by two fresh agents. A different model, Fable 5.2, reviewed the
spec seven times, and at least three of those reviews found real
failures that the sweeps had missed (above). Simulation ran on the
laptop and on Hazel.

<!-- Editor's note, delete on the move into docs/ETHERNET.md:
     - remove ETHERNET.md's "No receive" bullet in the same commit
       (6.13.9 item 7);
     - D-037 says receive tolerances are quoted only in the words of
       6.13.7 "What may be claimed"; W-196 (8206dfc) removed its
       "[pending gate 5 grid]" markers and added W-193's draft 0.12
       counts (none of 250,000 a shape a line from one sender and none
       of 500,000 a shape after a change of rate at +-13.5 ns; at
       +-14.0 ns after a change of rate one two-level frame of 500,000).
       The quote still carries draft 0.8's counts beside them, marked
       as such. 6.13.7 still says the 14.0 ns ruling is [pending]; the
       director has ruled (gate 5 row above), so that line needs
       updating on erx before the quote moves;
     - replace every [pending: ...] line with its result or drop it;
     - move the "How AI was used" paragraph to docs/writeup/AI_USE.md. -->
