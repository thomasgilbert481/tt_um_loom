# Protocol families: what kinds of line discipline Loom was reprogrammed for

`firmware/` holds 351 programs: the 347 counted on this page, and
`eth_tx`, `eth_rx`, `eth_echo` and `hc595_seg7`, which are outside the count (see the end of the page). A count of programs says little on its own:
a transmitter and its receiver are two programs, and many protocols share
their bit-level discipline with an earlier one. This page groups the
programs by **line discipline** (how bits are put on and taken off the
wire), not by application domain, and names for each family the first
program that needed a new idiom and what the later members reused.

## How these numbers were measured

- The families and their first members were measured on 2026-11-07
  (America/New_York) at commit `15c77bd` of branch `win`, from the
  files in `firmware/*.loom`, not from memory, and checked again at
  `9c5b468` (no change under `firmware/` between the two).
- The counts in the summary and the family tables are from 2027-01-02.
  The last entry under [Recounting](#recounting), at `009df60`,
  `27b175c` and `4c6ee4e`, brings them to 351 files, 347 of them in
  exactly one row. `python -m tools.counts` at `86ce33c` (2027-01-02)
  also counts 351 programs.
- The date of a program is the author date of the commit that added the
  file: `git log --diff-filter=A --format=%aI -- firmware/<p>.loom`. A
  header's "Written on" date can be earlier, because programs were written
  in worktrees and integrated later (for example `lin_slave.loom` says
  2026-10-11 and was added on 2026-10-25).
- **Design target**: one of the fifteen programs in the repository before
  D-035 (2026-10-11), the protocols the hardware was designed around
  (D-035: "every shipped program was a target"). All fifteen were added
  between 2026-09-17 and 2026-09-24, before the hardware was declared
  complete (D-032, 2026-09-27). **Post-hardware**: every other program.
  The table after this list gives the dates they were added.
- A **protocol** is one row in the family tables: a transmitter and its
  receiver, or a master and its device, count once. The bridges and the
  live-reprogramming demonstration are counted as programs, not protocols.
- Every program is in exactly one family and one protocol row. Where a
  program would fit two families (an arbitrating bus that is also pulse
  coded), it is in the family whose idiom it needed most, and the other is
  named in the text.

Post-hardware programs by the date they were added. Where a date has
more than one batch, "then" separates them in the order they were added.
"Protocols added" counts new protocol rows: `spdif_rx`, `ps2_device` and
`canfd_rx` join rows that were already there. The running protocol total
starts from the README's figure for the first 157 (84 protocols). The
commits are under [Recounting](#recounting).

| Added | Programs | Programs added | Protocols added | Programs so far | Protocols so far |
|---|---|---|---|---|---|
| 2026-10-12 to 2026-11-08 | the 157 written on fdd16ef's RTL | 157 | 84 | 157 | 84 |
| 2026-11-25 | two MFM, two EPC Gen2 | 4 | 2 | 161 | 86 |
| 2026-11-26 | two IEEE 802.15.4, two RDS | 4 | 2 | 165 | 88 |
| 2026-11-27 | two NFC-A | 2 | 1 | 167 | 89 |
| 2026-12-16 | two CRSF, one S/PDIF receiver, two MIDI, two ISO/IEC 7816-3 | 7 | 3 | 174 | 92 |
| 2026-12-17 | the PS/2 device, two FrSky S.Port, two ccTalk, two Atari SIO, two Amiga keyboard link, two M-Bus | 11 | 5 | 185 | 97 |
| 2026-12-18 | two PROFIBUS DP, the LocoNet node, two Maerklin-Motorola, two IBM PC/XT keyboard link, the PJON node, the HART master, the J1850 PWM node, two OpenTherm, the TI link node | 13 | 9 | 198 | 106 |
| 2026-12-19 | two AS-Interface, two PlayStation controller, two pulse dialing, two Somfy RTS, two Macintosh M0110 keyboard link, the UPDI programmer, two Oregon Scientific v2.1, two Bell 103, the DF1 node, the WWVB generator, the HP-IL loop device | 18 | 11 | 216 | 117 |
| 2026-12-21 | two LocalTalk, two Maple bus, two Z-Wave, the SD card host, two Apple II Disk II, two Nexa, the ADS-B receiver, two ARINC 717, two Commodore 64 tape | 16 | 9 | 232 | 126 |
| 2026-12-22 | the ping station `eth_ping`, two FDX-B, two Game Boy Printer | 5 | 3 | 237 | 129 |
| 2026-12-23 | two line 21 caption, two FlexRay, two NFC-V, two SRXL2, the quad-SPI flash reader, the USB Power Delivery sink, the VITC encoder, two MSF | 13 | 8 | 250 | 137 |
| 2026-12-24 | two TPI, two DYNAMIXEL, two PT2262/EV1527, the CAN FD transmitter, two Qi, two Wireless M-Bus, two T5577, the IEBus node, two SAME; then late, two DCS, two NAVTEX, two KeeLoq | 16 + 6 | 9 + 3 | 272 | 149 |
| 2026-12-25 | two CCSDS CLTU, two JJY, two SMBus; then two Bluetooth LE advertising, two IEEE 802.15.4 O-QPSK; then two Arm ITM trace (SWO); then the CAN FD receiver; then late, two AIS, two SSR Mode A/C, two VHF DSC | 6 + 4 + 2 + 1 + 6 | 3 + 2 + 1 + 0 + 3 | 291 | 158 |
| 2026-12-26 | two SGPIO, two eBUS; then two FlySky i-BUS, two INSTEON, two ACARS; then two Toyota TPMS, two Daikin infrared | 4 + 6 + 4 | 2 + 3 + 2 | 305 | 165 |
| 2026-12-28 | two COSPAS-SARSAT, two FLEX, two DisplayPort AUX; then the Wake-on-LAN listener, two EnOcean, two MAVLink; then two Philips RC-MM, two PIC ICSP, two HCS08 BDM; then two G3RUH packet radio, two DNP3 | 6 + 5 + 6 + 4 | 3 + 3 + 3 + 2 | 326 | 176 |
| 2027-01-02 | two u-blox UBX, two IEC 60870-5-101, two OSDP | 6 | 3 | 332 | 179 |

## Summary

| # | Family | Programs (design / post) | Protocols (design / post) | First post-hardware program | Added |
|---|---|---|---|---|---|
| F1 | Async start-stop character serial | 63 (4 / 59) | 32 (1 / 31) | `lin_master`, `lin_slave` | 2026-10-25 |
| F2 | Synchronous serial with a separate clock line | 38 (4 / 34) | 22 (3 / 19) | `mdio_manager`, `mdio_phy` | 2026-11-03 |
| F3 | Open-drain two-wire clocked bus | 19 (3 / 16) | 10 (2 / 8) | `tm1637_controller`, `tm1637_device` | 2026-11-05 |
| F4 | Single-wire open-drain time slots | 16 (0 / 16) | 8 (0 / 8) | `onewire_master`, `onewire_device` | 2026-10-25 |
| F5 | Self-clocking line codes: Manchester, biphase, NRZI | 67 (2 / 65) | 37 (2 / 35) | `hdlc_loopback` | 2026-10-27 |
| F6 | Pulse width, pulse distance and pulse position | 55 (1 / 54) | 29 (1 / 28) | `ir_nec_tx`, `ir_nec_rx` | 2026-10-12 |
| F7 | Tone, FSK and PSK synthesis and detection | 42 (0 / 42) | 24 (0 / 24) | `bell202_mod`, `bell202_demod` | 2026-11-07 |
| F8 | Video and display scan timing | 8 (0 / 8) | 6 (0 / 6) | `hub75` | 2026-11-07 |
| F9 | Parallel strobe and handshake | 6 (0 / 6) | 4 (0 / 4) | `hd44780_4bit` | 2026-11-07 |
| F10 | Multi-phase motion signals | 4 (0 / 4) | 3 (0 / 3) | `quad_decoder`, `quad_generator` | 2026-11-03 |
| F11 | Shared bus with arbitration, collision or token | 19 (1 / 18) | 14 (1 / 13) | `knx_device` | 2026-11-05 |
| F12 | Two-thread bridges and live reprogramming | 10 (0 / 10) | none new | `bridge_uart_dmx` | 2026-11-03 |
| | **Total** | **347 (15 / 332)** | **189 (10 / 179)** | | |

In one line: **12 families, 189 protocols (179 of them post-hardware), 347
programs.** Five families (F4, F7, F8, F9, F10) have no design target in
them at all: every program there is a kind of line Loom was not built for.
The bridges add no protocol; they show two protocols running on two threads
with no host in the data path.

## F1. Async start-stop character serial

A character starts with an edge the receiver did not schedule, and the
receiver times every bit from that edge. No clock line.

| Protocol | Programs | Added |
|---|---|---|
| UART (design target) | `uart_tx`, `uart_hello`, `uart_rx`, `uart_tx_fifo` | 2026-09-17, 09-18 |
| LIN 2.x | `lin_master`, `lin_slave` | 2026-10-25 |
| DMX512 (ANSI E1.11) | `dmx_controller`, `dmx_fixture` | 2026-10-29 |
| Modbus RTU | `modbus_client`, `modbus_server` | 2026-11-03 |
| SDI-12 | `sdi12_recorder`, `sdi12_sensor` | 2026-11-03 |
| S.BUS | `sbus_rx`, `sbus_tx` | 2026-11-05 |
| IO-Link COM2 | `iolink_master`, `iolink_device` | 2026-11-05 |
| IrDA SIR | `irda_sir_tx`, `irda_sir_rx` | 2026-11-07 |
| Baudot (ITA2) | `baudot_tx`, `baudot_rx` | 2026-11-07 |
| IEC 62056-21 | `iec62056_client`, `iec62056_meter` | 2026-11-07 |
| ISO 9141-2 K-line | `kline_tester`, `kline_ecu` | 2026-11-07 |
| MDB/ICP | `mdb_ctrl`, `mdb_cashless` | 2026-11-07 |
| RDM (ANSI E1.20) | `rdm_responder` | 2026-11-07 |
| CRSF (Crossfire), 420000 baud | `crsf_rx`, `crsf_tx` | 2026-12-16 |
| MIDI 1.0, 31,250 baud | `midi_in`, `midi_out` | 2026-12-16 |
| ISO/IEC 7816-3 T=0 smart card | `iso7816_card`, `iso7816_reader` | 2026-12-16 |
| FrSky S.Port, 57600 baud inverted | `sport_sensor`, `sport_poller` | 2026-12-17 |
| ccTalk, 9600 baud on one open-collector line | `cctalk_host`, `cctalk_device` | 2026-12-17 |
| Atari 8-bit SIO, 19,040 baud | `sio_device`, `sio_computer` | 2026-12-17 |
| M-Bus (EN 13757-2 link layer), 2400 baud 8E1 | `mbus_master`, `mbus_meter` | 2026-12-17 |
| PROFIBUS DP data link layer (FDL), 500 kbit/s 8E1 on RS-485 | `profibus_master`, `profibus_slave` | 2026-12-18 |
| Microchip UPDI, programmer side (8E2 on one open-drain wire) | `updi_host` | 2026-12-19 |
| Allen-Bradley DF1 full duplex (8N1, DLE framing, CRC-16) | `df1_node` | 2026-12-19 |
| FlexRay frame coding at 2.5 Mbit/s (a byte start sequence before every byte) | `flexray_tx`, `flexray_rx` | 2026-12-23 |
| Spektrum SRXL2, half duplex (8N1 at 115200 baud on one wire, addressed packets under a CRC-16) | `srxl2_device`, `srxl2_master` | 2026-12-23 |
| ROBOTIS DYNAMIXEL Protocol 2.0 (8N1 on one half-duplex wire, a four-byte header, byte stuffing, CRC-16/UMTS) | `dxl_servo`, `dxl_master` | 2026-12-24 |
| FlySky i-BUS (115200 baud 8N1): the servo stream and the half-duplex sensor bus | `ibus_servo_rx`, `ibus_sensor` | 2026-12-26 |
| MAVLink 2 over a UART (8N1; CRC-16/MCRF4XX with CRC_EXTRA), a flight-controller node and a ground-station parser | `mavlink_node`, `mavlink_gcs` | 2026-12-28 |
| DNP3 serial data link layer (8N1; a CRC after the header and after every 16-byte block), master and outstation | `dnp3_master`, `dnp3_outstation` | 2026-12-28 |
| u-blox UBX binary GNSS protocol over a UART (8N1; an 8-bit Fletcher checksum), a host and a receiver stand-in | `ubx_host`, `ubx_gnss` | 2027-01-02 |
| IEC 60870-5-101 link layer, FT 1.2 (8E1; an arithmetic checksum), master and outstation | `iec101_master`, `iec101_outstation` | 2027-01-02 |
| OSDP over RS-485 (8N1; CRC-16/AUG-CCITT), control panel and reader | `osdp_cp`, `osdp_pd` | 2027-01-02 |

- **First post-hardware:** `lin_master` and `lin_slave` (2026-10-25).
- **Idiom it needed first:** clock recovery in firmware. Loom has no
  baud-rate detector; `lin_slave.loom` times the master's sync field with
  timed waits and `NOW` and writes its own `TICK_INT` from the measurement
  (header of `lin_slave.loom`). With `onewire_master` (F4) it is the
  precedent later programs cite for spilling past a 128-word quarter into
  the next thread's words (`sent_rx`, `joybus_host`, `irig_b_gen`; words
  as the usual limit: `firmware/PORTING.md` section 1).
- **What later members reused:** the receive loop of the design target
  `uart_rx.loom`, which `dmx_fixture`, `modbus_server`, `sbus_rx`,
  `baudot_rx` and `bridge_uart_irda` cite as their base; `uart_tx.loom` for
  `baudot_tx`. The members differ above the bit level: breaks and
  marks-after-break (DMX, LIN, SDI-12), inter-character silence as the
  frame delimiter (Modbus RTU), a ninth mode bit (MDB), a 5-baud wake-up
  (K-line), 3/16-bit pulses in place of NRZ levels (IrDA SIR), five-bit
  characters with shift states (Baudot), the RS-485 turnaround of a
  half-duplex responder (RDM, built on `dmx_fixture`), a CRC-8 fed
  through the bit engine's CRC unit (CRSF), running status and bytes
  that may arrive inside another message (MIDI, whose receiver takes
  `uart_rx`'s framing), and an etu counted in the reader's clock with an
  error signal and repetition on one open-drain line (ISO/IEC 7816-3
  T=0: it has a clock line, but no data bit is clocked by its edges, so
  it is here and not in F2), and one inverted wire turned round between
  a poller and its sensors, with byte stuffing (FrSky S.Port: the pads
  have no inversion, so the bit engine's `INV` bit and wire-level
  `WAITP`/`JP` invert it, and the bits are taken with `SHO`/`SHI` in
  place of `uart_rx`'s loop), a half-duplex open-collector line on which
  every bit sent is read back in its middle (ccTalk: an echo check that
  sees a collision in the byte it happens in; the same job as MDB/ICP,
  a vending machine's bus to its payment devices, with another frame),
  and bytes on separate DATA OUT and DATA IN lines framed by a COMMAND
  line (Atari 8-bit SIO: the device releases DATA IN with `OEP` so
  devices can share it). SIO does the same job as the Commodore serial
  bus (F3), a home computer's bus to its disk drives and printers, and
  `cbm_iec_host` and `cbm_iec_device` are its nearest relatives by
  application; it is here and not in F3 because its bits are
  asynchronous 8N1 bytes, not clocked by a second line. M-Bus is 8E1
  characters on the logic side of a level converter, with the link
  layer's answer window (11 to 330 bit times + 50 ms) and a master's
  time-out. Its nearest relative is IEC 62056-21 (`iec62056_client`,
  `iec62056_meter`), the other meter-reading protocol here: both read a
  utility meter in characters with even parity, sent and checked with
  `PAR`, but IEC 62056-21 reads one meter's optical port in 7E1 ASCII,
  and M-Bus addresses meters on a two-wire bus with 8E1 binary frames
  and a check sum. PROFIBUS DP's data link layer (FDL) is the closest
  to M-Bus here: 11-bit characters with even parity (`PAR`), a byte-sum
  check, short and long telegrams with the length sent twice, a master
  that asks and slaves that answer. It needed two things M-Bus did not.
  At 500 kbit/s the characters of a telegram must go back to back with
  no idle bit, so they are sent as staged pin writes (`SETP ... D`) on
  one grid for the whole telegram, and the stop bit is sampled a
  quarter of a bit in, not in its middle, to leave time for the work
  between characters; and the line must be idle for a sync time of 33
  bit times before a request, with an RS-485 driver enable around each
  telegram. Modbus RTU (`modbus_client`, `modbus_server`) is the other
  master-and-slave fieldbus on RS-485 here; it delimits frames by
  silence instead. BACnet MS/TP (`mstp_master`, F11) also runs UART
  characters on RS-485, but passes a token; the PROFIBUS master is the
  only master on its bus and never passes one (headers of
  `profibus_master.loom` and `profibus_slave.loom`).
- `updi_host` (Microchip UPDI, the one-wire program and debug link of
  the newer AVR microcontrollers, 2026-12-19) is a half-duplex UART on
  one open-drain wire, as ccTalk is, with 8E2 characters, a BREAK (a
  long low) to reset the link and a SYNCH byte, 0x55, before every
  instruction, from which the target measures the baud. Like ccTalk it
  reads back every bit it sends, here with `SHI` in the middle of each
  bit, and reports a difference as contention; it also checks the
  target's start, parity and stop bits and reports each fault with the
  code the target itself uses. Its answer time-out allows for the
  target's guard time, idle bits of up to 128 that the target inserts
  before it answers. It is the only programmer here, and the only
  program with no partner program: the target is a model of an
  ATtiny3216's UPDI port (`tools/protomodels/updi.py`). The instruction
  encodings, the signature row's address and the 24.6 ms BREAK come from
  pymcuprog and jtag2updi and are unchecked against the data sheet
  (header of `updi_host.loom`).
- `df1_node` (Allen-Bradley DF1 full duplex, the serial link of
  Allen-Bradley PLCs, 2026-12-19) frames 8N1 characters with DLE STX
  and DLE ETX, doubles a data DLE, and answers DLE ACK or DLE NAK; after
  an ACK time-out it sends DLE ENQ, with NAK and ENQ retry limits. Its
  CRC-16 (CRC-16/ARC) runs on the bit engine's CRC unit, built for
  USB's data CRC, with `SHI` and `SHO` moving each bit; a test asserts
  the catalogue check value 0xBB3D. Two nodes fill 508 of the 512
  words, with threads 1 and 3 stopped.
  Rockwell's manual (1770-6.5.16) could not be downloaded, so the rules
  come from the open reyanvaldes/Df1 driver, by function, and are
  unchecked against the manual; the one-byte BCC check is not built,
  and one thread cannot watch the line while it sends (header of
  `df1_node.loom`).
- `flexray_tx` and `flexray_rx` (FlexRay frame coding at 2.5 Mbit/s,
  the logic side of a communication controller, 2026-12-23) are placed
  here because every byte starts with an edge the receiver resynchronises
  on: a byte start sequence, HIGH then LOW, before each byte, inside a
  frame opened by a TSS and an FSS and closed by an FES. There is no bit
  stuffing, unlike CAN (F11). The transmitter sends each byte as a
  straight-line block of `WAITD 1; SHO` pairs, so TxD does not drift but
  its edges sit 0 to 3 clocks off their ticks; the receiver finds each
  BSS edge with a level wait and takes one sample a bit, timed in
  4-clock slots, where the specification asks for eight samples and a
  majority vote (a thread has only 4.5 slots a bit). The 11-bit header
  CRC runs on the bit engine's CRC unit; the 24-bit frame CRC, wider than
  the unit, comes from a nibble table and is checked after the frame,
  which leaves a blind time. The host supplies the header CRC (spec
  4.5.2). 2.5 Mbit/s only; no start-up, clock synchronisation or
  schedule; the two programs do not load together; the electrical
  specification was not read (headers of `flexray_tx.loom` and
  `flexray_rx.loom`).
- `srxl2_device` and `srxl2_master` (Spektrum SRXL2, the link between an
  RC receiver, the bus master, and the devices on its bus, 2026-12-23)
  are 8N1 characters at 115200 baud on one half-duplex wire, as
  `sport_sensor` and `sport_poller` are, but with addressed packets of 5
  to 80 bytes under a CRC-16/XMODEM, a handshake that tells a device its
  master, and an answer slot opened by a field (ReplyID) inside a packet
  whose CRC is known only at its last byte: the device decides to answer
  between the master's last stop bit and its own first start bit. The
  CRC runs on the bit engine's CRC unit, fed by `SHO` to pin index 31 as
  in `crsf_rx`; the bit grid restarts on every start edge (a `TICK_INT`
  write); `OEP` turns the wire round. Neither Spektrum's specification
  (Rev K) nor its reference code gives an answer window or a turnaround
  time, so the device's first start bit 1.5 bits after the master's
  last stop bit is the program's choice; push-pull drive while sending
  is too (the specification does not say). Not done: the unprompted
  handshake of a unit ID 0, 400000 baud, failsafe's disabling of the
  channels not sent, and the return to the handshake after 50 ms
  without the master. Errors noticed in the specification itself were
  not used. The two do not fit one image together and each runs on
  thread 0 only (headers of `srxl2_device.loom` and
  `srxl2_master.loom`).
- `dxl_servo` and `dxl_master` (ROBOTIS DYNAMIXEL Protocol 2.0, the
  servo bus, 2026-12-24) are 8N1 characters on one half-duplex wire, as
  `srxl2_device` and `srxl2_master` are, but packets are found by a
  four-byte header, FF FF FD 00, which must be kept out of the payload
  by byte stuffing (FF FF FD sent as FF FF FD FD), and the length counts
  the stuffed bytes; no shipped UART program stuffs bytes. The CRC unit
  is given polynomial 0x8005 and seeded with 0x0E28, the CRC of the
  fixed header, and fed by `SHO` to pin index 31 as in `srxl2_device`.
  The servo waits a programmable Return Delay Time in 2-us units before
  it answers, by switching its tick to 2 us and back, and the delay is
  measured on the pin in every answer. Its work before an answer takes
  26 to 78 us, so a Return Delay Time under 40 can answer late. The
  fastest proved rate is 378 kbit/s; 1 Mbit/s is out of reach (the
  length check between two data bits takes 116 clocks). How servos
  share a broadcast PING and whether a bad CRC is answered are the
  program's choices, the e-Manual being silent. The two do not fit one
  image together (headers of `dxl_servo.loom` and `dxl_master.loom`).
- `ibus_servo_rx` and `ibus_sensor` (FlySky i-BUS, the serial link of
  FlySky radio-control receivers, 2026-12-26) are 8N1 characters at
  115200 baud and sit beside `sbus_rx`, `crsf_rx` and the FrSky S.Port
  pair, the other RC links here. The servo port streams 32-byte frames
  (14 channel slots of 16 bits and a checksum, 0xFFFF minus the sum of
  the bytes before it); frames are found by the 500 us gap before them,
  and the slot table is published only for a good frame, so the host
  never reads half of one. The sensor port is one half-duplex wire on
  which the receiver polls sensors by address with 4-byte discover, type
  and value packets; `ibus_sensor` is two sensors that answer about
  100 us after the poll, with `OEP` turning the wire round. There is no
  formal standard: written from Betaflight, the IBusBM library and
  ArduPilot, file by file. IBusBM's captured servo frame and ArduPilot's
  four worked sensor packets are reproduced byte for byte. Unchecked:
  the 7 ms frame period, the 100 us answer delay (IBusBM's delay; no
  source gives a deadline) and the frame gap (Betaflight's 500 us,
  ArduPilot's 2 ms). A low stop bit stalls reception until the line is
  high again. The sensor answers the host's base address and the next
  one, not the next free address as a FlySky sensor does. The RTL ran
  the real rate with servo frames 0.6 ms apart; there is no servo
  transmitter. The two load and run together on threads 0 and 1
  (headers of `ibus_servo_rx.loom` and `ibus_sensor.loom`).
- `mavlink_node` and `mavlink_gcs` (MAVLink 2, the message protocol of
  PX4 and ArduPilot drones and their ground stations, 2026-12-28) are
  8N1 characters on a UART, like the other links here. New: a check
  that needs the message's definition. The CRC-16/MCRF4XX covers the
  frame and then a CRC_EXTRA byte that is never on the wire; the CRC
  unit, which shifts MSB first, is fed LSB first and its result turned
  round by `REV`, and CRC_EXTRA is folded in by eight `SHO` to pin index
  31, which no write reaches. The parser fills truncated payloads with
  zeros, follows the C library's drop rules and counts sequence gaps;
  the node uses it as its own receiver, so together the pair takes 500
  of the 512 words, and threads 0 and 3 must not run with it. The
  parser's longest path is proved with zero slack at its 49-clock tick.
  HEARTBEAT and ARM_DISARM only; no signing. The CRC_EXTRA values are
  computed from the XML and checked against the C headers; pymavlink was
  not installed, so the HEARTBEAT is checked against the model. The baud
  rates, 230400 and 57600, are common settings that no document fixes
  (headers of `mavlink_node.loom` and `mavlink_gcs.loom`).
- `dnp3_master` and `dnp3_outstation` (the DNP3 serial data link layer,
  the SCADA link of North American utilities, 2026-12-28) sit beside
  `modbus_client`, `modbus_server` and `df1_node`: 8N1 characters, a
  frame with a check, an answer or a retry. New: a CRC after the header
  and after every 16-byte block. The CRC unit, built for USB's CRC16, is
  loaded with DNP3's polynomial 0x3D65 and fed by `SHO` and `SHI`; a
  block followed by its own CRC leaves the catalogue's residue, so both
  programs check every CRC without keeping the received bytes. Link
  layer only: no transport or application layer. The CRC-16/DNP check
  value 0xEA82 and residue 0x66C5 of the RevEng catalogue are tested.
  IEEE 1815 could not be read, so the rules follow opendnp3, read by
  file and function with no line numbers, and Wireshark's `packet-dnp.c`
  agrees; opendnp3's published reset, user-data and ACK frames match
  byte for byte. Before a reset the outstation ignores CONFIRMED USER
  DATA rather than NACK it, as opendnp3 does. The outstation holds 20
  bytes of user data and the master 32; together they fill 499 of the
  512 words, with threads 1 and 3 stopped (headers of
  `dnp3_master.loom` and `dnp3_outstation.loom`).
- `ubx_host` and `ubx_gnss` (the u-blox UBX binary protocol of GNSS
  receivers, 2027-01-02) are the binary partner of `bridge_nmea_lcd`
  (F12), which reads the NMEA text that shares the receiver's port, and
  sit beside `mavlink_node` and `mavlink_gcs`: 8N1 frames with a sync and
  a check. New: binary frames picked out of a text stream (everything but
  0xB5 between frames is skipped), and a Fletcher checksum kept in
  firmware as two 16-bit sums, because the CRC unit computes CRCs only.
  A length over 255 is dropped by the program's choice. The host runs on
  threads 0 and 1, the stand-in for a receiver on threads 2 and 3; it
  sends one fixed epoch and answers three kinds of message. From u-blox
  document UBX-13003221 R28; pyubx2's CFG-MSG, ACK-ACK and a captured
  NAV-PVT match byte for byte. Together 506 of the 512 words (headers of
  `ubx_host.loom` and `ubx_gnss.loom`).
- `iec101_master` and `iec101_outstation` (the IEC 60870-5-101 link
  layer, FT 1.2, the serial telecontrol link of European grids,
  2027-01-02) read as a pair with `dnp3_master` and `dnp3_outstation`: a
  primary polls, a secondary answers, the FCB marks a repeat. New: 8E1
  characters, even parity by `PAR` and each character moved whole
  through SR by `SHI` and `SHO`; three frame kinds and an arithmetic
  checksum checked in one pass. Link layer only: the ASDU bytes are
  carried, not interpreted. The IEC parts were not read; the rules follow
  lib60870, read by file and function, and Wireshark's `packet-iec104.c`
  agrees; three of Beckhoff's TF6500 telegrams match byte for byte. To
  fit 510 of the 512 words, user data is cut to 8 bytes each way, the
  master has no retries (the host resends, and the FCB makes it a
  repeat), and the outstation has one queue, ACD and DFC 0 and no error
  reports (headers of `iec101_master.loom` and `iec101_outstation.loom`).
- `osdp_cp` and `osdp_pd` (OSDP on RS-485, 2027-01-02) are the successors
  of `wiegand_panel` and `wiegand_reader` (F6): the same card read in a
  packet with an address, a sequence number and a CRC. They are here, not
  in F6, because the line is 8N1 characters on a half-duplex bus, each
  program driving the transceiver's DE pin two idle characters after the
  last byte on the line. New: OSDP's CRC runs MSB first over bytes sent
  LSB first, so the CRC unit cannot follow the wire; the programs feed it
  from the packet buffer with `SHO` aimed at index 31, which is no pin.
  No secure channel. The SIA specification was not read; the figures
  follow LibOSDP 862e6b9, and its five test packets match byte for byte.
  Together 508 of the 512 words (headers of `osdp_cp.loom` and
  `osdp_pd.loom`).

## F2. Synchronous serial with a separate clock line

One side drives a clock; data is valid on its edges. The receiver never
recovers timing.

| Protocol | Programs | Added |
|---|---|---|
| SPI (design target) | `spi_master`, `spi_slave` | 2026-09-18, 09-19 |
| JTAG (design target) | `jtag_master` | 2026-09-22 |
| SWD (design target) | `swd_master` | 2026-09-22 |
| MDIO (IEEE 802.3 clauses 22, 45) | `mdio_manager`, `mdio_phy` | 2026-11-03 |
| I2S | `i2s_tx` | 2026-11-03 |
| PDM microphone | `pdm_rx` | 2026-11-03 |
| BiSS-C and SSI | `biss_master`, `biss_slave` | 2026-11-05 |
| HX711 | `hx711_host`, `hx711_device` | 2026-11-05 |
| Microwire (93C46) | `microwire_host`, `microwire_device` | 2026-11-07 |
| DS1302 three-wire | `ds1302_host`, `ds1302_device` | 2026-11-07 |
| SNES pad | `snes_host`, `snes_pad` | 2026-11-07 |
| EnDat 2.2 | `endat_master`, `endat_encoder` | 2026-11-07 |
| XY2-100 | `xy2_ctrl`, `xy2_rx` | 2026-11-07 |
| PlayStation controller link (five lines, an /ACK handshake per byte) | `psx_pad`, `psx_host` | 2026-12-19 |
| Sega Dreamcast Maple bus (two lines taking turns as clock and data) | `maple_host`, `maple_dev` | 2026-12-21 |
| SD memory card, SD bus mode (card identification on CMD) | `sd_host` | 2026-12-21 |
| Game Boy link port and the Game Boy Printer (packets on a clocked byte exchange) | `gbprinter_dev`, `gbprinter_host` | 2026-12-22 |
| Quad-SPI NOR flash (JEDEC ID, quad enable, Fast Read Quad Output) | `qspi_flash` | 2026-12-23 |
| AVR Tiny Programming Interface (TPI: UART-like frames on one data wire, clocked by the host) | `tpi_host`, `tpi_target` | 2026-12-24 |
| CCSDS telecommand CLTU (BCH(63,56) codewords on a bit-clocked line) | `cltu_tx`, `cltu_rx` | 2026-12-25 |
| SGPIO (SFF-8485), the drive-backplane LED bus: initiator and target | `sgpio_init`, `sgpio_target` | 2026-12-26 |
| Microchip PIC In-Circuit Serial Programming, low-voltage entry (6-bit commands and 16-clock data words on ICSPCLK and ICSPDAT), programmer and device | `icsp_prog`, `icsp_device` | 2026-12-28 |

- **First post-hardware:** `mdio_manager` and `mdio_phy` (2026-11-03).
- **Idiom it needed first:** a data line that changes direction inside
  one frame on an open-drain pin. `mdio_manager.loom` runs the bit engine
  in manual mode (`SHO`, `SHI`, built for SPI, UART and CAN) on an
  open-drain BIDIR pin (built for I2C), so a released line reads as 1
  through the preamble and the read turnaround (its header). `mdio_phy`
  keeps its 32 registers with `LD`/`ST`, the idiom of the design target
  `i2c_slave_eeprom.loom`, which it cites.
- **What later members reused:** the same register-file device pattern
  (`microwire_device`, `ds1302_device`, both citing `i2c_slave_eeprom`);
  the direction turnaround (`ds1302_host`, `endat_master`). `i2s_tx` met
  the late staged edge with short fractional ticks
  (`firmware/PORTING.md` section 5). `endat_master` cites `biss_master`;
  `ds1302_host` cites `spi_master`.
- `psx_pad` and `psx_host` (the PlayStation controller link,
  2026-12-19) look like SPI (bytes LSB first, the clock idle high, out on
  the fall and in on the rise) and use the bit engine's `SHI` as the
  sampler on both sides, as the SPI programs do. What SPI does not have
  is the handshake between bytes: the pad pulls an open-drain /ACK low
  (`OD_MASK`, built for I2C) after every byte but the last, the console
  waits for it with a timed `WAITP` and reads its absence as an empty
  port, and the frame's length comes from the pad's ID byte. The pad
  keeps no schedule: it follows the console's clock in one-tick waits,
  so it works up to about 700 kHz. Its nearest relative is the SNES pad
  (`snes_host`, `snes_pad`), a shift register with a latch and no answer
  from the console's side. Only the read command 42h is done, and the
  pad's /ACK delay has no source (headers of `psx_pad.loom` and
  `psx_host.loom`).
- `maple_host` and `maple_dev` (the Sega Dreamcast's Maple bus,
  2026-12-21) have no fixed clock line: SDCKA and SDCKB take turns, and
  a fall of either clocks the bit on the other. The receiver still never
  recovers timing, so the pair is here; its start and end patterns are
  the order in which the two lines change, as in F3, but both lines are
  driven push-pull while a side sends and only pulled up when released.
  One `IN` on a two-pin group (built for parallel buses) reads both
  lines in one sample and one `OUT` sets both at one edge; every clock
  fall sent is a staged `SETP ... D`, with every phase segment full so
  the falls land exactly 24 clocks apart (`.staged_late 5`). The data
  line is read 4 to 7 clocks after a clock fall, which meets the timing
  of Marcus Comstedt's pages but not the faster edges dreamcast.wiki
  reports from real hardware (unchecked), so a real Sega controller or
  Dreamcast may be misread. The two programs do not load together
  (headers of `maple_host.loom` and `maple_dev.loom`).
- `sd_host` (an SD memory card host in SD bus mode, 2026-12-21) drives
  the clock itself and reads the card's bit just before each rise, so
  the receiver never recovers timing. Like `mdio_manager` it turns one
  data line round inside an exchange: CMD is driven push-pull for the
  command and released (`OEP`) for the card's response, whose start bit
  the program hunts for inside a window of at most 64 clocks. The bit
  engine's CRC unit (built for CAN and USB) runs SD's CRC7 with the
  polynomial x^7 + x^3 + 1, so a right response leaves a remainder of
  0. It does card identification only, with the host running the
  sequence as an SD driver does: no block read on DAT0, and the RTL runs
  a scaled 1.89 MHz clock where identification asks 100 to 400 kHz (one
  model scenario runs at 391.8 kHz). The free specification's timing
  section is blank, so the response window comes from a Microchip data
  sheet (header of `sd_host.loom`).
- `gbprinter_dev` and `gbprinter_host` (the Game Boy Printer and the
  console's side of the link port, 2026-12-22) exchange one byte both
  ways per eight clocks, MSB first, on the console's 8192 Hz clock: the
  shape of SPI mode 3, sampled by the bit engine's shift register in
  manual mode and sent with `OUT` and `REV`, as the synchronous serial
  programs do. What makes it its own protocol is the packet on top: the
  printer finds 88h 33h in the byte stream, takes the length from the
  packet's header, checks a 16-bit sum and answers 81h and a status byte
  in two fixed slots, and drops a packet when the clock stops for 100 ms
  (timed waits). The printer never waits on its host, since the console
  is the master: a word with no room is dropped and flagged. The
  console stages every clock edge on its tick. Nintendo's manual was not
  read: the clock edges come from an open emulator; the gap between
  bytes, the per-byte time-out, the busy and print times and the
  compression are unchecked; the RTL ran a scaled clock with one-tile
  packets (headers of `gbprinter_dev.loom` and `gbprinter_host.loom`).
- `qspi_flash` (a quad-SPI NOR flash reader on the Tiny Tapeout QSPI
  Pmod, 2026-12-23) makes a mode-0 clock and sends the command and
  address one bit a clock, as `spi_master` does, then turns IO0, IO2 and
  IO3 round to inputs (`PIN_OE`) before eight dummy clocks and gathers
  four data lines a clock into bytes through one `IN` group: four data
  lines that change direction inside one transaction. It reads the
  JEDEC ID, writes the quad enable bit as a volatile write and reads
  with Fast Read Quad Output (6Bh), from the Winbond W25Q128JV data
  sheet. The quad clock is 1.42 MHz, about a hundred times below the
  flash's limit, because a data half period is one tick and the schedule
  is proved only down to 16 clocks; SCK's high phase after each byte is
  stretched from 16 to 80 clocks while the byte is stored. Which flash
  the Pmod carries was not checked (header of `qspi_flash.loom`).
- `tpi_host` and `tpi_target` (the AVR Tiny Programming Interface of the
  ATtiny4/5/9/10, 2026-12-24) are a bus the host clocks, as SWD is, but
  with frames like UART frames (a start bit, eight data bits, even
  parity, two stop bits) on one bidirectional data wire, as UPDI's are.
  New against the shipped programmers is the guard time: the host must
  clock out 128 + 2 idle bits after reset (down to 2 with TPIPCR) before
  each answer, watching for the target's start bit as it goes. The host
  lands every TPICLK edge with the deadline-latched write, 891 kHz at
  45.45 MHz against the data sheet's 2 MHz maximum, and turns TPIDATA
  round with `OEP`; the target follows TPICLK's levels with `WAITP` on
  an open-drain pin. Written from Microchip DS40002060A chapter 15 and
  Table 17-9; the SKEY byte order and SSTPR's low byte come from avrdude
  and are unchecked in the data sheet. The target follows TPICLK only to
  about 260 kHz, its answer can come 220 ns after the falling edge
  against the data sheet's 200 ns, it has no collision detection, and at
  199 words it runs alone (headers of `tpi_host.loom` and
  `tpi_target.loom`).
- `cltu_tx` and `cltu_rx` (the CCSDS telecommand CLTU, 2026-12-25) run
  on a data line and a bit clock the sender drives, so the receiver
  keeps no time and waits on levels, like `spi_slave`. That line,
  synchronous NRZ-L, is the program's choice: CCSDS 231.0-B-4 leaves the
  physical layer to CCSDS 401, which was not read. New: an
  error-correcting code, BCH(63,56), whose parity octet and syndrome come
  from the CRC unit (built for USB, CAN and CRC-8); one error a codeword
  corrected by a table and two detected by the syndrome's parity
  (`PAR`); a pseudo-randomizer; and a start-sequence search that allows
  one bit error. The model reproduces the Yamcs test vectors, and the
  sender's pin carries Yamcs's CLTU octet for octet. The tail's drawing
  in 231.0 (72 bits) disagrees with its text and note (64 bits); the
  programs follow the text. Only single-error-correcting mode is in the
  firmware, and the sender holds one frame of at most 256 octets
  (headers of `cltu_tx.loom` and `cltu_rx.loom`).
- `sgpio_init` and `sgpio_target` (SGPIO, SFF-8485, the four-wire bus on
  which a SAS/SATA controller drives a drive backplane's activity, locate
  and error LEDs and reads bits such as drive presence back, 2026-12-26)
  are a clocked shift register, like the SPI programs and the SNES pad
  pair: SClock from the initiator, SDataOut and SDataIn three bits a
  drive, SLoad marking a stream's last bit and then carrying the vendor
  bits L0..L3. The lines change on the SClock rise and are latched on the
  fall (7.2, Table 5 note b; the work order had the edges the other way
  round, and the document was followed). The initiator points the OUT
  group (built to set a parallel bus in one write) at three open-drain
  pins (`OD_MASK`, built for I2C), so SClock rises in the same write
  that changes SLoad and SDataOut, at 99.7 kHz with every Table 5
  minimum met. New: the target finds a stream's start as 7.3 says (five
  or more SLoad zeros, then a one), and the initiator makes the LED
  patterns itself: two blink generators and the activity stretch on a
  1/64 s time base. Written from SFF-8485 Rev 0.7, with intel/ledmon's
  `smp.c` as a cross-check; SFF-8489 was not read. Table 16's blink rate
  is read as the period, as ledmon does; Table 27's 100b is taken as
  enable and 101b as off. MAXIMUM ACTIVITY ON, FORCE and STRETCH
  ACTIVITY OFF and the general-purpose mode of 8.3 are not implemented;
  the target keeps streams up to 48 bits and has LED pins for drives 0
  and 1 only; an answer that finds OUTQ full is dropped; `sgpio_init`
  spills into thread 1's quarter, so threads 1 and 2 must not run with
  the pair (headers of `sgpio_init.loom` and `sgpio_target.loom`).
- `icsp_prog` and `icsp_device` (Microchip PIC In-Circuit Serial
  Programming with low-voltage entry, for the PIC12(L)F1501/PIC16(L)F150X,
  2026-12-28) are a bus the programmer clocks, like `tpi_host` and
  `tpi_target`: ICSPCLK from the programmer, ICSPDAT turned round for a
  Read Data payload, MCLR held low. New: entry by a 32-bit key, "MCHP",
  sent LSb first with a 33rd clock, then 6-bit commands and 16-clock data
  words. The programmer lands every ICSPCLK edge with the
  deadline-latched write at 891 kHz and turns ICSPDAT round with `OEP`;
  the device follows ICSPCLK's levels with `WAITP`. Written from
  Microchip DS41573C, with the open a-p-prog programmer as a cross-check.
  The document overruled the work order four times: the key goes LSb
  first, entry takes 33 clocks, this family has no Load PC Address
  command, and TENTH is 250 us. A finding about the chip: as a device,
  Loom changes a Read Data bit 220 ns after the clock's rise, against a
  TCO of 80 ns, so a programmer must sample later. The device keeps up
  to 758 kHz and has 8 words of program memory, cut to fit 128 words
  (headers of `icsp_prog.loom` and `icsp_device.loom`).

## F3. Open-drain two-wire clocked bus

Clock and data are both open drain with pull-ups; either side can hold a
line low, and the bus states (start, stop, acknowledge, handshake) are the
order in which the two lines change.

| Protocol | Programs | Added |
|---|---|---|
| I2C (design target) | `i2c_master`, `i2c_slave_eeprom` | 2026-09-18, 09-24 |
| PS/2 (design target) | `ps2_host`, `ps2_device` | 2026-09-22, 12-17 |
| TM1637 | `tm1637_controller`, `tm1637_device` | 2026-11-05 |
| Commodore serial bus | `cbm_iec_host`, `cbm_iec_device` | 2026-11-07 |
| MIPI I3C Basic, SDR | `i3c_controller`, `i3c_target` | 2026-11-08 |
| Amiga keyboard link | `amiga_kbd`, `amiga_host` | 2026-12-17 |
| IBM PC/XT keyboard link | `xt_kbd`, `xt_host` | 2026-12-18 |
| TI graphing-calculator link (two lines, no clock) | `tilink_node` | 2026-12-18 |
| Macintosh M0110 keyboard link (Mac 128K, 512K and Plus; not ADB) | `m0110_kbd`, `m0110_host` | 2026-12-19 |
| SMBus 3.1 (PEC, clock-low timeout, ARP) | `smbus_device`, `smbus_host` | 2026-12-25 |

- **First post-hardware:** `tm1637_controller` and `tm1637_device`
  (2026-11-05).
- **Idiom it needed first:** an I2C-shaped bus that is not I2C (no
  address, bytes LSB first; datasheet V2.4 p.3, quoted in the header of
  `tm1637_controller.loom`), so `i2c_master.loom` could not be reused as
  it is; and two programs started together that both set bits in the one
  shared `OD_MASK`. `tm1637_controller` sets its bits, reads them back three
  slots later and sets them again if lost, the rule `dht22_host` (F4)
  brought in the batch before it (`firmware/PORTING.md` section 4, BUGS 14).
- **What later members reused:** `cbm_iec_host` cites
  `tm1637_controller` for the same `OD_MASK` read-back. `i3c_controller`
  and `i3c_target` (2026-11-08) go the other way: they leave the shared
  `OD_MASK` alone and switch SDA between open drain and push-pull inside a
  frame with per-pin `OEP` and `SETP`, a new idiom (header of
  `i3c_controller.loom`). `ps2_device` (2026-12-17) is the other end of
  the design-target PS/2 row: `ps2_host` only listens, and the device
  makes the clock, checks for the host's inhibit before each falling
  edge and clocks in the host's commands. It sets its two `OD_MASK` bits
  by a read-modify-write so another thread's bits survive (header of
  `ps2_device.loom`). It adds a program to the row, not a protocol.
  `amiga_kbd` and `amiga_host` (2026-12-17) are the nearest thing to
  PS/2 by job, a keyboard's link to its computer, and set their
  `OD_MASK` bits the same read-modify-write way. The line discipline
  differs: the keyboard owns the clock and sends only, each bit three
  phases of about 20 us, and the computer answers each byte with a
  handshake pulse on the data line; a missed handshake is put right by
  a resync on a 143 ms time-out (headers of `amiga_kbd.loom` and
  `amiga_host.loom`). `xt_kbd` and `xt_host` (2026-12-18), the IBM
  PC/XT keyboard link, are the same job again and set their `OD_MASK`
  bits the same way. The keyboard owns the clock and sends only, as on
  the Amiga, but each frame is two start bits (a 0, then a 1) and eight
  data bits with no parity, no stop bit and no handshake; the computer
  stops the keyboard by holding DATA low and asks for a reset by holding
  CLK low for 20 ms, where PS/2 inhibits with CLK and resets with a
  command byte. Apple Desktop Bus (`adb_host`, `adb_device`, F4) is the
  other keyboard link here, on one wire (headers of `xt_kbd.loom` and
  `xt_host.loom`).
- `tilink_node` (the TI graphing-calculator link, 2026-12-18) is here
  because its bus states are, as for I2C, the order in which two
  open-drain lines change, but it has no clock line and no bit time at
  all: the sender pulls one line (red for a 0, white for a 1), the
  receiver acknowledges on the other, and each step waits for the other
  end, bounded only by a time-out. It reads both lines with one `IN` on
  the pin group (built for parallel buses), so it tells a 0 from a 1 and
  both low (an abort) at the same edge, and it has no deadline pair. Its
  nearest relatives are the Commodore serial bus (`cbm_iec_host`,
  `cbm_iec_device`), handshaked on open-drain lines but with a clock and
  timed phases, and Centronics (`centronics_host`, `centronics_printer`,
  F9), a strobe and acknowledge handshake. A calculator's own time-outs
  are unchecked (header of `tilink_node.loom`).
- `m0110_kbd` and `m0110_host` (the keyboard link of the original
  Macintosh, 2026-12-19) are the keyboard-to-computer job a fourth time,
  with `OD_MASK` set by read-modify-write as in `ps2_device`. The
  keyboard always drives the clock, as on the Amiga and the PC/XT, but
  the link is two-way and the Mac starts every exchange: it pulls DATA
  low to ask for the clock, the keyboard clocks a one-byte command in
  (400 us cycles), the Mac releases DATA, and the keyboard clocks a
  one-byte reply out (330 us cycles), most significant bit first both
  ways. The Inquiry command makes the keyboard wait up to a quarter
  second for a key, a `WAITB` with a deadline time-out. On the Mac side
  every bit is a firmware wait for an edge, since Loom has no slave
  shift mode. No Apple document was read first-hand: the timings come
  from Apple's 128K/512K Technical Information as quoted on the TMK
  wiki, and the command codes from TMK's `m0110.h`, all unchecked
  against Apple (headers of `m0110_kbd.loom` and `m0110_host.loom`).
  Apple Desktop Bus (`adb_host`, `adb_device`, F4) replaced this link.
- `smbus_device` and `smbus_host` (SMBus 3.1, 2026-12-25) are the I2C
  bus of `i2c_master` and `i2c_slave_eeprom` with SMBus's protocol layer
  on top. The CRC unit's `smbus8` preset was put in the hardware for
  SMBus PEC, so the CRC part was anticipated: every bit on SDA enters the
  CRC as it is sent or read. New in firmware: the command protocols, the
  PEC appended and checked on every transaction (a bad PEC NACKed), the
  25 to 35 ms clock-low timeout, and the Address Resolution Protocol
  with bit-by-bit arbitration on the UDID, in which two Loom devices on
  threads 0 and 2, one copy of the code on two SDA pins through the
  per-thread pin groups, arbitrate against each other. That arbitration
  would also fit F11; the bus is I2C, so it is here. Written from the
  SMBus specification 3.1 (2018). The device answers 51 clocks after an
  SCL fall against 54 at the 400 kHz class, and the specification gives
  no data-valid time; device and host cannot be loaded together; the
  host's ARP loop runs on the PC, and the host has no clock-low timeout
  (headers of `smbus_device.loom` and `smbus_host.loom`).

## F4. Single-wire open-drain time slots

One wire carries both directions. The master starts every bit slot by
pulling the line low, and a bit is a low time or a sample point inside the
slot; the other side answers by holding the line low.

| Protocol | Programs | Added |
|---|---|---|
| 1-Wire | `onewire_master`, `onewire_device` | 2026-10-25 |
| DHT22 (AM2302) | `dht22_host`, `dht22_sensor` | 2026-11-05 |
| Apple Desktop Bus | `adb_host`, `adb_device` | 2026-11-07 |
| TI HDQ | `hdq_host`, `hdq_gauge` | 2026-11-07 |
| Joybus (N64 / GameCube) | `joybus_host`, `joybus_device` | 2026-11-07 |
| ST SWIM | `swim_host`, `swim_target` | 2026-11-07 |
| Sony LANC | `lanc_cam`, `lanc_ctrl` | 2026-11-07 |
| Freescale/NXP HCS08 background debug (BDM/BDC on BKGD), host and target | `bdm_host`, `bdm_target` | 2026-12-28 |

- **First post-hardware:** `onewire_master` and `onewire_device`
  (2026-10-25). No design target is in this family.
- **Idiom it needed first:** exact low times on a shared wire. The master
  drives an open-drain BIDIR pin (built for I2C) and places every edge with
  the deadline-latched write `SETP ... D` (built for WS2812), so each low
  time is exact to 20 ns; the bit engine's `SHI` and the CRC unit (built for
  CAN and USB) take the bits and the CRC-8 (header of
  `onewire_master.loom`). The family's second idiom came with `dht22_host`
  (2026-11-05): `OD_MASK` set first and read back, because `CSRR`, `ORI`,
  `CSRW` is not atomic across threads (`firmware/PORTING.md` section 4,
  BUGS 14).
- **What later members reused:** the deadline-latched slot edges
  (`adb_*`, `hdq_*`, `joybus_*`, `swim_*`, `lanc_cam`, each citing
  `ws2812`); the `OD_MASK` read-back of `dht22_host` (`adb_host`,
  `hdq_host`, `joybus_host`, and `cec_*` and `unio_master` in other
  families); the word spill into the next thread (`joybus_host` cites
  `onewire_master`). LANC carries UART-like bytes, but the camera and the
  controller take turns on one open-collector wire inside a frame the
  camera times, which is why it is here and not in F1.
- `bdm_host` and `bdm_target` (the single-wire background debug of
  Freescale, now NXP, HCS08 microcontrollers, 2026-12-28) sit beside
  `swim_host` and `swim_target`, ST's single-wire debug link: one
  open-drain wire, BKGD, every bit started by the host's fall, and the
  target answering by holding the line low. New: the bit is counted in
  the target's own clock. The host asks for a SYNC pulse 128 target
  cycles long, measures it and writes its fractional tick at run time so
  that one tick is one target cycle. Written from the MC9S08GB/GT data
  sheet Rev. 2.3, chapter 15; the ACK handshake comes from NXP's S12BDM
  V4 block guide, because the HCS08 reference manual could not be
  fetched, and two bit-hold figures are read only from Figure 15-2's
  drawing. The target keeps up only to a 5 MHz BDC clock and misses
  bits at 6 and 8 MHz; it releases its 0s 11 to 13 cycles after the
  host's fall. The host's 0 bits are 17 cycles, not 16, because of the
  deadline checker. No speedup pulses. The target serves seven commands;
  the others alias to one of them (headers of `bdm_host.loom` and
  `bdm_target.loom`).

## F5. Self-clocking line codes: Manchester, biphase, NRZI

The bit timing is carried in the data: a transition in every bit
(Manchester, biphase) or on every 0 with stuffing to bound the runs
(NRZI), or a code with memory that bounds the gap between transitions
(MFM, and the FM0 and Miller codes of EPC Gen2). The receiver re-phases
on transitions.

| Protocol | Programs | Added |
|---|---|---|
| Manchester, IEEE 802.3 sense (design target) | `manchester_loopback` | 2026-09-24 |
| USB low speed (design target) | `usb_ls_device` | 2026-09-24 |
| HDLC (ISO/IEC 13239) | `hdlc_loopback` | 2026-10-27 |
| DALI (IEC 62386) | `dali_controller`, `dali_gear` | 2026-11-03 |
| RC-5 and RC-6 infrared | `ir_rc_tx`, `ir_rc_rx` | 2026-11-03 |
| MIL-STD-1553B | `mil1553_bc`, `mil1553_rt` | 2026-11-05 |
| PSI5 | `psi5_sensor`, `psi5_ecu` | 2026-11-07 |
| EM4100 RFID | `em4100_tag`, `em4100_reader` | 2026-11-07 |
| SMPTE LTC | `ltc_gen`, `ltc_rx` | 2026-11-07 |
| Magnetic stripe F2F (ISO/IEC 7811) | `magstripe_emu`, `magstripe_reader` | 2026-11-07 |
| IEC 61158-2 MBP | `mbp_tx`, `mbp_rx` | 2026-11-07 |
| UNI/O | `unio_master`, `unio_device` | 2026-11-07 |
| S/PDIF (IEC 60958), 32 kHz | `spdif_tx`, `spdif_rx` | 2026-11-08, 12-16 |
| MFM floppy (IBM System/34 double density) | `mfm_write`, `mfm_read` | 2026-11-25 |
| EPC Gen2 UHF RFID (ISO/IEC 18000-63), at baseband | `gen2_tag`, `gen2_reader` | 2026-11-25 |
| RDS/RBDS (NRSC-4-A, ITU-R BS.643-3), at baseband | `rds_enc`, `rds_dec` | 2026-11-26 |
| OpenTherm (Manchester at 1000 bit/s) | `opentherm_master`, `opentherm_slave` | 2026-12-18 |
| AS-Interface (Manchester-II at 166.7 kbit/s, at a modem's logic side) | `asi_master`, `asi_slave` | 2026-12-19 |
| Somfy RTS (Manchester with syncs, at baseband) | `somfy_tx`, `somfy_rx` | 2026-12-19 |
| Oregon Scientific v2.1 (Manchester with every bit doubled, at baseband) | `oregon_tx`, `oregon_rx` | 2026-12-19 |
| HP-IL, the Hewlett-Packard Interface Loop (pulse pairs, at the line interface's logic side) | `hpil_device` | 2026-12-19 |
| Apple II Disk II, DOS 3.3 track format (6-and-2 group code) | `disk2_write`, `disk2_read` | 2026-12-21 |
| ARINC 717 flight data recorder link (Harvard bi-phase) | `a717_tx`, `a717_rx` | 2026-12-21 |
| FDX-B animal identification (ISO 11784/11785, differential biphase, at baseband) | `fdxb_tag`, `fdxb_reader` | 2026-12-22 |
| IPv4 ping over 10BASE-T (ARP and ICMP echo; Manchester and CRC-32 in the Ethernet blocks) | `eth_ping` | 2026-12-22 |
| Wake-on-LAN listener over 10BASE-T (AMD Magic Packet; Manchester and CRC-32 in the Ethernet receiver) | `eth_wol` | 2026-12-28 |
| USB Power Delivery sink on CC (BMC at 300 kbit/s, 4b5b, CRC-32, GoodCRC) | `usbpd_sink` | 2026-12-23 |
| Qi wireless-power packets (differential bi-phase at 2 kbit/s), at baseband | `qi_rx_tx`, `qi_decode` | 2026-12-24 |
| Wireless M-Bus mode T1 (3-out-of-6 chips at 100 kchip/s), at baseband | `wmbus_t_tx`, `wmbus_t_rx` | 2026-12-24 |
| T5577 (ATA5577C) rewritable 125 kHz RFID tag (downlink by field gaps, Manchester answer), at baseband | `t5577_writer`, `t5577_tag` | 2026-12-24 |
| Arm ITM trace on SWO (Manchester or NRZ; the probe takes Manchester) | `itm_swo_tx`, `itm_swo_rx` | 2026-12-25 |
| AIS, the ship Automatic Identification System (HDLC with NRZI at 9,600 bit/s in TDMA slots), at baseband | `ais_tx`, `ais_rx` | 2026-12-25 |
| Toyota tyre-pressure sensor (Pacific Industrial PMV-C210; differential Manchester at 10 kbit/s with a CRC-8), at baseband | `tpms_tx`, `tpms_rx` | 2026-12-26 |
| COSPAS-SARSAT 406 MHz distress beacon, first generation (biphase-L at 400 bps with two BCH codes), at baseband | `sarsat_tx`, `sarsat_rx` | 2026-12-28 |
| DisplayPort AUX channel (Manchester-II at about 1 Mbit/s, native AUX reads and writes), source and sink | `dpaux_source`, `dpaux_sink` | 2026-12-28 |
| EnOcean ERP1 radio telegrams (125 kbit/s ASK, an 8/12 code with complement bits), switch and receiver, at baseband | `enocean_tx`, `enocean_rx` | 2026-12-28 |
| 9600 baud packet radio, G3RUH style (AX.25 HDLC on NRZI, scrambled by 1 + x^12 + x^17), at baseband | `g3ruh_tx`, `g3ruh_rx` | 2026-12-28 |

- **First post-hardware:** `hdlc_loopback` (2026-10-27).
- **Idiom it needed first:** a stuffing rule the hardware does not know.
  The bit engine's NRZI coder (built for USB) and CRC unit (FCS-16) are
  reused as they are, and the zero-bit insertion and deletion (a 0 after
  five 1s, where USB's stuffer inserts after six) are firmware (header of
  `hdlc_loopback.loom`).
- **What later members reused:** the Manchester coder of the design
  target (`ENC = 2`, D-026) at rates far from its 2 Mbit/s: DALI at 1200
  bit/s, and MIL-STD-1553B inverted with `INV` and driven out through the
  `DIFF` output built for USB (headers of `dali_controller.loom` and
  `mil1553_bc.loom`). DALI brought the second idiom: decoding by time
  stamps instead of `SHI`, because a DALI half-bit may run 333 to 500 us
  inside one frame and `SHI` samples on a fixed grid. RC-5/RC-6 reuse the
  carrier of `ir_nec_tx` (F6). Biphase-mark codes with no hardware coder at
  all (LTC, F2F) are firmware throughout; `em4100_tag` counts the reader's
  field cycles with `WAITP` and `DJNZ`, the edge-counting idea it cites
  from `quad_decoder` (F10). `ax25_tx` (F7) reuses `hdlc_loopback`'s
  transmitter whole.
- **MFM brought a third idiom.** It is a run-length-limited code with
  memory (the time between transitions is bounded by the coding rule):
  the writer encodes each data bit from the one before it (the clock cell
  is 1 only between two 0s) and writes a sync mark that breaks the code
  on purpose, A1 with one clock missing, by sending a raw cell word
  instead of a byte. The reader is a software data separator: it
  classifies each flux interval as 2, 3 or 4 cells against a window,
  rebuilds the bits from the interval and which copy of its loop it is in
  (the phase of the next cell), and finds byte alignment by hunting for
  the cell pattern only the missing clock makes. The bit engine's NRZI and
  Manchester coders do not help here; its CRC unit does (headers of
  `mfm_write.loom` and `mfm_read.loom`).
- **EPC Gen2 brought a fourth idiom: the tag calibrates itself from the
  command.** It measures the reader's reference symbols (RTcal, TRcal)
  with `NOW` stamps, sets its decision pivot at RTcal / 2 and writes its
  own tick divider from TRcal, so its reply rate (the backscatter link
  frequency, BLF) is whatever the reader asked for that round. Its two
  reply codes with memory, FM0 and Miller-M (a data bit sent as M cycles
  of a subcarrier, its phase changed by the data), come out of one
  rule: a pattern of toggle-or-hold per half cycle whose first toggle the
  data clears, played on deadline-latched edges. The reader's commands
  are PIE (pulse interval encoding, a symbol is the time between two
  rising edges), F6's discipline; the pair is placed here because the
  reply codes needed the new work (headers of `gen2_tag.loom` and
  `gen2_reader.loom`).
- **RDS brought a fifth idiom: block sync by syndrome, with no sync
  word.** `rds_dec` keeps the remainder mod g(x) of the last 26 bits at
  every bit (shift in the new bit, take out the one 26 back) and takes a
  position as a block start when the remainder equals an offset word (A,
  B, C, C', D) and the next offset in sequence follows 26 bits later. It
  also corrects a burst of span 5 or less by error trapping: the syndrome
  is multiplied by x^-1 mod g one step a bit until it fits in 5 bits,
  which is the error and its position. The syndrome is a shift-and-XOR on
  a register, not the bit engine: an RDS bit is the XOR of two half-symbol
  levels, not a pin level. The encoder does use the CRC unit for each
  block's check word. The line code is biphase, so the pair is here; RDS
  rides a 57 kHz subcarrier on the air, F7's kind of signal, but that
  carrier is off chip (headers of `rds_enc.loom` and `rds_dec.loom`).
- `opentherm_master` and `opentherm_slave` (OpenTherm, the thermostat
  to boiler link, 2026-12-18) take DALI's two idioms at 1000 bit/s: the
  Manchester encoder of slice A with `INV` sends every frame, and the
  receiver times each interval between edges with `NOW` and classes it
  as one half-bit, two or a violation instead of using `SHI`. The new
  work is above the bits: even parity with `PAR`, the 100 ms gap before
  a request, the 800 ms answer window, the slave's 20 ms minimum before
  it answers and its 750 ms limit on the host. The OpenTherm v2.2
  specification is for members only and was not read, so its figures
  are unchecked (headers of `opentherm_master.loom` and
  `opentherm_slave.loom`).
- `asi_master` and `asi_slave` (AS-Interface, the actuator-sensor bus,
  2026-12-19) take `manchester_loopback`'s idioms: the slice-A
  Manchester encoder and decoder, with `INV` for the modem's pin
  polarity, send a whole request from one load of the shift register
  and read each bit from two samples, and a `TICK_INT` write
  hard-synchronises the receiver on a telegram's first edge. The new
  work is the frame and its pauses: even parity with `PAR`, the answer
  window of up to 10 bit times, the length check (a quiet bit time after
  the end bit), the slave's answer 3 bit times after the request and the
  master's next request in the slave pause. The standard was not read;
  the master pause of 3 to 10 bit times and the fields' order on the
  wire are unchecked (headers of `asi_master.loom` and `asi_slave.loom`).
- `somfy_tx` and `somfy_rx` (Somfy RTS, the radio link of Somfy's
  blind and awning remotes, at baseband, 2026-12-19) send 56 Manchester
  bits after a wake-up pulse and sync pulses, but do not use the
  Manchester coder: it has no syncs and its fixed-rate decoder would
  drift over 56 bits from a remote 6 % off nominal. The sender places
  every edge with the deadline-latched write on a tick of 1/8
  half-symbol, as the IR transmitters do; the receiver times each
  mid-bit edge with `WAITE ... T` and re-times its next window from it,
  as the edge-timing decoders of DALI and OpenTherm do, so the error
  does not add up. The new work is the frame: a 4-bit checksum and the
  XOR chain that obfuscates each byte with the one before. Somfy
  publishes no specification; the 604 us and 640 us half-symbols of
  different sources disagree (the sender sends 604, the receiver takes
  both), and the receiver has no glitch filter (headers of
  `somfy_tx.loom` and `somfy_rx.loom`).
- `oregon_tx` and `oregon_rx` (Oregon Scientific v2.1, the radio link
  of Oregon Scientific weather sensors, at baseband, 2026-12-19) are
  Somfy's method again: the sender places every edge with the
  deadline-latched write on a tick of 1/8 half, and the receiver
  re-times each window on the mid-bit edge with `WAITE ... T`. The
  Manchester coder is not used: it sends one Manchester bit per data
  bit, and v2.1 sends every data bit twice, inverted first. What is new
  is the receiver's hunt: the preamble has no sync pulse, so it shifts
  Manchester bits into a register until the end of the preamble and the
  sync nibble appear, and it checks that each data bit came as an
  inverted and a true copy. A real sensor ends every pulse about 93 us
  early; re-timing on each mid-bit edge takes that. Oregon Scientific
  publishes no specification; the sources disagree on the gap between
  the two copies of a message and on a wake-up pulse (the sender follows
  a real sensor's capture), and the receiver has no glitch filter and
  takes one message length (headers of `oregon_tx.loom` and
  `oregon_rx.loom`).
- `tpms_tx` and `tpms_rx` (the Toyota tyre-pressure sensor made by
  Pacific Industrial, PMV-C210, at baseband, 2026-12-26) sit beside the
  Oregon Scientific pair, another sensor radio link at the data pin of
  a radio module: a 72-bit frame (a 32-bit id, pressure, temperature,
  state bits, the pressure again inverted and a CRC-8 with polynomial
  0x07 and initial value 0x80) in differential Manchester at 10 kbit/s
  after a 14-half preamble. New: differential Manchester. The bit
  engine's Manchester encoder and decoder set each half from the bit
  alone, but in differential Manchester the bit is in where the edges
  are and the levels follow the whole history, so the engine cannot do
  it. `tpms_tx` lands every edge with the deadline-latched write and
  keeps the line level in no register: its bit loop exists in two
  copies, one per level, and a 1 moves it to the other. `tpms_rx` times
  edges with an any-edge wait with a timeout and `NOW`. There is no
  maker document: the format was reverse-engineered by the rtl_433
  authors (`tpms_toyota.c`, issue 706). Two recordings from
  rtl_433_tests are reproduced bit for bit (they are not copied into the
  repository). The CRC is not a named catalogue CRC. The sources
  disagree on the half-bit (52 us, 50 us, and 49.5 to 51 us measured in
  the recordings); the sender uses 50 us and the receiver takes about
  44 to 56 us. The decoder's header speaks of three trailer bits, the
  recordings show one, and one is sent. The enable lead of one half
  before the first half is the program's choice. The receiver has no
  glitch filter (headers of `tpms_tx.loom` and `tpms_rx.loom`).
- `sarsat_tx` and `sarsat_rx` (the first-generation COSPAS-SARSAT
  406 MHz distress beacon of EPIRBs, ELTs and PLBs, at baseband, written
  2026-12-27 and added 2026-12-28) sit beside the other biphase codes:
  160 ms of carrier, then 112 or 144 bits biphase-L at 400 bps. The bit
  engine's Manchester encoder (built for the Manchester loopback) makes
  biphase-L with INV set, since IEEE 802.3 Manchester inverted is
  biphase-L. New: two BCH codes in one message. BCH(38,26) fits the CRC
  unit as a 12-bit divider; BCH(82,61) needs a 21-bit division, too wide
  for the 16-bit unit, so it is firmware in two registers. The burst
  repeats after a randomised period from a 16-bit LFSR, nearly uniform
  (every 32nd value is skipped, because a rejection loop cannot be
  bounded by the deadline checker). The receiver does not use the
  engine's Manchester decoder: it re-times every bit on its own mid-bit
  edge, because a beacon may be 1 percent off 400 bps, more than a bit
  over a burst; it reports BCH errors and does not correct them. Written
  from C/S T.001 Issue 4 Rev. 7, a free document, whose two Annex B
  worked BCH examples the model reproduces bit for bit. Three pins
  (DATA, MOD, KEY); no second-generation beacons, ELT(DT) schedules or
  121.5 MHz homing; the phase shaping belongs to the modulator (headers
  of `sarsat_tx.loom` and `sarsat_rx.loom`).
- `dpaux_source` and `dpaux_sink` (the DisplayPort AUX channel, written
  2026-12-27 and 2026-12-28, added 2026-12-28) sit beside
  `manchester_loopback` and MIL-STD-1553B: Manchester-II at about
  1 Mbit/s, opened by a sync and closed by a STOP that break the
  Manchester rule. The bit engine's encoder sends every data bit with
  INV (AUX's 0 is low then high) and the violations are written with
  `SETP` between engine bits. New: a receiver that measures the other
  end's rate. A reply may come at any UI from 0.4 to 0.6 us, so the
  receiver times 8 bit periods of the preamble at a tick of one clock,
  sets the tick to UI/16 at run time and times every bit from its own
  middle edge; on the model it reads 0.36 to 0.75 us a UI. A finding
  about the chip: an exact 0.5 us UI would need a fractional tick whose
  edges vary by up to 66 ns, against the 24 ns DisplayPort allows, so
  the UI is fixed at 24 clocks, 0.528 us, with no variation. Written
  from VESA DisplayPort 1.1a sections 2.4 and 3.4, checked against
  Linux's `drm_dp.h` and the hamsternz DisplayPort_Verilog AUX module.
  Reads of DPCD addresses the sink does not hold are answered ACK with
  zeros, as 2.4.1.2 says. No I2C-over-AUX, so no EDID, and no link
  training; threads 1 and 3 must not run with the pair (headers of
  `dpaux_source.loom` and `dpaux_sink.loom`).
- `enocean_tx` and `enocean_rx` (EnOcean ERP1, the radio telegrams of
  batteryless wall switches, at baseband, 2026-12-28) are a group code,
  like `wmbus_t_tx` and `wmbus_t_rx`: every byte becomes 12 bits, with a
  complement bit after each of the first two groups of three data bits
  and a sync pair at the end, which bounds the runs on the line, at
  125 kbit/s, sent inverted. A finding from the coding table: the
  preamble and start of frame are exactly the code of the byte 0xB6
  followed by another byte, so one loop sends the whole frame and the
  receiver hunts for those 12 bits. Every edge of the switch is a
  deadline-latched write on a fractional 8.000 us tick; the HASH is the
  sum or a CRC-8 on the CRC unit, fed by `SHO` to pin index 31; up to
  three subtelegrams go out in slots drawn by an LFSR, and the receiver
  re-anchors on every edge, checks the three complement bits of a byte
  at once and drops repeats. Written from ERP1 V1.2 and EEP 2.6.7, the
  CRC-8 checked against ESP3's published values and a 4BS frame read
  back by rtl_433's decoder. No published ERP1 capture exists, so the
  bit-for-bit checks are against the coding table. No SOF variant 1, no
  PTM 21x 6-byte frame and no listen before talk (headers of
  `enocean_tx.loom` and `enocean_rx.loom`).
- `hpil_device` (HP-IL, the Hewlett-Packard Interface Loop, 2026-12-19)
  is one device in the loop. Each bit carries its own timing: a 1 is a
  positive pulse then a negative one, a 0 the reverse, about 1 us each,
  and a frame of 11 bits starts with a sync bit of four pulses. The
  program reads the two polarities as two input lines and sends them on
  two output lines; that pin model is an inference from HP's chip
  manual, not a stated fact. It is placed here because the bit is a
  polarity order, as in Manchester; ARINC 429 (F6) is the other line
  with two pins of opposite polarity. No coder of the bit engine is
  used. The receiver looks at both inputs with `JP` on a pin (built for
  polling), times each pulse's end with `WAITP` and its timeout (built
  for I2C clock stretching), ignores one ringing pulse after a bit as
  HP's specification asks, and frames by the sync bit, not by a quiet
  gap. The sender sets both outputs at one edge through the OUT pin
  group (built for the HD44780's parallel bus) on deadline-latched
  ticks. The device passes every frame on round the loop and answers
  AUTO ADDRESS. It is deaf while it retransmits, and it retransmits
  4.9 to 5.8 us after a frame's last pulse, where HP's specification
  asks for data, identify and command frames to go on at once (header
  of `hpil_device.loom`).
- `disk2_write` and `disk2_read` (the Apple II Disk II track format as
  DOS 3.3 writes it, 2026-12-21) are MFM's idiom without the clock
  cells: a 1 is a transition in its 4 us cell and a 0 is none, and the
  6-and-2 group code keeps every disk byte's top bit set with never
  more than two 0s in a row, so the reader keeps in step from the
  transitions alone. The writer places every transition with a staged
  write (worst slack 73 clocks at the 181-clock cell, `--staged-edges`
  clean); the reader stamps transitions with `WAITP` and `NOW` as
  `mfm_read` does, classifies each interval as 1, 2 or 3 cells against
  a fixed window, and frames a byte by its first 1, as the drive's
  latch does, not by a sync mark. The 6-and-2 table, 4-and-4, the
  self-sync bytes and both checksums are firmware. The two do not load
  together; the drive's line conventions are unchecked, and no disk
  image was used as a check (headers of `disk2_write.loom` and
  `disk2_read.loom`).
- `a717_tx` and `a717_rx` (ARINC 717, the flight data recorder link,
  2026-12-21) are the SMPTE timecode pair's idiom with another frame:
  Harvard bi-phase is the same code as biphase mark, an edge at the start
  of every bit and one in its middle for a 1. The transmitter places
  every edge with the deadline-latched write on a half-bit tick (12
  deadline pairs, worst slack 8 clocks at the 76-clock tick) and takes
  the four sync words in turn from data memory; the receiver is
  `ltc_rx`'s edge-spacing decoder, turns each LSB-first 12-bit word
  around with `REV`, and locks on two sync words one subframe apart and
  in order. The sync words and the bit order first came from a brief and
  were then checked against the Holt HI-3717 data sheet (DS3717 Rev. B,
  pages 7, 9 and 10). The ARINC specification is not free and was not
  read; no source read gives a tolerance, the levels or a loss-of-sync
  rule; and the RTL ran a scaled half-bit and subframes of 3 and 4 words
  (headers of `a717_tx.loom` and `a717_rx.loom`).
- `fdxb_tag` and `fdxb_reader` (FDX-B, the 134.2 kHz animal
  identification chip, 2026-12-22) are the EM4100 pair's structure with
  another code: differential biphase, a level change at every bit
  boundary and one more in the middle of a 0, which is the USB NRZI
  encoder run on half-bits (a bit b is the half-symbol pair (0, b)). The
  tag counts field edges with `WAITP` and `DJNZ` as `em4100_tag` does;
  the bit engine's CRC, on a pin index that drives nothing, gives
  CRC-16/KERMIT; the 128-bit telegram lives in data memory. The reader
  makes the field and corrects a half-bit phase error before the header.
  ISO 11784 and 11785 are sold and were not read: the sources are open
  decoders (Proxmark3, Flipper Zero) and a patent; which field edge a
  real tag counts and the line's polarity are unsourced; HDX is not
  done; the RTL ran a scaled field (headers of `fdxb_tag.loom` and
  `fdxb_reader.loom`).
- `eth_ping` (an IPv4 station that answers ARP and ping over 10BASE-T,
  2026-12-22) is placed here because its line code is Manchester, but
  the Ethernet blocks do that code and the CRC-32; what the program adds
  is everything above the MAC header. It answers ARP requests and ICMP
  echo requests in place in its buffer: swapping the addresses leaves
  the IPv4 header checksum right, and the ICMP checksum is updated by
  RFC 1624 with one end-around carry. Frames are kept up to 288 bytes
  with the FCS (code and buffer share 512 words); the ICMP request
  checksum is not verified, there is no ARP cache, replies need link
  pulses on, and no captured frame was replayed (header of
  `eth_ping.loom`). Unlike `eth_tx`, `eth_rx` and `eth_echo`, it was
  written after the Ethernet blocks, on the submitted RTL, so it counts.
- `eth_wol` (a Wake-on-LAN listener over 10BASE-T, 2026-12-28) is
  placed here beside `eth_ping` for the same reason: the Ethernet
  receiver does the Manchester code and the CRC-32. It counts the same
  way as `eth_ping`: written after the Ethernet blocks, on the submitted
  RTL with no change, for a protocol Loom was not designed for. New: a
  scan with no frame buffer. The program checks the destination, then
  scans the data word by word as it streams in for AMD's Magic Packet
  (six FFh, then the station's MAC sixteen times), comparing each word
  whole with a table entry so a pattern at an odd octet costs the same
  one compare, and latches WAKE only if the frame's FCS is good. A
  second thread keeps the link pulses going. Written from AMD's white
  paper 20213 and Wireshark's `packet-wol.c`; neither gives the UDP
  ports often quoted, so the frame type and port are ignored. The
  SecureOn password is 6 octets only. After a failed partial match the
  restart is exact only when the MAC's octets 1..5 and the password hold
  no FFh. No captured real frame was replayed (header of
  `eth_wol.loom`).
- `usbpd_sink` (USB Power Delivery, a sink on the CC wire, 2026-12-23)
  is biphase mark code at 300 kbit/s, as `spdif_tx` and `spdif_rx` are,
  through the bit engine's NRZI decoder and encoder (built for USB, where
  a 0 is a transition), with the receiver re-timed by `WAITE` on every
  cell boundary. What is new is above the bits: 5-bit 4b5b symbols with
  K-codes, a 64-bit preamble and the SOP ordered set, a CRC-32 run in
  software from a nibble table (the bit engine's CRC unit holds 16 bits)
  and checked against its residue during the message, and a GoodCRC
  reply to every good message, sent by a second thread 45.5 to 47.1 us
  after it. The coding comes from Chromium EC and Linux sources; the
  timing was checked against the USB PD Specification, Revision 3.3
  (bit rate, end-of-message drive, a 25 us inter-frame gap before the
  reply and a 195 us reply deadline, TXEN within 1 us of the first
  edge), which found the first version answering too soon (18 to 19 us)
  and raising TXEN too early; both were fixed and are tested. No
  Hard Reset detection, no collision avoidance; the host owns MessageIDs
  and retries; it takes the whole chip (header of `usbpd_sink.loom`).
- `qi_rx_tx` and `qi_decode` (the packets of Qi wireless charging, at
  baseband, 2026-12-24) send and read differential bi-phase at 2 kbit/s,
  the code of `ltc_gen` and `fdxb_tag`, on the logic-level control of the
  power receiver's load modulator. New against them: UART-like 11-bit
  bytes (start, 8 data least significant first, odd parity from `PAR`,
  stop) inside the bi-phase code, a preamble of 11 to 25 ONEs whose
  length the host picks, a message length taken from the header byte, an
  XOR checksum, and packets repeated with a gap. The transmitter stages
  every edge on a fractional 250 us half-bit tick and keeps the framed
  packet in data memory so it can repeat it without the host; the
  decoder restarts its tick on every edge and accepts each edge within a
  quarter-bit of its place, more than the +- 4 % the specification
  allows. Written from WPC's Qi Communications Physical Layer v1.3 and
  Parts 1 and 2 Interface Definitions v1.2.3; Qi v2.0 was not read. Two
  readings are the program's own: where the modulator goes off after a
  packet with an odd number of bytes, and the point the 6 ms of silence
  between packets is measured from. The RTL ran scaled ticks, the real
  rate only on the model (headers of `qi_rx_tx.loom` and
  `qi_decode.loom`).
- `wmbus_t_tx` and `wmbus_t_rx` (Wireless M-Bus mode T1, EN 13757-4, at
  baseband, 2026-12-24) are a group code, like the Disk II programs:
  every nibble becomes a 6-chip word with exactly three ones, which
  bounds the runs on the line, at 100 kchip/s behind a preamble of
  alternating chips and a 10-chip sync word. Frame format A puts a
  CRC-16 after the first 10 bytes and after every 16 after them; both
  programs compute it on the CRC unit (built for USB and CAN), fed by
  `SHO` to pin index 31 so the engine never drives the pin, and the
  receiver checks each block by the CRC's residue. The receiver restarts
  its chip clock on edges, gathers each code word in the shift register
  with `SHI` on top of its decode table's base, and keeps that table in
  thread 2's quarter. The wired M-Bus pair in F1 shares nothing with it
  below the link layer's fields. EN 13757-4 is sold and was not read: the
  figures come from TI's AN067, rtl_433 and the RevEng catalogue. The
  receiver decodes 91 to 106 kchip/s, short of the 88 to 112 that AN067
  Table 7 asks of a receiver, because it restarts its phase but does not
  track the rate. The tests replay two rtl_433_tests frames from their
  decoded content; the capture files are not in the repository (headers
  of `wmbus_t_tx.loom` and `wmbus_t_rx.loom`).
- `t5577_writer` and `t5577_tag` (the T5577 rewritable 125 kHz RFID tag,
  at baseband, 2026-12-24) sit beside `em4100_reader` and `em4100_tag`:
  the same field and modulator as logic levels, and an answer in
  Manchester, which the writer reads with the bit engine's Manchester
  decoder (built for 10BASE-T) and the tag sends through its encoder.
  New against them: a reader-to-tag downlink by field gaps, each bit a
  short or long field-on time between two gaps, made with
  deadline-latched pin writes so every gap is a whole number of field
  clocks; the commands (standard and protected write, direct access);
  the lock bits; the programming time; and a tag that measures gaps with
  timed waits and keeps its blocks in data memory. That downlink is
  pulse-interval coding and would also fit F6; the pair is here because
  the tag's answer is Manchester, like the EM4100's. Written from
  Microchip's ATA5577C data sheet DS70005357B, which does not say where
  a gap separation is measured, so the writer meets both readings with
  3 field clocks to spare. The writer reads Manchester answers only; the
  Loom tag has no page 1, password, AOR or code but Manchester, and
  counts its own 125 kHz. The RTL ran a scaled field clock, the real
  125 kHz only on the model (headers of `t5577_writer.loom` and
  `t5577_tag.loom`).
- `itm_swo_tx` and `itm_swo_rx` (Arm ITM trace on SWO, 2026-12-25) are
  the trace output of a Cortex-M debug port, beside `swd_master` (F2),
  its command link. The source builds ITM packets (synchronization,
  stimulus writes of 1, 2 and 4 bytes, overflow and local timestamps)
  and frames them as the TPIU does, in Manchester or in NRZ as the host
  picks with the TPIU_SPPR TXMODE values; the probe decodes Manchester
  and parses the packets on a second thread. They are here for their
  Manchester line. New: a Manchester of the opposite convention. SWO's
  Manchester (CoreSight Table 11-11: a 0 is LOW-HIGH) is the reverse of
  the bit engine's IEEE 802.3 encoder, and the engine's INV bit turns
  one into the other on both sides; the decoder's flag for a bit with no
  mid-bit transition is exactly the TPIU's stop symbol, so the probe
  finds a frame's end with no firmware test of the line. Written from
  the ARMv7-M ARM, DDI 0403D, Appendix D (the D issue is cited; the E
  issue could not be fetched) and the CoreSight Components TRM, DDI
  0314H, 11.11.2; the open-source orbuculum decoder was read as a
  cross-check. The 16-bit timestamp counter wraps (57.7 ms at the
  floor); the one-byte timestamp form is never sent; Overflow is sent
  only on the host's command; no DWT, Extension or Global timestamp
  packets are made; the probe takes Manchester only, since NRZ SWO is a
  UART that the shipped `uart_rx` reads (headers of `itm_swo_tx.loom`
  and `itm_swo_rx.loom`).
- `ais_tx` and `ais_rx` (AIS, the ship Automatic Identification System,
  at baseband, 2026-12-25) are HDLC on NRZI, as `hdlc_loopback` is, and
  sit with it here; `ax25_tx` and `ax25_rx` (F7) put the same HDLC on
  Bell 202 tones instead. The bit loops are `hdlc_loopback`'s, unchanged
  in their timing. New: the packet's place in a TDMA slot. AIS adds an
  8-bit ramp, a 24-bit training sequence and no address or control
  field, and each burst must fit 26.67 ms slots; the transmitter keeps a
  256-bit slot grid in the absolute deadline register TD (built so a
  schedule never drifts), and the receiver re-phases on every edge
  through the tick restart (built for CAN and USB receivers). Written
  from ITU-R M.1371-6 (the -6 edition is cited because -5 is no longer
  served); the CRC is held to the RevEng catalogue's CRC-16/IBM-SDLC,
  as the open AIS-catcher decoder checks it; the test vector is a pyais
  type 1 position report. No UTC or 1PPS slot synchronisation, no GMSK
  (an external modulator and demodulator), and the receiver's slicer is
  not trained on the training sequence; threads 1 and 2 must not run
  with `ais_tx`; the receiver accepts a sender from 3 % slow to 2 % fast
  on the model (headers of `ais_tx.loom` and `ais_rx.loom`).
- `g3ruh_tx` and `g3ruh_rx` (9600 baud packet radio, G3RUH style, at
  baseband, 2026-12-28) are AX.25's HDLC on NRZI, as `ais_tx` and
  `ais_rx` are, with James Miller G3RUH's self-synchronising scrambler,
  1 + x^12 + x^17, after the NRZI; `ax25_tx` and `ax25_rx` (F7) put the
  same frames on Bell 202 tones instead. The transmitter's thread 0 is
  `ax25_tx`'s link layer at one tick a bit. New: the scrambler runs on
  its own thread and reads the NRZI line back from the pin through the
  PIN_OUT view, because no unit scrambles and the engine's NRZI encoder
  must come first; it stages each bit with the deadline-latched write.
  The receiver re-centres its 1/16-bit clock on every edge with one
  `WAITP` and a timeout, unscrambles, NRZI-decodes and runs `ax25_rx`'s
  HDLC logic; it locks by itself after 17 bits. Written from G3RUH's 1988
  paper, which gives the polynomial and the 17-bit lock but never
  mentions NRZI; the NRZI-then-scramble order comes from Direwolf, cited
  by file and function, lines unchecked. Junk octets before the lock and
  on a dead line are closed by abort or bad-FCS reports, never a good
  one. The receiver took about 3 % slow to 5 % fast, measured while
  writing and not a test in the repository. No analog modem half and no
  PTT pin (headers of `g3ruh_tx.loom` and `g3ruh_rx.loom`).

## F6. Pulse width, pulse distance and pulse position

A symbol is a duration: the width of a pulse, the gap after it, or the
time between two pulses. The receiver measures intervals; the transmitter
places edges on exact ticks.

| Protocol | Programs | Added |
|---|---|---|
| WS2812 (design target) | `ws2812` | 2026-09-22 |
| NEC infrared | `ir_nec_tx`, `ir_nec_rx` | 2026-10-12 |
| Wiegand | `wiegand_reader`, `wiegand_panel` | 2026-10-29 |
| DShot | `dshot_tx`, `dshot_bidir` | 2026-10-29 |
| SENT (SAE J2716) | `sent_tx`, `sent_rx` | 2026-11-03 |
| NMRA DCC | `dcc_station`, `dcc_decoder` | 2026-11-03 |
| ARINC 429 | `arinc429_tx`, `arinc429_rx` | 2026-11-05 |
| Sony SIRC | `ir_sirc_tx`, `ir_sirc_rx` | 2026-11-05 |
| CPPM | `cppm_tx`, `cppm_rx` | 2026-11-07 |
| Morse (ITU-R M.1677-1) | `morse_tx`, `morse_rx` | 2026-11-07 |
| LEGO Power Functions IR | `lego_pf_tx`, `lego_pf_rx` | 2026-11-07 |
| ZX Spectrum tape | `zxtape_save`, `zxtape_load` | 2026-11-07 |
| IRIG-B | `irig_b_gen`, `irig_b_rx` | 2026-11-07 |
| DCF77 | `dcf77_gen`, `dcf77_rx` | 2026-11-07 |
| 10BASE-T link pulses (NLP, auto-negotiation FLP bursts) | `tenbaset_link`, `tenbaset_link_rx` | 2026-11-08 |
| Maerklin-Motorola (MM1 and MM2), model-railway track signal | `mm_central`, `mm_decoder` | 2026-12-18 |
| Rotary pulse dialing (loop breaks) | `pulse_dial_tx`, `pulse_dial_rx` | 2026-12-19 |
| WWVB time code (NIST, 60 kHz), at baseband | `wwvb_gen` | 2026-12-19 |
| Nexa / HomeEasy self-learning remote (433.92 MHz OOK), at baseband | `nexa_tx`, `nexa_rx` | 2026-12-21 |
| Mode S / ADS-B replies (1090 MHz pulse position), at baseband | `adsb_rx` | 2026-12-21 |
| Commodore 64 Datasette tape (KERNAL format) | `c64tape_save`, `c64tape_load` | 2026-12-21 |
| ISO/IEC 15693 (NFC-V) vicinity card and reader ("1 out of 4" pulse position), at baseband | `nfcv_card`, `nfcv_reader` | 2026-12-23 |
| MSF time code (UK, NPL, 60 kHz), at baseband | `msf_gen`, `msf_rx` | 2026-12-23 |
| PT2262 and EV1527 433 MHz remote codes (pulse width in cycles of the remote's own oscillator), at baseband | `pt2262_tx`, `pt2262_rx` | 2026-12-24 |
| KeeLoq code-hopping remote and receiver (HCS301 code word, OOK), at baseband | `keeloq_tx`, `keeloq_rx` | 2026-12-24 |
| JJY time code (Japan, NICT, 40 and 60 kHz), at baseband | `jjy_gen`, `jjy_rx` | 2026-12-25 |
| SSR Mode A/C transponder and reply decoder (1030 MHz interrogation pulses, 1090 MHz reply pulse positions), at baseband | `modeac_xpdr`, `modeac_rx` | 2026-12-25 |
| Daikin air-conditioner infrared (DAIKIN, the 35-byte message of ARC433 remotes; pulse distance on a 38 kHz carrier) | `daikin_tx`, `daikin_rx` | 2026-12-26 |
| Philips RC-MM infrared (two bits a symbol by one of four space lengths, on a 36 kHz carrier) | `rcmm_tx`, `rcmm_rx` | 2026-12-28 |

- **First post-hardware:** `ir_nec_tx` and `ir_nec_rx` (2026-10-12), the
  first program written for D-035.
- **Idiom it needed first:** a carrier made by firmware. There is no PWM
  and no carrier generator; `ir_nec_tx.loom` makes the 38 kHz carrier from
  the deadline-latched write (built for WS2812) on a fractional tick (built
  for UART rates), every carrier edge on its exact clock, and the NEC
  envelope is a count of those ticks. `ir_nec_rx.loom` measures marks and
  spaces with timed waits (built for PS/2 and I2C timeouts) and restarts
  its tick on every accepted edge.
- **What later members reused:** the carrier (`ir_sirc_tx`, `lego_pf_tx`,
  and `ir_rc_tx` in F5, each citing `ir_nec_tx`); edge time stamps from
  `WAITE` and the `NOW` counter, with the bit period learnt from a sync
  pulse (`sent_rx`; the interval idiom `cppm_rx`, `bell202_demod` and
  `kcs_dec` cite from `ir_sirc_rx` and `quad_decoder`). The other members
  differ in what the duration carries: one bit on one of two wires
  (Wiegand), fractional-clock bit cells and a reply on the same wire
  (DShot, `dshot_bidir`), nibbles as tick counts (SENT), bipolar
  return-to-zero on two pins (ARINC 429), and pulse widths of milliseconds
  to hundreds of milliseconds (IRIG-B, DCF77, WWVB, Morse).
  `mm_central` and `mm_decoder` (Maerklin-Motorola, 2026-12-18) are the
  other model-railway track format beside NMRA DCC (`dcc_station`,
  `dcc_decoder`). DCC codes a bit as two equal half-bits whose length
  gives the bit, with a preamble and a check byte; MM codes it as the
  width of one high pulse in a fixed 208 us period (26 or 182 us), with
  no preamble and no check: a long low starts a packet, and the decoder
  trusts one only when two copies in a row are equal. The central places
  every edge with the deadline-latched write, like the IR transmitters;
  the decoder times high parts with `WAITE` and `NOW`, the edge time
  stamps of `sent_rx`, and keeps the first copy in data memory (headers of
  `mm_central.loom` and `mm_decoder.loom`).
  `pulse_dial_tx` and `pulse_dial_rx` (rotary pulse dialing,
  2026-12-19) carry a digit as a count of loop breaks of about 60 ms, at
  about 10 a second. The dial places every break and make edge with the
  deadline-latched write on a 1 ms tick, as the IR transmitters place
  theirs; the receiver samples once a tick, debounces over 5 samples,
  times each break against a window (30 to 130 ms counted, from CEPT
  T/CS 49-02's limits) and ends a digit on a 200 ms make. No source read
  gives the pause between digits or a bounce figure (headers of
  `pulse_dial_tx.loom` and `pulse_dial_rx.loom`).
  `wwvb_gen` (the WWVB time code, 2026-12-19) is a generator only. It
  sends one bit a second as a reduced-power pulse of 0.2 s (a 0), 0.5 s
  (a 1) or 0.8 s (a marker), with markers at seconds 0, 9, 19, 29, 39,
  49 and 59 (and 60 in a leap-second minute). It is the same kind of
  line as `dcf77_gen` (one pulse width a second, the host sending each
  minute) but a different code: WWVB reduces the power for longer, puts
  its markers in other places and orders its digits differently, so it
  counts as a new protocol. Every edge comes from the deadline-latched
  write on a 1 ms tick, and the shifter's carry out gives each second's
  bit. It fills all 128 words of thread 0's quarter. The widths come from
  NBS Special Publication 432 (1976), section 3A; the second-by-second
  bit table comes from the Wikipedia article "WWVB" and is unchecked
  against NIST's own figure. No open decoder was read and no receiver
  was written (header of `wwvb_gen.loom`).
- `nexa_tx` and `nexa_rx` (the Nexa / HomeEasy / KlikAanKlikUit
  self-learning remote at baseband, 2026-12-21) code a bit as two
  symbols, each a pulse of T and a gap of T or 5T, so a symbol is a
  pulse position. The sender places every edge with the deadline-latched
  write on a tick of T/2, as the IR transmitters do (22 deadline pairs,
  worst slack 12 clocks at the 32-clock tick). The receiver times each
  symbol from one rise to the next against `WAITE`/`WAITP` timeouts and
  never looks at a falling edge; it checks that each bit's two symbols
  differ, and reads a frame of 64 or 72 symbols, known only when the
  pause comes. Two frames recorded from real remotes (rtl_433_tests)
  decode to their recorded fields. No vendor specification is public:
  the sources disagree on T and on the dim symbol, which is unchecked,
  and the RTL ran a tick 184.7 times faster (headers of `nexa_tx.loom`
  and `nexa_rx.loom`).
- `adsb_rx` (Mode S and ADS-B replies at baseband, 2026-12-21) is a
  receiver only. A 1 Mbit/s bit has its 0.5 us pulse in its first half
  for a 1 and in its second for a 0. Unlike the interval receivers above
  it does not time edges: the preamble's first rise restarts the
  half-bit tick (`CSRW TICK_INT`, built so a UART receiver can lock to
  its start bit), and `SHI` takes one sample a half bit for the whole
  reply, kept in data memory. The preamble match, the length from the
  DF field, the check that each bit's halves differ and the CRC-24 are
  firmware; the CRC unit is 16 bits wide, so the remainder is computed
  after the frame. Its schedule is proved for ticks of 22 clocks, so it
  needs a clock of 44 MHz or more; it misses a reply that arrives during
  its 68 to 135 us decode, corrects no bit, and was not checked against
  ICAO Annex 10 (header of `adsb_rx.loom`).
- `modeac_xpdr` and `modeac_rx` (SSR Mode A/C, a transponder and a
  decoder of its replies, at baseband, 2026-12-25) are the older radar
  replies on the same 1090 MHz as `adsb_rx`'s Mode S, and sit beside it.
  The transponder times the interrogation's P1, P2 and P3 (8 us apart for
  Mode A, 21 us for Mode C), honours P2 suppression and answers 3 us
  after P3 with F1, F2, 12 code pulses, X and SPI, every edge a
  deadline-latched write on a tick that makes the 1.45 us slot exactly
  six ticks; the receiver restarts its tick on F1 and samples twelve
  ticks a slot, as `adsb_rx` restarts on the preamble. New: acceptance
  windows timed with conditional waits against a deadline (`WAITP ...
  T`), and a reply whose content (identity or Gillham altitude) the
  decoder cannot tell apart. Written from the KT 76C installation
  manual's Table 1-1, Wikipedia's ATCRBS and Gillham code articles and
  dump1090's `mode_ac.c`; ICAO Annex 10, RTCA DO-181 and FAA Order
  1010.51A were not read. A logic line carries no amplitude, so a pulse
  at P2 is read as "P2 at least as strong as P1", the detector's job;
  P3's width is not checked; Gillham altitude is decoded in the model,
  and the receiver reports the raw 12 bits; a Mode S interrogation's
  suppression of the transponder is not tested (headers of
  `modeac_xpdr.loom` and `modeac_rx.loom`).
- `c64tape_save` and `c64tape_load` (the Commodore 64 Datasette tape
  format as the KERNAL writes it, 2026-12-21) follow the ZX Spectrum
  pair's structure, but a pulse is a whole square-wave period of one of
  three lengths (352, 512 and 672 us nominal), so the loader classes
  each period, timed fall to fall with `WAITE` and `NOW`, into one of
  three windows rather than against one threshold. A byte is a marker,
  eight bits as ordered pulse pairs and an odd parity bit; a copy is a
  countdown, the data and an XOR checksum, and the block goes out twice,
  the loader reporting the first good copy. The saver lands every edge
  with the deadline-latched write and a deadline written at run time
  (`CSRW TD`), so a half period of any length up to 32767 ticks falls on
  one exact clock. Both programs run past their quarter (saver on thread
  0, loader on thread 2); the host sends the data twice; the leader
  counts are the author's own count from the KERNAL listing and the
  loader's windows fixed midpoints; the loader was not tested at the
  real rate and the RTL ran a 1.5 MHz board (headers of
  `c64tape_save.loom` and `c64tape_load.loom`).
- `nfcv_card` and `nfcv_reader` (ISO/IEC 15693, NFC-V vicinity cards, at
  baseband, 2026-12-23) are placed here for the reader's "1 out of 4"
  pulse-position coding: two bits a symbol, carried by which of four
  18.88 us periods holds a 9.44 us pause. The card times each pause by
  its rise from the symbol's start and re-anchors the next symbol on
  that rise, so the reader's clock sets the grid. The card's answer is
  Manchester on a 423.75 kHz subcarrier (fc/32) with its own SOF and
  EOF, made with `SETP ... D` on a fractional tick of half a subcarrier
  period, as `nfca_card` (F11) makes its subcarrier; the reader counts
  high runs in `CSRW TD` windows. There is no anticollision here, which
  is why the pair is not in F11 beside NFC-A: one slot only, so one
  card in the field. The CRC is CRC-16/IBM-SDLC in the RevEng catalogue,
  whose parameters are those of ISO/IEC 14443-3 B's CRC. ISO/IEC 15693
  is sold and was not read; every figure comes from the ST LRI2K data
  sheet (DocID12112 Rev 9), Proxmark3 and RevEng. The card stays silent
  on requests it does not support (the safer reading, unchecked); the
  pause length's tolerance is unsourced. The RTL runs a doubled carrier
  rate (the host sets the timing; the programs do not change), the model
  the real rate. The two run one at a time (headers of
  `nfcv_card.loom` and `nfcv_reader.loom`).
- `msf_gen` and `msf_rx` (the UK's MSF 60 kHz time code at baseband,
  2026-12-23) are the same kind of line as `dcf77_gen` and `wwvb_gen`
  (off periods once a second, the host sending each minute) but a
  different code: two bits a second, so a second has one of four shapes
  (100, 200 or 300 ms off, or off 100, on 100, off 100); the marker is a
  long off of 500 ms, where DCF77's is a missing pulse; odd parity runs
  over groups of A bits that are whole fields; and an identifier,
  01111110 on 52A to 59A, names the next second 0. The generator lands
  every edge with the deadline-latched write on a 1 ms tick and takes
  the bits from the shifter's carry out, as `wwvb_gen` does; the receiver
  times edges with timed waits, filters glitches with `DLY`, checks the
  parities with `PAR` and reads the minute back from its end at the
  marker, so a 61-second minute needs no flag. Every constant is from
  NPL's two-page "MSF 60 kHz Time and Date Code" (2019), cited by page
  and heading. Where a leap second goes inside the minute NPL does not
  say, so its placement is the generator's choice, and negative leap
  seconds are not built; the receiver's windows are the author's
  midpoints between the nominal edges, and it needs TICK_INT 2 or more;
  the host sends every minute. The RTL ran a scaled tick, real seconds
  only on the model (headers of `msf_gen.loom` and `msf_rx.loom`).
- `pt2262_tx` and `pt2262_rx` (the PT2262 and EV1527 remote-control
  codes of cheap 433 MHz key fobs, at baseband, 2026-12-24) are pulse
  width coding like `nexa_tx`, `nexa_rx` and the Somfy and Oregon
  programs, but timed in cycles of the remote's own resistor oscillator,
  which the receiver does not know: it finds the sync by its 1:31 shape
  alone and scales every window from the sync's period. A PT2262 pin is
  tri-state, coded as a pulse pair, and a word is accepted after two
  matching words, as the PT2272 does. Reading the data sheets showed
  that inside a burst the two formats are one waveform (24 pulse cycles
  and the same sync); only the sync's place differs, so an EV1527 code
  with no long-short pair (about 3 % of codes) is reported as PT2262
  pins, as rtl_433's generic decoder does. The tests replay one word from
  each of two rtl_433_tests captures at its measured pulse widths; the
  capture files are not in the repository, and the reference model holds
  the two words as run lengths. The PT2272's windows are unpublished, so
  the receiver's are the program's own, and the receiver spills into
  thread 2's quarter (headers of `pt2262_tx.loom` and `pt2262_rx.loom`).
- `keeloq_tx` and `keeloq_rx` (a KeeLoq code-hopping remote and
  receiver, the HCS301 code word at baseband, 2026-12-24) sit beside
  `pt2262_tx` and `pt2262_rx`: the same OOK module, pulse widths of 1:2
  and 2:1, and a receiver that slices each bit by its own high and low,
  so it needs no TE in advance. New: a block cipher computed by the
  firmware between frames, the 528-round KeeLoq cipher with its key in
  data memory (1.55 to 1.65 ms at 45.45 MHz), and the data sheet's
  counter window, which blocks a replay. Against `somfy_tx`, also a
  rolling code, the code is made on the chip, not by the host. Written
  from the HCS301 data sheet DS21143B; the cipher from the published
  description, checked against two open implementations and two
  published test vectors, with no Microchip document of the cipher read.
  The counter steps once a press, one of the data sheet's two readings;
  the receiver's pulse windows are the program's own; one learned
  transmitter, no attack or key recovery; both programs spill into
  another thread's quarter. The RTL ran a scaled TE (headers of
  `keeloq_tx.loom` and `keeloq_rx.loom`).
- `jjy_gen` and `jjy_rx` (Japan's JJY time code at baseband, NICT's 40
  and 60 kHz stations, 2026-12-25) are the same kind of line as
  `wwvb_gen`, `dcf77_gen` and `msf_gen`: one bit a second, every edge
  on its exact 1 ms tick with the deadline-latched write, the bits from
  the shifter's carry. The sense and the widths are WWVB's turned round:
  full carrier for the pulse width, reduced after it, and a marker is
  the short pulse (0.2 s), a 1 is 0.5 s and a 0 the long one (0.8 s).
  PA1 and PA2, even parity over the hour and the minute, come from
  `PAR`. New: the generator keeps time itself, counting minute, hour,
  day of year, year and day of week on the chip, where `wwvb_gen` and
  `dcf77_gen` take every minute from the host; and in minutes 15 and 45
  it keys the call sign in Morse in seconds 40 to 48. Written from
  NICT's English page and its two time-code figures, whose example
  minutes are reproduced bit for bit. The Morse unit (90 ms) is the
  program's choice and unchecked; leap years are right for 2000 to 2099
  only; no leap second is inserted; one pin cannot tell the call sign's
  "off" from the time code's "reduced"; both programs spill into another
  thread's quarter. The RTL ran a scaled tick, real seconds only on the
  model (headers of `jjy_gen.loom` and `jjy_rx.loom`).
- `daikin_tx` and `daikin_rx` (the DAIKIN message of Daikin's ARC433
  air-conditioner remotes, 2026-12-26) sit beside the NEC, RC-5/RC-6,
  SIRC and LEGO Power Functions infrared pairs and use `ir_nec_tx`'s
  carrier. New: an air-conditioner remote sends the unit's whole state
  every time, 35 bytes in a five-bit leader and three frames of 8, 8
  and 19 bytes, each ending in a sum byte. `daikin_tx` keeps the state
  in data memory (`LD`/`ST`, built for device emulation), lets the host
  edit a byte or a bit field, and adds the sums while the frame goes
  out; `daikin_rx` decodes each frame with timed waits and checks its
  sum. Daikin publishes no specification: the times and the test
  vectors come from IRremoteESP8266 (`ir_Daikin.h` and its unit tests),
  with ToniA's arduino-heatpumpir as the second source. The two differ
  by up to 20 % in their times and ToniA sends no leader; the
  transmitter follows IRremoteESP8266 and the receiver accepts both.
  IRremoteESP8266's `SendDataOnly` test state has wrong sums in frames
  2 and 3, so it checks only the timing. The duty is 1/3, not the
  source's 50 %, as `ir_nec_tx` explains. The receiver has no glitch
  filter (`ir_nec_rx` has one) and reports each frame on its own. No
  real Daikin unit was tried (headers of `daikin_tx.loom` and
  `daikin_rx.loom`).
- `rcmm_tx` and `rcmm_rx` (Philips RC-MM, the compact infrared format of
  keyboards, set-top boxes and the Xbox 360 remote, 2026-12-28) sit
  beside the other infrared pairs and use `ir_nec_tx`'s carrier. New:
  two bits a symbol. Every burst is the same 6 cycles of 36 kHz, and
  one of four space lengths carries the two bits; a message is 12, 24 or
  32 bits and the receiver knows its length only when no burst follows.
  The receiver times each symbol from one mark's start to the next with
  an absolute deadline written into `TD`, so a receiver module that
  stretches its pulses does not change the value. Its first version
  waited its windows through a subroutine and misread spaces because the
  windows ran late; the windows are now inline. Philips's document is
  not public: the times come from SB-Projects, Linux's
  `ir-rcmm-decoder.c` and IRremoteESP8266 with its tests, and a real
  remote's capture from that project's issue 281 is replayed into the
  receiver. The 12-bit field order and the 32-bit layout are unchecked.
  RC-MM's 6-cycle bursts need a receiver module rated for short bursts.
  No remote or module was tried (headers of `rcmm_tx.loom` and
  `rcmm_rx.loom`).

## F7. Tone, FSK and PSK synthesis and detection

The wire carries audio or radio-baseband frequencies, not bits: the
information is which tone, which phase, or whether a carrier is present.
Loom has no oscillator, no DAC and no PWM unit.

| Protocol | Programs | Added |
|---|---|---|
| Bell 202 FSK | `bell202_mod`, `bell202_demod` | 2026-11-07 |
| Caller ID (Bell 202 FSK) | `callerid_gen`, `callerid_rx` | 2026-11-07 |
| Kansas City Standard | `kcs_enc`, `kcs_dec` | 2026-11-07 |
| AX.25 (AFSK) | `ax25_tx`, `ax25_rx` | 2026-11-07 |
| POCSAG | `pocsag_tx`, `pocsag_rx` | 2026-11-07 |
| X10 powerline | `x10_tx`, `x10_rx` | 2026-11-07 |
| DTMF | `dtmf_gen` | 2026-11-07 |
| WSPR | `wspr_tx` | 2026-11-07 |
| PSK31 | `psk31_tx` | 2026-11-07 |
| Feld-Hell | `feldhell_tx` | 2026-11-07 |
| SSTV Martin M1 | `sstv_m1` | 2026-11-07 |
| IEEE 802.15.4 BPSK PHY, 868 MHz band, at chip level | `zb868_tx`, `zb868_rx` | 2026-11-26 |
| HART master data link layer on Bell 202 FSK | `hart_master` | 2026-12-18 |
| Bell 103 FSK modem, originate band (300 baud, 1270/1070 Hz) | `bell103_orig`, `bell103_answer_rx` | 2026-12-19 |
| Z-Wave (ITU-T G.9959) R2 and R1, at baseband | `zwave_tx`, `zwave_rx` | 2026-12-21 |
| NOAA Weather Radio SAME / EAS alert headers (AFSK at 520 5/6 bit/s) | `same_enc`, `same_dec` | 2026-12-24 |
| DCS (Digital-Coded Squelch, Golay (23,12) at 134.4 bit/s), at baseband | `dcs_tx`, `dcs_rx` | 2026-12-24 |
| NAVTEX, SITOR-B (CCIR 476 FEC, 100 Bd), at baseband | `navtex_tx`, `navtex_rx` | 2026-12-24 |
| Bluetooth Low Energy advertising (LE 1M bit stream, ADV_NONCONN_IND), at baseband | `ble_adv_tx`, `ble_adv_rx` | 2026-12-25 |
| IEEE 802.15.4 O-QPSK PHY, 2450 MHz band, I and Q chips at baseband | `oqpsk_tx`, `oqpsk_rx` | 2026-12-25 |
| VHF Digital Selective Calling (ITU-R M.493, 1,200 bit/s AFSK at 1,300/2,100 Hz), at baseband | `dsc_tx`, `dsc_rx` | 2026-12-25 |
| INSTEON powerline (131.65 kHz BPSK, one 24-bit packet at each mains zero crossing) | `insteon_tx`, `insteon_rx` | 2026-12-26 |
| ACARS, the aircraft VHF datalink (2400 bit/s MSK at 1200/2400 Hz), at baseband | `acars_tx`, `acars_rx` | 2026-12-26 |
| FLEX paging (1600 bit/s 2-level FSK, one numeric page to a short address), at baseband | `flex_tx`, `flex_rx` | 2026-12-28 |

- **First post-hardware:** `bell202_mod` and `bell202_demod`
  (2026-11-07, 02:47). No design target is in this family.
- **Idiom it needed first:** tone synthesis from edges. `bell202_mod.loom`
  sets the fractional tick to 1/132 of a bit so both tones and the bit are
  whole numbers of ticks, and stages every square-wave edge with the
  deadline-latched write; `bell202_demod.loom` time-stamps edges and
  decides the tone from the interval (headers).
- **Second idiom:** `dtmf_gen` (12:31 the same day): two numerically
  controlled oscillators, a sine table, and a first-order sigma-delta
  modulator whose carry is the output bit, written through a one-pin
  `OUTGRP` so every sample lands the same number of clocks after its tick.
  `psk31_tx` and `feldhell_tx` cite it.
- **What later members reused:** `callerid_gen` extends `bell202_mod`
  (its oscillator copied unchanged) and `callerid_rx` cites
  `bell202_demod`; `kcs_dec` cites `bell202_demod`; `ax25_tx` runs
  `hdlc_loopback`'s transmitter and `bell202_mod`'s oscillator on two
  threads; `sstv_m1` keeps a phase accumulator whose top bit is the square
  wave, with phase-continuous changes at segment boundaries.
  `pocsag_tx` puts NRZ data on the data input of an external FSK
  transmitter, so POCSAG is here for its radio framing; its receiver's new
  work is clock recovery on every edge of an NRZ stream with no start bits.
  X10 gates 120 kHz bursts to the mains zero crossings.
- **IEEE 802.15.4 brought a third idiom: direct-sequence spreading and
  despreading by correlation.** `zb868_tx` sends each data bit as the
  15-chip PN sequence or its inverse, one staged edge a chip. `zb868_rx`
  counts the chips that disagree with the sequence and takes the
  majority, so a bit survives several wrong chips. A serial search finds
  the code phase in the preamble, and differential encoding before
  spreading removes the polarity ambiguity. Like `pocsag_tx`, the pair
  puts baseband chips on the pin for an external modulator (the BPSK
  carrier and pulse shaping are off chip), so it is here for its radio
  PHY; its chip clock recovery is `pocsag_rx`'s at 1/15 chip (headers of
  `zb868_tx.loom` and `zb868_rx.loom`).
- **What `hart_master` reused (2026-12-18):** thread 0 is
  `bell202_mod`'s oscillator unchanged in kind (66 ticks a bit, so both
  tones and the bit are whole numbers of ticks) with HART's framing
  round it: five 0xFF preamble characters, 8-O-1 characters and an XOR
  check byte it computes. Thread 1 does not use `bell202_demod`, which
  does not fit beside the parser in one quarter: it reads the bit stream
  of an external demodulator with a software 8-O-1 receiver and parses
  the frame. It is the first program in this family with a request and
  answer layer on top of the tone; its neighbours by that layer are
  Modbus (F1) and M-Bus (F1). The HART specifications are not public,
  so its address layout, minimum preamble and character gap are
  unchecked (header of `hart_master.loom`).
- **What the Bell 103 pair reused (2026-12-19):** `bell103_orig` is
  `bell202_mod`'s oscillator with Bell 103's constants: 1270 Hz for a 1
  and 1070 Hz for a 0 at 300 baud, the originating modem's band. Unlike
  Bell 202's, these tones are not whole numbers of ticks, so the
  oscillator keeps the phase still to go and carries the remainder
  across each edge: the mean tones are exact and the phase is
  continuous, but each edge carries up to one tick (13 us) of
  quantisation. `bell103_answer_rx` time-stamps edges with `NOW`
  as `bell202_demod` does, decides the tone from each half-period and
  runs an 8N1 UART on it, with a framing flag. Bell 202 is a different
  standard, so Bell 103 is a new protocol here. No Bell 103 frequency
  tolerance was found, so the tests borrow ITU-T V.21's (+-6 Hz at the
  sender, +-12 Hz at the receiver), marked unchecked; the answering
  modem's transmitter is described, not written (headers of
  `bell103_orig.loom` and `bell103_answer_rx.loom`).
- `zwave_tx` and `zwave_rx` (Z-Wave, ITU-T G.9959, 2026-12-21) are here
  for the same reason as POCSAG: they put baseband data on the data pin
  of an external FSK radio module, and the FSK tones, carrier sense and
  listen-before-talk are off chip. Two rates: R2, 40 kbit/s NRZ, and R1,
  9.6 kbit/s Manchester. The sender writes every symbol with a staged
  write on a one-symbol tick. The receiver recovers the symbol clock as
  `pocsag_rx` and `zb868_rx` do, at an eighth of a symbol, finds the
  preamble and start of frame in the shift register, and for R1 switches
  to the bit engine's Manchester decoder with `INV` set, since G.9959
  draws a 1 high then low, the inverse of IEEE 802.3. Its Manchester
  line code would also fit F5. The length field and the XOR checksum are
  firmware. No R3, no MAC, and no over-the-air capture was available
  (headers of `zwave_tx.loom` and `zwave_rx.loom`).
- `same_enc` and `same_dec` (NOAA Weather Radio SAME / EAS alert
  headers, 2026-12-24) are AFSK like `bell202_mod`, but at 520 5/6
  bit/s, where a bit is exactly four cycles of the 2083 1/3 Hz mark tone
  and three of the 1562.5 Hz space tone. So the encoder needs no phase
  accumulator: it stages every edge on a 1/24-bit tick (3 ticks a mark
  half-cycle, 4 a space half). No start or stop bits: sixteen bytes of
  0xAB give the bit and byte alignment, the bytes go LSB first, the
  header goes three times with one-second pauses from data memory, and
  NNNN ends the message. The decoder times each half-cycle against
  `NOW`, hunts the preamble and votes the three copies bit by bit, the
  NWS instruction's recommendation. Written from 47 CFR 11.31 and NWS
  Instruction 10-1712; the bit order is stated only in the latter. The
  two-tone attention signal is not sent, because one square wave cannot
  carry two tones. The decoder holds four location codes a copy with the
  encoder loaded, thirteen alone. The RTL ran shortened headers on a
  scaled bit, the real rate only on the model (headers of
  `same_enc.loom` and `same_dec.loom`).
- `navtex_tx` and `navtex_rx` (NAVTEX, SITOR-B with the FEC of CCIR
  476, at baseband, 2026-12-24) send and read the same ITA2 combinations
  as `baudot_tx` and `baudot_rx`, but synchronously: seven elements a
  signal in a constant-ratio code (three Y and four B, so any single
  error is seen), no start or stop, every character sent twice five
  slots apart, and a stream that never pauses during an emission. They
  sit here with `pocsag_tx`, as the bit stream an FSK modulator would
  key (NAVTEX is a 170 Hz shift on 518 kHz, not done). New: the
  time-diversity interleave and the phasing fill in the transmitter, and
  in the receiver an early/late gate bit clock that runs for a whole
  emission, a phasing search on every bit and the choice of the
  unmutilated copy. Written from ITU-R M.476-5, M.625-4 and M.540-2.
  Measured on the model, the receiver tracks a sender 1 % off rate and
  loses the slot grid at 2 %; M.476 asks for 30 parts in 10^6. It
  spills into thread 1's quarter. The RTL ran a scaled bit, the real 10
  ms bit only on the model (headers of `navtex_tx.loom` and
  `navtex_rx.loom`).
- `dsc_tx` and `dsc_rx` (VHF Digital Selective Calling, at baseband,
  2026-12-25) are the other maritime code with time diversity and sit
  beside NAVTEX: every character is sent twice, the RX copy five slots
  after the DX copy, behind a dot pattern and a phasing sequence. New
  against NAVTEX: a ten-unit code that carries its own check (a count of
  B elements, not a constant ratio), an error-check character over the
  whole call, and a line that is audio FSK, which `dsc_tx` makes itself
  as `bell202_mod` makes Bell 202: a phase-continuous oscillator stepped
  every tick at 273 ticks a bit (13 x 21), so every crossing of the
  ideal 1,300 or 2,100 Hz wave lands exactly on a tick. The receiver
  keeps its bit clock with an early/late gate, as `navtex_rx` does,
  searches for the phasing on every bit, merges the two copies and
  checks the ECC. Written from ITU-R M.493-16 Annex 1.
  VHF only: MF/HF DSC needs new constants. The two programs fill all
  512 words, so threads 1 and 3 must not run; the format specifier's
  two-copies rule is left to the host; the receiver decodes a sender
  0.5 % off rate on the model; it takes hard bits from a demodulator
  (headers of `dsc_tx.loom` and `dsc_rx.loom`).
- `acars_tx` and `acars_rx` (ACARS, the VHF datalink airliners use for
  short text messages, at baseband, 2026-12-26) sit beside the AFSK
  programs and the maritime radio codes: 7-bit characters with odd
  parity in blocks behind a pre-key and sync, sent as 2400 bit/s MSK
  with 1200 and 2400 Hz tones. New: no oscillator at all. With the phase
  continuous, a 1200 Hz bit is half a cycle and a 2400 Hz bit a whole
  one, so every bit boundary is a zero crossing and the square wave of
  the MSK signal is biphase mark of "this bit equals the one before":
  an edge at every bit start and one more in the middle of a repeated
  bit. `acars_tx` places each edge with the deadline-latched write and
  needs no phase accumulator; `acars_rx` reads the hard-limited tone by
  the spacing of its edges. The block check is CRC-16/KERMIT on the CRC
  unit (built for USB and CAN), bit-reversed with `REV`. ARINC 618 is
  not free and was not read: written from the Wavecom decoder's ACARS
  page, Stanford EE179 Lab 8, acarsdec's `acars.c` and `syndrom.h` and
  the RevEng CRC catalogue. No captured frame with its raw block-check
  bytes was found, so the check is tested against acarsdec's algorithm
  and the catalogue, not a recording. The receiver decides on zero
  crossings and is not a weak-signal decoder; the link layer above one
  block is the host's; threads 2 and 3 must not run with `acars_tx`
  (headers of `acars_tx.loom` and `acars_rx.loom`).
- `insteon_tx` and `insteon_rx` (INSTEON, the home-automation powerline
  signal, 2026-12-26) sit beside `x10_tx` and `x10_rx`: a carrier on the
  mains placed against its zero crossings. New against X10: the carrier
  is 131.65 kHz and phase-shift keyed, 10 cycles a bit, and each crossing
  carries a 24-bit packet that starts 800 us before it. `insteon_tx`
  makes the carrier with the deadline-latched write on a tick of a sixth
  of a carrier period, with the gradual phase reversals the paper
  describes; it measures the mains half-cycle and places each packet on
  an absolute tick from a crossing read with `NOW`. `insteon_rx` takes a
  BPSK demodulator's bit output. Written from "INSTEON: The Details"
  (2005); the CRC function comes from Peter Shipley's published
  reverse-engineering of INSTEON RF packets, unchecked on powerline, and
  no capture was found. The paper gives no 50 Hz figure; 50 Hz works
  because the transmitter measures the half-cycle. The half-cycle is
  measured once in whole ticks, so packet k lands within k + 1 ticks,
  14 us at the eleventh. The receiver locks on each packet's sync, not
  on the crossing, and does not check that packets fall on consecutive
  crossings. Thread 1 must not run with `insteon_tx` (headers of
  `insteon_tx.loom` and `insteon_rx.loom`).
- `dcs_tx` and `dcs_rx` (DCS, the digital squelch of FM two-way radios,
  at baseband, 2026-12-24) are closest to `pocsag_tx` and `pocsag_rx`:
  NRZ under a cyclic code whose generator divides on the CRC unit (built
  for USB and CAN), here a (23,12) Golay code at 134.4 bit/s. New: there
  is no sync word at all, so the decoder searches all 23 rotations of
  the codeword, normal and inverted, after every bit, and because
  rotations of one codeword read as other codes it is told which code to
  watch. It rejects errors rather than correcting them. Written from
  ETSI TS 103 236 V1.1.1, whose 83 Table 2 codewords the generator
  reproduces; the turn-off code is from a hobby measurement and a wiki
  and is unchecked. The decoder works from 0.98 to 1.08 of the nominal
  bit, under 0.5 % to spare on the fast side, and spills into threads 2
  and 3's quarters. The RTL ran scaled bit times (headers of
  `dcs_tx.loom` and `dcs_rx.loom`).
- `ble_adv_tx` and `ble_adv_rx` (Bluetooth LE advertising at baseband,
  2026-12-25) put the LE 1M bit stream on the pin for an external GFSK
  transmitter and take it from a receiver's data slicer, so, like
  `pocsag_tx`, they are here for their radio framing. New: a check that
  fits no hardware. The CRC unit is 16 bits wide and the CRC is 24, and
  no hardware knows whitening; at 1 Mbit/s a bit is 11 slots, too few
  for either, so the transmitter builds the whitened packet and its CRC
  in memory before sending, and the receiver stores the bits and checks
  them after the packet. The cost is the 150 us turnaround: no scan
  response or connection, which non-connectable advertising does not
  need. Written from the Bluetooth Core Specification v5.4 Vol 6; the
  published sample packet and whitening sequences are reproduced bit for
  bit. ADV_NONCONN_IND only, baseband only; each program spills into
  another thread's quarter (headers of `ble_adv_tx.loom` and
  `ble_adv_rx.loom`).
- `oqpsk_tx` and `oqpsk_rx` (IEEE 802.15.4 O-QPSK PHY, 2450 MHz band,
  2026-12-25) are the same standard's other PHY beside `zb868_tx` and
  `zb868_rx`, which spread each bit to 15 chips on one pin at 300
  kchip/s. New: a 16-ary mapping (4 bits to one of 16 32-chip
  sequences), two pins for the I and Q chips, and 2 Mchip/s. The
  transmitter runs at the full rate on three threads, an I rail, a Q rail
  and a framer; the Q rail's tick grid is restarted 23 clocks after the
  I rail's, against a half-chip offset Tc of 22.73 clocks (0.27 clock
  long). The receiver correlates each symbol against all 16 sequences in
  firmware and so runs only at about a tenth of the chip rate (Tc = 212
  clocks): the real rate would need a hardware correlator, which Loom
  does not have. It does not check the FCS. Written from IEEE Std
  802.15.4-2006; pulse shaping and RF are off chip (headers of
  `oqpsk_tx.loom` and `oqpsk_rx.loom`).
- `flex_tx` and `flex_rx` (FLEX paging at 1600 bit/s, 2-level FSK, at
  baseband, written 2026-12-27 and added 2026-12-28) sit beside
  `pocsag_tx` and `pocsag_rx`, for the same reason: NRZ for an FSK
  transmitter's data input, here for its radio framing. FLEX's BCH(31,21)
  generator is POCSAG's, so the CRC unit makes and checks the words
  unchanged, with REV for FLEX's LSB-first order and `PAR` for parity;
  the receiver recovers the clock as `pocsag_rx` does. New: a block
  interleaver. The transmitter runs it on the air, reading bit b of the
  eight stored words with a barrel shift, so it keeps no interleaved
  copy, and sends the ten idle blocks from one stored word, odd words
  inverted. Sync 1 goes out MSB first and inverted, unlike the data
  words (a finding). The receiver de-interleaves block 0 only, decodes
  one numeric page to one short address and detects errors without
  correcting them. The standard (ARIB STD-43A / TIA-1074) is not free
  and was not read: written from multimon-ng's `demod_flex.c`,
  `gen_flex.c` and `bch.c`; figures found in only one source are marked
  unchecked. The model decoded multimon-ng's `flex_clean.raw` sample
  while it was written; that sample is not a test in this repository.
  Together the pair takes 503 of the 512 words (headers of
  `flex_tx.loom` and `flex_rx.loom`).

## F8. Video and display scan timing

A frame is a fixed schedule of lines, porches and sync pulses (or bit
planes and blanking), repeated forever, with the pixels or grey levels
timed inside it.

| Protocol | Programs | Added |
|---|---|---|
| HUB75 LED matrix | `hub75` | 2026-11-07 |
| VGA 640x480 at 60 Hz | `vga_sync`, `vga_bars` | 2026-11-07 |
| TI TLC5940 | `tlc5940_host` | 2026-11-07 |
| Monochrome composite video (NTSC-M timing) | `composite_ntsc` | 2026-11-08 |
| Line 21 closed captions on composite NTSC (the EIA/CEA-608 waveform) | `cc608_enc`, `cc608_dec` | 2026-12-23 |
| Vertical interval time code (VITC) on composite NTSC (line 14 / 277) | `vitc_enc` | 2026-12-23 |

- **First post-hardware:** `hub75` (2026-11-07, 12:11). No design target.
- **Idiom it needed first:** two threads splitting one interface. Thread 0
  shifts the next bit plane while thread 1 keeps the current one lit, with
  a two-flag handshake on the shared flags; both `OE` edges of every plane
  are deadline-latched so the 1:2:4 plane weights are exact to the clock;
  the frame buffer is 384 words of instruction memory through `LD`/`ST`
  (header of `hub75.loom`).
- **What later members reused:** the deadline-latched sync edges
  (`vga_sync`, `vga_bars`, citing `ws2812`). `tlc5940_host` is here for its
  4096-pulse grey-scale cycle and `BLANK` schedule; its data path is a
  clocked serial load (F2).
- `cc608_enc` and `cc608_dec` (line 21 closed captions on composite
  NTSC, 2026-12-23) are `composite_ntsc`'s raster with the line 21 data
  signal added on line 21 of field 1: a clock run-in of seven cycles,
  two 0 start bits and a 1, then two characters with odd parity, least
  significant bit first, every edge a deadline-latched write on the
  fractional tick, at 50 MHz, `composite_ntsc`'s clock. The decoder
  separates sync by pulse width, tells field 1 from field 2 with a timed
  edge wait and samples the cells from the H sync. Timings come from 47
  CFR 73.699 Figure 17 (the CFR sections are reserved now and were read
  in their last versions), the bit order from the Linux V4L2 documentation;
  CEA-608 is sold and was not read. The data and run-in are at 100 IRE,
  not 50 (the two-pin DAC has no 50 IRE level; a third resistor would be
  needed, and the board is unchanged), and the run-in is square. The
  encoder spills into thread 1's quarter; the decoder works on logic
  levels only, and no real television or decoder was tried (headers of
  `cc608_enc.loom` and `cc608_dec.loom`).
- `vitc_enc` (vertical interval time code on composite NTSC,
  2026-12-23) is `composite_ntsc`'s raster with a 90-bit VITC code word
  on line 14 of field 1 and line 277 of field 2: nine "1 0" sync bit
  pairs, each before 8 NRZ data bits at 115 times the line rate, the last
  group a CRC (X^8 + 1 over bits 0 to 81) computed in closed form, and a
  field flag. Unlike `cc608_enc` the word sits inside the vertical
  interval and goes out on both fields, and the program keeps the time,
  counting 30 frames a second with no drop frame from a host start time.
  Every edge is a deadline-latched write on the fractional tick, at 50
  MHz; the bit cell is a uniform 14 ticks, +1.13 percent, inside the 2
  percent window. The sources are ITU-R BR.780-2 (read from an archived
  copy), IS 12429 Part 2 Appendix A for the CRC and FFmpeg's reader;
  SMPTE 12M is sold and was not read. A VITC 1 is at 100 IRE, where
  BR.780-2 asks 70 to 90 (a third resistor would be needed), the rise
  time is not shaped, and the program spills into thread 1's quarter
  (header of `vitc_enc.loom`).

## F9. Parallel strobe and handshake

Several data lines change together and a strobe, a select line or a
three-wire handshake says when they are valid. Not serial at all.

| Protocol | Programs | Added |
|---|---|---|
| HD44780 LCD, 4-bit | `hd44780_4bit` | 2026-11-07 |
| Sega 6-button pad | `sega6_host`, `sega6_pad` | 2026-11-07 |
| Centronics printer port | `centronics_host`, `centronics_printer` | 2026-11-07 |
| IEEE 488 (GPIB) | `gpib_device` | 2026-11-07 |

- **First post-hardware:** `hd44780_4bit` (2026-11-07, 01:38). No design
  target.
- **Idiom it needed first:** a parallel port with turnaround. The `OUT`
  and `IN` pin groups (built so `spi_master` can change three pins in one
  slot) put a nibble on D4..D7 and read one back in one slot; `OEP`, the
  per-pin output enable, hands the four pins to the LCD for the busy-flag
  read, the turnaround `swd_master` does on one pin, four pins wide
  (header of `hd44780_4bit.loom`).
- **What later members reused:** the grouped pins. The Centronics and GPIB
  programs add the handshakes themselves (strobe, BUSY and nACK; the
  three-wire source and acceptor handshake), and `sega6_pad` is a
  multiplexer that counts `TH` pulses with a timeout.

## F10. Multi-phase motion signals

Two or three levels whose order of change is the information: no frame,
no bit and no clock.

| Protocol | Programs | Added |
|---|---|---|
| Quadrature encoder | `quad_decoder`, `quad_generator` | 2026-11-03 |
| BLDC six-step commutation | `bldc_6step` | 2026-11-07 |
| STEP/DIR stepper driver input (A4988 type) | `stepper_step_dir` | 2026-11-08 |

- **First post-hardware:** `quad_decoder` and `quad_generator`
  (2026-11-03). No design target.
- **Idiom it needed first:** the program counter as the state. Each
  quadrature state is a two-instruction `JP` poll loop, so a transition
  costs no table look-up, and the count lives in a data-memory word the
  host can read (header of `quad_decoder.loom`). `quad_generator` found the
  early staged edge after a short `SETD` (`firmware/PORTING.md` section 5).
- **What later members reused:** the edge-counting and interval idioms,
  cited outside the family by `em4100_tag`, `cppm_rx` and `bell202_demod`.
  `bldc_6step` adds a commutation table, a PWM schedule with dead time and
  an invalid-state trip.

## F11. Shared bus with arbitration, collision or token

Several nodes may start at once. A node reads back what it sends and
stops when it loses (bitwise arbitration), backs off on a collision, or
waits for a token.

| Protocol | Programs | Added |
|---|---|---|
| CAN 2.0A (design target) | `can_loopback` | 2026-09-24 |
| KNX TP1 | `knx_device` | 2026-11-05 |
| HDMI-CEC | `cec_initiator`, `cec_follower` | 2026-11-07 |
| SAE J1708 | `j1708_node` | 2026-11-07 |
| SAE J1850 VPW | `j1850_vpw` | 2026-11-07 |
| BACnet MS/TP | `mstp_master` | 2026-11-07 |
| ISO/IEC 14443 Type A (NFC-A), 106 kbit/s, cascade level 1, at baseband | `nfca_card`, `nfca_reader` | 2026-11-27 |
| LocoNet (Digitrax), CSMA/CD on one open-collector wire | `loconet_node` | 2026-12-18 |
| PJON over SoftwareBitBang (PJDL mode 1), one wire with a pull-down | `pjon_node` | 2026-12-18 |
| SAE J1850 PWM (41.6 kbit/s, a differential pair) | `j1850_pwm` | 2026-12-18 |
| Apple LocalTalk (LLAP, FM-0 at 230.4 kbit/s, CSMA/CA) | `ltalk_node`, `ltalk_send` | 2026-12-21 |
| CAN FD with bit-rate switching (Bosch CAN FD 1.0 frame), a transmitter, and a receiver at up to 541 kbit/s data | `canfd_tx`, `canfd_rx` | 2026-12-24 (the receiver 2026-12-25) |
| NEC IEBus as Toyota's AVC-LAN runs it (mode 1, a 39 us bit) | `iebus_node` | 2026-12-24 |
| eBUS, the heating-system bus (2400 bit/s UART characters, arbitration on the address byte after SYN) | `ebus_master`, `ebus_slave` | 2026-12-26 |

- **First post-hardware:** `knx_device` (2026-11-05).
- **Idiom it needed first:** arbitration with no bit engine. KNX's 0 is a
  short pulse inside the bit and a 1 is no pulse; `knx_device.loom` reads
  back every 1 it sends and stops at the first it loses, on the M2 core
  only (pin groups, timed waits, `NOW`, `PAR`). Its header says where it is
  weaker than a dedicated transceiver: one sample per bit, no pulse-width
  rejection.
- **What later members reused:** read-back arbitration (`cec_initiator`,
  `j1850_vpw`, and `j1708_node`, which finds a collision bit by bit and
  waits a priority-dependent idle time); `cec_*` also take the `OD_MASK`
  read-back of `dht22_host`. `mstp_master` is the one token-passing
  member. By line coding CEC and J1850 VPW are pulse-width codes (F6) and
  J1708 and MS/TP are UART characters (F1); they are here because
  arbitration or bus access was the new work. `loconet_node` (LocoNet,
  2026-12-18) is the same kind: 8N1 characters at 60 us a bit on one
  open-collector wire, every bit read back in its middle as it is sent.
  Its nearest relative is `j1708_node`, which also finds a collision
  bit by bit and waits an idle time that depends on its priority.
  LocoNet adds a 15-bit break on a collision, which every receiver takes
  as the end of a bad message, and a priority delay lowered by one bit
  time after each collision, at least 25 attempts. CAN (`can_loopback`)
  also reads back every bit, but there the loser stops sending and the
  winner's frame goes on; on LocoNet the node that sees the difference
  breaks the line, the other sender then sees a collision too, and both
  try again. By application LocoNet's neighbour is NMRA DCC
  (`dcc_station`, `dcc_decoder`, F6), the other model-railway protocol
  here (header of `loconet_node.loom`).
- `pjon_node` (PJON over SoftwareBitBang, 2026-12-18) is here for its
  bus access too: one wire with a pull-down that any node drives high
  while it sends, and a node starts only after the line has been low
  for 550 us. Unlike LocoNet it does not read back its bits or detect a
  collision, and it has no random back-off, so two Loom nodes ready
  together collide. Each byte starts with a synchronization pad whose
  falling edge restarts the receiver's tick (the tick restart built for
  UART receivers), and a receiver answers a packet at once with a
  synchronous acknowledgement inside a window the sender keeps busy.
  Its nearest relatives are 1-Wire (`onewire_master`, F4), one wire
  with timed slots but a single master, LIN (`lin_master`, F1), and
  `loconet_node` (header of `pjon_node.loom`).
- `j1850_pwm` (SAE J1850 PWM, Ford's OBD-II bus, 2026-12-18) is a new
  protocol beside `j1850_vpw`: a different physical layer (a
  differential pair, a fixed 24 us bit that always starts with a rising
  edge, a 1 active 8 us and a 0 active 16 us), sharing only VPW's CRC-8
  and the frame idea. It is here for the same reason as VPW: it reads
  the bus after its own short pulse and stops at the first bit it
  loses, and it follows the earliest rising edge on the bus so two
  senders stay in one bit grid. One `OUT` on a two-pin output group
  writes BUS+ and its complement BUS- in one slot, and one copy of the
  code serves two nodes. SAE J1850 was not read; its transmit
  tolerances and the in-frame response timing are unchecked (header of
  `j1850_pwm.loom`).
- `ltalk_node` and `ltalk_send` (Apple LocalTalk, 2026-12-21) are here
  for their bus access: LLAP's CSMA/CA. `ltalk_send` waits for a quiet
  line for the 400 us interdialog gap and a random number of 100 us
  slots, deferring to any transition, sends a synchronization pulse and
  a lapRTS, takes a lapCTS within the 200 us interframe gap, and backs
  off on a presumed collision; `ltalk_node` answers a lapRTS or lapENQ
  inside that gap. By line coding the pair is F5: FM-0 (a transition at
  every cell boundary, one more in mid-cell for a 0) with SDLC framing.
  It sends FM-0 through the NRZI encoder (built for USB) as half-bit
  pairs (0, b), decodes it by restarting the tick on every cell boundary
  and rewriting `INV` each bit so that `SHI` returns the bit, and reuses
  `hdlc_loopback`'s FCS handling and ones count. The sender takes at
  most 44 data octets, and the two do not load together (headers of
  `ltalk_node.loom` and `ltalk_send.loom`).
- **NFC-A brought a second idiom: a collision seen by the receiver
  inside a bit, and anticollision by splitting.** Two cards that answer
  different bits in Manchester put the subcarrier in both halves of that
  bit, which is no legal symbol. `nfca_reader` counts the subcarrier's
  high runs in each half-bit window and calls a bit with subcarrier in
  both halves a collision. It keeps the bits below it, takes a 1 there
  and resends ANTICOLLISION with NVB one bit longer, until one card is
  left; then SELECT. `nfca_card` answers only when the reader's prefix
  matches its UID. This is not the read-back of the other members, nor
  of `adb_device` (F4): there the sender reads its own bit back on a
  shared line and the loser stops. Here no card sees the collision; the
  reader finds where the population splits. A first version counted
  edges and missed them when two cards answered at the two ends of the
  FDT window (their ORed wave has a 9.5-clock low gap); the reader counts
  high runs with `WAITP` instead. By line coding the card is F5
  (Manchester on a subcarrier, like `gen2_tag`) and the reader's pauses
  are modified Miller; the pair is here because the anticollision was
  the new work (headers of `nfca_card.loom` and `nfca_reader.loom`).
- `canfd_tx` (CAN FD with bit-rate switching, 2026-12-24) is here because
  CAN is: `can_loopback`, the design target, is in this family. It does
  no arbitration, though, and no bit monitoring, so it needs a free bus.
  It builds the whole frame in software before the first bit (the
  dynamic stuffing, a CRC-17 or CRC-21 over the stuff bits, which the
  16-bit CRC unit cannot do, the CRC field's fixed stuff bits, the DLC
  codes 9 to 15), then sends the arbitration field through the CAN
  stuffer of the bit engine and the rest from data memory, switching to
  the data bit rate at BRS's sample point and back at the CRC
  delimiter's with an absolute `TD`. 500 kbit/s with 2 Mbit/s is tested;
  the fastest data rate is 2.27 Mbit/s. Written from Bosch's CAN FD
  specification 1.0 (non-ISO CAN FD); ISO 11898-1:2015 was not read and
  ISO frames are not sent. Error frames and extended identifiers are not
  done; it runs alone (header of `canfd_tx.loom`).
- `canfd_rx` (the CAN FD receiver, 2026-12-25) receives the same frames
  in one thread. New: the ACK decided inside the CRC delimiter from a
  CRC-17 kept bit by bit in software with the stuff bits in it (the
  register as two parts, so a step is one `ADD` and one `OR`, 9 slots a
  bit), the bit engine's CAN destuffer counting the data bits, and a
  hard sync on SOF only (no resynchronisation; the clock tolerance was
  not measured). The fixed stuff bits and the CRC delimiter are checked,
  and the ACK is sent only for a good frame. Proved at up to 541 kbit/s
  data with 270.5 kbit/s arbitration at 45.45 MHz; 500 kbit/s with
  250 kbit/s is tested on the model. A finding: one thread does not
  reach the real 2 Mbit/s; the earlier estimate of about 870 kbit/s left
  out the byte store and the counter reload. CRC-21 frames (DLC 11 to
  15) are received but their CRC is not checked and they are never
  acknowledged. A three-thread design for the full rate came to about
  910 words of the 512 by count and was not finished. It cannot be
  loaded with `canfd_tx`, so its tests play the reference model's
  transmitter (header of `canfd_rx.loom`).
- `iebus_node` (NEC IEBus as Toyota's AVC-LAN runs it, 2026-12-24) is
  closest to `j1850_pwm`: a fixed bit whose value is how long the bus is
  driven, so a 0 dominates, and arbitration by reading the bus. New
  against it: a frame of fields (broadcast bit, master and slave
  addresses, control, length, data), each with even parity and an
  acknowledge bit the receiver drives; and a loser of the arbitration
  that becomes a receiver of the winner's frame in the same bit loop and
  acknowledges it if addressed. One copy of the code runs two units on
  threads 0 and 2 through a one-pin output group. The sources give NEC
  mode 1 for AVC-LAN. The frame is from the Renesas SH7262/SH7264
  hardware manual, section 21, and NEC's uPD6708 and uPD72042B data
  sheets; no NEC or Renesas document read gives the bit timing, which
  comes from published measurements of Toyota buses and is unchecked.
  Weaker than a NEC controller in five ways: no retry after a lost
  arbitration, no resend of a NAKed byte, slave writes only, at most 32
  data bytes, one sample a bit. The RTL ran a scaled bit, the real 39 us
  only on the model (header of `iebus_node.loom`).
- `ebus_master` and `ebus_slave` (eBUS, the two-wire bus of European
  heating systems, 2026-12-26) are UART characters at 2400 bit/s on a bus
  whose LOW is dominant, sent on the deadline grid as `j1708_node` sends
  them, and sit beside it and `loconet_node`, the other UART-based
  multi-master buses here. New against them: arbitration on one byte at
  a fixed moment, the address sent 4305.6 us after a SYN character's
  start edge (the specification's tightest window is 4300 to 4314.38 us),
  each 1 read back at its middle and the bus let go at the first 0 that
  comes back, as a CAN node does; byte expansion so that AAh (SYN) never
  appears inside a telegram; ACK and NACK with one repetition; and a
  CRC-8 that is byte-wise and MSB first while the characters go LSB
  first. The programs run the CRC unit (built for the bit-serial CRCs of
  USB, CAN and SMBus) as a byte divider, which gives ebusd's step
  crc = T[crc] ^ symbol, checked against ebusd's test vector and the
  captures. Written from the eBUS Specification V1.3.1, read from a
  public mirror; the application-layer document was not found and is not
  needed. Two telegrams captured on a real bus, from the ebusd wiki, are
  reproduced symbol for symbol, and two Loom masters on threads 0 and 2
  arbitrate (10h beats 31h). Cuts made to fit two masters in 512 words:
  no lock counter, the host states the telegram type, any answer but ACK
  is a NACK, stop bits are not checked. The programs do not watch the
  bus while loading a telegram or reporting and resync after ten idle
  bit times; who sends SYN after a failed telegram is not specified, so
  AUTO-SYN ends it. Threads 1 and 3 must not run. The RTL ran 384
  clocks a bit, the real 2400 bit/s on the model (headers of
  `ebus_master.loom` and `ebus_slave.loom`).

## F12. Two-thread bridges and live reprogramming

Not a line discipline: two protocols from the families above on two
threads, with the data handed between threads and no host in the path;
and one thread replacing its own program while the others run.

| Program | Joins | Added |
|---|---|---|
| `bridge_uart_dmx` | UART (F1) to DMX512 (F1) | 2026-11-03 |
| `hot_swap_dshot` | live reprogramming of one thread (DShot, F6) | 2026-11-03 |
| `bridge_wiegand_uart` | Wiegand (F6) to UART (F1) | 2026-11-03 |
| `bridge_ir_ws2812` | NEC infrared (F6) to WS2812 (F6) | 2026-11-03 |
| `bridge_dshot_uart` | DShot telemetry (F6) to UART (F1) | 2026-11-05 |
| `bridge_sbus_servo` | S.BUS (F1) to servo pulses (F6) | 2026-11-05 |
| `bridge_uart_irda` | UART (F1) to IrDA SIR (F1) | 2026-11-07 |
| `bridge_uart_lcd` | UART (F1) to HD44780 (F9) | 2026-11-07 |
| `bridge_uart_baudot` | UART (F1) to Baudot (F1) | 2026-11-07 |
| `bridge_nmea_lcd` | NMEA 0183 over UART (F1) to HD44780 (F9) | 2026-11-07 |

- **First:** `bridge_uart_dmx` (2026-11-03).
- **Idiom it needed first:** a hand-off between threads with no host. Each
  thread runs its own bit engine in manual mode, and the received frame
  passes to the transmitting thread through triple-buffered data memory
  (`LD`/`ST`); thread 1 is `dmx_controller.loom` with its `INQ` replaced by
  the buffers and thread 0 is `uart_rx.loom`'s receiver (header of
  `bridge_uart_dmx.loom`; `firmware/PORTING.md` section 7).
  `hot_swap_dshot` needed the other one: thread 3 takes a new program
  through its `INQ` and writes it over itself with `ST` while threads 0 to
  2 keep running; the swap is cooperative (`docs/CAPABILITY.md`,
  Reprogramming).
- **What later members reused:** the later bridges cite the programs they
  are built from (`bridge_sbus_servo` thread 0 is `sbus_rx`;
  `bridge_uart_irda` cites `uart_rx` and `irda_sir_tx`);
  `bridge_dshot_uart` cites `bridge_wiegand_uart`, `bridge_uart_baudot`
  cites `bridge_uart_dmx`, and `bridge_nmea_lcd` cites `bridge_uart_lcd`.

## Families with one or two members

F10 (multi-phase motion) has two protocols and three programs, and
`bldc_6step` is the only motor-drive program. F8 (video and display) has
six protocols, and `tlc5940_host` is there for its grey-scale schedule
rather than a raster. F3 has six post-hardware protocols (TM1637, the
Commodore serial bus, MIPI I3C Basic, the Amiga keyboard link, the
IBM PC/XT keyboard link and the TI graphing-calculator link) beside
the two design targets, and in F9 GPIB
has only the device side. These families show that the discipline is in
reach, not that it has been explored in depth. Five transmitters in F7
(`dtmf_gen`, `wspr_tx`, `psk31_tx`, `feldhell_tx`, `sstv_m1`) have no
receiver: Loom's input is a digital pin, and decoding audio tones beyond
counting edges (as `bell202_demod` and `kcs_dec` do) is not attempted.

## Near-duplicates

Some programs are close to others, and a reader should not count them as
separate kinds of work. `vga_bars` and `vga_sync` share the 640x480
timing; `vga_bars` adds the colour picture. `callerid_gen` and
`callerid_rx` are Bell 202 FSK with a message layer on top, the oscillator
copied from `bell202_mod`; `kcs_enc` and `kcs_dec` are the same edge-timed
FSK at other tones. `ax25_tx` and `ax25_rx` compose HDLC with Bell 202 on
two threads, and `g3ruh_tx` and `g3ruh_rx` keep their link layer and HDLC
logic and add a scrambler. `ir_sirc_tx`, `lego_pf_tx` and `ir_rc_tx` reuse the NEC
carrier and differ in the code they key. `dshot_bidir` extends `dshot_tx`,
`hot_swap_dshot` reuses it, and `rdm_responder` extends `dmx_fixture`.
`bridge_uart_lcd` and `bridge_nmea_lcd` share the LCD thread. Among the
design targets, `uart_hello` is the M1 acceptance program and repeats
`uart_tx`'s framing. Much of F1 (Modbus RTU, IEC 62056-21, MDB, SDI-12, CRSF, MIDI, S.Port, ccTalk, SIO, M-Bus, PROFIBUS DP, UPDI, DF1, DNP3, UBX, IEC 101, OSDP)
is the same UART bit timing with a different frame and link layer above
it: real protocols with their own timing rules (silences, breaks, a
ninth bit), but not a new line discipline.

## Recounting

The family and protocol lists above were checked by a script against
`ls firmware/*.loom` at `15c77bd`: 165 files, each in exactly one family
and one protocol row, none missing, none listed twice. A program added
later belongs in one row of one table, and the summary's counts change
with it.

Added 2026-11-08 at 7f22b58 (four programs, three protocols):
`composite_ntsc` (F8), `spdif_tx` (F5: biphase mark through the bit
engine's NRZI coder, at the edge of the slot rate) and `i3c_controller`
with `i3c_target` (F3). 169 files, each still in exactly one row.

Added 2026-11-08 at f3935ae (three programs, two protocols):
`tenbaset_link` with `tenbaset_link_rx` (F6: the 100 ns link pulses of
10BASE-T and the pulse-position code of an auto-negotiation burst; data
at 10 Mbit/s is out of firmware's reach, `docs/CAPABILITY.md`) and
`stepper_step_dir` (F10: STEP pulses on the deadline-latched write, the
worked example of `docs/TRY_IT.md`). 172 files, each still in exactly one
row.

Outside the count (2026-11-13, main 060094f): `eth_tx`, 10BASE-T
Ethernet frames (IEEE 802.3 clause 14). It is not a design target and not
a program for the unchanged RTL: it drives the Ethernet serializer that
D-036 added after the 157 post-hardware programs were written
(`docs/ETHERNET.md`). The serializer does the preamble, the Manchester
line code (F5's discipline), the CRC-32 and the end-of-frame idle; the
program feeds the frame bytes, pads short frames, keeps the interframe gap
and sends the link pulses between frames with `tenbaset_link`'s idiom.

Also outside the count (2026-11-24, main 205ac17): `hc595_seg7`, a
74HC595 driving a 7-segment digit. A fresh agent playing a judge wrote it
on 2026-11-19 from `docs/TRY_IT.md` and `firmware/PORTING.md` alone, on
the 19a5513 RTL rather than fdd16ef, so it is not one of the 157. Its
discipline is F2's (SER and SRCLK on staged writes, then an RCLK latch);
no new idiom was needed. W-126 checked its
datasheet figures (TI SCLS041J section 6.6) and made it clean under
`loomasm --staged-edges`.
174 files.

Added 2026-11-25 at main cd4c2e5 (two programs, one protocol, in the
count): `mfm_write` and `mfm_read` (F5: IBM System/34 double-density
floppy). They were written on 2026-11-24 on the 19a5513 RTL, like
`hc595_seg7`, but under the same rules as the 157 (the reference model
written from the data sheet, never from the firmware, and timed from the
first line, `docs/FLEXIBILITY.md`), for a protocol Loom was not designed
for. So they count with the post-hardware programs: 159 of them, 157 on
fdd16ef's RTL and two on 19a5513's, which runs those 157 unchanged.
`hc595_seg7` stays outside: it was a test of the guide, not a timed
D-035 item. 176 files, 174 of them in exactly one row.

Added 2026-11-25 at main d6545f2 (two programs, one protocol, in the
count): `gen2_tag` and `gen2_reader` (F5: EPC Gen2 UHF RFID, ISO/IEC
18000-63, at baseband: the chip sees the reader's demodulated envelope
and drives a backscatter switch; there is no RF on it). Written on
2026-11-25 on the 19a5513 RTL under the same rules as the MFM pair, so
they count: 161 post-hardware programs, 157 on fdd16ef's RTL and four on
19a5513's. 178 files, 176 of them in exactly one row.

Added 2026-11-26 at main 2e0f83d and 13c1c11 (four programs, two
protocols, in the count): `zb868_tx` and `zb868_rx` (F7: the IEEE
802.15.4 BPSK PHY in the 868 MHz band, chips at baseband) and `rds_enc`
and `rds_dec` (F5: RDS/RBDS biphase at baseband, no 57 kHz subcarrier).
Written on 2026-11-26 on the 19a5513 RTL under the same rules as the MFM
and EPC Gen2 pairs, so they count: 165 post-hardware programs, 157 on
fdd16ef's RTL and eight on 19a5513's. 182 files, 180 of them in exactly
one row.

Added 2026-11-27 at main 0462a35 (two programs, one protocol, in the
count): `nfca_card` and `nfca_reader` (F11: ISO/IEC 14443 Type A,
106 kbit/s, cascade level 1, at baseband: no 13.56 MHz carrier).
Written on 2026-11-26/27 on the 19a5513 RTL under the same rules as the
MFM, EPC Gen2, IEEE 802.15.4 and RDS pairs, so they count: 167
post-hardware programs, 157 on fdd16ef's RTL and ten on 19a5513's. 184
files, 182 of them in exactly one row.

Outside the count (2026-12-15, main 033939f, the submission): `eth_rx`
and `eth_echo`, which drive the Ethernet receiver D-037 added
(`docs/ETHERNET.md`). Like `eth_tx`, they were written for the block
they drive, so they are not evidence for reprogramming. The receiver
recovers the clock, decodes the Manchester code (F5's discipline),
finds the frame start and checks the CRC-32; `eth_rx` moves the words
to a buffer in data memory and reports each frame's length and status,
and `eth_echo` joins `eth_rx`'s loop to `eth_tx`'s feed on two threads
and sends every good frame back. 186 files, 182 of them in exactly one
row.

Added 2026-12-16 at main 2fcc25d, f95266d, ff0fcdf and 33d8d47 (seven
programs, three new protocols, in the count): `crsf_rx` and `crsf_tx`
(F1: CRSF, the UART link between a radio-control receiver and a flight
controller), `spdif_rx` (F5: the receiver for the S/PDIF row, which had
only `spdif_tx`; a program, not a new protocol), `midi_in` and
`midi_out` (F1: MIDI 1.0) and `iso7816_card` and `iso7816_reader` (F1:
ISO/IEC 7816-3 T=0). Written on 2026-12-15/16 on the RTL of the
submission, 033939f (`src/` unchanged at all four commits), under the
same rules as the 157, so they count: 174 post-hardware programs, 157 on
fdd16ef's RTL, ten on 19a5513's and seven on 033939f's. 193 files, 189 of
them in exactly one row.

Added 2026-12-17 at main 03fb11f and 232f508 (three programs, one new
protocol, in the count): `ps2_device` (F3: the device side of the PS/2
row, whose `ps2_host` is a design target; a program, not a new
protocol) and `sport_sensor` and `sport_poller` (F1: FrSky S.Port, the
telemetry wire of FrSky radio-control receivers). Written on 2026-12-16
on the RTL of the submission, 033939f (`src/` unchanged at both
commits), under the same rules as the 157, so they count: 177
post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and ten
on 033939f's. 196 files, 192 of them in exactly one row.

Added 2026-12-17 at main abfb6fa and 82db5ed (four programs, two new
protocols, in the count): `cctalk_host` and `cctalk_device` (F1:
ccTalk, the bus between a gaming or vending machine and its coin and
note acceptors) and `sio_device` and `sio_computer` (F1: the Atari 8-bit
SIO bus). Written on 2026-12-17 on the RTL of the submission, 033939f
(`src/` unchanged at both commits), under the same rules as the 157, so
they count: 181 post-hardware programs, 157 on fdd16ef's RTL, ten on
19a5513's and fourteen on 033939f's. 200 files, 196 of them in exactly
one row.

Added 2026-12-17 at main cdbcb95 and c95914e (four programs, two new
protocols, in the count): `amiga_kbd` and `amiga_host` (F3: the Amiga
keyboard link, a keyboard and the computer's side) and `mbus_master`
and `mbus_meter` (F1: M-Bus, the bus between a meter-reading master and
heat, water, gas and electricity meters). Written on 2026-12-17 on the
RTL of the submission, 033939f (`src/` unchanged at cdbcb95 and
c95914e), under the same rules as the 157, so they count: 185
post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and
eighteen on 033939f's. 204 files, 200 of them in exactly one row.

Added 2026-12-18 at main 763f54e and 1f9cfea (three programs, two new
protocols, in the count): `profibus_master` and `profibus_slave` (F1:
the data link layer of PROFIBUS DP, the fieldbus between a PLC and its
remote I/O) and `loconet_node` (F11: LocoNet, Digitrax's model-railway
bus; one program is one node). Written on 2026-12-17 on the RTL of the
submission, 033939f (`src/` unchanged at 763f54e and 1f9cfea), under the
same rules as the 157, so they count: 188 post-hardware programs, 157 on
fdd16ef's RTL, ten on 19a5513's and 21 on 033939f's. 207 files, 203 of
them in exactly one row.

Added 2026-12-18 at 1cfe920 and 63939c5 (four programs, two new
protocols, in the count): `xt_kbd` and `xt_host` (F3: the IBM PC/XT
keyboard link, a keyboard and the computer's side) and `mm_central` and
`mm_decoder` (F6: Maerklin-Motorola, the older digital model-railway
track format, a central unit and a locomotive decoder). Written on
2026-12-18 on the RTL of the submission, 033939f (`src/` unchanged at
1cfe920 and 63939c5), under the same rules as the 157, so they count:
192 post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and
25 on 033939f's. 211 files, 207 of them in exactly one row.

Added 2026-12-18 at 24b9914 and 5f3a91e (two programs, two new
protocols, in the count): `pjon_node` (F11: a node on PJON's
SoftwareBitBang one-wire multi-master bus) and `hart_master` (F7: a
HART master, its command sent as Bell 202 FSK and its answer read from
an external demodulator). Written on 2026-12-18 on the RTL of the
submission, 033939f (`src/` unchanged at 24b9914 and 5f3a91e), under
the same rules as the 157, so they count: 194 post-hardware programs,
157 on fdd16ef's RTL, ten on 19a5513's and 27 on 033939f's. 213 files,
209 of them in exactly one row.

Added 2026-12-18 at 1d260c7, 961b155 and f25bf1f (four programs, three
new protocols, in the count): `j1850_pwm` (F11: an SAE J1850 PWM node,
Ford's OBD-II bus; one copy of the code serves two nodes),
`opentherm_master` and `opentherm_slave` (F5: OpenTherm, the thermostat
to boiler link) and `tilink_node` (F3: one end of the TI
graphing-calculator link). Written on 2026-12-18 on the RTL of the
submission, 033939f (`src/` unchanged at 1d260c7, 961b155 and f25bf1f),
under the same rules as the 157, so they count: 198 post-hardware
programs, 157 on fdd16ef's RTL, ten on 19a5513's and 31 on 033939f's.
217 files, 213 of them in exactly one row.

Added 2026-12-19 at 30714e6, 7069c27 and a726022 (six programs, three
new protocols, in the count): `asi_master` and `asi_slave` (F5:
AS-Interface, the actuator-sensor bus), `psx_pad` and `psx_host` (F2:
the PlayStation controller link) and `pulse_dial_tx` and
`pulse_dial_rx` (F6: rotary pulse dialing). Written on 2026-12-19 on
the RTL of the submission, 033939f (`src/` unchanged at 30714e6,
7069c27 and a726022), under the same rules as the 157, so they count:
204 post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and
37 on 033939f's. 223 files, 219 of them in exactly one row. The same
night 7e69c73 corrected the frame check of `mbp_tx` and `mbp_rx` (F5,
IEC 61158-2 MBP) from CRC-CCITT to the IEC 61158-2 polynomial 0x1DCF;
no program was added and their row is unchanged.

Added 2026-12-19 at fb2750a and 8ad549c (four programs, two new
protocols, in the count): `somfy_tx` and `somfy_rx` (F5: Somfy RTS, at
baseband) and `m0110_kbd` and `m0110_host` (F3: the Macintosh M0110
keyboard link). Written on 2026-12-19 on the RTL of the submission,
033939f (`src/` unchanged at fb2750a and 8ad549c), under the same rules
as the 157, so they count: 208 post-hardware programs, 157 on
fdd16ef's RTL, ten on 19a5513's and 41 on 033939f's. 227 files, 223 of
them in exactly one row.

Added 2026-12-19 at 22d3ac6 and 3168148 (three programs, two new
protocols, in the count): `updi_host` (F1: the Microchip UPDI
programmer; its target is a model only) and `oregon_tx` and `oregon_rx`
(F5: Oregon Scientific v2.1, at baseband). Written on 2026-12-19 on the
RTL of the submission, 033939f (`src/` unchanged at 22d3ac6 and
3168148), under the same rules as the 157, so they count: 211
post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and 44
on 033939f's. 230 files, 226 of them in exactly one row.

Added 2026-12-19 at 3a5ab61 and 2513e18 (three programs, two new
protocols, in the count): `bell103_orig` and `bell103_answer_rx` (F7:
Bell 103, the originate band) and `df1_node` (F1: Allen-Bradley DF1
full duplex). Written on 2026-12-19 on the RTL of the submission,
033939f (`src/` unchanged at 3a5ab61 and 2513e18), under the same rules
as the 157, so they count: 214 post-hardware programs, 157 on fdd16ef's
RTL, ten on 19a5513's and 47 on 033939f's. 233 files, 229 of them in
exactly one row.

Added 2026-12-19 at 819dd09 (one program, one new protocol, in the
count): `wwvb_gen` (F6: the WWVB time code). Written on 2026-12-19 on
the RTL of the submission, 033939f (`src/` unchanged at 819dd09), under
the same rules as the 157, so it counts: 215 post-hardware programs, 157
on fdd16ef's RTL, ten on 19a5513's and 48 on 033939f's. 234 files, 230
of them in exactly one row.

Added 2026-12-19 at 4845cd9, corrected at 7362eb3 (one program, one new
protocol, in the count): `hpil_device` (F5: HP-IL, the Hewlett-Packard
Interface Loop). Written on 2026-12-19 on the RTL of the submission,
033939f (`src/` unchanged at 7362eb3), under the same rules as the 157,
so it counts: 216 post-hardware programs, 157 on fdd16ef's RTL, ten on
19a5513's and 49 on 033939f's. 235 files, 231 of them in exactly one
row.

Added 2026-12-21 at 1c4f278, 4f2a4de and 98396ba (six programs, three
new protocols, in the count): `ltalk_node` and `ltalk_send` (F11: Apple
LocalTalk), `maple_host` and `maple_dev` (F2: the Sega Dreamcast Maple
bus) and `zwave_tx` and `zwave_rx` (F7: Z-Wave, at baseband). Written on
2026-12-20 and 2026-12-21 on the RTL of the submission, 033939f (`src/`
unchanged at 2ef0fe0, the merge of the three), under the same rules as
the 157, so they count: 222 post-hardware programs, 157 on fdd16ef's
RTL, ten on 19a5513's and 55 on 033939f's. 241 files, 237 of them in
exactly one row.

Added 2026-12-21 at 2848adb and 3c9206a (three programs, two new
protocols, in the count): `sd_host` (F2: an SD memory card host in SD
bus mode) and `disk2_write` and `disk2_read` (F5: the Apple II Disk II
track format). Written on 2026-12-21 on the RTL of the submission,
033939f (`src/` unchanged at ac3e128, which holds both), under the same
rules as the 157, so they count: 225 post-hardware programs, 157 on
fdd16ef's RTL, ten on 19a5513's and 58 on 033939f's. 244 files, 240 of
them in exactly one row.

Added 2026-12-21 at 60b7a0c and 5a73833 (three programs, two new
protocols, in the count): `nexa_tx` and `nexa_rx` (F6: the Nexa /
HomeEasy self-learning remote at baseband) and `adsb_rx` (F6: Mode S /
ADS-B replies at baseband). Written on 2026-12-21 on the RTL of the
submission, 033939f (`src/` unchanged at d0fc792, which holds both),
under the same rules as the 157, so they count: 228 post-hardware
programs, 157 on fdd16ef's RTL, ten on 19a5513's and 61 on 033939f's.
247 files, 243 of them in exactly one row.

Added 2026-12-21 at ea06a85 and 549d288 (four programs, two new
protocols, in the count): `a717_tx` and `a717_rx` (F5: the ARINC 717
flight data recorder link) and `c64tape_save` and `c64tape_load` (F6:
the Commodore 64 Datasette tape format). Written on 2026-12-21 on the
RTL of the submission, 033939f (`src/` unchanged at 767c0f4, which
holds both), under the same rules as the 157, so they count: 232
post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and 65
on 033939f's. 251 files, 247 of them in exactly one row.

Added 2026-12-22 at 321cd42, b5f7282 and 473194b (five programs, three
new protocols, in the count): `eth_ping` (F5: an IPv4 station that
answers ARP and ping over 10BASE-T), `fdxb_tag` and `fdxb_reader` (F5:
FDX-B animal identification) and `gbprinter_dev` and `gbprinter_host`
(F2: the Game Boy Printer and the console's side of the link port).
Written on 2026-12-22 on the RTL of the submission, 033939f (`src/`
unchanged at 3d60ac6, which holds all three), under the same rules as
the 157, so they count: 237 post-hardware programs, 157 on fdd16ef's
RTL, ten on 19a5513's and 70 on 033939f's. `eth_ping` drives the
Ethernet blocks, like `eth_tx`, `eth_rx` and `eth_echo`, but it was not
written with them: it was written after the submission, with no change
to the RTL, for protocols Loom was not designed for, so it is in the
count and they are not. 256 files, 252 of them in exactly one row.

Added 2026-12-23 at 7f2751e and ec91572 (four programs, two new
protocols, in the count): `cc608_enc` and `cc608_dec` (F8: line 21
closed captions on composite NTSC) and `flexray_tx` and `flexray_rx`
(F1: FlexRay frame coding at 2.5 Mbit/s). Written on 2026-12-23 on the
RTL of the submission, 033939f (`src/` unchanged at 00b6929, which holds
both), under the same rules as the 157, so they count: 241
post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and 74
on 033939f's. 260 files, 256 of them in exactly one row.

Added 2026-12-23 at aeba092 and 8b596ff (four programs, two new
protocols, in the count): `nfcv_card` and `nfcv_reader` (F6: ISO/IEC
15693, NFC-V vicinity cards at baseband) and `srxl2_device` and
`srxl2_master` (F1: Spektrum SRXL2). Written on 2026-12-23 on the RTL of
the submission, 033939f (`src/` unchanged at 29ee426, which holds both),
under the same rules as the 157, so they count: 245 post-hardware
programs, 157 on fdd16ef's RTL, ten on 19a5513's and 78 on 033939f's.
264 files, 260 of them in exactly one row.

Added 2026-12-23 at a1bd7dd and 7c08c82 (two programs, two new
protocols, in the count): `qspi_flash` (F2: a quad-SPI NOR flash
reader) and `usbpd_sink` (F5: a USB Power Delivery sink on the CC
wire). Written on 2026-12-23 on the RTL of the submission, 033939f
(`src/` unchanged at b61e193, which holds both), under the same rules as
the 157, so they count: 247 post-hardware programs, 157 on fdd16ef's
RTL, ten on 19a5513's and 80 on 033939f's. 266 files, 262 of them in
exactly one row.

Added 2026-12-23 at d0495e8 and 1046f2c (three programs, two new
protocols, in the count): `vitc_enc` (F8: vertical interval time code on
composite NTSC) and `msf_gen` and `msf_rx` (F6: the MSF time code at
baseband). Written on 2026-12-23 on the RTL of the submission, 033939f
(`src/` unchanged at 3bf8b7b, which holds all three), under the same
rules as the 157, so they count: 250 post-hardware programs, 157 on
fdd16ef's RTL, ten on 19a5513's and 83 on 033939f's. 269 files, 265 of
them in exactly one row.

Added 2026-12-24 at aceaf23, 7bbfc8c and 6c00669 (six programs, three
new protocols, in the count): `tpi_host` and `tpi_target` (F2: the AVR
Tiny Programming Interface), `dxl_servo` and `dxl_master` (F1: ROBOTIS
DYNAMIXEL Protocol 2.0) and `pt2262_tx` and `pt2262_rx` (F6: the PT2262
and EV1527 remote codes at baseband). Written on 2026-12-23 and
2026-12-24 on the RTL of the submission, 033939f (`src/` unchanged at
d23b0ee, which holds all six), under the same rules as the 157, so they
count: 256 post-hardware programs, 157 on fdd16ef's RTL, ten on
19a5513's and 89 on 033939f's. 275 files, 271 of them in exactly one
row.

Added 2026-12-24 at 9482a72, 7253cfc and 1718132 (five programs, three
new protocols, in the count): `canfd_tx` (F11: a CAN FD transmitter with
bit-rate switching), `qi_rx_tx` and `qi_decode` (F5: the packets of Qi
wireless charging at baseband) and `wmbus_t_tx` and `wmbus_t_rx` (F5:
Wireless M-Bus mode T1 at baseband). Written on 2026-12-24 on the RTL of
the submission, 033939f (`src/` unchanged at 4781b06, which holds all
five), under the same rules as the 157, so they count: 261 post-hardware
programs, 157 on fdd16ef's RTL, ten on 19a5513's and 94 on 033939f's.
280 files, 276 of them in exactly one row.

Added 2026-12-24 at c3e24a7, 4d27bad and 2c91a2d (five programs, three
new protocols, in the count): `t5577_writer` and `t5577_tag` (F5: the
T5577 rewritable 125 kHz RFID tag at baseband), `iebus_node` (F11: NEC
IEBus as Toyota's AVC-LAN runs it) and `same_enc` and `same_dec` (F7:
the NOAA Weather Radio SAME / EAS alert headers). Written on 2026-12-24
on the RTL of the submission, 033939f (`src/` unchanged at a1005e8,
which holds all five), under the same rules as the 157, so they count:
266 post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and
99 on 033939f's. 285 files, 281 of them in exactly one row.

Added 2026-12-24/25 at 9820228, 2733c75 and 2c6de8a (six programs, three
new protocols, in the count): `dcs_tx` and `dcs_rx` (F7: DCS, the
digital squelch of FM two-way radios, at baseband), `navtex_tx` and
`navtex_rx` (F7: NAVTEX, SITOR-B, at baseband) and `keeloq_tx` and
`keeloq_rx` (F6: a KeeLoq code-hopping remote and receiver). Written
late on 2026-12-24 on the RTL of the submission, 033939f (`src/`
unchanged at 8e19f35, which holds all six), under the same rules as the
157, so they count: 272 post-hardware programs, 157 on fdd16ef's RTL,
ten on 19a5513's and 105 on 033939f's. 291 files, 287 of them in exactly
one row.

Added 2026-12-25 at 797276e, c514350 and e0198a3 (six programs, three
new protocols, in the count): `cltu_tx` and `cltu_rx` (F2: the CCSDS
telecommand CLTU on a bit-clocked line), `smbus_device` and
`smbus_host` (F3: SMBus 3.1 with PEC, the clock-low timeout and ARP)
and `jjy_gen` and `jjy_rx` (F6: Japan's JJY time code at baseband).
Written on 2026-12-25 on the RTL of the submission, 033939f (`src/`
unchanged at 7200e06, which holds all six), under the same rules as the
157, so they count: 278 post-hardware programs, 157 on fdd16ef's RTL,
ten on 19a5513's and 111 on 033939f's. 297 files, 293 of them in exactly
one row.

Added 2026-12-25 at 90563ab and df75141 (four programs, two new
protocols, in the count): `ble_adv_tx` and `ble_adv_rx` (F7: Bluetooth
LE advertising at baseband) and `oqpsk_tx` and `oqpsk_rx` (F7: the IEEE
802.15.4 O-QPSK PHY in the 2450 MHz band, I and Q chips at baseband).
Written on 2026-12-25 on the RTL of the submission, 033939f (`src/`
unchanged at 81f80e4, which holds all four), under the same rules as the
157, so they count: 282 post-hardware programs, 157 on fdd16ef's RTL,
ten on 19a5513's and 115 on 033939f's. 301 files, 297 of them in exactly
one row.

Added 2026-12-25 at d2b02db (two programs, one new protocol, in the
count): `itm_swo_tx` and `itm_swo_rx` (F5: Arm ITM trace on SWO, a
Manchester or NRZ source and a Manchester probe). Written on 2026-12-25
on the RTL of the submission, 033939f (`src/` unchanged at d2b02db),
under the same rules as the 157, so they count: 284 post-hardware
programs, 157 on fdd16ef's RTL, ten on 19a5513's and 117 on 033939f's.
303 files, 299 of them in exactly one row.

Added 2026-12-25 at de56742 (one program, no new protocol, in the
count): `canfd_rx` (F11: a CAN FD receiver, in the CAN FD row beside
`canfd_tx`). Written on 2026-12-25 on the RTL of the submission,
033939f (`src/` unchanged at de56742), under the same rules as the 157,
so it counts: 285 post-hardware programs, 157 on fdd16ef's RTL, ten on
19a5513's and 118 on 033939f's. 304 files, 300 of them in exactly one
row.

Added 2026-12-25 at 8150977, 7754597 and a2f8c92 (six programs, three
new protocols, in the count): `ais_tx` and `ais_rx` (F5: AIS, the ship
Automatic Identification System, at baseband), `modeac_xpdr` and
`modeac_rx` (F6: an SSR Mode A/C transponder and reply decoder, at
baseband) and `dsc_tx` and `dsc_rx` (F7: VHF Digital Selective Calling,
at baseband). Written on 2026-12-25 on the RTL of the submission,
033939f (`src/` unchanged at 7ffcec0, which holds all six), under the
same rules as the 157, so they count: 291 post-hardware programs, 157 on
fdd16ef's RTL, ten on 19a5513's and 124 on 033939f's. 310 files, 306 of
them in exactly one row.

Added 2026-12-26 at 5af4b9c and 87a982c (four programs, two new
protocols, in the count): `sgpio_init` and `sgpio_target` (F2: an SGPIO
initiator and target, SFF-8485) and `ebus_master` and `ebus_slave`
(F11: an eBUS master and slave). Written on 2026-12-26 on the RTL of the
submission, 033939f (`src/` unchanged at 26196c9, which holds all
four), under the same rules as the 157, so they count: 295
post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and 128
on 033939f's. 314 files, 310 of them in exactly one row.

Added 2026-12-26 at ddec299, 5bd1255 and 563efe0 (six programs, three
new protocols, in the count): `ibus_servo_rx` and `ibus_sensor` (F1: a
FlySky i-BUS servo receiver and sensor), `insteon_tx` and `insteon_rx`
(F7: an INSTEON powerline transmitter and receiver) and `acars_tx` and
`acars_rx` (F7: an ACARS transmitter and receiver at baseband). Written
on 2026-12-26 on the RTL of the submission, 033939f (`src/` unchanged
at 05c166c, which holds all six), under the same rules as the 157, so
they count: 301 post-hardware programs, 157 on fdd16ef's RTL, ten on
19a5513's and 134 on 033939f's. 320 files, 316 of them in exactly one
row.

Added 2026-12-26 at b38bca8 and ade48e3 (four programs, two new
protocols, in the count): `tpms_tx` and `tpms_rx` (F5: a Toyota
tyre-pressure sensor and its receiver at baseband) and `daikin_tx` and
`daikin_rx` (F6: a Daikin air-conditioner infrared sender and
receiver). Written on 2026-12-26 on the RTL of the submission, 033939f
(`src/` unchanged at 92343e5, which holds all four), under the same
rules as the 157, so they count: 305 post-hardware programs, 157 on
fdd16ef's RTL, ten on 19a5513's and 138 on 033939f's. 324 files, 320 of
them in exactly one row.

Added 2026-12-28 at 6a9fcab, 20e876b and c1d87de (six programs, three
new protocols, in the count): `sarsat_tx` and `sarsat_rx` (F5: a
first-generation COSPAS-SARSAT distress beacon's message generator and a
ground decoder at baseband), `flex_tx` and `flex_rx` (F7: a FLEX paging
transmitter and receiver at baseband) and `dpaux_source` and
`dpaux_sink` (F5: a DisplayPort AUX channel source and sink). Written on
2026-12-27 and 2026-12-28 on the RTL of the submission, 033939f (`src/`
unchanged at a79f1b0, which holds all six), under the same rules as the
157, so they count: 311 post-hardware programs, 157 on fdd16ef's RTL,
ten on 19a5513's and 144 on 033939f's. 330 files, 326 of them in exactly
one row.

Added 2026-12-28 at a9b51ad, 6821452 and 3cc4f16 (five programs, three
new protocols, in the count): `eth_wol` (F5: a Wake-on-LAN listener on
the 10BASE-T receiver), `enocean_tx` and `enocean_rx` (F5: an EnOcean
ERP1 switch and receiver at baseband) and `mavlink_node` and
`mavlink_gcs` (F1: a MAVLink 2 flight-controller node and a
ground-station parser). Written on 2026-12-28 on the RTL of the
submission, 033939f (`src/` unchanged at f58f760, which holds all
five), under the same rules as the 157, so they count: 316
post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and 149
on 033939f's. `eth_wol` drives the Ethernet receiver, like `eth_rx`
and `eth_echo`, but it was written after it, with no change to the RTL,
for a protocol Loom was not designed for, so it is in the count as
`eth_ping` is. 335 files, 331 of them in exactly one row.

Added 2026-12-28 at 987608d, b73e80a and 07c7b31 (six programs, three
new protocols, in the count): `rcmm_tx` and `rcmm_rx` (F6: a Philips
RC-MM infrared sender and receiver), `icsp_prog` and `icsp_device` (F2:
a Microchip PIC ICSP programmer with low-voltage entry and Loom as the
PIC) and `bdm_host` and `bdm_target` (F4: an HCS08 background debug
host and target on one BKGD wire). Written on 2026-12-28 on the RTL of
the submission, 033939f (`src/` unchanged at b868795, which holds all
six), under the same rules as the 157, so they count: 322
post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and 155
on 033939f's. 341 files, 337 of them in exactly one row.

Added 2026-12-28 at e0226c0 and 505ae91 (four programs, two new
protocols, in the count): `g3ruh_tx` and `g3ruh_rx` (F5: a 9600 baud
packet radio sender and receiver, G3RUH style, at baseband) and
`dnp3_master` and `dnp3_outstation` (F1: a DNP3 serial data link layer
master and outstation). Written on 2026-12-28 on the RTL of the
submission, 033939f (`src/` unchanged at a54a5b0, which holds all
four), under the same rules as the 157, so they count: 326
post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and 159
on 033939f's. 345 files, 341 of them in exactly one row.

Added 2027-01-02 at 009df60, 27b175c and 4c6ee4e (six programs, three
new protocols, in the count): `ubx_host` and `ubx_gnss` (F1: a u-blox
UBX host and a receiver stand-in), `iec101_master` and
`iec101_outstation` (F1: an IEC 60870-5-101 link layer master and
outstation) and `osdp_cp` and `osdp_pd` (F1: an OSDP control panel and
reader on RS-485). Written on 2027-01-01 and 2027-01-02 on the RTL of
the submission, 033939f (`src/` unchanged at 86ce33c, which holds all
six), under the same rules as the 157, so they count: 332
post-hardware programs, 157 on fdd16ef's RTL, ten on 19a5513's and 165
on 033939f's. 351 files, 347 of them in exactly one row.
