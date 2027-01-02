# Flexibility evidence: time from a blank file to green

For the same programs grouped by line discipline, with the first program of each family and the idiom it needed, see [FAMILIES.md](FAMILIES.md).

The judges' first question is whether Loom can be reprogrammed for
protocols it was not designed for. The hardware was declared complete on
2026-09-27 (D-032); the freeze candidate fdd16ef is from 2026-10-06, and
`src/` did not change from it until the Ethernet serializer was merged on
2026-11-13 (D-036). Every program below was written after that, with no
change to `src/`, and all but one for a protocol named in no design
document (D-035); the one is `ps2_device`, below.
There are 332 programs written after the hardware froze (331 for
protocols Loom was not designed for, plus `ps2_device`). They were
counted by hand: `tools/counts.py` counts the 336 `.loom` files that are
not design targets, which include `eth_tx`, `eth_rx`, `eth_echo` and
`hc595_seg7`, and does not know which RTL a program was written on
([Counts](VERIFICATION_REPORT.md#counts)).

- 157 were written on fdd16ef's RTL.
- 10 were written the same way on the 19a5513 RTL (the submission until
  2026-12-15). They count by the director's decision of 2026-11-25,
  because they were written under the same rules and timed the same way
  as the others. 19a5513 also runs the 157 unchanged.
- The other 165 were written the same way on the RTL of the submitted
  build (033939f).
- PS/2 is a design target only from the host side (`ps2_host`, which
  only listens), so `ps2_device` adds a program, not a protocol.
  `spdif_rx` and `canfd_rx` join the S/PDIF and CAN FD rows that
  `spdif_tx` and `canfd_tx` opened.
- `hpil_device` was held off `main` until it had been checked against
  HP's specification, then corrected. `updi_host`'s target is a model
  only.

The table gives the batches by the date they were written. "Programs
added" lists each batch's size in the order they were written that day.
"Protocols added" counts new protocol rows. The running protocol total
starts from the README's figure for the first 157 (84 protocols) and
ends at the 179 of [FAMILIES.md](FAMILIES.md). The commit of each batch
is in the timing table below and in
[FAMILIES.md](FAMILIES.md#recounting).

| Written | RTL | Programs added | Programs | Protocols added | Programs so far | Protocols so far |
|---|---|---|---|---|---|---|
| before 2026-11-13 (D-036) | fdd16ef | 157 | the first 157 | 84 | 157 | 84 |
| 2026-11-24 to 2026-11-26/27 | 19a5513 | 10, one pair each | MFM floppy, EPC Gen2 UHF RFID, IEEE 802.15.4 868 MHz, RDS/RBDS, NFC-A | 5 | 167 | 89 |
| 2026-12-15/16 | 033939f | 3, then 4, then 3 | `crsf_rx`, `crsf_tx` (CRSF), `spdif_rx` (S/PDIF receiver); `midi_in`, `midi_out` (MIDI 1.0), `iso7816_card`, `iso7816_reader` (ISO/IEC 7816-3, T=0); `sport_sensor`, `sport_poller` (FrSky S.Port), `ps2_device` | 4 | 177 | 93 |
| 2026-12-17 | 033939f | 4, then 4, then 3 (late, committed 2026-12-18) | `cctalk_host`, `cctalk_device` (ccTalk), `sio_device`, `sio_computer` (Atari 8-bit SIO); `amiga_kbd`, `amiga_host` (Amiga keyboard link), `mbus_master`, `mbus_meter` (M-Bus, EN 13757-2); `profibus_master`, `profibus_slave` (PROFIBUS DP data link layer), `loconet_node` (LocoNet) | 6 | 188 | 99 |
| 2026-12-18 | 033939f | 4, then 2, then 4 | `xt_kbd`, `xt_host` (IBM PC/XT keyboard link), `mm_central`, `mm_decoder` (Maerklin-Motorola); `pjon_node` (PJON SoftwareBitBang), `hart_master` (HART over Bell 202 FSK); `j1850_pwm` (SAE J1850 PWM), `opentherm_master`, `opentherm_slave` (OpenTherm), `tilink_node` (TI calculator link) | 7 | 198 | 106 |
| 2026-12-19 | 033939f | 6 (after midnight), then 4, 3, 3, 1, 1 | `asi_master`, `asi_slave` (AS-Interface), `psx_pad`, `psx_host` (PlayStation controller link), `pulse_dial_tx`, `pulse_dial_rx` (rotary pulse dialing); `somfy_tx`, `somfy_rx` (Somfy RTS), `m0110_kbd`, `m0110_host` (Macintosh M0110 keyboard link); `updi_host` (Microchip UPDI), `oregon_tx`, `oregon_rx` (Oregon Scientific v2.1); `bell103_orig`, `bell103_answer_rx` (Bell 103), `df1_node` (Allen-Bradley DF1); `wwvb_gen` (WWVB); `hpil_device` (HP-IL) | 11 | 216 | 117 |
| night of 2026-12-20/21 | 033939f | 6, then 3, 3, 4 | `ltalk_node`, `ltalk_send` (Apple LocalTalk), `maple_host`, `maple_dev` (Dreamcast Maple bus), `zwave_tx`, `zwave_rx` (Z-Wave); `sd_host` (SD card host), `disk2_write`, `disk2_read` (Apple II Disk II); `nexa_tx`, `nexa_rx` (Nexa / HomeEasy), `adsb_rx` (Mode S / ADS-B); `a717_tx`, `a717_rx` (ARINC 717), `c64tape_save`, `c64tape_load` (Commodore 64 tape) | 9 | 232 | 126 |
| 2026-12-22 | 033939f | 5 | `eth_ping` (ARP and ping over 10BASE-T), `fdxb_tag`, `fdxb_reader` (FDX-B), `gbprinter_dev`, `gbprinter_host` (Game Boy Printer) | 3 | 237 | 129 |
| 2026-12-23 | 033939f | 4, then 4, 2, 3 | `cc608_enc`, `cc608_dec` (line 21 captions), `flexray_tx`, `flexray_rx` (FlexRay at 2.5 Mbit/s); `nfcv_card`, `nfcv_reader` (ISO/IEC 15693), `srxl2_device`, `srxl2_master` (Spektrum SRXL2); `qspi_flash` (quad-SPI flash), `usbpd_sink` (USB Power Delivery sink); `vitc_enc` (VITC), `msf_gen`, `msf_rx` (MSF) | 8 | 250 | 137 |
| 2026-12-23 and 2026-12-24 | 033939f | 6 | `tpi_host`, `tpi_target` (AVR TPI), `dxl_servo`, `dxl_master` (DYNAMIXEL Protocol 2.0), `pt2262_tx`, `pt2262_rx` (PT2262 and EV1527, 433 MHz codes) | 3 | 256 | 140 |
| 2026-12-24 | 033939f | 5, then 5, then 6 (late) | `canfd_tx` (CAN FD transmitter), `qi_rx_tx`, `qi_decode` (Qi), `wmbus_t_tx`, `wmbus_t_rx` (Wireless M-Bus T1); `t5577_writer`, `t5577_tag` (T5577, 125 kHz), `iebus_node` (IEBus / AVC-LAN), `same_enc`, `same_dec` (SAME / EAS); `dcs_tx`, `dcs_rx` (DCS squelch), `navtex_tx`, `navtex_rx` (NAVTEX), `keeloq_tx`, `keeloq_rx` (KeeLoq) | 9 | 272 | 149 |
| 2026-12-25 | 033939f | 6, then 4, 2, 1, 6 (late) | `cltu_tx`, `cltu_rx` (CCSDS CLTU), `jjy_gen`, `jjy_rx` (JJY), `smbus_device`, `smbus_host` (SMBus); `ble_adv_tx`, `ble_adv_rx` (BLE advertising), `oqpsk_tx`, `oqpsk_rx` (802.15.4 O-QPSK, 2450 MHz); `itm_swo_tx`, `itm_swo_rx` (Arm ITM on SWO); `canfd_rx` (CAN FD receiver); `ais_tx`, `ais_rx` (AIS), `modeac_xpdr`, `modeac_rx` (SSR Mode A/C), `dsc_tx`, `dsc_rx` (VHF DSC) | 9 | 291 | 158 |
| 2026-12-26 | 033939f | 4, then 6, then 4 | `sgpio_init`, `sgpio_target` (SGPIO, SFF-8485), `ebus_master`, `ebus_slave` (eBUS); `ibus_servo_rx`, `ibus_sensor` (FlySky i-BUS), `insteon_tx`, `insteon_rx` (INSTEON), `acars_tx`, `acars_rx` (ACARS); `tpms_tx`, `tpms_rx` (Toyota TPMS), `daikin_tx`, `daikin_rx` (Daikin infrared) | 7 | 305 | 165 |
| 2026-12-27/28 | 033939f | 6, three pairs at once, then 5, three agents at once, then 6, three pairs at once, then 4, two pairs at once | `sarsat_tx`, `sarsat_rx` (COSPAS-SARSAT 406 MHz beacon), `flex_tx`, `flex_rx` (FLEX paging, 1600 bit/s), `dpaux_source`, `dpaux_sink` (DisplayPort AUX); `eth_wol` (Wake-on-LAN listener), `enocean_tx`, `enocean_rx` (EnOcean ERP1), `mavlink_node`, `mavlink_gcs` (MAVLink 2); `rcmm_tx`, `rcmm_rx` (Philips RC-MM infrared), `icsp_prog`, `icsp_device` (PIC ICSP, low-voltage entry), `bdm_host`, `bdm_target` (HCS08 background debug); `g3ruh_tx`, `g3ruh_rx` (9600 baud packet radio, G3RUH), `dnp3_master`, `dnp3_outstation` (DNP3 data link layer) | 11 | 326 | 176 |
| night of 2027-01-01/02 | 033939f | 6, three pairs at once | `ubx_host`, `ubx_gnss` (u-blox UBX), `iec101_master`, `iec101_outstation` (IEC 60870-5-101 link layer, FT 1.2), `osdp_cp`, `osdp_pd` (OSDP on RS-485) | 3 | 332 | 179 |

The timing table below has one more row, marked: `hc595_seg7`, the 2026-11-19
judge-style trial, which is not one of the 332.
This table records how long each took, from the first line of the
`.loom` file to its test module passing on both the golden model and the
RTL.

Source ([FLEXIBILITY_SOURCES.md](FLEXIBILITY_SOURCES.md) quotes the log
line behind every time): the agents' own `PROGRESS.md` progress logs
(Eastern time), which record the wall-clock times as they happened. Those
logs are in a private working folder and are not in the repository.
Each batch was written by AI agents under a common rules file given to
every agent, also not in the repository (its rule METH-1: the reference
model is written from the protocol's specification, never from the
firmware),
then reviewed, integrated and re-verified in `main` by the director.

| Program | Date | First line | `--strict` clean | Green on model and RTL | First line to green | Words | Commit |
|---|---|---|---|---|---|---|---|
| `ir_nec_tx` | 2026-10-11 | 11:58 | 12:04 | 13:02 | 64 min | 71 | 7daa439 |
| `ir_nec_rx` | 2026-10-11 | 12:06 | 12:12 | 13:02 | 56 min | 112 | 7daa439 |
| `onewire_master` | 2026-10-11 | 11:47 | 11:53 | 12:55 | 68 min | 157 | fd74668 |
| `onewire_device` | 2026-10-11 | 12:11 | 12:13 | 12:55 | 44 min | 157 | fd74668 |
| `lin_master` | 2026-10-11 | 11:59 | 12:28 | 13:09 | 70 min | 128, and an 11-word buffer | d38284c |
| `lin_slave` | 2026-10-11 | 12:40 | 12:44 | 13:09 | 29 min | 218 | d38284c |
| `hdlc_loopback` (TX and RX threads) | 2026-10-11 | 12:16 | 12:35 (TX thread) | 13:09 | 53 min | 279 | 2c09f1a |
| `wiegand_reader` | 2026-10-28 | 23:15 | 23:18 | 23:34 | 19 min | 107 | 589cc04 |
| `wiegand_panel` | 2026-10-28 | 23:19 | 23:21 | 23:34 | 15 min | 109 | 589cc04 |
| `dmx_controller` | 2026-10-28 | 23:19 | 23:23 | 23:40 | 21 min | 60 | 1357da1 |
| `dmx_fixture` | 2026-10-28 | 23:24 | 23:28 | 23:40 | 16 min | 127 | 1357da1 |
| `dshot_tx` | 2026-10-28 | 23:22 | 23:24 | 23:45 | 23 min | 65 | e1bc73e |
| `dshot_bidir` | 2026-10-28 | 23:25 | 23:27 | 23:45 | 20 min | 154 | e1bc73e |
| `sent_tx` | 2026-11-02 | 23:20 | 23:26 | 23:46 | 26 min | 108 | 36f7dea |
| `sent_rx` | 2026-11-02 | 23:29 | 23:33 | 23:46 | 17 min | 146 | 36f7dea |
| `bridge_uart_dmx` (two threads) | 2026-11-02 | about 23:27 | 23:29 | 23:50 | 23 min | 181 | 92caf2d |
| `dali_controller` | 2026-11-02 | 23:25 | 23:27 | 23:45 | 20 min | 108 | 38ac581 |
| `dali_gear` | 2026-11-02 | 23:28 | 23:29 | 23:45 | 17 min | 197 | 38ac581 |
| `dcc_station` | 2026-11-02 | 23:23 | 23:24 | 00:10 | 47 min | 105 | b741d74 |
| `dcc_decoder` | 2026-11-02 | 23:25 | 23:28 | 00:10 | 45 min | 177 | b741d74 |
| `ir_rc_tx` (RC-5 and RC-6) | 2026-11-02 | 23:20 | 23:24 | 00:02 | 42 min | 128 | 5d9cf41 |
| `ir_rc_rx` | 2026-11-02 | 23:27 | 23:34 | 00:02 | 35 min | 127 | 5d9cf41 |
| `hot_swap_dshot` (live reprogramming) | 2026-11-03 | 00:47 | 00:48 | 01:00 | 13 min | 55 | f96733c |
| `modbus_server` | 2026-11-03 | 00:47 | 00:55 | 01:27 | 40 min | 271 | 16b1b77 |
| `modbus_client` | 2026-11-03 | 00:58 | 01:00 | 01:27 | 29 min | 127 | 16b1b77 |
| `sdi12_recorder` | 2026-11-03 | 00:45 | 00:54 | 01:52 | 67 min | 208 | c198b58 |
| `sdi12_sensor` | 2026-11-03 | 00:55 | 00:57 | 01:52 | 57 min | 175 | c198b58 |
| `quad_decoder` | 2026-11-03 | 01:08 | 01:12 | 01:43 | 35 min | 126 | 31bb5e4 |
| `quad_generator` | 2026-11-03 | 01:14 | 01:16 | 01:43 | 29 min | 106 | 31bb5e4 |
| `mdio_manager` | 2026-11-03 | 01:10 | 01:12 | 01:42 | 32 min | 66 | bf0f641 |
| `mdio_phy` | 2026-11-03 | 01:16 | 01:22 | 01:42 | 26 min | 155 (123 and 32 registers) | bf0f641 |
| `i2s_tx` | 2026-11-03 | 02:39 | 02:41 | 02:55 (rewritten 02:57 for data-change margin) | 16 min | 103 | 4490aa5 |
| `pdm_rx` | 2026-11-03 | 02:42 | 02:44 | 02:55 | 13 min | 113 | 4490aa5 |
| `bridge_wiegand_uart` (two threads) | 2026-11-03 | 02:37 | 02:43 | 02:54 | 17 min | 253 | cba30db |
| `bridge_ir_ws2812` (two threads) | 2026-11-03 | 03:54 | 03:56 | 04:15 | 21 min | 339 | 6479523 |
| `bridge_dshot_uart` (two threads) | 2026-11-04 | 00:47 | 00:50 | 01:06 | 19 min | 287 | 6603564 |
| `arinc429_tx` | 2026-11-04 | 00:51 | 00:53 | model 01:07; RTL 05:10 (after the sleep) | 16 min to the model | 67 | 3230174 |
| `arinc429_rx` | 2026-11-04 | 00:55 | 00:55 | model 01:07; RTL 05:10 (after the sleep) | 12 min to the model | 121 | 3230174 |
| `mil1553_bc` | 2026-11-04 | 01:01 | 01:03 | model 23:25; RTL 11-05 00:28 (WSL down from 01:20) | not measured | 217 | db19f7e |
| `mil1553_rt` | 2026-11-04 | 01:04 | 01:06 | model 23:25; RTL 11-05 00:28 (WSL down from 01:20) | not measured | 287 | db19f7e |
| `biss_master` | 2026-11-04 | 00:57 | 01:00 | model 23:14; RTL 23:24 (WSL down) | not measured | 187 | 10540a5 |
| `biss_slave` | 2026-11-04 | 01:01 | 01:04 | model 23:14; RTL 23:24 (WSL down) | not measured | 158 | 10540a5 |
| `sbus_rx` | 2026-11-04 | 00:57 | 00:59 | model 01:12; RTL 23:23 (WSL down) | 15 min to the model | 163 | e931303 |
| `sbus_tx` | 2026-11-04 | 00:59 | 01:00 | model 01:12; RTL 23:23 (WSL down) | 13 min to the model | 111 | e931303 |
| `bridge_sbus_servo` (three threads) | 2026-11-04 | 01:01 | 01:03 | model 01:12; RTL 23:23 (WSL down) | 11 min to the model | 247 | e931303 |
| `dht22_host` | 2026-11-04 | 00:52 | 00:53 | 01:11 | 19 min | 117 | b2c39f6 |
| `dht22_sensor` | 2026-11-04 | 00:53 | 00:54 | 01:08 | 15 min | 73 | b2c39f6 |
| `hx711_host` | 2026-11-05 | 01:27 | 01:28 | 01:59 | 32 min | 91 | eadfcdd |
| `hx711_device` | 2026-11-05 | 01:28 | 01:29 (read tail rewritten 01:45) | 01:59 | 31 min | 124 | eadfcdd |
| `tm1637_controller` | 2026-11-05 | 01:22 | 01:27 | 01:54 | 32 min | 172 | 3043da6 |
| `tm1637_device` | 2026-11-05 | 01:28 | 01:31 (report reworked 01:47) | 01:54 | 26 min | 137 | 3043da6 |
| `ir_sirc_tx` | 2026-11-05 | 01:21 | 01:25 | 01:37 | 16 min | 76 | 4c8c9a0 |
| `ir_sirc_rx` | 2026-11-05 | 01:26 | 01:28 | 01:37 | 11 min | 109 | 4c8c9a0 |
| `knx_device` (two devices, one program) | 2026-11-05 | 01:21 | 01:32 (final form 02:02) | 02:11 | 50 min | 282 | 6e6edde |
| `iolink_master` | 2026-11-05 | 02:49 | 02:51 | 03:27 | 38 min | 223 | 6e230f7 |
| `iolink_device` | 2026-11-05 | 02:54 | 02:59 | 03:27 | 33 min | 276 | 6e230f7 |
| `cec_initiator` | 2026-11-05 | 23:24 | 23:28 (start-fall fix 23:55) | 23:56 | 32 min | 114 | e921476 |
| `cec_follower` | 2026-11-05 | 23:30 | 23:34 | 23:56 | 26 min | 153 | e921476 |
| `hdq_host` | 2026-11-05 | 23:27 | 23:29 | 00:10 | 43 min | 94 | a2e16f8 |
| `hdq_gauge` | 2026-11-05 | 23:30 | 23:33 | 00:10 | 40 min | 87 | a2e16f8 |
| `joybus_host` | 2026-11-05 | 23:27 | 23:31 | 23:58 | 31 min | 166 | 4dc0075 |
| `joybus_device` | 2026-11-05 | 23:32 | 23:33 | 23:58 | 26 min | 134 | 4dc0075 |
| `irda_sir_tx` | 2026-11-05 | 23:26 | 23:27 | 23:42 | 16 min | 64 | 142afcf |
| `irda_sir_rx` | 2026-11-05 | 23:28 | 23:28 | 23:42 | 14 min | 38 | 142afcf |
| `bridge_uart_irda` | 2026-11-05 | 23:37 | 23:38 | 23:42 | 5 min | 129 | 142afcf |
| `adb_host` | 2026-11-05 | 23:29 | 23:33 | 00:03 | 34 min | 184 | e06a5cc |
| `adb_device` | 2026-11-05 | 23:34 | 23:36 | 00:19 | 45 min | 223 | e06a5cc |
| `hd44780_4bit` | 2026-11-05 | 23:31 | 23:33 | 23:47 | 16 min | 181 | 37bf638 |
| `bridge_uart_lcd` | 2026-11-05 | 23:44 | 23:46 | 23:59 | 15 min | 244 | 37bf638 |
| `psi5_sensor` | 2026-11-07 | 01:44 | 01:46 (final form 01:55) | 02:07 | 23 min | 96 | ed76d0c |
| `psi5_ecu` (two threads) | 2026-11-07 | 01:46 | 01:48 (final form 01:57) | 02:07 | 21 min | 125 | ed76d0c |
| `cppm_tx` | 2026-11-07 | 01:35 | 01:38 | 02:04 (model 01:54) | 29 min | 128 | 69a9faf |
| `cppm_rx` | 2026-11-07 | 01:40 | 01:45 | 02:04 | 24 min | 93 | 69a9faf |
| `bell202_mod` | 2026-11-07 | 01:34 | 01:36 | 02:08 (model 01:47) | 34 min | 41 | 5213a75 |
| `bell202_demod` | 2026-11-07 | 01:38 | 01:39 | 02:08 (model 01:47) | 30 min | 81 | 5213a75 |
| `ds1302_host` | 2026-11-07 | 01:41 | 01:44 | 02:25 | 44 min | 167 | dc82564 |
| `ds1302_device` | 2026-11-07 | 01:46 | 01:49 (reworked, final form 02:13) | 02:25 | 39 min | 223 | dc82564 |
| `morse_tx` | 2026-11-07 | 02:59 | 03:02 (final form 03:05) | 03:20 (model 03:06) | 21 min | 170 (48 of them a table) | a23c190 |
| `morse_rx` | 2026-11-07 | 03:07 | 03:08 | 03:20 (model 03:10) | 13 min | 144 (64 of them a table) | a23c190 |
| `microwire_host` | 2026-11-07 | 02:57 | 02:59 | 03:21 | 24 min | 87 | 84723d0 |
| `microwire_device` | 2026-11-07 | 02:59 | 03:00 (redesigned, final form 03:13) | 03:21 | 22 min | 191 (64 of them the array) | 84723d0 |
| `baudot_tx` | 2026-11-07 | 10:46 | 10:48 | 11:04 | 18 min | 24 | 1e7557b |
| `baudot_rx` | 2026-11-07 | 10:48 | 10:49 | 11:04 | 16 min | 33 | 1e7557b |
| `bridge_uart_baudot` | 2026-11-07 | 10:49 | 10:51 | 11:04 | 15 min | 259 (128 of them a table) | 1e7557b |
| `x10_tx` (restricted reading, see below) | 2026-11-07 | 10:46 | 10:47 | 11:05 | 19 min | 54 | 2197ee7 |
| `x10_rx` (restricted reading) | 2026-11-07 | 10:47 | 10:48 | 11:05 | 18 min | 65 | 2197ee7 |
| `snes_host` | 2026-11-07 | 10:44 | 10:46 (re-fixed 11:00) | 11:09 | 25 min | 66 | c98a20a |
| `snes_pad` | 2026-11-07 | 10:47 | 10:48 | 11:09 | 22 min | 32 | c98a20a |
| `sega6_host` | 2026-11-07 | 10:49 | 10:52 | 11:09 | 20 min | 98 | c98a20a |
| `sega6_pad` | 2026-11-07 | 10:52 | 10:54 | 11:09 | 17 min | 101 | c98a20a |
| `em4100_tag` | 2026-11-07 | 10:51 | 10:52 | 11:10 (model rerun on the final test bodies 11:20) | 19 min | 97 | 862a67a |
| `em4100_reader` | 2026-11-07 | 10:52 | 10:52 | 11:10 (as above) | 18 min | 99 | 862a67a |
| `ax25_tx` | 2026-11-07 | 10:49 | 10:53 | 11:21 | 32 min | 162 (2 threads) | 694790d |
| `ax25_rx` | 2026-11-07 | 10:54 | 10:55 | 11:21 | 27 min | 119 | 694790d |
| `pocsag_tx` | 2026-11-07 | 10:58 | 11:00 (second version 11:13) | 11:24 | 26 min | 202 | 011e345 |
| `pocsag_rx` | 2026-11-07 | 11:05 | 11:15 | 11:24 | 19 min | 242 | 011e345 |
| `hub75` | 2026-11-07 | 11:40 | 11:41 | 11:49 | 9 min | 457 (384 of them the frame buffer) | 116dfb6 |
| `vga_bars` | 2026-11-07 | 11:36 | 11:37 | 11:52 | 16 min | 147 (64 of them tables) | 81d5b32 |
| `vga_sync` | 2026-11-07 | 11:38 | 11:39 | 11:52 | 14 min | 49 | 81d5b32 |
| `iec62056_client` | 2026-11-07 | 11:41 | 11:50 | 12:10 | 29 min | 174 | b4a1a14 |
| `iec62056_meter` | 2026-11-07 | 11:53 | 11:56 | 12:10 | 17 min | 226 | b4a1a14 |
| `lego_pf_tx` | 2026-11-07 | 11:37 | 11:39 | 12:03 | 26 min | 92 | 921f371 |
| `lego_pf_rx` | 2026-11-07 | 11:39 | 11:41 | 12:03 | 24 min | 82 | 921f371 |
| `dtmf_gen` | 2026-11-07 | 11:39 | 11:43 | 12:12 (model 12:08) | 33 min | 125 (64 of them the sine table) | 48230c6 |
| `swim_host` | 2026-11-07 | 11:48 | 11:51 | 12:24 (model 12:20) | 36 min | 210 | bd452c8 |
| `swim_target` | 2026-11-07 | 11:51 | 11:53 | 12:24 (model 12:20) | 33 min | 197 (17 of them data) | bd452c8 |
| `centronics_host` | 2026-11-07 | about 12:35 | about 12:37 | 12:50 (model about 12:45) | about 15 min | 63 | efa9532 |
| `centronics_printer` | 2026-11-07 | about 12:37 | about 12:39 | 12:50 | about 13 min | 41 | efa9532 |
| `gpib_device` | 2026-11-07 | 12:33 | 12:41 | 13:03 (model 12:51) | 30 min | 204 | 7e99b51 |
| `zxtape_save` | 2026-11-07 | 12:41 | 12:42 | 13:06 | 25 min | 90 (8 of them a table) | 9b9f8fa |
| `zxtape_load` | 2026-11-07 | 12:44 | 12:45 | 13:06 | 22 min | 94 (8 of them a table) | 9b9f8fa |
| `cbm_iec_host` | 2026-11-07 | 12:35 | 12:38 | 13:06 (model 13:00) | 31 min | 182 | 328d435 |
| `cbm_iec_device` | 2026-11-07 | 12:38 | 12:40 | 13:06 (model 13:00) | 28 min | 154 | 328d435 |
| `irig_b_gen` | 2026-11-07 | 12:45 | 12:47 | 13:10 (model 13:08) | 25 min | 160 (10 of them data) | 81040ed |
| `irig_b_rx` | 2026-11-07 | 12:46 | 12:48 | 13:10 (model 13:08) | 24 min | 118 | 81040ed |
| `dcf77_gen` | 2026-11-07 | about 12:35 | about 12:40 | 13:14 | about 39 min | 72 | 980994d |
| `dcf77_rx` | 2026-11-07 | about 12:41 | 12:45 | 13:14 | about 33 min | 128 | 980994d |
| `kcs_enc` | 2026-11-07 | 13:26 | 13:31 | 15:48 (a usage-limit pause of about 13:45 to 15:32 inside it) | about 35 min of work | 49 | 52fe65c |
| `kcs_dec` | 2026-11-07 | 13:33 | 13:38 | 15:48 (as above) | about 28 min of work | 72 | 52fe65c |
| `j1708_node` | 2026-11-07 | 13:45 | 14:05 | 15:50 (pause from 14:05 to about 15:20) | about 50 min of work | 183 (20 of them a buffer) | c70f4e9 |
| `bldc_6step` | 2026-11-07 | 13:28 | 13:30 | 15:52 (model 15:43; pause from about 13:45 to 15:30) | about 40 min of work | 207 (26 of them tables) | d24110a |
| `j1850_vpw` | 2026-11-07 | 15:33 (design fixed 14:05, before a usage-limit pause) | 15:45 | 16:10 (model 16:05) | 37 min from the first line | 290 (two nodes, one program) | 9a4fbdc |
| `callerid_gen` | 2026-11-07 | 13:28 | 15:33 (pause about 13:45 to 15:30) | 16:11 (model about 16:05) | about 58 min of work | 122 | adef081 |
| `callerid_rx` | 2026-11-07 | 15:35 | 15:38 | 16:11 (model about 16:05) | 36 min | 172 | adef081 |
| `lanc_ctrl` | 2026-11-07 | 16:52 | 16:53 | 17:19 (model about 17:00) | 27 min | 97 | 4e898a4 |
| `lanc_cam` | 2026-11-07 | 16:53 | 16:54 | 17:19 (model about 17:00) | 26 min | 104 | 4e898a4 |
| `rdm_responder` | 2026-11-07 | 16:56 | 16:58 | 17:24 (model 17:11) | 28 min | 434 loaded, 490 in use | d759126 |
| `ltc_gen` | 2026-11-07 | 16:47 | 16:55 | 17:26 (model 17:19) | 39 min | 128 | 96f5b95 |
| `ltc_rx` | 2026-11-07 | 17:00 | 17:08 | 17:26 (model 17:19) | 26 min | 107 | 96f5b95 |
| `endat_master` | 2026-11-07 | 17:02 | 17:07 | 17:31 (model 17:10) | 29 min | 232 | 26e9f49 |
| `endat_encoder` | 2026-11-07 | about 17:11 | about 17:13 | 17:31 (model about 17:16) | about 20 min | 169 | 26e9f49 |
| `mdb_ctrl` | 2026-11-07 | 16:50 | 16:52 | 17:22 (final form 17:31) | 32 min | 128 | d036565 |
| `mdb_cashless` | 2026-11-07 | 16:53 | 16:56 | 17:22 (final form 17:31) | 29 min | 174 | d036565 |
| `kline_tester` | 2026-11-07 | 13:28 | 15:34 (a usage-limit pause of about two hours inside it) | 16:10 | about 1 h of work | 152 | 54ebf0a |
| `kline_ecu` | 2026-11-07 | 15:33 | 15:37 | 16:10 | 37 min | 210 | 54ebf0a |
| `bridge_nmea_lcd` | 2026-11-07 | about 17:28 | about 17:35 | 17:51 (model about 17:47) | about 23 min | 423 (78 of them buffers) | 790f513 |
| `mbp_tx` | 2026-11-07 | 18:07 | by 18:14 | 18:21 (model 18:14) | 14 min | 97 | c4bc31c |
| `mbp_rx` | 2026-11-07 | about 18:09 | by 18:14 | 18:21 (model 18:17) | about 12 min | 127 | c4bc31c |
| `magstripe_reader` | 2026-11-07 | 18:05 | 18:07 | 18:23 (model 18:16) | 18 min | 192 | 8d16786 |
| `magstripe_emu` | 2026-11-07 | 18:08 | 18:12 | 18:23 (model 18:16) | 15 min | 107 | 8d16786 |
| `wspr_tx` | 2026-11-07 | about 18:05 | about 18:15 | 18:40 (model about 18:30) | about 35 min (43 from the session start, see FLEXIBILITY_SOURCES.md) | 226 | b2fa282 |
| `psk31_tx` | 2026-11-07 | about 18:07 | about 18:12 | 18:48 | about 41 min | 354 (128 of them the varicode table) | 6332c67 |
| `unio_master` | 2026-11-07 | 18:12 | about 18:18 | 19:10 | 58 min | 204 | deef68c |
| `unio_device` | 2026-11-07 | about 18:19 | about 18:22 | 19:10 | about 51 min | 238 | deef68c |
| `tlc5940_host` | 2026-11-07 | 19:17 | 19:20 | 19:27 (model 19:24) | 10 min | 55 | 15e915c |
| `feldhell_tx` | 2026-11-07 | about 19:15 | 19:21 | 19:31 (model 19:25) | about 16 min | 260 (192 of them the font) | ce31da5 |
| `sstv_m1` | 2026-11-07 | about 19:22 | about 19:27 | 19:42 (model 19:40) | about 20 min | 128 | 6a581fa |
| `xy2_ctrl` | 2026-11-07 | 19:26 | 19:33 | 19:44 | 18 min | 163 (2 threads) | 65954d0 |
| `xy2_rx` | 2026-11-07 | 19:28 | 19:36 | 19:44 | 16 min | 230 (2 threads) | 65954d0 |
| `mstp_master` | 2026-11-07 | 19:30 (shared-code form) | 19:48 | 19:55 (model 19:52) | 25 min | 363 (two masters, one program) | dc27195 |
| `composite_ntsc` | 2026-11-07 | 23:25 | 23:26 | 23:40 (model 23:37) | 15 min | 110 | 9bc7cf9 |
| `spdif_tx` | 2026-11-07 | 23:37 (after the feasibility arithmetic, 23:19 to 23:36) | 23:38 | 23:47 (model 23:42) | 10 min | 173 (2 threads) | 1137959 |
| `i3c_controller` | 2026-11-07 | 23:28 | 23:31 | 23:55 (model 23:44) | 27 min | 234 | 7f22b58 |
| `i3c_target` | 2026-11-07 | 23:33 | 23:35 | 23:55 (model 23:44) | 22 min | 169 | 7f22b58 |
| `tenbaset_link` | 2026-11-08 | 11:31 | 11:33 | 11:54 (model 11:46) | 23 min | 79 | f3935ae |
| `tenbaset_link_rx` | 2026-11-08 | 11:36 | 11:39 | 11:54 (model 11:46) | 18 min | 88 | f3935ae |
| `stepper_step_dir` | 2026-11-08 | not logged (written with the scaffold, after 11:32) | about 11:40 (estimated in the log) | about 11:40, RTL by `scripts/try_rtl.sh` | not logged | 27 | 2caa8ca |
| `mfm_write` | 2026-11-24 | 23:30 (after the arithmetic and sources, 23:16 to 23:29) | 23:38 (with `--staged-edges`) | 23:55 (first model test 23:38) | 25 min | 152 | cd4c2e5 |
| `mfm_read` | 2026-11-24 | 23:42 | 23:47 (with `--staged-edges`) | 23:55 (first model test 23:47) | 13 min | 166 | cd4c2e5 |
| `gen2_tag` | 2026-11-25 | about 01:50 (after the arithmetic and sources, 01:38 to 01:48) | about 01:58 (with `--staged-edges`) | 02:07 (first model tests 02:02) | about 17 min | 355 | d6545f2 |
| `gen2_reader` | 2026-11-25 | 02:13 | 02:16 (with `--staged-edges`) | 02:22 (model 02:19) | 9 min | 355 | d6545f2 |
| `zb868_tx` | 2026-11-26 | 20:06 (after the arithmetic and sources, 19:51 to 20:00, and the model, 20:05) | 20:07 | 20:30 (module green on the model 20:27; TX model tests 20:15) | 24 min | 83 | 2e0f83d |
| `zb868_rx` | 2026-11-26 | 20:08 | 20:12 | 20:30 (model 20:27) | 22 min | 122 | 2e0f83d |
| `rds_enc` | 2026-11-26 | about 20:03 (after the sources and arithmetic, 19:51 to 20:01) | about 20:05 (with `--staged-edges`) | 20:29 (model about 20:20) | about 26 min | 103 | 13c1c11 |
| `rds_dec` | 2026-11-26 | about 20:06 | about 20:13 (first version, 294 words, with `--staged-edges`) | 20:29 for the first version (model about 20:20); the shipped 256-word version 20:41 (model 20:39) | about 23 min to the first version, 35 min to the shipped one | 256 | 13c1c11 |
| `nfca_card` | 2026-11-26 | 23:22 (after the arithmetic, from 23:17) | 23:32 (with `--staged-edges`; 407 words then) | 00:01 on 2026-11-27 for the shipped version (model 23:38; a first RTL pass 23:55, before the card's reply lag was moved from 8 to 11 clocks) | 33 min to the first RTL pass, 39 min to the shipped one | 402 | 0462a35 |
| `nfca_reader` | 2026-11-26 | 23:40 | 23:44 | 00:01 on 2026-11-27 for the shipped version (model 23:47; a first RTL pass 23:55, with the edge-counting detector the shipped one replaced) | 15 min to the first RTL pass, 21 min to the shipped one | 431 | 0462a35 |
| `crsf_rx` | 2026-12-15 | 23:55 | about 23:58 | 00:17 on 2026-12-16 (model about 00:03); reworked to fit beside `crsf_tx` and to report in idle time, green again on the RTL at 00:21 | 22 min to the first RTL pass, 26 min to the shipped one | 254 | 2fcc25d |
| `crsf_tx` | 2026-12-16 | about 00:05 | about 00:09 | 00:17 (model 00:13); its code moved to fit beside `crsf_rx`, green again on the RTL at 00:21 | about 12 min to the first RTL pass, about 16 min to the shipped one | 206, and a 40-word frame buffer | 2fcc25d |
| `spdif_rx` | 2026-12-15 | 23:58 | 00:05 on 2026-12-16 | 00:12 (model about 00:08 in the agent's summary; see FLEXIBILITY_SOURCES.md) | 14 min | 202 (2 threads) | f95266d |
| `midi_in` | 2026-12-16 | 02:08 | 02:10 | 02:30 (model 02:27) | 22 min | 199 | ff0fcdf |
| `midi_out` | 2026-12-16 | 02:13 | 02:14 | 02:30 (model 02:20); revised for messages back to back 02:28 to 02:33 (model 02:33), green again on the RTL at 02:37 | 17 min to the first RTL pass, 24 min to the shipped one | 124 | ff0fcdf |
| `iso7816_card` | 2026-12-16 | 02:12 | 02:22 (final layout 02:30, in the agent's summary) | 02:50 at a test etu of 16 CLK (model 02:38; RTL time in the agent's summary only); 03:40 at the final test etu of 8 CLK | 38 min to the first RTL pass, 88 min to the final one | 239 | 33d8d47 |
| `iso7816_reader` | 2026-12-16 | 02:19 | 02:29 | 03:05 at a test etu of 16 CLK (model 02:41); 03:40 at the final test etu of 8 CLK | 46 min to the first RTL pass, 81 min to the final one | 253 (2 threads) | 33d8d47 |
| `ps2_device` | 2026-12-16 | 23:16 | 23:20 | 23:32 (model 23:28) | 16 min | 110 | 03fb11f |
| `sport_sensor` | 2026-12-16 | 23:25 | 23:27 (again at 23:37 after the update-path fix) | 23:52 (model 23:48) | 27 min | 119 | 232f508 |
| `sport_poller` | 2026-12-16 | 23:28 | 23:32 | 23:52 (model 23:48) | 24 min | 159 | 232f508 |
| `cctalk_device` | 2026-12-17 | 01:06 | 01:08 | 01:32 (model 01:25), the RTL on a scaled build with a 300-clock bit; the RTL set trimmed to 11 scenarios and green again at 01:47 | 26 min | 157 | abfb6fa |
| `cctalk_host` | 2026-12-17 | 01:08 | 01:09 | 01:32 (model 01:25), the RTL on the scaled build; green again at 01:47 | 24 min | 160 | abfb6fa |
| `sio_device` | 2026-12-17 | 01:08 | 01:12 | 02:09 (model 01:44 for the whole module; its own first 8 tests at 01:20) | 61 min | 182 | 82db5ed |
| `sio_computer` | 2026-12-17 | 01:16 | 01:18 | 02:09 (model 01:44) | 53 min | 173 | 82db5ed |
| `amiga_kbd` | 2026-12-17 | 03:10 | 03:14 | 03:40 (model 03:38) | 30 min | 73 | cdbcb95 |
| `amiga_host` | 2026-12-17 | 03:14 | 03:16 | 03:40 (model 03:38) | 26 min | 27 | cdbcb95 |
| `mbus_meter` | 2026-12-17 | 03:08 | about 03:12 | 03:35 (model 03:20), both on a scaled build with a 300-clock bit; the RTL set trimmed to 3 scenarios and green again at 03:46; the 2400-baud model scenarios green at 04:27 | 27 min | 146 | c95914e |
| `mbus_master` | 2026-12-17 | about 03:13 | about 03:15 | 03:35 (model 03:20), on the scaled build; green again at 03:46; 2400 baud on the model at 04:27 | about 22 min | 162 | c95914e |
| `profibus_slave` | 2026-12-17 | 23:21 | 23:25 | 23:59 (model 23:43); reworked to a quarter-bit tick 23:38 to 23:41 | 38 min | 234 (216 code, 18 answer-template words) | 763f54e |
| `profibus_master` | 2026-12-17 | 23:26 | 23:30 | 23:59 (model 23:50) | 33 min | 220 | 763f54e |
| `loconet_node` | 2026-12-17 | 23:27 | 23:32 | 23:45 (model 23:39), the RTL on a scaled build with a 640-clock bit | 18 min | 253 | 1f9cfea |
| `xt_kbd` | 2026-12-18 | 02:18 | 02:21 | 02:34 (model 02:33) | 16 min | 52 | 63939c5 |
| `xt_host` | 2026-12-18 | 02:19 | 02:21 | 02:34 (model 02:33) | 15 min | 51 | 63939c5 |
| `mm_central` | 2026-12-18 | about 02:20 | about 02:21 | 02:36 (model 02:27), the RTL on a scaled build with a 16-clock tick | about 16 min | 53 | 1cfe920 |
| `mm_decoder` | 2026-12-18 | about 02:21 | 02:23 | 02:36 (model 02:27), the RTL on the scaled build | about 15 min | 96 | 1cfe920 |
| `pjon_node` | 2026-12-18 | about 04:32 | about 04:36 | 04:47 (RTL 04:44 to 04:46), the RTL on a 128-clock tick | about 15 min | 295 | 24b9914 |
| `hart_master` | 2026-12-18 | 04:31 | 04:36 | 04:54 (RTL 04:51), the RTL on 15.05 and 1.90 MHz boards | 23 min | 135 | 5f3a91e |
| `j1850_pwm` | 2026-12-18 | about 23:25 | 23:33 | 23:42 (model 23:36) | about 17 min | 274 (two nodes, one program) | 1d260c7 |
| `opentherm_master` | 2026-12-18 | 23:28 | 23:29 | 23:40 (model 23:35), the RTL on a scaled bit time (a 192-clock half bit) | 12 min | 139 | 961b155 |
| `opentherm_slave` | 2026-12-18 | 23:30 | 23:31 | 23:40 (model 23:35), the RTL on the scaled bit time | 10 min | 141 | 961b155 |
| `tilink_node` | 2026-12-18 | 23:38 | 23:41 | 23:49 (model 23:44); after the guard fix, model 00:03 and RTL again 00:07 on 2026-12-19 | 11 min to the first RTL pass, 29 min to the shipped one | 212 | f25bf1f |
| `asi_master` | 2026-12-19 | 00:19 | 00:20 | 00:32 (model 00:27) | 13 min | 101 | 30714e6 |
| `asi_slave` | 2026-12-19 | 00:20 | 00:21 | 00:32 (model 00:27) | 12 min | 95 | 30714e6 |
| `psx_pad` | 2026-12-19 | 00:20 | 00:22 | 00:53 on both backends (a first RTL pass at 00:37, before the fixes the model tests found) | 33 min | 115 | 7069c27 |
| `psx_host` | 2026-12-19 | 00:23 | 00:24 | 00:53 on both backends (a first RTL pass at 00:37, as `psx_pad`) | 30 min | 93 | 7069c27 |
| `pulse_dial_tx` | 2026-12-19 | 00:47 | 00:52 | 01:09 (model 01:08), the RTL on a scaled tick (80 clocks for 1 ms) | 22 min | 61 | a726022 |
| `pulse_dial_rx` | 2026-12-19 | 00:54 | 00:57 | 01:09 (model 01:08), the RTL on the scaled tick | 15 min | 57 | a726022 |
| `somfy_tx` | 2026-12-19 | 01:38 | 01:39 | 01:48 (model 01:41 on the scaled tick, the real-rate frame 01:48), the RTL on a scaled tick (16 clocks for 75.5 us) | 10 min | 103 | fb2750a |
| `somfy_rx` | 2026-12-19 | 01:40 | 01:41 | 01:48 (model 01:43), the RTL on the scaled tick | 8 min | 84 | fb2750a |
| `m0110_kbd` | 2026-12-19 | 01:33 | 01:36 | 02:01 on both backends (model 01:57) | 28 min | 89 | 8ad549c |
| `m0110_host` | 2026-12-19 | 01:36 | 01:37 | 02:01 on both backends (model 01:57) | 25 min | 71 | 8ad549c |
| `updi_host` | 2026-12-19 | 02:22 | 02:26 | 02:43 (model 02:41, 126 words); the shipped 127-word version on both backends 02:51 | 21 min to the first RTL pass, 29 min to the shipped one | 127 | 22d3ac6 |
| `oregon_tx` | 2026-12-19 | 02:23 | 02:25 | 02:41 (model 02:34 on the scaled tick, the real-rate copy 02:41; RTL 02:39), the RTL on a scaled tick (16 clocks for 61.035 us) | 18 min | 93 | 3168148 |
| `oregon_rx` | 2026-12-19 | 02:26 | 02:27 | 02:39 (model 02:36), the RTL on the scaled tick | 13 min | 92 | 3168148 |
| `bell103_orig` | 2026-12-19 | 03:47 | 03:50 | 04:00 (model 03:57), the RTL on a time base 6.72 times faster than the real rate (ticks of 88 clocks) | 13 min | 37 | 3a5ab61 |
| `bell103_answer_rx` | 2026-12-19 | 03:51 | 03:52 | 04:00 (model 03:57), the RTL on the scaled time base | 9 min | 47 | 3a5ab61 |
| `df1_node` | 2026-12-19 | 03:50 | 03:56 (final form 03:59) | 04:07 (model 04:01), the RTL on a scaled bit of 256 clocks | 17 min | 202 | 2513e18 |
| `wwvb_gen` | 2026-12-19 | 04:36 | 04:43 | 04:50 (model 04:45), the RTL on a scaled tick (TICK 2: a 1 ms tick in 2 clocks) | 14 min | 128 | 819dd09 |
| `hpil_device` | 2026-12-19 | 04:34 | 04:37 (first receiver), 04:46 (final form) | 04:51 (model 04:47), at the real rate; corrected to HP's specification 23:22 to 23:47 (model 21 passed, RTL 3 of 3) | 17 min for the first version, which broke three of the specification's rules; about 25 min more for the correction | 128 first, 103 now | 4845cd9, corrected 7362eb3 |
| `ltalk_node` | 2026-12-20 | 23:38 | 23:45 | 00:01 on 2026-12-21 (model 23:50) | 23 min | 273 | 1c4f278 |
| `ltalk_send` | 2026-12-21 | 00:00 | 00:03 | 00:21 (model 00:09); the RTL again on the final files 00:28 | 21 min | 458 (with the data frame) | 1c4f278 |
| `maple_host` | 2026-12-20 | 23:25 by the log, about 23:38 by the write-up | about 23:43 | 23:58 (model about 23:46) | 20 to 33 min (the log and the write-up disagree on the first line) | 341 | 4f2a4de |
| `maple_dev` | 2026-12-21 | 00:01 | 00:08 | 00:25 (model 00:12) | 24 min | 472 | 4f2a4de |
| `zwave_tx` | 2026-12-20 | 23:21 | 23:22 | 00:13 on 2026-12-21 (model 23:31; the first RTL run, 23:49, failed in the test bench) | 52 min | 88 | 98396ba |
| `zwave_rx` | 2026-12-20 | 23:23 | 23:24 | 23:49 (model 23:31) | 26 min | 78 | 98396ba |
| `sd_host` | 2026-12-21 | 01:06 | 01:08 | 01:18 (model 01:14), the RTL on a scaled 1.89 MHz SD clock | 12 min | 119 | 2848adb |
| `disk2_write` | 2026-12-21 | 01:02 | 01:10 | 01:21 (model 01:12) | 19 min | 265 | 3c9206a |
| `disk2_read` | 2026-12-21 | 01:13 | 01:17 | 01:30 (model 01:20) | 17 min | 330 | 3c9206a |
| `nexa_tx` | 2026-12-21 | 02:12 | 02:14 | 02:26 (model 02:22), the RTL on a scaled tick (184.7 times faster) | 14 min | 73 | 60b7a0c |
| `nexa_rx` | 2026-12-21 | 02:18 | 02:19 | 02:26 (model 02:22), the RTL on the same scaled tick | 8 min | 79 | 60b7a0c |
| `adsb_rx` | 2026-12-21 | about 02:16 | about 02:18 | 02:21 (model 02:19) | about 5 min | 174 | 5a73833 |
| `a717_tx` | 2026-12-21 | 03:04 | 03:06 | 03:18 (model 03:11), the RTL on a scaled half-bit and short subframes | 14 min | 52 | ea06a85 |
| `a717_rx` | 2026-12-21 | 03:07 | 03:09 | 03:18 (model 03:12), the RTL on the same scaled half-bit | 11 min | 128 | ea06a85 |
| `c64tape_save` | 2026-12-21 | about 03:10 | 03:19 | 03:25 (model 03:20), the RTL on a 1.5 MHz board | about 15 min | 133 | 549d288 |
| `c64tape_load` | 2026-12-21 | about 03:16 | 03:19 | 03:25 (model 03:20), the RTL on the same board | about 9 min | 171 | 549d288 |
| `eth_ping` | 2026-12-22 | about 23:26 | about 23:30 | 23:33 (model 23:33) | about 7 min | 359 | 321cd42 |
| `fdxb_tag` | 2026-12-22 | 23:28 | 23:30 | 23:34 (model 23:32), the RTL on a scaled field | 6 min | 87 | b5f7282 |
| `fdxb_reader` | 2026-12-22 | 23:34 | 23:35 | 23:44 (model 23:37), the RTL on the same scaled field | 10 min | 126 | b5f7282 |
| `gbprinter_dev` | 2026-12-22 | 23:25 | 23:27 | 23:50 (model about 23:28), the RTL at a scaled clock; again at 00:06 after the start-up fix | 25 min | 128 | 473194b |
| `gbprinter_host` | 2026-12-22 | about 23:32 | 23:36 | 00:06 on 2026-12-23 (model 23:40), the RTL at the same scaled clock | about 34 min | 117 | 473194b |
| `cc608_enc` | 2026-12-23 | about 00:36 | 00:38 | 00:43 (model 00:39), the RTL at 50 MHz | about 7 min | 152 | 7f2751e |
| `cc608_dec` | 2026-12-23 | 00:45 | 00:46 | 00:50 (model 00:47), on one chip with `cc608_enc` | 5 min | 54 | 7f2751e |
| `flexray_tx` | 2026-12-23 | about 00:42 | about 00:44 | 01:01 (model about 00:48), the real 2.5 Mbit/s | about 19 min | 212 | ec91572 |
| `flexray_rx` | 2026-12-23 | about 00:49 | about 00:52 | 01:01 (model 00:56, its error scenarios about 00:59), the real 2.5 Mbit/s | about 12 min | 276 | ec91572 |
| `nfcv_card` | 2026-12-23 | about 01:26 | about 01:31 | 01:36 (model about 01:33), the RTL at a doubled carrier rate (host-set timing) | about 11 min | 418 | aeba092 |
| `nfcv_reader` | 2026-12-23 | about 01:36 | about 01:38 | 01:41 (model about 01:40), the RTL at the same doubled rate | about 6 min | 224 | aeba092 |
| `srxl2_device` | 2026-12-23 | 01:27 | 01:33 | 01:41 (model 01:40), the real 115200 baud | 14 min | 370, and a 40-word buffer | 8b596ff |
| `srxl2_master` | 2026-12-23 | 01:43 | 01:45 | 01:49 (model 01:46), the real 115200 baud | 6 min | 337, and a 40-word buffer | 8b596ff |
| `qspi_flash` | 2026-12-23 | 02:11 | 02:12 | 02:22 (model 02:19), `TICK_INT` 16 at 45.45 MHz (1.42 MHz in the quad phase) | 11 min | 126 | a1bd7dd |
| `usbpd_sink` | 2026-12-23 | about 02:19 | about 02:21 | 02:27 (model about 02:23), the real 300 kbit/s | about 8 min | 409 | 7c08c82 |
| `vitc_enc` | 2026-12-23 | about 03:01 | about 03:07 | 03:11 (model 03:10), the real bit rate at 50 MHz | about 10 min | 254 | d0495e8 |
| `msf_gen` | 2026-12-23 | 03:02 | 03:05 | 03:10 (model 03:07), the RTL on a scaled tick (`TICK_INT` 2) | 8 min | 118 | 1046f2c |
| `msf_rx` | 2026-12-23 | 03:08 | 03:11 | 03:14 (model 03:13), the RTL on a scaled tick (`TICK_INT` 2) | 6 min | 180 | 1046f2c |
| `tpi_host` | 2026-12-23 | 23:38 | 23:41 | 23:44 (model 23:42), the real 891 kHz TPICLK at 45.45 MHz | 6 min | 127 | aceaf23 |
| `tpi_target` | 2026-12-23 | 23:45 | 23:48 | 23:53 (model 23:50), a TPICLK of 227 kHz | 8 min | 199 | aceaf23 |
| `dxl_servo` | 2026-12-23 | 23:36 | 23:48 | 00:00 on 2026-12-24 (model 23:57), the RTL at a scaled 128-clock bit | 24 min | 456, and a 36-word buffer | 7bbfc8c |
| `dxl_master` | 2026-12-23 | 23:58 | 00:05 on 2026-12-24 | 00:10 (model 00:08), the RTL at a scaled 128-clock bit | 12 min | 288, and its packet and status buffers | 7bbfc8c |
| `pt2262_tx` | 2026-12-23 | about 23:37 | 23:38 | 23:56 (model 23:41), the RTL at a scaled alpha of 32 clocks | 19 min | 86 | 6c00669 |
| `pt2262_rx` | 2026-12-23 | about 23:43 | about 23:49 | 23:56 (model 23:52, the real-rate scenario 00:16 on 2026-12-24), the RTL at a scaled tick | 13 min | 161 | 6c00669 |
| `canfd_tx` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at a 6-clock tick and at the real 500 kbit/s with 2 Mbit/s | 6 min | 316 | 9482a72 |
| `qi_rx_tx` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at 72 clocks a half-bit, the real 2 kbit/s on the model | 8 min | 149 | 7253cfc |
| `qi_decode` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at 96 clocks a quarter-bit, the real 2 kbit/s on the model | 9 min | 157 | 7253cfc |
| `wmbus_t_tx` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the real 100 kchip/s on the RTL | 6 min | 127 | 1718132 |
| `wmbus_t_rx` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the real 100 kchip/s on the RTL | 14 min | 155 | 1718132 |
| `t5577_writer` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at a field clock of 16 chip clocks, the real 125 kHz on the model | 8 min | 128 | c3e24a7 |
| `t5577_tag` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at a field clock of 32 chip clocks, the real 125 kHz on the model | 8 min | 211 | c3e24a7 |
| `iebus_node` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at a scaled bit (a 0.25 us tick), the real 39 us bit on the model | 15 min | 355 | 4d27bad |
| `same_enc` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL on a shortened header at a scaled bit, the real rate on the model | 6 min | 117 | 2c91a2d |
| `same_dec` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL on shortened copies at a scaled bit, the real rate on the model | 4 min | 118 | 2c91a2d |
| `dcs_tx` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at a 256-clock bit, the real 134.4 bit/s tick on the model | about 7 min | 92 | 9820228 |
| `dcs_rx` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at a 2944-clock bit | about 7 min | 302 | 9820228 |
| `navtex_tx` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at 160 clocks a bit, the real 10 ms bit on the model | about 5 min | 96 | 2733c75 |
| `navtex_rx` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at 768 clocks a bit | about 15 min | 155 | 2733c75 |
| `keeloq_tx` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at TE 64 clocks, the real 400 us TE on the model | about 5 min | 148 | 2c6de8a |
| `keeloq_rx` | 2026-12-24 | not quoted (see below) | not quoted | not quoted; the RTL at TE 128 clocks, TE 260, 400 and 660 us on the model | about 7 min | 215 | 2c6de8a |
| `cltu_tx` | 2026-12-25 | not quoted (see below) | not quoted | not quoted; the RTL at its real floor, a bit of 232 clocks | 7 min | 126 | 797276e |
| `cltu_rx` | 2026-12-25 | not quoted (see below) | not quoted | not quoted; the RTL at a bit of 232 clocks from the sender | 6 min | 158 | 797276e |
| `jjy_gen` | 2026-12-25 | not quoted (see below) | not quoted | not quoted; the RTL at a scaled tick (a "millisecond" in 2 clocks), real seconds on the model | about 8 min | 251 | c514350 |
| `jjy_rx` | 2026-12-25 | not quoted (see below) | not quoted | not quoted; the RTL at a scaled tick, real seconds on the model | about 9 min | 156 | c514350 |
| `smbus_device` | 2026-12-25 | not quoted (see below) | not quoted | not quoted; the RTL at the 400 kHz class and a scaled timeout tick, the real 1 ms tick on the model | 20 min | 481 | e0198a3 |
| `smbus_host` | 2026-12-25 | not quoted (see below) | not quoted | not quoted; the RTL at a 60-clock tick (the 400 kHz class) | 8 min | 136 | e0198a3 |
| `ble_adv_tx` | 2026-12-25 | not quoted (see below) | not quoted | not quoted; the RTL at the real 1 Mbit/s, a bit of 45 + 116/256 clocks | 6 min | 149 | 90563ab |
| `ble_adv_rx` | 2026-12-25 | not quoted (see below) | not quoted | not quoted; the RTL at the real 1 Mbit/s, with the loopback | 7 min | 170 | 90563ab |
| `oqpsk_tx` | 2026-12-25 | not quoted (see below) | not quoted | not quoted; the RTL at the real 2 Mchip/s | 9 min | 224 | df75141 |
| `oqpsk_rx` | 2026-12-25 | not quoted (see below) | not quoted | not quoted; the RTL at Tc 212 clocks, about a tenth of the chip rate | 8 min | 200 | df75141 |
| `itm_swo_tx` | 2026-12-25 | about 02:21 | about 02:23 | about 02:29; the RTL at the floor, TICK_INT 40 (568.2 kbit/s Manchester, 1.136 Mbaud NRZ) | about 8 min | 145 | d2b02db |
| `itm_swo_rx` | 2026-12-25 | 02:31 | 02:33 | 02:36 (model 02:34); the RTL at the floor, with the loopback | about 5 min | 224 | d2b02db |
| `canfd_rx` | 2026-12-25 | about 03:28 | about 03:33 | 03:43 (model 03:41); the RTL at the proved 21-clock tick (541 kbit/s data with 270.5 kbit/s arbitration), not scaled | about 15 min | 251 (235 code, 16 for the DLC table) | de56742 |
| `ais_tx` | 2026-12-25 | 23:24 | 23:26 | 23:31 (model 23:28); the RTL at a scaled bit of 200 clocks, the real 9,600 bit/s on the model | 7 min | 149 | 8150977 |
| `ais_rx` | 2026-12-25 | 23:29 | 23:31 | 23:41, with `ais_tx`; the RTL at the scaled bit | 12 min | 153 | 8150977 |
| `modeac_xpdr` | 2026-12-25 | 23:26 | about 23:28 | about 23:33 (model 23:30); the RTL at the real rate | 7 min | 122 | 7754597 |
| `modeac_rx` | 2026-12-25 | about 23:33 | about 23:34 | 23:36 (model 23:35); the RTL at the real rate | 3 min | 64 | 7754597 |
| `dsc_tx` | 2026-12-25 | about 23:27 | 23:31 | 23:37; the RTL at the proved 101-clock tick for the first bits | about 10 min | 106 | a2f8c92 |
| `dsc_rx` | 2026-12-25 | 23:38 | about 23:44 | 00:14 on 2026-12-26 (model 23:46); the RTL at a scaled bit of 544 clocks | about 36 min | 208 | a2f8c92 |
| `sgpio_init` | 2026-12-26 | 00:17 | 00:18 | 00:24 (model about 00:20); the RTL at the real 99.7 kHz bit rate, the 1/64 s time base scaled | about 7 min | 176 code + 80 data | 5af4b9c |
| `sgpio_target` | 2026-12-26 | about 00:22 | 00:24 | 00:35 (model 00:32); the RTL at the real bit rate, the reset watch scaled | about 13 min | 123 code + 59 data | 5af4b9c |
| `ebus_master` | 2026-12-26 | 00:17 | 00:33 (the final form, after two rewrites for the word budget) | 00:58 (model 00:37); the RTL at 384 clocks a bit, the real 2400 bit/s on the model | about 41 min | 250 at thread 0 (228 code, 22 data) | 87a982c |
| `ebus_slave` | 2026-12-26 | 00:33 | 00:34 | 00:55 (model 00:44); the RTL at 384 clocks a bit | about 22 min | 242 at thread 0 (203 code, 39 data) | 87a982c |
| `ibus_servo_rx` | 2026-12-26 | about 01:51 | about 01:54 | 01:58; the RTL at the real 115200 baud | about 7 min | 127 code + 31 table | ddec299 |
| `ibus_sensor` | 2026-12-26 | 01:58 | about 02:02 | 02:07 (model 02:04); the RTL at the real 115200 baud | about 9 min | 124 code + 7 table | ddec299 |
| `insteon_tx` | 2026-12-26 | 01:58 | 02:00 | 02:16 (model 02:06, RTL first packet 02:12, loopback 02:16); the RTL on a scaled line, the real rate on the model | 18 min | 180 (15 of them data) | 5bd1255 |
| `insteon_rx` | 2026-12-26 | 02:07 | 02:09 | 02:16 (model 02:12); the RTL on a scaled bit, the real bit time on the model | 9 min | 94 | 5bd1255 |
| `acars_tx` | 2026-12-26 | about 01:55 | 01:56 | 02:05 (model 01:58); the RTL on a scaled half-bit, the real rate on the model | about 10 min | 128 code + 11 data | 563efe0 |
| `acars_rx` | 2026-12-26 | about 02:02 | 02:04 | 02:18 (model 02:04); the RTL on a scaled half-bit, the real rate on the model | about 16 min | 100 | 563efe0 |
| `tpms_tx` | 2026-12-26 | 03:25 | 03:26 | 03:30 (model 03:27); the RTL on a scaled half-bit, the real rate on the model | 5 min | 100 | b38bca8 |
| `tpms_rx` | 2026-12-26 | 03:32 | 03:33 | 03:39 (model 03:36); the RTL on a scaled half-bit, the real rate on the model | 7 min | 112 | b38bca8 |
| `daikin_tx` | 2026-12-26 | about 03:25 | about 03:27 | 03:39 (model about 03:36); the RTL on a scaled tick, the real tick on the model | about 14 min | 86 code + 35 data | ade48e3 |
| `daikin_rx` | 2026-12-26 | about 03:27 | about 03:28 | 03:39; the RTL on a scaled tick, the real tick on the model | about 12 min | 86 | ade48e3 |
| `sarsat_tx` | 2026-12-27 | 23:42 | 23:44 | 23:47 (model 23:45); the RTL on a scaled half bit, the real rate on the model | 5 min | 126 code + 15 data | 6a9fcab |
| `sarsat_rx` | 2026-12-27 | 23:47 | 23:49 | 23:54 (model 23:50); the RTL on a scaled tick | 7 min | 127 | 6a9fcab |
| `flex_tx` | 2026-12-27 | 23:42 | 23:46 | 23:54 (model 23:50); the RTL on a scaled bit, the first 300 bits at the real rate on the model | 12 min | 243 code + 29 data | 20e876b |
| `flex_rx` | 2026-12-27/28 | 23:55 | 23:57 | 00:07 (model 23:58); the RTL on a scaled bit | 12 min | 213 code + 18 data | 20e876b |
| `dpaux_source` | 2026-12-27/28 | about 23:52 | 00:00 | 00:06 (model 00:02); the real 0.528 us UI on both | about 15 min | 198 | c1d87de |
| `dpaux_sink` | 2026-12-28 | about 00:04 | not logged | 00:16 (model 00:08); the real 0.528 us UI on both | about 12 min | 246 code + 16 data | c1d87de |
| `eth_wol` | 2026-12-28 | 01:19 | 01:23 | 01:30 (model 01:26) | 11 min | 269 | a9b51ad |
| `enocean_tx` | 2026-12-28 | 01:22 | 01:27 | 01:33 (model and RTL); the real rate on both | 11 min | 135 | 6821452 |
| `enocean_rx` | 2026-12-28 | 01:34 | 01:38 | 01:47 (model 01:41), on the RTL rerun after a test fix; the real rate on both | 13 min | 148 | 6821452 |
| `mavlink_gcs` | 2026-12-28 | about 01:27 | 01:31 | 01:45 (model 01:40); 230400 baud on both, 57600 on the model | about 18 min | 218 code + 93 data | 3cc4f16 |
| `mavlink_node` | 2026-12-28 | not logged | 01:34 | 01:45 (model 01:40); 230400 baud on both, 57600 on the model | about 15 min (the author's estimate) | 144 code + 45 data | 3cc4f16 |
| `rcmm_tx` | 2026-12-28 | 02:17 | 02:19 | 02:25 (model 02:22); the RTL on a board at 1.728 MHz, the 45.45 MHz tick on the model | about 8 min | 63 | 987608d |
| `rcmm_rx` | 2026-12-28 | 02:20 | 02:22 | 02:37 (model 02:36, after the window fix); the RTL on a board at 1.728 MHz, the 45.45 MHz tick on the model | about 17 min | 139 | 987608d |
| `icsp_prog` | 2026-12-28 | 02:17 | 02:19 | 02:29 (model 02:22) | 12 min | 121 | b73e80a |
| `icsp_device` | 2026-12-28 | 02:24 | 02:26 | 02:37 (model 02:32) | 13 min | 128, its 8-word memory included | b73e80a |
| `bdm_host` | 2026-12-28 | about 02:20 | 02:24 | 02:28 (model 02:26) | about 8 min | 154 | 07c7b31 |
| `bdm_target` | 2026-12-28 | 02:29 | 02:40 (the redesign) | 02:52, as its write-up gives it | about 23 min | 185 code + 32 data | 07c7b31 |
| `g3ruh_tx` | 2026-12-28 | 03:20 | 03:21 | 03:31 (model 03:25), test fixes until 03:45; the RTL at a 512-clock bit, 9600 bit/s on the model | about 11 min | 165 | e0226c0 |
| `g3ruh_rx` | 2026-12-28 | 03:21 | 03:22 | 03:31 (model 03:25), test fixes until 03:45; the RTL at a 512-clock bit, 9600 bit/s on the model | about 10 min | 116 | e0226c0 |
| `dnp3_master` | 2026-12-28 | 03:21 | 03:22 | 03:30 (model 03:26); the RTL at a 256-clock bit, 19200 baud on the model | 9 min | 187 code + 56 data | 505ae91 |
| `dnp3_outstation` | 2026-12-28 | 03:27 | 03:29 | 03:40 (model 03:32); the RTL at a 256-clock bit, 19200 baud on the model | 13 min | 212 code + 44 data | 505ae91 |
| `ubx_host` | 2027-01-01/02 | 23:45 | not logged (before 23:59) | 01:05 (model 23:59); the RTL at a 200-clock bit, 9600 baud on the model | 80 min (14 to the model) | 231 code + 37 data | 009df60 |
| `ubx_gnss` | 2027-01-02 | 00:00 | not logged | 01:05 (model 00:42, its first scenario 00:15); the RTL at a 200-clock bit | 65 min | 166 code + 72 data | 009df60 |
| `iec101_master` | 2027-01-01/02 | 23:43 | 23:55 (first design), 00:20 (the design that fits) | about 01:01 (model 00:22); the RTL at a 256-clock bit, 9600 baud on the model | 78 min | 217 code + 23 data | 27b175c |
| `iec101_outstation` | 2027-01-02 | about 00:05 | 00:20 | about 01:12 (model 00:33); the RTL at a 256-clock bit, 9600 baud on the model | 67 min | 232 code + 36 data | 27b175c |
| `osdp_cp` | 2027-01-01/02 | 23:47 | 00:05 | 01:17 (model 00:45, again with the final code 01:10); 230400 baud on both, 9600 baud on the model | 90 min | 205 code + 48 data | 4c6ee4e |
| `osdp_pd` | 2027-01-02 | 00:06 | 00:40 | 01:26 (model 01:11); 230400 baud on both, 9600 baud on the model | 80 min | 194 code + 61 data | 4c6ee4e |
| `hc595_seg7` (judge-style trial, 2026-11-19; not one of the 332, see below) | 2026-11-19 | not logged | not logged | not logged | 303 s from opening the guide to RTL green | 58 then, 60 now | 205ac17 |

Reading the table:

- "Green" is the program's own test module passing on both backends.
  The whole tools suite and `scripts/check_all.sh quick` ran after it,
  and the director re-ran assembly, the module on both backends and
  `check_all.sh quick` in `main` before each commit
  (`director/verify_d035.sh`).
- The first batch (2026-10-11) took about an hour per program; the
  second (2026-10-28) about twenty minutes. The second batch reused the
  first batch's patterns (break detection from LIN, edge measurement from
  NEC and the Wiegand panel), and the agents were told up front to plan
  the 128-word budget and to keep RTL scenarios short.
- Three first-batch programs (1-Wire, LIN, HDLC) were touched after
  their first green run in the same session and re-verified green in a
  later session on unchanged sources; the table gives the first green
  time on the final sources' day. The logs record the re-runs.
- Each session also included reading the repo before the first line
  (11:11 and 23:12/23:13 session starts), so a protocol from nothing to
  green, reading included, took between about 20 minutes and two hours.
- Times are the time to a first working, fully tested program, not the
  time to the README text, the PHY-GL-SDF run or integration.

- The third batch (2026-11-02 to 11-03, one night, up to six agents at
  once) took 13 to 67 minutes a program; the slower ones ran their RTL
  beside other agents' tools suites, which slowed Icarus about threefold.
  Times for this batch are from the agents' own progress logs, which are
  not in the repository; [FLEXIBILITY_SOURCES.md](FLEXIBILITY_SOURCES.md)
  quotes the line behind each time.

Programs written in later nights are added here as they are integrated.

- The fourth batch (2026-11-04, six agents at once) was cut by the
  laptop sleeping from about 01:12 to 05:09 and by WSL refusing new
  commands from about 01:20 until 23:20. Where that happened the table
  gives the time to green on the model, and "not measured" where the
  model run itself fell in the outage; the outage is not work time.
  Where nothing was interrupted (the DShot bridge, DHT22) a program took
  15 to 19 minutes from its first line to green on both backends. HX711
  and TM1637 (2026-11-05, written beside five other agents) took 26 to
  32 minutes, Sony SIRC 11 to 16, the KNX TP1 device 50, IO-Link 33
  and 38 (its specification read in full).

- The 2026-11-07 night: PSI5, CPPM, Bell 202 and DS1302 (four agents
  started together at about 01:30, beside the integration of six earlier
  items) took 21 to 44 minutes a program; Morse and Microwire, started
  at about 02:55, 13 to 24 minutes. Morse was checked against
  ITU-R M.1677-1 itself; the Microwire data sheet could not be read.

- The 2026-11-07 daytime batch (Baudot, X10, the SNES and Sega pads,
  EM4100, AX.25, POCSAG; six agents started together at about 10:40)
  took 15 to 32 minutes a program from its first line to green on both
  backends. The two slowest are the two-thread AX.25 transmitter (32)
  and the POCSAG encoder (26), whose first version did not fit in its
  words and was rewritten.

- The 2026-12-15/16 night (CRSF and the S/PDIF receiver; two agents
  started together at 23:41) took 12 to 22 minutes a program from its
  first line to its first pass on both backends, at the signed-off
  45.45 MHz clock. The CRSF pair first
  came to 518 words with the frame buffer; fitting both in one image
  cost a rework of the receiver's reporting, 4 more minutes.

- The 2026-12-16 night (MIDI and ISO/IEC 7816-3; two agents started
  together at 02:05) took 17 to 46 minutes a program from its first
  line to its first pass on both backends, at the signed-off 45.45 MHz
  clock. The MIDI sender was revised once for messages back to back (7
  more minutes). The ISO 7816 reader's first draft was about 310 words
  for its 256, and three rounds of cuts fitted it. The ISO 7816 RTL runs
  first passed at a test etu of 16 CLK, which took about 1.2 M clocks;
  the test etu was then cut to 8 CLK and the RTL set to three scenarios,
  which passed at 03:40 (682 k clocks).

- The 2026-12-16 late evening (the PS/2 device and FrSky S.Port; two
  agents started together at 23:14) took 16 to 27 minutes a program from
  its first line to green on both backends, at the signed-off 45.45 MHz
  clock. The PS/2 device's first ack pulse had a 60 us high half, which
  the host model flagged before the RTL run. The S.Port sensor first
  took host updates only after bytes other than a poll, so a sensor
  alone never updated; it was fixed and assembled again at 23:37. The
  poller came to 159 words and spills into thread 2's quarter.

- The 2026-12-17 night (ccTalk and Atari SIO; two agents started
  together at 01:02) took 24 to 61 minutes a program from its first
  line to green on both backends. The ccTalk pair took 24 and 26
  minutes, but its RTL scenarios run a scaled build with a 300-clock
  bit, not 9600 baud; the model ran the 9600-baud build. Its first TX
  polarity was wrong (the line sat low from reset) and was changed to
  drive an NPN transistor before the model went green. The first RTL
  run (14 scenarios, 1.26 M clocks) was over the time budget, so three
  scenarios were made model-only and the remaining 11 passed again at
  01:47. The SIO pair took 53 and 61 minutes, at the signed-off
  45.45 MHz clock and 19,040 baud: a model bench in which several model
  devices drove one pad hung for about 15 minutes until a wired DATA IN
  bus was added, and the first RTL run was stopped by the agent because
  a scenario with a 20 ms time-out was not yet model-only. Both RTL runs
  shared the machine with eight shards of the tools suite.

- Later the same night (the Amiga keyboard link and M-Bus; two agents
  started together at 03:06) took 22 to 30 minutes a program from its
  first line to green on both backends. The Amiga pair took 30 and 26
  minutes at the signed-off 45.45 MHz clock. The first RTL run passed 2
  of 3: the two-thread scenario failed on bookkeeping in the reference
  model. The two such errors found that night (a resync 1 counted as a
  data change, a passive probe that missed a handshake hidden under a 1
  bit) were fixed in the model, not in the programs. The M-Bus pair took
  about 22 and 27 minutes, but only on a scaled build with a 300-clock
  bit, not 2400 baud: its RTL scenarios run that build. The first RTL
  run (8 scenarios, 815 k clocks) passed, five were then made model-only
  to keep the RTL set to three, and the three passed again at 03:46. The
  2400-baud model scenarios first failed on an edge tolerance of 9
  clocks (a bit is 18,937.5 clocks, so an edge can be half a clock off
  whole clocks); with 10 clocks they passed at 04:27, 74 and 79 minutes
  after each program's first line. Both agents' RTL runs shared the
  machine with eight shards of the tools suite each.

- The next night (PROFIBUS DP and LocoNet; two agents started together
  at 23:14 on 2026-12-17) took 18 to 38 minutes a program from its
  first line to green on both backends, all at the signed-off 45.45 MHz
  clock. The PROFIBUS pair took 38 minutes (the slave) and 33 (the
  master) at the real 500 kbit/s on both backends. Its first version
  used a half-bit tick and sampled the stop bit in its middle, as the
  M-Bus programs do; with a master 0.3 % fast the slave lost the second
  telegram, because half a bit was too little time for the work between
  characters, and the lateness grew from character to character. Both
  programs were reworked to a quarter-bit tick with the stop bit sampled
  a quarter in (23:38 to 23:41). The master's sync time was then
  lengthened so a request never comes less than 33 idle bit times after
  the last stop bit. The RTL passed 3 of 3 at 23:59. `loconet_node` took
  18 minutes, but only on a scaled build with a 640-clock bit, not 60
  us: its RTL scenarios run that build, and the model ran the 60 us
  scenarios too (green at 23:39). Its RTL run passed 3 of 3 at 23:45.
  Both agents' RTL runs shared the machine with eight shards of the
  tools suite each.

- Later the same night (the IBM PC/XT keyboard link and
  Maerklin-Motorola; two agents started together at 02:16 on
  2026-12-18) took 15 to 16 minutes a program from its first line to
  green on both backends, all at the signed-off 45.45 MHz clock. The XT
  pair ran at its real 100 us bit on both backends; its model module
  passed (14) at 02:33 and the RTL 3 of 3 at 02:34. The
  Maerklin-Motorola pair's model module passed (15) at 02:27 and the
  RTL 3 of 3 at 02:36, but the RTL scenarios run a scaled build with a
  16-clock tick (the line 5.68 times faster than a track, the same words
  and tick counts); only the model ran the real 2 us tick. Its first
  line and clean assembly times are logged with a "~" for the central
  and the decoder's first line, so the table says "about". After
  comments were changed to plain ASCII names its model module passed
  again (15) at 02:56. Both agents' tools-suite shards finished at 03:37
  and 03:40, with only the one failure that comes from running in a git
  worktree. The two agents shared the machine.

- Later still (PJON SoftwareBitBang and HART; two agents started
  together at 04:28 on 2026-12-18) took about 15 and 23 minutes from
  the first line to green on both backends. `pjon_node` passed 2 of 2
  on the RTL between 04:44 and 04:46 and 7 of 7 on the model at 04:47;
  its first line and clean assembly are logged with a "~", so the table
  says "about". Only one of its model scenarios runs mode 1's real
  11.0 us tick; the others and both RTL scenarios run a 128-clock tick,
  3.9 times faster. `hart_master` passed 2 of 2 on the RTL at 04:51 and
  7 of 7 on the model at 04:54. Its RTL scenarios run on slower board
  clocks, 15.05 MHz (the transmitter, a scaled build with one preamble
  character instead of five) and 1.90 MHz (the receiver alone); the
  signed-off 45.45 MHz clock ran on the model only. Its first RTL run
  failed one scenario because the test started the answer before the
  program was loaded; the test was fixed, not the program. Each agent
  ran only the tools-suite files its program touches (30 and 33
  passed); the rest of the suite was left to the merge. The two agents
  shared the machine.

- Late on 2026-12-18 (SAE J1850 PWM, OpenTherm and the TI link; three
  agents started between 23:23 and 23:34) took 10 to 17 minutes a
  program from its first line to green on both backends, and the TI
  link 29 minutes to its shipped form. `j1850_pwm` passed 9 of 9 on the
  model at 23:36 and 3 of 3 on the RTL at 23:42, at the real 41.6
  kbit/s rate; its first line is logged with a "~", so the table says
  "about". The two OpenTherm programs passed 11 of 11 on the model at
  23:35 and 3 of 3 on the RTL at 23:40; the RTL ran a scaled bit time
  (a half bit of 192 clocks instead of 22,725), and only one model
  scenario runs the real 1000 bit/s. `tilink_node` passed its first
  four model scenarios at 23:44 and 3 of 3 on the RTL at 23:49; a test
  then found that a partner turning round within one clock could make
  the node miss the end of a bit, the program got a guard (idle ticks
  after each received byte), and the full set passed again, 9 of 9 on
  the model at 00:03 and 3 of 3 on the RTL at 00:07 on 2026-12-19. The
  link is self-timed, so its RTL runs the real link at 45.45 MHz. Each
  agent ran only the tools-suite files its program touches; the rest of
  the suite was left to the merge. The three agents shared the machine.
- After midnight on 2026-12-19 (AS-Interface, the PlayStation controller
  link and pulse dialing; the first two agents started at 00:12, the
  third at 00:44) took 12 to 33 minutes a program from its first line to
  green on both backends. The AS-i pair passed 10 of 10 on the model at
  00:27 and 3 of 3 on the RTL at 00:32, every scenario at the real
  166.7 kbit/s. The PlayStation pair passed 4 of 4 on the RTL at 00:37;
  the model tests then found faults in both programs (the pad's record
  and /ACK handling, and the console missing /ACK at its slowest clock),
  and the fixed programs passed 4 of 4 on the RTL again at 00:53, at the
  real 250 kHz; the table counts to 00:53. The pulse dialing pair passed
  14 of 14 on the model at 01:08 and 3 of 3 on the RTL at 01:09; one
  break at the real 1 ms tick ran on the model only, and the RTL ran a
  scaled tick of 80 clocks. Each agent ran only the tools-suite files
  its program touches; the rest of the suite was left to the merge. The
  agents' times overlapped.
- Later on 2026-12-19 (Somfy RTS and the Macintosh M0110 keyboard link;
  the agents started at 01:28 and 01:27) took 8 to 28 minutes a program
  from its first line to green on both backends. The Somfy pair passed on
  the model at 01:41 and 01:43 on a scaled tick and 3 of 3 on the RTL at
  01:48, on a tick of 16 clocks for 75.5 us (214.5 times faster than a
  remote); one first frame at the real tick passed on the model only, and
  the table counts the sender to 01:48, when that frame and the RTL had
  both passed. The M0110 pair passed 10 of 10 on the model at 01:57 and
  3 of 3 on the RTL at 02:01, at the real link rate; the two
  quarter-second scenarios ran on the model only, on a 4.545 MHz board.
  The M0110 RTL run took 410 s of wall time on a shared machine,
  as its scenarios run the real link rate. Each agent ran only the
  tools-suite files its program touches; the rest of the suite was left
  to the merge. The agents' times overlapped.
- Later still on 2026-12-19 (the UPDI programmer and Oregon Scientific
  v2.1; both agents started at 02:17) took 13 to 29 minutes a program
  from its first line to green on both backends. `updi_host` passed 17
  on the model at 02:41 and 4 of 4 on the RTL at 02:43, at 115200 baud
  and 45.45 MHz, as a 126-word program. The shipped version, one word
  more (127), passed 18 on the model and 4 of 4 on the RTL at 02:51,
  and the table counts both times, as for
  `tilink_node`. The Oregon pair passed 3 of 3 on the RTL at 02:39, on a
  tick of 16 clocks for 61.035 us (173.4 times faster than a sensor),
  and 15 of 15 on the model at 02:41 (330 s); one copy at the real tick
  passed on the model only, and the table counts the sender to 02:41,
  when that copy and the RTL had both passed. Each agent ran only the
  tools-suite files its program touches; the rest of the suite was left
  to the merge. The agents' times overlapped.
- At the end of that night on 2026-12-19 (Bell 103 and Allen-Bradley
  DF1; both agents started at 03:45) took 9 to 17 minutes a program
  from its first line to green on both backends. The Bell 103 pair
  passed 13 on the model at 03:57 and both RTL scenarios at 04:00, on a
  time base 6.72 times faster than the real rate (a bit of 22,528
  clocks instead of 151,500); two bodies ran at the real rate on the
  model only. `df1_node` passed 8 on the model at 04:01, one of them at
  the real 19200 baud, and 5 of 5 on the RTL at 04:07 on a scaled bit
  of 256 clocks. Each agent ran only the tools-suite files its program
  touches; the rest of the suite was left to the merge. The agents'
  times overlapped.
- Last on 2026-12-19 (the WWVB time code generator; the agent started
  at 04:33) took 14 minutes from its first line at 04:36 to green on
  both backends. `wwvb_gen` assembled clean at 128 words at 04:43 (the
  first draft took 162), passed 6 of 6 on the model at 04:45 and 2 of 2
  on the RTL at 04:50, on a scaled tick of 2 clocks for 1 ms. One
  model body ran a minute at real seconds, on a 1 ms tick of 8 clocks
  (an 8 kHz board); real seconds at 45.45 MHz were not simulated. The
  agent ran only the tools-suite files its program touches.
- The HP-IL loop device (`hpil_device`; the agent started at 04:33 on
  2026-12-19, beside the WWVB agent) took 17 minutes from its first line
  at 04:34 to green on both backends at 04:51, at the real rate and the
  signed-off clock. Its first receiver was too slow for back-to-back
  1 us pulses and was rewritten; the final form assembled clean at 128
  words at 04:46. That version was written from secondary summaries,
  and it was held off `main` because its pulse-level figures had not
  been checked against an HP document. HP's interface specification
  (82166-90017) was then read, and it showed three faults: the rest
  between bits was 0.99 us, below the 1.9 us minimum; a ringing pulse
  the specification says to ignore was rejected; and a frame ended
  after about 10.6 us of quiet instead of at its sync bit. The
  correction took about 25 minutes, 23:22 to 23:47 the same day: 103
  words, the model 21 passed and the RTL 3 of 3 (commit 7362eb3, 23:55).
  The table gives both times. The first green run was green against
  tests written from the same unchecked figures, which is why the
  specification was read before the program went to `main`.
- The night of 2026-12-20/21 (Apple LocalTalk, the Dreamcast's Maple
  bus and Z-Wave; three agents started at 23:15) took 20 to 52 minutes
  a program from its first line to green on both backends, all at the
  real rate on the signed-off clock. `ltalk_node` passed on the model
  at 23:50 and 2 of 2 on the RTL at 00:01; `ltalk_send` went green at
  00:21 after the model tests had found two tick counts off by a factor
  of two, and all three LocalTalk RTL scenarios passed again on the
  final files at 00:28. The Maple agent's log says its times before
  23:58 were written ahead of the clock, so `maple_host`'s first line,
  clean assembly and model green are approximate (its log gives 23:25
  for the first line, its write-up about 23:38); its RTL green, 23:58,
  was read from the shell's clock. `maple_dev` followed from 00:01 to
  00:25. `zwave_rx` passed on the RTL at 23:49; `zwave_tx`'s first RTL
  run failed in the test bench (a blocking host push polled past its
  limit while the program drained INQ), and after the bench was fixed
  all three Z-Wave RTL scenarios passed at 00:13. The RTL ran about 600
  to 1,150 clocks a second for LocalTalk, whose line model runs in
  Python every cycle. Each agent ran only the tools-suite files its
  programs touch; the rest of the suite was left to the merge. The
  agents' times overlapped.
- Later the same night (the SD card host and the Apple II Disk II; two
  agents started at 00:56 on 2026-12-21) took 12 to 19 minutes a
  program. `sd_host` assembled clean at the first try; its first model
  run had one failure (CLK high 12 clocks instead of 16 in the receive
  loops, a schedule of the program's own), fixed before green at 01:14,
  and its two RTL scenarios ran at a scaled 1.89 MHz SD clock (the real
  100 to 400 kHz of identification ran on the model only). The Disk II
  pair ran at the real 4 us cell: `disk2_write` green on the RTL at
  01:21 after a fix for the deadline checker's rule on `RET`, and
  `disk2_read` at 01:30 after its first build (375 words) overlapped
  its field buffer and the inverse table was packed two entries a word.
  Two of the Disk II RTL scenarios are whole sectors, about 600 k
  clocks and 7 to 8 minutes each.
- Later that night (the Nexa remote and the ADS-B receiver; two agents
  started at 02:08 on 2026-12-21) took about 5 to 14 minutes a program,
  each spending its first minutes on the sources before the first line.
  `nexa_tx` and `nexa_rx` were both green on the RTL at 02:26, on a
  scaled tick 184.7 times faster than the real one (a real frame is 3.6
  million clocks; the real tick ran on the model). `adsb_rx` was green
  on the RTL at 02:21 at the real 1 Mbit/s; its first line and clean
  assembly are logged only to the nearest few minutes ("about").
- Last that night (ARINC 717 and the Commodore 64 tape; two agents
  started at 03:03 on 2026-12-21) took about 9 to 15 minutes a program.
  `a717_tx` and `a717_rx` were both green on the RTL at 03:18, on a
  scaled 256-clock half-bit with subframes of 3 and 4 words; the
  fastest real rate ran on the model. Their first version took the sync
  words and the bit order from the director's brief; before the merge
  both were checked against the Holt HI-3717 data sheet (DS3717 Rev. B),
  which agrees, and only comments changed, so the times stand.
  `c64tape_save` and `c64tape_load` were both green on the RTL at 03:25
  on a board clocked at 1.5 MHz (a block at the real rate is millions of
  clocks); a third RTL scenario, the loader's fault, was added and
  passed at 03:31. Their first lines are logged only to the nearest few
  minutes ("about").
- The next night (an Ethernet ping station, FDX-B and the Game Boy
  Printer; three agents, 2026-12-22) took about 6 to
  34 minutes a program. `eth_ping` was green on both backends at 23:33;
  its first line and clean assembly are logged only to the nearest few
  minutes ("about"). Its buffer had to shrink from the brief's 512 bytes
  to 288, because code and data share the 512-word memory. `fdxb_tag`
  and `fdxb_reader` were green on the RTL at 23:34 and 23:44 on a
  scaled field (a real telegram is 1.39 million clocks; the real 134.2
  kHz ran on the model); the reader's first model run failed and was
  fixed with a half-bit phase shift before the header, and the final set
  of four RTL scenarios passed at 00:03. `gbprinter_dev` passed its own
  RTL scenario at 23:50, but the two-thread pair scenario hung: the
  printer, starting first, saw the console's clock pin low from reset.
  After the fix (wait once for the clock to be high) and a test change
  (the scenarios that feed a packet while it is sent now check only that
  no gap is short), the module was green on both backends at 00:06 on
  2026-12-23, which is the console's time to green; the RTL runs a
  scaled clock with one-tile packets.
- The same night, two more agents (line 21 captions and FlexRay,
  2026-12-23) took 5 to about 19 minutes a program. `cc608_enc` and
  `cc608_dec` were green on the RTL at 00:43 and 00:50 with no scaled
  time: line 21 is the field's 21st line, so the RTL runs from the start
  to line 22 or 23 of the first field 1. Both run at 50 MHz, the clock of
  `composite_ntsc`, whose raster the encoder reuses. `flexray_tx` and
  `flexray_rx` were green on the RTL together at 01:01, at the real
  2.5 Mbit/s; the FlexRay agent spent 00:38 to 00:42 on its reference
  model before the first line, and its times are logged only to within a
  few minutes ("about"). Four bugs were found and fixed while it wrote
  them (TxEN one bit early, the receive buffer over the CRC table, a
  broken BSS that only delayed the edge, a 17-bit TSS accepted).
- Last that night (NFC-V and SRXL2; two agents started at about 01:19
  on 2026-12-23) took about 6 to 14 minutes a program, each spending
  its first minutes on the sources and its reference model before the
  first line. A real NFC-V INVENTORY and its answer is about 270 k
  clocks, so the RTL scenarios give both programs the timings of a
  doubled carrier rate (set by the host; the programs do not change)
  and the real rate runs on the model; `nfcv_card` was green on the RTL
  at 01:36 and `nfcv_reader` at 01:41. The NFC-V agent's log gives its
  first times as estimates it later called too late; the times in the
  table are from its draft write-up, taken from WSL `date` and the log
  stamps ([FLEXIBILITY_SOURCES](FLEXIBILITY_SOURCES.md)). `srxl2_device`
  and `srxl2_master` were green on the RTL at 01:41 and 01:49 at the
  real 115200 baud; the device's half-bit tick was first computed wrong
  by hand (68/256 for 73/256) and fixed on the way.
- Then quad-SPI flash and USB Power Delivery (two agents started at
  02:06 on 2026-12-23) took 11 and about 8 minutes from the first line,
  each spending its first minutes on the sources (the Winbond W25Q128JV
  data sheet; Chromium EC and Linux code, since the USB PD specification
  was not downloaded) before the first line. `qspi_flash` was green on
  the RTL at 02:22 and `usbpd_sink` at 02:27, both at their real rates.
  One bug each was found on the model and fixed before the RTL ran: the
  flash reader's nibble gather shifted one place too few, and the PD
  receiver ran an extra CRC step at the EOP. After the director found
  the TI TUSB422 data sheet's timing table, the PD agent cited it and
  measured the line after the end of each message inside its windows
  before the merge; that check is not in the time to green. Later the
  same day the USB PD specification (Revision 3.3) was downloaded and
  read: it showed the GoodCRC going out 18 to 19 us after the message,
  under the 25 us inter-frame gap, and TXEN rising too early before the
  first edge. The director fixed both in the firmware and added tests
  for them; that fix is not in the time to green either.
- Then VITC and MSF (two agents started at 02:53 and 02:52 on
  2026-12-23) took about 10 minutes for `vitc_enc` and 8 and 6 minutes
  for `msf_gen` and `msf_rx` from the first line, each spending its first
  minutes on the sources (ITU-R BR.780-2 from an archived copy, IS 12429
  Part 2 and FFmpeg's reader, since SMPTE 12M is sold; NPL's two-page MSF
  document) and on a model before the first line. `vitc_enc` was green on
  the RTL at 03:11 at the real bit rate; `msf_gen` and `msf_rx` at 03:10
  and 03:14 on a scaled tick. On the way, the VITC agent found that an
  edge staged in a stretch of 6 slots or more may land a clock late, so
  its 8-bit send loop was unrolled; the MSF agent's first generator, with
  a parity subroutine, was 128 words and was flagged by the checker, so
  the parities are now counted as the bits go out.
- Then TPI, DYNAMIXEL and PT2262/EV1527 (three agents started at 23:26
  and 23:27 on 2026-12-23) took 6 and 8 minutes for `tpi_host` and
  `tpi_target`, 24 and 12 minutes for `dxl_servo` and `dxl_master`, and
  19 and 13 minutes for `pt2262_tx` and `pt2262_rx` from the first line,
  each spending its first minutes on the sources (Microchip DS40002060A
  and avrdude; the ROBOTIS e-Manual and the RevEng catalogue; the
  PT2262, PT2272 and RT1527/EV1527 data sheets, rtl_433 and two
  rtl_433_tests captures) and on a model before the first line. On the
  way, the TPI agent found that at a 16-clock tick a staged TPICLK edge
  could land a clock late, so the floor is 17 clocks, and measured that
  its target follows TPICLK only to about 260 kHz and can answer 220 ns
  after the falling edge, past the data sheet's 200 ns; the DYNAMIXEL
  agent found that 1 Mbit/s is out of reach (the fastest proved rate is
  378 kbit/s) and that an instruction between the start-edge wait and
  the tick write cost 4 clocks of lag, so the write was moved ahead of
  it; the PT2262 agent read in the data
  sheet that the EV1527's unit, 4 lck, is 32 oscillator clocks, and
  found that inside a burst the PT2262 and EV1527 formats are one
  waveform.
- Then CAN FD, Qi and Wireless M-Bus (three agents, started together on
  2026-12-24) took 6 minutes for `canfd_tx`, 8 and 9 minutes for
  `qi_rx_tx` and `qi_decode`, and 6 and 14 minutes for `wmbus_t_tx` and
  `wmbus_t_rx` from the first line to green on both backends. Only these
  durations are quoted for them: the agents' wall clocks that night were
  unreliable, so their clock times are left out of the table. Each agent
  spent its first minutes on the sources (Bosch's CAN FD specification
  1.0 and the RevEng catalogue; WPC's Qi Communications Physical Layer
  v1.3 and Parts 1 and 2 v1.2.3; TI's AN067, rtl_433 and RevEng for
  Wireless M-Bus) and on a model. On the way, the CAN FD agent found
  that a receiver for the real 2 Mbit/s data rate could not be written
  that way: a 17- or 21-bit CRC over the stuff bits, in software on
  every bit, tops out near 870 kbit/s by its estimate, and the ACK is
  due inside the CRC delimiter (a slower receiver came the next day,
  below); the Qi agent's first test caught a
  byte count off by one, and a count of the decoder's byte-end path (37
  slots) raised its RTL tick; the Wireless M-Bus agent's first receiver
  did not fit in 128 words or in its deadlines and was rebuilt around
  `SHI` and a table in thread 2's quarter, and a rate probe found that it
  decodes only 91 to 106 kchip/s, short of the 88 to 112 a receiver
  should take.
- Then T5577, IEBus and SAME (three agents, started together on
  2026-12-24) took 8 and 8 minutes for `t5577_writer` and `t5577_tag`,
  15 minutes for `iebus_node` (its reference model took 5 minutes
  before that), and 6 and 4 minutes for `same_enc` and `same_dec`, from
  the first line to green on both backends. Only these durations are
  quoted for them, as for the three before. Each agent spent its first
  minutes on the sources (Microchip's ATA5577C data sheet; the Renesas
  SH7262/SH7264 manual's IEBus section and NEC's uPD6708 and uPD72042B;
  47 CFR 11.31 and NWS Instruction 10-1712) and on a model. On the way,
  the T5577 agent found that the data sheet does not say where a gap
  separation is measured and made the writer meet both readings; the
  IEBus agent found that no NEC or Renesas document read gives the bit
  timing, took it from published measurements of Toyota buses and
  marked it unchecked, and found that the sources give NEC mode 1 for
  AVC-LAN; the SAME agent found the bit
  order stated only in the NWS instruction and left out the two-tone
  attention signal, which one square wave cannot carry.
- Then DCS, NAVTEX and KeeLoq (three agents, started together late on
  2026-12-24) took about 7 and 7 minutes for `dcs_tx` and `dcs_rx`,
  about 5 and 15 minutes for `navtex_tx` and `navtex_rx`, and about 5
  and 7 minutes for `keeloq_tx` and `keeloq_rx`, from the first line to
  green on both backends. Only these durations are quoted for them, as
  for the six before. Each agent spent its first minutes on the sources
  (ETSI TS 103 236; ITU-R M.476-5, M.625-4 and M.540-2; the HCS301 data
  sheet DS21143B, the published description of the KeeLoq cipher and two
  open implementations of it) and on a model. On the way, the DCS agent
  found that a generator polynomial ETSI does not print reproduces all
  83 codewords of its Table 2, that no document read defines the
  turn-off code (it is marked unchecked), and that the decoder's rate
  window has under 0.5 % to spare on the fast side; the NAVTEX agent
  found that the receiver tracks a sender 1 % off rate and loses the
  slot grid at 2 %, and hit one bug on the way (the data sample borrowed
  the pair counter's register); the KeeLoq agent found that the data
  sheet says the counter steps both at each press and after every
  transmission, and chose one step a press.
- Then CCSDS CLTU, JJY and SMBus (three agents, started together on
  2026-12-25) took 7 and 6 minutes for `cltu_tx` and `cltu_rx`, about 8
  and 9 minutes for `jjy_gen` and `jjy_rx`, and 20 and 8 minutes for
  `smbus_device` and `smbus_host`, from the first line to green on both
  backends. Only these durations are quoted for them, as for the six
  before. Each agent spent its first minutes on the sources (CCSDS
  231.0-B-4 and the Yamcs test vectors; NICT's JJY page and its two
  time-code figures; the SMBus specification 3.1) and on a model. On
  the way, the CLTU agent found that the standard's drawing of the tail
  shows 72 bits where its text and note give 64 (the programs follow the
  text); the JJY agent found no source for the Morse speed of the call
  sign and chose the unit, marked unchecked; the SMBus agent found that
  the device does not fit beside the host in 512 words, restructured the
  device twice to answer inside the 54 clocks the 400 kHz class leaves,
  and fixed the host's START hold (148 clocks against Table 2's 182)
  after its own timing check caught it.
- Then Bluetooth LE advertising and the IEEE 802.15.4 O-QPSK PHY (two
  agents, started together on 2026-12-25) took 6 and 7 minutes for
  `ble_adv_tx` and `ble_adv_rx` and 9 and 8 minutes for `oqpsk_tx` and
  `oqpsk_rx`, from the first line to green on both backends. Only these
  durations are quoted for them, as for the six before. Each agent spent
  its first minutes on the sources (the Bluetooth Core Specification
  v5.4 Vol 6; IEEE Std 802.15.4-2006) and on a model. On the way, the
  BLE agent's tests caught two bugs: the receiver's header mask
  clobbered by its own whitening subroutine, and a first staged edge
  that could land a tick early (fixed by anchoring with `SETD 2`). The
  O-QPSK agent found that a receiver at the real chip rate is out of
  reach in firmware (it would need a hardware correlator) and wrote it
  at about a tenth of the rate.
- Then the Arm ITM trace on SWO (one agent, 2026-12-25) took about 8
  minutes for `itm_swo_tx` and about 5 for `itm_swo_rx`, from the first
  line to green on both backends. The agent read the sources first (the
  ARMv7-M ARM, DDI 0403D, Appendix D, and the CoreSight Components TRM,
  DDI 0314H, 11.11.2) and wrote a model. Its log has two clock notes
  that disagree by a few minutes, so its times are given as "about".
  On the way it found that SWO's Manchester is the opposite convention
  to the bit engine's encoder (the INV bit fixes it) and that the
  decoder's missing-transition flag is exactly the TPIU's stop symbol.
- Then the CAN FD receiver (one agent, 2026-12-25) took about 15
  minutes for `canfd_rx`, from the first line to green on both backends.
  It came after an earlier attempt that night at a receiver for the real
  2 Mbit/s data rate, which came to about 910 words of the 512 by count
  and was not finished. This one is a single thread at a lower rate,
  proved at up to 541 kbit/s data. On the way the agent found that the
  earlier one-thread estimate of about 870 kbit/s had left out the byte
  store and the counter reload.
- Then AIS, SSR Mode A/C and VHF DSC (three agents at once, late on
  2026-12-25). AIS took 7 minutes for `ais_tx` and 12 for `ais_rx`;
  Mode A/C 7 minutes for `modeac_xpdr` and 3 for `modeac_rx` (about 22
  minutes from the model's first line to the last green run, after the
  receiver was given a finer tick and the reply delay was centred); DSC
  about 10 minutes for `dsc_tx` and about 36 for `dsc_rx`, which
  includes a rerun of its RTL scenarios after it was changed to report
  both copies of the format specifier. Each agent read its sources and
  wrote a reference model first. On the way the DSC agent found two
  constants in its work order wrong against ITU-R M.493-16 (the VHF dot
  pattern is 20 bits, not 20 bit pairs, and the EOS goes three times in
  DX and once in RX); the AIS agent found that no bit reversal is needed
  by hand, since the bit engine sends LSB first as M.1371 asks; the
  Mode A/C agent's first receiver, on the transponder's tick, missed
  0.35 us pulses 0.10 us early, so the receiver runs a tick twice as
  fine.
- Then SGPIO and eBUS (two agents at once, on 2026-12-26). SGPIO took
  about 7 minutes for `sgpio_init` (after about 10 minutes reading
  SFF-8485 and planning) and about 13 for `sgpio_target`; eBUS about 41
  minutes for `ebus_master`, rewritten twice to fit the word budget (a
  first form that built the expanded telegram in memory came to 322
  words; expanding and adding to the CRC symbol by symbol brought it to
  250), and about 22 for `ebus_slave`. On the way the SGPIO agent found
  the edges in its work order reversed against SFF-8485 (the lines
  change on the SClock rise and are latched on the fall, 7.2 and Table 5
  note b) and followed the document, and its first target served the
  host only at SClock rises, so a bus parked low could never be read;
  the eBUS agent found that eBUS's CRC is the remainder of the expanded
  symbol stream itself, crc = T[crc] ^ symbol, which a stock CRC-8
  routine gets wrong, and ran it on the CRC unit as a byte divider.
- Then FlySky i-BUS, INSTEON and ACARS (three agents at once, later on
  2026-12-26). i-BUS took about 7 minutes for `ibus_servo_rx` and about
  9 for `ibus_sensor`; both first drafts spilled past their 128-word
  quarter (140 and 131 words) and were cut to fit. INSTEON took 18
  minutes for `insteon_tx` and 9 for `insteon_rx`; ACARS about 10 for
  `acars_tx` and about 16 for `acars_rx`, most of it the RTL run. On the
  way the ACARS agent found that phase-continuous MSK's square wave is
  biphase mark of "this bit equals the one before", so the transmitter
  needs no phase accumulator, and the INSTEON agent found that the free
  INSTEON paper names its CRC only as a 7-bit shift register, so the
  function came from a published RF reverse-engineering, unchecked on
  powerline.
- Then the Toyota TPMS sensor and the Daikin infrared remote (two agents
  at once, after them on 2026-12-26). TPMS took 5 minutes for `tpms_tx`
  and 7 for `tpms_rx`; Daikin about 14 for `daikin_tx` and about 12 for
  `daikin_rx`. On the way the TPMS agent found that the bit engine's
  Manchester encoder cannot make differential Manchester, so the sender
  keeps the line level in code position, with two copies of its bit
  loop, and that the decoder's header speaks of three trailer bits where
  both recordings show one. The Daikin agent found that its two sources
  differ by up to 20 % in their times and that one sends no leader, and
  that one of IRremoteESP8266's test states has wrong sums, so it checks
  only the timing.
- Then the COSPAS-SARSAT distress beacon, FLEX paging and the
  DisplayPort AUX channel (three agents at once, on the night of
  2026-12-27/28). SARSAT took 5 minutes for `sarsat_tx` and 7 for
  `sarsat_rx`; FLEX 12 for `flex_tx` and 12 for `flex_rx`; DP AUX about
  15 for `dpaux_source` and about 12 for `dpaux_sink`. On the way the
  DP AUX agent found that an exact 0.5 us UI would need a fractional
  tick whose edges vary by up to 66 ns, against the 24 ns DisplayPort
  allows, so the programs send at 24 clocks, 0.528 us, and that the
  standard has a sink answer a read of an address it does not hold with
  ACK and zeros, not NACK. The FLEX agent found that sync 1 is sent
  inverted, unlike the data words, and had to cut `flex_tx` three times
  to fit; its RTL set was cut to fit the simulation budget and ran green
  again at 00:14.
- Then Wake-on-LAN, EnOcean and MAVLink 2 (three agents at once, later
  on 2026-12-28). `eth_wol` took 11 minutes; `enocean_tx` 11 and
  `enocean_rx` 13; `mavlink_gcs` about 18 from its first line, and the
  author's summary gives about 15 for each MAVLink program. The EnOcean
  agent found that the preamble and start of frame are the 8/12 code of
  the byte 0xB6, so one loop sends the whole frame; its first guess,
  0xAA, was caught by the model test before any firmware ran. Its
  repeats scenario first failed on the RTL on a bug in the test (the
  host popped before the player had played the last frame), fixed in
  the test. The MAVLink agent first gave the node its own receiver
  thread, which did not fit next to the ground-station parser in 512
  words, and replaced it by the shared parser: together the pair takes
  500 words.
- Then Philips RC-MM, PIC ICSP and HCS08 BDM (three agents at once,
  later on 2026-12-28). `rcmm_tx` took about 8 minutes and `rcmm_rx`
  about 17; `icsp_prog` 12 and `icsp_device` 13; `bdm_host` about 8 and
  `bdm_target` about 23. The RC-MM receiver's window test found a real
  defect: waited through a subroutine, the symbol windows ran late and
  spaces 2.4 periods off nominal were misread; the windows were made
  inline, and the program grew from 114 to 139 words. The ICSP agent
  found that the programming specification overruled its work order four
  times (the key LSb first, 33 entry clocks, no Load PC Address, TENTH
  250 us), and cut the device's memory to 8 words to fit 128. The BDM
  agent's first target called its receive and send code as subroutines
  and missed bits; the redesign decodes the command from its first seven
  bits and keeps up to a 5 MHz BDC clock, not 6 or 8.
- Then 9600 baud packet radio (G3RUH) and the DNP3 data link layer (two
  agents at once, later on 2026-12-28). `g3ruh_tx` took about 11
  minutes and `g3ruh_rx` about 10; `dnp3_master` 9 and
  `dnp3_outstation` 13. The G3RUH agent's first full model run failed
  four receiver cases: the test bench clocked a line past its end, and a
  held line unscrambles into junk octets and an abort report. It was
  not a firmware fault; the tests now end every line in idle flags, and
  the receiver's header says what a held line does. The DNP3 agent's
  first master bug was an address stored unmasked, which made the
  answer compare fail; it found that opendnp3 ignores CONFIRMED USER
  DATA before a reset where the work order said NACK, and followed
  opendnp3; and it cut the outstation's buffer from 32 bytes to 20 so
  that the pair fits 499 of the 512 words.
- Then u-blox UBX, the IEC 60870-5-101 link layer and OSDP (three
  agents at once, on the night of 2027-01-01/02). `ubx_host` took 80
  minutes to green on both backends (14 to the model) and `ubx_gnss`
  65; `iec101_master` 78 and `iec101_outstation` 67; `osdp_cp` 90 and
  `osdp_pd` 80. The 512 words bound all three pairs. The first UBX
  stand-in was 282 words and did not fit beside the 268-word host. The
  first IEC 101 pair needed about 600 words, so user data was cut to 8
  bytes each way and the master's retries, the class matching and the
  error reports were dropped. The first OSDP drafts were 243 and 227
  words, and the PD lost broadcast, checksum mode and length NAKs. The
  OSDP tests found a bug before green: short replies' CRC overwrote the
  format byte of a preloaded card reply. A 9600-baud OSDP run found the
  turnaround 99 clocks short, fixed by one more tick. The simulators ran
  slowly on a shared machine: the UBX RTL run alone took 44 minutes of
  wall time.

## Three time measures

The README gives one time measure, the one in this page's table: from a
program's first line to green. Two others appear in these documents,
and the three nest. For NEC: the table below's 1.9 hours run from the
session start (reading the specification and writing the model
included) to green; the table above's 64 and 56 minutes run from each
program's first line to green; and the [AI_USE](writeup/AI_USE.md)
"Scale" figures (104 to 241 minutes an
item in that batch) run from an agent's first log line to its last,
summaries, recounts and waiting included.

Hours to green for the first seven post-hardware protocols, from the
session start to the first run green on both backends (`PROGRESS.md`
timestamps). The summaries, recounts and some re-runs took later
sessions after the account's session limit cut the agents off.

| Protocols | Hours to green |
|---|---|
| NEC infrared | 1.9 |
| 1-Wire | 1.7 |
| LIN | 2.0 |
| HDLC | 2.0 |
| Wiegand | 0.4 |
| DMX512 | 0.5 |
| DShot | 0.6 |

## A restricted-reading trial (2026-11-07, X10)

A judge's objection (`judge/2026-11-07`, change 3) was that every program
above came from agents that had read the whole design. One item tested
the narrower case. The agent that wrote `x10_tx` and `x10_rx` (X10
powerline, commit 2197ee7) was allowed to open only what a newcomer would be
handed:

- `firmware/PORTING.md`, `docs/CAPABILITY.md`, `docs/ISA.md`,
  `docs/SEMANTICS.md` and `tools/loomasm/README.md`;
- the test harness (`bench.py`, `fw_backend.py`, `conftest.py`,
  `test/test_fw.py`) and one test module as a pattern;
- the X10 sources on the web.

It opened no `.loom` program, no other protocol model, no
`firmware/README.md` and no decision log. Its log lists every file it
opened. The rule was given by instruction and the log is the agent's
own; nothing enforced it. It is still an AI agent, so this does not
replace a program written by a person, which is listed for Thomas.

Result: both programs, first line to green on both backends, in 19 and
18 minutes (10:46 to 11:05). That is as fast as the agents that could
read everything. The agent recorded 13 points of friction. The ones that
cost time were these:

- the early staged-edge hazard of PORTING section 5, which hit it after
  `SETD 2`, not only after `SETD 1` as the page then said (it now gives
  the general rule);
- the host API, known only from one test module;
- where `.tick` must sit in a source;
- what a program load costs in clocks;
- that a debug read of a running thread's registers is not meaningful;
- getting the X10 primary sources (about 8 minutes).

Its six suggested additions to PORTING.md are in its own progress log,
which is not in the repository.

## A judge-style trial (2026-11-19, 74HC595)

After an organiser said judges may try a protocol of their own in
simulation, a fresh agent playing a judge wrote a 74HC595 seven-segment
driver from `firmware/PORTING.md` and `docs/TRY_IT.md` alone: 303 s
from opening the guide to RTL green, 58 words. The time is from the
director's night log of 2026-11-19 (in the working scratch directory,
not in the repository); no log of the trial itself is in that
directory. Its
program passed `--strict` with a staged edge 1 to 3 clocks late, which
led to `loomasm --staged-edges` (`docs/TRY_IT.md`, "The late staged
edge"). It was integrated on 2026-11-23/24 (commit 205ac17) as
`hc595_seg7`: the datasheet figures were checked against the PDF and
the late tail was fixed, which made it 60 words. It is not one of the
157: it was written on the Ethernet RTL, not on fdd16ef's, as a test
of the guide. The MFM, EPC Gen2, IEEE 802.15.4, RDS and NFC-A pairs
were written on the same RTL but as timed D-035 items, so they count
(ten of the 332) and
`hc595_seg7` does not.
Like every program here, its author was an AI agent.

## After the Ethernet serializer (D-036, 2026-11-13)

Every program in the table above up to `stepper_step_dir` was written
for the unchanged RTL of fdd16ef; the next ten rows (`mfm_write` to
`nfca_reader`) and `hc595_seg7` came later, on 19a5513, and the
CRSF, S/PDIF receiver, MIDI, ISO 7816-3, PS/2 device, S.Port, ccTalk, SIO, Amiga keyboard, M-Bus, PROFIBUS DP, LocoNet, Maerklin-Motorola, IBM PC/XT keyboard, PJON, HART, J1850 PWM, OpenTherm, TI link, AS-Interface, PlayStation controller, pulse dialing, Somfy RTS, Macintosh M0110 keyboard, UPDI, Oregon Scientific, Bell 103, DF1, WWVB, HP-IL, LocalTalk, Maple bus, Z-Wave, SD host, Disk II, Nexa, ADS-B, ARINC 717, C64 tape, `eth_ping`, FDX-B, Game Boy Printer, line 21 caption, FlexRay, NFC-V, SRXL2, quad-SPI flash, USB Power Delivery, VITC, MSF, TPI, DYNAMIXEL, PT2262/EV1527, CAN FD, Qi, Wireless M-Bus, T5577, IEBus, SAME, DCS, NAVTEX, KeeLoq, CCSDS CLTU, JJY, SMBus, Bluetooth LE, O-QPSK, ITM trace, CAN FD receiver, AIS, Mode A/C, DSC, SGPIO, eBUS, i-BUS, INSTEON, ACARS, TPMS, Daikin, COSPAS-SARSAT, FLEX, DP AUX, Wake-on-LAN, EnOcean, MAVLink, RC-MM, PIC ICSP, HCS08 BDM, G3RUH, DNP3, UBX, IEC 60870-5-101 and OSDP rows later still (below). D-036 then added
one block, the Ethernet serializer, and changed
nothing the programs use. They were re-run on the RTL with the
serializer: CI's `test` job passed 739 of 739 on branch `eth`
(run 42643952634, 069eea9) and passed again on the merged `main`
(run 43388136808, 060094f), which re-runs them on every push. The 2026-11-13 hardening of that `main`
(run 43388136956) passed its gate-level job too (`docs/VERIFICATION.md`).
D-037 later added the Ethernet receiver. The 184 earlier programs
assemble on it to the same images as before, apart from the ISA version
stamp, and CI's `test` job passed on the receiver branch (erx 61d2da8,
run 49362924625). The receiver build, main 033939f, is the submission.
The CRSF and S/PDIF receiver rows (2026-12-15/16, commits 2fcc25d and
f95266d), the MIDI and ISO 7816-3 rows (2026-12-16, commits ff0fcdf
and 33d8d47), the PS/2 device and S.Port rows (2026-12-16, commits
03fb11f and 232f508), the ccTalk and SIO rows (2026-12-17, commits
abfb6fa and 82db5ed), the Amiga keyboard and M-Bus rows (2026-12-17,
commits cdbcb95 and c95914e), the PROFIBUS DP and LocoNet rows
(2026-12-17, commits 763f54e and 1f9cfea), the IBM PC/XT keyboard
and Maerklin-Motorola rows (2026-12-18, commits 63939c5 and 1cfe920)
the PJON and HART rows (2026-12-18, commits 24b9914 and 5f3a91e),
the J1850 PWM, OpenTherm and TI link rows (2026-12-18, commits
1d260c7, 961b155 and f25bf1f), the AS-Interface, PlayStation
controller and pulse dialing rows (2026-12-19, commits 30714e6, 7069c27
and a726022), the Somfy RTS and Macintosh M0110 rows (2026-12-19,
commits fb2750a and 8ad549c), the UPDI and Oregon Scientific rows
(2026-12-19, commits 22d3ac6 and 3168148), the Bell 103 and DF1 rows
(2026-12-19, commits 3a5ab61 and 2513e18), the WWVB row (2026-12-19,
commit 819dd09), the HP-IL row (2026-12-19, commits 4845cd9 and
7362eb3), the LocalTalk, Maple bus and Z-Wave rows (2026-12-20/21,
commits 1c4f278, 4f2a4de and 98396ba), the SD host and Disk II rows
(2026-12-21, commits 2848adb and 3c9206a), the Nexa and ADS-B rows
(2026-12-21, commits 60b7a0c and 5a73833), the ARINC 717 and C64
tape rows (2026-12-21, commits ea06a85 and 549d288), the `eth_ping`,
FDX-B and Game Boy Printer rows (2026-12-22, commits 321cd42, b5f7282
and 473194b), the line 21 caption and FlexRay rows (2026-12-23,
commits 7f2751e and ec91572), the NFC-V and SRXL2 rows (2026-12-23,
commits aeba092 and 8b596ff), the quad-SPI flash and USB Power
Delivery rows (2026-12-23, commits a1bd7dd and 7c08c82), the VITC
and MSF rows (2026-12-23, commits d0495e8 and 1046f2c), the TPI,
DYNAMIXEL and PT2262/EV1527 rows (2026-12-23 and 2026-12-24, commits
aceaf23, 7bbfc8c and 6c00669), the CAN FD, Qi and Wireless M-Bus
rows (2026-12-24, commits 9482a72, 7253cfc and 1718132), the T5577,
IEBus and SAME rows (2026-12-24, commits c3e24a7, 4d27bad and 2c91a2d),
the DCS, NAVTEX and KeeLoq rows (2026-12-24, commits 9820228,
2733c75 and 2c6de8a), the CCSDS CLTU, JJY and SMBus rows
(2026-12-25, commits 797276e, c514350 and e0198a3), the Bluetooth LE
and O-QPSK rows (2026-12-25, commits 90563ab and df75141), the ITM
trace rows (2026-12-25, commit d2b02db), the CAN FD receiver row
(2026-12-25, commit de56742), the AIS, Mode A/C and DSC rows
(2026-12-25, commits 8150977, 7754597 and a2f8c92), the SGPIO and
eBUS rows (2026-12-26, commits 5af4b9c and 87a982c), the i-BUS,
INSTEON and ACARS rows (2026-12-26, commits ddec299, 5bd1255 and
563efe0), the TPMS and Daikin rows (2026-12-26, commits b38bca8
and ade48e3), the COSPAS-SARSAT, FLEX and DP AUX rows (2026-12-27/28,
commits 6a9fcab, 20e876b and c1d87de), the Wake-on-LAN, EnOcean
and MAVLink rows (2026-12-28, commits a9b51ad, 6821452 and 3cc4f16),
the RC-MM, PIC ICSP and HCS08 BDM rows (2026-12-28, commits
987608d, b73e80a and 07c7b31), the G3RUH and DNP3 rows (2026-12-28,
commits e0226c0 and 505ae91) and the UBX, IEC 60870-5-101 and OSDP
rows (2027-01-01/02, commits 009df60, 27b175c and 4c6ee4e)
were written on
that RTL: `src/` at those commits
is the same as at 033939f.

`eth_tx`, the program that sends Ethernet frames through the serializer,
has no row here: it was written together with the block it drives, so it
is not evidence that Loom can be reprogrammed for a protocol it was not
designed for. `docs/ETHERNET.md` says how it was built. For the same
reason `eth_rx` and `eth_echo`, written for the Ethernet receiver they
drive, have no row. `eth_ping` drives both Ethernet blocks too, but it
was written after them, on the submitted RTL with no change, for ARP
and ICMP echo, which Loom was not designed for, so it has a row.
`eth_wol`, a Wake-on-LAN listener on the receiver, has a row for the
same reason.
