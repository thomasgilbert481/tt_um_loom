<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

Loom is a small programmable I/O processor for bit-level protocols: firmware
decides what the pins do, and the chip's timing model makes that firmware's
timing exact and checkable before it runs. Two hardware blocks let it send
and receive 10 Mbit Ethernet (10BASE-T).

![Loom block diagram: an SPI host port, host control and a 512x16 SRAM around a four-thread barrel pipeline; each thread has registers, a deadline timer, a bit engine and FIFOs; one pin space and the Ethernet serializer drive the pads; the Ethernet receiver samples RXD, RXC and three delayed copies of RXD and hands words to the threads through a FIFO read by CSR](loom_block.png)

![Four protocols on four threads at once (a DMX receiver, DShot, NEC infrared with its 38 kHz carrier, a Wiegand reader), 1.6 to 1.7 ms of one simulation; every edge lands on the same clock as when that program runs alone](four_zoom.png)

- **Four hardware threads** share one four-stage pipeline in strict round
  robin. Every instruction takes one slot of its own thread, four clocks
  (`LD` and `ST` take two), whatever the other threads do, so the timing of
  a program can be read off its assembler listing. There are no caches and
  no stalls except the waits a program asks for.
- **A timebase per thread**: a tick of `TICK_INT + TICK_FRAC/256` clocks, a
  tick counter `NOW` and a deadline register `TD`. `SETD m` anchors the
  deadline at `NOW + m`, and `WAITD k` moves it on by `k` ticks and waits
  for it, so edges land on the tick grid whatever path the code took. The
  timed waits (for a pin level, an edge, a shared flag, a FIFO or the bit
  engine) give up at the same deadline, and `SETP pin, v, D` stages a pin
  write that is applied exactly at the next one. The assembler checks every
  deadline against the tick before the program is loaded: it warns about a
  path it cannot bound, and with `--strict` it writes no image for a
  schedule that can miss a deadline.
- **A bit engine per thread**, used one instruction per bit: a 16-bit shift
  register with a bit counter, a programmable CRC of up to 16 bits,
  NRZ/NRZI/Manchester coding, USB and CAN bit stuffing with a violation
  flag, and a differential output for USB's D+ and D-.
- **An Ethernet serializer** shared by the threads (added for 10BASE-T,
  D-036): it adds the preamble, Manchester-codes the bytes a thread feeds
  it 16 bits at a time, appends the CRC-32 frame check sequence and ends
  the frame with the idle pulse. It drives TD+ and TD- on `uo[0]` and
  `uo[1]` while a frame is on the line and gives them back to the thread
  between frames.
- **An Ethernet receiver** (D-037): it samples the receive line eight
  times a clock (on both clock edges, from the data pin and three copies
  delayed on the board), tracks the bit phase with a loop (clock
  recovery), decodes the Manchester code, locks on the preamble, finds
  the start-of-frame byte, checks the CRC-32 and ends the frame on the
  idle pulse or loss of carrier. It hands a thread 16-bit words through
  a four-word FIFO (`CSRR ERX_DATA`), then one end word with the frame's
  status (bad CRC, FIFO overflow, odd bit count, too long). The analog
  front end is on the board.
- **Memory and FIFOs**: a 512 x 16 SRAM holds the four threads' programs and
  their data (`LD`/`ST`); each thread has a four-word input and output FIFO
  to the host.
- **The host port** is an SPI slave (mode 0) on `ui[4]` (CS_n), `ui[5]`
  (SCK), `ui[6]` (MOSI) and `uo[7]` (MISO), with an interrupt line on
  `uo[6]`. Through it the host loads programs, moves data through the FIFOs,
  runs, halts and single-steps the threads, and reads or writes every
  register.
- **The protocol pins** are the other 19, one index space for firmware:
  IN0..IN4 (`ui[0..3]`, `ui[7]`), OUT0..OUT5 (`uo[0..5]`) and
  BIDIR0..BIDIR7 (`uio[7:0]`), each bidirectional pin with its own
  open-drain mode. When a program turns the Ethernet receiver on, IN0
  (`ui[0]`) is the receive data (RXD), IN1 (`ui[1]`) the carrier from
  the board's squelch comparator (RXC), and IN2, IN3 and IN4 (`ui[2]`,
  `ui[3]`, `ui[7]`) are RXD delayed by the board's delay line (RXD1 to
  RXD3, used in eight-sample mode). Firmware also sees the receiver on
  two internal status pins: `pin_in(15)` is high when a data word is at
  the head of the FIFO, and `pin_in(22)` when the end word is.

351 programs come with the design (the `.loom` files in `firmware/` at
86ce33c, with the HP-IL loop device and the LocalTalk, Maple bus,
Z-Wave, SD card, Disk II, Nexa, ADS-B, ARINC 717, C64 tape, ping
(`eth_ping`), FDX-B, Game Boy Printer, line 21 caption, FlexRay, NFC-V,
SRXL2, quad-SPI flash, USB Power Delivery, VITC, MSF, TPI, DYNAMIXEL,
PT2262/EV1527, CAN FD, Qi, Wireless M-Bus, T5577, IEBus, SAME, DCS, NAVTEX,
KeeLoq, CCSDS CLTU, JJY, SMBus, Bluetooth LE, 802.15.4 O-QPSK, ITM trace, AIS, SSR Mode A/C, VHF DSC, SGPIO, eBUS, FlySky i-BUS, INSTEON, ACARS, Toyota TPMS, Daikin infrared, COSPAS-SARSAT, FLEX, DisplayPort AUX, Wake-on-LAN, EnOcean, MAVLink, RC-MM, PIC ICSP, HCS08 BDM, G3RUH, DNP3, u-blox UBX, IEC 60870-5-101 and OSDP programs and the CAN FD receiver
merged; its `src/` is the submitted 033939f's), each with a test whose bodies run both
on the golden model and on the RTL through the real SPI pads. Thirteen
were written with the hardware (besides two small UART demos from the
first milestone): UART transmit and receive, SPI master and slave, I2C
master, a 24C02-style I2C EEPROM, WS2812, PS/2 host, JTAG (IDCODE read),
SWD (DPIDR read), a CAN 2.0A node, a USB low-speed HID mouse (enumeration
and an interrupt IN endpoint) and a Manchester loopback.

332 more were written after the hardware was complete: 331 for
protocols Loom was not designed for, plus the PS/2 device (the keyboard
side of the PS/2 host above). By date and RTL:

- 157 with no change to the RTL.
- 10 on the RTL of 19a5513 (with the serializer, before the receiver):
  an MFM floppy writer and reader, an EPC Gen2 UHF RFID tag and reader,
  an IEEE 802.15.4 868 MHz transmitter and receiver, an RDS encoder and
  decoder, and an NFC-A card and reader.
- 10 on the submitted RTL, 2026-12-15/16: a CRSF receiver and
  transmitter, an S/PDIF receiver, a MIDI receiver and sender, an
  ISO/IEC 7816-3 smart card and reader, a FrSky S.Port sensor and
  poller, and the PS/2 device.
- 8 on 2026-12-17: a ccTalk host and device, an Atari 8-bit SIO
  peripheral and computer side, an Amiga keyboard and the computer's
  side of its link, and an M-Bus master and meter.
- 3 on the night of 2026-12-17/18: a PROFIBUS DP master and slave, and
  a LocoNet node.
- 6 on 2026-12-18: an IBM PC/XT keyboard and the computer's side of its
  link, a Maerklin-Motorola central and locomotive decoder, a PJON
  SoftwareBitBang node and a HART master.
- 4 late on 2026-12-18: an SAE J1850 PWM node, an OpenTherm master and
  slave, and one end of the TI graphing-calculator link.
- 13 on 2026-12-19: an AS-Interface master and slave, a PlayStation
  controller and console, a rotary-dial pulse sender and receiver, a
  Somfy RTS remote and receiver at baseband, the keyboard and the Mac's
  side of the Macintosh M0110 keyboard link, a Microchip UPDI
  programmer, and an Oregon Scientific v2.1 sensor and receiver at
  baseband.
- 4 at the end of that night: a Bell 103 originate transmitter and
  answer-side receiver, an Allen-Bradley DF1 full-duplex node and a
  WWVB time code generator.
- 1 on 2026-12-19/20: an HP-IL loop device, kept off `main` until it
  had been checked against HP's specification, and corrected the same
  day.
- 16 on 2026-12-20/21: an Apple LocalTalk node and sender, a Sega
  Dreamcast Maple bus host and controller, a Z-Wave transmitter and
  receiver at baseband, an SD memory card host, an Apple II Disk II
  sector writer and reader, a Nexa / HomeEasy remote and receiver at
  baseband, a Mode S / ADS-B receiver at baseband, an ARINC 717
  transmitter and receiver, and a Commodore 64 Datasette tape saver and
  loader.
- 5 on 2026-12-22/23: an Ethernet station that answers ARP and ping
  (`eth_ping`), an FDX-B animal identification tag and reader at
  baseband, and a Game Boy Printer and the console's side of its link.
- 13 on 2026-12-23: a closed-caption encoder that adds the line 21 data
  signal to the composite NTSC picture, a caption decoder for it on logic
  levels, a FlexRay frame transmitter and receiver at 2.5 Mbit/s, an
  ISO/IEC 15693 (NFC-V) vicinity card and reader at baseband, both
  ends of Spektrum's SRXL2 receiver link, a quad-SPI NOR flash reader,
  a USB Power Delivery sink on the CC wire, a VITC encoder that adds
  vertical interval time code to the composite NTSC picture, and an MSF
  time code generator and receiver at baseband.
- 6 on 2026-12-23/24: an AVR Tiny Programming Interface (TPI)
  programmer and an ATtiny10-style target, a ROBOTIS DYNAMIXEL
  Protocol 2.0 servo and its controller, and a PT2262 and EV1527 433 MHz
  remote-code sender and receiver at baseband.
- 10 on 2026-12-24: a CAN FD transmitter with bit-rate switching, the
  power receiver's and the power transmitter's ends of the Qi
  wireless-power packet link at baseband, a Wireless M-Bus mode T1
  transmitter and receiver at baseband, a T5577 125 kHz RFID tag and the
  reader that writes it, an NEC IEBus (Toyota AVC-LAN) unit, and a NOAA
  Weather Radio SAME / EAS alert-header encoder and decoder.
- 6 more late on 2026-12-24: a DCS (Digital-Coded Squelch) encoder and
  decoder, a NAVTEX (SITOR-B) transmitter and receiver at baseband, and
  a KeeLoq code-hopping remote and receiver.
- 6 more on 2026-12-25: a CCSDS telecommand CLTU sender and receiver,
  a JJY (Japan) time code generator and receiver at baseband, and an
  SMBus device and host.
- 4 more later on 2026-12-25: a Bluetooth LE advertising transmitter
  and receiver at baseband, and an IEEE 802.15.4 2.4 GHz O-QPSK
  transmitter and receiver.
- 2 more after them on 2026-12-25: an Arm ITM trace source on SWO
  (Manchester or NRZ) and a Manchester SWO probe that decodes its
  packets.
- 1 more after them on 2026-12-25: a CAN FD receiver for the frames
  of the CAN FD transmitter above, at a lower data rate.
- 6 more late on 2026-12-25: an AIS (ship Automatic Identification
  System) transmitter and receiver at baseband, an SSR Mode A/C
  transponder and a decoder of its replies at baseband, and a VHF
  Digital Selective Calling encoder and decoder at baseband.
- 4 more on 2026-12-26: an SGPIO initiator and target (the bus on
  which a storage controller drives a drive backplane's LEDs), and an
  eBUS master and slave (the bus of European heating systems).
- 6 more later on 2026-12-26: a FlySky i-BUS servo receiver and
  sensor (the serial link of FlySky radio-control receivers), an
  INSTEON powerline transmitter and receiver, and an ACARS (the
  airliners' VHF text datalink) transmitter and receiver at baseband.
- 4 more after them on 2026-12-26: a Toyota tyre-pressure sensor and
  its receiver at baseband (the radio sensor in each tyre that reports
  its pressure), and a Daikin air-conditioner infrared sender and
  receiver (the 35-byte DAIKIN message of ARC433 remotes).
- 21 more on the night of 2026-12-27/28: a first-generation COSPAS-SARSAT
  406 MHz distress beacon's message generator and a ground decoder at
  baseband, a FLEX paging transmitter and receiver (1600 bit/s 2-level
  FSK) at baseband, and a DisplayPort AUX channel source and sink; then a
  Wake-on-LAN listener on the 10BASE-T receiver, an EnOcean radio switch
  and receiver (ERP1) at baseband, and a MAVLink 2 flight-controller
  node and ground-station parser; then a Philips RC-MM infrared sender
  and receiver, a Microchip PIC programmer by ICSP (low-voltage entry)
  and a device that plays a PIC, and an HCS08 background debug (BDM)
  host and target; then a 9600 baud packet radio (G3RUH) sender and
  receiver at baseband, and a DNP3 serial data link layer master and
  outstation.
- 6 more on the night of 2027-01-01/02: a u-blox UBX host that reads
  binary GNSS frames out of a mixed NMEA stream, with a stand-in for the
  receiver; an IEC 60870-5-101 link layer (FT 1.2) master and outstation;
  and an OSDP control panel and card reader on RS-485.

Everything from the 2026-12-15/16 line on was written on the submitted RTL.

One more program,
`eth_tx`, drives the Ethernet serializer added after the 157; it was written
with the block it drives, and two more, `eth_rx` and `eth_echo`, drive
the Ethernet receiver: `eth_rx` keeps each frame in data memory and
reports its length and status, and `eth_echo` sends every good frame
back with the addresses swapped, with no host in the loop. The last,
`hc595_seg7` (a 74HC595 display driver), came from a judge-style trial
of the porting guide. `eth_ping` also drives both Ethernet blocks, but it
was written after them, on the submitted RTL with no change, for ARP and
ICMP echo, protocols Loom was not designed for (D-035), so it is one of
the 332. `eth_wol`, a Wake-on-LAN listener on the receiver, counts the
same way. The 157 were re-run on the RTL with the
serializer and with the receiver and still pass. Among the 332 (the repository's
`docs/FLEXIBILITY.md` lists them all):

- Avionics and automotive: ARINC 429, MIL-STD-1553B (bus controller and
  remote terminal), LIN, SENT, PSI5, and SAE J1850 PWM, Ford's OBD-II
  bus (two nodes from one copy of the code, with arbitration and the
  in-frame acknowledge; SAE J1850 was not read, so the transmit
  tolerances and the in-frame response timing are unchecked), and
  ARINC 717, the flight data recorder link, a transmitter and a
  receiver (12-bit words in Harvard bi-phase, one-second subframes
  found by their sync words; the ARINC specification is not free and
  was not read; the sync words and bit order, first taken from a brief,
  were checked against the Holt HI-3717 data sheet; no source read gives
  the tolerance, the levels or the loss-of-sync rule; the RTL runs a
  scaled half-bit and short subframes, the model also 8192 words a
  second), and FlexRay frame coding, a transmitter and a receiver at
  2.5 Mbit/s on the logic pins of a bus driver (the frame and byte start
  sequences and both CRCs, from the FlexRay Protocol Specification 2.1
  Rev. A; 2.5 Mbit/s only; no start-up, clock synchronisation or
  schedule; the host supplies the header CRC; the receiver takes one
  sample a bit, resynchronised on every byte start, instead of the
  specification's eight-sample majority, because a thread has 4.5 slots
  a bit; the frame CRC is checked after the frame, leaving a blind time;
  TxD edges jitter 0 to 3 clocks against an electrical specification not
  read; the two do not load together), and a CAN FD transmitter with
  bit-rate switching (the frame of Bosch's CAN FD specification 1.0,
  non-ISO CAN FD; ISO 11898-1:2015 was not read and ISO frames are not
  sent; CRC-17 and CRC-21 over the stuff bits in software, the CRC unit
  being 16 bits wide; 500 kbit/s with 2 Mbit/s, the fastest data rate
  2.27 Mbit/s; no arbitration, bit monitoring, error frames or
  extended identifiers; it runs alone) and, the next day, a receiver
  for its frames in one thread (hard sync on SOF only, no
  resynchronisation, the clock tolerance not measured; the bit engine's
  CAN destuffer; CRC-17 bit by bit in software; the fixed stuff bits and
  the delimiter checked; the ACK only for a good frame; proved at up to
  541 kbit/s data with 270.5 kbit/s arbitration at 45.45 MHz, so the
  real 2 Mbit/s is not reached; CRC-21 frames, DLC 11 to 15, received
  but not checked and never acknowledged; the two do not load
  together), and an NEC IEBus unit as
  Toyota's AVC-LAN car-audio bus runs it (the sources give NEC mode 1:
  a 39 us bit whose value is how long the bus is driven, arbitration on
  the broadcast bit and master address, fields with even parity and
  acknowledge bits; the frame from the Renesas SH7262/SH7264 hardware
  manual section 21 and NEC's uPD6708 and uPD72042B data sheets; no NEC
  or Renesas document read gives the bit timing, which comes from
  published measurements of Toyota buses and is unchecked; weaker than a
  NEC controller in five ways: no retry after a lost arbitration, no
  resend of a NAKed byte, slave writes only, at most 32 data bytes, one
  sample a bit; one copy of the code runs two units on threads 0 and 2;
  the RTL runs a scaled bit, the model the real one).
- Building, industrial and motion: DALI, KNX TP1, DMX512, Modbus RTU,
  IO-Link COM2, SDI-12, MDIO, BiSS-C and SSI, quadrature encoders, a
  STEP/DIR stepper driver input, a Bell 202 FSK modem (HART), the
  10BASE-T link pulses (normal link pulses and auto-negotiation bursts;
  the frames themselves need the Ethernet blocks, `eth_tx` and
  `eth_rx`), M-Bus, a meter-reading master and a meter (from open
  documentation: EN 13757-2 itself was not read; the RTL runs a scaled
  bit time, the model 2400 baud), and the data link layer of PROFIBUS
  DP, a master and a slave at 500 kbit/s on both the model and the RTL
  (1.5 Mbit/s is refused by the deadline checker; the slave answers no
  DP services, so a real DP master would not bring it into data
  exchange; the standard itself was not read), and a HART master's data
  link layer, its command sent as a 1200/2200 Hz tone (the HART
  specifications are not public, so the address layout, the minimum
  preamble and the gap between characters are unchecked; the answer is
  read from an external demodulator; no answer time-out or retry; the
  RTL ran on 15.05 and 1.90 MHz board clocks, the model also at
  45.45 MHz), and OpenTherm, a thermostat's master and a boiler's
  slave (Manchester at 1000 bit/s; the v2.2 specification is for
  members only and was not read, so its figures are unchecked; the RTL
  runs a scaled bit time, the model also the real rate), and
  AS-Interface, the actuator-sensor bus, a master and a slave at an AS-i
  modem's logic side (Manchester-II at the real 166.7 kbit/s on the RTL
  too; the standard was not read, so the master pause of 3 to 10 bit
  times and the order of the fields on the wire are unchecked; the
  slave answers only data exchange), and an Allen-Bradley DF1
  full-duplex node for PLCs (DLE framing, DLE ACK/NAK and ENQ, CRC-16
  on the bit engine; Rockwell's manual could not be read, so the rules
  come from an open driver and are unchecked against it; no BCC; two
  nodes fill 508 of the 512 words; the RTL runs a scaled bit time, the
  model also 19200 baud), and eBUS, the bus of European heating
  systems, a master and a slave (2400 bit/s characters, SYN,
  arbitration on the address byte, A9h/AAh expansion, the CRC-8 on the
  bit engine's CRC unit used as a byte divider, ACK/NACK and one
  repetition; from the eBUS Specification V1.3.1, read from a public
  mirror, the application-layer document not found and not needed; two
  telegrams captured on a real bus, from the ebusd wiki, reproduced
  symbol for symbol, and two Loom masters arbitrate; cut to fit two
  masters in 512 words: no lock counter, the host states the telegram
  type, any answer but ACK is a NACK, stop bits not checked; the
  programs do not watch the bus while loading or reporting and resync
  after ten idle bit times; who sends SYN after a failed telegram is not
  specified; threads 1 and 3 must not run; the RTL runs 384 clocks a
  bit, the model also 2400 bit/s), and INSTEON, the home-automation
  powerline signal, a transmitter that makes the 131.65 kHz
  phase-shift-keyed carrier itself, with its gradual phase reversals,
  and sends each 24-bit packet 800 us before a mains zero crossing, and
  a receiver of a demodulator's bits that checks the CRC (from
  "INSTEON: The Details", 2005, by page; the CRC from Peter Shipley's
  published reverse-engineering of INSTEON RF packets, unchecked on
  powerline, and no capture was found; the paper gives no 50 Hz figure,
  and 50 Hz works because the transmitter measures the half-cycle,
  once, in whole ticks, so packet k lands within k + 1 ticks, 14 us at
  the eleventh; the receiver locks on each packet's sync, not the
  crossing, and does not check consecutive crossings; thread 1 must not
  run with the transmitter; the RTL runs a scaled line, the model also
  the real 60 and 50 Hz), and the DNP3 serial data link layer, the
  SCADA link of North American utilities, a master and an outstation
  (link layer only: no transport or application layer; the CRC-16/DNP
  check value and residue of the RevEng catalogue are tested; opendnp3
  read by file and function, no line numbers, and Wireshark agrees;
  IEEE 1815 could not be read; opendnp3's published reset, user-data
  and ACK frames match byte for byte; before a reset CONFIRMED USER
  DATA is ignored, not NACKed, as opendnp3 does; the outstation holds
  20 bytes of user data; the two fill 499 of the 512 words; the RTL
  runs a scaled bit, the model also 19200 baud).
- Networks: a PJON node on its SoftwareBitBang one-wire multi-master
  bus (PJDL mode 1, CRC8 packets with the synchronous acknowledgement;
  no random back-off, so two Loom nodes ready together collide; one node
  a chip, 295 words; the RTL runs a scaled tick, the model also the
  real 11 us), and Apple LocalTalk, a node that answers the LLAP
  dialog and a sender that runs it (FM-0 at 230.4 kbit/s with SDLC
  framing and CSMA/CA; the sender takes at most 44 data octets, the
  two do not load together, and the +-1 % rate tolerance tested is a
  choice; the RTL and the model run the real rate), and a 10BASE-T
  station a PC can ping (`eth_ping`: it answers ARP requests and ICMP
  echo requests by itself, keeping the IPv4 checksum right by a word swap
  and updating the ICMP checksum by RFC 1624; frames up to 288 bytes
  with the FCS, the ICMP request checksum not verified, no ARP cache,
  replies need link pulses on, no captured frame replayed), and a
  Wake-on-LAN listener (`eth_wol`: it scans every frame for AMD's Magic
  Packet word by word as it streams in, with no frame buffer, and
  latches a WAKE pin only when the FCS is good; from AMD white paper
  20213 and Wireshark's `packet-wol.c`, neither of which gives a UDP
  port, so the frame type and port are ignored; SecureOn 6-octet only;
  a pattern that begins inside a failed partial match can be missed if
  the MAC or password holds FFh; no captured frame replayed).
- Infrared: NEC, RC-5 and RC-6, Sony SIRC, IrDA SIR, and the Daikin
  air-conditioner remote, which sends the unit's whole 35-byte state
  (a five-bit leader and three frames with sum bytes) at every press:
  a sender that keeps the state in data memory, takes the host's byte
  and bit-field edits and adds the sums while sending, and a receiver
  that checks each frame's sum (Daikin publishes no specification:
  written from IRremoteESP8266's `ir_Daikin.h` and unit tests, with
  ToniA's arduino-heatpumpir as the second source; the two differ by up
  to 20 % in their times and ToniA sends no leader; the `SendDataOnly`
  test state has wrong sums, so it checks timing only; duty 1/3, not
  the source's 50 %; no glitch filter in the receiver; never tried on a
  real unit; the RTL runs scaled ticks, the model also whole messages
  at the real tick), and Philips RC-MM, which sends two bits a symbol
  as one of four space lengths after a short 36 kHz burst, a sender and
  a receiver (Philips's document is not public: written from
  SB-Projects, Linux's `ir-rcmm-decoder.c` and IRremoteESP8266 with its
  tests, whose real issue 281 capture is replayed into the receiver;
  the 12-bit field order and the 32-bit layout are unchecked; the
  receiver times each symbol from one mark's start to the next, so a
  receiver module's pulse stretching does not matter; the first
  receiver misread spaces because its windows, waited through a
  subroutine, ran late, and inlining them fixed it; the 6-cycle bursts
  need a receiver module rated for them; the RTL runs a slower board
  clock with the same timing in microseconds, the model also the real
  ticks).
- RC and models: DShot (with bidirectional eRPM telemetry), S.BUS, CRSF,
  FrSky S.Port telemetry, NMRA DCC, CPPM, a LocoNet node (the
  model-railway bus: CSMA/CD with every bit read back, a break and a
  back-off on a collision; the RTL runs a scaled bit time, the model
  also the real 60 us; no collision between two Loom nodes was
  tested), and Maerklin-Motorola, the older model-railway track format,
  a central and a locomotive decoder (no primary source was read: the
  rules come from an open decoder and the pulse widths are unchecked;
  no idle packet; the RTL runs a scaled tick, the model also the real
  one), and Spektrum SRXL2, a device (a flight controller) and a
  receiver-side master on one half-duplex wire at 115200 baud, with
  addressed packets under a CRC-16, a handshake and an answer slot
  (from Spektrum's specification Rev K and its reference code; neither
  gives an answer window, so the device's turnaround is the program's
  choice, and so is push-pull drive, on which the specification is
  silent; not done: unit ID 0's unprompted handshake, 400000 baud,
  failsafe's disabling of unsent channels, the return to the handshake
  after 50 ms without the master; errors noticed in the specification
  were not used; the two run one at a time, on thread 0 only; the RTL
  runs the real rate), and ROBOTIS DYNAMIXEL Protocol 2.0, a servo with
  a small control table and its controller on one half-duplex wire
  (packets found by a four-byte header and kept free of it by byte
  stuffing, CRC-16/UMTS on the CRC unit seeded with the header's CRC;
  from the ROBOTIS e-Manual's Protocol 2.0 and CRC pages and the RevEng
  catalogue; the servo's Return Delay Time is measured on the pin, and
  under 40 the answer can be late; the fastest proved rate is 378
  kbit/s, so 1 Mbit/s is out of reach; how servos share a broadcast PING
  and whether a bad CRC is answered are the program's choices; the two
  do not load together; the RTL runs a scaled bit), and FlySky i-BUS, a
  receiver of the servo stream (32-byte frames of 14 channels at 115200
  baud, the table published only for a good frame, lost frames counted)
  and two sensors on the half-duplex sensor wire that answer discover,
  type and value polls about 100 us after the poll (there is no formal
  standard: written from Betaflight, IBusBM and ArduPilot, file by file,
  with IBusBM's captured servo frame and ArduPilot's four worked sensor
  packets reproduced; the 7 ms period, the 100 us answer delay and the
  frame gap are unchecked; a low stop bit stalls reception; the sensor
  answers the host's base address and the next, not the next free one;
  no servo transmitter; the RTL runs the real rate with servo frames
  0.6 ms apart), and MAVLink 2, the message protocol of PX4 and
  ArduPilot drones, a flight-controller node and a ground-station
  parser over a UART (CRC-16/MCRF4XX with CRC_EXTRA on the CRC unit,
  CRC_EXTRA computed from the XML and checked against the C headers;
  the node uses the parser as its receiver, together 500 of 512 words;
  HEARTBEAT and ARM_DISARM only; no signing; pymavlink was not
  installed, so the HEARTBEAT is checked against the model; 230400 and
  57600 baud are common settings that no document fixes; the RTL runs
  230400 baud, the model also 57600).
- Consumer and retro computers: HDMI-CEC, Apple Desktop Bus, the N64 and
  GameCube controller bus, a PS/2 device (the keyboard side, both
  directions), the Atari 8-bit SIO bus (a peripheral and the
  computer's side, at 19,040 baud with the COMMAND line), and the Amiga
  keyboard link (the keyboard and the computer's side, with the
  handshake and the resync), and the IBM PC/XT keyboard link (the
  keyboard and the computer's side, with the busy hold and the 20 ms
  reset; the IBM Technical Reference was read only as quoted by others,
  and the keyboard's reset threshold and its delay to 0xAA are chosen
  figures), and the TI graphing-calculator link (two open-drain lines
  and a self-timed handshake per bit, with packet checking and the ACK
  answer; tested against a model calculator, whose own time-outs are
  unchecked), and the PlayStation controller link, a pad and a console
  (the read command only, digital and analog; the sources are a
  reverse-engineered reference and an open driver, and the pad's /ACK
  delay has no source), and the Macintosh M0110 keyboard link of the
  Mac 128K, 512K and Plus (not ADB), the keyboard and the Mac's side at
  the real link rate (no Apple document was read first-hand: the
  timings are Apple's as quoted on the TMK keyboard firmware's wiki,
  the command codes from TMK's code, all unchecked against Apple; the
  quarter-second Inquiry wait ran on the model only, on a 4.545 MHz
  board), and HP-IL, the Hewlett-Packard Interface Loop, one device in the loop at the
  logic side of the line interface (pulse pairs of about 1 us, framed by
  a sync bit; every frame passed on and AUTO ADDRESS answered; timing
  from HP's interface specification, read after a first version from
  secondary summaries broke three of its rules; the two-line pin model
  is an inference; deaf while it retransmits; the RTL and the model run
  the real rate at the signed-off clock), and the Sega Dreamcast's Maple
  bus, a console's side and a controller (two lines taking turns as
  clock and data; it meets the timing of Comstedt's pages but reads too
  late for the faster edges measured on real Sega hardware, unchecked,
  so it may misread a real controller; the two do not load together and
  ran only against models; real rate on the RTL), and the Game Boy
  Printer, the printer and the console's side of the link port (the
  printer packets with their checksum and two answer bytes; the clock
  edges come from an open emulator, Nintendo's manual was not read; the
  gap between bytes, the per-byte time-out, the busy and print times and
  the compression are unchecked; the RTL runs a scaled clock with
  one-tile packets, the model also the real 8192 Hz).
- Displays: the DisplayPort AUX channel, the side channel on which a
  graphics source reads a monitor's capabilities, a source that sends
  native AUX reads and writes and a sink that answers from a small DPCD
  (from VESA DisplayPort 1.1a sections 2.4 and 3.4, checked against
  Linux's `drm_dp.h` and the hamsternz DisplayPort_Verilog AUX module;
  Manchester-II from the bit engine's encoder with INV; the receiver
  measures each reply's UI and re-times every bit; the UI is fixed at 24
  clocks, 0.528 us, because an exact 0.5 us UI would vary by up to 66 ns
  against the 24 ns allowed, a finding about the chip; reads of DPCD
  addresses the sink does not hold are answered ACK with zeros, as
  2.4.1.2 says; no I2C-over-AUX, so no EDID; no link training).
- Telephone: rotary pulse dialing, a dial and the exchange's side
  (break limits from CEPT T/CS 49-02; no source read gives the pause
  between digits or a bounce figure; one break ran at the real 1 ms
  tick on the model, the RTL a scaled tick), and a Bell 103 300 baud
  FSK modem, the originating modem's transmitter and the answering
  modem's receiver (1270/1070 Hz; no Bell 103 frequency tolerance was
  found, so V.21's is borrowed and unchecked; the answering modem's
  transmitter is not written; the RTL runs a time base 6.72 times
  faster, the model also the real rate).
- Sensors, displays and power: 1-Wire (with the ROM search), DHT22,
  HX711, TM1637, HD44780 LCD (4-bit), TI HDQ battery gauge, DS1302
  real-time clock, Microwire 93C46 EEPROM, MIPI I3C Basic (controller
  and target with dynamic address assignment), monochrome composite video,
  and closed captions on its line 21 with a decoder (the line 21 data
  signal from 47 CFR 73.699 Figure 17, read in the last versions of the
  now reserved CFR sections; bit order from the Linux V4L2
  documentation; CEA-608 is sold and was not read; data and run-in at
  100 IRE, not 50, because the two-pin DAC has no 50 IRE level, and the
  run-in square; at 50 MHz, the composite program's clock; the encoder
  spills into thread 1's quarter; the decoder works on logic levels only,
  and no real television or decoder was tried), vertical interval time
  code (VITC) on the same picture (a 90-bit word on lines 14 and 277,
  nine "1 0" sync bit pairs, NRZ cells and a CRC, the frames counted by
  the program from a host start time, 30 a second with no drop frame;
  from ITU-R BR.780-2, read from an archived copy, IS 12429 Part 2
  Appendix A for the CRC and FFmpeg's reader; SMPTE 12M is sold and was
  not read; a uniform 14-tick cell, +1.13 percent, inside the 2 percent
  window; a 1 at 100 IRE where BR.780-2 asks 70 to 90 (a third
  resistor would be needed), and no rise-time shaping; the encoder spills into
  thread 1's quarter; at 50 MHz, the real bit rate on the RTL), and a
  USB Power
  Delivery sink on the CC wire, the logic side of its transceiver (BMC
  at 300 kbit/s through the bit engine's NRZI coder built for USB, 4b5b
  symbols, a software CRC-32 by a nibble table because the CRC unit
  holds 16 bits, and the GoodCRC reply, measured 45.5 to 47.1 us after
  the message; the coding is from Chromium EC and Linux sources, the
  timing checked against the USB PD Specification, Revision 3.3 (bit
  rate, end-of-message drive, the 25 us inter-frame gap and the 195 us
  reply deadline), which found two timing faults in the first version,
  both fixed; no Hard
  Reset detection and no collision avoidance; the host owns MessageIDs
  and retries; it takes the whole chip; the RTL runs the real rate), and the
  packets of Qi wireless charging at baseband, the power receiver's
  modulator control and the power transmitter's decoder (differential
  bi-phase at 2 kbit/s with UART-like bytes, odd parity, a preamble and
  an XOR checksum; from WPC's Qi Communications Physical Layer v1.3 and
  Parts 1 and 2 v1.2.3; Qi v2.0 was not read; where the modulator goes
  off after an odd-length packet and where the 6 ms of silence between
  packets is measured from are the program's readings; no coil or load
  switch; the RTL runs scaled ticks, the model the real rate), and
  SMBus 3.1 (2018), device and host: the command protocols, the PEC on
  every transaction, the clock-low timeout and the Address Resolution
  Protocol with bit-by-bit UDID arbitration, two Loom devices on threads
  0 and 2 arbitrating against each other. The CRC unit's `smbus8` preset
  was put in the hardware for SMBus PEC, so the CRC part was
  anticipated; the protocol layer is the firmware's. The device answers
  51 clocks after an SCL fall against 54 at the 400 kHz class (the
  specification gives no data-valid time); device and host cannot be
  loaded together; the host's ARP loop runs on the PC, and the host has
  no clock-low timeout.
- Access, framing and audio: Wiegand, HDLC, I2S transmit, PDM microphone
  receive, S/PDIF transmit and receive at 32 kHz, MIDI 1.0, Morse code, MFM floppy write and
  read (IBM double density), an EPC Gen2 UHF RFID tag and reader at
  baseband (Query and ACK, one tag; the RF front end is off chip), and
  an FDX-B animal identification tag and reader (ISO 11784/11785, the
  134.2 kHz pet microchip, at baseband: differential biphase through the
  USB NRZI encoder and a CRC-16; the ISO texts are sold and were not
  read, the sources are open decoders and a patent; which field edge a
  real tag counts and the line's polarity are unsourced; HDX not done;
  the RTL runs a scaled field, the model also the real 134.2 kHz), and
  the T5577 rewritable 125 kHz RFID tag and a reader that writes and
  reads it back, at baseband (the downlink by field gaps, the answer in
  Manchester; from Microchip's ATA5577C data sheet DS70005357B, which
  does not say where a gap separation is measured, so the writer meets
  both readings; the writer reads Manchester answers only; the Loom tag
  has no page 1, password, AOR or code but Manchester; the RTL runs a
  scaled field clock, the model also the real 125 kHz).
- Radio at baseband: the IEEE 802.15.4 BPSK PHY in the 868 MHz band
  (direct-sequence spreading, despreading by correlation; the chips go
  to an external modulator), RDS/RBDS (block sync by syndrome, burst
  correction; no 57 kHz subcarrier), and an ISO/IEC 14443 Type A (NFC-A)
  card and reader at 106 kbit/s, cascade level 1, with bit-level
  anticollision (no 13.56 MHz carrier), and Somfy RTS, a blind
  remote and a motor's receiver at the data pins of 433.42 MHz on-off
  keyed modules (Somfy publishes no specification; the sources disagree
  on the half-symbol, 604 or 640 us, and the sender sends 604; four
  frames captured from a real remote are decoded byte for byte; no
  glitch filter in the receiver; the RTL runs a tick 214.5 times faster,
  the model also one frame at the real rate), and Oregon Scientific v2.1,
  a THGR122N-style weather sensor and its receiver at the data pins of
  433.92 MHz on-off keyed modules (no published specification; the
  sources disagree on the gap between the two copies of a message and on
  a wake-up pulse, and the sender follows a real sensor's capture, which
  the receiver decodes nibble for nibble; one message length only; no
  glitch filter; the RTL runs a tick 173.4 times faster, the model also
  one copy at the real 1024 bit/s), a Toyota tyre-pressure sensor
  (Pacific Industrial PMV-C210) and its receiver at the data pins of
  FSK modules, a 72-bit frame in differential Manchester at 10 kbit/s,
  which the bit engine's Manchester coder cannot make (no maker
  document: reverse-engineered by the rtl_433 authors, `tpms_toyota.c`
  and issue 706; two recordings reproduced bit for bit and not copied
  into the repository; the CRC-8, polynomial 0x07 and initial value
  0x80, is not a named catalogue CRC; the sources disagree on the
  half-bit, 52 us, 50 us, and 49.5 to 51 us measured; the decoder's
  header gives three trailer bits, the recordings one; the enable lead
  is the program's choice; the RTL runs a scaled half, the model also
  the real rate), and a WWVB time code generator,
  the baseband code of NIST's 60 kHz time signal (one bit a second as
  0.2, 0.5 or 0.8 s reduced-power pulses, markers at seconds 0, 9, 19,
  29, 39, 49 and 59; the bit table is from Wikipedia, unchecked against
  NIST's figure; no receiver; the host sends every minute; the RTL and
  the model run a scaled 1 ms tick, the model also one minute at real
  seconds on an 8 kHz board), an MSF time code generator and receiver,
  the baseband code of the UK's 60 kHz time signal (two bits a second,
  so four second shapes, a 500 ms marker, odd parities over whole fields
  and the minute identifier; from NPL's two-page document, cited by page
  and heading; where a leap second goes inside the minute NPL does not
  say, so its placement is the generator's choice, and negative leap
  seconds are not built; the receiver's windows are the author's
  midpoints and it needs TICK_INT 2 or more; the host sends every minute;
  the RTL runs a scaled 1 ms tick, the model also real seconds), and
  Z-Wave (ITU-T G.9959) at the data
  pins of an FSK radio module, a transmitter and a receiver at R2 (40
  kbit/s NRZ) and R1 (9.6 kbit/s Manchester) (no R3 and no MAC; no
  over-the-air capture was available; the RTL runs R2 at the real rate,
  the model also R1), and the Nexa / HomeEasy self-learning remote, a
  remote and a socket's receiver at the data pins of 433.92 MHz on-off
  keyed modules (no vendor specification is public; the sources disagree
  on the symbol period and on the dim symbol, which is unchecked; two
  frames recorded from real remotes decode to their recorded fields; no
  glitch filter; the RTL runs a tick 184.7 times faster, the model also
  one frame at the real rate), and a Mode S / ADS-B receiver after a
  1090 MHz detector (1 Mbit/s pulse-position replies of 56 or 112 bits,
  the CRC-24 remainder in software; it needs a clock of 44 MHz or more,
  misses a reply that arrives while it decodes the last one, and
  corrects no bit; ICAO Annex 10 was not read; the RTL runs the real
  rate), and an ISO/IEC 15693 (NFC-V) vicinity card and reader with no
  13.56 MHz carrier ("1 out of 4" pulse-position requests, the answer
  as Manchester on a 423.75 kHz subcarrier, INVENTORY with one slot,
  a mask and AFI, and READ SINGLE BLOCK; ISO/IEC 15693 is sold and was
  not read: the figures come from the ST LRI2K data sheet, DocID12112
  Rev 9, from Proxmark3 and from the RevEng catalogue, whose
  CRC-16/IBM-SDLC has the same parameters as ISO/IEC 14443-3 B's CRC;
  one slot, so one card in the field; the card stays silent on requests
  it does not support, the safer reading, unchecked; the pause length's
  tolerance is unsourced; the RTL runs a doubled carrier rate set by the
  host, the model also the real rate; the two run one at a time), and
  the PT2262 and EV1527 codes of cheap 433 MHz remotes, a sender and a
  receiver at the data pins of on-off keyed modules (pulse widths in
  cycles of the remote's own oscillator, which the receiver takes from
  the sync; from the PT2262 V3.8, PT2272 V3.6 and RT1527/EV1527 data
  sheets and rtl_433; inside a burst the two formats are one waveform,
  so an EV1527 code with no long-short pair is reported as PT2262 pins;
  the tests replay one word each from two rtl_433_tests captures at
  their measured pulse widths, and the capture files are not in the
  repository; the PT2272's windows are unpublished, so the receiver's
  are its own; the receiver spills into thread 2's quarter; the RTL runs
  a scaled oscillator period, the model also the real one), and Wireless
  M-Bus mode T1, the 868 MHz meter-reading link, a transmitter and a
  receiver at the data line of the FSK radio (3-out-of-6 chips at 100
  kchip/s behind a preamble and a sync word, frame format A with a
  CRC-16 per block on the CRC unit, the receiver decoding through a
  table in thread 2's quarter; EN 13757-4 is sold and was not read, so
  the figures come from TI's AN067, rtl_433 and the RevEng catalogue;
  the receiver decodes 91 to 106 kchip/s, short of the 88 to 112 that
  AN067 Table 7 asks of a receiver; the tests replay two rtl_433_tests
  frames from their decoded content, and the capture files are not in
  the repository; mode T1 only, no radio), and the NOAA Weather Radio
  SAME / EAS alert headers, an encoder and a decoder of the AFSK bursts
  at 520 5/6 bit/s (a bit is exactly 4 cycles of one tone and 3 of the
  other, so every edge lands on a tick; from 47 CFR 11.31 and NWS
  Instruction 10-1712, the bit order stated only in the latter; the
  decoder votes the three copies bit by bit, the NWS instruction's
  recommendation; the two-tone attention signal is not sent, because one
  square wave cannot carry two tones; the decoder holds four location
  codes a copy with the encoder loaded, thirteen alone; the RTL runs
  shortened headers on a scaled bit, the model the real rate), DCS, the
  digital squelch of FM two-way radios (a 23-bit Golay codeword at 134.4
  bit/s, the check bits on the CRC unit; from ETSI TS 103 236 V1.1.1,
  whose 83 Table 2 codewords the generator reproduces; the turn-off code
  comes from a hobby measurement and a wiki and is unchecked; rotations
  of one codeword read as other codes, so the decoder is told which code
  to watch; errors are rejected, not corrected; the decoder works from
  0.98 to 1.08 of the nominal bit, under 0.5 % to spare on the fast
  side of ETSI's +-2 %; the RTL runs scaled bit times), NAVTEX maritime
  broadcasts in SITOR-B, the 7-unit constant-ratio code of CCIR 476 with
  every character sent twice (from ITU-R M.476-5, M.625-4 and M.540-2;
  the bit stream only, no 518 kHz FSK; the receiver tracks a sender 1 %
  off rate and loses the slot grid at 2 %, where M.476 asks for 30 parts
  in 10^6; the RTL runs a scaled bit), and a KeeLoq code-hopping remote
  and receiver (the HCS301 code word; the 528-round cipher computed on
  the chip, 1.55 to 1.65 ms at 45.45 MHz, from the published description
  and checked against two open implementations and two published test
  vectors, with no Microchip document of the cipher read; the counter
  steps once a press, one of the data sheet's two readings; one learned
  transmitter; no attack or key recovery; the RTL runs a scaled TE),
  and Japan's JJY time code (one bit a second as a full-carrier pulse of
  0.2, 0.5 or 0.8 s, the generator counting the calendar on the chip;
  from NICT's page and its two time-code figures, whose example minutes
  are reproduced bit for bit; the Morse unit of the call sign is the
  program's choice and unchecked; leap years right for 2000 to 2099
  only; no leap second inserted; one pin cannot tell the call sign's
  "off" from the time code's "reduced"; the RTL runs a scaled tick),
  Bluetooth Low Energy advertising, a transmitter and receiver of the
  1 Mbit/s LE 1M bit stream (from the Core Specification v5.4 Vol 6,
  whose sample packet the transmitter puts on the pin bit for bit; the
  CRC unit is 16 bits wide, so the CRC-24 and the whitening are
  computed in firmware before sending and after receiving, which rules
  out the 150 us turnaround and so scan responses and connections;
  non-connectable advertisements only; no GFSK radio), and the IEEE
  802.15.4 O-QPSK PHY of the 2450 MHz band under Zigbee and Thread (from
  IEEE Std 802.15.4-2006; the transmitter sends the I and Q chips at the
  full 2 Mchip/s on three threads, the Q rail 23 clocks behind the I
  rail against a half chip of 22.73 clocks; the receiver correlates in
  firmware, so it runs at about a tenth of the chip rate, and it does
  not check the FCS; no pulse shaping or RF), and FLEX, the paging
  protocol that replaced POCSAG on most paging networks, at 1600 bit/s
  2-level FSK, a transmitter of one numeric page to a short address and
  its receiver (the standard, ARIB STD-43A / TIA-1074, is not free and
  was not read: written from multimon-ng's `demod_flex.c`, `gen_flex.c`
  and `bch.c`, and figures found in only one source are marked
  unchecked; the BCH(31,21) words are made on the CRC unit unchanged, as
  for POCSAG; sync 1 is sent inverted, unlike the data words; the
  receiver de-interleaves block 0 only and detects errors without
  correcting them; the model decoded multimon-ng's `flex_clean.raw`
  sample while it was written, but that sample is not a test in the
  repository; the RTL runs scaled ticks, the model also 300 bits at the
  real rate), and EnOcean ERP1, the radio telegrams of batteryless wall
  switches (125 kbit/s ASK, each byte in a 12-bit code with complement
  bits), a switch and a receiver (from ERP1 V1.2 and EEP 2.6.7, the
  CRC-8 checked against ESP3's published values and a 4BS frame read
  back by rtl_433's decoder; no published ERP1 capture exists, so the
  bit-for-bit checks are against the coding table; the preamble and
  start of frame turn out to be the code of the byte 0xB6, so one loop
  sends the whole frame; no SOF variant 1, no PTM 6-byte frame, no
  listen before talk; the RTL and the model run the real rate), and
  9600 baud packet radio, G3RUH style, a sender and a receiver of AX.25
  frames whose NRZI line is scrambled by 1 + x^12 + x^17 and sent as
  baseband (the 1988 paper gives the polynomial and the 17-bit lock but
  never mentions NRZI, so the order, NRZI first and then the scrambler,
  comes from Direwolf, cited by file and function, lines unchecked; the
  scrambler runs on its own thread and reads the NRZI line back from the
  pin; junk octets before the receiver locks and on a dead line are
  closed by abort or bad-FCS reports, never a good one; the receiver
  took about 3 % slow to 5 % fast, measured while writing, not a test in
  the repository; no analog modem half; no PTT pin; the RTL runs a
  scaled bit, the model also 9600 bit/s).
- Space: the CCSDS telecommand CLTU, sender and receiver (BCH(63,56)
  codewords with parity from the CRC unit, the randomizer, one error a
  codeword corrected; from CCSDS 231.0-B-4, whose tail drawing disagrees
  with its text, which the programs follow; the Yamcs test vectors
  reproduced; synchronous NRZ-L with a bit clock is the program's
  choice, since CCSDS 401 was not read; single-error-correcting mode
  only; one frame of at most 256 octets a CLTU).
- Storage: an SD memory card host in SD bus mode (commands and
  responses on CMD with their CRC7, the host side running card
  identification; no block read; the RTL runs a scaled 1.89 MHz clock,
  the model also 391.8 kHz, inside identification's 100 to 400 kHz; the
  free specification's timing section is blank, so the response window
  is from a Microchip data sheet), and the Apple II's Disk II floppy
  format as DOS 3.3 writes it, a sector writer and reader (6-and-2
  group code with no clock cells; the two do not load together; the
  drive's line conventions are unchecked and no disk image was used; the
  RTL and the model run the real 4 us cell), and the Commodore 64's
  Datasette tape format as the KERNAL writes it, a saver and a loader
  (three pulse lengths, a parity bit a byte, a checksum, every block
  twice; both programs run past their quarter and the host sends the
  data twice; the leader counts are the author's own count from the
  KERNAL listing and the loader's windows fixed midpoints; the RTL runs
  a 1.5 MHz board, the model also the saver at 45.45 MHz; the loader was
  not tested at the real rate), and a quad-SPI NOR flash reader on the
  Tiny Tapeout QSPI Pmod (the JEDEC ID, a volatile quad enable and Fast
  Read Quad Output: the command and address one bit a clock, then IO0,
  IO2 and IO3 turned round to inputs before the dummy clocks and four
  bits a clock gathered into bytes; from the Winbond W25Q128JV data
  sheet; 1.42 MHz in the quad phase, about a hundred times below the
  flash's limit, because a data half period is one tick and the schedule
  is proved only down to 16 clocks; the clock's high phase stretched
  after each byte while the byte is stored; which flash the Pmod carries
  was not checked; the RTL runs the real rate), and SGPIO, the bus on
  which a SAS/SATA controller drives a drive backplane's activity,
  locate and error LEDs, an initiator and a target (from SFF-8485 Rev
  0.7, with intel/ledmon's `smp.c` as a cross-check; SFF-8489 was not
  read; lines change on the SClock rise and are latched on the fall,
  7.2 and Table 5 note b; 99.7 kHz with every Table 5 minimum met;
  Table 16's blink rate read as the period, as ledmon does; Table 27's
  codes 100b and 101b read as enable and off; MAXIMUM ACTIVITY ON, FORCE
  and STRETCH ACTIVITY OFF and the general-purpose mode of 8.3 are not
  implemented; the target keeps streams up to 48 bits and has LED pins
  for drives 0 and 1 only; answers that find the output FIFO full are
  dropped; the initiator spills into thread 1, so threads 1 and 2 must
  not run with the pair; the RTL runs a scaled 1/64 s time base at the
  real bit rate).
- Programming: a Microchip UPDI programmer for the newer AVR
  microcontrollers, on one open-drain wire at 115200 baud (BREAK, SYNCH,
  the target's guard time, parity and stop-bit checks and a read-back of
  every bit sent; tested against a model ATtiny3216 target only; the
  instruction encodings, the signature address and the 24.6 ms BREAK
  come from open code and are unchecked against the data sheet), and an
  AVR Tiny Programming Interface (TPI) programmer for the ATtiny4/5/9/10
  with a target that plays an ATtiny10 (UART-like frames on a data wire
  the host clocks, the guard time, the 64-bit key; from Microchip
  DS40002060A chapter 15 and Table 17-9; the SKEY byte order and SSTPR's
  low byte come from avrdude, unchecked in the data sheet; TPICLK 891
  kHz against the 2 MHz maximum; the target follows TPICLK only to about
  260 kHz and its answer can come 220 ns after the falling edge against
  the data sheet's 200 ns; open drain with no collision detection; the
  target runs alone), a Microchip PIC programmer by In-Circuit Serial
  Programming with low-voltage entry, and a device that plays a
  PIC16F1503 (from DS41573C, the free programming specification of the
  PIC12(L)F1501/PIC16(L)F150X, with the open a-p-prog programmer as a
  cross-check; the document overruled the brief four times: the key
  goes LSb first, entry takes 33 clocks, there is no Load PC command,
  and TENTH is 250 us; as the device, Loom answers 220 ns after the
  clock's rise against an 80 ns TCO, so a programmer must sample later;
  the device keeps up to 758 kHz and holds 8 words of program memory),
  and a host and target for the single-wire background debug of
  Freescale (now NXP) HCS08 microcontrollers (BDM: the host measures
  the target's SYNC answer and takes one target clock cycle as its
  tick; from the MC9S08GB/GT data sheet Rev. 2.3 chapter 15, with the
  ACK handshake from NXP's S12BDM V4 block guide because the HCS08
  reference manual could not be fetched; two bit-hold figures read only
  from a drawing; host 0 bits are 17 cycles because of the deadline
  checker; no speedup pulses; the target releases its 0s at 11 to 13
  cycles, keeps up only to a 5 MHz BDC clock, missing bits at 6 and
  8 MHz, and serves seven commands, the others alias to them).
- Debug trace: the SWO trace output of an Arm Cortex-M debug port, a
  source that sends ITM packets (synchronization, stimulus writes,
  overflow, local timestamps) in the TPIU's Manchester or NRZ, and a
  probe that decodes Manchester SWO and parses the packets (from the
  ARMv7-M ARM, DDI 0403D, Appendix D, the D issue cited because the E
  issue could not be fetched, and the CoreSight Components TRM, DDI
  0314H, 11.11.2, with the open-source orbuculum decoder read as a
  cross-check; SWO's Manchester is the opposite convention to the bit
  engine's encoder, and the engine's INV bit fixes it; the decoder's
  missing-transition flag is the TPIU's stop symbol; the 16-bit
  timestamp counter wraps; the one-byte timestamp form is never sent;
  Overflow only on the host's command; no DWT, Extension or Global
  timestamp packets; the probe takes Manchester only, since NRZ SWO is
  a UART that the shipped `uart_rx` reads).
- Maritime and aviation radio at baseband: AIS, the ship Automatic
  Identification System, a transmitter and receiver of its HDLC packets
  on NRZI at 9,600 bit/s in TDMA slots (from ITU-R M.1371-6, cited
  because the -5 edition is no longer served; no UTC or 1PPS slot
  synchronisation, no GMSK, the receiver's slicer not trained on the
  training sequence; threads 1 and 2 must not run with the transmitter;
  the receiver accepts a sender 3 % slow to 2 % fast on the model; the
  test vector is a pyais type 1 position report; the RTL runs a scaled
  bit), VHF Digital Selective Calling, an encoder that makes the
  1,300/2,100 Hz tones itself and a decoder of the demodulated bits
  (from ITU-R M.493-16; VHF only, MF/HF needs new constants; the two
  programs fill all 512 words, so threads 1 and 3 must not run; the
  rule that the format specifier be seen twice is left to the host; the
  decoder takes a sender 0.5 % off rate), and an SSR Mode A/C
  transponder with a decoder of its replies (from the KT 76C
  installation manual's Table 1-1, Wikipedia's ATCRBS and Gillham code
  articles and dump1090's `mode_ac.c`; ICAO Annex 10, RTCA DO-181 and
  FAA Order 1010.51A were not read; a logic line has no amplitude, so a
  pulse at P2 is read as "P2 at least as strong as P1", the detector's
  job; P3's width is not checked; Gillham altitude is decoded in the
  model, and the receiver reports the raw 12 bits; a Mode S
  interrogation's suppression of the transponder is not tested), and
  ACARS, the VHF datalink airliners use for short text messages, a
  block transmitter and receiver of its 2400 bit/s MSK (the square wave
  of phase-continuous MSK turns out to be biphase mark of "this bit
  equals the one before", so the transmitter places edges on a
  half-bit tick and needs no phase accumulator, and the receiver reads
  the hard-limited tone by edge spacing; ARINC 618 is not free and was
  not read: written from the Wavecom decoder's ACARS page, Stanford
  EE179 Lab 8, acarsdec's `acars.c` and `syndrom.h` and the RevEng CRC
  catalogue; no captured frame with its raw block-check bytes was found;
  a zero-crossing receiver, not a weak-signal decoder; the link layer
  above one block is the host's; threads 2 and 3 must not run with the
  transmitter; the RTL runs a scaled half-bit, the model also the real
  rate), and the first-generation COSPAS-SARSAT 406 MHz distress beacon
  of ships, aircraft and hikers, a message generator on three pins
  (data, modulation on, transmitter key) and a ground decoder (from C/S
  T.001 Issue 4 Rev. 7, a free document, whose two Annex B worked BCH
  examples the model reproduces bit for bit; biphase-L from the bit
  engine's Manchester encoder with INV; BCH(82,61) in firmware and
  BCH(38,26) on the CRC unit; errors reported, not corrected; the
  repetition period's jitter only nearly uniform, every 32nd value
  skipped; no second-generation beacons, ELT(DT) or 121.5 MHz homing;
  the RTL runs scaled ticks, the model also the transmitter at the real
  rate).
- Coin and note acceptors: ccTalk, host and device, on one
  open-collector line (from secondary sources: the specification itself
  was not read; the RTL runs a scaled bit time, the model 9600 baud).
- Smart cards: an ISO/IEC 7816-3 contact card and reader, T=0 (the ATR,
  the error signal and repetition, READ and UPDATE BINARY; the card
  takes a clock of at most 1.42 MHz, no PPS or T=1).
- Bridges that run with no host in the loop (UART to DMX512, Wiegand to
  UART, NEC infrared to WS2812, DShot telemetry to UART, S.BUS to 14
  servos, UART to IrDA, UART to LCD), a second four-protocols-at-once
  demo, and live reprogramming of one thread while three keep running.

`firmware/README.md` in the repository lists every program's pins, sizes
and rates.

Clock: signed off at every corner at 45 MHz (22 ns), slow (1.08 V, 125 C)
included. 50 MHz holds at the typical corner. Ethernet at exactly 10 Mbit/s,
sending and receiving, needs a 40 MHz clock (two clocks a half bit).

Nothing has run on silicon yet, and no Ethernet front end has been built:
the receiver has run only in simulation, against a model of the line.

## How to test

After reset all four threads are halted: nothing runs until the host loads
a program and starts a thread. Load the programs after every power-up and
every time Loom is selected again on the demo board: the SRAM does not keep
them while another design is selected. The demo-board helper selects and
resets Loom at the start of every session.

1. **The host.** `tools/loomhost` in the repository talks to Loom through
   the host port. `--ttboard PORT` drives it through the demo board's
   MicroPython and works on both demo boards: the helper it pastes reads
   the pin numbers from the board firmware's own map. On the RP2040 board
   the RP2040's SPI0 pins are exactly Loom's host pins; on the v3 board
   (RP2350B) MISO lands on an SPI1 pin, so the helper bit-bangs SPI mode 0
   on GP21, GP22, GP23 and GP40. A Raspberry Pi Pico wired to the host pins
   and running `tools/loomhost/micropython/pico_bridge.py` works too
   (`--pico PORT`); that folder's README has the wiring. SCK must be at
   most the Loom clock divided by 8. No hardware existed before the chip:
   both transports are tested against simulated serial ports, and the
   demo-board helper's own code also runs against the RTL's host port in
   simulation, for both boards.
2. **Assemble** a program to an image:
   `python -m tools.loomasm --strict firmware/uart_tx_fifo.loom -o uart.json`
3. **Load and run** it. The UART transmitter sends on OUT0 (`uo[0]`); at
   50 MHz, `TICK_INT 434` and `TICK_FRAC 8` make 115200 baud. At 45 MHz,
   the clock signed off at every corner, use `TICK_INT 390` and
   `TICK_FRAC 160` (45,000,000 / 115,200 = 390.625 clocks a bit, exactly):

   ```
   python -m tools.loomhost --ttboard COM5 --image uart.json load "csr 0 TICK_INT 434" "csr 0 TICK_FRAC 8" "run 0" "push 0 'Hello'"
   ```

   and a USB-UART adapter on `uo[0]` at 115200 8N1 shows `Hello`.

Every other program runs the same way; its header gives the host commands,
the pins and the tick to set. The repository's documents describe the rest:
`docs/ARCHITECTURE.md`, `docs/SEMANTICS.md` (the cycle-exact definition of
every instruction), `docs/HOST_PROTOCOL.md` and
`docs/VERIFICATION_REPORT.md`.

## External hardware

The SPI host: the demo board's microcontroller (the RP2040, or the RP2350B
on the v3 board, which Tiny Tapeout's firmware calls ETR), or a Pico. The
demo board's I/O is 3.3 V, so anything else goes on a Pmod. For the
protocol programs, as wanted:

- UART: a 3.3 V USB-UART adapter.
- SPI: a 3.3 V SPI device or master.
- I2C: pull-ups to 3.3 V on SCL and SDA.
- WS2812: a strip, with a 3.3 V to 5 V buffer on the data line (the LEDs
  want at least 0.7 of their 5 V supply on DIN).
- PS/2: a keyboard, with its 5 V clock and data lines brought down to 3.3 V.
- JTAG and SWD: a 3.3 V target.
- CAN: a 3.3 V CAN transceiver (TXD on OUT0, RXD on IN0).
- USB low speed: the D+ and D- lines, with a 1.5 kOhm pull-up from D- to
  3.3 V.
- NEC infrared: an IR LED through a transistor on OUT0, and a 38 kHz
  demodulating receiver module (3.3 V) on IN0.
- 1-Wire: a 4.7 kOhm pull-up to 3.3 V on the line.
- LIN: a LIN transceiver (TXD on OUT0, RXD on IN0).
- HDLC: OUT0 wired to IN0 for the loopback, or an NRZI sender at 3.3 V.
- Wiegand: a card reader's D0 and D1 brought to 3.3 V on IN0 and IN1 (or
  the reader program on BIDIR0 and BIDIR1), with pull-ups to 3.3 V.
- DMX512: an RS-485 transceiver (DI from OUT0, RO to IN0) and a
  fixture or a controller.
- DShot: an ESC's signal input on OUT0, or on BIDIR0 with a pull-up for
  bidirectional DShot.
- 10BASE-T transmit (`eth_tx`): a 40 MHz clock, and a line driver, the
  10BASE-T filter, magnetics and an RJ45 on `uo[0]` and `uo[1]`.
- 10BASE-T receive (`eth_rx`, `eth_echo`): a 40 MHz clock, magnetics and
  termination, a data comparator to `ui[0]`, a squelch comparator for
  the carrier to `ui[1]`, and a delay line that feeds RXD delayed by
  about 3.125, 6.25 and 9.375 ns to `ui[2]`, `ui[3]` and `ui[7]` (a
  two-sample mode works without the delay line; `eth_rx` uses the
  eight-sample mode).
- A logic analyser to watch it all.

Each program sets its pins in its source; `firmware/README.md` lists them.
The assembler's `--pin NAME=PIN` moves them without editing the source, and
`firmware/README.md` ("Pmod builds") gives the options that put the UART,
I2C and SPI programs on Tiny Tapeout's recommended Pmod pinouts
(<https://tinytapeout.com/specs/pinouts/>) and on the demo board's own
USB-UART link.
