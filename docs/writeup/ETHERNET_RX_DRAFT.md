# 10BASE-T receive on Loom (draft)

> **Status: draft, not adopted.** This page describes the receiver of
> D-037, which lives on branch `erx`. It becomes part of the submission
> only if gates 6 (build), 7 (gate level) and 8 (packaging and merge)
> pass and the switch is made by 2026-12-20. Until then the submission
> is 19a5513 and `docs/ETHERNET.md` is right to say "No receive". On
> adoption this text moves into `docs/ETHERNET.md` as its receive section. Lines marked
> **[pending: ...]** are gates that have not passed or builds whose result
> is not in; they are not results.
> Figures carry the marks the study used: **[E: ...]** is an estimate,
> with where it comes from; **[U]** is a figure that is not known or not
> checked, with why after the colon when given; **[S]** (not used on this
> page) is a figure from a cited source.
>
> **Records cited.** Repository paths on this page (`src/loom_erx.v`,
> `firmware/eth_rx.loom`, `firmware/eth_echo.loom`, `docs/SEMANTICS.md`
> 6.13, D-037 in `docs/DECISIONS.md`, `formal/README.md`) exist on branch
> `erx`, not yet on the submission branch. W-numbers (W-114, and W-139 to
> W-229) are items in the project's internal work item log, and Q13 and Q15 are
> questions answered by Thomas; neither is in the repository, but D-037
> and SEMANTICS 6.13 record what they decided. "The study" is W-139's
> `STUDY.md`, also internal; D-037 summarises it. Hazel job numbers are
> runs on the NC State cluster, kept in the same log. The organisers'
> answer on a locally built GDS (2026-12-13) is an email to Thomas,
> also recorded there; GitHub run numbers are on the repository's
> Actions page.
>
> **Words used in the build sections.** A chip is checked at three
> **corners**: slow (low supply voltage, hot), typical and fast; a design
> must work at all three. **Setup**: a signal must arrive at a flop a
> little before the clock edge; a setup miss (negative **slack**) means
> the chip is too slow at that clock. **Hold**: it must also stay put a
> little after the edge; a hold miss means a path is too fast. **DRC**
> (design rule check): the layout obeys the foundry's spacing and width
> rules. **LVS** (layout versus schematic): the drawn layout is the same
> circuit as the netlist. **Antenna**: a long wire can collect charge
> during manufacture and damage a gate; the flow adds diodes to stop it.
> **Routing guide**: the box a net's wire must stay in, planned by global
> routing and then followed by detailed routing (DRT-0218 is the error
> detailed routing gives when a guide is broken). **Slew** and
> **fanout**: how fast a signal's edge rises, and how many inputs one
> output drives; both are limits the flow warns about. **False path**: a
> chain of gates that exists but that the logic never uses in one clock,
> so the timing tool is told not to check it. **SDF**: a file of every
> cell's delay from a build, used to run gate-level simulation with real
> timing (PHY-GL-SDF).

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
  v2's netlist, Hazel job 2790176, submitted 2026-12-14] and [pending:
  gate 6, STA of the half-cycle path].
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
40 MHz after placement and routing is gate 6. In the best build so far
(v2, below) no failing path was in the receiver: all four ended in the
host debug port (W-218).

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
building, on 2026-12-05, and a second run on 1fba210 (47867519482) was
cancelled the same way. Both stopped at detailed routing iteration 43.
Timing those iterations against Hazel's logs gives about 16.4 h for the
whole build on GitHub's 4-core runner, not under 6 h [E: W-216; the same
method gives 5.46 h for 19a5513, measured 5.15 h]. The estimate is for
the first build's settings (Hazel job 2342030, 9.2 h on Hazel). Per
core the two machines are equally fast: over 42 matched routing
iterations W-216 measured "CPU 55,619 s on Hazel and 55,032 s on
GitHub". Hazel ran the build on 20 cores and GitHub's runner has 4, so
GitHub takes about twice Hazel's elapsed time (1.96 times in routing).
v2 (below) took 21.6 h on Hazel because its settings add work, and would
take longer still on GitHub. Hazel is not used because it is faster per
core; it is used because it has more cores and lets a job run up to
30 h, where GitHub stops one at 6 h. W-216 also went through the
build settings that could shorten the job: the two safe ones (skip the
Magic DRC step, which the precheck does not need, and repair antennas
before routing, not tried) save about 2.2 h, leaving an estimated 14 h;
fewer detailed-routing iterations would save up to 8.5 h but leaves
routing errors that fail the flow; and less congestion, the only lever
on the main cost, would have to cut routing work about four times and
is unmeasured [E: W-216, from the build logs and the flow's source].

So the receiver is built on the Hazel cluster. Hazel is trusted for this
because it rebuilt the submission 19a5513 (job 2314884) and produced
exactly the submission's netlist: its `tt_um_loom.v` is byte-identical
to the submitted one (SHA-256 86f0d222...d80c, as in `docs/AREA.md`;
W-216). The organisers were asked whether a
design built that way can be submitted, and answered on 2026-12-13: yes,
if the GDS, LEF and netlist are committed to the repository and packaged
with Tiny Tapeout's custom GDS action, the repository also holds the
build scripts, tool and PDK versions and the timing and LVS reports, and
the hosted precheck passes on the packaged files. The hosted gate-level
test is optional; gate 7 will be the gate-level evidence.

The builds so far (from 2371930 on, all of erx 1fba210; no build
changed the logic):

| Build | Job | What changed | Result |
|---|---|---|---|
| first | 2342030 | the receiver's first build | 9.2 h; slow-corner setup -5.9 ns: long, detoured wires on weak drivers, horizontal routing 93 % used against 80 % for the submission |
| timing repair after global routing | 2371930 | that repair turned on | out of its 16 h limit in detailed routing (antenna pass, 394 violations left): no timing answer |
| v0 | 2501338 | the older flow version the submission used | routed in 5.8 h; slow-corner setup -6.371 ns on 22 paths |
| v1 | 2501342 | wire capacitance raised x1.9 | stopped after 1.2 h at the start of detailed routing (DRT-0218, below) |
| v2 | 2501345 | shorter wire length before a repeater (600/400 um) | routed in 21.6 h; slow-corner setup -1.629 ns on 4 paths, typical +6.679 ns, fast +6.574 ns; hold met (smallest +0.067 ns); LVS 0 errors |
| v5 | 2501352 | instruction memory macro moved, with v1's capacitance | out of its 30 h limit in detailed routing |
| v7, v8 | 2745353, 2745358 | v2 plus a transition limit (and margins) | DRT-0218 after about 1.2 h |
| v9, v10 | 2753596, 2753599 | v2 plus capacitance x1.9 and a repair margin | DRT-0218 after about 1.5 h |

The best result is v2's. Its four failing paths all end in the host
debug port's read register (`h_dbg_rdata`), not in the receiver or the
instruction path, and the slow-corner group that failed earlier builds
(the X-stage thread id `tx_th` driving 296 loads through weak buffers)
is gone in it (W-214, W-218). Two causes explain the misses, and a
third finding, in a replay on v2's routed netlist, removes v2's four
paths; the next three subsections say
what was done about each. The builds that carry those changes:

| Build | Job | What it is | Result |
|---|---|---|---|
| v11 | 2753603 | v2 plus capacitance x2.2 and a 1.5 ns repair margin | out of its 30 h limit in detailed routing: no result (on 2026-12-13 it was flat at 134 violations from iteration 46 to 64) |
| v12 | 2754994 | v9 plus the routing-guide fix | out of its 30 h limit in detailed routing: no result (past the guide check; 409 violations at iteration 58) |
| v14 | 2756518 | v12 plus the false-path constraint | out of its 30 h limit in detailed routing: no result (218 violations at iteration 58) |
| v15 | 2771073 | v2's settings plus the routing-guide fix and the false-path constraint | cancelled by the director at 22:47 h, at detailed routing iteration about 61 of 64 with 722 violations: it could not finish clean |
| v16 | 2790134 | v2's configuration plus the false-path constraint at sign-off only; placement and routing settings identical to v2's | [pending: v16, submitted and running on 2026-12-14] |

v2, at the same stage, had 93 violations at iteration 46 and 0 at 59.
None of the four builds after v2 routed. The director's reading is that
the changes (the raised capacitance in v11, v12 and v14; the guide fix
and a constraint used during placement and routing in v14 and v15) only
perturbed routing into not converging [E: the director's reading of the
routing logs, 2026-12-13 and 2026-12-14; no build isolates one change,
so it is not proved]. v15 had v2's capacitance and still did not
converge, so the raised capacitance is not the whole story.

**Why v2's routing was kept.** v2 is the only build of the receiver
whose routing came out clean: no routing DRC errors, LVS 0 errors,
antenna 0, and the hosted precheck passed all 10 checks on its GDS (run
49160951205, below). Its one fault is the slow-corner setup miss, and
that miss is on the false path below, which the replay removes. The
last four attempts to fix the miss by changing the build settings (v11,
v12, v14, v15) each ran 22 to 30 h on Hazel and ended without a routed
chip. So the director stopped
changing the layout and adopted v2's routing as it is, with the
false-path constraint applied only at the final timing check (sign-off),
not during placement and routing. v16 is that build: the merged
configuration differs from v2's in that one setting. If the flow
routes the same way twice, v16 reproduces v2's netlist with the flow's
own sign-off passing. Gate 7 was started at the same time on v2's
netlist (Hazel job 2790176) so as not to wait for v16.

| Run | Job | What it is | Result |
|---|---|---|---|
| gate 7 | 2790176 | every PHY-GL-SDF group plus receiver groups e3, e4 and e5 (74 groups), on v2's netlist with its typical-corner delays | [pending: gate 7, submitted and running on 2026-12-14] |

#### Why routing stopped: broken routing guides

Global routing plans each net as a chain of boxes, the **guides**, and
detailed routing must lay the real wires inside them. Five builds (v1,
v7, v8, v9, v10) stopped about 1.2 to 1.5 h in, as detailed routing
started, with "Guide is not connected to design" (DRT-0218) on one net.
The first reading was bad luck: v0, v2 and v5 routed and v1, v7 and v8
did not, with no setting common to the failures, and the failing net
in v7 had a connected guide. A replay on Hazel (job 2754815) settled
it. The step that wrote the guides routes, repairs timing, places the
new buffers and routes again, all in one process, and the guides it
leaves are wrong for a few nets. A fresh global route in a new process, on the same
placement, passed the guide check for v7 and for v9. The fix is one
extra global routing step before detailed routing (a `substituting_steps`
entry in the build config). v12, the first build with it, went past the
point where v9 had stopped (W-219). The fix removes the DRT-0218 stop,
but no build with it routed clean: v12, v14 and v15 all carried it and
none converged (table above). v16 does not carry it, as v2, which
routed without it, did not.

#### Why timing repair missed: the wire estimate

Before routing, the flow estimates each wire's load and repairs the
paths that look slow. The estimate was too low. Replaying the timing of
v2 on Hazel (job 2753551) at the step after that repair, the worst
endpoint shows +3.558 ns of slack. After routing, with the real wires,
the same endpoint shows -1.629 ns: the estimate was 5.2 ns optimistic.
On every net of that path the real load was 1.6 to 2.4 times the
estimate (for example 0.038 pF estimated, 0.090 pF routed). The margins
tried before (1 to 2 ns) were smaller than that error, so no repair
step ever saw the violation. v1 raised the estimate x1.9 and was the
only build whose repair found real setup violations, and it then hit
DRT-0218 (W-219). The raised estimate also seems to add buffers that
crowd the routing (v11, v12 and v14, above).

#### A path that cannot happen: the debug-read false path

This constraint is now part of the adopted configuration on erx
(b406b54, `src/loom.sdc`, at sign-off only) and is **proved formally**
(below), but it is **not yet in a passing build**: v14 and v15 carried
it and did not route, and v16 carries it [pending: v16].

A timing tool checks every chain of gates from one flop to the next, but
it does not know which chains the logic ever uses in one clock. v2's four
failing paths start at the instruction memory's output and end in the
register that holds a host debug read of a thread register (r0 to r7).
The chain exists in the gates: the instruction word is decoded, its
register field picks the register-file read address, and the read value
can be loaded into the debug register. It cannot happen in one clock:

- The read address takes the decoded field only while a thread has an
  instruction in its decode stage. In every other cycle it takes the
  register number the host asked for.
- A debug read of a register is loaded from the register file only when
  the thread is halted and no instruction is in decode, so the address
  is the host's number, not the instruction's. If an instruction is
  there, the read waits, or (for a running thread) the debug register
  takes another source with no instruction-memory input.

So a change at the memory's output never reaches the debug register in
the same clock (`loom_core.v` lines 303, 489, 1345 and 1356 on erx; W-218,
W-221). The constraint file `loom.sdc` is the flow's default constraints
plus one exception: setup is not checked from the memory's 16 output
pins to the 16 debug-register flops. Hold stays checked on that path:
the argument is about which value is selected, so a change that arrives
too early is still caught. Every other path from the memory output, and
every path into the debug register from the host's own register number,
stays checked. If the build does not find exactly 16 pins and 16 flops,
the file prints a warning and applies no exception. Tiny Tapeout's flow
documents a project constraint file, and the precheck has no timing
check (W-221).

Replayed on v2's own routed netlist and wires (Hazel jobs 2756461,
2756487, 2756503), the exception turns the slow corner from -1.629 ns to
+0.363 ns, with no change at the typical (+6.679 ns) and fast (+6.574 ns)
corners, and hold +0.514, +0.229 and +0.067 ns. Without it the same
replay gives -1.629 ns, as v2's own report did. The new worst path,
+0.363 ns, ends in `op_a[2]`, a real path from the instruction memory,
so the margin is thin [E: on v2's placement; a new placement moves it].
Four slew warnings and one fanout warning at the slow corner are
unchanged; the flow reports them as warnings only.

**Proved, not only argued.** The argument above is a reading of the RTL,
so it was then proved on the whole chip (W-228, on erx f0162cb's RTL).
The method: flatten all of `tt_um_loom` with the instruction memory
replaced by a stub whose output `A_DOUT` is free, turn every flop into
an input and an output so the design becomes one function from this
cycle's state to the next, and evaluate that function twice on the same
state, the same pads and two different `A_DOUT` values. The assertion is
that both evaluations give the same next value of `h_dbg_rdata`. It
holds in every state, reachable or not (k-induction at depth 1, 8 s),
and in every state reachable from reset (`abc pdr`, unbounded, 12 s). A
cover shows a debug read of r0 to r7 completing while the two `A_DOUT`
values differ, so the assertion is not true for an empty reason. Two
negative controls, each a one-line change to the read logic, must fail
and do: `novd` (a debug read may complete while the address comes from
the instruction) and `noreg` (the address always comes from the
instruction) fail at step 0 in every state and from reset (W-228:
steps 223 and 142). W-228 also checked the constraint's object lists
against v2's netlist: exactly the 16 `A_DOUT` pins and the 16 flops
that drive `h_dbg_rdata`. The limits: the proof is about the value the
flops capture, not glitches (hold stays timed for that), and it is on
the RTL; the netlist matches the RTL by synthesis, LVS and the
gate-level simulations. The proof is in erx's formal suite as group
`dbgfp` (`formal/dbgfp.sby`, section DBG-FP of `formal/README.md`;
commit 5b538e9), and `scripts/formal.sh` requires both controls to fail
on the intended assertion. CI on erx 61d2da8 passed with it: formal
49362924785 (with DBG-FP), test 49362924625, lint 49362924474 and docs
49362924515.

An RTL alternative is ready but not applied: complete the debug read
one clock later, from the operand register, so the path no longer
exists (one more flop; a debug read of r0 to r7 answers within 5
cycles instead of 4; nothing a program can see changes). It was
checked off the branch: 808 of 808 RTL tests, a new formal property that a debug read returns the
halted thread's register, 200 co-simulation seeds with no divergence,
and mutation of the changed lines (9 killed, 1 equivalent) (W-218,
W-220). It would reopen gates 2 to 5 on erx.

#### Packaging: the dry run

The packaging route was tried before any build passed, with v2's files
(which miss timing, so this is not the submission). On erx f0162cb the
workflow copied from the organisers' template packaged v2's GDS, LEF and
netlist with the custom GDS action, and the hosted precheck passed all
10 checks (run 49160951205, 2026-12-13). The packaged netlist and GDS
have the same SHA-256 as Hazel job 2501345's (W-223). The build record
(configs, Hazel scripts, versions, timing per corner, LVS 0 errors)
went in as 63652d1. The run's page viewer step failed only because the
GitHub Pages deploy is allowed from main only.

Not passed yet:

- [pending: gate 6, a Hazel build of `erx` that meets setup and hold at
  every corner, with LVS 0 errors, no DRC or antenna violations and the
  tt-support-tools precheck passing on its GDS; its config committed on
  erx; final cell count and area for `docs/AREA.md`. Candidate: v16,
  Hazel 2790134; its config is on erx as b406b54.]
- [pending: gate 7, every PHY-GL-SDF group re-run on Hazel on that
  build's netlist with its typical-corner delays, plus receiver groups.
  Running on v2's netlist as Hazel 2790176; if v16's netlist differs
  from v2's and v16 is the build adopted, gate 7 is run again on it.]
- [pending: gate 8 (b), that build's GDS, LEF, netlist and build record
  committed on erx, the hosted precheck passing on the packaged files,
  and the packaged netlist's SHA-256 equal to the Hazel build's.]
- [pending: gate 8 (c) and adoption, erx merged into main, the full
  checks, main's hosted precheck passing on the same files, by
  2026-12-20 (D-037).]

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
- **The build.** Builds found three things no simulation could. The
  flow's wire estimate was 1.6 to 2.4 times too low, so its timing
  repair never saw the slow paths (W-219). A routing failure that looked
  random was a fault in how one step writes its routing guides, shown by
  replaying that step on the same placement (W-219). And the last four
  failing paths of the best build turned out to be a path the logic can
  never use in one clock (W-218, W-221), since proved formally on the
  whole chip (W-228). All three are explained above,
  under "Size and build time: the risk".
- **GitHub's time limit.** The build does not fit GitHub's 6 h job on
  the receiver design (an estimated 16.4 h, W-216). That led to the
  question to the organisers and to the packaging dry run.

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

The build phase (2026-12-05 on) ran the same way. Thomas's calls were
these: he approved building on Hazel and logs in to open the link for
each session (no job is submitted or collected while it is closed); he
chose to run four build settings at once with a 30 h limit (2026-12-09);
he said go ahead on diagnosing the routing failure and launching the
next builds (2026-12-12); he sent the question to the organisers, from a
draft an agent wrote (W-216), on 2026-12-12; he agreed to rewrite gates
6 and 8 for the organisers' route after their answer, and said to start
the packaging dry run (2026-12-13). The director submitted and collected
the builds, replayed the routing and timing steps on Hazel to find the
guide fault and the wire-estimate error (W-219), chose the next build
settings, and reviewed and pushed the packaging commits on erx. Agents,
each with its own brief, estimated GitHub's build time (W-216), traced
the failing paths (W-214, W-218), found the debug-read false path and
wrote the RTL alternative (W-218), verified that alternative off the
branch (W-220), wrote and replayed the constraint (W-221), dry-ran the
merge (W-213) and the packaging (W-223), and wrote this section's
update (W-225). The packaging commits reached erx only after the
director's review.

On 2026-12-14 Thomas's call was to open the Hazel link again after his
finals. The director collected v11, v12 and v14, cancelled v15, decided
to keep v2's routing with the constraint at sign-off only (D-037's
amendment of 2026-12-14 records it as the director's, delegated by
Thomas), staged and submitted v16 (W-227) and gate 7, and pushed erx.
Agents wrote the judge-pass fixes to the write-up (W-226), the formal
proof of the false path (W-228) and the erx commits that put v16's
config, the proof and the D-037 amendment on the branch (W-229); the
director pushed them. erx now holds v16's config and `src/loom.sdc`
(b406b54); the logic in `src/` is unchanged, and the routing-guide fix
and the RTL alternative are not on erx.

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
