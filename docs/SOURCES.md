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

The design-target models (`uart.py`, `spi.py`, `i2c.py`, `can.py`,
`usb.py`, `swd.py`, `jtag.py`, `ps2.py`, `ws2812.py`, `manchester.py`) are
covered by `docs/VERIFICATION.md`.

What this means for the claims: a protocol marked secondary is shown to
work against the figures its sources give, and every place where those
sources could not be traced is marked in the model. Where a figure is a
choice made here (the Wiegand frame gap, the RC-6 repeat period), the
model says so.
