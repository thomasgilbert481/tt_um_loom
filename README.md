![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg)

# Loom: a barrel-threaded protocol emulator ASIC

An entry for the [Jane Street protocol emulator ASIC competition](https://blog.janestreet.com/protocol-emulator-asic-competition/),
built on [Tiny Tapeout](https://tinytapeout.com) for IHP's 130 nm CMOS5L
process, 8x4 tiles (D-034). Open source, Apache-2.0.

Loom is a small programmable I/O processor for bit-level protocols. Four
hardware threads share one pipeline in strict round robin, each with its own
deadline timebase and bit engine, so firmware can bit-bang a protocol with
timing that the assembler checks before the program is loaded. A host (the
Tiny Tapeout demo board's microcontroller, or any SPI master) loads programs
and moves data through a four-pin SPI port. Two hardware blocks send
and receive 10 Mbit Ethernet (10BASE-T).

## Loom in one minute

- **It speaks wire protocols in software.** You load a short program over
  SPI and the chip becomes a UART, an I2C device, a USB mouse or a DMX
  lighting controller. It has been shown on 126 protocols.
- **It sends and receives 10 Mbit Ethernet.** The sending side is a
  serializer; the receiving side recovers the bit clock from the line,
  decodes the Manchester code (each bit is a transition in the middle of
  its 100 ns), finds the frame start and checks the CRC-32 (the frame's
  32-bit check value) in hardware. Firmware moves the frames and talks
  to the host. The board supplies the analog parts: magnetics, two
  comparators and a short delay line. The board shares the clock
  recovery: the chip's phase-tracking loop locks to the preamble, and
  the board supplies three delayed copies of the line for it to sample
  ([docs/ETHERNET.md](docs/ETHERNET.md)).
- **It handles protocols nobody planned for.** After the hardware was
  finished, programs for 116 protocols that Loom was not designed for were
  written and tested. None of them needed a change to the hardware.
- **Its timing can be read off the listing.** Four threads take turns on
  one pipeline, and each gets a turn every four clocks. Each thread has a
  deadline timer that does not drift and a bit engine for the common line
  codes. The assembler proves the timing before a program is loaded,
  apart from a few bounds a program must declare
  ([Limitations](#limitations)).
- **It is checked more than one way.** An independent model of the chip
  is compared with the RTL on every clock of random programs. Formal
  proofs cover the scheduler, thread isolation and both Ethernet blocks,
  and mutation testing scores the tests. On the submitted chip's
  gate-level netlist, with typical-corner cell delays, all 164 firmware
  scenario runs there passed (137 in the sign-off run, 27 added since,
  one of them a second run of a sign-off scenario on corrected
  firmware). Bell 103, DF1 and WWVB, written last, have not run there
  yet: their runs are pending.
- **It has not met silicon yet.** Nothing has run on hardware, and no
  Ethernet board front end was built. The chip is signed off at every
  corner at 45 MHz.

To try it, `./scripts/quickstart.sh` runs a program in half a minute, and
[docs/TRY_IT.md](docs/TRY_IT.md) takes you from there to a protocol of
your own. The detail behind each claim is further down:
[flexibility](#the-flexibility-result-in-detail),
[the stretch goals](#the-stretch-goals), [results](#results) and
[limitations](#limitations).

![Loom block diagram: an SPI host port, host control and a 512x16 SRAM around a four-thread barrel pipeline; each thread has registers, a deadline timer, a bit engine and FIFOs; one pin space and the Ethernet serializer drive the pads; the Ethernet receiver samples RXD, RXC and three delayed copies of RXD and hands words to the threads through a FIFO read by CSR](docs/demo/loom_block.svg)

Four programs written after the hardware was finished, one per thread, in
simulation: DShot600 and NEC IR (with its 38 kHz carrier) are sent while
DMX512 and a Wiegand card are read. Every edge lands on the same clock as
when that program runs alone ([docs/demo/WAVES.md](docs/demo/WAVES.md)).

![Four protocols on four threads, 1.6 to 1.7 ms](docs/demo/waves/four_zoom.svg)

### Words used below

- **Slot**: one thread's turn in the pipeline. Each thread gets one every
  four clocks, 80 ns at 50 MHz.
- **Golden model**: an independent Python model of the chip
  (`tools/loomsim`), written from `docs/SEMANTICS.md` and compared with the
  RTL on every clock.
- **`.bounded`**: a line in a program telling the deadline checker to
  accept a stated bound instead of proving it. Each one is justified in
  the program's header.
- **PHY-GL-SDF**: a firmware scenario run on the hardened gate-level
  netlist with typical-corner cell delays (`docs/VERIFICATION.md` L5).
  Counts are written "PHY-GL-SDF: N firmware scenarios with
  typical-corner cell delays".
- **CI gl_test**: the Tiny Tapeout `gl_test` job, the cocotb tests run
  on the gate-level netlist with cell models and no delays
  (`docs/VERIFICATION.md` L5, PHY-GL). Counts are written "CI gl_test:
  N passed, M skipped, no delays". It ran for the earlier builds only:
  the submitted chip's `gds` workflow packages a GDS built off GitHub
  and has no `gl_test` job, so the gate-level evidence for it is
  PHY-GL-SDF.
- **IDs**: D-nnn is a design decision (`docs/DECISIONS.md`), W-nnn a work
  item given to an agent, F-n a formal finding (`formal/README.md`), T-n a
  tools finding (`docs/VERIFICATION.md`), BUGS n a row of `docs/BUGS.md`.
- **Director**: the Claude session that runs each working session. It
  writes the briefs for the background agents, reviews and integrates
  their work, and commits ([docs/writeup/AI_USE.md](docs/writeup/AI_USE.md)).

## The idea

A protocol emulator is a tiny CPU built to bit-bang: read pins, write pins,
count time, and do it with timing you can trust. Loom does that with four
hardware threads sharing one four-stage pipeline in strict round robin.
Every instruction takes one slot of its own thread (`LD` and `ST` take two),
so the timing of a program is visible in its listing, and one thread can
never disturb another's timing.

Two things in the hardware set it apart from a PIO or PRU clone (the
comparison is [below](#how-it-compares)), and a third in how it is built:

1. **Deadline-based timing.** `WAITD k` advances a per-thread deadline by k
   ticks and waits for it, so a schedule never drifts whichever branch the
   code took, and the assembler checks statically that every deadline can
   be met. Firmware-driven edges land within one slot (four clocks) of the
   deadline; deadline-latched pin writes make them clock-exact. A staged
   edge is exact when its pair has 5 clocks of slack; `--strict` checks
   that too, and a program whose staged edge can land late must say by
   how much and why in a `.staged_late` line ([Limitations](#limitations)). Every wait
   can carry a timeout against the same deadline, so "wait for SCL to rise,
   or give up" is one instruction.
2. **Bit engines.** Each thread owns a 16-bit shift register with a bit
   counter, a programmable CRC, NRZ/NRZI/Manchester coding, USB and CAN bit
   stuffing with violation detection, and a differential output, driven one
   instruction per bit. That is what makes USB low speed reachable from
   firmware.
3. **How it is verified (not an architecture feature, but it is what
   makes the timing claims checkable).** The ISA lives in one YAML file: the
   decoder, the constants header, the ISA document and the formal decode
   properties are generated from it (CI fails if any is stale), and the
   assembler and the golden model read it directly. The RTL and the golden
   model were written from one cycle-exact contract, `docs/SEMANTICS.md`,
   by sessions that were not allowed to read each other's code. One host
   library drives the model and the RTL simulation, and will drive the
   silicon through the same calls, so a test body runs unchanged on both
   backends. The testbench is scored by mutation testing, and every bug
   verification found is in a public ledger, `docs/BUGS.md`.

## How it compares

Loom sits in a known family: programmable I/O engines that bit-bang
protocols in software with predictable timing. The closest relatives, as
their public documentation describes them:

| | RP2040 PIO | TI PRU (PRU-ICSS) | XMOS xCORE | Loom |
|---|---|---|---|---|
| Execution | 4 state machines per block, each its own program counter, sharing a 32-instruction memory | one 32-bit RISC core per PRU, single-cycle instructions | hardware threads in a round-robin pipeline | 4 hardware threads in a strict round-robin barrel, one slot every four clocks |
| Instruction set | 9 instructions, delay and side-set fields; X and Y scratch registers with decrement and compare | general-purpose RISC with an ALU | general-purpose, programmed in C and XC | 64 instructions with an ALU, 16-bit registers, a CRC unit and a bit engine (shift register, NRZI and Manchester, USB and CAN stuffing) |
| Timing model | count instructions and delay cycles | count instructions | timed ports and timestamps; a timing analyser for paths | per-thread deadline timebase: `WAITD` waits for a deadline that does not drift whichever branch ran, and `SETP pin, v, D` lands on the deadline's exact clock |
| Timing proof | none in the toolchain | none in the toolchain | separate analysis tool | under `--strict` the assembler checks every deadline statically, or the program does not assemble; the bounds a program declares instead are listed under [Limitations](#limitations) |
| Memory | 32 instructions per block | kilobytes of instruction RAM | hundreds of kilobytes per tile | 512 words of 16 bits, program and data shared |

What this means honestly: PIO is smaller and drives faster edges per pin;
the PRU and xCORE are far larger general-purpose processors. Loom's
distinct claim is the deadline timebase with clock-exact latched pin
writes and a timing proof built into the assembler, on a die the size of
a Tiny Tapeout slot; xCORE's timed ports are the nearest idea, in a much
bigger chip.

## The flexibility result in detail

The hardware was declared complete on 2026-09-27 (D-032). One RTL bug
fix followed on 2026-10-06 (BUGS 11); fdd16ef, the build before
Ethernet, has it.

The claim: after that, 157 programs for 84 protocols that nothing in
Loom was built for were written and tested on the golden model and on
fdd16ef's RTL, with no RTL change. Each protocol also has a scenario on
the gate-level netlist with cell delays. They cover avionics,
automotive, building, industrial, infrared, RC, retro-computer and
sensor buses, plus bridges between them, in 12 line-discipline
families; five of the families contain no design target at all.

The two Ethernet blocks were added later. All 157 programs ran again,
unchanged, on the RTL with the serializer and then on the RTL with the
receiver. On the submitted RTL they are part of CI `test` run
49629084090 on main 033939f, 808 of 808 passed.

Most took 15 to 70 minutes from the program's first line to green on
both backends. That clock leaves out reading the specification first
and stops at the first green run. An agent's whole session, summaries
and waiting included, is longer: median 78 minutes an item in
[AI_USE](docs/writeup/AI_USE.md).
[FLEXIBILITY](docs/FLEXIBILITY.md#three-time-measures) sets the three
measures side by side.

Ten more programs, for five more protocols, were written the same way on
the RTL of 19a5513 (the submission at the time, with the Ethernet
serializer and no receiver):

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-11-24 | MFM floppy | `mfm_write`, `mfm_read` | 25 and 13 |
| 2026-11-25 | EPC Gen2 UHF RFID, at baseband | `gen2_tag`, `gen2_reader` | about 17 and 9 |
| 2026-11-26 | IEEE 802.15.4 868 MHz BPSK PHY, at chip level | `zb868_tx`, `zb868_rx` | 24 and 22 |
| 2026-11-26 | RDS/RBDS encoder and decoder, at baseband | `rds_enc`, `rds_dec` | about 26, and about 23 to the decoder's first version |
| 2026-11-26/27 | ISO/IEC 14443 Type A (NFC-A) card and reader, at baseband, 106 kbit/s, cascade level 1 | `nfca_card`, `nfca_reader` | 39 and 21 to the shipped versions, 33 and 15 to the first RTL pass |

The last three pairs need idioms no earlier program had: direct-sequence spreading with
despreading by correlation, block sync by syndrome with no sync word,
and a collision seen by the receiver inside a bit, resolved by splitting
the cards bit by bit. The MFM writer's scenario, the Gen2
tag's Miller-4 reply, both 802.15.4 scenarios and the RDS decoder's
mid-block sync also pass on the submitted netlist with cell delays.
That makes 167 programs for 89 protocols.

Seven more were written the same way on 2026-12-15/16 on the submitted
RTL (`src/` as at 033939f): pairs for three more protocols, and a
receiver for S/PDIF, whose transmitter is one of the 157.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-15/16 | CRSF (radio-control receiver to flight controller), 420000 baud | `crsf_rx`, `crsf_tx` | 26 and about 16 to the shipped versions, 22 and about 12 to the first RTL pass |
| 2026-12-15/16 | S/PDIF receiver, 32 kHz | `spdif_rx` | 14 |
| 2026-12-16 | MIDI 1.0, 31,250 baud | `midi_in`, `midi_out` | 22, and 24 to the sender's shipped version (17 to its first RTL pass) |
| 2026-12-16 | ISO/IEC 7816-3 T=0 smart card and reader | `iso7816_card`, `iso7816_reader` | 38 and 46 to the first RTL pass at a test etu of 16 reader clocks, 88 and 81 to the final one at 8 |

A scenario for each row above has since passed on the gate-level netlist with typical-corner cell delays ([docs/VERIFICATION.md](docs/VERIFICATION.md) L5). That makes 174
programs for 92 protocols.

Three more were written the same way late on 2026-12-16 on the same
RTL: a pair for FrSky S.Port, and `ps2_device`, the device side of PS/2.
PS/2 was a design target only from the host side (`ps2_host`, which
only listens), so `ps2_device` adds a program, not a protocol.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-16 | PS/2 device (the keyboard side), both directions | `ps2_device` | 16 |
| 2026-12-16 | FrSky S.Port, 57600 baud inverted | `sport_sensor`, `sport_poller` | 27 and 24 |

A scenario for each row above has since passed on the gate-level netlist with typical-corner cell delays ([docs/VERIFICATION.md](docs/VERIFICATION.md) L5). That makes 177
programs for 93 protocols.

Four more were written the same way on 2026-12-17 on the same RTL:
pairs for two more protocols.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-17 | ccTalk (coin and note acceptor bus), 9600 baud on one open-collector line | `cctalk_host`, `cctalk_device` | 24 and 26, with the RTL on a scaled build (a 300-clock bit, not 9600 baud) |
| 2026-12-17 | Atari 8-bit SIO, 19,040 baud with the COMMAND line | `sio_device`, `sio_computer` | 61 and 53 |

The ccTalk specification itself was not read: its figures come from
secondary sources, and the programs' RTL scenarios run a bit time scaled
down to 300 clocks; only the model ran them at 9600 baud. A scenario for each row above has since passed on the gate-level netlist with typical-corner cell delays ([docs/VERIFICATION.md](docs/VERIFICATION.md) L5). That makes 181 programs for
95 protocols.

Four more were written later the same night on the same RTL: pairs for
two more protocols.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-17 | Amiga keyboard link, two open-collector lines, the keyboard clocking about 60 us a bit | `amiga_kbd`, `amiga_host` | 30 and 26 |
| 2026-12-17 | M-Bus (EN 13757-2 link layer, the meter-reading bus), 2400 baud 8E1 | `mbus_master`, `mbus_meter` | about 22 and 27, with the RTL on a scaled build (a 300-clock bit, not 2400 baud); the 2400-baud model scenarios green 74 and 79 minutes after the first line |

EN 13757-2 itself was not read: the M-Bus figures come from open
documentation (m-bus.com) and the libmbus library's constants. The
M-Bus programs' RTL scenarios run a bit time scaled down to 300 clocks;
only the model ran them at 2400 baud. The Amiga pair ran at the
signed-off 45.45 MHz clock on both backends. A scenario for each row above has since passed on the gate-level netlist with typical-corner cell delays ([docs/VERIFICATION.md](docs/VERIFICATION.md) L5). That makes 185 programs for 97
protocols.

Three more were written the next night on the same RTL: a pair for
one more protocol and one program for another.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-18 | PROFIBUS DP data link layer (FDL), 500 kbit/s 8E1 on RS-485 | `profibus_master`, `profibus_slave` | 33 and 38 |
| 2026-12-18 | LocoNet (Digitrax's model-railway bus), CSMA/CD at 60 us a bit | `loconet_node` | 18, with the RTL on a scaled build (a 640-clock bit, not 60 us) |

The PROFIBUS standards themselves were not read: the figures come from
the open pyprofibus implementation, Wikipedia and vendor help pages.
Both PROFIBUS programs ran at the real 500 kbit/s on both backends;
1.5 Mbit/s is refused by the deadline checker. The slave answers no DP
services (parameters, configuration, diagnosis), so a real DP master
would not bring it into data exchange: the programs show the layer DP
sits on, not a DP slave. The LocoNet program's RTL scenarios run a bit
scaled down to 640 clocks; only the model ran it at 60 us. It fills
nearly two quarters of the memory (the next thread must stay stopped),
and no collision between two Loom nodes was tested. A scenario for each row above has since passed on the gate-level netlist with typical-corner cell delays ([docs/VERIFICATION.md](docs/VERIFICATION.md) L5). That makes 188 programs for 99
protocols.

Four more were written later the same night on the same RTL: pairs for
two more protocols.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-18 | IBM PC/XT keyboard link, two open-collector lines, 100 us a bit | `xt_kbd`, `xt_host` | 16 and 15 |
| 2026-12-18 | Maerklin-Motorola (MM1 and MM2), the model-railway track signal, 208 us a bit | `mm_central`, `mm_decoder` | about 16 and about 15, with the RTL on a scaled build (a 16-clock tick, the line 5.68 times faster than a track) |

The IBM Technical Reference was not read: its figures come from the TMK
wiki's quotations and the open TMK converter code. The CLK high time
(about 60 us) has no source, and the keyboard's 10 ms reset threshold,
its 1 ms delay to 0xAA and the +-10 % timing of the test keyboards are
chosen figures. The computer reads DATA at the CLK fall, as TMK does;
the keyboard holds DATA long enough that a computer reading at the rise
also works. The computer holds DATA low only while its output queue is
full, where the PC holds it after every byte. The XT pair ran at the
signed-off 45.45 MHz clock and the real bit rate on both backends. For
Maerklin-Motorola no primary source could be read (the MC145026
datasheet was not fetched): the checked rules come from an open decoder,
and the 208, 26 and 182 us figures, the gap between copies, the pause
and the choice of MM2 direction bit are unchecked. The central sends no idle packet, so the host must keep
refreshing; the decoder tolerance of +-5 % is a choice, the decoder
misses a pair already under way when it starts, it does not check trit
patterns, and there are no accessory packets. Its RTL scenarios run a
scaled build; only the model ran the real 2 us tick. A scenario for each
protocol has since passed on the gate-level netlist with typical-corner
cell delays (`xt_kbd` and `mm_central`; [docs/VERIFICATION.md](docs/VERIFICATION.md) L5). That makes 192 programs for 101
protocols.

Two more were written later still that night on the same RTL: one
program each for two more protocols.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-18 | PJON over SoftwareBitBang (PJDL mode 1), a one-wire multi-master bus, 44 us data bits | `pjon_node` | about 15, with the RTL and all but one model scenario on a 128-clock tick (the bus 3.9 times faster than mode 1) |
| 2026-12-18 | HART master over Bell 202 FSK (1200 baud, 1200 and 2200 Hz tones) | `hart_master` | 23, with the RTL on 15.05 MHz and 1.90 MHz board clocks |

`pjon_node` is one node: at 295 words it fills thread 0's quarter and
runs into threads 1 and 2's, which must stay stopped. It has no random
back-off, so two Loom nodes ready together collide; retries are left to
the host; it sends only local-mode CRC8 packets of up to 10 payload
bytes and reports CRC32 frames as bad; it does not watch the line while
it pops a send command. That the end CRC covers every byte before it is
read from the PJON code, not the specification text, and the
acknowledgement value 6 from the specification's drawings. HART's
specifications are not public: the frame layout comes from an open
master library and Wikipedia, and the short address layout, the minimum
preamble, the gap between characters and every section number are
unchecked. `hart_master` sends the tone itself (thread 0) but receives
from an external demodulator (thread 1 parses bits, not the tone;
`bell202_demod` does not fit beside the parser); it keeps the carrier on
between frames, has no answer time-out or retry, and the host must
drain `OUTQ` within four bytes. Its RTL scenarios ran on a 15.05 MHz
board clock (command 0 as a tone, a scaled build with one preamble
character instead of five) and a 1.90 MHz one (an answer with a bad
check byte flagged); the 45.45 MHz scenarios ran on the model only.
`pjon_node`'s candidate scenario has since passed on the gate-level
netlist with typical-corner cell delays ([docs/VERIFICATION.md](docs/VERIFICATION.md)
L5), and so has `hart_master`'s (at its 1.90 MHz board clock). That makes 194
programs for 103 protocols.

Four more were written late that night on the same RTL: programs for
three more protocols.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-18 | SAE J1850 PWM (Ford's OBD-II bus, 41.6 kbit/s), a new physical layer beside J1850 VPW: the two share only the CRC-8 and the frame idea | `j1850_pwm` | about 17, at the real rate on every scenario |
| 2026-12-18 | OpenTherm, the thermostat to boiler link (Manchester, 1000 bit/s) | `opentherm_master`, `opentherm_slave` | 12 and 10, with the RTL on a scaled bit time (a 192-clock half bit) |
| 2026-12-18 | TI graphing-calculator link, two open-drain lines with a self-timed handshake | `tilink_node` | 11 to the first RTL pass, 29 to the shipped form |

`j1850_pwm` is one copy of the code for two nodes (threads 0 and 2); at
274 words it runs into threads 1 and 2's quarters, so threads 1 and 3
must stay stopped. SAE J1850 is not free and was not read: the timing
comes from the open avrobdii driver and other secondary pages, the
+-1 us transmit tolerances and the in-frame response starting 48 us
after the last data rise are unchecked, and the start of frame follows
avrobdii (32 us active of 48 us) where one page says 48 us. A node that
loses arbitration does not receive the winner's frame. The OpenTherm
master and slave are 139 and 141 words, so each spills past its quarter
(master thread 0, slave thread 2, threads 1 and 3 stopped). The
OpenTherm v2.2 specification is for members only and was not read:
every figure from it, and its section numbers, are unchecked; an open
library confirms the bit order, the even parity, the 750 us rule and
the 100 ms gap, but its answer time-out is 1 s, not the 800 ms the
programs use. One model scenario runs the real 1000 bit/s; the RTL runs
a scaled bit time. `tilink_node` is 212 words (120 in thread 0's
quarter, 92 in thread 2's), and a second copy runs in thread 1; the link
has no clock, so it has no deadline pairs, and its RTL scenarios run the
real link at 45.45 MHz. Its sources are the TI Link Guide and the open
libticables and libticalcs; a calculator's own time-outs are unchecked.
A test found a weakness: a released line high for less than one slot
(4 clocks) can be missed, so the node keeps both lines idle for a set
number of ticks after each byte it receives. A scenario for each of the
three has since passed on the gate-level netlist with typical-corner
cell delays (OpenTherm's on its scaled bit time;
[docs/VERIFICATION.md](docs/VERIFICATION.md) L5). That makes 198
programs for 106 protocols.

Six more were written after midnight on 2026-12-19, on the same RTL:
programs for three more protocols.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-19 | AS-Interface (AS-i), the actuator-sensor bus: Manchester-II at 166.7 kbit/s at an AS-i modem's logic side | `asi_master`, `asi_slave` | 13 and 12, at the real rate on every scenario |
| 2026-12-19 | PlayStation controller link: five lines, bytes LSB first with an /ACK handshake after each | `psx_pad`, `psx_host` | 33 and 30, at the real rate on every scenario |
| 2026-12-19 | Rotary pulse dialing: loop breaks counted at about 10 a second | `pulse_dial_tx`, `pulse_dial_rx` | 22 and 15, with the RTL on a scaled tick (80 clocks for 1 ms) |

The AS-i master (101 words) and slave (95) run together on threads 0
and 2. The standard and the AS-International specification are not
free and were not read: the timing comes from the IDT ASI4U and SAP5
modem data sheets and a Lenze manual; the master pause of 3 to 10 bit
times and the order of the fields on the wire are unchecked. The master
only sends the requests the host gives it, and the slave answers only
data exchange. `psx_pad` (115 words, thread 1) and `psx_host` (93,
thread 0) run together too. Sony published nothing; the sources are
the psx-spx reference and the open PsxNewLib driver; only the read
command 42h is done, the pad's /ACK delay has no source, and the pad
follows the clock in software, so it works up to about 700 kHz (tested
at 667 kHz; a console runs about 250 kHz). `pulse_dial_tx` (61 words)
and `pulse_dial_rx` (57) follow CEPT T/CS 49-02's break limits (written
for decadic pulsing between a PABX and the network) and the open DAHDI
driver; no source read gives the pause between digits or a figure for
contact bounce. One break ran at the real 1 ms tick on the model; the
RTL ran a scaled tick. A scenario for each of the three has since
passed on the gate-level netlist with typical-corner cell delays (pulse
dialing's on its scaled tick; [docs/VERIFICATION.md](docs/VERIFICATION.md)
L5). That makes 204 programs for 109 protocols.

The same night the frame check of the IEC 61158-2 MBP programs
(`mbp_tx`, `mbp_rx`, written 2026-11-07) was corrected. It shipped as
CRC-CCITT (0x1021), written from memory and marked unchecked; a 1992
IEC/ISA data link draft and the RevEng CRC catalogue give the
polynomial 0x1DCF (CRC-16/IEC-61158-2, residue 0xE394). Two constants
changed, no word was added, and both programs gained scenarios at the
signed-off 45.45 MHz (commit 7e69c73; firmware/README.md, "IEC 61158-2
MBP frames"). Gate 7 had run their gate-level scenario on the old
firmware; it has since passed again on the corrected programs
([docs/VERIFICATION.md](docs/VERIFICATION.md) L5).

Four more were written later on 2026-12-19, on the same RTL: programs
for two more protocols.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-19 | Somfy RTS, the radio link of Somfy's blind and awning remotes, at baseband (the data pins of 433.42 MHz on-off-keyed transmitter and receiver modules) | `somfy_tx`, `somfy_rx` | 10 and 8, with the RTL on a scaled tick (16 clocks, 214.5 times faster than a remote) |
| 2026-12-19 | Macintosh M0110 keyboard link (Mac 128K, 512K and Plus; not ADB): two open-drain lines, the keyboard always driving the clock | `m0110_kbd`, `m0110_host` | 28 and 25, at the real link rate on the RTL |

`somfy_tx` (103 words, thread 0) and `somfy_rx` (84, thread 1) run
together. Somfy publishes no specification: the figures come from the
pushstack write-up "Somfy RTS protocol", rtl_433's decoder and two
Arduino libraries. The sources disagree on the half-symbol (604 us in
the write-up and rtl_433, 640 us in the Arduino libraries): the sender
sends 604 and the receiver decodes both. They also disagree on the
wake-up pulse (the sender uses the write-up's 9415 us high and
89565 us low, not a comment in rtl_433) and on the address byte order
(the write-up's and rtl_433's); those figures are unchecked. The reference
model decodes and re-encodes four frames captured from a real remote
(rtl_433_tests, `tests/Somfy-RTS`) byte for byte, and the receiver
decodes the first of them on the RTL. The receiver has no glitch
filter: a spike inside a bit window is taken as the bit's edge. One
first frame ran at the real tick on the model only; the RTL ran a tick
214.5 times faster. `m0110_kbd` (89 words, thread 1) and `m0110_host`
(71, thread 0) run together through the board wires. No Apple document
was read first-hand: every timing comes from Apple's Macintosh
128K/512K Technical Information (page 20) as quoted on the TMK keyboard
firmware's wiki, and the command codes from TMK's `m0110.h` (Inquiry
0x10, Instant 0x14, Model 0x16, Test 0x36; the wiki's own table
disagrees), so all of them are unchecked against Apple's text. The RTL
ran the real link rate at 45.45 MHz; the two quarter-second Inquiry
waits ran on the model only, on a named 4.545 MHz board. The keyboard
has no key matrix: the host supplies the key transitions. A scenario
for each pair has since passed on the gate-level netlist with
typical-corner cell delays (Somfy's on its scaled tick;
[docs/VERIFICATION.md](docs/VERIFICATION.md) L5). That makes 208
programs for 111 protocols.

Three more were written later on 2026-12-19, on the same RTL: programs
for two more protocols.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-19 | Microchip UPDI, the one-wire program and debug link of the newer AVR microcontrollers: the programmer's side | `updi_host` | 21 to the first RTL pass, 29 to the shipped one, at 115200 baud and 45.45 MHz on the RTL |
| 2026-12-19 | Oregon Scientific v2.1, the radio link of Oregon Scientific weather sensors such as the THGR122N, at baseband (the data pins of 433.92 MHz on-off-keyed transmitter and receiver modules) | `oregon_tx`, `oregon_rx` | 18 and 13, with the RTL on a scaled tick (16 clocks, 173.4 times faster than a sensor) |

`updi_host` (127 words, thread 0's quarter) is a programmer only: the
target side is a model of an ATtiny3216's UPDI port in
`tools/protomodels/updi.py`, so it adds one program. UPDI is a
half-duplex UART on one open-drain wire (even parity, two stop bits); the
program sends the BREAK, the SYNCH byte and the instructions the PC gives
it, waits out the target's guard time, checks the target's start, parity
and stop bits and reads back every bit it sends. The sources are the
UPDI chapter (34) of the ATtiny3216/3217 data sheet, pymcuprog, pyupdi
and jtag2updi. The instruction encodings, the signature row's address
and the 24.6 ms BREAK come from the open code and are unchecked against
the data sheet. Its answer time-out is fixed at 512 bits, shorter than
the target's own at its slow clocks, and it has no high-voltage enable.
`oregon_tx` (93 words, thread 0) and `oregon_rx` (92, thread 1) run
together. Oregon Scientific publishes no specification: the figures come
from rtl_433's decoder and the "Oregon Scientific RF Protocol
Description" (the alyer document). The reference model and the receiver
decode a message captured from a real THGR122N (rtl_433_tests) nibble
for nibble. The sources disagree on the silence between the two copies
of a message (about 10.9 ms in the document, 52.2 ms in the capture) and
on a wake-up pulse (in the document, not in the capture): the sender
follows the capture, and those figures are unchecked. The receiver
decodes only the THGR122N's message length and has no glitch filter.
One copy ran at the real 1024 bit/s on the model only; the RTL ran a
tick 173.4 times faster. The UPDI programmer's scenario has passed on
the gate-level netlist ([docs/VERIFICATION.md](docs/VERIFICATION.md)
L5), and so has the Oregon Scientific receiver's, on its scaled tick
(group q27). That makes 211 programs for 113 protocols.

Three more were written later still on 2026-12-19, on the same RTL:
programs for two more protocols.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-19 | Bell 103, the 300 baud FSK modem of the dial network: the originating modem's transmitter and the answering modem's receiver | `bell103_orig`, `bell103_answer_rx` | 13 and 9, with the RTL on a time base 6.72 times faster than the real rate |
| 2026-12-19 | Allen-Bradley DF1 full duplex, the serial link of Allen-Bradley PLCs (SLC 500, MicroLogix, PLC-5) | `df1_node` | 17, with the RTL on a scaled bit of 256 clocks |

`bell103_orig` (37 words) sends 1270 Hz for a 1 and 1070 Hz for a 0 at
300 baud. It is `bell202_mod`'s software oscillator with Bell 103's
constants, a square wave that a board filter turns into a sine. Bell 202
is a different standard, so Bell 103 counts as a new protocol.
`bell103_answer_rx` (47 words) times the zero crossings from a
comparator and runs an 8N1 UART on the tone, with a framing flag. The
sources are Bell System Practices 591-014-100, ITU-T V.21 and
minimodem. No Bell 103 frequency tolerance was found, so the tests
borrow V.21's (+-6 Hz at the sender, +-12 Hz at the receiver), and that
borrowing is marked unchecked. The answering modem's transmitter
(2225/2025 Hz) is described but not written. The model ran 13 tests (two
of them check the reference model alone), two at the real rate; the RTL
ran 2 on a time base 6.72 times faster.
`df1_node` (202 words of code, 52 of data) frames messages with DLE STX
and DLE ETX, doubles DLE bytes, answers DLE ACK or DLE NAK, and sends
DLE ENQ after an ACK time-out. Its CRC-16 (CRC-16/ARC) runs on the bit
engine's CRC unit, built for USB; a test asserts the catalogue check
value 0xBB3D. Two nodes fill 508 of the 512 words, with threads 1 and
3 stopped. Rockwell's manual (publication 1770-6.5.16) could not be
downloaded (HTTP 403), so the rules come from an open driver,
reyanvaldes/Df1, cited by function, and are unchecked against the
manual. The one-byte BCC check is not built, one thread cannot watch
the line while it sends, and duplicate detection is left to the host.
The model ran 8 tests (one with no chip), one at 19200 baud; the RTL ran 5 on a
scaled bit of 256 clocks. Neither protocol has run on the gate-level
netlist yet: those runs are pending. That makes 214 programs for 115
protocols.

One more was written last on 2026-12-19, on the same RTL: a program for
one more protocol.

| Date | Protocol | Programs | Minutes to green |
|---|---|---|---|
| 2026-12-19 | WWVB, the time code of NIST's 60 kHz time signal, at baseband (the output of a receiver module, or a gate for a transmitter's power) | `wwvb_gen` | 14, with the RTL on a scaled tick (TICK 2: 2 clocks for 1 ms) |

`wwvb_gen` (128 words, all of thread 0's quarter) sends one bit a
second. At the start of each second the carrier power is reduced, and
it is restored after 0.2 s for a 0, 0.5 s for a 1 or 0.8 s for a marker.
Markers fall at seconds 0, 9, 19, 29, 39, 49 and 59, and at 60 in a
minute with a leap second. The host sends four words a minute in BCD
(minute and hour, day of year, year and DUT1, and the flags), and the
program places every digit; it does not keep time itself. Every edge
comes from the deadline-latched pin write on a 1 ms tick. DCF77
(`dcf77_gen`) is a different code, so WWVB counts as a new protocol.
The widths come from NBS Special Publication 432 (1976), section 3A.
The second-by-second bit table comes from the Wikipedia article "WWVB"
and is unchecked against NIST's own figure, and no open decoder was
read. No receiver was written, and the program makes only the logic
level, not the 60 kHz carrier. Real seconds at 45.45 MHz are 2.7 G
clocks a minute, which no simulator here runs. The model ran 6 tests
(one checks the reference model alone); one ran a minute at real
seconds on an 8 kHz board (TICK 8). The RTL ran 2 on the scaled tick
(TICK 2). Its gate-level run is pending. That makes 215 programs for
116 protocols.

Two trials looked at a newcomer's speed. One gave the author only the
porting guide and the ISA, as a newcomer would have; X10 transmit and
receive took 19 and 18 minutes ([docs/FLEXIBILITY.md](docs/FLEXIBILITY.md)).
In the other, a fresh agent playing a judge wrote a 74HC595 display
driver from [firmware/PORTING.md](firmware/PORTING.md) and
[docs/TRY_IT.md](docs/TRY_IT.md) alone, 303 s from opening the guide to
RTL green; it is in the tree as `firmware/hc595_seg7.loom`.

[docs/FLEXIBILITY.md](docs/FLEXIBILITY.md) has each program's time,
words and commit, and the runs behind these sentences;
[docs/FAMILIES.md](docs/FAMILIES.md) has each family's first program and
the idiom it needed. The full list is in
[Protocols written after the hardware was complete](#protocols-written-after-the-hardware-was-complete)
and the [table of every one](#every-post-hardware-protocol).

## Try it yourself

From a fresh clone (Linux, macOS or WSL, Python 3.10 or later):

```
./scripts/quickstart.sh
```

It runs a program on the golden model and prints PASS, in about half a
minute. Then write a protocol of your own:

```
source .venv/bin/activate
python -m tools.loomnew blink
python -m tools.loomasm --strict firmware/blink.loom -o firmware/build/blink.json --listing
python -m pytest -q tools/tests/test_fw_blink.py
```

[docs/TRY_IT.md](docs/TRY_IT.md) walks through a real one from the
scaffold, step by step.

## The submitted build

The submission is the packaged files of `main` 033939f (2026-12-15),
the merge of the receiver branch (D-037): GDS SHA-256 `18d9a515...718c`
and netlist SHA-256 `9dcb8c94...d143`, checked by the hosted precheck
in `gds` run 49629084110. Later `main` commits leave these files
unchanged; `sha256sum` against `hardening/SHA256SUMS` checks it.

Its GDS was not built on GitHub: the design does not finish routing
inside the six hours a GitHub job may run. It was hardened with
LibreLane and the IHP cmos5l PDK on NC State's Hazel computing cluster
(job 2790134), and the GDS, LEF and netlist were committed. The
organisers accepted this route in an email of 2026-12-13, paraphrased
in `docs/DECISIONS.md` (D-037 amendment). GitHub's `gds` workflow
packages the committed files with Tiny Tapeout's custom GDS action and
runs the hosted precheck, which passed (run 49629084110).
[hardening/README.md](hardening/README.md) is the build record, and
[docs/VERIFICATION.md, L5](docs/VERIFICATION.md#l5-physical) says which
commit and which cluster job names what.

The receiver added about 3,290 generic cells and 270 flops before
hardening. The one optional feature, an autonomous mode for the bit
engine, was left out (D-032): no program needs it and the routing
budget has no room for it. The earlier builds are kept as tags:
19a5513 (`fallback-19a5513`, the submission until 2026-12-15, transmit
only) and fdd16ef (`fallback-fdd16ef`, the hardware before Ethernet).
`docs/PLAN.md` has the milestones and the session log,
`docs/DECISIONS.md` the reasons for each choice, and
[docs/writeup/AI_USE.md](docs/writeup/AI_USE.md) how AI was used to
build it.

## Results

| What | Result | Where |
|---|---|---|
| Hardened, 8x4 tiles | the hardware of `main` 033939f, Hazel job 2790134 (LibreLane 3.1.0.dev8, the IHP cmos5l PDK with Tiny Tapeout's configuration, a 22 ns clock, 19.7 h on 20 CPUs): 50,136 standard cells and the SRAM macro, 57.7 % utilisation; LVS 0 errors, routing DRC 0, antenna 0; setup and hold met at all three corners with no violation (sign-off also lists 4 max-slew and 1 max-fanout design-rule violations, not fixed; `docs/VERIFICATION.md` L5); the hosted precheck on the packaged GDS passed (`gds` run 49629084110) | [hardening/README.md](hardening/README.md), `docs/AREA.md` |
| Firmware scenarios with cell delays | every protocol but three has a scenario run on the gate-level netlist with typical-corner cell delays. The three are Bell 103, Allen-Bradley DF1 and WWVB, written last on 2026-12-19: their runs are pending, and none of them has run on the gate-level netlist yet. Up to 2026-12-15 in gate 7; the sixteen groups added on 2026-12-18 (CRSF, the S/PDIF receiver, MIDI, ISO/IEC 7816-3, the PS/2 device, FrSky S.Port, ccTalk, Atari SIO, M-Bus, the Amiga keyboard link, PROFIBUS DP, LocoNet, the IBM PC/XT keyboard, Maerklin-Motorola, PJON, HART) and the eleven on 2026-12-19 (OpenTherm, SAE J1850 PWM, the TI calculator link, AS-Interface, the PlayStation controller link, pulse dialing, MBP again on its corrected frame check, Somfy RTS, the Macintosh M0110 keyboard link, the UPDI programmer and the Oregon Scientific v2.1 receiver), run on this laptop with the same netlist and the submitted build's typical-corner SDF (cells only): 27 of 27 passed. Submitted netlist (SHA-256 9dcb8c94...d143): PHY-GL-SDF: 137 firmware scenarios in 74 groups with typical-corner cell delays, all passed, the receiver's included (Hazel job 2790176). This replaces CI gl_test, which the packaging-only `gds` workflow no longer runs | [docs/VERIFICATION.md](docs/VERIFICATION.md) L5 has the list |
| Earlier hardenings | 19a5513 (the serializer, no receiver, built in CI), 060094f and the fallback fdd16ef: every row, with its run, cells, slack and gate-level results | `docs/AREA.md`, [VERIFICATION_REPORT section 6](docs/VERIFICATION_REPORT.md#6-physical-results) |
| Clock | Signed off at every corner at 45 MHz (22 ns): setup at the slow corner (1.08 V, 125 C) has +0.363 ns; typical +6.679 ns, fast +6.574 ns. The sign-off timing file `src/loom.sdc` declares one path false for setup, from the instruction memory's output to the host's debug-read register (16 flops), and a formal proof on the whole chip shows that path cannot carry a value in one cycle (`formal/dbgfp.sby`, explained in `docs/AREA.md`). 50 MHz (`info.yaml`) holds at the typical corner with about 4.7 ns to spare. Ethernet's 40 MHz is slower than the signed-off clock | [hardening/README.md](hardening/README.md), `docs/AREA.md` |
| Protocols | 234 programs in `firmware/`. 15 were written with the hardware. 215 were written after it, for protocols Loom was not designed for: 157 on fdd16ef's RTL, 10 on 19a5513's (two each for MFM floppy, EPC Gen2 RFID, IEEE 802.15.4, RDS and NFC-A), and 48 on the submitted RTL (two each for CRSF, MIDI, ISO 7816-3, FrSky S.Port, ccTalk, Atari SIO, the Amiga keyboard link, M-Bus, PROFIBUS DP, the IBM PC/XT keyboard link, Maerklin-Motorola, OpenTherm, AS-Interface, the PlayStation controller link, pulse dialing, Somfy RTS, the Macintosh M0110 keyboard link, Oregon Scientific v2.1 and Bell 103, one each for the S/PDIF receiver, the LocoNet node, the PJON node, the HART master, the SAE J1850 PWM node, the TI graphing-calculator link, the UPDI programmer, the DF1 node, the WWVB generator and the PS/2 device, whose host side is a design target). 3 drive the Ethernet blocks and were written with them (`eth_tx`, `eth_rx`, `eth_echo`), and 1 is the `hc595_seg7` trial. Each runs the same test bodies on the golden model and on the RTL through the SPI pads | `firmware/README.md`, `test/test_fw.py`, scenario counts in [Counts](docs/VERIFICATION_REPORT.md#counts) |
| RTL against an independent golden model | lockstep co-simulation compared on every clock cycle, on constrained-random programs with the host port driven during the run, in every CI run; with the receiver's line driven, 200 seeds and no divergence | `test/test_cosim.py` |
| Formal (SymbiYosys) | properties of the scheduler, FIFOs, timer, pins, SPI port, decoder and wait rule, proved for every depth (PDR or k-induction) apart from one bound checked to depth 40; thread isolation (a thread's state does not depend on what the other three run) proved for each of the four threads on a two-copy miter, with the receiver as a split proof; the serializer's and the receiver's properties (ERX-1 to ERX-14); the debug-read false path (DBG-FP). Four properties were false as first worded; each is a recorded finding, one of them a real bug | `formal/README.md` |
| Mutation testing | the receiver: 1,363 one-line faults in `loom_erx.v`, 1,191 killed and 172 documented equivalents, none open; its wiring in the rest of the chip, 71 faults, 65 killed and 6 equivalent. On 19a5513's RTL, the two modules changed since the freeze-time run: 385 faults, none open. The freeze-time run (d1ea0ac, 2026-09-29, 911 faults) found eleven test holes (closed) and one real bug (BUGS 11, fixed) | `docs/VERIFICATION.md` L7 |
| Test counts | cocotb tests on the submitted RTL, most of them through the pins: 808 of 808 passed in CI `test` run 49629084090 on main 033939f. 3,726 Python tests on the tools and the golden model passed, 1 skipped, on 033939f before the push, in eight shards ([VERIFICATION.md](docs/VERIFICATION.md#ci-matrix) has the detail of that run) | `test/`, `tools/tests/` |
| IHP SRAM macro on cmos5l | the 512x16 macro hardens and passes all nine precheck checks and the gate-level test; the recipe is written up | `docs/tt_cmos5l_facts.md` section 11 |

`docs/VERIFICATION_REPORT.md` puts the evidence together, with what each
layer would miss.

Every count in this README comes from `python -m tools.counts`; the
table, with the source of each figure, is in
[docs/VERIFICATION_REPORT.md, Counts](docs/VERIFICATION_REPORT.md#counts).

Some findings changed the design along the way:

- Firmware-driven edges land on a thread's four-clock slot grid, so at an
  arbitrary tick they dither by up to three clocks (without drift). The
  answer is a deadline-latched pin write, `SETP pin, v, D`, which lands on
  the exact clock of the deadline (D-016).
- The flop instruction memory was half the chip; the SRAM macro replaced it
  (D-020).
- Routing time, not area, bounds the design: two per cent more cells in one
  corner pushed detailed routing past GitHub's six-hour job limit. Every
  hardware change after that had to route in under four hours (D-025),
  until the receiver: it could not, so the submitted chip was hardened
  off GitHub (D-037, [hardening/README.md](hardening/README.md)).
- A formal proof found a real bug: an open-drain pin could drive high on a
  shared bus, depending on the order three registers were written in
  (`docs/BUGS.md` 5, D-023).
- The deadline checker's own rule was unsound after a `SETD`, and it hid
  real timing faults in three of the shipped programs. The rule, the three
  programs and an edge-by-edge test for each were fixed together (T-1,
  `docs/VERIFICATION.md`).

## Firmware

| Program | What | Tested at (50 MHz clock) |
|---|---|---|
| `uart_tx_fifo`, `uart_rx` | 8N1 UART | 115200 baud; 1.5625 Mbaud (TX), 781 kbaud (RX) |
| `spi_master`, `spi_slave` | SPI master and slave, modes 0 to 3 (master MSB or LSB first) | 781 kHz SCK (master), 390 kHz (slave) |
| `i2c_master` | I2C master: standard and fast mode, NACK, clock stretching, stuck-SCL timeout; every UM10204 table 10 bound measured on the pins | 100 kHz and 390.6 kHz SCL |
| `i2c_slave_eeprom` | a 24C02-style I2C EEPROM, 256 bytes | 100 and 400 kHz SCL |
| `ws2812` | WS2812B LED driver | the datasheet waveform |
| `ps2_host` | PS/2 host | 10 and 16.67 kHz device clock |
| `jtag_master` | JTAG: TAP reset and IDCODE | 781 kHz TCK |
| `swd_master` | SWD: JTAG-to-SWD switch and DPIDR | 781 kHz SWCLK |
| `can_loopback` | a CAN 2.0A node, transmitter and receiver on two threads | 500 and 125 kbit/s |
| `usb_ls_device` | a USB low-speed HID boot mouse: enumeration and an interrupt IN endpoint | 1.5 Mbit/s |
| `manchester_loopback` | Manchester transmitter and receiver on two threads | 2.083 and 1 Mbit/s |

The rates are at 50 MHz, which holds at the typical corner only. At
45 MHz, the clock signed off at every corner, the same programs and tick
settings run every rate at 0.9 times the figure shown. A slower rate is
kept by setting the tick for 45 MHz, as long as the tick stays at or
above the program's proved shortest tick (115200 baud: `TICK_INT 390`,
`TICK_FRAC 160`, `docs/info.md`).

`firmware/README.md` has the pins, sizes, proved ticks and error cases of
each; `uart_hello` and `uart_tx` are the two small demos of the first
milestone. To assemble a program and run it on the golden model:

```
python -m tools.loomasm firmware/uart_tx_fifo.loom --strict --listing
python -m tools.loomhost --model firmware/uart_tx_fifo.loom --uart-rx OUT0:32 \
    load "csr 0 TICK_INT 32" "run 0" "push 0 'Hello'" "idle 3000"
```

`docs/info.md` (the Tiny Tapeout datasheet page) shows the same on the chip.

### The stretch goals

USB low speed runs in firmware (a HID mouse that enumerates). 10 Mbit
Ethernet (10BASE-T) both sends and receives, with the line work in
hardware. Firmware alone cannot do it: at a 40 MHz clock a thread gets
one slot every 100 ns, the length of a whole bit. The split, in short:

| | Send (`eth_tx`) | Receive (`eth_rx`) |
|---|---|---|
| Chip | the serializer: preamble and start-of-frame byte, Manchester coding, CRC-32 appended, end-of-frame idle | the receiver: eight samples of the line a clock, a loop that tracks the bit phase (clock recovery), Manchester decoding, preamble lock and start-of-frame search, CRC-32 check, end of frame, error flags, a 4-word FIFO |
| Firmware | the frame bytes, padding of short frames, the gap between frames, link pulses | moves each 16-bit word to a buffer in memory, the frame length and one status word for the host |
| Board | a 40 MHz clock, a line driver, the 10BASE-T filter, magnetics, an RJ45 | magnetics, termination, a comparator for the data and a squelch comparator for the carrier, a 4-tap delay line |

`eth_echo` joins the two on two threads and sends every good frame back
with the addresses swapped, with no host in the loop. Receive is judged
at 13.5 ns of line jitter with no frame lost; at 14.0 ns one frame of
500,000 was lost. No board front end was built and nothing has run on
silicon. [docs/ETHERNET.md](docs/ETHERNET.md) has the whole design, its
limits and how it was checked.

## Protocols written after the hardware was complete

The test of a protocol emulator is the protocol nobody planned for. After
the hardware was complete (D-032) four protocols that nothing in Loom was
built for were written as firmware only, with no RTL change (D-035): each
by one agent in its own worktree on 2026-10-11, then reviewed and integrated by the director. Three more
(Wiegand, DMX512 and DShot) followed the same way on 2026-10-28. Each meets the
shipped programs' bar: `--strict` assembly (every deadline proved), a
reference model written from the specification rather than from the
firmware (where the standard is paid or there is none, from cited
secondary sources, every untraced figure marked: see
[docs/SOURCES.md](docs/SOURCES.md)), the same test bodies on the golden model and on the RTL through
the SPI pads, a timing-annotated gate-level scenario (PHY-GL-SDF) and a
header saying what hardware it reuses. From 2026-11-02 the same method
ran nightly, up to six agents at once, on protocols chosen for being
unlike anything in the design documents.

The first seven post-hardware protocols, in detail:

| Protocols | Programs (words) | Rates tested | Scenarios: model, RTL | Minutes from first line to green |
|---|---|---|---|---|
| NEC infrared | `ir_nec_tx` (71), `ir_nec_rx` (112) | 38 kHz carrier and NEC frames at 50 MHz; RTL on a 1.824 MHz board, the same waveform in microseconds | 13, 4 | 64, 56 |
| 1-Wire | `onewire_master` (157), `onewire_device` (157) | standard speed, 1 us tick, AN126 slots; also a 10-clock tick | 20, 4 | 68, 44 |
| LIN | `lin_master` (128), `lin_slave` (218) | 9600, 10417 and 19200 bit/s; a master 14 % off for the auto-baud slave | 30, 6 | 70, 29 |
| HDLC | `hdlc_loopback` (279, two threads) | 64 and 329 kbit/s NRZI; a sender up to 3 % off | 14, 6 | 53 |
| Wiegand | `wiegand_reader` (107), `wiegand_panel` (109) | SIA AC-01's 20 to 100 us pulses and 200 us to 20 ms intervals; RTL on a 5 MHz board | 27, 24 | 19, 15 |
| DMX512 | `dmx_controller` (60), `dmx_fixture` (127) | 250 kbit/s, packets up to 512 slots; a sender 2 % off, short breaks and framing errors | 14, 4 | 21, 16 |
| DShot | `dshot_tx` (65), `dshot_bidir` (154) | DShot600, 300 and 150 at 50 and 48 MHz; bidirectional DShot600 and 300 with eRPM telemetry | 19, 12 | 23, 20 |

The minutes run from each program's first line to its test passing on
both backends, one figure per program ([docs/FLEXIBILITY.md](docs/FLEXIBILITY.md),
which also gives the other two time measures and how they nest).

- **NEC infrared.** Loom has no PWM, carrier generator or pulse capture.
  The transmitter makes the 38 kHz carrier from deadline-latched pin
  writes (`SETP ... D`, built for clock-exact WS2812 pulses) on a
  fractional tick (built for UART rates). The receiver measures each mark
  and space with timed waits (built for the PS/2 and I2C timeouts) and
  re-phases its tick on every edge, the hard synchronisation built for the
  UART, CAN and Manchester receivers.
- **1-Wire.** One open-drain wire with timed slots, a reset and presence
  pulse and a binary-tree ROM search. The master and a DS18B20-style
  device reuse the open-drain BIDIR pin (built for I2C), `SETP ... D`,
  the shift register and the CRC unit (built for CAN and USB, here
  Maxim's CRC-8) and `LD`/`ST` (built for the EEPROM). The slots, the
  presence detection and application note 187's search are firmware.
- **LIN.** The car-body bus: a 13-bit break, a sync byte and a checksum
  with an end-around carry. The master reads back every bit it sends. The
  slave does not know the bus rate: it measures the sync byte with timed
  waits and `NOW` and writes its own `TICK_INT`, a divider built so the
  host could pick a rate, so the clock recovery is firmware.
- **HDLC.** Bit-stuffed frames with an FCS-16. It reuses the bit
  engine's NRZI encoder and decoder (built for USB), the CRC unit for the
  FCS and `LD`/`ST` for the frame buffers. HDLC stuffs a 0 after five 1s,
  a rule the stuffing hardware does not know (it knows USB's and CAN's),
  so the firmware inserts and removes the stuff bits and finds flags and
  aborts.
- **Wiegand.** The access-control link from a card reader to a door
  controller: a low pulse on D0 for a 0 and on D1 for a 1. Loom has no
  pulse counter on two pins and no frame timeout. The reader reuses the
  open-drain BIDIR pins (built for I2C) and `SETP ... D` (built for
  WS2812), so every pulse width and interval is exact to the clock. The
  panel measures pulses with timed waits (built for the PS/2 and I2C
  timeouts) and the tick restart (built for the UART receiver), and ends
  a frame on `NOW`; the bit count, the glitch and both-low checks and the
  26-bit parities are firmware.
- **DMX512.** The stage-lighting bus: a break, a mark after break and up
  to 512 slots at 250 kbit/s. The controller sends each 8N2 slot through
  the bit engine's shift register (built for the SPI, JTAG and SWD
  programs and the USB and CAN encoders); the fixture finds the break by
  its length with timed waits and keeps a host-set window of slots. The
  break, the timing between packets and the slot window are firmware.
- **DShot.** The digital throttle protocol between a drone's flight
  controller and its motor ESCs, which has no PWM or pulse-width encoder
  in Loom. The transmitter makes every pulse with `SETP ... D` on a
  fractional tick (built for UART rates). The bidirectional version
  releases the line and decodes the ESC's GCR telemetry with the bit
  engine's NRZI decoder (built for USB) and a 5b/4b table read with `LD`
  (built for device emulation).

Every post-hardware protocol, 116 of them in 12 families, has a row in
[the full table](#every-post-hardware-protocol) after the limitations.

A second four-at-once demo is made only of post-hardware programs, run
unchanged on the four threads (`dmx_fixture`, `dshot_tx`, `ir_nec_tx`,
`wiegand_reader`; `firmware/README.md`, "Four at once, from protocols
Loom was not designed for").

`firmware/README.md` has each program's pins, host words, proved ticks and
what it does not do; `docs/spec-questions/firmware-d035.md` has the open
questions and the decisions taken.

## Limitations

The limits that matter most come first: nothing has run on hardware,
50 MHz holds at the typical corner only (and USB needs it), Ethernet
needs a board front end that was not built, some protocols run at
baseband only, and firmware tops out near 2 Mbit/s. Smaller limits
follow.

- Nothing has run on hardware. The FPGA prototype was dropped when the design
  did not fit the board on hand (D-024), so the silicon is the first
  hardware; `docs/VERIFICATION_REPORT.md` section 2 says what stands in for
  a bench.
- 50 MHz is met at the typical corner only. Signed off at every corner,
  slow (1.08 V, 125 C) included, the chip runs at 45 MHz (22 ns).
- USB low speed needs a 50 MHz clock, so it holds at the typical corner
  only. Its tick is fixed in the program and the device samples on its
  own tick for a whole packet. The golden model passes all 12 USB tests
  from 49.95 to 50.10 MHz. At 45 MHz the program runs at 1.350 Mbit/s,
  10 per cent slow, and fails every test. No 45 MHz build passes the
  deadline checker: the step from the last data bit to the CRC needs 32
  clocks, and a 1.5 Mbit/s bit at 45 MHz has 30. A 48 MHz build
  (`TICK_INT 32`) passes the checker and all 12 tests from 47.90 to
  48.20 MHz. It is a study only, not in `firmware/`.
- 10 Mbit Ethernet needs a 40 MHz board clock, so it cannot share a
  board clock with USB (50 MHz). It also needs a board front end: for
  sending, a line driver, filter and magnetics; for receiving,
  magnetics, termination, two comparators and a 4-tap delay line on
  IN2 to IN4, which are then not free for other programs. None of that
  was built, so the receiver has run only in simulation against a
  model of the line. It is judged at 13.5 ns of jitter (no frame lost);
  at 14.0 ns one frame of 500,000 was lost. It keeps every frame (no
  address filter), and `eth_rx` keeps frames up to 768 bytes in data
  memory (`docs/ETHERNET.md`). 10 Mbit Manchester from firmware alone
  was not attempted (D-029).
- The EPC Gen2 tag and reader are 355 words each, so each runs alone and
  the two cannot share one chip (710 of 512 words). They handle one tag,
  Query and ACK only, at baseband (the RF front end is off chip), and
  the reader misses T2's 20 Tpri maximum in Miller-4 because it decodes
  after the reply ([firmware/README.md](firmware/README.md)).
- The IEEE 802.15.4 and RDS pairs work at baseband only. The 802.15.4
  pins carry chips for an external modulator (no carrier, no BPSK, no
  pulse shaping), and RDS has no 57 kHz subcarrier. The 802.15.4
  receiver is proved with 0 clocks of slack at its tick, and the 915 MHz
  band (600 kchip/s) does not fit, by arithmetic
  ([docs/CAPABILITY.md](docs/CAPABILITY.md)). The RDS decoder is 256
  words and fills thread 2's quarter, so thread 2 cannot run beside it.
  Two RDS figures are images in the standard's PDF and are from memory,
  unchecked: the biphase polarity and the 0A block 2 bit layout.
- The NFC-A card and reader work at baseband only (no 13.56 MHz
  carrier), at 106 kbit/s only (212 to 848 kbit/s answers are BPSK, which
  a count per half bit cannot see) and at cascade level 1 only (4-byte
  UIDs: the reader has 1 word free for levels 2 and 3). No ISO/IEC
  14443-4. The ISO text was not read, so five figures are from memory,
  unchecked, and marked so in the model: t1, the FDT's reference edge
  and its +0.4 us tolerance, the card's states, the split byte's parity
  and ATQA's byte order ([docs/CAPABILITY.md](docs/CAPABILITY.md),
  [firmware/README.md](firmware/README.md)).
- The bit engine has no autonomous mode (D-032): every bit costs its thread
  at least one instruction slot, so firmware protocols top out at about
  2 Mbit/s. The fastest rate a shipped program is tested at is
  2.083 Mbit/s, the Manchester loopback's.

### Smaller limits

- The I/O pads and Tiny Tapeout's multiplexer sit outside the hardened
  tile, so no simulation here includes their delays.
- Thread isolation is proved with the host's debug port quiet, and it takes
  as given that no other thread stores into the memory the thread reads.
  With the debug port in use it is false by design: the port is shared (F-4).
  With the Ethernet serializer it also takes as given that one thread owns
  the `ETX_*` registers, as `PIN_OUT` is owned by convention (SEMANTICS
  6.12.7), and with the receiver that one thread owns the `ERX_*`
  registers (6.13.8). With the receiver the proof is split in two: each
  thread's proof with the receivers cut, and a lemma that two receivers
  given the same inputs agree.
- The freeze-time mutation run took every mutant of the five small
  modules but a stratified sample of 300 of `loom_core`'s 2,252
  (`docs/VERIFICATION.md` L7), so its 99.9 % is a sample's score for
  the core. It ran on d1ea0ac's RTL (2026-09-29), which predates
  fdd16ef. On 19a5513's RTL the two modules changed since then were
  run again with the same sample size (385 mutants, none open), and the
  Ethernet serializer had its own run of 368 mutants. The receiver
  (`loom_erx.v`) was mutated in full, 1,363 mutants, with its wiring in
  the rest of the chip (71); none is open. The other modules keep the
  freeze-time result.
- "Every deadline proved" has two kinds of exception, both declared in
  the program and both read by `--strict`:
  - `.bounded`: the checker accepts a stated bound instead of proving
    it. There are 156 in 94 programs (`python -m tools.counts`, which
    also counts a declaration after a label, as in `cmd: .bounded`);
    `eth_rx` has 2 and `eth_echo` 5. Most are a `POP` just after a wait
    that found the FIFO not empty. Each is justified in its program's
    header; three are in the design-time programs (`ws2812`,
    `uart_tx_fifo`).
  - `.staged_late`: a staged edge (`SETP ... D`) can land up to
    `5 - slack` clocks late when the pair ending at the next `WAITD` has
    under 5 clocks of slack. Such a pair is an error unless its thread
    declares `.staged_late N, "reason"` with N the worst lateness (a
    wrong N is also an error); the reason is taken on trust. 19 shipped
    programs carry one (`grep -E '^\s*\.staged_late' firmware/*.loom`
    at 033939f; `eth_rx` and `eth_echo` need none). On the golden model,
    of the nine flagged up to 5 clocks, five put every edge on its tick;
    `i2s_tx` and `pdm_rx` are late by a constant 3 or 4 clocks, within
    their tolerances; `xy2_ctrl` at 2 MHz is 1 to 5 clocks late, inside
    its test's 3.5-clock band. The ten flagged by one clock are exact.
    New programs from the scaffold start with the check on
    ([docs/TRY_IT.md](docs/TRY_IT.md)).
- The deadline checker treats a subroutine called twice on one path as
  a loop with no anchor (its `RET` is context-insensitive), so such
  programs avoid `CALL`; the RDS decoder has none for that reason.
- The USB device fills the whole 512-word memory, so it runs alone. The CAN
  receiver resynchronises only at the start of a frame, so a sender must be
  within about 0.2 per cent of the bit rate.
- Thread isolation is about timing and state, not about shared pins: two
  open-drain programs started under one `RUN` that both read-modify-write
  the shared open-drain mask can erase each other's bit (`docs/BUGS.md`
  14). Programs set their bit, read it back and retry
  ([firmware/PORTING.md](firmware/PORTING.md)); a regression test covers
  all four start phases.
- Some post-hardware models rest on secondary sources where the standard
  is paid or was not readable (HDMI-CEC, ADB, joybus among them); every
  such figure is marked in the model and listed in
  [docs/SOURCES.md](docs/SOURCES.md).
- The host transfers have run only in simulation: the demo-board helper's
  own code against the RTL, the Pico bridge against a fake serial port.

## Every post-hardware protocol

One row for each protocol and bridge written after the hardware was
complete, grouped by line discipline in the order of
[docs/FAMILIES.md](docs/FAMILIES.md), which has the first program of
each family and what the later ones reused. The table has 126 rows: 116
protocols, and 10 rows of family F12 (bridges and live reprogramming).
Together they use 214 of the 215 post-hardware programs, all in
`firmware/`, each with a row (time to green, words and commit) in
[docs/FLEXIBILITY.md](docs/FLEXIBILITY.md). The one left out, `ps2_device`,
is the device side of PS/2, a design-target protocol, so it has no row
here; FAMILIES.md places it in the PS/2 row of F3.

FAMILIES.md counts more because it also places the 15 programs written
with the hardware, for 10 design-target protocols: 116 + 10 = 126
protocols and 215 + 15 = 230 programs.

Families: F1 async start-stop serial, F2 synchronous serial with a
clock line, F3 open-drain two-wire bus, F4 single-wire open-drain time
slots, F5 self-clocking line codes, F6 pulse width and position, F7
tones, FSK and PSK, F8 video and display scan, F9 parallel strobe and
handshake, F10 multi-phase motion, F11 shared bus with arbitration or
token, F12 bridges and live reprogramming.

| Family | Protocol | Programs | What is hard about it for Loom |
|---|---|---|---|
| F1 | LIN | `lin_master`, `lin_slave` | a 13-bit break, and no baud-rate detector: the slave times the sync byte with timed waits and `NOW` and writes its own `TICK_INT` |
| F1 | DMX512 | `dmx_controller`, `dmx_fixture` | a break longer than any character, found by its length with timed waits; a host-set window of up to 512 slots |
| F1 | Modbus RTU | `modbus_client`, `modbus_server` | a frame ends on 3.5 characters of silence, which no UART flags; the memory, not the timing, was the limit |
| F1 | SDI-12 | `sdi12_recorder`, `sdi12_sensor` | one wire turned round between recorder and sensor, a break before each command; the pair spills into threads 2 and 3 |
| F1 | S.BUS | `sbus_rx`, `sbus_tx` | inverted 8E2 at 100 kbit/s, frames found only by the gap between them, 16 channels of 11 bits packed across bytes |
| F1 | IO-Link COM2 | `iolink_master`, `iolink_device` | a wake-up request, then master and device take turns on one line in cycles with checksummed messages (IEC 61131-9) |
| F1 | IrDA SIR | `irda_sir_tx`, `irda_sir_rx` | UART characters sent as 3/16-bit pulses in place of NRZ levels |
| F1 | Baudot (ITA2) | `baudot_tx`, `baudot_rx` | five-bit characters with letters and figures shift states and a 1.5-unit stop element |
| F1 | IEC 62056-21 | `iec62056_client`, `iec62056_meter` | 300 baud 7E1, then both sides change baud rate inside the session (up to 19 200) |
| F1 | ISO 9141-2 K-line | `kline_tester`, `kline_ecu` | a 5-baud wake-up (2 s for one byte) before 10 400 bit/s traffic and a key-byte handshake |
| F1 | MDB/ICP | `mdb_ctrl`, `mdb_cashless` | a ninth mode bit on every character marks the address byte |
| F1 | RDM (ANSI E1.20) | `rdm_responder` | the responder turns the DMX line round and answers inside the standard's 176 us to 2 ms window; built on `dmx_fixture` |
| F1 | CRSF | `crsf_rx`, `crsf_tx` | 420000 baud at four ticks a bit; a CRC-8 defined most significant bit first, fed to the CRC unit by `SHO`s that drive no pin; 16 channels of 11 bits unpacked into a double buffer as the bytes arrive; the pair fills 500 of 512 words |
| F1 | MIDI 1.0 | `midi_in`, `midi_out` | running status, and Real-Time bytes that may arrive between the data bytes of another message; System Exclusive streamed in two-word records through a four-word OUTQ |
| F1 | ISO/IEC 7816-3 T=0 | `iso7816_card`, `iso7816_reader` | the card has no clock of its own and counts the reader's CLK for every time; on bad parity the receiver pulls the line low in the guard time and the sender repeats; the reader makes CLK on its own thread; the pair fills 492 of 512 words on three threads |
| F1 | FrSky S.Port | `sport_sensor`, `sport_poller` | one wire, inverted 8N1 at 57600 baud, turned round between poller and sensor; the pads have no inversion, so the bit engine's `INV` bit and wire-level `WAITP`/`JP` do it; byte stuffing and a folded checksum; no source states the ID check-bit formula, and the one used reproduces a library's table of 28 IDs; the poller spills into thread 2's quarter |
| F1 | ccTalk | `cctalk_host`, `cctalk_device` | one open-collector wire at 9600 baud, half duplex, every bit sent read back in its middle as an echo check; the TX pin drives an NPN transistor so reset leaves the bus free; framing by the length byte, a 50 ms limit between bytes; the specification itself was not read (secondary sources only), and the RTL scenarios run a scaled build with a 300-clock bit, not 9600 baud |
| F1 | Atari 8-bit SIO | `sio_device`, `sio_computer` | 8N1 at 19,040 baud on separate DATA OUT and DATA IN lines, framed by a COMMAND line; the device releases DATA IN with `OEP` so devices share it; every window of Altirra's Figure 18 met, one of them (ACK to write data) contradicted by Altirra's own text; each program spills out of its quarter, so the pair fills the memory on threads 0 and 2 |
| F1 | M-Bus (EN 13757-2 link layer) | `mbus_master`, `mbus_meter` | 8E1 at 2400 baud on the logic side of a level converter, even parity sent and checked with `PAR`; short and long frames with a check sum, the meter's answer inside 11 to 330 bit times + 50 ms, the master's time-out at 450 bit times; EN 13757-2 itself was not read (m-bus.com and libmbus), and the RTL scenarios run a scaled build with a 300-clock bit, not 2400 baud; the pair spills into threads 1 and 3's quarters |
| F1 | PROFIBUS DP data link layer (FDL) | `profibus_master`, `profibus_slave` | 11-bit characters (8E1, even parity with `PAR`) at 500 kbit/s on the logic side of an RS-485 transceiver, with its driver enable; the characters of a telegram back to back as staged pin writes on one grid, the stop bit sampled a quarter in; the 33-bit sync time, SD1, SD2 and SC telegrams with a byte-sum FCS, the slave's answer 11.5 bit times after the request; 1.5 Mbit/s refused by the deadline checker; no DP services, so a real DP master would not bring the slave into data exchange; the standard was not read (pyprofibus, Wikipedia, vendor help pages); together the pair uses 502 of the 512 words, and threads 1 and 3 must stay stopped |
| F1 | Microchip UPDI (programmer side) | `updi_host` | a half-duplex UART on one open-drain wire, 8E2 with a BREAK and a SYNCH byte before each instruction; the program reads back every bit it sends (contention) and checks the target's start, parity and stop bits, reporting each fault with the target's own error code; its time-out allows for the target's guard time of up to 128 bits; the instruction encodings, the signature address and the 24.6 ms BREAK come from open code (pymcuprog, jtag2updi) and are unchecked against the data sheet; the target is a model only |
| F1 | Allen-Bradley DF1, full duplex | `df1_node` | 8N1 characters with DLE STX / DLE ETX framing and DLE doubling, DLE ACK/NAK, DLE ENQ after an ACK time-out and NAK and ENQ retry limits; CRC-16/ARC on the bit engine's CRC unit (built for USB), its check value 0xBB3D asserted; Rockwell's manual 1770-6.5.16 could not be read, so the rules come from the open reyanvaldes/Df1 driver and are unchecked against it; no BCC, no embedded ACK while sending; two nodes fill 508 of the 512 words with threads 1 and 3 stopped; the RTL ran a scaled 256-clock bit |
| F2 | MDIO, clauses 22 and 45 | `mdio_manager`, `mdio_phy` | the data line changes direction inside a frame on an open-drain pin; the PHY keeps 32 registers with `LD`/`ST` |
| F2 | I2S | `i2s_tx` | data and word select staged on the bit clock's edges; the late staged edge met with short fractional ticks |
| F2 | PDM microphone | `pdm_rx` | a one-bit oversampled stream turned into samples by a CIC2 decimator in firmware |
| F2 | BiSS-C and SSI | `biss_master`, `biss_slave` | position reads clocked by the master, with BiSS-C's acknowledge, start bit and CRC around the data |
| F2 | HX711 | `hx711_host`, `hx711_device` | half an SPI port and not one: no chip select, no command, the gain set by the count of extra clocks |
| F2 | Microwire (93C46) | `microwire_host`, `microwire_device` | start bit, opcode and address commands and a ready/busy poll; the device is a register file in `LD`/`ST` |
| F2 | DS1302 three-wire | `ds1302_host`, `ds1302_device` | the I/O line turns round inside one transaction; a clock-calendar register file on the device side |
| F2 | SNES pad | `snes_host`, `snes_pad` | a 12 us latch and 16 clocked bits, every LATCH and CLOCK edge deadline-latched, `SHI` sampling the pad |
| F2 | EnDat 2.2 | `endat_master`, `endat_encoder` | half-duplex DATA: a mode command out, then the encoder's answer after the cable delay, with CRC-5 |
| F2 | XY2-100 | `xy2_ctrl`, `xy2_rx` | 20-bit galvo frames every 10 us at 2 MHz, SYNC low only for the parity bit, no gap between frames |
| F2 | PlayStation controller link | `psx_pad`, `psx_host` | bytes LSB first on an idle-high clock, both ends out on the fall and in on the rise; after every byte but the last the pad pulls an open-drain /ACK low for at least 2 us, and a console that sees none in 100 us finds no pad; the frame's length comes from the pad's ID byte; the pad follows the clock in software (up to about 700 kHz); only the read command 42h; the pad's /ACK delay has no source |
| F3 | TM1637 | `tm1637_controller`, `tm1637_device` | I2C-shaped but not I2C (no address, LSB first); two programs sharing `OD_MASK` need the set-and-read-back rule |
| F3 | MIPI I3C Basic, SDR | `i3c_controller`, `i3c_target` | SDA switched between open drain and push-pull inside a frame with per-pin `OEP`/`SETP`; 48-bit ID arbitration in ENTDAA |
| F3 | Commodore serial bus | `cbm_iec_host`, `cbm_iec_device` | ATN, CLK and DATA open drain with a handshake per byte, EOI signalled by a delay, and a talk turnaround |
| F3 | Amiga keyboard link | `amiga_kbd`, `amiga_host` | the keyboard owns KCLK and sends each byte rotated and active low, three phases of about 20 us a bit; the computer's handshake pulse on KDAT after each byte; with no handshake in 143 ms the keyboard resyncs and sends 0xF9; a handshake shorter than 20 us right after the eighth bit is missed |
| F3 | IBM PC/XT keyboard link | `xt_kbd`, `xt_host` | one-way frames of two start bits and eight data bits with no parity or stop bit; the computer stops the keyboard by holding DATA low and resets it by holding CLK low for 20 ms; it reads DATA at the CLK fall, and the keyboard holds DATA long enough for a rise-reading computer too; the IBM Technical Reference itself was not read (its figures are quoted second-hand), the 60 us CLK high time has no source, and the reset threshold, the delay to 0xAA and the +-10 % test timing are chosen figures |
| F3 | TI graphing-calculator link | `tilink_node` | two open-drain lines and no clock: each bit is a self-timed handshake (the sender pulls one line, the receiver acknowledges on the other), bounded only by a time-out, so the program has no deadline pair; both lines read at one edge by the pin group; packets framed and checked, ACK or checksum-error answer; a released line must stay high 4 clocks, so the node idles a guard time after each byte it receives; a calculator's own time-outs unchecked |
| F3 | Macintosh M0110 keyboard link | `m0110_kbd`, `m0110_host` | the keyboard always drives CLOCK; the Mac pulls DATA low to ask for a one-byte command (400 us cycles) and gets a one-byte reply (330 us cycles), MSB first; the Inquiry's quarter-second wait for a key is a `WAITB` with a deadline time-out; no Apple document read first-hand, so the timings (Apple's Technical Information as quoted by TMK) and the command codes (TMK's `m0110.h`) are unchecked; no key matrix |
| F4 | 1-Wire | `onewire_master`, `onewire_device` | reset, presence and timed slots on one open-drain wire, each low exact with `SETP ... D`; CRC-8 on the CRC unit; the ROM search is firmware |
| F4 | DHT22 (AM2302) | `dht22_host`, `dht22_sensor` | not 1-Wire: one long start low, then the sensor talks alone, a bit being a high pulse's width; brought the `OD_MASK` read-back rule |
| F4 | Apple Desktop Bus | `adb_host`, `adb_device` | 100 us cells whose low part gives the bit, attention and sync pulses, service requests from the device |
| F4 | TI HDQ | `hdq_host`, `hdq_gauge` | the host's command and the gauge's answer in timed low pulses on one wire, the answer sampled with `SHI` |
| F4 | Joybus (N64 / GameCube) | `joybus_host`, `joybus_device` | microsecond bit cells told apart by low width, console and controller on one wire; the host spills past its 128 words |
| F4 | ST SWIM | `swim_host`, `swim_target` | an entry train of 1 and 2 kHz pulses, a 128-clock sync, then return-to-zero bits in the target's clock, with ACK, NACK and retries |
| F4 | Sony LANC | `lanc_cam`, `lanc_ctrl` | the camera times the wire: the controller writes bytes 0 and 1 in slots the camera's start bits open, once a field |
| F5 | HDLC | `hdlc_loopback` | a 0 stuffed after five 1s, a rule the stuffing hardware (USB's, CAN's) does not know; NRZI and FCS-16 reuse the bit engine |
| F5 | DALI | `dali_controller`, `dali_gear` | half-bits from 333 to 500 us inside one frame, so decoding is by time stamps, not `SHI`; the Manchester coder at 1200 bit/s |
| F5 | RC-5 and RC-6 | `ir_rc_tx`, `ir_rc_rx` | biphase infrared on the NEC carrier, with RC-6's double-width trailer bit |
| F5 | MIL-STD-1553B | `mil1553_bc`, `mil1553_rt` | 1 Mbit/s Manchester with a non-Manchester sync; the coder inverted with `INV` and driven through the `DIFF` output built for USB |
| F5 | PSI5 | `psi5_sensor`, `psi5_ecu` | the airbag-sensor interface: the sensor answers each of the ECU's sync pulses with Manchester data at a stated logic mapping |
| F5 | EM4100 RFID | `em4100_tag`, `em4100_reader` | the tag is clocked by the reader's 125 kHz field: it counts field cycles with `WAITP` and `DJNZ` to send its 64-bit frame |
| F5 | SMPTE LTC | `ltc_gen`, `ltc_rx` | biphase-mark 80-bit frames found by their 16-bit sync word, with no hardware coder |
| F5 | Magnetic stripe F2F | `magstripe_emu`, `magstripe_reader` | Aiken biphase timed transition by transition with `WAITP ... T`, at whatever speed the card is swiped |
| F5 | IEC 61158-2 MBP | `mbp_tx`, `mbp_rx` | Manchester at 31.25 kbit/s with the non-Manchester N+ and N- symbols in the delimiters; the frame check, shipped as CRC-CCITT from memory, was corrected on 2026-12-19 to the IEC 61158-2 polynomial 0x1DCF |
| F5 | S/PDIF (IEC 60958), 32 kHz | `spdif_tx`, `spdif_rx` | biphase mark at 12 clocks a half-cell, three slots, through the NRZI coder; 44.1 and 48 kHz out of reach; the receiver recovers the clock with `WAITE` and one `SHI` a half-cell, and the two cannot talk to each other (their half-cell times do not overlap) |
| F5 | UNI/O | `unio_master`, `unio_device` | Manchester at a rate the master picks, learnt by the device from the start header; an acknowledge sequence after every byte |
| F5 | MFM floppy (IBM System/34 double density) | `mfm_write`, `mfm_read` | each bit coded from the one before, with no hardware coder; A1 written with one clock missing; the reader is a software data separator with a fixed window, not a PLL; high density out of reach |
| F5 | EPC Gen2 UHF RFID (ISO/IEC 18000-63), at baseband | `gen2_tag`, `gen2_reader` | the tag calibrates its decoder and its own reply rate from the reader's preamble and writes its tick divider at run time; FM0 and Miller subcarrier coding from one toggle-or-hold rule; one tag, Query and ACK only; the two cannot share a chip (710 of 512 words) |
| F5 | RDS/RBDS (NRSC-4-A), at baseband | `rds_enc`, `rds_dec` | block sync by syndrome with no sync word: the remainder of the last 26 bits at every bit, matched against the offset words; bursts of span 5 corrected by error trapping; check words from the CRC unit; no 57 kHz subcarrier; the decoder fills thread 2's quarter and has no `CALL` |
| F5 | OpenTherm | `opentherm_master`, `opentherm_slave` | Manchester at 1000 bit/s from the slice-A encoder, decoded by timing every edge with `NOW` as DALI is; even parity, the 100 ms gap, the 800 ms answer window and the slave's 20 ms minimum in firmware; the v2.2 specification is for members only and was not read, so its figures are unchecked; the RTL ran a scaled bit time; each program spills past its quarter |
| F5 | AS-Interface (AS-i) | `asi_master`, `asi_slave` | Manchester-II at 166.7 kbit/s from the slice-A encoder at a modem's logic side, the receiver hard-synchronised on each telegram's first edge; even parity, the answer window, the length check and the pauses in firmware; the master pause of 3 to 10 bit times and the fields' wire order are unchecked; the slave answers only data exchange |
| F5 | Somfy RTS, at baseband | `somfy_tx`, `somfy_rx` | a wake-up pulse, hardware and software syncs and 56 Manchester bits, every edge from the deadline-latched write on a tick of 1/8 half-symbol; the receiver re-times each bit window on the last mid-bit edge with `WAITE ... T`, so a remote 6 % off nominal still decodes; a 4-bit checksum and an XOR chain over the bytes in firmware; Somfy publishes no specification, the sources disagree on the half-symbol (604 or 640 us) and the wake-up, and the receiver has no glitch filter; the RTL ran a tick 214.5 times faster |
| F5 | Oregon Scientific v2.1, at baseband | `oregon_tx`, `oregon_rx` | Manchester at 1024 bit/s with every data bit sent twice, inverted first, and the whole message twice; every edge from the deadline-latched write on a tick of 1/8 half; the receiver hunts for the preamble and sync in the Manchester bits and re-times each bit on its mid-bit edge, so a real sensor's shortened pulses still decode; an 8-bit nibble sum in firmware; Oregon Scientific publishes no specification, the sources disagree on the gap between copies and on a wake-up pulse, the receiver takes only the THGR122N's length and has no glitch filter; the RTL ran a tick 173.4 times faster |
| F6 | NEC infrared | `ir_nec_tx`, `ir_nec_rx` | no PWM or carrier generator: the 38 kHz carrier from deadline-latched writes on a fractional tick; marks and spaces measured with timed waits |
| F6 | Wiegand | `wiegand_reader`, `wiegand_panel` | a low pulse on D0 for a 0 and on D1 for a 1, with no pulse counter on two pins and no frame timeout: the frame ends on `NOW` |
| F6 | DShot | `dshot_tx`, `dshot_bidir` | every pulse from `SETP ... D` on a fractional tick; bidirectional DShot decodes GCR telemetry with the NRZI decoder and a 5b/4b table |
| F6 | SENT (SAE J2716) | `sent_tx`, `sent_rx` | nibbles as tick counts between falling edges, the tick learnt from a calibration pulse; the receiver spills into thread 2 |
| F6 | NMRA DCC | `dcc_station`, `dcc_decoder` | bits as half-period widths on the track signal, with no clock; the decoder tells a 1 from a 0 by NMRA S-9.1's windows |
| F6 | ARINC 429 | `arinc429_tx`, `arinc429_rx` | bipolar return-to-zero with three levels on two pins, 32-bit words |
| F6 | Sony SIRC | `ir_sirc_tx`, `ir_sirc_rx` | pulse-width coded infrared on the firmware carrier, frames of 12, 15 or 20 bits |
| F6 | CPPM | `cppm_tx`, `cppm_rx` | channels as the times between fixed-width separator pulses, the frame found by its long sync gap |
| F6 | Morse (ITU-R M.1677-1) | `morse_tx`, `morse_rx` | speed-adaptive: the receiver learns the dot length from the signal itself |
| F6 | LEGO Power Functions IR | `lego_pf_tx`, `lego_pf_rx` | short carrier marks with the bits in the gap lengths, on the carrier of `ir_nec_tx` |
| F6 | ZX Spectrum tape | `zxtape_save`, `zxtape_load` | pilot tone, sync pulses and bits as pulse widths, timed as the Spectrum's ROM timed them with software loops |
| F6 | IRIG-B | `irig_b_gen`, `irig_b_rx` | 2, 5 and 8 ms pulses for 0, 1 and position marker, a BCD time frame each second; the generator spills past its quarter |
| F6 | DCF77 | `dcf77_gen`, `dcf77_rx` | 100 or 200 ms pulses once a second, the minute marked by a missing second, a parity per field |
| F6 | Maerklin-Motorola (MM1 and MM2) | `mm_central`, `mm_decoder` | each bit one high pulse in a 208 us period, 26 us for a 0 and 182 us for a 1, on the deadline-latched write; 18-bit packets with no preamble or check, each sent twice; the decoder times high parts with `WAITE` and `NOW` and trusts a packet only when two copies agree; no primary source was read (the bit rules come from an open decoder, the 208/26/182 us figures, the gap and the pause are unchecked), no idle packet, and the RTL scenarios run a scaled build 5.68 times faster than a track |
| F6 | 10BASE-T link pulses | `tenbaset_link`, `tenbaset_link_rx` | 100 ns normal link pulses every 16 ms and auto-negotiation bursts of 17 clock pulses with a 16-bit code word, from the deadline-latched write; link pass / fail by the pulse window (10 Mbit/s data is out of reach of firmware alone; the Ethernet blocks of `docs/ETHERNET.md` send and receive it, `eth_tx` and `eth_rx`) |
| F6 | Rotary pulse dialing | `pulse_dial_tx`, `pulse_dial_rx` | a digit as n loop breaks of about 60 ms at 10 a second, every edge a staged write on a 1 ms tick; the receiver debounces, times each break against CEPT T/CS 49-02's windows and ends a digit on a 200 ms make; no source read gives the pause between digits or a bounce figure; the RTL ran a scaled tick |
| F6 | WWVB time code, at baseband | `wwvb_gen` | one bit a second as a 0.2, 0.5 or 0.8 s reduced-power pulse (a 0, a 1, a marker), markers at seconds 0, 9, 19, 29, 39, 49 and 59 and at 60 in a leap-second minute, every edge from the deadline-latched write on a 1 ms tick and each bit from the shifter's carry; the host sends every minute in BCD; widths from NBS SP 432, the bit table from Wikipedia, unchecked against NIST's figure; no receiver, no 60 kHz carrier; 128 words, all of thread 0's quarter; the RTL ran a scaled 1 ms tick of 2 clocks |
| F7 | Bell 202 FSK, as used by HART | `bell202_mod`, `bell202_demod` | tones synthesised in firmware: edges deadline-latched on a tick of 1/132 bit; the demodulator tells the tones apart by edge intervals |
| F7 | Caller ID | `callerid_gen`, `callerid_rx` | channel seizure, a mark signal and 8N1 MDMF messages at 1200 baud over Bell 202, between two rings |
| F7 | Kansas City Standard | `kcs_enc`, `kcs_dec` | 300 baud cassette: a 0 is four cycles of 1200 Hz, a 1 eight of 2400 Hz, decoded by edge intervals |
| F7 | AX.25 (AFSK) | `ax25_tx`, `ax25_rx` | a stack on two threads: UI frame, FCS, zero-bit insertion, NRZI and phase-continuous AFSK at once |
| F7 | POCSAG | `pocsag_tx`, `pocsag_rx` | BCH(31,21) codewords in batches after a 576-bit preamble; the receiver recovers the clock from NRZ with no start bits |
| F7 | X10 powerline | `x10_tx`, `x10_rx` | 1 ms bursts of 120 kHz gated to the mains zero crossings |
| F7 | DTMF | `dtmf_gen` | two summed sine waves with no DAC: two numerically controlled oscillators, a sine table and a sigma-delta modulator on one pin |
| F7 | WSPR | `wspr_tx` | 162 four-level symbols over 110.6 s, after a rate 1/2, constraint-length 32 convolutional code computed in firmware |
| F7 | PSK31 | `psk31_tx` | varicode text as cosine-shaped phase reversals of an audio tone at 31.25 baud |
| F7 | Feld-Hell | `feldhell_tx` | text as a fax: each character's bitmap sent column by column as an on-off keyed tone |
| F7 | SSTV Martin M1 | `sstv_m1` | a picture as a tone whose frequency is the brightness, phase continuous at segment boundaries, with no frame buffer |
| F7 | IEEE 802.15.4 BPSK PHY, 868 MHz band, at chip level | `zb868_tx`, `zb868_rx` | direct-sequence spreading: each bit as a 15-chip sequence or its inverse, one staged edge a chip; the receiver despreads by counting wrong chips (a correlation), finds the code phase by a serial search and decides right with up to 4 wrong chips a bit; baseband chips only (no carrier or pulse shaping); the 915 MHz band out of reach |
| F7 | HART master on Bell 202 FSK | `hart_master` | the command sent as a phase-continuous 1200/2200 Hz tone from `bell202_mod`'s oscillator with a preamble, 8-O-1 characters and an XOR check byte; the answer parsed from an external demodulator's bits, with the check flagged; the HART specifications are not public, so the address layout, minimum preamble and character gap are unchecked; no answer time-out or retry, the carrier stays on between frames |
| F7 | Bell 103, originate band | `bell103_orig`, `bell103_answer_rx` | `bell202_mod`'s software oscillator with Bell 103's constants: 1270/1070 Hz phase-continuous square waves at 300 baud on a tick of 1/256 bit, with up to one tick (13 us) of edge quantisation; the receiver times zero crossings with `WAITE` and `NOW` and runs an 8N1 UART on the tone, with a framing flag; no Bell 103 frequency tolerance was found, so V.21's is borrowed and unchecked; the answer-band transmitter is described, not written; the RTL ran a time base 6.72 times faster |
| F8 | HUB75 LED matrix | `hub75` | two threads split one interface: one shifts the next bit plane while the other keeps the current one lit, `OE` edges exact to the clock |
| F8 | VGA 640x480 at 60 Hz | `vga_sync`, `vga_bars` | a fixed schedule of lines, porches and sync pulses for ever, every HSYNC and VSYNC edge on its exact clock |
| F8 | Composite video (NTSC-M timing) | `composite_ntsc` | interlaced fields with equalising and serrated sync on a 63.5556 us line, three levels from two pins |
| F8 | TI TLC5940 | `tlc5940_host` | a 4096-pulse grey-scale clock and `BLANK` schedule kept running on one thread while another loads the serial data |
| F9 | HD44780 LCD, 4-bit | `hd44780_4bit` | a nibble out and the busy flag read back on four pins, handed to the LCD with the per-pin output enable `OEP` |
| F9 | Sega 6-button pad | `sega6_host`, `sega6_pad` | a multiplexer: the pad counts `TH` pulses with a timeout to choose which buttons go on the lines |
| F9 | Centronics printer port | `centronics_host`, `centronics_printer` | eight data lines and the nSTROBE, BUSY and nACK handshake of IEEE 1284 compatibility mode |
| F9 | IEEE 488 (GPIB) | `gpib_device` | eight open-drain data lines and the interlocked three-wire handshake; device side only |
| F10 | Quadrature encoder | `quad_decoder`, `quad_generator` | no counter or capture unit: each state is a two-instruction poll loop, so the program counter is the state |
| F10 | BLDC six-step commutation | `bldc_6step` | not a protocol: commutation from Hall sensors, a PWM schedule with dead time and an invalid-state trip, with no PWM unit |
| F10 | STEP/DIR stepper driver input | `stepper_step_dir` | the worked example of `docs/TRY_IT.md`: every STEP edge on its tick from the deadline-latched write, DIR set up three ticks ahead, a clamp to the A4988 pulse widths |
| F11 | KNX TP1 | `knx_device` | arbitration with no bit engine: it reads back every 1 it sends and stops at the first it loses; two devices from one program |
| F11 | HDMI-CEC | `cec_initiator`, `cec_follower` | a 2.4 ms bit whose low length is the value, on one wire every device shares, with arbitration |
| F11 | SAE J1708 | `j1708_node` | bus access by idle times alone: a collision found bit by bit, then a priority-dependent wait |
| F11 | SAE J1850 VPW | `j1850_vpw` | a symbol's level and its length together give the bit, and the active level wins arbitration |
| F11 | BACnet MS/TP | `mstp_master` | token passing on half-duplex RS-485: masters pass the token round a ring that has to find its own members |
| F11 | ISO/IEC 14443 Type A (NFC-A), 106 kbit/s, at baseband | `nfca_card`, `nfca_reader` | anticollision seen by the receiver: two cards answering different bits put the subcarrier in both Manchester halves, and the reader splits the cards bit by bit, resending ANTICOLLISION one bit longer; it counts the subcarrier's high runs with `WAITP`, because edge counting missed edges when two cards answered at the two ends of the FDT window; cascade level 1 only (4-byte UIDs); each program runs alone |
| F11 | LocoNet | `loconet_node` | CSMA/CD on one open-collector wire, 8N1 at 60 us a bit: the access wait of 20 + 6 + a priority delay of bit times, every bit read back, a 15-bit break on a collision, the priority delay lowered and 25 attempts; receive with the length set by the opcode and the XOR check; 253 words over two quarters (thread 1 must stay stopped); the RTL scenarios run a scaled 640-clock bit, the model also 60 us; no collision between two Loom nodes tested |
| F11 | PJON over SoftwareBitBang | `pjon_node` | one wire with a pull-down, PJDL mode 1: a synchronization pad before every byte restarts the receiver's tick, a 550 us bus-free wait before sending, CRC8 packets and a synchronous acknowledgement; no random back-off, so two Loom nodes ready together collide; local-mode CRC8 only, up to 10 payload bytes; 295 words, one node a chip |
| F11 | SAE J1850 PWM | `j1850_pwm` | a fixed 24 us bit on a differential pair, the value in the pulse length; arbitration by reading the bus after its own short pulse, and following the earliest rising edge so two senders keep one bit grid; one `OUT` writes BUS+ and BUS- together; one copy of the code serves two nodes, 274 words; SAE J1850 not read, so the transmit tolerances and the in-frame response timing are unchecked |
| F12 | UART to DMX512 | `bridge_uart_dmx` | the first hand-off between threads with no host: frames pass through triple-buffered data memory |
| F12 | Live reprogramming | `hot_swap_dshot` | one thread takes a new program through its `INQ` and writes it over itself while three keep running |
| F12 | Wiegand to UART | `bridge_wiegand_uart` | a card reader's frames turned into UART text by a second thread |
| F12 | NEC infrared to WS2812 | `bridge_ir_ws2812` | a remote's keys drive a LED strip, receiver and strip driver on two threads |
| F12 | DShot telemetry to UART | `bridge_dshot_uart` | the ESC's eRPM telemetry decoded on one thread and printed by another |
| F12 | S.BUS to servos | `bridge_sbus_servo` | an S.BUS frame becomes 14 servo pulses |
| F12 | UART to IrDA SIR | `bridge_uart_irda` | `uart_rx` and `irda_sir_tx` joined on two threads |
| F12 | UART to LCD | `bridge_uart_lcd` | characters from a UART written to the HD44780 |
| F12 | UART to Baudot | `bridge_uart_baudot` | 8N1 characters to a teleprinter through a code table and a ring, with `CTS_N` flow control |
| F12 | NMEA 0183 to LCD | `bridge_nmea_lcd` | GPS sentences parsed into data memory and shown on the HD44780 |

## Documents

| File | What |
|---|---|
| `docs/ARCHITECTURE.md` | the design: execution model, timing, pins, bit engine, memory |
| `docs/SEMANTICS.md` | the cycle-exact contract for the RTL and the golden model |
| `docs/ISA.md` | the instruction set, generated from `isa/isa.yaml` |
| `docs/HOST_PROTOCOL.md` | the SPI host port: register map, FIFOs, debug and single-step |
| `docs/INTERFACES.md` | every port of every RTL module, and the cycle it is valid in |
| `docs/demo/LISTINGS.md` | three real assembler listings annotated: the slot grid, `SETP ... D`, and the slack the checker proves |
| `docs/demo/WAVES.md` | pin traces of the four-at-once demo, the hot swap (with and without, edge for edge) and the IR-to-LED bridge |
| `docs/FLEXIBILITY.md` | every post-hardware program: time from a blank file to green, words, commit |
| `docs/FLEXIBILITY_SOURCES.md` | the agents' log line behind each of those times |
| `docs/FAMILIES.md` | 230 of the 234 programs (all but `eth_tx`, `eth_rx` and `eth_echo`, which drive hardware added for Ethernet, and the `hc595_seg7` trial) in 12 line-discipline families: protocols per family, the first post-hardware program and the idiom it needed, near-duplicates stated |
| `docs/CAPABILITY.md` | rate limits, and what is out of reach and why |
| `docs/ETHERNET.md` | 10BASE-T send and receive: why hardware, what the chip, firmware and board each do, the receiver's design, its limits and how it was checked |
| `docs/TRY_IT.md` | one command from a fresh clone to a passing example, then your own protocol: the scaffold, the host API, and a worked example |
| `firmware/PORTING.md` | the idioms the post-hardware programs reuse: how to write the next one |
| `docs/SOURCES.md` | which protocol models rest on the standard and which on secondary sources |
| `docs/writeup/AI_USE.md` | how AI was used: who did what, how the model and RTL were kept independent |
| `docs/VERIFICATION.md` | the verification plan: layers L0 to L8, check IDs, CI matrix |
| `docs/VERIFICATION_REPORT.md` | the evidence, per layer, and what it would miss |
| `docs/BUGS.md` | every bug found, with the check that caught it |
| `docs/AREA.md` | every hardening: cells, timing, routing time |
| `hardening/README.md` | the submitted build: why it was hardened off GitHub, versions, scripts, timing per corner, LVS, DRC, file hashes |
| `docs/DECISIONS.md` | why each major choice was made and what was rejected |
| `docs/PLAN.md` | milestones and dates to the 2027-01-18 deadline |
| `docs/tt_cmos5l_facts.md` | what the cmos5l flow and the demo board actually do, with sources |
| `docs/info.md` | the Tiny Tapeout datasheet page |
| `CLAUDE.md` | working rules for the AI sessions that implement this repo |

## Repository layout

```
src/        RTL (Verilog-2005 subset); tt_um_loom.v is the Tiny Tapeout top,
            loom_decode.v is generated from isa/isa.yaml
macro/      the IHP 512x16 SRAM macro views
isa/        isa.yaml, the single source of truth for the instruction set
tools/      loomisa (ISA loader and generator), loomasm (assembler and
            deadline checker), loomsim (golden model), loomgen (random
            programs), loomhost (host library, CLI and MicroPython bridges),
            protomodels (protocol models), mutate (mutation testing), tests
firmware/   the .loom programs
test/       cocotb tests through the pins, co-simulation, firmware on the RTL
formal/     SymbiYosys properties and their record
gds/, lef/, verilog/
            the submitted GDS, LEF and gate-level netlist (Hazel build 2790134)
hardening/  the record of that build: config, scripts, reports, SHA-256 sums
scripts/    the local checks, formal runs, gate-level runs, hardening reports
fpga/       the iCEBreaker build, kept to show it does not fit (D-024)
docs/       everything listed above
```

## Building and testing

The GDS is not built by GitHub. It is hardened off GitHub by the scripts
in `hardening/` (the design does not finish routing in a GitHub job's
six hours), and the GDS, LEF and netlist are committed. The `gds`
workflow runs when those files or `info.yaml` change: it packages them
with Tiny Tapeout's custom GDS action and runs the hosted precheck. The
other workflows build the datasheet (`docs`), run the cocotb tests
(`test`), lint (`lint`) and the formal proofs (`formal`). Locally, in a
Linux shell with OSS CAD Suite:

```bash
bash scripts/check_all.sh      # ISA checks, Python tests, Verilator lint, cocotb
bash scripts/formal.sh quick   # the formal proofs
```

See `CLAUDE.md` for the WSL invocation used on the development laptop.

## Acknowledgements

Tiny Tapeout and the IHP open PDK make this possible. Jane Street's own
hardware work uses [Hardcaml](https://hardcaml.org/); Loom is written in plain
Verilog with a generated ISA layer, which gets some of the same
one-description-many-artefacts benefit on a Windows laptop with open tools.

## Authors

Thomas Gilbert (NC State ECE). AI-assisted: architecture and plan by Claude
Fable 5.1, implementation with Claude Opus 5 and 5.5, and every
post-hardware protocol written by Claude agents working nightly from a
ranked backlog. [docs/writeup/AI_USE.md](docs/writeup/AI_USE.md) says who
did what, with dates, and how the golden model and the RTL (and each
protocol model and its firmware) were kept independent; the human review
points are in `docs/VERIFICATION.md`.
