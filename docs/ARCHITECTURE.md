# Loom: a barrel-threaded protocol emulator ASIC

Status: the architecture as built. The hardware was declared complete on
2026-09-27 (D-032). One RTL fix followed on 2026-10-06 (e52759a, BUGS 11),
D-036 added the Ethernet serializer (060094f, 2026-11-13), and D-037
added the Ethernet receiver (merged 2026-12-15). D-030 planned the RTL
freeze for 2026-11-08; it was declared on 060094f's design on
2026-11-17, and 19a5513 (a `src/config.json` change from it) was the
submission until 2026-12-15. The submission is now main 033939f: the
receiver merged into that design, hardened on NC State's Hazel cluster
and packaged by gds run 49629084110 (`hardening/README.md`). 19a5513 is
kept as the tag `fallback-19a5513`. The first
version of this file (2026-09-14) set the direction; architecture by
Fable 5.1, implementation by Opus 5 and Opus 5.5, Thomas Gilbert owner.
Every change since went through `docs/DECISIONS.md`, and this file names
the decision where the design moved.

Authorities. This file describes the shape of the machine and why. Where it
and [`SEMANTICS.md`](SEMANTICS.md) differ, SEMANTICS wins and the difference
is a bug here. Encodings are in [`ISA.md`](ISA.md), generated from
`isa/isa.yaml`. Measured area and timing are in [`AREA.md`](AREA.md).

Target: Jane Street protocol emulator ASIC competition, Tiny Tapeout on IHP
`ihp-sg13cmos5l`, **8x4 tiles** (1724.16 x 710.64 um) since 2026-10-06
(D-034; until then 6x4, 1289.28 x 710.64 um, which stays the fallback),
deadline 2027-01-18. See [`PLAN.md`](PLAN.md) and
[`tt_cmos5l_facts.md`](tt_cmos5l_facts.md) (verified 2026-09-15).

## What is different about Loom

The short version, for a reader scoring the architecture. The comparison
with RP2040 PIO, TI PRU and XMOS xCORE is in the README
([How it compares](../README.md#how-it-compares)) and is not repeated here.

- **Time is a per-thread deadline, not a cycle count.** Each thread has a
  fractional tick divider, a free-running `NOW` and a deadline `TD`.
  `WAITD k` advances `TD` by `k` ticks from the previous deadline, not from
  the present, so a schedule never drifts whichever branch ran, and every
  wait can time out against the same deadline (section 6, D-003).
- **Edges land on one clock although a thread acts on one clock in four.**
  A thread has a slot every 4 clocks, so a plain `SETP` lands 0 to 3 clocks
  after its deadline. `SETP pin, v, D` stages the write instead, and the
  hardware applies it on the exact clock the deadline is reached, for any
  tick period, integer or fractional (D-016, SEMANTICS 6.10). The firmware
  runs at a quarter of the clock; its edges are placed at full clock
  resolution.
- **The assembler proves the schedule.** It walks every path between
  deadline instructions and checks the worst-case slot count against the
  budget in ticks; under `--strict` a program whose schedule can miss does
  not assemble (section 6). The exception is said plainly there: a `PUSH`
  or `POP` marked `.bounded` is taken on the author's word.
- **10 Mbit Ethernet both ways, with the bit-rate work in hardware.** A
  thread acts once every 4 clocks, and 10BASE-T has a half bit every
  50 ns, so firmware alone can neither send nor receive it (D-029). Two
  shared blocks do the line work: the serializer (SEMANTICS 6.12, D-036)
  adds the preamble, Manchester coding and the CRC-32 frame check, and
  the receiver (SEMANTICS 6.13, D-037) recovers the bit timing from the
  line, finds the start of the frame, decodes the bits, checks the
  CRC-32 and finds the end of the frame. One thread feeds or reads each
  block through CSRs (control and status registers), a 16-bit word at a
  time. The receiver takes up to 8 samples a clock: the data input and
  three copies of it delayed on the board, each read on both clock edges.
  The analog front end is on the board (section 3).
- **Data memory is the instruction memory.** `LD` and `ST` reach the one
  512-word SRAM macro through the thread's own fetch cycle, two slots each
  and no cycle of any other thread's (D-027). So a thread can receive a new
  program through its FIFO and write it over its own code while the other
  threads keep running (`firmware/hot_swap_dshot.loom`,
  [`CAPABILITY.md`](CAPABILITY.md) "Reprogramming"); the host itself writes
  the memory only while no thread runs.

The rest is familiar on purpose. Four threads in a strict round-robin
barrel is the xCORE and CDC 6600 peripheral-processor pattern, chosen
because it makes thread timing independent (section 4.1, proved by ISO-1).
The FIFOs are plain 4 x 16 queues to the host. The bit engine (shift
register, CRC, NRZI and Manchester coding, USB and CAN stuffing) is a
conventional accelerator driven one instruction per bit; its autonomous
mode was not built (D-032), so every bit costs its thread a slot; the
fastest rate a shipped program was tested at, when D-032 was taken, is the
Manchester loopback's 2.083 Mbit/s.

## 1. What it is, in one paragraph

Loom is a tiny I/O processor whose only job is to read pins, write pins, and hit
timing. Four hardware threads share one 4-stage pipeline in strict round-robin
(a "barrel" pipeline, like XMOS xCORE or the CDC 6600 peripheral processors,
shrunk to fit a square millimetre). Every instruction takes one slot of its
own thread (`LD` and `ST` take two, D-027), there are no caches, no stalls
except explicit waits, and no branch penalty, so the timing of any program
can be read off the listing. Each thread
has a local timebase with a fractional prescaler, a deadline register that makes
periodic bit timing jitter-free, and a small "bit engine" (shift register,
programmable CRC, NRZ/NRZI/Manchester encoder, bit-stuffing) that does the
per-bit work that firmware cannot do fast enough. A SPI slave port lets a host
load programs, exchange data through per-thread FIFOs, and halt, single-step and
inspect any thread. The same host protocol drives the golden model and the
RTL simulation, and will drive the silicon (the FPGA prototype was dropped,
D-024).

## 2. Why this and not a PIO clone or a PRU clone

The README's comparison ([How it compares](../README.md#how-it-compares))
is the maintained one and adds XMOS xCORE. The table below is the
design-time view of the same question, kept for the rows it adds (timeouts,
device emulation, debug).

| Property | RP2040 PIO | TI PRU | Loom |
|---|---|---|---|
| Sequencers | 4 SMs per block, 32 shared instructions | 2 full 32-bit RISC cores | 4 threads on one pipeline, 512 shared instructions (the SRAM macro, D-020) |
| Timing model | per-instruction delay + side-set; paths balanced by hand | count cycles by hand | deadline register (`WAITD`) with fractional ticks; timing independent of the path taken |
| Data-dependent behaviour | weak (few branches, no ALU) | strong | 16-bit ALU, flags, DJNZ, CALL/RET, pin-conditional branches |
| Bit-level helpers | shifters, autopush/pull | none | shifter + CRC + NRZI/Manchester + stuffing, one instruction per bit |
| Waits with timeout | no | no | every wait can abort at the deadline and set a T flag |
| Emulating a *device* (I2C EEPROM, SPI flash, PS/2 keyboard) | awkward | fine | first-class: data memory + FIFOs + edge and level waits |
| Debug | none on-chip | JTAG | halt / step / read-write every register over the host port |

What we deliberately leave out: interrupts, memory-mapped peripherals,
multiply, a wide datapath. Everything that would make timing data-dependent
was removed.

## 3. Top level

Every box is a module in `src/` (section 14), named in brackets.

```
 TT pads                 tt_um_loom -> loom_top
                     +---------------------+     +------------------------------+
 ui_in[4]  CS_n  --->|                     |     |                              |
 ui_in[5]  SCK   --->| [loom_spi_host]     |<--->| [loom_host_ctl]              |
 ui_in[6]  MOSI  --->| SPI slave, sampled  |     | command FSM, CTRL regs,      |
 uo_out[7] MISO  <---| by clk ([loom_sync])|     | IRQ, debug mux, STEP         |
                     +---------------------+     |                              |
 uo_out[6] IRQ   <-------------------------------|                              |
                                                 +--+-------------+-------------+
                                         IMEM space |  FIFO, DEBUG|
                                                    |             v
                     +---------------------+     +--|---------------------------+
 ui_in[3:0],[7] ---->| [loom_pins]         |     |  |  [loom_core] 4 threads    |
   IN0..4            | 13-pin sync         |<--->|  |  F D X W, a slot / 4 clk  |
 uo_out[5:0] <-------| ([loom_sync]),      |     |  |  [loom_decode] x2         |
   OUT0..5           | PIN_OUT, PIN_OE,    |     |  |  [loom_regfile] 4x8x16    |
 uio[7:0]  <-------->| OD_MASK, pad gating |     |  |  [loom_alu]               |
   BIDIR0..7         +---------------------+     |  |  [loom_timer] NOW, TD     |
                                                 |  |  [loom_be] x4 (per thread)|
                     +---------------------+     |  |  [loom_fifo] x8 INQ, OUTQ |
 TD+, TD- through <--| [loom_etx] Ethernet |<----|  |                           |
 the pins' OUT0, 1   | serializer (6.12)   | CSR |  |                           |
                     +---------------------+     |  |                           |
 RXD, RXC, RXD1..3 ->| [loom_erx] Ethernet |---->|  |                           |
 on IN0, IN1, IN2..4 | receiver (6.13)     | CSR,|  |                           |
                     | 4 x 16 FIFO         | pins|  |                           |
                     +---------------------+     +--|-----------+---------------+
                                                    |           | fetch, LD/ST
                                                 +--v-----------v---------------+
                                                 | [loom_imem] one port ->      |
                                                 | [loom_imem_macro] 512x16 SRAM|
                                                 +------------------------------+
```

The host's IMEM access and the core's fetch share the macro's single port;
the host may use it only while no thread runs or steps (SEMANTICS 7). The
FIFOs and the debug registers live in the core and the host reaches them
through `loom_host_ctl`.

The two Ethernet blocks are shared by the four threads, and one thread
at a time owns each (section 7, SEMANTICS 6.12.7, 6.13.8). Neither reads memory or
has a host register; the one SRAM port carries a fetch every clock, so
both are fed or read through CSRs from the thread's own slots.

- `loom_etx`, the serializer (D-036): the thread writes 16-bit words to
  `ETX_DATA`; the block adds the preamble and start-of-frame delimiter,
  Manchester-codes the bits at 10 Mbit/s from a 40 MHz clock, appends
  the CRC-32 frame check sequence and ends the frame with TP_IDL. It
  drives TD+ and TD- on `uo_out[1:0]` while a frame is on the line;
  between frames those pads are `PIN_OUT` again, where firmware sends the
  link pulses. Status pins `pin_in(13)` ready and `pin_in(14)` busy.
- `loom_erx`, the receiver (D-037): it samples the receive line, locks a
  digital phase-tracking loop to the preamble, finds the start-of-frame
  delimiter, decodes the Manchester bits, checks the CRC-32, finds the
  end of the frame (TP_IDL or loss of carrier) and delivers the frame as
  16-bit words through a 4-entry FIFO, then one end word with the
  frame's status (bad CRC, overflow, odd bit count, too long). A
  `CSRR ERX_DATA` pops the FIFO. Status pins `pin_in(15)` (a data word
  at the FIFO head) and `pin_in(22)` (the end word). With `OCT = 1` it
  takes 8 samples a clock: RXD on IN0 and three copies delayed on the
  board by about 3.125, 6.25 and 9.375 ns on IN2 to IN4, each sampled on
  both clock edges, so a 3.125 ns sampling grid at 40 MHz. With
  `OCT = 0` it takes 2 a clock, RXD on both edges, for a board without
  the delay line. The carrier (squelch) comparator's output is on IN1.
  The analog front end (magnetics, termination, the data and carrier
  comparators, the delay line) is on the board and is not part of the
  chip.

Single clock domain (`clk`, 50 MHz nominal; 40 MHz for Ethernet). Host
SCK is sampled, not used as a clock; that keeps the whole chip one clock
domain, which is what makes formal and timing closure simple. The one use
of the falling clock edge is the receiver's: four flops sample the raw
receive pads on it (SEMANTICS 6.13.2). `rst_n` is synchronous, active
low, as in the TT template.

### 3.1 Pin map (default build)

| TT pad | Loom name | Direction | Notes |
|---|---|---|---|
| ui_in[4] | HOST_CS_n | in | frames every transaction |
| ui_in[5] | HOST_SCK | in | SPI mode 0, SCK <= clk/8 |
| ui_in[6] | HOST_MOSI | in | |
| ui_in[3:0] | IN0..IN3 | in | pin index 8..11; with the Ethernet receiver enabled, `ui_in[0]` is RXD, `ui_in[1]` RXC (the carrier comparator), and with `OCT = 1` `ui_in[2]`, `ui_in[3]` are RXD1, RXD2 (RXD delayed on the board); `ui_in[0]`, `ui_in[2]`, `ui_in[3]` are also sampled at the falling clock edge (SEMANTICS 6.13.1, 6.13.2) |
| ui_in[7] | IN4 | in | pin index 12; RXD3 of the Ethernet receiver with `OCT = 1`, also sampled at the falling clock edge (SEMANTICS 6.13.2) |
| uo_out[7] | HOST_MISO | out | |
| uo_out[6] | HOST_IRQ | out | any enabled shared flag or halted thread |
| uo_out[5:0] | OUT0..OUT5 | out | pin index 16..21; `uo_out[1:0]` carry TD+ and TD- of the Ethernet serializer while it is busy, and `PIN_OUT[9:8]` otherwise (SEMANTICS 6.12.7) |
| uio[7:0] | BIDIR0..BIDIR7 | bidir | pin index 0..7, per-pin OE and open-drain mode |

The host pins are fixed by the top-level wrapper, not by firmware. They were
chosen so that on the Tiny Tapeout demo board (RP2040) the hardware SPI0
function set lands on them: GP17 CSn = ui_in[4], GP18 SCK = ui_in[5], GP19 TX =
ui_in[6], GP16 RX = uo_out[7] (verified in `docs/tt_cmos5l_facts.md` section 5),
so `machine.SPI(0)` works without PIO. The v3 demo board (RP2350B) has a
different GPIO map, where MISO is on an SPI1 pin and the rest on SPI0, so there
the host transport bit-bangs, which works on any pins. Everything else is a 5-bit "pin index" that instructions and CSRs
use uniformly:

```
index  0..7   BIDIR0..7  read, write, OE          (uio)
index  8..11  IN0..3     read only                 (ui_in[3:0])
index 12      IN4        read only                 (ui_in[7])
index 13      ETX_RDY    read only                 (Ethernet serializer RDY, SEMANTICS 6.12.7)
index 14      ETX_BUSY   read only                 (Ethernet serializer BUSY)
index 15      ERX_RDY    read only                 (Ethernet receiver RRDY: a data word at the FIFO head, SEMANTICS 6.13.4)
index 16..21  OUT0..5    write; read returns the driven value  (uo_out[5:0])
index 22      ERX_END    read only                 (Ethernet receiver REND: the end word at the FIFO head)
index 23..31  reserved
```

Register views: `PIN_IN[15:0] = {3'b0, ui_in[7], ui_in[3:0], uio_in[7:0]}`,
`PIN_OUT[15:0] = {2'b0, uo_out[5:0], uio_out[7:0]}`, `PIN_OE[7:0] = uio_oe`.

## 4. Execution model

### 4.1 Threads, slots, pipeline

- 4 hardware threads, T0..T3. One 4-stage pipeline: **F** (imem address),
  **D** (imem data returns, decode, register read), **X** (ALU, pin sample, timer
  compare, wait evaluation), **W** (register write, pin write, PC update).
- Strict round robin: thread t is in stage F when `cycle mod 4 == t`. Each
  thread issues one instruction every 4 clocks. A **slot** = 4 clocks = 80 ns at
  50 MHz. Slot rate per thread: 12.5 M instructions/s.
- Because a thread's next instruction is fetched only after its previous one
  wrote back, there are no data hazards, no forwarding, no branch prediction and
  no branch penalty. Every instruction, including a taken branch, costs exactly
  one slot.
- Wait-class instructions and blocking `PUSH`/`POP` re-issue the same PC every
  slot until their condition holds. Only that thread stalls. The condition is
  sampled once per slot in stage X, so reaction latency to an external event is
  between 1 and 2 slots, and it is the same every time for a given program.
- No thread can affect another thread's timing except through explicit shared
  state: the shared flags, the pins and the global pin CSRs (SEMANTICS 2,
  shared state visibility rule). Formal proves it: SCHED-1..3 for the
  scheduler and ISO-1, a two-copy miter proved unbounded for each thread
  ([`VERIFICATION.md`](VERIFICATION.md)).
- `LD` and `ST` are the one exception to "one slot each": they take two
  slots of their own thread and no cycle of any other's (SEMANTICS 6.11).

### 4.2 Reset and run control

After reset all threads are halted with PC = `RESET_PC[t]` (host writable,
default `t * IMEM_WORDS / 4`, D-017). The host loads instruction memory while
threads are halted, then sets bits in `RUN`. `HALT` clears the thread's RUN bit
and raises HOST_IRQ if enabled. The host can also halt, resume and single-step
(execute exactly one instruction) any thread.

Not built (closed at the M2 review, section 15 item 4, D-025; `CAPS[6]` reads 0): a
16-entry boot ROM selected by IN4 (`ui_in[7]`) high at reset that would
transmit a fixed string on OUT0 at 115200 baud, so first silicon could be
checked with nothing but a scope, for about 200 cells. First silicon is
checked through the host port instead.

## 5. Programmer's model (per thread unless stated)

| Name | Width | Meaning |
|---|---|---|
| r0..r7 | 16 | general registers; r0 is not special |
| PC | 10 | instruction address; 10 bits allow 1024 words, the macro has 512 (D-020) |
| Z, C, T | 1 each | zero, carry / not-borrow / shift-out, timeout |
| RS0, RS1 | 10 each | 2-entry hardware return stack; CALL pushes, RET pops, overflow drops the oldest |
| NOW | 16 | local time, increments once per tick |
| TD | 16 | deadline; `WAITD` adds to it and waits for it |
| SR | 16 | bit-engine shift register |
| CNT | 5 | bit-engine remaining bit count |
| CRC | 16 | bit-engine CRC accumulator |
| CSRs | see 5.1 | configuration |
| INQ | 4 x 16 | host -> thread FIFO (`POP`) |
| OUTQ | 4 x 16 | thread -> host FIFO (`PUSH`) |

Global: `SFLAGS[7:0]` shared flags, `OD_MASK[7:0]` open-drain mode per BIDIR pin,
`PIN_OUT`, `PIN_OE`, `PIN_IN`, `RUN[3:0]`, `RESET_PC[t]`, `IRQ_EN`, `IRQ_STAT`,
`ID` (read-only, 0x4C4D "LM") and `VERSION` (read-only, `{major, minor}`).
Full list and reset values: SEMANTICS 5; host addresses:
[`HOST_PROTOCOL.md`](HOST_PROTOCOL.md).

### 5.1 CSR map (accessed with `CSRR rd, csr` / `CSRW csr, rs`)

The generated table in [`ISA.md`](ISA.md#csrs) is the authority for numbers
and widths, and SEMANTICS 6.6 for access rules; this copy adds the meaning.

| # | Name | R/W | Bits | Meaning |
|---|---|---|---|---|
| 0x00 | TICK_INT | RW | 16 | integer part of tick divider (>= 1) |
| 0x01 | TICK_FRAC | RW | 8 | fractional part; tick period = (TICK_INT + TICK_FRAC/256) clocks |
| 0x02 | OUTGRP | RW | base[4:0], cnt[9:5] | `OUT` writes cnt pins starting at base (cnt 1..16) |
| 0x03 | INGRP | RW | base[4:0], cnt[9:5] | `IN` reads cnt pins starting at base |
| 0x04 | BE_CFG | RW | see 8.1 | bit-engine mode, direction, encoding, stuffing, sample phase |
| 0x05 | BE_PINS | RW | out[4:0], in[9:5] | bit-engine output pin index and input pin index |
| 0x06 | BE_RELOAD | RW | 5 | CNT reload value for auto mode (1..16); auto mode is not built (D-032), so nothing reads it |
| 0x07 | CRC_POLY | RW | 16 | polynomial, convention in 8.2 |
| 0x08 | CRC_INIT | RW | 16 | value loaded by `CRCI` |
| 0x09 | NOW | R | 16 | local time |
| 0x0A | TD | RW | 16 | deadline |
| 0x0B | FLAGS | RW | Z,C,T | |
| 0x0C | TID | R | 2 | thread id, so one program can serve several threads |
| 0x0D | SR | RW | 16 | shift register (also `LDSR`/`STSR`) |
| 0x0E | CNT | RW | 5 | remaining bits |
| 0x0F | CRC | RW | 16 | accumulator |
| 0x10 | OD_MASK | RW | 8 | global open-drain mode per BIDIR pin |
| 0x11 | PIN_OUT | RW | 16 | global raw output register |
| 0x12 | PIN_OE | RW | 8 | global raw OE register |
| 0x13 | PIN_IN | R | 16 | synchronised inputs |
| 0x14 | SFLAGS | RW | 8 | shared flags (write sets bits; use `CLR` to clear one) |
| 0x15 | HOST_IRQ | W | 1 | pulse HOST_IRQ |
| 0x16 | ETX_CFG | RW | 10 | global: Ethernet serializer config `{IDL[3:0], FCS, PRE, HALFN[3:0]}`, reset 0x01B1; written only while idle (SEMANTICS 6.12) |
| 0x17 | ETX_DATA | W | 16 | global: next frame word, low byte first; starts a frame when idle |
| 0x18 | ETX_LAST | W | 16 | global: last frame word, both bytes |
| 0x19 | ETX_LAST1 | W | 16 | global: last frame word, low byte only |
| 0x1A | ETX_STAT | RW | 5 | global: `{REF, UNDER, FDONE, RDY, BUSY}`, reset 0x0002; write 1 to clear bits 4:2 |
| 0x1B | ERX_CTRL | RW | 5 | global: Ethernet receiver control `{FOFF, FLUSH, NOCD, OCT, REN}`, reset 0; `FLUSH` (write 1) empties the FIFO and reads 0; every write restarts the receiver (SEMANTICS 6.13) |
| 0x1C | ERX_STAT | RW | 11 | global: `{FALSC, ELOST, OVFL, RCR, RFRM, RLCK, REND, RRDY, RQN[2:0]}`; write 1 to clear bits 10:8 |
| 0x1D | ERX_DATA | R | 16 | global: the receive FIFO's head word, 0 if empty; a `CSRR` pops it |

Reserved CSR numbers read 0 and ignore writes.

## 6. Time

- Each thread has a tick generator: a 16.8 fixed-point accumulator divider off
  `clk`. `TICK_INT=1, TICK_FRAC=0` gives one tick per clock. Fractional dividers
  let 50 MHz produce a 1.5 Mbit USB bit clock (33.33 clocks) with one clock of
  jitter, which USB tolerates. 10 Mbit Manchester is out of reach of the tick
  and the slots (D-029); 10BASE-T transmit is done by the serializer of
  `docs/SEMANTICS.md` 6.12 (D-036) and receive by the receiver of 6.13
  (D-037) instead (section 3, `docs/ETHERNET.md`).
- `NOW` increments on every tick and wraps at 2^16.
- `WAITD k`: `TD <= TD + k`, then stall until `NOW` has reached `TD`. "Reached" is
  the wrap-safe test `(NOW - TD) mod 2^16 < 2^15`. Because the deadline advances
  from the previous deadline and not from "now", a schedule built from `WAITD`
  never drifts, regardless of how many instructions ran in between (as long as
  fewer than k ticks' worth) or which branch was taken. This is what makes a
  UART written in five lines have zero accumulated jitter.
- Resolution of a firmware-driven edge is one slot: a thread acts only every 4
  clocks, so each edge lands 0 to 3 clocks after its deadline. It is exactly
  periodic when `k * period` is a multiple of 4 clocks, and dithers by one slot
  otherwise (432/436 clocks at a 434-clock tick, 0.5 percent of a 115200 baud
  bit). Deadline-latched pin writes give clock-exact edges for any period:
  `SETP pin, v, D` stages the write and the hardware applies it on the exact
  clock the thread's next deadline is reached, normally the one the following
  `WAITD` sets (M2, decision D-016, cycle-exact rules in `docs/SEMANTICS.md`
  6.10). The bit engine's auto mode was planned as a second way and is not
  built (D-032).
- `SETD k`: `TD <= NOW + k`. Use it to re-anchor the schedule to an external
  event (for example right after `WAITE` sees the start-bit edge; then
  `WAITD` of 1.5 bit times lands the first sample mid-bit).
- `DLY k`: stall k ticks relative to now; TD unchanged. For one-off gaps.
- Timeout: `WAITP`, `WAITE`, `WAITS`, `WAITB` take a T bit. With T=1 the wait also
  ends when `NOW` reaches `TD`; the T flag is set if that is why it ended and
  cleared otherwise. "Wait for SCL to rise, but give up at the deadline" is one
  instruction, and `BT`/`BNT` branch on the outcome.
- The assembler analyses every path between deadline instructions. A schedule
  that cannot be met (the worst-case slot count between an anchor and the next
  `WAITD k` exceeds the budget) is an **error**-level diagnostic; a path with
  an unbounded wait or a loop and no re-anchoring `SETD` is a **warning**. The
  budget from a `WAITD` anchor is `k` ticks; from a `SETD m` anchor it is
  `(m + k)` ticks less the most clocks the `SETD` can run after its tick
  (tools finding T-1, the rule since 2026-09-25). `WAITD 0` is transparent
  (it neither starts nor ends an interval). `LD` and `ST` count two slots.
  `--strict` turns every diagnostic into a failure, so a program that
  assembles under it has every deadline pair proved. The one exception is a
  `PUSH` or `POP` marked `.bounded "<reason>"`: the checker counts it as one
  slot on the author's word, and does not check the reason. The rules and
  the known limits are in
  [`tools/loomasm/README.md`](../tools/loomasm/README.md) sections 4 and 7.

## 7. Pins

- Inputs go through 2 flip-flop synchronisers, then a per-thread previous-value
  register for edge detection. Input latency to the X stage is 2 to 3 clocks
  plus slot phase.
- Pin writes (`SETP`, `OUT`, `OEP`, bit-engine output) land on the output
  register at stage W, so from the pad's point of view every thread writes at a
  fixed phase of its slot.
- Open-drain mode: if `OD_MASK[i]` is set for BIDIR i, writing 1 releases the pin
  (OE=0) and writing 0 drives low (OE=1, OUT=0). I2C firmware then looks exactly
  like push-pull firmware. Reads always return the pad value. The pads apply
  `OD_MASK` as well, so an open-drain pin never drives high whatever order
  the registers were written in (D-023, SEMANTICS 3).
- Ownership is by convention, not enforced: two threads writing the same pin get
  last-writer-wins at clock granularity, so two threads never share one pin
  as a wired-AND; a bus between two threads uses one pin each, wired
  together on the board. Firmware assigns pins to threads. A whole-program
  check in the assembler that no two threads write the same pin was
  considered and not built.
  The same convention covers the Ethernet serializer's CSRs (`ETX_CFG`,
  `ETX_DATA`, `ETX_LAST`, `ETX_LAST1`, `ETX_STAT`): one thread owns them,
  and a second writer's writes apply in commit order (SEMANTICS 6.12.7).
  It covers the Ethernet receiver's CSRs (`ERX_CTRL`, `ERX_STAT`,
  `ERX_DATA`) too, and there reads count: a `CSRR ERX_DATA` pops the FIFO,
  so one thread does every ERX access, reads included (SEMANTICS 6.13.8).
- `JP pin, v, rel` branches on a single pin. `WAITP`/`WAITE` wait on a level or
  an edge (rise, fall, any). Pattern waits on a pin *group* (mask + value, for
  I2C START = SDA falling while SCL high) are done with `WAITE` on the edge pin
  followed by `JP` on the other pin; a dedicated group-match wait was not
  built (section 15, item 5).

## 8. Bit engine (one per thread)

The bit engine owns SR, CNT, CRC and an encoder. Firmware drives it one bit
per instruction (manual mode); auto mode, below, was designed and is not
built (D-032).

**Manual mode.** `SHO` moves one bit from SR to the BE output pin (through the
encoder), updates CRC, decrements CNT. `SHI` samples the BE input pin (through
the decoder), shifts it into SR, updates CRC, decrements CNT. One slot each.
Every bit costs its thread at least one slot. The loop `SHO; WAITD 1; BNZ`
is three slots per bit, a ceiling of about 4.2 Mbit/s at 50 MHz (an
unrolled `SHO; WAITD 1` pair, 6.25 Mbit/s); the fastest rate a shipped
program is tested at is the Manchester loopback's 2.083 Mbit/s (D-032).

The encoders (NRZI, Manchester), the stuffers (USB, CAN) and the differential
output bit belong to manual mode and are M3 slice A (D-026): they are what
USB low-speed needs. At 1.5 Mbit/s a bit is 33.33 clocks, a little over
eight slots, and the manual loop uses three of them, which leaves five for
framing (SEMANTICS 6.9.1). Manchester in manual mode is two `SHO` per bit, one per
half bit, with the engine tracking the phase.

**Auto mode** (M3 slice C, D-026): **not built (D-032).** What it would
have been, as revised at the M2 review: the
engine does not run on its own datapath. When `MODE` and `TICK_SEEN` are
set, the thread's slot performs an implicit `SHO` (TX) or `SHI` (RX)
alongside its instruction, through the same X-stage logic manual mode uses.
The transmit edge is applied through the thread's deadline latch with the
next tick edge as a third fire condition, so it is clock-exact; the receive
sample is the slot's X-cycle read, a fixed few clocks after the tick, and
firmware places the tick with `SETD`. At CNT zero, TX reloads SR from INQ if
`AUTOPULL` is set and RX pushes SR to OUTQ if `AUTOPUSH` is set, through the
thread's own FIFO port. The thread supervises with `WAITB` and handles
framing. One engine action per slot, so a tick period of at least 4 clocks:
12.5 Mbit/s NRZ, about 6 Mbit/s Manchester at 50 MHz. 10 Mbit Manchester is
out of the bit engine's reach (D-029); the Ethernet serializer sends it
and the Ethernet receiver receives it (D-036, D-037, `docs/SEMANTICS.md`
6.12, 6.13). Slice C was to be built only if the routing budget of
D-025 allowed it after slices A and B. After D-031 the baseline routed over
that budget's bar, and no program needs auto mode, so `MODE` reads 0 for
good (D-032).

### 8.1 BE_CFG bits

| Bits | Field | Values |
|---|---|---|
| 0 | MODE | 0 manual; 1 would be auto (slot-injected, D-026), which is not built (D-032), so the bit reads 0 and ignores writes |
| 1 | DIR | 0 LSB first, 1 MSB first |
| 2 | RXTX | 0 transmit (drive out pin), 1 receive (sample in pin): auto mode only; `SHO` and `SHI` carry their own direction, and auto mode is not built (D-032), so it reads 0 |
| 4:3 | ENC | 0 NRZ, 1 NRZI (USB: 0 = toggle), 2 Manchester (IEEE 802.3: 0 = high-to-low), 3 reserved |
| 6:5 | STUFF | 0 none, 1 USB (a 0 after six 1s), 2 CAN (the complement after five equal bits; the stuff bit starts the next run), 3 reserved; cycle-exact rules in SEMANTICS 6.9.1 |
| 7 | INV | invert the pin sense |
| 8 | AUTOPULL / AUTOPUSH | reload from INQ (TX) or push to OUTQ (RX) at CNT==0; auto mode only, not built (D-032): reads 0 |
| 9 | CRC_EN | update CRC on data bits (stuffed bits never touch CRC) |
| 10 | DIFF | `SHO` also drives the next pin index with the complement (USB D+/D-), through the group-write path (D-026, slice A) |
| 12:11 | reserved | was PHASE; dropped at the M2 review (D-026): the sample lands a fixed few clocks after the tick and firmware places the tick |

Stuffed bits consume a tick but not a data bit and never enter SR or CRC. In
manual mode a pending stuff bit makes the next `SHO` emit the stuff bit instead
of a data bit and leave CNT unchanged; firmware never needs to know. RX
destuffing mirrors this. A stuffing violation (seven 1s in USB RX) sets the T
flag so firmware can detect EOP or a corrupt packet.

### 8.2 CRC

Serial LFSR, one data bit per update, `CRC_POLY` programmable, `CRCI` loads
`CRC_INIT`. Convention: an n-bit CRC is left-aligned in the 16-bit accumulator,
and so is its polynomial. `isa.yaml` lists presets: USB CRC5 (0x05, init
0x1F), USB CRC16 (0x8005, init 0xFFFF), CAN CRC15 (0x4599), CRC-8 SMBus (0x07),
stored in canonical n-bit form for the program to left-align
([`ISA.md`](ISA.md#crc-presets), SEMANTICS 6.9).
Ethernet FCS (CRC-32) is not covered by the 16-bit unit; a general shared
32-bit unit was not built (section 15, item 5). The Ethernet serializer
(SEMANTICS 6.12, D-036) computes the FCS in its own CRC-32 register and
appends it to every frame it sends. Beside it, the Ethernet receiver
(SEMANTICS 6.13, D-037) checks the FCS of every frame it receives in its own
CRC-32 register and reports the result in the frame's end word.

## 9. FIFOs, shared flags, host interrupt

- INQ and OUTQ are 4 x 16 per thread. Depth is a build parameter
  (`FIFO_DEPTH`, a power of two from 2 to 8); it stays 4, because a
  low-speed USB data packet is at most 8 bytes, four words (M2 review,
  section 15 item 2, D-025). `POP` stalls on empty, `PUSH` stalls on full;
  `WAITB` lets firmware poll instead (SEMANTICS 6.7).
- `SFLAGS[7:0]`: `SIG n` sets, `CLR n` clears, `WAITS n` waits for set and then
  clears atomically. The host can read and write them too. They are the only way
  threads talk to each other; there is no shared register file.
- HOST_IRQ is raised by any enabled cause: OUTQ not empty (4), INQ not
  full (4) and SFLAGS (8) in `IRQ_STAT`, thread halted (4) in `IRQ_STAT2`,
  and a thread's `CSRW HOST_IRQ` (`SWIRQ`). Level-sensitive; the host
  clears the cause, not the pin. Exact rule: SEMANTICS 6.8.

## 10. Host interface

SPI slave, mode 0, MSB first, one transaction per CS_n low period. Every
transaction is `CMD` (1 byte), `ADDR` (2 bytes), then data words as 2 bytes each,
address auto-incrementing (except in the FIFO space). Reads insert one dummy
byte after ADDR. Full definition, register map and worked examples:
[`HOST_PROTOCOL.md`](HOST_PROTOCOL.md), which is the authority.

| CMD[7] | CMD[6:4] space | Contents |
|---|---|---|
| 1 = write, 0 = read | 0 CTRL | ID, VERSION, RUN, RESET_PC, IRQ, SFLAGS, BADOP, CAPS, OD_MASK, PIN_* |
| | 1 IMEM | instruction memory, and the data image with it (D-027); only while no thread runs or steps (SEMANTICS 7) |
| | 2 DMEM | reserved, reads 0: data memory is the instruction memory (D-027) |
| | 3 FIFO | ADDR[1:0] = thread; write pushes INQ, read pops OUTQ; ADDR[8] = status |
| | 4 DEBUG | ADDR[9:8] = thread, ADDR[7:0] = register: r0..r7, PC, FLAGS, TD, NOW, SR, CNT, CRC, CSRs |
| | 5 STEP | write to ADDR = t: thread t runs exactly one slot |

The debug space is readable at any time and writable while the thread is
halted. This is what lets `tools/loomhost` compare a thread's full architectural
state against the Python golden model after every step, on the RTL and on
silicon, with one script (the FPGA prototype was dropped, D-024).

## 11. Instruction set

16-bit instructions. Fields: `rd/ra/rb` = 3-bit register numbers, `imm6/imm8`
unsigned, `rel6/rel8` signed PC-relative in instructions, `abs10` absolute,
`pin` = 5-bit pin index, `T` = timeout enable. **`isa/isa.yaml` is the single
source of truth** (D-007), at ISA 0.4.0: 64 instructions. `tools/loomisa`
generates the Verilog constants header `src/loom_isa.vh`, the decoder, the
formal decode properties and [`ISA.md`](ISA.md) from it, and CI fails if
any of them is stale; the assembler and the golden model read it directly.
The summary below is for orientation; ISA.md has every encoding, flag and
timing class, and SEMANTICS 6 the cycle-exact behaviour.

### 11.1 Summary

| Class | Mnemonics | Slots | Flags |
|---|---|---|---|
| ALU rd, ra, rb | ADD SUB AND OR XOR SHL SHR ROR | 1 | Z, C |
| ALUI rd, imm6 | ADDI SUBI ANDI ORI XORI SHLI SHRI CMPI | 1 | Z, C |
| Load imm | LDI rd, imm8 (zero-extend); LDIH rd, imm8 (high byte) | 1 | none |
| Unary | MOV NOT NEG CMP TEST REV PAR SWAP | 1 | Z, C, except MOV (none); PAR sets C to 1 when the count of 1s is odd |
| Control | JMP abs10; CALL abs10; RET; HALT | 1 | none |
| Cond. branch | BZ BNZ BC BNC BT BNT rel8 | 1 | none |
| Loop | DJNZ rd, rel8 | 1 | none |
| Pin branch | JP pin, v, rel6 | 1 | none |
| Pins | SETP pin, v [,D]; OEP pin, v; OUT ra; IN rd | 1 | none |
| Wait | WAITD imm8; WAITP pin, v [,T]; WAITE pin, e [,T]; WAITS n [,T]; WAITB c [,T]; DLY imm8 | 1 or more | T (timed forms) |
| Time, other | SETD imm8; NOP | 1 | none |
| Data | PUSH ra; POP rd | 1 or more | none |
| Bit engine | SHO; SHI; LDSR ra; STSR rd; CRCI; STCRC rd | 1 | SHO: Z; SHI: Z, T (decode or stuffing violation) |
| CSR | CSRR rd, csr; CSRW csr, ra | 1 | none (`CSRW FLAGS` writes them) |
| Flags | SIG n; CLR n | 1 | none |
| Memory (D-027) | LD rd, ra, imm5; ST rd, ra, imm5 (the instruction memory) | 2 | none |

### 11.2 Encoding and flag rules

The top four bits select the class. The encodings are in [`ISA.md`](ISA.md)
and are not repeated here: the table that stood here was the 2026-09-14
proposal that seeded `isa.yaml`, and the built encoding differs from it in
most classes. Every word that matches no instruction executes as `NOP` and
sets the thread's `BADOP` bit (SEMANTICS 9); 49,664 of the 65,536 words
decode to an instruction (ISA.md).

Flag rules: ADD sets C = carry out; SUB/CMP set C = 1 when there is no borrow
(ra >= rb unsigned); shifts set C to the last bit shifted out; logic ops clear
C. Z is set whenever the 16-bit result is zero. Only instructions marked as
setting flags touch them. `T` is set or cleared by timed waits, set by a
stuffing or Manchester violation in `SHI`, and written by `CSRW FLAGS`
(SEMANTICS 6.4, 6.9.1). These rules are the ones L1-ALU checks
([`VERIFICATION.md`](VERIFICATION.md)); ISA.md has them per instruction.

### 11.3 Assembler pseudo-ops and directives

Not listed here, to avoid a third copy: pseudo-ops (`MOV16`, `BRA`, `INC`,
`DEC`) and the symbolic operand names (`RISE/FALL/ANY`, `BE_IDLE/OUTQ_NF/
INQ_NE/TICK`) live in `isa/isa.yaml` and appear in [`ISA.md`](ISA.md); directives
(`.imem`, `.thread`, `.org`, `.equ`, `.pins`, `.word`, `.csr`, `.tick`,
`.deadline_check`, `.bounded`) and the full language are defined in
[`tools/loomasm/README.md`](../tools/loomasm/README.md). The CRC presets
are a reference table in `isa.yaml` (ISA.md, "CRC presets"); a program
writes the left-aligned value itself with `.csr CRC_POLY, ...`, as
`firmware/can_loopback.loom` does. There is no `.crc` directive and no
tick-unit literal; both were planned and not needed.

## 12. Instruction and data memory: implementation options

Instruction memory is the single biggest area item. The choice was a gate
planned for M2 (2026-10-26) and taken early, on 2026-09-18: **option 1, the
512 x 16 SRAM macro, is built** (D-020), after a smoke test took it through
the whole Tiny Tapeout cmos5l flow and precheck. Data memory is the same
macro (D-027, below). The options as they were weighed, kept because the
RTL and D-020 refer to them by number:

1. **IHP SRAM macro.** The cmos5l PDK re-exports the SG13G2 macros
   (`sg13cmos5l_sram` is a symlink to `sg13g2_sram`), and two of them are
   exactly 16 bits wide, so one word is one instruction and no lane muxing is
   needed: `RM_IHPSG13_1P_512x16_c2_bm_bist` (236.80 x 191.34 um, 45.3K um²,
   about 5 percent of the 6x4 block) and `RM_IHPSG13_1P_1024x16_c2_bm_bist`
   (236.80 x 336.46 um, 79.7K um², about 9 percent). Single port: host writes
   happen only while all threads are halted, which is already the rule. The
   1024x8 sibling has worked in SG13G2 silicon (Tiny Tapeout `tt_um_urish_sram_test`,
   2x2) and its LEF uses only Metal1..Metal4, which fits the cmos5l stack; but
   no SRAM macro had been taped out on cmos5l (as of 2026-09-15), and
   integration needs the `MACROS` block, a custom `pdn_cfg.tcl` (macro power
   pins on Metal4), abstract cells for LVS and Magic DRC disabled for the
   macro, as in that project's `src/config.json`. Details and sources:
   `docs/tt_cmos5l_facts.md` sections 3 and 11. **Built**: the 512 x 16
   macro (D-020, recipe D-021), 45,309 um² in every hardening since
   2026-09-19 (`docs/AREA.md`). Data memory was to be a second, 8-bit macro
   or flops; D-027 made it the same macro instead.
2. **Flip-flop array, 256 x 16** (built at M1). Measured: about half of the
   710K um² of placed cells and 68 percent of the flops, which puts the block
   at 79 percent utilisation with no M2 features yet (`docs/AREA.md`). Each bit
   costs a `dfrbpq_1` (49.0 um²) plus a write-enable `mux2_1` (18.1 um²).
3. **Latch array, 256 x 16**, the way Ibex builds its latch register file:
   one integrated clock gate (`lgcp_1`, 27.2 um²) per word opens that word's
   latches while a flop-held write word is stable, and each bit is a
   `dlhq_1` latch (30.8 um²) with no per-bit mux. Storage drops from about
   275K um² to about 135K um², roughly 15 percent of the core. Costs: latch
   timing in STA, a hold-safe write scheme, and Verilator/TT-lint waivers for
   intentional latches inside `loom_imem.v` only. It was the fallback had
   the macro failed the precheck; not built (D-020).
4. **Flop array 128 x 16** as the emergency fallback. Enough for UART, SPI, I2C
   and one stretch protocol at a time. Not built.

Why the macro: it turns the biggest area item into the smallest (stdcell
area fell from 710,760 to 419,165 um² and typical slack rose from +1.45 to
+6.21 ns, `docs/AREA.md`, 2026-09-18 and 2026-09-19 rows). The risk was in
flow and foundry acceptance. D-014 kept the macro preferred but gated it on
a precheck-clean run; the smoke test of D-020 (run 35377845679) gave one,
and the organisers confirmed on 2026-09-28 that a design with the IHP SRAM
macro can go on the shuttle (D-020, "Condition met"). Every hardening since
has passed precheck with it.

`loom_imem.v` puts the two built backends, `MACRO` (default) and `FLOPS`
(option 2, kept for a test build), behind one interface (`addr`, `rdata`
one cycle later, host `we/waddr/wdata`), selected by the `IMPL` parameter,
so the choice never leaks into the core. Data memory is reached through the
same port: `LD` and `ST` borrow their own thread's fetch cycle (D-027,
SEMANTICS 6.11), so there is no second memory and no arbitration. Because
the data is in the instruction memory, a thread can rewrite code that runs
next, and the host loads a data image the way it loads a program.

## 13. Clock and area budget

Clock: 50 MHz nominal (`clock_hz` in `info.yaml`). The shuttle's flow
(tt-gds-action @ttihp27a) signs off setup at every corner, so the hardening
uses `CLOCK_PERIOD` 22 ns in `src/config.json`. The submitted build (Hazel
2790134, main 033939f, `hardening/README.md`) meets setup and hold at
every corner at 22 ns (45 MHz): setup +0.363 ns at the slow corner
(1.08 V, 125 C), +6.679 ns typical, +6.574 ns fast; hold +0.514, +0.229
and +0.067 ns. That sign-off uses `src/loom.sdc`, which declares one
setup-only false path, from the instruction memory's read data to the
host debug read flops; formal property DBG-FP proves the path cannot
carry a value in one clock (`docs/VERIFICATION.md`, L5 PHY-STA). Ethernet
runs at 40 MHz, inside the sign-off. Before the receiver, 19a5513 met
45 MHz at every corner with no exception (slow +1.08 ns, typical
+8.91 ns; run 44431260638), and at 20 ns its slow corner missed by
1.24 ns even with repair after routing (run 44431260603). The earlier flow signed off the typical corner only, where
060094f closed at about 41 MHz at the slow corner (the fallback fdd16ef about
43 MHz). The first plan, closing at 16.7 ns
(60 MHz) for 10 Mbit Manchester, went with that target (D-029). USB low speed
prefers 48 MHz (32 clocks per bit); the fractional tick divider makes 50 MHz
acceptable.

As built: 50,136 standard cells plus the macro (114,989 instances with
fill and tap cells), 57.7 per cent utilisation on the 8x4 block with the
Ethernet serializer and receiver (the submission, Hazel 2790134,
`hardening/reports/misc/metrics.csv`). The receiver was about 3,290
generic cells and 270 flops before hardening. With the serializer alone
the design had 32,231 standard cells and 42.1 per cent (main 060094f,
run 43388136956, 2026-11-13; D-036). The fallback fdd16ef had
31,268 cells and 41.1 per cent (run 37547764383, 2026-10-07; D-034), against 54.8 per cent for the same design at 6x4 (run
37475045879). At 6x4, routing time rather than area bounded the design
(D-025). The FIFOs stayed 4 deep, data memory is the instruction memory
(D-027), and the boot ROM and the CRC-32 unit were not built (section 15).
`docs/AREA.md` has every hardening.

The rest of this section is the first-order estimate made before M1, kept
as the record of the budget the design was planned to. The 6x4
block is 1289.28 x 710.64 um = 0.916 mm² of die area; at the flow's 60 percent
placement density that is about 550K um² of cells. The competition brief
budgets roughly 1K cells per tile, so about 24K cells for 24 tiles before
routing and clock-tree overhead. cmos5l gives user projects one fewer routing
layer than SG13G2 (`RT_MAX_LAYER = Metal4`; TopMetal1 belongs to the TT mux),
so keep density at or below 60 percent and avoid wide buses. The plan was
no more than 16K logic cells plus the macro, or no more than 20K cells
all-flops with the trims listed under section 12. Table entries are for the
flop option:

| Block | Flops | Cells (est.) |
|---|---|---|
| Register files 4 x 8 x 16 + 2 read ports | 512 | 2000 |
| Pipeline, PCs, return stacks, flags | ~250 | 800 |
| Per-thread NOW, TD, tick divider (16+16+24) x 4 | 224 | 700 |
| ALU, shifter, REV/PAR/SWAP | 0 | 700 |
| Decode and control | ~40 | 500 |
| Bit engines x 4 (SR, CNT, CRC, poly, cfg, encoder) | ~280 | 1400 |
| FIFOs 4 x 2 x 4 x 16 | 512 | 1200 |
| Pin unit (sync, edge, OE, OD, groups) | ~120 | 600 |
| Host SPI, command FSM, address regs | ~80 | 600 |
| Debug mux and control regs | ~60 | 600 |
| Subtotal without instruction memory | ~2100 | ~9100 |
| Instruction memory, flop option 256 x 16 | 4096 | ~9500 |
| Total, flop option | ~6200 | ~18600 |

With the macro the estimate was about 9K logic cells, which looked like room
for 8-deep FIFOs, data memory, the boot ROM and the CRC-32 unit. The
estimate was low: the M1 build with the flop memory synthesised to 30,988
cells against the 18,600 above (`docs/AREA.md`, 2026-09-18), the built
design has 31,268 plus the macro against about 9K, and from M2 on routing time,
not cells, was the limit (D-025), so those extras were dropped or folded in
as the first paragraph of this section says.

## 14. Module hierarchy

As built in `src/` (checked against the instantiations on 2026-11-07;
`loom_etx` added with D-036, checked on 2026-11-15; `loom_erx` added
with D-037, checked against `src/loom_top.v` on 2026-12-15):

```
tt_um_loom.v            TT wrapper: pad mapping, host pin split, unused-signal hygiene
  loom_top.v            instantiates everything below; all parameters live here
    loom_spi_host.v     SPI slave bit layer -> byte stream with CS framing
      loom_sync.v       2-FF synchronisers for CS_n, SCK, MOSI (x3)
    loom_pins.v         pin index space, OD mode, OE, the global pin registers
      loom_sync.v       2-FF synchroniser for the 13 input pins
    loom_etx.v          Ethernet serializer (D-036): words from the ETX CSRs -> preamble, Manchester, FCS, TP_IDL on uo_out[1:0]
    loom_erx.v          Ethernet receiver (D-037): RXD samples on both edges -> phase lock, SFD, Manchester decode, CRC-32 check -> 4 x 16 FIFO read by CSR
    loom_imem.v         memory wrapper, IMPL = MACRO (built) | FLOPS (test build)
      loom_imem_macro.v the 512x16 SRAM macro behind one port (D-020)
        RM_IHPSG13_1P_512x16_c2_bm_bist  IHP macro (behavioural model for simulation)
    loom_core.v         barrel pipeline: scheduler, fetch, X, W, return stacks, data access
      loom_decode.v     generated decoder (x2: D stage and X stage)
      loom_regfile.v    4 x 8 x 16, 2 read ports, 1 write port (thread-indexed)
      loom_alu.v        16-bit ALU + shifter + REV/PAR/SWAP
      loom_timer.v      the four timebases: tick divider, NOW, TD, DT, reached logic
      loom_fifo.v       one 16-bit FIFO (x8: INQ and OUTQ per thread)
      loom_be.v         the four bit engines: SR, CNT, CRC, encoders, stuffing
    loom_host_ctl.v     command FSM, address spaces, control regs, IRQ, debug mux
```

`loom_isa.vh` is the generated constants header. No boot ROM module exists
(section 15 item 4). Every port is described in
[`INTERFACES.md`](INTERFACES.md), which must match the RTL; that is kept by
review, not by a CI check.

Coding rules: Verilog-2005 subset that Icarus, Verilator, Yosys and the
TT LibreLane flow all accept without special flags. `default_nettype none`.
No latches. One always block per register group, synchronous reset, no
initial blocks in synthesizable code. Parameters, never macros, for sizes.
Every module has a header comment stating its timing contract (which cycle
outputs change relative to inputs).

## 15. Questions raised at design time, and their answers

Every question this file opened on 2026-09-14 is closed. The numbers are
kept because other text cites them ("section 15 item 4").

1. Instruction memory: SRAM macro or flops? **Closed by D-020**
   (2026-09-18): the 512 x 16 macro, after the smoke test passed the whole
   cmos5l flow and precheck (run 35377845679); the organisers accepted the
   macro on 2026-09-28. Section 12.
2. FIFO depth, 4 or 8? **Closed at the M2 review** (2026-09-22, D-025): 4.
   A low-speed USB data packet is at most 8 bytes, four words, and depth is
   wiring.
3. Data memory: a second macro, flops, or none? **Closed by D-027**
   (2026-09-22): data memory is the instruction memory, reached by `LD`/`ST`
   as two-slot instructions through the thread's own fetch cycle. No second
   macro, no flop array.
4. Boot ROM for a scope-only first check? **Closed at the M2 review**
   (2026-09-22, D-025): not built. It is not a protocol, it is wiring, and
   the host loads programs. `CAPS[6]` reads 0.
5. Group-match wait and a shared CRC-32 unit? **Closed at the M2 review**
   (2026-09-22, D-025): neither is built. Group patterns are `WAITE` plus
   `JP` (section 7). The Ethernet serializer added later (D-036) has its own
   CRC-32 register for the frame FCS; it is not a general unit (section 8.2).
6. 6x4 or 8x4 tiles? **Closed by D-034** (adopted 2026-10-06): 8x4. The
   organisers said on 2026-09-28 to keep designing to 6x4 and treat 8x4 as
   an upgrade, and Thomas took that as the confirmation. The switch was the
   one-line `info.yaml` change with the design unchanged, and its hardening
   passed every job (run 37547764383). 6x4 stays the fallback: the same
   design passed every job there (run 37475045879).
7. Name? **Closed**: "Loom" (threads, weaving, and a Tiny Tapeout shuttle),
   in `info.yaml`, the module prefix and the docs.

Still open, and not an architecture question: the comparison of D-021's
macro placement and PDN recipe against Tiny Tapeout's reference template
for macros on cmos5l, once that template is public (D-020).
