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
  lighting controller. It has been shown on 175 protocols.
- **It sends and receives 10 Mbit Ethernet.** The sending side is a
  serializer; the receiving side recovers the bit clock from the line,
  decodes the Manchester code (each bit is a transition in the middle of
  its 100 ns), finds the frame start and checks the CRC-32 (the frame's
  32-bit check value) in hardware. Firmware moves the frames and talks
  to the host. The board supplies the analog parts: magnetics, two
  comparators and a delay line with three taps. The clock recovery is
  the chip's: its phase-tracking loop locks to the preamble and follows
  the sender through the frame. The delay line's three taps give the
  chip three delayed copies of the line (on IN2 to IN4), so it can
  sample the line eight times a clock
  ([docs/ETHERNET.md](docs/ETHERNET.md)).
- **It handles protocols nobody planned for.** After the hardware was
  finished, programs for 165 protocols that Loom was not designed for were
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
  gate-level netlist, with typical-corner cell delays, all 225 firmware
  scenario runs there passed (137 in the sign-off run, 88 added since on
  the same cell models, two of them second runs of earlier scenarios on
  corrected firmware). One more, for the Daikin receiver, is
  [pending: gate-level q88].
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

## Ten to look at first

Ten programs that each show one thing about the architecture. The
firmware is in `firmware/`, the tests in `tools/tests/`; each test runs
the same bodies on the golden model and on the RTL.

| Program | What it shows | Firmware | Test |
|---|---|---|---|
| USB low speed, a HID boot mouse | The bit engine does NRZI, bit stuffing, the CRCs and D+/D- together, one instruction a bit; firmware does the packets, handshakes and control transfers, and the mouse enumerates. It passes at 50 MHz only, the typical corner: at the signed-off 45 MHz it fails every test ([Limitations](#limitations)) | `usb_ls_device.loom` | `test_fw_usb.py` |
| 10BASE-T Ethernet receive | The receiver block recovers the bit clock with a phase-tracking loop, decodes Manchester, finds the start of frame and checks the CRC-32; firmware only moves 16-bit words from a FIFO to memory and reports length and status. Run against a model of the line only ([docs/ETHERNET.md](docs/ETHERNET.md)) | `eth_rx.loom` | `test_fw_eth_rx.py`; the block alone in `test/test_erx.py` |
| NEC infrared | The 38 kHz carrier comes from deadline-latched pin writes (`SETP ... D`) on a fractional tick; Loom has no PWM or carrier hardware. The receiver times marks and spaces with timed waits | `ir_nec_tx.loom`, `ir_nec_rx.loom` | `test_fw_ir_nec.py` |
| NFC-A (ISO/IEC 14443 Type A) anticollision | The reader sees a collision inside a bit and separates the cards bit by bit. Baseband, 106 kbit/s, cascade level 1 only | `nfca_reader.loom`, `nfca_card.loom` | `test_fw_iso14443a.py` |
| IEEE 802.15.4 868 MHz, at chip level | The receiver despreads each data bit in firmware by correlating its 15 chips against the PN sequence. Baseband chips only, no carrier | `zb868_tx.loom`, `zb868_rx.loom` | `test_fw_ieee802154.py` |
| RDS decoder | Block sync by syndrome with no sync word, and burst correction, as a shift-and-XOR in firmware. Baseband, no 57 kHz subcarrier | `rds_dec.loom` | `test_fw_rds.py` |
| EPC Gen2 UHF RFID tag | The tag calibrates its command decoder and its own backscatter clock from the reader's preamble, writing its tick registers at run time. Baseband; 355 words, so it runs alone | `gen2_tag.loom` | `test_fw_gen2.py` |
| LIN slave with auto-baud | The slave measures the sync byte with timed waits and `NOW` and sets its own tick: the clock recovery is firmware | `lin_slave.loom` | `test_fw_lin.py` |
| HDLC | NRZI from the bit engine (built for USB); HDLC's stuffing rule, a 0 after five 1s, is not one the hardware knows, so firmware inserts and removes the stuff bits and finds flags and aborts | `hdlc_loopback.loom` | `test_fw_hdlc.py` |
| Hot swap | Thread 3 replaces its own program, received through its FIFO and written with `ST`, while threads 0 to 2 keep running. The swap is cooperative and the image is not checksummed | `hot_swap_dshot.loom` | `test_fw_hot_swap.py` |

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

After the 157, 148 more programs were written the same way, with no RTL
change. Ten were written on the RTL of 19a5513 (the submission until
2026-12-15, with the Ethernet serializer and no receiver) from
2026-11-24 to 2026-11-27, one pair each for MFM floppy, EPC Gen2 UHF
RFID, IEEE 802.15.4 868 MHz, RDS and NFC-A. Three of those pairs needed
idioms no earlier program had: direct-sequence spreading with
despreading by correlation, block sync by syndrome with no sync word,
and a collision seen inside a bit, resolved by splitting the cards bit
by bit. The other 138 were written on the submitted RTL (`src/` as at
033939f) from 2026-12-15 to 2026-12-26, for 76 more protocols, from
CRSF and MIDI to PROFIBUS DP, Bell 103, the WWVB time code, the HP-IL
loop, Apple LocalTalk, the Dreamcast's Maple bus, Z-Wave at baseband,
an SD memory card host, the Apple II's Disk II floppy format, the Nexa
self-learning remote, a Mode S / ADS-B receiver, the ARINC 717 flight
data recorder link, the Commodore 64's Datasette tape format, a
station that answers ARP and ping over 10BASE-T, FDX-B animal
identification tags, the Game Boy Printer, closed captions on line 21
of an NTSC picture, FlexRay frame coding, ISO/IEC 15693 (NFC-V)
vicinity cards at baseband, Spektrum's SRXL2 receiver link, a quad-SPI
NOR flash reader, a USB Power Delivery sink on the CC wire, vertical
interval time code (VITC) on an NTSC picture, the UK's MSF time code
at baseband, the AVR Tiny Programming Interface (TPI), ROBOTIS's
DYNAMIXEL Protocol 2.0 servo bus, the PT2262 and EV1527 433 MHz
remote codes at baseband, a CAN FD transmitter with bit-rate switching
(and later a receiver for it at a lower data rate),
the packets of Qi wireless charging at baseband, Wireless M-Bus mode
T1 at baseband, the T5577 rewritable 125 kHz RFID tag and its writer,
NEC's IEBus car-audio bus as Toyota's AVC-LAN runs it, the NOAA
Weather Radio SAME / EAS alert headers, the DCS digital squelch of FM
two-way radios, NAVTEX maritime safety broadcasts (SITOR-B) at
baseband, a KeeLoq code-hopping remote and receiver with the cipher
on the chip, the CCSDS telecommand CLTU that carries commands up to a
spacecraft, Japan's JJY time code at baseband with the calendar counted
on the chip, SMBus with its PEC, clock-low timeout and Address
Resolution Protocol, Bluetooth LE advertising at baseband with its
CRC-24 and whitening computed in firmware, the 2.4 GHz O-QPSK PHY
of IEEE 802.15.4 (Zigbee and Thread) at the full 2 Mchip/s on three
threads (its receiver at about a tenth of that rate), the trace
output of an Arm Cortex-M debug port (ITM packets on SWO, in Manchester
or NRZ, with a Manchester probe that decodes them), the ship
Automatic Identification System (AIS) at baseband in its TDMA slots,
an SSR Mode A/C transponder that answers radar interrogations with
its squawk or altitude and a decoder of its replies, VHF Digital
Selective Calling, the maritime distress and calling code, with its
1,300/2,100 Hz tones made on the chip, SGPIO, the four-wire bus on
which a storage controller drives a drive backplane's LEDs, eBUS,
the heating-system bus, with two Loom masters arbitrating for it,
FlySky i-BUS, the servo and sensor link of radio-control receivers,
INSTEON, whose 131.65 kHz phase-keyed powerline carrier is made on the
chip, ACARS, the airliners' text datalink, whose 2400 bit/s MSK
tones are made with no oscillator, the Toyota tyre-pressure sensor,
whose differential Manchester the bit engine's coder cannot make, and
the Daikin air-conditioner remote, which sends the unit's whole 35-byte
state with checksums at every press. That
makes 305 programs written
after the hardware froze (304 for protocols Loom was not designed for,
plus `ps2_device`, the device side of PS/2, whose host side is a design
target) and 165 protocols.

The HP-IL program (`hpil_device`, a device in the Hewlett-Packard
Interface Loop) shows the checking at work. It was first written on
2026-12-19 from secondary summaries, and it passed its own tests. It
was held off `main` until HP's interface specification (82166-90017,
1982) had been read. The specification showed three faults: the rest
between bits, 0.99 us, was below its 1.9 us minimum, a ringing pulse that it says
to ignore was rejected, and a frame ended after a quiet gap instead of
at its sync bit. All three were corrected the same night (commit
7362eb3), and the program now frames by the sync.

Each program is checked the same way as the first seven
([below](#protocols-written-after-the-hardware-was-complete)): it
assembles under `--strict`, a reference model is written from the
specification or from cited secondary sources with every unchecked
figure marked, and the same test bodies run on the golden model and on
the RTL through the SPI pads. Where the real rate is too slow to
simulate on the RTL, the RTL scenarios run a scaled tick or bit time
and only the model runs the real rate (ccTalk, M-Bus, LocoNet,
Maerklin-Motorola, PJON, OpenTherm, pulse dialing, Somfy RTS, Oregon
Scientific, Bell 103, DF1 and WWVB; HART on slower board clocks). For
most of the newer protocols the standard is paid, members-only or
unpublished and was not read: the figures come from open code and
secondary pages. Several programs fill more than one quarter of the
memory, so a neighbouring thread must stay stopped.
[docs/FLEXIBILITY.md](docs/FLEXIBILITY.md) has each program's time to
green, words and commit, and
[firmware/README.md](firmware/README.md) its pins, sources, unchecked
figures and limits. On 2026-12-19 the frame check of the IEC 61158-2
MBP programs (`mbp_tx`, `mbp_rx`, written 2026-11-07) was corrected from
CRC-CCITT to the polynomial 0x1DCF (commit 7e69c73; firmware/README.md,
"IEC 61158-2 MBP frames"). Gate 7 had run their gate-level scenario on
the old firmware; it has since passed again on the corrected programs
([docs/VERIFICATION.md](docs/VERIFICATION.md) L5).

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
| Firmware scenarios with cell delays | on the gate-level netlist with typical-corner cell delays, every one of the 175 rows of [Every post-hardware protocol](#every-post-hardware-protocol) but one has a scenario that passed; the one, Daikin, is [pending: gate-level q88]. Submitted netlist (SHA-256 9dcb8c94...d143): PHY-GL-SDF: up to 2026-12-15, gate 7: 137 firmware scenarios in 74 groups, all passed, the receiver's included (Hazel job 2790176). Then 37 groups, q1 to q37, one scenario each: the programs written after gate 7 (CRSF, the S/PDIF receiver, MIDI, ISO/IEC 7816-3, the PS/2 device, FrSky S.Port, ccTalk, Atari SIO, M-Bus, the Amiga keyboard link, PROFIBUS DP, LocoNet, the IBM PC/XT keyboard, Maerklin-Motorola, PJON, HART, OpenTherm, SAE J1850 PWM, the TI calculator link, AS-Interface, the PlayStation controller link, pulse dialing, Somfy RTS, the Macintosh M0110 keyboard link, the UPDI programmer, the Oregon Scientific v2.1 receiver, Bell 103, Allen-Bradley DF1, the WWVB generator and HP-IL), MBP again on its corrected frame check, and two protocols and four bridges written earlier whose own scenarios had not run at gate level: the PDM microphone and the Sega 6-button pad (gate 7 ran the I2S and SNES scenarios of their test modules) and the S.BUS-to-servos, UART-to-IrDA SIR, UART-to-LCD and UART-to-Baudot bridges. They ran on 2026-12-20 on this laptop with the same netlist, the submitted build's typical-corner SDF (cells only) and gate 7's cell-model files: 37 of 37 passed ([reviews/d037-q-results.txt](docs/reviews/d037-q-results.txt)). Four more groups ran the same way on 2026-12-21, q38 to q41: Z-Wave, Apple LocalTalk, the Maple bus and the SD card host, 4 of 4 passed; then q42 to q44: the Disk II reader, the Nexa receiver and the ADS-B receiver, 3 of 3 passed; then q45, ARINC 717 (transmitter and receiver together), and q46, the Commodore 64 tape loader, 2 of 2 passed. Three more ran the same way on 2026-12-23: q47, `eth_ping` answering an ARP request (2.21 ms simulated, 1,517 s, 04:40 to 05:07 UTC); q48, the FDX-B tag against a model reader (3.55 ms simulated, 1,904 s, 05:14 to 05:46 UTC); and q49, the Game Boy Printer and console on two threads (3.31 ms simulated, 1,921 s, 05:26 to 05:59 UTC); 3 of 3 passed; then q50, the line 21 caption pair (2.27 ms simulated, 1,242 s, 06:04 to 06:26 UTC) and q51, the FlexRay transmitter's conformance codeword (1.28 ms simulated, 830 s, 06:11 to 06:26 UTC), 2 of 2 passed; then q52, the NFC-V reader's INVENTORY (3.45 ms simulated, 1,782 s, 06:52 to 07:23 UTC), q53, the SRXL2 device answering a handshake (4.32 ms simulated, 2,274 s, 07:05 to 07:44 UTC), and q54, the quad-SPI flash reader's JEDEC ID (0.85 ms simulated, 736 s, 07:27 to 07:41 UTC), 3 of 3 passed; then q55, the USB Power Delivery sink given a message with a CRC error (3.00 ms simulated, 1,169 s, 07:44 to 08:05 UTC), passed. Then q56, VITC on line 14 of field 1 (2.30 ms simulated, 1,212 s, 08:21 to 08:42 UTC), and q57, the MSF generator's minute (3.25 ms simulated, 1,610 s, 08:28 to 08:56 UTC), 2 of 2 passed. After the USB Power Delivery sink's timing fix (checked against the USB PD specification), q55 ran again on the new program and q58, its GoodCRC reply, was added: 2 of 2 passed, 12:02 to 12:32 UTC. On 2026-12-24 q59, the TPI programmer entering TPI and reading TPIIR at both guard times and the signature (1.69 ms simulated, 1,376 s), and q60, the TPI target given a parity error, a wrong key, a BREAK and a reset (3.15 ms simulated, 1,982 s), ran together from 05:01 to 05:36 UTC: 2 of 2 passed. With gate 7 that is 134 groups and 198 scenario runs (196 distinct), none failing. Then q61 (the Dynamixel servo's stuffed WRITE and READ; 4.23 ms simulated, 2,281 s, 05:23 to 06:03 UTC) and q62 (the PT2262 receiver decoding the captured EV1527 word; 2.24 ms simulated, 1,454 s, 05:36 to 06:02 UTC), 2 of 2 passed: 136 groups and 200 scenario runs (198 distinct), none failing. Then q63 (the CAN FD transmitter sending four bytes, acknowledged; 2.09 ms simulated, 1,333 s, 06:38 to 07:01 UTC), q64 (the Qi modulator sending a Control Error packet; 1.01 ms simulated, 851 s, 06:44 to 07:00 UTC) and q65 (the Wireless M-Bus receiver flagging a bad code word; 2.96 ms simulated, 1,318 s, 06:58 to 07:21 UTC), 3 of 3 passed: 139 groups and 203 scenario runs (201 distinct), none failing. Then q66 (the T5577 writer writing a block and reading it back; 2.08 ms simulated, 1,537 s, 07:58 to 08:24 UTC), q67 (the IEBus unit sending a write that no slave acknowledges; 2.71 ms simulated, 1,695 s, 08:04 to 08:34 UTC) and q68 (the SAME encoder starting its preamble; 1.07 ms simulated, 954 s, 08:15 to 08:33 UTC), 3 of 3 passed: 142 groups and 206 scenario runs (204 distinct), none failing. Then q69 (the KeeLoq transmitter sending a held press; 3.06 ms simulated, 2,103 s, 05:09 to 05:45 UTC on 2026-12-25), q70 (the NAVTEX transmitter sending a message; 2.56 ms simulated, 1,955 s, 05:09 to 05:43 UTC) and q71 (the DCS encoder sending two codes and the turn-off code; 1.02 ms simulated, 1,078 s, 05:09 to 05:28 UTC), 3 of 3 passed: 145 groups and 209 scenario runs (207 distinct), none failing. Then q72 (the CLTU receiver correcting single errors; 2.03 ms simulated, 1,446 s, 06:05 to 06:30 UTC on 2026-12-25), q73 (the JJY generator's first seconds; 2.23 ms simulated, 1,552 s, 06:05 to 06:32 UTC) and q74 (the SMBus device given a byte with PEC and a bad PEC; 2.83 ms simulated, 1,369 s, 06:20 to 06:45 UTC), 3 of 3 passed: 148 groups and 212 scenario runs (210 distinct), none failing. Then q75 (the BLE transmitter sending the specification's sample packet; 1.20 ms simulated, 838 s, 07:05 to 07:20 UTC on 2026-12-25) and q76 (the 802.15.4 O-QPSK transmitter's example frame; 1.68 ms simulated, 1,001 s, 07:12 to 07:30 UTC), 2 of 2 passed: 150 groups and 214 scenario runs (212 distinct), none failing. Then q77 (the ITM trace source sending a sync, stimulus writes of 1, 2 and 4 bytes and an overflow in Manchester; 1.14 ms simulated, 598 s, 07:47 to 07:58 UTC on 2026-12-25) passed: 151 groups and 215 scenario runs (213 distinct), none failing. Then q78 (the CAN FD receiver acknowledging an eight-byte frame; 1.69 ms simulated, 728 s, 08:53 to 09:06 UTC on 2026-12-25) passed: 152 groups and 216 scenario runs (214 distinct), none failing. Then q79 (the AIS transmitter and receiver passing a position report through one slot; 2.93 ms simulated, 1,917 s, 04:52 to 05:25 UTC on 2026-12-26) and q80 (the Mode A/C transponder answering a Mode A interrogation with SPI; 0.84 ms simulated, 849 s, 04:52 to 05:07 UTC), 2 of 2 passed: 154 groups and 218 scenario runs (216 distinct), none failing. Then q81 (the DSC transmitter's first three bits; 2.47 ms simulated, 1,550 s, 05:30 to 05:57 UTC on 2026-12-26) passed: 155 groups and 219 scenario runs (217 distinct), none failing. Then q82 (the SGPIO initiator sending three four-drive streams bit for bit and reading SDataIn back; 1.90 ms simulated, 1,041 s, 05:44 to 06:02 UTC on 2026-12-26) passed: 156 groups and 220 scenario runs (218 distinct), none failing. Then q83 (the eBUS master sending a one-byte broadcast after the first SYN; 2.33 ms simulated, 1,036 s, 06:24 to 06:42 UTC on 2026-12-26) passed: 157 groups and 221 scenario runs (219 distinct), none failing. Then q84 (the i-BUS sensor answering a discover poll; 1.53 ms simulated, 1,014 s, 07:21 to 07:39 UTC on 2026-12-26) passed: 158 groups and 222 scenario runs (220 distinct), none failing. Then q85 (the INSTEON transmitter's first packet at the zero crossing; 3.19 ms simulated, 1,672 s, 07:35 to 08:03 UTC on 2026-12-26) and q86 (the ACARS transmitter into the receiver, a short block; 2.99 ms simulated, 1,707 s, 07:45 to 08:14 UTC), 2 of 2 passed: 160 groups and 224 scenario runs (222 distinct), none failing. Then q87 (the TPMS sensor into the receiver on one chip, a burst at a 128-clock half-bit; 1.78 ms simulated, 907 s, 08:47 to 09:03 UTC on 2026-12-26) passed: 161 groups and 225 scenario runs (223 distinct), none failing. q88 (the Daikin receiver given two short frames, the first with a bad sum) is [pending: gate-level q88]; with it the totals will be 162 groups and 226 scenario runs (224 distinct). This replaces CI gl_test, which the packaging-only `gds` workflow no longer runs | [docs/VERIFICATION.md](docs/VERIFICATION.md) L5 has the list |
| Earlier hardenings | 19a5513 (the serializer, no receiver, built in CI), 060094f and the fallback fdd16ef: every row, with its run, cells, slack and gate-level results | `docs/AREA.md`, [VERIFICATION_REPORT section 6](docs/VERIFICATION_REPORT.md#6-physical-results) |
| Clock | Signed off at every corner at 45 MHz (22 ns): setup at the slow corner (1.08 V, 125 C) has +0.363 ns; typical +6.679 ns, fast +6.574 ns. The sign-off timing file `src/loom.sdc` declares one path false for setup, from the instruction memory's output to the host's debug-read register (16 flops), and a formal proof on the whole chip shows that path cannot carry a value in one cycle (`formal/dbgfp.sby`, explained in `docs/AREA.md`). 50 MHz (`info.yaml`) holds at the typical corner with about 4.7 ns to spare. Ethernet's 40 MHz is slower than the signed-off clock | [hardening/README.md](hardening/README.md), `docs/AREA.md` |
| Protocols | 324 programs in `firmware/`. 15 were written with the hardware. 305 were written after it (304 for protocols Loom was not designed for, plus `ps2_device`): 157 on fdd16ef's RTL, 10 on 19a5513's (two each for MFM floppy, EPC Gen2 RFID, IEEE 802.15.4, RDS and NFC-A), and 138 on the submitted RTL (two each for CRSF, MIDI, ISO 7816-3, FrSky S.Port, ccTalk, Atari SIO, the Amiga keyboard link, M-Bus, PROFIBUS DP, the IBM PC/XT keyboard link, Maerklin-Motorola, OpenTherm, AS-Interface, the PlayStation controller link, pulse dialing, Somfy RTS, the Macintosh M0110 keyboard link, Oregon Scientific v2.1, Bell 103, Apple LocalTalk, the Dreamcast's Maple bus, Z-Wave, the Apple II Disk II, the Nexa remote, ARINC 717, the Commodore 64 tape, FDX-B, the Game Boy Printer, line 21 captions (encoder and decoder), FlexRay (transmitter and receiver), NFC-V (card and reader), SRXL2 (device and master), MSF (generator and receiver), TPI (programmer and target), DYNAMIXEL Protocol 2.0 (servo and controller), PT2262/EV1527 (sender and receiver), Qi (modulator and decoder), Wireless M-Bus mode T1 (transmitter and receiver), T5577 (writer and tag), NOAA SAME (encoder and decoder), DCS (encoder and decoder), NAVTEX (transmitter and receiver), KeeLoq (remote and receiver), CCSDS CLTU (sender and receiver), JJY (generator and receiver), SMBus (device and host), Bluetooth LE advertising (transmitter and receiver), IEEE 802.15.4 O-QPSK (transmitter and receiver), Arm ITM trace on SWO (source and probe), CAN FD (transmitter and receiver), AIS (transmitter and receiver), SSR Mode A/C (transponder and reply decoder), VHF DSC (transmitter and receiver), SGPIO (initiator and target), eBUS (master and slave), FlySky i-BUS (servo receiver and sensor), INSTEON (transmitter and receiver), ACARS (transmitter and receiver), Toyota TPMS (sensor and receiver) and Daikin infrared (sender and receiver), one each for the S/PDIF receiver, the LocoNet node, the PJON node, the HART master, the SAE J1850 PWM node, the TI graphing-calculator link, the UPDI programmer, the DF1 node, the WWVB generator, the HP-IL loop device, the SD card host, the Mode S / ADS-B receiver, the ARP and ping station `eth_ping`, the quad-SPI flash reader, the USB Power Delivery sink, the VITC encoder, the IEBus node and the PS/2 device, whose host side is a design target). 3 drive the Ethernet blocks and were written with them (`eth_tx`, `eth_rx`, `eth_echo`), and 1 is the `hc595_seg7` trial. Each runs the same test bodies on the golden model and on the RTL through the SPI pads | `firmware/README.md`, `test/test_fw.py`, scenario counts in [Counts](docs/VERIFICATION_REPORT.md#counts) |
| RTL against an independent golden model | lockstep co-simulation compared on every clock cycle, on constrained-random programs with the host port driven during the run, in every CI run; with the receiver's line driven, 200 seeds and no divergence | `test/test_cosim.py` |
| Formal (SymbiYosys) | properties of the scheduler, FIFOs, timer, pins, SPI port, decoder and wait rule, proved for every depth (PDR or k-induction) apart from one bound checked to depth 40; thread isolation (a thread's state does not depend on what the other three run) proved for each of the four threads on a two-copy miter, with the receiver as a split proof; the serializer's and the receiver's properties (ERX-1 to ERX-14); the debug-read false path (DBG-FP). Four properties were false as first worded; each is a recorded finding, one of them a real bug | `formal/README.md` |
| Mutation testing | the receiver: 1,363 one-line faults in `loom_erx.v`, 1,191 killed and 172 documented equivalents, none open; its wiring in the rest of the chip, 71 faults, 65 killed and 6 equivalent. On 19a5513's RTL, the two modules changed since the freeze-time run: 385 faults, none open. The freeze-time run (d1ea0ac, 2026-09-29, 911 faults) found eleven test holes (closed) and one real bug (BUGS 11, fixed) | `docs/VERIFICATION.md` L7 |
| Test counts | cocotb tests on the submitted RTL, most of them through the pins: 808 of 808 passed in CI `test` run 49629084090 on main 033939f, and 909 of 909, with the firmware added since, in CI `test` run 50479032433 on main 77be7cf (2026-12-19; same `src/`). 3,726 Python tests on the tools and the golden model passed, 1 skipped, on 033939f before the push, in eight shards ([VERIFICATION.md](docs/VERIFICATION.md#ci-matrix) has the detail of that run) | `test/`, `tools/tests/` |
| IHP SRAM macro on cmos5l | the 512x16 macro hardens and passes all nine precheck checks and the gate-level test; the recipe is written up | `docs/tt_cmos5l_facts.md` section 11 |

`docs/VERIFICATION_REPORT.md` puts the evidence together, with what each
layer would miss.

The measured counts in this README (programs, test modules, scenarios,
`.bounded` lines and BUGS rows) come from `python -m tools.counts`.
Protocol, family, gate-level and CI counts are counted by hand or given
by the run they cite, and so is the split of the programs written after
the hardware: the script counts 309 `.loom` files that are not design
targets, and the 305 leave out `eth_tx`, `eth_rx`, `eth_echo` and
`hc595_seg7`. The table, with the source of each figure, is in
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
| Board | a 40 MHz clock, a line driver, the 10BASE-T filter, magnetics, an RJ45 | magnetics, termination, a comparator for the data and a squelch comparator for the carrier, a delay line with three taps (RXD delayed three ways, on IN2 to IN4) |

`eth_echo` joins the two on two threads and sends every good frame back
with the addresses swapped, with no host in the loop. `eth_ping`,
written later on the same RTL, makes the chip a station a PC can ping:
it answers ARP and ICMP echo requests by itself (frames up to 288
bytes). Receive is judged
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

Every post-hardware protocol, 175 of them in 12 families, has a row in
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
  magnetics, termination, two comparators and a delay line with three
  taps on IN2 to IN4, which are then not free for other programs. None of that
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
    it. There are 169 in 104 programs (`python -m tools.counts`, which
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
each family and what the later ones reused. The table has 175 rows: 165
protocols, and 10 rows of family F12 (bridges and live reprogramming).
Together they use 304 of the 305 post-hardware programs, all in
`firmware/`, each with a row (time to green, words and commit) in
[docs/FLEXIBILITY.md](docs/FLEXIBILITY.md). The one left out, `ps2_device`,
is the device side of PS/2, a design-target protocol, so it has no row
here; FAMILIES.md places it in the PS/2 row of F3.

FAMILIES.md counts more because it also places the 15 programs written
with the hardware, for 10 design-target protocols: 165 + 10 = 175
protocols and 305 + 15 = 320 programs.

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
| F1 | FlexRay frame coding at 2.5 Mbit/s | `flexray_tx`, `flexray_rx` | every byte behind a byte start sequence (HIGH then LOW), the frame between a TSS, an FSS and an FES; the receiver resynchronises on every BSS edge as a start-stop receiver does, but takes one sample a bit timed in 4-clock slots instead of the specification's eight samples and majority vote (a thread has 4.5 slots a bit); the 11-bit header CRC on the bit engine's CRC unit, the 24-bit frame CRC from a nibble table, checked after the frame, which leaves a blind time; the host supplies the header CRC (spec 4.5.2); TxD edges 0 to 3 clocks off their ticks against an electrical specification not read; 2.5 Mbit/s only, no start-up, clock synchronisation or schedule; the two do not load together; from the FlexRay Protocol Specification 2.1 Rev. A; real rate on the RTL |
| F1 | Spektrum SRXL2, half duplex | `srxl2_device`, `srxl2_master` | 8N1 at 115200 baud on one wire that both ends turn round with `OEP`; addressed packets of 5 to 80 bytes under a CRC-16/XMODEM on the bit engine's CRC unit (built for USB and CAN), fed as in `crsf_rx`; the handshake, then control packets whose ReplyID opens one device's answer slot, decided between the master's last stop bit and the device's first start bit; neither the specification (Rev K) nor Spektrum's reference code gives an answer window, so the 1.5-bit turnaround is the program's choice, and push-pull drive is too (the specification is silent); not done: unit ID 0's unprompted handshake, 400000 baud, failsafe's disabling of unsent channels, the return to the handshake after 50 ms without the master; the specification's own errors noted, not used; the two do not load together, and each runs on thread 0 only |
| F1 | ROBOTIS DYNAMIXEL Protocol 2.0 (servo bus, 57600 baud by default) | `dxl_servo`, `dxl_master` | 8N1 on one half-duplex wire turned round with `OEP`; packets found by the header FF FF FD 00 and kept free of it by byte stuffing, with a length that counts the stuffed bytes; CRC-16/UMTS on the bit engine's CRC unit (built for USB and CAN) seeded with 0x0E28, the header's CRC, fed as in `srxl2_device`; from the ROBOTIS e-Manual's Protocol 2.0 and CRC pages, checked against the RevEng catalogue and the e-Manual's seven example packets; the servo's Return Delay Time on a 2-us tick, measured on the pin in every answer; under a Return Delay Time of 40 the answer can be late (26 to 78 us of work); fastest proved 378 kbit/s, 1 Mbit/s out of reach; broadcast PING timing, the bad-CRC answer and two more answers are unchecked choices; the two do not load together; the RTL ran a scaled 128-clock bit |
| F1 | FlySky i-BUS (115200 baud 8N1): servo receiver and sensor | `ibus_servo_rx`, `ibus_sensor` | 32-byte servo frames (14 slots and a checksum) found by the 500 us gap, the slot table published only for a good frame, lost frames counted at a 7 ms period; two sensors on the half-duplex sensor wire answering discover, type and value polls 11.5 bits (about 100 us) after the poll, `OEP` turning the wire round; no formal standard: from Betaflight, IBusBM and ArduPilot, file by file, IBusBM's captured servo frame and ArduPilot's four worked sensor packets reproduced byte for byte; the 7 ms period, the 100 us answer delay and the frame gap unchecked; a low stop bit stalls reception; the sensor answers the host's base address and the next, not the next free one; RTL servo frames 0.6 ms apart; no servo transmitter; the two run together on threads 0 and 1 |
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
| F2 | Sega Dreamcast Maple bus | `maple_host`, `maple_dev` | two lines that take turns as clock and data, 0.5 us a phase: one `IN` on a two-pin group reads both lines, one `OUT` sets both, every clock fall a staged write exactly 24 clocks apart; start and end patterns, the wire's reversed byte order, an XOR checksum and framing by length in firmware; the data line is read 4 to 7 clocks after a clock fall and falls must be about 20 clocks apart, which meets Comstedt's timing but not dreamcast.wiki's measured real-hardware worst case (unchecked), so it may misread real Sega hardware; Sega published no specification; the two programs do not load together and never ran against each other, only against models |
| F2 | SD memory card host, SD bus mode | `sd_host` | the host makes CLK and drives CMD push-pull for a 48-bit command, then releases it (`OEP`) and hunts for the card's start bit within 64 clocks; the CRC unit runs SD's CRC7 both ways (a right response leaves 0); 48- and 136-bit responses; the host side runs card identification (CMD0, CMD8, ACMD41, CMD2, CMD3); CLK pauses between frame parts and commands, which the specification allows; no block read (DAT0 unused); the RTL runs a scaled 1.89 MHz clock, the model also 391.8 kHz; the free specification's timing section is blank, so the response window is from a Microchip data sheet |
| F2 | Game Boy link port and the Game Boy Printer | `gbprinter_dev`, `gbprinter_host` | a byte swapped both ways MSB first on the console's 8192 Hz clock (the shift register in manual mode samples, `OUT` with `REV` sends); the printer hunts for 88h 33h, takes the length from the packet's own header, checks a 16-bit sum and answers 81h and a status byte in two fixed slots, never waiting on the host (a word with no room is dropped and flagged); a 100 ms packet time-out from timed waits; the console stages every clock edge on its tick; the clock edges come from an open emulator (Nintendo's manual not read); the byte gap, the per-byte time-out, the busy and print times and the compression are unchecked; the RTL ran a scaled clock with one-tile packets, the real rate on the model |
| F2 | Quad-SPI NOR flash: JEDEC ID, volatile quad enable, Fast Read Quad Output (6Bh) | `qspi_flash` | the command and address one bit a clock on IO0, then IO0, IO2 and IO3 released (`PIN_OE`) before the eight dummy clocks and four data lines a clock gathered into bytes through one `IN` group; the PSRAM selects of the Tiny Tapeout QSPI Pmod held high; from the Winbond W25Q128JV data sheet; 1.42 MHz in the quad phase, about a hundred times below the flash's limit, because a data half period is one tick and the schedule is proved only down to 16 clocks; SCK's high phase after each byte stretched from 16 to 80 clocks while the byte is stored; which flash the Pmod carries unchecked; quad enable written volatile; no EBh, QPI, DTR, write or erase; the real rate on the RTL |
| F2 | AVR Tiny Programming Interface (TPI), ATtiny4/5/9/10 | `tpi_host`, `tpi_target` | UART-like frames (start, 8 data, even parity, 2 stop) on one data wire clocked by the host; the host clocks the guard time (128 + 2 idle bits after reset, GT + 2 for every TPIPCR setting) and lands every TPICLK edge with the deadline-latched write, 891 kHz at 45.45 MHz against the 2 MHz maximum; from Microchip DS40002060A chapter 15 and Table 17-9; SKEY byte order and SSTPR's low byte from avrdude, unchecked in the data sheet; the target follows TPICLK only to about 260 kHz and its answer can come 220 ns after the falling edge against tCLOV's 200 ns; open drain, no collision detection; the target runs alone |
| F2 | CCSDS telecommand CLTU (BCH(63,56), the randomizer), on a bit-clocked line | `cltu_tx`, `cltu_rx` | the start sequence, codewords of seven octets and a parity octet from the CRC unit (built for USB, CAN and CRC-8), fill and the 64-bit tail; the receiver finds the start sequence with one error allowed, corrects one error a codeword by a syndrome table, rejects two and ends on the tail; from CCSDS 231.0-B-4, whose tail drawing (72 bits) disagrees with its text and hex note (64 bits; the programs follow the text); Yamcs's test vectors reproduced, its CLTU octet for octet on the pin; synchronous NRZ-L with a bit clock is the program's choice (CCSDS 401 not read); single-error-correcting mode only in firmware; one frame of at most 256 octets a CLTU; the RTL ran the real floor, a bit in 232 clocks |
| F2 | SGPIO (SFF-8485), the drive-backplane LED bus: initiator and target | `sgpio_init`, `sgpio_target` | SClock, SLoad and SDataOut on three open-drain pins changed by one OUT write on the SClock rise and latched on the fall (7.2, Table 5 note b), 99.7 kHz with every Table 5 minimum met; the stream framing, L0..L3 vendor bits, two blink generators and the activity stretch on a 1/64 s time base made in firmware; the target syncs on five zeros and a one, keeps the stream, lights LEDs and returns SDataIn; from SFF-8485 Rev 0.7, intel/ledmon `smp.c` as a cross-check, SFF-8489 not read; Table 16's blink read as the period, as ledmon does; Table 27's 100b taken as enable, 101b as off; MAXIMUM ACTIVITY ON, FORCE and STRETCH ACTIVITY OFF and the general-purpose mode of 8.3 not implemented; the target keeps streams up to 48 bits and has LED pins for drives 0 and 1 only; an answer that finds OUTQ full is dropped; `sgpio_init` spills into thread 1, so threads 1 and 2 must not run with the pair; the RTL ran a scaled time base at the real bit rate |
| F3 | TM1637 | `tm1637_controller`, `tm1637_device` | I2C-shaped but not I2C (no address, LSB first); two programs sharing `OD_MASK` need the set-and-read-back rule |
| F3 | MIPI I3C Basic, SDR | `i3c_controller`, `i3c_target` | SDA switched between open drain and push-pull inside a frame with per-pin `OEP`/`SETP`; 48-bit ID arbitration in ENTDAA |
| F3 | Commodore serial bus | `cbm_iec_host`, `cbm_iec_device` | ATN, CLK and DATA open drain with a handshake per byte, EOI signalled by a delay, and a talk turnaround |
| F3 | Amiga keyboard link | `amiga_kbd`, `amiga_host` | the keyboard owns KCLK and sends each byte rotated and active low, three phases of about 20 us a bit; the computer's handshake pulse on KDAT after each byte; with no handshake in 143 ms the keyboard resyncs and sends 0xF9; a handshake shorter than 20 us right after the eighth bit is missed |
| F3 | IBM PC/XT keyboard link | `xt_kbd`, `xt_host` | one-way frames of two start bits and eight data bits with no parity or stop bit; the computer stops the keyboard by holding DATA low and resets it by holding CLK low for 20 ms; it reads DATA at the CLK fall, and the keyboard holds DATA long enough for a rise-reading computer too; the IBM Technical Reference itself was not read (its figures are quoted second-hand), the 60 us CLK high time has no source, and the reset threshold, the delay to 0xAA and the +-10 % test timing are chosen figures |
| F3 | TI graphing-calculator link | `tilink_node` | two open-drain lines and no clock: each bit is a self-timed handshake (the sender pulls one line, the receiver acknowledges on the other), bounded only by a time-out, so the program has no deadline pair; both lines read at one edge by the pin group; packets framed and checked, ACK or checksum-error answer; a released line must stay high 4 clocks, so the node idles a guard time after each byte it receives; a calculator's own time-outs unchecked |
| F3 | Macintosh M0110 keyboard link | `m0110_kbd`, `m0110_host` | the keyboard always drives CLOCK; the Mac pulls DATA low to ask for a one-byte command (400 us cycles) and gets a one-byte reply (330 us cycles), MSB first; the Inquiry's quarter-second wait for a key is a `WAITB` with a deadline time-out; no Apple document read first-hand, so the timings (Apple's Technical Information as quoted by TMK) and the command codes (TMK's `m0110.h`) are unchecked; no key matrix |
| F3 | SMBus 3.1 (PEC, clock-low timeout, ARP) | `smbus_device`, `smbus_host` | I2C with SMBus's protocol layer in firmware: Byte, Word, Block and Process Call, the PEC appended and checked on every transaction (a bad PEC NACKed), the 25 to 35 ms clock-low timeout, and ARP with bit-by-bit UDID arbitration; the CRC unit's `smbus8` preset was put in the hardware for SMBus PEC, so only the CRC part was anticipated; two Loom devices on threads 0 and 2 arbitrate ARP against each other; the device answers 51 clocks after an SCL fall against 54 at the 400 kHz class, and SMBus 3.1 (2018) gives no data-valid time; device and host cannot be loaded together; the host's ARP loop runs on the PC and the host has no clock-low timeout; the RTL ran the 400 kHz class and a scaled timeout |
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
| F5 | HP-IL, the Hewlett-Packard Interface Loop, at the line interface's logic side | `hpil_device` | a bit is a pulse pair of about 1 us each (positive then negative for a 1), a frame 11 bits after a sync bit of four pulses; the device receives on two lines and passes every frame on round the loop on two more, and answers AUTO ADDRESS; the receiver polls both lines with `JP`, times each pulse with `WAITP` and its timeout, ignores one ringing pulse and frames by the sync; the sender sets both outputs at one edge through the OUT pin group on deadline-latched ticks of 1.056 us, with 3.17 us between bits; timing from HP's interface specification (82166-90017), read after a first version from secondary summaries broke three of its rules; the two-line pin model is an inference; deaf while it retransmits, and it retransmits 4.9 to 5.8 us after a frame where HP's specification asks for at once; 103 words; runs at the real rate on the RTL at the signed-off clock |
| F5 | Apple II Disk II, DOS 3.3 track format | `disk2_write`, `disk2_read` | no clock cells: a 1 is a transition in its 4 us cell, a 0 none, and 6-and-2 group coding keeps each disk byte's top bit set with at most two 0s in a row; the writer stages every transition (exact to the clock, slack 73 clocks a cell), the reader stamps them with `WAITP` and `NOW`, classifies intervals in a fixed window (tested to 0.15 cell of jitter) and frames bytes by their first 1; 6-and-2, 4-and-4, self-sync bytes and both checksums in firmware; the two do not load together; the drive's line conventions are unchecked and no disk image was used; real 4 us cell on the RTL |
| F5 | ARINC 717 flight data recorder link (Harvard bi-phase) | `a717_tx`, `a717_rx` | 12-bit words LSB first in one-second subframes, each opened by its sync word, every transmitter edge a deadline-latched write; the receiver decodes by edge spacing (`ltc_rx`'s decoder) and locks on two sync words one subframe apart and in order; the sync words and bit order first came from a brief and were then checked against the Holt HI-3717 data sheet (DS3717 Rev. B, pages 7, 9 and 10); the ARINC specification is not free and was not read; tolerance, levels and the loss-of-sync rule are unsourced; while waiting on one candidate sync word the receiver does not search; the RTL ran a scaled half-bit and short subframes |
| F5 | FDX-B animal identification (ISO 11784/11785, 134.2 kHz), at baseband | `fdxb_tag`, `fdxb_reader` | differential biphase through the NRZI encoder built for USB (a bit is the half-symbol pair (0, b)), CRC-16/KERMIT from the bit engine's CRC on a pin that drives nothing, a 128-bit telegram in data memory; the tag counts field edges as `em4100_tag` does, the reader makes the field and corrects a half-bit phase error before the header; the ISO texts are sold and were not read: the sources are open decoders (Proxmark3, Flipper) and a patent; which field edge a real tag counts and the line's polarity are unsourced; HDX not done; the RTL ran a scaled field, the real 134.2 kHz on the model |
| F5 | IPv4 ping over 10BASE-T: ARP and ICMP echo | `eth_ping` | the Ethernet blocks do the Manchester code and the CRC-32 and know nothing above the MAC header; the firmware filters addresses, answers ARP, checks the IPv4 header and its checksum, and builds the echo reply in place: the address swap leaves the IPv4 checksum right and the ICMP checksum is updated by RFC 1624 with one end-around carry; frames up to 288 bytes with the FCS (code and buffer share 512 words); the ICMP request checksum is not verified; no ARP cache; replies need link pulses on; no captured frame replayed |
| F5 | USB Power Delivery sink on CC (BMC at 300 kbit/s) | `usbpd_sink` | biphase mark code through the bit engine's NRZI decoder and encoder (built for USB), the receiver re-timed by `WAITE` on every cell boundary; 4b5b symbols, the SOP, a software CRC-32 by a nibble table (the CRC unit holds 16 bits) checked against its residue during the message, and the GoodCRC 45.5 to 47.1 us after the message; the coding is from Chromium EC and Linux sources, the timing checked against the USB PD Specification, Revision 3.3 (bit rate, end-of-message drive, the 25 us inter-frame gap, the 195 us reply deadline tTransmit, TXEN within 1 us of the first edge), which found the first version answering too soon and raising TXEN too early, both fixed and tested; no Hard Reset detection, no collision avoidance, the host owns MessageIDs and retries; the whole chip (threads 0 and 1); the real 300 kbit/s on the RTL |
| F5 | Qi wireless-power packets (differential bi-phase at 2 kbit/s), at baseband | `qi_rx_tx`, `qi_decode` | UART-like 11-bit bytes (start, 8 data, odd parity, stop) inside the bi-phase code, a preamble of 11 to 25 ONEs, the length from the header, an XOR checksum, and packets repeated with a gap; every edge staged on a fractional 250 us half-bit tick; the decoder re-times on every edge with the tick restart and accepts each edge within a quarter-bit; from WPC's Communications Physical Layer v1.3 and Parts 1 and 2 v1.2.3; Qi v2.0 not read; where the modulator goes off after an odd-length packet and where the 6 ms of silence is measured from are the program's readings; at the logic-level modulator signal, no coil; the RTL ran scaled ticks, the real 2 kbit/s on the model |
| F5 | Wireless M-Bus mode T1 (3-out-of-6 chips at 100 kchip/s, frame format A), at baseband | `wmbus_t_tx`, `wmbus_t_rx` | every nibble a 6-chip word with three ones, behind a preamble and a 10-chip sync word; a CRC-16 after the first 10 bytes and every 16 after, on the CRC unit (built for USB and CAN) fed by `SHO` to pin 31 and checked by its residue; the receiver gathers code words with `SHI` and decodes them through a table in thread 2's quarter; EN 13757-4 not read: from TI AN067, rtl_433 and the RevEng catalogue; the receiver decodes only 91 to 106 kchip/s, short of AN067 Table 7's 88 to 112; two rtl_433_tests frames replayed from their decoded content (the capture files are not in the repository); no radio, mode T1 only |
| F5 | T5577 (ATA5577C) rewritable 125 kHz RFID tag: write by field gaps, Manchester answer, at baseband | `t5577_writer`, `t5577_tag` | the writer codes each bit as a field-on time between gaps with deadline-latched pin writes and reads the answer with the bit engine's Manchester decoder (built for 10BASE-T); the tag measures gaps with timed waits and answers through the Manchester encoder, its blocks and lock bits in data memory; from Microchip's ATA5577C data sheet DS70005357B, which does not say where a gap separation is measured, so the writer meets both readings with 3 field clocks to spare; the writer reads Manchester answers only; the Loom tag has no page 1, password, AOR or code but Manchester and counts its own 125 kHz; the RTL ran a scaled field clock, the real 125 kHz on the model |
| F5 | Arm ITM trace on SWO (Manchester or NRZ), the trace output of a Cortex-M debug port beside SWD | `itm_swo_tx`, `itm_swo_rx` | ITM synchronization, stimulus-port, overflow and local-timestamp packets framed as the TPIU does, chosen by the TPIU_SPPR TXMODE values; SWO's Manchester is the opposite convention to the bit engine's IEEE 802.3 encoder, so the engine's INV bit turns one into the other, and the decoder's missing-transition flag is exactly the TPIU's stop symbol; from ARMv7-M ARM DDI 0403D Appendix D (the D issue is cited; the E issue could not be fetched) and CoreSight Components TRM DDI 0314H 11.11.2, with the open-source orbuculum decoder read as a cross-check; the 16-bit timestamp counter wraps (57.7 ms at the floor); the one-byte timestamp form is never sent; Overflow only on the host's command; no DWT, Extension or Global timestamp packets; the probe takes Manchester only (NRZ SWO is a UART, which the shipped `uart_rx` reads); 568.2 kbit/s Manchester at the floor |
| F5 | AIS, the ship Automatic Identification System, at baseband | `ais_tx`, `ais_rx` | `hdlc_loopback`'s bit loops (NRZI on the bit engine, FCS on the CRC unit, zero-bit stuffing in firmware) with AIS's ramp, 24-bit training sequence and no address or control field, at 9,600 bit/s in 256-bit TDMA slots kept in the absolute deadline register; TXEN keys the radio, Figure 8's TTS, T2 and T3 each within one 4-clock slot; the receiver re-phases on every edge and accepts a sender 3 % slow to 2 % fast (model); from ITU-R M.1371-6 (cited because -5 is no longer served), the CRC held to CRC-16/IBM-SDLC, a pyais type 1 position report as the vector; no UTC or 1PPS slot synchronisation, no GMSK, the slicer not trained; threads 1 and 2 must not run with `ais_tx`; the RTL ran a scaled bit, the real rate on the model |
| F5 | Toyota tyre-pressure sensor (Pacific Industrial PMV-C210; differential Manchester at 10 kbit/s), at baseband | `tpms_tx`, `tpms_rx` | the bit engine's Manchester coder sets each half from the bit alone and cannot make differential Manchester, so the sender lands every edge with the deadline-latched write on a fractional 50 us tick and keeps the line level in code position (two copies of the bit loop), and the receiver times edges with `WAITE ... ANY, T` and `NOW`; a 14-half preamble, a 72-bit frame and a CRC-8 (polynomial 0x07, initial value 0x80, not a named catalogue CRC) in firmware; no maker document: reverse-engineered by the rtl_433 authors (`tpms_toyota.c`, issue 706); two rtl_433_tests recordings reproduced bit for bit, not copied into the repository; the sources disagree on the half-bit (52 us, 50 us, 49.5 to 51 us measured), the sender uses 50 us and the receiver takes about 44 to 56 us; the decoder header's three trailer bits against one in the recordings (one sent); the enable lead of one half is the program's choice; no glitch filter; the RTL ran a scaled half, the real rate on the model |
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
| F6 | MSF time code (UK, 60 kHz), at baseband | `msf_gen`, `msf_rx` | two bits a second, so four second shapes (100, 200 or 300 ms off, or off 100, on 100, off 100), a 500 ms marker, odd parity over whole fields, the 01111110 identifier and DUT1, every edge on its exact 1 ms tick; the receiver classes each second by its edges and reads the minute back from its end, so a 61-second minute needs no flag; from NPL's two-page document, cited by page and heading; where a leap second goes inside the minute NPL does not say (the generator's choice), no negative leap seconds; the receiver's windows are the author's midpoints and it needs TICK_INT 2 or more; the host sends every minute; the RTL ran a scaled tick, real seconds on the model |
| F6 | Nexa / HomeEasy self-learning remote (433.92 MHz OOK), at baseband | `nexa_tx`, `nexa_rx` | a 32-bit command (26-bit house code, group, on/off, unit, an optional dim level), each bit two symbols of a pulse of T and a gap of T or 5T; the sender places every edge with the deadline-latched write on a tick of T/2; the receiver times each symbol from rise to rise against `WAITE`/`WAITP` timeouts and checks the pairing; two frames recorded from real remotes (rtl_433_tests) decode to their recorded fields; no vendor specification is public, the sources disagree on T and on the dim symbol, which is unchecked; no glitch filter; the RTL ran a tick 184.7 times faster, the real rate on the model |
| F6 | PT2262 and EV1527 remote codes (433 MHz OOK), at baseband | `pt2262_tx`, `pt2262_rx` | pulse cycles of 4:12 or 12:4 in units of the remote's own oscillator, a 4:124 sync; PT2262 tri-state pins as pulse pairs; the receiver takes the unit from the sync's 1:31 shape, scales every window from it and accepts two matching words; from the PT2262 V3.8, PT2272 V3.6 and RT1527/EV1527 data sheets and rtl_433; inside a burst the two formats are one waveform, so an EV1527 code with no long-short pair is reported as PT2262 pins; one word each from two rtl_433_tests captures replayed at their measured pulse widths (the capture files are not in the repository); the PT2272's windows are unpublished, so the receiver's are its own; the receiver spills into thread 2's quarter; the RTL ran a scaled alpha |
| F6 | KeeLoq code-hopping remote and receiver (HCS301 code word, OOK at baseband) | `keeloq_tx`, `keeloq_rx` | the 528-round KeeLoq cipher computed on the chip, 1.55 to 1.65 ms at 45.45 MHz, with the key in data memory; the 66-bit code word as 1:2 and 2:1 pulse widths of 3 TE, every edge a deadline-latched write; the receiver slices each bit by its own high and low, decrypts and applies the data sheet's counter window, blocking a replay; frame and window from the HCS301 data sheet DS21143B; the cipher from the published description, checked against two open implementations and two published test vectors, no Microchip document of the cipher read; the counter steps once a press (the data sheet reads both ways); the receiver's pulse windows are the program's choice; one learned transmitter, no learning mode; no attack or key recovery; both programs spill into another thread's quarter; the RTL ran a scaled TE |
| F6 | JJY time code (Japan, 40 and 60 kHz), at baseband | `jjy_gen`, `jjy_rx` | one bit a second as a 0.2, 0.5 or 0.8 s full-carrier pulse (a marker, a 1, a 0), the inverse of WWVB's sense and width order, every edge on its exact 1 ms tick; PA1 and PA2 parity with `PAR`; the generator counts minute, hour, day of year, year and day of week on the chip, where `wwvb_gen` and `dcf77_gen` take every minute from the host; the call sign in Morse in seconds 40 to 48 of minutes 15 and 45; the receiver classes widths halfway between NICT's and syncs on the double marker; from NICT's page and its two time-code figures, whose example minutes are reproduced bit for bit; the Morse unit (90 ms) is the program's choice, unchecked; leap years right for 2000 to 2099 only; no leap second inserted; one pin cannot tell the call sign's "off" from "reduced"; both programs spill into another thread's quarter; the RTL ran a scaled tick, real seconds on the model |
| F6 | Mode S / ADS-B replies (1090 MHz PPM, 1 Mbit/s), at baseband | `adsb_rx` | a receiver only: a rise restarts the half-bit tick (`CSRW TICK_INT`), `SHI` takes one sample a half bit, the 8 us preamble must match exactly, DF picks 56 or 112 bits, every bit's halves must differ, and the CRC-24 remainder is computed in software after the frame (the CRC unit is 16 bits wide); proved for ticks of 22 clocks, so it needs a clock of 44 MHz or more; misses a reply that arrives during its 68 to 135 us decode; no bit correction; ICAO Annex 10 not read; 174 words, so thread 1 must not run; the real 1 Mbit/s on the RTL |
| F6 | SSR Mode A/C transponder and reply decoder (1030 MHz interrogation, 1090 MHz reply pulses), at baseband | `modeac_xpdr`, `modeac_rx` | P1, P2 and P3 timed with conditional waits against a deadline (Mode A answered for P3 7.55 to 8.45 us after P1, Mode C 20.40 to 21.55 us), P2 suppression for 35 us, and a reply 2.93 to 2.99 us after P3 with F1, F2, 12 code pulses, X and SPI, every edge deadline-latched on a 1.45 us / 6 tick; the receiver restarts its tick on F1 and reads 0.35 to 0.55 us pulses moved 0.10 us; from the KT 76C installation manual Table 1-1, Wikipedia (ATCRBS, Gillham code) and dump1090 `mode_ac.c`; ICAO Annex 10, RTCA DO-181 and FAA Order 1010.51A not read; a logic line has no amplitude, so a pulse at P2 is read as "P2 at least as strong as P1", the detector's job; P3 width not checked; Gillham decoded in the model, the receiver reports the raw 12 bits; a Mode S interrogation's suppression not tested |
| F6 | Daikin air-conditioner infrared (DAIKIN, the 35-byte message of ARC433 remotes) | `daikin_tx`, `daikin_rx` | the unit's whole state sent at every press: a five-bit leader and three frames of 8, 8 and 19 bytes, each with a sum byte, pulse distance on `ir_nec_tx`'s 38 kHz carrier; the state in data memory (`LD`/`ST`), edited by byte or bit field by the host, the sums added while the frame goes out; the receiver checks each frame's sum with timed waits; Daikin publishes no specification: IRremoteESP8266's `ir_Daikin.h` times and unit tests, ToniA's arduino-heatpumpir as the second source, the two up to 20 % apart and ToniA sending no leader; the `SendDataOnly` test state has wrong sums, so it checks timing only; duty 1/3, not the source's 50 %; no glitch filter in the receiver; never tried on a real unit; the RTL ran scaled ticks, whole messages at the real tick on the model |
| F6 | Commodore 64 Datasette tape (KERNAL format) | `c64tape_save`, `c64tape_load` | pulses of three lengths, each a whole square-wave period, a byte marker, pulse-pair bits LSB first, odd parity, a countdown, an XOR checksum and the block written twice; the loader classes each period into one of three windows and reports the first good copy; both programs run past their quarter (saver thread 0, loader thread 2); the host sends the data twice; the leader counts are the author's own count from the KERNAL listing and the loader's windows the author's midpoints; no loader test at the real rate; the RTL ran a 1.5 MHz board; a known gap when a later block's first copy is missed entirely |
| F6 | ISO/IEC 15693 (NFC-V) vicinity card and reader, at baseband | `nfcv_card`, `nfcv_reader` | "1 out of 4" pulse-position requests, each pause timed by its rise, the card re-anchoring its grid on the reader's pauses; the answer as Manchester on a 423.75 kHz subcarrier with its own SOF and EOF, made with `SETP ... D` on a fractional tick; INVENTORY (one slot, mask, AFI) and READ SINGLE BLOCK; CRC-16/IBM-SDLC, the same parameters as ISO/IEC 14443-3 B's CRC; ISO/IEC 15693 is sold and was not read: sources are the ST LRI2K data sheet (DocID12112 Rev 9), Proxmark3 and the RevEng catalogue; one slot, so one card in the field; silent on unsupported requests (the safer reading, unchecked); the pause tolerance is unsourced; the RTL runs a doubled carrier rate (host-set timing), the model the real rate; the two run one at a time |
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
| F7 | Z-Wave (ITU-T G.9959) R2 and R1, at baseband | `zwave_tx`, `zwave_rx` | the data line of an FSK radio module: 40 kbit/s NRZ and 9.6 kbit/s Manchester, every symbol a staged write; the receiver recovers the symbol clock from edges at 1/8 symbol and, for R1, uses the bit engine's Manchester decoder with the pin inverted; preamble, start of frame, the length field and the XOR checksum in firmware; no R3, no MAC (no address filter, acknowledgement or retry), no radio control; no over-the-air capture, the frame is the waving-z example; real rate on the RTL (R2) |
| F7 | NOAA Weather Radio SAME / EAS alert headers (AFSK at 520 5/6 bit/s) | `same_enc`, `same_dec` | a bit is exactly 4 cycles of the mark tone and 3 of the space tone, so the encoder stages every edge on a 1/24-bit tick with no phase accumulator; 16 bytes of 0xAB, LSB-first ASCII with no start or stop bits, the header three times with one-second pauses, NNNN; the decoder times half-cycles against `NOW`, aligns on the preamble and votes the three copies bit by bit (NWS Instruction 10-1712's recommendation); from 47 CFR 11.31 and NWS Instruction 10-1712, the bit order stated only in the latter; the two-tone attention signal is not sent (one square wave cannot carry two tones); the decoder holds four locations a copy with the encoder loaded, thirteen alone; the RTL ran shortened headers on a scaled bit, the real rate on the model |
| F7 | NAVTEX, SITOR-B (CCIR 476 FEC, 100 Bd), at baseband | `navtex_tx`, `navtex_rx` | the 7-unit constant-ratio code, every character sent twice five slots apart, phasing, phasing fill when the host falls behind, the end of emission, every bit edge staged on a 1/16-bit tick; the receiver runs an early/late gate bit clock, phases, de-interleaves and keeps the unmutilated copy; from ITU-R M.476-5, M.625-4 and M.540-2; baseband only (no 518 kHz FSK); the receiver tracks a sender +-1 % off rate and loses the slot grid at 2 % (M.476 asks for 30 parts in 10^6); it spills into thread 1's quarter; the phasing order, the four-error rule and the end rule are the program's choices; the RTL ran a scaled bit, the real 10 ms bit on the model |
| F7 | DCS (Digital-Coded Squelch, Golay (23,12) at 134.4 bit/s), at baseband | `dcs_tx`, `dcs_rx` | the Golay check bits on the CRC unit (built for USB and CAN), the codeword sent endlessly LSB first, normal or inverted, the turn-off code on stop; the decoder searches all 23 rotations, normal and inverted, after every bit, and opens after two codewords (342 ms, inside ETSI's 350 ms); from ETSI TS 103 236 V1.1.1, whose 83 Table 2 codewords the generator reproduces; the turn-off code is unchecked (a hobby measurement and a wiki); rotations alias, so the decoder is told which code to watch; errors are rejected, not corrected; the decoder's rate window is 0.98 to 1.08 of nominal, under 0.5 % to spare on the fast side; it spills into two quarters; the RTL ran scaled bit times |
| F7 | Bluetooth Low Energy advertising (LE 1M, ADV_NONCONN_IND), at baseband | `ble_adv_tx`, `ble_adv_rx` | the 1 Mbit/s bit stream for an external GFSK radio: preamble, access address 0x8E89BED6, PDU and CRC-24, whitened by the channel's 7-bit LFSR; the CRC unit is 16 bits wide and a bit is 11 slots, so the CRC-24 and the whitening are computed in firmware before sending (and checked after receiving), which rules out the 150 us turnaround (no scan response or connection; non-connectable advertising needs none); from Core Specification v5.4 Vol 6, whose Part C sample packet the transmitter puts on the pin bit for bit and whose whitening sequences the model reproduces; a bit of 45 + 116/256 clocks, 31 ppm short of 1 us (limit 50); ADV_NONCONN_IND only; baseband only; one sync a packet, no timing tracking; each program spills into another thread's quarter |
| F7 | IEEE 802.15.4 O-QPSK PHY, 2450 MHz band, I and Q chips at baseband | `oqpsk_tx`, `oqpsk_rx` | each 4-bit symbol as one of 16 32-chip sequences, even chips on I and odd on Q; the transmitter at the full 2 Mchip/s on three threads (I rail, Q rail, framer), the Q rail's tick grid restarted 23 clocks after the I rail's for the half-chip offset (Tc is 22.73 clocks: 0.27 clock long), the FCS from the CRC unit; the receiver correlates each symbol against all 16 sequences in firmware, so it runs at about a tenth of the chip rate (Tc 212 clocks): no hardware correlator; up to 5 wrong chips a symbol decoded; the receiver does not check the FCS or track the chip clock; from IEEE Std 802.15.4-2006; pulse shaping and RF off chip |
| F7 | VHF Digital Selective Calling (ITU-R M.493), at baseband | `dsc_tx`, `dsc_rx` | ten-unit characters (seven information bits and a count of B elements), each sent twice five slots apart behind a dot pattern and phasing, closed by an ECC and EOS; the 1,300/2,100 Hz FSK made on the chip as a phase-continuous square wave at 273 ticks a bit (13 x 21), so every crossing lands exactly on a tick: 1,200.016 bit/s at 45.45 MHz; the receiver takes hard bits, phases, merges both copies and checks the ECC, and decodes a sender 0.5 % off rate; from ITU-R M.493-16 Annex 1; VHF only (MF/HF needs new constants); the two programs fill all 512 words, so threads 1 and 3 must not run; the format specifier's two-copies rule is left to the host; no radio, the tone a square wave for the board to filter |
| F7 | INSTEON powerline (131.65 kHz BPSK at the mains zero crossings) | `insteon_tx`, `insteon_rx` | the carrier made on the chip with the deadline-latched write on a tick of a sixth of a carrier period, the gradual phase reversals included, each 24-bit packet starting 800 us before a crossing placed from the measured half-cycle; Standard and Extended messages in their timeslots; the receiver takes a BPSK demodulator's bits and checks the CRC; from "INSTEON: The Details" (2005), by page; the CRC from Peter Shipley's published RF reverse-engineering, unchecked on powerline, no capture found; no 50 Hz figure in the paper, 50 Hz works because the transmitter measures the half-cycle; packet k within k + 1 ticks, 14 us at the eleventh; the receiver locks on each packet's sync, not the crossing, and does not check consecutive crossings; thread 1 must not run with `insteon_tx`; the RTL ran a scaled line, the real rate on the model |
| F7 | ACARS (2400 bit/s MSK at 1200/2400 Hz), at baseband | `acars_tx`, `acars_rx` | phase-continuous MSK is biphase mark of "this bit equals the one before", so the transmitter needs no phase accumulator: every edge a deadline-latched write on an exact half-bit tick, within one clock of the 1/4800 s grid at 45.45 MHz; odd parity with `PAR`, the block check (CRC-16/KERMIT) on the CRC unit, bit-reversed; the receiver reads the hard-limited tone by edge spacing and checks parity and the block check with one `STCRC`; ARINC 618 not read: from the Wavecom ACARS page, Stanford EE179 Lab 8, acarsdec `acars.c` and `syndrom.h` and the RevEng catalogue; no captured frame with raw block-check bytes found; a zero-crossing receiver, not a weak-signal decoder; the link layer above one block is the host's; threads 2 and 3 must not run with `acars_tx`; the RTL ran a scaled half-bit |
| F8 | HUB75 LED matrix | `hub75` | two threads split one interface: one shifts the next bit plane while the other keeps the current one lit, `OE` edges exact to the clock |
| F8 | VGA 640x480 at 60 Hz | `vga_sync`, `vga_bars` | a fixed schedule of lines, porches and sync pulses for ever, every HSYNC and VSYNC edge on its exact clock |
| F8 | Composite video (NTSC-M timing) | `composite_ntsc` | interlaced fields with equalising and serrated sync on a 63.5556 us line, three levels from two pins |
| F8 | Line 21 closed captions (the EIA/CEA-608 waveform) on composite NTSC | `cc608_enc`, `cc608_dec` | `composite_ntsc`'s raster with a clock run-in, start bits and two odd-parity characters on line 21 of field 1, every edge a latched write on the 50 MHz board's fractional tick; timings from 47 CFR 73.699 Figure 17 (the CFR sections are reserved now and were read in their last versions), bit order from the Linux V4L2 documentation, CEA-608 sold and not read; data and run-in at 100 IRE, not 50 (the DAC has no 50 IRE level; a third resistor would be needed, board unchanged), the run-in square; the encoder spills into thread 1's quarter; the decoder works on logic levels only, and no real TV or decoder was tried |
| F8 | Vertical interval time code (VITC) on composite NTSC | `vitc_enc` | `composite_ntsc`'s raster with a 90-bit code word on line 14 of field 1 and line 277 of field 2: nine "1 0" sync bit pairs, each before 8 NRZ data bits at 115 times the line rate, and a CRC (X^8 + 1 over bits 0 to 81) computed in closed form; a field flag; the program counts frames from a host start time, 30 a second with no drop frame; a uniform 14-tick cell, +1.13 percent, inside BR.780-2's 2 percent; from ITU-R BR.780-2 (read from an archived copy), IS 12429 Part 2 Appendix A for the CRC and FFmpeg's reader; SMPTE 12M is sold and was not read; a 1 at 100 IRE where BR.780-2 asks 70 to 90 (a third resistor would be needed), no rise-time shaping; spills into thread 1's quarter; 50 MHz, the real bit rate on the RTL |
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
| F11 | Apple LocalTalk (LLAP) | `ltalk_node`, `ltalk_send` | FM-0 at 230.4 kbit/s with SDLC framing: FM-0 sent through the NRZI encoder as half-bit pairs, decoded by restarting the tick on every cell boundary and rewriting `INV` each bit; the FCS on the CRC unit as in `hdlc_loopback`; the node answers lapRTS and lapENQ inside the 200 us gap; the sender runs CSMA/CA (400 us gap, random slots, synchronization pulse, lapRTS, lapCTS, data, backoff); the sender takes at most 44 data octets (the book allows 600); node and sender cannot be loaded together; a +-1 % rate tolerance is a choice; real rate on the RTL |
| F11 | CAN FD with bit-rate switching (Bosch CAN FD 1.0 frame), a transmitter, and a receiver at up to 541 kbit/s data | `canfd_tx`, `canfd_rx` | the frame built in software first (dynamic stuffing, CRC-17 or CRC-21 over the stuff bits, the CRC field's fixed stuff bits, DLC 9 to 15), then sent with the CAN stuffer for the arbitration field and the switch to the data rate at BRS's sample point and back at the CRC delimiter's; 500 kbit/s with 2 Mbit/s, fastest data rate 2.27 Mbit/s; ISO 11898-1:2015 not read and ISO frames not sent; no arbitration, bit monitoring, error frames or extended IDs, so it sits here as CAN does but needs a free bus; runs alone. The receiver, one thread, hard-syncs on SOF only (no resynchronisation), destuffs with the bit engine, keeps the CRC-17 bit by bit in software and acknowledges only a good frame, at up to 541 kbit/s data with 270.5 kbit/s arbitration (45.45 MHz); the real 2 Mbit/s is not reached by one thread; CRC-21 frames (DLC 11 to 15) are received but not checked and never acknowledged; the two programs cannot be loaded together |
| F11 | NEC IEBus as Toyota's AVC-LAN runs it (mode 1, a 39 us bit) | `iebus_node` | a fixed bit whose value is how long the bus is driven, sampled 26 us after the bus's rise; arbitration on the broadcast bit and master address, the loser receiving the winner's frame in the same bit loop and acknowledging it if addressed; fields with even parity and acknowledge bits; one copy of the code runs two units on threads 0 and 2 through a one-pin output group; the frame from the Renesas SH7262/SH7264 manual section 21 and NEC's uPD6708 and uPD72042B; no NEC or Renesas document read gives the bit timing, which comes from published measurements of Toyota buses and is unchecked; no retry after a lost arbitration, no resend of a NAKed byte, slave writes only, at most 32 data bytes, one sample a bit; the RTL ran a scaled bit, the real 39 us on the model |
| F11 | eBUS, the heating-system bus (eBUS Specification V1.3.1, 2400 bit/s, multi-master) | `ebus_master`, `ebus_slave` | UART characters on a bus whose LOW is dominant, as `j1708_node` sends them on the deadline grid; arbitration on the address byte after SYN by reading back every 1 sent, sent 4305.6 us after the SYN's start edge (window 4300 to 4314.38 us); A9h/AAh expansion; the CRC-8 on the CRC unit (built for USB, CAN and SMBus) used as a byte divider, crc = T[crc] ^ symbol, checked against ebusd's test vector; two telegrams captured on a real bus (ebusd wiki) reproduced symbol for symbol; two Loom masters on threads 0 and 2 arbitrate; from eBUS Spec 12 V1.3.1 (a public mirror), the application-layer document not read and not needed; cut to fit two masters in 512 words: no lock counter, the host states the telegram type, any non-ACK is a NACK, stop bits not checked; blind while loading or reporting, resync after ten idle bit times; who sends SYN after a failed telegram is not specified (AUTO-SYN ends it); threads 1 and 3 must not run; the RTL ran 384 clocks a bit, the real 2400 bit/s on the model |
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
| `docs/FAMILIES.md` | 320 of the 324 programs (all but `eth_tx`, `eth_rx` and `eth_echo`, which were written with the hardware added for Ethernet, and the `hc595_seg7` trial) in 12 line-discipline families: protocols per family, the first post-hardware program and the idiom it needed, near-duplicates stated |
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
