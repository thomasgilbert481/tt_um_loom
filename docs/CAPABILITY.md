# What Loom can and cannot reach

Loom has no autonomous bit engine (D-032): every bit, and every pin edge,
is a firmware instruction in the thread's slot. The one exception is
10BASE-T Ethernet, which has two hardware blocks of its own, a serializer
that sends frames (D-036) and a receiver that receives them (D-037); see
`docs/ETHERNET.md` and the 10BASE-T rows below. This page states the
envelope that follows, from the rates the shipped programs were tested
at (`firmware/README.md`, the "Rates tested" column) and from arithmetic
on `docs/SEMANTICS.md` section 2. It is the table a reader needs to judge
whether a protocol not listed here is in reach.

## The envelope in clocks

- Each of the four threads owns one slot in every four clocks
  (SEMANTICS 2): at 50 MHz a thread retires at most 12.5 M instructions a
  second, whatever the other threads do.
- A pin edge can be placed on an exact clock with the deadline latch
  (`SETP ... D`, SEMANTICS 6.10), so edge *precision* is one clock (20 ns at
  50 MHz) even though edge *rate* is at most one per slot. WS2812's 20- and
  40-clock highs and the 38 kHz NEC carrier rely on this. The one-clock
  precision holds when the pair ending at the `WAITD` after the staged
  write has at least 5 clocks of slack. With less, the edge can land up
  to `5 - slack` clocks late although its deadline is met.
  `loomasm --strict` checks such pairs: each is an error
  unless the thread declares `.staged_late N, "<reason>"`, and the 19
  shipped programs it flags as worst cases each carry one
  (`--staged-edges` alone gives the same check as warnings). Measured on the
  golden model, five of the nine flagged up to 5 clocks are
  exact, `i2s_tx` and `pdm_rx` are late by a constant 3 or 4 clocks (as
  their headers say, within their tolerances), `xy2_ctrl` at 2 MHz is 1
  to 5 clocks late inside its 3.5-clock band, and the ten flagged by one
  clock are exact. The `tools.loomnew` scaffold's test runs it, so new
  programs start with it on.
- The fastest shipped bit loops spend 12 clocks a half bit (three slots:
  `manchester_loopback`, `i2s_tx`). Nothing shipped runs a bit in fewer.

## Measured ceilings (50 MHz unless stated)

The rates below are at 50 MHz, which holds at the typical corner only.
The chip is signed off at every corner at 45 MHz (22 ns). The "Clocks"
column does not change with the clock, so at 45 MHz every rate scales by
0.9 (2.083 Mbit/s becomes 1.875 Mbit/s).

| Class | Program | Fastest tested | Clocks |
|---|---|---|---|
| Manchester line | `manchester_loopback` | 2.083 Mbit/s | 12 a half bit |
| Synchronous audio | `i2s_tx` | SCK 2.083 MHz | 12 a half SCK |
| Management bus | `mdio_manager` | MDC 2.5 MHz | 20 a period |
| UART transmit | `uart_tx_fifo` | 1.5625 Mbaud | 32 a bit |
| UART receive | `uart_rx` | 781 kbaud | 64 a bit (8x oversampled) |
| USB | `usb_ls_device` | low speed, 1.5 Mbit/s | 33 + 85/256 a bit |
| PDM microphone | `pdm_rx` | CLK 1.5625 MHz | 32 a period |
| Quadrature | `quad_decoder` | an edge every 32 clocks, both directions | 32 an edge |
| SPI master, JTAG, SWD | `spi_master`, `jtag_master`, `swd_master` | 781 kHz | 32 a half clock |
| SPI target | `spi_slave` | 390 kHz | 64 a half clock |
| DShot | `dshot_tx`, `dshot_bidir` | DShot600 | 4 + 43/256 a twentieth of a bit |
| CAN | `can_loopback` | 500 kbit/s | 100 a bit |
| I2C | `i2c_master`, `i2c_slave_eeprom` | 390.6 kHz and 400 kHz | |
| Biphase-mark audio (S/PDIF) | `spdif_tx` | 32 kHz at 49.152 MHz, 4.096 M half-cells a second | 12 a half-cell (three slots) |
| MFM floppy, double density | `mfm_write`, `mfm_read` | 250 kbit/s (a 2 us cell); both also at 45 MHz on the model | 100 a cell; each WRITE DATA pulse 20 |
| EPC Gen2 RFID backscatter (FM0, Miller) | `gen2_tag`, `gen2_reader` | tag: BLF 171 kHz on the model, 160 kHz on the RTL and at 45 MHz; reader: Tari 12.5 and 25 us | 156.25 a half subcarrier cycle at 160 kHz; the tag's floor is 128 (BLF up to about 195 kHz at 50 MHz, 175 kHz at 45 MHz) |
| IEEE 802.15.4 BPSK PHY, 868 MHz band, chips at baseband | `zb868_tx`, `zb868_rx` | 300 kchip/s (20 kb/s) at 45 and 50 MHz on the model, 45 MHz on the RTL; the receiver up to 4 wrong chips a bit (3 in the preamble) and a chip rate off by +-1 % | 150 a chip at 45 MHz (166.67 at 50 MHz). The receiver's tick is 10 clocks (1/15 chip) and its worst pair has 0 clocks of slack (proved, no margin) |
| RDS/RBDS biphase, at baseband | `rds_enc`, `rds_dec` | 1187.5 bit/s at 50 and 45 MHz on the model; on the RTL at a stated faster rate (512 clocks a bit for the encoder, 1024 for the decoder) | about 21,053 a half-symbol at 50 MHz. The decoder's limit is words, not time: it is 256 words, two quarters (its own and thread 2's), with no `CALL` |
| 10BASE-T Ethernet, with its two hardware blocks | `eth_tx`, `eth_rx`, `eth_echo` | 10 Mbit/s, on a 40 MHz board clock (not 50 MHz): frames sent of 60 to 301 bytes on the RTL and 768 on the model, frames received of 64 to 800 bytes on the RTL (above 768 kept truncated and reported); receive with up to +-13.5 ns of jitter on each line crossing | the blocks spend 2 clocks a half bit. Firmware moves one 16-bit word every 64 clocks (16 slots): `eth_tx` needs 6 slots of them, `eth_rx` 7 (11 at worst) |
| ISO/IEC 14443 Type A (NFC-A), 106 kbit/s, at baseband | `nfca_card`, `nfca_reader` | card and reader at 50 and 45 MHz on the model, with 1, 2 and 3 cards ORed on the reader's input; on the RTL the card at 50 MHz, the reader with one card at 45 MHz and with two colliding cards at 50 MHz | a bit is 472 clocks at 50 MHz (425 at 45 MHz). The card's subcarrier half period h is 29.50 clocks (26.55 at 45 MHz), a staged edge on every tick of a fractional tick; its least slack is 10 clocks (the E-to-D step at 45 MHz). The reader sends on a quarter-bit tick (30 clocks of slack) and receives on a 1-clock tick |

## Out of reach, and why

| Protocol | Needs | Why not |
|---|---|---|
| 10BASE-T Ethernet from firmware alone | 20 M half bits a second | 2.5 clocks a half bit, under one slot round (D-029: cut as a firmware target). Both directions are now done with hardware help instead: the serializer `loom_etx` sends (D-036) and the receiver `loom_erx` receives (D-037), and firmware feeds and empties them (the 10BASE-T row above, `docs/ETHERNET.md`) |
| USB full speed | 12 Mbit/s with NRZI and stuffing | about 4.2 clocks a bit: one slot per bit at best, no time to stuff or check |
| SPI flash at 10 MHz and up | a half clock of 2.5 clocks | as 10BASE-T |
| MII, RMII | a nibble or two bits on every 25 or 50 MHz clock | more than one bit per clock, against one slot in four |
| S/PDIF at 44.1 or 48 kHz | 5.64 or 6.14 M half-cells a second | 8.9 or 8.1 clocks a half-cell at 50 MHz: two slots, against the three of `spdif_tx`'s loop. 32 kHz at 50 MHz is 12.2 clocks, and edges on the slot grid jitter 0.36 UI p-p, out of IEC 60958 limits; clean S/PDIF needs a board clock that is a multiple of 512 x fs |
| MFM floppy, high density | 500 kbit/s, a 1 us cell (50 clocks) | Writer: the 200 ns pulse is a 10-clock tick, and a staged edge needs 5 clocks of slack in a one-tick pair, so the fall-to-rise pair (3 slots, 12 clocks) cannot be proved; a byte change needs 16 slots where a 4-tick stretch gives 40 clocks, 10 slots. Reader: the busiest pulse needs 29 slots (116 clocks) before it can see the next one, and the shortest interval is 1.5 us, 75 clocks. Double density (`mfm_write`, `mfm_read`) is the reach |
| EPC Gen2 RFID, BLF 320 and 640 kHz (Table 6-9's top rows) | a half subcarrier cycle of 78 or 39 clocks at 50 MHz | the tag's half-cycle loop has a longest stretch of 29 slots (116 clocks), and a bit boundary cannot be done in under 20 slots. A bare toggle (8 slots, 32 clocks, plus 5 for the staged edge) fits 640 kHz only with nothing else in the loop. `gen2_tag` stays silent above its limit rather than answer at the wrong rate |
| IEEE 802.15.4, 915 MHz band | 600 kchip/s (40 kb/s): 75 clocks a chip at 45 MHz, 83.3 at 50 MHz | the transmitter's octet boundary needs 28 slots (112 clocks) inside one chip. The receiver's chip work needs 8 slots (32 clocks) in a window of 5/15 chip (25 clocks), and its bit work 36 slots (144 clocks) in one chip. At 868 MHz the receiver already has 0 clocks of slack |
| ISO/IEC 14443 Type A at 212, 424 and 848 kbit/s | the card answers in BPSK at these rates (MFRC522 Table 4): the subcarrier always on, with phase reversals | the reader detects subcarrier by counting it in each half bit, which cannot see a phase. At 848 kbit/s a bit is 16/fc, 59 clocks at 50 MHz (two subcarrier periods), less than the reader's 13-slot (52-clock) bookkeeping a bit plus a window |
| ISO/IEC 14443 Type A, cascade levels 2 and 3 (7- and 10-byte UIDs) | about 25 more words in the reader (the loop would take SEL, 93h, 95h or 97h, from data memory, drop the cascade tag 88h and repeat while SAK bit 04h is set) and about 30 in the card (a second and a third UID table, 9 words each, and the SEL dispatch) | words, not time: the reader has 431 words of code and 80 of buffers in 512, so 1 word is free; the card has 46 free. Packing the reader's received bits 9 to a word, as the card stores them, would free about 40 words and make room. Not attempted |
| ISO/IEC 14443-4 (RATS, ATS, I-blocks) | a protocol layer above 14443-3, with frames up to 256 bytes | memory: the card has 46 words free and the reader 1 |

Arithmetic, not attempts: none of these was tried, because the slot rate
rules them out before any firmware is written. The one partial exception
is EPC Gen2: a test checks that `gen2_tag` gives no reply to a Query that
asks for 640 kHz. The NFC-A rows are arithmetic too: the two
cascade-level and 14443-4 rows are limits of words, not of time. Not in the table: RDS's 57 kHz subcarrier. Time does
not rule it out (about 110 slots a half cycle), but the carrier would
have to be interleaved with the symbol timing in one thread, and the
result would be a square wave, not the shaped DSB signal of NRSC-4-A
1.7. It was not attempted. The lines between "tested"
and "out of reach" (for example SPI at 2 to 5 MHz) are untested; the
measured table above is the claim.

## Reprogramming

The host writes instruction memory only while `RUN` is 0
(`docs/HOST_PROTOCOL.md`, space 1). `hot_swap_dshot` shows the way around
it in firmware: thread 3 receives a new program through its INQ and writes
it over itself with `ST` (data memory is the instruction memory,
SEMANTICS 6.11) while threads 0 to 2 keep running. The swap is
cooperative: no thread can stop, start or redirect another, so the program
being replaced must have a hand-over point.
