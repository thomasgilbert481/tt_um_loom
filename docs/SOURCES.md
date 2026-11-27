# Where each protocol model's figures come from

Every reference model in `tools/protomodels/` was written from a document,
never from the firmware it checks. Not every document was the standard
itself: some standards are paid or were not at hand, and one protocol has
no standard. This page says, per model, what the figures rest on, so that
"written from the specification" is never read as more than it is. The
model's own docstring is the authority; this page summarises it (checked
against the docstrings on 2026-11-04).

"Marked unchecked" counts the places in the model's source where a figure,
a table number or a section number is flagged as not checked against its
source (`grep -ci unchecked`, 2026-11-04).

| Model | Programs | Figures rest on | Kind | Marked unchecked |
|---|---|---|---|---|
| `ir_nec.py` | `ir_nec_tx`, `ir_nec_rx` | NEC protocol description, a TSOP receiver datasheet | no public standard; secondary | 0 |
| `onewire.py` | `onewire_master`, `onewire_device` | Maxim application note 126 | vendor document (the protocol owner's) | 0 |
| `lin.py` | `lin_master`, `lin_slave` | LIN 2.2A specification (ISO 17987-2 and -3 agree) | standard | 0 |
| `hdlc.py` | `hdlc_loopback` | ISO/IEC 13239 | standard | 0 |
| `wiegand.py` | `wiegand_reader`, `wiegand_panel` | SIA AC-01 (1996) as quoted by two agreeing secondary sources; the standard itself not read | secondary | 4 (the frame gap is a choice; H10304 format) |
| `dmx.py` | `dmx_controller`, `dmx_fixture`, bridges | ANSI E1.11 timing table as recalled, checked against a secondary source where marked; the standard not read | secondary | 5 (table number, bit-time tolerance) |
| `dshot.py` | `dshot_tx`, `dshot_bidir`, `hot_swap_dshot` | Betaflight source files (named in the model) and the Bluejay ESC firmware | no standard; open-source firmware | 2 (the 2 us tick, the reply window) |
| `sent.py` | `sent_tx`, `sent_rx` | SAE J2716 as usually cited; not checked against J2716's text | secondary | 2 (figures and section numbers) |
| `dali.py` | `dali_controller`, `dali_gear` | IEC 62386-101/102 as quoted by public sources; the standard not at hand | secondary | 5 |
| `ir_rc.py` | `ir_rc_tx`, `ir_rc_rx` | public RC-5 and RC-6 mode 0 descriptions | no public standard; secondary | 2 (the RC-6 repeat period, taken as 240t) |
| `dcc.py` | `dcc_station`, `dcc_decoder` | NMRA S-9.1 and S-9.2 (public) | standard | 1 (one table cell unreadable in the PDF's text layer, not used) |
| `modbus.py` | `modbus_server`, `modbus_client` | Modbus over Serial Line V1.02 and Application Protocol V1.1b3 | standard; figure numbers recalled | 1 (figure numbers 13, 14) |
| `sdi12.py` | `sdi12_recorder`, `sdi12_sensor` | SDI-12 Support Group standard | standard | 0 |
| `quadrature.py` | `quad_decoder`, `quad_generator` | the HEDS-55xx/56xx encoder datasheet and an MCU reference manual's encoder-interface section | vendor documents; no standard exists | 3 (table layout, a section number) |
| `mdio.py` | `mdio_manager`, `mdio_phy` | IEEE 802.3 clause 22 figures as quoted in PHY datasheets' MDIO timing tables | standard via vendor tables; IEEE text not open in the session | 2 |
| `i2s.py` | `i2s_tx`, `pdm_rx` | Philips I2S bus specification, a PDM microphone datasheet | standard and vendor document | 1 (delays taken as maxima) |
| `cec.py` | `cec_initiator`, `cec_follower` | HDMI 1.3a Supplement 1 not read; bit timings checked against the Linux kernel's cec-pin.c and the signal free times against include/media/cec.h | secondary | frame, ACK and arbitration rules; the retransmission limit (5 kept, Linux uses 4 attempts after CEC 2.0) |
| `hdq.py` | `hdq_host`, `hdq_gauge` | TI SLUS556D (bq27000/bq27200 datasheet) timing table and figure 1 | vendor document | the t_RSPS reference point (two readings, the gauge takes the stricter) |
| `joybus.py` | `joybus_host`, `joybus_device` | N64brew wiki, raphnet and joybus-pio sources | no public standard; secondary | device reply delay, stop-bit split, GameCube origin reply |
| `irda.py` | `irda_sir_tx`, `irda_sir_rx`, `bridge_uart_irda` | Vishay application note 82513, which reproduces IrPHY 1.4's tables (the specification was unreachable) | vendor document quoting the standard | pulse position in the cell; two table cells the note's own rule does not reproduce |
| `adb.py` | `adb_host`, `adb_device` | Microchip AN591B, Apple Technical Note HW01, TMK adb.c; Apple's hardware guide not read | secondary | the whole timing table against Apple's guide |
| `hd44780.py` | `hd44780_4bit`, `bridge_uart_lcd` | Hitachi HD44780U datasheet ADE-207-272(Z) | vendor document | the clear-display execution time (blank in the table, 1.52 ms taken) |
| `psi5.py` | `psi5_sensor`, `psi5_ecu` | Infineon, Keysight and ADwin documents citing the PSI5 specification; the specification itself not read (terms page not accepted) | secondary | CRC coverage, sync width, slot offsets, bit tolerance, asynchronous period |
| `cppm.py` | `cppm_tx`, `cppm_rx` | EdgeTX, Betaflight and ArduPilot sources | no standard; secondary | none checked on a transmitter on the bench |
| `bell202.py` | `bell202_mod`, `bell202_demod` | values as the HART modem datasheets (AD5700, DS8500) repeat them; Bell PUB 41212 and HART HCF_SPEC-54/-81 not reachable | secondary | every section number |
| `ds1302.py` | `ds1302_host`, `ds1302_device` | DS1302 data sheet, Dallas, 070900 revision (Maxim 19-5420 unreachable) | vendor document, older revision | figure numbers against 19-5420; burst wrap, power-on trickle value |
| `morse.py` | `morse_tx`, `morse_rx` | ITU-R M.1677-1 (read in full, sections 1.1.1 to 2.4) | standard | the PARIS words-per-minute convention, which the standard does not contain |
| `microwire.py` | `microwire_host`, `microwire_device` | Microchip DS21749H as recalled: the PDF was fetched but is encrypted and its text could not be extracted | vendor document, not read | every AC-table and write-cycle figure |
| `gen2.py` | `gen2_tag`, `gen2_reader` | GS1, "EPC Radio-Frequency Identity Generation-2 UHF RFID Standard", Release 3.0.1, Ratified, Feb 2026 (ISO/IEC 18000-63's air interface; read 2026-11-25 as text, Figures 6-11 and 6-15 as rendered pages): 6.3.1.2.3 to 6.3.1.2.8, Table 6-5, 6.3.1.3.2.1 to 6.3.1.3.2.4, Tables 6-9 to 6-12, 6.3.1.6 Table 6-16, 6.3.2.1.2.1 with Table 6-18, 6.3.2.12.2.1 (Tables 6-33, 6-34), 6.3.2.12.2.6 (Table 6-46), Annex F.1 | standard | 0. Derived, not printed: a data-1 is 1.5 to 2.0 Tari, from RTcal = data-0 + data-1 and RTcal 2.5 to 3.0 Tari (Figure 6-1's text did not extract). Not read (W-132 report; the docstring does not cite it): Table C-34, so the tag's answer to a bad-CRC Query (back to arbitrate, silent) is the author's reading |
| `ieee802154.py` | `zb868_tx`, `zb868_rx` | IEEE Std 802.15.4-2006 (read 2026-11-26 through its text layer, from a copy at people.ece.ubc.ca; the IEEE GET link gave only a landing page): 6.3, 6.3.1 (Table 19), 6.3.2 (Figure 17), 6.3.3 (Table 21), 6.4.1 (Table 22), 6.6.1, 6.6.2.1 to 6.6.2.4.2 (Table 27), 6.6.3.3, 7.2.1.9 with Figure 43 (the model reproduces its FCS example) | standard | 0 |
| `rds.py` | `rds_enc`, `rds_dec` | NRSC-4-A (2005), "United States RBDS Standard", Part I 1.5 to 1.7, 2.1 to 2.4, 3.1.2, 3.1.5.1 and Annexes A, B (Table B.1's syndromes checked numerically) and C; ITU-R BS.643-3 (05/2011) Annex 1 1.1, 1.4, 1.5 (read 2026-11-26 as text) | standard | 4, two figures named twice each, both images in the PDF: the biphase polarity (which sign comes first for a 1, 1.7; nothing a receiver does depends on it) and the bit positions of the 0A block 2 fields below B0 (Figure 12) |
| `iso14443a.py` | `nfca_card`, `nfca_reader` | NXP MFRC522 data sheet, Rev. 3.9 (27 April 2016): Table 4, Figure 6, Tables 48 to 50, Table 56; Proxmark3 `armsrc/iso14443a.c` (sequences X, Y, Z and D, E, F, the 1172 and 1236 carrier periods, SEL, NVB, BCC, the SAK cascade bit, a 1 at the collision) and libnfc `iso14443-subr.c` (CRC_A), both read through a fetch agent. ISO/IEC 14443-2 and -3 not read (paywalled); the NXP AN10833 and AN10834 PDFs could not be decoded | vendor document and secondary (open-source implementations); standard not read | 8 by grep, five figures: the pause length t1 (28/fc to 40.5/fc), the FDT's reference edge (the end of the reader's last pause) and its +0.4 us tolerance, the card's states (IDLE, READY, ACTIVE, and silence on a prefix not its own), the split byte's parity over the whole byte, and ATQA sent low byte first |
| `mfm.py` | `mfm_write`, `mfm_read` | Western Digital FD179X-01 data sheet, October 1979 (pp. 5, 9, 13, 16, 17, 19), and the English Wikipedia page "Modified frequency modulation" (read 2026-11-24) | vendor document and secondary | 1: the A1 sync word 0x4489 is derived, not printed. The director checked the derivation: A1 encodes as 0x44A9, and dropping the one clock bit between bits 4 and 5 gives 0x4489 |

The design-target models (`uart.py`, `spi.py`, `i2c.py`, `can.py`,
`usb.py`, `swd.py`, `jtag.py`, `ps2.py`, `ws2812.py`, `manchester.py`) are
covered by `docs/VERIFICATION.md`.

What this means for the claims: a protocol marked secondary is shown to
work against the figures its sources give, and every place where those
sources could not be traced is marked in the model. Where a figure is a
choice made here (the Wiegand frame gap, the RC-6 repeat period), the
model says so.
