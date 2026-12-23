# 10BASE-T Ethernet on Loom

The organisers name two stretch protocols: low-speed USB and 10 Mbit
Ethernet. Loom does USB low speed in firmware (`firmware/usb_ls_device.loom`).
For 10BASE-T it has two small hardware blocks: a **serializer** that sends
frames (`src/loom_etx.v`) and a **receiver** that receives them
(`src/loom_erx.v`). Firmware does the rest. Both blocks are in the
submitted design: `main` 033939f, packaged and prechecked by GitHub run
49629084110. Nothing has run on silicon or on a board; every result on
this page is from simulation, formal proof or the build's own checks.

This page says what the chip does, what firmware does and what a board
must add, then how each block works, what it does not do, and how it was
built and checked. The full contracts are `docs/SEMANTICS.md` sections
6.12 (send) and 6.13 (receive). The decisions and their alternatives are
D-036 and D-037 in `docs/DECISIONS.md`. How the chip with the receiver
was hardened is in [`docs/ETHERNET_BUILD.md`](ETHERNET_BUILD.md).

Words used on this page. **Manchester coding**: every bit is sent as two
half bits with a crossing in the middle, rising for a 1 and falling for
a 0. **Preamble**: 56 alternating bits that start every frame. **SFD**
(start-of-frame delimiter): the octet 10101011 that ends the preamble.
**FCS**: the four-octet CRC-32 at the end of a frame. **TP_IDL**: the
idle the sender puts on the line after the last bit. **Link pulses**:
short pulses every 16 ms between frames that tell the other end the
cable is connected. **Jitter**: how far each crossing may be moved from
its ideal time. A **thread** is one of Loom's four hardware threads; a
**slot** is one of its turns, one clock in four. A **CSR** is a register
a thread reads or writes with `CSRR` or `CSRW`. The **RTL** is the
chip's Verilog source (`src/`); the **golden model** is a separate Python
model of the chip (`tools/loomsim`), written from the spec
(`docs/SEMANTICS.md`) and used to check the RTL. The receiver's spec went
through **drafts** 0.1 to 0.12; draft 0.12 is the one that was
built, and earlier drafts are named only where a result came from them.

## At a glance: who does what

| Job | Send | Receive |
|---|---|---|
| Line coding (Manchester) | chip: the serializer codes every bit as two half bits | chip: the receiver decodes every bit from samples either side of its middle |
| CRC-32 | chip: the serializer computes the FCS and appends it | chip: the receiver checks the FCS and reports good or bad; firmware drops the four FCS octets |
| Clock recovery | not needed: the chip sends on its own clock | chip: a phase-tracking loop locks to the preamble and follows the sender's phase and rate through the frame. The board's delay line only gives the loop finer samples: its three taps are three delayed copies of RXD (IN2 to IN4) |
| Framing: preamble and SFD | chip: sends them | chip: finds the preamble, then searches for the SFD |
| Framing: end of frame | chip: sends TP_IDL | chip: detects the missing transition at TP_IDL, or loss of carrier, and writes an end word that says how the frame ended |
| Frame contents | firmware: feeds 16-bit words with `CSRW ETX_DATA` and pads short frames to 60 bytes | chip: delivers 16-bit words through a 4-entry FIFO; firmware copies them to memory and keeps the length |
| Interframe gap | firmware: waits 9.6 us | chip: waits 400 ns of quiet before it hunts for the next preamble |
| Link pulses | firmware (`tenbaset_link`); the serializer hands the pins back between frames | firmware (`tenbaset_link_rx`) checks them |
| Errors | firmware: detects and reports an underrun | chip: bad CRC, FIFO overflow, bits after the last whole octet, too long, false start. Firmware sorts a bad frame into an alignment error or an FCS error |
| What the board must add | line driver, the 10BASE-T filter, magnetics, termination | magnetics, termination, receive filter, a data comparator (RXD), a carrier comparator (RXC), and a delay line with three taps (RXD1 to RXD3 on IN2 to IN4) |
| Clock | a 40 MHz oscillator within 100 ppm, shared by both directions | same |

In the organisers' words, "the more of the protocol work the chip does
itself (line coding, CRC, clock recovery), the better" (FAQ, 2026-10-09,
quoted in D-036). For receive, the chip does all three. For send, it does
line coding and CRC, and clock recovery does not apply. The analog front
end in both directions is the board's and is outside the submission.

## Why firmware alone cannot do it

10BASE-T sends 10 Mbit/s, so a half bit is 50 ns and the line can change
20 million times a second. At Loom's datasheet clock of 50 MHz a half
bit is 2.5 clocks, and a thread acts once every four clocks. No program
can place every half bit: the thread is too slow by a factor of 1.6
before it does any other work (D-029, D-036).

Receive is harder still. The sender decides when its line changes; the
receiver has to find out, from a line that is not on its clock. Each
end's clock may be 100 ppm off, so the two may be 200 ppm apart, and
the receiver must keep finding the middle of each bit through the whole
frame. A thread cannot even look at every half bit, let alone measure
where in it the line changed (D-037).

The link pulses between frames are slow (a 100 ns pulse every 16 ms),
so those stay in firmware in both directions.

## The clock

Exact 10 Mbit/s needs a 40 MHz board clock: the serializer then uses two
clocks a half bit. 10BASE-T asks for 10 MHz within 0.01 per cent, so the
board needs a 100 ppm oscillator. The datasheet clock stays 50 MHz for
everything else. At 40 MHz a program written for 50 MHz runs 20 per cent
slow unless the host loads new ticks, and USB low speed then fails (its
tick is fixed in the program). So one board clock cannot serve USB and
Ethernet at once ([`docs/reviews/d036-cost-study.md`](reviews/d036-cost-study.md)
section 1). The submitted build meets timing at a 22 ns clock (45.45 MHz)
at every corner, so 40 MHz is inside its sign-off.

## Pins

| Pin | Pad | Signal | Block |
|---|---|---|---|
| OUT0, OUT1 | `uo_out[0]`, `uo_out[1]` | TD+ and TD-, to the board's line driver | serializer while a frame is on the line, the thread between frames |
| IN0 | `ui[0]` | RXD, the data comparator: 1 while RD+ is above RD- | receiver, always |
| IN1 | `ui[1]` | RXC, the carrier (squelch) comparator | receiver, unless `NOCD` is set |
| IN2 | `ui[2]` | RXD delayed about 3.125 ns on the board | receiver, with `OCT = 1` |
| IN3 | `ui[3]` | RXD delayed about 6.25 ns | receiver, with `OCT = 1` |
| IN4 | `ui[7]` | RXD delayed about 9.375 ns | receiver, with `OCT = 1` |

Status pins a thread can `WAITP` on like any pin: `pin_in(13)` serializer
ready, `pin_in(14)` serializer busy, `pin_in(15)` a received data word is
waiting, `pin_in(22)` the end word is waiting. `CAPS[11]` reads 1 and
`VERSION` reads 6 when the receiver is built.

Neither block reads or writes memory. The one SRAM port carries an
instruction fetch every clock, and a block that used it would steal
fetch cycles and break the scheduling rules every timing proof rests on
(SEMANTICS 2 and 6.11). So the serializer is fed by CSR writes and the
receiver is read through a FIFO.

## Send: the serializer

One block (`src/loom_etx.v`) does the parts that must happen every half
bit: the preamble and SFD, Manchester coding at N clocks a half bit, the
CRC-32 FCS, and TP_IDL. Firmware (`firmware/eth_tx.loom`) feeds the frame
bytes as 16-bit words with `CSRW ETX_DATA`, one word every 16 slots of
which it needs about 6, pads short frames to the 60-byte minimum, keeps
the 9.6 us interframe gap, sends the normal link pulses between frames
and reports an underrun. Between frames the serializer hands TD+ and TD-
back to the thread, which sends the link pulses with deadline-latched pin
writes.

The block is also a general Manchester framer with CRC-32 at f_clk / 2N,
for any N from 1 to 16.

## Receive: what the receiver does

In plain words: the receiver watches the line, waits for a preamble,
learns where the middle of each bit falls, and then reads one bit per
middle crossing until the line goes quiet. It turns the bits into 16-bit
words, checks the CRC as they pass, and puts the words in a small FIFO.
When the frame ends it adds one **end word** that says how it ended and
whether the CRC was good. A thread reads the words with `CSRR ERX_DATA`
and stores them.

The hard part is the middle of each bit. Because the sender's clock is
not Loom's, the middle drifts, and jitter moves each crossing by up to
13.5 ns, more than a quarter of a half bit. (13.5 ns is the jitter the
receiver was judged at; "Limits" below says where the figure comes from
and why it is not a conformance claim.) Two ideas make it work at 40 MHz:
eight samples a clock, and a phase-tracking loop that judges the middle
from the extremes of many crossings rather than from any single one.

```
 board              chip: the receiver (src/loom_erx.v)                    a thread
 -----              -----------------------------------                    --------
 RXD  -> IN0 ui[0] -+
 RXD1 -> IN2 ui[2] -+  sampler: each input on the     phase loop:
 RXD2 -> IN3 ui[3] -+  rising and falling edge,  -->  hunt, lock (midrange),
 RXD3 -> IN4 ui[7] -+  8 samples a clock              blocks, RDO, RFRQ
                                                             |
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
                                                             +--> pin_in(15): data word at head
                                                             +--> pin_in(22): end word at head
 RXC  -> IN1 ui[1] --> carrier filter (RXC high in the last 8 clocks):
                       qualifies a start, ends a frame; off with NOCD
```

### Eight samples a clock

At 40 MHz one sample a clock is 25 ns apart, far too coarse to find a
crossing to the few nanoseconds the jitter budget leaves. Sampling on
both clock edges gives 12.5 ns, which was measured and still did not
close: two legal waveforms can give the same samples. So the board
provides three copies of RXD delayed by about 3.125, 6.25 and 9.375 ns,
and the chip samples all four inputs on both clock edges. That is eight
samples a clock, 3.125 ns apart, 32 to a bit:

```
 line time   q0    q1    q2    q3    q4    q5    q6    q7
             |     |     |     |     |     |     |     |
 clock      ___________________                        _____
                               |_______________________|
                               ^ falling edge          ^ rising edge
 input      RXD3  RXD2  RXD1  RXD   RXD3  RXD2  RXD1  RXD
            '--- flops clocked on ---' '-- flops clocked on --'
                 the falling edge          the rising edge
             |<--->|  each step 3.125 ns: 8 a clock, 32 a bit
```

The board helps with the sampling this way, with a cheap passive delay
line instead of a fast clock on the chip; the clock recovery itself, the
loop below, is the chip's. The order of the samples
stays right for any taps between zero and the clock's high and low times;
the figures below are for a clock at 45 to 55 % duty and each tap within
+-1 ns of nominal. The cell library has no falling-edge flop, so
synthesis puts four rising flops behind a clock inverter; each sample
then passes a second flop against metastability.

For a board without a delay line, `OCT = 0` reads RXD alone on both
edges (two samples a clock). It is meant for loopback and short cables
and holds much less jitter (see "Limits").

### The phase-tracking loop

The receiver keeps a position counter from 0 to 31 through each bit
cell. The middle of the cell is where it expects the middle crossing.
When a crossing arrives, the difference between where it was seen and
the expected middle is the **phase error**, in samples. The loop moves
the cell by one sample at a time to keep the error near zero.

```
 one bit cell, 32 samples (100 ns)
 position   0              8              16             24            31
            |..............|..............|..............|.............|
                         "before"      expected        "after"
                          sample        middle         sample
 line       ____________________________/~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
                                     crossing seen two samples early:
                                     phase error -2
```

The new part is how the loop judges the error. A crossing moved by
random jitter says little on its own, and a loop that reacts to each
crossing carries each crossing's jitter into its estimate. So the loop
judges **the midpoint of the smallest and largest error over a group of
crossings** (the midrange), not each crossing and not their mean.

- **Hunt and lock.** In the preamble the receiver counts a chain of bit
  cells with one crossing each near the expected middle. The lock takes
  41 crossings in a row, in stages (with `OCT = 1`; the rule is
  SEMANTICS 6.13.5, "Midrange lock" and "Chain rule", and the RTL uses
  the same counts):
  - *Crossing 1* starts the chain: the receiver simply places the cell
    so that this crossing is its middle.
  - *Crossings 2 to 9* pull the phase in with a simple **vote**: each
    error is added to a running total, and when the total passes a
    threshold the loop moves the cell one sample and keeps the
    remainder. The threshold starts small and grows, so the first
    crossings move the cell fast and later ones more gently.
  - *Crossings 10 to 33* (24 crossings) do not move the phase at all.
    The receiver only records the smallest and largest error, and also,
    separately, those of the rising and of the falling crossings.
    Because the 24 are consecutive crossings of an alternating
    preamble, 12 are rising and 12 falling, so the duty-cycle offset
    below always has both directions to compare. At the 33rd the
    receiver works out the midpoint of the smallest and largest error:
    the **walk**, the number of samples the cell still has to move.
  - *Crossings 34 to 40* leave the record alone while the walk is made.
    The cell moves at the cell ends that follow, eight of them before
    the lock. A walk that lengthens a cell is made all at once at the
    next cell end; one that shortens cells moves one sample a cell, so
    up to 8 samples of it are made before the lock and the rest after.
  - *Crossing 41* locks: the receiver starts looking for the SFD.

  Why 41: SEMANTICS 6.13.7 ("Preamble") counts it against the 56
  preamble bits. The SFD must be read whole after the lock, so the lock
  can come at the SFD's first bit at the latest; that leaves 40 preamble
  bits for the hunt, and the receiver may miss up to 16 of the 56 at the
  start of a frame. In simulation on an earlier draft (0.6), 16 bits
  missed lost no frame of 3,600 at 13.5 ns, and 17 missed lost 2,714 of
  3,600 even at 12.5 ns. How the first 40 crossings are shared out (9
  to start and pull in, 24 to record, 7 while the walk is made) is the
  spec's choice: apart from the 24 giving 12 of each direction, it gives
  no reason for those counts. Without the delay line (`OCT = 0`) there
  is no record or walk: every crossing after the first votes.

  Why the midrange and not the mean: under jitter that sits at one limit
  or the other at random, a run of crossings at one limit moves a mean
  as if the phase had moved. The midrange is exact once both limits have
  appeared.
- **Blocks.** After the lock the loop votes once a **block** of crossings
  (8 while searching for the SFD, 16 in the data), with the midpoint of
  the block's extremes, and that vote also teaches a **rate term**
  (`RFRQ`) that follows a steady drift between block ends. While
  searching for the SFD, a block whose smallest and largest error add up
  to more than 6 samples either way has seen only one limit of the jitter
  and does not vote. That limit of 6 is the **vote clip**.
- **Duty-cycle offset.** A line with pulse-width distortion puts every
  rising crossing early and every falling one late, or the other way.
  The receiver keeps this offset in `RDO`. At every lock it loads `RDO`
  from the preamble's record: it compares the rising and falling minima
  (`dl`) and the rising and falling maxima (`dh`), and takes the one
  nearer zero, or zero if they differ in sign. In the data, a block that
  has crossings of only one direction (a run of equal bits) subtracts
  `RDO` before it votes.

A numeric example of the offset rule, in samples. A line with a real
offset of 2 and no other jitter puts every rising crossing at +1 and
every falling one at -1: `dl = 1 - (-1) = 2`, `dh = 2`, so `RDO` is 2.
A line with no offset and two-level jitter of 4 samples puts each
crossing at +4 or -4 at random. If by chance all 12 rising crossings of
a preamble land at +4 (about 1 preamble in 2,048 for a given direction),
the rising minimum and maximum are both +4 and the falling ones are -4
and +4: `dl = 8`, `dh = 0`, so the rule loads 0, which is right. The mean
of the two would load 4, a whole jitter amplitude off, and a frame of
equal bits would never correct it.

At every lock the rate term is halved, so the first frame from a new
sender does not start with the last sender's drift at full strength.

### Deciding a bit, the SFD and the end of a frame

Each bit cell has a sample about a quarter bit before the middle and one
about a quarter bit after it. If they differ, the bit is the value after
the middle. If they are equal, there was no middle crossing: a **missing
transition**. Before the SFD that is a false start, and the receiver
hunts again. After the SFD it is the normal end of a frame, since the
line goes to TP_IDL after the last bit.

Once locked, the receiver shifts bits into an 8-bit register until it
reads the SFD. After it, each bit goes into a 16-bit word and through the
CRC-32 (the serializer's polynomial, in a register of its own). At every
octet boundary the block notes whether the CRC register holds the
good-frame residue.

A frame ends in one of three ways, recorded in the end word's `CAUSE`:
a missing transition (0), the carrier lost for 8 clocks (1), or firmware
writing `ERX_CTRL` during the frame (2). The end word also carries
`DRIB` (bits after the last whole octet), `ONE` (the last word holds one
byte), `FCSOK`, `WLOST` (a data word of this frame was dropped) and
`LONG` (more than 1518 octets, a report only). Firmware applies 802.3's
dribble-bit rule: it cuts the frame to its last whole octet and checks
the FCS there.

The FIFO has four 16-bit entries. A data word is accepted only while
fewer than three are full, so there is always room for the end word: a
slow reader loses data words but still learns where the frame ended.

### One clock in closed form

The rules above are written one sample at a time: sample 0 updates the
position counter, sample 1 reads the updated counter, and so on. Done
literally, eight steps in series took 37.1 ns at the slow corner in a
trial synthesis, against a 25 ns clock. So SEMANTICS 6.13.5a states the
same clock in **closed form**: each quantity is computed from the state at
the start of the clock and the sample's index, all eight in parallel.
For example, instead of counting up eight times, sample `i` is at
position `P + i`, where `P` is the counter at the start of the clock, and
the cell end falls at index `31 - P`. With `P = 28`, samples 0 to 3 are
positions 28 to 31, the cell ends at sample 3, and samples 4 to 7 start
the next cell. The RTL must use the closed form. The golden model has
both forms, they agreed on 1,000,000 random states, and the formal proof
ERX-12 shows the RTL's clock equals a literal sample-by-sample reference.

### Registers

| CSR | Name | What it does |
|---|---|---|
| 0x1B | `ERX_CTRL` | enable (`REN`), eight samples (`OCT`), ignore carrier (`NOCD`), hold the rate term (`FOFF`), empty the FIFO (`FLUSH`). Every write restarts the receiver |
| 0x1C | `ERX_STAT` | FIFO count, word ready, end word ready, locked, in frame, carrier, and three sticky bits: a data word dropped (`OVFL`), an end word dropped (`ELOST`), a false start |
| 0x1D | `ERX_DATA` | the word at the FIFO head; reading it pops it. Only a thread's `CSRR` pops; the host's debug window cannot |

## Firmware

| Program | What it does |
|---|---|
| `firmware/eth_tx.loom` | sends frames of up to 768 bytes before the FCS (shorter ones padded to 60), through the serializer, with link pulses between them |
| `firmware/eth_rx.loom` | 59 words. Copies each frame's words into data memory, drops the FCS, records length and status. Spends 7 slots a word, 11 at worst, of the 16 a word takes to arrive (from its listing, not measured). Keeps frames up to 768 bytes with the FCS; a longer one is reported truncated |
| `firmware/eth_echo.loom` | receive and send on one chip: one thread receives a frame, another sends it back with the two MAC addresses swapped. Frames of 64 to 512 bytes with the FCS (its buffer is half the memory, since the code of its two threads fills the other half). One buffer, no address filter |
| `firmware/tenbaset_link.loom`, `firmware/tenbaset_link_rx.loom` | send and check the normal link pulses, and the fast link pulse bursts of auto-negotiation |
| `firmware/eth_ping.loom` | a station a PC can ping (below). 359 words on two threads, written after the hardware with no change to it. Frames up to 288 bytes with the FCS |

### A station you can ping: eth_ping.loom

`eth_ping.loom` (2026-12-22) makes the chip a 10BASE-T station that a PC
can `ping`. The chip answers by itself, with no host in the loop:

- **ARP** (RFC 826). A PC that knows only an IP address broadcasts an ARP
  request asking who has it. If the address is the chip's, the program
  turns the request into a reply in place (opcode 2, the sender's fields
  moved to the target's, the chip's MAC and IP in the sender's) and sends
  it to the PC.
- **ICMP echo** (RFC 792), the packet `ping` sends. The program checks
  the IPv4 header (version 4, no options, not a fragment, protocol 1,
  addressed to the chip, a good header checksum) and that the ICMP type
  is 8 (echo request). It swaps the two MAC addresses and the two IP
  addresses, sets the type to 0 (echo reply) and sends the frame back.

How the checksums stay right without summing the packet again. The IPv4
header checksum is a ones' complement sum of the header's 16-bit words,
and a sum does not depend on the order of its terms (RFC 1071). Swapping
the source and destination addresses only moves words around, so the
header checksum is unchanged. The ICMP checksum covers the type word,
which changes from 0x0800 to 0x0000. RFC 1624 gives the update for a
changed word, HC' = ~(~HC + ~m + m'), with m the old word and m' the
new; the program applies it with one end-around carry. That matters at
the edge: a request checksum of 0xF7FF must become 0x0000, and simply
adding 0x0800 would give 0xFFFF, the "minus zero" RFC 1624 was written
to correct. The test module checks that case and its neighbours.

Its limits. The program and its data share the 512-word memory, and the
code takes 359 words, so the buffer keeps frames only up to 288 bytes
with the FCS (pings of up to 242 data bytes; a default ping is 32 or 56).
The ICMP checksum of a request is not verified (the IPv4 header checksum
is). There is no ARP cache: each reply goes to the address in the
request. Replies need the link pulses on, as in `eth_echo`. Options,
fragments and every other kind of frame are dropped. No captured
real-world frame was replayed: the test frames come from a reference
model written from the RFCs.

Its tests: `tools/tests/test_fw_ethping.py`, 10 on the model (nine
scenarios and a layout check) and 2 of 2 on the RTL (an ARP request
answered; a 32-byte ping answered byte for byte, FCS included). At gate
level, group q47 (`test_ethping_arp_request_answered`, a 64-byte ARP
request and its reply) passed on the submitted netlist with typical-corner
cell delays on 2026-12-23 (2.21 ms simulated, 1,517 s). Details are in
[firmware/README.md](../firmware/README.md#a-station-you-can-ping-eth_pingloom).

## Try the receiver

Run `scripts/quickstart.sh` once first (it makes `.venv`, the Python environment the script uses). Then one command sends a 10BASE-T frame into `firmware/eth_rx.loom` and prints what the program received:

```
bash scripts/try_eth_rx.sh                  # golden model, 1 to 5 s
bash scripts/try_eth_rx.sh --bad-crc        # the error path
bash scripts/try_eth_rx.sh --echo           # eth_echo.loom sends the frame back
bash scripts/try_eth_rx.sh --rtl            # the same on the Verilog in src/
bash scripts/try_eth_rx.sh --trace DIR      # also a pin trace of the frame start
```

The frame comes from the IEEE 802.3 reference transmitter in the tests (`tools/protomodels/ethernet_tx_ref.py`), after link pulses and noise, with 13.5 ns of jitter. The script prints the bytes in the program's buffer and whether they equal the frame sent, `LEN`, `STATUS` with every bit named, and the received FCS against one computed with `zlib.crc32`. For the default frame it prints `LEN 64`, `STATUS 0x0010` (CRC ok, normal end) and a CRC match. With `--bad-crc` it prints `STATUS 0x8000` (error, CRC not ok) and a mismatch. Other options: `--len N` (over 768 bytes shows truncation, over 1518 too long), `--slow-reader` (FIFO overflow), `--text`, `--jitter-ns`, `--seed`; `--help` lists them.

Measured on a laptop in WSL on 2026-12-15: 1 to 5 s on the golden model for the default frame, `--bad-crc` and `--echo` (up to 6 s for a 1,600-byte frame), 13 to 25 s with `--rtl` (Icarus Verilog and cocotb, the Verilog build included), and the RTL printed the same result as the model for the default frame, `--bad-crc` and `--echo`. `tools/tests/test_try_eth_rx.py` runs the model cases.

![Pin trace of a received frame's start](demo/eth_rx_frame_start.svg)

The trace (`--trace`) covers 4.4 to 7.9 us of line time: the last preamble bits, the SFD and the first data bits. Time 0 is the frame's first line crossing. The rows RXD, RXC and IN2 to IN4 are the pads as sampled at each 25 ns clock, so a delayed copy differs from RXD only at clocks where a crossing falls between the taps. The rows "bit", "locked" and "in frame" are the golden model's receiver state (the last bit decided, `RLCK`, `RFRM`), not pins. "In frame" rises just after the SFD ends.

## Limits: what it does not do

- **No analog front end.** Magnetics, termination, the line driver, the
  receive filter, both comparators and the delay line are the board's
  and outside the submission. No board was built. The board's share of
  the receive timing budget is an estimate: a 40 MHz clock at 48 to 52 %
  duty within 100 ppm, taps within +-0.5 ns, and a data comparator with
  no offset (50 mV of offset is about 2.7 ns on every crossing at the
  smallest signal 802.3 allows). The skew between the input pads is not
  known.
- **Nothing has run on silicon.**
- **Jitter, judged at 13.5 ns.** These are the figures for the design
  that was built (draft 0.12), all in simulation on the golden model.
  The full record, with earlier drafts' results and the exact words the
  project allows itself, is SEMANTICS
  [6.13.7](SEMANTICS.md#6137-consequences-derived-from-6134-to-6136).
  With the delay line (`OCT = 1`), on the grid (ten **corners**, each
  one setting of the board's clock duty, delay-tap error and clock rate;
  uniform, two-level and duty-cycle jitter; random and mixed payloads;
  64-octet frames, clock rates up to 200 ppm apart, taps within +-1 ns,
  duty 45 to 55 %; comparator offset and pad skew not modelled) no frame
  was lost at +-13.5 ns: none of 250,000 a shape from one sender and
  none of 500,000 a shape after a change of sender. At +-14.0 ns, the margin Thomas asked
  for, 1 frame of 500,000 was lost on one line (two-level jitter, change
  of sender, one corner). That loss is disclosed and not fixed: a run of
  about 18 preamble crossings at the same limit looks like a phase step,
  and the SFD is missed. A smaller vote clip (4 samples instead of 6)
  removes it but loses a frame that 6 keeps, so no setting of the clip
  fixes both.
- **A second disclosed limit.** With a real duty-cycle offset and
  two-level jitter together, about 1 preamble in 2,048 loads too small
  an offset; that should cost about 2 in 100,000 frames of equal octets
  at 6.75 ns of each (an estimate from forced-event lines, not run at a
  count that could show it).
- **Not a conformance claim.** 13.5 ns is the jitter that 802.3 clause
  14.3.1.3.1 lets the board's front end pass on to the decoder, which is
  why the receiver was judged there, but holding it in simulation is not
  conformance, because 802.3's own decoder test (7.5.2.2, 18 ns of
  random jitter) is not met: earlier drafts lost 9 to 12 frames of 4,000
  there. So this page does not say "conforms to 802.3", "compliant" or
  "meets 14.3.1.3.1".
- **Two other line shapes** (the preamble and data at opposite limits,
  and the alternating pulse widths of the 802.3d test signal) are decoded
  only to +-9.5 and +-8.5 ns.
- **`OCT = 0`** (no delay line) holds +-6.5 ns of uniform jitter and +-4
  ns of every other shape tried, and was not run at the grid's counts.
- **Not simulated at the grid's counts:** the carrier input in use, the
  rate term switched off (`FOFF = 1`), frames longer than 64 octets, and
  two threads reading the FIFO. The four falling-edge sampler flops are
  modelled as rising flops in the formal proofs (see below).
- Half duplex only: no collision detection, no jabber function, no
  auto-negotiation in hardware (the link-pulse programs stay).
- Frame length is limited by data memory, and the limit is the
  program's: `eth_tx` sends up to 768 bytes before the FCS, `eth_rx`
  keeps up to 768 bytes with the FCS, and `eth_echo` echoes 64 to 512
  bytes with the FCS.

**On a hub**, where the sender can change from one frame to the next:
with the delay line (`OCT = 1`) the rate term (`RFRQ`, the loop's
estimate of how fast the sender's clock runs against Loom's) stays on,
`FOFF = 0`, because no frame was lost in simulation at +-13.5 ns after a
change of sender 400 ppm away and at +-14.0 ns only the one loss above.
Without the delay line (`OCT = 0`) a change of sender was never
measured, so firmware sets `FOFF = 1`, which holds the rate term at
zero; `FOFF = 1` is also the fallback for an `OCT = 1` segment where
the simulation result turns out not to hold.

## How it was built and checked

Both blocks followed the same method: the spec first, reviewed by a
different model; then a golden model and the RTL written by separate
agents from the spec, neither allowed to read the other; then checks
that trust neither. Who did what is in `docs/writeup/AI_USE.md`.

### Send (D-036)

| Step | Result |
|---|---|
| Spec | SEMANTICS 6.12, reviewed by a different model (Fable 5.1): 4 must-fix and 12 should-fix findings, all applied before any code |
| Golden model and RTL | written by separate agents from 6.12, neither allowed to read the other |
| Random co-simulation | 200 seeds, RTL against model every clock, no divergence; 99 of 104 coverage bins hit, the other 5 unreachable with reasons |
| Formal | ETX-1 to ETX-5 proved; ISO-1 (thread isolation) and the scheduler properties re-proved with the block in |
| Mutation | 368 mutants of the changed RTL, every one killed or justified as equivalent |
| Firmware | `eth_tx`: frames from 60 to 768 bytes decoded by a reference receiver written from IEEE 802.3, not from the spec |
| Standards check | TP_IDL, clock tolerance and link-pulse figures checked against IEEE 802.3-2022 |
| Gate level | on the submitted netlist with typical-corner cell delays (Hazel job 2790176): the `eth_tx` ARP frame, the ETX chip test and the link-pulse width and period, judged at the pads, among 74 of 74 groups passing |
| First build with the serializer | run 42552064139: 32,231 cells (+3.1 per cent), typical slack +4.73 ns at 50 MHz |

### Receive (D-037)

| Step | Result |
|---|---|
| Spec | SEMANTICS 6.13, drafts 0.1 to 0.12, ISA 0.6.0 (`ERX_CTRL`, `ERX_STAT`, `ERX_DATA`, `CAPS` bit 11). Eight reviews by a different model (Fable 5.2) found 23 must-fix problems: the first review, of draft 0.1, found 4 and stopped that design; the other seven found 19 in drafts 0.4 to 0.12, and every one was applied ([review record](reviews/d037-spec-review.md)). From draft 0.6 on, each draft's closed form was checked against its sample-by-sample rules by code written from the text alone |
| Golden model and RTL | written by separate agents from 6.13 only, neither allowed to read the other: the model in `tools/loomsim/erx.py` (73 model tests), the RTL in `src/loom_erx.v`. The draft 0.12 change was made the same way by two fresh agents. The RTL agent's own unit tests found and fixed 2 RTL bugs before the merge |
| Random co-simulation | 200 seeds, RTL against model every clock, with the receive line driven by a line source written from 802.3 (jitter, noise, link pulses, and in a quarter of the seeds unguarded `ERX_CTRL` writes): 0 divergences. 137 of 154 receiver coverage bins hit (receiver conditions the random runs were asked to reach; not the same 137 as the gate-level scenarios below); the 17 not hit are corners of internal state that ERX-12 covers formally |
| Formal | ERX-1 to ERX-14 proved unbounded (`formal/erx012.sby`, `formal/erx12_d012.sby`). ERX-12 proves the RTL's clock equal to a literal reference written from 6.13.5's sample-by-sample text. SCHED-ERX and every older group pass with the receiver in. Thread isolation (ISO-1) is now a split proof (`formal/iso_erx.sby`): a two-copy miter with each receiver cut at its ports, plus a lemma with two real receivers; five broken controls must fail and do. A review by a different model found the split sound. The four falling-edge flops are modelled as rising flops, since the tool takes one clock; no proof covers the half-cycle path. Details in `formal/README.md` |
| Mutation | 1,363 mutants of `loom_erx.v`: 1,191 killed and 172 equivalent with a written reason each, 0 open, no RTL bug found. The receiver's wiring in the core, decoder, pins and top level: 71 mutants, 65 killed and 6 equivalent |
| Model grid | the jitter grid under "Limits" ([every line, frames and losses](reviews/d037-grid.md)): 0 lost at 13.5 ns on every line; 1 of 500,000 at 14.0 ns, disclosed. The pass rule, set by Thomas, was zero frames lost at 13.5 ns at every corner and at 14.0 ns at the worst corner of each shape. On 2026-12-07 the gate was ruled passed on the 13.5 ns lines, with the one 14.0 ns loss disclosed rather than met |
| Firmware | `eth_rx`: 21 of 21 tests on the RTL (`tools/tests/test_fw_eth_rx.py`), with no divergence from the model: frames of 64 to 800 bytes, `eth_tx`'s frames looped back through a 13.5 ns jitter line, link pulses and noise between frames, 1 to 7 dribble bits with good and bad FCS, bad CRC, truncation and overflow. `eth_echo`: 5 of 5 on the RTL. The far end is a reference transmitter written from IEEE 802.3, not from the spec. The test benches drive the falling-edge value a quarter clock off each edge, so there is no race |
| Gate level | on the submitted netlist (SHA-256 9dcb8c94...d143) with its typical-corner delays, Hazel job 2790176 ([what ran, per-group results](reviews/d037-gate7.md)): 74 of 74 PHY-GL-SDF groups, 137 of 137 firmware scenarios (programs run on the gates, for the whole chip, not only the receiver; the match with the 137 coverage bins above is chance). The receiver's groups are e3 (the chip test), e4 (`eth_rx` at the jitter limit, bad FCS, overflow) and e5 (`eth_echo`). The netlist holds the clock inverter and the four falling-edge flops |
| Timing | the submitted build (Hazel job 2790134) meets setup and hold at every corner at 22 ns: slow corner setup +0.363 ns, hold +0.514 ns; typical +6.679 / +0.229; fast +6.574 / +0.067; 0 violations. The sign-off times every flop-to-flop path from the board clock, the falling-edge samplers included; the full path reports are not committed (`hardening/README.md`), so those paths are not shown one by one. One setup-only exception, on a host debug path outside the receiver, is proved false formally ([`docs/ETHERNET_BUILD.md`](ETHERNET_BUILD.md)) |
| Size | about +3,290 generic cells and +270 flops before hardening. The submitted chip has 50,136 standard cells at 57.7 % utilisation |
| Whole suite | on the merge 033939f: `loomasm --strict` 186 of 186 programs clean, Verilator lints 0, tools suite 3,726 passed and 1 skipped (one known worktree-only failure that passes from the main checkout). CI on `main` 033939f: gds 49629084110 (packaging and hosted precheck), docs 49629084092 and formal 49629084148 pass; test 49629084090 (808 of 808 cocotb tests) and lint 49629084119 passed. CI on `erx` 61d2da8: test 49362924625 and lint 49362924474 pass |

### What the checks found

Many of the receiver's design choices came from a check that failed:

- **Payloads.** Sweeps used random bytes until a review tried a broadcast
  address and zero padding: draft 0.8 lost 214 of 4,000 broadcast frames
  at 13.5 ns. That led to `RDO`, and to mixed payloads on every grid line.
- **A test that did not test.** A "mirrored sender" sweep had flipped the
  sampler's duty, not the line's. Really mirrored, draft 0.9 lost 440 to
  760 of 800 broadcast frames. That led to loading `RDO` at every lock.
- **A noisy load.** Loading the mean of the two differences fails on 1
  preamble in 1,024. That led to the nearer-zero rule.
- **The full grid.** Draft 0.11 lost 3 frames at 14.0 ns. Two were fixed
  (halving the rate term, a vote for a block at the window edge); one is
  the disclosed limit.
- **The RTL.** Its unit tests found 2 bugs before the merge; formal found
  an unreachable state where RTL and text differ (F-8 in
  `formal/README.md`), now excluded by the proved invariant ERX-10A.
- **The build.** A wire-load estimate 1.6 to 2.4 times too low, a
  routing-guide fault, and a debug path that cannot happen in one clock:
  see [`docs/ETHERNET_BUILD.md`](ETHERNET_BUILD.md).

Records of the receiver's checks: [spec reviews](reviews/d037-spec-review.md), [jitter grid](reviews/d037-grid.md), [gate 7 at gate level](reviews/d037-gate7.md) with [its per-group results](reviews/d037-gate7-results.txt).

## Records

Serializer: the cost study (`docs/reviews/d036-cost-study.md`), the
independent spec review and the response (`docs/reviews/d036-spec-review.md`),
and the agents' questions (`docs/spec-questions/ethernet.md`). Receiver:
SEMANTICS 6.13, its review record (`docs/reviews/d037-spec-review.md`), the jitter grid (`docs/reviews/d037-grid.md`), gate 7 (`docs/reviews/d037-gate7.md`), D-037, `formal/README.md` and
`hardening/`. Older builds' numbers and run ids: `docs/AREA.md`,
`docs/VERIFICATION.md`.
