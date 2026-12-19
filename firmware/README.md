# Loom firmware

<details>
<summary>Contents: one line per family or program</summary>

- [Four at once](#four-at-once)
- [Four at once, from protocols Loom was not designed for](#four-at-once-from-protocols-loom-was-not-designed-for)
- [uart_tx_fifo.loom: UART transmitter fed from INQ](#uart_tx_fifoloom-uart-transmitter-fed-from-inq)
- [uart_rx.loom: UART receiver into OUTQ](#uart_rxloom-uart-receiver-into-outq)
- [UART rates at 50 MHz](#uart-rates-at-50-mhz)
- [Pmod builds](#pmod-builds)
- [spi_master.loom: full-duplex SPI master](#spi_masterloom-full-duplex-spi-master)
- [spi_slave.loom: SPI slave answering a master](#spi_slaveloom-spi-slave-answering-a-master)
- [i2c_master.loom: I2C master with clock stretching](#i2c_masterloom-i2c-master-with-clock-stretching)
- [ws2812.loom: WS2812B / NeoPixel strip driver](#ws2812loom-ws2812b--neopixel-strip-driver)
- [ps2_host.loom: PS/2 host receiver](#ps2_hostloom-ps2-host-receiver)
- [jtag_master.loom: JTAG master, TAP reset and IDCODE](#jtag_masterloom-jtag-master-tap-reset-and-idcode)
- [swd_master.loom: SWD master, connect and DPIDR](#swd_masterloom-swd-master-connect-and-dpidr)
- [i2c_slave_eeprom.loom: 24C02-style I2C EEPROM](#i2c_slave_eepromloom-24c02-style-i2c-eeprom)
- [can_loopback.loom: CAN 2.0A node](#can_loopbackloom-can-20a-node)
- [usb_ls_device.loom: USB low-speed device, a HID boot mouse](#usb_ls_deviceloom-usb-low-speed-device-a-hid-boot-mouse)
- [manchester_loopback.loom: Manchester transmitter and receiver](#manchester_loopbackloom-manchester-transmitter-and-receiver)
- [The D-035 programs: protocols Loom was not designed for](#the-d-035-programs-protocols-loom-was-not-designed-for)
- [ir_nec_tx.loom: NEC infrared transmitter](#ir_nec_txloom-nec-infrared-transmitter)
- [ir_nec_rx.loom: NEC infrared receiver](#ir_nec_rxloom-nec-infrared-receiver)
- [onewire_master.loom: 1-Wire master with the ROM search](#onewire_masterloom-1-wire-master-with-the-rom-search)
- [onewire_device.loom: a DS18B20-style 1-Wire device](#onewire_deviceloom-a-ds18b20-style-1-wire-device)
- [lin_master.loom: LIN master](#lin_masterloom-lin-master)
- [lin_slave.loom: LIN slave with automatic bit rate](#lin_slaveloom-lin-slave-with-automatic-bit-rate)
- [hdlc_loopback.loom: HDLC transmitter and receiver](#hdlc_loopbackloom-hdlc-transmitter-and-receiver)
- [wiegand_reader.loom: a Wiegand card reader](#wiegand_readerloom-a-wiegand-card-reader)
- [wiegand_panel.loom: a Wiegand door controller](#wiegand_panelloom-a-wiegand-door-controller)
- [dmx_controller.loom: DMX512 controller](#dmx_controllerloom-dmx512-controller)
- [dmx_fixture.loom: DMX512 receiver for a fixture](#dmx_fixtureloom-dmx512-receiver-for-a-fixture)
- [DShot: dshot_tx.loom and dshot_bidir.loom](#dshot-dshot_txloom-and-dshot_bidirloom)
- [dshot_tx.loom: DShot600 / 300 / 150 transmitter](#dshot_txloom-dshot600--300--150-transmitter)
- [dshot_bidir.loom: bidirectional DShot with eRPM telemetry](#dshot_bidirloom-bidirectional-dshot-with-erpm-telemetry)
- [SENT (SAE J2716): sent_tx.loom and sent_rx.loom](#sent-sae-j2716-sent_txloom-and-sent_rxloom)
- [sent_tx.loom: a SENT sensor transmitter](#sent_txloom-a-sent-sensor-transmitter)
- [sent_rx.loom: a SENT receiver](#sent_rxloom-a-sent-receiver)
- [bridge_uart_dmx.loom: a UART-to-DMX512 bridge on two threads](#bridge_uart_dmxloom-a-uart-to-dmx512-bridge-on-two-threads)
- [DALI (IEC 62386): dali_controller.loom and dali_gear.loom](#dali-iec-62386-dali_controllerloom-and-dali_gearloom)
- [dali_controller.loom: DALI application controller](#dali_controllerloom-dali-application-controller)
- [dali_gear.loom: DALI control gear](#dali_gearloom-dali-control-gear)
- [DCC: dcc_station.loom and dcc_decoder.loom](#dcc-dcc_stationloom-and-dcc_decoderloom)
- [dcc_station.loom: NMRA DCC command station](#dcc_stationloom-nmra-dcc-command-station)
- [dcc_decoder.loom: NMRA DCC decoder](#dcc_decoderloom-nmra-dcc-decoder)
- [ir_rc_tx.loom: RC-5 and RC-6 mode 0 infrared transmitter](#ir_rc_txloom-rc-5-and-rc-6-mode-0-infrared-transmitter)
- [ir_rc_rx.loom: RC-5 and RC-6 mode 0 infrared receiver](#ir_rc_rxloom-rc-5-and-rc-6-mode-0-infrared-receiver)
- [hot_swap_dshot: one thread's protocol replaced while three keep running](#hot_swap_dshot-one-threads-protocol-replaced-while-three-keep-running)
- [Modbus RTU: modbus_server.loom and modbus_client.loom](#modbus-rtu-modbus_serverloom-and-modbus_clientloom)
- [modbus_server.loom: Modbus RTU server (slave)](#modbus_serverloom-modbus-rtu-server-slave)
- [modbus_client.loom: Modbus RTU client (master)](#modbus_clientloom-modbus-rtu-client-master)
- [SDI-12: sdi12_recorder.loom and sdi12_sensor.loom](#sdi-12-sdi12_recorderloom-and-sdi12_sensorloom)
- [sdi12_recorder.loom: SDI-12 data recorder](#sdi12_recorderloom-sdi-12-data-recorder)
- [sdi12_sensor.loom: an SDI-12 sensor](#sdi12_sensorloom-an-sdi-12-sensor)
- [quad_decoder.loom: quadrature encoder interface](#quad_decoderloom-quadrature-encoder-interface)
- [quad_generator.loom: incremental-encoder simulator](#quad_generatorloom-incremental-encoder-simulator)
- [MDIO: mdio_manager.loom and mdio_phy.loom](#mdio-mdio_managerloom-and-mdio_phyloom)
- [mdio_manager.loom: an MDIO (IEEE 802.3 clause 22 and 45) manager](#mdio_managerloom-an-mdio-ieee-8023-clause-22-and-45-manager)
- [mdio_phy.loom: an MDIO PHY with 32 registers](#mdio_phyloom-an-mdio-phy-with-32-registers)
- [I2S and PDM: i2s_tx.loom and pdm_rx.loom](#i2s-and-pdm-i2s_txloom-and-pdm_rxloom)
- [i2s_tx.loom: I2S controller transmitter](#i2s_txloom-i2s-controller-transmitter)
- [pdm_rx.loom: PDM microphone receiver with a CIC2 decimator](#pdm_rxloom-pdm-microphone-receiver-with-a-cic2-decimator)
- [bridge_wiegand_uart.loom: a Wiegand-to-UART bridge on two threads](#bridge_wiegand_uartloom-a-wiegand-to-uart-bridge-on-two-threads)
- [bridge_ir_ws2812.loom: an infrared remote drives a WS2812B strip](#bridge_ir_ws2812loom-an-infrared-remote-drives-a-ws2812b-strip)
- [bridge_dshot_uart.loom: bidirectional DShot telemetry to a UART](#bridge_dshot_uartloom-bidirectional-dshot-telemetry-to-a-uart)
- [ARINC 429](#arinc-429)
- [ARINC 429: arinc429_tx.loom and arinc429_rx.loom](#arinc-429-arinc429_txloom-and-arinc429_rxloom)
- [arinc429_tx.loom: ARINC 429 transmitter](#arinc429_txloom-arinc-429-transmitter)
- [arinc429_rx.loom: ARINC 429 receiver](#arinc429_rxloom-arinc-429-receiver)
- [mil1553_bc.loom and mil1553_rt.loom: a MIL-STD-1553B bus controller and remote terminal](#mil1553_bcloom-and-mil1553_rtloom-a-mil-std-1553b-bus-controller-and-remote-terminal)
- [biss_master.loom: BiSS-C and SSI absolute encoder master](#biss_masterloom-biss-c-and-ssi-absolute-encoder-master)
- [biss_slave.loom: a BiSS-C and SSI absolute encoder](#biss_slaveloom-a-biss-c-and-ssi-absolute-encoder)
- [S.BUS: sbus_rx.loom, sbus_tx.loom and bridge_sbus_servo.loom](#sbus-sbus_rxloom-sbus_txloom-and-bridge_sbus_servoloom)
- [dht22_host.loom: AM2302 (DHT22) humidity and temperature host](#dht22_hostloom-am2302-dht22-humidity-and-temperature-host)
- [dht22_sensor.loom: Loom as an AM2302 (DHT22) sensor](#dht22_sensorloom-loom-as-an-am2302-dht22-sensor)
- [HX711](#hx711)
- [hx711_host.loom: HX711 load-cell ADC host](#hx711_hostloom-hx711-load-cell-adc-host)
- [hx711_device.loom: an HX711 emulation](#hx711_deviceloom-an-hx711-emulation)
- [tm1637_controller.loom: TM1637 LED display driver, controller side](#tm1637_controllerloom-tm1637-led-display-driver-controller-side)
- [tm1637_device.loom: a TM1637 on Loom's pins](#tm1637_deviceloom-a-tm1637-on-looms-pins)
- [Sony SIRC](#sony-sirc)
- [ir_sirc_tx.loom: Sony SIRC infrared transmitter](#ir_sirc_txloom-sony-sirc-infrared-transmitter)
- [ir_sirc_rx.loom: Sony SIRC infrared receiver](#ir_sirc_rxloom-sony-sirc-infrared-receiver)
- [knx_device.loom: a KNX TP1 bus device](#knx_deviceloom-a-knx-tp1-bus-device)
- [IO-Link COM2](#io-link-com2)
- [Section: IO-Link (iolink_master, iolink_device)](#section-io-link-iolink_master-iolink_device)
- [Apple Desktop Bus: adb_host.loom and adb_device.loom](#apple-desktop-bus-adb_hostloom-and-adb_deviceloom)
- [IrDA SIR: irda_sir_tx.loom, irda_sir_rx.loom and bridge_uart_irda.loom](#irda-sir-irda_sir_txloom-irda_sir_rxloom-and-bridge_uart_irdaloom)
- [TI HDQ: hdq_host.loom and hdq_gauge.loom](#ti-hdq-hdq_hostloom-and-hdq_gaugeloom)
- [N64 / GameCube controller serial: joybus_host.loom and joybus_device.loom](#n64--gamecube-controller-serial-joybus_hostloom-and-joybus_deviceloom)
- [HDMI-CEC: cec_initiator.loom and cec_follower.loom](#hdmi-cec-cec_initiatorloom-and-cec_followerloom)
- [HD44780 LCD: hd44780_4bit.loom and bridge_uart_lcd.loom](#hd44780-lcd-hd44780_4bitloom-and-bridge_uart_lcdloom)
- [PSI5 sensor and ECU receiver](#psi5-sensor-and-ecu-receiver)
- [CPPM encoder and decoder](#cppm-encoder-and-decoder)
- [Bell 202 FSK modem](#bell-202-fsk-modem)
- [DS1302 three-wire RTC host and device](#ds1302-three-wire-rtc-host-and-device)
- [Morse code keyer and decoder](#morse-code-keyer-and-decoder)
- [Microwire 93C46 EEPROM host and device](#microwire-93c46-eeprom-host-and-device)
- [Baudot (ITA2) teleprinter](#baudot-ita2-teleprinter)
- [X10 powerline](#x10-powerline)
- [SNES and Sega game controllers](#snes-and-sega-game-controllers)
- [EM4100 RFID](#em4100-rfid)
- [AX.25 packet radio](#ax25-packet-radio)
- [POCSAG paging](#pocsag-paging)
- [HUB75 LED matrix](#hub75-led-matrix)
- [VGA video timing](#vga-video-timing)
- [LEGO Power Functions IR](#lego-power-functions-ir)
- [IEC 62056-21 meter readout](#iec-62056-21-meter-readout)
- [DTMF tones](#dtmf-tones)
- [ST SWIM](#st-swim)
- [Centronics printer port](#centronics-printer-port)
- [IEEE 488 (GPIB)](#ieee-488-gpib)
- [ZX Spectrum tape](#zx-spectrum-tape)
- [Commodore serial bus](#commodore-serial-bus)
- [IRIG-B time code](#irig-b-time-code)
- [DCF77 time code](#dcf77-time-code)
- [Kansas City Standard cassette](#kansas-city-standard-cassette)
- [SAE J1708](#sae-j1708)
- [BLDC motor commutation](#bldc-motor-commutation)
- [SAE J1850 VPW](#sae-j1850-vpw)
- [Caller ID](#caller-id)
- [Sony LANC](#sony-lanc)
- [DMX512 RDM](#dmx512-rdm)
- [SMPTE linear timecode](#smpte-linear-timecode)
- [EnDat 2.2](#endat-22)
- [MDB vending bus](#mdb-vending-bus)
- [ISO 9141-2 K-line](#iso-9141-2-k-line)
- [NMEA 0183 to an LCD](#nmea-0183-to-an-lcd)
- [IEC 61158-2 MBP frames](#iec-61158-2-mbp-frames)
- [Magnetic stripe](#magnetic-stripe)
- [WSPR beacon](#wspr-beacon)
- [PSK31](#psk31)
- [UNI/O EEPROM bus](#unio-eeprom-bus)
- [TI TLC5940 LED driver](#ti-tlc5940-led-driver)
- [Feld-Hell](#feld-hell)
- [SSTV Martin M1](#sstv-martin-m1)
- [XY2-100 galvo scanner](#xy2-100-galvo-scanner)
- [BACnet MS/TP](#bacnet-mstp)
- [composite_ntsc.loom: monochrome composite video, NTSC-M / RS-170A timing](#composite_ntscloom-monochrome-composite-video-ntsc-m--rs-170a-timing)
- [spdif_tx: S/PDIF (IEC 60958 consumer) transmitter, at the envelope's edge](#spdif_tx-spdif-iec-60958-consumer-transmitter-at-the-envelopes-edge)
- [i3c_controller.loom and i3c_target.loom: MIPI I3C Basic, SDR](#i3c_controllerloom-and-i3c_targetloom-mipi-i3c-basic-sdr)
- [10BASE-T link pulses](#10base-t-link-pulses)
- [10BASE-T frames: eth_tx.loom, eth_rx.loom and eth_echo.loom](#10base-t-frames-eth_txloom-eth_rxloom-and-eth_echoloom)
- [STEP/DIR stepper input: stepper_step_dir.loom](#stepdir-stepper-input-stepper_step_dirloom)
- [MFM floppy: mfm_write.loom and mfm_read.loom](#mfm-floppy-mfm_writeloom-and-mfm_readloom)
- [EPC Gen2 UHF RFID: gen2_tag.loom and gen2_reader.loom](#epc-gen2-uhf-rfid-gen2_tagloom-and-gen2_readerloom)
- [IEEE 802.15.4 868 MHz BPSK PHY: zb868_tx.loom and zb868_rx.loom](#ieee-802154-868-mhz-bpsk-phy-zb868_txloom-and-zb868_rxloom)
- [RDS/RBDS: rds_enc.loom and rds_dec.loom](#rdsrbds-rds_encloom-and-rds_decloom)
- [ISO/IEC 14443 Type A (NFC-A): nfca_card.loom and nfca_reader.loom](#isoiec-14443-type-a-nfc-a-nfca_cardloom-and-nfca_readerloom)
- [CRSF: crsf_rx.loom and crsf_tx.loom](#crsf-crsf_rxloom-and-crsf_txloom)
- [spdif_rx: S/PDIF (IEC 60958 consumer) receiver at 32 kHz](#spdif_rx-spdif-iec-60958-consumer-receiver-at-32-khz)
- [MIDI: midi_in.loom and midi_out.loom](#midi-midi_inloom-and-midi_outloom)
- [ISO/IEC 7816-3 T=0: iso7816_card.loom and iso7816_reader.loom](#isoiec-7816-3-t0-iso7816_cardloom-and-iso7816_readerloom)
- [ps2_device.loom: a PS/2 device (the keyboard side), both directions](#ps2_deviceloom-a-ps2-device-the-keyboard-side-both-directions)
- [FrSky S.Port: sport_sensor.loom and sport_poller.loom](#frsky-sport-sport_sensorloom-and-sport_pollerloom)
- [ccTalk: cctalk_host.loom and cctalk_device.loom](#cctalk-cctalk_hostloom-and-cctalk_deviceloom)
- [Atari 8-bit SIO: sio_device.loom and sio_computer.loom](#atari-8-bit-sio-sio_deviceloom-and-sio_computerloom)
- [Amiga keyboard link: amiga_kbd.loom and amiga_host.loom](#amiga-keyboard-link-amiga_kbdloom-and-amiga_hostloom)
- [M-Bus: mbus_master.loom and mbus_meter.loom](#m-bus-mbus_masterloom-and-mbus_meterloom)
- [PROFIBUS DP: profibus_master.loom and profibus_slave.loom](#profibus-dp-profibus_masterloom-and-profibus_slaveloom)
- [LocoNet: loconet_node.loom](#loconet-loconet_nodeloom)
- [IBM PC/XT keyboard link: xt_kbd.loom and xt_host.loom](#ibm-pcxt-keyboard-link-xt_kbdloom-and-xt_hostloom)
- [Maerklin-Motorola: mm_central.loom and mm_decoder.loom](#maerklin-motorola-mm_centralloom-and-mm_decoderloom)
- [PJON SoftwareBitBang: pjon_node.loom](#pjon-softwarebitbang-pjon_nodeloom)
- [HART over Bell 202 FSK: hart_master.loom](#hart-over-bell-202-fsk-hart_masterloom)
- [SAE J1850 PWM: j1850_pwm.loom](#sae-j1850-pwm-j1850_pwmloom)
- [OpenTherm: opentherm_master.loom and opentherm_slave.loom](#opentherm-opentherm_masterloom-and-opentherm_slaveloom)
- [TI graphing-calculator link: tilink_node.loom](#ti-graphing-calculator-link-tilink_nodeloom)
- [AS-Interface: asi_master.loom and asi_slave.loom](#as-interface-asi_masterloom-and-asi_slaveloom)
- [PlayStation controller: psx_pad.loom and psx_host.loom](#playstation-controller-psx_padloom-and-psx_hostloom)
- [Pulse dialing: pulse_dial_tx.loom and pulse_dial_rx.loom](#pulse-dialing-pulse_dial_txloom-and-pulse_dial_rxloom)

</details>

Programs in Loom assembly (`tools/loomasm/README.md`). The M1 programs
(`uart_hello`, `uart_tx`) need nothing beyond the M1 core; the M2 programs
below need the FIFOs (`PUSH`, `POP`, `WAITB`) and nothing else: no bit engine
and no deadline-latched `SETP ... D`, so they run on the golden model built
with `features={"FIFO"}` and on the M2 RTL as soon as it has FIFOs.

Every M2 program is thread 0, takes its work from the host through `INQ[0]`
and gives results back through `OUTQ[0]`, and leaves its bit rate to the host:
the host writes `TICK_INT` (and `TICK_FRAC`) through the debug space before
`RUN`, and the program's `.tick` declares the fastest tick its deadline
schedule is proved for. The reset value `TICK_INT = 1` is always too fast, so
set the rate first.

The four M3 programs after `i2c_master` in the table are thread 0 as well
and need nothing the M2 hardware does not have. Two of them break that
convention: `ws2812` and `ps2_host` have a rate fixed by a datasheet rather
than chosen by the host, so they write their own `TICK_INT` with `.csr` and
**the host must not set it**; so does `usb_ls_device`, the last M3 row, which
also needs slices A and B (the encoders of `SEMANTICS.md` 6.9.1 and `LD`/`ST`
of 6.11). `ws2812` also uses the deadline-latched pin write of
`SEMANTICS.md` 6.10 (`SETP pin, v, D`), which the M2 programs deliberately do
not. `jtag_master` and `swd_master` keep the M2 convention: they own their
clock, so the host sets its rate.

The two rows before `usb_ls_device` use the M3 slices too.
`i2c_slave_eeprom` keeps its 256 bytes in the instruction memory through
`LD`/`ST` (slice B, `SEMANTICS.md` 6.11) and has no rate of its own: the
master owns SCL. `can_loopback` runs on two threads, a transmitter on
thread 0 and a receiver on thread 1, with the bit engine's CAN stuffing,
destuffing and CRC15 (slice A, 6.9.1); the host sets both threads' ticks,
as the M2 convention has it.

The last row, `manchester_loopback`, is the M4 program for L3-MANCH (D-029):
a Manchester transmitter on thread 0 and a receiver on thread 1 at the rate
the bit engine's manual mode reaches, with slice A's encoder (6.9.1) and
the M2 convention for the rate.

The rows after it are the D-035 programs, written after the hardware was
complete for protocols Loom was not designed for (see the section of that
name below). Each keeps the M2 convention for the rate, except where the
protocol fixes its slots in microseconds: the 1-Wire programs then set
their own tick, as `ws2812` and `ps2_host` do; and `lin_slave` sets its
own from the bit rate it measures on every sync byte.

| Program | Pins | Words | `.tick` (proved) | Worst slack | Rates tested |
|---|---|---|---|---|---|
| `uart_tx_fifo.loom` | TX = OUT0 | 27 | 24 clocks per bit | 4 clocks | 32 clocks/bit (1.5625 Mbaud at 50 MHz); 115200 baud (TICK 434 + 8/256) |
| `uart_rx.loom` | RX = IN0 | 47 | 8 clocks per tick, 8 ticks per bit | 20 clocks | 64 clocks/bit (781 kbaud); 115200 baud (TICK 54 + 64/256); +-3 % sender error |
| `spi_master.loom` | MOSI = OUT0, SCK = OUT1, CS_n = OUT2, MISO = IN0 | 84 | 28 clocks per half SCK period | 0 clocks | TICK 32: 781 kHz SCK, modes 0-3, MSB and LSB first |
| `spi_slave.loom` | MISO = OUT0, SCK = IN1, MOSI = IN2, CS_n = IN3 | 80 | none: the master's SCK times it, no deadline pairs | no deadline pairs; MISO 28 to 35 clocks after each sampling edge | 390 kHz SCK (128 clocks, TICK 32 for the silence timeout), modes 0 to 3 |
| `i2c_master.loom` | SCL = BIDIR0, SDA = BIDIR1 (open drain) | 121 | 6 clocks per tick, 16 ticks per SCL period | 0 clocks | 100 kHz standard mode (TICK 31 + 64/256) and 390.6 kHz fast mode (TICK 7, r5 = 1), UM10204 table 10 measured at both; most tests at TICK 8 (347 kHz) |
| `ws2812.loom` | DOUT = OUT0 | 52 | 1 clock per tick (set by the program) | 4 clocks (two `.bounded` POPs) | the WS2812B waveform at 50 MHz: T0H 20, T1H 40, period 64 clocks |
| `ps2_host.loom` | CLK = IN0, DATA = IN1 | 45 | 64 clocks per tick (set by the program), timeouts only | no deadline pairs | 10 kHz and 16.67 kHz device clock |
| `jtag_master.loom` | TCK = OUT0, TMS = OUT1, TDI = OUT2, TDO = IN0 | 43 | 32 clocks per half TCK period | 0 clocks | TICK 32: 781 kHz TCK |
| `swd_master.loom` | SWCLK = OUT0, SWDIO = BIDIR0 (push-pull, pull-up) | 91 | 32 clocks per half SWCLK period | 0 clocks | TICK 32: 781 kHz SWCLK |
| `i2c_slave_eeprom.loom` | SCL = BIDIR0, SDA = BIDIR1 (open drain) | 111, and 128 of data at 0x180 | none: the master owns SCL, no deadline pairs | no deadline pairs; SDA valid about 30 clocks after SCL falls (tVD 45 at 400 kHz) | 100 kHz and 400 kHz SCL (UM10204 Standard and Fast mode timing) |
| `can_loopback.loom` | TX = OUT0, RX = IN0 | 79 (thread 0) + 140 (thread 1) | thread 0: 100 clocks per bit; thread 1: 12 clocks per tick, 8 ticks per bit | 28 clocks (thread 0), 4 clocks (thread 1) | 500 kbit/s (TICK 100; thread 1 TICK 12 + 128/256) and 125 kbit/s (TICK 400; TICK 50) |
| `usb_ls_device.loom` | D+ = BIDIR0, D- = BIDIR1 (push-pull while sending; 1.5 kOhm pull-up on D-) | 511 of 512 (all four quarters, slices A and B) | 33 clocks per tick, one tick per bit (set by the program: 33 + 85/256) | 1 clock | USB low speed, 1.5 Mbit/s at 50 MHz; host at +-0.25 %; 2-bit host gaps |
| `manchester_loopback.loom` | TX = OUT0, RX = IN0 | 60 (thread 0) + 113 (thread 1) | 12 clocks per tick, one tick per half-bit, both threads | 0 clocks (both threads) | 2.083 Mbit/s (TICK 12) and 1 Mbit/s (TICK 25), wire loopback; a sender at +-0.1 % (TICK 12) and +-0.2 % (TICK 25) |
| `ir_nec_tx.loom` | LED = OUT0 (high = on, through a transistor) | 71 | 16 clocks per tick, a third of a carrier period (host-set) | 8 clocks (two `.bounded` POPs, in an interval with 28) | 38 kHz carrier at 50 MHz (TICK 438 + 153/256: 37,999.9 Hz) and at a 1.824 MHz clock (TICK 16); duty 1/3 |
| `ir_nec_rx.loom` | RX = IN0 (a receiver module's output, low = carrier) | 112 | 64 clocks per tick, 1/16 of the NEC unit (host-set); timeouts only | no deadline pairs; pulses measured to about 30 clocks | NEC at 50 MHz (TICK 1757 + 208/256) and at 1.824 MHz (TICK 64 + 32/256); every mark and space +-25 % + 140 us; glitches under 70 us ignored |
| `onewire_master.loom` | OW = BIDIR0 (open drain, board pull-up) | 157: 124 at 0x000, 33 at 0x100 (thread 2's quarter) | 50 clocks per tick, 1 us (set by the program); also proved at 10 | 288 clocks (12 at a tick of 10) | 1-Wire standard speed at 50 MHz, AN126's slots to the clock (read sample E = 8, see its section); searches and scratchpads also on a build with a 10-clock tick |
| `onewire_device.loom` | OW = BIDIR1 (open drain) | 157: 116 at 0x080, 8 of data at 0x0F8, 33 at 0x140 (thread 2's quarter) | 50 clocks per tick, 1 us (set by the program); also proved at 10 | 1446 clocks (286 at 10) | standard speed against an AN126 master and one at the datasheet's limits (write-1 low 14 us, read low 1 us sampled at 15 us); MATCH, search, scratchpad also on the 10-clock build |
| `lin_master.loom` | TX = OUT0 (to a LIN transceiver's TXD), RX = IN0 (its RXD) | 128, and an 11-word frame buffer at 0x1F5 | 10 clocks per tick, 16 ticks per bit (the deadline pairs alone would allow 7) | 28 clocks | 19200, 10417 and 9600 bit/s (TICK 162 + 195/256, 300, 325 + 133/256); 195 kbit/s (TICK 16) and 100 kbit/s (TICK 31 + 64/256) as test rates; a slave 2 % off |
| `lin_slave.loom` | TX = OUT0, RX = IN0 (thread 0); OUT1, IN1 beside the master | 218 (runs 90 words into the next quarter), and an 80-word table at 0x180 | 32 clocks (set by the program; the half-bit tick it measures is 1250 clocks or more at LIN rates) | 4 clocks | a master at 19200, 10417 and 9600 bit/s, each 14 % slow, exact and 14 % fast; 100 kbit/s as the test rate |
| `hdlc_loopback.loom` | TX = OUT0, RX = IN0 | 127 (thread 0) + 152 (thread 1: 103, and a 49-word report block at 0x148); buffers 0x100 (TX) and 0x180 (RX) | thread 0: 64 clocks per bit (781 kbit/s); thread 1: 19 clocks per tick, 8 ticks per bit (329 kbit/s) | 0 clocks (both threads) | 329 kbit/s wire loopback (thread 0 TICK 152, thread 1 TICK 19) and 64 kbit/s (TICK 781 + 64/256; TICK 97 + 168/256); a sender at +1 % (RTL), +1.5 % and -3 % (329 kbit/s) and +-2.5 % (64 kbit/s) |
| `wiegand_reader.loom` | D0 = BIDIR0, D1 = BIDIR1 (open drain, the panel's pull-ups) | 107 | 100 clocks per tick (host-set; suggested 250, 5 us at 50 MHz) | 4 clocks | 50 us pulses every 1 ms at 50 MHz (TICK 250, PW 10, IV 200); at a 5 MHz test clock (TICK 100, 20 us): PW 20, 40 and 100 us, IV 200 us and 20 ms; every pulse and interval exact to the clock |
| `wiegand_panel.loom` | D0 = IN0, D1 = IN1 | 109 | 16 clocks per tick (host-set; suggested 250, 5 us); timeouts only | no deadline pairs; falls seen 2 to 26 clocks late (a 6-slot poll) | SIA AC-01's windows at 5 MHz (TICK 25): pulses 20 to 100 us, 200 us intervals with +-2 us jitter; 20 ms intervals at 50 MHz (TICK 250, 25 ms timeout); glitches under 2 ticks (10 us) ignored |
| `dmx_controller.loom` | TX = OUT0 (to an RS-485 driver's DI) | 60 | 200 clocks per tick, one tick per bit (the pairs also hold from 64) | 132 clocks (one `.bounded` POP) | 250 kbit/s (TICK 200) at 50 MHz, every field against E1.11's transmit column; 512-slot packets; a late host |
| `dmx_fixture.loom` | RX = IN0 (from an RS-485 receiver's RO) | 127, and the window in 2 words at 0x0FE | 25 clocks per tick, 8 ticks per bit | 71 clocks (three `.bounded` PUSHes) | 250 kbit/s (TICK 25); a sender at 3.92 and 4.08 us a bit (+-2 %), break 88 us, MAB 8 us, marks 0 to 1 ms; short breaks (84, 60 us), MAB 6 us, framing errors |
| `dshot_tx.loom` | DOUT = OUT0 (to the ESC's signal input) | 65 | 4 clocks per tick, 1/20 of a bit (host-set) | 8 clocks, the rise to the fall of a 0 bit (the `.bounded` POP is in an interval with 40) | DShot600, 300 and 150 at 50 MHz (TICK 4 + 43/256, 8 + 85/256, 16 + 171/256) and DShot600 and 300 at 48 MHz (TICK 4, 8: exact); repeat stream at 19, 30 and 40 bits |
| `dshot_bidir.loom` | DLINE = BIDIR0 (push-pull while sending, released for the reply; board pull-up) | 154 (runs 26 words into thread 1's quarter, to 0x099), with a 23-word GCR table at 0x001 | 4 clocks per tick, 1/20 of a frame bit, 16 per reply bit (host-set) | 8 clocks, the reply loop and the 0 bit (`.bounded` POP and PUSH, neither in a tight interval) | bidirectional DShot600 at 50 and 48 MHz and DShot300 at 50 MHz; replies 20 to 40 us after the frame (5 to 58 us decode); ESC clock -1 % and +2 % (-1.5 % to +2.5 % decode at DShot600) |
| `sent_tx.loom` | TX = OUT0 (push-pull, idle high) | 108 | 32 clocks per SENT tick (host-set through INQ; 150 for 3 us at 50 MHz) | 16 clocks (two `.bounded` POPs) | 3 us tick at 16 MHz (48 clocks) and at 50 MHz (150); 37, 39, 53 and 59 clocks (-23 % to +23 %); every pulse an exact tick count and every low time exactly 5 ticks, to the clock |
| `sent_rx.loom` | RX = IN0 | 146 (18 past its quarter) | none: no `WAITD`; `.tick 32` records the least nominal SENT tick (header) | no deadline pairs; at most 76 slots of work per nibble | 3 us nominal at 16 MHz (measuring tick 3 clocks) from a sender at -20 %, 0, +20 %, drifting 1/100 a frame; 50 MHz (9 + 96/256) at +20 %; low times 4 to 10 ticks |
| `bridge_uart_dmx.loom` | RX = IN0 (thread 0), TX = OUT0 (thread 1, to an RS-485 driver's DI) | 181 (thread 0: 111, thread 1: 65, 5 data) and three 106-word universe buffers | thread 0: 16 clocks per tick, eight ticks a bit; thread 1: 200, one tick a bit | thread 0: 12 clocks (one `.bounded` PUSH); thread 1: 88 clocks | UART 128 clocks a bit (TICK 16) back to back, 115200 baud (TICK 54 + 64/256) +-3 %; DMX 250 kbit/s against E1.11's transmit column, timing identical with and without UART traffic |
| `dali_controller.loom` | TX = OUT0 (1 pulls the DALI bus low through the interface), RX = IN0 (the bus level) | 108 | 16 clocks per tick, Te/8 (host-set; 2604 + 43/256 at 50 MHz) | 104 clocks | 1200 bit/s at 50 MHz (TICK 2604 + 43/256, model): every half-bit 416.7 us to a slot; TICK 25 (Te = 200 clocks) as the test rate; gears at 333.3 and 500 us half-bits, answering 5.5 to 12 ms (13 ms: no answer) |
| `dali_gear.loom` | TX = OUT0, RX = IN0 (as the controller); OUT1, IN1 beside it | 197 (runs 69 words into the next quarter) | 16 clocks per tick, Te/8 (host-set) | 108 clocks | a controller at 333.3, 416.7 and 500 us half-bits; answer 8.125 ms after the frame (5.5 to 10.5 allowed); 1200 bit/s (model) and TICK 25 |
| `dcc_station.loom` | DCC = OUT0 (to the booster's direction input) | 105 | 4 clocks per tick, 1 us (host-set) | 92 clocks, the fetch and the byte path into a 1's first half (the `.bounded` POP is in a 58-tick interval) | 8 MHz (TICK 8) on the RTL and the model, 50 MHz (TICK 50) on the model; idle stream, speed, reset and 5-byte packets, preambles 14 and 20 |
| `dcc_decoder.loom` | RX = IN0 (the track signal, logic level, either polarity) | 177 (runs 49 words into thread 2's quarter, to 0x130), with an 11-word table and a 6-word buffer | 4 clocks per tick, 0.5 us (host-set); no deadline pair (it follows the line) | none: the longest edge-to-WAITE path is 80 slots, counted by hand, inside 51 us from 6.4 MHz | 8 MHz (TICK 4) on the RTL and the model, 50 MHz (TICK 25) on the model; 1 halves of 52 and 64 us, 0 halves of 90 us, 1s 6 us asymmetric, stretched 0s to 10000 us, 10-bit preambles |
| `ir_rc_tx.loom` | LED = OUT0 (high = on, through a transistor) | 128 | 16 clocks per tick, a third of a 36 kHz carrier period (host-set) | 4 clocks (two `.bounded` POPs, in an interval with 128) | 36 kHz carrier at 50 MHz (TICK 462 + 247/256: 35,999.85 Hz) and at a 1.728 MHz clock (TICK 16); duty 1/3; RC-5 or RC-6 mode 0 per frame |
| `ir_rc_rx.loom` | RX = IN0 (a receiver module's output, low = carrier) | 127 | 48 clocks per tick, one carrier period (host-set); timeouts only | no deadline pairs; lengths to a tick | RC-5 and RC-6 mode 0, told apart by the first mark, at 50 MHz (TICK 1388 + 228/256) and at 1.728 MHz (TICK 48); pulses within [n - 1/2, n + 1/2) halves; glitches under 56 us ignored |
| `hot_swap_dshot` | 3: DOUT = OUT3 | 55 (35 DShot + 20 loader), image room 108 | FIFOs, deadline latch, `ST` (data memory) | `tools/tests/test_fw_hot_swap.py` |
| `modbus_server.loom` | RX = IN0, TX = OUT0, DE = OUT1 (an RS-485 transceiver's RO, DI and DE) | 271 (0x000..0x10E, over thread 1's quarter into thread 2's), and 61 words of data at 0x118..0x154 | one eighth of a bit per tick, proved from 8 clocks | 0 clocks (one `.bounded` PUSH) | 64 clocks a bit (RTL and model), 9600 and 19200 baud with even, odd and no parity (model); 03, 06, 16, exceptions 01/02/03, broadcast, other addresses; a gap over t1.5, the t1.5 boundary to two ticks, bad CRC, bad parity; a client 3 % fast or slow |
| `modbus_client.loom` | RX = IN1, TX = OUT2, DE = OUT3 | 127 (thread 3's quarter, 0x180..0x1FE), and 43 words of data at 0x155..0x17F | as the server | 0 clocks (one `.bounded` PUSH) | 64 clocks a bit; 03 and 16 through a model server, a timeout, a bad CRC, a broadcast, a gap in the response, a response with a wrong parity bit; with `modbus_server` on one RS-485 bus |
| `sdi12_recorder.loom` | TX = OUT0 (to a 5 V three-state driver, wire polarity: 1 = spacing), DIR = OUT1 (its enable), RX = IN0 (the line through a receiver) | 208: 126 at 0x000, 76 at 0x100 (thread 2's quarter) and 6 of variables at 0x150; a 16-word command buffer at 0x158 | 16 clocks per tick, 8 ticks per bit (host-set) | 44 clocks (one `.bounded` PUSH) | 1200 baud on a 230.4 kHz test clock (TICK 24) and a 2 MHz one (TICK 208 + 85/256, the fraction of 50 MHz's 5208 + 85/256); every figure of SDI-12 7.0 measured on the line; retries to nine tries |
| `sdi12_sensor.loom` | TX = OUT0, DIR = OUT1, RX = IN0 (the same driver and receiver); OUT2, OUT3, IN1 beside the recorder | 175: 126 in its thread's quarter, 44 at 0x1D0 and 5 of data at 0x180; strings at 0x185..0x1CF | 24 clocks per tick, 8 ticks per bit (host-set) | 12 clocks | 1200 baud at 230.4 kHz and 2 MHz; breaks of 6 and 12 ms, marking after them of 5 and 8.5 ms, standby after a wrong address and after 100 ms |
| `quad_decoder.loom` | A = IN0, B = IN1, Z = IN2 (optional) | 126: thread 0 76 from 0x000, three data words at 0x07D, thread 1 47 from 0x080 | none: no deadline pair (the decoder keeps no schedule; thread 1's deadline is a timeout) | no deadline pairs; an edge is found 1 to 8 clocks after it is visible (1 to 12 in state 00) | every edge counted at 32 clocks per edge in both directions, index every 8 counts, all four grid offsets; -1 steps fail at 31, +1 steps hold to 25; a 500-line HEDS-5540 at 100 kHz on 50 MHz with 45 to 135 degE states |
| `quad_generator.loom` | A = OUT0, B = OUT1, Z = OUT2 | 106 from 0x000 (moved to thread 2 beside the decoder) | 40 clocks per tick, the shortest step period (the tick is the period, host-set per move) | 4 clocks, the +1 step into 00 (the index decision before the edge) | periods 40, 41, 57, 61 and 203 clocks, every A/B edge exact to the clock; 10 raised to 40; Z 6 to 9 clocks after its A/B edge |
| `mdio_manager.loom` | MDC = OUT0, MDIO = BIDIR0 (open drain, board pull-up) | 66 | 20 clocks per tick, one MDC period (host-set) | 0 clocks, the bit loop | 2.5 MHz MDC (TICK 20) with PHYs answering in 0 to 240 ns; 2.08 MHz (TICK 24) with a PHY at the full 300 ns; 1 MHz and 400 kHz (model); clause 22 and clause 45 frames |
| `mdio_phy.loom` | MDC = IN0, MDIO = BIDIR1 (open drain, board pull-up) | 123, with the 32-word register file at 0x180 (thread 3's quarter) | none: the manager's MDC times it, no deadline pairs | no deadline pairs; MDIO driven 8 to 11 clocks (160 to 220 ns at 50 MHz) after each MDC rise, sampled 4 to 7 clocks after it | 2.5 MHz MDC from a model manager (200 ns high and low), frames back to back with no gap; with `mdio_manager` on thread 0 at 2.5 MHz |
| `i2s_tx.loom` | SCK = OUT0, SD = OUT1, WS = OUT2 (SD and WS adjacent) | 103 | 12 clocks per tick, half an SCK period (host-set) | 0 clocks (one `.bounded` POP) | tick 12: SCK 2.083 MHz, fs 65.1 kHz (edges exactly periodic); 48 kHz (TICK 16 + 71/256) and, model only, 44.1 kHz (TICK 17 + 183/256); underrun |
| `pdm_rx.loom` | CLK = OUT3, DAT = IN0 | 113 | 16 clocks per tick (set by the program) | 0 clocks (one `.bounded` PUSH) | CLK 1.5625 MHz exactly; CIC2, R = 64: 24.414 kHz words; a 1 kHz tone and silence, bit-exact against the reference CIC |
| `bridge_wiegand_uart.loom` | D0 = IN0, D1 = IN1, READ = OUT1 (thread 0); TX = OUT0 (thread 1) | 122 (thread 0) + 128 (thread 1, the whole quarter) + 3 data words; queue and line buffer in thread 2's quarter (256 .. 316) | thread 0: 16 clocks per tick (host-set; suggested 250, 5 us), timeouts only; thread 1: 40 clocks per bit | thread 0: no deadline pairs; thread 1: 0 clocks (the SETD 0 / WAITD 1 re-anchor, by construction) | 5 MHz: panel tick 25, 200 us intervals, 115200 baud (TICK 43 + 103/256) and 9600 baud (520 + 213/256); 50 MHz: panel tick 250, 115200 baud (434 + 8/256); 26, 34, 8, 37 and 50-bit frames; a queue of 8 cards |
| `bridge_ir_ws2812.loom` | RX = IN0 (thread 0), DOUT = OUT0 (thread 1) | 339 (t0 151, t1 142, data 46) | t0 64 clocks (no WAITD pair, as `ir_nec_rx`); t1 1 clock | 8 clocks (t1, 49 pairs) | NEC at 1757 + 208/256 (50 MHz) and 64 + 32/256 (1.824 MHz board); WS2812B 800 kHz, 4 to 150 LEDs |
| `bridge_dshot_uart.loom` | DLINE = BIDIR0 (thread 0; push-pull for the frame, released for the reply; board pull-up), TX = OUT0 (thread 2) | 287: thread 0 173 (0x000..0x0AC, 45 words into thread 1's quarter: thread 1 must not be started), shared words and queue 0x0E0..0x0FF, thread 2 111 (0x100..0x16E); thread 3 free | thread 0: 4 clocks, 1/20 of a DShot bit (host-set); thread 2: 40 clocks or more, one UART bit (host-set: 48 or 50 for 1 Mbaud) | thread 0: 8 clocks (as `dshot_bidir`, one `.bounded` POP); thread 2: 0 clocks (the SETD 0 / WAITD 1 anchor) | bidirectional DShot600 at 48 and 50 MHz, 8 kHz (I = 75) and I = 60, into 1 Mbaud and 240 kbaud (RTL) and 115200 baud (model, the overrun); every reply, a bad checksum, a non-GCR code and a missing reply as lines; drops counted at their gap |
| `arinc429_tx.loom` | TXA = OUT0, TXB = OUT1 (a line driver's two inputs: TXA high HI, TXB high LO, both low NULL) | 67, the last a configuration word | 32 clocks per tick, one tick per half-bit (host-set) | 0 clocks (two `.bounded` POPs) | 100 kbit/s at 50 MHz (TICK 250: every pulse exactly 5 us, every bit 10 us, words 36 bits apart); 12.5 kbit/s on a 10 MHz board (TICK 400); 12 and 14.5 kbit/s at 50 MHz (TICK 2083 + 85/256, 1724 + 35/256); gap 4 and 6 bits |
| `arinc429_rx.loom` | RXA = IN0, RXB = IN1 (a line receiver's two outputs, the same way round) | 121 at 0x080: 105, and a 16-word label table at 0x0E9 | 16 clocks (host-set: a twentieth of the nominal bit); timeouts only | no deadline pairs; edges stamped to a tick, seen 2 to 29 clocks late | 100 kbit/s at 50 MHz (TICK 25) from 72 to 160 kbit/s senders (84 to 124 taken, 72 and 160 refused, the spec's +-1 % on the RTL); 12.5 kbit/s setting (TICK 40 on a 10 MHz board) for 10.4 to 15.8 kbit/s senders, the spec's 12 and 14.5 on the RTL; bad parity, short gap, short word, both lines high, no NULL, a late bit, the label filter |
| `mil1553_bc.loom` | TXA = OUT0, TXB = OUT1, RXA = IN0, RXB = IN1 (a transceiver's logic side) | 217: 89 at 0x000, the shared word engine 94 at 0x100, buffer 34 at 0x180 | 24 clocks per half-bit (host-set: 25 at 50 MHz, 24 at 48 MHz) | 0 clocks (the receiver's half-bit after bit 16) | 1 Mbit/s at 50 MHz (TICK 25) and 48 MHz (TICK 24), each on the RTL; model RT answering 4.0, 8, 12.0, 14.0 and 20 us after the parity mid-bit |
| `mil1553_rt.loom` | TXA = OUT2, TXB = OUT3, RXA = IN0, RXB = IN1 | 287: 126 at 0x080, the same engine at 0x100, buffers 34 at 0x1A8 and 33 at 0x1D0 | 24 clocks per half-bit (as the BC) | 0 clocks (the receiver, and the decode before the response) | as the BC; with the BC on threads 0 and 1 of one chip on one bus |
| `biss_master.loom` | MA = OUT0 (to the RS-422 driver), SLO = IN0 (from the receiver) | 187: 123 at 0x000, 64 at 0x180 (thread 3's quarter) | 25 clocks per tick, half an MA period (host-set); also proved at 20 | 5 clocks (0 at 20), which the deadline-latched edges need | BiSS-C at MA 1 MHz (TICK 25) and 781 kHz (TICK 32), 13, 16, 24, 26 and 32 bits; a line a period long; SSI at 781 kHz, 13 and 25 bits, binary and Gray; every MA half period exact to the clock |
| `biss_slave.loom` | MA = IN0, SLO = OUT0 (thread 0); IN1, OUT1 on thread 1 beside the master | 158 (runs 30 words into the next quarter), with a 3-word setting at its end | 25 clocks (host-set; TTO = 40 ticks = 20 us at 50 MHz); timeouts only | no deadline pairs; SLO changes 12 to 16 clocks after each rising MA edge | a model master at MA 781 kHz and 391 kHz (BiSS-C 8, 16, 24 and 32 bits; SSI 13 and 25 bits); the master above at 781 kHz on two threads |
| `sbus_rx.loom` | RX = IN0 (S.BUS from a receiver, inverted line, no external inverter) | 163: 94 at 0x000, 21 of data and 48 of code at 0x110 (thread 2's quarter) | 16 clocks per tick, 8 ticks per bit (host-set) | 36 clocks | 100000 baud at 50 MHz (TICK 62 + 128/256), a sender +-2 %, 7 ms frames; 390.6 kbaud (TICK 16) as the test rate, bytes back to back |
| `sbus_tx.loom` | TX = OUT0 (inverted line) | 111: 93 at 0x080 (thread 1), 18 of data at 0x180; a 25-word frame buffer at 0x192 | 128 clocks per tick, one tick per bit (host-set; 500 at 100000 baud) | 12 clocks | 14 ms and 7 ms frame periods (PERIOD 1400, 700) at 128 clocks a bit; every edge on the bit grid to the clock |
| `bridge_sbus_servo.loom` | RX = IN0; servos BIDIR0 .. 7 (channels 1 .. 8) and OUT0 .. 5 (9 .. 14), push-pull | 247: 94 at 0x000, 72 at 0x080, 4 at 0x100, 77 at 0x180 (data, thread 0's frame code, the servo words) | thread 0: 16 clocks per tick, 8 per bit; threads 1 and 2: 16 clocks per tick, 1 us (host-set, 50 at 50 MHz) | 36 clocks (thread 0), 0 clocks (thread 1, which thread 2 shares) | S.BUS at 100000 baud with 1 us servo ticks and the 20 ms frame; 390.6 kbaud with 16-clock ticks; 14 pulses 988 .. 2012 us each |
| `dht22_host.loom` | OW = BIDIR0 (open drain, board pull-up, 1 kOhm in the datasheet) | 117 (thread 0's quarter) | 50 clocks per tick, 1 us (set by the program); also proved at 10 | 46 clocks (6 at a tick of 10) | AM2302 at 50 MHz: start low K x 100 us to the clock (1.0 to 25.5 ms), bits by the high width at 49 us; errors, window edges and the start-phase sweep on a build with a 10-clock tick |
| `dht22_sensor.loom` | OW = BIDIR1 (open drain) | 73 (thread 1's quarter) | 50 clocks per tick, 1 us (set by the program); also proved at 10 | 1338 clocks (258 at 10) | answers a 1 ms start 29.4 us after the release; 80/80 us response, 50 us lows, 27 / 70 us highs, 50 us end low, all to the clock; with the host on one RUN at every phase |
| `hx711_host.loom` | PD_SCK = OUT0, DOUT = IN0 | 91 | 24 clocks per tick, one tick high and one low (host-set; suggested 50, 1 us at 50 MHz) | 4 clocks | TICK 25 (0.5 us high and low) on both backends; 24 and 50 on the model, and T3's 50 us (TICK 250 at a 5 MHz clock); every high and low exact to the clock; a chip with T2 at its 0.1 us limit |
| `hx711_device.loom` | PD_SCK = IN1, DOUT = OUT1 | 124: 118 at 0x080, 6 reading words at 0x0FA | none: the host's PD_SCK times the bits; tick 50 (1 us, host-set) for the conversion and the 60 us power-down | no deadline pairs; DOUT 9 to 16 clocks after each rise | a host at 1 us / 1 us, at T3 min (0.2 us high, 24-clock period) and T4 min (0.2 us low), sampling 16 clocks after the rise; T3 max (50 us high, at a 5 MHz clock) on the model; 62 us high powers it down |
| `tm1637_controller.loom` | CLK = BIDIR0, DIO = BIDIR1 (open drain, board pull-ups) | 172: 101 in thread 0's quarter, 71 at 0x180 (thread 3's quarter) | 50 clocks per tick, 1 us (set by the program); proved down to 22 | 34 clocks | 200 kHz (3 us low, 2 us high) against a model TM1637: auto-increment and fixed-address writes, display control, key scan, a missing ACK at any byte |
| `tm1637_device.loom` | CLK = BIDIR2 (input only), DIO = BIDIR3 (open drain) | 137: 110 at 0x080, 27 at 0x100 (thread 2's quarter), 7 data words at 0x179 | none (follows CLK; no deadline pair by design) | n/a | model controllers at 200, 250 and 500 kHz, the datasheet's limits; answers a CLK fall in at most 440 ns; with the controller on one RUN at every phase |
| `ir_sirc_tx.loom` | LED = OUT0 (high = on, through a transistor) | 76 | 16 clocks per tick, a third of a carrier period (host-set) | 8 clocks (two `.bounded` POPs) | 40 kHz carrier at 50 MHz (TICK 416 + 171/256: 39,999.9 Hz) and at a 1.92 MHz clock (TICK 16); duty 1/3; 12, 15 and 20 bit |
| `ir_sirc_rx.loom` | RX = IN0 (a receiver module's output, low = carrier) | 109 | 64 clocks per tick, T/16 = 37.5 us (host-set); timeouts only | no deadline pairs; pulses measured to about 30 clocks | SIRC at 50 MHz (TICK 1875) and at 1.92 MHz (TICK 72); 0/1 threshold 1.5 T; length found from the frame end; glitches under 75 us ignored |
| `knx_device.loom` | TX = OUT0 (to a KNX TP1 transceiver's transmit input, 1 = active pulse), RX = IN0 (its receive output, 0 = pulse); thread 1: OUT1, IN1 | 282: 0x000 to 0x11B (thread 1's vector 0x080 is a JMP to the shared code; runs through thread 2's vector), and 2 x 64 words of data at 0x180 | 16 clocks per tick, 32 ticks per bit (host-set) | 4 clocks (the idle looks) | 9600 bit/s at 50 MHz (TICK 162 + 195/256); a 512-clock bit (TICK 16) as the test rate; a sender 2 % slow and 0.5 % fast; a 10 us transceiver delay |
| `iolink_master.loom` | TX = OUT0, TXEN = OUT1, RX = IN0 (an IO-Link PHY's TXD, TXEN, RXD at the logic level) | 223: 212 at 0x000 (runs 84 words into thread 1's quarter, to 0x0D3), an 11-word buffer at 0x1F5 | 10 clocks per tick, 16 ticks per bit (host-set) | 16 clocks | COM2 (TICK 81 + 97/256: 38,401 bit/s, -0.002 %) and 312.5 kbit/s (TICK 10) as the test rate; PHY delay 0, 3 clocks and 1 us each way; a device at tA 2 to 12 and t2 0 to 5 bit times |
| `iolink_device.loom` | TX = OUT2, TXEN = OUT3, RX = IN1 (thread 2, beside the master) | 276: 244 at 0x100 (runs 116 words into thread 3's quarter, to 0x1F3), a 16-word block at 0x0E0 and Direct Parameter page 1 at 0x0F0 | 10 clocks per tick, 16 ticks per bit (host-set) | 56 clocks (one `.bounded` POP) | COM2 and 312.5 kbit/s; a wake-up of 49 ticks (79 us at COM2) taken, 36 and 72 ignored; tA 5.5 bit times, t2 0 |
| `adb_host.loom` | AD = BIDIR0 (open drain, pull-up) | 184: 114 in thread 0's quarter, 70 from 0x180 (thread 3 must not be started) | 250 clocks per tick, 5 us (set by the program: `TICK_INT = 5 x US`); proved at US = 50 and 10 | 246 clocks (46 at US = 10) | ADB at 50 MHz (one Talk on the RTL) and the time-scaled build US = 10 |
| `adb_device.loom` | AD = BIDIR1 (open drain, pull-up) | 223 from 0x080, into thread 2's quarter (thread 2 must not be started) | 250 clocks per tick, 5 us (set by the program); proved at US = 50 and 10 | 746 clocks (146 at US = 10; two `.bounded`: a PUSH and a POP, each behind a `WAITB ..., T` test) | the time-scaled build US = 10 (model and RTL) |
| `irda_sir_tx.loom` | TX = OUT0 (high = LED on, to a transceiver's TXD) | 64 | 16 clocks per tick, 1/16 of a bit or of a 115.2 kbit/s bit (host-set) | 24 clocks (one `.bounded` POP) | 115.2 kbit/s (TICK 27 + 33/256) and 9.6 kbit/s (TICK 325 + 133/256, and N = 12 on the 115.2 kbit/s tick) with 3/16 pulses; 1.63 us pulses at 57.6 and 9.6 kbit/s (N = 2, 12, F = 1); every pulse in IrPHY 1.4's tables |
| `irda_sir_rx.loom` | RX = IN0 (a transceiver's RXD, low = pulse) | 38 | 16 clocks per tick, 1/16 of a bit (host-set); timeouts only | no deadline pairs; pulses seen to a slot | 115.2 kbit/s (TICK 27 + 33/256): a sender +-0.87 % with 1.41 and 2.23 us pulses at the start or the end of their cells; +-4 % (model); 9.6 kbit/s with 1.41, 19.53 and 22.13 us pulses (model); framing errors, missing and misplaced pulses, glitches, overrun |
| `bridge_uart_irda.loom` | RX = IN0 (thread 0, plain UART), TX = OUT0 (thread 1, SIR) | 129: 59 at 0x000 (with a 16-word ring and its two indices at 0x001), 70 at 0x080 | thread 0: 16 clocks, 8 ticks per bit; thread 1: 16 clocks, as `irda_sir_tx` | 48 clocks (thread 0), 20 clocks (thread 1) | 115200 baud UART to 115.2 kbit/s SIR, eight bytes back to back with no host; framing errors reported on OUTQ[0]; a half-rate SIR side (57.6 kbit/s, 1.63 us) filling the ring (model) |
| `hdq_host.loom` | HDQ = BIDIR0 (open drain, board pull-up) | 94 | 50 clocks per tick, 1 us (set by the program); also proved at 10 | 402 clocks (42 at a tick of 10) | HDQ at SLUS556D's timing at 50 MHz (cells 205 us, 1 low 25 us, 0 low 115 us, break 250 us, exact to the clock); against gauges at both ends of every t_DW1, t_DW0, t_CYCD and t_RSPS window, and one answering t_RSPS after the R/W cell's end, on a build with a 10-clock tick |
| `hdq_gauge.loom` | HDQ = BIDIR1 (open drain) | 87: 71 at 0x080, a 16-byte register file at 0x0F0 | 50 clocks per tick, 1 us (set by the program); also proved at 10 | 2038 clocks (398 at 10) | against an HDQ host at SLUS556D's typical times (50 MHz) and at both ends of every t_HW1, t_HW0, t_CYCH, t_B, t_BR window (10-clock build); replies exact: 1 low 41 us, 0 low 112 us, cells 210 us, first fall 265.72 us after the R/W fall (tested bound 265.0 to 266.2) |
| `joybus_host.loom` | JB = BIDIR0, open drain (board pull-up) | 166: 75 code words in thread 0's quarter (0x000..0x04A), 83 spilled into thread 2's (0x100..0x152), 8-word reply buffer at 0x178 | 10 clocks per tick, 0.2 us (program-set) | 2 clocks, the glitch test after a reply fall (`SETD 0` to `WAITD 2`) | N64 info and poll, GameCube poll at 50 MHz; a device with 1-lows of 0.8 to 1.6 us and 0-lows of 2.4 to 3 us; seven error cases |
| `joybus_device.loom` | JB = BIDIR1, open drain (board pull-up) | 134: 126 code words (0x080..0x0FD), 8-word table at 0x1F8 in thread 3's quarter | 10 clocks per tick, 0.2 us (program-set) | 30 clocks, the reply's first fall after the turnaround | N64 info (0x00, 0xFF) and poll (0x01), GameCube poll (0x40 a b) and info at 50 MHz; unknown commands, a console glitch and a missing console stop bit |
| `cec_initiator.loom` | 0; CEC = BIDIR0, open drain | 114 (0x000-0x071) + 16 data (0x1E0) | 50 us from the host (32 clocks) | HDMI-CEC initiator: header and up to 15 data blocks, signal free time, arbitration, ACK check, 5 retransmissions |
| `cec_follower.loom` | 1; CEC = BIDIR1, open drain | 153 (0x080-0x118) + 16 data (0x1F0) | 50 us from the host (32 clocks) | HDMI-CEC follower: start-bit and bit timing checks, address filter, ACK on time, frames and errors to OUTQ |
| `hd44780_4bit.loom` | D4..D7 = BIDIR0..3 (driven, released for the busy flag), RS = OUT0, R/W = OUT1, E = OUT2 | 181: 110 at 0x000, 71 at 0x180 (thread 3's quarter) | 1 us = US clocks (set by the program; US 50 at 50 MHz); proved for 12 clocks or more | 38 clocks | the HD44780U 4-bit bus at 50, 25 and 12 MHz builds (US 50, 25, 12): E 0.96 us high, t_cycE 1.92 us or more, against p.49's 2.7 to 4.5 V column; LCDs at 190, 270-scaled and 350 kHz; busy-flag and timed paths |
| `bridge_uart_lcd.loom` | thread 0 as `hd44780_4bit`; thread 1 RX = IN0 | 244: thread 0 107 at 0x000 and 71 at 0x180, a 34-word ring at 0x1DE; thread 1 32 at 0x080 | thread 0: 1 us (set by the program); thread 1: 16 clocks per tick, 8 ticks per bit (host-set) | 38 clocks (thread 0), 48 clocks (thread 1) | 115200 baud bytes back to back into a 2x16 LCD at 190 and 350 kHz; a Clear display (2.16 ms) absorbed by the ring |
| `psi5_sensor.loom` | DATA = OUT0 (to a PSI5 current-modulator PHY), SYNC = IN1 (from the PHY's sync comparator) | 96 | 42 clocks per tick, one tick per half-bit (189 kbit/s on a 16 MHz board; the pairs hold for every tick from 42) | 27 clocks (one `.bounded` POP) | 125 kbit/s (TICK 64) on a 16 MHz board, synchronous (parity and CRC) and asynchronous (228 us, CRC), counter and host data, every bit exactly 128 clocks; 189 kbit/s at 50 MHz (TICK 132 + 72/256, model) |
| `psi5_ecu.loom` | SYNC = OUT1 (thread 0, to the PHY's sync driver), DATA = IN0 (thread 1, from the PHY's current comparator) | 125 (threads 0 and 1) | thread 0: 16 clocks per tick (1 us on a 16 MHz board); thread 1: no deadline pair (windows from `SETD` and timed waits) | 4 clocks (thread 0) | 500 us sync period, 16 us pulse, exact; one and two slots, parity and CRC, from model sensors, from the Loom sensor and from two Loom sensors; every fault flagged; sensors 10 % slow and fast (model); 189 kbit/s at 50 MHz (model) |
| `cppm_tx.loom` | PPM = OUT0 (push-pull) | 128 (thread 0's quarter, full; data at 0x1E0 .. 0x1F7) | 1 us (TICK_INT 50 at 50 MHz); proved for 4 clocks or more | 4 clocks (one `.bounded` POP) | up to 8 channels, 750 .. 2250 us each, separator 250 .. 500 us, frame period up to 30 ms with a 3 ms sync minimum, either polarity; every edge on the exact tick (latched); new channel sets only at a frame boundary |
| `cppm_rx.loom` | RX = IN0 | 93 (92 from 0x080, LOSS at 0x0FF) | the same 1 us tick, as the unit of its time stamps | no deadline pairs (edge-driven; longest path 42 slots, 168 clocks) | 1 .. 8 channels, sync at 2700 us, valid 750 .. 2250 us (Betaflight), either polarity with no setting; channels within one tick; wrong count, out-of-range, missing sync, signal loss and dropped words reported |
| `bell202_mod.loom` | TX = OUT0 (logic-level square wave; an external filter makes the sine) | 41 | 100 clocks per tick (host-set; 315 + 168/256 at 50 MHz, 1/132 of a bit) | 0 clocks (one `.bounded` POP) | 1200 baud at 50 MHz and on a 16.47 MHz board (tick 104): 8N1 and 8O1, back to back, idle mark; every steady half-period within one clock of 1/2400 s or 1/4400 s, every edge within two clocks of an ideal continuous-phase modulator's (measured 0.02 us at 50 MHz) |
| `bell202_demod.loom` | RX = IN0 (a limiter's output: the zero crossings) | 81 | the same tick, as the unit of its time stamps | no deadline pairs (edge-driven; longest path 56 slots, 224 clocks) | 1200 baud, 8N1 and 8O1, from a source at +1 % and -1 % (HART's limits) with and without +-10 us of edge jitter; framing and parity errors reported; a HART preamble of five 0xFF; and from bell202_mod on the same chip |
| `ds1302_host.loom` | CE = OUT0, SCLK = OUT1, I/O = BIDIR0 (push-pull while driven, released for the chip's bytes) | 167: 110 at 0x000, 56 at 0x180 (thread 3's quarter), the write-protect setting at 0x1FF | 12 clocks per tick, a bit 5 ticks (set by the program; the 2 V rate's 28 is a host setting) | 4 clocks | the 5 V rate, 833 kHz (800 ns low, 400 ns high), every host figure of the data sheet's 5.0 V column; the 2 V rate, 357 kHz (1.76 us, 1.04 us), every figure of the 2.0 V column, against a chip at tCDD 760 ns |
| `ds1302_device.loom` | CE = IN0, SCLK = IN1, I/O = BIDIR1 (push-pull while it sends a bit) | 223: 174 of code (57 at 0x080, 105 at 0x100, 12 at 0x1C0) and 49 of registers at 0x0C0 | none: the host owns SCLK, no deadline pairs | no deadline pairs; a read's bit on I/O 10 clocks after SCLK falls (22 for one bit a byte), released within 14 clocks | a host at the data sheet's 2.0 V limits (500 kHz, 1 us phases, data held 280 ns, tCC and tCWH 4 us); `ds1302_host.loom` at its 2 V rate; not its 5 V rate for reads (see the section) |
| `morse_tx.loom` | KEY = OUT0 (high = key down), TONE = OUT1 (sidetone) | 122 + a 48-word table at 448 | 32 clocks per tick, half a sidetone cycle (host-set) | 12 clocks, the sidetone loop (the `.bounded` POP is in an interval with 152) | dot of 4 sidetone cycles at TICK 32 (256 clocks); every mark and space exact to the clock; 700 Hz sidetone at 50 MHz (TICK 35714 + 73/256), checked by arithmetic only |
| `morse_rx.loom` | RX = IN0 (low = key down) | 80 + a 64-word table at 384 | 16 clocks (the RTL tests' tick); no deadline pairs | no deadline pairs; durations exact to one tick | TICK 16, dots of 256 and 448 clocks from one 16-tick start; +-20 % jitter on every element; speed steps of 4/3 faster and 1.5 slower mid-message |
| `microwire_host.loom` | CS = OUT0, SK = OUT1, DI = OUT2 (push-pull, idle low), DO = IN0 | 87 | 16 clocks per half SK period (1.56 MHz at 50 MHz) | 0 clocks | TICK_INT 16 (1.56 MHz, high and low 320 ns) against a part with TPD 240 ns, checked against the 2.5..4.5 V row; TICK_INT 50 (500 kHz) with the device program, checked against the 1.8..2.5 V row |
| `microwire_device.loom` | CS = IN1, SK = IN2, DI = IN3, DO = BIDIR0 (push-pull while talking, released otherwise) | 127 + the 64-word array at 0x180..0x1BF | none: no `WAITD`, no tick; it follows SK by its levels | no deadline pairs; at most 12 slots between two waits | 500 kHz (1 us high and low) from a model host and from the host program; DO 8 to 19 clocks after the rise, TPD 400 ns (1.8..2.5 V row) |
| `baudot_tx.loom` | TX = OUT0 (1 = condition Z, mark, idle) | 24 | 12 clocks (1/32 unit) | 4 clocks | TICK_INT 16 (512 clocks a unit) on both backends; 45.45, 50, 75 bauds by arithmetic |
| `baudot_rx.loom` | RX = IN0 | 33 | 4 clocks (1/32 unit) | 60 clocks | TICK_INT 16 on both backends; senders 2 % fast and slow; 1, 1.25, 1.5, 2-unit stops (model) |
| `bridge_uart_baudot.loom` | RX = IN0 (8N1), TX = OUT0, CTS_N = OUT1 | 259: thread 0 84 (0x000..0x053), thread 1 45 (0x080..0x0AC), table 128 (0x100..0x17F), HEAD/TAIL 2 (0x180..0x181); ring 64 unloaded (0x182..0x1C1) | thread 0 32 clocks (UART 1/8 bit), thread 1 16 clocks (1/32 unit) | 84 and 12 clocks | UART 256 clocks a bit, teleprinter 512 clocks a unit, both backends; flood with and without CTS_N, teleprinter at 2048 clocks a unit (model) |
| `x10_tx` | 0 | ZC = IN0, TX = OUT0 | 54 | X10 powerline transmit, logic level (TW523/PL513 side) | 120 kHz carrier at 50 MHz on real 60 and 50 Hz lines, three-phase (model); scaled line on the RTL |
| `x10_rx` | 1 | ZC = IN1, RX = IN2 | 65 | X10 powerline receive from a TW523-style envelope | scaled 60 Hz on the RTL, scaled 50 Hz on the model |
| `snes_host.loom` | 0 | 66 | 25 (own, 0.5 us) | LATCH OUT0, CLOCK OUT1, DATA IN0 | SNES console side: latch, 16 clocks, word to the host, once or polled |
| `snes_pad.loom` | 1 | 32 | 50 (own, 1 us) | LATCH IN1, CLOCK IN2, DATA OUT2 | SNES pad: a 4021 shift register in the bit engine, buttons from the host |
| `sega6_host.loom` | 2 | 98 | 25 (own, 0.5 us) | D0..D5 BIDIR0..5, TH BIDIR6 | Mega Drive console side: three- or six-button read, once or polled |
| `sega6_pad.loom` | 3 | 101 | 50 (own, 1 us) | TH IN3, D0..D5 OUT0..5 | Mega Drive six-button pad: TH multiplexer, counter, 1.5 ms reset |
| `em4100_tag.loom` | RF = IN1 (the field as a logic clock), MOD = OUT1 (modulator control: 1 = load off) | 97 (thread 2's quarter, 0x100..0x160) | none: the tag keeps no time; a half-bit is 32 (RF/64) or 16 (RF/32) rising edges of RF | no deadline pair (no SETD, no WAITD); the field period must be 24 clocks or more (5 slots from a field rise to the next WAITP RF, 0) | 125 kHz field (400 clocks) at RF/64 and RF/32; a 32-clock field; a field 2 % slow and 2 % fast; periods 24 to 28 followed, 22 and 20 fail as predicted |
| `em4100_reader.loom` | RF_CLK = OUT0 (the field clock), DEMOD = IN0 (the envelope, high while unloaded) | 7 (thread 0) + 92 (thread 1) | thread 0: P = half the field period (200 for 125 kHz at 50 MHz, at least 20); thread 1: a quarter bit, N * P (6,400 at 125 kHz and RF/64), at least 256 | 8 clocks (thread 0, the JMP path at P = 20); 420 clocks (thread 1 at Q = 256) | the model tag at RF/64 and RF/32, 125 kHz and a 40-clock field, all-0 and all-1 IDs, from the tag's first bit; with em4100_tag.loom on one chip; row parity, column parity, stop bit and code-violation frames rejected |
| `ax25_tx.loom` (threads 0 and 1) | TX = OUT0 (AFSK square wave), LINE = OUT1 (the NRZI baseband between the two threads) | 162 (thread 0: 138, 0x000-0x046 and 0x0A0-0x0E2; thread 1: 24, 0x080-0x097); buffer 0x100-0x17F | 44 clocks per tick, 1/132 of a bit (host-set, 315 + 168/256 at 50 MHz); edges exact from 46 | thread 1: 0 clocks at 44 (its 11-slot tick); thread 0: 5692 clocks (WAITD 132 a bit) | 1200 bit/s on a 7.6 MHz board (tick 48, RTL and model) and idle flags at 50 MHz (model) |
| `ax25_rx.loom` (thread 3) | RX = IN0 (limited audio), RXD = OUT2 (each data bit, debug) | 119, 0x180-0x1F6 | none (edge-driven, no deadline) | - | 1200 bit/s +-1 % with +-20 us edge jitter (model); from `ax25_tx.loom` over a wire (RTL and model) |
| `pocsag_tx.loom` | TXD = OUT0, TXEN (key) = OUT1 | 202 (0x000-0x0C9, spills into thread 1's quarter) | 64 clocks per tick, 2 ticks per bit | 24 clocks | 512 bit/s at 131.072 kHz (TICK 128, exact); 512 and 1200 bit/s at 1 MHz (TICK 976 + 144/256, 416 + 171/256) |
| `pocsag_rx.loom` | RXD = IN0 | 242 (0x100-0x1F1, spills into thread 3's quarter) | 32 clocks per tick, 16 ticks per bit | 8 clocks | 512 bit/s at 262.144 kHz (TICK 32); sender +-0.5 % |
| `hub75.loom` | thread 0: R1 G1 B1 R2 G2 B2 = BIDIR0..5, CLK = BIDIR6; thread 1: A B C = OUT0..2, LAT = OUT3, OE = BIDIR7 (active low, board pull-up) | 457: 47 at 0x000 (thread 0), 26 at 0x080 (thread 1), a 384-word frame buffer at 0x030..0x07F and 0x0A0..0x1CF (threads 2 and 3 must not be started) | thread 1: 16 clocks per tick (set by the program); thread 0: no deadlines | 644 clocks (thread 1) | a 32 x 16 panel at 1/8 scan, 3 bit planes lit 640, 1280, 2560 clocks: 37,376 clocks a frame, 1.34 kHz at 50 MHz; every plane exact to the clock, also with a shifter 5x too slow (W0 = 8) |
| `vga_sync.loom` | HSYNC = BIDIR7, VSYNC = BIDIR3 (TinyVGA Pmod on the uio header, push-pull; colour pins held at 0), DE = OUT0 | 49 | 1 clock per tick (set by the program) | 28 clocks | VGA 640x480 at 60 Hz at 50 MHz: line 1588 clocks (31.760 us, DMT 31.778 -0.056 %), HSYNC 191, VSYNC 2 lines, 525 lines; DE exact from S to S + 1268 |
| `vga_bars.loom` | TinyVGA Pmod on the uio header: BIDIR0..7 = R1 G1 B1 VSYNC R0 G0 B0 HSYNC (push-pull) | 83, and 64 words of pattern tables at 0x0C0 (top of thread 1's quarter) | 1 clock per tick (set by the program) | 17 clocks (one `.bounded` POP) | the same timing; eight bars, a checkerboard, the 2-bit levels and a white field, each colour edge exact to the clock on the 4-clock grid (within 0.8 px of its 80-px place) |
| `lego_pf_tx.loom` | LED = OUT0 (high = on, through a transistor) | 92 | 16 clocks per tick, a third of a carrier period (host-set) | 8 clocks (one `.bounded` POP, 23 pairs) | 38 kHz carrier at 50 MHz (TICK 438 + 153/256: 37,999.9 Hz) and at a 1.824 MHz clock (TICK 16); duty 1/3; five copies at the channel's spacing, HOLD, pre-emption |
| `lego_pf_rx.loom` | RX = IN0 (a receiver module's output, low = carrier) | 82 | 32 clocks per tick or more, one carrier period (host-set); timeouts only | no deadline pairs; edges seen to about 30 clocks | LEGO PF at 50 MHz (TICK 1315 + 202/256) and at 1.824 MHz (TICK 48); the document's windows 316 / 526 / 947 / 1579 us; LRC; copies dropped; glitches under 26 us ignored |
| `iec62056_client` | 0 | TX = OUT0, RX = IN0 | 24 clocks (1/8 bit at the fastest rate used) | 174 (127 at 0x000, 47 at 0x100) | FIFO, BE manual, DMEM; writes its own TICK_INT/TICK_FRAC after the host's 300-baud value |
| `iec62056_meter` | 1 | TX = OUT1, RX = IN1 | 24 clocks | 226 (123 at 0x080, 103 at 0x12F..0x1FF) | FIFO, BE manual, DMEM; the same |
| `dtmf_gen.loom` | TX = OUT0 | 125 (61 code and data, 64 sine table) | 144 clocks per sample | 0 clocks | 125 000 samples/s: TICK 144 at 18 MHz (model and RTL); TICK 400 at 50 MHz by the header's arithmetic |
| `swim_host.loom` | 0, SWIM = BIDIR0 (open drain) | 210 (117 + 93 at 0x100) | 12.5 clocks (2 SWIM clocks of 8 MHz); 2 us during the entry | STM8 SWIM debug host: entry and sync, comm reset, SRST, ROTF, WOTF at low speed, ACK/NACK with 4 tries |
| `swim_target.loom` | 1, SWIM = BIDIR1 (open drain) | 197 (incl. 17 data; 86 at 0x180) | set by the host word (12.5 clocks nominal) | STM8-style SWIM target: entry detection, sync, SRST/ROTF/WOTF on 16 bytes of RAM and SWIM_CSR, NACK of bad frames, comm reset |
| `centronics_host.loom` | D0..D7 = BIDIR0..7 (push-pull), nSTROBE = OUT0, nINIT = OUT1, nSELECTIN = OUT2, nAUTOFD = OUT3; BUSY = IN0, nACK = IN1, PE = IN2, SELECT = IN3, nERROR = IN4 | 63 | 24 clocks per tick, one tick per handshake phase (host-set; use 28 or more) | 0 clocks | TICK 32 (0.64 us a phase) and 50 (1 us) at 50 MHz; set-up, strobe and hold one tick each, exact at 32; printers answering in 0.1 us and in 40 us; BUSY timeout, paper out, nINIT 60 us |
| `centronics_printer.loom` | D0..D7 = BIDIR0..7 (inputs), nSTROBE = IN0, nINIT = IN1, nSELECTIN = IN2, nAUTOFD = IN3; BUSY = OUT0, nACK = OUT1, PE = OUT2, SELECT = OUT3, nERROR = OUT4 | 41 | 8 clocks (host-set; nACK width in ticks, polls nINIT every 16) | 0 clocks | TICK 25 (0.5 us) against a host at the 0.5 us minimum of every window, with and without a wait for nACK; BUSY 12 to 26 clocks after the strobe measured (35 worst by count); paper out, buffer full (host bit and full FIFO), nINIT |
| `gpib_device.loom` | DIO1..8 = BIDIR0..7 (open drain); ATN, DAV, NRFD, NDAC, EOI = IN0..IN4; DAV, NRFD, NDAC, EOI, SRQ drivers = OUT0..OUT4 (through open-collector inverters) | 204 (spills into thread 1's quarter) | 1 clock (reset value); no tick schedule | no deadline pairs (follows the handshake); T1 is a counted loop | listener and talker at 50 MHz: T1 2.64 us, 40 clocks a byte as listener; a 6 us second listener paces the bus; serial poll after SRQ; SDC, GET, DCL; ignores another address |
| `zxtape_save.loom` | MIC = OUT0 | 90 (82 code, 8 table) | 1 clock per tick (TICK_INT 1, the reset value) | 131 clocks (one `.bounded` POP) | the ROM's timings at 50 MHz, every pulse the nearest whole clock (30971, 9529, 10500, 12214, 24429); at a 3.5 MHz test clock every pulse exactly its T-state count; pilots shortened in the tests |
| `zxtape_load.loom` | EAR = IN0 | 94 (86 code, 8 table) | none: edges time it, no deadline pairs | no deadline pairs; at most 28 slots (112 clocks) after each edge against at least 600 T to the next | the ROM's timings at 3.5 MHz (TICK 1) and 50 MHz (TICK 14 + 73/256); tape 5 % slow and fast with 40 T of jitter; 0.72 and 1.36 of nominal; pilots shortened |
| `cbm_iec_host.loom` | ATN = BIDIR0, CLK = BIDIR1, DATA = BIDIR2 (open drain) | 182 (main in thread 0's quarter, subroutines in thread 2's) | 10 clocks per tick (one bus microsecond) | 190 clocks | TICK 50 (the real bus at 50 MHz, model); TICK 10 (five times faster, model and RTL) |
| `cbm_iec_device.loom` | ATN = BIDIR3 (read only), CLK = BIDIR4, DATA = BIDIR5 (open drain) | 154 (main in thread 1's quarter, subroutines in thread 3's) | 10 clocks per tick | 190 clocks | as the host; against a model controller at 20 us and 42 us bit phases |
| `irig_b_gen.loom` | TX = OUT0 | 1 ms (40 clocks or more) | 160 (spills 32) | IRIG-B B000..B007 dc level shift generator: a time from the host, its own clock (seconds to years, leap years), BCD and SBS; every edge on its exact clock, Pr to Pr exactly 1 s (D-035) |
| `irig_b_rx.loom` | RX = IN0, PPS = OUT0 | 0.2 ms (10 clocks or more) | 118 | IRIG-B reader: width decision, P0 Pr search, marker check, the time of each frame to the host, and a 1 PPS pulse 8 to 11 clocks after Pr's leading edge (D-035) |
| `dcf77_gen.loom` | DCF = OUT0 | 72 | 2 clocks per tick (1 ms) | 180 clocks | scaled: TICK 2 (a minute in 120 k clocks, RTL and model); real seconds: TICK 8 on an 8 kHz board (model); TICK 50000 at 50 MHz by the header, not simulated |
| `dcf77_rx.loom` | RX = IN0 | 128 | none: timed waits only, TICK 2 or more | no deadline pairs | scaled TICK 2 (RTL and model); real seconds at 8 kHz (model) |
| `kcs_enc.loom` | 0 | TX = OUT0 | 1/4800 s (TICK_INT 10416, TICK_FRAC 171 at 50 MHz); `.tick 120` | 49 | Kansas City Standard cassette encoder, 300 baud or CUTS 1200 baud: whole cycles of 1200/2400 Hz, start + 8 data LSB first + 2 stop bits, a leader on command |
| `kcs_dec.loom` | 0 (1 beside the encoder) | RX = IN0 | 1/76 800 s (TICK_INT 651, TICK_FRAC 11 at 50 MHz); no deadline pair | 72 | Kansas City Standard decoder: counts crossings until a whole bit, frames characters, reports framing errors and dropouts; tape speed +-25 % (tested) |
| `j1708_node.loom` | SAE J1708 node (the bus under J1587): sends the host's messages after the priority's bus access time with bit-by-bit read-back, loses arbitration cleanly and retries; reports every message on the bus, framed by idle time, checksum checked | 183 (163 code + 20 buffer; thread 0 and 55 words of thread 1's quarter) | M2 core, LD/ST (slice B) | `test_fw_j1708.py` |
| `bldc_6step.loom` | AL = OUT0, AH = OUT1, BL = OUT2, BH = OUT3, CL = OUT4, CH = OUT5 (gate-driver inputs, high = on); Halls A, B, C = IN0, IN1, IN2 | 207: thread 0 121 at 0x000 (26 of tables) and 27 at 0x0C0; thread 1 59 at 0x080 | none: no deadline pairs (thread 0 schedules its edges with `CSRW TD` and the deadline latch; proved by hand for thread 0 TICK >= 10) | by hand: 23 clocks on the shortest pulse (DMIN 12 ticks at TICK 10), 82 on the shortest off time | PWM 250 ticks at TICK 10 (20 kHz at 50 MHz), duties 12 to 222, dead time 5 ticks; AN857's tables both directions; codes 000 and 111; speed at thread 1 TICK 50 (1 us) and 2; the firmware closed around a motor model |
| `j1850_vpw.loom` | SAE J1850 VPW node (OBD-II, 10.4 kbit/s): transmit with CRC-8 and bitwise arbitration (lose, retry after idle), receive with CRC check, one-byte IFR answer, IFR collection; one code copy serves threads 0 and 2 | 0 and 2 (one copy) | OUT0 / OUT1 (TX), IN0 (RX, shared) | 290 | `test_fw_j1850` |
| `callerid_gen.loom` | On-hook caller ID transmitter (Bell 202 FSK, MDMF) | TX = OUT0 | 122 (+ data at 0x17E-0x1FF) | seizure, mark signal, message buffered in data memory, lengths and checksum, carrier on/off; .tick 112 |
| `callerid_rx.loom` | On-hook caller ID receiver | RX = IN0 | 172 (spills; state at 0x170-0x177) | Bell 202 demodulator, carrier-off detection, seizure and mark detection, MDMF parser, checksum check |
| `lanc_ctrl.loom` | 0; LANC = BIDIR0, open drain | 97 | bit / 8 from the host (651 + 11/256 at 9600 baud, 50 MHz); proved at 16 | Sony LANC (Control-L) controller: follows the camera's frame, writes a host command into bytes 0 and 1 of N frames, reports status bytes 4..7 on change |
| `lanc_cam.loom` | 1; LANC = BIDIR1, open drain | 104 (98 code + 6-word status table) | as above | LANC camera: 8-byte frame every field (P ticks from the host), status bytes 2..7 from the host, reports each command received with its frame count |
| `rdm_responder` | RDM responder, ANSI E1.20 (Remote Device Management on DMX512) | RX = IN0, TX = OUT0, DE = OUT1, IDENT = OUT2 | 434 loaded (490 used: 0x000 .. 0x1E9, all four quarters; thread 0 only) | 25 clocks (8 a bit at 250 kbit/s) | M2 core, LD/ST (slice B), bit engine manual mode (SHI, SHO) | `tools/tests/test_fw_rdm.py` |
| `ltc_gen.loom` | TX = OUT0 | 128 (116 code, 12 data) | 184 clocks per half-bit | 8 clocks | half-bit 256 clocks: 30 fps (RTL), 24, 25, 29.97 DF (model); exact edges |
| `ltc_rx.loom` | RX = IN0, DIR = OUT0 | 107 (102 code, 5 data) | none: no WAITD, no deadline pairs; edges stamped on time at a half-bit of 216 clocks or more | no deadline pairs | 8-clock unit, half-bit 256: forward, reverse, 10 % fast (RTL); 10 % slow, +-20 % steps, 1x to 2x shuttle (model) |
| `endat_master` | 232 (0x000-0x047, 0x130-0x17F, 0x180-0x1CF) | 60 (1/8 of a 104 kHz CLOCK) | deadline-latched SETP (UART, WS2812 edges); SHO/SHI and the CRC unit (USB CRC5/16, CAN CRC15); LD/ST | `test_fw_endat` |
| `endat_encoder` | 169 (0x000-0x0A8; 0x080-0x128 on thread 1) | 4 (cable delay step, tm, timeout) | deadline-latched SETP; SHO and the CRC unit; LD/ST | `test_fw_endat` |
| `mdb_ctrl.loom` | RX = IN0, TX = OUT0 | 128 (the whole quarter), and 38 words of settings and block buffer at 0x0C0 (in thread 1's quarter) | 8 clocks per tick, 8 ticks per bit | 4 clocks (one `.bounded` PUSH) | 9600 baud (TICK 651 + 11/256, model) with 3.2's times unscaled; 781 kbaud (TICK 8) as the test rate with every time scaled by bit times; a peripheral 1 % fast and 2 % slow (3.2's tolerance) at TICK 8 on the model |
| `mdb_cashless.loom` | RX = IN1, TX = OUT1 | 174 (runs 46 words into thread 3's quarter, to 0x1AD), and 44 words of settings and buffers at 0x1D0 | 8 clocks per tick, 8 ticks per bit | 4 clocks (a `.bounded` PUSH and POP) | as `mdb_ctrl`; a controller 1 % fast and 2 % slow at TICK 8 on the model |
| `kline_tester.loom` | TX = OUT0, RX = IN0 (to a K-line transceiver such as the L9637) | 152 (149 in the RTL build; runs 24 words into thread 1's quarter, to 0x097) | 25 clocks proved (the program writes its own ticks: 1 ms = 50000 clocks for the 5-baud and W/P times, half a bit = 2403 + 218/256 for 10400 bit/s) | 0 clocks (the `SETD 0; WAITD 1` that puts the 5-baud address on the ms grid; one `.bounded` PUSH) | 5-baud init, 10400 bit/s, mode 1 PID 0; ms tick scaled 1/100 (model) and 1/2000 with a 300-clock bit (RTL); real time once on the model |
| `kline_ecu.loom` | TX = OUT1, RX = IN1 (thread 2; OUT0, IN0 for the tester beside it) | 210 (206 in the RTL build; thread 2, runs 82 words into thread 3's quarter, to 0x1D1), an 8-word request buffer at 0x1D7 and a 33-word table at 0x1DF | as `kline_tester` | 17 clocks | as `kline_tester`; keys 0x08 0x08, answers from a 4-entry host table |
| `bridge_nmea_lcd.loom` | thread 0: D4..D7 = BIDIR0..3, RS = OUT0, R/W = OUT1, E = OUT2; thread 1: RX = IN0 (the GPS's TX) | 423 in all: thread 0 101 at 0x000 and 106 at 0x180 (code, PUB, CUR, SCR, field table, layout); thread 1 94 at 0x080 and 122 at 0x100 (spill, three 26-word buffers) | thread 0: 50 clocks (1 us); thread 1: 16 clocks per tick, 8 ticks per bit | thread 0: 38 clocks; thread 1: 48 clocks | 57600 baud at 25 MHz (434 clocks a bit, the hardest rate tested: the parser's longest path is 220 clocks against a 217-clock half bit); 9600 baud in a 12 MHz build; LCD at 350 and 190 kHz |
| `mbp_tx.loom` | TX = OUT0, TXE = OUT1 (to an MBP media attachment unit) | 97 | 100 clocks per tick, a quarter bit (host-set; 400 at 50 MHz) | 136 clocks (one `.bounded` POP) | 31.25 kbit/s at 50 MHz (TICK 400) and on a 12.5 MHz board (TICK 100): preamble 1, 2 and 8 octets, every edge on its half-bit grid, FCS checked by the reference decoder; a host underrun; at the signed-off 45.45 MHz: TICK 364, 31.219 kbit/s (-0.10 %) on the model, TICK 120 (the same frame, scaled) on the RTL |
| `mbp_rx.loom` | RX = IN0 (from the MAU) | 127 | 100 clocks per tick, a quarter bit (host-set; 400 at 50 MHz) | 16 clocks (one `.bounded` PUSH) | 31.25 kbit/s: a sender +-0.2 % off with +-1.0 us jitter, 64 octets at 50 MHz; +-3.2 us jitter; bad FCS, a corrupted SD and ED, OUTQ overrun; with `mbp_tx` through the MAU echo; at 45.45 MHz (TICK 364) from a sender at exactly 31.25 kbit/s with +-1.0 us jitter (model), and with `mbp_tx` at TICK 120 (RTL) |
| `magstripe_reader.loom` | 0; RX = IN0 (level toggling per flux transition) | 192 (184 code, 8 data; spills 64 into thread 1's quarter) + a 40-word bit buffer the host places (tests: 192..231) | no WAITD (`.tick 8`, nothing to prove) | ISO/IEC 7811 F2F reader: cell time from the clocking zeros, followed through a hand swipe; start sentinel, odd parity, end sentinel, LRC; either direction; track 2 or track 1 by host settings; characters as ASCII then a status word to OUTQ |
| `magstripe_emu.loom` | any; TX = OUT0 (coil-current direction as a level) | 107 (65 code, 42 data) | 80 clocks a half cell, 27 pairs proved, no `.bounded` | plays a host-given track 2 as one swipe at a set speed: clocking zeros, `;`, characters LSB first with odd parity, `?`, LRC, zeros |
| `wspr_tx.loom` | TONE = OUT0, SYM = OUT1 (TONE + 1), PTT = OUT2 | 248 (0x000..0x0F7; 226 emitted, 22 data words written before they are read) | 152 clocks per sample (144 proves every deadline; 149 needed for the exact PTT edge) | 8 clocks | 152 clocks/sample (14.6 MHz board at 96 kHz); 520 + 213/256 (50 MHz, 96 kHz) by arithmetic only |
| `psk31_tx.loom` | PSK31 transmitter: host text, varicode, BPSK at 31.25 baud on a square-wave carrier or with cosine-shaped reversals by sigma-delta | tick (sample clock), deadline schedule, LD/ST tables, OUT via OUTGRP | 354 words, threads 0-2's quarters | `tools/tests/test_fw_psk31.py` |
| `unio_master.loom` | 0, SCIO = BIDIR0 (open drain) | 204 (0x000, spills to 0x180; buffer 0x1F0) | Microchip UNI/O master (11AA02E48 serial EEPROM): standby, start header, READ 1..16 bytes, WREN + WRITE of a page + RDSR poll, RDSR; MAK/SAK after every byte, a missing SAK reported; 10..100 kbit/s from a host RATE word |
| `unio_device.loom` | 1, SCIO = BIDIR1 (open drain) | 238 (0x080, spills to 0x100; array 0x170) | UNI/O slave like the 11AA02E48: measures the master's rate on every header, address 0xA0, READ / WRITE (page buffer, WEL) / WREN / RDSR from a 16-byte array, write cycle with WIP |
| `tlc5940_host.loom` | thread 0: GSCLK = OUT5, BLANK = BIDIR0 (board pull-up); thread 1: SIN = OUT0, SCLK = OUT1, XLAT = OUT2, VPRG = OUT3, DCPRG = OUT4 | 55: 17 at 0x000 (thread 0), 38 at 0x080 (thread 1) | none: no deadline pairs (thread 0 `.tick 1`, the reset value) | n/a | one TLC5940, 4096 GSCLK pulses of 12 clocks a PWM cycle: 49,176 clocks, 1,016.8 Hz at 50 MHz; 16 x 6-bit dot correction, 16 x 12-bit frames from INQ[1], each output on for exactly its value in GSCLK periods |
| `feldhell_tx.loom` | KEY = OUT0 (the keying envelope, high = on), TONE = OUT1 (the keyed square carrier, to an audio input through a low-pass) | 260: 68 of code at 0x000, a 192-word font at 0x140 .. 0x1FF (the top half of thread 2's quarter and all of thread 3's) | 64 clocks per tick, half a carrier period, 16 ticks a pixel (host-set) | 4 clocks | Feld-Hell at 50 MHz (TICK 25510 + 52/256: a 980 Hz carrier, 122.5 pixels a second, 400 ms a character) and at TICK 64; bitmaps rebuilt from the tone pin, key edges on the pixel grid to the clock, column grid kept across idle time |
| `sstv_m1.loom` | SSTV transmitter, Martin M1: VIS header and N lines of EBU 100/75 colour bars as a phase-continuous square wave | TX = OUT0 | 128 words (thread 0's whole quarter) | `tools/tests/test_fw_sstv.py` |
| `xy2_ctrl.loom` | 0, 1 | CLK OUT0, SYNC OUT1, X OUT2, Y OUT3 | 93 + 70 | 2 MHz (tick 12 + 128/256), 2.083 MHz (tick 12) | deadline latch, bit engine SHO x2, OUT, WAITP, FIFOs |
| `xy2_rx.loom` | 2, 3 | CLK IN0, SYNC IN1, X IN2, Y IN3 | 115 + 115 | 2 MHz from a standard sender, 2 MHz from `xy2_ctrl` | bit engine SHI x2, WAITP, FIFOs, SFLAGS |
| `mstp_master` | BACnet MS/TP master node, token passing on RS-485 (two masters on one chip) | 0 and 2 (one copy of the code) | 363 (351 in thread 0's section, 12 at thread 2's entry) + 2 x 48 data | m0: RX IN0, TX OUT0, DE OUT1; m1: RX IN2, TX OUT2, DE OUT3 | `tools/tests/test_fw_mstp.py` |
| `composite_ntsc.loom` | SYNC = OUT0, VIDEO = OUT1 (resistor DAC) | 110 | 1 clock (the checker drops TICK_FRAC; the tick is 511/256 clock) | 6 clocks | TICK 1 + 255/256: line 1592 ticks = 63.5556 us, fH -1.09 ppm from 2/455 fsc |
| `spdif_tx` | 0 (send), 1 (build) | TX = OUT0 | 32 kHz at 49.152 MHz (12 clocks a UI, exact) | 86 + 87 (thread 0: 39 code, 29 data, 16-word ring) |
| `i3c_controller.loom` | SCL = BIDIR0 (push-pull), SDA = BIDIR1 | 234 (115 in thread 0's quarter, 119 in thread 2's) | 4 clocks per tick, 16 ticks per bit | 0 clocks | 64 clocks/bit (781 kHz, TICK 4) with model targets; 128 clocks/bit (390 kHz, TICK 8) with the Loom target |
| `i3c_target.loom` | SCL = BIDIR2 (input), SDA = BIDIR3 | 169 (97 in thread 1's quarter, 4 data words at 0x180, 68 in thread 3's quarter at 0x1A0-0x1E3) | none (follows SCL) | - | 390 kHz (controller at TICK 8), model and Loom controller |
| `tenbaset_link.loom` | TD+ = OUT0, TD- = OUT1 (to a line driver and 10BASE-T magnetics) | 79 | 1 clock per tick (set by the program) | 5 clocks (one `.bounded` POP, in an interval with 98) | NLPs every 240 us (scaled) and 16 ms (N 4000, model); FLP bursts every 2.2 ms (N 550, scaled); 50 MHz |
| `tenbaset_link_rx.loom` | RD = IN0 (a squelch comparator's output, high = positive pulse) | 88 (thread 1) | 200 clocks per tick, 4 us (set by the program); timeouts only | no deadline pairs; pulses timed to one 4 us tick | NLP link pass / fail with scaled timers (T_MIN 100 us, T_MAX 400 us) and with 300 us / 1 ms; FLP bursts at the window edges (112 / 138 us clocks); loopback from `tenbaset_link` |
| `stepper_step_dir.loom` | STEP = OUT0, DIR = OUT1 (to an A4988-type driver) | 27 (thread 0) | 50 clocks per tick at the clamp (the half period is the tick, host-set) | 38 clocks (3 deadline pairs, none `.bounded`) | P = 50 (500 k steps a second at 50 MHz), P = 2500, the clamp below 50; signed counts, position reply; the worked example of `docs/TRY_IT.md` |
| `mfm_write.loom` | WD = OUT0, WG = OUT1 (active low; a real drive wants open-collector drivers on the board) | 152 (spills into thread 1's quarter, 0x080-0x097) | 20 clocks per tick at 50 MHz, 18 at 45 MHz (the 400 ns pulse, host-set) | 6 clocks at the 18-clock tick, all pairs proved; `--staged-edges` clean | 50 MHz: 8-byte sector (RTL); 128-byte sectors of a count, 00, FF; 45 MHz (model) |
| `mfm_read.loom` | RD = IN0 | 166 (spills into thread 1's quarter, 0x080-0x0A5) | none: no `WAITD`; every pulse stamped in its own slot down to a 1.5-cell interval | no deadline pairs | ID field, bad CRC, wrong mark and lost (RTL); 128-byte sectors with 0.18-cell jitter, 00 and FF, 45 MHz, bit shift 0.35 and 0.7, write-then-read on one chip (model) |
| `gen2_tag.loom` | ENV = IN0 (the reader's demodulated envelope, low = a PIE pulse), BS = OUT0 (the backscatter switch, 1 = reflecting) | 355 (spills over threads 1 and 2's quarters, 0x000-0x162; data at 0x1E0-0x1F9; runs alone) | 1 clock while it receives; for the reply it writes TICK_INT/TICK_FRAC at run time, half a backscatter cycle from the measured TRcal; checked at 128 clocks (BLF up to about 175 kHz at 45 MHz) | 9 clocks at the 128-clock tick, all pairs proved; `--staged-edges` clean | Query -> RN16 in FM0 and Miller-4, ACK -> PC+EPC+CRC (RTL); Tari 6.25-25 us, RTcal 2.5 and 3 Tari, TRcal 1.1-3 RTcal, DR 8 and 64/3, M 1/2/4/8, TRext 0/1, PW limits, 45 MHz, bad CRC-5, wrong RN16, 640 kHz refused (model) |
| `gen2_reader.loom` | TX = OUT0 (the envelope it puts on the air, 1 = CW), RXB = IN0 (the demodulated backscatter) | 355 (spills over threads 1 and 2's quarters; 96-word interval record at 0x180; runs alone) | Tari / 4 from the host; checked at 140 clocks (Tari 12.5 us at 45 MHz) | 68 clocks at the 140-clock tick, all pairs proved; `--staged-edges` clean | FM0 round at 160 kHz (RTL); FM0, Miller-2/4, TRext 0/1, Tari 12.5 and 25 us, 80 and 160 kHz, 45 MHz, no reply, bad CRC-16 (model); T2's maximum missed in Miller-4 (31.5 Tpri) |
| `zb868_tx.loom` | ZB = OUT0 (chips), TXD = OUT1 (raw bits, debug) | 83 | 150 clocks per tick (one chip) | 38 clocks | 868 MHz band, 300 kchip/s: TICK 150 at 45 MHz (exact), 166 + 171/256 at 50 MHz; PSDU 2..127 octets |
| `zb868_rx.loom` | RX = IN0 (chips), RXD = OUT2 (decoded bits, debug) | 122 | 10 clocks per tick (1/15 chip) | 0 clocks | 868 MHz band: TICK 10 at 45 MHz, 11 + 28/256 at 50 MHz; up to 4 wrong chips a bit (3 in the preamble); chip rate +-1 % |
| `rds_enc.loom` | OUT0 (the biphase baseband, for a 57 kHz DSB modulator) | 103 (0x000-0x074: 82 code, 21 data) | 256 clocks per tick (one half-symbol) | 44 clocks (8 pairs; staged edges exact) | 1187.5 bit/s at 50 and 45 MHz (half-symbol TICK 21052 + 162/256 and 18947 + 94/256, model); 512 clocks a bit (RTL) |
| `rds_dec.loom` | IN0 (the biphase baseband from a demodulator's data slicer) | 256 (0x080-0x17F: 218 code, 38 data; fills thread 2's quarter too, so thread 2 must not be started; no `CALL`) | 64 clocks per tick (1/16 bit) | 128 clocks (2 pairs, 2 `.bounded` PUSHes) | 1187.5 bit/s at 45 MHz (model); 1024 clocks a bit (model and RTL); +-105 ppm and +-1 % rate offset (model); sync from any bit offset, bursts of span 1, 3 and 5 corrected |
| `nfca_card.loom` | ENV = IN0 (the reader's field as a level, low = a pause), LM = OUT0 (the load switch, the 847.5 kHz subcarrier keyed onto it) | 402 (thread 0 alone, over three quarters; data 0x1C0-0x1FF; 46 words free) | h, half a subcarrier period, while it sends (TICK_INT/TICK_FRAC 29 + 128/256 at 50 MHz, 26 + 140/256 at 45 MHz); 1 clock while it receives | 10 clocks (23 pairs; the E-to-D step at the 26-clock tick); `--staged-edges` clean | REQA -> ATQA, ANTICOLLISION, SELECT -> SAK at 50 MHz (RTL); the same at 45 MHz, prefix splits and silence on a prefix not its own (model); every subcarrier edge within 2 clocks of the fc/16 grid; FDT 8.5 to 10.5 clocks into the 20-clock window at 50 MHz, 5.6 to 7.6 of 18 at 45 MHz |
| `nfca_reader.loom` | TX = OUT0 (the field, high = carrier, low = a pause), RX = IN0 (the cards' load modulation, ORed) | 431 (thread 0 alone; data 0x1B0-0x1FF; 1 word free) | T/4 while it sends (117 + 253/256 at 50 MHz, 106 + 49/256 at 45 MHz); 1 clock while it receives | 30 clocks (18 pairs); `--staged-edges` clean | no card, one card at 45 MHz, two colliding cards at 50 MHz (RTL); one card at 50 MHz, a split at bit 31, three cards at 50 and 45 MHz, bad BCC, bad CRC_A, cards at both ends of the FDT window (model); every pause 32/fc and on the half-bit grid within 2 clocks |
| `crsf_rx.loom` | RX = IN0 (from a CRSF receiver's TX, idle high) | 254: code 0x000-0x07E and 0x126-0x17E, data 0x100-0x125 | 27 clocks per tick, 4 ticks a bit (420000 baud at 45.45 MHz) | 4 clocks (two `.bounded` PUSHes) | 420000 baud at 45.45 MHz (TICK 27 + 14/256; RTL and model) and at 50 MHz (29 + 195/256, model); senders at 416666 baud and +-2 %, idle 0 to 4 bits between frames (model) |
| `crsf_tx.loom` | TX = OUT0 (to a flight controller's CRSF RX) | 206: code 0x080-0x0F6 and 0x1C5-0x1FE, data 0x180-0x19C; and a 40-word frame buffer at 0x19D-0x1C4, not in the image (with `crsf_rx`: 500 of 512 words) | 108 clocks per tick, one tick a bit (420000 baud at 45.45 MHz) | 4 clocks (one `.bounded` POP) | 420000 baud at 45.45 MHz (TICK 108 + 57/256; RTL and model) and at 50 MHz (119 + 12/256, model); PERIOD 1680 ticks (4 ms), 700, 600, and 300 raised to 563 |
| `spdif_rx.loom` | RX = IN0 (the S/PDIF line as a logic level) | 202 (threads 2 and 3: 62 + 111, and `getbits`, 29, at 0x150 in thread 2's quarter); an 8-word ring at 0x178, not in the image | none: a fixed slot schedule, re-anchored on an edge every 16 UI | no deadline pairs (3 `.bounded` PUSHes); every half-cell's 4-clock capture span at least 1 clock inside the half-cell from -1000 to +1000 ppm | 32 kHz at 45.45 MHz (a UI 11.096 clocks); +-1000 ppm with +-0.25 clock of jitter (RTL and model) and +-0.5 (model); parity errors, BMC violations, lock loss; 44.1 and 48 kHz refused (model) |
| `midi_in.loom` | RX = IN0 (the MIDI IN opto-isolator's output, idle high) | 199 (thread 0's quarter and 71 words of thread 1's, 0x080-0x0C6) | 181 clocks per tick, 8 ticks per bit | 543 clocks (4 pairs) | 31,250 baud at 45.45 MHz (TICK 181 + 205/256; RTL and model) and at 50 MHz (200, proved); senders at -1 and +1 % (RTL and model) and -2 and +2 % (model); running status, Real-Time inside a message, System Exclusive (limit 255, a 258-byte body on the model), stray bytes, framing errors and a break, overrun |
| `midi_out.loom` | TX = OUT0 (to the MIDI OUT current-loop driver, idle high) | 124 (thread 2's quarter) | 1454 clocks per tick, one tick per bit | 1250 clocks (8 pairs, two `.bounded` POPs) | 31,250 baud at 45.45 MHz (TICK 1454 + 102/256; RTL and model) and at 50 MHz (1600, proved); every edge within 1 clock of the 31,250-baud grid, messages back to back; running status, System Exclusive as raw bytes, a Timing Clock every 30 bits between messages (model); `midi_out` to `midi_in` on two threads |
| `iso7816_card.loom` | CLK = IN0, RST = IN1 (from the reader), I/O = BIDIR1 (open drain by `OEP`; board pull-up) | 239: code 0x000-0x0D9 (into thread 1's quarter, skipping 0x080-0x087), 29 data words at 0x0DE | none: it counts the reader's CLK rises, so no deadline pairs | no deadline pairs; every edge a fixed 5 slots after its CLK rise (0.000 etu measured); needs CLK at most the chip clock / 32 (good at / 30, lost at / 28 on the model) | CLK = chip clock / 40 (1.136 MHz at 45.45 MHz) at a test etu of 8 CLK (RTL and model) and the initial etu of 372 CLK (model); CLK / 32, / 48, / 64, / 100, direct and inverse convention (model) |
| `iso7816_reader.loom` | CLK = OUT0, RST = OUT1, I/O = BIDIR0 (open drain, `OD_MASK` bit 0; board pull-up) | 253: thread 1's CLK loop 0x080-0x087 (8), thread 2 0x100-0x1F2 (243), data from 0x1F5 | thread 1: 20 clocks (set by the program); thread 2: half an etu, proved down to 160 clocks (an etu of 8 CLK; 7440 at the initial etu) | thread 1: 8 clocks (3 pairs); thread 2: 157 clocks (13 pairs, one `.bounded` PUSH) | CLK 1.136 MHz at 45.45 MHz; etu 8 CLK (RTL and model) and 372 (model); ATRs direct and inverse, with and without TCK, 3B 00, a bad TS; NULL and INS xor FF procedure bytes (model) |
| `ps2_device.loom` | CLK = BIDIR0, DATA = BIDIR1 (both open drain, `OD_MASK` bits 0 and 1 by read-modify-write; board pull-ups) | 110: thread 1, 0x080-0x0ED | 909 clocks (set by the program: a quarter CLK period, 20.0 us at 45.45 MHz) | 813 clocks (19 pairs, one `.bounded` POP) | device CLK 12.5 kHz at 45.45 MHz (13.75 kHz at 50 MHz), both directions; two bytes, an inhibit mid-frame, a command and its ack, a parity error, `ps2_device` to `ps2_host` on two threads (RTL and model); eight bit patterns, an inhibit at the stop bit, a reset, a host that holds DATA or cuts its own transfer, a request to send while a byte waits (model) |
| `sport_sensor.loom` | SPORT = BIDIR0 (the S.Port wire; push-pull while answering, released by `OEP` otherwise; the wire idles low) | 119: 0x000-0x076 | half a bit from the host (394 + 146/256 at 45.45 MHz); proved down to 80 clocks | 16 clocks at the 80-clock floor (8 pairs); no `.bounded` | 57600 baud at 45.45 MHz (RTL and model); polls for other IDs, bad check bits, an ID byte not after 0x7E, a value update, pollers +-2 % (model) |
| `sport_poller.loom` | SPORT = BIDIR1 (the S.Port wire; push-pull while polling) | 159: code 0x080-0x11E (spills into thread 2's quarter), 11 data words at 0x130-0x13F not in the image (with `sport_sensor`: 278 words; threads 2 and 3 must not be started) | an eighth of a bit from the host (98 + 164/256 at 45.45 MHz); proved down to 48 clocks | 16 clocks at the 48-clock floor (18 pairs); no `.bounded` | 57600 baud at 45.45 MHz: a good answer and a timeout, the interval (RTL and model); bad checksum, broken answer, sensors +-2 %, the mask scan with wrap, an interval shorter than the answer (model); with `sport_sensor` on two threads through a wire (RTL and model) |
| `cctalk_host.loom` | TX = OUT0 (to the base of an NPN transistor whose collector is on the ccTalk line: 1 pulls the line low), RX = IN0 (the line, through a divider or a 5 V tolerant buffer) | 160: 0x000-0x09F (32 words into thread 1's quarter), a 29-word frame buffer at 0x0E3-0x0FF (with `cctalk_device`: 375 words; threads 1 and 3 must not be started) | half a bit, set by the program (2367 + 48/256 at 45.45 MHz: 9600.0 baud); proved down to 100 clocks | 76 clocks at the 100-clock floor (8 pairs); no `.bounded` | 9600 baud at 45.45 MHz: a simple poll, buffered credit, the equipment category, a bad reply (model); a scaled build with a 300-clock bit and time-outs scaled with it: a poll, a time-out, a collision, a device +-2 % (RTL and model); with `cctalk_device` on two threads (RTL and model, scaled build) |
| `cctalk_device.loom` | TX = OUT1, RX = IN1 (as `cctalk_host`'s, beside it) | 157: 0x100-0x19C (thread 2; 29 words into thread 3's quarter), a 29-word frame buffer at 0x1E3-0x1FF | as `cctalk_host` | 24 clocks at the 100-clock floor (11 pairs); no `.bounded` | as `cctalk_host`: a simple poll answered on its own, a command with data both ways through the host, a bad checksum and another address ignored (RTL and model, scaled build); a message cut by a 50 ms gap, a host +-2 %, a glitch (model) |
| `sio_device.loom` | DATA OUT = IN0, COMMAND = IN1 (from the computer), DATA IN = BIDIR0 (push-pull from the ACK to the end of the command, released by `OEP` otherwise; the bus pull-up holds it high); the bus is 5 V TTL, so a board needs level shifting | 182: code 0x000-0x0B5 (into thread 1's quarter), the command frame at 0x0D8-0x0DB and a 32-word write buffer at 0x0E0-0x0FF (thread 1 must not be started) | half a bit from the host (1193 + 169/256 at 45.45 MHz: 19,040 baud); proved down to 100 clocks | 12 clocks at the 100-clock floor (33 pairs, one `.bounded` POP) | 19,040 baud at 45.45 MHz: Status answered to a model computer (RTL and model); a sector read and write, a bad write frame NAKed, other IDs and bad checksums ignored, an unknown command NAKed, a computer +-2 % (model); with `sio_computer` on two threads (RTL and model) |
| `sio_computer.loom` | DATA OUT = OUT2, COMMAND = OUT3 (push-pull, idle high), DATA IN = IN2 | 173: code 0x100-0x1AC (into thread 3's quarter), the completion time-out at 0x1DF and a 32-word read buffer at 0x1E0-0x1FF (with `sio_device`, the two spread over all four quarters; threads 1 and 3 must not be started) | as `sio_device` | 40 clocks at the 100-clock floor (18 pairs, one `.bounded` POP) | 19,040 baud at 45.45 MHz: Status and a time-out, a sector read and a bad data frame, a sector write, a NAK, a device +-2 % (model); with `sio_device` on two threads through the board wires (RTL and model) |
| `amiga_kbd.loom` | KCLK = BIDIR0, KDAT = BIDIR1 (both open drain, `OD_MASK` bits 0 and 1 by read-modify-write; board pull-ups) | 73: thread 1, 0x080-0x0C8 | 909 clocks (set by the program: 20.0 us at 45.45 MHz, one third of a bit) | 893 clocks (4 pairs) | 16.7 kbit/s at 45.45 MHz: power-up sync, 0xFD 0xFE, "B" down and up with every phase measured (RTL and model); eight bit patterns, a 1 us handshake, a 500 us handshake, a lost bit, the 143 ms timeout, the resync, 0xF9 and the byte again (model); with `amiga_host` on two threads through the board wires (RTL and model) |
| `amiga_host.loom` | KCLK = BIDIR2 (input), KDAT = BIDIR3 (open drain, `OD_MASK` bit 3 by read-modify-write; board pull-ups) | 27: thread 0, 0x000-0x01A | 909 clocks (the handshake's unit: 6 ticks, 100 to 120 us) | no pairs (it follows KCLK) | "B" down, up and 0xFD from a model keyboard, every handshake 100 to 120 us (RTL and model); sixteen bit patterns, a lost bit and the keyboard's resync (model); with `amiga_kbd` on two threads (RTL and model) |
| `mbus_master.loom` | TX = OUT0 (to the TX input of an M-Bus master's level converter; 1 = mark), RX = IN0 (from its RX output) | 162: 0x000-0x0A1 (34 words into thread 1's quarter), a 33-word answer buffer at 0x0DF-0x0FF (with `mbus_meter`: 366 words; threads 1 and 3 must not be started) | half a bit, set by the program (9468 + 192/256 at 45.45 MHz: 2400.0 baud); proved down to 100 clocks | 97 clocks at the 100-clock floor (7 pairs); no `.bounded` | 2400 baud at 45.45 MHz: SND_NKE and the ACK, the time-out (model); a scaled build with a 300-clock bit and a 90-bit time-out: the time-out (RTL and model); SND_NKE and the ACK, REQ_UD2 and a 27-byte RSP_UD, a bad parity, check sum or address, a late answer, a meter +-2 % (model); with `mbus_meter` on two threads (RTL and model, scaled build) |
| `mbus_meter.loom` | TX = OUT1 (to the TX input of an M-Bus slave transceiver such as the TSS721A), RX = IN1 (from its RX output) | 146: 0x100-0x191 (thread 2; 18 words into thread 3's quarter), n and the record (25 words) at 0x1E7-0x1FF | as `mbus_master` | 36 clocks at the 100-clock floor (12 pairs); no `.bounded` | 2400 baud: SND_NKE answered with 0xE5 inside the answer window, REQ_UD2 with a 27-byte RSP_UD (model); scaled build: SND_NKE (RTL and model); REQ_UD2, a bad check sum, a bad parity bit, another address and broadcast ignored, FCB set, the test address 254, a long frame let pass, a master +-2 % (model) |
| `profibus_master.loom` | TX = OUT0 (to the D input of an RS-485 transceiver), DE = OUT2 (to its DE, high while sending), RX = IN0 (from its R output; 1 = idle) | 220: 0x000-0x0DB (92 words into thread 1's quarter), the request (17 words) at 0x0DE-0x0EE and the answer (17 words) at 0x0EF-0x0FF (with `profibus_slave`: 502 words; threads 1 and 3 must not be started) | a quarter bit, set by the program (22 + 186/256 at 45.45 MHz: 500 kbit/s); proved down to 22 clocks | 6 clocks at the 22-clock floor (13 pairs); no `.bounded`; every staged edge exact | 500 kbit/s at 45.45 MHz, every scenario: the slot-time time-out (RTL and model); FDL Status and Data_Exchange (SD1 and SD2 answers), SC, a bad parity bit, FCS or source address, a late answer, a too-long answer, the sync time behind another station's token frames, a slave at +-0.3 % and +-2 % (model); with `profibus_slave` on two threads, FDL Status then Data_Exchange with SD2 both ways (RTL and model); 1.5 Mbit/s refused by the deadline checker |
| `profibus_slave.loom` | TX = OUT1, DE = OUT3, RX = IN1 (the same transceiver connections) | 234: code 0x100-0x1D7 (216 words, thread 2; 88 words into thread 3's quarter), the telegram buffer (13 words) at 0x1E0-0x1EC and three answer templates (18 words, loaded with the image) at 0x1ED-0x1FF | as `profibus_master` | 6 clocks at the 22-clock floor (14 pairs); 3 `.bounded` (each guarded by a `WAITB ..., T` that completed by its condition) | 500 kbit/s: FDL Status answered with SD1 inside the station delay window, every edge on its grid (RTL and model); Data_Exchange with SD2 both ways, SC with no inputs (SD2 and SD1 requests), nine bad or foreign telegrams ignored (FCS, parity, another address, broadcast, a SAP either way, a token frame, an unknown FC, too many outputs), the sync time honoured, a master at +-0.3 % and +-2 % (model); 1.5 Mbit/s refused by the deadline checker |
| `loconet_node.loom` | TX = OUT0 (into the open-collector line driver; 1 = released; the host sets it high before the driver is enabled), RX = IN0 (the line, from its receiver, so every bit sent comes back) | 253: 0x000-0x0FC (238 code words and a 15-word message buffer; thread 0's quarter and 125 words of thread 1's, so thread 1 must not be started) | half a bit, from the host (1363 + 128/256 at 45.45 MHz: 60 us bits); proved down to 320 clocks | 8 clocks at the 320-clock floor (19 pairs, 5 `.bounded`: two INQ pops and three OUTQ pushes, each after a `WAITB`) | 60 us bits at 45.45 MHz: OPC_GPON and OPC_LOCO_SPD sent, reception from a sender 1.5 % fast and 1.5 % slow (model); a scaled build with a 640-clock bit: two messages sent with every edge and access wait timed, good and bad messages received, a collision forced on one bit with the break and the resend timed (RTL and model); 25 jammed attempts and the give-up, the wait for another node's 16-byte message, a refused count of 17 (model) |
| `xt_kbd.loom` | CLK = BIDIR0, DATA = BIDIR1 (both open drain, `OD_MASK` bits 0 and 1 by read-modify-write; board pull-ups) | 52: thread 1, 0x080-0x0B3 (with `xt_host`: 103 words, each in its own quarter) | 909 clocks (set by the program: 20.0 us at 45.45 MHz, one fifth of a bit) | 893 clocks (4 pairs); 1 `.bounded` (the `POP` after `WAITB INQ_NE`) | 10 kbit/s at 45.45 MHz: "A" make and break (0x1E, 0x9E) with every edge measured (RTL and model); eight bit patterns, a 2 ms busy hold, a 1 ms CLK pull ignored, the 20 ms reset and 0xAA (model); with `xt_host` on two threads through the board wires (RTL and model) |
| `xt_host.loom` | CLK = BIDIR2, DATA = BIDIR3 (both open drain, `OD_MASK` bits 2 and 3 by read-modify-write; board pull-ups) | 51: thread 0, 0x000-0x032 | 909 clocks (the frame time-out and the reset hold) | no pairs (it follows CLK); 2 `.bounded` (the `POP` after `WAITB INQ_NE`, the `PUSH` after `WAITB OUTQ_NF`) | "A" make and break from an IBM-form model keyboard (RTL and model); one start bit (a clone), keyboards at -10 % and +10 % timing, DATA held while `OUTQ` is full, the 20 ms reset command and 0xAA (model); with `xt_kbd` on two threads (RTL and model) |
| `mm_central.loom` | MM = OUT0 (the logic input of a booster; high = the positive phase) | 53: thread 0, 0x000-0x034 (with `mm_decoder`: 149 words, each in its own quarter) | 2 us, from the host (90 + 230/256 at 45.45 MHz); proved down to 8 clocks | 20 clocks at the 8-clock floor (24 pairs); no `.bounded` (each `POP` is followed by a `SETD`) | 45.45 MHz at the real rate (model): an MM1 and an MM2 packet, each sent twice, every high part 26 or 182 us and every bit 208 us to one clock; a scaled build (16-clock tick, the line 5.68 times faster than a track): one packet twice with every pulse, the gap and the pause checked (RTL and model); an empty INQ holds the line low (model) |
| `mm_decoder.loom` | RX = IN0 (the track signal through an optocoupler or comparator; high = the positive phase) | 96: thread 1, 0x080-0x0DF | none: no `WAITD`; 2 us ticks as the central's, `.tick 8` | no deadline pairs; at most 22 slots of work between a fall and the next edge wait; 1 `.bounded` (the `PUSH` after `WAITB OUTQ_NF`) | 45.45 MHz at the real rate: a central 5 % fast and 5 % slow, MM1 and MM2 (model); the scaled build: a single copy, a pair and a pair for another address (RTL and model), the central and the decoder on two threads (RTL and model); bad high parts, a missing gap, mismatched copies, a full OUTQ, MM2 and another address on two threads (model) |
| `pjon_node.loom` | TX = OUT0 (1 = drive the line high, 0 = let the pull-down have it; the bench ORs the nodes' TX pins onto the line), RX = IN0 (the line) | 295: 0x000-0x126 from thread 0's reset vector (code, a 12-word packet buffer and a 2-word header store; thread 1's quarter and part of thread 2's, so threads 1 and 2 must not be started: one node per chip) | a quarter data bit, from the host (500 clocks at 45.45 MHz: 11.0 us, PJDL mode 1); proved down to 128 clocks | 16 clocks at the 128-clock floor (21 pairs); 3 `.bounded` (`PUSH` and `POP`) | mode 1 at 45.45 MHz with the real 11.0 us tick: a packet sent without acknowledgement, every line run inside the -5/+17 us window (model); a 128-clock tick (mode 1 scaled 3.9 times faster): a packet sent and its acknowledgement read, a packet received with both CRCs checked and the acknowledgement sent (RTL and model); no acknowledgement reported, another id ignored then a broadcast taken, a bad end CRC, the wait while another node sends (model) |
| `hart_master.loom` | TX = OUT0 (the FSK square wave; an external filter makes it the loop's sine), RXD = IN1 (the answer from an external Bell 202 demodulator; 1 = mark, idles high) | 135: thread 0 74 words at 0x000-0x049, thread 1 61 words at 0x080-0x0BC; threads 2 and 3 free | 66 ticks a bit, from the host (573 + 221/256 at 45.45 MHz, 0.5 ppm slow); thread 0 proved down to 190 clocks, thread 1 to 24 | thread 0: 6 clocks at the 190-clock floor (2 pairs), 1 `.bounded` (the `POP` after `WAITB INQ_NE`); thread 1: worst slack 768 clocks (3 pairs) | 45.45 MHz: command 0 with five preamble characters, a long frame with data, a full exchange on both threads (model); a 15.05 MHz board (tick 190) and a scaled build with one preamble character: command 0 decoded from the tone with every timing check (RTL and model); a 1.90 MHz board (tick 24), thread 1 alone: an answer with a bad check byte flagged (RTL and model); a good answer and one with a parity error (model) |
| `j1850_pwm.loom` | BUS+ = OUT0, BUS- = OUT1 in thread 0, OUT2 and OUT3 in thread 2 (a PWM transceiver's two driver inputs, written by one `OUT`, so BUS- is always BUS+'s complement), RX = IN0 (its receive output, 1 while the bus is active; shared by both nodes) | 274: code 0x000-0x0FB and 0x101-0x115 (thread 0's section, over thread 1's quarter into thread 2's), thread 2's reset vector at 0x100 (one copy of the code serves threads 0 and 2), node data at 0x180 and 0x1C0; threads 1 and 3 must not be started | 0.5 us, from the host (22 + 186/256 at 45.45 MHz); proved down to 22 clocks | 72 clocks (29 pairs); 1 `.bounded` (the `POP` after `WAITB INQ_NE`) | 45.45 MHz at the real 41.6 kbit/s: a request sent with its IFR acknowledge, a good and a bad-CRC response received, two Loom nodes on threads 0 and 2 arbitrating (RTL and model); pulses at both ends of the receive windows, frames the IFR must ignore, a pulse too long for a bit, arbitration lost to a model node (model); the request at 50 MHz (model) |
| `opentherm_master.loom` | TX = OUT0 (to an OpenTherm interface's transmit input; 1 = active), RX = IN0 (from its receive output) | 139: 0x000-0x08A (11 words into thread 1's quarter, so thread 1 must not run) | 62.5 us, from the host (2840 + 160/256 at 45.45 MHz, exact); proved down to 24 clocks | 156 clocks (5 pairs); no `.bounded` | 45.45 MHz at the real 1000 bit/s: one exchange, every half-bit within 0.2 us of 500 us (model); a scaled bit time, TICK 24 (a 192-clock half-bit): a request answered by a model boiler, and the master and slave together on threads 0 and 2 (RTL and model); parity and Manchester errors in the answer, the 800 ms time-out and the gap after it (model) |
| `opentherm_slave.loom` | TX = OUT0, RX = IN0 (on thread 0; OUT1 and IN1 on thread 2 beside the master) | 141: from 0x000, or from 0x100 beside the master (13 words into the next quarter, so threads 1 and 3 stop) | as the master's | 156 clocks (5 pairs); 3 `.bounded` (the `POP`s after `WAITB INQ_NE`) | TICK 24: a request answered from the host and one with odd parity rejected, and the pair together (RTL and model); coding errors in a request, a host that misses its 750 ms (model) |
| `tilink_node.loom` | TIP (red) = BIDIR0, RING (white) = BIDIR1 (open drain, `OD_MASK`; board pull-ups; adjacent, so one `IN` reads both) | 212: 120 at 0x000-0x077 (thread 0's quarter), 92 at 0x100-0x15B (thread 2's quarter, so thread 2 must not be started); a second copy runs in thread 1 with its spill at 0x180 | from the host (45 clocks in the tests; 45450, 1 ms, for real time-outs) | no deadline pairs (self-timed; its one `WAITD` is a `WAITD 0` on a `TD` written by `CSRW`, the guard); no `.bounded` | 45.45 MHz, the real link (a self-timed link has no rate to scale; only the time-outs are short): bytes both ways with a model calculator, a partner that stops answering, two Loom threads exchanging a good and a bad DATA packet (RTL and model); a slow partner, packets with a model TI-83+, a partner that stops sending, the abort, the time-out on a 1 ms tick (model) |
| `asi_master.loom` | TX = OUT0 (to an AS-i master modem's logic-side transmit input; active high, so a chip in reset leaves the line idle), RX = IN0 (its receive output) | 101: thread 0, 0x000-0x064 (with `asi_slave`: 196 words, each in its own quarter) | 1.5 us, a quarter bit, from the host (68 + 45/256 at 45.45 MHz); proved down to 68 clocks | 124 clocks (8 pairs); no `.bounded` | 45.45 MHz at the real 166.7 kbit/s: a good exchange with the next request queued, a parity error, no answer, and with `asi_slave` on thread 2 (RTL and model); Manchester and length errors, the answer window at 10 and 11 bit times (model) |
| `asi_slave.loom` | TX = OUT0, RX = IN0 (OUT1, IN1 on thread 2 beside the master) | 95: from 0x000, or from 0x100 on thread 2 beside the master | as the master's | 124 clocks (9 pairs); 2 `.bounded` (the `POP` after `WAITB INQ_NE`, the `PUSH` after `WAITB OUTQ_NF`) | 45.45 MHz at the real rate: an answer, a parity error, a Manchester error, another address, a write parameter, new input bits, and beside the master (RTL and model); a long request and a bad end bit (model) |
| `psx_pad.loom` | DAT = BIDIR0, /ACK = BIDIR1 (both open drain, `OD_MASK` bits 0 and 1 by read-modify-write; the console side pulls up); ATT = IN2, CLK = IN3, CMD = IN4 | 115: thread 1, 0x080-0x0F2 (with `psx_host`: 208 words, each in its own quarter) | 45 + 115/256 clocks (set by the program: 1.000 us at 45.45 MHz); no deadline pair (every wait is on the console, in one-tick pieces) | no pair; no `.bounded` | 250 kHz at 45.45 MHz, the real rate: a digital read with every edge measured, a memory card's address ignored, new buttons between frames (RTL and model); analog mode with `psx_host` on two threads (RTL and model); 667 kHz, a console that does not wait for the /ACK release, the 43h command, a frame cut short (model) |
| `psx_host.loom` | ATT = OUT0, CLK = OUT1, CMD = OUT2 (push-pull); DAT = IN0, /ACK = IN1 | 93: thread 0, 0x000-0x05C | 22 + 186/256 clocks (set by the program: 0.500 us at 45.45 MHz); `.tick` 22 proved | 6 clocks (13 pairs); no `.bounded` (each `PUSH` is followed by a `SETD`) | 250 kHz at 45.45 MHz: a digital read from a model pad with every edge measured, no pad (the 100 us time-out) (RTL and model); with `psx_pad` on two threads, analog and digital (RTL and model); 500 kHz and 7.9 kHz, a pad that stops acknowledging (model) |
| `pulse_dial_tx.loom` | BRK = OUT0 (1 opens the telephone loop through a relay or transistor; 0 leaves it made) | 61: 0x000-0x03C, thread 0's quarter | 1 ms, from the host (45450 at 45.45 MHz, exact); proved down to 80 clocks | 12 clocks (20 pairs); 2 `.bounded` (the `POP` after `WAITB INQ_NE`, the `PUSH` after `WAITB OUTQ_NF`); no late staged edge | 45.45 MHz at 1 ms a tick: one break of exactly 60.000 ms (model); a scaled tick of 80 clocks: 3 1 dialed into the receiver on thread 1 (RTL and model), 9 0 at 8, 10 and 12 pulses a second (model) |
| `pulse_dial_rx.loom` | LOOP = IN0 (from a loop-current detector; 1 = current flows) | 57: 0x000-0x038 (0x080-0x0B8 on thread 1 beside the sender) | 1 ms, as the sender's; proved down to 80 clocks | 4 clocks (5 pairs); 1 `.bounded` (the `PUSH` after `WAITB OUTQ_NF`) | tick 80: a bouncing dial at 12 pulses a second, 66/33, and breaks out of the window (RTL and model); 8, 10 and 12 pulses a second at 60/40 and 66/33, on-hook and a full OUTQ (model) |
| `eth_tx.loom` | TD+ = OUT0, TD- = OUT1 (through the Ethernet serializer while a frame is on the line) | 125, and the frame buffer 0x080-0x1FF (runs alone) | 1 clock (set by the program); a 40 MHz board clock | 112 clocks (10 pairs, 3 `.bounded`) | 10 Mbit/s; frames of 60, 64, 128 and 301 bytes (RTL) and 768 (model); link pulses at P = 10 (RTL) and 16 ms (model); an underrun |
| `eth_rx.loom` | RXD = IN0, RXC = IN1, RXD delayed on IN2, IN3, IN4 (`ui[7]`) (into the Ethernet receiver) | 59, and the frame buffer 0x080-0x1FF (runs alone) | none: it waits on the receiver's FIFO | no deadline pairs (2 `.bounded` PUSHes) | 10 Mbit/s at 40 MHz; frames of 64 to 768 bytes at +-13.5 ns of jitter, a sender 100 ppm fast, an 800-byte frame truncated (RTL) |
| `eth_echo.loom` | as `eth_rx` and `eth_tx` together | 233: 105 at 0x000 (thread 0), 128 at 0x080 (thread 1); buffer 0x100-0x1FF | thread 1: 1 clock | 104 clocks (thread 1, 10 pairs; 5 `.bounded` in all) | 10 Mbit/s at 40 MHz; frames of 64 to 512 bytes echoed (RTL) |

Every program assembles with `--strict` and no diagnostic at all: each
deadline pair is proved, apart from the intervals declared `.bounded`, and
none is unbounded (the M2 five in `tools/tests/test_fw_build.py`, every
later program in its own test module). Across all programs there are 148
`.bounded` declarations in 90 programs at ca7e188 (`python -m tools.counts`
measures them); each one states its argument in the program, and the
table above gives each program's. Of the programs written with the
hardware, each fits in thread 0's quarter of the 512-word memory of D-020,
except three of the M3 programs: `i2c_slave_eeprom`'s data fills thread 3's quarter;
`can_loopback`'s thread 1 (140 words from 0x080) runs 12 words into thread
2's quarter, which no thread of that program runs from; and
`usb_ls_device` needs the whole memory for itself (a thread-0-only
program: the other three threads must not be started with it loaded).
`manchester_loopback`'s two threads each stay in their own quarter (60
words from 0x000, 113 from 0x080), and so do the two NEC infrared
programs run together (71 words from 0x000, 112 from 0x080).

`ws2812` gets there with two `.bounded` declarations
(`tools/loomasm/README.md` sections 4 and 7). Its byte fetch needs a `POP`
between two deadlines; `POP` has no static bound for the checker, and the
usual cure, a re-anchoring `SETD`, would destroy the very deadline the next
edge is latched on. Each `POP` is guarded by a `WAITB INQ_NE, T` one slot
earlier, so it cannot stall, and the declaration states that argument in the
source. **A declaration is believed, not verified**, so those two intervals
are only as sound as the argument in the program header: 10 slots against a
44-clock budget and 9 against 40, which is where the 4-clock worst slack in
the table comes from. `docs/spec-questions/firmware-m3.md` item 1 has the
history.

`uart_tx_fifo` has the third declaration since its T-1 fix: the `POP` of a
word queued behind the stop bit, guarded by a `WAITB INQ_NE, T` two slots
earlier (a `BT` between them leaves for the idle path when nothing is
queued), on an interval of 5 slots against the 24-clock budget of its
proved `.tick`. `ir_nec_tx` has the fourth and fifth, the ws2812 idiom
again: the two `POP`s of the next frame or repeat word, each guarded by a
`WAITB INQ_NE, T` right after a deadline, on an interval of 25 slots
against 8 ticks of at least 16 clocks.
`dmx_controller` has the sixth, the same idiom: the `POP` of the next
slot, guarded by a `WAITB INQ_NE, T` just before it. `dmx_fixture` has
the seventh to ninth, the receive side of it: three `PUSH`es, each
guarded by a `WAITB OUTQ_NF, T` just before it (only the host takes words
out of OUTQ, so the space cannot go).
`dshot_tx` has the tenth and `dshot_bidir` the eleventh and twelfth,
the same two idioms: a `POP` of the next frame word and a `PUSH` of the
telemetry result, each guarded by a `WAITB` just before it that completed
with T = 0, and only this thread pops INQ or pushes OUTQ.

The two Wiegand programs run together, reader on thread 0 (0x000, 107 words) and panel on
thread 1 (0x080, 109 words), each in its own quarter.

`wiegand_reader` and `wiegand_panel` keep the M2 convention for the rate:
the host sets each one's tick. The reader's width and interval are whole
ticks, so its tick is the resolution; the panel's tick scales its glitch
threshold (2 ticks), its stuck-line limit (255 ticks) and its inter-frame
timeout (5000 ticks by default, or a word the host pushes before RUN).

`dshot_tx` fits thread 0's quarter (0x000..0x040). `dshot_bidir` does not:
thread 1 must not be started with its image (the listing says so). So
`dshot_tx` leaves threads 1 to 3 free and `dshot_bidir` threads 2 and 3,
for other programs moved to those quarters.

**The tick is the host's** (the M2 convention): TICK = f_clk / (20 x bit
rate). At 50 MHz no DShot rate is a whole number of clocks a bit (83.33 at
DShot600), so the fractional tick does the work: 4 + 43/256 clocks
(4.16797, the bit 83.36 clocks, 599.8 kbit/s, -0.03 %). Ticks fall on clock
edges, so measured on the pin a 0's high is 29 or 30 clocks (ideal 29.17),
a 1's 58 or 59 (58.35), the period 83 or 84 (83.36), and every edge is
within one clock of the ideal tick grid with exactly 7, 14 and 20 ticks
between them. On a 48 MHz board the tick is a whole 4 clocks and every
pulse is exactly 28 or 56 clocks and every period exactly 80.

```
python -m tools.loomasm firmware/uart_rx.loom --strict --listing
python -m tools.loomhost --model firmware/uart_tx_fifo.loom --uart-rx OUT0:32 \
    load "csr 0 TICK_INT 32" "run 0" "push 0 'Hello'" "idle 3000"
```

```python
from tools.loomhost import Loom, PicoTransport
loom = Loom(PicoTransport("COM7"))
loom.load("firmware/uart_rx.loom")                  # assembled on the fly
loom.write_csr(0, "TICK_INT", 54); loom.write_csr(0, "TICK_FRAC", 64)
loom.run(0)
words = loom.pop(0, 4)                              # four received frames
```

## Four at once

`tools/tests/test_fw_four_at_once.py` runs four of these programs side by
side, one per thread, each in its own quarter of the memory and on its own
pins: `uart_tx_fifo` on thread 0 (TX = OUT0), `spi_master` on thread 1 (MOSI
= OUT1, SCK = OUT2, CS_n = OUT3, MISO = IN0, its `OUTGRP` moved with its
pins), `i2c_master` on thread 2 (BIDIR0, BIDIR1) and `ws2812` on thread 3
(DOUT = OUT4). Nothing else in the sources changes: the test rewrites the
`.thread` and `.pins` lines and assembles each for the 512-word memory. With
the same host transactions before RUN, every pin edge of each protocol is on
the same clock with all four running as when it runs alone, which is the
claim the barrel pipeline makes (SEMANTICS 2, ISO-1).

## Four at once, from protocols Loom was not designed for

`tools/tests/test_fw_four_at_once.py` runs UART, SPI, I2C and WS2812 side
by side: four protocols Loom was designed for.
`tools/tests/test_fw_four_at_once_d035.py` is the same demo built only
from programs written after the hardware was complete (D-032), for
protocols Loom was not designed for (D-035). All four threads
run shipped D-035 programs, unchanged, on one 50 MHz board:

| thread | program | words, base | pins | tick (50 MHz) | judged by |
|---|---|---|---|---|---|
| 0 | `dmx_fixture` (receiver) | 127 at 0x000, plus its 2-word window at 0x0FE | RX = IN0 | 25 (8 a bit) | `dmx.DmxTx` feeds it; window and S1/S2 words as the header gives them |
| 1 | `dshot_tx` | 65 at 0x080 | DOUT = OUT0 | 4 + 43/256 (DShot600) | `dshot.DshotRx`: every pulse and frame start on the tick grid |
| 2 | `ir_nec_tx` | 71 at 0x100 | LED = OUT1 (moved) | 438 + 153/256 (38 kHz), 16 on the RTL | `ir_nec.CarrierAnalysis`: carrier, duty, envelope, decoded frame |
| 3 | `wiegand_reader` | 107 at 0x180 | D0 = BIDIR0, D1 = BIDIR1 (pull-ups) | 250 (5 us) | `wiegand.WiegandPanel`: SIA AC-01 windows, every pulse to the clock |

370 of the 512 words are code. The fixture's two window words sit at the
top of thread 1's quarter, which `dshot_tx` (last word 0x0C0) leaves free.
Four protocols, four different pieces of borrowed hardware, one receiver.

**How the programs are placed.** Each is the file in `firmware/` with only
its `.thread 0` line changed in memory (the assembler has no thread
option; the original demo does the same) and, for the NEC transmitter,
its LED moved by the assembler's pin override (`pins={"LED": "OUT1"}`,
`--pin LED=OUT1` on the command line). No wrapper source and no edit to a
shipped program. Each assembles with `--strict` and no diagnostic, every
deadline pair proved at its `.tick`: the fixture's 4 at 25 clocks
(worst slack 71), `dshot_tx`'s 15 at 4 (slack 8), `ir_nec_tx`'s 19 at 16
(slack 8), `wiegand_reader`'s 37 at 100 (slack 4). Every tick the board
uses is at or above the program's `.tick`.

**What runs.** The host loads one image, queues each thread's commands
(the fixture's window, slots 1 and 2; a DShot600 repeat stream of throttle
1046 every 40 bits, the telemetry bit on the first frame only; one NEC
frame, address 0x5A, command 0xC3; for the Wiegand reader WIDTH 8 and
PERIOD 40, 40 us pulses 200 us apart, SIA's shortest interval, and an
8-bit frame 0xA5), writes the four ticks and `IRQ_EN`, and starts the
threads with one `RUN` write. A model DMX controller then sends a
three-slot packet 400 us later, and an empty one whose break ends it.
Each device is checked by the checks its own module uses (imported from
`test_fw_dmx`, `test_fw_dshot`, `test_fw_ir_nec`, `test_fw_wiegand`, not
rewritten), and the four transfers overlap in time.

**The claim.** Every run makes the same host transactions; only the RUN
mask differs. So each program's pin edges with all four running must fall
on exactly the clocks they fall on when its thread runs alone (SEMANTICS 2:
each thread owns its slot whatever the others do). The test measures it,
for each program over its own run: 288 DShot edges, 2,136 NEC edges, 16
Wiegand edges, each identical clock for clock. The receiver drives no pin,
so its timing is taken on HOST_IRQ (`uo_out[6]`, SEMANTICS 6.8) with
`IRQ_EN` = OUTQ_NOT_EMPTY[0] alone: the pad rises on the clock the fixture
pushes its first window slot, 13,565 clocks after the packet's break, the
same clock alone and together. That clock follows from where the fixture
found the break and sampled the slot's bits, so it is the receiver's input
timing seen on a pin.

**Pin timings measured** (model; the RTL body checks the same windows):
DShot600 highs 29 or 30 clocks for a 0 bit and 58 or 59 for a 1 (7 and
14 ticks of 4.168 clocks), bit periods 83 or 84, frame starts 3,334 or
3,335 clocks apart (40 bits of 83.36): every edge within one clock of its
ideal tick, as `test_fw_dshot` requires at 50 MHz. Wiegand pulses exactly
2,000 clocks (40 us) and falls exactly 10,000 apart (200 us), inside SIA
AC-01's 20 to 100 us and 200 us to 20 ms. NEC: the carrier within 1 % of
38 kHz with a 1/3 duty and every burst and space within 0.5 % of
nominal. DMX: the fixture's words are the three-slot packet's slots 1 and
2, then S1 (start code 0, no flags) and S2 (3 slots, no framing errors).

**The one compromise: NEC on the RTL.** A NEC frame is 67.5 ms, 3.4 M
clocks at 50 MHz, about nine minutes of Icarus for each of the two runs
that need it. So the RTL body (`test_four_d035_programs_at_once_land_on_
the_same_clocks_as_alone`) runs `ir_nec_tx` at TICK 16, the tick its own
module's RTL bodies use (the 1.824 MHz board of `test_fw_ir_nec.py`): the
same program and the same waveform counted in clocks, so on this 50 MHz
board the NEC frame goes 27.4 times fast, and the NEC model judges it as
on a 1.824 MHz clock (carrier highs exactly 16 clocks, periods 48). The
other three run at their real 50 MHz rates there. The model-only body
`test_four_d035_at_50mhz_ticks` puts NEC at its real tick (438 + 153/256),
so every tick on the board is a README row's, and judges NEC as
`test_tx_carrier_at_50mhz` does, over the leader, its space and four bits
(highs 438 or 439 clocks, periods 1315 or 1316, 37,999.9 Hz).

**Shorter than a deployment would be, for simulation time:** the Wiegand
frame is 8 bits, not a 26-bit card (5.4 ms at 200 us intervals); the DMX
packet has three slots, not 512. Both programs' modules cover the long
cases.

**RTL cost:** 754 k clocks in all (15.08 ms simulated, about two minutes
of Icarus): 450 k of run time over the five runs (together 130 k, then
each alone for its own span: DMX 60 k, DShot 30 k, NEC 130 k, Wiegand
100 k), the rest five image loads through the host port. The loads skip
the read-back (`verify=False`), which would cost as much again; a bad
word would fail the device checks anyway.

**PHY-GL-SDF candidate:** this scenario itself,
`test_four_d035_programs_at_once_land_on_the_same_clocks_as_alone`, if the
gate-level budget allows its five runs; otherwise its together run alone,
which still checks all four devices on one netlist with all four threads
live.

**A bench gap found on the way** (not a chip divergence): the golden
model's `Bench` does not put HOST_IRQ on `lines.uo` (it carries
`PIN_OUT[13:8]` only), where `RtlBench` carries all eight `uo_out` bits;
and `IRQ_EN` written through `ModelTransport` lives in the transport's
shim, so `Machine.host_irq` stays 0. The test takes the model's level from
`loom.transport.irq()`, which gives the level the pad takes at the coming
edge, and logs it one cycle later. Neither tool was changed.

**Timeline:** started 2026-11-02 23:23; the four assembled clean
together 23:29; green on the model 23:36; green on the RTL 23:54; the
tools suite and the quick checks done 2026-11-03 00:41.

## uart_tx_fifo.loom: UART transmitter fed from INQ

- **Host command** (push to thread 0): one word per byte; bits 7:0 are sent,
  LSB first, 8N1; bits 15:8 are ignored.
- **Results**: none.
- **Rate**: one tick is one bit, `TICK_INT` = clocks per bit.
- Every edge is the first instruction after the `WAITD` that times it, so all
  edges sit one slot after their deadlines: exact when the bit is a multiple
  of 4 clocks, within one slot otherwise (tested at 115200 baud). After each
  stop bit a `WAITB INQ_NE, T` (its deadline has passed, so it returns at
  once) tells a queued word from none: a queued word goes out back to back,
  timed from the stop bit, with one stop bit; otherwise `POP` blocks and
  `SETD 1` puts the start bit on the second tick boundary after the word
  arrives, a whole bit whatever point of a tick it arrived at. The first
  version used `SETD 0` after the `POP` in both cases and started 10 in 64
  words after an idle gap a slot late and 4 clocks short (tools finding T-1);
  `test_fw_uart.py` sweeps the arrival over every point of the tick.

## uart_rx.loom: UART receiver into OUTQ

- **Host command**: none.
- **Result** (pop thread 0): one word per frame. Bits 7:0 the byte; bit 8 a
  framing error (low stop bit; the byte is still delivered); bit 9 an overrun
  (OUTQ was full, so at least one earlier frame was dropped).
- **Rate**: 8 ticks per bit, `TICK_INT` = clocks per bit / 8. The program
  reads `TICK_INT` once at start to pick its first-sample offset.
- `WAITP` finds the start bit and `SETD 0` re-anchors the schedule on it;
  each bit is sampled near its middle by the `JP` right after its `WAITD`
  (measured: exactly mid-bit at 64 clocks per bit, 17 to 22 clocks early of
  434 at 115200 baud). A start bit high again at its middle is ignored as a
  glitch; after a framing error the receiver waits for the line to go high,
  so a break is one error. Back-to-back frames: the start-bit wait is reached
  16 clocks after the stop-bit sample. Tolerance: +-3 % back to back at
  115200 baud; at 64 clocks per bit, -2 % .. +4 % back to back, +-3 % with an
  idle bit between frames.

## UART rates at 50 MHz

`uart_tx_fifo` takes one tick per bit and `uart_rx` eight, so the tick is
50 MHz / baud and 50 MHz / (8 x baud) clocks. `tools.loomhost.rates.tick`
gives the nearest setting (TICK_FRAC resolves 1/256 of a clock); the error
is the mean bit-rate error that rounding leaves. The transmitter's edges
are within one slot (4 clocks) of the ideal grid at every rate, and both
programs move bytes correctly at every rate from 9600 baud up
(`test_uart_tx_at_the_common_rates_edges_within_one_slot` and
`test_uart_rx_at_the_common_rates`, on the model). The limits are the
programs' proved ticks: 24 clocks for the transmitter (2.08 Mbaud) and 8
for the receiver (781 kbaud); TICK_INT is 16 bits, which puts the slowest
transmitter rate at 763 baud.

| Baud | `uart_tx_fifo` TICK_INT + TICK_FRAC/256 | `uart_rx` TICK_INT + TICK_FRAC/256 |
|---|---|---|
| 1200 | 41666 + 171 | 5208 + 85 |
| 2400 | 20833 + 85 | 2604 + 43 |
| 4800 | 10416 + 171 | 1302 + 21 |
| 9600 | 5208 + 85 | 651 + 11 |
| 19200 | 2604 + 43 | 325 + 133 |
| 31250 (MIDI) | 1600 + 0 | 200 + 0 |
| 38400 | 1302 + 21 | 162 + 195 |
| 57600 | 868 + 14 | 108 + 130 |
| 115200 | 434 + 7 | 54 + 65 |
| 230400 | 217 + 4 | 27 + 32 |
| 250000 (DMX512) | 200 + 0 | 25 + 0 |
| 460800 | 108 + 130 | 13 + 144 |
| 921600 | 54 + 65 | too fast |
| 1000000 | 50 + 0 | too fast |

Every error is under 0.01 %. The examples elsewhere use 434 + 8/256 for
115200 baud, 1/256 of a clock slower: both are far inside a UART's
tolerance.

## Pmod builds

A program keeps its pins in its `.pins` line, and the assembler's
`--pin NAME=PIN` moves them without editing the source
(`tools/loomasm/README.md`, section 2). Tiny Tapeout's recommended pinouts
(<https://tinytapeout.com/specs/pinouts/>) put the common peripherals on
fixed pins; these builds put the programs there, and
`tools/tests/test_fw_pmod.py` runs each one on both backends (its `PMODS` is
this table). Every command starts
`python -m tools.loomasm --strict firmware/<program>.loom`:

| Build | Program and pins | Where |
|---|---|---|
| UART on the demo board's own USB-UART link | `uart_tx_fifo --pin TX=OUT4`, `uart_rx --pin RX=IN3` | the design's TX on `uo_out[4]`, RX on `ui_in[3]` |
| UART on the UART Pmod's top row | `uart_tx_fifo --pin TX=BIDIR1`, `uart_rx --pin RX=BIDIR2` | TXD `uio[1]`, RXD `uio[2]` |
| I2C on the I2C Pmod's top row | `i2c_master --pin SCL=BIDIR2 --pin SDA=BIDIR3` | SCL `uio[2]`, SDA `uio[3]` |
| SPI on the SPI Pmod's top row, which is also how the QSPI Pmod wires its flash | `spi_master --pin CS_N=BIDIR0 --pin MOSI=BIDIR1 --pin MISO=BIDIR2 --pin SCK=BIDIR3` | CS `uio[0]`, MOSI `uio[1]`, MISO `uio[2]`, SCK `uio[3]`; the test reads a flash's JEDEC ID |

`uart_tx_fifo` as shipped (TX on `uo_out[0]`) already matches the pinouts
page's other UART link pair; its receiver is `uart_rx --pin RX=IN1`. TXD and
RXD are named as the pinouts page names them; swap the two for a Pmod named
from its own side. A program re-pins correctly only when everything it
derives from its pins is written with `pin()`, so that moves too: the
`OD_MASK` bits of `i2c_master`, the `OUT` group and bit positions of
`spi_master` (its three outputs must lie within six consecutive pins), and
the `OEP` that drives an output that lands on a BIDIR pin (`uart_tx_fifo`,
`spi_master`). Those three were changed for that on 2026-10-11 (D-035);
`uart_rx` needed nothing. The other programs have not been checked for
constants that depend on their pins, so check before moving them.

## spi_master.loom: full-duplex SPI master

- **Host command** (push to thread 0): one word per byte.
  - bits 7:0: the byte to send on MOSI;
  - bit 13 CONFIG: send nothing; bits 1:0 set the SPI mode (CPOL, CPHA) and
    bit 2 selects LSB first (default after reset: mode 0, MSB first). Only
    between transactions;
  - bit 14 SKIP: do not push the byte received during this one;
  - bit 15 LAST: raise CS_n after this byte.
  The first byte while CS_n is high starts a transaction: CS_n falls with SCK
  at its idle level, at least half an SCK period before the first edge.
- **Result** (pop thread 0): one word per byte without SKIP, bits 7:0 the
  byte received on MISO.
- **Rate**: one tick is half an SCK period, SCK = clk / (2 `TICK_INT`).
- Example, JEDEC ID of a flash: push `0x409F, 0x0000, 0x0000, 0x8000`, pop
  three words. READ: `0x4003`, three `0x40xx` address bytes, then
  `0x0000` per data byte and `0x8000` for the last.
- All four modes are one loop: an `OUT` writes CS_n, SCK and MOSI together,
  each bit is a shift step (SCK to CPOL xor CPHA) and a sample step (SCK
  toggled, MISO sampled). Inside a byte every half period is exact; between
  bytes SCK waits while the master fetches the next command (legal: the
  master owns the clock).

## spi_slave.loom: SPI slave answering a master

- **Host command** (push to thread 0): one word per byte to send, bits 7:0;
  the other bits are ignored. The slave pops the next response byte as soon
  as it has finished one, so the head of `INQ[0]` is what the master's next
  byte will read. With `INQ` empty it sends `0xFF`, and it replaces that
  filler with a real byte as soon as one is queued and nothing of it has
  gone out yet.
- **Result** (pop thread 0): one word per byte the master clocked in, bits
  7:0 as sampled on MOSI. A byte that arrives while `OUTQ` is full is
  dropped (the host is not keeping up); nothing else is lost.
- **Rate**: the master's SCK times everything; the tick only times the
  silence (16 ticks) after which CS_n is looked at, and the tests set it to a
  quarter of the SCK period, TICK 32. What limits the rate is not the bit
  loop but the work between two bytes (push the byte received, pop the next
  one to send, put its first bit on MISO): the slave waits for the next edge
  27 slots after the X cycle that saw a byte's last one, so bytes back to back
  need an SCK period of about 110 clocks or more (tested at 128). A master
  that pauses between bytes can clock the bits themselves faster.
- **Modes**: modes 0 and 3 sample MOSI and MISO on the rising edge, modes 1
  and 2 on the falling edge, and the edge is all the slave needs to know (it
  never looks at the idle level, and its first bit is on MISO before the
  first edge of either kind). The host picks it before `RUN` by writing r5:
  0, the reset value, for the rising edge, 1 for the falling edge
  (`reg 0 r5 1` in `tools.loomhost`). A `WAITE`'s edge is part of the
  instruction, so the program holds two copies of its loop and picks one at
  start: modes 1 and 2 have the timing of modes 0 and 3 with the edges
  swapped. Modes 1 and 2 were added on 2026-10-11 (D-035).
- **Queue first, then select**: a word that lands in `INQ` while the slave
  is deselected has its first bit on MISO, and the slave waiting for the
  first sampling edge, at most 21 slots later. A word that lands later than
  that before the master's first sampling edge has its first bit out in
  time but that edge missed, and the whole transaction comes out one bit
  late (BUGS 12). The tests start the master 21 slots minus half an SCK
  period after the push, and one test checks every phase of the poll loop
  at that lead.
- Each bit is one `WAITE SCK, RISE` (the master samples there), then MOSI is
  sampled and the next MISO bit is written six slots after the X cycle that
  saw the edge (seven after a 1 bit): 28 to 35 clocks after the edge, long
  before the next. The first version wrote it at a deadline one tick after
  the edge (`SETD 0` on the edge, then `WAITD 1`); after an edge the `SETD`
  can fall anywhere in a tick, so that deadline cannot be proved (tools
  finding T-1), and the slave now keeps no schedule of its own.
  While deselected the slave watches `INQ` and pre-loads, so the master may
  raise SCK two slots after CS_n falls; MISO holds its last bit between
  transactions (a Tiny Tapeout pad cannot be let go). SCK silence for 16
  ticks inside a byte makes the slave look at CS_n: a master that still
  selects us is only pausing and the wait is resumed, one that has
  deselected us cut the transaction short, so the partial byte is dropped
  and the slave resynchronises. That timeout is also how the end of a
  transaction is noticed, so a host that queues bytes for the next one
  should allow those 16 ticks first.

## i2c_master.loom: I2C master with clock stretching

- **Host command** (push to thread 0): one word per operation.
  - bits 7:0: the byte to write (ignored for READ and NOBYTE);
  - bit 8 START: a START first (a repeated START if the bus is already ours);
  - bit 9 STOP: a STOP afterwards;
  - bit 10 READ: read a byte instead of writing one;
  - bit 11 NACK: with READ, answer NACK (the last byte of a read);
  - bit 12 NOBYTE: only the START and/or STOP asked for.
  Example, random read of one byte from a 24C02 at 0x50: `0x01A0` (START,
  address write), `0x0010` (word address), `0x01A1` (repeated START, address
  read), `0x0E00` (read, NACK, STOP).
- **Result** (pop thread 0): one word per byte transferred. Bits 7:0 the byte
  as seen on SDA (the data read, or the echo of the byte written); bit 15 NACK
  (the ACK slot was high); bit 14 TIMEOUT (SCL stayed low more than 255 ticks
  after release: the operation was abandoned and both lines released).
- **Rate and mode**: 16 ticks per SCL period. In standard mode (r5 = 0, the
  reset value) a bit is 8 ticks low and 8 high; in fast mode (r5 = 1,
  `reg 0 r5 1`) 10 low and 6 high, because fast mode's minimum low time
  (1.3 us) is over half its period. At 50 MHz, 100 kHz standard mode is
  TICK 31 + 64/256, and fast mode's fastest rate at or under 400 kHz is
  TICK 7: 390.6 kHz, since every SCL edge falls in one of the thread's slots
  and the period is a whole number of slots (128 clocks; 124 would be
  403 kHz).
- **UM10204 table 10**: at both settings every bound a master has to meet
  holds, measured on the pins by `tools.protomodels.i2c.I2cTiming`, written
  from the table: f_SCL, t_LOW, t_HIGH, t_SU;STA, t_HD;STA, t_SU;STO, t_BUF,
  t_SU;DAT and t_HD;DAT (t_VD;DAT is reported but, by the table's note 4,
  binds a master only where it does not stretch its own low phase, which
  t_SU;DAT covers). START and STOP use the same tick counts in both modes:
  10 ticks of SCL low before SCL is let go, a set-up of 9 ticks from the
  re-anchor, a hold of 8, and 10 ticks of bus free time after a STOP.
  (Before 2026-10-11 the set-up and hold were a quarter period, 2.5 us at
  100 kHz where the table asks 4.0 to 4.7 us: BUGS 13.)
- SCL and SDA are open drain through `OD_MASK` (set with a read-modify-write).
  After releasing SCL the program waits for it with a timed `WAITP SCL, 1, T`
  (clock stretching, timeout 255 ticks), then re-anchors with `SETD 0`, so
  whatever a slave did to the low phase the high phase that follows is a full
  one: 8 ticks (6 in fast mode) less up to one tick, plus a few slots of pin
  latency. Measured at TICK 8 in standard mode: low 68 clocks inside a byte
  (8 ticks and one slot), high 76.

## ws2812.loom: WS2812B / NeoPixel strip driver

- **Host command** (push to thread 0): one word per byte; bits 7:0 are sent
  MSB first, bits 15:8 are ignored. The bytes go out in the order pushed,
  which for a WS2812B is G, R, B per LED, first LED of the chain first. A
  word per LED was not used: 24 bits do not fit in one, and a byte stream
  lets a frame be any length.
- **Results**: none.
- **Rate**: fixed by the datasheet. The program writes `TICK_INT = 1` and
  `TICK_FRAC = 0` itself, so one tick is one clock and every `WAITD` counts
  clocks at 50 MHz: T0H 20, T1H 40, T0L 44, T1L 24, period 64 (1.28 us).
  The deadlines put the high times at nominal (an edge after a byte fetch
  can land one clock, 20 ns, late; see below); the low times and the period are
  0.03 us long, which buys the four extra slots the byte fetch needs and
  stays well inside the +-0.15 us (pulse) and +-0.6 us (period) windows.
- **Frames**: a frame ends when `INQ` is empty at a byte boundary. The line
  then stays low for 2750 clocks (55 us, the datasheet asks for more than
  50) before the next frame's first rise, so the strip always latches
  between frames. Bytes pushed while a frame is running extend it, which is
  exactly the wire format: one reset, a byte stream, one reset. The host
  must keep up - a stall longer than one byte time (512 clocks) splits the
  frame and the strip latches the first half.
- **Every edge is a deadline-latched write** (`SETP DOUT, v, D` then the
  `WAITD` that lands it, `SEMANTICS.md` 6.10), so each pulse is placed to the
  clock rather than to the thread's 4-clock slot grid. The byte fetch runs
  in the 44-clock low phase of a 0 bit and in the 40-clock high phase of a
  1 bit, whose 24-clock low phase is two slots too short for it. On those
  two paths only 4 clocks of slack are left, one short of the 5 an exact
  staged edge needs, so that edge can land 1 clock (20 ns) late; the
  program declares it (`.staged_late 1`) and the deadlines after it do not
  move. 20 ns is well inside the strip's +-150 ns pulse window.

## ps2_host.loom: PS/2 host receiver

- **Host command**: none; this program only listens, so it never drives
  either line and needs no open-drain configuration.
- **Result** (pop thread 0): one word per frame. Bits 7:0 the byte; bit 8 a
  parity error (the nine bits were not odd); bit 9 a framing error (the stop
  bit was low, the first edge of a frame had DATA high, or the frame stopped
  part-way). A frame with a bad stop bit is still delivered, byte and all:
  it is eleven bits long like any other, so the receiver stays in step. The
  two ways of losing sync give bit 9 with a zero byte, once per bad frame.
- **Rate**: set by the device, 10 to 16.7 kHz (60 to 100 us per bit). The
  program writes `TICK_INT = 64` itself; that tick is only the unit of its
  timeouts, 128 ticks (164 us) for a bit that never comes and 200 ticks
  (256 us) of quiet to end a resync.
- DATA is sampled by the `JP` right after each `WAITE CLK, FALL`, one slot
  after the edge, in the middle of a half period of setup. There is no
  `WAITD` in the program: the device owns the clock and the host follows it,
  so the checker has no deadline pair to prove. After a first edge that was
  not a start bit the receiver drains the rest of the frame (`resync`); a
  frame cut short needs no drain, because the timeout that ended it already
  proves the line is quiet.

## jtag_master.loom: JTAG master, TAP reset and IDCODE

- **Host command** (push to thread 0): one word per operation, bits 15:0
  reserved and zero. Each word asks for the same thing: five TCK clocks
  with TMS high (Test-Logic-Reset, which also selects the IDCODE
  instruction), the four-clock path to Shift-DR, 32 shifts, and the
  three-clock path back to Run-Test/Idle.
- **Result** (pop thread 0): two words per operation, IDCODE bits 15:0 then
  bits 31:16. A part with no IDCODE register selects BYPASS at reset and
  gives 32 zeros; a real IDCODE always has bit 0 set.
- **Rate**: one tick is half a TCK period, TCK = clk / (2 `TICK_INT`).
- TMS and TDI change while TCK is low, the TAP samples them at the rising
  edge and moves TDO at the falling one, so TDO is read in the low phase
  before the edge that shifts it. Leaving Shift-DR clocks one more bit
  (IEEE 1149.1 figure 6-5), which is harmless for a read-only register.
  Between operations TCK simply stops: the master owns the clock.
- Every half period is one tick; the only longer ones are the two low phases
  in which a result word is pushed. The first version ran a slot over on the
  way into the shift sequence and on every bit that read a 1, giving 36/28
  clock low/high phases at TICK 32: a `SETD 0` after each falling edge,
  meant to cut a checker loop that does not exist, hid the 9-slot path from
  the checker (tools finding T-1). `test_fw_jtag.py` now measures every edge.

## swd_master.loom: SWD master, connect and DPIDR

- **Connect**: once, before the first command, as a debug probe does it
  (ADIv5): at least 50 SWCLK cycles with SWDIO high, the 16-bit
  JTAG-to-SWD select sequence `0xE79E` least significant bit first, a
  second line reset, two idle cycles.
- **Host command** (push to thread 0): one word per operation, bits 15:0
  reserved and zero. Each word is one DP read of register 0x00, DPIDR: the
  packet request is `0xA5` LSB first (start 1, APnDP 0, RnW 1, A[2:3] 00,
  parity 1, stop 0, park 1).
- **Result** (pop thread 0): three words. DPIDR bits 15:0, DPIDR bits
  31:16, then a status word: bits 2:0 the three ACK bits as received
  (1 OK, 2 WAIT, 4 FAULT, 0 or 7 no target), bit 3 a parity error over the
  32 data bits and their parity bit. On anything but OK there is no data
  phase and the two data words are zero. The status is last because the
  parity is only known at the end of the packet.
- **Rate**: one tick is half an SWCLK period, SWCLK = clk / (2 `TICK_INT`).
- SWDIO is BIDIR0, push-pull (`OD_MASK` stays 0) with a board pull-up for
  the two turnaround cycles, when neither end drives; `OEP` releases it and
  takes it back. The bits the host sends go out with `OUT` and
  `OUTGRP = {cnt 1, base SWDIO}`, which drives SWDIO from bit 0 of the
  shifter (SWD is LSB first) in one slot instead of a branch and a `SETP`.
  Only `clk` is a subroutine: a second level of `CALL` fits the two-entry
  return stack but not the deadline checker, which lets every `RET` return
  to every call site.
- Every high phase of SWCLK is one tick; the program pauses the clock (a
  longer low phase) with `SETD 1` where the path between two clocks is
  longer than a tick. The first version claimed a 28-clock tick and paused
  with `SETD 0`: its data loop needs 8 slots (32 clocks) from a falling edge
  to the next rising one, which a `SETD 0` before `clk`'s `RET` hid from the
  checker, and a pause that fell late in a tick gave high phases of 20 and 28
  clocks (tools finding T-1). `test_fw_swd.py` now measures every edge.

## i2c_slave_eeprom.loom: 24C02-style I2C EEPROM

- **Bus**: device address 0x50, SCL = BIDIR0 and SDA = BIDIR1, open drain;
  the board supplies the pull-ups. The device only ever pulls SDA low or
  lets it go, and never touches SCL.
- **Data**: 256 bytes in the 128 words 0x180..0x1FF (thread 3's quarter,
  which no thread runs from), reached with `LD` and `ST` (`SEMANTICS.md`
  6.11). Byte `A` is word `0x180 + A/2`, an even byte in 15:8 and an odd
  byte in 7:0. The image fills the window with 0xFFFF (an erased part); the
  host loads other contents, or reads them back, with its IMEM commands
  while the thread is halted.
- **Transactions**: the 24C02 set. Byte write and page write (8-byte pages,
  wrapping inside the page), current-address read, random read (address
  write, repeated START, read) and sequential read wrapping from 0xFF to
  0x00, with one address counter for reads and writes. Another device
  address is not ACKed and the device waits for the next START; when the
  master NACKs a byte it read, the device lets SDA go.
- **Host command and results**: none; the program never touches the FIFOs.
- **Rate**: the master's. No tick and no deadline: every SCL fall is seen
  within 8 clocks (a two-slot poll) and answered within three slots, so SDA
  is valid about 30 clocks after SCL falls, against a tVD of 45 clocks at
  400 kHz (UM10204 table 10). Storing a received byte takes 19 slots and
  fetching the next byte to send 8, both inside one SCL period at 400 kHz,
  so the device never stretches the clock.
- **Differences from a 24C02**: each byte is written to the array in its own
  ACK clock rather than committed at the STOP, so a page write cut short
  keeps the bytes already ACKed, and there is no write cycle time (tWR): the
  next transaction is answered at once.

## can_loopback.loom: CAN 2.0A node

- **Pins**: TX = OUT0 to a transceiver's TXD (1 = recessive), RX = IN0 from
  its RXD. Thread 0 transmits, thread 1 receives everything on the bus, the
  chip's own frames included (the loopback), and ACKs good frames of other
  nodes. `SFLAGS[0]` is set by thread 0 while it sends, so thread 1 does not
  ACK the chip's own frame.
- **Host command** (push to thread 0): `{ID[10:0], RTR, DLC[3:0]}`, then the
  data bytes two to a word, first byte in 15:8: `min(DLC, 8)` bytes for a
  data frame, none for a remote frame.
- **Results** (pop from thread 1): a status word, then the `n` words it
  announces in bits 10:8: the header in the command's format and the data
  words. Status bits: 0 CRC error, 1 stuff error, 2 form error (CRC
  delimiter, ACK delimiter, EOF bits 1..6), 3 no ACK, 4 own frame, 5
  extended frame (not decoded). A stuff error or an extended frame reports
  `n = 0` and thread 1 waits for 11 recessive bits before the next frame.
- **Rate**: set by the host for both threads. Thread 0 ticks once a bit and
  thread 1 eight times a bit: 500 kbit/s is TICK 100 and TICK 12 + 128/256,
  125 kbit/s TICK 400 and TICK 50.
- **The engine does the bit work**: `BE_CFG` = MSB first, `STUFF = 2`,
  `CRC_EN`, CRC15 left-aligned (`CRC_POLY = 0x4599 << 1`, init 0). The CRC
  and its delimiter go out as 16 data bits so that a stuff bit due after the
  last CRC bit is inserted by the engine; thread 1 reads them the same way
  and finds the CRC register equal to the polynomial exactly when the CRC
  was right and the delimiter recessive.
- **Receive timing**: hard synchronisation on each SOF (thread 1 rewrites its
  `TICK_INT`, which restarts the tick generator on the edge) and a sample 5
  ticks into each bit plus 10 to 16 clocks: 72-79 % of the bit at 500
  kbit/s, 66 % at 125 kbit/s. There is no resynchronisation, so a sender
  must be within about 0.2 % of the bit rate.
- **The ACK** is `SETP TX, 0, D` staged before the `WAITD` that ends on the
  ACK slot's first tick, and released the same way one bit later, so both
  edges land on the tick; the decision (the CRC register against the
  expected value) takes 8 slots of the 36-clock budget, the worst slack of
  the program.
- **SOF** goes out on the second tick after the frame is set up (`SETD 1`):
  the checker cannot tell that the idle check ended by timeout, on a tick,
  so a `SETD 0` there could not be proved on time (tools finding T-1).
- **Not done**: arbitration (thread 0 waits for 10 idle bits before SOF and
  does not read its bits back), error and overload frames, retransmission,
  extended frames, resynchronisation.

## usb_ls_device.loom: USB low-speed device, a HID boot mouse

- **What it does**: a low-speed (1.5 Mbit/s) USB device in manual mode on
  slice A and B (`SEMANTICS.md` 6.9.1, 6.11). The bit engine does NRZI, bit
  stuffing, CRC16 and D+/D- together (`DIFF`); the firmware does SYNC, PID,
  EOP, handshakes, data toggles and the control transfers. Enumeration:
  GET_DESCRIPTOR of the device, configuration (any wLength, odd counts
  included) and HID report descriptors, SET_ADDRESS (the new address is
  taken after the status stage, 9.4.6), SET_CONFIGURATION and every other
  request without a data stage (a ZLP status stage); an unknown
  device-to-host request is STALLed. The device is a boot mouse (VID 0x1209,
  PID 0x0001: the pid.codes test pair, fine for a bench) with an interrupt
  IN endpoint 1 of 3 bytes every 10 ms.
- **Host command** (push to thread 0): one HID report as two words, bits 7:0
  buttons and 15:8 X, then bits 7:0 Y (bits 15:8 ignored). A report goes out
  on the next IN to endpoint 1 once both words are in, DATA0 and DATA1
  alternating (reset by SET_CONFIGURATION); an IN before that gets a NAK.
  The words are taken from INQ only while the bus is idle (every 250 bit
  times, and after each transaction), never in the response path.
- **Results**: none. The whole memory holds the program (511 words: code,
  state in words 1..16, descriptors packed two bytes per word at the end),
  so it runs alone, in thread 0.
- **Rate**: fixed by the specification: the program sets `TICK_INT = 33`,
  `TICK_FRAC = 85` (33.33 clocks, one bit at 50 MHz), **the host must not**.
  On each packet's first J-to-K edge the program rewrites `TICK_INT`, which
  clears the tick accumulator (`SEMANTICS.md` 4), so the tick grid starts at
  that edge and every sample lands within a few clocks of mid-bit.
- **Receive**: `WAITE D+, RISE` finds a SYNC (D+ only rises at J-to-K), the
  SYNC is followed with `SHI` until its closing KK (so the NRZI level and the
  stuffing run include it, 7.1.9), then words of 16 bits with `SHI; WAITD 1;
  BNZ` and the EOP looked for where the length says it ends. Tokens are
  matched whole: the PID byte and the 16-bit field of each of our endpoints,
  CRC5 included, computed with the engine when the address changes, so no
  CRC5 is checked while the host waits.
- **Transmit**: `SHO; WAITD 1; BNZ`; SYNC and PID are one SR load. The
  firmware cannot read the stuffer's `PEND`, and USB wants a stuff bit even
  right before the EOP: after the last bit the program points
  `BE_PINS.out` at pin 22 (no pad) and sends one probe bit, which leaves
  `CNT` at 1 only if it was a stuff bit, and then puts that bit on the pads
  by hand. EOP: `OUT` of both pins, two bits of SE0, one of J, then the
  pins are released.
- **Timing**, measured on the model over a whole enumeration (26 device
  packets) against USB 2.0: response 4.56 to 4.74 bit times after the
  host's EOP (2 to 6.5 allowed), SE0 of the EOP 1.28 to 1.36 us (1.25 to
  1.50), bit time 33.25 to 33.43 clocks (1.5 % is 32.83 to 33.83), source
  jitter at most 53 ns (95 ns next transition, 150 ns paired). The host may
  send at 1.5 Mbit/s +-0.25 % and use its minimum 2-bit gaps. After
  SET_ADDRESS the device needs about 11 bit times before it answers the new
  address (9.2.6.3 allows 2 ms).
- **Not implemented**: suspend and resume (the device never looks at a 3 ms
  idle bus), remote wakeup, isochronous and bulk endpoints, OUT data stages
  (SET_REPORT and the like: the data packet gets no handshake), string
  descriptors (none are named), and GET_STATUS / GET_CONFIGURATION answers
  (they are STALLed as unknown reads). Keep-alive EOPs and bus reset are
  ignored harmlessly; after a bus reset the device keeps its address, so a
  host that resets it must reload the program.

## manchester_loopback.loom: Manchester transmitter and receiver

- **Pins**: TX = OUT0 (push-pull, idle low), RX = IN0; wire OUT0 to IN0 for
  the loopback, or let any sender of the same frames drive IN0. Thread 0
  sends, thread 1 receives every frame on RX. Start threads 0 and 1.
- **Frame**: IEEE 802.3 Manchester (0 = high then low, 1 = low then high),
  most significant bit first, done by the engine (`ENC = 2`, `DIR` MSB
  first). The sync word 0xAAAB (fourteen preamble bits 1010..10, then the
  start marker 11), 0 to 4 data words, then the line low: the bit after the
  last word has no mid-bit transition, and that code violation ends the
  frame. Frames are 16 idle bit times apart.
- **Host command** (push to thread 0): a word with n in bits 2:0 (5..7 are
  taken as 4), then the n data words. Thread 0 pops all of them before the
  frame starts, so a slow host delays a frame but never breaks one.
- **Result** (pop thread 1): a status word, then the d data words it
  announces. Status bits 2:0 d; bit 3 violation (a bit with no mid-bit
  transition inside the frame: reception stops there and d counts the words
  received whole before it); bit 4 bad sync (S misread, or hit by the
  violation); bit 5 too long (more than four data words: d = 4, the last
  four). After a report thread 1 waits for two idle bit times before it
  looks for the next frame, so a report must fit OUTQ (four words) or be
  popped before the next frame starts.
- **Rate**: set by the host for both threads, one tick per half-bit:
  TICK 12 is 2.083 Mbit/s at 50 MHz, the fastest the checker proves; TICK
  25 is 1 Mbit/s. `TICK_FRAC` may be used.
- **Why 12 clocks**: the 6.9.1 loop (`WAITD 1; SHx; WAITD 1; SHx; BNZ`) has a
  three-slot interval. Each word is that loop for most of its bits and
  straight-line code around the word boundary, where each half-bit carries
  one more instruction (load or store the word, move the word registers,
  reload `CNT`, count words, test `T`), so every interval of both threads
  is three slots at most: 0 clocks of slack. `LD`/`ST` take two slots, which
  is why the words live in registers and a frame carries at most four
  (`docs/spec-questions/firmware-m4.md` item 1).
- **Transmit timing**: every edge is one slot after its tick, so at TICK 12
  (a multiple of the slot) every half-bit is exactly 12 clocks; at TICK 25
  the edges are within 3 clocks of their grid (SEMANTICS 2).
- **Receive timing**: thread 1 hard-synchronises once, on the first rising
  edge after two idle bit times (the middle of the sync word's first bit),
  by rewriting its `TICK_INT` after a delay of `(3P/2 - 11) / 4` slots that
  it computes from `TICK_INT`. Each sample then falls 4 clocks into its
  half-bit at TICK 12 and 9 to 12 at TICK 25 (measured in loopback; up to 3
  more for a sender not on the chip's clock grid). There is no resynchronisation: with 4-word frames the
  golden model receives a sender off by -0.25 % to +0.30 % at TICK 12 and
  +-0.30 % at TICK 25 (and fails at -0.30 %, +0.40 % and +-0.40 %); the
  tests use +-0.1 % and +-0.2 %. A missing transition in a word's first bit
  looks like the end marker; the receiver tells them apart by waiting three
  half-bits for an edge (item 5 of the spec questions).
- **Not done**: frames longer than four words, a length or CRC field (the
  end marker delimits the frame, the status reports what arrived),
  resynchronisation on data edges, and any medium access: thread 0 sends
  whenever the host asks.

## The D-035 programs: protocols Loom was not designed for

The programs below were written after the hardware was complete (D-032),
for protocols nothing in Loom was built for (D-035). Each says what
hardware it reuses and what that hardware was built for. Their open
questions and the decisions taken are in
`docs/spec-questions/firmware-d035.md`.

## ir_nec_tx.loom: NEC infrared transmitter

NEC is the remote-control code of most TVs. Loom has no PWM, no carrier
generator and no pulse-width capture. The transmitter makes the 38 kHz
carrier itself: every carrier edge is a deadline-latched pin write
(`SETP pin, v, D`, SEMANTICS 6.10, D-016), built so that WS2812 pulses land
on the exact clock, on a fractional tick (`TICK_FRAC`, SEMANTICS 4), built
for UART rates such as 115200 baud. The NEC burst/space envelope is a count
of those ticks.

- **Host command** (push to thread 0): a frame is two words: bits 7:0 the
  command and bit 8 EXT, then the address. Standard NEC (EXT = 0) sends
  address bits 7:0 and their inverse; extended NEC (EXT = 1) sends bits
  15:0, low byte first, with no inverse. The command is always followed by
  its inverse. A repeat is one word with bit 15 set.
- **Results**: none.
- **Rate**: TICK = a third of a carrier period, set by the host
  (TICK = f_clk / 114 kHz): 438 + 153/256 at 50 MHz (37,999.90 Hz,
  -2.7 ppm), 16 at a 1.824 MHz clock. The schedule is proved for 16 clocks
  or more.
- **The carrier**: each cycle is `SETP LED, 1, D; WAITD 2; SETP LED, 0, D;
  WAITD 1`, so every edge lands on the exact clock edge of its tick
  (SEMANTICS 6.10 rule 1). At 50 MHz a high lasts 438 or 439 clocks and a
  period 1315 or 1316: every edge is within one clock (20 ns) of the ideal
  grid. Duty 1/3: a receiver module filters the carrier's fundamental,
  which at 1/3 duty is sin(60 deg) = 87 % of a square wave's, for two
  thirds of the mean LED current.
- **The envelope**: the NEC unit (562.5 us = 64.125 ticks) is taken as 64
  ticks, 561.4 us, 0.19 % short, so every time is an exact tick count: a
  one-unit burst is 22 cycles, the 9 ms leader 342 cycles (1024 ticks), the
  spaces 64, 192, 256 and 512 ticks, start to start 12288 ticks =
  107.79 ms. Measured on the pin, every burst and space is 0.19 % short of
  nominal (the tests allow 0.5 %).
- **Repeats**: a frame or repeat that starts at S is followed by the next
  at S + 192 units (107.79 ms) if a word is queued 10 ticks (88 us at
  50 MHz) before that time: a repeat word sends a repeat code there, a
  frame sends that frame there. The test is `WAITB INQ_NE, T` right after a
  deadline (the ws2812 idiom), and the two `POP`s it guards carry
  `.bounded` declarations (25 slots against 8 ticks of 16 clocks: 28 clocks
  of slack). The worst slack, 8 clocks, is the carrier loop. With INQ empty
  at that moment the chain ends and the next command starts as soon as it
  arrives. A repeat word taken outside a chain is dropped: a repeat code
  with no frame before it would be wrong on the wire.
- **Not done**: Sony SIRC; RC-5 and RC-6 are `ir_rc_tx` and `ir_rc_rx`. The thread is busy for
  the whole frame: each carrier edge costs it two slots, and the rest of
  its time is idle rather than free for other work.

## ir_nec_rx.loom: NEC infrared receiver

The receiver measures every mark and space of a receiver module's output
with the timed waits (`WAITP ... T` against `SETD` deadlines, SEMANTICS
6.4), built for the PS/2 and I2C timeouts, and restarts its tick generator
on every edge it accepts (a `CSRW TICK_INT` clears ACC, SEMANTICS 4), the
hard synchronisation built for the UART, CAN and Manchester receivers.

- **Input**: RX = IN0, the output of a demodulating receiver module (a
  TSOP38238 or alike: low while it sees a 38 kHz burst), idle high.
- **Results** (pop thread 0), bits 15:14 the kind: a frame is two words,
  bits 7:0 the command and bit 8 EXT, then the address (bits 15:8 as
  received: the inverse for standard NEC; EXT says they were not, extended
  NEC); a repeat code is 0x8000; an error is one word, 0xC000 | n << 8 |
  item | fault, n the data bits received whole, item bit 4 a repeat code's
  burst, bit 3 the leader, bit 2 a space, fault 1 out of window, 2 too
  long (a timeout), 3 the command's inverse. A report is never split; the
  program blocks on a full OUTQ, so a host pops within about 40 ms.
- **Rate**: TICK = 1/16 of the NEC unit, 35.156 us, set by the host: 1757 +
  208/256 at 50 MHz, 64 + 32/256 at 1.824 MHz (both exact); 64 clocks or
  more. The program reads TICK_INT once at start for the glitch filter.
- **Windows**: each mark and space within +-25 % of nominal plus 4 ticks
  (140.6 us) for the receiver module's output-pulse error (the header gives
  the datasheet figure). Leader 188 .. 324 ticks (6.61 .. 11.39 ms), its
  space 92 .. 164 (3.23 .. 5.77 ms) for a frame or 44 .. 84 (1.55 ..
  2.95 ms) for a repeat code, a mark 8 .. 24 (281 .. 844 us), the space of
  a 0 8 .. 24 and of a 1 32 .. 64 (1.125 .. 2.25 ms). On an idle line a low
  pulse shorter than a leader is ignored silently; every other violation
  is one error word, and the receiver waits for an idle line again.
- **How**: at each accepted edge the program restarts its tick grid, then
  walks the window edges with `SETD` and a timed `WAITP` per edge:
  completing before a deadline puts the pulse in the window below it,
  timing out moves to the next. No `WAITD` and no deadline pair: like
  `ps2_host`, everything is a timeout.
- **Glitch filter**: an edge counts only if the new level is still there 2
  ticks (70.3 us) later, a delay that scales with the tick; a shorter pulse
  of either level is ignored and the interrupted wait goes on against the
  same deadline.
- **Measurement error**: an edge that comes while the program moves from
  one wait to the next is seen up to 24 clocks late, so a pulse is measured
  to within about 30 clocks: 0.6 us at 50 MHz, 0.4 tick at 1.824 MHz.
- **Not done**: no check that a repeat code follows a frame within 108 ms,
  no remembered command (the host has both); other IR protocols.

Both programs fit a quarter of the memory and run together: the
transmitter on thread 0 (0x000..0x046), the receiver moved to thread 1
(0x080..0x0EF) by changing its `.thread` line.

**Tests.** `tools/tests/test_fw_ir_nec.py`, with `tools.protomodels.ir_nec`
(an encoder and decoder, a carrier analyser that rebuilds the carrier and
the envelope from the LED pin's edges, a receiver-module model between the
two programs' pins, and a source of demodulated frames with timing
variations, glitches and faults). On the RTL (the default set, all on a
board clocked at 1.824 MHz, where the waveform in microseconds is the same
in 27 times fewer clocks than at 50 MHz): a frame and its repeat code from
thread 0 through the receiver-module model to thread 1, glitches of both
levels, and the two PHY-GL-SDF candidates (the transmitter's leader and
four bits, the receiver's repeat code), 627,600 clocks. On the model only,
with the reason in each mark: the 50 MHz carrier and a 50 MHz receive, the
chain rules, the tolerance edges of every window, thirteen faults, and the
two programs together at the receiver module's timing limits.

## onewire_master.loom: 1-Wire master with the ROM search

- **Written** 2026-10-11, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the
  open-drain BIDIR pin (built for I2C), the deadline-latched `SETP ... D`
  (built for clock-exact edges, WS2812), `SHI` and the CRC unit (built for CAN
  and USB), here Maxim's CRC-8 with `CRC_POLY = 0x31 << 8`. What only the
  firmware does: the time slots, the reset and presence detection, and
  application note 187's search.
- **Pin**: OW = BIDIR0, open drain (`OD_MASK` bit 0, read-modify-write);
  the board's pull-up (4.7 kOhm typical) makes the high level.
- **Host command** (push to thread 0): one word per operation, bits 15:8
  the operation, bits 7:0 the byte for WRITE.
  - `0x0100` RESET: the reset pulse and presence detect. Result: bit 0
    PRESENCE, bit 1 SHORT (the line still low 480 us after the release).
  - `0x02bb` WRITE byte `bb`, LSB first. No result.
  - `0x0300` READ a byte. Result: bits 7:0 the byte, bits 15:8 the CRC-8
    of the bytes read since the last RESET or WRITE, this one included:
    after a DS18B20's nine scratchpad bytes or a READ ROM's eight it is 0
    exactly when the CRC byte matched.
  - `0x0400` SEARCH: SEARCH ROM over the whole bus. Results, per device in
    AN187's order: a status word (bits 7:0 the CRC-8 the CRC unit computed
    over all 64 bits: 0 for a good ID; bit 15 clear), then the ID as four
    words, bits 15:0 first (family code in 7:0 of the first). Then an end
    marker: bit 15 END, plus bit 1 NO PRESENCE, bit 2 SHORT or bit 3 NO
    DEVICE (bit and complement both 1) when the search stopped on a fault.
    A CRC error ends the search after that ID (AN187 restarts on one; a
    search that went on over a faulty line could branch without end).
  - Example, a DS18B20 scratchpad: `0x0100` (0x0001 back), `0x02CC`,
    `0x02BE`, nine `0x0300`; the ninth result is `0x00nn`.
- **Rate**: fixed by AN126, so the program writes `TICK_INT = 50` itself (1
  us at 50 MHz); **the host must not**. Another board clock: change `US`.
- **Timing**: AN126 table 2, standard speed, every edge deadline-latched
  and so exact to the clock: write 1 low 6 us, write 0 low 60 us, slots
  70 us apart inside a byte (recovery 10 us after a write 0, 64 after a
  write 1), reset low 480 us, presence sampled 70 us after the release and
  the next slot at least 490 us after it (J = 410 plus the 10 us
  recovery; 519 in the READ ROM test, where the host sends the next
  command). One subroutine makes every slot: fall, level at 6 us
  (released for a 1 or a read), sample by `SHI` (into SR and the CRC),
  release at 60 us. The one
  departure from AN126 is the read sample: E = 8, not 9. AN126's sample
  at 15.0 us is where the DS18B20's guarantee (tRDV) ends, and Loom's
  sample sees the line 2 to 5 clocks after its deadline (one slot after
  the `WAITD`, through the synchroniser), so E = 9 would be up to 0.1 us
  late; at E = 8 it is 14.04 to 14.10 us after the fall.
- **The search**: AN187's algorithm with the ID in r0..r3 (the word being
  searched in r0, the previous pass's bit consumed from its bottom while
  the new bit enters SR through the direction slot's `SHI`), LastDiscrepancy
  in r4, last_zero in r5, the bit number in r6. Each bit is two read slots
  and a write slot, 210 us; a pass is about 15 ms. The CRC unit sees exactly
  the 64 direction bits, so its residue is the ID's CRC check.
- **The first version** re-anchored with `SETD 1` after `POP`: a staged
  write lands on the thread's next deadline whatever set it (SEMANTICS
  6.10), and the slot's fall, staged before that tick, landed on it ten
  ticks early (a 490 us reset pulse). `SETD 0` sets a deadline that is
  already reached, so the fall lands on the `WAITD` meant for it.
- **Weaker than a dedicated master** (DS2482 and the like): no overdrive,
  no strong pull-up for parasite-powered parts, no active pull-up for long
  lines, a fixed 1 us grid (the read sample is 14 us, not adjustable), and
  a host that must pop the search reports (the search waits while OUTQ is
  full; the line idles high meanwhile).

## onewire_device.loom: a DS18B20-style 1-Wire device

- **Written** 2026-10-11, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the
  open-drain BIDIR pin (I2C), `WAITP` and the timed waits, `SHO`/`SHI` with
  `BE_PINS` pointing both ways at the one pin (built for the serial
  protocols), the CRC unit (CAN, USB) for the scratchpad's CRC-8, and
  `LD`/`ST` (slice B, built for the EEPROM) for the ID and the scratchpad.
  What only the firmware does: the slot protocol, reset detection, the
  presence pulse, the ROM and function commands and the search's bit,
  complement and compare.
- **Pin**: OW = BIDIR1, open drain. With `onewire_master.loom` on BIDIR0
  (thread 0) the board joins the two pins into one line: two threads never
  share a pin.
- **Host words** (thread 1): at start, the ID as four words, bits 15:0
  first (family code 0x28 in 7:0 of the first; sent as given, a corrupt CRC
  included), then scratchpad bytes 0..7 as four words, byte 2k in bits 7:0.
  They are stored at 0x0F8..0x0FF, where the host may rewrite them while the
  thread is halted. The device stays off the line until all eight are in.
  After each WRITE SCRATCHPAD it pushes `{TL, TH}` (TH in 7:0) and the
  configuration byte, and keeps the three bytes as scratchpad bytes 2..4.
- **Commands**: READ ROM, MATCH ROM (silent until the next reset for
  another ID), SKIP ROM, SEARCH ROM (the bit, its complement, then the
  master's choice; a different choice drops the device out); then READ
  SCRATCHPAD (bytes 0..7 through `SHO` with the CRC unit on, then the CRC
  as byte 8; after it the line stays high) and WRITE SCRATCHPAD. Any other
  command: silent until the next reset.
- **Rate**: fixed by the datasheet, the program writes `TICK_INT = 50`
  itself; the host must not.
- **Timing**, from L, the moment the device sees the line low (a few slots
  after the master's fall F; times in 1 us ticks from a `SETD 0` at L, so
  up to one tick short): write slots sampled by `SHI` at L + 30 (window
  15..60); in a read slot a 0 driven by `SHO` one slot after L and
  released at L + 30 (measured against the AN126 master: 0.16 us and 29.28
  us after F, against 15 us valid and 60 us released); a low still there at
  L + 240 is a reset (slots are at most 120 us, resets at least 480), and
  the presence pulse follows its rise after 30 us and lasts 120 (measured
  29.28 us high, 120.0 us low, against 15..60 and 60..240). Every slot starts with `WAITP OW, 0`, not `WAITE`, so a low that
  began while the device was busy between bytes is still caught while it
  lasts, and ends with `WAITP OW, 1, T`, whose timeout is the reset test.
- **Weaker than a DS18B20**: no temperature conversion (CONVERT T is
  ignored: the host supplies the scratchpad), no ALARM SEARCH, COPY or
  RECALL, no parasite power; the configuration byte is kept as written
  (a DS18B20 keeps bits 6:5 only); and the report to the host is a blocking
  `PUSH`, so with OUTQ full the device misses the master's slots.

**Tests.** `tools/tests/test_fw_onewire.py` with `tools.protomodels.onewire`: a
`OneWireBus` (the wired AND of the chip's open-drain pads, joined when there
are two, with the bench pull-up), `Ds18b20` devices (each with its own ID
and scratchpad, written from the datasheet: it samples each write slot at
both ends of the 15..60 us window and records a bit that differs, and holds
a read 0 for exactly the guaranteed 15 us, so a late master sample reads a
1) and `OneWireMaster` (AN126's delays, AN187's search; it measures the
presence pulse and watches every bit a device drives). Every low pulse the
chip's master makes is held to AN126 to the clock and to the datasheet's
windows; every 0 the device sends is measured from the master's fall. The
golden model is built with `FIFO`, `BE`, `SETPD` (and `DMEM` for the
device) and the 512-word memory. 1-Wire at standard speed is slow for a
simulator (a reset is 48000 clocks, a byte 28000, a search pass 750000;
the golden model runs these programs at about 16000 clocks a second and
Icarus at about 6400), so:

- at the real rate run the resets and presence pulses, both READ ROMs, the
  master's search faults (no presence, nobody answering, a shorted line:
  the read slots of the search, at the real rate) and the device against a
  master at the edges of the datasheet's windows. The RTL set is four of
  them: `test_master_reset_and_presence`, `test_master_read_rom_of_one_device`,
  `test_device_presence_pulse`, `test_device_presence_and_read_rom`, about
  17.8 million ns of simulation (2 min 20 s on an idle laptop);
- the searches (1, 2, 3 and 8 devices, and a corrupt ROM CRC), the
  scratchpad scenarios of both programs and the two programs together run
  on a time-scaled build: the same source with `US = 10` instead of 50, so
  every interval is the same number of ticks and one fifth as many clocks
  (the deadline checker proves both programs at that tick), against models
  clocked at 10 MHz. They test the protocol and the search order; the
  timing to the clock is the real-rate scenarios' job.

`test_model_*` check the reference models against each other with no chip
(`OneWireBus.run_alone`): the catalogue CRC-8/MAXIM check value, and the
reference master's AN187 search over five reference devices.

## lin_master.loom: LIN master

- **Written** 2026-10-11, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): LIN, the single-wire bus of
  car body electronics. Hardware reused: the M2 core (pins, deadlines, the
  FIFOs) and `LD`/`ST` of slice B, built for the I2C EEPROM's array and
  USB's descriptors, here the frame as it goes on the bus. No hardware
  knows LIN: the break, the PID parity, the checksum's end-around carry,
  the read-back bit check and the response timeout are firmware.
- **What it does**: a LIN 2.2A / ISO 17987 master for a transceiver such as
  the TJA1021 (TX = OUT0 to its TXD, RX = IN0 from its RXD). Per frame: a
  break of 13 bits (208 to 209 ticks of a sixteenth of a bit), a one-bit
  delimiter, the sync byte 0x55, the protected identifier (P0 and P1
  worked out with `PAR`), then either its own response (1 to 8 data bytes
  and the checksum) or a slave's response, read and checked. Every bit it
  sends is read back from RX at its middle; a mismatch is a bit error.
- **Host command** (push to thread 0): `{N - 1 in 15:13, PUB in 12, ID in
  5:0}`, then for PUB the N data bytes, one per word in 7:0.
- **Result** (pop thread 0): a status word, then n words of one byte each:
  the bytes on the bus after the PID (data, then checksum), what the
  master sent or what the slave sent. Status: bits 7:4 n (N + 1 for a whole
  response, 0 for none), bit 0 checksum error, bit 1 no response, bit 2 bit
  error, bit 3 framing error.
- **Checksum**: enhanced (the PID and the data) except for the diagnostic
  frames 0x3C and 0x3D (classic), worked out with `ADD` and the carry folded
  back by hand; a response is checked by summing the data and the checksum,
  which must give 0xFF.
- **Rate**: sixteen ticks a bit, set by the host (M2 convention): 19200
  bit/s is TICK 162 + 195/256, 10417 is TICK 300, 9600 is TICK 325 +
  133/256.
- **Reading a slave**: every byte is sampled from its own start edge (`SETD
  0` on the edge, then `WAITD 8` and `WAITD 16`), 7/16 to 1/2 of a bit into
  each bit plus the latency (measured at 256 clocks a bit: 7 to 11 clocks
  after mid-bit), so a slave within the 2 % a synchronised node may be off is
  read whole, however late it starts (tested at +-2 %). The response
  deadline is TResponse_max = 1.4 x 10 (N + 1) bit times: byte j must start
  by 4 (N + 1) + 10 j bit times after the header, or the response cannot
  end in time; a late or missing byte gives "no response" and the bytes
  that did come.
- **Memory**: 128 words, all of thread 0's quarter, and the frame (sync,
  PID, data, checksum, one byte per word) in 11 words at 0x1F5..0x1FF, the
  top of thread 3's quarter, through `LD`/`ST`: threads 1 and 2 may run
  other programs (the LIN slave on thread 1, say), thread 3 must not.
- **Not done**: schedule tables (the host sends each frame), sleep and
  wake-up, the diagnostic transport layer, collision handling of
  event-triggered frames.

## lin_slave.loom: LIN slave with automatic bit rate

- **Written** 2026-10-11, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Loom has no baud-rate
  detector: the slave times the bus with timed waits and `NOW` and writes
  its own `TICK_INT`, the divider built so that the host could pick a
  rate, from what it measured: clock recovery in firmware. `LD`/`ST` of
  slice B (built for the I2C EEPROM) hold its table.
- **What it does**: a LIN slave that does not know the bus rate. It finds
  each break, measures the master's bit time on the sync byte that follows
  and writes its own `TICK_INT` from it, checks the protected identifier's
  parity, and publishes or subscribes according to a table the host gives
  at start. Pins TX = OUT0, RX = IN0 (OUT1, IN1 beside the master).
- **Host command** (push to thread 0, once, before the first header): c
  (0 .. 8), then c entries: a header `{N - 1 in 15:13, PUB in 12, ID in
  5:0}` and, for PUB, the N data bytes one per word. The slave works out
  each checksum (enhanced, or classic for 0x3C and 0x3D) and keeps the
  table, eight entries of ten words, at 0x180..0x1CF through `LD`/`ST`.
- **Result** (pop thread 0): per header with a good sync whose identifier
  is in the table, or whose PID parity is wrong: a status (bits 7:0 the
  PID as received, 11:8 n, bit 12 published, bit 13 checksum error, bit 14
  parity error, the frame ignored), the bit time measured in clocks, then
  the n bytes received of a subscribed frame (data and checksum). The
  report waits for room in OUTQ between frames.
- **Rate**: any from 763 bit/s up; tested against a master at 9600, 10417
  and 19200 bit/s with its clock 14 % slow, exact and 14 % fast, and at 100
  kbit/s. The program writes `TICK_INT` and `TICK_FRAC`; the host must not.
- **Finding the break**: on a 32-clock tick the slave times every falling
  edge and the rise after it. A low run D followed by five falling edges
  e1 .. e5 is a header when the four intervals are a sync byte's (2 bits
  each, the first one i1, the others within i1/8 of it, e1's low run half
  of i1) and 2 D >= 11 i1: a break of at least 11 of the bits the sync
  measures, whatever the rate. The checks run edge by edge and the first
  that fails makes the low run just timed the new candidate, so a break
  that starts while a false candidate is checked is not lost. Data cannot
  pass: no byte has a low run longer than 9 bits.
- **Clock recovery**: e5 - e1 is 8 bit times, n ticks of 32 clocks, so a
  half-bit is 2 n clocks: `TICK_INT = 2 n`, `TICK_FRAC = 0`. Each edge is
  read 6 to 9 clocks after the pad changed and rounded down to the tick, so
  32 n is within 35 clocks of the true 8 bit times: the half-bit within
  2.2 clocks, 0.18 % at 20 kbit/s and 0.08 % at 9600 bit/s against the 2 %
  a synchronised slave may be off (F_TOL_SYNC as the model reads LIN 2.2A;
  see the spec questions, LIN 1). Measured: the reported bit
  time within 0.2 % of the master's in every test.
- **Bytes**: each byte received restarts the tick grid on its start edge
  (a `TICK_INT` write clears the accumulator, SEMANTICS 4) and is sampled
  on the half-bit ticks: measured 14 to 21 clocks after the middle of each
  bit, at 19200 bit/s and at 100 kbit/s. Each byte sent keeps the grid of
  its start bit, every edge two slots after its tick.
- **Weaker than a peripheral**: a LIN controller with a baud-rate detector
  times the sync with its full clock; here the slot grid and the 32-clock
  tick bound the error to 35 clocks, still eleven times inside the
  tolerance at 20 kbit/s. The slave cannot change its published data while
  it runs (the table is given once), does not read back its own bits, and
  a break longer than 0x7FFF ticks (21 bit times at 1 kbit/s) is not seen.
- **Memory**: 218 words, 90 of them in the next quarter (beside the master:
  0x080..0x159), and the 80-word table. With `lin_master` on thread 0:
  threads 2 and 3 must not be started.

**Tests.** `tools/tests/test_fw_lin.py` runs both programs against
`tools.protomodels.lin`: `LinBus` (the wired AND of the chip's TX pins and
the model nodes, seen by the chip's RX pins one clock later),
`LinMasterNode` (a master with its own clock, a settable break and
delimiter, a spoiled parity or checksum on request), `LinSlaveNode` (a
slave with a table, a spoiled checksum or silence on request) and
`LinSniffer`; every node decodes each byte with its edges, so the tests
measure the chip's pins against the specification. It builds the model
with `FIFO` and `DMEM` and the 512-word memory. On the RTL it runs six
scenarios (the two programs together on one bus, the master's own frame,
no response, a slave's checksum error, a bit error, and the slave
ignoring a bad parity); the other 24 are `model_only`, each with its
reason: the LIN-rate cases (150,000 to 600,000 clocks a frame) and those
whose code paths the six already cover.

## hdlc_loopback.loom: HDLC transmitter and receiver

Written on 2026-10-11, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Nothing in Loom was built for
HDLC. The program reuses four things built for other protocols:

- the bit engine's NRZI encoder and decoder (SEMANTICS 6.9.1, `ENC = 1`),
  built for USB, where 0 is a transition, the same convention SDLC and
  AX.25 use;
- the CRC unit (6.9), built for USB's CRC16, CAN's CRC15 and CRC-8, here
  carrying the FCS-16 (`CRC_POLY 0x1021`, `CRC_INIT 0xFFFF`);
- `LD`/`ST` (6.11), built for the EEPROM and USB programs, here holding the
  frame buffers;
- the tick restart on a `TICK_INT` write (SEMANTICS 4), which CAN and USB
  use to re-phase a receiver, here applied on every line transition.

The firmware does one thing no hardware does: zero-bit insertion and
deletion. The engine's stuffing hardware knows USB's rule (a 0 after six 1s)
and CAN's (the opposite bit after five equal bits). HDLC inserts a 0 after
five 1s, so the engine runs with `STUFF = 0` and the firmware counts the 1s,
sends and removes the stuff bits, and finds flags and aborts.

- **Pins**: TX = OUT0 (push-pull, NRZI line), RX = IN0. For the loopback,
  wire OUT0 to IN0, or let any HDLC/NRZI sender at the same rate drive IN0.
  Thread 0 sends and thread 1 receives every frame on RX. Start threads 0
  and 1 only, because the buffers occupy the other two quarters.
- **One program, two threads**: the transmitter and receiver share the
  constants, the memory map and the rate set-up, and each needs one thread.
  Splitting them would gain nothing, and 279 words fit with room to spare.
  Thread 0's code takes 0x000-0x07E. Thread 1's code takes 0x080-0x0E6,
  plus a 49-word report block at 0x148-0x178, which the report path does
  not need to fit inside thread 1's quarter. The block sits in free words
  between the TX buffer (0x100, at most 65 words) and the RX buffer (0x180,
  128 words).
- **Frame** (ISO/IEC 13239): flag 0x7E, address, control, 0 to N
  information octets, FCS-16, flag. Every octet goes least significant bit
  first. FCS-16 is x^16 + x^12 + x^5 + 1 with the register preset to all
  ones, fed the bits in transmission order; the ones complement is sent,
  x^15 coefficient first. This is RFC 1662's `fcs16` in non-reflected
  form: in engine terms it is the MSB-first serial CRC (6.9) fed in line
  order, with the result sent as `REV(~CRC)` because SR is LSB first. A
  good frame leaves 0x1D0F in the receiver's register (0xF0B8 reflected).
  Between the opening and closing flags, every five 1s are followed by a 0.
  The line is NRZI: a 0 toggles it.
- **Idle and abort**: the transmitter idles with flags back to back, not
  marks. An abort is eight 1s followed by flags. The receiver also accepts
  a sender that idles with marks (a still line): its hunt finds each
  opening flag.
- **Host command** (push to thread 0): a word `{ABORT bit 15, n bits 6:0}`
  with n = 0..127 information octets (N = 127, set by the 128-word TX
  buffer; bits 14:7 are ignored). Next comes `{control 15:8, address 7:0}`, then (n + 1) / 2 words
  of information with the first octet in 7:0. `ABORT` sends the frame up to
  the end of its information, then eight 1s instead of the FCS and closing
  flag. Thread 0 collects a frame into its buffer while it sends idle flags,
  one word per bit, each `POP` guarded by a `WAITB INQ_NE, T` that
  completed on its condition (the two `.bounded` declarations). The frame
  starts two flags after its last word is in: one idle flag, then the
  opening flag. A slow host therefore delays a frame but never breaks it.
- **Result** (pop thread 1): per frame, a status word, then (m + 1) / 2
  words of octets, first octet in 7:0 (an odd last octet has 15:8 = 0).
  Status bits 8:0 hold m, the octets delivered (address, control,
  information; the FCS is not delivered). Bit 15 is bad FCS (the octets are
  still delivered), bit 14 abort, bit 13 too long (more than 256 octets
  between the flags, FCS included, reported as soon as the buffer is full),
  and bit 12 not a whole number of octets. With bits 14, 13 or 12, m = 0.
  All four clear means a good frame. Fewer than 32 bits between two flags
  (the idle flags themselves) is not a frame and gives no report, as ISO/IEC
  13239 has it. Thread 1 pushes a report after the closing flag and hunts
  for the next flag once the report is out, so the host must pop each
  report before the next frame ends.
- **Rate**: the host writes `TICK_INT` of both threads before `RUN` (the M2
  convention). Thread 0 ticks once per bit and thread 1 eight times per bit.
  At 64 kbit/s that is thread 0 TICK 781 + 64/256 and thread 1 TICK
  97 + 168/256. The checker proves thread 0 at 64 clocks per bit
  (781 kbit/s) and thread 1 at 19 clocks per tick (152 clocks per bit,
  329 kbit/s). The receiver sets the loopback rate, so 329 kbit/s (thread 0
  TICK 152, thread 1 TICK 19) is the fastest tested.
- **Stuff bits stay out of the CRC by construction.** A stuff 0 is a line
  transition that never passes through `SHO`/`SHI`, so it never enters SR,
  `CNT` or the CRC, and nothing has to be saved or restored. The transmitter
  reads the line level with `JP` before the tick, then after the tick does
  `SETP` of its complement (the edge comes one slot after the tick, like an
  `SHO` edge). It then writes `CSRW BE_CFG` with `INV` equal to the new
  level: the write clears `LVL` (6.9.1), and with `INV` set this way,
  `LVL = 0` is the line as it now stands, so the encoder continues from
  there. The receiver sees the stuff 0 as an edge in its window after five
  1s. It does not shift that bit in; it reads the level at the sample point
  and writes `BE_CFG` with `INV` equal to it, which puts the decoder's
  `LVL` back in step with the line. The cost is four slots of the stuff
  bit's own tick on the transmit side (`SETP`, `CSRW`, a branch and the
  count of the bit before) and one `BE_CFG` write on the receive side, with
  both `BE_CFG` values held in registers. The CRC itself costs nothing.
- **Why 64 and 19 clocks**: thread 0's per-bit loop (`WAITD 1; SHO;` the
  ones count from a copy of SR in C, and the frame's bit counter) is six
  slots. Its worst interval is 16 slots (64 clocks, 0 slack): the bit after
  a word boundary that also ends the data and enters the FCS (`STCRC`,
  `NOT`, `REV`, `LDSR`, `CNT` reload) or the abort. Thread 1 has three
  ticks between a sample and the next window. Its longest path (a 0 that
  completes a word: `STCRC`, `SHI`, `ST`, the pointer and the overflow test)
  is 12 slots, 48 clocks against a budget of 57 at TICK 19. The 0-slack
  pairs on thread 1 are the `SETD 0; WAITD 1` of a 1 bit, which the checker
  proves with one slot against one tick. The real constraint there is that
  `SETD` lands within the timeout's tick, which needs T >= 12 clocks.
- **Transmit timing** (measured on OUT0 in loopback, golden model): at TICK
  152 every edge is exactly on the 152-clock grid. At 64 kbit/s every edge
  is within -3..0 clocks of the 781.25-clock grid, as SEMANTICS 2 allows for
  a fractional tick. The reference model decodes every frame Loom sends,
  with each stuff bit where ISO/IEC 13239 puts it.
- **Receive timing and clock recovery**: thread 1 re-phases on every
  transition of the line, which in NRZI means every 0. It looks for the
  edge in a window from 3 to 7 ticks after the last sample
  (`WAITE RX, ANY, T`). When the edge comes, it rewrites `TICK_INT`
  (`ACC <= 0`) and samples 3 ticks later; with the detection latency that is
  about mid-bit. When no edge comes, the bit is a 1, sampled 8 ticks after
  the last. HDLC guarantees a transition at least every seventh bit (the
  stuff bit after five 1s, or a flag's six 1s), so the recovered clock only
  has to hold for seven bits. Measured samples fall at 47 % of the bit at
  329 kbit/s and 39-40 % at 64 kbit/s. Tolerance to a sender's clock
  offset, measured on the golden model with random and stuff-heavy frames:
  -4 % to +1.75 % at 329 kbit/s (fails at -5 % and +2 %), and -3 % to +3 %
  at 64 kbit/s (fails at +-4 %). The tests run inside those limits: +1 % on
  the RTL, +1.5 % and -3 % at 329 kbit/s, and +-2.5 % at 64 kbit/s on the
  model. The asymmetry at 329 kbit/s (the fast side is tighter) was
  measured, not analysed; the cause is not established here.
- **Not done, and weaker than a dedicated HDLC controller**:
  - One frame in flight each way, and no shared flags. The transmitter
    always puts an idle flag between a closing flag and the next opening
    flag. After a report the receiver hunts for a whole new flag, so a
    sender that uses one flag to close a frame and open the next (which
    ISO/IEC 13239 permits) loses the frame after it (not tested). The host must
    also pop each report before the next frame ends.
  - N = 127 information octets to send; the receiver takes up to 256
    octets (FCS included) before reporting too long.
  - FCS-16 only (no FCS-32), no address recognition (every frame is
    reported), and no frames that are not a whole number of octets
    (reported as such, with no data).
  - Asynchronous clock recovery from NRZI transitions only. There is no
    separate receive clock pin as a synchronous serial port would have.
    329 kbit/s is far below the rates of a hardware HDLC controller.
  - Bits 14:7 of the transmit command are ignored, not checked.
- **PHY-GL-SDF candidate**: `test_loopback_fcs_check_vector`. It is one
  frame, "123456789" (address '1', control '2', information "3456789"),
  through the wire loopback at 329 kbit/s: 1.41 ms, about 70 k clocks. It
  exercises the NRZI encoder and decoder, the FCS on the CRC unit and the
  per-edge `TICK_INT` re-phase, and checks RFC 1662's check value 0x906E on
  the line. It has no stuff bit (no run of 1s is longer than three). If the
  gate-level run can afford about 147 k clocks,
  `test_loopback_short_and_stuff_heavy_frames` adds the stuff-bit path
  (`SETP` and the `BE_CFG` write) on both sides.

## wiegand_reader.loom: a Wiegand card reader

Written on 2026-10-28, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Wiegand is the interface
between access-control card readers and door controllers: two
open-collector lines, idle high; a 0 is a low pulse on D0, a 1 a low pulse
on D1, never both at once. SIA AC-01 (1996) gives a pulse width of 20 to
100 us and an interval of 200 us to 20 ms (as quoted by US patent
8,943,562 and by Suprema's BioStar 2 note; the standard itself was not
reachable, see `tools/protomodels/wiegand.py`).

Nothing in Loom was built for Wiegand. The reader uses the open-drain BIDIR
pins built for I2C, the deadline-latched `SETP ... D` built for ws2812's
clock-exact edges, and a `WAITD 1` loop that counts the host's width and
interval in ticks. What the firmware does that no hardware does: the line
per bit, the pulse and interval timing, the frame layout, and the two
parities of the 26-bit format, computed with `PAR`.

- **Host commands** (push to thread 0): bits 15:13 the kind, 12:0 a value.
  0 FRAME, N = 1 to 48, then ceil(N/16) words of the frame, right-aligned,
  most significant word first; 1 CARD26, then the facility code and the card
  number (the program adds both parities); 2 WIDTH, PW in ticks; 3 PERIOD,
  IV in ticks, fall to fall (PW < IV; reset values 10 and 200); 4 GAP, hold
  the lines idle for v ticks; 5 to 7 ignored.
- **Results**: none.
- **Timing**: every fall and release is a staged write landing on a
  deadline, so each width is PW ticks and each interval IV ticks to the
  clock (the tests check every pulse). Every deadline pair is proved at a
  tick of 100 clocks or more; worst slack 4 clocks, on the path from a
  release through the next bit's selection to the first tick of the
  interval.
- **Weaker than a peripheral**: widths and intervals are whole ticks; at
  the suggested 5 us tick that is a 5 us step, finer than SIA's windows
  need. N is at most 48 (three words in registers); INQ is four deep, so a
  48-bit frame is the whole queue.

## wiegand_panel.loom: a Wiegand door controller

Written on 2026-10-28, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Loom has no pulse counter on two
pins and no inter-frame timeout in hardware. The panel uses the timed
waits built for the PS/2 and I2C timeouts (`WAITP ... T` against `SETD`)
for the glitch threshold and the stuck-line limit, the tick restart built
for the UART, CAN and Manchester receivers (a `CSRW TICK_INT` at every
fall, so the threshold is measured from the fall), and `NOW` compared in
firmware for the inter-frame timeout, which is longer than `SETD`'s 255
ticks. What the firmware does that no hardware does: watching two lines at
once (no wait instruction watches two pins, so a 6-slot poll), counting,
ending the frame, the glitch and both-low checks and the 26-bit parity.

- **Set-up**: optionally one word pushed before RUN, the timeout END in
  ticks (default 5000, 25 ms at a 5 us tick, past SIA's 20 ms).
- **Results** (pop thread 0): per frame a status word, bits 7:0 N, 8 P26
  (N = 26, parities checked), 9 PERR, 10 GLITCH (a pulse under 2 ticks
  ignored), 11 BOTH (both lines low: that pulse not counted), 12 LONG (a
  pulse of 255 ticks: the frame ends), 13 OVER (N > 48); then ceil(min(N,
  48)/16) words of the bits in the reader's layout.
- **Thresholds measured** (model, 5 MHz, tick 25): a pulse of 68 clocks
  rejected, 70 accepted for one alignment; in general under 2 ticks
  always rejected, over 2 ticks plus 30 clocks always accepted (10.6 us at
  50 MHz and a 5 us tick, against SIA's 20 us minimum).
- **Weaker than a peripheral**: a fall is seen 2 to 26 clocks after the
  pad; both lines low at once is checked at the fall, at the threshold and
  at the release of each pulse, not continuously; OUTQ holds one frame of
  48 bits or fewer, so the host reads each frame before the next one ends.

**Tests.** `tools/tests/test_fw_wiegand.py` (L3), on the model under pytest and on the
RTL under cocotb (`LOOM_FW_ONLY=test_fw_wiegand`). The RTL runs at a 5 MHz
test clock: the reader's tick 100 (20 us), the panel's 25 (5 us), SIA's
shortest interval (200 us) and a host-set 500 us timeout, so a 26-bit frame
is 26,000 clocks; the 50 MHz bodies and the 20 ms intervals are
`model_only`.

**PHY-GL-SDF candidate**: `test_reader_sends_a_26_bit_card_with_exact_pulses`
(RTL; 26 latched falls and releases on two open-drain pads, each edge
checked to the clock, about 30,000 clocks).

## dmx_controller.loom: DMX512 controller

- **Written** 2026-10-28, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): DMX512 (ANSI E1.11, USITT
  DMX512-A), the stage-lighting bus. Hardware reused: the M2 core (pins,
  deadlines, the FIFOs) and the bit engine's shift register in manual mode
  (`SHO`, `CNT`), built for the synchronous serial programs and for USB's
  and CAN's encoders, here shifting out an eleven-bit 8N2 slot in one
  `LDSR` and the three-slot loop `WAITD 1; SHO; BNZ`. No hardware knows
  DMX: the break, the mark after break, the second stop bit, the framing
  of up to 513 slots and the minimum break-to-break time are firmware.
- **What it does**: a DMX512 transmitter for one universe on one pin (TX
  = OUT0 to an RS-485 driver's DI, 1 = mark). Per packet: a break, a mark
  after break, the start code and n slots, each 8N2 LSB first.
- **Host command** (push to thread 0): the start code (bits 7:0), n (1 to
  512; 0 sends the start code alone, more than 512 is sent as 512), then
  the n slots, one per word in 7:0. Nothing comes back.
- **Timing**, from E1.11's transmit column, all exact: every pin write is
  the instruction after the `WAITD` that times it, so every edge lands the
  same few clocks after its tick. Break 44 bits (176 us, the typical value;
  the minimum is 92), MAB 4 bits (16 us; min 12), slots back to back (mark
  between slots 0) while INQ has a word, at least one bit of mark before
  break, and break to break at least 302 bits (1208 us; min 1204): a short
  packet is padded with mark before break, which the program times from
  the last break's tick with `NOW` and a `CSRW TD`.
- **A late host**: after each slot's second stop bit a non-blocking
  `WAITB INQ_NE, T` decides. With a word queued the next start bit follows
  at once; with INQ empty the line stays at mark (E1.11 allows a mark
  between slots up to 1 s) and `SETD 1; WAITD 1` starts the slot on the
  second tick boundary after the word arrives, so the stop bits stay whole
  and the gap is whole bits. INQ's four words are 176 us of slack. Keeping
  each gap and the refresh (a break at least once a second) within E1.11's
  limits is the host's part.
- **Rate**: one tick a bit, TICK 200 at 50 MHz: 4.000 us, against E1.11's
  3.92 to 4.08 us.
- **Memory**: 60 words of thread 0's quarter; no data memory. Runs beside
  `dmx_fixture` (tested with the controller on thread 1).
- **Measured** (model and RTL): break 8800 clocks, MAB 800, every slot
  edge on the 200-clock grid of its start edge, mark between slots 0 for
  queued words and whole bits for a late host, break to break 60400 clocks
  for a short packet; a 512-slot packet (model) with every edge in E1.11's
  window.
- **Weaker than a dedicated controller**: the break and MAB are fixed
  (176 us and 16 us, inside the standard; changing them is two `.equ`s);
  no RDM (E1.20), which needs the line turned round.

## dmx_fixture.loom: DMX512 receiver for a fixture

- **Written** 2026-10-28, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the M2 core
  (pins, deadlines, timed waits, `NOW`, the FIFOs) and two words of data
  memory through `LD`/`ST` of slice B, built for the I2C EEPROM's array.
  Loom has no UART receiver and nothing that measures a pulse: finding a
  break by its length (`NOW` at both ends of every low run that covers a
  stop bit), checking the mark after break (a `WAITP ..., T` against a
  deadline set from the rise), sampling 8N2 slots, counting them and
  keeping the window are firmware.
- **What it does**: follows the universe on RX = IN0 (an RS-485
  receiver's RO), pushes the slots of its window as they come, and pushes
  a status pair when each packet ends.
- **Host command** (push to thread 0, once): A, the first slot of the
  window (1 to 512), and C, its length (0 to 513 - A).
- **Result** (pop thread 0), told apart by bits 15:14: a slot word (bits
  7:0 the value, bit 8 a framing error), then per packet S1 (bit 15; 7:0
  the start code, bit 8 its framing error, bit 9 MAB under 8 us, bit 10 a
  short break, bit 11 a word dropped for a full OUTQ, bit 12 no start
  code) and S2 (bit 14; 9:0 the slots received, 0 to 512; 13:10 framing
  errors, saturating at 15). A packet ends at its 512th slot, at the next
  break or at a short break; the window is pushed for every start code,
  and S1 says which.
- **Why live pushes**: 512 slots are 256 words packed, half the whole
  memory, and OUTQ holds four words. So the fixture keeps no buffer: each
  window slot is pushed in its first stop bit after a non-blocking test,
  and dropped (with bit 11) if OUTQ is full. The receiver never stalls, so
  it never loses the line; the host pops a word per 44 us while the window
  passes.
- **Timing**, against E1.11's receive column. Break: a low run of 175
  ticks (87.5 us) or more, so 88 us is always taken and under about 86.5
  us never; 84 ticks (10.5 bits, more than any slot can be low) up to that
  is a short break, which ends the packet; the fixture then waits for a
  real break. MAB: a deadline 15 ticks after the rise; a start bit before
  it sets bit 9, so 8 us always passes and about 7.1 us may. Slots: as
  `uart_rx`, a level wait for the start bit, `SETD 0` on its edge, samples
  4 ticks in and 8 apart (-13 to +12 clocks of mid-bit at 200 clocks a
  bit, plus 0.19 bit of drift by the stop bit at +-2 %).
- **Rate**: eight ticks a bit, TICK 25 at 50 MHz.
- **Memory**: 127 words of thread 0's quarter, and the window (A - 1, C)
  in 2 words at 0x0FE..0x0FF, the top of thread 1's quarter, where one
  `LDI` reaches them; written before they are read, so not in the image.
  A program on thread 1 must leave them (`dmx_controller` does).
- **Weaker than a dedicated receiver**: a framing error is decided on the
  first stop bit only (the slot is booked in the second); a break that
  starts after a high data bit inside a slot gives a framing error and is
  missed unless the line rises and falls again; a low run over 2^15 ticks
  (16 ms) wraps `NOW`; a MAB under about 3 us (flagged) may end while the
  last report is still going out, and the start code is then sampled late;
  break-to-break time is not checked; a packet followed by silence is
  reported only at the next break.

**PHY-GL-SDF candidates**:

- `dmx_controller`: `test_controller_sends_short_packets_timed_to_e111`
  (two short packets, 2.23 ms of simulated time, 111,000 clocks with the
  host traffic; every edge of the break, MAB
  and slots on its exact clock, and the break-to-break padding).
- `dmx_fixture`: `test_fixture_keeps_its_window_and_reports_each_packet`
  (one five-slot packet and the next break, 1.44 ms, 72,000 clocks).

## DShot: dshot_tx.loom and dshot_bidir.loom

Two programs written on 2026-10-28, after the hardware was complete (D-032),
for a protocol Loom was not designed for (D-035): DShot, the digital
throttle protocol flight controllers use to command drone motor ESCs. DShot
has no formal standard; every figure comes from a named source (Betaflight's
`dshot_dpwm.h`, `dshot.c` and `decodeTelemetryPacket`, Bluejay's
`DShot.asm`, and brushlesswhoop's "DSHOT - the missing Handbook"), cited in
`tools/protomodels/dshot.py`. Nothing in Loom was built for DShot: there is
no PWM, no pulse-width encoder and no GCR decoder.

- The **transmitter** (`dshot_tx`) makes every pulse with the
  deadline-latched pin write (`SETP pin, v, D`, SEMANTICS 6.10, D-016),
  built so that WS2812 pulses land on the exact clock, on a fractional tick
  (`TICK_FRAC`, SEMANTICS 4), built for UART rates. A bit is 20 ticks, high
  for 7 (a 0) or 14 (a 1), Betaflight's own `MOTOR_BIT_0/1` and
  `MOTOR_BITLENGTH`, so every edge is an exact tick count apart.
- The **bidirectional** version (`dshot_bidir`) inverts the line and the
  checksum, releases the line after the frame and receives the ESC's eRPM
  telemetry with two more pieces of hardware built for other jobs: the bit
  engine's NRZI decoder (SEMANTICS 6.9.1, built for USB), which undoes the
  telemetry's line code (GCR's "a 1 is a level change" is USB's NRZI with
  the sense of the bit inverted), and the instruction memory read as data
  (`LD`, SEMANTICS 6.11, built for device emulation) for the 5b/4b table.
- What the firmware does that no hardware does: the pulse-width coding,
  the 4-bit checksum (inverted for bidirectional), the frame, the steady
  repeat stream an ESC needs to stay armed, the turnaround and reply
  window, mid-bit sampling at 5/4 of the bit rate, the 5b/4b decode, the
  telemetry checksum, and an exact frame grid kept across the reply.

## dshot_tx.loom: DShot600 / 300 / 150 transmitter

- **Host command** (push to thread 0):
  - a **frame word**, bit 15 = 0: bits 11:0 the packet `value << 1 |
    telemetry`, as Betaflight packs it (value 0 disarm, 1 to 47 special
    commands, 48 to 2047 throttle; bits 14:12 ignored). The program adds the
    checksum (`(v ^ v >> 4 ^ v >> 8) & 0xF`, Betaflight `prepareDshotPacket`).
  - an **interval word**, bit 15 = 1: bits 14:0 the frame interval I in bit
    periods, first rise to first rise (600 is 1 kHz at DShot600). I = 0, the
    reset value, is one-shot; a non-zero I below 19 is taken as 19 (16
    bits, at least one idle bit, two bits to fetch the next word, so the
    idle line between frames is at least three bits, against Betaflight's
    two).
- **Results**: none.
- **The repeat stream.** An ESC disarms without a steady stream, and a
  host's latency should not decide when frames go out. With I > 0 the
  program keeps an exact frame grid (frame n starts n x I bits after the
  first, to the tick) and, two bits before each start, takes at most one
  word from INQ: a frame word goes out at that start, an interval word
  changes I (0 stops the stream with the line low) and the last frame is
  repeated, an empty INQ repeats the last frame. A repeated frame has the
  telemetry bit cleared and its checksum recomputed, as Betaflight sends a
  telemetry request once. So the host sends `0x8000 | I` once and then
  frame words at its own pace. The INQ test is `WAITB INQ_NE, T` right
  after a deadline (the ws2812 idiom), so the `POP` it guards carries a
  `.bounded` declaration.
- **The edges.** Each bit starts with `SETP DOUT, 0, D` staged and lands
  its rise and fall with the next two `WAITD`s. The rise at a period
  boundary does not depend on the bit, so the program looks at the bit's
  value only after the rise has landed (`SHLI` into C), which makes the
  bit loop 18 words and its tightest interval the rise to the fall of a 0
  bit: 5 slots in 7 ticks (28 clocks at the 4-clock tick the schedule is
  proved for).
- **Rates.** DShot300 and DShot150 are the same program with the tick
  doubled and quadrupled. DShot1200 is not claimed: its tick would be about
  2 clocks.
- **Tests** (`tools/tests/test_fw_dshot.py`): frames across the range
  (0, 1, 47, 48, 1046 with and without telemetry, 1500, 2047) one-shot at
  48 and 50 MHz; the 40-bit stream with a frame replaced mid-stream and
  the stop (48 MHz on the RTL, 50 MHz on the model only); the 19-bit
  floor; DShot300 and DShot150 at 50 MHz and DShot300 at 48 MHz. All on
  the RTL as well, except where noted. `DshotRx` checks every
  high time and period against the windows (in bits: T0H 0.30 to 0.425,
  T1H 0.65 to 0.80, period 0.95 to 1.05, the span of Betaflight's and the
  handbook's nominals widened by one Betaflight timer unit; no source gives
  a tolerance, see the model), the 16 bits, Bluejay's frame-length
  criterion, the checksum and the two-bit idle gap; the test then checks
  every edge against the tick grid (exact at 48 MHz, within one clock at
  50 MHz) and the frame starts I bits apart to the tick.
- **PHY-GL-SDF candidate**: `test_tx_one_shot_frames_across_the_range`
  at 48 MHz (`board_600_48MHz`): eight frames, 37 k clocks with the
  program load (7.6 s of RTL), every edge exact
  to the clock, so a timing-annotated netlist that moves an edge by one
  clock fails it.

## dshot_bidir.loom: bidirectional DShot with eRPM telemetry

- **Host command**: as `dshot_tx` (frame word, interval word), except
  that the shortest interval is 20 bits: the fetch takes three bits here.
- **Results** (pop thread 0), one word per frame sent, in order: bits 11:0
  the telemetry value `eeem mmmm mmmm` (Betaflight's raw value: the eRPM
  period is `m << e` us, or an Extended DShot Telemetry type and value),
  or `0x8001` no reply in the window, `0x8002` a 5-bit code that is not
  GCR, `0x8003` a checksum whose four nibbles do not XOR to 0xF. With OUTQ
  full the word is dropped (`WAITB OUTQ_NF, T` guards a `.bounded` PUSH),
  so the stream never stalls on a slow host.
- **The frame** is `dshot_tx`'s inverted: the line idles high, each bit is
  a low pulse of 7 or 14 ticks, and the checksum is inverted (Betaflight
  `prepareDshotPacket` with telemetry on). The program drives BIDIR0
  push-pull only for the frame (`OEP DLINE, 1` just before the first
  fall) and releases it at the end of the 16th bit period; the board's
  pull-up holds it high between.
- **The reply** (Betaflight `decodeTelemetryPacket`, the handbook's "eRPM
  Transmission"): about 30 us after the frame the ESC drives 21 line bits
  at 5/4 of the bit rate, the first always a 0, each later one toggling the
  level for a GCR 1. One tick is 1/20 of a frame bit, so a reply bit is
  exactly 16 ticks. The first fall is found with `WAITP DLINE, 0, T` (a
  level, so it cannot fall between two slots) against a 36-bit window
  (60 us at DShot600; `CSRW TD`, since `SETD` reaches only 255 ticks); a
  `SETD` there starts the sampling grid and each bit is sampled 16 ticks
  after the last, the first about 1.5 reply bits after the fall. `SHI`
  with `BE_CFG.ENC = NRZI` decodes the line code: USB's NRZI gives
  `s = (level == previous level)`, the complement of the GCR bit, and the
  `BE_CFG` write before each reply sets the previous level to the reply's
  leading 0. Every fifth bit the last five bits of SR index the 5b/4b
  table: `LD r6, r6, gcr`, with the table at 0x001..0x017 right after the
  reset vector so that LD's 5-bit offset reaches it without a base
  register, and the complement folded into the table's order. A code that
  is not GCR is flagged and sampling goes on to the end of the reply, so
  the next frame never lands on the ESC's bits. Then the four nibbles must
  XOR to 0xF, and the value is pushed. The reply loop is 14 slots in a
  16-tick bit (64 clocks at the 4-clock tick): two slots of slack.
- **The frame grid** is kept across the reply: TD at the end of the 16th
  bit is saved with `CSRR`, the reply runs on its own deadlines, then
  `CSRW TD` puts it back and the gap loop's `WAITD`s on deadlines already
  passed complete at once, catching up to the grid. Two bits before a start
  the program checks that it is on time (`NOW - TD` below 8 ticks); if a
  reply ran into that point the grid slips instead of the frame breaking.
  It never slips for I of 72 bits or more, 54 when the replies come 30 us
  after the frame; 8 kHz at DShot600 is I = 75.
- **Weaker than a dedicated receiver**: the reply is sampled mid-bit on the
  program's own clock, as a UART does, while Betaflight times every edge.
  The ESC's clock error therefore accumulates over 20 bits: measured on the
  model in 0.5 % steps, the reply decodes with the ESC off by -1.5 % to
  +2.5 % at DShot600 (50 MHz) and -2.5 % to +2 % at DShot300, and the
  window takes replies 5 to 58 us after the frame. No source gives an ESC's
  clock accuracy (`QUESTIONS.md` item 5). Edge resynchronisation would need
  more than the two spare slots of a DShot600 reply bit.
- **Words**: 154, so the program runs 26 words into thread 1's quarter
  (to 0x099). The first-draft budget had the table, the receive loop and
  the transmit loop of `dshot_tx` in one quarter; it came to 150, with no
  feature that could go without weakening the protocol, and a split over
  two threads would have needed the host to set the tick of both.
- **Tests**: five telemetry values (stopped 0xFFF, eRPM periods with
  exponents 0 to 3, an EDT temperature frame) at DShot600 on 48 and 50 MHz
  boards (50 MHz on the RTL, 48 MHz on the model only) and three at
  DShot300; a bad checksum, a non-GCR code below the
  table (0x00) and inside it (0x1C), and a missing reply, each reported and
  followed by a good reply; a 100-bit stream whose frames stay exactly 100
  bits apart across the replies, with one word per frame (48 MHz on the
  RTL, 50 MHz on the model only); and (model only)
  reply delays of 20 and 40 us and ESC clocks at -1 % and +2 %. `DshotEsc`
  decodes the FC's frames with the same checked decoder, and the bench
  records any cycle where the line is driven both ways (none).
- **PHY-GL-SDF candidate**: `test_bidir_reply_errors` with `bad_code=0`:
  five frames on a 48 MHz board (exact edges), the turnaround, four
  replies and a timeout: 68 k clocks with the program load, 14 s of RTL.

## SENT (SAE J2716): sent_tx.loom and sent_rx.loom

The two run together, transmitter on thread 0 (0x000..0x06B) and receiver
on thread 1 (0x080..0x111). The receiver's 18 extra words take thread 2's
reset vector, so thread 2 stays idle; thread 3 keeps its quarter.

## sent_tx.loom: a SENT sensor transmitter

Written on 2026-11-02, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). SENT (Single Edge Nibble
Transmission, SAE J2716) is the one-wire link from automotive sensors to
their ECU: a frame is a 56-tick sync pulse, a status nibble, 1 to 6 data
nibbles, a CRC nibble and an optional pause pulse, each pulse the time
between two falling edges, a nibble 12 + value ticks, every pulse low for
at least 4 ticks first. The tick is 3 to 90 us. (The figures are J2716's
as the public descriptions give them; the standard itself was not
available, so every one is marked unchecked in
`tools/protomodels/sent.py`.)

Nothing in Loom was built for SENT. The transmitter uses the
deadline-latched `SETP ... D` built for ws2812's clock-exact edges (every
falling and rising edge lands on the exact clock edge of its tick), the
fractional tick divider built for UART rates (any SENT tick at any clock),
and the bit engine's CRC unit built for USB, CAN and HDLC, fed by `SHO`
with its output on a pin index no write reaches, so it computes the 4-bit
CRC and moves no pad. What the firmware does that no hardware does: the
pulse train, the nibble packing, the two CRC variants, the pause pulse and
the frame stream.

- **Host words** (push to thread 0): TICK_INT of one SENT tick; the layout
  (bits 2:0 the data nibbles N, bit 3 a pause pulse, bit 4 the legacy CRC,
  bits 15:8 TICK_FRAC); the pause length in ticks if bit 3. Then frames,
  nibbles in wire order four to a word: `0xSDDD` and, for N > 3, `0xDDD0`.
- **The stream.** Frames go back to back, as a sensor sends them. At each
  frame's end the next queued frame is taken; with INQ empty the last
  frame goes again, so the line never stops. A two-word frame whose second
  word is late is held while the old frame repeats.
- **The CRC.** J2716 writes it in table form, `c = T[c] ^ d` from seed
  0101; the engine adds the data before the shift. They agree when the
  engine starts from `5 * x^4 mod P = 3` (CRC_INIT 0x3000): after every data
  nibble the engine holds the recommended CRC (the data and one zero
  nibble), and the legacy CRC is the engine after N - 1 nibbles plus the
  last nibble, written back with `CSRW CRC`. The model computes both from
  the table, and a check over 36,000 random frames found them equal.
- **Timing.** One subroutine makes every pulse: rise L = 5 ticks after the
  fall, the next fall 12 + r4 ticks after it. All work between pulses runs
  in those 5 ticks, proved at 32 clocks a tick with 16 clocks to spare.
- **Weaker than a peripheral:** the low time is fixed at 5 ticks; the slow
  serial channel (bits 2 and 3 of the status nibble across 16 or 18
  frames) is left to the host, which writes the status nibble of every
  frame; a host that wants the short serial message pushes the 16 frames
  with those bits set. There is no constant-frame-length pause mode: the
  pause is the host's fixed length.
- **Wall clock:** first line 23:20, assembled clean 23:26, green on both
  backends 23:46 (model 23:41), on 2026-11-02.

## sent_rx.loom: a SENT receiver

Written on 2026-11-02 under the same terms. A SENT receiver cannot know the
tick in advance: J2716 lets the transmitter's clock be off by +-20 %, and
the receiver learns the tick from each sync pulse, rejecting a frame whose
sync differs from the one before by more than 1/64.

Nothing in Loom was built for SENT. The receiver time-stamps every falling
edge with `WAITE` (built for the I2C and PS/2 clock edges) and a read of
the `NOW` tick counter (built as the deadline timebase) running at 1/16 of
the nominal tick, and checks the CRC with the bit engine's CRC unit, as the
transmitter does. What the firmware does that no hardware does: the sync
search, the tick learnt from each sync, the division of every nibble by it
(Loom has no divider: a 4-step restoring division, `v = floor((56 P -
11.5 S) / S)`, about 32 slots), the nibble range, the 1/64 rule and both
CRC variants.

- **Host words** (push to thread 0): TICK_INT of 1/16 of the nominal SENT
  tick; the layout as for the transmitter (TICK_FRAC in bits 15:8).
- **Results:** per frame its nibbles as the transmitter takes them
  (`0xSDDD`, and `0xDDD0` for N > 3), then a status word: bit 0 CRC error,
  bit 1 a nibble out of range, bit 2 sync ratio error (1/64), bit 3 no
  previous sync (first frame, or first after a lost one), bits 8:4 the
  layout, bits 15:12 the CRC nibble received. A flagged frame is reported,
  not dropped. Word A goes out as soon as it is full: the host must keep
  OUTQ from filling (a full OUTQ stalls the receiver and loses a frame).
- **Syncs.** 699 to 1093 measuring units (56 ticks at +-22 %). A pulse that
  should be a sync and is not loses the stream; the receiver hunts pulse by
  pulse and flags the next frame bit 3.
- **Timing.** No deadline pairs: the program waits for edges. Its longest
  path between two falling edges is 76 slots (304 clocks), which must fit
  in 12 ticks of a 20 % fast sender, so the nominal tick must be 32 clocks
  or more (3 us is 150 at 50 MHz).
- **Weaker than a peripheral:** 146 words, 18 past its quarter. The pause
  pulse is not checked (any length is taken), and with a pause pulse as long
  as a sync the hunt can lock onto it once (the next frame then fails and
  the hunt goes on). The slow serial channel is left to the host: every
  status nibble is reported, so a host assembles the 16- or 18-frame
  serial messages from them; the program itself does not (no words left).
- **Wall clock:** first line 23:29, assembled clean 23:33, green on both
  backends 23:46 (model 23:41), on 2026-11-02.

## Tests: SENT (SAE J2716): sent_tx.loom and sent_rx.loom

`tools/tests/test_fw_sent.py`, on the golden model under pytest and on the
RTL under cocotb (`test/test_fw.py`, MODULES). Board: 16 MHz, so the 3 us
tick is 48 clocks; the 50 MHz bodies are `model_only`.

- On the RTL: `test_tx_frames_and_repeat`, `test_tx_pause_and_legacy_crc`,
  `test_rx_follows_the_tick` at 0.8, 1.0 and 1.2 times the tick,
  `test_rx_errors` (a bad CRC, nibbles of 28 and 11 ticks, a sync 1/32
  long and the one after it), `test_rx_pause_and_legacy_crc`,
  `test_together_frames` (TX at a 10 % slow tick, RX on thread 1, the pins
  wired by the bench).
- Model only, with the reason in each: the held half frame, 50 MHz TX and
  RX, -23 % and +23 % TX ticks, drift and the 1/64 rule, a lost sync, low
  times of 4 and 10 ticks, the legacy CRC with a pause at a 19 % fast tick
  through both programs.

**PHY-GL-SDF candidate:** `test_tx_frames_and_repeat` (three 6-nibble
frames, about 33,000 clocks at the 16 MHz board): judged on the pin only,
every edge on its clock.

## UART to DMX512 bridge: bridge_uart_dmx.loom

## bridge_uart_dmx.loom: a UART-to-DMX512 bridge on two threads

- **Written** 2026-11-02, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035), and as the first program in
  which two hardware threads run two different protocols and hand data to
  each other inside the chip with no host in the loop. Hardware reused:
  the M2 core (pins, deadlines, one FIFO for an optional status word),
  each thread's own bit engine in manual mode (`SHI` shifts the UART bits
  in, `SHO` the DMX slots out; built for the synchronous serial programs)
  and `LD`/`ST` to data memory (slice B, built so device emulators can
  keep a register file). No hardware knows either protocol or the bridge:
  the UART framing, the frame parser, the triple-buffered hand-off and all
  of DMX's framing and timing are firmware. Thread 1 is `dmx_controller`
  with its INQ replaced by the buffers; thread 0's receiver is `uart_rx`'s
  (its slow entry), with `SHI`.
- **What it does**: thread 0 receives 8N1 on RX = IN0 and parses the DMX
  USB Pro framing (Enttec's API, label 6, "Output Only Send DMX Packet
  Request", which PC lighting software already emits): `0x7E, label,
  LEN lo, LEN hi, LEN data bytes (start code, slot 1, ...), 0xE7`. A
  label-6 message whose end byte is 0xE7 and whose every byte had a good
  stop bit replaces the whole universe. Thread 1 sends DMX512 on TX = OUT0
  continuously from the newest complete frame: break, MAB, start code and
  n slots, 8N2 LSB first, slots back to back. Until the first frame it
  sends the start code 0 alone.
- **Host**: loads the image, sets thread 0's tick to one eighth of a UART
  bit and thread 1's to 200, runs both. Afterwards nothing goes through
  INQ; OUTQ[0] gets, after each published frame, the count of frames
  published so far (mod 2^16) if it has room (a non-blocking test before
  the stop bit, a `.bounded` PUSH after it); a word that finds OUTQ full is
  dropped and the next carries the count.
- **The hand-off**, `LD`/`ST` only (SEMANTICS 6.11): no shared flag, no
  FIFO between the threads. Three buffers and two shared words, each with
  one writer: `LATEST` (thread 0: the newest complete frame) and `READING`
  (thread 1: the buffer the packet in flight comes from). Thread 0 parses
  into its back buffer W, which is never LATEST or READING; at a frame's
  end `L = LD LATEST; ST LATEST = W; rd = LD READING`, and the next W is
  L if rd == W, else the buffer that is neither W nor rd. Thread 1, once a
  packet inside the break's 44 bit times, does `R = LD LATEST; ST READING
  = R; R = LD LATEST; ST READING = R` and sends the whole packet from R.
- **Why nothing tears**: thread 0 stores only into W and W is never thread
  1's R, for all 420 interleavings of the two access sequences from every
  reachable state (checked exhaustively by a script outside the repository;
  the one assumption, at most one publish during thread 1's ten
  slots, holds because frames are at least six bytes apart). One `LD` or
  `ST` is one access at one edge, so no word is half written, and R changes
  only between packets, so every packet is one frame whole. Frames that
  arrive faster than packets are coalesced: the newest wins. Neither
  thread ever waits for the other.
- **Why the DMX timing cannot move**: thread 1 waits on nothing thread 0
  does; `LD`/`ST` take exactly two of its own slots whatever the other
  threads do (6.11) and the barrel gives it every fourth clock (SEMANTICS
  2). Measured: every OUT0 edge on the same clock with UART frames being
  parsed, stored and published and the buffers changing, as with the line
  idle (`test_bridge_dmx_timing_is_the_same_with_and_without_uart_traffic`,
  model and RTL).
- **Universe: 209 slots, not 512.** Buffers hold the count and the bytes
  packed two a word, so 1 + N bytes take 1 + (N + 1) / 2 words: with
  N = 209, three buffers of 106 words fill 194 .. 511, the rest of the
  memory after the two threads' code. A full 512 would need
  three buffers of 257 words, more than the whole memory, and two buffers
  cannot be both tear-free and lossless without the UART thread waiting.
  A frame with more data (PC software sends 513 bytes) is taken and the
  packet carries its first 209 slots; a fixture patched above 209 gets
  nothing from the bridge. A 209-slot packet repeats every 9.4 ms (106
  Hz); 512 would take 22.8 ms.
- **Timing**: DMX as `dmx_controller` (break 44 bits, MAB 4, slots back to
  back, break to break at least 302 bits), every edge on the 200-clock
  grid. UART: samples within -P+12 .. +12 clocks of mid-bit (P the tick);
  each byte is parsed during its own stop bit and nothing is published
  until that stop bit is sampled high; the start-bit wait is back at most
  12 slots after the stop sample.
- **Rates**: DMX 250 kbit/s (TICK 200). UART any rate with a tick of 16
  clocks or more: 115200 baud is TICK 54 + 64/256; the fastest, TICK 16,
  is 390.6 kbaud. Back to back, a sender 2 % fast to 3 % slow at TICK 16
  and +-3 % at 115200 loses nothing (model; 3 % fast at TICK 16 drops a
  frame).
- **Memory**: all 512 words. Thread 0 111 words (0 .. 110), LATEST,
  READING, COUNT at 125 .. 127, thread 1 65 words (128 .. 192), buffers at
  194, 300, 406. Threads 2 and 3 cannot run beside it.
- **Measured** (model and RTL): break 8800 clocks, MAB 800, every slot
  edge on the 200-clock grid of its start edge, mark between slots 0,
  break to break 60400 clocks for short packets; frame A (16 slots, bytes
  back to back at 128 clocks a bit) on the wire in the first packet whose
  break follows its end byte; frame B ending mid-packet left that packet A
  whole and the next B whole; three back-to-back frames all published
  (status 1, 2, 3); every OUT0 edge on the same clock with and without
  UART traffic. Model only: a 513-byte frame (LEN 0x201) gives a packet of
  its first 209 slots, all timed; well-formed label-6 frames only (other
  labels skipped by length even when their data look like a frame; a bad
  end byte, LEN 0 and a framing error each drop the frame); 115200 baud
  +-3 %; eight frames back to back never tear a packet (a naive ping-pong
  hand-off that ignores READING fails this with a packet of fifteen 1s and
  nine 3s), and a full OUTQ drops status words as the header says.
- **Time**: first line written 2026-11-02 about 23:27, assembled clean
  23:29, green on the model 23:40 and on the RTL 23:50 (Eastern).
- **Weaker than a dedicated bridge**: 209 slots; the framing is label 6
  only (other labels are skipped, nothing is answered: there is no serial
  number or widget-parameter reply, so software that insists on querying
  the widget first will not find one); no checksum beyond the end byte and
  the length; no RDM; at the fastest UART rate the sender's clock must be
  within 2 % fast.

**PHY-GL-SDF candidate**: `test_bridge_frames_reach_the_next_packet_whole`
(4.48 ms of simulated time, 224,000 clocks with the host traffic, 127 s
under Icarus at RTL: both threads active, UART bytes sampled on IN0 back
to back, LD/ST on both sides of the hand-off, three DMX packets with every
edge on its exact clock). The other RTL scenario,
`test_bridge_dmx_timing_is_the_same_with_and_without_uart_traffic`, is two
runs (371,000 clocks).

## RTL scenarios (for the Tests section)

- `test_fw_bridge_uart_dmx`: 2 on the RTL (595,000 clocks, 288 s), 8
  model-only scenarios from 5 bodies (the full universe, the parser's rejections, 115200 baud
  with a rate error, the fast-rate tolerance, the tearing stress), and a
  build check (pytest only).

## DALI (IEC 62386): dali_controller.loom and dali_gear.loom

`dali_controller` fits thread 0's quarter (0x000..0x06B). `dali_gear` does
not: alone it runs from 0x000 to 0x0C4, so thread 1 must not be started
with its image; beside the controller (thread 1, 0x080..0x144) thread 2
must not be started. Thread 3's quarter stays free. Neither program
declares a `.bounded`: no `PUSH` or `POP` lies between two deadlines.


## dali_controller.loom: DALI application controller

- **Written** 2026-11-02, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): DALI (IEC 62386-101 and
  -102), the building-lighting bus, which is in no design document.
  Hardware reused: the M2 core (pins, deadlines, timed waits, `NOW`, the
  FIFOs) and the bit engine's Manchester encoder (slice A, `ENC = 2`),
  built for the Manchester loopback at 2 Mbit/s and run here at 1200
  bit/s, eight ticks a half-bit, with `INV` for the interface's
  polarity. No hardware knows DALI: the start bit, the 17-bit forward
  frame split over two loads of `SR`, the stop condition, the settling
  times, the listening window and the decoding of the backward frame are
  firmware.
- **Why the receive side is not `SHI`**: a DALI receiver must take
  half-bits from 333.3 to 500 us inside one frame (-20 % to +20 %), and
  `SHI` samples on the thread's fixed tick grid, which drifts out of a
  17-bit frame long before that. The programs time every edge with `NOW`
  (`WAITE RX, ANY, T` with a deadline 22 ticks on) and classify each
  interval as the standard's receiver tables do: 5 to 10 ticks a half-bit,
  11 to 21 a double half-bit (from the middle of a bit only), else a
  violation; 22 ticks of high bus ends the frame. The bit is the level
  after each mid-bit edge. This is the one place the bit engine's
  Manchester decoder, built for a receiver on the sender's clock, does not
  fit.
- **Pins and polarity**: TX = OUT0 to the DALI interface's transmit input,
  1 pulling the bus low; RX = IN0 from its receive output, the bus level
  (1 = high, idle). TX is active high because `PIN_OUT` resets to 0: a chip
  in reset leaves the bus free (a bus held low is a system failure to every
  gear). An interface with other polarities changes `CFG` and a few pin
  levels in the source.
- **Host command** (push to thread 0), two words a frame: R (bit 0: a
  backward frame is expected), then the forward frame (address byte in
  15:8, data or command in 7:0).
- **Result** (pop thread 0), two words a frame: a status (7:0 the answer
  with bit 8 BACK; bit 9 FRAMING, something started in the window but was
  no backward frame, which is how two gears answering at once look; bit 10
  NONE; all 0 without R) and the settling ticks from the end of the forward
  frame to the answer's first edge.
- **Timing** (62386-101 ed.2.0; sources below): half-bits of 8 ticks, every
  edge a slot after its tick (the second load of `SR` sits between the
  halves of the 16th bit); listening from the end of the frame's last bit
  for 238 ticks (12.4 ms); before every forward frame the bus quiet and high
  for 260 ticks (13.54 ms, priority 1's settling time is 13.5 to 14.7 ms)
  since the end of the last frame, its own or a gear's, so a gear that
  answers late is waited out, never talked over.
- **Rate**: Te/8 a tick, host-set: TICK_INT 2604, TICK_FRAC 43 at 50 MHz
  (52.08 us). Proved for ticks of 16 clocks or more, which is also what
  the decoding loop needs (16 slots from an edge back to its `WAITE`,
  inside the 5 ticks of the shortest half-bit it takes).
- **Measured** (model and RTL at TICK 25, Te = 200 clocks): every forward
  half-bit 200 clocks and every double 400 (416.7 and 833.3 us scaled),
  13.70 ms between frames; at 1200 bit/s (model) every half-bit within 0.2
  us of 416.67 us; the settling ticks it reports within two ticks of the
  bus.
- **Weaker than a dedicated controller**: one priority and no multi-master
  collision detection (it assumes it is the only controller); no 24-bit
  frames (62386-103 input devices); "send twice" configuration commands
  are two host commands, 13.5 ms apart (the standard allows 100 ms).

## dali_gear.loom: DALI control gear

- **Written** 2026-11-02, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the M2 core
  and the bit engine's Manchester encoder (slice A, `ENC = 2`, `INV`),
  built for the Manchester loopback, which sends the backward frame. The
  edge-timed decoding of the forward frame, the stop condition, the
  address match, the 62386-102 commands, the arc power level and the
  settling time before the answer are firmware.
- **What it does**: a control gear (a ballast's or LED driver's DALI side)
  at a short address the host sets. Pins as `dali_controller`; beside it on
  thread 1 with OUT1 and IN1, the bench wiring both TX pins into one bus.
- **Host words** (push to the gear's thread, once): the short address
  (0..63; 64 or more: none), then the group bits (bit g = group g).
- **Addressing and commands** (62386-102): short address, group, broadcast,
  and the broadcast to gear with no short address; special commands
  ignored. Direct arc power (0 off, 1..254, 255 MASK), OFF, RECALL MAX
  LEVEL, RECALL MIN LEVEL, QUERY STATUS (bit 2 lamp on, bit 6 no short
  address), QUERY CONTROL GEAR PRESENT (YES = 0xFF), QUERY ACTUAL LEVEL,
  QUERY GROUPS 0-7 and 8-15. No fading; MIN 1, MAX 254, power-on level 254.
- **Report** (pop the gear's thread), two words for every frame it acted
  on or could not decode: the frame, then B (7:0 the level after it; bit 8
  REPLIED; bit 9 ERROR, with bit 8 the violation and 15:11 the bits
  counted; bit 10 DROPPED; bit 11 UNKNOWN, a command not implemented).
  Frames for other gears are not reported. A report goes out only if OUTQ
  has room (the host takes whole reports), so the gear never waits for the
  host and never misses a frame; a dropped one is flagged in the next.
- **Timing**: decoding as the controller's, then the stop condition (the
  bus high 46 ticks, 2.40 ms, from the end of the last bit) before the
  frame is taken; the answer's first edge 156 ticks (8.125 ms) after the
  end of the forward frame, inside 5.5 to 10.5 ms whichever end of the
  stop condition the settling time is counted from; half-bits of 8 ticks.
- **Measured** (model and RTL at TICK 25): answers 8.127 ms after the
  frame; half-bits 196 to 200 clocks (the first is a slot short, the
  `SETD 0` re-anchor), doubles 400; at 1200 bit/s (model) every half-bit
  within 0.2 us of 416.67 us. Forward frames from a controller at 333.3,
  416.7 and 500 us half-bits are taken; a half-bit of 1300 us (table 19's
  violation range) and a frame with no stop condition are reported as
  errors and not acted on.
- **Weaker than a real gear**: a subset of 102 (no scenes, fade times,
  configuration commands, memory banks or the addressing commands that
  let a controller assign short addresses: the host sets the address);
  QUERY STATUS does not keep resetState or powerCycleSeen; no 24-bit
  frames (they are reported as errors); the word count spills into the
  next quarter.

**Sources for every timing** (both programs and `tools/protomodels/dali.py`):
IEC 62386-101 ed.2.0 (2014) receiver tables 18 and 19 as reproduced in
Renesas R01AN4653EJ0101 rev 1.01 tables 4-8 and 4-10 (half-bit 333.3 to
500 us, double 666.7 to 1000, violation 1200 to 1400, stop 2400); the
transmitter bit timing, the same note's table 4-18 (366.7 to 466.7 us,
733.3 to 933.3, stop 2450); the gear's 5.5 to 10.5 ms and the
controller's 2.4 ms from Microchip TB3200, which cites ed.2.0. Not checked
against any public copy: the controller's 12.4 ms window and priority 1's
13.5 to 14.7 ms. The standard itself was not at hand (spec questions,
item 1).

**PHY-GL-SDF candidates**:

- `dali_controller`: `test_controller_sends_and_reads_a_gear` (a direct
  arc power frame and a query with its answer, 70,200 clocks at TICK
  25 with the host traffic; every half-bit, the forward-to-forward
  settling time and the reported settling ticks checked).
- `dali_gear`: `test_gear_follows_a_controller_at_the_receive_limits`
  with `half_us_333_34` (two frames from a controller at the fast end of
  the receive range, the answer's window and half-bits checked, 88,800
  clocks).

**RTL scenarios** (TICK 25; eight, 686,000 clocks in all): the two above, the controller's late answer
(13 ms: NONE, the next frame waits it out), the controller reading a gear
at 333.3 and 500 us, the gear at 500 us, the gear rejecting a 1300 us
half-bit, and the two programs together on threads 0 and 1 (short, group
and broadcast, two queries). Model only: answers at 5.5, 10.5 and 12 ms,
two gears answering at once (FRAMING), sixteen frames of addressing and
commands, the unaddressed broadcast, the missing stop condition (two
cases), and both programs at 1200 bit/s (about 2.5 million clocks a
query).

## NMRA DCC: dcc_station.loom and dcc_decoder.loom

## DCC: dcc_station.loom and dcc_decoder.loom

Two programs written on 2026-11-02, after the hardware was complete
(D-032), for a protocol Loom was not designed for (D-035): DCC, the NMRA's
Digital Command Control, the signal on a model railway's track. Every figure
comes from NMRA S-9.1 (the version posted on nmra.org, a draft dated
2026-06-16, Table 2.1 "DCC Bit Timing" and Table 2 "One Bit Timing") and
S-9.2 (adopted July 2004, sections A to C), cited in
`tools/protomodels/dcc.py`. Nothing in Loom was built for DCC: there is no
pulse-width encoder and no pulse classifier.

- The **command station** (`dcc_station`, thread 0) makes every half-bit
  with the deadline-latched pin write (`SETP pin, v, D`, SEMANTICS 6.10,
  D-016), built so that WS2812 pulses land on the exact clock, on a 1 us
  tick: a 1 is two halves of exactly 58 ticks, a 0 two of exactly 100, the
  nominals of Table 2.1, so the halves of a bit never differ (Table 2.1
  allows 3 us) and every edge is on the exact clock edge of its tick. It
  keeps its packet buffer in the instruction memory (`LD`/`ST`, SEMANTICS
  6.11, built for device emulation).
- The **decoder** (`dcc_decoder`, thread 1) timestamps every edge of the
  line with the timed edge wait (`WAITE RX, ANY, T`, SEMANTICS 6.4, built
  for PS/2 and the bit-banged receivers) and `CSRR NOW`, and keeps its
  window table, its address, its counters and the packet in the
  instruction memory (`LD`/`ST`).
- What the firmware does that no hardware does: the half-bit coding of 1s
  and 0s, the preamble, start, separator and end bits, the error-detection
  byte (both ways), the continuous idle stream, the settable preamble; and
  on the receive side the classification against S-9.1's receive windows,
  the 1-bit symmetry check, the preamble hunt and the bit pairing fixed by
  the start bit, the byte framing, the address filter and the drop
  counters.
- **Where it is weaker than dedicated hardware.** The station sends no
  stretched 0s (S-9.1 section 2.1 makes them optional and off by default)
  and no RailCom cutout (S-9.3.2 is not attempted). It drives one polarity
  pin, not a differential pair (below). The decoder reads its counters out
  only while the threads are halted (the host's IMEM read needs it), and
  it measures each half to within 3 clocks plus one 0.5 us tick, so it
  widens every receive window by 1 us to be sure of accepting what S-9.1
  says it must; a hardware capture timer would not need the margin.
- **Booster drive: one pin.** A DCC booster's H-bridge makes the bipolar
  track wave from one direction input (an LMD18200's DIR, and most
  boosters take one TTL signal). A differential pair would need two pins
  switching on one clock edge: the latch holds one pin write, and a second,
  ordinary `SETP` lands at least a slot later, which on a two-input bridge
  means both inputs equal for a moment. The bit engine's DIFF output
  (SEMANTICS 6.9.1) switches two pins at one edge, but on the 4-clock slot
  grid, not on the tick, and the bit engine is not otherwise needed. One pin
  on the exact clock edge is the better signal; a two-input booster takes
  OUT0 and an inverter.
- **Together.** The station fits thread 0's quarter (0x000..0x068) and the
  decoder runs from 0x080 to 0x130, so the two load together and leave
  thread 3 free; thread 2 must not be started with the decoder's image.

## dcc_station.loom: NMRA DCC command station

- **Host command** (push to thread 0):
  - a **packet header**, bit 15 = 0: bits 10:8 n, the bytes of the packet
    without the error byte (1 to 5: S-9.2's baseline packets have 2,
    RP-9.2.1's longest 5), bits 7:0 the first byte (the address); n = 0, 6
    or 7 makes the word ignored. Then ceil((n - 1) / 2) words with the other
    bytes, two a word, the earlier in bits 15:8. The program appends the
    error byte, the XOR of the others (S-9.2 section B).
  - a **preamble word**, bit 15 = 1: bits 7:0 the preamble length P in
    bits, from the next packet on; below 14 is taken as 14 (S-9.2 section
    A: a command station sends at least 14). The reset value is 14.
- **Results**: none.
- **The stream.** S-9.2 section C asks for packets as often as possible,
  and a decoder that loses the signal falls back to analogue power, so the
  station never stops: with INQ empty when a preamble ends it sends an idle
  packet (FF 00 FF). During each preamble, right after a 1 has landed, it
  takes at most one word from INQ (`WAITB INQ_NE, T` right after a
  deadline, the ws2812 idiom; the `POP` it guards is `.bounded`), so a
  5-byte packet is in after 3 of the 14 bits. If a packet's bytes are not
  all in when the preamble has run, the preamble grows a bit at a time until
  they are: a longer preamble is still a valid one. The packet end bit is
  not counted as a preamble bit (S-9.2 note 3 allows it; not counting is
  the safe side), so at least P full 1s separate two packets. Repetition,
  the 5 ms between packets to one address and the 20 ms after a reset are
  the host's (S-9.2 sections B and C).
- **The edges.** Two subroutines, `one` and `zero`, are entered at the
  start of a bit with its rise just landed: each stages the middle fall
  and the next bit's rise and lands them with `WAITD 58` (or 100) twice, then
  returns at the next bit's start. The caller has the whole first half of
  the next bit (58 ticks) to choose it before it calls again: the tightest
  pair is 35 slots in 58 ticks (140 of 232 clocks at the 4-clock tick).
- **Rates.** One tick is 1 us: TICK_INT = the clock in MHz, TICK_FRAC 0
  (50 at 50 MHz, 48 at 48 MHz). On any whole-MHz clock from 4 MHz up every
  half is exactly 58 or 100 us; a fractional clock would put each edge
  within one clock of the 1 us grid (TICK_FRAC), still far inside S-9.1's
  3 us.
- **Tests** (`tools/tests/test_fw_dcc.py`): a speed packet and a 5-byte
  packet in order (8 MHz, RTL and model); the idle packet with INQ empty
  and the reset packet, the preamble word (20, and 5 taken as 14), ignored
  headers and a packet whose bytes come late, and 50 MHz (model only);
  idle packets on the RTL in the two-thread scenario.
  `DccRx(transmit=True)` holds every bit to the command-station rows of
  Table 2.1 (each half of a 1 in 55..61 us and within 3 us of the other,
  each 0 half 95 us or more, a stretched 0 under 9900 / 12000 us) and every
  preamble to 14 full 1s, decodes the packets and checks the error bytes;
  the test then requires every half to be exactly 58 or 100 us of clocks
  (464 and 800 clocks at 8 MHz, 2900 and 5000 at 50 MHz).
- **PHY-GL-SDF candidate**: `test_dcc_station_sends_host_packets` (8 MHz):
  two packets, every half exactly 464 or 800 clocks, so a timing-annotated
  netlist that moves one edge by a clock fails it.

## dcc_decoder.loom: NMRA DCC decoder

- **Host interface** (thread 1). Before RUN the host writes the decoder's
  address into the data word `addr` (an IMEM write); the first byte of each
  packet is compared with it (1 to 127 a baseline address, 192 to 231 the
  first byte of a long one). Packets whose first byte is 0, broadcasts and
  the reset packet, are delivered whatever the address.
- **Results** (pop thread 1), per packet: a status word, bit 15 = 1, bits
  11:8 n (the bytes without the error byte, 2 to 5), bits 7:0 the first
  byte; then ceil((n - 1) / 2) words with the other bytes, the earlier in
  bits 15:8. The status word is pushed only if OUTQ has room (a non-blocking
  `WAITB OUTQ_NF, T` after `SETD 0`; the `PUSH` is `.bounded`), else the
  packet is counted as lost; its data words, at most two, follow blocking,
  so a host that empties OUTQ once a packet (about 5 ms) never stalls them.
- **Counters**, data words read with the threads halted: `cok` packets
  received whole (any address, idles included), `cxor` dropped for the
  error byte, `cbit` for a bit outside the windows, `cfmt` for the length
  (under 3 or over 6 bytes), `clost` for a full OUTQ.
- **Windows** (S-9.1 Table 2.1, in 0.5 us ticks). A decoder must accept a 1
  half of 52 to 64 us, a 0 half of 90 to 10000 us (stretched 0s included,
  section 2.1) and a 1 whose halves differ by up to 6 us (Table 2). The
  program accepts 51 to 65 us, 89 to 10001 us and 8 us: each widened by its
  measurement error bound (3 clocks plus one tick: 0.56 us at 50 MHz, 0.875
  us at 8 MHz), so it accepts everything it must and refuses everything more
  than 2 us outside. 10001 us is 20002 ticks, the reason the tick is not
  finer: a deadline must be under 2^15 ticks ahead (SEMANTICS 4).
- **Framing** (S-9.2 section A). Every edge counts, so the polarity of the
  rails does not matter (S-9.1 note 3). A preamble is 20 or more 1 halves
  in a row, 10 complete 1s whatever the phase (a decoder must not accept
  fewer than 10 nor require more than 12); the start bit's two 0 halves fix
  how halves pair into bits; then bytes of 8 bits MSB first, each followed
  by a separator (0 another byte, 1 the end bit). The end bit's two halves
  count towards the next preamble (S-9.2 note 3). A drop goes back to the
  hunt, as section C asks.
- **Timing.** `WAITE` sees an edge only if it is waiting when the edge
  comes, so the work after an edge must end before the next. The packet
  check and the report would take 103 slots after the end bit's last edge;
  the program splits them, making the report after the following edge, so
  the longest path is 80 slots (the report) and 52 after the end bit. With
  an edge seen up to 5 clocks late, 80 slots fit in 51 us from 6.4 MHz.
  There is no `WAITD`, so the checker has no pair to prove (as for
  `ir_nec_rx`); the paths were counted by hand from the listing.
- **Tests**: the windows at their edges (every 1 half at 52 us; 1s with
  halves of 58 and 64 us, tr1 max and tr1d, with 90 us 0s), both reported
  and nothing dropped; a wrong error byte and a 75 us half, neither
  reported, cxor and cbit one each, the good packet after them reported
  (8 MHz, RTL and model); stretched 0s of 9900 and 10000 us, a 10-bit
  preamble accepted and an 8-bit one not, OUTQ full (clost), packets of 2
  and 7 bytes (cfmt) and a 6-byte one, and 50 MHz (model only). Station and
  decoder together on two threads, the bench wiring OUT0 to IN0: a speed
  packet for 3 and a broadcast stop, the decoder (address 5) reporting the
  broadcast and counting every packet the station sent, idles included (RTL
  and model); and speed packets for 3 and 5, a broadcast stop and the reset
  packet, the three for it reported (model only).

## RC-5 and RC-6 infrared: ir_rc_tx.loom and ir_rc_rx.loom

## ir_rc_tx.loom: RC-5 and RC-6 mode 0 infrared transmitter

Written on 2026-11-02, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). RC-5 and RC-6 are Philips's
remote-control codes, bi-phase (Manchester) coded on a 36 kHz carrier, of
opposite sense to each other. Loom has no PWM and no carrier generator, and
the bit engine's Manchester encoder (SEMANTICS 6.9.1) does not help: it puts
one bit cell per `SHO` on the pin, while every half-bit here is 16 or 32
carrier periods. The program makes the carrier as `ir_nec_tx` does, with the
deadline-latched pin write (`SETP pin, v, D`, SEMANTICS 6.10, D-016), built
for WS2812, and the fractional tick (`TICK_FRAC`), built for UART rates.
What the firmware does that no hardware does: the carrier, both bi-phase
codes, the RC-6 leader and double-length trailer, the toggle bit and the
repeat grid. One program sends both; the protocol is a bit of each frame.

- **Host command** (push to thread 0): a frame is two words. Word 1: bit 15
  = 0, bit 14 RC6, bits 7:0 the command (RC-5 sends bits 5:0 and, as the
  inverted second start bit, bit 6: extended RC-5). Word 2: the address
  (RC-5 bits 4:0, RC-6 bits 7:0). A repeat is one word with bit 15 set: the
  last frame again.
- **Toggle**: the program owns it. It flips with every frame and stays
  with every repeat word, so a host pushes one frame per key press and one
  repeat word per period while the key is held. The first frame after reset
  has T = 0.
- **Results**: none.
- **Rate**: TICK = a third of a carrier period, f_clk / 108 kHz, set by the
  host: 462 + 247/256 at 50 MHz (35,999.85 Hz, -4.1 ppm), 16 at a 1.728 MHz
  clock. The schedule is proved for 16 clocks or more.
- **The carrier**: as `ir_nec_tx`, each period `SETP LED, 1, D; WAITD 2;
  SETP LED, 0, D; WAITD 1`, duty 1/3 (SB-Projects gives 1/3 or 1/4 for
  RC-5, 25 to 50 % for RC-6). At 50 MHz a high lasts 462 or 463 clocks and a
  period 1388 or 1389. The loops test their count between the two edges of
  a period, so a half's last fall leads straight on to the next half.
- **The envelope**: one unit is 16 carrier periods (444.4 us, 48 ticks):
  exact, unlike NEC's unit. An RC-5 half-bit is 2 units; an RC-6 half-bit is
  1, the trailer's 2. A lit unit is 16 rises; a dark unit 16 `WAITD 3`.
  Throughout, TD is held two ticks before the next half's start, so lit
  halves that follow each other make one unbroken burst. The tightest path,
  a half's last fall to the next half's first rise, is 7 slots in 2 ticks:
  4 clocks of slack at 16 clocks a tick, the program's worst.
- **Frames**: RC-5 is 14 half-bit pairs from a word built at the slot (S1,
  S2 = the inverse of command bit 6, T, 5 address bits, 6 command bits,
  inverted for RC-5's sense). RC-6 is the leader (96 periods, then 2 dark
  units), then 12 one-unit levels for the start bit, the mode bits and the
  trailer (`1001 0101` then `TT~T~T`), then 16 address and command bits.
- **Repeats**: a frame that starts at S is followed by the next at S + 256
  units (113.78 ms, 64 bit times; SB-Projects gives 114 ms) for RC-5, or
  S + 240 units (106.7 ms; UNCHECKED, `QUESTIONS.md` 1) for RC-6, if a word
  is queued 20 ticks (185 us at 50 MHz) before then. The test is `WAITB
  INQ_NE, T` right after a deadline, and the two `POP`s it guards carry
  `.bounded` declarations, as in `ir_nec_tx`. With INQ empty then the chain
  ends; a repeat word outside a chain is dropped; a frame whose address
  word is late starts when it arrives. The period follows the frame just
  sent, so an RC-6 frame can follow an RC-5 one on its slot.
- **Size**: 128 words, the whole of thread 0's quarter.
- **Not done**: RC-6 modes other than 0 (mode 6A, the 32-bit "MCE" frames,
  would need a longer bit word and a different leader rule); RC-MM. The
  thread is busy for the whole frame, as in `ir_nec_tx`.

## ir_rc_rx.loom: RC-5 and RC-6 mode 0 infrared receiver

Written on 2026-11-02, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). The bit engine's Manchester
decoder samples fixed bit cells and cannot follow RC-6's leader and
double-length trailer, so the receiver decodes bi-phase from pulse lengths
in firmware. It times every mark and space of a receiver module's output
with the edge wait (`WAITE RX, ANY, T` against a `SETD` deadline,
SEMANTICS 6.4), built for the PS/2 and I2C timeouts, and reads its tick
counter (`CSRR NOW`) at each confirmed edge. What the firmware does that no
hardware does: telling RC-5 from RC-6 by the first mark, the windows, the
glitch filter, bi-phase decoding in both senses, the RC-6 leader, start,
mode and trailer checks, and the report. It needs the FIFOs and nothing
else: no bit engine, no latch.

- **Input**: RX = IN0, the output of a demodulating receiver module (a
  Vishay TSOP38236, which its datasheet names "best choice" for RC-5 and
  RC-6: low while it sees a 36 kHz burst), idle high.
- **Results** (pop thread 0), bits 15:14 the kind. A frame is two words: a
  status word (01, bit 13 RC-6, bit 12 the toggle T) and the bits as
  received (RC-6: address in 15:8, command in 7:0; RC-5: S1 S2 T A4..A0
  C5..C0 in 13:0, extended RC-5's command bit 6 being the inverse of S2).
  An error is one word, 0xC000 | h << 8 | RC-6 << 6 | fault: h the halves
  taken (RC-5 half-bits from S1's first, RC-6 units from the leader space;
  for a bi-phase fault, up to the half that broke the pair), fault 1 a
  pulse outside every window, 2 a timeout (the line stopped changing, or a
  first mark of 3.1 ms or more), 3 a bi-phase violation (a bit's halves
  equal, or an RC-6 leader space or trailer half not two equal units), 4
  RC-6 start and mode bits other than 1 000. The program blocks on a full
  OUTQ. The host tells a held key from a new press by the toggle, as the
  protocols intend; the receiver keeps no last frame.
- **Rate**: TICK = one carrier period, 27.78 us, set by the host: 1388 +
  228/256 at 50 MHz (+1.1 ppm), 48 at 1.728 MHz (exact); 16 clocks or more.
  The program reads TICK_INT once at start for the glitch filter.
- **Protocol**: the first mark after an idle line is 16 .. 79 ticks for
  RC-5 (S1's lit half, or with S2's when S2 = 0: 889 or 1778 us), 80 .. 111
  for the RC-6 leader (2.667 ms); shorter is noise and ignored, longer an
  error.
- **Windows**: every later mark and space is n = 1, 2 or 3 halves (RC-5 half
  889 us = 32 ticks, RC-6 unit 444 us = 16 ticks), accepted in
  [n - 1/2, n + 1/2) halves: RC-6 222 .. 667, 667 .. 1111, 1111 .. 1556 us;
  RC-5 444 .. 1333, 1333 .. 2222 us (3 halves is a violation). The decision
  points are midway between legal lengths, the widest a pulse-length
  decoder can have. The TSOP38236's output-pulse error, -5/f0 .. +5/f0
  (139 us; Vishay document 82491 rev. 2.1, figure 1 note 3) and the one-tick
  count take most of RC-6's half-unit: +-55 us (12 % of a unit) is left for
  the sender's own error, which the tests take as a 3 % clock error on top
  of the module at its limits; RC-5 has +-277 us (31 %), tested with 10 %.
  RC-6 is the tighter protocol by design: its unit is half RC-5's half-bit.
- **How**: each pulse adds n halves of its level to a pair; two halves
  make a bit, which must change in the middle (RC-5: dark-lit is 1, RC-6:
  lit-dark is 1). The length is turned into half-halves with one `SHR` by a
  shift kept in r1 (3 for RC-6, 4 for RC-5), so one
  classifier serves both. RC-6 halves are numbered from the leader space,
  whose two units must be equal like the trailer's; the start and mode bits
  are checked at half 10, the trailer at 12 and 14. RC-5 halves are numbered
  from 19 (S1's dark first half, which the idle line hides) to 46, so the
  RC-6 positions are never met and one end test serves both. A last half
  that is dark is taken when the line has been high 80 ticks (2.22 ms).
- **Glitch filter**: an edge counts only if the new level is still there 2
  ticks (55.6 us, two carrier periods) later, confirmed with `IN`; a shorter
  pulse of either level is ignored and the wait goes on against the same
  deadline. The module needs bursts of 10 cycles (278 us) and its shortest
  output pulse in a frame is 305 us.
- **Dead time** (a finding): `WAITE` sees only edges that come while it
  waits, and after each confirmed edge the program works for up to 81 slots
  before it waits again. With the filter, an edge within 62 us (50 MHz) or
  243 us (the 1.728 MHz test board) of the last is not seen, and the pulse
  acts as a glitch. Both are under the shortest valid pulse, so no frame is
  lost, but a too-short pulse is reported as fault 1 only when it outlasts
  the dead time: the tests check that at 50 MHz. Level waits (`WAITP`) have
  no dead time but need one copy of the wait per level, which did not fit
  beside the rest in 128 words.
- **Size**: 127 words. Both programs run together: the transmitter on
  thread 0 (0x000..0x07F), the receiver moved to thread 1 (0x080..0x0FE) by
  changing its `.thread` line.
- **Not done**: RC-6 modes other than 0; no remembered last frame (the host
  compares toggles); RC-5's 14 bits are reported as received rather than
  split into fields (the split did not fit).

**Tests.** `tools/tests/test_fw_ir_rc.py`, with `tools.protomodels.ir_rc`
(an encoder giving every burst's start and length in carrier periods, a
full-carrier encoder, a decoder with stated windows, and fault injection: a
pulse out of tolerance, a missing bit, glitches), reusing `ir_nec`'s carrier
analyser, receiver-module model (at 36 kHz) and demodulated source. On the
RTL (the default set, on a board clocked at 1.728 MHz, where both ticks are
whole numbers of clocks, 16 and 48, and the waveform in microseconds is that
of 50 MHz in 29 times fewer clocks): an RC-5 frame and its repeat from
thread 0 through the receiver-module model to thread 1, with the pin judged
as in the transmitter tests, and the two PHY-GL-SDF candidates, about 507,000
clocks in all. On the model only, with the reason in each mark: RC-5
repeats and the toggle, the RC-6 repeat, the chain rules, the 50 MHz
carrier, both protocols back to back, every window edge, the module's
limits with a sender clock off, nine faults and recovery, too-short pulses
at 50 MHz, and the two programs together at the receiver module's td and
pulse limits.

**PHY-GL-SDF candidates** (both run on the RTL):

- transmitter: `test_tx_rc6_frame`, one RC-6 frame (23 ms, about 48,000
  clocks at 1.728 MHz), judged on the pin only: 16 clocks high, 48 a period,
  every burst its length and on its place within 2 us;
- receiver: `test_rx_rc6_glitches_are_rejected`, one RC-6 frame with five
  45 us glitches and one on the idle line (about 55,000 clocks), which must
  give exactly one frame report.

## Live reprogramming: hot_swap_dshot.loom

## hot_swap_dshot: one thread's protocol replaced while three keep running

Written on 2026-11-03, after the hardware was complete (D-032), in answer
to a judge: loading a program through the host port stops all four threads
(`docs/HOST_PROTOCOL.md` SPACE 1; `docs/SEMANTICS.md` 7, host IMEM writes
are valid only while `RUN == 0`), so is Loom flexible only at load time?

It is not, and no hardware change was needed. Loom was never built for
live reprogramming; two pieces of hardware built for other jobs do it.
`ST` (SEMANTICS 6.11, D-027) was built so that a device emulator (a 24C02)
keeps its data in the instruction memory, and the FIFOs (6.7) to feed
protocol data. Since "data memory is the instruction memory" and "a word
written by ST is an instruction word like any other", a thread can write
code that it then runs. Everything else is firmware: the swap command, the
handover point, the image format and a 20-word resident loader.

The demo (50 MHz board, everything started by one `RUN` write and nothing
halted afterwards):

| Thread | Program | Pins | Tick |
|---|---|---|---|
| 0 | `uart_tx_fifo`, as shipped | TX = OUT0 | TICK_INT 868 (57,600 baud) |
| 1 | `dmx_controller`, as shipped | TX = OUT1 | TICK_INT 200 (250 kbit/s) |
| 2 | `i2c_master`, as shipped | BIDIR0, BIDIR1 | TICK_INT 64 |
| 3 | `hot_swap_dshot`, then `ws2812` | OUT3 | 4 + 43/256, then 1 |

Thread 3 starts as protocol A, one-shot DShot600 (`dshot_tx.loom` reduced:
the same frame, checksum, 20/7/14-tick bit cells and deadline-latched
edges; the repeat stream is left out and its bit-15 word is the swap word
here). The host pushes into INQ[3] the swap word 0x8000, then the image
header (TICK_INT, TICK_FRAC, n) and n code words. The image the test sends
is the shipped `ws2812.loom`, unchanged except `.thread 3` and DOUT on
OUT3: 52 words, assembled for 384 .. 435. After the last word the loader
sets the tick and jumps to 384, and the WS2812 program drives an LED frame
on the same pin.

**The handover.** The swap is cooperative, because it has to be: a thread
cannot stop, start or redirect another (the only `RUN` write is `HALT`, of
its own thread, 6.2; no CSR holds `RUN`, `RESET` or `PC`), and the host
cannot write the memory while any thread runs (7). So:

1. Protocol A takes a swap word only at the `POP` that waits for its next
   command, which is reached only between frames. A swap pushed mid-frame
   waits in INQ until the frame's last bit cell has ended (the test pushes
   it during the first of two queued frames; both go out intact first).
2. The loader lives at 492 .. 511, outside the image area 384 .. 491, so it
   never writes a word it executes. An image of n = 0 or n > 108 words is
   refused: its words are taken and dropped, nothing is written, and DShot
   carries on with its code and tick untouched.
3. Each `ST` is complete before the loader's next instruction issues: the
   store is made in the F cycle of the ST's second slot and is visible to
   fetches from the next cycle (6.11), four cycles before the thread's next
   F. In that cycle the single memory port carries the store and no thread
   fetches (SEMANTICS 2: one slot per stage per cycle), so no fetch can see
   a word as it is written.
4. The jump to 384 is the loader's last instruction, after the last `ST`.
   Only thread 3 executes thread 3's quarter, and it is in the loader while
   the quarter is written, so no thread ever runs a half-written program.

**The other three lose nothing.** An `LD`/`ST` pair takes "no cycle of any
other thread's" (6.11) and each thread owns its slot whatever the others do
(2). The test measures it as `test_fw_four_at_once.py` does: two runs load
the same image and queue the same data before `RUN`, one swaps and one does
not, and every pin edge of threads 0..2 falls on exactly the same clock in
both (UART 25 edges, DMX 21, I2C 98, each active while the image is being
written). Protocol A's edges are identical too until the swap takes over.

**Timings measured on the pins.** DShot: `DshotRx` windows (Betaflight
dshot_dpwm.h and the sources `tools/protomodels/dshot.py` cites) and every
edge within one clock of k x 4.168 clocks for its tick count k (SEMANTICS 4,
6.10 rule 1). WS2812: `Ws2812Rx` checks every high and low pulse and every
period against the WS2812B datasheet (+-0.15 us pulses, 1.25 +-0.6 us
period, reset > 50 us); the line is low more than 50 us (asserted) between A's last fall
and B's first rise. UART, DMX (E1.11 transmit column) and I2C are checked by
their models as in their own tests.

**Honest limits.**

- Cooperative only: the program being replaced needs a handover point. A
  shipped program swapped in (here `ws2812`) has none, so it cannot be
  swapped out again without halting the chip and loading through the host
  port; to make B swappable it needs the hook A has: a two-instruction test of bit 15 after its command POP, and the loader beside it.
- The image is one block at the quarter's base, at most 108 words, and B
  starts at its first word. Images over 108 words (a `usb_ls_device`) do not
  fit beside the loader.
- The transfer runs at the host's FIFO speed: on the test bench the 55-word
  packet took about 16,500 clocks (330 us at 50 MHz) through INQ's four
  entries. The other threads do not notice; thread 3's pin is idle low
  during it.
- No checksum on the image: a word lost on the host link (BADOP[14], host
  FIFO error) would leave the loader waiting for one more word, and a word
  corrupted on the wire would be run. A host should read BADOP after the
  swap.

**PHY-GL-SDF candidate:** `test_swap_dshot_for_ws2812_while_three_run`
(RTL; both runs together about 250,000 clocks).

## Modbus RTU: modbus_server.loom and modbus_client.loom

(The "worst slack" column is from `--strict` at `.tick 8`, the fastest
tick; it grows with the tick.)

## modbus_server.loom: Modbus RTU server (slave)

- **Written** 2026-11-03, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): Modbus RTU, from "MODBUS over
  Serial Line Specification and Implementation Guide V1.02" (SL) and the
  "MODBUS Application Protocol Specification V1.1b3" (AP). Hardware
  reused: the M2 core (pins, deadlines, timed waits, the FIFOs), `LD`/`ST`
  of slice B (built for the I2C EEPROM's array) for the register table and
  the frame buffer, and the bit engine in manual mode: `SHI` samples each
  data bit and `SHO` sends it, and the CRC unit, on the preset built for
  USB's data CRC16 (`usb16`: poly 0x8005, init 0xFFFF), computes Modbus's
  CRC-16 on the bits as they cross the pin. Because the bits go LSB first,
  the left-aligned MSB-first register holds the bit-reversal of the
  reflected CRC Modbus defines (0xA001 reflected, init 0xFFFF): `REV`
  turns it into the Modbus CRC, and unlike USB Modbus does not invert it.
  A received frame that ends with its own CRC leaves the register 0, so
  the check is one `STCRC` and a `TEST`. No hardware knows Modbus, nor a
  UART: the 11-bit characters and their parity, the 1.5- and
  3.5-character silences, the frame buffer, the address and function
  checks, the table, the exceptions and the DE turn-around are firmware.
- **What it does**: a server at a host-set address on a half-duplex
  RS-485 bus. It waits for t3.5 of idle after power-up (SL figure 14),
  takes characters until a silence of t3.5, drops a frame with a silence
  over t1.5 inside it, a bad character (parity or stop bit), fewer than 4
  bytes or a bad CRC, ignores other servers' frames, executes broadcasts
  (address 0) without answering, and answers 03 (read holding registers),
  06 (write single register) and 16 (write multiple registers) from a
  16-register table, with exception 01 for any other function, 03 for a
  bad quantity (03: 1..125, 16: 1..123), byte count or length, and 02 for
  a register outside the table (AP 6.3, 6.6, 6.12, 7).
- **Settings**: four words of data memory loaded with the image before RUN
  (0x151 the parity mask, 0x0FF even, 0x1FF odd, 0x100 none with two stop
  bits; 0x152 T15 and 0x153 T35 in ticks, 132 and 308 at 19200 baud or
  slower, 750 us and 1750 us in ticks above; 0x154 the address). The table
  is 0x118..0x127, loaded with the image and read back through IMEM.
- **Result** (pop thread 0): one report per frame seen: bits 7:0 the
  function code, 10:8 the exception code, bit 11 broadcast, 12 CRC error,
  13 parity or framing error, 14 a silence over t1.5, 15 another address.
  Dropped, not waited for, if OUTQ is full.
- **Parity in one mask**: the parity bit is `PAR((byte & m) ^ m)` with
  m = 0x0FF (even), 0x1FF (odd) or 0x100 (none: the bit is 1, the first of
  two stop bits), so the three formats are one code path, on transmit and
  on receive.
- **Timing**: eight ticks a bit (TICK 325 + 133/256 for 19200 baud at
  50 MHz). Samples are 4 ticks into each bit; each stop bit's own
  deadline anchors the silence timer, so t1.5 is right to within a tick
  (two ticks either side tested) and the frame ends T35 ticks after the
  last stop bit. The response starts after that, so never under t3.5
  after the request; DE rises on a tick one bit before the first start
  bit, 300 to 1,200 clocks after the frame end (06 the shortest, 16
  registers of 03 or 16 the longest), and falls at the end of the last
  stop bit. The characters of a response go back to back.
- **Memory**: 271 words of code from 0x000, which runs over thread 1's
  quarter into thread 2's (only thread 0, and `modbus_client` on thread 3,
  may be started), and data 0x118..0x154: the table (16), the buffer (41:
  the longest request the table can take, 16 with 16 registers) and the
  settings (4). Sixteen registers, because all four quarters are shared
  with the code: the server with the client and their data take 502 of
  the 512 words.
- **Measured** (model and RTL, 64 clocks a bit): every response what the
  reference server gives, every edge of it on its bit boundary to the
  slot grid, no silence between characters, DE one bit (64 clocks) ahead
  of the first start bit and off at the end of the last stop bit; the
  table read back after 06 and 16. Model: 9600 and 19200 baud, even, odd
  and none; a client 3 % fast or slow at 19200 understood (from about 4 %
  some frames fail, depending on where the start edges fall in a tick).
- **Weaker than a dedicated Modbus UART**: the checks after the frame end
  (up to 1,200 clocks) are made while the line is not watched, so a frame
  that started within that time would lose its first character (SL lets a
  client send only after a response, or a turn-around delay after a
  broadcast, so a lone client never does it); a low line over 2^15 ticks
  wraps `NOW` in the silence timer; the table is 16 registers.

## modbus_client.loom: Modbus RTU client (master)

- **Written** 2026-11-03, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035), the partner of
  `modbus_server`: the same reuse (the M2 core, `LD`/`ST` for the request
  buffer, `SHO`/`SHI` with the CRC unit on the `usb16` preset). The
  characters, parity, the CRC's byte order, the response timeout, the
  silences and DE are firmware.
- **What it does**: sends each request the host gives it with its CRC
  appended (low byte first, SL 2.5.1.2), DE on one bit ahead and off at
  the end of the last stop bit; for a broadcast it reports at once (SL 2.1:
  no response); otherwise it waits up to the timeout for a start bit,
  receives the response until a silence of t3.5, and hands every byte to
  the host as it arrives, then a status word.
- **Settings**: four words loaded with the image (0x155 the parity mask,
  0x156 T15, 0x157 T35, 0x158 the response timeout in ticks, 1 to 32767,
  from the request's last stop bit to the response's first start bit; SL
  2.4.1 leaves its value to the system).
- **Host command** (push to thread 3): n, 2 to 39, then n bytes, one per
  word (address, function, data).
- **Result** (pop thread 3): the response's bytes, CRC included, one per
  word in 7:0 as they arrive (a byte that finds OUTQ full is dropped but
  counted), then a status word: bit 15 set, 7:0 the bytes received, bit 8
  timeout, 9 CRC error (or under 4 bytes), 10 framing error, 11 a silence
  over t1.5, 13 broadcast. Good when bits 14:8 are zero.
- **Why live pushes**: the client's code fills its quarter, and the data
  left beside the server's holds the request buffer only.
- **The host's part**: matching the response to the request, the
  turn-around delay after a broadcast (SL 2.4.1), and t3.5 of silence
  before a request that follows a timeout (after a response, the silence
  that ended it already is).
- **Memory**: 127 words, thread 3's quarter (0x180..0x1FE), and data
  0x155..0x17F (the settings, then 39 bytes: the longest request the
  server's table takes). TX and DE must be OUT pins: there was no room
  for the two `OEP`s a BIDIR pin would need (the host can set its OE).
- **Measured** (model and RTL, 64 clocks a bit): every request framed with
  its CRC, every edge on its bit boundary, back to back, DE one bit ahead
  and off at the last stop bit's end; responses handed over intact with a
  good status; the timeout status no sooner than the timeout; a bad CRC
  flagged with the bytes still counted; a broadcast not waited for and
  executed by the server. Model: a gap in the response flagged.
- **Weaker than the server**: the parity bit of a response is not checked
  (its stop bit is). A CRC-16 catches every wrong data bit, and a wrong
  parity bit alone leaves the data right, so this loses nothing a host
  needs; it saved the 8 words that let the client fit its quarter.

## PHY-GL-SDF candidate

- `modbus_server` and `modbus_client` together: `test_client_and_server_on_one_bus`
  (three transactions over the RS-485 bus model, both programs on their
  threads, 181,000 clocks with the host traffic, 3.6 ms).
- Server alone, shorter: `test_server_drops_a_frame_with_a_gap_inside`
  (two requests, 113,000 clocks, 2.3 ms).

## RTL scenarios (`LOOM_FW_ONLY=test_fw_modbus`)

Six run on the RTL (run 2026-11-03 01:20, all pass; simulated time and
Icarus wall time): `test_server_answers_read_write_and_write_multiple`
(3.47 ms, 96 s), `test_server_drops_a_frame_with_a_gap_inside` (2.26 ms,
39 s), `test_server_drops_crc_and_parity_errors` (2.46 ms, 44 s),
`test_client_reads_and_writes_through_a_model_server` (2.09 ms, 41 s),
`test_client_timeout_crc_error_and_broadcast` (1.73 ms, 37 s),
`test_client_and_server_on_one_bus` (3.62 ms, 90 s): 15.6 ms, about
780,000 clocks, 347 s. `test_server_exceptions_broadcast_and_other_addresses`
also passed on the RTL in that run (3.78 ms, 76 s) and is now `model_only`
to keep the module near the budget. The other eight scenarios are
`model_only` (9600 and 19200 baud, rate error, limits, the t1.5 boundary,
the client's gap and parity faults).

## A finding: the memory is the limit, not the timing

Every deadline pair holds at the fastest tick (8 clocks, 64 clocks a bit,
781250 baud) with slack to spare in most, so Modbus's timing is easy for
Loom. What is tight is the 512 words: a server with three functions, the
exceptions, the silences, the buffer and a table is 271 words, and with a
client beside it the two programs and their data take 502. The client lost
its two `OEP`s and its parity check to fit thread 3's quarter, and the
table is 16 registers. A Modbus server alone could have about 60: the
buffer must grow by two bytes for every register a request can carry.

## SDI-12: sdi12_recorder.loom and sdi12_sensor.loom

Placement: the two run together, recorder on thread 0 and sensor on thread 1
(0x080). The recorder's overflow code and variables are in thread 2's
quarter, the sensor's strings and set-up code in thread 3's: threads 2 and 3
must not be started with that image (the listing says so).

## sdi12_recorder.loom: SDI-12 data recorder

Written on 2026-11-03, after the hardware was complete (D-032), as a protocol
Loom was not designed for (D-035): SDI-12 (SDI-12 version 1.4, 2021-01-30,
sdi-12.org), the 1200-baud bus of environmental sensors, is in no Loom design
document. It reuses the bit engine's shift register in manual mode (SHO and
SHI), built for the synchronous serial programs and USB's and CAN's
encoders, whose `INV` bit does SDI-12's negative logic; `PAR`, for the even
parity of the 7E1 frame; and `LD`/`ST` of slice B, built for the I2C
EEPROM's array, which keep the command for the retries. Firmware does
everything SDI-12 is: the frame, the break and marking, the decision when a
break is due, the turn-around of the line, the response window, the
seven-character validity check and the nine-try retry sequence of 7.2.

The board. SDI-12 is one wire in negative logic (3.1, Table 1: marking,
logical 1, -0.5 to 1.0 V; spacing, logical 0, 3.5 to 5.5 V), so the chip
needs a 5 V three-state driver and a receiver: TX (OUT0) drives the
driver's input in wire polarity, DIR (OUT1) its enable, RX (IN0) reads the
line through a divider or a 5 V tolerant buffer whether or not the chip
drives it. With `BE_CFG.INV = 1` SHO puts `~bit` on TX and SHI takes `~RX`,
so the program's bits are SDI-12's logical bits.

Host interface: the command's characters, one per INQ word, ending with
`!` (bit 8 of the first forces a break). OUTQ gets every response
character as it arrives (pushed during its stop bit), then an end-of-try
word: bit 15 set, bit 14 for the last word of the command, flags in 12:8
(timeout, parity, framing, format, overrun), the try in 3:0.

Timing (7.0, Figure 3; the tick is an eighth of a bit, 1200 baud is TICK 5208
+ 85/256 at 50 MHz):

| Figure | Standard | Recorder |
|---|---|---|
| break | at least 12 ms | 15 bits, 12.5 ms (measured 12.45 to 12.54) |
| marking after the break | at least 8.33 ms | 11 bits, 9.17 ms (measured 9.17) |
| break due | new sensor, or 87 ms of marking | the first command, a new address, host bit 8, 80 ms of marking |
| gap between characters | at most 1.66 ms | 0 |
| release after the command | within 7.5 ms (+0.40) | at the end of the last stop bit (measured 0.00) |
| first response start bit | the sensor's: within 15 ms (+0.40) | waits 17.5 ms (16.67 ms is 7.2's least wait before a retry) |
| marking inside a response | 8.33 ms means retry (7.2) | 8.33 ms timeout after each stop bit |
| retry without break | 16.67 to 87 ms after the command | 17.5 ms after it (its start bit 19.1 ms after, measured), or at the end of an invalid response |
| tries | the command and at least two retries, one over 100 ms after the break (its "end" in one sentence of 7.2, its "falling edge" in the next); the sequence twice more | three tries a sequence, the third not before 114.2 ms after the break's fall, 101.7 ms after its end (measured 115.1 ms after the fall, 41.0 ms after the try before it); three sequences, nine tries |

Limits, honestly: no service request (4.4.6) and no CRC check (aMC!,
4.4.12); a response of more characters than the host takes out of OUTQ in
time is reported with the overrun flag; a host that leaves a result unread
for more than 2^15 ticks (3.4 s) before the next command can cost the
first sequence's break (the second sequence has one, as 7.2 says). A
dedicated SDI-12 interface chip would do the same with less of the host's
attention, not better on the wire.

## sdi12_sensor.loom: an SDI-12 sensor

Written on 2026-11-03, after the hardware was complete (D-032), as a protocol
Loom was not designed for (D-035). The same hardware as the recorder: the
bit engine's SHO and SHI with `INV` for the negative logic, `PAR` for the
parity, `LD`/`ST` for the address and the three response strings the host
loads. Firmware does the break detection, the 8.33 ms marking rule, the
command parser, the turn-around and the response window, and the standby
rules.

Host set-up, once, after RUN: the address, then the strings that follow it
in the responses to aI! (4.4.2, Table 7), aM! (4.4.5, Table 9, `tttn`) and
aD0! (4.4.8, Table 11), each ending with a 0 word, 72 characters in all.

| Figure | Standard | Sensor |
|---|---|---|
| break | never under 6.5 ms, always over 12 ms | spacing of 10 bits, 8.33 ms (a character's longest spacing run is 9 bits) |
| marking before the address | 8.33 ms | 10 bits, 8.33 ms; a start bit sooner sends it back to standby |
| addresses | its own; `?` with `!` (4.4.3) | the same; another address is standby |
| its marking before the response | 8.33 ms (-0.40) | driver on 1.67 ms after the command, 8.33 ms before its start bit (measured 8.33) |
| first start bit | within 15 ms (+0.40) of the command | 10.0 ms (12 bits; measured 10.0) |
| gap | at most 1.66 ms | 0 |
| release | within 7.5 ms (+0.40) of its last character | at the end of the `<LF>`'s stop bit |
| standby | after 100 ms of marking (+0.40) or a wrong address | 120 bits, 100 ms; a framing error (it may be a break) waits for the end of the spacing and 8.33 ms of marking |

Commands: a!, ?!, aI!, aM!, aD0!. A parity error, aD1! to aD9!, aAb!, aC!,
aV!, CRC and extended commands are ignored up to their `!`, with no response,
and the sensor stays awake. No service request: the host's `ttt` is a
string, so give 000 or have the recorder wait ttt seconds (it then sends a
break, which the sensor takes).

## Tests: SDI-12: sdi12_recorder.loom and sdi12_sensor.loom

`tools/protomodels/sdi12.py` is written from the standard: the 7E1 frame in
negative logic, the line (`Sdi12Line`: each chip port drives it while its
DIR pin is 1, model devices too, every RX pin sees it, contentions are
recorded), a model sensor and a model recorder with error injection (a
short break, little marking, a parity error, a late, silent or wrongly
addressed response, a sensor that needs 100 ms to wake), and
`check_transaction`, which measures one command and its response on the
line against every figure of 7.0. The chip runs on a 230.4 kHz test clock,
where a tick of 24 clocks is an eighth of a 1200-baud bit and every
millisecond is the standard's, so the RTL can run real SDI-12 timing; one
scenario uses a 2 MHz clock and the fractional tick of the 50 MHz setting.

22 bodies (23 cases): 2 build checks, 9 for the recorder against the model
sensor, 8 for the sensor against the model recorder, 2 with both programs on
one line. All pass on the model (71 s). RTL scenarios (6, all pass; 698,000
clocks, 314 s): recorder acknowledge, recorder aI!/aM!/aD0!, retry after a
parity error, the 100 ms wake (two retries without a break, the third over
100 ms after the break), sensor acknowledge, and recorder and sensor
together. The other 16 are `model_only` with the reason (a first RTL run
of 11 scenarios passed too, but took 1.2 million clocks).

PHY-GL-SDF candidate: `test_recorder_and_sensor_together` (both programs,
both directions of the line, 4! after a break and 4D0! without one, every
section 7 figure checked on the pins; 164,000 clocks on the RTL).

## Quadrature encoder: quad_decoder.loom and quad_generator.loom

## quad_decoder.loom: quadrature encoder interface

Written on 2026-11-03, after the hardware was complete (D-032), as an
interface Loom was not designed for (D-035). A quadrature encoder is not a
serial protocol: no frame, no bit, no clock, only two levels whose order of
change is the information, so this program shows Loom as a general timing
engine. Loom has no counter, no two-pin edge detector and no direction
logic in hardware. The decoder uses `JP` on input pins, built for the
bit-banged receivers, to make the program counter the decoder's state: one
two-instruction poll loop per quadrature state, so a transition costs no
table lookup. It keeps the count in a data-memory word with `ST`, built
for device emulation (the 24C02), and the direction and a sticky "index
seen" in the shared flags, built for thread-to-thread signalling, so the
decoder thread never touches a FIFO and never blocks. A second thread
answers the host with the timed `WAITB INQ_NE, T` (a command or the next
report deadline, whichever comes first) and takes the index flag with the
atomic test-and-clear of `WAITS`. What the firmware does that no hardware
does: the x4 decode, the count, the direction, the invalid-transition
check, the index latch and the report.

- **Counting** (x4, the STM32 encoder-mode and dsPIC QEI rules cited in
  `tools/protomodels/quadrature.py`): every edge of A and B counts, +1
  along AB = 00, 10, 11, 01 (A leads B), -1 the other way; a change of both
  channels at once is invalid: no count, the error count goes up, the
  decoder takes the new state. Z is gated with A = B = 0, as the
  HEDS-5540's index is: in state 00 with Z high the count is latched once
  per visit.
- **Commands** (push thread 1): `0x0000` READ; `0x4000` ZERO (an offset,
  the count reads 0 from there); `0x8000 | P` a report every P ticks of
  thread 1, P = 0 stops.
- **Report** (pop thread 1, three words): COUNT (signed, minus the
  offset); STATUS, bit 0 DIR (1: the last count was -1), bit 1 IDX (an
  index since the previous report), bits 15:2 the invalid-transition count
  mod 2^14; INDEX, the count at the latest index (minus the offset).
- **Edge rate, from the slots**: each channel is sampled every 8 clocks
  (12 in state 00, whose loop also samples Z). From the X cycle that finds
  an edge, a step costs the check of the other channel, the count, a
  two-slot `ST`, the `SIG`/`CLR` of DIR and, for -1 steps and 01 -> 00, a
  `JMP`; the next channel is sampled 24 clocks later for three of the +1
  steps, 28 for 01 -> 00 and 32 for every -1 step. So the decoder follows
  every edge if each comes at least 32 clocks (8 slots) after the last:
  640 ns at 50 MHz, 1.56 M counts/s, 390 kHz on each channel. **Measured**:
  at 32 clocks every edge is counted in both directions with an index every
  8 counts, at all four offsets against the slot grid; at 31, -1 steps fall
  behind and are reported as invalid transitions; +1 steps alone hold down
  to 25 clocks (the average of 24, 24, 24, 28) and fail at 24. A HEDS-5540
  at its 100 kHz limit with its 45 degE worst state is 62.5 clocks per edge
  at 50 MHz, inside the limit by a factor of two.
- **Weaker than a peripheral** (an STM32 timer in encoder mode counts on
  any edge of the timer clock): polled, so the 32-clock limit; no input
  filter; "both changed at once" means "both found changed when the decoder
  next looks", so two legal edges closer than the sampling interval count
  as one error, not as two counts; the three report words are read one
  after the other while the decoder runs, so a report's COUNT and INDEX may
  be a few clocks apart.

**Tests.** `tools/tests/test_fw_quadrature.py` (L3), on the model under
pytest and on the RTL under cocotb (`LOOM_FW_ONLY=test_fw_quadrature`).
The encoder is `QuadSource`, scheduled from `steps()` (spacing, jitter,
invalid transitions, index), and every report is compared with
`QuadDecoder`, the clock-exact reference watching the same pads. The rate
sweep and the HEDS-5540 turn (250,000 clocks) are `model_only`.

## quad_generator.loom: incremental-encoder simulator

Written on 2026-11-03, after the hardware was complete (D-032), as an
interface Loom was not designed for (D-035); a test source for a
motor-control board's encoder input, and for `quad_decoder.loom`. Loom has
no step or quadrature generator. The program sets the tick to the step
period with `CSRW TICK_INT` (built for baud rates; the write restarts the
grid), and stages every A or B edge with the deadline-latched
`SETP ... D` (built for clock-exact serial bit edges) before one `WAITD 1`
per step, so every edge lands on the exact clock for any whole-clock
period. Z is written with `OUT` through a one-pin `OUTGRP` (built for
parallel buses), so the index decision is a register value made before the
edge. What the firmware does that no hardware does: the Gray sequence both
ways, the step count, the index position and the report.

- **Commands** (push thread 0): a move is two words, P (1 to 0x7FFF, the
  step period in clocks, below 40 raised to 40) then S (signed steps);
  the first edge comes three periods after the command is taken (SETD 2: with SETD 1 the staged first edge could land on the SETD's own deadline, one period early, found by the tests), then one
  every P clocks; at the end the program pushes its position (signed, 0 at
  start). `0x8000 | N` puts Z every N steps (N a multiple of 4, 0: off), at
  phase 0 of the cycle the generator is in.
- **Sequence**: AB = 00, 10, 11, 01 for +1 (A leads), the reverse for -1,
  one channel per step; Z high while in 00 at the index position, as the
  HEDS-5540's index is.
- **Proved**: every pair at `.tick 40`, 16 pairs, worst slack 4 clocks (the
  +1 step into 00: 9 slots); a longer period only adds slack.
- **Weaker than a peripheral**: the latch holds one pin write, so Z is an
  ordinary write in the slot after its A/B edge and lags it by 6 to 9
  clocks (asserted by the tests); the period is a whole number of clocks
  (`TICK_FRAC` 0); a move runs to its end, INQ is read only between moves.

**Tests.** The same module: A/B edges exactly P apart at 40, 41, 57, 203
clocks, 10 raised to 40, a second move resuming from the phase the first
ended in, the index both ways; and the generator on thread 2 driving the
decoder on threads 0 and 1 through three bench wires (OUT0..2 to IN0..2),
the decoder's count equal to the generator's position after each of three
moves at 40 and 61 clocks per edge.

**PHY-GL-SDF candidate**: `test_generator_edges_are_exact` (RTL; the
40-clock period, 24 steps out and 24 back over the index every 8 steps,
every A/B edge checked to the clock and every Z edge to its 6-to-9-clock
window; about 2,200 clocks of edges in a 37,500-clock run, most of it the
host loading the image).

## An RTL scenario

`LOOM_FW_ONLY=test_fw_quadrature make COCOTB_TEST_MODULES=test_fw` from
`test/` runs the module's nine RTL scenarios in 154 s of Icarus (10.6 ms simulated, about 528,000 clocks).
`test_generator_and_decoder_together` is the one to show: three threads of
one chip, a generator on thread 2 and a decoder with its host side on
threads 0 and 1, through three board wires.

## MDIO: mdio_manager.loom and mdio_phy.loom

Memory: `mdio_manager` fits thread 0's quarter (0x000..0x041); `mdio_phy`
fits a quarter (0x000..0x07A at thread 0, 0x080..0x0FA moved to thread 1)
and keeps its register file in thread 3's quarter, 0x180..0x19F, so the two
run together on threads 0 and 1 with threads 2 and 3 free to run code below
0x180 (thread 3 must not be started: its reset vector holds register 0).

## mdio_manager.loom: an MDIO (IEEE 802.3 clause 22 and 45) manager

Written on 2026-11-03, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): MDIO, the Ethernet PHY
management bus, is in no design document. It uses the bit engine's manual
mode (`SHO`/`SHI`, built for the shift registers of SPI, UART and CAN), an
open-drain BIDIR pin (built for I2C) and the deadline schedule. What the
firmware does that no hardware does: the whole frame (32-bit preamble, ST,
OP, the two addresses, the turnaround, the data), who drives MDIO in each
part of it, MDC itself, and the turnaround check.

The host sends one word per frame, bits 15:2 being ST, OP, PHYAD and REGAD
as they go on the wire, plus a data word when OP[1] is 0. The program looks
at nothing but OP[1], which says who drives the data in clause 22 (10 read,
01 write) and in clause 45 alike (00 address, 01 write, 11 read, 10
read-increment): so clause 45 costs no words. A read returns the data and a
status (bit 0: no PHY pulled TA[0] low; bit 1: something pulled TA[1] low);
a write returns a status of 0.

One MDC period is one tick; each bit is the same five-slot loop
(`SHx; SETP MDC 1; WAITD 1; SETP MDC 0; DJNZ`), proved at 20 clocks, 2.5 MHz
at 50 MHz, the fastest MDC 802.3 allows. MDC is high 8 clocks (160 ns, the
minimum, met exactly at the fastest rate) and low 12; a slower tick
lengthens the high phase. MDIO changes 4 clocks before the rise (set-up 80
ns, minimum 10). Between the parts of a frame MDC pauses low, which clause
22.2.2.13 allows (MDC is aperiodic).

**Weaker than a dedicated manager:** the read sample is the pad 8 clocks
before the MDC rise (`SHI` sees the pad two cycles late through the
synchroniser and the next slot raises MDC), so a read needs the PHY's bit
valid P - 8 clocks after the previous rise. At 2.5 MHz that is 240 ns, not
802.3's 300; the full 300 ns needs TICK_INT 24 (2.08 MHz). A tick that is
not a multiple of 4 dithers (SEMANTICS 2): TICK_INT 23 has 20-clock periods
and reads like 20. The tests sweep it: 240 ns passes at TICK 20, 260 ns
fails there (model only), 300 ns passes at TICK 24.

## mdio_phy.loom: an MDIO PHY with 32 registers

Written on 2026-11-03 under D-035 as well. It uses the bit engine's manual
mode, an open-drain BIDIR pin, `WAITE` on the MDC input, and the data
memory (`LD`/`ST`, built for device emulation: the 24C02 of
`i2c_slave_eeprom`) for the register file, which the host loads and dumps
over IMEM. What the firmware does: preamble and start detection, the
address match, the turnaround, the register file and the write reports.

The host gives the PHY address (one word) after RUN. The PHY needs 32 ones
with their rises before ST (22.2.4.5.1; no preamble suppression, so status
bit 6 of its reset image is 0), ignores clause 45 frames, other addresses
and bad op codes, answers reads and stores writes, and reports each write to
OUTQ (register, data) as soon as its last bit is in. The store itself lands
at the next MDC rise, while the PHY counts the next preamble, which is what
lets frames follow with no gap.

At 2.5 MHz there are 20 clocks, five slots, per bit, and a `WAITE` must be
issued before the rise it waits for has been seen; so between one rise and
the next `WAITE` there are at most three slots of other work. Each receive
loop's last bit is unrolled to make room: the address match and, on a read,
the register's word are three slots each, and the read's `LD` runs between
the turnaround rise and the first data rise. The `JP` reach (31 words)
needed trampolines on the abort paths only.

**Weaker than a dedicated PHY:** it samples MDIO 4 to 7 clocks after the
rise it detects, so it needs the manager to hold MDIO 160 ns (8 clocks at
50 MHz); 802.3 asks only 10 ns. Managers that change MDIO at the fall of
MDC, as most do and as `mdio_manager` does (it holds P - 4 clocks), are
fine at every rate. Its outputs change 160 to 220 ns after the rise, inside
the 300 ns window (measured on the pins in the tests). A full OUTQ stalls
the report and the PHY misses the next frame. A frame for another PHY is
hunted through, so a 1 at its end counts towards the next preamble (they
are contiguous ones on the wire, which 22.2.4.5.1 does not forbid).

**A finding for the two-thread programs:** the first version of both
programs set OD_MASK with a plain read-modify-write. Started together, the
two threads did theirs in step, and the later write erased the other
thread's bit (the PHY's MDIO became push-pull and never drove). Both now
read OD_MASK back three slots after writing it, when any concurrent
read-modify-write has landed, and retry if their bit is gone. The other
shipped programs keep the plain read-modify-write; a pair whose set-up code
is aligned the same way would meet the same race.

## Tests: MDIO: mdio_manager.loom and mdio_phy.loom

Assembly (L2-DEADLINE); the manager against the model PHY (clause 22
write and read with every edge checked against 22.3.4, the 240 / 260 / 300
ns sweep, no PHY, a PHY driving TA[1], clause 45 address, write, read and
read-increment, 1 MHz and 400 kHz); the PHY against the model manager
(reads of the reset image, a write reported and read back, output delay
measured on the pins, frames with no gap, other addresses, 31-bit
preambles, clause 45 ignored, a write with TA 00 stored); the two programs
together on threads 0 and 1 with the bench wiring MDC and one open-drain
MDIO line; and the reference model alone.

PHY-GL-SDF candidate: `test_manager_and_phy_together`: two threads, one
open-drain line between two pads, a write and three reads at 2.5 MHz, the
manager's set-up and the PHY's clock-to-output both inside 22.3.4; about
77,000 core clocks with the host transfers (1.54 ms of RTL time, 23 s of
Icarus); the frames themselves are about 6,000.

RTL scenario: every body except the two `model_only` ones (the 260 ns limit
case and the slow-rate sweep) runs on the RTL.

## I2S and PDM audio: i2s_tx.loom and pdm_rx.loom

## I2S and PDM: i2s_tx.loom and pdm_rx.loom

Two programs written on 2026-11-03, after the hardware was complete
(D-032), for protocols Loom was not designed for (D-035), and chosen
because a judge called audio a deliberate edge case: I2S needs a bit clock
that never pauses, and a PDM microphone needs a decimation filter. Nothing
in Loom was built for audio: there is no clock divider output, no
frame counter, no word-select logic and no CIC. The point of these two is
to show exactly what one thread can do there, and where it stops.

- The **I2S transmitter** (`i2s_tx`) uses the bit engine's manual shifter
  (`SHO`, SEMANTICS 6.9, built for the serial protocols) for SD, MSB first;
  the deadline-latched pin write (`SETP pin, v, D`, SEMANTICS 6.10, built for
  clock-exact UART and WS2812 edges) for every SCK edge, on a fractional
  tick (`TICK_FRAC`, built for UART rates); and the FIFOs. The firmware
  makes the continuous SCK, the WS timing, the frame and the underrun rule.
- The **PDM receiver** (`pdm_rx`) uses the same deadline latch for the
  microphone clock and `IN` for the data, and does the whole decimation in
  the ALU: a second-order CIC, two integrators per PDM bit and two combs per
  output word.

Sources, cited in `tools/protomodels/i2s.py`: NXP UM11732 "I2S bus
specification" Rev 3.0, 17 February 2022 (the Philips text of February
1986, revised 5 June 1996), sections 3.1, 3.2 and Table 3; ST MP34DT01-M
datasheet, DocID026514 Rev 3, September 2014, Tables 3, 5 and 7; Hogenauer,
"An economical class of digital filters for decimation and interpolation",
IEEE Trans. ASSP-29, 1981, for the CIC.

### The budget: where one thread lands

At 50 MHz a thread issues once every 4 clocks. A continuous clock costs two
slots per edge (`SETP ..., D` and `WAITD 1`), so a clock with one more
instruction per half period has a half period of 3 slots, 12 clocks.

| | needs | Loom, one thread | verdict |
|---|---|---|---|
| I2S, 16-bit stereo, 44.1 kHz | SCK 1.411 MHz | up to 2.083 MHz (fs 65.1 kHz) | fits |
| I2S, 16-bit stereo, 48 kHz | SCK 1.536 MHz | | fits |
| I2S, 96 kHz, or 24-bit in 32-bit slots at 48 kHz | SCK 3.072 MHz | | does not fit (32-bit slots up to 32.5 kHz) |
| PDM microphone clock | 1 to 3.25 MHz, 2.4 typical (MP34DT01-M) | 1.5625 MHz with a CIC2 (8 slots per bit) | fits at the low end; 2.4 MHz and 3.072 MHz do not |
| PDM output | 16 kHz speech to 48 kHz audio | 24.414 kHz, about 12 bits (CIC2, R = 64) | speech-grade; audio needs host filtering |
| Host feed for 48 kHz stereo | 96 k words/s into a 4-word INQ (41.7 us) | the host port moves about 280 k words/s at 6.25 MHz | possible, but the host must refill within 40 us |

## i2s_tx.loom: I2S controller transmitter

- **Host command** (push to thread 0): one 16-bit two's complement sample
  per word, left then right, left first. 32 SCK per frame, so fs = SCK / 32.
- **Results**: none.
- **Rate**: one tick is half an SCK period; the host sets `TICK_INT` and
  `TICK_FRAC` before RUN. Proved for a tick of 12 clocks or more (SCK at
  most 2.083 MHz). 48 kHz is TICK 16 + 71/256 (47.998 kHz), 44.1 kHz is
  TICK 17 + 183/256.
- **Bit timing**: the rise half is `WAITD; SHO; SETP SCK, 0, D` and the
  fall half `WAITD; <op>; SETP SCK, 1, D`: SD is clocked out on the
  leading edge (3.1 allows either), one slot after SCK rises. Table 3 is
  measured on every change: SD and WS change 4 clocks after the rising
  edge at tick 12 and 6 to 9 clocks after it at 48 and 44.1 kHz, so the
  hold is at least 4 clocks (80 ns), the delay at most 0.28 T against
  0.8 T and the set-up at least 0.72 T against 0.2 T; tHC and tLC are T/2
  (16 or 17 clocks at 48 kHz), above 0.35 T. (The first version changed
  SD after the falling edge; at 48 kHz its delay reached 26 clocks
  against 0.8 T = 26.04. Inside Table 3, but by 0.04 clock, so it was
  reworked.)
- **The LSB and WS**: WS must change with the LSB, after bit 15's rising
  edge, and a rise half has one slot, so one `OUT` writes SD and WS
  together there, from a word (the LSB of the sample, the next WS)
  computed in earlier op slots. That is why SD and WS must be adjacent
  pins (or SCK must not lie between them: `OUT` writes the whole group).
- **Word work in the gaps**: the fall half's op slot is the loop's `DJNZ`
  for bits 1 to 4; bits 5 to 16 are unrolled and their twelve op slots
  build the LSB/WS word (`MOV`, `ANDI`, `SHLI`, `XORI`, `OR`), fetch the
  next sample (`LDI r0, 0`, a `WAITB INQ_NE, T` test, `BT`, a `.bounded`
  `POP`), reload the count, load SR and jump back. Worst slack 0 everywhere: every
  slot of the thread is spent.
- **Underrun rule**: a word the host has not queued by bit 11 of the word
  before it is sent as 0, and SCK does not move. The program has no frame
  marker, so an underrun that falls between the two words of a frame
  shifts the host's later words by one channel; a host that must never
  swap channels keeps INQ from running dry (see QUESTIONS.md item 1).
- **Start**: SCK idles low; the program waits for the first word, then
  sends 12 SCK with WS = 1 and SD = 0 (the tail of an empty right word), so the first left
  word starts with a proper WS change. After that SCK never stops.
- **Edge exactness**: each SCK edge is a staged write. At a whole tick that
  is a multiple of 4 clocks (12, 16) the edges are exactly periodic. At a
  fractional tick of 17 clocks or more each edge lands on its exact tick
  (44.1 kHz, tested on the model: every rise within one clock of the
  ideal). Between 12 and 17 an interval's `WAITD` can issue in its tick's
  own X cycle when the one before completed 3 clocks late, and rule 2 of
  SEMANTICS 6.10 lands the edge at its commit, one clock after the tick:
  at 48 kHz every rise is within 2 clocks (40 ns) of the ideal grid and
  the mean rate is exact. SD and WS move on the 4-clock slot grid.
- **Limits**: 16-bit stereo only; no MCLK (the DAC must derive its clock
  from SCK, as a PCM5102A does in its 3-wire mode); no 96 kHz, no 24-bit
  at 48 kHz; the host feed is the hard part (96 k words/s at 48 kHz).
- Size: 103 words, fits thread 0's quarter.
- **PHY-GL-SDF candidate**: `test_i2s_frames_are_decoded_and_timed` at
  `tick12` (about 6,000 clocks of SCK after the load; every edge must be
  exactly 24 clocks apart).

## pdm_rx.loom: PDM microphone receiver with a CIC2 decimator

- **Host command**: none (the program sets its own tick: 16 clocks).
- **Results** (pop from thread 0): one word per 64 PDM bits, 24,414 per
  second: the CIC2 output, unsigned 0..4096, 2048 for silence (a triangle
  of height 64 over the last 127 bits). The first two words fill the
  filter. A word due while OUTQ is full is dropped; the filter state is
  kept, so the next word is right.
- **Clock**: 1.5625 MHz (50 MHz / 32), duty exactly one half, every edge
  exactly periodic (tick 16 is four slots). Inside the MP34DT01-M's 1 to
  3.25 MHz and 40 to 60 % duty (Table 5), below its 2.4 MHz typical.
- **Sampling**: L/R = GND, data valid while CLK is low (Table 7). `IN`
  reads DAT two slots after the fall. Measured on the golden model with a
  microphone model whose data turns valid k clocks after the fall: right
  for k <= 4, wrong from 5, so the sample is taken at the fifth clock edge
  after the fall, 11 clocks before the rise: 80 ns for the microphone
  against TL,EN 18 ns. In the tests the microphone drives the complement
  of its bit while it would be high impedance, so a sample in the wrong
  half would read garbage.
- **Decimation**: CIC, order 2, R = 64, M = 1, modulo 2^16. The two
  integrators run in the clock-high half of every bit, the combs and the
  push in ten unrolled bits per block (one op slot each), the loop's
  `DJNZ` in the other 54. Worst slack 0 everywhere.
- **Tested**: every word equals the reference CIC2 (written as its impulse
  response, `tools.protomodels.i2s.cic`) of the bits the microphone model
  sent, bit-exact; a 1 kHz half-scale tone from a second-order
  sigma-delta modulator is fitted within 2 % of 0.5 times the CIC's
  droop, DC within 0.5 % of scale, residual under 2 % of scale.
- **Limits**: one microphone (a stereo pair needs a second sample and two
  more integrators: four slots per bit more than there are); 1.5625 MHz
  only; a CIC2 alone has sinc^2 droop (-0.8 dB at 4 kHz) and weak alias
  rejection near multiples of 24.4 kHz, so an audio path would follow it
  with a half-band and compensation FIR on the host. About 12 bits.
- Size: 113 words, fits thread 0's quarter. It and `i2s_tx` use disjoint
  pins, but both are thread-0 sources: to run them together one must be
  re-sectioned to another thread (`.thread 1`).
- **PHY-GL-SDF candidate**: `test_pdm_silence_is_midscale` (about 16,000
  clocks after the load; every CLK period must be exactly 32 clocks and
  every word bit-exact).

## Tests: I2S and PDM audio: i2s_tx.loom and pdm_rx.loom

`tools/tests/test_fw_audio.py` (L3-AUDIO): 8 model scenarios, 6 on the
RTL; `model_only`: `test_i2s_at_44k1` (a third rate repeats what the two
RTL rates prove) and `test_pdm_full_outq_drops_words_and_keeps_the_filter`
(waits out a full OUTQ, about 40,000 clocks with nothing new on the pins).

## Wiegand to UART bridge: bridge_wiegand_uart.loom

## bridge_wiegand_uart.loom: a Wiegand-to-UART bridge on two threads

Written on 2026-11-03, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Like `bridge_uart_dmx.loom`,
it runs two different protocols on two threads and hands the data over
inside the chip with no host in the loop: thread 0 is a Wiegand panel
(`wiegand_panel.loom`'s receiver, SIA AC-01's windows) that reads 26-bit
(H10301) and 34-bit (H10306) cards and checks both parities; thread 1
sends each card as one ASCII line at 115200 baud 8N1, as an access-control
reader's serial output does. The host loads the image, sets the two ticks
and starts both threads, and nothing more.

Hardware used, and what it was built for: the timed waits (`WAITP ... T`,
built for the PS/2 and I2C timeouts) and the tick restart (a `CSRW
TICK_INT`, built for the UART, CAN and Manchester receivers'
hard-synchronisation) for the Wiegand pulses; the deadline-latched pin
write (`SETP ... D`, built so firmware edges land on the exact tick) for
the UART bits; LD/ST to data memory (built so device emulators can keep a
register file) for the card queue. What the firmware does that no hardware
does: watching two lines at once, the bit count, the frame end, the glitch
and both-low checks, both parities, the queue, the hexadecimal and decimal
formatting and the UART framing.

- **The line**: `W` NN ` ` HEX ` ` SS CR LF, for example `W26 02468AC
  OK`. NN is the bit count (two decimal digits; 63 means 63 or more), HEX
  the raw frame with its parity bits, ceil(min(N, 48)/4) upper-case digits
  (7 for 26 bits, 9 for 34), so the host can decode any card format. SS is
  `LE` (both lines low at once, or a line held low for 255 ticks), else
  `OV` (more than 48 bits; the last 48 shown), else `OK` or `PE` for 26 and
  34 bits, else `--`. A `!` in place of the `W` says the queue was full and
  cards were dropped before this one. A frame of glitches only gives no
  line. ASCII because such output is read by people and terminal-grade
  software; hexadecimal because it needs no division and keeps the bridge
  format-agnostic. 16 characters a 26-bit card (1.39 ms at 115200 baud),
  18 a 34-bit card (1.56 ms).
- **The queue**: a ring of 8 records of four words in data memory (the
  status, then the last 48 bits as three words). Two free-running counts,
  each written by one thread only: WR (thread 0) and RD (thread 1). Thread
  0 stores the four words of a record, then `ST WR + 1`; if WR - RD is 8
  it drops the card and marks the next one LOST. Thread 1 waits for WR !=
  RD, formats the line from slot RD mod 8 into its line buffer, `ST RD +
  1`, and sends. Capacity: 8 cards waiting plus the one on the wire; on
  overflow the newest is dropped and the order kept.
- **No torn record, no waiting**: thread 0 writes a slot only when the RD
  it read (current or older, never ahead) shows thread 1 has finished with
  it, and thread 1 reads a slot only after the WR that published it, which
  followed the slot's four stores; each LD and ST is one access at one edge
  of the one memory port (SEMANTICS 6.11). Thread 0 never waits on RD (a
  full queue drops) and thread 1 waits only on an empty queue. LD/ST take
  two of a thread's own slots whatever the others do, and the barrel gives
  each thread every fourth clock (SEMANTICS 2), so the Wiegand timing does
  not depend on the UART and the UART timing does not depend on the cards:
  the tests check both edge for edge.
- **Rates**: thread 0's tick as `wiegand_panel.loom` (suggested 5 us,
  TICK_INT 250 at 50 MHz; 16 or more); the frame end is an image word (258,
  default 5000 ticks, 25 ms), patched by the host before RUN for a faster
  reader. Thread 1's tick is one bit: TICK_INT 434, TICK_FRAC 8 at 50 MHz;
  every bit is a `SETP ... D` on its tick, so the edges are exact to the
  clock at any rate; the pairs are proved for 40 clocks a bit or more.
- **Memory**: thread 0 122 words, thread 1 128 (its whole quarter); WR,
  RD and END at 256 .. 258, the queue at 264 .. 295, the line buffer at
  296 .. 316 (thread 2's quarter). Thread 3's quarter is free for another
  program; thread 2 cannot run beside it.
- **Weaker than a dedicated device**: the Wiegand lines are polled (a fall
  is seen 2 to 26 clocks after the pad) and both-low is checked at three
  points of a pulse, not continuously (as `wiegand_panel.loom`). The count
  saturates at 63 and only the last 48 bits are kept. At 115200 baud the
  UART drains a line in under 1.6 ms while cards at SIA's timing come about
  30 ms apart, so the queue matters only for a slower UART (9600 baud:
  16.7 ms a line), which the tests run.
- **Timeline**: first line written 02:37 (Eastern, 2026-11-03), assembled
  clean 02:43, green on the model 02:49, on the RTL 02:54.

**Tests.** `tools/tests/test_fw_bridge_wiegand_uart.py` (L3), on the model
under pytest and on the RTL under cocotb (`LOOM_FW_ONLY=test_fw_bridge_wiegand_uart`).
The RTL runs at a 5 MHz test clock, as `test_fw_wiegand.py` does: the
panel's tick 25 (5 us), SIA's shortest interval (200 us), a 500 us frame
end and 115200 baud at 43.40 clocks a bit. Two scenarios run there: three
cards (26-bit, 34-bit, 26-bit with a bad parity) in and three lines out,
every UART edge to the clock; and the independence check, three runs
showing READ (thread 0) edge for edge the same with and without UART
traffic and TX (thread 1) edge for edge the same with and without cards
arriving. On the model only: other lengths, glitches and line errors; six
cards at 9600 baud piling up in the queue, none lost; the overflow rule
(eleven cards with thread 1 held: eight queued, three dropped, the next
line `!`); 50 MHz at 115200 baud.

**PHY-GL-SDF candidate**: `test_bridge_sends_26_and_34_bit_cards_as_lines`
(RTL; 183,000 clocks, 100 s of Icarus: three cards, three
lines of 16, 18 and 16 characters, every UART edge checked to the clock
against the 115200 baud grid, READ's six edges against the frames).

## NEC infrared to WS2812 bridge: bridge_ir_ws2812.loom

## bridge_ir_ws2812.loom: an infrared remote drives a WS2812B strip

Written on 2026-11-03, after the hardware was complete (D-032), as a
protocol pair Loom was not designed for (D-035). Two threads, two
protocols, no host in the loop: thread 0 decodes NEC frames and repeat
codes from a receiver module (a TSOP38238 or alike) on IN0 and turns each
key into a strip state; thread 1 drives a WS2812B strip on OUT0 and
refreshes it when that state changes. The host loads the image, sets
thread 0's tick and starts both threads; nothing passes through the FIFOs
afterwards.

Hardware used, and what it was built for: the timed waits (`WAITP ... T`
against `SETD`, SEMANTICS 6.4, built for PS/2 and I2C timeouts) and the
tick restart on an edge (`CSRW TICK_INT`, SEMANTICS 4, built for the UART,
CAN and Manchester receivers) in thread 0, which is `ir_nec_rx.loom`'s
receiver; the deadline-latched pin write (`SETP pin, v, D`, 6.10, built for
clock-exact edges) in thread 1, which is `ws2812.loom`'s transmitter; and
one word of data memory (`LD`/`ST`, 6.11, built so device emulators can
keep a register file) between them. What the firmware does that no
hardware does: NEC's pulse-distance decoding, windows, glitch filter and
inverse checks, the address filter, the command map with its held-key
repeat, brightness scaling, the WS2812 bit timing and the hand-off.

**Command map.** Standard NEC frames to address 0x00 only, with the key
codes of the common 21-key NEC remote: digits 0..9 (0x16 0x0C 0x18 0x5E
0x08 0x1C 0x5A 0x42 0x52 0x4A) pick colours 0..9 and turn the strip on;
VOL+ (0x15) and VOL- (0x07) step the level up and down (0..7, nothing when
off or at the end); PLAY (0x43) toggles on and off, keeping colour and
level. A repeat code re-applies the last frame's key if it was VOL+ or
VOL-, so a held key ramps one level every 108 ms. Anything else ends the
hold and changes nothing: another address, an extended address, a wrong
inverse, an unmapped key, a mark or space out of its window. Each byte of
the colour is `c >> (7 - L)`, so a step halves or doubles the light. The
key codes come from the widely published key table of that remote, not
from a manufacturer's document (QUESTIONS 1).

**The strip.** Every LED shows the same colour, so no frame buffer: thread
1 holds G, R and B in three registers and sends them NLEDS times. NLEDS is
a data word the host may patch before RUN (1 .. 65535; 60 in the image,
1.84 ms a frame), bounded by refresh time and the supply, not by memory.
The timing is `ws2812.loom`'s: T0H 20 clocks, T1H 40, period 64 (1.28 us)
for both values, every edge on its exact clock, 55 us low between frames.
`ws2812.loom`'s byte fetch from INQ is five slots; rotating three
registers through the shifter would be seven, two more than a 0 bit's low
phase has. So the bit loop is written three times, one copy per byte of an
LED, and each copy loads the next byte in two or three slots and jumps into
the next copy. No POP is left to declare bounded, and all 49 pairs of
thread 1 are proved with 8 clocks of worst slack.

**The hand-off.** One word, STATE (colour, level, on), written by thread 0
only with one `ST` and read by thread 1 only with one `LD`: one access at
one edge, never half written (6.11). Thread 1 reads it once, computes G, R
and B into registers before the first rise, and reads it again only after
the frame and its reset gap, so every frame shows one state and is never
cut short. It starts a frame only when STATE differs from the state it
last sent: a key that changes nothing (a digit already shown, VOL+ at 7)
sends nothing. Changes that come faster than frames coalesce, and the strip
always ends on the last state. Thread 1 never waits on thread 0, `LD`
takes two of its own slots whatever the others do, and the barrel gives it
every fourth clock, so its edges do not depend on the IR traffic; the RTL
test compares them clock for clock. No shared pin register is
read-modify-written (thread 0 only reads IN0, thread 1 only `SETP`s OUT0,
and pin commits are bit-masked), so the start-up race
(two threads each setting a bit of `OD_MASK`) cannot happen.

**Memory.** 339 of 512 words. Neither thread fits its quarter (the
receiver alone is 112 words, the three bit loops 75), so both spill into
thread 2's quarter after the data: thread 0 0 .. 120 and 302 .. 331,
thread 1 128 .. 240 and 332 .. 360, data 256 .. 301. Thread 2 cannot run
beside the bridge; thread 3's quarter is free.

**Weaker than a dedicated controller.** One colour for the whole strip (no
per-LED patterns: there is no room for a frame buffer and a pattern
engine beside the receiver); one fixed remote address and key table in the
image; no first-repeat delay (a held VOL key steps on the first repeat,
108 ms after the frame).

**Tests** (`tools/tests/test_fw_bridge_ir_ws2812.py`). On the RTL, on the
1.824 MHz board of `test_fw_ir_nec` (thread 0's tick 64 + 32/256: the
same waveform in microseconds, 27 times fewer clocks; thread 1's timing is
in clocks and is checked as at 50 MHz): a VOL+ frame and its repeat step
the level twice, one strip frame each, each after its burst; and the strip
edges are identical clock for clock with and without an NEC frame arriving
mid-frame. On the model only (cost): every key of the map, six kinds of bad
frame ignored and a bad frame ending a hold, a 150-LED strip that never
tears while a held key ramps faster than frames go out, and the image's 60
LEDs at the 50 MHz tick. Every pulse is checked against the datasheet
windows by `Ws2812Rx` and against the header's exact figures.

**PHY-GL-SDF candidate:**
`test_bridge_a_frame_and_its_repeat_change_the_strip_as_mapped` (RTL,
about 230 k clocks): both threads, every WS2812 edge latched on its exact
clock, LD/ST across threads.

Wall clock (2026-11-03, Eastern): first line 03:54, assembled clean
`--strict` 03:56, green on the model 04:09, green on the RTL 04:15, whole tools suite and `check_all.sh quick` green (but the expected `test_mutate_rekey` worktree failure) 05:26.

## DShot telemetry to UART bridge

## bridge_dshot_uart.loom: bidirectional DShot telemetry to a UART

Written on 2026-11-04, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035), and as a bridge with no host in
the loop: thread 0 runs bidirectional DShot600 to an ESC and decodes its
eRPM replies, thread 2 prints each one as a line on a UART, and the host
only loads the image, sets the two ticks, starts threads 0 and 2 and pushes
the interval and the throttle (two INQ words, `dshot_tx`'s formats; a later
word changes either). Nothing is read back.

- **Hardware it uses, and what that was built for**: the deadline-latched
  pin write (`SETP ... D`, built so firmware edges land on the exact tick)
  for every DShot and UART edge; the timed wait (`WAITP ... T`, built for
  the PS/2 and I2C timeouts) for the reply window; the bit engine's NRZI
  decoder (built for USB) for the reply's line code; and the instruction
  memory read and written as data (`LD`/`ST`, built so device emulators
  can keep a register file) for the 5b/4b table and the queue between the
  threads. No hardware knows DShot, GCR, the queue or the line format.
- **Thread 0** is `dshot_bidir` with its OUTQ push replaced by the queue:
  the inverted frame and checksum, the turnaround, the 36-bit reply window,
  sampling at 5/4 of the bit rate, the 5b/4b decode and the telemetry
  checksum are all as that section describes, with the same limit: the
  reply is sampled mid-bit on Loom's clock and not resynchronised on its
  edges, so the ESC's reply rate may be off by -1.5 % to +2.5 % at
  DShot600 (50 MHz), where a dedicated decoder would track every edge.
- **The lines** (7 characters; 8 for a D line), in the order of the
  frames:
  - `E VVV\r\n`: the reply's 12-bit value `eeem mmmm mmmm` in three
    upper-case hex digits (Betaflight's raw value: an eRPM period of
    `m << e` us, or an Extended DShot Telemetry type and value). Hex and
    raw because it is lossless (EDT frames pass through untouched), needs
    no division (eRPM = 60e6 / period would) and is the field the flight
    controller keeps. `E FFF` is a stopped motor.
  - `! NRP\r\n` no reply in the window, `! GCR\r\n` a 5-bit code that is
    not GCR, `! CRC\r\n` a checksum whose nibbles do not XOR to 0xF.
  - `D NNNN\r\n`: NNNN (hex) replies were dropped just before the line
    that follows.
- **The queue**: eight two-word records (the word `dshot_bidir` would
  push, then the count of the replies dropped just before it) and three
  shared words, each written by one thread only: WR and LOST (thread 0),
  RD (thread 2). Thread 0 publishes a record (both words, then WR + 1) or,
  with eight waiting, drops the reply and adds one to LOST; LOST goes into
  the next record that finds room and is cleared. Thread 2 waits for WR to
  differ from RD, takes the record, frees the slot (RD + 1), prints the D
  line if the count is not zero, then the record's line. Neither thread
  ever waits for the other, so the DShot timing does not depend on the
  UART and the UART edges do not depend on the replies.
- **Overrun: drop and count, never back-pressure.** The motor's frame
  stream must not stall for a logger. A reply that finds the queue full is
  dropped; the count travels with the next record, so the log shows every
  gap where it is and how long it was, and every reply is either printed
  or counted (the tests check this exactly).
- **Rates.** Thread 0's tick is `dshot_bidir`'s (DShot600: TICK 4 + 43/256
  at 50 MHz, 4 at 48 MHz). The frame rate chosen is I = 75 bit periods,
  8 kHz at DShot600, the usual bidirectional loop rate; the grid holds
  for I >= 60 (measured on the model at 48 and 50 MHz with the reply 30 us
  after the frame; `dshot_bidir` alone: 59). Thread 2's tick is one UART
  bit: 1 Mbaud is TICK 50 at 50 MHz and 48 at 48 MHz, exact to the clock;
  115200 baud is 434 + 8/256. At 1 Mbaud a line takes 70 us and starts
  13.6 us after its reply's last bit (48 MHz, measured), so the 8 kHz
  stream is printed in full. At 115200 baud a line takes 608 us, about
  five frames: after one reply on the wire and eight queued, about one
  reply in five is printed and the rest are counted (model, 30 replies:
  14 printed, 13 counted in four D lines, 3 still in LOST when the stream
  stopped). The UART's own rate error is the tick's (0 at 1 Mbaud,
  +0.0004 % at 115200), far inside any 8N1 receiver's tolerance (Analog
  Devices / Maxim application note 2141 is the usual citation for that
  tolerance; not checked here).
- **DShot sources**: as `dshot_bidir`, all cited in
  `tools/protomodels/dshot.py` (Betaflight master 81e82a6 `dshot_dpwm.h`,
  `dshot.c`, `pwm_output_dshot_shared.c`; Bluejay 0368d11; the
  brushlesswhoop handbook), with the decisions recorded in its header.
- **Words**: 287 of 512. Thread 0 has 173 (19 more than `dshot_bidir`:
  the queue code, and one `JMP idle` because the loop's `BZ idle` no
  longer reaches), to 0x0AC, so thread 1 must not be started (the
  assembler says so); the shared words, the queue (0x0E8..0x0F7) and the
  line buffer (0x0F8..0x0FF) fill the end of thread 1's quarter; thread 2
  has 111 words at 0x100..0x16E; thread 3's quarter is free.
- **Weaker than dedicated hardware**: the reply sampling above; a line
  per reply, so a 115200 baud logger sees about one reply in five at
  8 kHz (the counts make that honest, not lossless); and the value is
  printed raw: a reader converts `m << e` to a period and eRPM itself.

### Tests (`tools/tests/test_fw_bridge_dshot_uart.py`, L3-BRIDGE-DSHOT)

On both backends: five replies at 8 kHz printed as five lines, every
DShot and UART edge exact to the clock at 48 MHz; a bad checksum, a
non-GCR code and a missing reply as their lines between good ones; the
overrun, made short by a preloaded full queue at 240 kbaud (the D line,
the drops counted, every reply accounted for, the frame grid unmoved).
On the model only: the overrun at 115200 baud with the drain and the
exact accounting of 30 replies; the grid at I = 60; DShot600 at 50 MHz.
And the `--strict` assembly with the word map.

**PHY-GL-SDF candidate**: `test_bridge_prints_one_line_per_reply` (48 MHz,
five frames and five lines, about 114 k clocks; every DShot pulse and UART
bit is checked to the clock, so a timing-annotated run would show any
edge a gate delay moved).

### RTL scenario

`LOOM_FW_ONLY=test_fw_bridge_dshot_uart make COCOTB_TEST_MODULES=test_fw`
from `test/`: the three scenarios above (the model-only ones are skipped).

## ARINC 429

The two run together, transmitter on thread 0 (0x000..0x042) and receiver on
thread 1 (0x080..0x0F8), each in its own quarter; threads 2 and 3 are free.

## ARINC 429: arinc429_tx.loom and arinc429_rx.loom

ARINC 429 is the data bus of most civil aircraft avionics: one transmitter,
up to twenty receivers on a twisted pair, 32-bit words. It is in no Loom
design document. Its line is bipolar return-to-zero with three levels: a
1 is a HI half-bit then a NULL half-bit, a 0 a LO half-bit then NULL, and
the words are delimited by at least four bit times of NULL. A board
connects Loom to the bus through a line driver and a line receiver (Holt
HI-8585 / HI-3182 and HI-8482 / HI-8588 style), which take and give the
three levels as two logic lines: A high for HI, B high for LO, both low
for NULL. So both programs use two pins.

The figures come from public secondary sources: ARINC Specification 429
Part 1 is sold and was not read. `tools/protomodels/arinc429.py` cites
each: the Holt HI-8282A datasheet (DS8282A, May 2001), whose page 3
tabulates the timing ARINC 429 gives for received data (high speed 100
kbit/s +-1 %, a pulse 5 us +-5 %, rise and fall 1.5 +- 0.5 us; low speed
12 to 14.5 kbit/s, a pulse 34.5 to 41.7 us, rise and fall 10 +- 5 us) and
describes its own receiver's rules (10 samples a bit, 8 to 12 samples from
bit to bit, three NULL samples before a word, odd parity) and transmitter
(a 4-bit gap); and the Alta Data Technologies "ARINC Protocol Tutorial"
and Wikipedia's "ARINC 429" for the word: label bits 1 to 8 sent most
significant bit first (bit-reversed against the octal label), SDI 9 and
10, data 11 to 29, SSM 30 and 31, odd parity in bit 32.

Both use the same host format for a word, two FIFO words, low first: a
32-bit value V whose bit k is ARINC bit k + 1, except that bits 7:0 hold
the label as written in octal (label 0o205 is 0x85); the programs do the
reversal. This is the order a Holt or DDC protocol chip shows a host.

What a dedicated chip does better: the HI-8282A has an 8-word transmit
FIFO and two receivers with a 1 MHz sampling clock of their own; Loom's
FIFOs are 4 words, so the host must keep the transmitter's INQ fed two
ARINC words at a time and take each report (three words) from OUTQ before
the next word ends. A Loom thread is one transmitter or one receiver, so a
four-thread chip is at most, say, one transmitter and three receivers.
The line driver and receiver are needed in any case: ARINC 429's +-10 V
levels and slew control are analog.

## arinc429_tx.loom: ARINC 429 transmitter

Written on 2026-11-04 after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035).

- **Hardware reused**: the deadline-latched pin write (`SETP pin, v, D`,
  SEMANTICS 6.10, D-016), built so WS2812 pulses land on the exact clock,
  with the fractional tick (SEMANTICS 4), built for UART rates; `REV` and
  `PAR`, put in for bit order and UART parity. No bit engine: its DIFF
  output drives two pins as complements, never the both-low NULL.
- **What the firmware does**: the return-to-zero coding, the label
  reversal, the odd parity bit, the word gap, the host's speed and gap.
- **Pins**: TXA = OUT0 (HI), TXB = OUT1 (LO), push-pull, idle NULL (both
  low). Every edge moves one pin only (a 1 is TXA up then down, a 0 the
  same on TXB), so both are never high together, whatever the tick.
- **Host words** (push to thread 0): an ARINC word as two words, low
  first, in the host format above. Bit 32 from the host is ignored: the
  program computes odd parity over bits 1 to 31 and sends it. Words go out
  back to back while INQ holds them; if only the low half is there when a
  gap begins, the gap waits for the high half (a longer gap is still a
  valid one), and with INQ empty the line stays NULL.
- **Configuration**: the word at symbol `cfg`, loaded with the image (the
  host may rewrite it before RUN): bits 7:0 the gap G in bit times (at
  least 4), bit 15 RAW, which sends bit 32 as the host gave it (to test a
  receiver's parity check). Default G = 4, RAW = 0.
- **Rate**: the host's, one tick per half-bit, TICK = f_clk / (2 x rate):
  250 at 50 MHz for 100 kbit/s, 2000 for 12.5 kbit/s, 2083 + 85/256 for 12
  kbit/s and 1724 + 35/256 for 14.5. Proved for ticks of 32 clocks or
  more, so 100 kbit/s needs a 6.4 MHz clock or faster.
- **Why 32 clocks**: a bit's work (shift out the next bit, test it, stage
  its rise) rides in the NULL half before the rise: 8 slots on the path
  where the 16th bit of a half-word is followed by the move of the next
  half and two counter reloads, which is the worst slack of 0. The gap's
  work (the two guarded POPs, the label reversal, the parity) is spread
  over its first three WAITD 2, 13 slots at most in 2 ticks.
- **Timing measured** (tests, against the windows of the model): at 50 MHz
  and 100 kbit/s every pulse is exactly 250 clocks (5.000 us, window 4.75
  to 5.25), every bit exactly 500 (10.000 us, window 9.90 to 10.10), the
  HI/NULL ratio exactly 50 %, and consecutive words exactly 36 bits apart
  (4 bits of gap after bit 32's bit time, the minimum). On a 10 MHz board
  at 12.5 kbit/s every pulse is 40 us (window 34.5 to 41.7). At 12 and
  14.5 kbit/s on 50 MHz the fractional tick puts every edge within one
  clock of the ideal grid (41.67 and 34.48 us pulses), and the mean bit
  over a word is inside the 12 to 14.5 kbit/s window. The rise and fall
  windows (1.5 +- 0.5 us, 10 +- 5 us) belong to the line driver; the
  checker takes the driver's slew and checks the pulses still reach their
  level (1.5 us and 10 us used).
- **Size**: 67 words in thread 0's quarter. `--strict`: 16 deadline pairs,
  worst slack 0, two `.bounded` POPs (each guarded by a `WAITB INQ_NE, T`
  just before it that completed with T = 0; only this thread pops INQ).
- **Not done**: more than one transmitter per thread; a transmit FIFO
  deeper than INQ's four words (two ARINC words).

## arinc429_rx.loom: ARINC 429 receiver

Written on 2026-11-04 after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035).

- **Hardware reused**: the bit engine's `SHI` (built for USB, CAN and the
  Manchester receiver) to shift each bit in, pointed at RXA; the `NOW`
  counter (the deadline timebase) to stamp edges; a timed `WAITP` (built
  for I2C clock stretching) to bound the wait for each NULL; `PAR`, `REV`,
  and `LD` (built for the EEPROM emulation) for the label table.
- **What the firmware does**: the word sync on the NULL gap, the
  bit-to-bit rate check, the three-level decoding from two lines, both
  lines high as an error, the parity check, the label filter, the reports.
- **Pins**: RXA = IN0 (high on a ONE), RXB = IN1 (high on a ZERO); both
  low is NULL.
- **Rules** (Holt HI-8282A page 3): a word starts at a rise after 3 bit
  times or more of NULL (Holt's 3 NULL samples); each later rise is 0.75
  to 1.25 nominal bits after the one before (Holt's 8 to 12 samples of
  10); the line must be NULL again within 0.9 bit of each rise; bit 32 ends
  the word; no rise for 1.6 bits before then is a short word.
- **Rate**: the host's: one tick is a twentieth of the nominal bit, TICK =
  f_clk / (20 x rate): 25 at 50 MHz for 100 kbit/s, 200 for 12.5 kbit/s.
  The twentieth (twice Holt's sampling) keeps the stamping error (a tick,
  plus a poll lag of 2 to 29 clocks) small enough that the whole of
  Holt's range is always taken: 83.6 to 124.4 kbit/s at 50 MHz (refused
  under 73.9 and over 154.8), 10.3 to 15.9 kbit/s at the 12.5 kbit/s
  setting on a 10 MHz board. The spec's windows, 100 kbit/s +-1 % and 12
  to 14.5 kbit/s, are deep inside. The tick must be 16 clocks or more
  (100 kbit/s needs a 32 MHz clock).
- **Label filter**: 16 words at symbol `ltab` (data memory, loaded with the
  image), a bitmap: label L is taken when bit L & 15 of word L >> 4 is 1.
  The image takes every label. A word with an unwanted label is dropped
  silently.
- **Results** (pop thread 1): a status word, bit 15 set, then, if its bit
  7 is set, the word in the host format (label un-reversed, bit 32 as
  received). Status bits: 0 even parity (the word is reported, flagged),
  1 a bit too early or too late, 2 a short word, 3 both lines high, 4 no
  NULL after a rise, 5 a word too soon after the last (gap under 3 bits;
  the word is dropped); bits 13:8 the bits received before an error. After
  an error the rest of that word is ignored and the next gap awaited. The
  host keeps three OUTQ entries free: a full OUTQ stalls the thread, which
  then loses the next word and finds the gap after it.
- **Size**: 121 words from 0x080, 105 of code and the 16-word table, in
  thread 1's quarter. `--strict`: no deadline pair, no diagnostic.
- **Not done**: Holt's per-sample checks inside a pulse (a pulse is
  checked for its NULL only, not for a minimum width), SDI matching in
  hardware (the host or the label table does it), and word-count or
  rate statistics.

## RTL scenarios and the PHY-GL-SDF candidate

On the RTL (`LOOM_FW_ONLY=test_fw_arinc429`): `test_arinc_tx_high_speed_exact`,
`test_arinc_tx_low_speed`, `test_arinc_rx_high_speed`,
`test_arinc_rx_high_speed_spec_edges` (99 and 101 kbit/s),
`test_arinc_rx_low_speed_range` (12 and 14.5 kbit/s), `test_arinc_rx_errors`
and `test_arinc_tx_and_rx_on_two_threads`. The rest are `model_only` with
the reason in the mark.

**PHY-GL-SDF candidate**: `test_arinc_tx_and_rx_on_two_threads`, three
words at 100 kbit/s on a 50 MHz clock (about 1.2 ms, 60 k clocks): the
transmitter's exact 250-clock pulses through deadline-latched writes and
the receiver's stamping of the same edges, both threads at once.

## MIL-STD-1553B

## mil1553_bc.loom and mil1553_rt.loom: a MIL-STD-1553B bus controller and remote terminal

Written on 2026-11-04, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). MIL-STD-1553B is the
military avionics data bus: one twisted pair, transformer coupled, a bus
controller that commands and up to 31 remote terminals that answer, at
1 Mbit/s in Manchester II bi-phase (a 1 is positive then negative). A word
is 20 bit times: a 3-bit sync that is not Manchester (command and status:
positive 1.5 bits then negative 1.5; data: the inverse), 16 bits MSB first,
odd parity. Figures and paragraphs are from MIL-STD-1553B Notice 4, cited
in `tools/protomodels/mil1553.py` (written from the standard's text as
known; the PDF was not re-read in this session, so they are marked
unchecked there).

The chip drives a 1553 transceiver's logic side: two transmit lines (TXA
high drives the bus positive, TXB negative, both low releases it, both
high is forbidden) and two receive lines (RXA high while the bus is
positive, RXB while negative). Two push-pull pins out, two inputs in.

Nothing in Loom was built for 1553. The programs reuse:

- the bit engine's Manchester coder (ENC = 2, D-026, built for a generic
  IEEE 802.3 Manchester line, `manchester_loopback.loom`), with INV set so
  that its 0-is-high-then-low becomes 1553's 1-is-high-then-low;
- the engine's DIFF output, built for USB's D+/D-: every SHO writes TXA and
  its complement on TXB at the same edge, so the two are never both high;
- `OUT` on a two-pin OUTGRP for the sync: TXA and TXB written at one edge,
  two `OUT` three ticks apart. The engine is not switched off for the sync
  (the question the brief asked): it is simply not used for those three bit
  times, and ENC stays Manchester. Deadline pairs were not needed: a
  latched `SETP ... D` writes one pin, and the sync needs two at once;
- the tick restart (SEMANTICS 4: a TICK_INT write clears ACC), as the UART
  and Manchester receivers use it, to re-time the receiver at the mid-sync
  crossing of every word: 17 bits after a fresh restart, so no drift;
- LD/ST (D-027): a 1553 message is up to 33 words and the FIFOs hold four,
  so messages are staged in buffers in data memory;
- `PAR` for odd parity, the decoder's T flag for a missing mid-bit
  crossing (4.4.1.1).

What firmware does that no hardware does: the syncs and their validation,
the parity, the 17th bit, word timing, the message sequence, the command
decode, the RT's address and broadcast filter, the response timing, the
status word and its message-error and broadcast bits, the BC's no-response
timeout and the intermessage gap.

**One word engine, two threads.** Both files carry the same `txm` (send a
word and the words that follow it in memory) and `rxm` (receive a message:
a free hunt for a command/status sync, then every contiguous data word) at
0x100, word for word; the test checks the two images agree there, so the
two programs load together and threads 0 and 1 execute one copy. Each
thread's half-bit tick, BE_PINS and OUTGRP are its own, so the shared code
drives each thread's pins. Neither side fits a quarter with its own copy of
both directions (a full transmitter and a validating receiver are 94
words), which is why the engine lives in thread 2's quarter and the
buffers in thread 3's: threads 2 and 3 must not be started with these
images.

### The bus controller (thread 0)

- **Host words** (push to thread 0): a command word (RT address 15:11, T/R
  10, subaddress/mode 9:5, word count/mode code 4:0), then, when the RT
  receives (T/R = 0), its data words: the word count (0 = 32), or one for
  a mode code 16..31. The BC pops them all before the message starts.
- **Results** (OUTQ[0]): a result word, then the k words it announces
  (the status word and any data words, in bus order). Result bits 15:8 k;
  bit 0 no response; bit 1 invalid response (a word failed validation, or
  more words than expected; k counts the valid ones before it); bit 2 a
  clean reply with the wrong word count; bit 3 the status word's address is
  not the commanded one.
- **Timing**: command and data words back to back (4.3.3.6.1). The status
  sync must start within 30 ticks (15 us) of the last parity bit's mid-bit
  crossing, so a status mid-sync up to 16.5 us late is taken and the
  no-response time-out is at least 14 us (4.3.3.9). At least 6 ticks of
  `DLY` after each message plus 5 ticks to the next command's mid-sync give
  a gap of at least 5.5 us (4.3.3.7); after an invalid reply the BC first
  waits for 2 us of a quiet RXA, so it never talks over a terminal.

### The remote terminal (thread 1)

- **Host words** (push to thread 1): first the RT address (bits 4:0), then
  at any time a load: n (1..32) and n words for the transmit buffer. The RT
  looks at INQ[1] after 255 ticks (127 us) with no command sync.
- **Results** (OUTQ[1]): for every message to this address or broadcast:
  the command word, a result word (bits 15:8 k, the data words received;
  bit 0 message error: ME set and no status sent; bit 1 broadcast), then a
  valid receive's k data words. The RT waits for room in OUTQ[1].
- **Behaviour**: an invalid command word or another address is ignored
  (4.4.3.3). A receive command takes exactly its word count of contiguous
  data words; a transmit command answers with the status and the loaded
  words; mode commands answer with the status (and take or send the one
  data word of codes 16..31). An invalid data word, a gap, one word too few
  or too many: no status, ME set (4.4.3.6); the next status word carries
  it, then it clears (4.3.3.5.4). Broadcast receive: data taken, no status,
  BCR in the next status word; broadcast transmit ignored (4.3.3.6.7).
- **Timing**: the status word's mid-sync crossing is 16 ticks after the
  last received word's parity mid-bit crossing plus the receiver's
  detection delay: 8.4 us measured, near the middle of the 4 to 12 us
  window (4.3.3.8).

### Receiving a word (`rxm`)

Free hunt: an RXA rise, the tick grid restarted there, RXA still high two
ticks later (a Manchester level lasts at most one bit, a sync 1.5), the
fall (the mid-sync crossing) before four ticks, the grid restarted there,
and RXA low at the centres of the sync's next two half-bits (this rules
out the second half of a data sync followed by data). Then 34 `SHI` in
Manchester mode at the half-bit centres, the 16 bits through the 6.9.1
loop and the parity as a 17th bit; `T` reports any bit without its
mid-bit crossing, `PAR` checks odd parity over the 17 bits. Two ticks after
the parity bit the next word, if any, is in the first half of its data
sync (RXB high, RXA low); RXB low means the message ended. The next
mid-sync crossing restarts the grid again. The half-bit after bit 16
holds `SHI, BNZ, STSR, MOV, SHRI, WAITD`: six slots of six at TICK 24, the
programs' zero slack.

### Measured on the pins

Measured by `tools/protomodels/mil1553.py`'s bus decoder, written from the
standard, never from the firmware:

- every word decoded valid, with the values sent; contiguous words
  exactly 20 bit times apart (4.4.1.2);
- zero crossings: exactly on the half-bit grid at TICK 24 (48 MHz, 0 ns),
  so within 4.5.2.1.1.2's +-25 ns; at TICK 25 (50 MHz) within 3 clocks of
  the grid, successive crossings 24 or 28 clocks apart instead of 25:
  worst 60 ns, **outside the transmitter's +-25 ns**. A receiver
  tolerates +-150 ns (4.5.2.1.2.1), so every word is read correctly either
  way;
- RT response 8.44 us at both rates (window 4 to 12, 4.3.3.8); the BC
  takes responses at 4.0, 12.0 and 14.0 us and reports none at 20 us
  (4.3.3.9); after no response the next command's mid-sync is 24.5 us
  after the last parity mid-bit (at least 14 + 4 us, 4.3.3.7 and 4.3.3.9).

### Tests and RTL scenarios

`tools/tests/test_fw_mil1553.py`, 33 cases on the model. Loading both
programs over the host interface is about 64 k clocks a scenario, so each
test body runs one case on the RTL and a `model_only` twin runs the
others. The seven RTL scenarios (about 629 k clocks): the BC's receive
message with four data words (TICK 25), its transmit message (TICK 24),
its no-response timeout and gap (TICK 25); the RT's receive message
(TICK 25), its transmit reply from the buffer (TICK 24), a parity error
in a data word (TICK 25); and both programs on one bus (TICK 24).

**PHY-GL-SDF candidate**: `test_bc_and_rt_on_one_bus` (TICK 24, about
138 k clocks): both programs, both directions, the shared word engine on
two threads, and the zero-slack half-bit, with the RT's response and the
crossings checked against the standard's windows.

### Weaker than a dedicated terminal

- **The 50 MHz transmitter misses the zero-crossing figure** (above): run
  the chip from a 48 MHz clock for a compliant transmitter. This is the
  slot grid (SEMANTICS 2), not firmware: SHO and OUT land on a thread's
  4-clock slots and 25 is not a multiple of 4; the latched `SETP ... D`
  that gives clock-exact edges writes one pin, and TXA/TXB need two.
- Single bus: no dual-redundant A/B bus switching.
- No superseding command (4.4.3.2: a new command where a data word is
  expected is a message error here), no RT-to-RT transfers, no busy,
  service request, subsystem or terminal flags, no mode code effects.
- The RT polls INQ[1] for buffer loads every 127 us of quiet bus: a
  command whose sync starts in those few slots is missed. Load between
  messages.
- One buffer per direction, not one per subaddress; the host sees every
  received message and must keep OUTQ[1] drained.
- The BC expects a status word after a broadcast receive command, so it
  reports "no response" there (the correct outcome for broadcast).

## BiSS-C and SSI

## biss_master.loom: BiSS-C and SSI absolute encoder master

- **Written** 2026-11-04, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): BiSS-C (iC-Haus's open
  encoder interface) and SSI, the absolute position-encoder interfaces of
  servo drives. Hardware reused: the M2 core, the deadline-latched pin
  write (SEMANTICS 6.10, built for clock-exact UART and WS2812 edges), here
  putting every MA edge on its tick, and the bit engine's `SHI` with its
  CRC unit (built for USB's CRC5/CRC16 and CAN's CRC15), here running
  BiSS's CRC-6 (polynomial 0x43, `CRC_POLY` 0x0C00 left-aligned) over the
  data, error and warning bits as they are sampled. No hardware knows BiSS
  or SSI: the Ack and start-bit search, the line-delay count, CDS, the
  split of a frame of up to 40 bits into the 16-bit shift register, the
  check of the inverted CRC (a good frame leaves the CRC of six 1s,
  0x0800), the Gray decode and the wait for the encoder's timeout are
  firmware.
- **Host command** (push to thread 0): `0x8000 | n | SSI << 8 | GRAY << 9`
  configures (n = 1 to 32 position bits; after reset BiSS-C, 24 bits,
  binary); any word with bit 15 clear reads one frame.
- **Result** (pop thread 0): three words per READ: status, position 15:0,
  position 31:16. Status: bit 0 ERR (nE was 0), 1 WARN (nW was 0), 2 CRC
  error, 3 NOACK (no Ack in 16 samples or no start bit in 16 periods), 4
  BUSY (SLO not high within 255 ticks of the READ), 5 CDS, 11:8 the line
  delay in whole MA periods, 15 SSI.
- **Rate**: one tick is half an MA period, MA = clk / (2 TICK). The program
  is written for TICK 25 (1 MHz at 50 MHz) or slower. The checker proves
  the pairs down to TICK 20, but an edge staged with `SETP ..., D` lands
  on its tick only if the `WAITD` after it commits by that tick's edge: up
  to 3 clocks late plus 2 to commit, so 5 clocks of slack, which TICK 25
  gives the longest pairs exactly. At TICK 20 the model measured half
  periods of 17 and 23 clocks after the 5-slot pairs. (The model bench
  needs the `SETPD` feature for this: without it a `SETP ..., D` is a
  plain write and every edge falls on the 4-clock slot grid.)
- **Frame**: MA idles high; BiSS-C: the master clocks until a sample sees
  the Ack (SLO low) and then the start bit, samples CDS and then the n
  position bits, nE, nW and the six CRC bits through `SHI` in up to three
  chunks (the first `n + 8 - 16k` bits, then 16s: one `STSR` per chunk),
  raises MA once more and stops. A frame of n bits with a one-period Ack
  is n + 13 MA periods. SSI: n + 1 pulses, n samples. Each sample is taken
  3 to 6 clocks after a falling MA edge, half a period after the encoder's
  change on a short line.
- **Line delay**: compensated in whole MA periods, because the Ack and the
  start bit are found by level, and counted (status 11:8; a line a period
  and 6 clocks long reads 1). Not compensated within a period: a delay
  whose fraction puts SLO's change within a few clocks of the fixed sample
  phase reads wrong. A dedicated BiSS master measures the delay and moves
  the sample point; with one tick per half period the program has one
  phase (a finer tick would cost the MA rate). Said in the header.
- **Memory**: 187 words; the post-processing (CRC check, status, position
  assembly, Gray decode) is at 0x180, in thread 3's quarter, so with the
  slave beside it only threads 0 and 1 run.
- **Weaker than a dedicated master**: MA 1 MHz at most (BiSS-C goes to
  10 MHz; SSI's usual top is 1 MHz, so SSI is fully covered); single-cycle
  data only (no CDM control frames, no register access, no multi-slave
  chains); the fixed sample phase above; CRC-6 0x43 only (no BiSS Safety
  CRC-16); MA held high during the timeout (CDM = 0, as read from the
  iC-Haus description; unchecked).

## biss_slave.loom: a BiSS-C and SSI absolute encoder

- **Written** 2026-11-04, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the M2
  core's timed edge waits, `LD`/`ST` (slice B) for its 3-word setting, and
  the bit engine's `SHO` with the CRC unit, which computes the CRC-6 as
  the data, nE and nW go out, so the inverted CRC is ready one bit after
  nW. No hardware knows BiSS or SSI: the Ack, the start bit, CDS, the
  position split into 16-bit loads, the Gray code, the error and warning
  bits, the timeout and the error injection are firmware. The master's MA
  times every bit; the slave keeps no schedule (no `WAITD`).
- **Host command** (push, three words together, between frames): the
  setting (bits 5:0 n, 8 SSI, 9 GRAY, 10 WARN, 11 ERR, 12 BADCRC: the CRC
  sent un-inverted, 14:13 Ack periods minus 1, 15 NOSTART: an Ack that never
  ends), then position 15:0 and 31:16. Nothing comes back.
- **Frame**: every change follows a rising MA edge: Ack on rise 2, start,
  CDS 0, the position MSB first, nE, nW, the CRC inverted; the rise after
  the last bit starts the timeout (SLO low until MA has been quiet for
  TTO = 40 ticks, 20 us at TICK 25). SSI: the MSB on rise 1, the LSB on
  rise n, then tm low the same way. A master that stops inside a frame for
  TTO ticks ends it.
- **Rate**: the slave must be back in its `WAITE` before the next rising
  edge: 10 slots after the edge before the CRC, 8 at a new load, 5 in the
  bit loop, so MA periods of about 56 clocks or more (890 kHz); tested at 64
  and 128 clocks. SLO follows a rising edge by 12 to 16 clocks (the
  synchroniser, the slot grid, two slots), well inside a half period.
- **Memory**: 158 words: thread 0 from 0x000 (30 words into thread 1's
  quarter), or thread 1 from 0x080 to 0x11D beside the master.
- **Weaker than a real encoder**: MA under about 890 kHz; the position
  changes only between frames (the host's three words); no adaptive
  timeout; no control data (CDS is always 0, register access not
  answered).

## Tests: BiSS-C and SSI

Model and RTL: `test_master_biss_read` (TICK 25 and 32; 24, 13 and 32
bits; exact half periods, n + 13 rising edges a frame), `test_master_line_delay`
(a line of a period and 6 clocks: delay 1 counted), `test_master_busy`,
`test_slave_biss` (64 and 128 clocks; 24, 32 and 8 bits; SLO inside its
cell; tTO 1000 clocks from the closing edge, to 24 clocks),
`test_master_reads_slave` (both threads, TICK 32, BiSS 26 bits with and
without ERR and WARN, SSI 25 bits Gray). Model only: `test_master_errors`
(ERR, WARN, CRC, a three-period Ack, no start), `test_master_ssi`,
`test_slave_ssi`, `test_slave_errors` (the same five faults on the slave).

**PHY-GL-SDF candidate**: `test_master_reads_slave[ssi=False]`: two
threads, every MA edge a deadline-latched write timed to the clock, the
CRC unit on both sides, edge waits on the slave, and a pass criterion
(exact 32-clock half periods, the position and the CRC) that a timing
error on the gate netlist would break.

**RTL scenario**: the same, `LOOM_FW_ONLY=test_fw_biss`.

## S.BUS

## S.BUS: sbus_rx.loom, sbus_tx.loom and bridge_sbus_servo.loom

Written on 2026-11-04, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Futaba S.BUS is the serial bus
a radio-control receiver sends to a flight controller: 25-byte frames of
inverted 8E2 at 100000 baud, 16 channels of 11 bits, a flags byte, every
14 ms (7 ms in high-speed mode). It is in no design document, and it has no
public formal standard: every figure is from public decoder and encoder
source (Betaflight, EdgeTX, PX4, ArduPilot), a secondary source; the
docstring of `tools/protomodels/sbus.py` names the file and lines of each,
and marks the two it could not find there (the 14 ms period, the 20 ms
servo frame) as unchecked.

Hardware reused, and what it was built for: the bit engine in manual mode
(`SHI`, `SHO`, `CNT` as the bit counter; SEMANTICS 6.9, built for the
synchronous serial programs) with its `INV` bit (`BE_CFG` bit 7), which
does the line inversion inside the chip; `PAR` (6.1) for the parity bit;
the timed `WAITP` against a run-time `TD` (built so a receiver can time a
silence) for frame sync on the gap; `LD`/`ST` (6.11, built so device
emulators can keep a register file) for the channel tables and the
two-thread hand-off; `OUT` through an `OUTGRP` pin group (6.3, built for
parallel buses) for the servo pulses. What the firmware does that no
hardware does: the 8E2 framing and its checks, the frame sync, the 11-bit
packing and unpacking, the flags, the frame period, the scaling to servo
microseconds, the servo frame and the failsafe hold.

**Inversion.** Loom's pads cannot be inverted, so S.BUS's inverted line is
handled inside: the bit engine inverts what `SHI` samples and what `SHO`
writes, and the `WAITP` and `JP` that find a start bit and test a stop bit
are written for the inverted levels. A board therefore needs no inverter
between the receiver and `IN0`, or between `OUT0` and a flight controller's
S.BUS input.

### sbus_rx.loom: S.BUS receiver into a channel table

Thread 0, `RX = IN0`. The host sets the tick to an eighth of a bit (62 +
128/256 at 100000 baud). Each byte is found and sampled as `uart_rx`'s slow
entry finds and samples one (`WAITP`, `SETD 0`, samples within -P + 12 ..
+12 clocks of mid-bit); `SHI` with `CNT = 9` takes the 8 data bits and the
parity bit, `PAR` checks even parity, `JP` checks both stop bits. Bytes
1 .. 22 are unpacked into a staging table as they arrive (11 bits at a
time, never over 16 bits held), between the parity sample and the second
stop sample, so back-to-back bytes are received at the test rate of 128
clocks a bit.

Frame sync is the gap: after each byte `TD` is set to its end plus 48 bit
times (Betaflight's 5-byte inter-byte timeout) and the next start bit is
waited for with a timeout there. A frame is the bytes between two gaps;
the receiver starts out of sync and takes nothing until it has seen one,
so a start in the middle of a frame cannot misframe. A good frame (25
bytes, parity and stop bits good, 0x0F first, 0x00 last) whose failsafe bit
is clear has its 16 channels copied to `CH` (0x110); a failsafe frame
leaves `CH` alone (the last good channels are held, as Betaflight does).
`FLAGS`, and the counters `GOOD`, `LOST`, `FSAFE`, `BAD`, follow at 0x120.
A status word per frame goes to OUTQ[0] if it has room: a good frame's
flags byte with the count of frame-lost frames (mod 128) in bits 14:8, or
bit 15 with the reasons a frame was rejected (parity, stop bit, first
byte, last byte, short).

The code spills: thread 0's quarter alone would need 141 words, so the
frame decision (the copy, the counters, the status word) is at 0x125, after
the data, in thread 2's quarter, which the program does not start. The
pairs are proved at a tick of 16 clocks (worst slack 36 clocks).
Weaker than a dedicated S.BUS UART: nothing at this rate; the thread uses
under 60 slots of the 1500 it gets per byte. A held-high line (a break)
stops reception until it ends, as in `uart_rx`. S.BUS2's end bytes
(0x04, 0x14, ...) are reported as a bad last byte.

### sbus_tx.loom: S.BUS transmitter from a channel table

Thread 1 (code at 0x080, so it shares an image with `sbus_rx`), `TX =
OUT0`, one tick a bit (500 clocks at 100000 baud: a multiple of 4, so every
edge lands the same clocks after its tick). The host loads the 16 channels
(`CHT`, 0x180, 992 at load: EdgeTX's centre), the flags byte (0x190) and
`PERIOD` (0x191, ticks from frame to frame: 1400 = 14 ms at load, 700 =
7 ms), and may rewrite them at any time. Frames start `PERIOD` ticks apart
exactly: 300 ticks of frame (`SHO; BNZ` under a `WAITD 1` per bit, `CNT =
12` per byte, the patterns loaded with `LDSR` between bytes), then the gap,
in whose first 50 ticks the next frame is built into a 25-word buffer, one
byte every two ticks (the byte, then its 12-bit pattern with `PAR`'s
parity bit), reading each channel once. So every frame holds one value of
each channel; `PERIOD` under 352 is raised to 352. Pairs proved at a tick of
128 clocks (worst slack 12, the build pass). Weaker than a dedicated
peripheral: nothing at this rate; the first frame is 52 ticks after RUN,
and a table rewritten while a frame is being built can give one frame of
old and new channels mixed.

### bridge_sbus_servo.loom: S.BUS to 14 hobby servos

Thread 0 is `sbus_rx`'s receiver, with its data moved to 0x180 (thread 3's
quarter, which no thread runs). Threads 1 and 2 drive servo pulses from its
`CH` table, with no host in the loop: thread 1 channels 1 .. 8 on BIDIR0 ..
7, thread 2 channels 9 .. 14 on OUT0 .. 5. Fourteen is the pin budget: the
writable pads are those two runs, and `IN0` is the S.BUS input. The slot
budget is not the limit (about 30 slots a pulse of the 12500 a 1 ms pulse
gives a thread), nor is the time: each thread pulses its servos one after
another, as a PPM decoder does, eight pulses at most 16.1 ms in the 20 ms
frame (a ninth would fit; there is no ninth pin).

Pulse width: Betaflight's S.BUS scaling, `880 + 5 * raw / 8` us with raw
clamped to its digital range 173 .. 1812, so 988 .. 2012 us and 1500 at the
centre, in whole microseconds (rounded down). The servo threads tick once a
microsecond (TICK_INT 50 at 50 MHz). A pulse starts with one `OUT` (which
also ends the one before), then `WAITD 200`, in which the next width is
computed, and the rest by writing `TD` for a final `WAITD 1`; every edge is
the second slot after its `WAITD`, so widths are exact to the slot grid's
0 .. 3 clocks (+-60 ns at 50 MHz). The frame is `FRAMEW` ticks (0x1F0,
20000 at load). Before the first good S.BUS frame there are no pulses; the
threads look every 1 ms. A failsafe frame does not change `CH`, and a lost
link changes nothing, so the servos hold their last pulses (hold is the
chosen default). Thread 2 is four words: it sets
its pin group and jumps into thread 1's code, so thread 1's deadline
analysis (9 pairs, worst slack 0 at a 16-clock tick: the `WAITD 200` to the
`TD` write and `WAITD 1`) is the proof for both, as they run the same code
at the same tick.
Weaker than a dedicated servo controller: the pulses of one thread are
sequential, not simultaneous (servos do not care; a PWM peripheral would
start them together), and the resolution is 1 us where S.BUS carries
0.625 us steps.

### Tests (tools/tests/test_fw_sbus.py)

Thirteen scenarios; `tools.protomodels.sbus` is the reference model (frame
packer and unpacker, the inverted 8E2 encoder `SbusTx` with bad parity,
a high stop bit and short frames on demand, the decoder `SbusRx`, the
servo pulse meter and `servo_violations`), written from the cited
sources. On the RTL (`test/test_fw.py`, module `test_fw_sbus`):

- `test_sbus_rx_takes_frames_and_counts_frame_lost`: two frames from the
  model after a gap, bytes back to back at 128 clocks a bit; CH, FLAGS,
  the counters and both status words;
- `test_sbus_tx_to_rx_on_two_threads_through_a_wire`: `sbus_tx` on thread
  1 at PERIOD 700, OUT0 wired to IN0, `sbus_rx` on thread 0; the frames on
  the pin decoded by the model, 700 ticks apart, every edge on the bit
  grid; the receiver's words and table;
- `test_bridge_drives_14_servos_from_one_sbus_frame`: one frame with both
  clamps and the centre among its channels; one servo frame on all 14
  pins, every width against `servo_violations`, each group's pulses
  back to back (a rise on the clock of the previous fall).

On the model only (each marked `model_only` with its reason): the six
rejections and the failsafe hold of `sbus_rx`, an out-of-sync start, 100000
baud with a sender 2 % fast and slow at 7 ms, `sbus_tx` at 14 ms and 7 ms
and with a too-short PERIOD, the bridge's failsafe hold over three servo
frames, and the bridge at the real rates (100000 baud, 1 us ticks, 20 ms
servo frames measured to the clock).

**PHY-GL-SDF candidate:** `test_sbus_rx_takes_frames_and_counts_frame_lost`
(about 140 k clocks with the image load; it exercises the inverted
sampling, `SHI`, `PAR`, the gap timeout, `LD`/`ST` and OUTQ).

**Results (2026-11-04).** Model: 13 of 13 pass (227 s). RTL (Icarus,
cocotb): 3 of 3 pass, 13.96 ms of simulated time in all (698 k clocks at
50 MHz): the bridge 6.67 ms, the receiver 2.91 ms, TX to RX 4.38 ms.

**Time taken** (America/New_York, 2026-11-04; first line written /
assembled clean with `--strict` / green on both backends): `sbus_rx`
00:57 / 00:59 / 23:23; `sbus_tx` 00:59 / 01:00 / 23:23; `bridge_sbus_servo`
01:01 / 01:03 / 23:23. The model was green by 01:12; the RTL run waited
from about 01:15 to 23:13 because WSL stopped taking sessions after the
laptop slept, so the "green" times measure the outage, not the work.

## DHT22

## dht22_host.loom: AM2302 (DHT22) humidity and temperature host

- **Written** 2026-11-04, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). The AM2302's single wire is
  not Maxim's 1-Wire (its datasheet says so, section 6(2)): the host sends
  one long low and the sensor then talks alone, a bit being the width of a
  high pulse. Hardware reused: the open-drain BIDIR pin (built for I2C),
  the deadline-latched `SETP ... D` (built for ws2812's clock-exact edges)
  for the start pulse, `WAITP ... T` (built for receivers' frame timeouts)
  on every edge the sensor makes, and the bit engine's `SHI` (built for the
  serial protocols) as a sampler that takes the line a fixed time after each
  rise and counts the bits in `CNT`. What only the firmware does: the start
  pulse and the response handshake, the pulse-width decision, the checksum
  (a byte sum, so the CRC unit is not used), the sign-magnitude to two's
  complement conversion and the error codes.
- **Pin**: OW = BIDIR0, open drain; nothing drives the line high.
- **Host words** (thread 0): push one word per read, bits 7:0 K, the start
  low in steps of 100 us (K below 10 is taken as 10, the datasheet's 1 ms
  minimum; bits 15:8 ignored). Pop three words: the humidity as received
  (tenths of a %RH), the temperature in tenths of a degree, two's complement
  (the sensor sends sign and magnitude: 0x8065 is -10.1 C), and a status
  word: checksum byte received in 7:0, error code in 11:8 (0 none, 1 line
  not high 10 us after the release, 2 no response within 100 us, 3 and 4
  the response low or high not at its level at 40 us or not over by 120 us,
  5 a bit's low over 100 us, 6 a bit's high over 100 us, 7 the end low over
  100 us, 8 checksum mismatch). After an error 1 to 7 the words that had not
  arrived whole are 0.
- **The 2 s between reads is the host's.** The datasheet asks for more than
  2 s between reads (section 6(2), and the 2 s collecting period of section
  7). A deadline is a 16-bit count of 1 us ticks, and waiting 2 s in the
  program would be 8000 `WAITD`s doing nothing, so the program reads once
  per host word and never by itself: the host paces it.
- **Rate**: fixed by the datasheet, the program writes `TICK_INT = 50`
  itself; the host must not.
- **Timing** (datasheet section 6(2), p.4): the start low is exact to the
  clock (measured 1000.0 us for K = 10, 2500.0 for K = 25). The sensor's
  edges are each waited for with a timeout, set well past the datasheet's
  figure: its fall within 100 us of the release (20..40 in the datasheet),
  each 80 us response half sampled at 40 us for its level and over by 120,
  each 50 us bit low over by 100, a 1's 70 us high over by 100, the end
  low over by 100. A bit is the line 49 us after the rise that ends its
  low (48.0 to 49.2 us after it, with the synchroniser and the slot grid):
  49 is midway between a 0's 28 us and a 1's 70 us, so either may be 21 us
  off before a bit is misread. Tested at the corners of the model's windows
  (every width at its short end, at its long end, and a 0's high at 28 with
  a 1's at 68).
- **Weaker than a dedicated driver**: no retries (the host re-sends K), no
  measurement of each width (a bit is only above or below 49 us, so a
  sensor out of spec but on the right side is read without complaint), and
  the reports are blocking `PUSH`es: the host pops each before the next read.

## dht22_sensor.loom: Loom as an AM2302 (DHT22) sensor

- **Written** 2026-11-04, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the
  open-drain BIDIR pin (I2C), `WAITP` on it for the host's fall and release
  and with a timeout to tell a start from a glitch, the deadline-latched
  `SETP ... D` (ws2812) for every edge of the reply, and `WAITB INQ_NE, T`
  against a reached deadline as a non-blocking test for new values. What
  only the firmware does: the start detection, the response, a bit encoded
  as a high width (no hardware in Loom encodes a bit as a pulse width), the
  sign-magnitude conversion and the checksum.
- **Pin**: OW = BIDIR1, open drain. With `dht22_host.loom` on BIDIR0 (thread
  0) the board joins the two pins into one line.
- **Host words** (thread 1): pairs, the humidity in tenths of a %RH (sent as
  given) and the temperature in tenths of a degree, two's complement. The
  sensor stays off the line until the first pair is in; after each reply it
  takes the next pair if one waits (a test, not a wait), so a pair pushed
  while it waits is sent from the read after the next. Nothing to OUTQ.
- **Timing**, from R, the host's release as the sensor sees it: a low is a
  start if it is still there 250 us after its fall (the datasheet says only
  that the host gives at least 1 ms); the response falls at R + 30 (the
  host waits 20..40; measured 29.44 us after the release on the line), then
  80 us low, 80 us high, and each bit 50 us low then 27 us (0, the middle
  of 26..28) or 70 us (1) high, then a 50 us end low. Every edge after the
  first is latched on its deadline, so every width is exact to the clock
  (measured 80.0, 80.0, 50.0, 27.0, 70.0 and 50.0 us).
- **Weaker than an AM2302**: it measures nothing (the host gives the
  values), it does not enforce the 2 s interval, and it answers any low of
  250 us or more.
- **Unchecked**: the end low's length. The datasheet version used (the one
  Adafruit hosts) draws the end low ("Sensor pulls low", p.3 figure) but
  gives no figure; 50 us is taken equal to a bit's low.

## Both: OD_MASK, set first and read back (BUGS 14)

Both programs set their OD_MASK bit as their first instruction, as
`onewire_device.loom` does. But here both do, so under one RUN the two
CSRR, ORI, CSRW sequences overlap and the later write drops the other's
bit: with the read-back removed, `test_without_the_read_back_one_run_loses_a_bit`
shows it at all four phases of the slot grid (the host writes last, the
sensor's bit is lost, its pad is never driven because its PIN_OE bit stays
0, and the host reports no response). So each program reads OD_MASK back
three slots after its write and writes again if its bit is missing (eight
words). Three slots is past the other thread's write in any overlap (that
write is at most two slots after its read, and the read came before this
write), so the later writer's check passes, the earlier's fails once, and
its second write reads the other's bit. `test_together_at_every_start_phase`
runs the pair under one RUN at the four phases and started a few clocks
apart in both orders. A program that keeps the plain three-instruction
sequence still races with these two only if it starts under the same RUN
within its first three slots.

## Memory

117 + 73 = 190 words, each program in its own quarter (0x000..0x074 and
0x080..0x0C8): the two load together and leave threads 2 and 3 their
quarters.

## Tests: DHT22

**DHT22.** `tools/tests/test_fw_dht22.py` with `tools.protomodels.dht22`
(written from the AM2302 datasheet, every figure cited by section and page;
the datasheet gives a range only for a 0's high, so the checker's other
windows are marked unchecked in `WINDOWS`). The line is
`onewire.OneWireBus` (the same open-drain wire with a pull-up, two pads
joined for two threads). `Dht22Sensor` answers a start with every width
settable and a wrong checksum, silence or a stop after n bits on demand,
and records a start low under 1 ms; `Dht22Host` makes the start and checks
and decodes the reply (`check_reply`). The host's start low is measured on
its pad to the clock; the sensor's reply is held to the windows and its
widths to the clock. A read is about 260000 clocks at 50 MHz, so the RTL
runs one host read and one sensor reply at the real rate and the two
programs together on the time-scaled build (`US = 10`), three scenarios;
the error codes, the window corners, the value sweeps and the start-phase
sweep run on the model only, on that build.

## PHY-GL-SDF candidate

`test_host_and_sensor_together` (RTL set, time-scaled build, about 70000
clocks): both programs, one RUN, one read; it exercises the latched start
pulse, every timed wait of the host, the SHI sample and every latched edge
of the sensor, measured on the pads against the windows.

## RTL scenario

`test_host_reads_a_sensor`: the host at the real rate against the model
sensor with the datasheet's example frame (65.2 %RH, 35.1 C, checksum 0xEE),
about 265000 clocks; the start low must measure 1000.0 us on the pad.

## HX711

`hx711_host` and `hx711_device` run together, host on thread 0 (0x000,
91 words) and device on thread 1 (0x080, 118 words and the readings at
0x0FA), each in its own quarter, the bench wiring OUT0 to IN1 and OUT1 to
IN0. Threads 2 and 3 stay free.

## hx711_host.loom: HX711 load-cell ADC host

Written on 2026-11-05, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). The HX711's two-wire interface
(Avia Semiconductor datasheet, "Serial Interface", Table 3, Fig. 2 and the
timing table under it, "Reset and Power-Down" and Fig. 3) looks like half
an SPI port and is not one: there is no chip select and no command, the
device says it has data by pulling DOUT low, the count of clock pulses
after the 24 data bits (25, 26 or 27) chooses the input and gain of the
*next* conversion (A/128, B/32, A/64), and a clock held high for more
than 60 us powers the chip down.

It reuses three things built for other protocols: the deadline-latched pin
write (SEMANTICS 6.10, built for the clock-exact bit edges of the UART,
CAN and DShot transmitters), so every PD_SCK edge lands on the exact clock
of its tick and the high and low times are exactly one tick each; the bit
engine's shift register in manual mode (SHI, 6.9, built for SPI, JTAG and
SWD), whose CNT counts the 24 bits; and the timed `WAITP`, for the ready
timeout. The firmware does the rest: the ready wait, the 24-bit frame
across two registers (SR is 16 bits: `STSR` after bit 16 and after bit
0), the gain pulses, the check that the 25th pulse pulled DOUT high, the
sign extension to 32 bits, power-down and wake, and the reply.

Host interface (INQ[0]): `S` (0..2) reads and selects the next input;
`0x4000 | N` sets the ready timeout in units of 128 ticks; `0x8000`
holds PD_SCK high (power down), `0x8001` lets it go (wake, input back to
A/128). Each read replies with three words: a status (error 0 none, 1
timeout, 2 powered down, 3 DOUT still low after the 25th pulse; bits 9:8
the input the reading was converted with) and the reading as a 32-bit
two's-complement number, high word first.

Timing. One tick is the high time and also the low time; the host sets it
(the M2 convention). The datasheet's T3 is 0.2 to 50 us, so at 50 MHz the
tick may be 10 to 2500 clocks; the deadline schedule is proved from 24
clocks (0.48 us), so the shortest high time is above the datasheet's
minimum, a limit of the slot budget (5 slots in the longest interval: the
last bit of a loop, the branch out, the `STSR`, the staged rise and its
`WAITD`). DOUT is sampled by the `SHI` one slot after the falling edge,
the end of the high time, which leaves the device the whole high time
for T2. The first rise comes three ticks after DOUT is seen low (T1 is 0.1
us). Measured on the pins (`exact_pulses`): every high and every low
exactly one tick, at ticks of 24, 25 and 50 clocks at 50 MHz and of
250 clocks (50 us) at 5 MHz.

Weaker than a dedicated peripheral: high and low are always equal; the
host must keep a power-down high for more than 60 us before it sends the
wake, as the firmware does not time it; settling after a wake or a change
of input (Table 2: 400 ms at 10 samples/s) is the host software's job.

## hx711_device.loom: an HX711 emulation

Written on 2026-11-05, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). A device on the same two
wires, for testing HX711 host firmware: it answers with three readings the
host sets (one per input: A/128, B/32, A/64), serves the one the previous
read's pulse count selected, reports which input each reading was, and
powers down on a long PD_SCK high, in a read or not.

It reuses the bit engine's shift register (SHO, 6.9, built for the
synchronous serial programs) to put each bit on DOUT and count the 24;
LD/ST of slice B (6.11, built for the I2C EEPROM's array) for the reading
table; the timed waits; and a `CSRW TD` that puts a saved deadline back,
so the one deadline register times both the conversion and the 60 us
watchdog of every high. Firmware does the busy/ready line, the 24-bit
frame across two loads of SR, the pulse count and the input it selects,
the conversion time, the power-down detection and the reset after it.

Host interface: readings through INQ[1] (`0x8000 | I << 12 | H`, then `L`)
or written into the image's six words at 0x0FA before RUN; the conversion
time as `0x4000 | N` ticks. Commands are taken at the end of each
conversion. Reports in OUTQ[1], one per reading made ready: bits 1:0 its
input, bits 12:8 the pulse count of the read that chose it, bit 15 a
count outside 25..27 (A/128 taken, the reset input); `0x4000` alone when
it powers down. After start or a wake the count reads 25, the count that
selects A/128 (the code presets it to save words).

Weaker than the chip, and measured: DOUT changes 9 to 16 clocks after
each PD_SCK rise (the pad synchroniser, the slot grid, one `SHO`, the pad
register; 16 for the bit after the shift register is reloaded), where the
datasheet's T2 is at most 0.1 us, 5 clocks at 50 MHz. A host must sample
at least 16 clocks (0.32 us at 50 MHz) after the rise; hosts that sample
at the end of the high time or after the fall, `hx711_host` among them,
are fine. Each bit is six slots, so PD_SCK needs a period of at least 24
clocks (0.48 us; the datasheet allows 0.4 us); the high and the low may
each be as short as T3 and T4 allow (0.2 us, 10 clocks). The conversion
time is a host-set number of ticks from the end of the read to DOUT low,
not the chip's free-running 10 or 80 samples/s, which the RTL budget
cannot hold, and there is no settling. Pulses 26 and 27 are caught
at the bit loop's pace only within GAP = 64 ticks of the fall before
them; a later pulse, or a 28th, is counted by the slower conversion loop,
which needs a PD_SCK period of about 60 clocks. The first version took
pulse 25 and then went straight to that loop, and missed pulse 26 at a
24-clock period (found by the T3-minimum test).

## PHY-GL-SDF candidate

`test_hx711_host_reads_each_gain`: `hx711_host` at TICK 25 against the
reference chip, three reads (26, 27 and 25 pulses), every PD_SCK edge
checked to the clock against the tick and against T3 and T4, and the
readings checked: positive, negative and full scale.

## RTL scenario

`test_hx711_host_and_device_on_two_threads`: both programs on the RTL,
threads 0 and 1 wired together, the host at its fastest proved tick (24
clocks) reading each gain in turn, then a power-down and wake through the
host, the device's reports agreeing with the host's replies.

## Tests: HX711

`tools/tests/test_fw_hx711.py` (L3), against `tools/protomodels/hx711.py`
(the chip and a host written from the datasheet, and `check_pd_sck`, the
T3/T4 windows): 17 bodies on the golden model (21.7 s), 12 of them on the
RTL (636 k clocks, 220 s of Icarus). The four `model_only` ones are the
host's tick sweep at 24 and 50 clocks (the 25-clock case runs on the RTL)
and the two T3-maximum cases, run on a 5 MHz bench clock so that a 50 us
high is 250 clocks.

## Wall-clock record (America/New_York, 2026-11-05)

| Program | First line | Assembled clean | Green on both backends |
|---|---|---|---|
| `hx711_host` | 01:27 | 01:28 | 01:59 |
| `hx711_device` | 01:28 | 01:29 (pulse tail rewritten 01:45) | 01:59 |

## TM1637

## tm1637_controller.loom: TM1637 LED display driver, controller side

- **Written** 2026-11-05, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). The TM1637 (Titan Micro) is
  the LED driver on most four-digit 7-segment modules. Its two-wire bus
  looks like I2C and is not: the datasheet (V2.4, p.3) says so, as it has
  no slave address; bytes go LSB first; every transaction is one command
  byte and its data. So `i2c_master.loom` cannot drive it as it is.
  Hardware reused: two open-drain BIDIR pins (built for I2C), the deadline
  schedule on a 1 us tick (SETD, WAITD) for the clock and the START and
  STOP conditions, and `REV` (built for the bit engine's MSB/LSB
  conversions) to turn the key bits, sampled first-bit-first, into the
  LSB-first byte. What only the firmware does: the conditions, the LSB-first
  shifting, the ACK check, the chip's command sequences (p.4's figures) and
  the error report.
- **Pins**: CLK = BIDIR0, DIO = BIDIR1, open drain (board pull-ups, 10 kOhm
  in the datasheet's drawing). The chip never pulls CLK, so there is no
  clock stretching to honour.
- **Host words** (thread 0), bits 15:12 the operation: `0x10na` writes n
  display bytes (0..6) from register a (C0H + a) in auto-increment mode,
  followed by ceil(n/2) data words, two bytes each, low byte first (S 40 P,
  S C0+a d.. P); `0x2add` writes byte dd to register a in fixed-address mode
  (S 44 P, S C0+a dd P); `0x300c` is display control, c = on (bit 3) and the
  pulse width 0..7 (1/16 .. 14/16) (S 80+c P); `0x4000` reads the key scan
  (S 42, the chip's byte, P). One result word per operation: bits 14:12 the
  operation, bits 7:0 the key byte (0xFF no key) or 0. Bit 15 set means a
  byte was not acknowledged: bits 11:8 its number in the operation (1 = 40H
  of a write) and bits 7:0 the byte; the STOP follows at once and the data
  words still in INQ are dropped. An unknown operation reports 0xF in bits
  11:8.
- **Timing**: a bit is 3 us low and 2 us high, 200 kHz, under p.3's
  "less than 250K" for key reads and p.10's 500 kHz maximum, and over its
  400 ns clock pulse width; DIO changes a few slots after CLK falls (tHOLD
  >= 100 ns) and 3 us before it rises (tSETUP >= 100 ns); it is sampled
  1 us after the rise. START and STOP are held 2 us each side and 2 us
  separate a STOP from the next START (the datasheet gives no figure). The
  schedule is proved for ticks of 22 clocks or more (455 kHz at 50 MHz).
  Measured on the pins at 50 MHz: periods 4960 and 5040 ns (50 clocks a tick
  is not a multiple of the 4-clock slot, so edges dither by 2 clocks), lows
  2960/3040 ns in a byte, highs 2000 ns, every hold, set-up and tWAIT inside
  p.10.
- **Memory**: 172 words, too many for one quarter: the main loop is in
  thread 0's quarter, and from the error path on the subroutines are at
  0x180 (thread 3's quarter), so thread 3 must not be started with this
  image. With `tm1637_device.loom` the two load together.
- **OD_MASK** (BUGS 14): set first and read back three slots later, set
  again if a bit is missing, as `dht22_host.loom` does; the device does the
  same, so the two start under one RUN at any phase.
- **Weaker than a peripheral**: one clock edge per slot of the thread, so
  the rate is set by the tick; CLK waits low while the program waits for
  the host's next data word (the TM1637 is static, so that is harmless).

## tm1637_device.loom: a TM1637 on Loom's pins

- **Written** 2026-11-05, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): the chip's side of the same
  bus. Hardware reused: an open-drain BIDIR pin for DIO (built for I2C);
  `IN` on a two-pin group (built for parallel inputs) to see CLK and DIO
  from one synchroniser edge while waiting for a START, and `JP`/`WAITP` on
  single pins inside a byte, the scheme of `i2c_slave_eeprom.loom`;
  `WAITB INQ_NE, T` after `SETD 0` (built for FIFO flow control) as a
  non-blocking test of INQ, so a key scan takes the host's newest key byte
  without waiting for one; `LD`/`ST` (slice B) for the six display
  registers and the control byte. What only the firmware does: START and
  STOP detection, LSB-first shifting, the ACKs, the command decoding (p.4),
  the address counter in both modes with p.5's "C6H or higher is ignored",
  p.4's rule that a STOP in mid-byte drops that byte only, and the key byte.
- **Pins**: CLK = BIDIR2, only read (its PIN_OE stays 0); DIO = BIDIR3,
  open drain. With the controller the bench joins BIDIR0-BIDIR2 and
  BIDIR1-BIDIR3: two threads never share a pin.
- **Host words** (thread 1): INQ, the key byte to answer with (0xFF, no
  key, at start; p.2's table, read bit 0 first: SG1 with K1 is 0xF7), the
  newest winning at each key scan. OUTQ, four words after every STOP:
  registers C0H/C1H, C2H/C3H, C4H/C5H (the lower address in bits 7:0), then
  the display control byte (80H, off, at start: the datasheet gives no
  power-on value) with the address counter in bits 13:8. A full OUTQ blocks
  the device and it misses the bus: the host pops.
- **Rate**: no tick; every CLK edge is seen within a slot plus the
  synchroniser. CLK fall to the ACK on the pad was at most 440 ns on the
  model at every rate tested (200, 250 and 500 kHz), against the real
  chip's tPLZ <= 300 ns (p.10): slower than the chip, well inside any
  controller's low phase at the datasheet's rates.
- **A finding the tests made**: the device needs about 2.6 us from a STOP
  to the first CLK rise after the next START, for its four-word report; the
  datasheet asks no bus-free time at all. The first version reported in a
  loop and then waited for both lines high, needed 3.2 us of bus-free time
  and lost the next START at 333 kHz and faster against a controller that
  leaves only one half period between STOP and START (the 500 kHz test).
  The report is now unrolled (30 slots) and followed by one look at the
  bus, which takes a START already under way or just past.
- **Weaker than the real chip**: no LED drive and no key matrix (the
  registers go to the host, the key byte comes from it); answers slower
  than tPLZ, as above; test mode (data command B3) is ignored.
- **Memory**: 137 words, 110 in thread 1's quarter and the report at 0x100
  (thread 2's quarter), the registers at 0x179..0x17F. Threads 2 and 3 must
  not be started with the pair loaded.

## Tests: TM1637

`tools/tests/test_fw_tm1637.py` (L3-TM1637), 33 bodies on the model, 10 of
them on the RTL. Expected values from the datasheet through
`tools/protomodels/tm1637.py` (a bus model with a board wire between the
two Loom pad pairs, a chip, a controller with stray STOP/START injection,
and a checker for p.3's rules and p.10's limits). Controller: the three
programs of p.4 (auto and fixed writes, display control, key scan), odd
and empty writes, a missing ACK at the first byte and at a data byte (the
INQ drained), an unknown operation. Device: the same three programs from a
model controller, fixed mode and invalid addresses, a byte cut by a stray
STOP and by a stray START, the newest key byte, controllers at 250 and
500 kHz (model only). Together: one RUN, then twelve starts (four phases,
three orders, model only), and the race without the OD_MASK read-back
(model only: the controller's write drops the device's bit at every phase,
and the controller reports byte 1 not acknowledged).

## PHY-GL-SDF candidate

`test_controller_and_device_together`: both programs under one RUN, the
controller writes four digits, turns the display on and reads the device's
key byte, 114000 clocks on the RTL (2.28 ms simulated, 37 s in Icarus,
host transfers included); every byte crosses the board wire in both
directions and the checker holds every edge to p.3 and p.10.

## RTL scenarios

Not `model_only` (10): the four controller bodies, the device's main body,
fixed mode and invalid addresses, the two stray-condition bodies, the
newest key byte, and the together body.
All ten pass on the RTL (2026-11-05): 13.96 ms simulated, 698000 clocks,
211 s in Icarus.

## Sony SIRC

In the NEC transmitter section, the "Not done" line names Sony SIRC; with
these programs it becomes "other IR protocols (RC-5 and RC-6 are
ir_rc_*.loom, Sony SIRC ir_sirc_*.loom)".

## ir_sirc_tx.loom: Sony SIRC infrared transmitter

Sony SIRC is the remote-control code of Sony's TVs, players and cameras.
Written on 2026-11-05, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): no design document names it.
No public Sony specification exists; the timings are SB-Projects' ("Sony
SIRC protocol") and the Linux kernel's (`ir-sony-decoder.c`), both read on
2026-11-05. SIRC codes each bit in the width of the mark (T or 2T), where
NEC codes the space and RC-5 is bi-phase. As in `ir_nec_tx`, the program
makes the carrier itself from the deadline-latched pin write (`SETP pin, v,
D`, SEMANTICS 6.10, D-016), built for WS2812, on the fractional tick
(`TICK_FRAC`, SEMANTICS 4), built for UART rates; the mark-width code is
only a different count of carrier cycles. The firmware does the carrier,
the mark-width code, the three frame lengths and their field packing, the
repeat count and the 45 ms grid. No hardware does any of these.

- **Host command** (push to thread 0), two words: bits 6:0 the command,
  bits 9:8 the length (0 = 12 bit, 1 = 15, 2 = 20, 3 reserved: the
  command is dropped), bits 15:12 R, so the frame goes out 1 + R times;
  then bits 7:0 the address (5 bits used at 12 and 20 bit, 8 at 15) and
  bits 15:8 the extended byte (20 bit).
- **Results**: none.
- **Rate**: TICK = a third of a carrier period, set by the host
  (f_clk / 120 kHz): 416 + 171/256 at 50 MHz (39,999.9 Hz, +3.1 ppm; a
  high lasts 416 or 417 clocks, a period 1250 or 1251), 16 at a 1.92 MHz
  clock (exactly 40 kHz). The schedule is proved for 16 clocks or more.
- **The envelope**: T = 600 us = 72 ticks = 24 carrier periods. A mark
  of k units is 24k whole carrier cycles (header 96, a 1 48, a 0 24), so
  every mark starts exactly on the T grid. Measured from first rise to
  last fall a mark is 16.7 us (two ticks) shorter than kT, because the
  last cycle's dark two thirds belong to the space. The tests hold every
  mark, space and mark start to one carrier period (25 us) and count the
  cycles of every mark. A space of m units is one `WAITD 72m`, and the
  bookkeeping for the next bit runs inside it.
- **Repeats**: a frame that starts at S is followed by the next at
  S + 75 T (45.0 ms exactly). That is the same frame while repeats are
  left, or else the next command if both its words are queued 12 ticks
  (100 us at 50 MHz) before the slot (`WAITB INQ_NE, T` right after a
  deadline, guarding two `.bounded` POPs). With INQ empty then, the chain
  ends and the next command starts as soon as it is pushed. The longest
  frame (20 bit, all ones) is 64 T to the end of its last mark, so the
  dark time before the next frame is at least 11 T (6.6 ms). The Linux
  decoder needs a trailer of at least 10 T.
- **Size and slack**: 76 words, 10 deadline pairs, worst slack 8 clocks
  (the carrier loop). `burst` is the program's only subroutine, because
  the checker follows a `RET` to every `CALL` of its subroutine
  (`tools/loomasm/README.md`, limitation 3). The first draft had a second
  one for the next bit's setup, and the checker then saw three unbounded
  paths that cannot happen. That setup is now inline.
- **Weaker than a dedicated part**: the thread is busy for the whole
  frame, two slots per carrier edge. The duty is fixed at 1/3, where SB-Projects allows 1/4 or 1/3.
  A key held for longer than 16 frames needs the host to push the command
  again before each 45 ms slot runs out. The RC-5/NEC-style chain makes
  that seamless.

## ir_sirc_rx.loom: Sony SIRC infrared receiver

The receiver works the way `ir_nec_rx` does. It measures every mark and
space with the timed waits (`WAITP ... T` against `SETD` deadlines,
SEMANTICS 6.4), which were built for the PS/2 and I2C timeouts. On every
edge it accepts it restarts its tick grid (a `CSRW TICK_INT` clears ACC,
SEMANTICS 4), the hard synchronisation built for the UART, CAN and
Manchester receivers. The firmware's own work, which no hardware does: the
pulse-width decode, the windows, the glitch filter, and finding the frame
length (12, 15 or 20 bits) from where the frame ends, because nothing on
the wire announces it.

- **Input**: RX = IN0, the output of a demodulating receiver module (a
  TSOP38240 or alike: low while it sees a 40 kHz burst), idle high.
- **Results** (pop thread 0), bits 15:14 give the kind:
  - A frame is two words, in the layout the transmitter takes: 0x4000 |
    length code << 8 | command, then the address (20 bit: the address in
    4:0 and the extended byte in 15:8).
  - An error is one word, 0xC000 | n << 8 | item | fault. n is the number
    of data bits received whole (0..20). Item bit 3 means the header,
    bit 2 a space. Fault 1 is out of window, 2 too long (a timeout), 3 the
    length: the frame ended after n bits with n not 12, 15 or 20, or a
    21st bit began.

  Every frame of a held key is reported. A report is never split. The
  program blocks on a full OUTQ, so the host must pop within about 4 ms.
- **Rate**: TICK = T/16 = 37.5 us, set by the host: 1875 at 50 MHz, 72 at
  1.92 MHz (both exact); it must be 64 clocks or more.
- **Windows** (ticks from the edge that opened the pulse):

  | Pulse | Window | Result |
  |---|---|---|
  | Header mark | 44 .. 84 | ±25 % plus 4 ticks |
  | Header space | 8 .. 24 | |
  | T mark | 8 .. 24 | a 0 |
  | 2T mark | 24 .. 40 | a 1 |
  | Space | 8 .. 24 | another bit follows |
  | Space | 24 .. 64 | an error |
  | Space | 64 (2.4 ms) or more | the frame has ended |

  **The 0/1 threshold** is 1.5 T (900 us), the midpoint. The receiver
  module's error is additive, not proportional: its output pulse is the
  burst length ±5/f0, ±125 us at 40 kHz. The midpoint therefore gives both
  widths the same 300 us of margin, 2.4 times that error. The Linux
  decoder's ±T/2 windows meet at the same point.

  **Frame end at 4 T**: this is longer than any space inside a frame can
  be with the module's error, and far shorter than the 11 T of dark time
  before the next frame. It is the decision that makes the length
  findable. A low pulse on an idle line that is shorter than a header is
  ignored as noise.
- **Glitch filter, measurement**: as in `ir_nec_rx`. An edge counts only
  if the new level holds for 2 ticks (75 us). A pulse is measured to within
  about 30 clocks: 0.6 us at 50 MHz, 16 us at 1.92 MHz.
- **Weaker than a dedicated part**: the receiver does not compare repeats
  or hold the last command; the host has every frame. It reports a frame
  2.4 ms after its last mark, where a decoder that knew the length in
  advance could report at once. That delay is inherent to SIRC, and
  SB-Projects asks a receiver to wait 10 ms.

Both programs fit a quarter of the memory each and run together: the
transmitter on thread 0 (0x000..0x04B), the receiver moved to thread 1
(0x080..0x0EC) by its `.thread` line.

**Tests.** `tools/tests/test_fw_ir_sirc.py` uses `tools.protomodels.ir_sirc`,
which provides:

- an encoder for all three lengths;
- a decoder with the Linux decoder's 300 us margin;
- a timing checker with a tolerance of one carrier period;
- error injection: short header, bad width, truncated frame, glitches;
- `ir_nec`'s carrier analyser, receiver-module model and demodulated
  source, set to 40 kHz.

On the RTL (the default set, all on a board clocked at 1.92 MHz, the
same waveform in 26 times fewer clocks than at 50 MHz):

- one frame of each length from the transmitter, judged on the pin;
- the transmitter's header and four bits;
- a nominal 12-bit frame into the receiver;
- a 20-bit frame and its repeat from thread 0 through the receiver-module
  model to thread 1.

589,700 clocks in all (157 s of Icarus, run alongside the tools suite). On the model only, with the reason in each mark:

- repeats on the 45 ms grid;
- the chain rules;
- the 50 MHz carrier and a 50 MHz receive;
- every window at both edges for all three lengths;
- ten faults and a too-short header;
- glitches;
- the two programs together at the receiver module's datasheet limits.

**PHY-GL-SDF candidate**: `test_sirc_tx_header_and_four_bits` (8.4 ms on
the pin, 44,900 clocks with the program load at 1.92 MHz). Every carrier edge is a latched write
that must land on its exact tick, so it is the scenario where gate delays
would show first. It runs in the default RTL set.

**RTL scenario to watch**: `test_sirc_together_frame_and_repeat`,
both programs on two threads with the receiver-module model between the
pins.

**Wall-clock**: first line to green on both backends 16 minutes (`ir_sirc_tx`, 01:21 to 01:37) and 11 minutes (`ir_sirc_rx`, 01:26 to 01:37) on 2026-11-05 (`docs/FLEXIBILITY.md`).

## KNX TP1

## knx_device.loom: a KNX TP1 bus device

Written on 2026-11-05, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): KNX, the building-automation
twisted-pair bus, is in no design document. Its bits are not UART levels:
a 0 is a 35 us active pulse at the start of a 104 us bit, a 1 is no pulse,
and 0 dominates, which gives KNX its bitwise collision-avoiding
arbitration and its one-character acknowledge.

The program works at the logic level of a TP1 transceiver (the onsemi
NCN5120 in its analog mode, or the equivalent part of a TP-UART): TX asks
for an active pulse, RX shows the bus. It sends the GroupValue_Write
telegrams the host gives it, receives every telegram on the bus, checks
each character's even parity and the telegram's check byte (the NOT of the
XOR of the bytes), filters on its individual address or its one group, and
answers ACK (0xCC) or NAK (0x0C) 15 bit times after the telegram. Every
telegram it sees is reported to OUTQ, with the answer it got to its own.

**Hardware used, and what it was built for.** Only the M2 core: `OUT` and
`IN` through the per-thread `OUTGRP` and `INGRP` (built for parallel pin
groups), the timed waits and `NOW`, the FIFOs, `PAR` (built for UART
parity) and `LD`/`ST` (slice B, built for the EEPROM and USB). The bit
engine is not used: its sampling grid cannot read back each bit while it
drives the next, which arbitration needs.

**What the firmware does that no hardware does.** The pulse coding, the
character framing, reading back every bit it sends and stopping at the
first one it loses, the check byte, the address filter and the
acknowledge. The core idea is one loop for sending and receiving: every
bit, the device pulses if it sends a 0, and always samples the bus 7 ticks
in. A 1 that reads 0 while it is sending is a lost arbitration: it stops
sending in that same bit and goes on receiving the winner's telegram, as
a KNX device does, so it can still acknowledge it if it is addressed. It
retries its own after 50 bit times of idle bus, until it wins.

**One program, two devices.** Each thread that runs it reads `TID` and sets
its own `OUTGRP`/`INGRP`, so thread t drives OUT<t> and reads IN<t>; thread
1's reset vector is a jump to the shared code, and each thread keeps its
data in its own 64-word block. The test with two threads and a model device
on one bus has both threads start a telegram in the same slot round: thread
1 (source 1.1.11) loses to thread 0 (1.1.10) at bit 0 of the source
address's low byte, acknowledges thread 0's telegram together with the
model device, and sends its own after the idle time, which thread 0 and the
device acknowledge. Because `OUT` and `IN` take their pin from a CSR, the
fixed-pin instructions (`WAITE`, `JP`, `SETP ... D`) are not used: the start
pulse is found by looking every 2 ticks, and a pulse edge is not latched on
its tick but lands on the 4th slot after it (both edges alike, so the
width is exact to the slot grid's 0 to 3 clocks: 35.8 us at 9600 bit/s).

**Where it is weaker than a dedicated part.** It samples once a bit at a
fixed point and does not time the pulse, so it neither rejects a short
glitch nor tolerates rate error symmetrically: a sender up to 2 % slow or
0.5 % fast is read (model tests), which a crystal-timed device meets
easily. It does not repeat a telegram answered NAK or BUSY or not at all
(it reports the answer, and the host may send it again with the repeat
flag cleared, control 0x9C); it never sends BUSY; it sends only the 6-bit
GroupValue_Write (it receives any standard telegram up to 23 bytes); and
its report is pushed with waiting PUSHes inside the idle time after the
answer, so a host that leaves OUTQ full stalls it (5 ms for 6 words at
9600 bit/s).

**Host words** (INQ[t]): once, the individual address and the accepted
group address; then per send, word A the destination group and word B
{control byte, APCI/data byte}. **Report** (OUTQ[t]) for every telegram:
a status word (bits 4:0 the byte count; PARITY 5, CHECK 6, OWN 7, LOST 8,
ADDRESSED 9, FRAMING 11; bits 13:12 the answer to an own telegram, 0 none,
1 ACK, 2 NAK, 3 BUSY), then the bytes two to a word.

**Timing** (ticks of a 32nd of a bit): pulse 11 ticks (35.8 us), sample 7
ticks (22.8 us), characters 13 bit times start to start, end of a
telegram after 4 bit times without a start pulse, the answer 15 bit times
after the last stop bit on the tick, a send 52 bit times after the last
activity it saw. Measured on the pins and the bus (model; RTL at the test
rate, see below): every chip pulse 35 to 36 us at 9600 bit/s and exactly
176 clocks at the test rate (35.8 us scaled), every character of its own
telegrams 13.000 bit times after the last, its ACK 15.06 bit times after
the end of the telegram it answers (the receiver's grid starts at the look
that saw the start pulse, up to 2 ticks late, plus the 4-slot edge lag).

**Sources.** The KNX standard (Volume 3 Part 3 Chapter 2, Physical Layer
TP1) is not public; the model (`tools/protomodels/knx.py`) names the public
secondary sources (onsemi NCN5120 datasheet, Siemens TP-UART 2 technical
data, the KNX Association's "KNX Basics") and marks as unchecked the page
and figure numbers and the tolerances it could not confirm (the 33 to 37 us
pulse window, +-1 bit time on the answer, +-1/16 bit on the character
spacing). The readings taken are listed in the program header.

**Rate.** The host sets TICK_INT and TICK_FRAC of each thread before RUN, a
32nd of a bit: TICK 162 + 195/256 at 50 MHz. The deadline pairs are proved
for ticks of 16 clocks or more; the RTL tests run TICK 16.

**PHY-GL-SDF candidate:** `test_nak_on_a_bad_check_byte` (one telegram in,
a NAK out on its tick 15 bit times later: 3.14 ms simulated, 157 k clocks
with the image load; it runs on the RTL).

**RTL scenarios** (TICK 16, a 512-clock bit; 15.35 ms simulated, 768 k
clocks): `test_arbitration_lost` (a model device starts in the same clock
as the chip and wins at bit 1 of the source's low byte; the chip stops,
receives and ACKs the device's telegram on time and sends its own after the
idle time, and is ACKed), `test_arbitration_won` (the reverse: the chip's
telegram goes through, the device's ACK is read, and the device's retry is
received and ACKed) and `test_nak_on_a_bad_check_byte`. Every other body
runs on the model only, with its reason: receive and ACK, and send and be
ACKed, which the two arbitration scenarios cover on the RTL; parity, another
group, the NAK, BUSY and no-answer cases, the transceiver delay and the
off-rate senders, which share those paths; two threads (about 370 bit
times); and 9600 bit/s (about a million clocks a telegram).

**Tests** (`tools/tests/test_fw_knx.py`, L3-KNX): receive and ACK, NAK on a
bad check byte, NAK on bad parity, another group reported and not answered,
send decoded by the model and ACKed, arbitration won and lost against a
model device that starts in the same clock, two threads and a model device
arbitrating and acknowledging each other, NAK, BUSY and no answer to an own
telegram, a 10 us transceiver delay, a sender 0.5 % fast and 2 % slow, the
standard rate, and the build.

## IO-Link COM2

## Memory note (for the paragraph under the table)

`iolink_master` and `iolink_device` load and run together, the master on
thread 0 and the device on thread 2: the master's code fills 0x000..0x0D3,
the device keeps its data block and page in the rest of thread 1's quarter
(0x0E0..0x0FF) and its code at 0x100..0x1F3, and the master's buffer is the
last 11 words (0x1F5..0x1FF). Threads 1 and 3 must not be started with
them; `test_fw_iolink.py` asserts the two images do not overlap. Neither
fits one quarter: the 8E1 character, the checksum compression and the
M-sequence layout are about 90 words in each, before the protocol logic.

## Section: IO-Link (iolink_master, iolink_device)

IO-Link (IEC 61131-9; the IO-Link Interface and System Specification
v1.1.3, which both programs and `tools/protomodels/iolink.py` cite by
section and table) is the point-to-point link between a factory
automation master port and one sensor or actuator over the three-wire C/Q
line. It is in no Loom design document. Both programs were written on
2026-11-05, after the hardware was complete (D-032), as protocols Loom was
not designed for (D-035), and both work at the logic level behind an
IO-Link PHY (MAX14827A, TIOL111 and the like): TX to the PHY's transmit
input, TXEN to its driver enable, RX from its receiver, UART levels, the
PHY doing the 24 V drive and the inversion. The PHY's delay is a parameter
of the bench (`IoLinkLine(phy_delay=...)`): 0, 3 clocks and 1 us each way
are tested.

What IO-Link adds to a UART, and who does it here:

| Part | Specification | Done by |
|---|---|---|
| 8E1 character, LSB first, even parity | 5.3.3.1, Figure 21 | firmware: the master shifts with `SETP`, the device with the bit engine's manual mode (6.9, built as the generic shift register), both compute and check the parity with `PAR` |
| wake-up request: the line driven opposite for TWU 75 to 85 us | 5.3.3.3, Table 10 | master firmware (49 ticks: 79.0 us measured at COM2); the device measures the 0 against a host-set window |
| TDMT 27 to 37 bit times before the first message, TREN 500 us | Table 42, Table 10 | master firmware: 512 ticks, 33.2 bit times (864 us) measured |
| M-sequence layout: MC, CKT, PD out, OD; OD, PD in, CKS | A.1, A.2, Figures A.5, A.9 to A.14 | firmware, LD/ST of slice B (6.11, built for the EEPROM and USB) holding the octets |
| checksum: XOR with the seed 0x52, compressed 8 to 6 bits | A.1.6, equation (A.1) | firmware: 22 words, the even and odd bits split with one mask, their parities by `PAR`, the pair XORs gathered by two shift-and-mask steps |
| tA 1 to 10, t1 0 to 1, t2 0 to 3 bit times | A.3.3 to A.3.5 | firmware deadlines; the master's response window is 11 bit times (10 and one for the PHYs), the next device octet within 4.5 bit times of the previous stop bit's middle |
| the cycle time, Tinitcyc 100 bit times in STARTUP | A.3.7, Table A.7 | master firmware: a CYC M-sequence starts one cycle after the previous start, on the tick (2.29978 ms measured for 2.3 ms at COM2, the 1.6 us tick's quantisation) |
| Direct Parameter page 1 | B.1.1, Table B.1 | device data memory, set by the host in the image |

Where it is weaker than a dedicated IO-Link master or device chip:

- Only COM2 is a rate either program is meant for (the tick is the host's,
  so COM1 works by the same arithmetic; COM3, 13.6 clocks a tick, is
  inside the deadline proofs' 10 but untested). The startup search over COM3,
  COM2 and COM1 is the host's: it sets the tick and repeats the wake-up.
- The device has no wake-up input: it takes a 0 of the right length on RX
  as the request before it is woken, and once woken never falls back to
  SIO or looks for a new request. A PHY's wake-up
  output pin would make this one more `WAITP`.
- No ISDU, Events or SIO mode; the device answers ISDU and diagnosis
  reads with 0, as A.1.2 says for what a device does not implement.
- The device's octets are sampled at their middle plus the latency of its
  start-bit detection, which is longest for the octet after CKT (the
  M-sequence type is worked out between the two): 47 clocks measured when
  the master sends with t1 = 0. That is 0.04 of a bit at COM2, but 0.29 at
  the 312.5 kbit/s test rate, where those samples fall at 0.79 of the bit,
  at the edge of Table 9's window (s = 0.22). The test rate's wire is
  clean; at COM2 the samples are well inside the window.
- Its tA is 5.5 bit times, fixed by the code it must run between the end
  of the message and the reply at the fastest proved tick (two windows of
  40 ticks, `TW1` and `TW2`): inside 1 to 10, but a dedicated device
  answers in one or two.

### iolink_master

Thread 0. The host sets the rate (16 ticks a bit) and sends commands:
a wake-up (W ticks), the cycle time, and M-sequences with MC, the type,
the PD lengths and a CYC bit. Each M-sequence result is a status word
(tA as measured in ticks, octets received, checksum, no-response, parity
and framing errors) and the reply's octets. Measured at COM2 with a 1 us
PHY delay each way: the wake-up 78.96 us, TDMT 33.19 bit times, every bit
edge within 3.5 clocks of its grid, t1 within 0.002 bit times of 0, and
the cycle 2.29978 ms for 2.3 ms. A command that reaches INQ after its
cycle was due starts late and the grid restarts from it, so the host
queues the next command a cycle ahead (INQ holds four words).

### iolink_device

Thread 2. The host gives n_in and n_out, the wake-up window, and then PD
in words, one used per TYPE_2 reply (the last repeats when none is
queued); the page is 16 words of the image. It reports the wake-up, each
message's MC and errors, and the PD out and OD the master sent. Measured
at COM2: tA 5.55 bit times, t2 within 0.002 bit times of 0, bit edges
within 3.4 clocks of the grid. Messages with a parity, framing or
checksum error, cut short, or of type 1 or 3 get no reply and are
reported.

### Tests (`tools/tests/test_fw_iolink.py`, L3-IOLINK)

Eleven bodies on the golden model; four on the RTL, at the 312.5 kbit/s
test rate (TICK 10), where TWU, TDMT, Tinitcyc and the device's wake-up
window are the same number of bit times as at COM2:

| RTL scenario | What it shows | Simulated |
|---|---|---|
| `test_iolink_master_wakes_and_reads_the_page_fast` | wake-up against TWU, TDMT, the A2 00 startup read of MinCycleTime, VendorID at Tinitcyc, tA as reported | 2.23 ms (112 k clocks) |
| `test_iolink_device_wakes_and_serves_the_page_fast` | the device woken, page 1 reads, a MasterCycleTime write read back, page 2 read as 0, every reply's tA and t2 on the line | 3.17 ms (158 k clocks) |
| `test_iolink_device_type_2_5_process_data_fast` | PD out to OUTQ, PD in from INQ, the last repeated | 2.46 ms (123 k clocks) |
| `test_iolink_master_and_device_together_fast` | both programs in one image, threads 0 and 2, a 3-clock PHY delay: startup, then TYPE_2_5 cycles of 80 bit times | 3.99 ms (200 k clocks) |

Model only: the cyclic TYPE_2_1 timing test, PD out and write forms, the
master's error reports (bad CKS, silence, tA of 12, a parity error, t2 of
5 and of 3), the device's rejections (bad checksum, parity, cut short,
type 1, wake-ups too short and too long), two-octet PD both ways, and the
master at COM2 with PHY delays of 0 and 1 us.

**PHY-GL-SDF candidate:** `test_iolink_master_wakes_and_reads_the_page_fast`,
the shortest RTL scenario (112 k clocks): it drives the wake-up pulse,
TXEN and every character of the master's messages, and samples the reply.

## Apple Desktop Bus: adb_host.loom and adb_device.loom

### adb_host.loom: Apple Desktop Bus host

- **Written** 2026-11-05, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): the Apple Desktop Bus, the
  keyboard and mouse bus of the Macintosh and Apple IIgs, in no design
  document. One open-drain wire; a bit is a 100 us cell whose low part
  gives the value (0: 65 us low, 35 high; 1: 35 low, 65 high); a command
  is an 800 us attention, a 65 us sync, the command byte and a stop bit;
  the addressed device answers after the stop-to-start time Tlt; any other
  device may stretch the stop bit to 300 us to ask for service (SRQ).
  Hardware reused: the open-drain pins (OD_MASK, built for I2C); the
  deadline-latched pin write (SETP ... D, built for WS2812's clock-exact
  edges), so every edge the host makes is exact to the clock; the timed
  waits (built for receive timeouts), so "no reply" is a timeout; the tick
  restart on a `TICK_INT` write (built for UART receivers locking to a
  start bit), so each received cell is sampled exactly 50 us after its
  fall; and the bit engine's `SHI` with `CNT` (built for the serial
  protocols) as a one-bit sampler and word counter. No hardware codes a bit
  as the ratio of a cell: the attention, sync, cell coding, stop bit, SRQ
  test, Tlt, the reply's length (found from where it stops: 8 N + 2 cells
  with the start and stop bits) and its framing check are firmware.
- **What it does**: Talk, Listen, Flush, SendReset and the global reset,
  given by the host; captures a Talk reply of 2 to 8 bytes or reports no
  reply; reports an SRQ.
- **Host words** (thread 0). INQ, one word per transaction: bit 15 = 1 is
  the global reset (3 ms low); otherwise bits 7:0 are the command byte
  (AAAA 11 RR Talk, AAAA 10 RR Listen, AAAA 0001 Flush, xxxx 0000
  SendReset; the reserved codes are sent like a Flush), and for a Listen
  bits 9:8 are W - 1 and W data words follow (2 W bytes, MSB first; taken
  before the attention, so a Listen never waits for the host on the wire).
  OUTQ, per transaction: a status word (bits 15:8 the command byte, 7:4 N
  the reply's bytes, bit 2 reset sent, bit 1 error, bit 0 SRQ) and then
  (N + 1) / 2 data words in wire order, an odd last byte in the high half.
- **Timing**: attention 800 us, sync 65, cells 65/35 and 35/65, stop bit
  65 us low, all exact to the clock (latched); the SRQ test 10 us after the
  stop bit's release; Listen data Tlt = 200 us after the bus goes high; a
  reply's start bit within 300 us; each received cell sampled 50 us after
  its fall (AN591's own threshold), its low ending by about 90 us, the next
  fall within 90 us of the rise (else the reply has ended); reset 3 ms.
  An SRQ is reported and the transaction goes on (TMK's reading;
  `QUESTIONS.md` item 4): the device answers Tlt after the SRQ ends.
- **Rate**: the program sets its tick, 5 us (`TICK_INT = 5 x US`, US = 50
  at 50 MHz). Every ADB time is a multiple of 5 us and the attention is
  160 ticks, inside one `WAITD`. The checker proves the schedule at US =
  10 too: the tests' time-scaled build.
- **Memory**: 184 words, over a quarter: 114 at 0x000 and 70 from 0x180
  (the end of a reply, the report, the reset and the send subroutine), so
  thread 3 must not be started. The data words of a reply live in a chain
  of four registers, the shift written out where it is used (a subroutine
  shared by the timed and untimed code would join their paths for the
  deadline checker). Loads beside `adb_device` (0x080..0x15E).
- **Weaker than a dedicated host**: the fixed 50 us sample reads cells
  whose 0-low is over 50 us and 1-low under, about 77 to 125 us cells at
  the TMK ratios, not all of the devices' +-30 % (70 to 130 us; a 70 us
  cell's 0 reads as a 1); a ratio decoder (NOW at each edge, a compare) is
  feasible and not done. Listen sends an even number of bytes (the
  registers a host writes, 2 and 3, are two bytes). No autopolling: the
  SPI host decides what to poll after an SRQ.

### adb_device.loom: an Apple Desktop Bus device

- **Written** 2026-11-05, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). A keyboard- or mouse-like
  ADB device: a default address and handler from the host, register 0
  reports from the host queue, register 3 with a random address field,
  the address rules, SRQ and collision detection. Hardware reused: the
  open-drain pin (OD_MASK, built for I2C); `WAITP` with timeouts (built
  for receive timeouts), so a command cut short sends it back to idle; the
  tick restart (built for UART receivers) and `SHI` (the bit engine) to
  sample each cell 50 us after its fall; the deadline-latched pin write
  (built for WS2812), so every edge of a reply and the end of an SRQ land
  on the clock of their deadlines; `WAITB INQ_NE` / `OUTQ_NF` with a
  reached deadline as tests, so the host queues are never waited on while
  the bus runs. No hardware does any of ADB's device side: the attention
  and reset told apart by the length of a low, the command decode, the
  decision in the stop bit's 65 us low whether to stretch it, Tlt, the
  65/35 coding, the collision test 50 us into each 1 it sends, and the
  register 3 rules are firmware.
- **What it does**: SendReset (low nibble 0000) and a low over 1040 us
  reset it (register 3 to its default, SRQ enabled, nothing held, no
  collision). For its own address: Talk register 0 sends the word it holds
  (silent if none: HW01, "the bus times out"), Talk register 3 sends SRQ
  enable, a random address field and the handler, Talk 1 and 2 are
  silent; Listen register 3 with 0xFE moves it unless it saw a collision
  since its last whole Talk register 3, with 0x00 sets the address and the
  SRQ enable bit, other values are ignored (one handler); Listen 0 to 2
  hands the first two bytes to OUTQ (a keyboard's LEDs are register 2);
  Flush drops the word held. For another address, holding a word with SRQ
  enabled, it holds the stop bit low until 300 us after its fall.
- **Host words** (thread 1). INQ: register 3 after a reset (bits 11:8 the
  default address, 7:0 the handler), then the seed, then one register-0
  report per word (two bytes, MSB first). The device holds one report at
  a time and takes the next at a command's stop bit. OUTQ: Listen data,
  dropped if OUTQ is full.
- **Timing**: an attention is a low of 560 to 1040 us (TMK), a reset
  longer; a cell's bit is the line 50 us after its fall; the reply's start
  bit Tlt = 200 us after the bus goes high as the device saw it, the tick
  restarted on that rise (201.2 to 201.5 us measured at 10 MHz, the 12 to
  15 clocks of seeing the rise and restarting), then 100 us cells at 65/35 and
  35/65 and a 65 us stop bit, exact (latched); an SRQ ends 300 us after
  the stop bit's fall as seen (300.2 to 301.4 us measured at 10 MHz).
- **Collisions**: on each 1 it sends the device lets go at 35 us and
  tests the line at 50; low means another device is sending a 0, and it
  stops at once, marks the collision and goes idle (AN591, HW01). The
  random field is a hash of the host-given seed accumulated with `NOW` at
  each Talk register 3: Loom has no random source, so two Loom devices with
  one seed started on the same clock would send identical bits and never
  see their collision; the seeds must differ.
- **Rate**: as `adb_host`, a 5 us tick set by the program.
- **Memory**: 223 words from 0x080, through thread 1's quarter and 95
  words of thread 2's, so thread 2 must not be started. With `adb_host`
  the two programs leave no room for a second Loom device; the tests'
  second device is the reference model.
- **Weaker than a dedicated device**: the fixed 50 us sample (as the
  host); register 0 is two bytes (a host word); one handler.

### Tests (for the Tests section)

`tools/tests/test_fw_adb.py`, L3-ADB, 41 bodies on the model; four run on
the RTL as well (about 783000 clocks in all):

- `test_host_talks_to_a_device` (real rate, 50 MHz): the Loom host's Talk
  register 0 to a model mouse; every command width exact (800, 65, 65/35,
  35/65) and inside the host's +-3 %; the reply in one word.
- `test_device_answers_a_host` (US = 10): a model host's Talk register 0
  and 3 to the Loom device; Tlt 200..202 us, every reply cell exactly 100
  us with a 35 or 65 us low, the stop bit 65 us; no reply with nothing
  held. **The PHY-GL-SDF candidate** (about 160000 clocks): it exercises
  the latched edges, the tick restart and the timed waits on one pin.
- `test_device_asks_for_service` (US = 10): the SRQ, 300 to 302 us from
  the stop bit's fall, then the poll that clears it.
- `test_host_and_device_together_with_srq` (US = 10): both programs under
  one RUN, pads joined by the bench, with a model keyboard on the same line
  asking for service; every command and reply inside its windows.

Model only (the reasons are in the marks): replies of 2 to 8 bytes, Listen
of 1 and 2 words, HW01's address resolution with two model mice at one
address, SRQ / Flush / SendReset / the 3 ms reset, a bad reply (a 95 us low,
a missing stop bit), cells across the device tolerance, the register 3
rules on the device, Listen register 2 to OUTQ, Flush, silence for
registers 1 and 2 and the reserved codes, bad commands ignored (a 300 us
low, a 500 us attention, a 95 us low, no stop bit), the Loom device
colliding with a model device, the two programs at every start phase in
both orders (BUGS 14), and the reference models alone.

## IrDA SIR: irda_sir_tx.loom, irda_sir_rx.loom and bridge_uart_irda.loom

### IrDA SIR: irda_sir_tx.loom, irda_sir_rx.loom, bridge_uart_irda.loom

IrDA SIR (serial infrared, IrPHY 1.4) is the infrared link of PDAs,
laptops, printers, meters and dive computers: an ordinary UART character
at 2.4 to 115.2 kbit/s in which each 0 bit is sent as a short light pulse
(3/16 of the bit, or the 115.2 kbit/s width 1.63 us at every rate) and each
1 as no light. The receiver has no level to read between pulses: a 1 is
the absence of a pulse in its cell. Loom has no IrDA mode; the encoder and
decoder halves of an ENDEC are firmware.

Sources: IrPHY 1.4 itself (`IrPHY_1p4.pdf`, irda.org) could not be fetched
on 2026-11-05 (HTTP 522). Every figure is from Vishay application note
82513, "IrDA Physical Layer", rev. 1.5 (12 Aug 2021), which reproduces
IrPHY 1.4's tables: table 2 (rates within +-0.87 %; pulses 1.41 us minimum,
3/16 of a bit nominal, 3/16 plus max(2.5 % of a bit, 0.6 us) maximum) and
table 3 (rise and fall 600 ns, edge jitter +-6.5 % of the nominal pulse, at
115.2 kbit/s and below). The polarity and the low-power pulse are from
Cirrus Logic's EP93xx user's guide (DS785UM1) section 15.2.2. Where a pulse
sits in its cell is not in either: unchecked (QUESTIONS.md).

### irda_sir_tx.loom: IrDA SIR transmitter

- **Written** 2026-11-05, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the M2 core
  only (pins, the tick generator and `TD`, the FIFOs), built for the UART
  programs. No hardware knows IrDA: the pulse shaping, the low-power
  option and the character framing are firmware.
- **What it does**: host bytes out as SIR on TX = OUT0, high while the LED
  is on (a transceiver's TXD, Vishay TFDU4101 and its kin).
- **Host command** (push to thread 0): bit 15 = 0, a byte in 7:0; bit 15 =
  1, a configuration word applied before the next byte: N in 3:0 (16 * N
  ticks a bit, 0 reads as 1) and F in bit 4 (1: every pulse 3 ticks; 0:
  3 * N ticks, 3/16 of the bit). Reset: N = 1, F = 0. Nothing comes back.
- **Rate**: either a tick of 1/16 of the bit with N = 1 (any rate; TICK 27
  + 33/256 at 115.2 kbit/s, 325 + 133/256 at 9.6 kbit/s, at 50 MHz), or the
  115.2 kbit/s tick with N = 115200 / rate (1, 2, 3, 6, 12) and F = 1 for
  1.63 us pulses at every rate, the low-power mode the EP93xx UART has.
  2.4 kbit/s needs the first way (N = 48 does not fit the field).
- **Timing**: each pulse starts 7 * N ticks into its cell (centred for
  3/16 pulses). Every edge is the instruction after the `WAITD` that times
  it, so it is 0 to 3 clocks after its tick; the cells never drift. Queued
  bytes go out back to back (a non-blocking `WAITB INQ_NE, T` after the
  stop cell); after an idle `POP`, `SETD 1` makes the start cell whole.
- **Memory**: 64 words of thread 0's quarter; no data memory.
- **Measured** on the model (the RTL scenarios check the same against the
  same limits): at 115.2 kbit/s every pulse 80 or 84 clocks (1.60 to
  1.68 us; table 2: 1.41 to 2.23, nominal 1.63) and every pulse start
  within -2.4 .. +3.8 clocks of its place counted from the frame's start
  pulse (table 3's jitter: +-5.3 clocks); at 9.6 kbit/s 976 or 980 clocks
  (19.52 to 19.60 us; nominal 19.53, maximum 22.13); 1.63 us option at 57.6
  and 9.6 kbit/s: 80 or 84 clocks. `violations` finds nothing in any run.
- **Weaker than a dedicated ENDEC**: edges sit on the 4-clock slot grid
  (80 ns at 50 MHz, 5 % of a 1.63 us pulse, inside table 3's 6.5 %); the
  1.63 us option is exact only on the 115.2 kbit/s tick grid; rise, fall
  and optical power are the transceiver's.
- **PHY-GL-SDF candidate**: `test_tx_3_16_pulses_at_115200` (three bytes,
  about 17 k clocks): every pulse width and position on the pin against
  IrPHY's table, at the rate where the widths are tightest.

### irda_sir_rx.loom: IrDA SIR receiver

- **Written** 2026-11-05, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the edge
  wait with a deadline timeout (`WAITE ... T`) and a run-time `TD`
  (`CSRW TD`), built for the timeouts of the I2C, PS/2 and NEC programs,
  and the FIFOs. No hardware knows IrDA: the pulse-to-bit decoding, the
  windows and the framing check are firmware.
- **What it does**: RX = IN0 (a transceiver's RXD, low for each pulse) into
  bytes on OUTQ[0]: bits 7:0 the byte, bit 8 framing error (a pulse in the
  stop cell; the byte is still given), bit 9 overrun (earlier frames were
  dropped while OUTQ was full). Nothing is read from INQ.
- **How**: the falling edge of the start pulse is the reference (`NOW` read
  one slot after the `WAITE`); a pulse already over by then (under about 2
  slots) is a glitch. Each later bit has a one-bit window centred one bit
  after the last pulse; `WAITE RX, FALL, T` against the window's end says 0
  or 1. A 0 re-anchors the next window on its own pulse, so a rate error
  adds up only over runs of 1s. The windows are contiguous, so the sender
  may put its pulses anywhere in the cell, as long as it is consistent.
- **Rate**: 16 ticks a bit, host-set (TICK 27 + 33/256 at 115.2 kbit/s,
  325 + 133/256 at 9.6 kbit/s). No deadline pairs, timeouts only. Margin: a
  frame of 0xFF puts its stop window 9 bits from the start pulse, so a
  sender within about +-5 % is read (tested at +-4 %), against table 2's
  +-0.87 %. Back-to-back frames: the start-pulse wait is back 7 slots
  after the stop window, inside the half bit a back-to-back frame leaves.
- **Memory**: 38 words of thread 0's quarter (tested on thread 1 too).
- **Measured**: every byte at 115.2 kbit/s with the sender at +-0.87 % and
  pulses of 1.41 and 2.23 us (table 2's limits) at the start of the cell
  and ending at its end, on the model and the RTL; +-4 % on the model; at
  9.6 kbit/s 1.41, 19.53 and 22.13 us pulses (model); a stray pulse in a
  stop cell gives bit 8, a missing pulse and a pulse 0.6 bit late give the
  byte the spec's decoder gives, a 3-clock glitch on the idle line is
  ignored, and after six unread frames (OUTQ holds four) the next one
  carries the overrun bit.
- **Weaker than a dedicated ENDEC**: a pulse under one slot (4 clocks) can
  be missed (SEMANTICS 6.4), far below IrPHY's 1.41 us (70 clocks); the
  reference lags the edge by up to a tick and a slot, the same for every
  pulse, so it shifts the windows, not their width.
- **PHY-GL-SDF candidate**: `test_rx_at_the_115200_limits` with the sender
  0.87 % fast and 1.41 us pulses at the start of the cell (four bytes,
  about 22 k clocks): the shortest pulse the spec allows on the input pad.

### bridge_uart_irda.loom: UART to IrDA SIR bridge

- **Written** 2026-11-05, as above (D-032, D-035). Hardware reused: the M2
  core and `LD`/`ST` to data memory (SEMANTICS 6.11, built so device
  emulators can keep a register file), here the hand-off between two
  threads. Thread 0 is `uart_rx`'s receiver (its slow entry), thread 1 is
  `irda_sir_tx` with its INQ replaced by the ring.
- **What it does**: an IrDA dongle with no host in the data path. Plain
  8N1 in on RX = IN0 (thread 0), SIR out on TX = OUT0 (thread 1), the same
  bit rate both sides. The host loads the image, sets both ticks (thread
  0: 1/8 of the bit, TICK 54 + 64/256 at 115200 baud; thread 1 as
  `irda_sir_tx`), may push one configuration word (`irda_sir_tx`'s format)
  to INQ[1] before RUN, and starts threads 0 and 1.
- **The ring**: 16 words at 0x001 (15 bytes usable), HEAD at 0x011 written
  by thread 0 only, TAIL at 0x012 by thread 1 only, each published after
  the data word it covers. It stays near empty at equal rates; a UART
  sender 0.87 % fast fills it after about 1,700 unbroken characters.
- **Errors** (OUTQ[0]): a byte with a low stop bit (bit 8) or one that found
  the ring full (bit 10) is not sent; its word is pushed if OUTQ has room.
- **Memory**: 59 words at 0x000 and 70 at 0x080; threads 2 and 3 are free
  (an SIR-to-UART direction would fit there: `irda_sir_rx` and
  `uart_tx_fifo` with a second ring; not written, see PROGRESS.md).
- **Measured**: eight bytes back to back at 115200 baud go out as SIR with
  every pulse in IrPHY's tables (model and RTL); a framing error is
  reported and the bytes around it sent (model and RTL); with the SIR side
  at half rate the first 17 bytes all go out and every byte not sent is
  reported, in order (model).
- **PHY-GL-SDF candidate**: none beyond `irda_sir_tx`'s; the bridge's SIR
  side is the same code.

### L3 scenarios (tools/tests/test_fw_irda.py)

On the RTL (13, about 2.5 minutes of Icarus): `test_tx_3_16_pulses_at_115200`,
`test_tx_fixed_1_63_us_pulses_at_57600`, `test_tx_back_to_back_and_after_idle`,
`test_rx_at_the_115200_limits` (4), `test_rx_framing_error_missing_and_misplaced_pulses`,
`test_rx_overrun`, `test_tx_looped_to_rx_on_two_threads` (2: 115.2 kbit/s
3/16, 57.6 kbit/s 1.63 us), `test_bridge_uart_to_sir_at_115200`,
`test_bridge_framing_error_is_reported_not_sent`. Model only (9.6 kbit/s
and long streams): `test_tx_3_16_pulses_at_9600` (2),
`test_tx_fixed_1_63_us_pulses_at_9600`, `test_rx_beyond_the_rate_tolerance`
(4), `test_rx_at_9600` (3), `test_bridge_ring_full_at_half_rate`. Build
checks: the three programs' `--strict` reports.

## TI HDQ: hdq_host.loom and hdq_gauge.loom

### hdq_host.loom: an HDQ host for bq27000-style battery gauges

- **Written** 2026-11-05, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the
  open-drain BIDIR pin (built for I2C), the deadline-latched `SETP ... D`
  (built for clock-exact edges, WS2812), `SHI` (built for the clocked
  serial protocols) to sample the gauge's bits, and `CSRW TD` to put each
  timeout on the gauge's own fall. What only the firmware does: the bit
  cells, whose low time is the bit, the break, the turnaround and the
  timeouts, and the decision between a gauge 1 and 0.
- **Not 1-Wire.** No reset or presence pulse: a break (a low of at least
  190 us) resets the gauge's HDQ engine. Every bit is a fixed cell that
  starts with a fall, LSB first; the command byte is a 7-bit address with
  W/R as bit 7 (1 write), the eighth bit on the wire; after a read command
  the gauge drives the line with its own cells.
- **Source**: TI SLUS556D (bq27000/bq27200 datasheet, rev. March 2006),
  page 4 "Standard HDQ serial communication timing (bq27000 only)",
  Figure 1, and "Communicating with the bq27000 (HDQ interface)", pages
  24-25. t_B >= 190 us, t_BR >= 40, t_CYCH >= 190, t_HW1 0.5..50, t_HW0
  86..145, t_RSPS 190..320, t_CYCD 190..250, t_DW1 32..50, t_DW0 80..145.
- **Pin**: HDQ = BIDIR0, open drain. With `hdq_gauge.loom` on BIDIR1
  (thread 1) the board joins the two pins into one line.
- **Host words** (push to thread 0): `1aaaaaaa dddddddd` WRITE (the 16 bits
  sent: command byte with W/R = 1, then the data byte; no result);
  `0aaaaaaa 00000000` READ register `a`; `0x0001` (bits 7:0 = 1, bit 15
  clear) BREAK; anything else is ignored. One break is sent at start.
- **Results** (one per READ): `0x00dd` the byte; `0x8001` NO ANSWER (no
  fall within the response window), `0x8002` SHORT BYTE (a later bit's fall
  missing within t_CYCD), `0x8003` STUCK LOW (a gauge low past t_DW0).
  After a timeout the host sends a break by itself, as the datasheet asks.
- **Timing**, every host edge latched and so exact to the clock: 1 low 25
  us, 0 low 115 us, cell 205 us, break 250 us and the next fall 90 us
  after it (t_BR >= 40). The gauge's bits are sampled 65 us after each
  fall is seen (64.0 to 65.3 us after the fall itself): between t_DW1's 50
  and t_DW0's 80. Timeouts: the first data fall by the R/W fall + 205 +
  320 + 15 us, each rise by the fall + 160, each next fall by the fall +
  265; after the eighth bit the host waits to the fall + 250 (the end of
  the slowest gauge cell) before its next cell.
- **t_RSPS reading.** The datasheet does not say from which end of the R/W
  cell t_RSPS runs (QUESTIONS item 1). The host's window covers both
  readings: a gauge answering 320 us after the end of the host's 205 us
  cell is read (tested).
- **Weaker than a dedicated host** (TI's own HDQ peripherals, or a UART
  wired for HDQ as TI's application notes suggest): one fixed set of times,
  no per-gauge tuning; no CRC or retry on a bad byte (HDQ has none, a
  checked read needs the host's own repetition); a READ blocks the thread
  for about 3.6 ms.

### hdq_gauge.loom: a bq27000-style HDQ gauge with a register file

- **Written** 2026-11-05, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the
  open-drain BIDIR pin (I2C), `SETP ... D` (WS2812) for the gauge's own
  cells, `SHI` for the host's bits, `CSRW TD` for the break test, and
  `LD`/`ST` (slice B, built for the I2C EEPROM) for the register file.
  What only the firmware does: telling a 1, a 0 and a break apart by the
  length of a low, the command byte, the turnaround and the gauge's cells.
- **Pin**: HDQ = BIDIR1, open drain.
- **Register file**: 16 bytes for addresses 0x00..0x0F at 0x0F0..0x0FF (one
  per word, bits 7:0), initialised by the image (0x11 times the address)
  and rewritable by the host through the debug space while the thread is
  halted. A write elsewhere is ignored, a read elsewhere answers 0x00
  (QUESTIONS item 4). Not a bq27000's register map.
- **Host words** (read thread 1): after every write, `{command byte, data
  byte}` if OUTQ has room (tested: a full OUTQ drops the report, never the
  write, and the gauge stays in step).
- **Timing** from L, the moment it sees a host fall (2 to 9 clocks after
  it): each host bit sampled at L + 68 (between t_HW1's 50 and t_HW0's
  86); a low still there at L + 168 is a break (between t_HW0's 145 and
  t_B's 190, QUESTIONS item 3), after which the next fall starts a command
  byte; the reply's first fall at L7 + 266 (t_RSPS 190..320 from the R/W
  fall), 1 low 41 us, 0 low 112 us, cells 210 us, every edge latched. The
  line may stay high indefinitely between host bits, so the gauge has no
  inter-bit timeout.
- **Break at any time**: every host low is measured, in a command byte or
  a data byte; and before each of its own falls the gauge looks at the
  line, so a break laid over its reply stops it (tested: a break starting
  in the high part of the third cell; no gauge fall after it, the next
  read answered in full). A break that starts while the gauge holds a 0
  low is found at its next bit.
- **Weaker than a bq27000**: no fuel gauging, no EEPROM, no 16-bit
  register pairs read coherently (the datasheet's high-low-high procedure
  is the host's business and works on any byte), only 16 registers; the
  write report is dropped if the host does not pop OUTQ.

### Tests

`tools/tests/test_fw_hdq.py` with `tools.protomodels.hdq`, written from
SLUS556D: `HdqGauge` (a register file, every host low and cell held to the
table, its own times settable for error injection: silent, stopping after
n bits, a stuck low, late), `HdqHost` (a queue of breaks, writes and reads,
every time settable, `break_after` to cut a byte with a break; every gauge
cell held to the table), `check_host_pulls` and `check_gauge_pulls` for the
chip's own pads, on the `OneWireBus` line. 35 scenarios on the model; on
the RTL five, about 773000 clocks:

- `test_hdq_host_reads_a_gauge_at_the_datasheet_rate` (50 MHz)
- `test_hdq_gauge_answers_a_host_at_the_datasheet_rate` (50 MHz)
- `test_hdq_host_times_out_and_breaks` (10-clock build)
- `test_hdq_gauge_resynchronises_after_a_break_in_mid_byte` (10-clock build)
- `test_hdq_host_and_gauge_together` (10-clock build, both programs)

The write and read-back against a model gauge, the window edges, the reply faults, the ignored words, the file edges, a
full OUTQ, the break over a reply and the twelve start phases (BUGS 14)
are `model_only`. The 10-clock build is the source with `US = 10`: every
interval the same number of ticks, one fifth as many clocks.

**PHY-GL-SDF candidate**: `test_hdq_host_and_gauge_together`: both
programs, one line, a write and its read-back, every edge measured,
about 122000 clocks.

**RTL scenario** for the L3 list: `test_hdq_host_and_gauge_together`
(hdq_host on thread 0 and hdq_gauge on thread 1, BIDIR0 and BIDIR1 joined).

## N64 / GameCube controller serial: joybus_host.loom and joybus_device.loom

### Joybus: joybus_host.loom and joybus_device.loom

Two programs written on 2026-11-05, after the hardware was complete
(D-032), for a protocol Loom was not designed for (D-035): the single-wire
serial bus between a Nintendo 64 or GameCube console and its controllers
("joybus"). No design document mentions it. The console makers publish no
specification, so every figure comes from public secondary sources (the
N64brew wiki "Joybus Protocol" page, raphnet's gc_n64_usb-v3,
JonnyHaystack's joybus-pio and the int03.co.uk GameCube notes), cited in
`tools/protomodels/joybus.py` with what two sources agree on and what only
one gives. The programs are a timing device on an open-drain line: the
bytes are whatever the host puts in.

The bus is fast and tight: a 4 us cell at 250 kbit/s, a 0 is 3 us low then
1 us high, a 1 is 1 us low then 3 us high, MSB first, a stop bit after each
direction, and the device turns the line round within microseconds.
Nothing in Loom was built for it: there is no pulse-width encoder or
decoder.

- Every edge the programs make is a **deadline-latched pin write**
  (`SETP pin, v, D`, SEMANTICS 6.10, built for WS2812) on a 0.2 us tick, so
  the 1 us and 3 us lows and the 4 us cells are exact to the clock; the
  test measures every one on the pad.
- Every bit received is decided by **its low time**: the wait that sees the
  fall is followed at once by `SETD 0`, which anchors the bit, and the bit
  engine's **SHI** (SEMANTICS 6.9, built for the serial protocols) samples
  the line 9 ticks later, about 2 us after the fall, half way between a
  1's low and a 0's. CNT counts the bits of a word.
- Every edge awaited has a **timeout** (`WAITP ..., T`, SEMANTICS 6.4,
  built for frame timeouts), so a silent, stuck or short partner never
  hangs a thread.
- **LD/ST** (SEMANTICS 6.11, built for device emulation) hold the host's
  reply buffer, so a reply is captured whole before the first `PUSH` and a
  host slow to pop cannot stall the thread mid-reply, and the device's
  reply table.
- **OD_MASK** (built for I2C) makes the pin open drain. The bench joins
  BIDIR0 and BIDIR1 into one wire with its pull-up when both programs run,
  since two Loom threads never share a pin; both programs set their bit
  with the BUGS 14 read-back.
- What the firmware does that no hardware does: the three-to-one bit
  shapes, both stop bits, the turnaround, the bit decision by low time, the
  glitch test, the command dispatch, the reply framing and the
  resynchronisation after a bad frame.
- **The finding on speed.** The 4 us cells fit at 50 MHz, but not by much.
  The tightest place is a 0's 1 us high, which is 12 slots of one thread.
  The word bookkeeping goes between a bit's sample and its rise so that it
  never lands there. The deadline checker proves every pair at the 0.2 us
  tick. The worst slack is 2 clocks in the host's glitch test (`SETD 0`,
  `LDI`, `WAITD 2`) and 30 clocks in the device. The receive margin was
  measured on the model, sweeping the reply lows and the phase of the
  reply against the tick and slot grids over ten clock phases. Every low up
  to 1.84 us reads as a 1 and every low from 2.08 us as a 0, so a 1 us low
  may grow by 0.84 us and a 3 us low shrink by 0.92 us. Lows under 0.48 us
  are always flagged as glitches and lows from 0.66 us never are. The weak point is
  sampling. A fall is seen through the two-flop synchroniser on the
  thread's 4-clock slot grid, 2 to 6 clocks late, and the sample is on the
  0.2 us tick, so the decision point wanders over about 0.15 us. A
  dedicated receiver would time each low with a counter.

### joybus_host.loom: a console-side joybus host

- **Host command** (push to thread 0): word 1 has the command byte in bits
  15:8, the reply length R in bytes in bits 7:4 (0 to 15; 0 means nothing
  is awaited) and the command length L in bits 1:0 (1 to 3; 0 is taken as
  1). When L >= 2, word 2 holds bytes 2 and 3. Examples: N64 info `0x0030`,
  N64 poll `0x0141`, GameCube poll `0x4083` then `0x0300`.
- **Results**: ceil(R / 2) words of reply, two bytes a word, first byte
  high. A word not received is 0. Then a status word: bits 7:0 hold the
  bytes received whole and bits 11:8 the error code. The codes are
  1 line low before sending or not released after the stop bit,
  2 no reply within 64 us (N64brew: "within about 62.5 us"), 3 a low shorter
  than about 0.5 us (a glitch), 4 a low too long, 5 no next fall within
  4 us (a short reply), 6 no device stop bit or one held too long.
- **The command**: each bit is two latched edges and a branch on the bit
  (`SHLI` into C). A 24-bit shift register {r5, r4} feeds the next byte in
  the 3 us part of each cell. The console stop bit is 1 us low.
- **The reply**: the turnaround waits up to 64 us for the first fall, in
  two `SETD`s because a deadline is 8 bits of 0.2 us ticks. Each bit then
  gets the glitch test at fall + 2 ticks (`IN`) and the sample at fall + 9
  ticks (`SHI`), then waits for the rise and the next fall. Each 16-bit
  word (8 bits for an odd last byte) is stored with `ST` between the
  sample and the rise, and the report is pushed after the device stop bit.
- **Memory**: 158 words of code is more than a quarter, so the part from
  the turnaround on spills into thread 2's quarter, as `lin_slave` and
  `onewire_master` spill. Thread 2 must not be started.
- **Weaker than hardware**: longer commands, such
  as the N64 controller pak write (35 bytes out), need L > 3, which the
  host word does not carry. Up to 15 bytes come back.

### joybus_device.loom: a joybus controller

- **Host command** (push to thread 1): pairs of words (index 0..7, then
  value) set an 8-word table. TAB[0] holds info bytes 1 and 2 (reset
  0x0500, an N64 controller; 0x0900 is a GameCube one), TAB[1] bits 15:8
  the info status byte, TAB[2..3] the N64 poll's 4 bytes, TAB[2..5] the
  GameCube poll's 8. INQ is read only while the line is quiet.
- **Results**: none.
- **Commands answered**: 0x00 and 0xFF (3 bytes), 0x01 (4), and 0x40 with
  its two argument bytes (8, the arguments read and ignored). Anything else
  gets no answer, as official devices do (N64brew), and the program waits
  for 8 us of quiet line. 0x41 (origin) is not answered: no source fetched
  gives its reply length (QUESTIONS.md).
- **Framing**: a frame starts only with a fall after at least 5 us of high
  line, so a fall in the middle of someone else's frame never starts one.
  After a 50 us listen timeout the program looks at INQ and goes back to
  listening without retesting the quiet line, so a frame cannot be lost
  in that test.
- **Turnaround**: the reply's first fall lands 10 ticks after the slot that
  saw the console stop bit's rise, measured at 2.0 to 2.5 us after the rise.
  No source gives a figure for a controller's delay, so it is marked
  unchecked. The reply then goes out as the host's command does,
  every edge latched, with a 1 us device stop bit (joybus-pio).
- **Memory**: 126 words of code in thread 1's quarter and the table at
  0x1F8, the end of thread 3's quarter. Thread 3 must not be started. With
  the host the pair loads together and fills all four quarters.

### Tests (tools/tests/test_fw_joybus.py)

The host runs against the model device (N64 info, N64 poll, GameCube poll;
no device; error injection: silent, late, no stop bit, a held stop bit, a
glitch, a truncated reply; a stuck line; R = 0; lows at the edges of the
decision). The model console runs against the device (N64 info and poll,
GameCube poll and info, unknown commands, a console glitch, a missing
console stop bit, a table change between frames). Then the two programs
together, under one RUN and at every start phase in both orders, and the
model alone. Every low the chip makes is measured on its pad. Lows are
exactly 1 or 3 us, cells exactly 4 us and stop bits exactly 1 us, all to
the clock. The model's windows hold them (+-0.25 us, the model's own,
since no source gives a tolerance). The error, sweep and phase cases are
`model_only`.

- **PHY-GL-SDF candidate**: `test_host_and_device_together`. Both programs
  run under one RUN, N64 info and then the N64 poll, with every edge of
  both directions exact to the clock and the turnaround 2.0 to 2.5 us.
  About 109 k clocks with the program load (2.18 ms simulated, 65 s of
  Icarus).
- **RTL scenarios**: nine (the together pair, each side against its model
  at 50 MHz, the host timeout): 12.97 ms simulated, about 648 k clocks, 345 s
  of Icarus, all pass.

## HDMI-CEC: cec_initiator.loom and cec_follower.loom

### HDMI-CEC (cec_initiator.loom, cec_follower.loom)

Written on 2026-11-05, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): CEC is in no design document.
CEC is the control bus of HDMI: one open-drain wire shared by every device,
very slow (a 2.4 ms bit), where a bit is a fall followed by a low whose
length is the bit (0.6 ms a 1, 1.5 ms a 0), frames start with a 3.7 ms
start bit, every 8-bit block carries an end-of-message bit and an ACK bit
that the follower drives inside the initiator's bit, and initiators
arbitrate bit by bit on the wire.

Hardware used, and what it was built for: an open-drain BIDIR pin
(OD_MASK, built for I2C); the timed waits and NOW; `WAITP ... T`, the
conditional wait with a deadline timeout (built for I2C clock stretching),
which the follower uses to bound every edge it waits for; the tick restart
on a TICK_INT write (built so a UART receiver can synchronise to its start
bit), which the follower does at every fall so all its windows are timed
from the fall; the FIFOs; `LD` and `ST` (built for device emulation, the
24C02), which hold a message of up to 16 blocks. No hardware knows CEC:
the bit coding, the start bit, the blocks with EOM and ACK, the signal free
time, the arbitration, the retransmission, the address filter, the ACK
timing and the error checks are all firmware, about 270 words.

Where it is weaker than a dedicated CEC controller (an STM32's HDMI-CEC
peripheral, say): the initiator reads its own bits once, at the 1.05 ms
sample point, and does not watch the line between samples for a glitch;
the follower measures each bit with three timed waits (high by 1.8 ms, no
fall before 2.05 ms, a fall by 2.85 ms) and so does not see a glitch
between them; both time on a 50 us tick, so the follower's windows are the
specification's widened by one tick; and the follower reports a frame
after it has ended, so a host that leaves OUTQ full makes it miss the
next frame. Messages are limited to the specification's 16 blocks.

#### cec_initiator.loom

Host words (INQ[0]): once, the initiator's logical address (bits 3:0);
then per message one word with the destination in 11:8 and the number of
data blocks n in 3:0 (0 is a polling message), then ceil(n / 2) words of
data, two bytes a word, the first in 15:8. One report per message (OUTQ[0]):
1:0 = 1 ACKED, 2 NACKED (after 5 retransmissions), 3 LOST (arbitration
lost; nothing more driven, nothing retried); 7:4 the block the last attempt
ended in; 10:8 the retransmissions made.

Before every new message the line must be idle for 7 bit periods (the
specification's figure for the present initiator's next frame, also used
for the first message, since the figures are minimums), and for 3 before
a retransmission; the count restarts whenever the line goes low. Every
edge is on the tick, so each low and each period is exact to the slot
grid. Every 1 it sends is read back at 1.05 ms: a 0 there is a lost
arbitration (or, in the ACK bit, the follower's ACK; for a broadcast the
sense is inverted).

#### cec_follower.loom

Host word (INQ[1]): once, the follower's logical address (0 to 14). It
reports (OUTQ[1]) every frame sent to it or broadcast, and every frame
that broke before its header was complete: a status word (4:0 the blocks
received; 5 BCAST; 6 DIRECT; 7 SHORT, a bit period under 2.05 ms; 8 LONG,
a bit still low at 1.8 ms; 9 NOEOM, the frame stopped without an EOM; 10
OVERFLOW, more than 16 blocks), then the bytes, two a word, header first.
A frame to another device is followed to its end and not reported. For a
frame sent to it, it pulls the ACK bit low two slots after the bit's fall
and lets go 1.5 ms after it.

#### Tests (tools/tests/test_fw_cec.py, L3-CEC)

`tools.protomodels.cec` is the reference model, written from the CEC line
protocol (HDMI 1.3a Supplement 1, not read; the bit timings checked on
2026-11-06 against the Linux kernel's cec-pin.c, the rest unchecked):
a decoder of the line, `check_frame` against the
specification's windows, the signal free time between frames, a model
device that is initiator (free time, arbitration, ACK check,
retransmission, error injection: a short period, a long low, no EOM, a
start in the same clock as the chip) and follower (ACK, NACK, broadcast
rejection), and the wired-AND bus joining the chip's two pins.

On the model and the RTL (test tick 32 clocks, every bus time scaled):
the initiator to a model TV; NACK and 5 retransmissions of a polling
message, each 3 bit periods after the last; arbitration lost to a model
initiator starting in the same clock; a model player's <Active Source> to
the follower, every ACK held low to 1.5 ms; the two programs together.
On the model only: broadcast (ACK, and NACK by a rejecting follower);
the 16-block maximum; the follower's address filter and broadcast; SHORT,
LONG and NOEOM injection; and the real rate (TICK_INT 2500 at 50 MHz, a
polling message, 233 s on the model). RTL: 5 scenarios, 768 k clocks.

Measured on the line (test rate, in scaled microseconds): start low 3700,
start period 4500, a 1's low 600, a 0's low 1500, every bit period 2400,
the follower's ACK low 1533 (it starts 24 clocks after the fall and ends
1531 us after it: inside 1300..1700), retransmission free time 3.04 bit
periods. Every frame of every scenario passes `check_frame`.

PHY-GL-SDF candidate: `test_initiator_to_model_follower` (one two-block
frame, 2.48 ms of RTL simulated time, about 124 k clocks).

Memory: the two programs together use 0x000-0x071, 0x080-0x118 and
0x1E0-0x1FF of the 512-word memory; threads 2 and 3 must not run.

## HD44780 LCD: hd44780_4bit.loom and bridge_uart_lcd.loom

### hd44780_4bit.loom: HD44780 character LCD, 4-bit bus

- **Written** 2026-11-05, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): the Hitachi HD44780U
  (LCD-II) bus, the controller of most 16x2 character modules. It is not
  serial and is in no design document: RS, R/W and an E strobe frame a
  4-bit nibble, with set-up and hold windows around E, a power-on
  sequence with millisecond waits, and a busy-flag read that turns the
  data pins around. Hardware reused: the OUT and IN pin groups (`OUTGRP`,
  `INGRP`), built to change or read several pins in one slot, as a 4-bit
  parallel port; `OEP` on the four BIDIR pins for the bus turnaround
  (`swd_master` does it on one pin); the deadline schedule for E; `DLY`,
  built for timeouts, for the datasheet's long waits. No hardware knows
  the bus: the E strobe and its windows, the nibble order, Figure 24's
  initialization, the busy-flag poll, the timed path's execution times and
  the DDRAM addressing are firmware.
- **Source**: HD44780U datasheet ADE-207-272(Z), '99.9, Rev. 0.0, printed
  pages: bus timing p.49 (VCC 2.7 to 4.5 V, the column used: Loom's I/O
  is 3.3 V) and p.52 (4.5 to 5.5 V), Figures 25 and 26 (p.58); "Initializing
  by Instruction", 4-bit, Figure 24 (p.46); Table 6, instructions and
  execution times (p.24-25); Figure 9, 4-bit transfer (p.22); Figure 10,
  t_ADD (p.25); Figure 4, 2-line DDRAM (p.11).
- **Pins**: D4..D7 = BIDIR0..3 (consecutive: one OUT group, one IN
  group), RS = OUT0, R/W = OUT1, E = OUT2: seven pins, which the budget
  allows, so R/W is wired and the busy flag is read. A board that ties R/W
  low uses the timed path (the initialize operation's bit 0). Use a 3.3 V
  module (or the timed path): a 5 V module drives 5 V into Loom's pins
  during a read.
- **Host words** (thread 0): `0x00nm` initialize (m bit 0 timed path, bit 1
  the supply is already up: skip the 41 ms; n = N, F of the function set,
  `0x0008` for a 2-line display); `0x1 0ii` instruction; `0x2 0dd` data
  byte; `0x3` print: bits 11:7 n characters, bits 6:0 the DDRAM address
  (row r, column c is 0x40 r + c), then ceil(n / 2) words, two characters
  each, low byte first; `0x4000` read BF and the address counter. One
  result word per operation: the operation in 15:12, the address counter
  for a read; bit 15 an error, 11:8 = 0x1 the busy flag never cleared (5
  ms; the operation's later bytes are skipped, its words still taken),
  0xF not an operation or not now (anything before the first initialize,
  a read on the timed path).
- **Timing**, every figure measured on the pins by the model's checker:
  one 1 us tick per E phase. E high one tick (0.96 to 1.28 us measured;
  PW_EH >= 450 ns), rise to rise two ticks or more (1.92 us at 25 MHz;
  t_cycE >= 1000 ns), RS, R/W and the data set more than a tick before E
  rises (2.0 us; t_AS >= 60, t_DSW >= 195 ns), nothing changed in the
  slot that drops E (t_AH 0.88 us and t_H 0.40 us measured at 50 MHz; >=
  20 and 10 ns). Reads: D4..D7 sampled a tick after E rises, against
  t_DDR <= 360 ns; driven again a tick after E falls (t_DHR has no
  maximum in the datasheet). The bus runs at half the speed p.49 allows,
  which costs nothing beside the LCD's 37 us per instruction.
- **Initialization** (Figure 24): more than 41 ms, 0x3, more than 4.18
  ms, 0x3, more than 101 us, 0x3, 61 us, 0x2 (one nibble each, "BF cannot
  be checked"), 61 us, then 0x2n, display off, clear, entry mode 0x06 with
  the busy flag (or the timed waits). The display is turned on by the
  host (`0x100C`).
- **Timed path**: 61 us after a byte and 2.2 ms after Clear display or
  Return home: Table 6's 37 us and 1.52 ms at 270 kHz scaled to p.49's
  slowest oscillator, 190 kHz (52.6 us, plus t_ADD = 1.5 / fOSC = 7.9 us;
  2.16 ms). Table 6 prints no time for Clear display; the program gives it
  Return home's (QUESTIONS.md item 1).
- **Memory**: 181 words, 110 in thread 0's quarter and the byte, nibble
  and busy-flag subroutines (71) in thread 3's quarter from 0x180, as
  `tm1637_controller` does; threads 1 and 2 are free (the bridge's
  receiver uses thread 1's).
- **Weaker than a dedicated controller**: half the bus speed the
  datasheet allows (one tick per E phase); the thread polls while the LCD
  is busy; no data read (RS = 1, R/W = 1) operation and no 8-bit bus (it
  would need four more pins); the 1 us tick assumes US = the clock in MHz.
- **Tested** (`tools/tests/test_fw_hd44780.py`): Figure 24 accepted step
  by step, "HELLO" on row 0 and a second string at row 1, column 3 read
  back from the model's DDRAM, the address counter read back over the bus;
  the busy-flag path against the slowest LCD (Clear polled out, 2.16 ms);
  the timed path with R/W tied low on a 190 kHz LCD; a cold start (41
  ms) on the 12 MHz build; prints of 0, 1, 3 and 16 characters, Figure
  4's line end (0x27 to 0x40), Return home, cursor shift; no LCD (BF stuck
  high: the 5 ms timeout, the host's words kept in step). Three faults
  caught by the checker when injected: E high for two slots (320 ns <
  PW_EH), a warm initialize less than 40 ms after power on, and a 175 kHz
  LCD (below the datasheet) on the timed path still busy with Clear when
  the next instruction comes (rejected, as p.24 says it would be).

### bridge_uart_lcd.loom: a UART-to-LCD bridge (a small serial terminal)

- **Written** 2026-11-05, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Thread 0 is
  `hd44780_4bit` (its initialization, byte, nibble and busy-flag code
  unchanged) with its INQ operations replaced by a terminal; thread 1 is
  `uart_rx`'s receiver (the slow entry) with its `PUSH` replaced by a
  store into a ring. Hardware reused beyond `hd44780_4bit`'s: `LD`/`ST`
  to data memory (SEMANTICS 6.11, built so device emulators can keep a
  register file) for the ring, and a shared flag (`SIG`, `WAITS`) to wake
  the LCD thread. No host in the loop after `RUN`.
- **What it does**: at start Figure 24's initialization from power on
  (41 ms), display on; then each byte from the UART: 0x20 and up a
  character at the cursor (after the 16th of a line the cursor moves to
  the other line first), LF the other line's start, CR this line's start,
  FF Clear display; other codes ignored.
- **The ring**: 32 bytes at 0x1E0, HEAD at 0x1DE (thread 1 writes it),
  TAIL at 0x1DF (thread 0 writes it); thread 1 stores the byte, then HEAD,
  then `SIG 0`; thread 0 reads both and `WAITS 0` when they are equal, so
  no wake-up is lost. A byte that finds the ring full is dropped, as is a
  frame with a low stop bit.
- **Rate**: thread 1 at 8 ticks a bit (115200 baud at 50 MHz: TICK 54 +
  64/256), proved for ticks of 16 clocks or more; thread 0 its own 1 us
  tick. A character costs about 60 us on a 190 kHz LCD against 86.8 us a
  byte at 115200 baud, so a stream keeps up; the ring takes a Clear
  display's 2.16 ms (25 bytes).
- **Memory**: 244 words: thread 0 107 at 0x000, 71 at 0x180 and the
  34-word ring and indices at 0x1DE; thread 1 32 at 0x080. Threads 2 and
  3 must not be started.
- **Tested**: "HELLO", LF, "WORLD", then FF, "AB", CR, "C" (C overwrites
  A) at 115200 baud (model and RTL); 20 characters back to back wrapping
  to the second line, a framing error dropped, then FF and 20 characters
  at once while the LCD is busy clearing, all shown (model, 190 kHz LCD).
- **Weaker than a terminal chip**: no scrolling (the HD44780 has no
  vertical scroll: a new line overwrites what was there), no escape
  sequences, a 32-byte ring with no flow control.

### PHY-GL-SDF candidate

- `hd44780_4bit`: `test_init_hello_and_a_second_line` (about 225 k
  clocks, most of them the 4.18 ms wait of Figure 24). It has every kind
  of E pulse, about 250 busy-flag reads, each a turnaround of the four
  BIDIR output enables with the LCD model driving D4..D7 in between, and
  the DDRAM read back: a gate-level delay on an output enable would show
  as contention (`bench.contention_free()`), a late sample as a wrong BF
  and a rejected byte. No shorter scenario reads the busy flag:
  `test_checker_catches_a_short_enable_pulse` (about 55 k clocks, most of
  them the image load) is the fallback if the run is too long, and covers
  the write strobe only.
- `bridge_uart_lcd`: `test_bridge_shows_two_lines_from_the_uart`, both
  threads, the ring in data memory and the shared flag.

### RTL scenarios (test/test_fw.py, LOOM_FW_ONLY=test_fw_hd44780)

Run on the RTL: `test_init_hello_and_a_second_line`,
`test_checker_catches_a_short_enable_pulse`,
`test_checker_catches_an_init_too_soon_after_power_on`,
`test_operations_refused_before_init_and_unknown`,
`test_bridge_shows_two_lines_from_the_uart`. Model only, with reasons in
the module: the slowest-LCD busy-flag case, the timed path, the
out-of-spec 175 kHz LCD, no LCD, the cold start, the instruction set and
the bridge's long stream.

## PSI5 sensor and ECU receiver

### psi5_sensor.loom: a PSI5 sensor

- **Written** 2026-11-07, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): PSI5, Peripheral Sensor
  Interface 5, the two-wire bus of airbag and powertrain sensors. On the
  wire a sensor modulates its supply current and the ECU sends voltage
  sync pulses; at logic level (our mapping, stated in the header) DATA = 1
  is the high current and SYNC = 1 is the pulse, and a PHY does the
  analogue part. Hardware reused: the bit engine's Manchester encoder
  (`ENC = 2`, built for the Manchester loopback) with `INV`, which turns
  its IEEE 802.3 polarity into PSI5's G.E. Thomas one (a 0 is a rising
  middle); and the CRC unit, built for USB and CAN, which makes PSI5's
  3-bit CRC (x^3 + x + 1, seed 111): the program shifts the data word
  through the engine in NRZ to pin index 31, which no pin write reaches
  (SEMANTICS 6.3), so the CRC sees the ten bits and no pad moves, then
  `STCRC` and `REV` put C2 C1 C0 in sending order. No hardware knows PSI5:
  the frame layout (S1 S2 = 0 0, D0..D9 LSB first, then the even parity
  from `PAR` or the CRC, all in one 15-bit `LDSR`), the time slot after the
  sync (the tick grid restarted on the sync edge with a `TICK_INT` write,
  then a counted wait) and the asynchronous period are firmware.
- **What it does**: synchronous mode sends one frame per sync pulse, its
  S1 starting the host's slot offset (half-bit ticks) after the pulse's
  rising edge; asynchronous mode sends one frame per period with no sync.
  Data is a 10-bit counter or the host's words; parity or CRC selectable.
- **Host words** (thread 0): the configuration (bit 0 asynchronous, bit 1
  CRC, bit 2 host data), the offset or the period in half-bit ticks, then
  data words (bits 9:0). The first data word is waited for; afterwards a
  frame is prepared as soon as the previous one ends, from the next word
  if one is queued, else the last again. Nothing comes back.
- **Timing**: one tick a half-bit, every edge the slot after its `WAITD`,
  so with a tick that is a multiple of 4 clocks every half-bit is exactly
  one tick and the frame does not drift. S1 starts offset ticks plus 1 to
  16 clocks after the sync edge (the synchroniser, the slot grid, the
  restart: measured 640 + 1..16 on the 16 MHz board, see the tests).
  The asynchronous period is exact, at least 2n + 14 half-bits (40 with
  parity, 44 with the CRC). 125 kbit/s is TICK 200 at 50 MHz and 64 at 16
  MHz; 189 kbit/s is 132 + 72/256 at 50 MHz (bits of 264 or 268 clocks
  against 264.55: the slot grid).
- **Memory**: 96 words of one quarter; runs on any thread (tested on 0, 2
  and 3; a second sensor needs only its `.pins` and `DATA_IX` changed).
- **Weaker than a dedicated PSI5 sensor**: 10 data bits only, no
  messaging bits (M0 M1), frame control or status fields, no daisy-chain
  addressing, and the word is taken when the previous frame ends, not at
  the sync. The CRC covers D0..D9 only, a reading the vendor notes do not
  settle (QUESTIONS 1).

### psi5_ecu.loom: a PSI5 ECU, sync pulses and a two-slot receiver

- **Written** 2026-11-07, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the
  deadline latch (`SETP ... D`, built for clock-exact UART and WS2812
  edges) for sync pulses whose edges land on the exact clock edge of their
  tick; the shared flags, to tell the receiver thread when a sync went
  out; the bit engine's shifter (`SHI` in NRZ with `INV`) to turn each
  mid-bit edge's level into its bit; and the CRC unit, which checks the
  CRC by shifting the received D0..D9 and C2 C1 C0 through itself to pin
  index 31: a correct CRC leaves the register 0. No hardware knows PSI5:
  the slot windows and the Manchester decoder are firmware.
- **Why not the engine's Manchester decoder**: it samples on a fixed tick
  grid from one start edge, which is right for the loopback but drifts
  against a sensor on its own oscillator. This receiver restarts its
  window on every mid-bit edge: after each edge it ignores the line for
  5/8 to 6/8 of a bit (the boundary edge, at 4/8, falls there) and then
  waits up to 10/8 for the next edge, whose direction is the bit. The
  error does not add up; on the 16 MHz board a sensor bit up to 12 % long
  or 20 % short is read (tested at +-10 %, model).
- **Threads**: thread 0 sends the sync pulses (host words: the period and
  the width, in its ticks, 1 us suggested) and `SIG 0` at each rising
  edge; thread 1 waits for flag 0 and decodes slot 1 and, if configured,
  slot 2 (host words: the configuration, bit 0 CRC and bit 1 two slots,
  and two windows, earliest and latest start of S1's middle edge in bits
  after the sync, 8 bits each).
- **Report** (OUTQ[1]), one word a slot and period: D9..D0 in bits 15:6,
  the slot in bit 0, then flags: check error (parity or CRC) bit 1, S2 not
  0 bit 2, Manchester error (a bit with no middle edge in its window;
  reading stops) bit 3, no frame in the window bit 4.
- **Timing**: the sync period and width exact (8000 and 256 clocks on the
  16 MHz board for 500 us and 16 us); the receiver's tick 1/8 bit (16
  clocks at 125 kbit/s on 16 MHz, 50 at 50 MHz, 33 + 18/256 for 189 kbit/s
  at 50 MHz).
- **Memory**: 125 words over threads 0 and 1 (thread 0 is 21, thread 1
  104). With two sensors on threads 2 and 3 the four threads hold 317 of
  the 512 words.
- **The checker**: thread 0 has 7 pairs, worst slack 4 clocks. Thread 1 has
  none by design: its windows are `SETD` plus timed `WAITE`s, re-anchored
  at every edge, the way `spi_slave` follows its master.
- **Weaker than a dedicated PSI5 receiver**: no current sensing (the
  PHY's), no time stamps, 10-bit data, two slots, no messaging or
  frame-control fields, and a frame outside its window is reported as no
  frame rather than as late.

### Tests: `tools/tests/test_fw_psi5.py`

Model `tools/protomodels/psi5.py`: constants with their sources, parity,
`crc3`, frame and half-bit levels, a model `Sensor` with faults (a data bit
flipped, a wrong check, S2 = 1, a missing mid-bit edge, a late slot), the
`Bus` (the OR of every sender, as the summed current is), `decode` with the
start-bit, Manchester and check tests, `check_timing`, `pulses`.

- **PHY-GL-SDF candidate**: `test_sensor_sync_counter` with `crc=False`:
  three sync periods on the 16 MHz board (about 26,000 clocks), the sensor's
  restart on the sync edge and its Manchester loop with `INV`.
- **RTL scenario**: `test_together_two_loom_sensors`, all four threads: the
  ECU, two Loom sensors with the CRC in two slots, the bus the OR of two
  chip pins.

- **Results**: model 19 passed (56 s); RTL 9 of 9 (669,000 clocks, 438 s).
  Model and RTL agree; no divergence.

## CPPM encoder and decoder

### cppm_tx.loom: CPPM (PPM sum) encoder

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): no design document names
CPPM. CPPM ("combined PPM", "PPM sum") is the one-wire signal of an RC
transmitter's trainer port and of a receiver's PPM output: up to 8 or more
channels as a train of fixed-width separator pulses, each channel the time
from one separator's start to the next (about 1.0 to 2.0 ms), and a frame
ending in a sync gap longer than any channel. There is no formal standard.
Every figure comes from public secondary sources, read 2026-11-07 and
cited in the program headers and `tools/protomodels/cppm.py`, none checked
against a transmitter on the bench: EdgeTX's PPM output (separator 300 us
by default in 50 us steps, 22.5 ms default frame, at least 3 ms of rest
after the last pulse, centre 1500 us +- 512 us, selectable polarity),
Betaflight's PPM input (rising-edge capture, valid 750 .. 2250 us, sync at
2700 us or more, 4 channels at least) and ArduPilot's PPMSum decoder (sync
at 2700 us, valid over 700 and under 2300 us).

Nothing in Loom was built for it. The encoder uses the deadline-latched
`SETP ... D` (built for clock-exact UART and SPI edges) for every edge; the
deadline register written at run time (`CSRW TD`, built for receive
timeouts) for waits longer than a `WAITD` holds, in the
`bridge_sbus_servo` idiom (`WAITD 200`, `TD = target - 8`, stage the
write, `WAITD 8`; the write is staged only after the intermediate deadline
so it cannot fire there); and the FIFOs and data memory (built for device
emulation) for a double-buffered channel table. What the firmware does
that no hardware does: the frame layout, the sync time (FRAME less the
channels, never under 3 ms), the clamps, and the hand-over of a new
channel set at the frame boundary.

- **Host commands** (push to thread 0): at start SEP, FRAME, POL (the idle
  level: 0 idle low with high separators, 1 idle high); then loads,
  `0x8000 | N` and N values in microseconds. A load is staged in the
  buffer not being sent and becomes active at the next sync gap after its
  last value, so no frame mixes two sets. N = 0 stops the pulses.
- **Results**: none.
- **Clamps**: channels to 750 .. 2250 us (Betaflight's window, so both
  decoders accept every channel sent), SEP to 250 .. 500 us, FRAME to 30
  ms (TD's 2^15 half-window bounds the longest wait), N to 8.
- **Timing**: every edge is a staged write landing on a tick, so a
  separator is 300 us to the clock and a channel its value in ticks
  exactly (the tests check every edge, at 4 and at 50 clocks a tick).
- **Deadlines**: four pairs, all proved at `.tick 4`; the worst is the
  anchor (`SETD 1` to `WAITD 1`, 4 clocks of slack); the edge pair
  (`WAITD 200` to `WAITD 8`) has 12 clocks, the long interval 536.
- **Words**: 128, the whole of thread 0's quarter; the tables are in
  thread 3's quarter (0x1E0 .. 0x1F7), so the encoder and the decoder
  (thread 1) run together and leave thread 2 free.
- **Weaker than a peripheral**: the host loads one INQ word per edge (at
  least about 1,000 a second while pulsing; every 250 us while idle), so
  an 8-channel load takes up to about 5 ms to arrive; the edges sit on the
  tick grid (1 us at 50 MHz; a timer's output compare at 2 MHz, as EdgeTX
  uses, is finer); a channel set must be sent whole (no single-channel
  update); 8 channels at most (some receivers send 12 or 16).

### cppm_rx.loom: CPPM (PPM sum) decoder

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). It decodes what
`cppm_tx.loom` sends, or a receiver's or trainer port's PPM output, on
IN0. It uses the edge wait with a timeout (`WAITE RX, RISE, T` against a
`TD` written at run time, built for PS/2 and I2C clock-stretch timeouts)
and `NOW` read as a time stamp, as `quad_decoder.loom` and
`ir_sirc_rx.loom` do. What the firmware does that no hardware does: the
interval arithmetic, the sync threshold, the range check, the channel
count, the loss-of-signal timeout and the report format. No polarity
setting is needed: the separators all have one width, so the intervals
between rising edges are the channel values whether a rising edge starts
a separator (idle low) or ends one (idle high).

- **Host commands** (push to thread 1): N, the channel count expected
  (1 .. 8; 0 accepts any count), and LOSS, the ticks without a rising edge
  that mean the signal is lost (at most 32000; above the longest sync gap).
- **Results** (OUTQ[1]): a channel word per channel as it ends, bits 14:12
  the index and 11:0 the width in ticks; and a status word per frame, bit
  15 set, bit 14 "words were dropped", bits 13:12 the kind (0 a frame, 1
  the wrong count, 2 no sync: a ninth channel, the frame void, 3 the signal
  lost), bits 11:8 the count, 7:0 the out-of-range mask (750 .. 2250 us).
  A good frame of N channels is `0x8N00`. Nothing is reported until the
  first sync gap, nor after kinds 2 and 3 until the next.
- **Pushes never wait**: a word that finds OUTQ full is dropped and the
  next status sets bit 14; a host that reads once a millisecond loses
  nothing (a channel is at least 750 us).
- **Resolution**: an edge is stamped to the tick (1 us at 50 MHz), late by
  a constant and 0 .. 3 clocks of the slot grid, so a channel reads within
  one tick of the wire, as with Betaflight's 1 MHz capture timer.
- **Deadlines**: none (no `WAITD`); the timeouts are deadlines in `TD`.
  The longest path from an edge back to the `WAITE` is 42 slots, 168
  clocks (3.4 us at 50 MHz), so a rising edge closer than that to the one
  before is not seen.
- **Words**: 93 (92 from 0x080 in thread 1's quarter, LOSS at 0x0FF).
- **Weaker than a peripheral**: no glitch filter (a glitch adds an edge,
  so its frame is rejected, flagged out of range and with the wrong count,
  rather than repaired); a glitch within 168 clocks of an edge is not seen
  at all; no "stable frames" requirement before trusting the signal (the
  host can count good statuses, as Betaflight's 25-frame rule does); the
  host must drain OUTQ about every 3 ms (four words) or lose words, which
  are reported but not recovered.

### Running both together

`cppm_tx` at 0x000 (thread 0, 128 words, tables at 0x1E0) and `cppm_rx`
at 0x080 (thread 1, 93 words) fit together in the 512-word memory, with
the bench's wire from OUT0 to IN0 (`test_cppm_tx_and_rx_together`, idle
high, and `test_cppm_real_rate` at 50 MHz). On a board, a jumper from OUT0
to IN0. Thread 2's quarter is free.

### Tests

`tools/tests/test_fw_cppm.py`: the build test and 11 backend bodies with
their parameters, all on the model; 4 on the RTL (2026-11-07, all pass,
631.7 k clocks in all, 384 s wall time on a shared machine):

| RTL scenario | clocks |
|---|---|
| `test_cppm_rx_decodes_model_frames` (model encoder, three frames, two reported good) | 139.7 k |
| `test_cppm_rx_rejects_malformed_frames` (a glitch and a short frame rejected, the next frame good) | 170.2 k |
| `test_cppm_tx_and_rx_together` (OUT0 wired to IN0, idle high, two good frames) | 174.1 k |
| `test_cppm_tx_update_mid_frame_applies_next_frame` (no torn frame; every edge to the clock) | 147.8 k |

The RTL and most model bodies run a 4-clock tick, a "microsecond" of 4
clocks, which scales every time by 4/50 and keeps the protocol's ratios;
frames are kept short the way the sources allow: four channels
(Betaflight's minimum) and EdgeTX's 3 ms sync minimum, about 8.7 k ticks a
frame. On the model only: 8 channels in EdgeTX's default 22.5 ms frame in
both polarities, the TX clamps and the N = 0 stop, a missed sync gap, the
loss of signal, dropped words, the idle-high line and N = 0 on the
receiver, and the real rate (`test_cppm_real_rate`: 50 MHz, TICK_INT 50,
about 0.8 M clocks, about a minute on the model). Expected values come from
the reference model (`tools/protomodels/cppm.py`) and the headers; pin
timing is checked edge by edge against the sources' windows.

### PHY-GL-SDF candidate

`test_cppm_rx_decodes_model_frames`: the encoder model drives IN0 and only
the receiver runs; three frames, 139.7 k clocks, and eight channel words
and two status words to compare. It exercises the edge path (`WAITE ... T`,
`CSRR NOW`, the interval arithmetic) and the non-blocking push.
(`test_cppm_tx_update_mid_frame_applies_next_frame` is the alternative for
the latched-edge path, 147.8 k clocks, every edge checked to the clock.)

## Bell 202 FSK modem

### bell202_mod.loom: Bell 202 FSK modulator

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Bell 202 is not a digital line
code but frequency-shift keying: a 1 (mark) is 1200 Hz, a 0 (space) 2200
Hz, at 1200 baud, with the phase continuous where the tone changes (Bell
PUB 41212; HART's FSK physical layer, HCF_SPEC-54, which allows +-1 % on
each). It carries HART on 4-20 mA field instruments, caller ID (Telcordia
GR-30-CORE) and APRS packet radio. Sources and what could not be checked:
`tools/protomodels/bell202.py`.

Nothing in Loom was built for it: there is no oscillator, synthesiser or
modem. The modulator uses the fractional tick built for UART baud rates,
set so that a bit is exactly 132 ticks, a mark half-period 66 and a space
half-period 36 (at 50 MHz TICK_INT 315 and TICK_FRAC 168, 1.0 ppm fast);
a `WAITD 1` loop the checker proves; and the deadline-latched `SETP ... D`
built for clock-exact UART and WS2812 edges. What the firmware does that no
hardware does: a numerically controlled oscillator in software (the phase
still to go in the half-cycle, in 1/396 half-cycle units, falls by 6 a
tick for mark and 11 for space; passing zero toggles the pin and keeps the
remainder, so the tone changes at a bit boundary without a phase jump),
the asynchronous framing, HART's odd parity (`PAR`) and the idle mark tone.

- **Host commands** (push to thread 0): one word a character, bits 7:0 the
  byte, bit 8 set for 8O1 (HART), clear for 8N1.
- **Results**: none.
- **Signal**: a logic-level square wave. An external filter (a two-pole
  low-pass near 2.5 kHz, or a HART modem's transmit filter) makes the
  sine, and the analog levels belong to that front end. The square wave's
  harmonics start at 3.6 kHz.
- **Timing**: every edge is a staged write landing on a tick. In a steady
  tone a half-period is 66 or 36 ticks, so within one clock of exact (the
  tests check every one). The half-cycle that holds a tone change ends on
  a tick too: a mark bit is 792 phase units and a space bit 1452, both
  multiples of 66, which is a whole number of ticks in either tone, so every
  ideal crossing falls on a tick and the edges match a perfect
  continuous-phase modulator's to the fractional tick's dither: the
  tests fit the bit grid to the edges and check all of them. Characters
  queued back to back have one stop bit between them; an empty queue at a
  bit boundary sends one more bit of mark.
- **Deadlines**: two pairs, both proved. The worst tick both ends a
  half-cycle and starts an 8O1 character: 25 slots = 100 clocks, the
  `.tick 100` (215 clocks of slack at 50 MHz).
- **Weaker than a peripheral**: the exactness rests on the tick being a
  common multiple of both tones' half-periods and the bit, so the program
  serves one tone pair, fixed by its constants (a hardware NCO with a
  fine phase accumulator would take any pair); the output is a square
  wave, not a sine; the edge rate is low enough for a polled loop only
  because 1200 baud is slow (a tick every 316 clocks); V.23's 1300/2100
  Hz would need another tick and other steps (QUESTIONS.md); no carrier on/off control (HART switches the
  carrier off between messages; here the line always carries mark).

### bell202_demod.loom: Bell 202 FSK demodulator

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). It receives what
`bell202_mod.loom` sends, from a comparator or limiter whose output edges
are the zero crossings of the line signal (the receive side of a modem
front end; a band-pass filter in front of it is assumed).

Nothing in Loom was built for it: there is no frequency discriminator, PLL
or UART receiver. The program uses `WAITE ANY` and `NOW` as a time stamp at
every edge (the interval idiom of `ir_sirc_rx` and `quad_decoder`), the
fractional tick only as the unit of those stamps, and OUTQ. It has no
`WAITD` at all: it is driven by edges, so it has no deadline to miss and
only has to finish with one edge (56 slots at most) before the next (a
space half-period, 11 000 clocks at 50 MHz). What the firmware does that no
hardware does: the tone decision (a half-period of 51 ticks or more is
mark, the midpoint of 36 and 66), the bit clock recovery, the framing, the
odd-parity check and the error report.

The bit clock is a small software DPLL. With continuous phase the
half-period that holds a tone change is a mix of the two tones, and its
length says where the change fell; with T0 the start of the half-period
just ended (length L) and P the one before, the change is at
T0 + 2 (L - 36) - (66 - P) going to space and T0 + (66 - L) - 2 (P - 36)
going to mark (the exact factors are 66/30 and 36/30; the estimate is
within 3 ticks). The next sample is put half a bit after it, and every
edge emits the samples that fell inside the half-period it closed, with
that half-period's tone, so a sample is never decided before its
half-period is known.

- **Host commands** (push to thread 0): first, once, the configuration
  word: bit 0 set for 8O1 (HART), clear for 8N1. The program waits for it.
- **Results** (OUTQ, one word a character): bits 7:0 the byte, bit 8 a
  framing error (stop bit 0), bit 9 a parity error (8O1 only).
- **Tolerances tested**: a source at +1 % and -1 % on both tones and the
  bit rate (HART's limits), with and without +-10 us of uniform edge
  jitter; a stop bit of 0 and an even parity bit each reported, and the
  next character clean; a HART preamble of five 0xFF characters, each a
  lone start bit in mark, then the delimiter. A probe outside the suite
  (scratch margin.py, 2026-11-07) also decoded 0x00 0x5A in 8O1 at +-3 %
  and +-5 % and with +-30 and +-40 us of jitter: the margin is wide.
- **Weaker than a peripheral**: no glitch filter beyond ignoring an edge
  less than 12 ticks after the last (a glitch inside a half-period can cost
  its character, reported as an error or not at all); no carrier detect
  (HART and Bell 202 idle on mark; a carrier that stops leaves the last
  character undelivered until edges come again); PUSH blocks while OUTQ is
  full and edges are missed meanwhile, so the host drains within four
  characters (33 ms at 8N1).

### Running both together

`bell202_mod` at 0x000 (thread 0, 41 words) and `bell202_demod` moved to
thread 1 (0x080, 81 words) fit together in the 512-word memory, with the
bench's wire from OUT0 to IN0 (`test_bell202_together`, and the HART
preamble scenario). On a board, OUT0 to IN0 through a jumper, or through
the real analog path: filter, line, limiter.

### Tests

`tools/tests/test_fw_bell202.py`: 11 scenarios on the model, 2 of them also on the RTL
(`test_bell202_demod_slow_source`, `test_bell202_together`)
(plus 2 pure tests of the reference itself). The RTL runs on a 16.47 MHz board (158 400 Hz x
104, tick 104 clocks), the same waveform in microseconds as 50 MHz, three
times fewer clocks.

### PHY-GL-SDF candidate

`test_bell202_demod_slow_source`: one 8N1 character from a source 1 %
slow into the demodulator, about 0.24 M clocks on the 16.47 MHz board. It
is the shorter of the two RTL scenarios, exercises the edge timing path
(WAITE, NOW, the DPLL arithmetic) and has a single word to compare.
(`test_bell202_together` is the fuller alternative at about 0.38 M clocks:
staged writes, both threads, the pin-to-pin path.)

## DS1302 three-wire RTC host and device

### ds1302_host.loom: DS1302 timekeeper host

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). The DS1302's three-wire
interface looks like SPI and is not: one bidirectional data line, I/O,
turned round in the middle of a read; CE high to frame each transfer;
every byte LSB first; the command byte's bit 0 selects a read, and on a
read the chip drives its first bit from the falling edge of the eighth
command clock. `spi_master.loom` cannot be used as it is.

The program uses a BIDIR pin's own output enable (`OEP`), built for SWD's
turnaround, for I/O; one-pin `OUT` and `IN` groups (`OUTGRP`, `INGRP`),
built for parallel ports, so a bit goes out from bit 0 of the shifter and
comes in to bit 0 of a register with no branch, which keeps every SCLK
phase the same length; the deadline schedule for SCLK, CE and the
turnaround; and `REV`, built for the bit engine's MSB/LSB conversions, to
turn the bits sampled first-bit-highest into the LSB-first byte. What the
firmware does that no hardware does: the CE framing and its set-up, hold
and inactive times, the shifting, the turnaround, the burst lengths and
the write-protect sequence.

Host words (INQ[0]): bit 15 set is a transfer, the command byte in bits
15:8 and its argument in 7:0 (a single write's data byte; a burst's byte
count, 0 for the whole burst, 8 clock or 31 RAM registers; a burst write's
bytes follow, two to a word, low byte first). Bit 15 clear is a setting:
`0x100r` the rate (0 the 5 V rate, the reset choice; 1 the 2 V rate),
`0x200g` write-protect handling (1: every write except one to the
control register goes out between `8EH 00H` and `8EH 80H`; a clock burst
write only after `8EH 00H`, since its eighth byte is the control
register). OUTQ[0]: one word per byte read (command byte << 8 | byte); a
write or a setting gives its own word back when done.

**Turnaround rule (no contention cycle).** The host drives I/O only from CE
rising to CE falling, and on a read only up to the eighth command clock:
it lets go one tick after that clock's rise, after the chip's hold time,
and one tick before its fall, the edge from which the chip drives. It
takes I/O back only at the next transfer, after CE has been low for tCWH,
by which time the chip has released it (tCDZ). The tests check every
cycle: no cycle has both sides driving.

**Timing.** One tick is U clocks and a bit is 3 ticks low and 2 high;
SCLK falls one slot after its deadline and rises two slots after its own,
so inside a byte SCLK is low 3U + 4 clocks and high 2U - 4. U is a multiple
of the 4-clock slot, so every phase is exact. At 50 MHz:

| | U | tCL | tCH | SCLK | data sheet (p.10) |
|---|---|---|---|---|---|
| 5 V rate | 12 | 800 ns | 400 ns | 833 kHz | tCL, tCH >= 250 ns, fCLK <= 2.0 MHz |
| 2 V rate | 28 | 1.76 us | 1.04 us | 357 kHz | tCL, tCH >= 1 us, fCLK <= 0.5 MHz |

Measured on the pins: tDC (data before the rise) 480 ns and 1.28 us or
more (>= 50 and 200 ns); tCDH 240 and 560 ns at the turnaround, the whole
high phase otherwise (>= 70 and 280 ns); tCC 2.1 and 4.2 us (>= 1 and 4
us); tCCH 1.2 and 1.7 us (>= 60 and 240 ns); tCWH 1.9 and 4.5 us or more
(>= 1 and 4 us). The chip's bit is sampled one slot before each rise,
about 660 ns and 1.62 us after the fall (tCDD <= 200 and 800 ns). The
schedule is proved at ticks of 12 clocks or more: 9 deadline pairs, worst
slack 4 clocks, `--strict` with no diagnostic.

Weaker than a dedicated peripheral: every SCLK edge costs the thread a
slot, so the 5 V rate is under half the chip's 2.0 MHz; and SCLK stops, low,
while the program waits for the host's next data word or for room in OUTQ
(the chip is static, so that costs only time).

### ds1302_device.loom: a DS1302 timekeeper

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). The chip's side of the same
interface: registers 0..6 (seconds .. year), the control register with
write protect, the trickle-charge register and 31 bytes of RAM, single-byte
reads and writes, clock and RAM bursts. A model of the chip's interface:
its time does not advance and the trickle charger switches nothing; the
host sets or reads the registers through the IMEM space.

The program uses `OEP` for I/O (released except while it sends a read's
bit, as the chip is "tristated upon each rising edge"); one-pin `OUT` and
`IN` groups, so the next bit is put on the pin's output register while the
pin is released and one `OEP` drives it at the fall; `JP` and `WAITP`
polling SCLK and CE together; `WAITB` with a timeout as a non-blocking test
of OUTQ for its reports; and `LD`/`ST` (slice B) for the registers, which
live in the instruction memory, two banks of the eight burst registers
among them so that a clock burst write lands all eight at once by
switching banks (the data sheet: "the first eight registers must be
written in order for the data to be transferred").

What it does, from the data sheet: bit 7 of the command must be 1 (a
command without it is ignored, reads included: the data sheet says only
that writes are disabled, and not driving is the safe reading); write
protect drops writes to every register but the control register, whose
bits 6:0 read 0; a clock burst write transfers nothing if WP was set or if
CE falls before the eighth byte; a RAM burst stores each byte as it
arrives; addresses 9..30 on the clock side read 0 and ignore writes; extra
clocks retransmit a single read's byte and run a burst on, wrapping to its
first register (the data sheet does not say; QUESTIONS 2). Power on, which
the data sheet leaves undefined for CH and WP: clock halted, WP set, the
trickle charger off, 01/01/00, RAM 0. OUTQ[1]: one word after each write
transfer, command byte << 8 | bytes stored, dropped if OUTQ is full (the
device never stalls the bus).

**Weaker than the real chip, and the limit it sets.** It answers SCLK in
software, so it meets the data sheet's 2.0 V figures and not the 5 V ones.
Measured at 50 MHz against a host at the 2.0 V limits: a read's bit on I/O
200 ns after SCLK falls, 440 ns for one bit per byte, where it fetches the
next byte (tCDD <= 800 ns at 2 V, 200 ns at 5 V); I/O released within 280
ns of a rise or of CE falling (tCCZ, tCDZ <= 280 ns at 2 V, 70 ns at 5 V);
a written bit taken between 160 ns before and 80 ns after the rise (tDC >=
200, tCDH >= 280 ns at 2 V). And it decodes the command between the sixth
SCLK fall and the eighth rise, about 150 clocks (3 us), which a 2.0 V host
gives and `ds1302_host.loom` gives at its 2 V rate (228 clocks), but not at
its 5 V rate (100 clocks): paired with the device, the host must run at the
2 V rate for reads. `test_together_the_5v_rate_is_too_fast_for_the_device`
pins that (writes still land, the read comes back wrong, nothing contends).

### Tests (tools/tests/test_fw_ds1302.py, L3-DS1302)

16 tests on the model: 11 bodies take a `backend`, 8 of them also run on
the RTL (about 765 k clocks) and 3 are `model_only` (the trickle register
and an empty address, the bit-7-clear command, the 5 V pairing limit); the
other 5 are pure pytest (both programs `--strict`, the register rules, the
model host against the model chip, the checker catching faults). Every edge goes through `ds1302.check` (p.10 at 2.0 or 5.0 V) and
every cycle through the contention check of `Ds1302Wire` and the bench.

### PHY-GL-SDF candidate

`test_host_single_byte_write_and_read` (about 56 k clocks): the host's
three transfers against the model chip at the 5 V rate, with the read
turnaround, checked against the 5.0 V column. It is the shortest RTL body
that exercises the release of I/O inside the eighth command clock.

### RTL scenario

`test_ds1302_host_and_device_together` (about 155 k clocks): host and device
under one RUN on one board wire at the 2 V rate, with write-protect
handling on: a clock burst written and read back, a RAM byte written
between `8EH 00H` and `8EH 80H` and read, the device's reports, every
figure of the 2.0 V column on both sides and no contention cycle.

## Morse code keyer and decoder

### morse_tx.loom: International Morse keyer with sidetone

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): no design document names Morse
code. Nothing in Loom was built for it. Every key edge is a
deadline-latched pin write (`SETP KEY, v, D`, SEMANTICS 6.10), built so
that WS2812 pulses land on the exact clock; the tick divider, built for
UART rates, is half the sidetone period; and the character table is read
with `LD` from the data memory (6.11), built for device emulation. What
the firmware does that no hardware does: a variable-length code of 1 to 6
elements a character, the 1 : 3 dot and dash and 1 : 3 : 7 spaces of
M.1677-1 section 2, the speed from words per minute, the sidetone, and the
skipping of characters with no code.

The host sends one word per character (ASCII in bits 7:0, kind 00 in bits
15:14) or a control word: kind 01 the speed in WPM (the dot becomes
round(840 / w) sidetone cycles, which is 1.2 s / w with a 700 Hz
sidetone), kind 10 the dot in sidetone cycles (2 .. 4095), kind 11 the
sidetone on or off. Lower case is keyed as upper case; a space makes a word
space (7 dots), and each further space adds 7. A byte with no code is
skipped and reported (`0xC0cc`); a refused speed word gives `0xC1nn`.
The table holds M.1677-1 1.1.1 to 1.1.3 that have an ASCII character:
26 letters, 10 figures and `. , : ? ' - / ( ) " = + @`.

Every mark and space is a whole number of sidetone cycles, exact to the
clock (the tests require 0 clocks of error). The sidetone's edges are
ordinary pin writes one slot after their ticks (the one latch is the
key's); its high and low halves are both exactly one tick. A character
queued in time is keyed with an exact 3-dot space: the program takes it
from INQ in a window of 8 ticks at the end of the letter space. A control
word, a skipped character or an empty INQ restarts the schedule from now,
so the space then gets longer (by the host's delay, plus at most the
window and the word's work), never shorter. At 50 MHz a 700 Hz sidetone is
TICK_INT 35714, TICK_FRAC 73 (-0.02 ppm), and 20 WPM is a dot of 42 cycles,
60.0 ms. The WPM form assumes 700 Hz; with another tone (600 .. 800 Hz is
TICK_INT 41666 .. 31250) the host sends the dot in cycles, 1.2 f / w.

Weaker than a dedicated keyer: no iambic paddle input (the host sends
text), no Farnsworth spacing, and the WPM form is tied to a 700 Hz tick.

### morse_rx.loom: International Morse decoder that learns the speed

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Nothing in the wire format is
fixed: the dot is whatever the sender's hand makes it. The program reads
the local time (`CSRR NOW`) at every edge the pin waits (`WAITP`) see, and
ends each space with a timed wait (`WAITP ... T`) against a deadline it
writes itself (`CSRW TD`), the timeouts built for PS/2 and I2C clock
stretching; the decode table (one byte per code, 64 words) is read with
`LD`. What the firmware does that no hardware does: the speed estimate and
its tracking, the split of marks into dots and dashes and of spaces into
element, letter and word spaces, and the lookup.

With E the dot estimate in ticks: a mark under 2 E is a dot, else a dash;
a space under 2 E separates elements, from 2 E the character is reported
(while the space goes on), from 5 E a word space follows. After every mark
E = (E + x) / 2 (x the mark, or a third of a dash by shifts), and after
every element space E = (E + s) / 2, so each element halves the error and
a speed change is followed within a character or two; a step up to 1.5
times faster or 2 times slower is read right from its first character.
The host gives the starting estimate once through INQ. Reports: ASCII
(`0x0020` a word space); `0x80pp` a pattern with no character (pp the code,
so M.1677-1's understood, wait, end of work and starting signal arrive this
way); `0x8100` seven or more elements; `0x8200` the error signal (eight or
more dots).

Weaker than a dedicated decoder: no glitch filter (a key bounce longer than
a slot reads as an element; a keyer's or tone decoder's output does not
bounce), letter and word spaces do not feed the estimate, and a speed step
larger than the ones above can misread a character or two.

### Running together, words and timing figures

Both run together, the keyer on thread 0 and the decoder on thread 1, the
board's keying transistor between OUT0 and IN0: code 122 words at 0..121
and 80 at 128..207, tables at 448..495 and 384..447 (thread 3's quarter,
so threads 2 and 3 cannot run code that uses those words).

Spec: ITU-R M.1677-1 (10/2009), Annex 1 Part I, read 2026-11-07: 1.1.1 to
1.1.3 for the table, 2.1 to 2.4 for the ratios. The PARIS convention (50
dots a word) is not in M.1677-1 and is UNCHECKED against a primary source.

### Scenarios

Scale (stated in the module): the transmitter at TICK_INT 32 and a dot of
4 sidetone cycles (256 clocks), the receiver at TICK_INT 16 (16 ticks a
dot). The RTL runs nine scenarios, 743 k clocks counted on the model
(loading and the host's FIFO polling are most of each); model_only are
`test_morse_tx_every_character` (the whole table, 0.17 M clocks),
`test_morse_tx_host_words` (63 k clocks, for the budget) and
`test_morse_rx_large_speed_step` (model_only), which shows the limit: after
a 2x faster step the next word space is missed, after a 2.5x slower step
the first letter is misread, and the receiver has caught up by the
following word.

PHY-GL-SDF candidate: `test_morse_tx_sidetone` (SOS with sidetone, about
10 k clocks): the key edges must be exact to the clock and the sidetone's
halves exactly one tick, which a timing-annotated netlist would show first.

## Microwire 93C46 EEPROM host and device

### microwire_host.loom: a Microwire host for 93C46 serial EEPROMs

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): Microwire is in no design
document. The 93C46 (Microchip 93AA46/93LC46/93C46, and the same
instruction set in other vendors' 93x46) is a 1 Kbit EEPROM, 64 words of
16 bits in the x16 organisation. Its bus looks like SPI and is not: chip
select is active high; every instruction begins with a start bit, the
first 1 on DI at an SK rise while CS is high (any 0s before it are
ignored); a two-bit op code and six address bits follow; a READ answers
with a dummy 0 before D15 and goes on through the next words for as long
as SK runs; and after WRITE, ERASE, ERAL or WRAL the part shows its
ready/busy status on DO when CS is lowered and raised again, with no clock
at all. Erase and write must be enabled first (EWEN) and can be disabled
(EWDS); the part powers up disabled.

The host uses the bit engine in manual mode (`SHO`, `SHI`), built for the
shift registers of SPI, UART and CAN, to put the instruction and data out
on DI and take DO in, MSB first; the deadline schedule (`WAITD`), so that
half an SK period is one tick the host sets and the checker proves at the
shortest; and `JP` on DO with `WAITD` for the ready/busy poll, counted
against a timeout. What the firmware does that no hardware does: the start
bit and the framing of each instruction, SK, chip select and its deselect
time, the dummy-bit check, sequential reads of any length up to 128 words,
which instructions carry data and which start a write cycle, and the poll.

- **Host words** (push to thread 0): once after RUN, the poll timeout in
  ticks. Then per instruction one word: bits 8:0 the instruction as it goes
  on the wire (start bit, op code, A5..A0, or for op code 00 the extension
  in A5 A4: 11 EWEN, 00 EWDS, 10 ERAL, 01 WRAL), and for READ bits 15:9 the
  number of words minus one; WRITE and WRAL add the data word.
- **Results**: READ returns its words then a status; every other
  instruction a status. Bit 0: DO did not go high within the timeout (still
  busy, or the instruction was refused because erase/write was disabled: a
  refused instruction starts no cycle, so the host cannot tell it from a
  part that never finishes; the tests read the word back). Bit 1: the bit
  before D15 was not the dummy 0 (no part, or a framing error).
- **Timing** (50 MHz, tick P clocks): SK low for one tick and high for one;
  DI changes two slots after the fall (set-up P - 8, hold P + 8 clocks);
  DO is sampled two slots after the fall, P + 4 clocks after the rise; CS
  rises a tick before the first SK rise, falls after the last fall and
  stays low two ticks. At P = 16 that meets the 2.5..4.5 V row (FCLK 2
  MHz, TCKH 250 ns, TCKL 200 ns, TDIS and TDIH 100 ns, TPD 250 ns, TCSS 100
  ns, TCSL 250 ns); the 1.8..2.5 V row needs P >= 24. The 4.5..5.5 V row's
  3 MHz is not reached: the loop is five slots in the low phase and one
  tick in the high phase.
- **Weaker than a dedicated controller**: DO is sampled once per bit at a
  fixed point (P + 4 clocks after the rise), not at the next rise; a refused
  write is reported only as a timeout; the poll costs one tick per look.
  x8 (ORG low: seven address bits, eight data bits) is not built, though it
  needs no hardware: a second build of the same file with IBITS 10 and
  8-bit data loops.

### microwire_device.loom: a 93C46 on Microwire

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). The device answers the whole
x16 instruction set out of a 64-word array in data memory: READ with
sequential read (the address wraps 3F to 00), WRITE, ERASE, ERAL, WRAL,
EWEN and EWDS, erase/write disabled at power-up as on the real part. A
WRITE, ERASE, ERAL or WRAL starts a self-timed cycle when CS falls after
it, if enabled; while the cycle runs DO is 0 whenever CS is high, and
afterwards 1 while CS is high, until CS falls. Instructions during a
cycle, and erase/write instructions while disabled, are ignored.

It uses the bit engine (`SHI` for the op code, address and data, `SHO` for
the read data), a BIDIR pin and its output enable (`OEP`), so DO is high
impedance whenever the part is not talking, as a 93C46's is; the data
memory (`LD`, `ST`), built for device emulation (`i2c_slave_eeprom.loom`),
for the array, which the host loads and dumps over IMEM; and `JP` on the
pins for every wait: a two-slot loop `JP CS, 0, quit ; JP SK, level,
again` follows SK by its levels, so an edge can never be lost or counted
twice, and CS falling is seen within two slots wherever the program is.
What the firmware does that no hardware does: start-bit detection, the
decode, the dummy bit, the sequential-read address counter, the
write-enable latch, the self-timed cycle and ready/busy.

- **Host word**: once after RUN, the write-cycle time in units of 16
  clocks (up to 21 ms at 50 MHz, the data sheet's milliseconds; the tests
  use 1.6 to 3.2 us so the RTL can afford them). ERAL and WRAL take 1,792
  clocks more (the 64 stores, busy throughout). No results: the host reads
  the array with IMEM.
- **Timing** (50 MHz): a bit put out changes DO 8 to 15 clocks after the
  SK rise (D15 of each word 12 to 19): inside the 1.8..2.5 V row's TPD of
  400 ns, not the 250 ns or 100 ns of the higher-Vcc rows. A bit taken is
  DI 5 to 12 clocks after the rise, so the host must hold DI 240 ns (TDIH
  asks 50 to 250 ns of a host). The longest stretch between two waits is
  twelve slots, so SK needs a period of 64 clocks or more (780 kHz; a
  model-only test runs there; the model still reads right at 56 clocks
  and fails at 52); the rating is 500 kHz, the rate tested on the RTL. DO is released about 500 ns after CS
  falls (TCZ 100 to 200 ns) and ready/busy follows CS within about 500 ns
  (TSV 500 ns at 1.8 V).
- **Weaker than the real part**: it answers like a 93LC46 at low Vcc
  (500 kHz, slow DO) and releases DO late; on a three-wire board, where DI
  and DO share one line, the host must wait 500 ns after CS falls before it
  drives the line. The write cycle stores the word at its start, so a host
  that reads during the cycle is ignored anyway (instructions in a cycle
  are), and nothing models the endurance or a cycle cut short by power.

### Tests, the RTL scenario and the PHY-GL-SDF candidate

`tools/tests/test_fw_microwire.py`: 13 tests, 9 of them on both backends
(golden model under pytest, RTL under cocotb, `LOOM_FW_ONLY=test_fw_microwire`).
Host against the model part: EWEN, WRITE with its poll, READ, a
three-word sequential READ across the wrap, ERASE; a WRITE refused before
EWEN and after EWDS (reported as a timeout, the word unchanged); the poll
on WRITE, WRAL and ERAL; a timeout shorter than the cycle; a missing dummy
bit. Device against the model host at 500 kHz: the instruction set with
refused writes, WRAL and ERAL, ready/busy through a 3,200-clock cycle.
Both programs together on threads 0 and 1 through four board wires. Every
host edge is checked against a row of the AC table and every DO change in
a read against TPD by `MicrowireMonitor`. Model only: the device at its
budget limit (781 kHz) and the two tests of the models alone.

RTL: 9 of 9 pass, 10.87 ms of simulated time (544,000 clocks) in 267 s on
the shared machine, 2026-11-07.

**PHY-GL-SDF candidate:** `test_microwire_host_and_device_together` (2.27 ms
simulated, about 113,500 clocks with the host transfers): two threads, four
wires, EWEN, a write with its ready/busy poll, a sequential read across
the wrap, EWDS and a refused write, every edge on the device's pads
checked against the 1.8..2.5 V row.

## Baudot (ITA2) teleprinter

### Teleprinters: baudot_tx.loom, baudot_rx.loom and bridge_uart_baudot.loom

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): start-stop telegraphy with
International Telegraph Alphabet No. 2 is in no design document. A
character is a start element (condition A, start polarity), five code
elements, code element 1 first, and a stop element (condition Z, stop
polarity, the idle level) of 1.5 units: the 7.5-unit character of telex at
50 bauds and of amateur radioteletype at 45.45 bauds (22 ms a unit). ITA2
has 32 combinations and two cases: LTRS and FIGS switch the meaning of
every following combination, so "E" and "3" are the same code, and a
sender must insert the shifts and a receiver track them.

**Sources.** ITU-T S.1 (03/93), read from the ITU PDF on 2026-11-07: Table
1/S.1 (the 32 combinations, letter and figure case), 3.2 (A = start
polarity = 0, Z = stop polarity = 1), the note under Table 1 (element 1
sent first), 4.1 (figure D, who are you?), 4.2 (figure F, G, H not defined
internationally), 4.3 (figure J, audible signal), 4.4 (the shift rules;
the first combination transmitted shall be a shift), 4.7.2 (combination
32 not used during a call), Table 2 (CR, LF, the shifts and space are
"either" case). CCITT R.103 (Melbourne 1988), Blue Book text: section 1
(50 bauds, 7.5 units with a 1.5-unit stop element), 2.2, 3.3 (a telex
output releases at least 1.25 units of stop), 2.6 (start element rejected
under 0.4 unit, accepted over 0.6). The 2.1 rate tolerance is illegible in
the copy read: unchecked. 45.45 bauds and the 22 ms unit come from
amateur-radio references only (electronics-notes.com "What is RTTY", the
minimodem RTTY page): secondary.

**What hardware it uses.** The M2 core: pins, the deadline schedule
(`WAITD`), INQ and OUTQ, and the deadline-latched pin write (`SETP ... D`,
SEMANTICS 6.10), built so that UART and timer edges land on the exact
clock of their tick. The bridge also uses thread 0's bit engine in manual
mode (`SHI`, 6.9, built for the synchronous serial programs) for its UART
and LD/ST to data memory (6.11, built so that device emulators can keep a
register file) for the translation table and the queue between threads.
**What the firmware does that no hardware does:** the five-unit frame,
the 1.5-unit stop element (every shipped UART, firmware or bit engine, has
whole stop bits; here it is a deadline of 48 ticks of 1/32 unit), the ITA2
code, the shift insertion and the queue with flow control.

**The rate** is the host's: one tick is 1/32 unit, set before RUN.
TICK_INT is 16 bits (SEMANTICS 5), so a 22 ms unit (1.1 M clocks at 50
MHz) cannot be one tick; 32 ticks a unit is the smallest power of two
that fits all three common rates.

| Rate | Unit | TICK_INT, TICK_FRAC | Error |
|---|---|---|---|
| 45.45 bauds | 22 ms | 34375, 0 | exact |
| 50 bauds | 20 ms | 31250, 0 | exact |
| 75 bauds | 13.33 ms | 20833, 85 | -0.6 ppm |
| the RTL tests | 10.24 us | 16, 0 | 512 clocks |

- **`baudot_tx.loom`** (thread 0, TX = OUT0). Host words: bits 4:0 one
  combination, element 1 in bit 0 (E 0x01, T 0x10, CR 0x08, LF 0x02,
  space 0x04, FIGS 0x1B, LTRS 0x1F), sent as given: the host inserts the
  shifts (`tools.protomodels.baudot.encode` does it). Every edge is latched,
  so every element is exactly 32 ticks and, with codes queued, every stop
  exactly 48, to the clock (measured on both backends). The next code is
  taken 2 ticks before the stop ends; after an idle line a code starts on
  the second tick after it is taken, so a stop element is never shorter
  than 1.5 units (R.103 3.3 asks at least 1.25).
- **`baudot_rx.loom`** (thread 0, RX = IN0). One OUTQ word a character:
  bits 4:0 the combination, bit 8 framing error (the stop element at start
  polarity at its middle; the code is still given), bit 9 overrun. The
  shift is the host's to track (`baudot.decode`). The start edge is found
  with `WAITP` and every element sampled at its middle, within -P+12 ..
  +12 clocks (P the tick: 1/32 unit at 45.45 bauds); a start element back
  at Z at its middle is a glitch (R.103 2.6). The stop is sampled half a
  unit in, so any stop from 1 unit up is received back to back (tested 1,
  1.25, 1.5, 2); a break is one framing error. Senders 2 % fast and slow
  are received back to back (tested; the limit is about 7 %, estimated).
- **`bridge_uart_baudot.loom`**: thread 0 receives 8N1 ASCII on IN0 (8
  ticks a bit: 115200 baud is TICK_INT 54, TICK_FRAC 64), looks each byte
  up in a 128-word table and writes the codes, with a shift where the case
  changes, into a 64-entry ring in data memory; thread 1 sends the ring at
  teleprinter speed with `baudot_tx`'s timing. No host in the loop.
  - Lower case is sent as upper case. Characters with no ITA2 code are
    **dropped, not replaced**: ! " # $ % & * ; < > @ [ \ ] ^ _ ` { | } ~,
    DEL, the control codes other than CR, LF and BEL, bytes 0x80..0xFF,
    ENQ (it would be WRU and start the far end's answerback) and NUL
    (all-space). BEL is the audible signal, figure J. A UART frame with a
    framing error is dropped too.
  - The first character after start is preceded by a shift (S.1 4.4).
    After a space sent in figure case the next letter or figure gets its
    shift again: an S.1 receiver ignores the repeat and a receiver set to
    unshift-on-space (an amateur convention, not S.1) needs it, so the
    output prints the same on both.
  - The ring's HEAD and TAIL are each written by one thread; an entry is
    written before HEAD is published and read before TAIL is. A character
    takes one or two entries and goes in whole or not at all.
  - Flow control: the UART side is about 2000 times faster than 45.45
    bauds, so the bridge drives CTS_N (OUT1, low = clear to send, the sense
    of an FTDI CTS# input). Thread 0 raises it when fewer than 16 entries
    are free, thread 1 lowers it when 32 or more are; both threads write
    this pin, each only its own value, and the free count cannot cross from
    one threshold to the other in the slots between a thread's read and its
    write. A sender that stops within 8 characters loses nothing (tested
    with 120 characters at full rate); one that ignores CTS_N loses whole
    characters, and what comes out still decodes to a subsequence of the
    text (tested).

**Weaker than a dedicated teleprinter interface.** The line is a logic
level on a pin: a 20 or 60 mA current loop or an FSK modem is outside the
chip. The receiver samples once per element (no majority vote or
distortion measurement) and does not check the 1.25-unit minimum stop of
R.103 3.3, only that the stop is at Z half a unit in. The receiver does
not track the shift; the host does. The bridge has no path back from the
teleprinter to the UART (half of a full-duplex bridge), sends nothing for
the characters it drops and does not report drops.

**Timestamps (2026-11-07, Eastern):** baudot_tx first line 10:46,
assembled clean 10:48, green on both backends (see PROGRESS.md);
baudot_rx 10:48, 10:49; bridge_uart_baudot 10:49, 10:51.

**PHY-GL-SDF candidate:** `test_baudot_tx_to_model` (87 k clocks): the
claim to check at gate level is that every element and stop edge lands on
its exact tick.

## X10 powerline

### x10_tx and x10_rx: X10 powerline

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). They are also the result of a
restricted-reading trial: written from `firmware/PORTING.md`,
`docs/CAPABILITY.md`, `docs/ISA.md`, `docs/SEMANTICS.md`, the loomasm
README and the test harness only, without opening any other program.

X10 sends one bit per mains zero crossing: a 1 ms burst of 120 kHz for a
1, none for a 0. A frame is the start code 1110 (four half-cycles), then
the 4-bit house code and 5-bit key code, each bit as itself and then its
complement on the next half-cycle (22 half-cycles); every frame goes twice,
then three cycles of silence. Source: the X10 technical note "X-10
Powerline Carrier (PLC) Technology" as reproduced at kbase.x10.com; the
code tables from Wikipedia (the note's table is an image; unchecked).

**Hardware used**: the edge wait `WAITE` (generic), the conditional pin
branch `JP` (generic), the tick divider and the deadline-latched `SETP ...
D` (D-016, built for exact edges such as WS2812's). Nothing protocol
shaped: no bit-engine feature fits X10. **What firmware does that no
hardware does**: everything. x10_tx follows the zero crossings, makes the
120 kHz carrier edge by edge (its tick is the carrier's half period,
208 + 85/256 clocks at 50 MHz), sends each bit in true and complement form,
repeats the frame, keeps the silence after each pair (or not, for bright
and dim runs, bit 15 of the command), and can send each burst three times
for three-phase wiring. x10_rx samples the receive envelope a host-set
time after every zero crossing, finds the start code anywhere (111 cannot
occur in true/complement data), checks every complement pair, checks the
repeat and reports one word per pair: `status << 12 | value`, status 0
good pair, 1 complement error, 2 copies differ, 3 lone frame.

**Timing.** A burst's first rise lands 3 to 4 carrier half periods plus at
most 8 clocks after the ZC edge: under 17 us, against the note's 200 us.
Each burst is exactly 2C half periods (1 ms at C = 120), each carrier half
period exactly one tick. Measured at real scale on the model: every burst
of the start code within 200 us of its phase's zero crossing (three phases,
60 and 50 Hz), 1 ms -50/+100 us long, 120 kHz within 1 %.

**Weaker than dedicated hardware**: a real X10 interface (TW523) produces
the carrier itself; here the chip makes it, so x10_tx's thread is busy for
the whole 1 ms of each burst (that costs nothing else: the other threads
keep their slots). x10_rx relies on the TW523's envelope; it does not
demodulate 120 kHz itself, and with the real TW523 output, which is active
low by my memory (unchecked), one `JP` would invert. Neither program
detects a host configuration whose bursts overrun the half-cycle.

**Words**: 54 (x10_tx) and 65 (x10_rx), in threads 0 and 1: they fit
together, with 74 and 63 words to spare.

**Time from blank file to green**: x10_tx
10:46 to 10:47 assembled clean, x10_rx 10:47 to 10:48, both green on the
model by 10:58 (11:00 with all scenarios), green on the RTL at 11:05
(4 scenarios, 480 k clocks, 151 s). About 26 minutes from the first file
opened to green on both backends.

**PHY-GL-SDF candidate**: `test_x10_tx_sends_each_command_as_a_pair`
(two commands on a scaled 60 Hz line, every carrier edge checked to the
tick, about 130 k clocks).

## SNES and Sega game controllers

### snes_host.loom

The console side of the SNES controller port. Hardware used, and what it
was built for: the deadline-latched pin write (`SETP ... D`, SEMANTICS
6.10), built for the clock-exact bit edges of the serial transmitters, puts
every LATCH and CLOCK edge on the exact clock of its tick, so the 12 us
latch, the 6 us latch-to-clock gap and both clock halves are exact; the bit
engine's `SHI` (6.9), built for the synchronous serial programs, samples
DATA once a pulse and assembles the word MSB first (B in bit 15). What the
firmware does that no hardware does: the latch and gap, the 16-pulse frame
at a host-set clock half H (0.5 to 31.5 us; 6 us after reset, the
sources'), a polling grid with no drift (a read every 36 + 32 H + 128 N
ticks, all one chain of deadlines; N = 257 at H = 12 is 16.66 ms), and the
polarity (the wire is active low; the report is 1 = pressed). It samples on
the clock's fall, as the console does [Christy]. Not done: a 17th clock to
tell official from third-party pads, and the port's second data line.
Weaker than the console: nothing found; the console's reader is the same
kind of fixed sequencer.

Measured (model and RTL): latch 600 clocks (12 us), gap 300 (6 us), every
half exactly H ticks at H = 12 and H = 1; poll latch-to-latch exactly 8100
clocks at H = 1, N = 2.

A finding on the deadline checker (tools, not a divergence). The checker
proves that each `WAITD` is on time; an *exact* staged edge needs more, that
the staged `SETP` commits before the tick it lands on (6.10 rule 1;
otherwise rule 2 writes it at the `WAITD`'s commit, up to 3 clocks late).
The first version had the latch rise five slots after the poll grid's
`WAITD UNIT`: proved with 1 clock of slack, and measured 2 clocks late on
every polled latch after the first (8102 instead of 8100 latch to latch).
Moving the staged `SETP` to the second slot fixed it; both hosts now keep
every staged `SETP` within four slots of the `WAITD` before it, which is
exact for TK >= 22. A checker rule for this (staged write to its landing
deadline must leave the tick) would have caught it statically.

### snes_pad.loom

The pad side: the 4021-type shift register of an SNES pad. Hardware used:
the bit engine's shift register (`LDSR`, `SHO`, 6.9), built for the
synchronous serial programs, is the 4021: `LDSR` is the parallel load at the
latch, `SHO` the shift at each clock rise, and the 0 that comes in behind
the 16 bits is the 4021's grounded serial input (after 16 clocks DATA stays
low, which is what official pads give [nesdev]); the timed waits (`WAITP
... T`, 6.4), built for the receivers' timeouts, make every level a wait
with a deadline (100 us), so a console that stops in the middle cannot hang
it. What the firmware does that no hardware does: the latch-and-shift
sequence following the console's lines, the button word from the host, the
recovery from a cut-short read. Weaker than a real pad: a 4021 changes DATA
tens of ns after the clock rise (from memory, unchecked); this program
changes it 7 to 15 clocks (0.14 to 0.3 us at 50 MHz) after it (synchroniser,
slot grid, one `SHO`, the output register), measured on the pins. The
console samples a half period later (6 us in the sources, 0.5 us at the
fastest), so the program serves clock halves down to about 0.32 us. The
parallel load happens once, at the latch's rise.

### sega6_host.loom

The console side of the Mega Drive / Genesis control port: no clock at all.
Hardware used: the pin groups (`IN` with `INGRP`, 6.3), built so that one
slot reads several pins, take the six lines in one instruction, in the
same clock, as the console's bus read does; the deadline-latched pin write
(6.10) puts every TH edge on its tick, so the settle time before each read
(S = 4 ticks, 2 us; the sources say only "a few nop" on a 7.67 MHz 68000,
and that six-button pads are pickier: our figure, unchecked) is exact. What
the firmware does that no hardware does: the TH sequence of the six-button
cycle (four pulses; the third low is the six-button ID, D3:D0 = 0000, the
fourth high carries X Y Z Mode), the detection of a pad (D3:D2 low with TH
low) and of a six-button pad, the guard of 2.05 ms after every read so the
pad's counter has reset before the next one (the sources put the reset
between 1.07 and about 1.6 ms), the report and its polarity. READ3 does the
one-pulse read of a three-button game. Polling: a read every 37 + 128 N
ticks (N >= 32, the guard). Measured: every TH edge 125 clocks (2.5 us)
from the last, exact; the poll grid exact.

### sega6_pad.loom

The pad side: the six-button pad's multiplexer and TH counter. Hardware
used: the pin groups (`OUT` with `OUTGRP`, 6.3) change the six lines in one
slot, as the pad's multiplexer switches them together; the timed waits
(`WAITP ... T`, 6.4), with `TD` stepped on an absolute grid by `CSRW TD`,
are the counter's reset timer, exact to the tick (1500 ticks of 1 us from
the slot that saw the last edge). What the firmware does that no hardware
does: the multiplexer table, the counter of TH falls (frozen at 5), the
1.5 ms reset, the three-button mode (bit 15 of the host word) and the
buttons from the host. Weaker than a real pad: its lines change up to 45
clocks (0.3 to 0.9 us) after a TH edge, where a 74HC157-class multiplexer
(from memory, unchecked) takes tens of ns. A console that reads less than
1 us after its TH write reads the old phase; the tests read 46 clocks
(0.92 us) after each edge and pass. Measured against the reset: a 1.45 ms
pause keeps the counter, a 1.55 ms pause resets it.

## EM4100 RFID

### em4100_tag.loom and em4100_reader.loom: EM4100 125 kHz RFID

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). The EM4100 (EM Microelectronic,
data sheet copyright 2004) is the read-only 125 kHz tag of most access
cards and pet tags: powered and clocked by the reader's field, it sends a
64-bit frame for ever, nine 1s, ten rows of four data bits each with an
even parity, four even column parities and a stop 0, Manchester coded at
64 (or 32) field periods a bit, with "Modulator control" low (the load
switch on) for the low half of each bit (data sheet p. 5 and Fig. 6). Both
programs are logic level: the bench wires the reader's field clock to the
tag's RF input and the tag's MOD output to the reader's DEMOD input,
standing in for the coil, the load switch and the envelope detector.

What makes it unusual for Loom: **the tag has no clock of its own.** Every
other program times its bits with the deadline timebase; the tag never
uses it (no `SETD`, no `WAITD`, and so no deadline pair for the checker to
prove). It counts field cycles with `WAITP RF, 0; WAITP RF, 1; DJNZ`,
level waits rather than `WAITE`, so that a field edge arriving while the
thread is busy is not lost. Its bit time is whatever the field makes it,
which is what the 2 % tests show: the half-bits stay 16 field cycles long
and so come out 2 % long or short in clocks.

Hardware reused: the bit engine's Manchester encoder and decoder (`ENC =
2`, SEMANTICS 6.9.1), built for 10 Mbit/s IEEE 802.3 Manchester, the target
D-029 cut (the EM4100's code is the same convention: a 1 is low then
high); the deadline-latched pin write (6.10), built for clock-exact edges
in the bit-banged protocols, here as a jitter-free 125 kHz clock
generator; the tick restart on a `TICK_INT` write (SEMANTICS 4), built for
the UART, CAN and Manchester receivers, to time each DEMOD level from its
own edge and then to put the bit grid on the middle of a bit; `PAR` for
the row parities; the engine's `CNT` and `Z` as the bit counter.

What the firmware does that no hardware does: in the tag, the frame built
from a 40-bit ID (header, ten row parities, four column parities, stop
bit), the division of the field by 32 or 16 per half-bit, the word reload
in the second half of each word's last bit (after the bit has left `SR`)
so that the frame never pauses, and the repetition; in the reader, the bit
phase found from the pulse lengths (a level a whole bit long always ends
in the middle of a bit), the header, every parity check, the stop bit, the
assembly of the ID and the report.

- **Tag host words** (push to INQ[2], read once after RUN): word 0 bits
  7:0 ID[39:32] and bit 8 = RF/32; word 1 ID[31:16]; word 2 ID[15:0]. D00
  (the first data bit sent) is ID[39]. Building the frame takes about
  4,000 clocks (under 4,200 measured on the model); MOD stays 1 (no load) until the first half-bit.
- **Reader rate** (host writes before RUN): thread 0 `TICK_INT` = P, half
  the field period (200: 125.000 kHz at 50 MHz, error 0 against the chip
  clock; `TICK_FRAC` gives any other field to 1/256 clock); thread 1
  `TICK_INT` = N * P, a quarter bit (N = 32 for RF/64, 16 for RF/32).
- **Reader results** (OUTQ[1]): status 0 and three words ID[39:32],
  ID[31:16], ID[15:0]; or one nonzero status: bit 0 a row parity (bits 7:4
  the row), bit 1 the column parities, bit 2 the stop bit, bit 3 a bit with
  no mid-bit transition after the header. Checks stop at the first
  failure; the reader then hunts for the next frame.
- **Timing, tag**: every MOD edge lands 12 to 15 clocks after the field
  rise that ends a half-bit's count (SEMANTICS 2 and 3); the tests hold
  every edge to the field's half-bit grid and to that window. The field
  period must be at least 24 clocks: the longest path from a completed
  `WAITP RF, 1` back to `WAITP RF, 0` is five slots. Measured on the
  model: 24 to 28 followed; 21 to 23 slip one field cycle; 20 and less
  break the frame.
- **Timing, reader**: each `RF_CLK` edge is a staged write on its tick, so
  every half period is exactly P clocks (the tests check every edge). The
  latch needs the `WAITD` that sets an edge's deadline to commit by that
  tick: three slots after a completion up to 3 clocks late, so P >= 17, and
  the program declares 20. The checker proves the 3-slot interval already
  at P = 16 (12 clocks), but that proves the `WAITD`, not the staged edge:
  at P = 15 the model shows a one-clock dither, and at 16 the edges are
  exact only for some phases of the host's `TICK_INT` write. This is a
  finding about the checker, not a bug: it has no notion of a staged edge.
  The decoder's pairs are proved at a quarter bit of 256 clocks or more,
  worst slack 420 clocks.
- **Weaker than a dedicated reader or tag**: DEMOD is a clean logic level
  (no envelope detector, no noise filter); the reader synchronises once per
  frame and does not re-time inside it, which is sound only because it
  makes the field itself; one frame is read and reported at a time (OUTQ
  holds one good report). The tag needs the host for its ID (a real EM4100
  is laser programmed), its MOD lags the field by 12 to 15 clocks, and it
  needs a field of at most about 2 MHz at 50 MHz (24 clocks a period);
  125 kHz is 400. Biphase and PSK versions are not done (the decoder would
  need firmware biphase: ENC has no biphase mode).
- **Memory**: the tag is 97 words in thread 2's quarter; the reader 7
  words in thread 0's and 92 in thread 1's, so all three threads load
  together (the one-chip test does).

### PHY-GL-SDF candidate

`test_em4100_tag_and_reader_on_one_chip_rate_32`: both programs, the
latched field clock, the Manchester encoder and decoder and the tick
restart in one run: 226,000 clocks (4.52 ms simulated, 71 s in Icarus on 2026-11-07).

## AX.25 packet radio

### ax25_tx.loom and ax25_rx.loom: AX.25 packet radio over Bell 202 AFSK

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). AX.25 is the link layer of
amateur packet radio and APRS; at 1200 bit/s it goes over Bell 202 tones
with NRZI. It is a stack, and the point here is that Loom runs the stack:
UI frame, FCS, HDLC zero-bit insertion and flags, NRZI, and
phase-continuous AFSK, all at once, on the shipped techniques of
`hdlc_loopback.loom` and `bell202_mod.loom` / `bell202_demod.loom`.

**Hardware used, and what it was built for.** The bit engine's NRZI
encoder (built for USB) and CRC unit (built for USB, CAN and CRC-8; here
the FCS-16), LD/ST (built for the EEPROM and USB programs: the frame
buffer), the PIN_OUT view of the OUT pins (pin indices 16..21: one thread
reads the line another drives), the shared flags (thread handshakes: the
two transmit threads start their ticks one clock apart), the fractional
tick and the deadline-latched pin write (UART rates and clock-exact
edges: the tones), WAITE and NOW (the receiver's zero-crossing timer), and
on receive the shift register, bit counter and CRC unit fed by SHI from the
PIN_OUT view of RXD. **What the firmware does that no hardware does:** the
AX.25 address field (callsign octets shifted left one bit, the extension
bit on the last), the UI control and PID octets, HDLC's 0-after-five-1s
stuffing and its removal (the engine's stuffing knows USB's and CAN's
rules), flags and aborts, NRZI decoding on receive, the AFSK oscillator,
the tone discriminator and the bit clock.

**How the layers are split, and why.**

- Transmit is two threads joined by one wire, LINE (OUT1), as a TNC is
  joined to a modem. Thread 0 is `hdlc_loopback.loom`'s transmitter at
  132 ticks a bit: it drives an NRZI line. Thread 1 is `bell202_mod.loom`'s
  numerically controlled oscillator with its bit source replaced: once a
  tick it reads LINE through the PIN_OUT view and sends mark while LINE is
  high, space while it is low. Because AX.25's AFSK sends a 0 as a change
  of tone, NRZI already made the tone sequence: the modem needs no bit
  clock and knows nothing of frames. The split is forced by registers (a
  thread has eight; the oscillator holds four every tick, the framer needs
  all eight at a bit boundary) and is what keeps each layer the proved
  program it was. The race between the threads is designed out: an SFLAGS
  handshake makes both rewrite TICK_INT in a fixed slot order, so thread
  1's tick is always one clock after thread 0's, thread 0's edge is
  visible by 9 clocks after its tick and thread 1 reads LINE 13 or more
  clocks after it; every tone change falls on the same tick of its bit.
- Receive is one thread: `bell202_demod.loom`'s zero-crossing DPLL with
  the 8N1 framing replaced by NRZI, flag, abort and stuff-bit logic. It is
  edge-driven with no deadline, so the link layer fits in the time
  between two crossings, and it fits in 119 words because the bit engine
  holds the octet, its bit count and the CRC: each data bit is written to
  RXD and shifted in from there with SHI. A good frame's CRC is checked
  as 0xD0F9, which is the FCS-16 good residue 0x1D0F after the six flag
  bits 0 1 1 1 1 1 that went in before the flag was recognised, with CNT
  at 2 (whole octets).

**Host interface.** Transmit, INQ[0]: a command {n information octets,
0..240}, 7 words of the 14 address octets before the shift (callsigns
space-padded, SSID octets as `C << 6 | 0x30 | SSID`), then (n+1)/2 words
of information; control 0x03 and PID 0xF0 are added. Idle is flags back
to back (AX.25 2.2 3.11). Receive, OUTQ[3]: one word per octet (the FCS
octets included), then a report {bit 15, bad FCS 14, not octet-aligned 13,
abort 12, count 11:0}.

**Where it is weaker than a TNC.** No carrier or PTT control (the tones
never stop); two addresses only on transmit (no digipeater path; the
receiver takes any number); the receiver does no address filtering and
leaves AX.25 2.2 3.9's 136-bit minimum to the host; a PUSH blocks while
OUTQ is full, so the host drains within four octets (27 ms); the receiver
is a zero-crossing detector, so it needs the band-pass and limiter a
radio's audio needs anyway, and has no de-emphasis or twist handling. The
logic-level square wave needs an external low-pass to become a sine.

**Timing measured against the specifications** (test module docstring):
every steady half-period within one clock of 1/2400 s and 1/4400 s (far
inside +-1 %), every edge within two clocks of the ideal
continuous-phase wave on one bit grid, the bits between the flags exactly
the zero-bit insertion of AX.25 2.2 3.6, and the FCS octets those of ISO
3309 (the model's CRC gives the CRC-16/X-25 check value 0x906E).
The schedule is proved for a 44-clock tick; at 44 the staged SETPs can
fall under SEMANTICS 6.10 rule 2 and land up to 4 clocks late (seen on
the model during development), and from 46 clocks they are exact, so the
RTL board uses 48.

**Tests** (`tools/tests/test_fw_ax25.py`): the RTL runs
`test_ax25_loopback_short_frame` (the shortest UI frame, transmitted by
threads 0 and 1 and received by thread 3 over a wire, about 1.4 M clocks),
which is also the **PHY-GL-SDF candidate**. Model only: a frame whose
information is full of 1s (stuffing), idle flags at 50 MHz, the receiver
at +-1 % with jitter, a bad FCS with a shared flag, and an abort; and three
checks of the references alone (FCS check value and AX.25 2.2 figure 3.5's
address octets, an ideal round trip, and that the checks can fail).

**Wall clock (2026-11-07, Eastern).** ax25_tx.loom: first line 10:49,
assembled clean 10:53, green on both backends 11:21 (model 11:20, RTL
11:21). ax25_rx.loom: first
line 10:54, assembled clean 10:55, green on both backends 11:21 (the same
RTL scenario receives). RTL scenario: 1.44 M clocks, 508 s of Icarus on a
shared laptop.

## POCSAG paging

### pocsag_tx.loom and pocsag_rx.loom: POCSAG pager transmitter and decoder

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): POCSAG (ITU-R M.584-2 Annex 1,
"Radio-paging code No. 1") is in no design document. It is NRZ at 512 or
1200 bit/s (M.539-3 4.3, +-1e-5), a preamble of at least 576 reversals,
then batches of a sync codeword and 16 codewords; every 32-bit codeword is
a BCH(31,21) block plus an even parity bit. The pins are logic-level
baseband: what an FSK transmitter's data input takes and a receiver's
data slicer gives (the modulator, not Loom, puts a 1 on the negative
shift).

**Can the CRC engine do the BCH code? Yes, unchanged.** A BCH(31,21)
generator is a polynomial divisor exactly as a CRC's is: M.584-2 1.4 takes
the 21 information bits as the coefficients of x^30..x^10, divides by
g(x) = x^10 + x^9 + x^8 + x^6 + x^5 + x^3 + 1 and sends the remainder.
The CRC unit's update (SEMANTICS 6.9) is
`fb = CRC[15] ^ x; CRC <= {CRC[14:0], 0} ^ (fb ? CRC_POLY : 0)`, an
MSB-first division with the polynomial left-aligned, for any width up to
16. With g's low ten coefficients, 0b11_0110_1001 = 0x369, aligned to
CRC_POLY = 0x369 << 6 = 0xDA40 and CRC_INIT = 0, shifting n bits through
it leaves (message x^10) mod g in CRC[15:6] and zeros in CRC[5:0]:

- transmitter: 21 bits in, CRC[15:6] = the check bits 22-31 (STCRC, shift
  right 5, OR into the low half);
- receiver: all 32 received bits go through it as SHI samples them, so
  the remainder is (R x^10) mod g with R = C x + p (C the 31-bit block, p
  the parity bit); since x^10 mod g = 0x369, XOR-ing 0xDA40 back out when
  p = 1 leaves (C x^11) mod g, which is 0 exactly when C is a codeword
  (x is prime to g). One error t bits before the end of the block gives
  x^(11+t) mod g, and since x has order 31 modulo g those 31 values are
  distinct, so the syndrome locates a single error.

The engine was built for CRC-5 (USB), CRC-16 and CAN's CRC-15; nothing in
it is specific to CRCs, and the 10-bit BCH code fits as a "CRC-10" with a
non-CRC polynomial.

**pocsag_tx.loom** (thread 0) takes a page from INQ[0] (RIC[15:0]; n,
function bits and RIC[20:16]; then the 4-bit numeric characters, four to a
word, first in bits 3:0) and, before it keys the transmitter, encodes it
into data memory: the address codeword (flag 0, RIC[20:3], the function
bits) and up to eight message codewords (5 characters each, each
character least significant bit first, the last padded with spaces, 2.1).
For each, SHO shifts the 21 information bits through the CRC unit to no
pin (BE_PINS.out = 13, a non-pad index), STCRC gives the check bits and
PAR the even parity. Then TXEN goes up on a tick, one bit later the
preamble (cfg, default 576 bits), then batches: sync, idle up to the first
codeword of frame RIC & 7, the address, the message codewords straight on
(past a sync codeword if the batch ends), idle to the end of the batch,
with at least one idle after the message; TXEN falls at the end of the
last bit. A tick is half a bit (TICK_INT is 16 bits: 50 MHz / 512 bit/s
is 97 656.25 clocks, so a whole-bit tick does not fit) and every edge is a
deadline-latched `SETP TXD, v, D` (6.10), so every bit is exactly two
ticks to the clock: at 50 MHz, 48828 + 32/256 for 512 bit/s (exact) and
20833 + 85/256 for 1200 bit/s (6e-8 slow). The next codeword is chosen in the
last bit time of the one before; the analysis proves it fits at 64 clocks
a tick (128 clocks a bit, a 65.5 kHz clock at 512 bit/s).

**pocsag_rx.loom** (thread 2) recovers the clock from the data: a tick is
1/16 of a bit; after each sample the thread does that bit's work, then
from 6/16 of a bit on waits for an edge with `WAITE RXD, ANY, T`. An edge
restarts the tick grid (CSRR/CSRW TICK_INT, SEMANTICS 4, the UART
receiver's start-bit idiom) and puts the next sample 8 ticks later; with no
edge the deadline is the sample one bit after the last. SHI samples, keeps
the last 16 bits in SR and divides the codeword by g in the same slot. The
sync codeword is searched bit by bit over a 32-bit window (r1:r0); then
16 codewords and the next sync, or the search starts again. Each codeword
is judged while the next arrives, the work spread over its bits so that
no bit's share exceeds the proved 6/16 of a bit: bit 1 the syndrome and
parity, bits 2-12 the single-error search (three candidate syndromes a
bit, 33 >= 31), bit 13 the verdict, bit 14 the address match (RIC[20:6],
RIC[5:3] and the frame), bits 15-31 the report. A report is two OUTQ
words: the corrected codeword's bits 1-16, then bits 17-21 with a status
(position, overflow, kind, corrected) where the check bits were. Kinds:
1 our address, 2 a message codeword after it, 3 an indecipherable
codeword inside our message. A message ends at the next address or idle
codeword or a lost sync.

What the firmware does that no hardware does: the codeword layout and the
numeric packing, the preamble and the batch and frame structure, idle
fill, the key line, the clock recovery (NRZ has no start bits), the sync
search, the error search, the address match in the pager's own frame,
and the message rules.

Where a dedicated decoder would be better, honestly:

- **Memory.** 202 + 242 words: the two fill the 512-word build together
  (threads 0 and 2; 1 and 3 must not be started). Nothing else fits beside
  them. A first version that did the work bit by bit on the air did not
  fit at all.
- **Sync errors.** The sync codeword must match exactly, in the search and
  at every batch boundary; pager ICs accept one or two bit errors in it.
- **Correction latency and depth.** One error per codeword, found during
  the next codeword, so a report is about half a codeword (31 ms at 512
  bit/s) late. Two errors are detected (non-zero syndrome with even
  parity, or no match), not corrected.
- **Host contract.** OUTQ holds two reports; a full OUTQ drops a report
  and flags the next. The host pops a report's two words together.
- **Minimum clocks.** 128 clocks a bit for the transmitter, 512 for the
  receiver (its per-bit work at tick 32). At 50 MHz that is far inside:
  97 656 clocks a bit at 512 bit/s.
- Numeric pages only: the transmitter pads with numeric spaces, so a
  7-bit alphanumeric page (2.2) would need a host-packed bit stream and a
  different pad.

Timing measured on the pins (tests below), against M.539-3 4.3: at 131.072
kHz and TICK 128 every edge is on the 256-clock grid with zero error and
the bit time is exact (0 against the 1e-5 window); with fractional ticks
at 1 MHz every edge is within one clock of the programmed grid and the
rate within 1e-5 of nominal (512: exact; 1200: 3.1e-6 slow). The key line
rises exactly one bit before the first preamble bit and falls exactly at
the end of the last bit.

**PHY-GL-SDF candidate**: `test_pocsag_tx_to_model_decoder` (147 k
clocks with the 32-bit preamble; every edge must land on the 256-clock
grid, so a timing-annotated netlist that moved a latched edge would show).

### Tests (tools/tests/test_fw_pocsag.py)

| Scenario | Backends | What it checks |
|---|---|---|
| `test_pocsag_tx_to_model_decoder` | model, RTL (35 s) | bit-exact page, zero-error 256-clock grid, key one bit early |
| `test_pocsag_rx_from_model_encoder` | model, RTL (58 s) | address + 2 message codewords, one data-bit and one parity-bit error corrected |
| `test_pocsag_tx_and_rx_together` | model, RTL (89 s) | OUT0 wired to IN0, threads 0 and 2 |
| `test_pocsag_tx_full_preamble_across_batches` | model only | 576-bit preamble, frame 7, message past a sync |
| `test_pocsag_tx_rate_fractional_tick[512, 1200]` | model only | 1 MHz board, edges within 1 clock, rate within 1e-5 |
| `test_pocsag_tx_tone_only_and_long_message` | model only | n = 0; 45 characters, 40 sent, all popped |
| `test_pocsag_rx_corrects_every_bit_position[0..3]` | model only | a single error in each of the 32 positions |
| `test_pocsag_rx_two_errors_other_pagers_and_frames` | model only | kind 3, other RIC, wrong frame, stray message |
| `test_pocsag_rx_full_preamble_across_batches` | model only | message reported across a batch boundary |
| `test_pocsag_rx_rate_offset[-0.5 %, +0.5 %]` | model only | clock recovery at 500 x the tolerance |
| `test_pocsag_rx_overflow_is_reported` | model only | OUTQ full: whole reports only, overflow flagged |

Model: 16 passed in 166 s. RTL (`LOOM_FW_ONLY=test_fw_pocsag`): 3 passed in
182 s wall clock. The RTL preamble is shortened to 32 bits (the standard
asks for 576); the model runs the full preamble.

## HUB75 LED matrix

### hub75.loom: HUB75 RGB LED matrix panel driver

- **Written** 2026-11-07, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): the HUB75 connector of the
  common RGB LED matrix panels, which have no standard. Hardware reused:
  the deadline-latched pin write (SEMANTICS 6.10, D-016), built for
  clock-exact UART and WS2812 edges, here staging both OE edges of every
  bit plane so that each plane is lit for exactly its weight; `LD`/`ST` on
  the instruction memory (6.11, D-027), built for the 24C02 emulation, here
  a 384-word frame buffer; the barrel and the shared flags, so one thread
  shifts the next plane while the other keeps the current one lit; and a
  seven-pin `OUT` group, six colour bits and CLK low in one write. No
  hardware knows the panel: the row scan, the bit-plane schedule
  (binary-coded modulation), the blanking around every address and latch
  change and the tear-free host update are firmware. No bit engine.
- **What it does**: refreshes a 32 x 16 panel at 1/8 scan (rows r and r + 8
  lit together, r on A B C) from the frame buffer, 3 bits per colour (8
  levels, 512 colours), forever. For each (row pair, plane) unit, thread 0
  clocks 32 columns of 6 bits in (CLK rising, column 31 first) and sets
  shared flag 0; thread 1, with OE high, sets the address, pulses LAT,
  sets flag 1 so thread 0 starts the next unit, and lights the panel from a
  deadline 2 ticks on (`SETP OE, 0, D`; `SETD 2`) to one `W0 x 2^p` ticks
  later (`SETP OE, 1, D`; `WAITD W_p`). The image carries a test pattern
  (red = x/4, green = y/2, blue = 7 - x/4); the host may load its own.
- **Frame buffer**: 24 units of 16 words, unit 3r + p; word k holds
  columns 31 - 2k (bits 5:0, R1 G1 B1 R2 G2 B2) and 30 - 2k (bits 13:8),
  bit p of each level; bits 7:6 and 15:14 are 0. Logical word a is at
  0x030 + a, plus 0x20 from 0x080 on (thread 1's code is in the way).
- **Host words** (optional, INQ[0], two per update): the logical address
  (0..383, larger ones dropped with their word), then the word (masked to
  0x3F3F). Thread 0 stores it only between two units, so no bit plane is
  ever torn: every latched unit is the frame buffer as it stood after
  some prefix of the updates (the test checks exactly that). An update
  lands within one plane and a gap, at most 2,624 clocks. Nothing comes
  back on OUTQ.
- **Rate**: thread 1 sets its own tick (16 clocks; the host must not set
  it). Everything scales with the clock: at 50 MHz the planes are 12.8,
  25.6 and 51.2 us, OE is high 64 clocks (1.28 us) between planes, a row
  pair is 4,672 clocks and a frame 37,376 (1.34 kHz, lit 95.9 % of the
  time). hzeller's rpi-rgb-led-matrix README calls under 80 to 100 Hz
  flicker and its wiring.md quotes about 140 Hz for its own (secondary).
- **Why three planes**: memory, not time. 384 words of frame buffer plus
  73 of code fill 457 of the 512; a fourth plane alone would be 512 words.
  Time would allow more: a fourth plane would make a frame 8 x (15 x 640 +
  4 x 64) = 78,848 clocks (634 Hz at 50 MHz), a fifth 161,280 (310 Hz).
- **Memory**: thread 0 47 words at 0x000, thread 1 26 at 0x080, the frame
  buffer 384; threads 2 and 3 must not be started (their reset vectors hold
  frame buffer, as the listing says). Not combinable with other programs.
- **Measured** (model, one frame and two, from the panel model's pins):
  each plane lit exactly 640, 1280 and 2560 clocks; OE high 64 clocks
  between planes, the first OE low 693 clocks after RUN; LAT fall to OE
  low 28 to 40 clocks; against TLC5916 7.9 (minimums in brackets): CLK
  high and low at least 80 ns (20), SDI setup 80 ns (3), hold 400 ns (2),
  LE pulse 80 ns (20), last CLK to LE 580 ns (15), LE to next CLK 700 ns
  (15), OE low at least 12.8 us (0.5), CLK period at least 240 ns (33 at
  30 MHz); nothing lit while A B C or LAT change. On the RTL the same for
  row pair 0 (three planes).
- **Weaker than a dedicated controller**: three planes, not 8 to 12, so
  no gamma (levels are linear in on-time); one 32 x 16 panel, no chain
  (more memory, not more time); CLK about 2.8 MHz within a unit at 50 MHz,
  where FPGA drivers run 10 to 25 MHz; a host update waits for the second
  word of its pair and darkens the panel if it is late.
- **Sources**: TI TLC5916 data sheet, SLVS695D (revised January 2015),
  section 6 Pin Functions (CLK shifts on the rising edge; LE transparent
  while high, latched when it goes low; OE low enables the outputs) and
  section 7.9 Timing Requirements. The panels' own drivers (ICN2037,
  MBI5124) could not be read: unchecked. Secondary: Adafruit, "32x16 and
  32x32 RGB LED Matrix", How the Matrix Works (8 interleaved sections, line
  n with line n + 8, A B C, 192 bits per section); H. Zeller,
  rpi-rgb-led-matrix wiring.md (the signal names, D only for 32 rows,
  strobe = LAT, OE- active low).
- **PHY-GL-SDF candidate**: `test_hub75_one_row_pair`, which runs on the
  RTL: three latches and three exact OE pulses, every CLK/LAT/OE interval
  checked.

## VGA video timing

### VGA: vga_sync.loom and vga_bars.loom

- **Written** 2026-11-07, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): VGA 640x480 at 60 Hz, VESA
  DMT ID 04h. Hardware reused: the deadline-latched pin write (`SETP pin,
  v, D`, SEMANTICS 6.10), built for clock-exact serial edges (`ws2812`,
  DShot), here putting every HSYNC and VSYNC edge on the exact clock; `OUT`
  through an `OUTGRP` group (6.3), built for parallel buses, here writing
  six colour pins in one slot; `LD` from the instruction memory (slice B,
  6.11), built for device tables, here holding the patterns; one FIFO word
  to pick the pattern. No hardware knows video: the 800-pixel line, the
  525-line frame, the porches, the negative sync polarity and the picture
  are all firmware.
- **Pins**: a TinyVGA Pmod. The Tiny Tapeout pinout ("VGA Output") puts it
  on `uo_out[0..7]` = R1 G1 B1 VSYNC R0 G0 B0 HSYNC, but Loom's
  `uo_out[6]` and `[7]` are `HOST_IRQ` and `HOST_MISO`, so on Loom the
  Pmod plugs into the **uio (bidirectional) header** instead, same bit
  order: BIDIR0 = R1 ... BIDIR7 = HSYNC, all driven push-pull. A judge
  with a TinyVGA must use the uio Pmod socket, not the output one. The
  colour words depend on that order, so the pins cannot be moved with
  `--pin` (vga_sync's DE can).
- **What they do**: `vga_sync` makes HSYNC and VSYNC, holds the six colour
  pins at 0 (black, so a monitor locks and shows black), and drives DE
  (display enable, high in the active area) on OUT0 for a scope, a logic
  analyser or a second board. `vga_bars` makes the same sync and a
  picture: pattern 0 the eight full-intensity colour bars (white, yellow,
  cyan, green, magenta, red, blue, black), 1 an 8 x 8 checkerboard of
  80 px x 60 lines, 2 the four levels of grey, red, green and blue (every
  step of the Pmod's 2-bit resistor DACs), 3 a white field (the edges of
  the picture, for the monitor's position and size).
- **Host**: `vga_sync` needs nothing. `vga_bars` takes one INQ[0] word,
  the pattern in bits 1:0, at most one a frame, at the end of the
  vertical blanking (a non-blocking `WAITB INQ_NE, T`), and keeps the last
  pattern; pattern 0 until a word arrives. Nothing comes back. The
  programs set their own tick (one clock): the host must not set
  `TICK_INT`.
- **Timing** at 50 MHz against DMT page 21 (one DMT pixel = 1.986 clocks),
  counted from S, the start of the active area:

  | | DMT | here | |
  |---|---|---|---|
  | line | 800 px, 31.778 us | 1588 clocks, 31.760 us | -0.056 %, inside the +-0.5 % pixel-clock tolerance |
  | active | 640 px | 1270 clocks (colour S .. S + 1268) | |
  | front porch | 8 border + 8 = 16 px | 32 clocks (16.1 px) | |
  | HSYNC | 96 px, negative | 191 clocks low (96.2 px), exact | |
  | back porch | 40 + 8 border = 48 px | 95 clocks (47.8 px) | |
  | frame | 525 lines, 59.940 Hz | 525 lines, 59.97 Hz | |
  | vertical | 480, 8 + 2, 2 (negative), 25 + 8 lines | 480, 10, 2, 33 | VSYNC edges exactly at S |

  1589 clocks would be closer (31.780 us, +0.007 %); 1588 was chosen
  because it is a multiple of the 4-clock slot, so every line has the same
  slot phase and is identical to the clock: no line-to-line shimmer of the
  colour edges. The frame starts with the 45 blanking lines.
- **Horizontal resolution** (the brief's question). A colour change is an
  `OUT`, one slot, and a thread's slots come every 4 clocks, so a colour
  edge can only sit on a 4-clock grid: **2.01 DMT pixels, 317 columns in
  the 640-pixel window** at the very best, a straight run of `OUT`s from
  registers (8 registers, so only short runs). Fetching each colour from
  memory (`LD`, two slots, then `OUT`) is 12 clocks a column, **about 106
  columns**. `vga_bars` needs eight bars of 156 or 160 clocks. With
  `SETD 7` the line start S falls on the pad grid (the header has the
  SEMANTICS 2 and 4 arithmetic), so every colour edge lands exactly at
  S + 0, 160, 316, 476, 636, 792, 952, 1112 and black at S + 1268: pixels
  0, 80.6, 159.2, 239.8, 320.4, 399.0, 479.6, 560.2 and 638.8, all within
  0.8 px of 80 i, the nearest points of the grid. Vertical resolution is
  the full 480 lines.
- **Memory**: `vga_sync` 49 words of thread 0's quarter. `vga_bars` 83
  words of thread 0's quarter (0x000 .. 0x052) and 64 words of tables at
  0x0C0 .. 0x0FF, the top of thread 1's quarter, so a program beside it on
  thread 1 has 64 words (0x080 .. 0x0BF); threads 2 and 3 are free.
- **Weaker than a video chip**: colour changes at most once a slot (4
  clocks, 2 px) and in practice once every few slots, so pictures are
  coarse blocks (about 106 columns from memory) and 2 bits a channel; no
  frame buffer (the 512-word memory holds 64 words of patterns); one
  thread is busy for the whole frame (the other three are free, but a
  second program shares the slots, not the clock, so the picture is
  unaffected). The pattern changes only between frames. The line is tied
  to a 50 MHz clock.
- **Tests** (`tools/tests/test_fw_vga.py`, `tools.protomodels.vga`): the
  monitor model locks an 800-pixel line to HSYNC, times every edge
  against DMT, samples each pixel's centre and flags any colour in the
  blanking. On the RTL: `test_vga_sync_vsync_and_display_enable` (47
  lines: every line period, HSYNC 191 clocks, VSYNC 2 lines low at a line
  start, DE exact from S to S + 1268) and
  `test_vga_bars_first_two_active_rows` (48 lines: rows 0 and 1, every
  colour edge on its clock). Model only (a frame is 834 k clocks, over two
  minutes of Icarus): the whole 480-row frame and the 525-line frame
  period, a pattern word pushed mid-frame taking effect on the next frame
  only, and the first 120 rows of patterns 1, 2 and 3.
- **PHY-GL-SDF candidate**: `test_vga_sync_vsync_and_display_enable`
  (about 92 k clocks with the load; every HSYNC, VSYNC and DE edge is
  checked to the clock, so a timing-annotated netlist that moved one
  would fail it).

## LEGO Power Functions IR

### lego_pf_tx.loom: LEGO Power Functions infrared transmitter

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): no design document names LEGO
Power Functions. Nothing in Loom was built for infrared. The program makes
the 38 kHz carrier itself, as `ir_nec_tx` does, with the deadline-latched
pin write (`SETP pin, v, D`, SEMANTICS 6.10, D-016), built so that WS2812
pulses land on the exact clock, and the fractional tick divider
(TICK_FRAC, SEMANTICS 4), built for UART rates. Power Functions codes a bit
in the time from one six-cycle mark to the next; that is one `WAITD` after
the same burst subroutine NEC uses. What the firmware does that no hardware
does: the carrier, the pulse-distance code, the LRC, the five copies spaced
by the channel, the hold stream and the pre-emption.

- **Output**: LED = OUT0, push-pull, high = LED on, through a transistor;
  idle low.
- **Commands** (push thread 0), one word: bits 15:4 nibbles 1..3 exactly as
  sent (the host owns the toggle, because combo PWM mode has no toggle
  bit); bits 3:0 are replaced by the LRC; bit 0 is HOLD (after the fifth
  copy, go on at the last spacing until the next word: a key held down).
  Nothing is pushed to OUTQ.
- **Wire format** (LEGO "Power Functions RC" v1.20, sections "Encoding" and
  "Protocol"): a mark is six 38 kHz cycles; a bit is timed mark start to
  mark start: 16 cycles (421 us) low, 27 (711 us) high, 45 (1184 us) the
  start and stop bits; 16 bits most significant first, the LRC last
  (0xF xor the three nibbles). Every mark start is on the exact carrier
  grid.
- **Copies** (section "Transmitting Messages"), tm = 16 ms = 608 carrier
  cycles exactly, Ch = 1..4: the first copy (4 - Ch) tm after the word
  (plus 4 cycles of set-up), the next two 5 tm start to start, the last two
  (6 + 2 Ch) tm. A word queued meanwhile is tested LEAD ticks (70 us) before
  each later copy: it ends the sequence there and its own first delay
  starts; the first copy of every word always goes out. After the fifth
  copy without HOLD the program waits out the stop bit and takes the next
  word.
- **Rate**: TICK = f_clk / 114 kHz: 438 + 153/256 at 50 MHz (+2.7 ppm), 16
  at 1.824 MHz (exact); 16 clocks or more (the deadline proof).
- **Timing**: every carrier edge is a latched `SETP ... D` landed by its
  `WAITD`; gaps up to 14 tm (224 ms, 25,536 ticks) are waited in steps of
  63 cycles, so the 16-bit `TD` never runs more than 189 ticks ahead.
- **Weaker than a dedicated transmitter**: the duty is not in the document
  (1/3 taken); the first delay counts from the word's arrival, which the
  host controls, not from a button edge.

### lego_pf_rx.loom: LEGO Power Functions infrared receiver

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Like `ir_nec_rx`, it times
every interval with the timed waits (`WAITP ... T` against `SETD`
deadlines, SEMANTICS 6.4), built for the PS/2 and I2C timeouts, and
restarts its tick grid on each accepted falling edge (a `CSRW TICK_INT`
clears ACC, SEMANTICS 4), the hard synchronisation built for the UART, CAN
and Manchester receivers. What the firmware does that no hardware does:
the mark-to-mark decoding, the windows, the glitch filter, the start and
stop bits, the LRC and the copy filter.

- **Input**: RX = IN0, the output of a demodulating receiver module, idle
  high, low while it sees carrier.
- **Results** (pop thread 0): one word per new message, the 16 bits as
  received, LRC right. A bad LRC, a bit out of every window or a missing
  stop bit is dropped silently and the hunt for a start bit goes on, as the
  document's receiver does. The program blocks on a full OUTQ; the next
  copy comes 5 tm (80 ms) later.
- **Windows** (section "Receiving Messages"), in carrier cycles (one tick):
  low 12 .. 20 (316 .. 526 us), high 20 .. 36 (526 .. 947 us), start and
  stop 36 .. 60 (947 .. 1579 us), each within 1 us of the document. Only the
  falling edges (mark starts) are timed, the document's "active edge", so
  the module's pulse-width error does not enter: any output pulse from 1 to
  11 cycles decodes. A 36 .. 60 interval inside the data is taken as a new
  start bit; no mark may follow the stop mark within 36 cycles.
- **Copies**: a message equal to the last one delivered, toggle included, is
  dropped; the last message is forgotten after 241.6 ms of dark line (36 x
  255 ticks), longer than the longest dark time inside one sequence
  (216 ms, channel 4). Combo PWM has no toggle bit, so two equal combo PWM
  commands closer than that are delivered once.
- **Rate**: TICK = one carrier period: 1315 + 202/256 at 50 MHz, 48 at
  1.824 MHz; 32 clocks or more (the filter is TICK_INT / 4 - 4 slots).
- **Glitch filter**: an edge counts if the level holds one tick (26 us).
- **Not done / weaker than a dedicated receiver**: errors are not reported
  (the document's receiver reports none either); the receiver module must
  answer six-cycle bursts, which the TSOP382.. figures (10 cycles or more)
  do not promise (QUESTIONS.md item 4).

Both programs fit a quarter of the memory and run together: the
transmitter on thread 0 (0x000..0x05B), the receiver moved to thread 1
(0x080..0x0D1) by changing its `.thread` line.

**Tests.** `tools/tests/test_fw_lego_pf.py`, with `tools.protomodels.lego_pf`
(written from the LEGO document: message builders for every mode, the LRC,
an encoder, a decoder with the document's windows, a copy filter and a
schedule checker; the carrier analyser, receiver-module model and
demodulated source come from `ir_nec`). On the RTL (the default set, all at
a 1.824 MHz board, the waveform in microseconds of 50 MHz in 27 times fewer
clocks): the first copy of two messages (carrier, duty, every mark start to
one clock of the grid), two messages received, bad LRCs dropped, a copy
dropped, a receiver module's pulse-width error at both ends, and the two
programs together through a receiver-module model at three (td, delta)
settings: 9 scenarios, about 735 k clocks (the measured run with the
pre-emption scenario too: 10 scenarios, 934 k clocks, 493 s on a shared
laptop). On the model only, with the reason in each mark: the five copies
spaced by channel (channels 1 and 4), HOLD and the release word, the
pre-emption, the 50 MHz carrier and a 50 MHz receive, the window edges and
four faults, glitches, the 241.6 ms forget rule, and three copies through
the receiver module delivered once.

**PHY-GL-SDF candidates**: `test_lego_tx_message_mode_combo_direct` (one
message, 1.06 M ns of simulated time at the 1.824 MHz board, 53 k clocks)
and `test_lego_rx_messages` (85 k clocks).

## IEC 62056-21 meter readout

### IEC 62056-21: iec62056_client.loom and iec62056_meter.loom

The optical port of electricity meters, IEC 62056-21 (formerly IEC 61107,
"IEC 1107"), protocol mode C, data readout. Its point for Loom is a baud
rate change inside a session: the request, the identification and the
acknowledgement go at 300 baud, 7E1; the identification's baud character Z
offers 300 << Z baud (Z = '0' .. '6', 300 to 19 200); if the client's
acknowledgement repeats it, both sides switch and the data message comes at
the new rate, ended by an XOR block check character.

Source: IEC 62056-21:2002 itself (5.2, 5.4, 5.6, 6.2 NOTE, 6.3.1 to 6.3.4,
6.3.14 items 1 to 15 and 22, 6.4.3.2, 6.4.3.3, 6.4.3.6), not a secondary
source. Its figures are drawings and were not readable: Figure 7 (the BCC
example) and Figures 13 to 15 (the mode C timing diagrams); the BCC reading
is safe either way (QUESTIONS.md 2). The edge window of the bench (1/16
bit) is the bench's own: 5.3 cites ISO/IEC 7480, which was not read.

- **Written** 2026-11-07, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the M2 core
  (pins, deadlines, the FIFOs); the bit engine's shift register in manual
  mode (`SHO`, `SHI`, `CNT`), built for the synchronous serial programs and
  USB's and CAN's encoders, here a ten-bit 7E1 frame in one `LDSR`; `PAR`
  for the even parity; `LD`/`ST` of slice B, built for the I2C EEPROM's
  array, for the messages and variables; and the per-thread tick divider
  (`TICK_INT`, `TICK_FRAC`), built so that the host could pick one rate
  before `RUN`, which both programs rewrite themselves in the middle of a
  session. No hardware knows IEC 62056-21: the 7E1 frame, the message
  parsers, the reaction times, the choice of rate, the divider arithmetic,
  the tt fallback, the timeouts and the BCC are all firmware.
- **The rate switch in firmware.** The host writes the 300-baud divider
  (eight ticks a bit) before `RUN`; each program reads it once into its data
  memory. For a rate 300 << Z it writes `TICK_INT:TICK_FRAC`, the 24-bit
  period, shifted right by Z (`SHR`, `SHL`, `OR`, two `CSRW`s): exact at any
  clock where the 300-baud period is a whole number of 1/256 clocks, else
  truncated by under 1/256 clock a tick (19 200 baud at 50 MHz: 325.520
  clocks for 325.521, 0.0004 % fast). Every received character restarts the
  thread's tick grid on its start edge (`CSRW TICK_INT` with its own value,
  SEMANTICS 4), so a meter whose clock is off by a few per cent is sampled
  four ticks, half a bit, into every bit at any rate.
- **Client** (thread 0). Host command (INQ[0]): the highest Z it accepts.
  Per readout: `/?!` CR LF at 300 baud; the identification, each character
  pushed to OUTQ as it arrives; Z taken if it is '0' .. '6' and within the
  limit, else '0' (Figure 15's refusal); the acknowledgement ACK '0' Z '0'
  CR LF 66 bits (220 ms) after the identification (tr >= 200 ms, which
  every device accepts, QUESTIONS.md 1); the divider for Z at the end of
  its last stop bit; the data message, each character between STX and ETX
  pushed, the BCC checked; a status word (bit 15; Z in 10:8; overrun,
  format, BCC, timeout, framing and parity bits in 5:0). A character
  timeout of 15 x 255 ticks (1 594 ms) covers tr <= 1 500 ms and ta <
  1 500 ms at every rate (the period count is 15 << Z).
- **Meter** (thread 1). Host set-up (INQ[1]) once: the manufacturer
  letters, Z and the identification, then the data block (at most 72
  characters: the memory, when both programs share the chip). The data
  message, STX block ! CR LF ETX BCC, is built once with its BCC. It answers
  `/?!` CR LF (no address) after TR: 7.5 bits (25 ms) when the third letter
  is lower case (6.3.14 item 12: tr >= 20 ms), else 66.5 bits (221.7 ms).
  It waits TT = 17 x 255 ticks (1 806 ms; 1 500 < tt <= 2 200 ms) for the
  acknowledgement; ACK '0' Z '0' CR LF with its own Z switches it to Z, any
  other ack keeps 300 baud, and no ack sends the data at 300 baud at TT
  (6.4.3.2, Figure 13). The data message goes TR after the ack. A status
  word per session: bit 15, Z in 10:8, bit 1 no ack, bit 0 another ack.
- **Turnaround.** A character is assembled during its parity bit, so each
  receive routine returns from the middle of the stop bit with half a bit,
  four ticks, before the next start edge of a back-to-back stream. The
  longest path back to the `WAITP` is 22 slots (88 clocks: the client's
  identification parser, at 300 baud) and 14 in the client's data loop,
  inside 96 clocks at the fastest tick of 24 clocks. The first version
  took a full bit time and lost 20 clocks a character at 1 200 baud on the
  24-clock tick (characters went bad after four); the deadline checker
  cannot see this, since a `WAITP` is not a deadline.
- **Checker note.** The deadline checker follows a `RET` to every `CALL`
  site in the thread, so a subroutine with no anchor, called right after
  another `CALL`'s return, makes a loop with no anchor and an unbounded
  warning. The client inlines its two OUTQ pushes, `txstr` sends a frame
  without a nested call, and `rate` ends with a `SETD 0`.
- **Measured** (`check_session` on both lines; 230.4 kHz test clock, the
  standard's own ms and baud): client ack 220.1 ms after the
  identification (66 bits); meter identification 25.35 ms after the
  request (lower case, tr >= 20 ms), 222.0 ms (upper case, tr >= 200 ms);
  meter data message 22.85 ms (lower case) and 219.1 ms (upper case) after
  the ack; fallback data message 1 810 ms after the identification (tt
  1 500 to 2 200 ms); data message at 1 200, 2 400 and 4 800 baud
  (fractional divider at 1 MHz) and at 300 when refused; gaps inside a
  message 0; every edge on its bit grid (worst 0.00 bit at 1 200 baud,
  window 1/16); BCC right both ways, a corrupted one flagged.
- **Tests** (`tools/tests/test_fw_iec62056.py`): 18 on the model (322 s),
  3 on the RTL (client against the model meter, the model client against
  the meter, both programs on one chip), all passing. The other bodies are
  `model_only` with their reasons: a 300-baud-only meter, a corrupted BCC,
  two refused rates, a silent meter, the tt fallback, two other-Z acks,
  upper-case reaction times, a fractional divider at 4 800 baud.
- **PHY-GL-SDF candidate**: `test_iec62056_client_reads_model_meter`
  (about 285 000 clocks): the rate switch and the 1 200-baud data message
  on the 24-clock tick, the tightest the programs are proved for.
- **Wall clock** (2026-11-07, Eastern): client first line 11:41, clean
  `--strict` 11:50, green on both backends 12:10; meter first line 11:53,
  clean 11:56, green on both backends 12:10.
- **Weaker than a dedicated reader or meter**: data readout only (no
  programming mode, no partial blocks, no manufacturer options, no
  addressed requests, no NAK repeat); modes A, B, D and E are not read or
  offered; the meter's data block is fixed at set-up and at most 72
  characters when both programs share the chip; 19 200 baud is the same
  shift and was not simulated (it would need a 3.69 MHz test clock).

## DTMF tones

### dtmf_gen.loom: DTMF (touch-tone) generator

DTMF is not a line code. Each key is the sum of two sine waves, one from
a low group (697, 770, 852, 941 Hz) and one from a high group (1209,
1336, 1477, 1633 Hz), as ITU-T Q.23 section 6 and Figure 1/Q.23 lay out.
Loom has no DAC, no PWM unit and no oscillator, and nothing in it was
built for audio. The program was written on 2026-11-07, after the hardware
was complete (D-032), as a protocol Loom was not designed for (D-035). It
makes the two-tone sum on one pin as a first-order sigma-delta
(pulse-density) stream, and an RC low-pass on the board turns that stream
into audio. The hardware it reuses:

- the per-thread tick (`TICK_INT`, built for UART baud rates) is the
  sample clock, one output bit per tick, 125 000 a second;
- the deadline schedule (`WAITD 1` every sample, proved by the checker);
- the data memory (`LD`, slice B, built for device-emulation tables such
  as a 24C02's contents) holds a 64-entry sine table and the eight phase
  steps;
- `OUT` through a one-pin `OUTGRP` group writes the bit taken from the
  carry flag with no branch, so every sample's write lands the same
  number of clocks after its tick.

Everything else is firmware: two numerically controlled oscillators with
16-bit phase accumulators, the table look-up, the sum, the modulator (the
carry out of a 16-bit accumulator is the output bit), the keypad mapping,
and the tone and pause timing.

- **Host command** (push to thread 0): first the tone duration and then
  the pause duration, both in sample periods (8 us; 125 a millisecond;
  1 to 65535, so 524 ms at most). After that, one word for each key, with
  bits 3:0 = 4 x row + column of Figure 1/Q.23 (0 is `1`, 3 is `A`, 12 is
  `*`, 13 is `0`, 14 is `#`, 15 is `D`). The other bits are ignored.
- **Results**: none.
- **Rate**: the host sets TICK = f_clk / 125 000: 400 at 50 MHz, 144 at
  18 MHz. The schedule is proved for 144 clocks or more, so the program
  runs on any board clock of 18 MHz or more. The frequencies scale with
  the tick.
- **Frequencies**: the phase step is round(f x 65536 / 125 000), so the
  program makes 696.18, 770.57, 852.59, 940.32, 1209.26, 1335.14, 1476.29
  and 1632.69 Hz. The worst error is -0.12 % (697 Hz), against Q.23's
  +-1.8 % (section 7.1) and against AT&T's +-1.5 % receive band (Table
  A-1/Q.24). Across all sixteen keys, the model's reference (decimating
  filter, then a joint two-tone least-squares fit) measured every tone
  within 0.15 % of nominal.
- **Level and twist**: both tones come from one table (16384 + 16000 sin),
  so each tone is 0.244 of the logic swing in amplitude and the twist is
  0 dB. The measured twist was within 0.05 dB for every key. Q.24's AT&T column accepts +4 to -8 dB. Q.23
  section 8 leaves the absolute level to national transmission plans: the
  RC filter and the line interface set it.
- **Distortion**: Q.23 section 7.2 asks that the total distortion products
  be at least 20 dB below the fundamentals. Measured in 300 to 3400 Hz
  against the weaker tone, this includes the modulator's noise and the
  table's phase-truncation spurs, which sit near -40 dB. It measured -27
  to -31 dB for the sixteen keys.
- **Timing**: a tone is exactly its count of samples, and a pause is
  exactly its count of silent samples. While INQ is empty the silence
  continues and the queue is checked again every sample. The next phase
  is set up in the slots after the last sample of the previous one, so
  the sample grid never slips. The longest path is a sample that ends a
  pause and takes a key: 36 slots, 144 clocks. At Q.24's 40 ms tone and
  40 ms pause (5000 samples each) the tests measured tones of 40 ms within the reference's 0.25 ms (well
  above the 23 ms non-operate limit) and a pause of at least 40 ms.
  Silence is x = 32768: the pin alternates at 62.5 kHz, and the filter
  turns that into a steady half level, so the line does not step between
  keys.
- **Memory**: 0x000 to 0x07F, which is all of thread 0's quarter. The
  table is reached by an absolute address (`ADDI 63`, then `LD` +1), so
  no base register is needed, and the program runs as thread 0 only.
- **Weaker than a dedicated generator**: the twist is fixed at 0 dB. A
  pre-emphasised high group (many administrations want it about 2 dB up)
  would need a second table, and the quarter has no room for one. The
  level is a fixed fraction of the logic swing. The distortion margin over
  Q.23's 20 dB is set by a first-order modulator at 18 times
  oversampling: a second-order modulator would need two more accumulators,
  and no register is free. While a tone plays the thread does nothing
  else: each sample takes 19 of the 100 slots a tick gives it at 50 MHz,
  but those slots are idle, not free.
- **PHY-GL-SDF candidate**: `test_dtmf_short_tone` (key D for 10 ms,
  about 0.3 M clocks).

#### Why there is no DTMF detector

The brief asked for a detector too: Goertzel filters on the eight
frequencies, fed by a one-bit input (a comparator on the line, as classic
one-bit DTMF decoders use). It would fit in time and almost fit in the
registers. It does not fit in one quarter of the memory, and it cannot be
accurate enough for Q.24. Accuracy is the reason it was not built; the
`test_dtmf_one_bit_*` tests hold the numbers.

**Slots (it fits).** There is no multiplier, so each filter step
s0 = x + c s1 - s2 multiplies by a 10-bit constant by shift and add. The
cost of one step:

- the loads of s1, s2 and c: 6 slots
- the magnitude and sign: 3
- 10 multiply iterations at 5 slots each: 50
- the sign fix-up: 2
- the subtraction and the +-1 input: 2
- the stores of s2 and s1: 4
- the per-filter window check: 4
- the loop: 2

That is about 73 slots a filter, 8 x 73 + 20 = about 600 slots a sample,
2400 clocks. At 8 kHz and 50 MHz a sample is 6250 clocks (1562 slots), so
the thread is 38 % busy. The end of a block computes s1^2 + s2^2 -
c s1 s2 for each filter: two 12-iteration squares and two products, about
250 slots a filter and 2000 for all eight. That is more than one sample
period, so there would be a gap of about 0.2 ms between blocks. Because
the filter and multiply loops have no deadline in them, the checker
would call every path through them unbounded. The sample clock would
have to be `WAITB TICK`, with no deadline pair, and the 2400 < 6250
clocks argued by hand.

**Words (it spills).** The code is estimated at 115 to 125 words:

- setup: 10
- the sample and filter loops: 30
- the multiply subroutine: 8
- the power loop: 25
- the two group maxima and thresholds: 20
- the block count, duration logic and `PUSH`: 15
- clearing the state: 6

The data adds 40 words: 8 coefficients, 8 window starts, 16 states and 8
powers. Together that is more than one thread's 128 words, so it would
spill into a second quarter.

**Registers (just enough).** The filter loop needs s1, s2, c, the
multiply accumulator, the iteration count, the filter pointer, the input
+-A and the sample index. That is all eight registers. The block counter
and the key history would live in memory.

**Accuracy (it fails).** Hard limiting destroys what the decision needs.
The reference
(`tools.protomodels.dtmf.one_bit_bins`) evaluates a one-bit capture at
8 kHz, with each filter over 20 cycles of its own frequency. That window
makes +-1.5 % cost 1.3 dB and +-3.5 % cost 8.7 dB, so one threshold could
serve all eight filters. The results, over 16 keys and three starting
phases:

- **Zero twist**: a key at the edge of AT&T's operate band (+-1.5 %)
  gives a bin at -6.3 dB or more, while a frequency that was not sent
  reaches -8.6 dB. A threshold exists, but with 2.3 dB between accept and
  reject. The unsent energy is the limiter's intermodulation. For key `*`,
  2 x 1209 - 941 = 1477 Hz exactly: the third-order product lands on
  another key's frequency, 6 dB under the tone that was sent.
- **Twist -2 dB**: in the numpy prototype, the margin is gone (high
  group -14.4 dB sent against -14.3 dB unsent).
- **Twist -8 dB** (inside AT&T's +4 to -8 dB): the limiter suppresses the
  weaker tone (capture), so the sent frequency is weaker than an unsent
  one even on frequency (-14.6 dB against -13.6 dB). No threshold
  separates them.

A receiver that meets Q.24 needs the levels, which a comparator throws
away. Loom's pins are digital, so an honest DTMF receiver needs an
external ADC, or a band-split front end with one comparator per group,
which is how the classic one-bit decoders recovered the twist range
(from memory, unchecked: the band-split filter and zero-crossing
detectors of decoders such as the MT8870). The generator was kept.

#### Tests (`tools/tests/test_fw_dtmf.py`)

| Test | Backends | What it checks |
|---|---|---|
| `test_dtmf_short_tone` | model, RTL | key D for 10 ms: Q.23 1.8 %, AT&T 1.5 %, twist, distortion, duration, every edge on the tick grid |
| `test_dtmf_idle_is_silent` | model, RTL | no key queued: no tone, audio steady within 1 % |
| `test_dtmf_every_key[row]` | model only | all 16 keys, 8 ms each, in order, with 3 ms pauses |
| `test_dtmf_q24_timing` | model only | 40 ms tones and a 40 ms pause (Table A-1/Q.24 AT&T) |
| `test_dtmf_one_bit_*` (3) | model | the detector finding: zero-twist margin, capture at -8 dB, the 1477 Hz product of key `*` |

Wall clock on 2026-11-07: dtmf_gen.loom, first line 11:39 ET, assembled
clean with `--strict` 11:43, green on the model 12:08 and on the RTL 12:12.

## ST SWIM

### swim_host.loom and swim_target.loom: ST SWIM (STM8 debug wire)

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). SWIM is ST's single-wire debug
interface for the STM8: one open-drain wire with a pull-up; the host
enters SWIM mode with a 16 us low and a train of four 1 kHz and four 2 kHz
pulses, the target answers with a synchronisation frame of 128 SWIM clocks
low, and then every bit is a return-to-zero low counted in the target's
own 8 MHz SWIM clock (HSI/2): at the low speed 2 low and 20 high for a 1,
20 low and 2 high for a 0. A frame is a header bit (0 from the host, 1
from the target), a 3-bit command or a data byte MSB first, an even-XOR
parity bit, and an ACK (1) or NACK (0) from the receiver. Source: ST
UM0470, DocID14024 Rev 4, sections 3.2 to 3.10 (cited line by line in both
headers and in `tools/protomodels/swim.py`).

Hardware used, and what it was built for:

- the open-drain BIDIR pin (`OD_MASK`), built for I2C: one pin per thread;
  the bench joins the two pads into one wire with its pull-up;
- the deadline-latched pin write (`SETP ... D`, SEMANTICS 6.10), built for
  ws2812: every fall, every 0's release and every entry edge lands on the
  clock of its tick, so a 0's low is exactly 20 SWIM clocks (125 clocks);
- the fractional tick (SEMANTICS 4), built for UART baud rates: one tick is
  two SWIM clocks, 12.5 clocks at 50 MHz; the host switches to a 2 us tick
  at run time for the entry's 500 us and 250 us halves; the target takes
  its tick from the host, which is how a test puts its "HSI" 2 % off;
- the bit engine's `SHI` (SEMANTICS 6.9), built for clocked serial
  protocols, sampling bits MSB first at a point the firmware picks after
  each fall; `PAR` for the parity; `LD`/`ST` (6.11) for the target's memory.

What the firmware does that no hardware does: the entry pulse train and
its detection, the sync frame and its measurement, the bit cells and the
1/0 decision by a sample 5 ticks after each fall (9.4 to 12.3 SWIM clocks,
between a 1's end and a 0's), frames, parity, ACK/NACK and the retries,
the command decoder and the address map (16 bytes of RAM at 0x000000 and
SWIM_CSR at 0x007F80, SWIM_DM gating), the communication reset (a low over
64 SWIM clocks) and every timeout.

Weaker than a dedicated SWIM peripheral, honestly:

- **Low speed only.** The high speed (10-clock bits) fits the slot budget
  but needs a second copy of the bit loops; both programs already spill
  into a second quarter (QUESTIONS.md item 4). The host never sets HS.
- **24-clock cells.** The 0 low is exact, but the cell is 24 SWIM clocks,
  not 22, so the next fall has two ticks to be latched exactly (item 3):
  9 % slower than the nominal bit rate; receivers resync on every fall.
- **A 1's low** is an ordinary `SETP` two slots after the fall: 10 to 13
  clocks (1.6 to 2.1 SWIM clocks for a nominal 2), inside Table 3.
- **No clock recalibration.** The host measures the sync (`0x41ss`, ss in
  ticks: 64 nominal) and reports it but keeps its nominal tick; the
  receive sample point has room for far more than the 2 % tested.
- **Listening latency.** After a NACK the host listens again 145 clocks
  after the NACK's fall; a target resending within one SWIM clock of the
  NACK's cell end would be missed (item 5). After an ACK it is back within
  about 10 slots.
- The target is a firmware model of an STM8's SWIM side: SRST is reported,
  not a CPU reset; SWIM_CSR bits other than SWIM_DM have no effect.

Memory: the two programs together take 407 of the 512 words: host 117 at
0x000 and 93 at 0x100, target 111 at 0x080 (17 of them data at 0x0EF) and
86 at 0x180; threads 2 and 3 must not be started with this image.

Host words, results and target reports: see the program headers
(`0x08xx` ENTRY, `0x09xx` COMM RESET, `0x00xx` SRST, `0x01NN E HL` ROTF,
`0x02NN E HL d...` WOTF; results `0x00dd`, `0x4000` DONE, `0x41ss` SYNC,
`0x8001`..`0x8005`; the target's first host word is its tick, `0x0C80`;
reports `0x5000` SRST, `0x6000` WOTF done).

Tests: `tools/tests/test_fw_swim.py` (results in PROGRESS.md). PHY-GL-SDF
candidate: `test_swim_host_and_target_together` (both programs, one wire,
every command, about 182 k clocks, 57 s on the RTL here).

Time from blank file to green (2026-11-07, Eastern): see PROGRESS.md.

## Centronics printer port

### centronics_host and centronics_printer

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): the Centronics parallel
printer port, in the compatibility mode of IEEE 1284-1994 (the original
byte handshake; no nibble, byte, EPP or ECP mode). It is in no design
document. The host waits for BUSY low, puts a byte on eight data lines,
pulses nSTROBE low; the printer raises BUSY, takes the byte, pulses nACK
and drops BUSY when it can take the next one.

**Pins.** One side of the interface is 8 data lines, 4 host controls
(nSTROBE, nINIT, nSELECTIN, nAUTOFD) and 5 printer status lines (BUSY,
nACK, PE, SELECT, nERROR): 17 pads. Loom has 19, so either side fits
complete, with every status line, and both on one chip (34) do not. The
host program runs against a model printer and the printer program against
a model host, in separate scenarios. No reduced pairing (4-bit data, say)
is offered: it would not be Centronics.

**Hardware used, and what it was built for.**

- The OUT and IN pin groups (`OUTGRP`, `INGRP`), built for parallel buses
  such as the HD44780's. The host puts D0..D7 on the pads with one `OUT`,
  so all eight change at one edge, and moves the group for two
  instructions to set the four controls at one edge; one `IN` reads the
  five status lines. The printer reads D0..D7 and the four controls with
  one `IN` of twelve pins, and writes its five status lines with one `OUT`,
  so nACK rises and BUSY falls at the same edge.
- The deadline schedule (`WAITD`): in the host, the gap after ready, the
  data set-up, the strobe width and the hold are one tick each, every edge
  the first slot after its `WAITD`, so each phase is exactly one tick when
  the tick is a multiple of 4 clocks (32: measured 32, 32, 32) and within
  3 clocks otherwise (50: 48 to 52). In the printer, the nACK width.
- `WAITP` with its timeout, as the printer's strobe detector: a level wait
  that gives up every 16 ticks so the program can look at nINIT and the
  host FIFO.
- The FIFOs, for the bytes, the status words and the commands.

**What the firmware does that no hardware does:** the whole handshake on
both sides, the BUSY timeout (counted once a tick, up to 65,535 ticks), the
status report after every byte, the nINIT pulse and the nSELECTIN and
nAUTOFD levels (host); BUSY, the data sample, the nACK pulse, the
busy-while-full rule, paper out, offline and fault on PE, SELECT and
nERROR, and the nINIT report (printer).

**Sources.** IEEE 1284 is not free and was not read. Every window is from
a secondary source, named in `tools/protomodels/centronics.py`: data set-up
before nSTROBE (A), nSTROBE width (B) and data hold (C) each >= 0.5 us, from
the Tektronix wiki page "Parallel port" and table 8-1 of the Lexmark C760
Technical Reference ("Typical Parallel Interface Timings", the printer's
Fastbytes protocol; that it is also its compatibility-mode table is not
stated), which also gives D (nSTROBE low to BUSY high <= 0.5 us), E (nACK
width >= 0.5 us) and G (BUSY low and nACK high to nSTROBE >= 0.5 us). The
Solaris `ecpp.conf` driver configuration reads the Centronics specification
as 1 us of strobe; the host meets that at TICK 50. The nINIT width (50 us)
is from memory, unchecked.

**Where it is weaker than a dedicated port.**

- Host: one byte takes seven ticks plus the poll, and in the tests a
  FIFO round trip per byte (a status word comes back for every byte):
  about 1,540 clocks a byte at TICK 32 through the model's host port,
  some 32 kbyte/s at 50 MHz. A PC's LPT port in compatibility mode reaches
  about 150 kbyte/s. The host trusts D: it does not wait for BUSY to rise
  or for nACK, but looks at BUSY two ticks after nSTROBE fell, as a PC's
  BIOS routine does; a printer slower than that to raise BUSY could be
  sent a second byte too early.
- Printer: a hardware port latches the data on the strobe edge; this one
  samples them as BUSY rises, 13 to 36 clocks after nSTROBE falls, inside
  the 50 clocks (B + C at 50 MHz) the host must hold them. BUSY rises 12 to
  35 clocks (0.24 to 0.70 us) after nSTROBE falls: within D's 0.5 us when
  the strobe comes while the program sits in its `WAITP` (the usual case,
  at most 15 clocks), not always when it comes in the five slots of the
  timeout path (once every 16 ticks) or while a host status word is being
  applied. D is a property of one printer, not a host requirement in the
  sources read, and the host program here does not need it, but a host
  that looks at BUSY 0.5 us after the strobe could. A strobe shorter than
  24 clocks (0.48 us) can be missed, and one that comes while a status
  word is applied (about eight more slots) is seen late. nINIT is looked
  at once every 16 ticks (8 us at TICK 25).
- Neither side does the IEEE 1284 negotiation or the reverse-channel
  modes. With 17 pads per side there are not the pads to do both sides at
  once, nor the nibble mode's reverse use of the status lines on one chip
  with a second side.

**Tests.** `tools/tests/test_fw_centronics.py`, eleven scenarios, all on
both backends: the host to a fast printer (eight bytes, every A, B, C, G
measured) and to a slow one (40 us a byte, BUSY falling before nACK
rises), the BUSY timeout, paper out, nINIT and the control lines; the
printer against a model host at the 0.5 us minimum of every window, with
and without a wait for nACK, paper out, both buffer-full conditions and
nINIT.

**PHY-GL-SDF candidate:** `test_centronics_host_to_fast_printer`.

## IEEE 488 (GPIB)

### gpib_device.loom: IEEE 488 (GPIB) instrument interface

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): GPIB is in no design document.
It is the only parallel bus among the programs: eight data lines and an
interlocked three-wire handshake, where every other program shifts bits.
It uses the open-drain BIDIR pads (OD_MASK, built for I2C) as DIO1..DIO8,
so OUT writes the whole byte in one slot; IN with a 13-pin group (built to
read a group of pins at once) takes DIO, ATN, DAV, NRFD, NDAC and EOI in
one slot, so a byte and the ATN and EOI that qualify it are read together;
JP on a pin (built for protocol loops) for every handshake wait; and the
FIFOs, where a PUSH that stalls while OUTQ is full keeps NRFD asserted, so
the bus waits for the host: GPIB's own flow control. What the firmware does
that no hardware does: the source and acceptor handshakes, T1, the command
decoder, the talker and listener address states, the serial poll state,
the status byte and the service request.

Loom has 19 pins, so a controller and a device on one chip do not fit; the
device is on Loom and the controller is in the model
(`tools/protomodels/gpib.py`).

- **Pins.** DIO1..DIO8 = BIDIR0..BIDIR7, open drain, wired with the bus.
  Receivers: ATN = IN0, DAV = IN1, NRFD = IN2, NDAC = IN3, EOI = IN4
  (ui[7]). Drivers: DAV = OUT0, NRFD = OUT1, NDAC = OUT2, EOI = OUT3,
  SRQ = OUT4, each through an open-collector inverting driver on the board
  (a 7406 gate or an N-MOSFET): OUT high pulls the line low, "asserted" in
  GPIB's negative logic, and reset releases every line. OUT5 is free.
- **Left out.** IFC and REN (no input pin is left: the host resets the
  thread instead of IFC, and there is no remote/local state); parallel
  poll (EOI with ATN is ignored); secondary addresses (0x60..0x7F are
  ignored); the controller function; a talk-only or listen-only mode.
  Interface functions, as I read the 488.1 subsets (names from memory,
  unchecked): SH1, AH1, T6, L4, SR1, RL0, PP0, DC1, DT1, C0, E1.
- **Host words.** First the configuration: bits 4:0 the primary address
  (0..30), bits 15:8 T1 in units of 8 clocks (0 means 13: 2.08 us of loop,
  2.64 us DIO to DAV on the pins at 50 MHz). Then `(eoi << 8) | byte`, a
  byte to talk, and `0x8000 | stb`, the status byte (bit 6, rsv, set
  asserts SRQ). Words are taken in order; a talk byte waits in a register
  until a controller reads it.
- **Results.** `(eoi << 8) | byte` for each byte received as a listener;
  `0x8000 | cmd` for SDC (0x04) and GET (0x08) when listening and DCL
  (0x14) always; `0x8100 | stb` when a serial poll read the status byte (if
  bit 6 was set, SRQ is released and bit 6 cleared).
- **Commands.** MLA = 0x20 | address (listen, and stop talking), MTA =
  0x40 | address (talk, and stop listening), another device's talk address
  and UNT (stop talking), UNL, SPE, SPD; DIO8 is ignored. Codes from NI
  "GPIB messages"; SDC, GET and DCL from memory, unchecked.
- **Timing at 50 MHz** (the header derives each from SEMANTICS 2 and 3).
  ATN to NDAC asserted from idle: 12 to 15 clocks (240 to 300 ns); at worst
  62 clocks (1.24 us), when ATN comes just as a host word is taken. ATN to
  DAV released while sourcing: 8 to 15 clocks; everything released within
  44. A GPIB chip (TMS9914, NAT7210) answers in gates in about 200 ns, the
  488.1 figure as I remember it (unchecked): **this is where Loom is weaker
  than a dedicated part**. It is harmless when the controller waits T1
  after ATN before DAV, as 488.1 controllers do and the model's does; a
  controller that asserted DAV sooner than 1.24 us after ATN could find the
  device not yet listening. DIO to DAV: 8 x T1 + 28 clocks (132 at the
  default: 2.64 us), EOI to DAV 8 x T1 + 16; the 2 us open-collector T1 is
  from memory, unchecked. A byte takes about 40 clocks as listener and
  T1 + 40 as talker with a fast partner; the slowest listener sets the pace.
- **Measured on the pins** (model, the tests' `HandshakeChecker`): device
  T1 120 (from EOI) and 132 clocks (from DIO), against 100 (2 us); ATN to
  NDAC 15 to 55 clocks (bound 63 with one clock of board wire); release
  31 clocks when ATN comes while the device waits for NRFD with a byte on
  DIO (bound 45; 7 to 8 when ATN comes during the device's own release
  after a byte); with the 300-clock second listener, DAV to NDAC high 302
  clocks on every byte; no handshake rule broken. The model's controller
  holds its NRFD for T1 after ATN when it takes the bus back from a talker
  (QUESTIONS.md item 4): released together, the device could assert DAV
  over the first command byte.
- **Memory.** 204 words from 0x000, into thread 1's quarter (0x080..0x0CB;
  thread 1 must not be started). It costs nothing: the program takes every
  BIDIR and IN pin, so nothing else fits beside it; threads 2 and 3 stay
  free.
- **Tests** (`tools/tests/test_fw_gpib.py`, model and RTL, all five
  scenarios on both): the controller writes to the device (EOI on the last
  byte); reads from it until EOI, and a read cut short by ATN with the byte
  offered again; a second listener 300 clocks slow, which the handshake
  waits for in both directions; a serial poll after SRQ, then a second one
  with bit 6 clear; bytes for address 7, which the device ignores, then
  DCL, SDC and GET. PHY-GL-SDF candidate:
  `test_gpib_controller_reads_from_device_with_eoi`.
- **Time.** First line 12:33, assembled clean 12:41, green on the model
  12:51, green on the RTL 13:03 (5 of 5, 310 k clocks, 221 s), 2026-11-07
  Eastern: 30 minutes from the first line to green on both backends.

## ZX Spectrum tape

### ZX Spectrum tape: zxtape_save.loom and zxtape_load.loom

The cassette format of the Sinclair ZX Spectrum (1982): a square wave whose
pulse widths carry the bits, written by the ROM's SA-BYTES routine to the
MIC socket and read back from the EAR socket by LD-BYTES, which times each
pulse with a software loop. No hardware is involved on the Spectrum either,
which makes it a fair test of what Loom's timing primitives can stand in
for. Sources, both secondary to Sinclair's ROM, which was not read: the TZX
format specification (worldofspectrum.net/TZXformat.html, sections 2 and 5,
blocks ID 10 and 11) and "The Complete Spectrum ROM Disassembly" as
published by SkoolKit (skoolkid.github.io/rom, pages 04C2 SA-BYTES, 0556
LD-BYTES, 05E3 LD-EDGE), both read 2026-11-07.

A block: a pilot tone of 2168 T pulses (8063 before a header, flag < 128;
3223 before data), sync pulses of 667 and 735 T, then every byte, flag
first and checksum (the XOR of all the others) last, MSB first, each bit
two equal pulses of 855 T (0) or 1710 T (1). One T-state is 1/3.5 MHz.

#### zxtape_save.loom: the saver

- **Written** 2026-11-07, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the
  deadline-latched pin write (`SETP ... D`, built for WS2812 and UART
  edges) for every edge; `CSRW TD` (built for receivers timing a silence)
  to make one deadline of any length up to 32767 ticks; the data memory
  (`LD`, built for device emulation) for the timing table; the FIFOs. No
  hardware knows the format: pilot, sync, the pulse-width code, the ROM's
  pilot-length rule and the checksum are firmware.
- **What it does**: one block per host command on MIC = OUT0, idle low:
  the pilot (the flag picks the header or data count, as the ROM does),
  the two sync pulses, the flag, the data, the checksum it computes. The
  last pulse is ended by an edge; the line holds that level 1.02 ms and
  then goes low, as TZX section 2 asks.
- **Host command** (thread 0): the flag, n (0 to 65534), then n words of
  data in bits 7:0. The data may stream in while the pilot plays; each byte
  must be queued when its turn comes (2.9 ms after the one before at ROM
  speed; INQ holds four). OUTQ gets the checksum when the block is out, or
  0x8000 on an underrun: the line goes low at once and the block's
  remaining data words are dropped as they arrive.
- **Timing table** (eight words of data memory after the code, the TZX ID
  0x11 fields): pilot, sync 1, sync 2, zero and one pulses in ticks (256 to
  32767), the two pilot counts, and the hold in steps of 255 ticks. The
  image holds the 50 MHz values; the host rewrites them for another clock
  or for a turbo block.
- **Exact edges**: one T-state is 100/7 clocks at 50 MHz, which no tick
  divider gives, so the saver ticks once per clock and the table holds
  clocks. Each edge is `TD = TD + H - 255`, the latched write, `WAITD 255`:
  the latch fires as NOW ticks to the deadline, so every pulse is exactly
  H clocks: pilot 30971 (ideal 30971.43, -0.030 T), sync 9529 (+0.030 T)
  and 10500 (exact), zero 12214 (-0.020 T), one 24429 (+0.030 T); at most
  45 ppm, and none accumulates. The deadline checker proves the 255-tick
  interval of every edge (worst slack 131 clocks); the real interval is H.
- **Memory**: 90 words of a quarter (82 code, 8 table). Runs beside
  `zxtape_load` (tested with the loader on thread 1).
- **Measured** (model and RTL, 3.5 MHz board): every pulse of a block
  exactly its T-state count in clocks, the bytes read back by the model's
  decoder, the hold; (model, 50 MHz) every pulse exactly the clock counts
  above.
- **Weaker than the ROM**: nothing on the wire. The host has to keep up
  (one byte every 2.9 ms at least), which the ROM, reading its own memory,
  never has to.

#### zxtape_load.loom: the loader

- **Written** 2026-11-07, as above. Hardware reused: the edge wait with a
  timeout (`WAITE ... ANY, T`, built for PS/2 and the I2C and SWD timeouts)
  against a run-time deadline (`CSRW TD`), `NOW` read at every edge, the
  data memory for its windows, the FIFOs. The pilot count, the sync test,
  the bit decision, the bytes, the checksum and the end of the block are
  firmware.
- **What it does**: hunts for NPIL pilot pulses (PMIN to PMAX), takes the
  next short pulse (SMIN to SMAX) as sync 1 and the one after as sync 2,
  then times every bit's two pulses together against BTH (2400 T, the ROM's
  own threshold), MSB first. Every byte goes to OUTQ as it completes (flag
  first, checksum last), then an end word: 0x4nnn checksum right, 0x8nnn
  checksum wrong, 0xCnnn the line went silent inside a byte, 0xEnnn OUTQ
  full (n the byte count, 13 bits).
- **Tick**: one T-state, host-set: TICK 14 + 73/256 at 50 MHz (39 ppm
  short), TICK 1 at 3.5 MHz.
- **Tolerance**: every pulse 0.71 to 1.38 times nominal (a player 41 %
  fast to 27 % slow), each independently; limited by a 1 against BTH and
  the pilot against PMAX. A block ends at a silence of BMAX1 (2500 T,
  0.7 ms) at a byte boundary.
- **Windows** (eight words of data memory, host-tunable): PMIN 1300, PMAX
  3000, NPIL 512 (the ROM's 256 pairs), SMIN 300, SMAX 1100, BMAX1 2500, BTH
  2400, BMAX2 5000, all in T-states.
- **Real time**: there is no `WAITD`, so no deadline pair; the argument is
  by hand. After each edge the longest path to the next `WAITE` is 28
  slots (112 clocks), against at least 600 T to the next edge (0.71 of an
  855 T pulse): 600 clocks at 3.5 MHz, 8,600 at 50 MHz.
- **Memory**: 94 words of a quarter (86 code, 8 table).
- **Weaker than the ROM**: the ROM is told the block's length and flag by
  its caller; this loader ends a block on silence, so blocks with no gap
  between them run together. Like the ROM it has no glitch filter. A 1's
  pulses fall in the pilot window (they pass the ROM's own leader test
  too), so a hunt that starts inside a block after a fault can lock onto
  NPIL of them; at the default NPIL that takes 32 bytes of 0xFF in a row.

#### Tests (`tools/tests/test_fw_zxtape.py`)

The reference is `tools/protomodels/zxtape.py`, written from TZX and the
ROM disassembly: an encoder (pulse lists, the checksum, the pilot rule), a
format decoder (each pulse classed by its nominal length), speed error and
jitter, a tape source, an edge recorder and a wire. The RTL runs a board
at 3.5 MHz, where one tick of either program is one clock and one T-state;
every scenario shortens the pilot (8 to 20 pulses, NPIL 12) and the saver's
hold to 14 x 255 clocks (1.02 ms). A full ROM header pilot is 17.5 M
clocks even there.

PHY-GL-SDF candidate: `test_zxtape_save_block` (a two-byte data block, the
pin judged pulse by pulse, about 130 k clocks with the load).

Results (2026-11-07): 13 scenarios pass on the model (pytest, 324 s);
the 6 that are not `model_only` pass on the RTL (cocotb, Icarus, 17.95 ms
of simulated time, about 900 k clocks, 699 s on a shared laptop):
`test_zxtape_save_block`, `test_zxtape_load_block`,
`test_zxtape_load_bad_checksum`, `test_zxtape_load_tape_speed` (k = 0.95
and 1.05, 40 T of jitter) and `test_zxtape_save_and_load_together`.
Model only: the pilot rule, the 50 MHz exact-clock saver, the underrun,
the 0.72 and 1.36 speed limits, the faults, and the 50 MHz loader.

Wall clock (America/New_York, 2026-11-07): zxtape_save first line 12:41,
`--strict` clean 12:42, green on both backends 13:06; zxtape_load first
line 12:44, clean 12:45, green on both 13:06.

## Commodore serial bus

### cbm_iec_host.loom and cbm_iec_device.loom: the Commodore serial (IEC) bus

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): the serial bus of the VIC-20,
C64 and C128 to their 1541 disk drives and printers is in no Loom design
document. `cbm_iec_host.loom` is the controller (the computer's side):
LISTEN, SECOND, data bytes with EOI on the last, UNLISTEN; or TALK, SECOND,
the turnaround, bytes up to EOI, UNTALK. `cbm_iec_device.loom` is a device
with a host-given number: it answers every ATN, follows the commands for its
number, passes what it is sent to the host byte by byte and talks back a
host-given reply.

Hardware used, and what it was built for: three open-drain BIDIR pins
(OD_MASK, built for I2C) for ATN, CLK and DATA, the three wired-AND lines of
the bus; the bit engine's shift register in manual mode (SHO, SHI and CNT,
built for the synchronous serial programs), which puts each bit on DATA
through the open-drain rule (a 1 releases the line) and samples DATA when
the talker lets CLK go, LSB first; WAITP with the deadline timeout for the
200 us EOI threshold and the three 1 ms limits; and the FIFOs. What the
firmware does that no hardware does: the ATN command sequence, the CLK/DATA
byte handshake in both directions, EOI signalled by timing and its
acknowledge pulse, the frame handshake, the talk turnaround, command
decoding against a device number, and every timeout. The bus's own
hold-offs are the flow control: a listener holds DATA and a talker holds
CLK while its program PUSHes or POPs, so a full OUTQ or an empty INQ only
makes the other side wait.

Sources: no Commodore standard is published; every timing is secondary and
the model (`tools/protomodels/cbm_iec.py`) cites each: J. Butterfield, "How
the VIC/64 Serial Bus Works", COMPUTE! issue 38, July 1983; M. Steil,
"Commodore Peripheral Bus" part 4 (Standard Serial) and part 2
(TALK/LISTEN), pagetable.com, 2019. The bit polarity (a 1 is DATA released)
and the turnaround and ATN-release delays are from memory and unchecked
(`QUESTIONS.md`).

Timings chosen inside the sources' windows, in ticks of one microsecond (the
host sets TICK_INT: 50 at 50 MHz for the real bus): both bit phases 64 us
(Steil: at least 60 for devices, 20 for controllers; Butterfield: set-up at
most 70), 128 us a bit; CLK pulled 20 us after ready for data (under 200);
100 us between bytes; the listener's EOI threshold 200 us and acknowledge
pulse 80 us (at least 60); 1 ms for the ATN response, the frame handshake
and the turnaround. The tests run the RTL with TICK_INT 10, a bus five times
faster than the real one with every window scaled with it, to keep the RTL
time in budget; the model also runs it at the real speed.

Weaker than the real thing, exactly: the device polls ATN. It sees it within
a few slots while idle, between bytes as a listener and between command
bytes, but not inside a byte and not while it talks; a 1541 answers ATN at
any time within 1 ms. Neither program has SRQ, fast serial (JiffyDOS, the
C128's burst mode) or the empty-stream signal (512 us), and the waits the bus
allows to be unbounded (ready to send, ready for data) have no timeout, so a
partner that dies holding a line holds the program too.

Host words: INQ word 0 is TICK_INT; then operations, op in bits 15:12, the
secondary address in 9:5, the device number in 4:0: op 1 send (followed by
the data words, a byte in 7:0 and bit 8 on the last), op 2 receive. OUTQ:
each received byte with 0x100 if it came with EOI, then 0x4000 | op, or an
error word with the byte it concerns in bits 7:0: 0x81 no device (no DATA
within 1 ms of ATN, or nobody holding DATA when a byte should start), 0x82 no
frame handshake within 1 ms, 0x83 no turnaround within 1 ms. After an error
the bus is released and the rest of a send's data words are dropped. Device
words: INQ TICK_INT, the device number, then the reply bytes (bit 8 on the
last); OUTQ 0x2xx for a SECOND, OPEN or CLOSE byte while addressed, each data
byte with 0x100 for EOI, 0x82xx if its own byte was not acknowledged.

Found by the tests before green: the device read ATN and CLK in different
slots, so a controller that lets both go at once looked like it was ready to
send another command byte (it now reads ATN again one slot after CLK); and a
send to a number no device answers hung in the EOI wait (both programs and
the model controller now check that a listener holds DATA before ready to
send, Steil's "device not present").

PHY-GL-SDF candidate: `test_cbm_iec_host_and_device_together` (both
programs under one RUN, a two-byte send and a two-byte reply).

Wall-clock (Eastern, 2026-11-07), blank file to green: `cbm_iec_host.loom`
first line 12:35, assembled clean 12:38, green on the model 13:00 and on the
RTL 13:06; `cbm_iec_device.loom` first line 12:38, assembled clean 12:40,
green on the model 13:00 and on the RTL 13:06 (the two share one test module
and went green together). RTL: 5 scenarios, 14.9 ms simulated (about 746 k
clocks), 543 s of Icarus with other agents on the laptop. Model: 18 tests,
278 s.

## IRIG-B time code

### IRIG-B time code: `irig_b_gen.loom` and `irig_b_rx.loom`

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). IRIG time codes appear in no
design document. Source: IRIG Standard 200-16, *IRIG Serial Time Code
Formats* (Range Commanders Council, August 2016), read from the RCC mirror
at irig106.org; every figure is cited by section in
`tools/protomodels/irig.py`.

**The code.** IRIG-B sends one frame a second, 100 elements of 10 ms, each
starting with its leading edge: a 0 (and an index marker) is high for 2 ms,
a 1 for 5 ms, a position identifier for 8 ms (Table 5-6). A frame starts
with two 8 ms elements in a row, P0 and Pr, and the leading edge of Pr is
the on-time point of the second the frame carries (3.4, 5.3, Table 5-4).
Seconds, minutes, hours and day of year follow in BCD, LSB first, then the
year (B004..B007), 18 control functions and the straight binary seconds of
the day (B000, B003, B004, B007).

**What hardware is used, and what it was built for.**

- Generator: the deadline-latched pin write (`SETP pin, v, D`, SEMANTICS
  6.10, D-016), built for WS2812, lands every edge on the exact clock edge
  of its tick, so Pr's leading edge *is* the tick that ends the second, not
  the tick plus a code path; and the data memory (`LD`/`ST`, SEMANTICS 6.11,
  D-027), built for device emulation, holds the time of year and the wrap
  table.
- Reader: the level waits (`WAITP`) and reads of the `NOW` tick counter,
  built for I2C/SPI pins and as the deadline timebase, measure every pulse;
  `REV`, built for LSB-first serial protocols, puts the bits in index order.

**What the firmware does that no hardware does.** The whole frame and its
markers; the BCD time of year with its own clock (a carry that ripples up
the frame one field per position identifier, each just before it is sent:
seconds, minutes, hours, day 365 or 366 by the two-digit year, year to
2099; SBS cleared at 2400); the eight coded expressions; on the reader, the
width decision, the P0 Pr search, the check that every position identifier
is in its place, the BCD fields, and the 1 PPS output.

**Timing measured against 200-16.** (Scenario names in
`tools/tests/test_fw_irig.py`.)

- Generator: every width exactly 2, 5 or 8 ms, every leading edge exactly
  on the 10 ms grid from Pr, and Pr to Pr exactly 1000 ticks: 0 clocks of
  error at a whole number of clocks a millisecond (Table C-1 allows 200 ns
  of pulse-to-pulse jitter; with a fractional `TICK_FRAC` the edges dither
  by the one clock of the divider, 20 ns at 50 MHz). The first Pr comes 2
  ms after the last host word; from then on the second is the board
  crystal's, so Pr is as close to UTC as the host's start and the crystal
  make it. The generator does not discipline itself to an external PPS.
- Reader: PPS rises 8 to 11 clocks after the RX pad's rise at Pr (160 to 220
  ns at 50 MHz): 8 fixed (two synchroniser flops, one slot for the SETP, two
  clocks to the pad) plus 0 to 3 for the 4-clock slot grid. That one slot
  is the floor of any Loom input; it is worse than a dedicated capture timer
  would do, and it is the figure to quote. The PPS pulse is Pr's high time
  plus the 10 slots of the width decision.

**Weaker than a dedicated part.** The generator sends the CF bits as 0 and
counts no leap second; the reader reports no CF and needs one whole frame
after a hunt before its first PPS (it predicts each PPS from the frame
before, so a Pr that turns out bad has already raised one). No amplitude-
modulated IRIG-B (B12x): that needs a 1 kHz sine and an envelope detector,
which Loom's digital pins cannot be.

**Size and running together.** The generator takes 160 words (150 of code,
10 of data), 32 more than a quarter, so on thread t it uses thread t + 1's
first 32 words and that thread cannot run (as `lin_slave` and `sent_rx`
spill). The reader takes 118. Together: generator on thread 0
(0x000..0x09F), reader on thread 2 (0x100..0x175, its PPS moved to OUT1),
thread 3 free.

**Schedules.** The generator's 22 deadline pairs are proved for a 1 ms tick
of 40 clocks or more, worst slack 4 clocks (a marker's 8 ms hold the next
group's build and its carry, 79 slots with the leap-year test), nothing
declared bounded. The reader has no `WAITD`; its tightest stretch is the 2
ms low after a position identifier, 19 slots to be back at the `WAITP`,
so its 0.2 ms unit must be 8 clocks or more; and a pulse is measured
between two `NOW` reads at least 7 slots apart, so its shortest visible
width is 28 clocks and the glitch rule (under 0.6 ms) holds for a unit of
10 clocks or more (2,000 at 50 MHz).

**Tests.** Scaled time on the RTL: a 40 kHz board (1 ms = 40 clocks, the
reader's unit 8, a frame 40,000 clocks); only the clocks per tick change,
every count of ticks is a 50 MHz board's. Real seconds on the model: a 200
kHz board, three frames (`test_irig_together_real_time`).

**PHY-GL-SDF candidate:** `test_irig_gen_year_end` (two frames, 80,000
clocks, RTL).

**Wall-clock (2026-11-07, Eastern):** `irig_b_gen.loom` first line 12:45,
assembled clean 12:47, green on the model 13:08 and the RTL 13:10;
`irig_b_rx.loom` first line 12:46, assembled clean 12:48, green on the model
13:08 and the RTL 13:10 (the model `tools/protomodels/irig.py` from 12:42).

## DCF77 time code

### dcf77_gen.loom: DCF77 time code generator

- **Written** 2026-11-07, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): DCF77, the German long-wave
  time signal (77.5 kHz, Mainflingen), as the logic output of a receiver
  module. Hardware reused: the deadline-latched pin write (`SETP pin, v,
  D`, SEMANTICS 6.10, D-016), built so that WS2812 pulses land on the exact
  clock, here landing every second's edges on the exact tick of a 1 ms
  grid; and the FIFOs. No hardware knows a one-bit-a-second code: the
  second grid, the 100 / 200 ms widths, the minute marker, the three even
  parity bits (computed by the program, not taken from the host), the
  61-second minute of a leap second and the seamless hand-over from one
  minute to the next are firmware.
- **What it does**: a DCF77 signal for testing radio clocks and decoders,
  OUT0 high while the carrier would be reduced (a non-inverted module's
  output; swap two `.equ`s for the inverted kind).
- **Host command** (push to thread 0): four words a minute, the 59 bits of
  seconds 0..58 least significant first (word 0 seconds 0..15, word 1
  16..31, word 2 32..47, word 3 bits 10:0 seconds 48..58 and bit 11 L, a
  leap second at the minute's end). Seconds 28, 35 and 58 are ignored: P1,
  P2, P3 are the program's. The host sends the time of the following
  minute, as DCF77 does. Nothing comes back.
- **Timing**, from PTB's description, all exact: a pulse starts every 1000
  ticks and lasts 100 (a 0) or 200 (a 1) ticks, edge on the exact tick;
  second 59 has no pulse; with L, second 59 is a 0 and 60 the marker.
- **A late host**: the next minute's words are popped 200 ms into the
  marker second before it (so INQ, 4 deep, is free for the following
  minute from second 0 on). If one is missing then, the signal stops after
  the marker, as in a transmitter outage, and restarts when the words come:
  one second with no pulse (at least 1.8 s with none in all), then second 0.
- **Rate**: one tick a millisecond. At 50 MHz TICK 50000 (exact). Scaled
  time for simulation: TICK 2, a "millisecond" in 2 clocks, 25,000 times
  faster than real time at 50 MHz (or real time on a 2 kHz clock); the
  program is the same and never sees the clock.
- **Memory**: 72 words of thread 0's quarter. Runs beside `dcf77_rx`
  (tested with the receiver on thread 1).
- **Measured** (model and RTL, scaled; model, real seconds at 8 kHz): every
  rise exactly 2000 clocks (1000 ticks) after the one before, every pulse
  exactly 200 or 400 clocks, no pulse in the marker second, two minutes
  back to back with no gap, wrong parity bits from the host corrected; the
  leap-second minute 61 s with a 0 in second 59; an outage and restart
  with the first pulse 1.8 s after the words (model).
- **Weaker than a dedicated generator**: it does not keep time itself. A
  running clock (BCD carries, month lengths, leap years, the CET/CEST
  change, the announcement bits) does not fit in what is left of the
  quarter; the host computes every minute. It makes only the
  amplitude-modulated code as a logic level, not the 77.5 kHz carrier or
  its phase-modulated code.

### dcf77_rx.loom: DCF77 time code decoder

- **Written** 2026-11-07, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the timed
  waits (`WAITP ... T`, SEMANTICS 6.4), built for PS/2 and I2C timeouts,
  against deadlines written at run time (`CSRW TD`, so a window can be
  2.1 s long), and `DLY` for the glitch filter (DT is separate from TD).
  No hardware knows DCF77: the windows, the marker search, the parity, M
  and S checks, the leap second and the report are firmware.
- **What it does**: decodes a receiver module's logic output on IN0 (high
  during a pulse) and reports every checked minute, or the fault that
  ended it.
- **Report** (pop from thread 0): a minute is four words, dcf77_gen's
  layout with word 3 first: word A bits 10:0 seconds 48..58, bit 11 L (it
  had a leap second), bits 15:14 = 01; then seconds 0..15, 16..31, 32..47.
  It is pushed at the marker, 1.1 s after the minute's last pulse started,
  and carries the time of the minute that begins at the next pulse. An
  error is one word, bits 15:14 = 11, the fault in 11:8 (1 pulse under 40
  ms, 2 over 255 ms, 3 a pulse early, 4 a pulse missing, 5 a parity, 6 M or
  S wrong, 7 no marker or a leap pulse not a 0) and the second in 5:0.
  After an error it hunts for the next marker; a minute is reported whole
  or not at all. The host must read each report within the minute (OUTQ
  holds one).
- **Windows**, ms from a pulse's start (chosen, no source gives them): a 0
  40..150, a 1 150..255, the next pulse 900..1100 after the one before,
  1900..2100 after a minute's last; hunting, 1500 ms of idle after a pulse
  is a marker. Spikes under 10 ms are ignored; the windows are measured
  from the time an edge was first seen, so the filter adds no error.
- **What it needs to start**: a pulse before a marker. The first minute
  after the line has been quiet (the generator's first minute in the
  together test) is not reported: nothing tells which second a pulse after
  a silence belongs to.
- **Measurement**: an edge is timed one to two slots late and compared with
  a deadline on the slot grid; 7 slots of setup follow the end of each
  window, during which an edge is seen late. At 50 MHz that is under 1 us
  against windows of tens of ms. At the scaled tick (2 clocks a "ms") it is
  6 ms and 14 ms, which is why the scaled window-edge tests stay 8 ms
  (widths) and 20 ms (periods) inside the windows; at 8 kHz 2 ms and 6 ms.
- **Memory**: 128 words, exactly thread 0's quarter (trimmed from 155:
  subroutine entries that set TD, error words built with `LDIH`, M and S
  checked at the marker, the finished words kept as a three-register
  queue). Moved to thread 1 it stays in 0x080..0x0FF, beside `dcf77_gen`.
- **Measured** (model; the nominal minute, a parity error and the two
  minute together run also on the RTL): a minute at nominal timing; ten
  faults (short and long pulses, a missing and an early pulse, P2, P3, M,
  S, a pulse in second 59 without A2, a leap pulse of 200 ms) each as its
  error word, then a good minute; a leap-second minute with L; glitches of
  5 and 8 ms in pulses, gaps and the marker ignored, a 20 ms drop read as
  an edge; every width and period at both window edges; one minute in real
  seconds at 8 kHz; a receiver module 40 ms late and +-40 ms on every pulse.
- **Weaker than a dedicated decoder**: no BCD range check and no check
  that consecutive minutes agree (the host has every minute and does
  both); no use of the phase-modulated code, which a logic-level module
  does not deliver; the windows are fixed (`.equ`s).

### Sources

PTB, "DCF77 amplitude modulation" and "DCF77 time code" (ptb.de, Fachbereich
4.4, read 2026-11-07); D. Piester, P. Hetzel, A. Bauch, "Zeit- und
Normalfrequenzverbreitung mit DCF77", PTB-Mitteilungen 114 (2004) Heft 4,
section 4.2 and Bild 5. The second numbers follow from that article's
field order and counts; the weights inside each field (1, 2, 4, 8, 10, 20,
40, 80) are drawn in Bild 5, which did not extract as text, and were taken
from Wikipedia "DCF77": UNCHECKED against PTB's figure. The director should
check Bild 5.

### Gate level

PHY-GL-SDF candidate: `test_dcf77_rx_parity_error` (31 scaled seconds,
about 62 k clocks; an error word at second 28). It runs on the RTL.

### Wall clock (America/New_York, 2026-11-07)

- `dcf77_gen.loom`: first line about 12:35, assembled clean about 12:40,
  green on model and RTL 13:14.
- `dcf77_rx.loom`: first line about 12:41, assembled clean 12:45, green on
  model and RTL 13:14.

## Kansas City Standard cassette

### kcs_enc.loom and kcs_dec.loom: the Kansas City Standard

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). The Kansas City Standard (BYTE,
February 1976, pp. 72-73) records bytes on audio cassette: a 0 is four
cycles of 1200 Hz, a 1 eight cycles of 2400 Hz, at 300 baud; a character
is a start bit (a 0), eight data bits LSB first and "two or more" stop bits
(1s); marks fill the gaps and at least five seconds of them lead a block.
CUTS (Processor Technology) is the same at 1200 baud: one cycle of 1200 Hz
for a 0, two of 2400 Hz for a 1. CUTS's figures come from a secondary
source only (unchecked).

Nothing in Loom was built for audio. The encoder uses the fractional tick
(built for UART baud rates), the deadline schedule and the deadline-latched
`SETP ... D` (built for clock-exact UART and WS2812 edges). One tick is a
2400 Hz half-period, so the tick counter is the oscillator: the level for
tick n is high when `n AND mask` is 0, mask 1 for 2400 Hz and 2 for 1200
Hz. Every bit is 16 or 4 ticks, a multiple of 4, so each bit starts on a
rising edge with whole cycles, exactly BYTE's count, and every edge lands
on its tick's exact clock. What the firmware adds that no hardware does:
the tone synthesis, the framing with two stop bits and the leader.

The decoder uses the edge wait with a timeout (`WAITE ANY, T`, built for
clocked and pulse-width inputs) and `NOW` as a time stamp. It sorts each
half-period into long (1200 Hz) or short (2400 Hz) at the midpoint, counts
2 units for a long half and 1 for a short one, and ends a bit when the
count reaches 16 (300 baud) or 4 (CUTS). The value is 0 when at least half
the units were long. So the tape sets the bit time, as BYTE intends ("bit
clocking information may be extracted from the recorded waveform"), and
only the long/short decision depends on speed. That limit is +-33 % less
the jitter. The tests pass +-25 % with +-10 us of jitter on the model and
-5 % on the RTL. A fixed-window crossing counter, re-anchored at each start
bit, was rejected. At 5 % speed error it is a coin toss by the eighth data
bit (the header gives the arithmetic). A long half while hunting starts a
character. A start bit that counts out as a 1 is dropped as noise. A 0 in
either stop bit sets the framing-error bit. 48 ticks with no crossing (1.5
times a 1200 Hz half-period) inside a character is a dropout: the decoder
reports it and hunts again.

Weaker than a dedicated cassette interface:

- The analog side (recording level, filtering, the playback comparator and
  its hysteresis) is the board's job. BYTE gives no level or tolerance.
- A glitch inside a half-period is not filtered. The decoder only ignores
  edges less than 4 ticks (52 us) after the last one.
- After a dropout, the rest of the damaged character can start a false
  character if it holds a 0. The test uses 0xFF to avoid this, and the
  header documents it.
- The decoder misses edges while PUSH blocks on a full OUTQ, so the host
  must drain OUTQ within four characters.
- Parity is not checked. BYTE makes it optional and leaves it to the eight
  data bits.

Memory: 49 + 72 words. With the decoder moved to thread 1 (0x080 to 0x0C7),
both programs fit on one chip. Deadlines: the encoder has two pairs, both
proved; the worst is 27 slots = 108 clocks against `.tick 120`. The
decoder has no `WAITD`. Its longest edge-to-edge path is 46 slots (184
clocks, counted by hand). A 2400 Hz half-period is 10 400 clocks at 50 MHz.

Tests: `tools/tests/test_fw_kcs.py`. On the RTL, a 2.4576 MHz board
(encoder tick 512 clocks, decoder tick 32) runs `test_kcs_enc_cuts`,
`test_kcs_dec_slow_tape`, `test_kcs_dec_dropout`, `test_kcs_together_300`
and `test_kcs_together_cuts`. The 50 MHz cases, the +-25 % sweep, the
framing errors, the 300-baud encoder alone and the idle tone run on the
model only.

PHY-GL-SDF candidate: `test_kcs_enc_cuts`. Its edges are on exact ticks
and checked to two clocks against the ideal recording, so a timing fault
in the latch path shows.

Wall clock (2026-11-07, Eastern): see PROGRESS.md (kcs_enc first line
13:26, assembled clean 13:31; kcs_dec first line 13:33, assembled clean
13:38; both green on the model at 15:38 and on the RTL at 15:48. The
session was paused by a usage limit from about 13:45 to 15:32).

## SAE J1708

### j1708_node.loom: SAE J1708 node

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). J1708 is the 9600 bit/s
heavy-vehicle serial bus that SAE J1587 messages ride on, and its point for
Loom is bus access by timing: there is no arbitration field and no
controller, only idle times. A message is a MID byte, data bytes and a
checksum (the two's complement of the eight-bit sum), 8N1 bytes no more
than 2 bit times apart; a node may start only after the bus has been idle
for its bus access time, 10 + 2 P bit times for priority P = 1..8, and
reads the bus back as it sends.

What it uses: pins, deadlines and the FIFOs of the M2 core, LD/ST of slice
B (built for the I2C EEPROM's array and USB's descriptors) to hold the
message for a retry, and the tick restart of SEMANTICS 4 (a TICK_INT write
clears the accumulator) to lock the bit grid to every start bit received.
What the firmware does that no hardware does: the UART framing in both
directions, the idle count and the bus access wait, the bitwise read-back,
the release at the bit that lost and the retry, message framing by the
inter-byte gap, and the checksum.

One thread is one node: TX = OUTt (1 = released, into a J1708 or RS-485
transceiver wired open-collector), RX = INt (the bus). The tick is half a
bit (TICK_INT 2604, TICK_FRAC 43 at 9600 bit/s and 50 MHz). The host gives
a header (MID, N = 0..19 data bytes, P - 1) and N data words; the node adds
the checksum. It reports every message on the bus, its own included, as
byte words and a status word (OWN, LOST, FRAMING, OVERRUN, CKERR).

Arbitration is bitwise, as on CAN: a node that sends a 1 and reads a 0 has
lost; its 1 is already a release, so the winner's bit goes on undisturbed,
and the loser receives the rest of the winner's message from that bit and
sends its own after the next bus access time. Two Loom nodes on threads 0
and 2, each with its own pins and the bench wiring the bus, show it:
priorities 2 and 5 go out in priority order, and two priority-4 nodes that
start on the same tick resolve in the MID (0x80 over 0x81 at bit 0), the
winner's message intact on the wire.

Weaker than a dedicated part, said plainly:

- The program is 183 words, more than a quarter: it runs on threads 0 or 2
  and the next thread must not run. Two nodes take the whole memory but
  thread 1's and thread 3's remaining words.
- A start bit that arrives while the idle loop is reading a header from INQ
  is seen up to 20 slots late (about 90 clocks with the synchroniser: 1.7 %
  of a bit at 9600 bit/s); everywhere else within 6 slots, or 1 inside a
  message. Every sample of that byte is that much late. Harmless at 9600
  bit/s; at the tests' 256 clocks a bit it is a third of a bit.
- A node starts within one bit of its bus access time, never before: the
  idle count is in half-bit ticks and the start bit waits for the next tick
  (measured: 22.8 bit times for P = 6, whose access time is 22).
- PIN_OUT resets to 0, which is dominant on the bus: the host sets the TX
  pin high before the transceiver is enabled or the thread runs.
- Messages over 21 bytes (allowed with the engine stopped) are not
  supported. Same-MID collisions are undetectable until the data differ,
  as on any J1708 node.

Sources: the SAE documents are not free; the timings come from Kvaser's
J1708 introduction, Copperhill's J1708/J1587 introduction and Wikipedia,
all secondary, and are marked so in `tools/protomodels/j1708.py`; open
points were recorded outside the repository.

Tests (`tools/tests/test_fw_j1708.py`): chip to model node and model node
to chip at 256 clocks a bit and at 9600 bit/s (the latter from a sender 2 %
fast and 2 % slow, model only), gaps of exactly 2 bit times kept in one
message, a 3-bit gap splitting it, a spoiled checksum, two Loom nodes by
priority and by collision, and the reference model arbitrating on its own.
Every edge is checked against the bit grid of its byte's start edge, every
gap against 2 bit times and every start against the bus access time.

On the RTL the six fast scenarios run 568,831 clocks in all (426 s wall);
the three 9600 bit/s ones are model only.

PHY-GL-SDF candidate: `test_j1708_node_sends_fast` (two messages out with
every edge timed, 84,331 clocks on the RTL).

Wall clock (America/New_York, 2026-11-07): first line written 13:45,
assembled clean 14:05, green on the model 15:40, green on the RTL 15:50.
A usage-limit pause fell between the assembly and the model run, so the
elapsed time overstates the work.

## BLDC motor commutation

### bldc_6step

Six-step (trapezoidal) commutation of a three-phase brushless DC motor from
its Hall sensors. Written on 2026-11-07, after the hardware was complete
(D-032), as an application Loom was not designed for (D-035): motor control
is in no design document and is not a serial protocol at all. Loom has no
PWM unit, no timer capture and no dead-time generator; the firmware is the
commutation table in both directions, the PWM schedule, the dead time, the
invalid-state trip and the speed measurement. The hardware it uses:

- the deadline-latched pin write (`SETP ... D`, SEMANTICS 6.10), built for
  clock-exact bit edges of the serial transmitters: every PWM edge of the
  active high side lands on its tick to the clock while the thread keeps
  polling the Hall sensors;
- `OUT` through a six-pin `OUTGRP` and `IN` through a three-pin `INGRP`
  (6.3), built for parallel buses: the six gates change in one slot, so a
  commutation never passes through a half-written pattern;
- `LD` (6.11), built for device-emulation tables: AN857's two drive tables
  and the dead time are words of the image (the host may patch the dead
  time before `RUN`).

Source: Microchip AN857, "Brushless DC Motor Control Made Easy" (DS00857B),
read 2026-11-07: Figure 4's `FwdTable` and `RevTable` (used unchanged; the
pins are in its drive-word order), page 3 on dead-time control, pages 6-7 on
modulating the high side with the low side left on (about 10 kHz, 256
levels). AN857 gives no dead-time figure: the default 1 us is from memory,
unchecked, and is the board's to set.

Two threads. Thread 0 owns the gates; its tick (host-set) is the PWM step,
250 ticks a period: 20 kHz at TICK 10 and 50 MHz, 10 kHz at TICK 20 as in
AN857. Thread 1 owns only its FIFOs and measures the time between sector
changes in its own tick (TICK 50: 1 us), and replies to any word with the
last sector's length (0xFFFF for none: before two changes, after an invalid
code or a skipped sector, or after 2^15 ticks without a change) and a status
word (change count, measured direction, Hall code). Two threads because the
clocks differ, and so that a host slow to read the speed never delays a gate.

Commands to thread 0: one word, bit 15 the direction (0 = FwdTable,
clockwise), bits 7:0 the duty in ticks; 0 coasts (all off), 1..11 become 12,
223..255 become 222. The duty is read once a period, after the falling edge,
and takes effect at the next period. A new direction, or a change between
coast and a duty, commutates again.

On every change of the Hall code thread 0 replaces its staged edge with a
write to an input pin, writes all six gates off, looks the new word up and
waits the dead time with everything off; then writes the word (high side on)
and starts a new period there. So every switch that turns on has had its
phase's other switch off for at least the dead time, whatever came before,
reversals and skipped sectors included (AN857 notes the normal sequence
needs no dead time; a reversal does). Codes 000 and 111 have word 0: the
trip is the same path, at most 206 clocks from the Hall pad to all six off
(4.1 us at 50 MHz), 110 when no command is being read.

Measured on both backends (`tools/tests/test_fw_bldc.py`, against
`tools/protomodels/bldc.py`): within a sector every pulse is exactly the
duty and every rise exactly 2500 clocks after the last at TICK 10 (the
sector's first rise is the ordinary `OUT` ending the dead time, at most 58
clocks after its tick); the dead time on the pins at least 50 clocks (5
ticks) on a reversal that switches phase A high to low and phase B low to
high directly; all-off within 210 clocks of 000 and 111 entered at two
points of the period; a duty pushed after a rise leaves that period alone
and sets the next; sector lengths to one tick plus the stated 63-clock
detection jitter. On the model only: the duty clamp, the 2^15-tick timeout
of the speed report, and the program closed around a motor model that turns
the commanded way.

Weaker than a dedicated six-step peripheral, and said so in the header: the
low side two neighbouring sectors share is also turned off for the dead
time at every commutation (a small torque loss); the PWM period restarts at
every commutation instead of running free; the trip is a firmware poll, up
to 4.1 us, not a comparator; pulses are 12 to 222 ticks of 250, no 100 %
(fine for bootstrap gate drivers, which need off time). There is no current
sensing, no start-up from standstill without Hall sensors, and no
closed-loop speed control: the host closes the loop from the speed report.

PHY-GL-SDF candidate: `test_bldc_dead_time_on_a_reversal` (one reversal,
every gate edge checked to the clock; about 72,000 clocks with the load, 83 s on Icarus).

Wall clock (2026-11-07, America/New_York): first line 13:28; assembled
clean 13:30; green on the model 15:43 (a usage-limit pause in between);
green on the RTL 15:52 (7 scenarios, 615,000 clocks, 518 s of Icarus on a shared laptop).

## SAE J1850 VPW

### Section

#### j1850_vpw: SAE J1850 VPW node

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): J1850 is in no design document.
It is the GM and Chrysler OBD-II bus: one wire, variable pulse width, a
symbol's level and its length (64 or 128 us) together give the bit, SOF is
200 us active, EOD 200 us passive, EOF 280 us passive, active dominates.

**Hardware it reuses.** The timed waits and NOW for every symbol; the
per-thread output group (OUTGRP and OUT, built for parallel buses), so
that one copy of the code drives OUT0 in thread 0 and OUT1 in thread 2;
LD and ST (built for the 24C02 emulation) for the frame buffers; and the
bit engine's CRC unit (built for USB and CAN) for J1850's CRC-8,
x^8+x^4+x^3+x^2+1, fed with SHO to a pin index that is not writable, so it
computes without touching a pin. The firmware does everything VPW-specific:
the coding by level and length, the timing windows, synchronising every
symbol to the last bus edge, arbitration by watching each edge against its
own schedule, EOD, EOF, the normalization bit and the IFR.

**Pins.** A VPW transceiver's TX and RX pins at logic level (1 = active).
Thread 0 transmits on OUT0, thread 2 on OUT1; the board ORs them into the
bus (the bench's `VpwBus`), and both read the bus on IN0. Each node has its
own output, as the rule for two threads on one wire requires; the input is
shared because WAITP and JP take the pin as an immediate and two copies of
the program do not fit the memory (see "Limits").

**Sources (all secondary; SAE J1850 is not free and was not read).**
NXP/Motorola AN1731 (read): Table 3 pulse widths, Figure 2 coding, pp. 8-9
frame, arbitration and CRC residue 0xC4. The NB's meaning (64 us: IFR
without CRC) comes from search extracts of the Intel 8XC196Lx manual and
the ST92F124 data sheet, the CRC preset and inversion from the CRC
catalogues, the K bit from SAE J2178: all UNCHECKED, see QUESTIONS.md.

| symbol | transmit nominal (AN1731 tx window) | receive window (AN1731) | program, ticks of 2 us |
|---|---|---|---|
| short | 64 us (49..79) | > 34, <= 96 us | sends 32; reads up to 48 |
| long | 128 us (112..145) | > 96, <= 163 us | sends 64; reads 49 to 81 |
| SOF, EOD | 200 us (182..218) | > 163, <= 239 us | sends 100; reads 82 to 119 |
| EOF | 280 us (>= 261) | > 239 us | reads 120 or more |
| IFS | 300 us (>= 280) | > 280 us | waits 150 before a SOF |

The receiver measures in ticks, so its windows are the specification's to
one tick (2 us) at either end; the tests drive symbols 3 us inside each end
of each window, both ends, on the model and the RTL.

**Host words and reports:** as in the program header (a configuration word
with the node's address, 0 for no IFR; frames as a count and one byte a
word; one report per frame sent or received: status, byte count, bytes).

**Limits, against a dedicated controller (Motorola's BDLC).** A node that
loses arbitration lets go and waits for idle, but does not receive the
winner's frame (the BDLC does), and a node with a frame waiting ignores
other frames unless it joins one at its SOF. Each symbol's first 32 us are
not watched: a symbol shorter than 34 us that ends inside them is still
caught (the level is wrong at the 32 us check), but a glitch that ends and
comes back inside them is not; the BDLC has a digital noise filter. The
transmit edges come from OUT in the slot after the deadline (no deadline
latch, whose pin is an immediate), so they are 4 to 11 clocks late, the
same for every edge to within 3 clocks. The two nodes share the RX input.
The IFR answer test checks the target byte and K, not the header type.

**Memory.** 290 words: the code at 0x000-0x0FF and 0x101-0x124 (thread 0's
section), thread 2's reset vector at 0x100 (JMP start), node data at 0x180
(thread 0) and 0x1C0 (thread 2). Threads 1 and 3 must not run. It cannot
run beside another program in the 512-word build.

**Tests** (`tools/tests/test_fw_j1850.py`, scenario names `test_j1850_*`):
chip TX to a model receiver with every symbol in the transmit windows; the
chip's frame answered by a model IFR; model frames to the chip RX; a CRC
error; symbols at both ends of every receive window; the chip's IFR answer;
two Loom nodes arbitrating (the lower header wins, the other retries after
IFS). Model only: an invalid symbol, frames the IFR test must ignore, and
the real rate (2 us ticks at 50 MHz).

**PHY-GL-SDF candidate:** `test_j1850_tx_to_model` (one short frame, every
transmitted symbol checked against the windows).

## Caller ID

### Caller ID (callerid_gen.loom, callerid_rx.loom)

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). On-hook caller ID is the burst
a telephone exchange sends between the first and second ring: a channel
seizure of 300 alternating bits (first a 0, last a 1), a mark signal of 180
(or 80) mark bits, then a message of 8N1 characters at 1200 baud: the
message type (0x80, MDMF), the message length, the parameters (each a type,
a length and data: 0x01 date and time as MMDDHHMM, 0x02 the number, 0x04
the reason it is absent, 0x07 the name, 0x08 the reason it is absent) and a
checksum that makes the byte sum 0 mod 256, then one to ten more mark bits
and the carrier stops. It is a layered protocol on top of a Bell 202 modem,
and Loom has no modem: nothing in it was built for FSK.

Sources: ETSI EN 300 659-1 V1.3.1 clauses 5.1 to 5.3 and 6.1.1 and EN 300
659-3 V1.3.1 clauses 5.2.1, 5.3 and 5.4 (read). Telcordia GR-30-CORE, the
North American document, is not free and was not read: that it uses the
same framing over Bell 202 tones is secondary (decoder datasheets).
`tools/protomodels/callerid.py` gives the clauses and marks what is
unchecked.

**Reuse: extend, not compose.** Both programs extend the shipped Bell 202
programs rather than run beside them. A Loom thread cannot push into
another thread's INQ or read its OUTQ (SEMANTICS 6.7: the FIFOs are host to
thread and thread to host), so a separate framing thread could reach
`bell202_mod.loom` or `bell202_demod.loom` only through a mailbox in data
memory and a shared flag, and both modem programs would have had to change
to use it. Instead the generator carries `bell202_mod.loom`'s oscillator
line for line and the receiver `bell202_demod.loom`'s edge code and sample
loop (8N1 only), with the caller ID layer written around them.

**The generator** takes the message from the host as parameter headers and
data bytes and writes the parameter lengths, the message length and the
checksum itself, into a buffer in data memory (LD/ST, built for device
emulation). Only when the end word arrives does it switch the carrier on
and send the seizure, the mark signal and the message from memory, so the
signal is continuous as EN 300 659-1 clause 5.3 requires whatever the host
does; while it waits for words the carrier is off, so its blocking POPs
cost nothing. It uses the fractional tick (built for UART baud rates), the
deadline schedule and the deadline-latched pin write (built for clock-exact
UART and WS2812 edges): every edge is within the fractional tick's one
clock of the ideal continuous-phase wave. The seizure and mark lengths are
host options in blocks of 10 bits (30 and 18 for the standard; the tests
use shorter ones, see below).

**The receiver** uses the edge wait with its timeout (built for bus
time-outs) and NOW as a time stamp, as `bell202_demod.loom` does. Two
things were new: the Bell 202 demodulator assumes a carrier that never
stops, and a caller ID burst starts and stops, so a silence of 200 ticks
(1.5 bits) ends the burst and the next edge restarts the bit clock; and
while hunting for a start bit the receiver counts the mark bits it samples,
which is how it sees the mark signal. It reports every octet of the message
with its role (type, length, parameter type, parameter length, data) and
an end word with the verdict: checksum good, checksum bad, framing error,
or carrier lost before the checksum. The seizure (SMIN characters of 0x55)
and mark (MMIN bits) thresholds are host options.

**What is weaker than a dedicated part.** A caller ID chip (HT9032 class)
has an analog band-pass filter, a carrier detector and a ring detector; this
needs the filter and limiter in front of RX (the analog part is not Loom's),
and the ring timing (500 ms to 2 s after the first ring, EN 300 659-1 clause
6.1.1) is the host's. The receiver's tone decision is a zero-crossing one,
with `bell202_demod.loom`'s limits (a glitch in mid half-period may cost a
character). The mark-signal length is not checked against 180 +- 25: a
receiver is meant to be lenient. Memory is the real cost: the receiver is
172 words and spills out of its quarter, and the generator's buffer takes
thread 3's quarter, so the pair uses the whole 512 words with two threads.

**Tests** (`tools/tests/test_fw_callerid.py`). The generator's schedule is
proved for a tick of 112 clocks, so a bit is at least 14 784 clocks and a
full 900-bit burst 13 M clocks: 15 minutes of model, half an hour of RTL. So the
generator runs with a shortened preamble (a test option of its
configuration word, not a standard length); the counting the standard's 30
and 18 blocks use is the same, but the standard lengths themselves are not
run through the generator (they are through the receiver and the reference
decoder). The receiver has no deadline and runs at a tick of 16 clocks,
which lets it take full-length 300 + 180 (and 80, and 155) bit bursts with
a full MDMF at +-1 % and with jitter.

PHY-GL-SDF candidate: `test_callerid_rx_number_only` (receiver alone, 0.2
M clocks).

## Sony LANC

### lanc_ctrl and lanc_cam: Sony LANC (Control-L)

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). LANC is the camcorder remote
bus behind the 2.5 mm "LANC" jack: one open-collector wire, 9600 baud, on
which the camera is the clock. Once a video field the camera starts eight
bytes with its own start bits, 1200 to 1400 us apart; the controller writes
its command into bytes 0 and 1, in the slots those start bits open, and
the camera fills bytes 2 to 7 with status. Nothing in Loom was built for a
bus where the other side opens every byte and you must answer inside it.

What each program uses, and what that hardware was built for:

- the open-drain BIDIR pin (`OD_MASK`), built for I2C. Each thread has its
  own pin and the board joins them (PORTING 4); both programs set their
  `OD_MASK` bit, read it back three slots later and set it again (BUGS 14),
  and the pair is tested at all four phases of the slot grid;
- the tick restart on a `TICK_INT` write (SEMANTICS 4), built for the UART
  receiver's start-bit sync. The controller restarts its tick grid at every
  start bit, so each byte is timed from the camera's edge: a camera 2 %
  fast is followed with no change;
- the bit engine's `SHO`/`SHI` with `INV`, LSB first, built for the serial
  protocols: a low line is a 1;
- the timed waits (`WAITP ... T`), built for frame timeouts: the controller
  finds byte 0 as the start bit after a line high for 1.56 ms (a timeout);
- in the camera, the deadline-latched pin write (`SETP ... D`, built for
  ws2812's clock-exact edges): every start bit falls on its exact tick and
  the field period is exact to the clock (1281 x 16 = 20496 clocks in the
  test build, every field); the data memory (`LD`/`ST`, built for EEPROM
  emulation) holds the six status bytes; a run-time deadline (`CSRW TD`)
  takes the field period from the host.

What the firmware does that no hardware does: finding byte 0 from the frame
gap; the byte-slot schedule (write, read or leave alone by the byte's place
in the frame); repeating a command over N frames; the change detection on
the status bytes; on the camera side, the frame schedule and the
command-run reports.

Host words. Controller: INQ first N (frames per command), then one word per
command (`byte0 | byte1 << 8`, for example 0x3418 = 0x18 0x34 play); OUTQ
two words per report (`b4 | b5 << 8`, `b6 | b7 << 8`), for the first frame
and whenever bytes 4..7 change. Camera: INQ first P (field period in ticks:
1536 for 20 ms, 1281 for 16.68 ms), then `(k << 8) | v` to set status byte
k (2..7); OUTQ two words per command run (the command, the number of frames
in a row it arrived in), made in the gap of the first frame that brings a
different command. The camera pushes only when OUTQ has room, so a full
OUTQ drops a report rather than delaying a field.

Sources. Sony publishes no LANC standard. Every figure is secondary:
U. Boehmel, http://www.boehmel.de/lanc.htm ("How SONY's LANC(tm) protocol
works": 104 us bits, 8 start bits from the camera, 1200 to 1400 us start to
start, 20 ms PAL / 16.6 ms NTSC, "A command is valid after 3...4
telegrams", the command tables), and Wikipedia "LANC" (8 bytes, clocked by
the camera at 9600 bit/s). The line levels and the bit order (idle high,
start low, a low data bit is a 1, LSB first) and which bytes the
controller writes are from memory and unchecked: no page that could be
read states them (Boehmel's timing diagram is an image). They are marked
[M] in `tools/protomodels/lanc.py`. The quarter-bit edge window and the
2 ms frame-gap threshold are the model's own and marked [O].

Measured on the pins (model, scaled tick of 16 clocks, a 128-clock bit):
the controller's edges are 20 to 27 clocks late of the camera's grid, a
constant per byte (0.21 bit; window 0.25; at 9600 baud it is 0.5 % of a
bit), the same against a camera 2 % fast; the camera's start bits are
1302.1 us apart (window 1200..1400; 1276 us for the 2 % fast model camera),
its data edges within -1..+7 clocks of its grid, its field exact.

Weaker than a dedicated LANC chip: the controller's write lags the start
bit by up to 27 clocks (0.5 % of a bit at 50 MHz, harmless; it is 21 % at
the 16-clock-tick test speed, where the margin to the camera's mid-bit
sample is 29 %). When the controller's OUTQ is full its report PUSH blocks
and it re-finds the frame from the next gap, so it can lose a frame then;
commands are only counted in frames actually written, so N frames are still
written. The controller does not check what the camera reads back; LANC
has no acknowledge.

Words: 97 + 104 = 201 of 256 in two quarters; each fits its 128.

Tests: `tools/tests/test_fw_lanc.py`. On the RTL (about 600 k clocks):
`test_lanc_ctrl_to_model_camera`, `test_lanc_camera_two_percent_fast`,
`test_lanc_model_controller_to_cam`, `test_lanc_ctrl_and_cam_together`.
Model only: two commands of five frames back to back, the BUGS 14 start
phases, the real rate (9600 baud at 50 MHz) against a model camera.

PHY-GL-SDF candidate: `test_lanc_ctrl_and_cam_together` (both programs,
both pins, about 170 k clocks).

Time from blank file to green: see `PROGRESS.md` (lanc_ctrl first line
16:52, `--strict` clean 16:53; lanc_cam 16:53, 16:54; green on both
backends at the time recorded there).

## DMX512 RDM

### rdm_responder

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). RDM puts a reply path on the
DMX512 pair: a controller sends a packet with start code 0xCC after a
break, and the one responder it names turns the line round and answers
within a window the standard sets (Table 3-4: 176 us to 2 ms). Discovery
finds responders it does not know with DISC_UNIQUE_BRANCH, whose answer
has no break and sends each UID byte as two bytes (b | 0xAA, b | 0x55),
so that several responders answering at once show up as a bad checksum.

What it uses, and what that was built for: the M2 core's pins, deadlines,
timed waits, NOW and FIFOs; LD/ST of slice B, built for the I2C EEPROM's
array, for a 44-byte packet buffer that is rewritten in place into the
response; the bit engine's shift register in manual mode, built for the
synchronous serial programs and USB's and CAN's encoders, which samples
the received data bits (SHI) and sends whole 8N2 slots (SHO). What the
firmware does that no hardware does: break detection by timing low runs
with NOW, the slot receiver, the 16-bit additive checksum both ways, the
UID and broadcast match, the 48-bit discovery range test, the encoded-UID
reply, the parameter handlers and NACKs, the responder delay, and DE.

It answers DISC_UNIQUE_BRANCH, DISC_MUTE, DISC_UN_MUTE, GET DEVICE_INFO,
GET and SET IDENTIFY_DEVICE (IDENT follows it: the "identify" lamp), and
NACKs everything else with the right reason (unknown PID, format error,
unsupported command class, data out of range, sub-device out of range).
Broadcasts, to all devices or to this manufacturer's, are acted on and not
answered. DMX512 packets with other start codes, dimmer data included, are
skipped. The host gives the UID (three words) after RUN and gets two words
per packet meant for the responder (command class and flags, then the PID)
and one word for a packet with a bad checksum.

Timing, measured on the pins (model, `measure.py` in the agent's scratch):

| Figure | Measured | Window (source) |
|---|---|---|
| responder delay, request end to first edge | 200.40 us (DUB), 200.34 us (GET) | 176 .. 2000 us (Table 3-4) |
| response break | 184.0 us | 176 .. 352 us (Table 3-1) |
| response mark after break | 16.0 us | 12 .. 88 us (Table 3-1) |
| inter-slot time in the response | 0 | <= 2.1 ms (Table 3-1 line 2) |
| DUB response end after the request end | 1256 us (24 bytes) | <= 2.9 ms (Table 3-3 line 3) |
| DE rise before the first edge | 3.94 us (one bit, less 3 clocks) | after the request; rule unchecked |
| DE fall after the last stop bit | -1 clock | within a bit; rule unchecked |

A 45-byte DEVICE_INFO response ends 2.38 ms after the request. The same
checks run on the RTL in the four RTL scenarios (`response_violations`
with 8 clocks of slack for the slot grid).

Wall clock (2026-11-07, Eastern): first line 16:56; assembled clean
16:58; green on the model 17:11; green on the RTL 17:24 (4 scenarios, 19.3 ms simulated, about 964 k
clocks, 764 s of Icarus on a shared laptop).

Sources. ESTA's TSP refused the E1.20 download, so the timing table in
`tools/protomodels/rdm.py` is taken from the Open Lighting Project's
firmware documentation, which quotes E1.20-2010's tables by line, and the
packet layout, PIDs and NACK codes from the OLA source. Each figure names
its source; the reference points of the responder delay, the DE rule and
the pair order of the encoded UID are marked unchecked. QUESTIONS.md lists
them.

Weaker than a dedicated responder:

- The mark after break is not checked (E1.20 lets a responder accept down
  to 8 us); a low run over 2^15 ticks (16 ms) wraps NOW.
- Only the first 44 bytes of a request are kept; longer ones are checked
  and NACKed or ignored, which covers everything this program answers.
- The required parameters SUPPORTED_PARAMETERS, SOFTWARE_VERSION_LABEL
  and DMX_START_ADDRESS (E1.20's list, from memory) are NACKed as unknown:
  the brief asked for discovery, DEVICE_INFO and IDENTIFY_DEVICE, and 22
  words of memory are left.
- DMX512 dimmer data is not passed to the host: one thread cannot both
  stream 512 slots to OUTQ and keep the RDM buffer, and dmx_fixture cannot
  run beside it because this program uses every quarter. A fixture with
  RDM would need the two to share a thread's code budget that is not there.
- A framing error anywhere drops the packet; a glitch on a start bit does
  too.
- While it builds and sends a response the line is not watched: correct
  for RDM, where nobody else may talk then.

Memory: 0x001 .. 0x038 run-time data (buffer, UID, flags; not loaded),
0x039 .. 0x04B DEVICE_INFO (loaded; the host may change it), code
0x04C .. 0x1E9. Only thread 0 may be started.

PHY-GL-SDF candidate: `test_rdm_dub_answer_and_turnaround` (one DUB
request and its encoded reply, about 150 k clocks; it exercises the
receiver, the range test, DE and the transmitter, and measures the
responder delay).

## SMPTE linear timecode

### SMPTE linear timecode: ltc_gen.loom and ltc_rx.loom

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Linear timecode (SMPTE ST 12-1)
is the audio-track time code of video and audio tape and of film sync: an
80-bit frame per video frame (hours, minutes, seconds and frames in BCD,
32 user bits, flags, and the 16-bit sync word 0011 1111 1111 1101),
biphase mark coded: a transition at every bit boundary and another in the
middle of a 1, 2400 bit/s at 30 fps. ST 12-1 is not free and was not read:
the bit assignment, the sync word, the polarity bit and the drop-frame rule
come from Wikipedia's "Linear timecode" and "SMPTE timecode" (read
2026-11-07, secondary; each figure cited in `tools/protomodels/ltc.py`;
open readings were recorded outside the repository).

Nothing in Loom was built for timecode or for biphase mark code, and **the
bit engine does not help**. Its Manchester encoder is IEEE 802.3
Manchester, where each half-bit's level is set by the bit; biphase mark
fixes only where the edges are, so the level of a half depends on the whole
history. Biphase mark can be written as NRZI (the engine's USB encoder) of
the half-bit stream 0, ~b, but `SHO` writes its pin in its own slot, on the
4-clock slot grid, with no deadline-latched form, and the doubled words cost
as many instructions as the engine saves. On the receive side the engine's
decoders sample on a fixed tick, and a tape has none: its bit rate moves
with the deck. Both programs therefore do the code in firmware, with
hardware built for other jobs:

- **ltc_gen** lands every edge with the deadline-latched pin write
  (`SETP TX, v, D` then `WAITD 1`, SEMANTICS 6.10, built for WS2812's
  clock-exact pulses), keeping the line level in a register and toggling
  it; and keeps the time and the frame's four data words in the data memory
  (`LD`/`ST`, 6.11, built for the 24C02 emulation).
- **ltc_rx** stamps every edge with a `WAITP` for the level the line must
  go to next (built for the I2C and SPI pins; level, not edge, so an edge
  that comes while the program is busy is late, never lost) and a read of
  `NOW` (the deadline timebase), keeps a window of the last 16 bits in a
  register, normalises bit order with `REV` and parks the data words in the
  data memory.

What the firmware does that no hardware does: the biphase mark code both
ways, the frame and its BCD fields, the polarity bit, the clock with the
29.97 drop-frame rule, the bit-period tracking that follows a deck's speed,
and the sync-word search in both directions.

#### ltc_gen.loom

- **Host words** (push to thread 0): TICK_INT and TICK_FRAC of the
  half-bit, 1/(160 x frame rate) (at 50 MHz: 13,020 + 213/256 at 24 fps,
  12,500 at 25, 10,416 + 171/256 at 30, 10,427 + 21/256 at 29.97); the
  frames a second in BCD (0x24, 0x25, 0x30); 0x400 for drop-frame counting
  (else 0); the first frame's frames, seconds, minutes and hours in BCD.
- **Output**: a sync word, then frames back to back from the host's time,
  bit 0 of each exactly 160 ticks after the last. The user bits, the
  colour-frame flag and BGF0..2 are 0. The polarity bit (27, or 59 at 25
  fps) makes every frame's 0s even, so every frame starts with a rise.
- **Counting**: the next frame is built while the sync word goes out, one
  step in the first half of each of its bits 64..69, so that no loop runs
  between two deadlines: bits 64..67 add the carry to frames, seconds,
  minutes and hours (BCD) and rebuild their words, bit 68 applies the
  drop-frame rule (a minute whose units digit is not 0 starts at frame 2),
  bit 69 the drop-frame flag and the polarity bit.
- **Timing**: every edge lands on the exact clock edge of its tick, so with
  a whole number of clocks a half-bit every edge is on the grid exactly
  (the tests check every edge of every frame against `start + n * half`);
  with TICK_FRAC a tick edge dithers by one clock (20 ns at 50 MHz, against
  a 208 us half-bit). The 20 deadline pairs are proved for a half-bit of
  184 clocks or more, worst slack 8 clocks, on the polarity step (44 slots
  from bit 69's edge to its middle): any board clock of 0.9 MHz or more at
  30 fps.
- **Weaker than a peripheral**: the frame rate is the board crystal's
  (no genlock to a video reference: the host starts the clock by timing its
  last word); user bits and the colour-frame and BGF flags are not settable
  (no host word was spent on them).

#### ltc_rx.loom

- **Host words** (push to thread 0): TICK_INT and TICK_FRAC of the
  measuring unit; the nominal bit period in units (32 to 8,000: at 50 MHz
  and 30 fps a 64-clock unit gives 325).
- **Results** (OUTQ[0]): four words per frame read whole, bits 0..63 in
  frame order whatever the direction (word 0: frames units 3:0, user group
  1 in 7:4, frames tens 9:8, drop-frame 10, colour-frame 11, user group 2 in
  15:12; words 1..3 the seconds, minutes and hours the same way). DIR =
  OUT0 is written before the pushes: 1 for a frame read in reverse. The
  host must read each report within a frame.
- **Decoding**: with T the bit-period estimate, an interval of 2T or more
  is a gap (no bit), 3T/4 or more a 0, less a half, and two halves a 1; a
  lone half before a whole is dropped. T moves half way to each bit's
  period. The 16-bit window reads 0x3FFD after a forward sync word and
  0xBFFC after a reverse one ("00 before, 01 after", which is how the
  direction is told); a frame is reported when two sync words in the same
  direction are 80 bits apart. A corrupted sync word costs its frame and
  the next.
- **Speed**: a bit is read right while its period is between 3T/4 and
  3T/2, a third fast to a third slow against the estimate, and the
  estimate follows within a few bits. Tested: 10 % fast (both backends),
  10 % slow, +20 % and -20 % steps in mid-frame, and a shuttle from 1x to
  2x over four frames (model). A deck that starts more than a third off
  the nominal is not sure to lock (far slow, halves can pass for bits).
- **Timing**: no WAITD and no deadline pair. The longest stretch from an
  edge's stamp to the WAITP for the next edge is a forward report, 51
  slots (204 clocks), so every edge is stamped in its own slot while the
  half-bit at the tape's fastest is 216 clocks or more: at 50 MHz and 30
  fps the program keeps up to 48 times play speed (the unit then limits
  resolution first). The stamp is 2 to 5 clocks after the pad edge plus
  one slot, so intervals carry about 4 clocks of jitter, under 0.1 % of a
  half-bit at the tested 256.
- **Weaker than a peripheral**: no bit-rate or speed report to the host (a
  deck controller would want the speed); the reader cannot tell a stopped
  tape from a gap except by the reports stopping; a PUSH into a full OUTQ
  stalls the reader.

#### Running together

The generator on thread 0 (exactly its 128-word quarter) and the reader on
thread 1 (107 words, DIR moved to OUT1), wired OUT0 to IN0 by the bench,
fit the 512-word memory with threads 2 and 3 free. The reader locks on the
generator's opening sync word and reports every frame
(`test_ltc_together`, both backends; `test_ltc_together_drop_frame`, 29.97
across a minute, model).

#### Tests (`tools/tests/test_fw_ltc.py`)

Both backends: `test_ltc_gen_to_model` (30 fps across midnight, every edge
on the grid, polarity), `test_ltc_rx_reads_model` (user bits set),
`test_ltc_rx_reverse` (25 fps, reverse play), `test_ltc_rx_speed_10_percent_fast`,
`test_ltc_rx_corrupted_sync`, `test_ltc_together`. Model only:
`test_ltc_gen_rates` (24, 25, 29.97), `test_ltc_gen_drop_frame` (a dropped
minute, a tenth minute, midnight), `test_ltc_rx_speed_profiles` (10 % slow,
+-20 % steps, shuttle), `test_ltc_together_drop_frame`, and the model and
assembly checks.

**PHY-GL-SDF candidate**: `test_ltc_together` (both programs, about 95,000
clocks; the deadline-latched edges of the generator and the reader's
`WAITP` stamps on the same netlist).

#### Wall clock (2026-11-07, Eastern)

ltc_gen: first line 16:47, assembled clean 16:55 (128 words 17:01), green on the model 17:19, on the RTL 17:26. ltc_rx: first line 17:00, assembled clean 17:08, green on the model 17:19, on the RTL 17:26.

## EnDat 2.2

### EnDat 2.2 master and encoder (`endat_master.loom`, `endat_encoder.loom`)

Written on 2026-11-07, after the hardware was complete (D-032), as a protocol
Loom was not designed for (D-035). HEIDENHAIN's EnDat is the serial position
interface of their absolute encoders on servo motors and machine tools. It
differs from the shipped BiSS-C and SSI programs in three ways that matter
here: DATA is half duplex (the master clocks out a mode command, then the
line turns round and the encoder answers), the encoder's answer starts after
a delay the master measures (propagation-delay compensation), and the
position comes LSB first with a CRC-5.

Source: HEIDENHAIN Technical Information EnDat 2.2, ID 383942-25, 9/2011,
pp. 4 to 6 (`tools/protomodels/endat.py` quotes the figures used). The CRC-5
polynomial (0x0B) and start value (11111) are not in that document and come
from a forum thread; they, the CRC's inversion and bit order, and which clock
edge each side uses are **unchecked**.

**The frame.** CLOCK idles high. The first falling edge latches the position;
after two clock periods the master sends the mode command "Encoder send
position values", 000111 (three bits and their inverses), then lets go of
DATA; from rise 11 (later by whole periods if the encoder's calculation time
tcal is longer) the encoder sends the start bit, the error bit F1, the
position LSB first and the CRC-5 inverted; the closing rising edge starts the
recovery time tm, during which DATA is high, and DATA low again means ready.

**Master.** CLK = OUT0, DOUT = OUT1, DE = OUT2 (the transceiver's driver
enable), DIN = IN0. A tick is an eighth of the clock period, as HEIDENHAIN
asks of a master that compensates the delay ("at least eight times higher
than the clock frequency", p. 4). From rise 11 the master tests DATA on
every tick; the first tick that sees the start bit measures the cable's
delay to an eighth of a period, and every later bit is sampled 3 + 8k ticks
after it, in the middle of the cell, whatever the delay up to seven eighths
of a period. CLOCK keeps its own fixed phase: every edge is a
deadline-latched write, so the half periods are exact to the clock (the
tests check 240 clocks every time). SHO sends the mode command, SHI samples
the answer while the CRC unit runs the CRC-5 over F1, the position and the
received CRC, and the master compares the residue with the CRC of 11111.
Result: status (ERR, CRC, NOSTART, BUSY, the delay phase 1 .. 8 and the
periods of tcal), position low, position high, for 1 to 32 position bits.

What it does that no hardware does: the mode command and the bus
turnaround, the start-bit search that measures the delay, a sample point
that moves with that delay inside a fixed clock, the split of up to 38 bits
into 16-bit loads, the residue check and the wait for tm.

Where it is weaker than a dedicated master: it clocks at 104 kHz (TICK 60
at 50 MHz), the bottom of the 100 kHz to 2 MHz that EnDat allows without
compensation, against 16 MHz for HEIDENHAIN's own master IP. The limit is
firmware: a sample that completes a 16-bit load costs 13 slots between two
ticks, and a latched edge needs its WAITD committed 5 clocks before its tick
(`.tick 60`, worst slack 8 clocks of 88 proved pairs). It measures the delay
on every frame at its working rate instead of in a slow test run, so a delay
of a whole period or more reads as a longer tcal. It reads position values
only: no other mode command, no parameters, no additional data. And it is
large: 232 words in three quarters, so with the encoder beside it only
threads 0 and 1 run.

**Encoder.** CLK = IN0, DIN = IN1, DOUT = OUT0, DE = OUT1, SCR = OUT2. It
answers "Encoder send position values" with a position the host sets (four
INQ words: n, ERR, BADCRC and TCAL; position low; position high; the cable
delay in ticks). It checks the mode command and answers any other with
F1 = 1. It plays the cable as well: SHO writes each bit to the scratch pin
SCR the moment it is computed (so SCR shows the undelayed stream), JP reads
it back, and the bit goes to DOUT as a deadline-latched write DELAY ticks
after the rising edge, with `CSRW TD` setting the deadline. TICK 4 gives an
80 ns delay step and tm = 250 ticks = 20 us (EnDat 2.1's 10 to 30 us). The
reaction is 4 * DELAY + 3 to 4 * DELAY + 14 clocks (14 to 24 for DELAY 0 to
2). No deadline pairs: every wait is an edge with a timeout. Weaker than a
real encoder: one mode command, a clock limited by its work between edges
(periods of the delay plus about 30 slots), and tcal in whole periods.

**Tests** (`tools/tests/test_fw_endat.py`, 18 scenarios on the model, 11 of
them on the RTL): the master against the model encoder at two cable delays
(10 clocks and 330, beyond half a period), F1 and a bad CRC, lengths at the
load boundaries (model only), BUSY and NOSTART (model only); the encoder
against the model master at 104 and 195 kHz with DELAY 0 and 30, F1, a bad
CRC and a wrong mode, a longer tcal (model only); the master reading the
encoder through the bench's DATA pair with DELAY 2 and 70. Every frame
checks CLOCK's half periods (exact, and inside tHI/tLO 0.2 .. 10 us), the
mode bits the encoder read, tm inside 10 .. 30 us, and no contention on
DATA.

**PHY-GL-SDF candidate:** `test_endat_master_reads_encoder_delay_2` (both
programs, the turnaround on a real pad pair, two frames).

**Wall-clock (2026-11-07, Eastern):** endat_master first line 17:02,
assembled clean 17:07, green on the model 17:10, on the RTL 17:31.
endat_encoder first line about 17:11, assembled clean about 17:13, green on
the model about 17:16, on the RTL 17:31 (one RTL run of both).

## MDB vending bus

### mdb_ctrl.loom and mdb_cashless.loom: MDB vending machine bus

MDB/ICP (Multi-Drop Bus / Internal Communication Protocol, NAMA) is the
bus between a vending machine's controller (the VMC) and its coin
changer, bill validator and cashless readers. It was written for Loom on
2026-11-07, after the hardware was complete (D-032), as a protocol Loom
was not designed for (D-035). Source: MDB/ICP Version 4.3 (NAMA, July
2019; cashless section September 2020). The brief asked for 4.2, which
could not be fetched; sections 2 and 3, which these programs rest on, are
unchanged in 4.3 by its revision notes (`QUESTIONS.md` item 1).

**What is unusual about it.** MDB characters have **nine** data bits:
start, eight data bits, a *mode bit*, stop, at 9600 baud (2.1). The mode
bit marks the ADDRESS byte that starts a controller's block and the last
byte of a peripheral's answer. Common UARTs are 8-bit, and so are all the
shipped UART programs. On Loom the ninth bit costs nothing: the bit
engine's shift register in manual mode (SEMANTICS 6.9), built for the M2
serial programs, shifts as many bits as `CNT` says, so with `CNT = 9` the
mode bit is simply the ninth bit `SHO` sends or `SHI` reads, right where
MDB puts it. The rest is firmware: the CHK (the sum of the block's bytes,
2.2), the mode-bit rules, the ACK (00H) / NAK (FFH) decisions, t-response
(5.0 ms) and t-inter-byte (1.0 ms) from 3.2, the controller's repeats,
and the cashless device's commands (RESET, POLL, VEND REQUEST; JUST RESET,
VEND APPROVED, VEND DENIED; 7.4.1, 7.4.4, 7.4.5).

**mdb_ctrl** (thread 0) sends the blocks the host gives it (n, then n
bytes; it sets the mode bit on the first), adds the CHK, waits TRESP for
the answer, reads to the byte with the mode bit, ACKs a good data block,
NAKs a bad one, and repeats the block after a NAK, a bad CHK or a silence
(2.2, examples 2.5 D and E) up to TRIES attempts. The host gets each
answer byte (nine bits, mode bit in bit 8) and a status word (bytes,
attempts, TMO / CHK / NAK / FERR). **mdb_cashless** (thread 2, address
10H) reads every ADDRESS byte, takes the blocks for its address, NAKs a
bad CHK, ACKs RESET and VEND REQUEST, and answers POLL with the pending
data block (JUST RESET after a reset; VEND APPROVED with the host's amount
or VEND DENIED once the host has decided) or ACK. A data block stays
pending until the controller ACKs it, so a NAK or a silence brings it
again at the next POLL (2.2). The host sees RESET, VEND REQUEST (price,
item) and each delivered block as events on OUTQ[2] and decides a vend
with one INQ[2] word. Both programs together take 302 words of code and
fit one 512-word image with their data (threads 1 and 3 cannot run beside
them).

**Weaker than dedicated hardware, exactly:**

- Back-to-back bytes leave half a bit between a stop bit's middle and the
  next start bit, and the receivers must be watching RX again inside it:
  32 clocks at the test rate (64 clocks a bit, TICK 8), less when the
  sender is fast. Both programs therefore handle each byte between its
  mode bit and its stop bit, re-arm in 5 or 6 slots, and anchor the start
  bit (`SETD 0`) in the slot right after the `WAITP` that saw it, so a
  byte is timed from at most about 10 clocks after its edge. On the model
  a sender from 1.5 % fast to 3 % slow is read at TICK 8 (3.2 asks for
  +1 %/-2 %; the scenarios test those two). The first version did the
  work after the stop bit (17 slots) and read every second byte one bit
  late at the test rate; the second anchored inside `rxbyte`, three slots
  after the edge, and lost a sender 1 % fast on a seven-byte block (the
  lateness grew by about 6 clocks a byte). Both were found on the model.
  At 9600 baud half a bit is 2604 clocks and the limit is far away.
- The device ends a controller block by GAP ticks of silence (default 10
  bits, over t-inter-byte), not by each command's length; that spends
  about 1 ms of the 5 ms t-response, and works for any command.
- Only RESET, POLL and VEND REQUEST are understood. Other commands with a
  good CHK are ACKed and ignored, so a Level 01+ controller's set-up
  sequence (7.4.1) would not get READER CONFIGURATION DATA; the states of
  7.2 and the out-of-sequence rule of 7.3 are not kept.
- RET is never sent by the controller and is treated as NAK by the device
  (repeated at the next POLL, not at once).
- The bus reset (t-break, 100 ms) is neither generated nor detected, and
  the non-response time (5 s, 7.5) and the 10 s RESET rule (2.4.3) are the
  host's.
- The vend amount from the host is 15 bits (bit 15 says denied), so the
  FFFFh token amount cannot be sent.

**Tests** (`tools/tests/test_fw_mdb.py`, L3-MDB; scenario names all start
`test_mdb_`). The controller against `ModelCashless` (a reference device
that ends blocks by command length, independent of the firmware): RESET /
POLL / VEND REQUEST / POLL with every byte checked against 2.1, 2.2 and
3.2; a JUST RESET with a bad CHK (NAK, repeat, ACK); a silence (repeat
after a full t-response); a peripheral slower than t-response (three
attempts, each after a full t-response, TMO); the same at 9600 baud
(model only). The device against `ModelController`: the reset sequence, a
VEND REQUEST, ACK until the host decides, VEND APPROVED; VEND DENIED
repeated while the controller withholds its ACK; a RESET with a bad CHK
(NAK, not acted on); a POLL to another address ignored; a controller 1 %
fast and 2 % slow (model only). And the controller against a device 1 %
fast and 2 % slow (model only). Both programs wired together through the
bench: RESET, POLL, VEND REQUEST, POLL before and after the host's
decision, both lines timed.

**PHY-GL-SDF candidate:** `test_mdb_cashless_bad_chk_nak` (short: two
blocks and two answers).

**Wall clock** (America/New_York, 2026-11-07): see PROGRESS.md.

## ISO 9141-2 K-line

### kline_tester.loom and kline_ecu.loom: OBD-II on the ISO 9141-2 K line

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). The K line is the single-wire
OBD-II bus of 1996-2008 cars: the tester wakes the ECU with its address
0x33 sent at **5 baud** (200 ms a bit, 2 s for the byte), the ECU answers
at 10400 bit/s with the sync byte 0x55 and two key bytes, the tester
returns key byte 2 inverted and the ECU the address inverted; then the
tester sends requests (68 6A F1, mode, PID, checksum) and the ECU answers
(48 6B, its address, data, checksum), the checksum being the byte sum
modulo 256, with the inter-byte and inter-message times W1 to W5 and P1
to P4.

Loom has no UART and nothing slow: every bit is a `SETP` or a `JP` on a
deadline. Each program runs on two ticks it writes itself, through
`TICK_INT` and `TICK_FRAC`, the divider built so that the host could pick
one rate: a 1 ms tick for the 5-baud byte and every W and P time, and a
half-bit tick (2403 + 218/256 clocks: 10400.0 bit/s at 50 MHz) for the
bytes. The write's side effect, the restart of the tick grid (SEMANTICS
4), synchronises each received byte on its own start edge, and the ECU's
5-baud receiver restarts the ms grid on the address's start edge and
samples each 200 ms bit in its middle. What no hardware does here: the
5-baud transmitter and receiver, the key exchange and its check, the
W and P windows (each time-out is the standard's maximum plus one ms
tick), the header and checksum checks and the table look-up. The ECU
needs LD/ST (slice B, built for the I2C EEPROM's array) for its table
and request buffer.

Host interface. Tester: one word {mode, PID} per session; OUTQ[0] gets
key byte 1, key byte 2, every response byte and a status word (bit 15
set; bits 14:12 good, no sync, no key, no inverted address, no response,
bad checksum; bit 5 a byte dropped on a full OUTQ; bits 4:0 the response
length). ECU: a table of up to four entries ({mode, PID}, n <= 6, the
data bytes) once; OUTQ[2] gets one report per event (session open, wrong
or missing inverted key, request answered or why not, session closed
after 5 s without a request).

Sources. ISO 9141-2 is not free and the scanned copy found could not be
read here, so every figure is secondary: the DG Technologies Gryphon
KWP card manual's timing defaults (W1 60..300, W2 5..20, W3 0..20, W4
25..50, W5 >= 300, P1 0..20, P2 25..50, P3 55..5000, P4 5..20 ms) and
m0agx's K-line notes (sequence, headers, checksum, key bytes 08 08 or 94
94, the example frames). `tools/protomodels/kline.py` cites both and is
written from them; `QUESTIONS.md` item 1 asks for the check.

The programs' own times, from one stop bit's end to the next start edge:
tester W5 300 ms of idle line, W4 30, P3 70, P4 10 ms; ECU W1 100, W2 10,
W3 10, W4 30, P2 30, P1 5 ms. Measured on the line (the RTL-scale build
on the golden model, in scaled ms; the slots between deadlines add about
2 ms there, nothing at 50000 clocks a ms): W1 102.8, W2 12.2, W3 12.2,
W4 35.4 and 34.2, P3 74, P4 12.0, P2 42 (30 plus the table look-up),
P1 7.0; every one inside its window, every bit edge within 2 slots of its
byte's grid.

Tests (`tools/tests/test_fw_kline.py`). The programs are assembled in
three builds by changing their three rate lines: `real` (1 ms, 10400
bit/s), `model` (the ms tick a hundredth, the real bit rate: 2.4 M clocks
a session) and `rtl` (the ms tick 1/2000, 25 clocks, so a 5-baud bit is
5000 clocks, and a 300-clock bit: 130 k clocks a session); the deadline
checker proves all three, and the models take the same scale. On the RTL:
the tester with a model ECU, the ECU with a model tester, the two
together, a wrong inverted key (no session) and a bad request checksum
(not answered). On the model only: both directions at the real bit rate,
a bad response checksum, no ECU, no response, a second table entry and
an unknown PID, another ECU address, and (opt-in, about 40 minutes) the
whole session in real time.

The five RTL scenarios take 15.1 ms of simulated time (756 k clocks) and
336 s in Icarus. PHY-GL-SDF candidate: `test_kline_tester_and_ecu_together`
(rtl build, 3.79 ms simulated, about 190 k clocks with the image load).

Weaker than a dedicated K-line controller (an ELM327, say): one request
per session and no keep-alive; no fast init (ISO 14230), no L line; the
programs do not read back their own bits, so a collision is not seen; the
ECU has one address and fixed key bytes and answers single frames of up
to six data bytes. Neither program measures the ECU's rate from the sync
byte (ISO 9141-2 fixes 10400 bit/s). Together they take 362 of the 512
words, so nothing else runs beside them (threads 1 and 3 must not be
started).

Wall clock (2026-11-07, America/New_York): kline_tester first line 13:28,
assembled clean 15:34 (a usage-limit pause of about two hours came
between), green on both backends 16:10. kline_ecu first line 15:33,
assembled clean 15:37, green on both backends 16:10 (the first two RTL
runs failed only in the test's line decoder, see PROGRESS.md).

## NMEA 0183 to an LCD

### bridge_nmea_lcd.loom: GPS (NMEA 0183 RMC) to an HD44780 display

- **Written** 2026-11-07, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035). Hardware reused: the M2 core
  (pins, the OUT and IN pin groups and OEP for the LCD's 4-bit bus,
  deadlines, timed waits), data memory through `LD`/`ST` of slice B (built
  so device emulators can keep a register file) for the parsed fields, and
  a shared flag (`SIG`/`WAITS`) between the two threads. Loom has no UART
  receiver and nothing that knows a text protocol: the 8N1 sampling, the
  sentence framing (`$`, commas, `*`), the XOR checksum and its two hex
  digits, the sentence-type test, the field split into fixed slots, the
  triple buffering and the display layout are all firmware.
- **What it does**: a bridge with no host in the data path. Thread 1
  receives a GPS receiver's sentences on IN0 and parses each character
  between its stop bit and the next start bit; thread 0 drives an HD44780U
  LCD (2x16) and redraws it on each good RMC sentence:

  ```
  161229 3723.247N      time hhmmss, latitude ddmm.mmm, N/S
  A     12158.341W      status, longitude dddmm.mmm, E/W
  ```

  A status V (or anything but A) shows the time and the V, and no
  position. A sentence with a bad checksum, a bad hex digit, a control
  character or a framing error before its end, fewer than seven commas, or
  another type (GGA, GSV, RMB...) changes nothing: not one byte is sent
  to the LCD. A `$` anywhere starts a new sentence, so a sentence cut by
  noise costs only itself.
- **Host**: loads the image, sets thread 1's `TICK_INT`/`TICK_FRAC` to an
  eighth of a bit (9600 baud at 50 MHz: 651 + 11/256; 4800 baud: 1302 +
  22/256) and starts threads 0 and 1. Threads 2 and 3 must not be started
  (their reset vectors hold thread 1's spill and thread 0's subroutines).
- **Sources** (secondary; NMEA 0183 itself is not free): SiRF "NMEA
  Reference Manual", 1050-0042 Rev 2.1, December 2007, Table 1-11 (RMC
  data format) and Table 2-1 note 3 (the checksum); E. S. Raymond, gpsd
  "NMEA Revealed" (encoding conventions, the 82-byte limit, 4800 and 9600
  baud). The LCD timings are hd44780_4bit.loom's, unchanged (HD44780U
  datasheet ADE-207-272(Z)).
- **The parser's budget, counted by hand.** The deadline checker cannot see
  it: it runs from the stop bit's `WAITD` to the next `WAITP`, which is
  unbounded. Its longest path is the first comma (the address field closed
  and tested for `RMC`, the next slot looked up): 55 slots, 220 clocks; a
  stored character costs 20 slots, the checksum's last digit with a void
  fix 43, a `$` 28 (each counting the `WAITP` that ends it, as the 55
  does). Half a bit at 9600 baud and 50 MHz is 2604 clocks, so
  a real GPS leaves the parser twelve times its need. If a path ran past
  the next start edge, `WAITP` would find the line already low and `SETD`
  would anchor late by the overrun; the tests run at 57600 baud at 25 MHz
  (half a bit 217 clocks), where the first comma overruns by a slot or
  less and the next characters, which take 80 clocks, catch up.
- **Memory**: 423 of 512 words. A parser in Loom firmware is the large part:
  thread 1's code is 138 words (receiver 21, parser 117) and spills 44
  words into thread 2's quarter; the three buffers take 78. The layout is
  data (11 words): changing what is shown where needs no new code.
- **Weaker than a dedicated part**: one character's work must fit in half a
  bit at the clock in use (fine at GPS rates); fields are cut to their
  slots, not rounded; only RMC is read (GGA's altitude and satellite count
  are ignored); the checksum's hex digits must be upper case.
- **Tests** (`tools/tests/test_fw_nmea.py`, 7 on the model, 1 of them on
  the RTL): the model against SiRF's example (checksum 0x10) and the
  parser's refusals; `--strict` with no diagnostic and the word map; a good
  RMC shown and a bad checksum ignored (no LCD byte at all; **RTL**, 25 MHz,
  57600 baud, 395,000 clocks); a void fix (V, with and without position
  fields) showing time and status only; a sentence split by line noise (a
  garbage character, a break, a sentence cut short by a new `$`) dropped
  and the next one shown; GGA, GSV and RMB ignored back to back with SiRF's
  example and a u-blox GNRMC (long fields cut); 9600 baud in a 12 MHz build
  on the slowest LCD. Every body checks the LCD model's bus timing (p.49
  minimums), the busy rule and that no line is driven both ways.
- **PHY-GL-SDF candidate**: `test_nmea_rmc_shows_and_a_bad_checksum_is_ignored`
  (runs on the RTL).
- **Wall clock** (2026-11-07, Eastern): started 17:20; first line of the
  program about 17:28; assembled clean about 17:35; green on the model
  about 17:47 and on the RTL at 17:51 (the RTL scenario took 6.5 minutes
  of Icarus on the shared laptop, 395,000 clocks).

## IEC 61158-2 MBP frames

### IEC 61158-2 MBP: mbp_tx.loom and mbp_rx.loom

- **Written** 2026-11-07, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): the 31.25 kbit/s Manchester
  bus powered physical layer of IEC 61158-2, under Foundation Fieldbus H1
  and PROFIBUS PA, at the logic pins of a media attachment unit (MAU).
  Sources are secondary (the standard is not free): Fisher-Rosemount
  US 7,694,061 B2 for the frame (preamble, SD, ED, N+ and N-, 32 us bits)
  and Kuphaldt, *Lessons in Industrial Instrumentation*, for the
  polarity. Checked on 2026-12-19 against two open drafts from 1992 that
  were filed with IEEE 802.11: the ISA-dS50.02 Part 2 physical layer
  draft (ISA/SP50-1992-236P, the precursor of IEC 61158-2; document
  P802.11-92/73) and Draft 10 of the IEC/ISA fieldbus data link
  specification as quoted in P802.11-92/96. The first confirms the
  preamble, the SD, the ED, MSB-first octets and that a receiver may see
  as few as four preamble bits; the second gives the FCS. The rate and
  jitter tolerances are still unchecked.
- **Correction, 2026-12-19: the frame check.** The programs shipped on
  2026-11-07 with CRC-CCITT (polynomial 0x1021, receiver residue 0x1D0F),
  written from memory and marked unchecked. That was wrong. The data
  link draft (7.1.1, Eq. 5, Eq. 10 and NOTE 4) gives the polynomial
  0x1DCF (x^16+x^12+x^11+x^10+x^8+x^7+x^6+x^3+x^2+x+1), an all-ones
  preset, the complement sent, MSB first, and the receiver's constant
  remainder 0xE394; the RevEng CRC catalogue's CRC-16/PROFIBUS (alias
  CRC-16/IEC-61158-2) has the same parameters, with the check value
  0xA819 for "123456789", which a model test now checks. The fix is
  commit 7e69c73. Only two constants changed (`CRC_POLY` in both
  programs, and the receiver's residue): the bit engine's serial CRC
  takes any 16-bit polynomial (SEMANTICS 6.9), so no word was added and
  the programs are still 97 and 127 words. Before the fix a frame from
  `mbp_tx` would have failed a real receiver's check, and `mbp_rx` would
  have rejected a real sender's frame. The tests did not catch it: they
  take the FCS from the reference model (`tools/protomodels/mbp.py`),
  which had the same polynomial.
- **Polarity, where the sources disagree.** The 1992 ISA draft (Table 5
  and Figure 6) and the patent make a 1 a high-to-low mid-bit transition;
  Kuphaldt makes it low-to-high. At the logic side the MAU may invert the
  line anyway, so polarity is a setting: `POL = 0` (Kuphaldt) as shipped,
  `POL = 1` (the draft and the patent) the other; the delimiter patterns
  follow it. `POL` is an assembly-time constant, the same in both
  programs: the host cannot flip it at run time, only by reassembling.
- **The point for Loom.** A PhPDU is a preamble (`10101010`, one to eight
  octets), a start delimiter `1 N+ N- 1 0 N- N+ 0`, the octets, a 16-bit
  FCS and an end delimiter `1 N+ N- N+ N- 1 0 1`. N+ and N- are a level
  held for a whole bit, which no Manchester data bit makes. The shipped
  Manchester encoder (D-026) cannot make them and the decoder cannot tell
  them from a coding error. The firmware does both:
  - **Transmit**: the same bit engine switches encoding at the delimiter
    boundaries. Preamble, octets and FCS go through the Manchester encoder
    (`ENC = 2`, two `SHO` a bit); each delimiter goes through the engine
    in NRZ mode (`ENC = 0`) as its sixteen half-bit levels in one `LDSR`
    (`0x718E` and `0x7319`), one `SHO` a half-bit. A `BE_CFG` write
    between two half-bits switches the code; it clears only the encoder's
    half-bit state, which is 0 at a bit boundary anyway.
  - **Receive**: the decoder's `T` flag says "no transition in this bit".
    For every bit the firmware keeps the decoded value s (the second
    half's level) and a violation bit v (`T`). The pair is lossless:
    v = 0 means the halves were ~s, s; v = 1 means both were s, that is
    N+ for s = 1 and N- for s = 0. So the last eight bits are known
    exactly and a delimiter is an exact match of eight (s, v) pairs: SD is
    s = 0xD2, v = 0x66; ED is s = 0xD5, v = 0x78. Inside a frame an octet
    with any violation that is not exactly the ED is a coding error and
    ends the frame. No delimiter detector in hardware is needed: the
    match is exact, against all sixteen half-bits.
- **Hardware reused**: the bit engine's Manchester encoder and decoder
  (built for a generic IEEE 802.3 line), its NRZ shift mode (built for SPI
  and UART), its serial CRC (built for USB's CRC16) with the IEC 61158-2
  polynomial 0x1DCF (CRC-CCITT before the 2026-12-19 correction), the tick restart on a `TICK_INT` write (built for the UART
  and Manchester receivers) on every mid-bit edge, and `WAITB ... T` as a
  non-blocking FIFO test inside the frame. What no hardware does:
  preamble, delimiters, the N+/N- versus coding-error decision, preamble
  lock, the FCS complement and residue check, transmit enable, underrun
  and overrun handling.
- **Host words.** `mbp_tx` (thread 0): a header (bits 7:0 n octets, bits
  11:8 preamble octets, 0 meaning 1), then n words of one octet each; it
  answers one word per frame on OUTQ[0], 0 sent or 1 underrun (INQ empty
  when an octet was due: TXE drops at once, so receivers see a coding
  error). `mbp_rx` (thread 1): every octet after the SD (the two FCS
  octets included), then a report: bit 15, bit 14 bad FCS, bit 13 coding
  error, bit 12 overrun (OUTQ full when an octet was due, or more than 255
  octets), bits 7:0 the octets pushed.
- **Timing.** One tick is a quarter bit, written by the host: TICK 400 at
  50 MHz is 31.25 kbit/s exactly, and 400 is a multiple of the 4-clock
  slot, so every transmitted edge is on its half-bit grid. The receiver
  samples the second half at M + 1q and the next bit's first half at
  M + 3q from each mid-bit edge M, takes the next mid-bit edge in
  [M + 3q, M + 5q) (+-8 us) and restarts its grid there, so a sender off
  rate never accumulates: 0.2 % of a 560-bit frame is more than a bit.
  A bit with no edge in the window (N+, N-, or noise) keeps the last
  grid for one bit. Lock: three edges 4q apart with the level held between
  them, which only mid-bit edges of a `1010` run give; then the SD is
  searched a bit at a time for 80 bits; three violations in a row (the SD
  has at most two) drop the lock.
- **Proved tick.** Both programs are proved at 100 clocks a tick, so any
  slower tick too. The receiver sets that bound: after a timed-out
  `WAITE` (the bit after an N+ or N-) the checker takes the `SETD`'s phase
  as unknown, so its pair has `(k - 1) * P + 4` clocks, and the 22-slot
  octet path needs P >= 84. The RTL tests run at TICK 100, a 12.5 MHz
  board: the same waveform in microseconds.
- **Memory**: `mbp_tx` 97 words of thread 0's quarter, `mbp_rx` 127 words
  of thread 1's; no data memory. The two load and run together.
- **Measured** (pins, model and RTL): at 50 MHz (TICK 400) every TX edge
  is 800, 1600 or 2400 clocks from the last (one, two or three half-bits;
  three only beside an N+ or N-), 0 clocks off the half-bit grid against
  +-1.0 us, rate error 0 against +-0.2 %; TXE rises 1884 clocks before the
  first edge and falls on the clock of the ED's last half-bit, with TX.
  The reference decoder reads every frame back with a good FCS and the
  preamble length sent (8, 16 and 64 bits). The receiver takes frames from
  a sender at +0.2 % and -0.2 % with +-1.0 us jitter (RTL, 4 octets; model,
  64 octets at 50 MHz) and at +-3.2 us (model).
- **At the signed-off clock, 45.45 MHz** (added 2026-12-19). A quarter
  bit (8 us) is 363.6 clocks; TICK 364, a multiple of the 4-clock slot,
  makes a bit 1456 clocks: 31.219 kbit/s, -0.0999 % (1e9/22 / (1456 x
  31250) - 1), inside the +-0.2 % tolerance (itself unchecked). On the
  model, both programs through the MAU echo send and take a four-octet
  frame with a two-octet preamble: every TX edge is a whole number of
  728-clock half-bits from the first (0 clocks off the grid), the fitted
  rate error is the -0.0999 % above, and the reference decoder reads the
  frame with its FCS. The receiver at TICK 364 then takes a frame from
  the reference source at exactly 31.25 kbit/s with +-1.0 us of jitter,
  so the sender is 0.1 % faster than the receiver's grid. The RTL runs
  the same clock on a scaled tick, 120 (a bit is 480 clocks, 94.70
  kbit/s, 3.03 times the real rate): the frame in clocks is the
  real-rate frame scaled by 120/364, and the nominal rate is scaled the
  same way, so the rate error is again -0.0999 % (`test_mbp_45mhz_real_rate`
  on the model, `test_mbp_45mhz_scaled_tick` on both backends).
- **Wall clock** (2026-11-07, Eastern): `mbp_tx` first line 18:07,
  assembled clean before 18:14; `mbp_rx` first line after that, assembled
  clean before 18:14; model green 18:14 (12 fast scenarios) and 18:17 (the
  5 at 50 MHz); RTL green for both 18:21 (8 scenarios, 18:15 to 18:21).
- **Weaker than a dedicated MAU/MAC pair**: the receiver needs four
  preamble bits to lock (a repeater may shorten a preamble); the receive
  report counts octets up to 255; frames are not checked for the
  inter-frame gap or for jabber; the polarity and the FCS are each one
  constant to change, and the FCS is read from a 1992 draft and a
  catalogue, not from IEC 61158 itself.
- **PHY-GL-SDF candidate**: `test_mbp_tx_and_rx_together` on the 12.5 MHz
  board (one three-octet frame through the MAU echo, about 30,000 clocks
  after the load); for a run at the signed-off clock instead,
  `test_mbp_45mhz_scaled_tick` (45.45 MHz, TICK 120, one three-octet
  frame through the MAU echo).

### Open points (updated 2026-12-19)

1. Polarity: Kuphaldt makes a 1 low-to-high (`POL = 0`, kept); the
   patent and the 1992 ISA draft (Table 5: a 1 is a high-to-low mid-bit
   transition) say the opposite. The MAU may invert at the logic side, so
   `POL` stays an assembly-time setting (one `.equ` in each program).
2. FCS: answered and corrected on 2026-12-19 (polynomial 0x1DCF, residue
   0xE394; see above). Still a reading of a 1992 draft and a catalogue,
   not of IEC 61158 itself. It was CRC-16 CCITT (residue 0x1D0F) from
   memory until then.
3. Octet bit order MSB first: confirmed by the 1992 ISA draft, clause 7.
4. 0.2 %, 1.0 us, 3.2 us: still unchecked (the draft copy read leaves out
   its 31.25 kbit/s MAU clause; the Fieldbus Foundation wiring and
   installation guide AG-140 gives no timing figures).

## Magnetic stripe

### magstripe_reader.loom and magstripe_emu.loom (magnetic stripe, F2F)

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Nothing in Loom was built for
magnetic stripes or for F2F ("Aiken biphase": a flux transition at every
bit cell and one more in the middle of a 1).

**Hardware reused.** The reader times every transition with `WAITP ... T`
(built for the I2C and SPI pins) against a time-out it writes straight into
`TD` with `CSRW TD` (built for the deadline schedule), reads `NOW` (the
deadline timebase), keeps the whole swipe in the data memory (`LD`/`ST`,
D-027, built for 24C02 emulation) and checks parity with `PAR` (built for
the UART's parity bit). The emulator lands every transition on the exact
clock of its half-cell tick with the deadline-latched pin write (`SETP pin,
v, D`, D-016, built for WS2812), computes parity with `PAR` and holds the
track in the data memory.

**What the firmware does that no hardware does.** The F2F decision by
transition spacing; the bit-cell estimate, taken from the first clocking
zero and moved half way to every cell measured (a speed that doubles or
halves over a swipe is followed, tested with jitter); framing by start
sentinel, parity, end sentinel and LRC; the swipe direction (MagTek's
method: a trial pass each way, the one with fewer errors wins, so an LRC
of `:` that passes for a reversed start sentinel is not taken); on the
emulator, the whole track format and the LRC.

**Weaker than a dedicated part.** A read IC (MagTek 21006516) works from
the head's analogue signal; Loom takes a logic level, so it needs a peak
detector and, for a pulse-per-transition detector, a toggle flip-flop.
The reader decodes after the card has left, so it holds one swipe at a
time (640 bits, enough for track 1's 79 characters plus zeros), and a
second swipe that starts while OUTQ is full is missed. The emulator plays
at one speed a swipe and drives one coil direction pin, with no enable. The
reader does not fit a quarter: 192 words, 64 in thread 1's quarter, the
price of the bidirectional two-trial framing. Track 3 (same format as
track 2 at 210 bpi, MagTek) should work with track 2's settings but is not
tested.

**Host interface.** Reader: TICK_INT and TICK_FRAC of the unit, the
longest first cell accepted, data bits (4 or 6), the start and end
sentinel values, the ASCII offset (30h or 20h), the buffer address; then
per swipe, one ASCII word per data character and a status word
`0x8000 | reverse << 8 | errors` (bit 0 parity, 1 LRC, 2 no end sentinel,
3 no start sentinel). Emulator: TICK_INT and TICK_FRAC of the half cell,
then per swipe the clocking zeros, N and N ASCII characters.

**Timing.** Emulator: every transition exactly on the half-cell grid
(checked edge by edge in the tests, both backends); proved down to 80
clocks a half cell (slack 0): at a 1 MHz board clock that is still
83 in/s on track 2, faster than a hand. Reader: every transition stamped in its own slot while a half
cell is 184 clocks or more (44 slots from stamp to the next WAITP): at
50 MHz, 1,800 in/s on track 2 and 640 on track 1. The cell estimate is the
mean of itself and the last cell; a cell is read right while its length is
between 3/4 and 3/2 of the estimate, so the speed may change by a third
from one bit to the next. Words: reader 192 + buffer 40 + emulator 107 on
thread 2 fit together (tested); thread 3's quarter stays free.

**Sources (secondary).** ISO/IEC 7811-2 and 7813 were not read. MagTek
99875148 "I/O Interface for TTL Magnetic Stripe Readers" (track 1 and
track 2/3 formats, parity, LRC, start-sentinel detection, bidirectional
reading, ASCII conversion), Wikipedia "Magnetic stripe card" (densities,
sentinels), US patent 5,434,400 (F2F, hand-swipe speed changes, the
last-window cell reference), the MagTek 21006516 read IC sheet (150 to
12,000 bit/s). Cited item by item in `tools/protomodels/magstripe.py`.

**Tests** (`tools/tests/test_fw_magstripe.py`). On both backends: the
emulator to the model (every transition on the grid, the model's track),
the model to the reader, both together (emulator on thread 2), a swipe
that doubles its speed end to end with jitter, a parity error, an LRC
error. Model only: reverse, slowing to half speed, a push that speeds up
60 % in the middle with 22 clocking zeros, a fast reverse swipe, the LRC
`:` ambiguity, track 1 reversed, two swipes after a stray pulse, the
emulator's second swipe with a 40-character card.

**PHY-GL-SDF candidate:** `test_magstripe_emu_to_model` (one swipe,
about 93,000 clocks on the RTL, every transition checked on its exact clock).

## WSPR beacon

### wspr_tx: a WSPR beacon source (encoder and 4-FSK tone generator)

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). WSPR (K1JT's Weak Signal
Propagation Reporter) sends a callsign, a four-character locator and a
power in dBm as 162 four-level symbols over 110.6 s. For each message the
host queues, the program packs the 50 source bits, codes them with the
rate 1/2, constraint-length 32 convolutional code (polynomials
0xF2D05351 and 0xE4613C47), interleaves the 162 coded bits by 8-bit
address reversal, merges them with the 162-bit sync vector (Symbol =
Sync + 2 Data) and sends the symbols as a phase-continuous 4-FSK square
wave at an audio offset, with a push-to-talk line around the transmission
and a symbol marker. Source: A. Talbot G4JNT, "The WSPR Coding Process"
(2009), a description of K1JT's encoder; `tools/protomodels/wspr.py`
cites it section by section.

**Hardware it uses, and what that was built for.** The per-thread tick
(built for UART baud rates) as a 96 kHz sample clock; the deadline
schedule, `WAITD 1` every sample; the deadline-latched `SETP` (D-016,
built for clock-exact line-code edges) for PTT, which rises and falls on
the exact tick; `OUT` through a two-pin `OUTGRP` group (built for
parallel buses) so TONE and SYM change at one edge; `REV` (built for
LSB/MSB-first conversion) for the interleaver's address reversal; `PAR`
(built for parity bits) for the parity of each half of register AND
polynomial; the data memory (`LD`/`ST`, built for device-emulation
tables) for the sync vector, the tone steps, the packed message and the
interleaved bits.

**What the firmware does that no hardware does.** The character mapping
and the callsign alignment (" G4JNT"), the source packing (N, 28 bits, by
Horner's rule on a 32-bit register pair with a repeated-addition
multiply-accumulate: Loom has no multiplier and no add-with-carry), a
32-bit shift register in two 16-bit words with the carry moved by hand,
the two 32-bit tap masks, the interleaver (coding and interleaving are one
loop over I = 0..255, so no array of the 162 coded bits exists), the sync
merge, the phase accumulator and the symbol timing.

**Tones, resolution and error.** At fs = 96 000 Hz the 16-bit phase
accumulator's step 1 is fs / 65536 = 1.46484375 Hz, which is exactly
WSPR's tone spacing 12000 / 8192 Hz, and a symbol (8192 / 12000 s) is
exactly 65 536 samples. The host sets the base step B (the audio offset
is B x 1.46484375 Hz: B = 1024 is 1500.000 Hz, the 200 Hz WSPR window
1400..1600 Hz is B = 956..1092), the spacing step S = 1 and L = 65 536
samples a symbol (written 0). The mean frequency of tone k is
(B + k S) fs / 65536 exactly; the resolution is 1.4648 Hz for the offset
and nothing is lost on the spacing. The only errors are the board clock's
(e ppm moves every tone and the symbol length by e ppm) and the tick's
rounding: at 50 MHz, TICK_INT = 520, TICK_FRAC = 213 is 520.832 clocks
against 520.833, +2.6 ppm, 0.004 Hz at 1500 Hz. Each half-period is a
whole number of samples, so the cycle-to-cycle jitter is one sample
(10.4 us) around an exact mean. The output is a square wave: its third
harmonic (4.2..4.8 kHz) is outside an SSB transmitter's audio passband,
and the transmitter, not Loom, turns it into a sine. That is weaker than
a DDS with a sine table and a DAC, which a dedicated beacon would use.

**Scaled timing for simulation.** Every interval is counted in ticks and
L is a host word, so the tests run the same program at 2 to 512 samples a
symbol and with spacing steps of 256 to 8192 (tones far enough apart to
tell in a few cycles).

**Host interface (thread 0).** INQ, once: B, S, L. Then eleven words a
message: the six callsign characters (ASCII upper case, left-justified,
space padded), the four locator characters, the power in dBm. Encoding
takes about 34 000 clocks (0.7 ms at 50 MHz) after the eleventh word; the
host keeps WSPR's schedule (start one second into an even UTC minute).
Messages queue. Type 1 messages only.

**Memory and co-residency.** 0x000..0x0F7: thread 0's quarter and 120
words of thread 1's. Run as thread 0, alone or with threads 2 and 3;
thread 1 must not be started. Data is reached by absolute `imm5` offsets,
so the program does not move to another quarter.

**Deadlines.** 3 pairs, 0 unbounded, 0 infeasible; the longest path is the
last sample of a symbol, which sets up the next: 36 slots, 144 clocks. The
latched PTT write lands on the exact tick only if that path's `WAITD`
commits by the tick (SEMANTICS 6.10 rule 1), which needs 149 clocks; the
program declares 152.

**Tests** (`tools/tests/test_fw_wspr.py`): the reference encoder against
two published symbol lists (G1ABC IO83 37 and KA1BCD AA00 33, from the
Rust crate `wspr`, an independent implementation of the G4JNT text: not
from K1JT's `wsprcode`, which was not read); on the pin, all 162 symbols
of both messages read back from TONE and every TONE sample equal to the
accumulator's (model), a 24-symbol prefix (RTL), the callsign alignment,
the four tones' frequencies within one sample of edge quantisation, the
real steps B = 1024, S = 1 on a short prefix, PTT high exactly 162 L
ticks, SYM changing at every symbol boundary at a constant lag, two
queued messages.

**PHY-GL-SDF candidate:** `test_wspr_rtl_prefix` (24 symbols, about
0.1 M clocks).

## PSK31

### psk31_tx.loom: PSK31 transmitter

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). PSK31 (Peter Martinez G3PLX,
1998) is the amateur-radio keyboard mode: text in varicode, binary
phase-shift keying of an audio tone at 31.25 baud, a 0 a phase reversal
and a 1 none, the reversals cosine-shaped so the signal is about as wide
as the baud rate. Nothing in Loom was built for it: there is no
oscillator, no DAC, no modulator and no multiplier.

**Hardware used, and what it was built for.** The per-thread fractional
tick (built for UART baud rates) is the sample clock, one output bit per
tick; the deadline schedule (WAITD 1 every sample, proved by the checker);
the data memory through LD/ST (built for device-emulation tables) for the
128-entry varicode table, a 64-entry sine table and the transmitter's
state; OUT through a one-pin OUTGRP group, so every sample lands the same
number of clocks after its tick.

**What the firmware does that no hardware does.** The varicode, the
carrier NCO, the BPSK, the cosine shaping, a first-order sigma-delta
modulator, the preamble, the idle between characters, the postamble and
the key-up and key-down ramps.

**The shaping without a multiplier.** A cosine-shaped reversal is
cos(pi t/T) sin(wc t), which is half the sum of two tones at fc +- baud/2
(G3PLX's own picture of PSK31). The program keeps a carrier phase th_c and
a modulation phase th_m and outputs sin(th_c + th_m) + sin(th_c - th_m) =
2 sin(th_c) cos(th_m): two table look-ups and an add. th_m resting at 0 or
half a cycle is the carrier with either sign; th_m moving half a cycle
over one symbol is a shaped reversal; th_m at a quarter cycle is no
carrier, which gives clean cosine key-up and key-down ramps for free.

**Two modes (MODE bit 0).** Square: the pin is the sign of the carrier and
a reversal is an abrupt half-cycle jump exactly at the symbol boundary.
This is honest square-wave BPSK and it is wide: during idle the sideband
pair at fc +- 3/2 baud is only 8.8 dB below the main pair (the textbook
value, matched to 0.5 dB), plus the square wave's odd harmonics. Shaped:
the sigma-delta stream, for an RC low-pass (for example 1 kohm, 47 nF).
Ideally only the two tones at fc +- baud/2 remain. What is left is the
first-order sigma-delta's idle tones, which land on the very lines PSK31
programs read as "IMD": at 32 samples a carrier cycle the m = 3, 5, 7 lines
are measured at -22.7, -30.3, -25.2 dB, at 128 samples a cycle at -59.2,
-50.2, -51.9 dB (the usual PSK31 yardstick is -25 dB, from memory,
unchecked). So shaped
mode should run at fs = 128 kHz (TICK_INT 390, TICK_FRAC 160 at 50 MHz,
N 4096, STEP 512 for 1000 Hz). A second-order modulator or dither would
need a register the loop does not have; an LFSR dither, simulated, gained
only about 5 dB. That is the weak point against a dedicated DSP
transmitter, and it is stated, not hidden.

**Rates.** A symbol is N samples (a power of two, host word) and the
carrier STEP/65536 cycles a sample, so both the 31.25 baud and the carrier
are exact to the board clock. At 50 MHz, for 1000 Hz:
fs 32 kHz (TICK_INT 1562, TICK_FRAC 128, N 1024, STEP 2048) or fs 128 kHz
(390, 160, N 4096, STEP 512). The schedule is proved for any tick of 300
clocks or more.

**Host interface.** Five configuration words (STEP, N, MODE, PRE, POST),
then one word a character (bits 6:0; bit 8 = end of message). A word
queued while off keys up: a reference symbol (square) or a half-symbol
cosine ramp-up (shaped), PRE symbols of idle zeros, the text (each
character's varicode then "00"), idle zeros whenever the queue is empty,
and after an end word POST symbols of steady carrier, then key-down (square:
at once, pin low; shaped: a half-symbol cosine ramp-down, then the pin
alternating 1, 0, the filter's mid level). The ARRL description gives the
preamble's and postamble's content but not their length, so both are host
words.

**Sources.** ARRL "PSK31 Spec" page (N5SK, after G3PLX); the varicode
table from fldigi's `pskvaricode.cxx`, checked row by row against the ARRL
table (the ARRL table has rows 90..96 shifted by one: its Z repeats Y);
G3PLX's RadCom article (Dec 1998 / Jan 1999) could not be read and is
cited unchecked. Details in `tools/protomodels/psk31.py`.

**Memory and deadlines.** 354 words in 0x000..0x16F: threads 1 and 2
cannot run beside it, thread 3 can. The varicode table is 128 of those
words. Ten deadline pairs, all proved; one POP bounded by declaration
(after a WAITB INQ_NE, T that completed by its condition). The worst path,
75 slots = 300 clocks, is a shaped sample whose decision ends the preamble
and pops and looks up the first character.

**Tests** (`tools/tests/test_fw_psk31.py`, reference receiver
`tools/protomodels/psk31.py`, which recovers carrier, phase, the symbol
grid and the bits from the pin alone): square "te" and shaped "e" decode
to themselves with exactly the expected bit streams, every reversal on one
fitted grid, rate and carrier exact, on the model and the RTL (scaled
symbols: N 64 and 128); at the real rate (31.25 baud, 1000 Hz, the 32 kHz
setting sample for sample) and the idle spectra on the model only. In
square mode the pin is checked edge by edge: every edge on the carrier's
half-period grid and every reversal a missing edge exactly at key-up + m N.

**PHY-GL-SDF candidate:** `test_psk31_square_text` (RTL, 8.1 ms of simulated time, about
405 k clocks with the host transfer; every pin edge is checked exactly).

**Wall clock (2026-11-07, Eastern):** first line about 18:07, assembled
clean with `--strict` about 18:12, green on both backends 18:48 (first RTL
pass; re-run with trimmed margins green at 19:03). Brief started 17:57.

## UNI/O EEPROM bus

### unio_master.loom and unio_device.loom: Microchip UNI/O

(Written 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). UNI/O appears in no design
document.)

UNI/O is Microchip's one-wire bus for its 11AAxxx serial EEPROMs: one line,
Manchester coded at a rate the master chooses between 10 and 100 kbit/s, a
start header the slave measures the rate on, and an acknowledge sequence
(MAK from the master, SAK from the slave) after every byte, where a slave
that is absent or out of step shows as a SAK bit with no middle edge.
Source: Microchip DS20002122B (the 11AA02E48 data sheet), Table 1-2 and
sections 3 and 4.

**Hardware used, and what it was built for.** The bit engine's Manchester
encoder and decoder (`BE_CFG.ENC = 2`, SEMANTICS 6.9.1, built for the
Manchester loopback and IEEE 802.3 framing; UNI/O happens to use the same
polarity): `SHO` sends each half bit, `SHI` samples each half and sets `T`
when a bit has no middle edge, which is UNI/O's NoSAK on the master and
the "missed edge" that sends the slave to Idle. The tick restart on a
`TICK_INT` write (SEMANTICS 4, built for the UART receivers' start bit):
the device rewrites `TICK_INT` on every MAK's middle edge, which is exactly
the re-synchronisation the data sheet describes (3.8). `TICK_FRAC` (built
for 115200 baud from 50 MHz) keeps the half clock of the measured quarter
bit. The open-drain BIDIR pins (built for I2C), the deadline-latched pin
write (built for ws2812) for the header's fall and the SAK edges, and the
data memory (LD/ST) for the master's 16-word buffer and the device's array.

**What the firmware does that no hardware does.** The standby pulse, TSS
and the header; the rate measurement (a two-slot counting loop over four
bit periods of the header: 8 clocks a count, so a quarter bit is count / 2
clocks, good to 0.4 % at 100 kbit/s); the acknowledge sequence and its
check; the instruction set, the write-enable latch, the page buffer (the
upper byte of each array word, committed at the NoMAK only if WEL), the
write cycle and the WIP poll.

**Weaker than a dedicated part.** The device serves 16 bytes, not 256 (the
word address is taken modulo 16), and answers READ, WRITE, WREN and RDSR
only (CRRD, WRDI, WRSR, ERAL and SETAL get a NoSAK). Its write cycle is 196
ticks of the measured rate (0.49 ms at 100 kbit/s, 4.9 ms at 10 kbit/s),
inside TWC. Both programs run open drain and need the board's pull-up, where the
11AA02E48 drives push-pull (QUESTIONS item 3). The master samples the
slave's halves at 0.25 and 0.75 UI, which is the only choice TOJIT's +-0.25
UI leaves and has zero margin at its limit.

**Memory.** Neither program fits its quarter. The master takes 0x000..0x07B
and 0x180..0x1CF (thread 3's quarter) plus a 16-word buffer at 0x1F0 that
is written before it is read; the device takes 0x080..0x15B (thread 2's
quarter) and its array at 0x170..0x17F. Together they use threads 0 and 1
and fill the memory: threads 2 and 3 must not be started.

**Timing on the pins** (tools/tests/test_fw_unio.py, against Table 1-2).
Master, tick = a quarter bit set by the host (125 clocks = 100 kbit/s,
1250 = 10 kbit/s): every edge is the same 4 to 7 clocks after its tick, so
the bit period on the pad is exactly 4q (TE = 500.0 clocks measured by the
model device at 100 kbit/s, its middle edges 0.0000 UI off the fitted
grid, TIJIT allows 0.06); THDR 4 quarters plus the 6 to 9 clocks of the SHO
that ends it (10 us at 100 kbit/s, >= 5); TSS at least 7 quarters (>= 10
us); standby 250 quarters (625 us at 100 kbit/s, >= 600). Device: TE
measured to one 8-clock count over 4 TE, the grid restarted on every MAK;
its SAK and data edges 12 to 22 clocks after the ideal edge (0.024 to
0.044 UI at 100 kbit/s, TOJIT allows 0.25).

**Tests.** 32 bodies on the golden model (one per program for `--strict`,
master against the model device at 100 kbit/s and, time-scaled, 10 kbit/s,
the page write with its poll, the missing device, the standby after an
error; the device against the model master at 100 and 10 kbit/s, a master
at TIJIT's edge and at 27 kbit/s, the page write after WREN, the write
refused without WREN, the refusals and the recovery; both together, and at
every start phase; the models alone). On the RTL: the master's read at 100
and at 10 kbit/s, the missing device, the device's read and the two
together (WREN, write, poll, read-back).

**PHY-GL-SDF candidate:** `test_unio_master_reads_a_model_device_at_100k`
(one READ of four bytes: the header, Manchester both ways, MAK/SAK, about
135 k clocks).

**Wall clock (Eastern, 2026-11-07).** unio_master.loom: first line 18:12,
assembled clean about 18:18, green on both backends 19:10 (58 min).
unio_device.loom: first line about 18:19, assembled clean about 18:22,
green on both backends 19:10 (51 min). Both on one laptop shared with five
other agents; the final RTL run of five scenarios is 825 k simulated clocks
(16.5 ms, image loads included), 579 s.

## TI TLC5940 LED driver

### tlc5940_host.loom: TI TLC5940 16-channel grayscale PWM LED driver, host

- **Written** 2026-11-07, after the hardware was complete (D-032), as a
  protocol Loom was not designed for (D-035): the host side of the TI
  TLC5940, which needs both a serial data load and a continuous grayscale
  clock from its controller. Hardware reused: the barrel (two threads, one
  per half of the job, neither stalling the other); the shared flags (6.5),
  built for thread hand-offs, here a three-flag handshake (READY, GO,
  DONE) that puts every XLAT inside a BLANK pulse; INQ (6.7), built for
  the host link, for the dot correction and grayscale words; `OUT` on a
  one-pin group with `ROR`, one MSB-first bit on SIN per slot. No bit
  engine, no deadline-latched write, no data memory. No hardware knows the
  chip: the 4096-pulse PWM cycle and its BLANK, the 96-bit and 192-bit
  packets, the VPRG mode switch, the extra SCLK after the first grayscale
  latch that follows dot correction, and the tear-free frame update are
  firmware.
- **What it does**: thread 0 holds BLANK high until the first frame is in,
  then loops forever: BLANK low, 4096 GSCLK pulses (`SETP 1`, `SETP 0`,
  `DJNZ`: 12 clocks, high 4), BLANK high, and a non-blocking test of shared
  flag READY (`SETD 0`; `WAITS READY, T`); if a frame is waiting it sets GO
  and waits for DONE before BLANK falls again. Thread 1 drives DCPRG high
  (outputs use the DC register, Table 3), sets VPRG high, shifts the 16
  dot correction values (96 bits, OUT15's MSB first), pulses XLAT, sets
  VPRG low, then for each frame shifts 192 bits (OUT15's MSB first, 5
  slots a bit), sets READY, waits for GO (BLANK is then high), pulses
  XLAT, gives the extra SCLK once (8.4.3), sets DONE.
- **Host words** (INQ[1]): first 16 dot correction words (bits 5:0, OUT15
  first), then frames of 16 grayscale words (bits 11:0, OUT15 first);
  higher bits are ignored. A frame is shown from the first PWM cycle
  after it is shifted in; a host that keeps INQ fed changes the image
  every cycle (a frame shifts in about 3,900 clocks, a cycle is 49,176).
  Until the first frame BLANK stays high. Nothing comes back on OUTQ.
- **Rate**: no tick; everything scales with the clock. At 50 MHz GSCLK is
  4.17 MHz, a PWM cycle with no new frame is 12,294 slots = 49,176 clocks
  (1,016.8 Hz; BLANK high 16 clocks), one that latches a frame 32 clocks
  longer (BLANK high 48 clocks). SCLK runs at 2.5 MHz (20 clocks a bit).
- **Memory**: thread 0 17 words at 0x000, thread 1 38 at 0x080: 55 of 512.
  Threads 2 and 3 are free (their 128-word quarters are untouched), so it
  combines with any two other single-thread programs that fit and use
  neither these pins, INQ[1] nor shared flags 0 to 2.
- **Measured** (model, DC plus two frames, from the chip model's pins;
  6.3 minimums in brackets): SCLK high 80 ns (16), low at least 320 ns
  (16), period at least 400 ns (33 at 30 MHz); SIN setup 80 ns (5), hold
  at least 320 ns (3); GSCLK high 80 ns (16), low at least 160 ns (16),
  period 240 ns (33); XLAT high 80 ns (20); BLANK high at least 320 ns
  (20); SCLK falling to XLAT at least 320 ns (10); XLAT falling to SCLK
  at least 240 ns (10); VPRG to SCLK at least 11.2 us (10 ns), SCLK to
  VPRG 560 ns (10), VPRG to XLAT at least 93 us (10 ns), XLAT to VPRG 80
  ns (10); BLANK falling to the first GSCLK 160 ns (10); XLAT to GSCLK at
  least 620 ns (30); last GSCLK to BLANK 240 ns (10). Every output on for
  exactly GS x 12 clocks; every XLAT with BLANK high. RTL: the same scenario passes (one cocotb test, 177,834 clocks).
- **Weaker than a dedicated driver**: GSCLK 4.17 MHz where the chip takes
  30 MHz, so the cycle is 1.02 kHz instead of the 7.3 kHz a 30 MHz GSCLK
  would give (fine for LEDs, low for video or camera-facing lighting);
  one chip, no cascade (the code is the same with a longer count, n x 16
  words a frame); SOUT (LED-open and thermal status) and XERR are not
  read; no EEPROM programming (22 V on VPRG). A frame update makes that
  one cycle 32 clocks longer, so the PWM period jitters by 0.07 % when
  the image changes; the on-time in GSCLK periods never changes.
- **Readings** (QUESTIONS.md): on-time = GS GSCLK periods from the first
  GSCLK after BLANK falls (Equations 8 and 9; the figures were not read);
  the extra SCLK is given right after the first grayscale XLAT, before
  BLANK falls.
- **Sources**: TI TLC5940 data sheet, SLVS515D (December 2004, revised
  November 2015): 6.3 Recommended Operating Conditions (AC timing), 8.3.1
  Serial Interface, 8.3.6 Output Enable, 8.4.1 Table 3, 8.4.2 Setting DOT
  Correction, 8.4.3 Setting Grayscale, 8.4.5 Grayscale PWM Operation,
  9.2.2.1 Equation 9.
- **Tests**: `tools/tests/test_fw_tlc5940.py`, model `tools/protomodels/tlc5940.py`.
  The RTL runs the full 4096-pulse cycle (no shortened cycle):
  `test_tlc5940_dc_and_two_frames`, three cycles. Model only: five idle
  cycles (exact 49,176-clock spacing), four random frames, high bits
  ignored, and the model's own checks.
- **PHY-GL-SDF candidate**: `test_tlc5940_dc_and_two_frames` (about 160 k
  clocks; 104 s of Icarus): DC, the deferred first update, two frames,
  every interval checked.
- **Wall clock** (Eastern, 2026-11-07): first line 19:17, assembled clean
  19:20, green on the model 19:24, green on the RTL 19:27.

## Feld-Hell

### feldhell_tx.loom: Feld-Hell (Hellschreiber) transmitter

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Feld-Hell is not a code at all
but a fax of text: each character is a small bitmap, scanned column by
column from the bottom and sent pixel by pixel as an on/off keyed tone; the
receiver is a person reading the pixels painted on a scrolling display. No
design document names it. The program uses the deadline-latched pin write
(`SETP pin, v, D`, built so WS2812 pulses land on the exact clock) for every
key edge, the tick divider (built for UART baud rates) as the carrier's half
period, and the data memory (`LD`, built for device emulation) for the font.
What the firmware does that no hardware does: the font look-up, the column
scan, the pixel clock derived from the carrier, the carrier and its keying,
the blank columns between letters, and keeping the column grid through idle
time.

- **Format** (secondary sources, as `tools/protomodels/feldhell.py` cites
  them: M. Greenman ZL1BPU, "Feld-Hell", qsl.net/zl1bpu; Wikipedia,
  "Hellschreiber"). A character is 7 columns of 7 pixels: 5 of glyph and 2
  blank. The scan goes up each column from the bottom, columns left to
  right. Each pixel is two equal half-pixels (the two-pixel rule), so no key
  pulse is under 8 ms. 122.5 pixels a second: 8.163 ms a pixel, 57.1 ms a
  column, 400 ms a character, 2.5 characters a second.
- **Host words** (push to thread 0): one a character, bits 7:0 ASCII. 0x20 ..
  0x5F are drawn; 0x60 .. 0x7F are drawn as 0x40 .. 0x5F (lower case as
  upper). Any other byte (control characters, CR and LF, over 0x7F) is sent
  as a space.
- **Results**: 0xC0cc for a byte cc with no glyph, only if OUTQ has room (a
  report that finds OUTQ full is dropped, so the line never stops).
- **Timing.** One tick is half a carrier period; a pixel is 16 ticks (8
  carrier cycles), so the pixel rate is f_tone / 8, and 980 Hz gives exactly
  122.5 pixels a second (TICK_INT 25510, TICK_FRAC 52 at 50 MHz, -0.04 ppm).
  Every KEY edge is staged in a pixel's last tick and lands on the next
  pixel's first tick, exact to the clock. TONE edges are ordinary writes one
  slot after their ticks: high in the even ticks of an on pixel, low in the
  odd ones, so each on pixel is 8 whole carrier cycles starting with a rise.
- **The column grid.** After a glyph, the two blank columns (224 ticks) are
  where the next character is taken and looked up. If INQ is empty the line
  stays blank one more column at a time. Every character therefore starts a
  whole number of columns after the one before. A Feld-Hell receiver is not
  synchronised: it paints at its own column rate, so a gap that is not a
  whole column would shift the text after it up or down on the screen.
- **Hard keying, and what shaping would cost.** The keying is on/off at the
  pixel boundary. Greenman ("Dot Shaping") gives the cost: hard keying at
  122.5 baud spreads keying sidebands some 500 Hz from the carrier, while
  raised-cosine dot shaping keeps the signal to about 245 Hz (300 Hz at
  30 dB down). Those are the source's figures, not measured here. Shaping
  needs an amplitude, so the carrier would have to be a sigma-delta stream
  at a high sample rate (as `dtmf_gen.loom` makes its tones) with a
  raised-cosine ramp table, computed sample by sample. That is possible on
  one thread, but the program would then be a sine synthesiser with no key
  latch, and its RTL test would be far slower. On the bench the cheap
  answer is analogue: the square carrier needs an audio low-pass anyway for
  its odd harmonics (2940 Hz, 4900 Hz), and a CW transmitter keyed from KEY
  shapes its own edges. A dedicated Hellschreiber peripheral would shape
  in hardware; this program does not, and says so.
- **Size.** 68 words of code in thread 0's quarter; the font is 64 glyphs of
  3 words (columns 0 and 1, columns 2 and 3, column 4, 7 bits each with a
  marker 1 above the word's last pixel) at 320 .. 511. Thread 1's quarter
  and the low 64 words of thread 2's stay free. It cannot run beside
  `morse_tx` or `morse_rx`, whose tables are at 384 .. 495.
- **The font** is a plain 5 x 7 dot-matrix font drawn for the model, not
  the historical Hell glyphs (QUESTIONS.md item 3). `font_words` in the
  model generates the table.
- **Tests** (`tools/tests/test_fw_feldhell.py`, both backends at TICK 64, a
  pixel of 1024 clocks): "HI" rebuilt from the TONE pin by the model's
  receiver (tone energy in each half-pixel slot, both halves alike), every
  KEY edge on the pixel grid to the clock, 8 carrier periods of 128 clocks
  a pixel each high 64, the I 7 columns after the H; a BEL sent as a space
  and reported 0xC007, lower-case o drawn as O; "E", idle, "L", the L a whole
  number of columns after the E. On the model only: a 19-character pangram.
  Plain pytest: the 50 MHz arithmetic, the font in the image, the model's
  receiver on a synthetic carrier.
- **PHY-GL-SDF candidate**: `test_feldhell_word` ("HI", RTL).

The test word as the model's receiver rebuilt it from the TONE pin (the
RTL run prints the same):

```
#...#...###...
#...#....#....
#...#....#....
#####....#....
#...#....#....
#...#....#....
#...#...###...
```

and the pangram on the model:

```
#####..#...#..#####..........###...#...#...###....###...#...#.........####...####....###...#...#..#...#.........#####...###...#...#..
..#....#...#..#.............#...#..#...#....#....#...#..#..#..........#...#..#...#..#...#..#...#..#...#.........#......#...#..#...#..
..#....#...#..#.............#...#..#...#....#....#......#.#...........#...#..#...#..#...#..#...#..##..#.........#......#...#...#.#...
..#....#####..####..........#...#..#...#....#....#......##............####...####...#...#..#.#.#..#.#.#.........####...#...#....#....
..#....#...#..#.............#.#.#..#...#....#....#......#.#...........#...#..#.#....#...#..#.#.#..#..##.........#......#...#...#.#...
..#....#...#..#.............#..#...#...#....#....#...#..#..#..........#...#..#..#...#...#..#.#.#..#...#.........#......#...#..#...#..
..#....#...#..#####..........##.#...###....###....###...#...#.........####...#...#...###....#.#...#...#.........#.......###...#...#..
```

Wall clock (2026-11-07, Eastern): first line 19:15, assembled clean 19:21,
green on the model 19:25, green on the RTL 19:31 (3 scenarios, 287 s wall, 238 s simulated by cocotb).

## SSTV Martin M1

### sstv_m1.loom: slow-scan television, Martin M1, a colour-bar test pattern

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Slow-scan television sends a
picture as an audio tone whose frequency is the brightness, 1500 Hz black
to 2300 Hz white, and nothing in Loom was built for it: there is no
oscillator, no DAC and no frame buffer. The program uses the per-thread
tick (TICK_INT, built for UART baud rates) as the sample clock of a
numerically controlled oscillator, the deadline schedule (one `WAITD 1` a
sample, proved by the checker) so no duration drifts, `OUT` through a
one-pin `OUTGRP` group so the oscillator's top bit reaches the pin in the
same slot of every sample, `PAR` (built for UART and 1-Wire parity) for the
VIS parity bit, and the data memory (`LD`) for the bar table. The firmware
does what no hardware does: the oscillator itself (a 16-bit phase
accumulator; its top bit is the square wave), phase-continuous frequency
changes, the VIS code and parity, the Martin M1 line schedule and the
picture.

**The wire.** The VIS header (1900 Hz leader 300 ms, 1200 Hz break 10 ms,
leader 300 ms, 1200 Hz start bit, code 44 LSB first in 30 ms bits of 1100
Hz for 1 and 1300 Hz for 0, even parity, 1200 Hz stop bit), then each line:
1200 Hz sync 4.862 ms, 1500 Hz porch 0.572 ms, green, blue and red scans of
146.432 ms (320 pixels), each followed by a 1500 Hz separator of 0.572 ms:
446.446 ms a line. Sources: Wikipedia "Slow-scan television" (secondary)
for the VIS; Barber's Dayton 2000 proposal for the line, **from memory,
unchecked** (the document could not be fetched; `QUESTIONS.md`).

**Sample rate and timing error.** At 50 MHz the pixel (22 880 clocks), the
sync (243 100) and the porch (28 600) share the divisor 2860 clocks, so
with the host's rate S = 0, 1, 2 and TICK_INT = 2860 >> S (fs = 17.48,
34.97, 69.93 kHz) every line element is a whole number of samples: the
line is 7805 x 2^S samples, **exactly 446.446 ms, zero timing error per
line** (each pin edge is then late by a constant 0..3 clocks, SEMANTICS
2). The VIS bits are truncated to a sample: at S = 0 a 30 ms bit is 524
samples (29.97 ms, -0.09 %), the 300 ms leader 5244 (299.95 ms). At
another clock the host sets TICK_INT and TICK_FRAC to clock / fs.

**Frequency resolution.** The phase steps are stored for S = 2,
round(f x 65536 / 69 930), and shifted left at lower S, so the frequencies
are the same at every rate: resolution 1.067 Hz, a third of a grey level
(800 Hz / 255 = 3.14 Hz). Worst error 0.51 Hz (2300 -> 2299.49 Hz); 1200 Hz
comes out 1200.43, 1900 Hz 1900.41, 1100 / 1300 Hz 1100.13 / 1299.67.

**What is weaker than a dedicated source.** The pin carries a square wave,
not a sine: its third harmonic (3300..6900 Hz) must be filtered before the
radio (an RC, or the transceiver's audio filter). The edges sit on the
sample grid, so each zero crossing is late by up to one sample (14.3 us at
S = 2); the frequency is exact on average and a decoder's FM detector sees
the grid as phase noise. There is no frame buffer: the picture is computed
per line (here the same bars on every line), so an arbitrary image would
have to come from the host, about 2 words a pixel per 0.46 ms, which INQ
can carry but this program does not do.

**Host interface** (thread 0): three INQ words a transmission, S (0..2), T
(time compression, 0 on the air: every duration divided by 2^T, the
frequencies not, so tests can run a line in a quarter of the samples) and N
(lines, 0 = VIS only). The pin is low when idle; after the last line it goes
low and the next three words start a new transmission.

**Deadlines and words.** A sample is 6 slots; the longest path between two
samples crosses a segment boundary (return, the next step and count, call,
two shifts): 19 slots, proved for a tick of 76 clocks, worst slack 0. 128
words, all of thread 0's quarter (`.imem 512`), so it runs alone or beside
programs on threads 1..3.

**Tests** (`tools/tests/test_fw_sstv.py`, reference `tools/protomodels/sstv.py`).
The receiver fits the edge index against time per segment (a
phase-continuous square wave makes it piecewise linear), which gives each
segment's frequency and each boundary to a few microseconds, decodes the
VIS and rebuilds the bars. Bodies: `test_sstv_vis_and_first_line` (model
and RTL: S = 0, T = 2, VIS reads 44 with even parity, bars within 6 levels,
scan starts within 9 truncated samples, edges on the sample grid);
`test_sstv_full_length_timing` (model only: T = 0, two lines; scan to scan
147.004 ms, line to line 446.446 ms, sync 4.862 ms, each within one sample
plus 20 us, bars within 2 levels; writes a PPM when `LOOM_SSTV_PPM` is set);
`test_sstv_rate_s2_same_tones` and `test_sstv_vis_only_then_again` (model
only). **PHY-GL-SDF candidate:** `test_sstv_vis_and_first_line`.

## XY2-100 galvo scanner

### xy2_ctrl.loom: XY2-100 galvanometer scanner controller

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). XY2-100 is the de-facto
interface of laser galvo heads: CLOCK, SYNC and one data line per axis, a
20-bit frame (control bits 001, a 16-bit position MSB first, even parity)
every 10 us at 2 MHz, data changing on the rising edge and sampled on the
falling one, SYNC high for 19 bits and low for the parity bit. There is no
public standard; the program and `tools/protomodels/xy2.py` cite a public
implementation (L. Lisseck's XY2_100 Teensy library, MIT, 2018) as a
secondary source.

Hardware used and what it was built for: the deadline-latched pin write
(`SETP ... D`, built for clock-exact UART and WS2812 edges) for every CLOCK
edge; the bit engine's manual shifter (`SHO`, built for SPI, UART and CAN)
for X on thread 0 and for Y on thread 1; `OUT` to change SYNC and X in one
write; `WAITP` (built for receivers) on the CLOCK OUT pin to pace thread 1
from thread 0's clock. What no hardware does: the continuous clock, the
frame layout, SYNC, the parity (`PAR` into C, `CSRR FLAGS` to move it into
the OUT word) and the lock-step of two threads on one clock are firmware.

The rate arithmetic. 2 MHz at 50 MHz is 25 clocks a bit, 12.5 a half, 6.25
slots a bit for one thread (SEMANTICS 2). The `i2s_tx` half bit, `WAITD;
op; SETP CLK, v, D`, is 3 slots = 12 clocks, so one thread gets two free
ops a bit: X takes one, the frame work (SR load, parity, POP, loop) the
other. Y needs one more op a bit, so it runs on thread 1, paced by
`WAITP CLK, 1 / WAITP CLK, 0` (2 slots a half, inside 12). The full 2 MHz
fits with half a clock to spare per half bit (the deadline checker proves
every pair for `.tick 12`). The mean rate is exact: deadlines are
absolute, a frame is 40 ticks = 500 clocks = 10.000 us, and 500 clocks are
125 slots, so every frame repeats the same edge pattern. The edges
themselves spread over a band of 3.5 clocks (70 ns) around the ideal
12.5-clock grid (measured -2.5 to +1.0; CLOCK high 12 clocks, low 13),
because below a 17-clock tick a staged edge lands at its `WAITD`'s commit
when that `WAITD` issued late (SEMANTICS 6.10 rule 2). Clock-exact edges
need a tick of 17 clocks or more (1.47 MHz); the fastest tick, 12 clocks
(2.083 MHz), is exactly periodic on the slot grid.

Weaker than a dedicated core, said plainly: the data and SYNC do not change
on the rising edge itself but one slot after it, measured 4 clocks (X,
SYNC) and 9 clocks (Y, from the second thread) after it, so the set-up
before the sampling edge is 3 clocks (60 ns) at 2 MHz against 250 ns from a
hardware shifter; the hold is 16 clocks or more. The CLOCK edges jitter
within 70 ns. No Z axis and no 18- or 20-bit extended modes; no status
channel back from the head.

Host interface: X positions to `INQ[0]`, Y to `INQ[1]`, one word per frame;
queue the first pair before RUN (each thread POPs its first word, thread 1
raises SFLAGS 0, thread 0 waits for it, raises SFLAGS 1 and starts the
clock). Thread 0's tick is set through the debug space before RUN
(`TICK_INT 12, TICK_FRAC 128` for 2 MHz). Underrun: a pair not queued by
bit 5 (X) or bit 7 (Y) of the frame before is not taken, and the last
position is sent again, so the head holds still and the clock never
stops. The host must therefore deliver 100 k words/s per axis to move the
beam every frame; the 4-word INQ gives it 40 us of slack.

Words: thread 0 93, thread 1 70 (163 of 512; with `xy2_rx` 393).

### xy2_rx.loom: XY2-100 receiver (the galvo driver's end)

Written on 2026-11-07 under D-032 / D-035, the driver's side of the same
interface: two threads, one per axis, each with its bit engine's shifter in
receive (`SHI`, built for SPI, UART and CAN) and pin waits on CLOCK and
SYNC. A bit is `WAITP CLK, 1; <1 to 3 ops>; WAITP CLK, 0; SHI`, paced by
CLOCK alone (no tick), so it follows any sender up to 2.083 MHz. `SHI`
samples 5 to 8 clocks after the falling edge with one op in the high half
(up to 12 with three), inside the 12.5 clocks a standard sender holds the
data.

What no hardware does: the 20-bit frame does not fit the 16-bit shift
register, so the firmware reads it out three times (after bit 15 for the
control bits, after bit 18 for the position, after bit 19 for the parity
bit), checks even parity with `PAR` over position ^ control ^ parity, checks
the control bits, checks SYNC, and reports. Because `SHI` sets Z from CNT,
every decision is carried in C from one bit to the next.

Reports: a position goes to `OUTQ[2]` (X) or `OUTQ[3]` (Y) when it differs
from the last one reported (a still beam costs the host nothing); a full
OUTQ drops it and it is offered again next frame, so the host always ends up
with the newest position. Errors are sticky SFLAGS: thread 2 ERRP 2, ERRC 3,
ERRS 4; thread 3 ERRP 5, ERRC 6, ERRS 7. A frame with an error is not
reported. Lock: SYNC high, then low, then CLOCK low; the first frame after
it is used to align.

Limits: SYNC is checked high in bit 1 and waited for low in bit 19; a SYNC
that falls early elsewhere ends that frame unnoticed, and a SYNC that never
falls stalls the receiver until the next one, which re-aligns it. The first
frame after the lock is not reported if it equals the last one reported (0
after start).

Words: 115 per thread, 230 of 512.

### Tests (tools/tests/test_fw_xy2.py)

| Scenario | Backend | What it proves |
|---|---|---|
| `test_xy2_ctrl_frames_reach_the_driver[xy2_2mhz]` | model + RTL | six pairs in order, ctrl 001, even parity, SYNC framing, clock band, frame = 500 clocks, set-up >= 2 / hold >= 12 |
| `test_xy2_ctrl_frames_reach_the_driver[xy2_tick12]` | model + RTL | the same at 2.083 MHz, edges exactly periodic, frame = 480 |
| `test_xy2_ctrl_underrun_repeats_the_last_position` | model + RTL | the last pair repeats, the clock keeps its grid, a late pair comes out next |
| `test_xy2_rx_reports_each_new_position` | model + RTL | standard sender (data on the rising edge), each new position once, no flag |
| `test_xy2_rx_flags_a_parity_error` | model + RTL | ERRP of X only, the bad X not reported, Y in the same frame reported |
| `test_xy2_rx_flags_sync_lost_and_relocks` | model only | ERRS on both axes, relock, later positions reported |
| `test_xy2_rx_flags_wrong_control_bits` | model only | ERRC of Y only, that Y not reported |
| `test_xy2_ctrl_to_rx_together` | model + RTL | ctrl wired to rx: every pair reaches OUTQ[2]/[3], no flag, wire checks pass |

PHY-GL-SDF candidate: `test_xy2_ctrl_frames_reach_the_driver[xy2_2mhz]`
(about 6 frames, the staged CLOCK edges at the fractional tick are where
gate delays would show).

## BACnet MS/TP

### mstp_master: BACnet MS/TP master node

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). BACnet MS/TP (ANSI/ASHRAE 135
clause 9) is the master-slave/token-passing data link of BACnet, the
building-automation protocol, on an RS-485 half-duplex bus at 9600 to
115200 baud. Masters at addresses 0 to Nmax_master pass a token round a
ring. Only the token holder may send data, and the ring has to find
itself: Poll For Master finds a successor, and a lost token is replaced
after a silence. That master node state machine is the point of this
program. No MS/TP or UART hardware exists on Loom.

**One program, two masters.** Threads 0 and 2 run the same code, each
with its own pins and its own data in memory. The code names no pin.
TX and DE are written by `OUT` through the thread's `OUTGRP` (TX is bit
0, DE is bit 1, the pin after TX). Data bits leave by `SHO` and enter by
`SHI` through the thread's `BE_PINS`. The start bit is found by `IN`
through its `INGRP`, sampled once a tick (eight times a bit, as a UART
does). Each thread's entry, 0x000 for thread 0 and 0x100 for thread 2,
sets those three CSRs and r1, the address of its data, and the rest is
shared. This was forced by the budget: one master with pin names came to
293 words, and two copies of that plus their data do not fit in 512.

**Hardware it reuses, and what that hardware was built for.**

- The bit engine in manual mode (SEMANTICS 6.9), built for USB and CAN,
  shifts the data bits, and its CRC unit computes both MS/TP CRCs. The
  unit was built for USB's CRC5/CRC16 and CAN's CRC15. The header CRC-8
  (x^8 + x^7 + 1, CRC_POLY 0x8100, preset 0xFF) and the data CRC-16
  (x^16 + x^12 + x^5 + 1, CRC_POLY 0x1021, preset 0xFFFF) are both
  reflected CRCs. The unit is MSB first. Feeding it the bits LSB first,
  in line order, and bit-reversing the register with `REV` is the same
  arithmetic. So each frame reloads the unit between header and data. A
  transmitter sends the complement of `REV(CRC)`. A receiver checks the
  register after the CRC octets against the residue: 0xAA00 is rev8(0x55)
  and 0x1D0F is rev16(0xF0B8).
- `OUTGRP`/`INGRP` were built for parallel buses (HD44780, Centronics).
  Here they make the code pin-free, so two threads can share it.
- `LD`/`ST` (slice B), built for the I2C EEPROM's array and USB's
  descriptors, hold each master's data: the settings, the ring state (NS,
  PS, TokenCount, the retry count), the received header and the frame to
  send. The data sits in thread 3's quarter, 0x1A0 and 0x1D0.
- The deadline grid and timed waits handle the bit timing, every
  timeout, and the turnaround.

**What the firmware does that no hardware does.** All of the following
is firmware:

- the 8N1 characters and the start-bit search
- the preamble hunt (octets before 0x55 0xFF are eaten)
- the frame format: length most significant octet first, data CRC least
  significant octet first
- both CRCs' complement and residue check, and the reload between them
- Tframe_abort between octets
- the DE turnaround: on at least 40 bit times after the last stop bit
  received (Tturnaround), one bit before the preamble, and off at the end
  of the last stop bit

The master node state machine, after mstp.c's MSTP_Master_Node_FSM, is
firmware too:

- IDLE: answers Poll For Master; takes a Token for itself; reports data
  frames for itself or broadcast. The lost-token wait Tno_token + TS *
  Tslot is NO_TOKEN folded into IDLE's timeout.
- USE_TOKEN: at most one host frame, a BACnet Data Not Expecting Reply,
  per token.
- DONE_WITH_TOKEN: polls from TS + 1 while no successor is known, and
  makes a maintenance poll of one address between TS and NS every Npoll
  tokens.
- PASS_TOKEN: waits Tusage_timeout for the successor to start sending,
  retries once (Nretry_token 1), then gives the successor up and polls
  from NS + 1.
- POLL_FOR_MASTER: takes a Reply To Poll For Master as the new successor.
  When it finds nobody, the master becomes the sole master, uses the
  token, and polls again.

Because `rxframe` is entered by `JMP` with a state word and returns
through a `DJNZ` dispatch, the deadline checker sees no `RET` loop (see
the finding below).

**Weaker than a full clause 9 node (said in the header too):**

- No Data Expecting Reply is sent or answered: there is no
  ANSWER_DATA_REQUEST and no Reply Postponed, so a requester times out.
- Test_Request is not answered.
- Nmax_info_frames is 1.
- Host frames are 1 to 29 data bytes. Received frames may be any
  length.
- Received stop bits are not checked; the CRCs are.
- The start bit is found on the tick grid, so bits are sampled 0 to 1
  tick (an eighth of a bit) before their middles.
- A frame that follows the previous one with little idle is received
  only if the master is back listening, and sees the line at mark, before
  the frame's first start bit. The tests send one bit of idle at 192
  clocks a bit (a model master's data frame, then its Token). No idle at
  all is not tested. A frame after a turnaround is always seen.
- The host must push a whole frame into INQ promptly once the token is
  held. The bus is silent while the master waits for it.
- A byte or status that finds OUTQ full is dropped.

**Pins and settings.** See the program header:

- Master 0: RX IN0, TX OUT0, DE OUT1. Master 1: RX IN2, TX OUT2, DE OUT3.
  All move with `--pin`, but DE must stay the pin after TX.
- Seven setting words per master, in ticks of an eighth of a bit: TS,
  Nmax_master, Tusage_timeout, Tno_token + TS * Tslot (as NL periods of
  TL ticks, so 500 ms fits at any rate), Tframe_abort and Npoll.
- Host frame: a word holding DA | n << 8, then n bytes.
- Report words: 0x40dd when a frame has been sent to dd; 0x00bb for each
  data byte received; a status of 0x8000 | bad-CRC << 14 | type << 8 | SA.

**Memory.** 363 words of code:

- Thread 0's section: 0x000..0x0FF and 0x110..0x16E.
- Thread 2's entry: 0x100..0x10B.
- Data: 0x1A0..0x1CF and 0x1D0..0x1FF.

Threads 1 and 3 must not be started. The program uses all of the memory
except about 50 words, so nothing else runs beside it. Two masters cost
12 words more than one.

**Timing, measured on the pins** (model, Loom master against a model
master; the RTL runs the same checks):

| Quantity | Clause 9 / bacnet-stack | Fast rate (192 clocks/bit) | 115200 baud (434.03 clocks/bit, tick 54.25) |
|---|---|---|---|
| Tturnaround (DE on after the last stop bit received) | >= 40 bit times | 41.02 .. 41.77 | 40.93 .. 41.39 |
| DE on before the first start bit | (DE before data) | 0.98 bit | 0.99 .. 1.00 bit |
| DE off after the last stop bit | <= Tpostdrive, 15 bit times | 0 clocks | 0 clocks |
| Bit edges off the bit grid | (8N1) | 0 clocks | at most 2 clocks |
| Idle between octets of a frame | <= Tframe_gap, 20 bit times | 0 | 0 |

The checks are in `mstp.frame_violations`. The token rules are in
`mstp.token_violations`: only the holder sends a Token, a Poll For Master
or data, and a Reply To Poll For Master answers a poll. Every test also
checks that no two drivers are on the bus at once. The millisecond timers
are scaled to bit times in the tests (Tusage_timeout 60, Tno_token 150,
Tslot 64). The bit-time rules are the stack's.

**Deadline proof.** `--strict` passes with no diagnostic: 32 pairs, 0
unbounded, 0 infeasible, worst slack 4 clocks, and 4 `.bounded`
declarations. Each declaration is a `PUSH` or `POP` guarded by a `WAITB
..., T` that has just completed by its condition. The pairs are proved
for ticks of 24 clocks or more. The 4-clock slack is the start-bit search
loop: 5 slots against one tick.

**Finding (the deadline checker and nested calls).** The checker returns
every `RET` to every `CALL` in the thread (tools/loomasm/README.md 7).
With more than one level of subroutines, that closes spurious loops that
have no deadline on them, such as `rxframe`'s `RET` back to after a
`CALL rxbyte` inside `rxframe`, and the checker reports them as
unbounded. The first build had 15 to 20 such warnings. They were removed
by entering `rxframe` with `JMP` and a state word in memory, and by
inlining `nextps` and the CRC set-ups. This is not a checker bug: the
checker is sound and pessimistic, as documented. But it does shape how a
program of this size is written. A per-call-site return analysis would
remove the need.

**Sources.** Clause 9 is not free. The frame format, both CRCs (crc.c's
`CRC_Calc_Header` and `CRC_Calc_Data`, copied into the model), the
residues, the constants and both state machines are from the open-source
BACnet stack (bacnet-stack, `src/bacnet/datalink/mstp.c`, `mstp.h`,
`mstpdef.h`, `crc.c`, read 2026-11-07). That is a secondary source. The
polynomial names are from memory and unchecked: crc.c names none. The
test `test_mstp_crcs_are_the_named_polynomials` shows that crc.c's code
equals the reflected LFSRs of those polynomials, so the firmware stands
on crc.c either way.

**Tests** (`tools/tests/test_fw_mstp.py`):

On both backends:

- Two Loom masters form the ring and pass the token both ways. Master 1
  sends a host frame while it holds the token.
- A Loom master and a model master. The model sends a data frame and then
  the Token back to back, with one bit idle.
- A Token with a bad header CRC is ignored. The host frame waits for a
  good Token and goes out first.

Model only:

- The same Loom and model pair at 115200 baud, on a fractional tick.
- The successor goes away: a retry after Tusage_timeout, then polling
  from NS + 1, then sole master.
- The Npoll maintenance poll.

Pure model:

- The CRC polynomials.
- Frames and residues.
- Two model masters form a ring.

**PHY-GL-SDF candidate:**
`test_mstp_bad_header_crc_ignored_and_host_frame_waits_for_token`, the
shortest scenario that runs on the RTL. It covers the receiver (a bad
and a good header CRC), the host frame and the turnaround.

**Wall clock (2026-11-07, Eastern):** first line written 19:24 (the
two-copy version; the shared-code version at 19:30). Assembled clean
with `--strict` at 19:35, final at 19:48. Green on the model at 19:52.
Green on the RTL (3 of 3, 752 k clocks, 133 s) at 19:55.

## composite_ntsc.loom: monochrome composite video, NTSC-M / RS-170A timing

Written on 2026-11-08, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). It uses two features built for
serial links: the fractional tick of SEMANTICS 4 (built for baud rates that
are no whole number of clocks), here making the 63.556 us line an exact count
of 1592 ticks, and the deadline-latched pin write of SEMANTICS 6.10 (built
for clock-exact serial edges, ws2812 and DShot), here putting every sync and
picture edge on its tick. No hardware knows television: the line, the
equalising and broad pulses at half-line spacing, the field order that makes
the interlace and the picture are all firmware, in 110 words of one thread.

- **Signal**: 525 lines, 2:1 interlace, 59.94 fields a second (SMPTE 170M).
  Field 1 starts at line 1's H reference with six equalising pulses, six
  broad (serrated) pulses and six equalising pulses at half-line spacing;
  lines 10 to 20 carry H sync only; lines 21 to 262 the picture; field 2
  starts half way through line 263 with the same 18 pulses, then half a line
  with no pulse, H sync only on 273 to 283, the picture on 284 to 525.
- **Pins and board**: SYNC (OUT0) through 620 ohm and VIDEO (OUT1) through
  240 ohm into the set's 75 ohm input make three levels: 0 V sync tip,
  0.28 V blanking (= black), 1.0 V white (140 IRE = 1 V, 170M Annex B).
  The levels depend on the resistors and on the pins swinging rail to rail
  at 3.3 V; nothing on the chip sets them, and the model does not see them.
- **Timing at 50 MHz** (170M Table 2 and Figure 7): H sync 4.711 us (4.70
  +-0.10), front porch 1.517 us (1.5 +-0.1), H ref to picture 9.222 us
  (9.20 +0.20 -0.10), equalising pulse 2.315 us (2.3), serration 4.711 us
  (4.7), line 63.5556 us. fH is 15734.2485 Hz against 2/455 fsc =
  15734.2657 Hz: -1.09 ppm, inside the +-2.79 ppm that the subcarrier's
  +-10 Hz implies (170M 11.1; 170M states no tolerance on fH itself).
  A tick is 1.996 clocks, so each edge is the first clock edge at or after
  its ideal time: within one clock (20 ns) of the ideal grid, measured
  10.0 ns at most from the straight line through a whole frame of edges.
  There is no slot dither and no drift: every edge is a latched write on
  an absolute deadline.
- **Picture**: eight vertical bars, white first, each 165 or 166 ticks
  (6.6 us) across the 52.856 us window. **Host command** (push to thread 0):
  one word, a picture row 0 .. 241 of each field (0 is line 21 and line
  284), drawn white in both fields; 242 or more draws none. The program takes
  at most one word a frame, at line 1 of field 1 (non-blocking), and keeps
  the last; send a new row every frame and the line moves. **Results**: none.
- **What a real set needs that the model does not check**: there is no
  colour burst, so a colour set shows monochrome (as it should: 170M 8.2
  puts the burst on every line outside the vertical interval; that a set
  with no burst turns its colour off is from memory, unchecked). There is no
  7.5 IRE setup: black is the blanking level, as in NTSC-J.
  Rise times are the pins' and the resistors' (170M asks 140 +-20 ns; a
  real board wants a small RC low-pass, about 100 ns, to stop ringing and
  splatter). The half lines of picture at 263 and 283 are sent black.
- **Tests** (`tools/tests/test_fw_composite.py`): the monitor
  (`tools/protomodels/composite.py`) sorts each sync pulse by width, locks
  to each field from its equalising run, checks every pulse's place against
  Figure 7 and its width against Table 2, flags any white in the blanking,
  fits fH, and rebuilds the picture as 64 columns a line. On the RTL: field
  1's vertical interval and picture lines 21 to 23 (bars, the host's row 1
  white, bars), 2.13 ms simulated (106 k clocks with the host load), 64 s of
  Icarus on 2026-11-07. Model only: a whole frame and the start of
  the next (1.75 M clocks: field 2 starts half a line after line 263's H ref
  and field 1 a whole line after line 525's; 525 half lines a field; the
  rebuilt 484-row frame all bars but frame rows 200 and 201; a row sent during
  frame 1 moves the line in frame 2), no line before a word or for rows 242
  and 0xFFFF, and row 0.
- **PHY-GL-SDF candidate**: `test_composite_vertical_interval_and_first_lines`
  (RTL, 106 k clocks): every pulse kind, the end of blanking, eight bar
  edges and a host word, with every edge on a latched write.
- **Wall clock** (2026-11-07/08, Eastern): first line written 23:25,
  assembled `--strict` clean 23:26, green on the model 23:37, green on the RTL 23:40.

## spdif_tx: S/PDIF (IEC 60958 consumer) transmitter, at the envelope's edge

Written on 2026-11-07, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Nothing in Loom was built for
digital audio interfaces or biphase mark code. The program sends
two-channel 16-bit linear PCM at 32 kHz: biphase mark code, the B, M and W
preambles (the code violations), V = U = 0, the channel status bit of each
frame and the even parity, in 192-frame blocks.

Hardware it borrows: the bit engine's NRZI encoder (SEMANTICS 6.9.1, built
for USB: a 0 toggles the line) sends the code, because biphase mark is NRZI
of the half-cell symbols 0, ~b for each bit b, and a preamble is a fixed
toggle pattern (B, M, W are 0xC6, 0x36, 0x96 as eight symbols, LSB first);
the data memory (LD/ST, 6.11, built for a 24C02) holds a 16-word ring of
encoded words, a nibble table and the channel status; SIG/WAITS pace the two
threads. What the firmware does that no hardware does: the biphase mark
symbols, the preambles, the subframe layout, the parity, the channel status
block, the block start and the samples (a 500 Hz sawtooth left, a 500 Hz
square wave of +-0x4000 right).

Thread 0 is the transmitter: 3 slots a half-cell, `SHO`, one spare slot and
`WAITD 1`, unrolled over a 16-half-cell word, with the next word's `LD`, the
ring pointer, the `SIG 0` to thread 1 and the `LDSR` in the spare slots. The
schedule is proved at TICK 12 with zero slack: 14 pairs, worst slack 0, no
`.bounded`. Thread 1 builds each word (nibble table lookups spread a sample
byte into symbols) and stores it into the ring slot thread 0 has just freed,
after a `WAITS 0`; it fills the ring before it starts thread 0 with `SIG 1`.
It needs at most about 40 of its 48 slots a word.

Rates, reached and refused, in clocks (a UI is a half-cell, 128 a frame):

| Rate | Board clock | Clocks a UI | Result |
|---|---|---|---|
| 32 kHz | 49.152 MHz | 12 exactly | reached: every edge exactly 12 clocks after the last (12 is a multiple of the 4-clock slot grid), a whole block checked cell by cell on the model, three frames from the B preamble on the RTL |
| 32 kHz | 50 MHz | 12 + 53/256 (TICK_FRAC 53) | decodes, rate exact, but not claimed: `SHO` writes on the 4-clock slot grid, so edges sit 0 to 3 clocks after their ticks, 0.36 UI peak to peak measured, against 0.025 UI peak for a transmitter (EBU Tech 3250 6.2.5.1) and 0.25 UI p-p a receiver must take (unchecked) |
| 32.552 kHz | 50 MHz | 12 | not tested: clean edges but 1.7 % fast, far outside any consumer clock accuracy class |
| 44.1 kHz | 50 MHz | 8.86 | refused: 2.2 slots a half-cell, under the 3 the loop needs |
| 48 kHz | 49.152 / 50 MHz | 8 / 8.14 | refused: 2 slots a half-cell; at 12 clocks a UI it needs a 73.7 MHz clock |

Why the deadline-latched pin write (which puts `ltc_gen`'s and `ws2812`'s
edges on the exact clock) does not rescue 50 MHz: `SETP pin, v, D` takes
the level as an immediate, so the line level would have to live in the PC,
a branch every half-cell, four slots or more against three.

Weaker than a dedicated transmitter: the program is tied to a 49.152 MHz
(or 24.576 x 2) board clock for clean edges; samples come from a built-in
generator, not the host (64 k words a second through INQ was not
attempted); the channel status is fixed in data memory (the host can
rewrite it before RUN); and the copy, category and word-length codes rest
on public summaries of IEC 60958-3, not on the standard (QUESTIONS.md).

The receiving end,
[`spdif_rx`](#spdif_rx-spdif-iec-60958-consumer-receiver-at-32-khz), was
written later for the 45.45 MHz clock. The two cannot be looped back to
each other: this transmitter needs a UI of at least 12 clocks, and the
receiver takes about 11.1.

Wall clock: first line written 2026-11-07 23:37, assembled clean 23:38
(the draft), green on the model 23:42, green on the RTL 23:47 (three frames,
55,500 clocks with the image load, 36 s of Icarus).

PHY-GL-SDF candidate: `test_spdif_tx_first_frames` (three frames from the B
preamble, every edge checked on the exact 12-clock grid; it is the scenario
that runs on the RTL).

## i3c_controller.loom and i3c_target.loom: MIPI I3C Basic, SDR

Written on 2026-11-07/08 after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). I3C is I2C's successor on the
same two wires, but the controller drives SCL push-pull and switches SDA
between open drain (the arbitrable address header, its ACK, the 64-bit
ENTDAA arbitration) and push-pull (CCC and data bytes, with a T-bit in
place of the ACK) inside one frame. No Loom hardware knows any of that:
the controller uses the FIFOs and the pins, the target the data memory
(built for device emulation such as the I2C EEPROM) and the pins.

**The new idiom: open drain and push-pull on one pin, mid-frame, without
OD_MASK.** `OD_MASK` is one register for all threads and `CSRW` is not
atomic across them (BUGS 14), so flipping a bit of it mid-frame would race
the other program on the chip. Both programs leave `OD_MASK` at 0 and keep
`PIN_OUT[SDA] = 0` in open-drain phases, where `OEP SDA, 1` pulls low and
`OEP SDA, 0` releases; in push-pull phases `PIN_OE[SDA] = 1` and
`SETP SDA, b` drives both ways. `OEP` and `SETP` are bit-masked commits
(SEMANTICS 6.3), so the mode belongs to the pin and the thread. Leaving
push-pull releases first (`OEP SDA, 0`, then `SETP SDA, 0`), so the line
never glitches.

What the controller does (thread 0; one host word per operation, results
in the program header): RSTDAA; ENTDAA, assigning consecutive dynamic
addresses until a round's 7E/R is NACKed and reporting each target's PID,
BCR and DCR as the arbitration delivered them (lowest 64-bit value first);
private writes of 1 to 15 bytes with odd-parity T-bits (a host bit inverts
the first one, to test a target's check); private reads of up to 15 bytes,
ending at the target's T = 0, or ending a T = 1 itself by pulling SDA low
while SCL is high (an Sr) on the last byte the host asked for. A bit is 16
ticks: SDA changes 6 ticks after the SCL fall, SCL rises 4 later, SDA is
sampled 2 ticks after the rise and SCL falls 4 later. The deadline checker
proves the schedule for a 4-clock tick with 0 clocks of slack: every slot
of the longest path through a bit is used, which is what limits the rate
to 781 kHz at 50 MHz.

What the target does (thread 1): its PID, BCR and DCR are four words of
data memory at 0x180, rewritten by the host while the thread is halted to
give it another identity. It ACKs 7E/W and acts on RSTDAA and ENTDAA; in an
ENTDAA round it sends its 64 bits open drain and drops out when it sends a
1 and reads a 0; it checks the parity of the address it is given and ACKs
it; private writes go into a 15-byte buffer (a bad T-bit refuses the rest
of the transfer), private reads return the buffer push-pull with T = 1
until the last byte (and are NACKed while it is empty). Reports go to the
host at the Sr or P that ends each transfer.

Rates and what limits them. The controller: its own slot count, 781 kHz.
The target: it has no schedule; it must put the ACK and the read data on
SDA between the SCL fall it sees and the controller's sample, and must
sample SDA after a rise before an Sr or P can move it. Measured on the
model at 390 kHz: the ACK of a read header is on SDA at most 71 clocks
after the 8th fall (the controller samples at 96), read data at most 53;
so the target needs the controller at TICK_INT 8 or slower. That is
thirty times slower than the 12.5 MHz an I3C target should follow, and
its clock-to-data time (up to 1.4 us) is a hundred times the SDR tSCO; it
says so in BCR bit 0 ("maximum data speed limitation") but does not answer
GETMXDS. A dedicated I3C target peripheral would do far better; this is a
target for a slow controller, honest about it.

Timing against the SDR table: every bit, START, Sr, STOP and bus-free time
is measured on the wires by `tools.protomodels.i3c.check` in every
scenario: open-drain tLOW >= 200 ns and the first header's tHIGH >= 200 ns
(read from the Linux kernel's copy of table 6.2), push-pull tLOW and tHIGH,
tCAS, tCBP, Sr set-up and hold, tBUF (from memory, unchecked: QUESTIONS.md
item 1). The checker also flags anyone driving SDA high during an
open-drain bit, and it caught a real fault during development: the first
target decoded a read header too slowly, its ACK went out after the
controller had sampled a NACK, and its later push-pull data collided with
the controller.

Not done: HDR modes (DDR, ternary, BT), In-Band Interrupts, Hot-Join,
direct CCCs (GETPID, GETMXDS, SETDASA and the rest), the mixed bus with I2C
devices (the 41 ns tHIGH ceiling that protects their spike filters cannot
be met: one slot is 80 ns), target-side error recovery beyond refusing a
bad T-bit, and any rate near the 12.5 MHz typical SCL.

Wall clock (2026-11-07, Eastern): controller first line 23:28, assembled
clean 23:31, green on the model 23:41; target first line 23:33, assembled
clean 23:35 (header decode reworked 23:44), green on the model 23:44;
green on the RTL 23:55 (6 of 6, both programs).

PHY-GL-SDF candidate: `test_i3c_controller_bad_t_bit_is_refused` (runs on
the RTL): ENTDAA of one model target, a two-byte write whose first T-bit
is forced wrong, and the NACKed read after it, at 781 kHz; it crosses every
open-drain/push-pull switch the controller makes, in about 150 SCL bits.

## 10BASE-T link pulses

### 10BASE-T link pulses: tenbaset_link.loom and tenbaset_link_rx.loom

Written on 2026-11-08, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). At the time nothing in Loom
was built for Ethernet; the two Ethernet blocks came later (D-036, D-037)
and these programs do not use them.

**This is the link layer only, not data.** 10BASE-T sends data as
Manchester at 10 Mbit/s: a half bit is 50 ns, 2.5 clocks at 50 MHz, less
than one slot of a thread (4 clocks), so firmware alone cannot send or
receive a 10BASE-T frame (`docs/CAPABILITY.md`). Frames go through the
Ethernet serializer and receiver instead: see
[10BASE-T frames](#10base-t-frames-eth_txloom-eth_rxloom-and-eth_echoloom)
below and `docs/ETHERNET.md`. What is slow is the layer
under the data: while idle, a 10BASE-T port sends one 100 ns normal link
pulse (NLP) every 16 ms +- 8 ms (clause 14), and an auto-negotiating port
sends a fast link pulse (FLP) burst every 16 ms instead: 17 clock pulses
125 us apart with a data position half way between each pair, a pulse for
a 1, which carries a 16-bit link code word, D0 first (clause 28). A switch
or a PC turns its link light on when it sees valid NLPs. That is the part
of Ethernet a Loom on the demo board could show working with real
equipment, and the part these two programs do.

**Sources.** IEEE 802.3 clauses 14 and 28 could not be read in this
session (IEEE Xplore refused the fetch tool; the base standard is
purchase-only on standards.ieee.org). The pulse width, the 16 ms +- 8 ms
period, the 125 us +- 14 us clock spacing, the 62.5 us data position, the
D0-first order and the base page layout were read in a secondary source
(Wikipedia, "Autonegotiation", citing 802.3-2012); the data window
(55.5-69.5 us), the link integrity timers, lc_max, flp_test_max_timer and
the 802.3 selector value 00001 are from memory and unchecked.
`tools/protomodels/tenbaset_link.py` marks each figure.

**The pulse, and what one latch can do.** A pulse is 5 clocks, 100 ns,
exactly. `SETP .., D` (SEMANTICS 6.10) cannot place both edges: a thread
has one latch, and a second staged write needs its own `SETP .., D` and a
`TD` write after the first has landed, two slots at least. So the rise is
an ordinary `SETP TD+, 1`, on the thread's 4-clock slot grid, and the fall
is staged: a `SETD 11` one slot before the rise puts `TD` 5 clocks after
the rise edge, and the staged fall committed one slot after the rise lands
on it (rule 1). The cost of an ordinary rise is the grid: pulse positions
can only be multiples of 4 clocks apart, so the program's FLP positions are
3124 clocks (62.48 us) apart and its clock pulses 6248 (124.96 us), 20 and
40 ns short of the nominal, inside the 7 us and 14 us windows, the same
every time, and without drift. NLP and burst periods are N x 4 us exactly
(N from the host). The bit engine's shifter puts the code word on the pin:
`LDSR` loads it and one `SHO` per data position writes its next bit as the
rise (a 0 writes 0 to a low pin), so data and clock positions run the same
five-slot sequence.

**Pins and board.** A pulse is TD+ high with TD- low; idle is both low.
TD- is held low throughout (a link pulse is unipolar). A Pmod would need a
differential line driver able to put about 2.5 V peak into 100 ohms
through 10BASE-T magnetics (1:1 transformer, common-mode choke, RJ45), and
for the receiver a comparator behind the receive transformer with a
squelch threshold (a few hundred mV) giving RD. Not designed or built here.

#### tenbaset_link.loom (thread 0)

- **Host words** (push to thread 0):
  - **configuration**, bit 15 = 1: bit 14 FLP (1) or NLP (0), bits 13:0 N,
    the period in 4 us units (16 ms is N = 4000). N = 0 stops after the
    current pulse or burst. The shortest N is 2 after an NLP and 550 after
    a burst (a burst lasts 2.0 ms, and 550 leaves 205 us of quiet line
    after it, longer than a receiver's flp_test_max_timer); shorter is
    taken as the shortest. The clause wants 8 to 24 ms: the host's choice.
  - **link code word**, bit 15 = 0: bits 14:0 for the next bursts, NP = 0
    (next pages are not supported). Reset word 0x0021: selector 802.3,
    10BASE-T half duplex; 0x0061 adds full duplex; Ack is bit 14.
- **Results**: none.
- Running, the program takes at most one word after each NLP or burst
  (a timed `WAITB INQ_NE, T` and a `.bounded` POP) and applies it from the
  next period; idle it blocks for a word, and the first pulse rises about 230
  clocks after a starting configuration is popped. Ability match (three
  identical words) and the Ack handshake are the host's: it reads the
  partner's words from the receiver and pushes a new word with Ack.
- 79 words, thread 0's quarter. Tick 1 clock: every deadline pair is
  proved, worst slack 5 clocks (the last two WAITDs of the idle wait).

#### tenbaset_link_rx.loom (thread 1)

- **Host words**: at start T_MIN then T_MAX, in 4 us ticks (1000 and 25000
  are 4 ms and 100 ms, inside link_test_min_timer 2-7 ms and
  link_loss_timer 50-150 ms; T_MAX under 32768, the reached() half window).
- **Results** (OUTQ[1]): 0x8001 link pass, 0x8000 link fail; 0xC000 then
  the code word for a burst with 17 clock pulses; 0x8002 for a burst
  without.
- Pulses are cut into groups that end after 48 ticks (192 us) of quiet
  line. A group of one pulse is an NLP. In a group, a pulse less than 23
  ticks (92 us) after the last clock pulse is a data 1, a later one the
  next clock. Link integrity: in link fail, an NLP less than T_MIN after
  the last pulse sets the count to 0, a burst sets it to 0, T_MAX without
  a pulse sets it to 0, any other NLP adds one, and 3 in a row is link
  pass; in link pass, T_MAX without a pulse is link fail. T_MAX is both
  link_test_max_timer and link_loss_timer. Weaker than a PHY: one timer
  value for two timers, 4 us timing resolution, and a PUSH that blocks
  while OUTQ[1] is full (pulses in that time are missed).
- 88 words, thread 1's quarter. No deadline pairs: it measures, it keeps no
  schedule.
- The two programs run together (threads 0 and 1, 167 of 256 words), as
  the loopback scenarios do.

#### Timings (wall clock, Eastern, 2026-11-08)

| Program | first line | assembled clean | green on both backends |
|---|---|---|---|
| `tenbaset_link` | 11:31 | 11:33 | 11:54 |
| `tenbaset_link_rx` | 11:36 | 11:39 | 11:54 |

PHY-GL-SDF candidate: `test_tenbaset_nlp_width_and_period_exact` (four
NLPs, 50 k clocks; it checks the 5-clock width, which is the edge pair a
timing-annotated run should confirm: an ordinary write and a latched one
5 clocks apart).

## 10BASE-T frames: eth_tx.loom, eth_rx.loom and eth_echo.loom

These three programs send and receive 10BASE-T Ethernet frames. Unlike
every other program here, they drive hardware built for the protocol: the
Ethernet serializer (`src/loom_etx.v`, D-036, SEMANTICS 6.12) and the
Ethernet receiver (`src/loom_erx.v`, D-037, SEMANTICS 6.13). The blocks
do the work that must happen every half bit: Manchester coding, preamble
and SFD, and CRC-32 in both directions, and clock recovery on receive.
The firmware moves 16-bit words between the blocks and data memory and
does the rest. `docs/ETHERNET.md` splits the jobs between chip, firmware
and board and gives the receiver's jitter limits; this section gives each
program's pins, host words, size and tests.

**Board and clock, all three.** A 40 MHz board clock, within 100 ppm:
the serializer then spends 2 clocks a half bit (`ETX_CFG` HALFN = 1),
exactly 10 Mbit/s. TD+ = OUT0 and TD- = OUT1 are 3.3 V logic, for a line
driver, the 10BASE-T filter, 1:1 magnetics and the 100 ohm termination.
On receive, RXD = IN0 (a data comparator, 1 while RD+ is above RD-), RXC
= IN1 (the carrier or squelch comparator), and RXD delayed by about
3.125, 6.25 and 9.375 ns from a board delay line on IN2, IN3 and IN4
(`ui[7]`), so the receiver can take eight samples a clock (`OCT = 1`).
None of that board was designed or built.

**Frames and memory.** A frame lives in data memory (`LD`/`ST`, slice B,
SEMANTICS 6.11), two bytes a word, the first byte low. The 512-word
memory limits frames to 768 bytes in `eth_tx` and `eth_rx` and to 512 in
`eth_echo`; 802.3 allows 1518. Half duplex: no collision detection, no
jabber function, no address filter.

### eth_tx.loom: send (thread 0)

- **Host words** (INQ[0]):
  - `0x8000 | L`: send the L bytes in the buffer (DA, SA, EtherType or
    length, payload: everything before the FCS), 1 <= L <= 768. A frame
    under 60 bytes is padded with zero bytes. The serializer adds the
    preamble, SFD and FCS.
  - `0x4000 | P`: link pulses every P x 4 us (4000, 16 ms, is the reset
    value; 0 turns them off). Restarts the pulse schedule.
  - `0x0000 | W`: the next W words go into the buffer.
  - The host may also write the buffer through IMEM while the thread is
    halted.
- **Results** (OUTQ[0]): `0x8004` a good frame; `0x800C` an underrun (the
  feed fell behind, the frame was cut with no FCS, and a receiver rejects
  it); bit 4 (`0x8010`) set if the serializer refused a word write;
  `0x8020` for a refused length, L = 0 or over 768, with no frame (the
  code at `bad`; `test_fw_eth_tx.py` checks it).
  Results are pushed only if OUTQ has room: a host that
  never reads loses results, never frames.
- **Timing.** A 16-bit word lasts 64 clocks (16 slots) on the wire; the
  feed loop needs 6 slots of them. After a frame the program waits at
  least 96 bit times (9.6 us) before the next one, and sends normal link
  pulses (4 clocks, TD+ high and TD- low) every P x 160 clocks exactly,
  the first P x 160 clocks after the frame's end. Tick 1 clock: 10 deadline
  pairs, worst slack 112 clocks, 3 `.bounded` (a `POP` and two `PUSH`es,
  each after a wait that found the FIFO ready).
- **Words**: 125 of code at 0x000; the buffer is 0x080 to 0x1FF (384
  words). It runs alone.
- **Not done**: receive (that is `eth_rx`), collision detection, the
  link integrity test, frames over 768 bytes.

### eth_rx.loom: receive (thread 0)

- **Setup**: none from the host. The program writes `ERX_CTRL` = 0x03
  (`REN` and `OCT`: receiver on, eight samples a clock, carrier input
  used, rate term learned).
- **Results**, two words a frame in OUTQ[0], and the same pair at RES and
  RES + 1 (0x07E, 0x07F):
  - LEN, the bytes delivered with the FCS. A good frame is 64 to 768.
  - STATUS: bits 8:0 the receiver's end word (`DRIB` bits after the last
    whole octet, `ONE`, `FCSOK`, `WLOST`, `CAUSE` how the frame ended,
    `LONG`), bits 11:9 the sticky `OVFL`, `ELOST` and false-start bits of
    `ERX_STAT`, bit 12 `TRUNC` (over 768 bytes: the rest were counted and
    dropped), bit 15 `ERR`. A good frame reads 0x0010 (0x0018 for an odd
    LEN). Dribble bits follow 802.3's rule: the frame is cut to its last
    whole octet and judged by the FCS there, so the host tells an
    alignment error from an FCS error by `DRIB`.
  - If OUTQ is full, the pair is dropped, never the frame.
- **Timing**: the word loop takes 7 slots a word, 11 at worst, of the 16
  a word takes to arrive (from the listing, not measured); the receiver's
  FIFO holds 3 data words, so the loop may fall behind once and catch up.
  The end of a frame takes 46 slots, well inside the gap and preamble
  before the next frame's first word. No deadline pairs (it waits on the
  receiver, not on time); 2 `.bounded` `PUSH`es.
- **Words**: 59 of thread 0's quarter; the buffer is 0x080 to 0x1FF (384
  words), overwritten by the next frame. It runs alone.
- **Not done**: address filtering (every frame is kept), the link
  integrity test (`tenbaset_link_rx` does that), frames over 768 bytes.

### eth_echo.loom: receive and send back (threads 0 and 1)

Every good frame of 64 bytes or more is sent back with its destination
and source addresses swapped and a fresh FCS, with no host in the loop.
Thread 0 is `eth_rx`'s loop; thread 1 is `eth_tx`'s feed, gap and link
pulses. They share one buffer and hand it over with the shared flags
(`SIG`/`WAITS`, SFLAGS[0] and [1]).

- **Host words**: thread 1 takes `eth_tx`'s `0x8000 | L` and `0x4000 | P`
  in INQ[1], not the load command. The echo needs link pulses on (P not
  0, the default 16 ms): thread 1 looks for an echo once per 4 us unit of
  the pulse schedule.
- **Results**: thread 0 reports LEN and STATUS of every frame in OUTQ[0]
  as `eth_rx` does; thread 1 reports 0x8004 in OUTQ[1] for each frame
  sent.
- **Timing**: thread 0's loop is `eth_rx`'s, thread 1's feed is
  `eth_tx`'s. The echo starts at most 4 us after thread 0 raises its flag;
  the link pulses stay exactly P x 160 clocks apart. Thread 1: tick 1
  clock, 10 deadline pairs, worst slack 104 clocks. 5 `.bounded` in all (2
  in thread 0, 3 in thread 1).
- **Words**: 233: 105 for thread 0 at 0x000, 128 for thread 1 at 0x080;
  the buffer is 0x100 to 0x1FF, so frames up to 512 bytes with the FCS.
- **Not done**: address filtering (broadcasts are echoed too, which a real
  station would not do), a second buffer (a frame that arrives while the
  echo is on the wire is dropped whole, unreported).

### Tests

Each test runs the same body on the golden model and on the RTL, through
the SPI pads, except where marked. The far end is never the model: sent
frames are decoded by a reference receiver
(`tools/protomodels/ethernet.py`) and received frames come from a
reference transmitter written from IEEE 802.3
(`tools/protomodels/ethernet_tx_ref.py`), with the FCS from `zlib.crc32`.

| Program | Test module | Cases | What they check |
|---|---|---|---|
| `eth_tx` | `tools/tests/test_fw_eth_tx.py` | 8 on the model, 6 on the RTL | an ARP request padded to 60 bytes; 128- and 301-byte frames loaded through INQ; two frames and the gap; link pulses between frames; an underrun reported and the cut frame rejected. Model only: the 16 ms pulse period after a frame, and the 768-byte frame with refused lengths |
| `eth_rx` | `tools/tests/test_fw_eth_rx.py` | 21, on both | frames of 64 to 768 bytes with every line crossing moved by up to +-13.5 ns (uniform and two-level), a sender 100 ppm fast, link pulses and noise between frames, 1 to 7 dribble bits with good and bad FCS, a bad FCS, a frame cut short, carrier lost, FIFO overflow, an 800-byte frame truncated, and `eth_tx`'s own frames looped back through the jittered line |
| `eth_echo` | `tools/tests/test_fw_eth_echo.py` | 5, on both | one frame echoed; a 512-byte frame then a short one; a frame arriving during an echo dropped whole; bad and short frames not echoed; the link pulse period kept |

The RTL runs are in CI (`test/test_fw.py`; the test job on erx 61d2da8,
run 49362924625, passed). At gate level, on the submitted netlist with
typical-corner delays, the `eth_tx` ARP frame, the link pulse width and
period, `eth_rx` at the jitter limit, with a bad FCS and with overflow, and
`eth_echo` are among the 74 of 74 groups that passed (Hazel job 2790176;
`docs/ETHERNET.md`).

## Tests

`tools/tests/test_fw_uart.py`, `test_fw_spi.py`, `test_fw_spi_slave.py`,
`test_fw_i2c.py`, `test_fw_ws2812.py`, `test_fw_ps2.py`, `test_fw_jtag.py`,
`test_fw_swd.py`, `test_fw_i2c_slave.py`, `test_fw_can.py`,
`test_fw_manchester.py`, `test_fw_ir_nec.py`, `test_fw_onewire.py`, `test_fw_lin.py`, `test_fw_hdlc.py`, `test_fw_wiegand.py`, `test_fw_dmx.py`, `test_fw_dshot.py` `test_fw_sent.py`, `test_fw_bridge_uart_dmx.py`, `test_fw_dali.py`, `test_fw_dcc.py`, `test_fw_ir_rc.py`, `test_fw_hot_swap.py`, `test_fw_modbus.py`, `test_fw_sdi12.py`, `test_fw_quadrature.py`, `test_fw_mdio.py`, `test_fw_audio.py`, `test_fw_bridge_wiegand_uart.py`, `test_fw_bridge_ir_ws2812.py`, `test_fw_bridge_dshot_uart.py`, `test_fw_arinc429.py`, `test_fw_mil1553.py`, `test_fw_biss.py`, `test_fw_sbus.py`, `test_fw_dht22.py`, `test_fw_hx711.py`, `test_fw_tm1637.py`, `test_fw_ir_sirc.py`, `test_fw_knx.py`, `test_fw_iolink.py`, `test_fw_adb.py`, `test_fw_irda.py`, `test_fw_hdq.py`, `test_fw_joybus.py`, `test_fw_cec.py`, `test_fw_hd44780.py`, `test_fw_psi5.py`, `test_fw_cppm.py`, `test_fw_bell202.py`, `test_fw_ds1302.py`, `test_fw_morse.py`, `test_fw_microwire.py`, `test_fw_baudot.py`, `test_fw_x10.py`, `test_fw_padctl.py`, `test_fw_em4100.py`, `test_fw_ax25.py`, `test_fw_pocsag.py`, `test_fw_hub75.py`, `test_fw_vga.py`, `test_fw_lego_pf.py`, `test_fw_iec62056.py`, `test_fw_dtmf.py`, `test_fw_swim.py`, `test_fw_centronics.py`, `test_fw_gpib.py`, `test_fw_zxtape.py`, `test_fw_cbm_iec.py`, `test_fw_irig.py`, `test_fw_dcf77.py`, `test_fw_kcs.py`, `test_fw_j1708.py`, `test_fw_bldc.py`, `test_fw_j1850.py`, `test_fw_callerid.py`, `test_fw_lanc.py`, `test_fw_rdm.py`, `test_fw_ltc.py`, `test_fw_endat.py`, `test_fw_mdb.py`, `test_fw_kline.py`, `test_fw_nmea.py`, `test_fw_mbp.py`, `test_fw_magstripe.py`, `test_fw_wspr.py`, `test_fw_psk31.py`, `test_fw_unio.py`, `test_fw_tlc5940.py`, `test_fw_feldhell.py`, `test_fw_sstv.py`, `test_fw_xy2.py`, `test_fw_mstp.py`, `test_fw_tenbaset_link.py`, `test_fw_composite.py`, `test_fw_spdif.py`, `test_fw_i3c.py`, `test_fw_stepper.py`, `test_fw_eth_tx.py`, `test_fw_eth_rx.py`, `test_fw_eth_echo.py`, `test_fw_hc595_seg7.py`, `test_fw_mfm.py`, `test_fw_gen2.py`, `test_fw_ieee802154.py`, `test_fw_rds.py`, `test_fw_iso14443a.py`, `test_fw_crsf.py`, `test_fw_spdif_rx.py`, `test_fw_midi.py`, `test_fw_iso7816.py`, `test_fw_ps2dev.py`, `test_fw_sport.py`, `test_fw_cctalk.py`, `test_fw_atari_sio.py`, `test_fw_amiga_kbd.py`, `test_fw_mbus.py`, `test_fw_profibus.py`, `test_fw_loconet.py`, `test_fw_xtkbd.py`, `test_fw_mm.py`, `test_fw_pjon.py`, `test_fw_hart.py`, `test_fw_j1850pwm.py`, `test_fw_opentherm.py`, `test_fw_tilink.py`, `test_fw_asi.py`, `test_fw_psx.py`, `test_fw_pulse_dial.py`, `test_fw_four_at_once.py` and `test_fw_four_at_once_d035.py` (several programs on one chip), `test_fw_pmod.py` (shipped programs on Tiny Tapeout's Pmod pinouts), and `test_fw_usb.py` (with `tools.protomodels.usb.UsbHost`,
a low-speed host that checks every device packet against the USB 2.0
timing limits) run each program end to end, loaded, configured and fed
through `tools.loomhost.Loom` (every host access is SPI bytes, 64 clocks
each, with the firmware running meanwhile), against the reference models in
`tools/protomodels` on the pads. Each body takes a *backend*
(`tools/tests/fw_backend.py`) and builds its bench and its transport through
it, so the same bodies run twice:

- under pytest on the **golden model**, `tools.protomodels.bench.Bench` over
  `ModelTransport`;
- under cocotb on the **RTL** (`test/test_fw.py`), `test/rtl_bench.py`'s
  `RtlBench` clocking `tb.v` with the same pad resolution, and
  `tools.loomhost.SimTransport` moving the host bytes through the real SPI
  pads of the design. That is the M2 exit criterion of `docs/PLAN.md`.

A body marked `model_only` runs on the model alone, with the reason in the
mark: the 115200-baud UART receive cases, most of the SPI master mode sweep,
the two longest PS/2 scenarios (a PS/2 frame is 33000 clocks at 16.7 kHz
and 55000 at 10 kHz) and the USB host at +-0.25 % of the bit rate, which
would add minutes of simulation and prove what their faster or shorter
siblings already prove.

`usb_ls_device` needs the golden model built like the RTL, with slices A
and B (`features` `BEENC` and `DMEM`) and the 512-word memory it is laid out
for; `test_fw_usb.py` asks for both on the model backend only.

`ws2812` needs the golden model built with the deadline latch
(`features={"FIFO", "SETPD"}`), which the RTL has unconditionally, so
`test_fw_ws2812.py` adds that feature for the model backend only; see
`docs/spec-questions/firmware-m3.md` item 2. In the same way
`test_fw_i2c_slave.py` builds the model with `DMEM`,
`test_fw_can.py` with `BE`, `BEENC` and `SETPD`, and
`test_fw_manchester.py` with `BE` and `BEENC`, all with the 512-word
memory. Their references are `tools.protomodels.i2c_master.I2cBusMaster`
(a master timed by UM10204 table 10 at 100 and 400 kHz, which checks tVD on
every bit the device drives) and `tools.protomodels.can` (the bus as a wired
AND, and a node with its own bit clock that ACKs, sends, spoils its own
frames with a stuff or a CRC error on request, and can force a dominant bit
into the chip's frame to make a form error), and
`tools.protomodels.manchester` (a wire from TX to RX, or a sender with
its own clock, a settable rate offset and an injectable missing
transition, plus a decoder that holds the chip's transmitter to its
half-bit grid). The one `model_only` body among them is the 257-byte sequential read of the whole array (300000 clocks);
its 12-byte sibling covers the wrap at 0xFF on both backends.

## STEP/DIR stepper input: stepper_step_dir.loom

Written on 2026-11-08, after the hardware was complete (D-032), as an
interface Loom was not designed for (D-035). It is the worked example of
`docs/TRY_IT.md`: the square wave that `python -m tools.loomnew` generates,
grown into the STEP and DIR inputs of an Allegro A4988-type driver. The
host sends a half period P (clamped to 50 clocks, the 1 us tA and tB of
A4988-DS Rev. 8, Figure 1, page 6, at 50 MHz) and a signed step count; the
program sets DIR at least three ticks before the first STEP rise (tC, tD
kept many times over; page 9: DIR takes effect at the next rise), sends the
pulses on the deadline-latched pin write, every edge exactly P clocks after
the one before, and replies with the position. It starts with `SETD 2`,
not `SETD 1`, so the first staged edge cannot land a tick early (the
early staged edge, `docs/TRY_IT.md`). Weaker than a peripheral: no ramp
(the host sends a ramp as short moves) and a fixed 50 % duty.

Reference: `tools/protomodels/stepper.py`, from the same datasheet pages.
Tests: `tools/tests/test_fw_stepper.py`, 7 scenarios on the golden model
and 3 on the RTL.

## MFM floppy: mfm_write.loom and mfm_read.loom

Written on 2026-11-24, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035): IBM System/34 double density,
250 kbit/s, a 2 us cell. MFM (modified frequency modulation) is the
floppy code that writes a clock cell only between two 0 data bits.
`mfm_write` writes one sector (gap I, ID field, gap II, data field, gap
III, FD179X-01 data sheet p. 17) as 400 ns active-low WRITE DATA pulses inside WRITE
GATE; host words: TICK_INT (20 at 50 MHz, 18 at 45), TICK_FRAC, then per
sector C<<8|H, R<<8|N, the payload's address and its length in words;
reports the data CRC. `mfm_read` reads READ DATA pulses; host words: the
unit's TICK_INT and TICK_FRAC (6 + 64/256 at 50 MHz), then per field
MARK<<8|K; reports STATUS<<8|MARK and K words (STATUS 1 CRC, 2 mark, 4
lost). Sources: the Wikipedia MFM page and the WD FD179X-01 data sheet
(Oct 1979), pages cited in `tools/protomodels/mfm.py`. Limits: a fixed
edge-to-edge window (about half a PLL separator's tolerance, no speed
tracking), both programs over a quarter, double density only.

What the firmware does that no hardware does: the encoder with one bit of
memory, the sync byte A1 written with one clock left out (0x4489 on the
wire), the interval classifier and bit rebuilding, the search for the
missing-clock pattern, and the sector layout. Hardware it uses, and what
that was built for: deadline-latched pin writes (WS2812 and UART edges),
the bit engine's CRC (poly 0x1021) fed by `SHO` (USB and CAN), `WAITP`
with the deadline timeout (I2C, SPI), `NOW` and `LD`/`ST`. The bit
engine's NRZI and Manchester encoders do not help: they keep no memory of
the previous data bit, and they put out a level per bit where a drive
wants a pulse per transition. At 50 MHz every pulse is exactly 20 clocks
and every flux interval exactly 200, 300 or 400 clocks (4, 6, 8 us).

The reader is a fixed window, not a PLL: it takes about 0.2 cell of jitter
on every transition (tested 0.18) or one transition moved by about 0.4
cell (tested 0.35; 0.7 is rejected). It is deaf while it reports; the
22-byte gap after an ID field (352 us) is the host's time to send the next
command. Together on one chip: writer on thread 0, reader on thread 2,
writer payload at 0x0A0, reader buffer at 0x1B0 (80 words); tested so.
High density (500 kbit/s) is refused with the arithmetic in
`docs/CAPABILITY.md`.

Reference: `tools/protomodels/mfm.py`. Tests: `tools/tests/test_fw_mfm.py`,
17 scenarios on the golden model and 4 on the RTL (writer short sector,
reader ID field, bad CRC, wrong mark and lost field). PHY-GL-SDF
candidate: `test_mfm_write_short_sector` (every pulse 20 clocks and every
interval 200/300/400 clocks is what cell delays would disturb first); it
passed on the submitted netlist with cell delays on 2026-11-25 (group m1,
`docs/VERIFICATION.md` L5).

## EPC Gen2 UHF RFID: gen2_tag.loom and gen2_reader.loom

Written on 2026-11-25, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035): EPC Gen2 UHF RFID (ISO/IEC
18000-63), the tag and the reader, at baseband. There is no RF on the
chip. ENV = IN0 is the reader's demodulated envelope as a logic level and
BS = OUT0 drives the tag's backscatter switch; on the reader, TX = OUT0
is the envelope it sends (1 = CW, the unmodulated carrier) and RXB = IN0
the demodulated backscatter. A front end does the RF. Source: GS1 EPC
Gen2 UHF RFID Standard, Release 3.0.1 (Feb 2026), sections and tables
cited in `tools/protomodels/gen2.py`.

### The tag: `gen2_tag`

Host words: an RN16 seed, N (EPC words, 1 to 8), the N EPC words;
nothing is reported. The reader's commands are PIE (pulse interval
encoding: a symbol is the time between two rising edges). The tag times
them with `WAITP` and `NOW` on a 1-clock tick and calibrates itself from
each frame: data-0, then RTcal, from which it sets its pivot (RTcal / 2:
an interval is a data-1 when twice it reaches RTcal), then TRcal if the
frame has a preamble. It answers a Query (22 bits, CRC-5 checked by the
bit engine) with an RN16, and an ACK carrying that RN16 with PC, EPC and
PacketCRC (the CRC-16 is computed once by the bit engine when the host
gives the EPC). It follows DR (8 or 64/3), M (FM0, Miller 2, 4, 8) and
TRext (the pilot tone) from the Query.

The tag makes its own link clock from TRcal. It writes TICK_INT and
TICK_FRAC at run time with half a backscatter cycle, TRcal / 16 (DR = 8)
or 3 TRcal / 128 (DR = 64/3) in 1/256 clocks, so every backscatter edge
is a deadline-latched `SETP ... D` on its own tick. The first edge comes
T1 = MAX(RTcal, 10 Tpri) after the reader's last rising edge. FM0 and
Miller share one rule: each half cycle the line toggles or holds. A
half-bit plays a pattern of K toggles (K = 1 for FM0, M for Miller) with
an end mark; the first toggle is cleared in the middle of a data-1 (both
codes), at the boundary between two data-0s (Miller), and at FM0's
preamble violation. The preambles (Figures 6-11, 6-15) go out as bits
ahead of the data.

The half-cycle loop's longest stretch is 29 slots (116 clocks); the first
half after the new grid is 30 slots (120). `--strict` proves both at a
128-clock tick, worst slack 9 clocks, so with the 5 clocks an exact
staged edge needs (`docs/TRY_IT.md`, "The late staged edge") every edge
lands on its tick. That is BLF up to about 195 kHz at 50 MHz and 175 kHz
at 45 MHz. BLF 320 and 640 kHz are refused with the arithmetic in
`docs/CAPABILITY.md`; the tag stays silent rather than answer at the
wrong rate, and a test checks that.

### The reader: `gen2_reader`

Host words: TICK_INT and TICK_FRAC of Tari / 4, TRcal << 8 | delimiter
in ticks, the Query's 13 bits after its code, half a backscatter cycle in
clocks, T1's maximum in clocks; then one word an inventory round. Report:
STATUS (1 no RN16, 2 no EPC reply, 4 CRC-16 error), the RN16, PC, EPC and
PacketCRC. It sends Query with a preamble and ACK with a frame-sync, PIE
on a tick of Tari / 4 (data-0 4 ticks, data-1 8, RTcal 12, PW 2), every
edge staged. It records the reply as one-, two- or three-half intervals
(`WAITP` levels, `NOW` stamps) and decodes it after it ends: a half
boundary with no change in a bit's middle is a 1, the middles before it
are 0s, which reads FM0 and Miller alike. The PIE tick is 156.25 clocks
at Tari 12.5 us and 50 MHz, 140.6 at 45 MHz; `--strict` proves every
pair at 140 clocks, worst slack 68.

What the firmware does that no hardware does: the PIE decoder and its
self-calibration, the BLF arithmetic, both backscatter codes, the
preambles and pilot tones, T1, the RN16, the slot drawn from Q, the
reply and arbitrate states, and on the reader the PIE encoder and the
FM0 and Miller decoder. Hardware it uses, and what that was built for:
`WAITP` with the deadline timeout (I2C, SPI) as the end-of-frame
detector, `NOW` (the deadline timebase) for the symbol stamps, the bit
engine's CRC fed by `SHO` (USB, CAN) for both CRCs, the fractional tick
divider (UART baud rates) as the tag's own link clock, the
deadline-latched pin write (exact edges), and `LD`/`ST` for the reply
words and the round's parameters.

Limits, stated plainly:

- One tag, Query and ACK only. Sel, Session and Target are not evaluated
  (the tag answers every Query). The slot is drawn from Q, and a tag not
  in slot 0 stays silent for the round. There is no QueryRep,
  QueryAdjust, NAK, Select, Read, Write or Kill, and the reader has no
  collision handling.
- A wrong-RN16 ACK, a bad-CRC Query and an ACK with no RN16 out leave the
  tag silent in arbitrate. For the bad Query, Table C-34 was not read;
  arbitrate is this program's reading.
- The delimiter's length is not checked (12.5 us overlaps the longest PW
  at Tari 25 us), and RTcal is not checked against Tari.
- The RN16 is one 16-bit LFSR step mixed with `NOW`, not a true random
  source. PC is L = N, UMI = XI = T = 0.
- The reader runs Tari 12.5 and 25 us only (the delimiter must be a whole
  number of Tari / 4 ticks); Tari 6.25 us is below the checked tick and
  not claimed. Its interval record holds 1,536 intervals, so Miller-8 EPC
  replies do not fit (tested: FM0, Miller-2, Miller-4).
- The reader misses T2's maximum (20 Tpri) in Miller-4: it decodes after
  the reply, at about 8 slots an interval, so its ACK comes 31.5 Tpri
  after a Miller-4 RN16 at 160 kHz (FM0: 13.4 Tpri, inside). Neither the
  model tag nor `gen2_tag` keeps T2, which is why the round still
  completes in the tests. A real tag would have gone back to arbitrate.
- Each program is 355 words and runs alone on thread 0. Together they are
  710 of 512 words, so the tag and the reader cannot share one chip. Each
  is tested against the other's model, not against the other.

Reference: `tools/protomodels/gen2.py`. Tests: `tools/tests/test_fw_gen2.py`,
32 scenarios on the golden model and 4 on the RTL (tag Query -> RN16 in
FM0 and in Miller-4, tag ACK -> EPC, reader FM0 round), and two checks
of the model itself. On the RTL: 738 k clocks, no divergence from the
model. PHY-GL-SDF: `test_gen2_query_rn16_miller4` (216 Miller half cycles,
each edge on a tick written at run time from the measured TRcal) passed
on the submitted netlist with typical-corner cell delays on 2026-11-25
(group g1, 34 min, `docs/VERIFICATION.md` L5).

## IEEE 802.15.4 868 MHz BPSK PHY: zb868_tx.loom and zb868_rx.loom

Written on 2026-11-26, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). Source: IEEE Std
802.15.4-2006, clause 6.6 (the 868/915 MHz BPSK PHY) and 7.2.1.9 (the
MAC FCS), sections cited in `tools/protomodels/ieee802154.py`. The pins
carry the chip stream at baseband (a chip 1 high, the line low between
frames). The carrier, BPSK itself and the raised-cosine pulse shaping of
6.6.2.4 are off chip: they need an external modulator and demodulator.

**What it shows.** Direct-sequence spreading in firmware. Every data bit
goes on the wire as the 15-chip pseudo-noise sequence of Table 27
(`1 1 1 1 0 1 0 1 1 0 0 1 0 0 0`, c0 first) or its inverse. The receiver
decides each bit by correlating its 15 chips against the sequence, so it
decides right with several chips wrong. Before spreading, every bit is
differentially encoded (E_n = R_n xor E_(n-1), 6.6.2.2), and the
receiver undoes it.

### The transmitter: `zb868_tx`

Thread 0, 83 words, 0x000-0x052. The host pushes L (the PSDU length
with the FCS, 2..127) and L - 2 octets. The program sends the 32-bit
zero preamble, the SFD 0xA7, the PHR, the octets and the FCS. One tick
is one chip, and every chip edge is a staged `SETP ... D`, so at 45 MHz
every edge is on the 150-clock grid exactly. The bit engine (SHO onto
TXD, with CRC_EN, CRC_POLY 0x1021, CRC_INIT 0) takes out the raw bits
LSB first and computes the FCS of 7.2.1.9 (sent r0 first, so the program
loads SR with `REV` of the CRC). The firmware does the framing, the
differential encoding (the engine's NRZI toggles on a 0, as USB has it;
802.15.4 toggles on a 1) and the spreading: the chip word is the
sequence XOR 0x0000 or 0xFFFF. Reports: L when sent, 0xC000 | octets on
an underrun (INQ empty at an octet boundary: the frame is cut), 0xA000
for a refused length. Proved for one-chip ticks of 150 clocks and more;
worst slack 38 clocks.

### The receiver: `zb868_rx`

Thread 2, 122 words, 0x100-0x179, inside its quarter, so the two run
together. Clock recovery is `pocsag_rx`'s, at 1/15 chip: an edge
restarts the tick grid and puts the sample 4 ticks later, which the
model measures at 0.45 to 0.51 of the chip. The correlator is a running
count d of the chips that disagree with the sequence (5 slots a chip).
E = 1 when d >= 8, the sign of the correlation 15 - 2d. Acquisition is
a serial search: a bit is accepted as aligned only at |correlation| >= 9
(d <= 3 or >= 12), else the search slips one chip. In the preamble a
wrong code phase gives d = 8 (the m-sequence's periodic autocorrelation
is -1), 5 to 11 with up to 3 wrong chips, so it cannot lock wrongly.
Once aligned, a bit with |correlation| <= 5 is "no signal" (before the
SFD: search again; after it: a lost report). The decoded bits go to RXD
and into the bit engine with `SHI` from that pin's PIN_OUT view
(`ax25_rx`'s trick): SR finds the SFD, CNT counts the PHR and PSDU
octets, and the CRC is 0 at the end of a good PSDU. Host words: one per
octet, then a report (bit 15 = 1; bit 14 bad FCS or length under 2,
bit 13 lost, bit 12 overflow, 6:0 the frame length). Proved for ticks of
10 clocks and more. The worst pair (the PHR octet's last bit, 36 slots in
one chip) has 0 clocks of slack: proved, with no margin.

### Rates, and the band that does not fit

868 MHz band (300 kchip/s): 150 clocks a chip at 45 MHz, 166.67 at
50 MHz; both tested on the model, 45 MHz on the RTL. The 915 MHz band
(600 kchip/s, 75 or 83.3 clocks a chip) is refused by arithmetic: the
transmitter's octet boundary needs 28 slots (112 clocks) in one chip,
and the receiver's chip work 8 slots (32 clocks) in a window of 5/15
chip (25 clocks) and its bit work 36 slots (144 clocks) in one chip
(`docs/CAPABILITY.md`).

Limits, stated plainly:

- Baseband chips only: no carrier, no BPSK modulation, no pulse shaping.
- No soft decisions: the chip slicer is outside, so the correlation is
  on hard chips (a real despreader correlates the analogue samples).
- The serial search needs about one clean-enough bit (at most 3 wrong
  chips) in the first half of the preamble. One bit with 5 or more wrong
  chips inside a frame ends it.
- No CCA, no energy detection, no link quality: the program does not
  report the correlation values. The receiver hunts one frame at a time
  and needs the line low (or noise) between frames.
- The receiver has 0 clocks of slack at its proved tick, so it has no
  room for more work per bit.

Reference: `tools/protomodels/ieee802154.py`. Tests:
`tools/tests/test_fw_ieee802154.py`, 24 tests (22 scenarios and two
checks of the model itself), 2 of them on the RTL
(`test_zb868_tx_to_model_decoder`, `test_zb868_rx_from_model_source`;
88 s of Icarus, about 470 k clocks, no divergence from the model). On
the model: 0, 2 and 3 wrong chips a bit, 4 after the lock, +-200 ppm and
+-1 % chip rate, a bad FCS, a lost signal, a late start that makes the
search slip 1, 7 and 14 chips, 50 MHz, an overflow, both ends on one
chip at 45 and 50 MHz, and a 127-octet PSDU both ends (15,960 chips).
PHY-GL-SDF: both RTL scenarios passed on the submitted netlist with
typical-corner cell delays on 2026-11-26 (group z1, 2 of 2, 107 min,
`docs/VERIFICATION.md` L5).

## RDS/RBDS: rds_enc.loom and rds_dec.loom

Written on 2026-11-26, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). RDS (IEC 62106; in the US
RBDS, NRSC-4) sends 1187.5 bit/s on a 57 kHz subcarrier of an FM
broadcast: station name, programme type, traffic flags, radiotext. Both
programs work at baseband. The pin carries the biphase baseband (2375
half-symbols a second), what a DSB modulator takes and what a
demodulator's data slicer gives. The 57 kHz subcarrier is off chip.
Biphase on one pin was chosen over data plus a clock pin because it is
the signal the standard defines on the air (NRSC-4-A 1.7) and carries
its own clock. Sources: NRSC-4-A (2005) Part I and Annexes A to C, and
ITU-R BS.643-3, sections cited in `tools/protomodels/rds.py`.

### The encoder: `rds_enc`

Thread 0, 103 words (0x000-0x074: 82 code, 21 data). It sends a cycle of
four groups from a 16-word table in data memory, which the host may
rewrite while it runs. The CRC unit computes each block's check word
during the block before (one SHO to no pin a bit, CRC_POLY = 0x1B9 << 6).
The firmware adds the offset word (C' when block 2's B0 is set), codes
the bits differentially and sends each as two staged half-symbols. The
image's table is four 0A groups, PI 0x54A8, PS "LOOM RDS". Worst slack
44 clocks at a 256-clock half-symbol; the edges are exact.

### The decoder: `rds_dec`

Thread 1, 256 words (0x080-0x17F: 218 code, 38 data). RDS has no sync
word, so the decoder syncs on the check words themselves. It recovers
the bit clock from the mid-bit edges (the tick grid restarts on each,
and the sample is a quarter bit later), XORs consecutive half-symbol
levels (either polarity), and keeps the remainder mod g(x) of the last
26 bits at every bit with a shift-and-XOR on a register. It syncs when
an offset word's position is followed 26 bits later by the next offset
in group order. In sync it judges every 26th bit: clean, corrected (a
burst of span 5 or less, by error trapping one step a bit, reported up
to 22 bits late), or bad. LOSS (8, in data memory) blocks in a row that
are not clean lose sync. Two host words a block: the information word
and a status (offset name, corrected, bad, overflow, sync, lost).

The bit engine does not do the syndrome: an RDS bit is the XOR of two
pin levels, and the CRC unit keeps a running remainder, not that of a
26-bit window. Words, not time, were the limit (the per-bit work is 128
slots of a 10-tick budget). The first cut was 326 words and used
`CALL`. The deadline checker treats a subroutine called twice on one
path as an unanchored loop (its `RET` is context-insensitive), so the
decoder has no `CALL`. Tables before the code, a window laid out so a
register holds the information word at a block's end, bit-mask tables
and a hash of three remainder bits that tells the five offset words
apart brought it to 256 words.

Limits, stated plainly:

- Baseband only: no 57 kHz subcarrier and no DSB shaping. A square-wave
  carrier from firmware was not attempted (`docs/CAPABILITY.md`).
- The decoder fills thread 2's quarter as well as its own: thread 2
  must not be started with it. Together the pair is 359 of 512 words on
  threads 0 and 1; thread 3's quarter is free.
- No soft decisions and no bit-slip correction from the PI (Annex C.1.2
  suggests it). On a slipped stream the span-5 trapping "corrects" about
  a third of the blocks wrongly; those count as not clean for LOSS, and
  the corrected bit lets the host discount them. The first bit after
  start-up is lost to the clock lock.
- Two figures are images in the PDF and are from memory, unchecked: the
  biphase polarity (which sign comes first for a 1; the decoder does not
  depend on it) and the bit positions of the 0A block 2 fields below B0.
- On the RTL both run at a stated faster bit rate (512 clocks a bit for
  the encoder, 1024 for the decoder); the real rate is tested on the
  model only.

Reference: `tools/protomodels/rds.py`. Tests: `tools/tests/test_fw_rds.py`,
16 on the golden model and 3 on the RTL (`test_rds_enc_group_cycle`,
`test_rds_dec_syncs_mid_block`, `test_rds_dec_corrects_loses_and_regains`;
782 k clocks, no divergence from the model). On the model: 45 and 50 MHz
at +-0.07 ppm, sync from any bit offset, 0B with C', bursts of span 1, 3
and 5, +-105 ppm and +-1 %, both ends together. PHY-GL-SDF:
`test_rds_dec_syncs_mid_block` (clock recovery from the pin, the
syndrome hunt from an arbitrary bit, sync and reports) passed on the
submitted netlist with typical-corner cell delays on 2026-11-26 (group
r1, 1 of 1, 38 min, `docs/VERIFICATION.md` L5).

## ISO/IEC 14443 Type A (NFC-A): nfca_card.loom and nfca_reader.loom

Written on 2026-11-26, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). Nothing in Loom was built for
NFC. Both programs work at baseband, at 106 kbit/s, with single-size
(4-byte) UIDs, cascade level 1. There is no 13.56 MHz carrier. The
reader's TX (the card's ENV) is the field as a logic level: high =
carrier, low = a pause (100 % ASK). The card's LM (the reader's RX) is its
load switch, with the 847.5 kHz subcarrier on-off keyed onto it. Two
cards' load modulation adds on the reader's antenna; the bench ORs their
lines. Sources: NXP MFRC522 data sheet Rev. 3.9, Proxmark3
`armsrc/iso14443a.c` and libnfc `iso14443-subr.c`, cited item by item in
`tools/protomodels/iso14443a.py`. The ISO text was not read.

Rates (fc = 13.56 MHz): a bit T = 128/fc = 9.44 us, 472 clocks at 50 MHz
and 425 at 45 MHz. The subcarrier's half period h = 8/fc is 29.50 clocks
at 50 MHz and 26.55 at 45 MHz.

**What it shows.** Bit-level anticollision. Two cards that answer
different bits in Manchester put the subcarrier in both halves of that
bit, which is no legal symbol. The reader sees the collision inside the
bit and resolves the population bit by bit. On a shared line, as in
CAN, `j1708_node` and `adb_device`, the sender reads its own bit back and the loser stops; here no card sees the
collision, the receiver does.

### The card: `nfca_card`

Thread 0 alone, 402 words (data 0x1C0-0x1FF). It decodes the reader's
modified Miller by timing the pauses rise to rise with `NOW`: 2, 3 or 4
half bits, with thresholds at 2.5 and 3.5 halves (a margin of 118 clocks
at 50 MHz). It sends Manchester on the subcarrier with `SETP ... D` on a
tick of h (TICK_INT/TICK_FRAC 29 + 128/256 at 50 MHz, 26 + 140/256 at
45 MHz), so every subcarrier edge is a staged edge. The tightest step, E
followed by D, has 4 slots and 10 clocks of slack at 45 MHz. Bytes are
stored with their odd parity at bit 8 and sent as 9 bits, so the parity
costs nothing at run time and a received frame is checked by comparing
whole words. It answers REQA and WUPA (ATQA), an ANTICOLLISION whose NVB
prefix matches its UID (the rest of the UID and BCC, from the split bit,
the split byte's parity included), and its own SELECT (SAK and CRC_A,
precomputed). Anything else (a wrong prefix, another UID, a bad CRC_A)
leaves it silent. The first reply edge comes FDT (1236/fc after a last 1,
1172/fc after a 0) after the rising edge of the reader's last pause:
measured 8.5 to 10.5 clocks after the nominal at 50 MHz and 5.6 to 7.6
at 45 MHz, inside the +0.4 us window (20 and 18 clocks).

### The reader: `nfca_reader`

Thread 0 alone, 431 words (data 0x1B0-0x1FF). It sends modified Miller
on a quarter-bit tick (32/fc, which is also the pause length t1); every
pause is two staged edges with 30 clocks of slack. It receives on a
1-clock tick: it anchors on the start bit's first subcarrier edge, ends
each half-bit window with `CSRW TD` and counts the subcarrier's high runs
with `WAITP RX, 1, T` and `WAITP RX, 0, T`. 2 or more of 4 runs in a half
is subcarrier. D = 1, E = 0, subcarrier in both halves = a collision,
neither = F (the end). At the first collision it keeps the bits below,
takes a 1 there and sends the next ANTICOLLISION with one bit more (NVB
counts bytes and bits, the split byte sent cut short), until a whole UID
comes back; then BCC, SELECT, SAK and CRC_A.

The finding: the first version counted edges with `WAITE ANY` and missed
some. Two cards at the two ends of the FDT window answer 20 clocks apart,
and their subcarriers OR into a wave with a 9.5-clock low gap, shorter
than the 3-slot edge-counting loop. The reader counts high runs (level
waits) instead.

Host words. Card: TICK_INT and TICK_FRAC of h, T, FDT after a 1 and
after a 0 (clocks), UID0 | UID1 << 8, UID2 | UID3 << 8, ATQA, SAK;
nothing is reported. Reader: TICK_INT and TICK_FRAC of T/4, T, T/2, TMO;
then any word runs one activation and the reader reports STATUS (0
selected, 1 no card, 2 a missing or bad ANTICOLLISION answer, 3 BCC, 4
SAK or its CRC_A, 5 over 40 rounds), ATQA, the UID's two words and SAK.

### What is out of reach

- Cascade levels 2 and 3 (7- and 10-byte UIDs): about 25 more words in
  the reader, which has 1 free (431 words of code and 80 of buffers in
  512), and about 30 in the card, which has 46. Packing the reader's
  received bits 9 to a word, as the card stores them, would free about
  40 words.
- 212, 424 and 848 kbit/s: the card answers in BPSK there (MFRC522 Table
  4), the subcarrier always on with phase reversals, and a count per half
  bit cannot see a phase. At 848 kbit/s a bit is 16/fc, 59 clocks at
  50 MHz, less than the reader's 13-slot (52-clock) bookkeeping a bit
  plus a window.
- ISO/IEC 14443-4 (RATS, ATS, I-blocks): a protocol layer above, with
  frames up to 256 bytes; neither program has the memory left (46 and 1
  words).

Limits, stated plainly:

- Baseband only: no 13.56 MHz carrier, no RF. A front end makes the field
  and loads the coil.
- Cascade level 1 only (4-byte UIDs), 106 kbit/s only, no HLTA or HALT
  state, no ISO/IEC 14443-4.
- The bit grids come from the chip's clock, not from the carrier: the
  card's subcarrier is within 1 clock of the fc/16 grid (fractional
  tick), and the reader's whole-clock T drifts 0.2 clock a bit at 45 MHz
  (10 over a UID answer), inside its windows' margin.
- An MFRC522 detects collisions in hardware and reports CollPos; here it
  is a count in software, with at most one collision recorded per answer
  (the first, which is all the algorithm needs).
- The ISO text was not read. Five figures are from memory, unchecked,
  and marked so in the model: the pause length t1 (28/fc to 40.5/fc),
  the FDT's reference edge (the end of the last pause) and its +0.4 us
  tolerance, the card's states, the split byte's parity, and ATQA's byte
  order.
- Each program runs alone: the card uses three quarters of the memory
  and the reader nearly all of it, so the two cannot share a chip.

Reference: `tools/protomodels/iso14443a.py`. Tests:
`tools/tests/test_fw_iso14443a.py`, 14 tests (13 scenarios and one check
of the model itself), 4 of them on the RTL (`test_nfca_card_reqa_to_sak`,
`test_nfca_reader_one_card_45mhz`, `test_nfca_reader_two_cards_collide`,
`test_nfca_reader_no_card`; 662 k clocks, no divergence from the model).
On the model: 45 and 50 MHz, 1, 2 and 3 cards ORed with splits at bit 0
and bit 31, a bad BCC, a bad CRC_A, no card, the card's prefix rules, and
answers at both ends of the FDT window. PHY-GL-SDF:
`test_nfca_card_reqa_to_sak` passed on the submitted netlist with
typical-corner cell delays on 2026-11-27 (group f1, 1 of 1, 22 min,
`docs/VERIFICATION.md` L5).

## CRSF: crsf_rx.loom and crsf_tx.loom

Written on 2026-12-15/16, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). CRSF (Crossfire, also used by
ExpressLRS) is the serial link between a radio-control receiver and a
flight controller: a UART (8N1: a low start bit, 8 data bits least
significant bit first, a high stop bit) at 420000 baud, idle high. A frame
is an address byte, a length byte N (2 to 62), a type, N - 2 payload
bytes and a CRC-8 (polynomial 0xD5) over the type and the payload. The
RC-channels frame (type 0x16, N = 24) packs 16 channels of 11 bits into
22 bytes. Both programs run at the signed-off 45.45 MHz clock (a bit is
108.2 clocks). Sources (the TBS specification, Betaflight, the crsf-wg
wiki and ExpressLRS) are cited item by item in `tools/protomodels/crsf.py`.

Hardware it borrows: the M2 core (pins, deadlines, timed `WAITP`, the
FIFOs), the bit engine's shift register in manual mode (`SHI`/`SHO`,
built for the synchronous serial programs), its CRC unit (built for USB's
CRC5/CRC16 and CAN's CRC15), given CRSF's polynomial, and `LD`/`ST`
(slice B, 6.11). No hardware knows CRSF or a UART: the 8N1 framing, the
length rule, the CRC feed, the channel packing and unpacking, the
counters, the frame sync and the send period are firmware.

**The CRC trick.** A UART byte arrives least significant bit first, but
the CRC-8 is defined most significant bit first, so `SHI` cannot feed the
CRC unit in line order. Both programs point `BE_PINS.out` at pin index
31, which no write reaches (SEMANTICS 6.3), set the shift direction to
most significant bit first, and feed each type and payload byte to the
CRC with eight `SHO`s that drive no pin. In `crsf_rx` they run in the
idle stretch between the next byte's start-bit middle and its first data
bit, so the CRC is complete when the CRC byte has arrived.

### crsf_rx.loom: the flight-controller side

Thread 0, 254 words (data 0x100-0x125). It samples on a quarter-bit tick
(TICK 27 + 14/256 at 45.45 MHz), within -15 to +12 clocks of each bit's
middle. It checks the length and the CRC, unpacks the 16 channels of a
0xC8 channels frame into the table that is not in use as the bytes
arrive, and on a good CRC publishes it with one store (a double buffer,
so the host never reads half a table). Frames may come back to back or
apart; 50 bit times of idle inside a frame truncate it. After a bad
length or a framing error it discards bytes until an idle gap.

One word per frame to OUTQ[0]: bits 7:0 the type, bit 8 set for a
channels frame from 0xC8, bits 15:12 the reason (0 good, 1 CRC, 2
length, 3 truncated, 4 framing error). Counters for each reason are at
0x120-0x124.

### crsf_tx.loom: the receiver side

Thread 1, 206 words and a 40-word frame buffer. It sends an RC-channels
frame every PERIOD ticks (one tick a bit; 1680, 4 ms, by default), and
after every LSN-th one, back to back, a link-statistics frame (type
0x14, ten bytes), the telemetry an ExpressLRS receiver sends to the
flight controller. The next frames are built in the 160 ticks after a
frame, one byte every 4 ticks; a PERIOD shorter than a frame plus 163
ticks is raised to that. Host words on INQ[1]: bits 15:11 = k (0 to 15)
sets channel k + 1 to bits 10:0; 16 sets PERIOD to bits 10:0 x 8 ticks;
17 sets LSN (0, never, is the default). Every edge is within 4 clocks
of its place on the bit grid measured from its byte's start edge (3.7 %
of a bit); against the ideal 420000-baud grid over a frame, -2.9 to
+3.2 clocks.

### Running both together

The two load together (500 of the 512 words, threads 0 and 1). TBS gives
the receiver-to-flight-controller link as two wires, full duplex, so
`crsf_tx` only sends and `crsf_rx` only receives;
`test_crsf_tx_to_rx_on_two_threads_through_a_wire` wires OUT0 to IN0.

Weaker than a hardware UART, stated plainly:

- `crsf_rx` finds a start edge to a quarter bit, not a sixteenth. A start
  bit that comes while it is reporting a frame is found up to 28 clocks
  late.
- An error is reported at the idle gap that ends the discarded bytes, not
  at once.
- `crsf_tx`'s edges sit on the 4-clock slot grid; a channel rewritten
  during a build goes out in that frame or the next; INQ is read only
  between a build and the next frame.
- Full duplex is a reading of the TBS specification. Betaflight's source
  comment says single-wire half duplex; newer sources give that form only
  between a handset and its TX module, which would be a different program.
- `crsf_rx` takes channels only from address 0xC8 (as Betaflight does) and
  reports other frames by type. It cuts a frame at a 50-bit gap (119 us),
  where Betaflight drops a frame not complete 1748 us after its first
  byte; for a sender that sends a frame's bytes back to back they agree.
- 400000 baud (an older revision) needs its own tick (28 + 105/256 at
  45.45 MHz); 921600 baud and up do not fit 4 ticks a bit at 45.45 MHz.
- Unchecked: the CRC-8 check value 0xBC (computed) and 4 ms as the
  default period.

Reference: `tools/protomodels/crsf.py`. Tests:
`tools/tests/test_fw_crsf.py`, 16 on the model and 3 on the RTL
(`test_crsf_rx_takes_rc_frames_back_to_back_with_telemetry`,
`test_crsf_tx_sends_channels_and_link_statistics`, and the loopback; no
divergence from the model). On the model: every rejection with its
reason and counter (CRC, length 1 and 63, truncated, a low stop bit,
address 0xEE, a channels frame with N = 25), an out-of-sync start,
senders at 416666 baud and +-2 %, the 50 MHz tick, idle of 0 to 4 bits
in quarter bits and 49 to 51 bits between frames, channels 0, 2047 and
the crsf-wg worked frame, PERIOD 1680, 700 and 300 (raised to 563), and
INQ updates. PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5): the loopback
(about 130 k clocks at 45.45 MHz); a shorter one is
`test_crsf_rx_takes_rc_frames_back_to_back_with_telemetry` (about 75 k).

## spdif_rx: S/PDIF (IEC 60958 consumer) receiver at 32 kHz

Written on 2026-12-15/16, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). It is the receiving end of
[`spdif_tx`](#spdif_tx-spdif-iec-60958-consumer-transmitter-at-the-envelopes-edge):
two-channel PCM in biphase mark code (BMC: every bit cell starts with a
transition, and a 1 has a second one in its middle), with the B, M and W
preambles, at 32 kHz on the signed-off 45.45 MHz clock. A unit interval
(UI) is half a cell, 128 to a frame: 11.096 clocks at 32 kHz.

Hardware it borrows: the bit engine's NRZI decoder (SEMANTICS 6.9.1,
built for USB: `SHI` gives 1 when the line has not changed since the last
sample) turns the line into half-cell symbols; `WAITE` (built for
edge-triggered protocols) is the phase detector; the data memory (6.11)
is a ring between two threads; the shared flags pace them. Loom has
nothing for BMC and no clock recovery for it. The clock recovery, the
cell alignment and preamble lock, the BMC check, the bits, the parity,
the block bookkeeping and the output words are firmware.

**Clock recovery.** Thread 2 samples IN0 once a UI. A `WAITE ANY` after
a window's last `SHI` completes in the first slot that sees the next
cell-boundary edge (BMC has one at every cell boundary); the 16 `SHI`s
of the next window then sit in fixed slots, the ones nearest the
half-cell centres, and the next `WAITE` in slot 44. No instruction in the
window can stall, so the schedule is exact. Each half-cell is sampled
somewhere in a 4-clock span, set by where the anchoring edge fell in its
slot; `capture_window` in `tools/protomodels/spdif_rx.py` shows that span
at least 1 clock inside every half-cell for a UI from 0.1 % short to
1.3 % long.

**Lock.** Thread 3 asks the sampler for one-half-cell slips until a ring
word starts with a preamble; a W resets the count and the next B or M
takes the lock. From a cold start the first frame out was the sixth on
the line in six runs. Then it checks the code and the parity and pushes
three words a frame to OUTQ[3]: the left sample, the right sample (the
16-bit sample in slots 12 to 27), and a status word (bit 0 a BMC
violation outside a preamble, bit 1 lock lost, bit 2 words dropped for a
full OUTQ, all three sticky; bit 3 the block start; bits 4 to 7 and 8 to
11 V, U, C and parity good for each channel). The host assembles the
192-bit channel status from the C bits.

**Why 32 kHz only.** Every half-cell costs one `SHI`. At 45.45 MHz a UI
is 2.77 slots at 32 kHz, 2.01 at 44.1 kHz and 1.85 at 48 kHz. At
44.1 kHz the `SHI`s must be exactly two slots apart: the capture span
touches a half-cell edge, and no two spare slots are adjacent for the
two-slot `ST` that hands the symbols on. At 48 kHz some half-cell cannot
be caught at all. The program refuses both: it never locks and pushes
nothing (`test_spdif_rx_faster_rates_refused`). The schedule is in slots,
so it is for 45.45 MHz; a 45.1584 MHz board decodes with no margin.

**No loopback with `spdif_tx`.** The two programs load together (TX on
threads 0 and 1, RX on 2 and 3), but they cannot talk to each other.
`spdif_tx` needs 3 slots a half-cell, so a UI of at least 12 clocks;
this receiver's schedule needs about 11.1 (11.0 to 11.25), and 12 is 8 %
outside it. Wired OUT0 to IN0 at TICK 12, the line is good (the reference
decoder reads it) and the receiver never locks
(`test_spdif_rx_tx_loopback_out_of_range`).

Weaker than a dedicated receiver, stated plainly:

- One sample a UI, so the jitter tolerance is small: on the model, at
  +-1000 ppm, +-0.5 clock (0.045 UI) of random edge jitter is clean and
  +-0.75 is not (wrong bits, flagged by the BMC check). A receiver should
  take 0.25 UI peak to peak at high jitter frequency (EBU Tech 3250-E
  6.3.6, from a summary, unchecked), far more than this.
- 32 kHz only, on a 45.45 MHz clock only; no variable-pitch input (the
  +-1000 ppm accuracy class is from memory, unchecked).
- A BMC violation exactly on a window boundary is never sampled and shows
  as a lock loss (bit 1), not as bit 0. Slots 8 to 11 and the auxiliary
  bits are dropped. A dead input stalls the sampler: no words, no error.
- IEC 60958-1 and -3 were not read. The coding facts are cited to EBU
  Tech 3250-E, and the IEC clause numbers in the sources are marked
  unchecked.

Memory: 202 words: thread 2 at 0x100-0x13D, thread 3 at 0x180-0x1EE and
its subroutine `getbits` at 0x150-0x16C in thread 2's quarter, the ring at
0x178-0x17F. Threads 0 and 1 are free. `--strict`: no deadline pairs
(thread 3's three pushes are `.bounded` behind a `WAITB OUTQ_NF`).

Reference: `tools/protomodels/spdif_rx.py`. Tests:
`tools/tests/test_fw_spdif_rx.py`, 12 on the model, 4 of them also on
the RTL (`test_spdif_rx_audio`, `test_spdif_rx_parity_and_bmc`,
`test_spdif_rx_rate` at -1000 and +1000 ppm with +-0.25 clock of jitter;
307 k clocks, no divergence from the model). On the model only: a whole
216-frame block with the channel status assembled, the jitter sweep, a
lock loss and relock, the refused rates, the loopback finding and the
schedule margins. PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5):
`test_spdif_rx_rate[-1000]` (73,600 clocks), the line at its fastest
legal rate with jitter, where the sampling has least margin.

## MIDI: midi_in.loom and midi_out.loom

Written on 2026-12-16, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). MIDI 1.0 is the serial link
between electronic musical instruments: a UART (8N1) at 31,250 baud
(+-1 %), idle high on the logic side of the receiver's opto-isolator. A
message is a status byte and 0 to 2 data bytes. Running status lets a
sender leave out a status byte equal to the last one sent. System
Real-Time bytes (F8 to FF; F8 is the Timing Clock) may come between any
two bytes, even inside another message. A System Exclusive message runs
from F0 to F7 with a body of any length. Both programs run at the
signed-off 45.45 MHz clock (a bit is 1454.4 clocks). The reference is
`tools/protomodels/midi.py`: a parser and a running-status encoder from
the specification's message tables and its "Running Status", "System
Real-Time" and "System Exclusive" sections, with the line framing of
`uart.py`.

Hardware it borrows: the M2 core only. Pins, the deadline timer and the
FIFOs (`PUSH`, `WAITB OUTQ_NF`) were built for the UART programs, and the
receiver's framing is `uart_rx.loom`'s. The sender adds the
deadline-latched pin write (`SETP ... D`, SEMANTICS 6.10, built so a
firmware edge lands on its exact tick). No hardware knows MIDI: the
running status, the Real-Time pass-through inside a message, the message
lengths, the System Exclusive streaming and its limit, the error counts,
the record format and the clock schedule are firmware.

### midi_in.loom: the receiver

Thread 0, 199 words: thread 0's quarter and 71 words of thread 1's
(0x080-0x0C6). It samples on an eighth-bit tick (TICK 181 + 205/256 at
45.45 MHz, 200 at 50 MHz). Every sample is the `JP` right after its
`WAITD`, from P - 12 clocks before the middle of its bit to 12 after
(P = 182 clocks, one tick). Measured on the model, the samples sit -3.7
to -3.5 % of a bit from the middle at 31,250 baud, -20.6 to -1.7 % with
a sender 1 % slow and -11.1 to +8.1 % with one 1 % fast. The tests
assert the window for every sample at +-1 % and decode at +-2 %. After a
stop bit the parser is back at the start-bit wait in at most 62 slots
(248 clocks, measured), well before a back-to-back start bit (715 clocks
or more).

Parsing follows the specification. A Real-Time byte is delivered as soon
as its stop bit is sampled and changes nothing, so a clock byte between
the two data bytes of a Note On comes first and the Note On completes
untouched. 80 to EF set running status; F0 to F7 clear it; a data byte
with no status in effect is stray; any status other than Real-Time
closes an open System Exclusive. Where the specification is silent the
program takes the reading safest on the wire, and the model takes the
same: a framing error (a low stop bit) drops the byte, abandons the
message in progress and clears running status (an open System Exclusive
stays open); a body over 255 bytes is truncated and its end record says
so; the F7 that closes a System Exclusive is reported only as its end.

One two-word record per message to OUTQ[0]. W0 = b0 | b1 << 8 (bit 15
0); W1 = b2 | OVR << 7 | N << 8 | kind << 12 | 0x8000. Kinds: 0 a message
(b0 the status, b1 and b2 the data, N data bytes), 1 Real-Time, 2 System
Exclusive data (up to three body bytes, streamed as they arrive), 3
System Exclusive end (b1 = 1 if truncated), 4 a framing error and 5 a
stray data byte (b1 the count, modulo 128). Bit 15 tells W0 from W1, so a
host can resynchronise after a dropped W1. A message takes two words
because it carries up to 22 bits and a FIFO word has 16.

### midi_out.loom: the sender

Thread 2, 124 words, in its own quarter. One tick is one bit (TICK
1454 + 102/256 at 45.45 MHz, 1600 at 50 MHz), and every edge is a staged
`SETP ... D`, so it lands on the exact clock of its tick: measured -0.8
to 0.0 clocks from the 31,250-baud grid, bit times of 1454 or 1455
clocks. The tests check every edge against k x 1 % of a bit at bit k and
against 2 clocks. With INQ fed, frames follow each other with no idle
bit, inside and between messages (11 bytes of six messages, every frame
exactly 10 bits after the one before). From idle, the start bit lands 1
to 2 bits after the word arrives.

Host words on INQ[2]: bit 15 = 0, a message (the status in bits 7:0, the
first data byte in 14:8, and for a status with two data bytes a second
word with the second in 6:0); bits 15:14 = 10, a raw byte (System
Exclusive bodies; F0 and F7 go as messages); bits 15:14 = 11, the Timing
Clock interval in bit times of 32 us (0 = off; 651 is 120 BPM). It leaves
out a channel status equal to the last one sent. Any F0 to F7 status, as
a message or a raw byte, clears running status; Real-Time does not touch
it. The Timing Clock goes out only between messages, on an absolute
schedule, so lateness never adds up: when the line is idle exactly 2
bits after its tick (at an interval of 30, the F8s are exactly 30 bits
apart), and behind a message right after it.

### Running both together

`midi_in` on thread 0 and `midi_out` on thread 2 load together, and
thread 3's quarter is free. `test_loopback_out_to_in_on_two_threads`
wires OUT0 to IN0.

Weaker than a dedicated MIDI UART, stated plainly:

- `midi_in` spills 71 words into thread 1's quarter, so thread 1 cannot
  run beside it.
- OUTQ holds two records. A record that finds no room is dropped whole
  (or its W1 is), never stalling the receiver, and the next record
  delivered carries OVR. A host that falls behind loses records.
- The framing-error and stray-byte counts wrap at 128. A framing error
  inside a System Exclusive loses that byte (it is reported).
- `midi_out` never splits a message for a Timing Clock, so an F8 behind
  a three-byte message is up to 30 bits (about 1 ms) late. Raw bytes
  each get one idle bit before them.
- One timing argument in `midi_out` is by hand, not by the checker. On
  the idle path the wait for a message's second word may last up to one
  tick, and the checker counts it as one slot; the header gives the
  argument (1454 - 80 clocks of slack).
- The MIDI specification was not re-read for this work. Its figures are
  as the agent knew them, cross-referenced to Linux `seq_midi_event.c`
  and the Arduino MIDI Library, and those citations are unchecked.

`--strict`: `midi_in` 4 deadline pairs, worst slack 543 clocks;
`midi_out` 8 pairs, worst slack 1250 clocks, two `POP`s `.bounded`
behind a `WAITB INQ_NE`. Both proofs hold at 50 MHz too.

Reference: `tools/protomodels/midi.py`. Tests:
`tools/tests/test_fw_midi.py`, 16 on the model, 6 of them also on the
RTL (`test_in_note_on_running_status_and_a_clock_inside_a_message`,
`test_in_sysex_a_stray_byte_and_a_program_change`,
`test_in_sender_at_one_per_cent_off_and_every_sample_inside_its_bit` at
-1 and +1 %, `test_out_running_status_rules_and_every_edge_in_its_window`
and the loopback; about 898 k clocks, about 17 % over the RTL clock
guideline, no divergence from the model). On the model only: a framing
error and a break, overrun, a System Exclusive over a lowered limit of 6
and one of 258 bytes at the real limit, System Common lengths, senders at
+-2 %, a random 18-byte stream, System Exclusive sent as raw bytes and
the clock every 30 bits. PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5):
`test_out_running_status_rules_and_every_edge_in_its_window` (11 bytes,
about 165 k clocks), whose every edge is a deadline-latched write checked
to 2 clocks; for the receiver,
`test_in_sender_at_one_per_cent_off_and_every_sample_inside_its_bit` at
+1 % (about 35 k clocks).

## ISO/IEC 7816-3 T=0: iso7816_card.loom and iso7816_reader.loom

Written on 2026-12-16, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). ISO/IEC 7816-3 is the
contact interface of SIM, bank and identity cards. The reader drives the
card's clock (CLK) and reset (RST), and one open-drain I/O line carries
characters both ways, one at a time: a start bit, 8 data bits and an
even parity bit, each one etu long (elementary time unit; 372 CLK cycles
at the initial rate). After RST rises the card sends its Answer To Reset
(ATR): TS (0x3B for the direct convention, 0x3F for the inverse), T0,
the interface bytes, the historical bytes and, when a protocol other
than T=0 is offered, a check byte TCK. In T=0 a receiver that sees bad
parity pulls I/O low in the guard time (the error signal) and the sender
repeats the character. A command is a 5-byte header (CLA INS P1 P2 P3)
answered by procedure bytes (0x60: wait; INS: all the data; INS xor 0xFF:
one byte; SW1: the status word follows). Both programs run at the
signed-off 45.45 MHz clock. The reference is
`tools/protomodels/iso7816.py`. ISO/IEC 7816-3 itself was not read: it
is not open. The model cites SIMtrace2 (`card_emu.c`, `iso7816_fidi.c`)
and the CCID driver (`towitoko/atr.c`) by file and function, and marks
unchecked every figure taken from published summaries instead: the
character frame and guard time, the error signal at 10.5 +- 0.2 etu for
1 to 2 etu, the 16 etu between characters in opposite directions, the
procedure bytes, RST low for at least 400 CLK and CLK from 1 to 5 MHz.

Hardware it borrows. The card: pins (`JP`, `WAITE` on CLK, `OEP` for
the open drain), the bit engine's `SHI` in manual mode (SEMANTICS 6.9,
built for the synchronous serial programs), whose `DIR` and `INV` bits
give the inverse convention for free, `PAR` (built for UART parity) and
`LD`/`ST` (6.11, built for `i2c_slave_eeprom`). The reader: the same,
plus `SHO` with the open-drain pin mode (`OD_MASK`, built for I2C), the
deadline-latched pin write (`SETP ... D`, 6.10) for a CLK with
clock-exact edges on its own thread, `WAITE ... T` with the deadline as
a time-out, and the tick restart of SEMANTICS 4 to lock its sampling to
each start edge. No hardware knows a smart card: the card's whole time
base, the framing and parity in both conventions, the error signal and
repetition both ways, the ATR and its timing, the ATR parse (TS, T0, the
TDi chain, the historical bytes, TCK) and T=0's commands and procedure
bytes are firmware.

### iso7816_card.loom: the card

Thread 0, 239 words. A card has no clock of its own, and neither has
this program: every time in it is a count of the reader's CLK rises
(`WAITE CLK, RISE` in a `DJNZ` loop). So its etu is exact whatever CLK
the reader gives, and it has no deadline pairs to prove. The cost is a
bound on CLK. A rise is seen 2 to 6 chip clocks after the pad edge, and
the work at an etu boundary (8 slots at most, with the next `WAITE`) must
end before the next rise is seen, so CLK must be at most the chip clock
/ 32 with a 50 % duty: 1.42 MHz at 45.45 MHz (on the model it works at
/ 30 and loses rises at / 28). It sends its ATR about 500 CLK after RST
rises (503 measured) and knows READ BINARY and UPDATE BINARY on a
16-byte file (67 00 for a bad length, 6D 00 for any other instruction).
It drives I/O with `OEP` alone and never writes `OD_MASK`, so the two
programs do not race on that register (the race of `docs/BUGS.md` row
14). Its code runs from thread 0's quarter into thread 1's and skips
0x080-0x087, where the reader's CLK thread lives.

### iso7816_reader.loom: the reader

Two threads, 253 words. Thread 1 (8 words) makes CLK on OUT0: a staged
`SETP ... D` on every tick of 20 clocks, the chip clock / 40, 1.136 MHz
at 45.45 MHz, every edge exact (measured: 40 clocks a period after the
first, which is 44). Thread 2 runs the protocol on a tick of half an
etu, a whole number of its own CLK periods, and rewrites `TICK_INT` at
every start edge it sees, so it samples each character at (k + 0.5) etu
after its edge. Its pairs are proved for an etu of 8 CLK or more. It
holds RST low for 504 CLK, reads and parses the ATR, then sends the host's
T=0 commands from INQ[2] and pushes every character it receives, with a
tag and the count of error signals it sent, to OUTQ[2]. Getting it into
its words took three rounds of cuts from a first draft of about 310.

### Running both together

The two programs fill 492 of the 512 words, on three threads: the card
on thread 0, the reader's CLK on thread 1 and its protocol on thread 2.
Thread 3 must not be started. The tests wire OUT0 to IN0, OUT1 to IN1
and BIDIR0 to BIDIR1 with a pull-up, as a board would.

Measured on the pins (CLK = chip clock / 40; a test etu of 8 CLK, 320
clocks, and 372 CLK on the model): every edge of every character from
either program 0.000 etu from its place (the tests allow 0.2 etu,
unchecked); the card's ATR 503 CLK after RST rises (window 400 to
40000); the reader's RST low 504 CLK (at least 400); at least 12 etu
from start to start one way and 16 where the direction turns; error
signals at 10.5 etu, 1.5 etu long; the repetition at least 13 etu after
the first copy's start.

Weaker than dedicated hardware, stated plainly:

- The card counts CLK in software, so CLK must be at most the chip
  clock / 32, 1.42 MHz at 45.45 MHz. Cards may be run up to 5 MHz
  (unchecked). The reader's CLK is fixed at the chip clock / 40.
- The RTL runs use a test etu of 8 CLK (Fi 512 / Di 64, a legal pair,
  but only after a PPS exchange this reader does not do), to keep RTL
  time near the guideline. The real initial etu, 372 CLK, runs on the
  model only.
- No PPS, so both stay at the initial etu (the etu is a data word, for
  the tests); no T=1, no warm reset, no clock stop.
- The reader reports that a TCK is present but does not check its
  value, and does not refuse an ATR that starts before 400 CLK. It waits
  57600 CLK for TS where a card is allowed 40000, so a good card is
  never cut short, but a late one is not refused at 40000.
- The reader's output goes straight to OUTQ: a host that lets OUTQ fill
  loses words (never the line's timing).
- The pair needs three threads and 492 words, so nothing else fits
  beside it.
- The card looks at RST only while it waits for a start bit.
- Five tries at most each way, then the card counts a failure and the
  reader abandons the command (ISO 7816-3 leaves the number to the
  application).
- ISO/IEC 7816-3 was not read (above).

Reference: `tools/protomodels/iso7816.py`. Tests:
`tools/tests/test_fw_iso7816.py`, 20 scenarios on the model (15 test
bodies), 3 of them also on the RTL (`test_card_parity_errors_both_ways`,
`test_reader_update_with_errors_both_ways` and
`test_reader_and_card_on_two_programs`; 682 k clocks, no divergence from
the model). On the model only: the card's ATR, READ and UPDATE, its pin
timing (the RTL parity scenario makes the same checks), the inverse
convention, the error status words, the initial etu of 372 CLK for both
programs, CLK / 32, / 48, / 64 and / 100 for the card, four ATR variants
for the reader, NULL and one-byte procedure bytes, a bad TS, and the
reader's ATR and READ (the RTL loop runs it against the card program).
PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5):
`test_card_parity_errors_both_ways` (about 185 k clocks at the test etu):
the ATR, a header with a parity error and its repetition, the error
signal the card drives and a data byte sent twice, with the ATR window,
every edge and the spacing checked.

## ps2_device.loom: a PS/2 device (the keyboard side), both directions

Written on 2026-12-16, after the hardware was complete (D-032). PS/2 is
the keyboard and mouse port of the IBM PS/2 and of every PC after it:
two open-collector lines, CLK and DATA, with pull-ups, and the device,
not the host, makes the clock (10 to 16.7 kHz). Device to host, the
device puts each bit of an 11-bit frame (start 0, eight data bits least
significant first, odd parity, stop 1) on DATA while CLK is high, and
the host samples at the falling edge. The host may inhibit at any time
by holding CLK low for 100 us, and a device interrupted mid-frame must
abort and send again. Host to device, the host requests to send (CLK low
at least 100 us, DATA low, CLK released) and the device clocks the bits
in, reading DATA while CLK is high, then acknowledges by pulling DATA low
across an 11th pulse. PS/2 is a design-target protocol, but only from
the host side: `ps2_host.loom` only listens. This program is the other
end, and it speaks both ways. It adds a program to the PS/2 protocol,
not a new protocol. The reference is `tools/protomodels/ps2_device.py`
(`Ps2HostModel`, a PS/2 host that checks every window). It takes its
windows from Chapweske's PS/2 notes, and one IBM figure in it is marked
unchecked.

Hardware it borrows: the M2 core (pins, `WAITD` deadlines on a tick the
program sets, `WAITB INQ_NE, T` as a test, `INQ` and `OUTQ`); the
open-drain pin mode (`OD_MASK`, SEMANTICS 3 and 6.3, built for I2C) on
both lines, which lets one thread drive a line and still read the host
pulling it low; `OUT` through a one-pin group (`OUTGRP`) to put a
frame's bit on DATA in one slot; and `PAR` (built for UART parity) for
the odd parity both ways. No hardware knows PS/2: the clock itself, the
framing, the check for an inhibit before each falling edge and the abort
and re-send, the 50 us idle rule before a frame, the request-to-send
detection, the 10-pulse receive with a sample in the middle of each high
half, the ack pulse, a host that does not let DATA go for the stop bit
(the device clocks on until it does, then reports a framing error, as
the standard has it), and a host that cuts its own transfer are
firmware.

**One quarter-period tick.** Everything runs on a tick of 909 clocks, a
quarter of a CLK period: 20.0 us at 45.45 MHz, so CLK is 12.5 kHz with
40 us halves. At 50 MHz the same image gives 13.75 kHz with 36.4 us
halves, also inside the band. DATA changes one tick after the rising
edge (the standard: at least 5 us) and one tick before the falling edge
(5 to 25 us). Edges are ordinary `SETP` or `OUT` writes after a `WAITD`,
so they sit on the 4-clock slot grid, 0 to 3 clocks late. No PS/2 window
is within a hundred times of that, so no edge is staged and the program
needs no `.staged_late`. The tick is proved down to about 100 clocks
(813 of 909 clocks spare); it is fixed by the protocol's microsecond
windows, not by the program's speed.

**Command semantics are the host side's.** The program does not
interpret what the host sends (0xFF reset, 0xED LEDs, 0xF3 typematic
rate and so on). Each byte goes to OUTQ[1] with a parity-error bit (8)
and a framing-error bit (9), and the Loom host pushes the replies (0xFA,
0xAA, 0xFE for a parity error) to INQ[1]. The tests do exactly that for
a reset. A keyboard's command handling is policy, not physical layer,
and would not fit beside the protocol in the thread's quarter.

With `ps2_host.loom` (thread 0, 45 words) in one image: 155 words, on
threads 0 and 1. The bench wires BIDIR0 and BIDIR1 to IN0 and IN1.

Measured on the pins (model, at 45.45 MHz; the RTL runs the same checks
through `Ps2HostModel` and asserts no violation): CLK period 79.65 to
80.00 us (window 59.9 to 100); CLK low 39.52 to 40.04 us and CLK high
39.96 to 40.13 us (30 to 50); DATA changes 19.98 us after the rising
edge (at least 5) and 20.15 us before the falling edge (5 to 25); CLK
high at least 99.98 us before a frame (at least 50); a re-sent frame's
start at least 50 us after the inhibit ends; the device's first pulse
130 to 139 us after the host pulled CLK low for its request (15 ms
allowed; 120 us of that is the host's own request); the host-to-device
packet 860 us (2 ms allowed); the ack's DATA edge while CLK is high. The
model caught the first ack pulse's high half at 60 us, outside the
window; it was fixed before the RTL run.

Weaker than a keyboard controller, stated plainly:

- The CLK rate is fixed by the tick (12.5 kHz at 45.45 MHz); to change
  it, edit `Q`.
- An aborted byte is re-sent alone. The standard re-sends the whole
  chunk (a two-byte break code), which INQ cannot know.
- The inhibit check covers bits 1 to 10, and the stop bit is always
  finished (the IBM reading). Chapweske aborts through the 11th pulse,
  so the two sources differ on that edge.
- No output buffer beyond INQ's four words, no typematic repeat, no scan
  matrix, no command handling.
- A full OUTQ[1] holds the device: the `PUSH` blocks, and the host sees
  a device that does not clock. The standard allows that for up to
  15 ms; a real host then reports an error.

`--strict`: 110 words, 19 deadline pairs, worst slack 813 of 909 clocks,
one `POP` `.bounded` behind a `WAITB INQ_NE, T`.

Reference: `tools/protomodels/ps2_device.py`. Tests:
`tools/tests/test_fw_ps2dev.py`, every scenario at the signed-off
45.45 MHz clock (the host model converts its microsecond windows at that
rate). 12 on the model (11 scenarios and the `--strict` check), 5 of
them also on the RTL, 579 k clocks in all, no divergence from the model:
`test_ps2dev_sends_bytes_every_bit_in_its_windows` (two bytes, every bit
and edge checked), `test_ps2dev_inhibit_mid_frame_aborts_and_resends`
(an inhibit after the fourth falling edge and the re-send),
`test_ps2dev_receives_a_command_and_acks`,
`test_ps2dev_reports_a_parity_error_and_still_acks` (bit 8 set, answered
by a 0xFE from the host side) and
`test_ps2dev_talks_to_ps2_host_on_two_threads` (`ps2_device` on thread 1
to `ps2_host` on thread 0 in one image, through the bench's wire). On
the model only, with the reason in each mark: eight bit patterns, an
inhibit at the stop bit (finished, not re-sent), a reset answered 0xFA
0xAA by the host side, a host that holds DATA past the stop bit (two
extra pulses, a framing error, no ack), a host that cuts its own
transfer, and a request to send while a byte waits (the command first,
then the byte). PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5):
`test_ps2dev_receives_a_command_and_acks` (one request to send, ten
pulses, the ack, every CLK half, the 15 ms and 2 ms limits checked;
about 50 k clocks).

## FrSky S.Port: sport_sensor.loom and sport_poller.loom

Written on 2026-12-16, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). S.Port (SmartPort) is the
single-wire telemetry bus of FrSky radio-control receivers. The receiver
polls with 0x7E and an ID byte (a 5-bit physical ID and three check
bits); the polled sensor answers with 8 bytes: frame type 0x10, a 16-bit
data ID, a 32-bit value low byte first, and a checksum, 0xFF minus the
byte sum with its carries folded in. In the answer, 0x7E and 0x7D are
sent as 0x7D and the byte xor 0x20. The line is UART 8N1 at 57600 baud,
inverted: idle low, a start bit high. Both programs run at the
signed-off 45.45 MHz clock (a bit is 789.14 clocks). There is no formal
standard. The reference, `tools/protomodels/sport.py`, cites Betaflight
(`smartport.c`, `smartport.h`, `frsky_crc.c`), EdgeTX
(`frsky_sport.cpp`, `frsky.h`) and the FrSky S-Port telemetry library by
file and line, and marks as unchecked the check bits of IDs 28 to 31,
the poll interval and the answer window.

Hardware it borrows: the bit engine's manual mode (`SHO`/`SHI`,
SEMANTICS 6.9, built for the synchronous serial programs) with its `INV`
bit, which is how the inversion is done (Loom's pads have no per-pin
inversion, so the `WAITP` and `JP` that find a start bit and test a stop
bit are written for the wire's levels); `OEP` for the direction
turn-around (built for open-drain and bidirectional pins); `PAR` for the
check bits. The sensor also uses the tick divider's restart on a
`TICK_INT` write (SEMANTICS 4, built so that a receiver can lock to a
start bit), on every start edge, as `lin_slave` does. The poller also
uses `LD`/`ST` (6.11, built for the device emulators' register files)
for the ID mask and the answer buffer. No hardware knows S.Port or even
a UART: the 8N1 framing, the poll recognition, the check bits, the
stuffing and un-stuffing, the checksum, the schedule and the turn-around
are firmware. Each side drives the wire push-pull while it sends and
releases it otherwise; a released wire reads low, which is idle.

### sport_sensor.loom: the sensor

Thread 0, 119 words, 0x000-0x076. The host sets the tick to half a bit
(394 + 146/256 at 45.45 MHz); the program restarts it on every start
edge it hears. INQ[0] takes the physical ID, the data ID and the value's
two halves before the first poll. Three-word updates (data ID, value
15:0, value 31:16, in one host transaction) are taken after every byte
the sensor hears except the ID byte that polls it. The answer's start
edge comes half a bit after the end of the poll's stop bit, so the
poller has released the wire; the sensor drives the wire for its answer
and releases it at the end of the last stop bit. OUTQ is not used.

Measured (45.45 MHz, 57600 baud, model; the RTL scenario checks the same
windows): the answer starts 0.5 bit + 16.6 clocks after the poll's stop
bit (window 0.5 bit + 0 to 23 clocks, from the synchroniser, the slot
grid and the tick restart); its 54 edges sit 0 to 3.6 clocks off the
57600-baud grid from its first edge (window 4), a rate of 57599 baud.
Polls from a poller 2 % slow or fast are answered (model).

### sport_poller.loom: the poller

The receiver's side of the same bus, on BIDIR1, 159 words from thread
1's reset vector (0x080-0x11E), with 11 data words at 0x130-0x13F that
are not in the image. INQ[1] takes a 32-bit mask of the IDs to poll (two
words) and the interval between poll starts in eighth-bit ticks (5530
is 12 ms, the library's period); the IDs are polled in increasing order,
round and round. Each poll gives one record on OUTQ[1]: a status word
(the ID, timeout, checksum error, broken answer, the frame type) and,
for a complete answer, the data ID and the value's two halves.

The whole schedule is one chain of `WAITD`s on an eighth-bit tick (98 +
164/256 at 45.45 MHz) that is never restarted, so poll starts are
exactly the interval apart (measured: 118,368 clocks for 1200 ticks,
nominal 118,368.75) and every poll edge is -1 to +3 clocks off its
8-tick grid (2.9 off the ideal 57600-baud grid). The answer is sampled
by testing the wire once a tick, which puts each sample up to an eighth
of a bit before the middle of its bit; a sensor 2 % fast or slow is read
correctly (model). The answer window (40 bits for the first start bit,
10 bits for each later one) is the program's choice: no source gives
one.

### Running both together

`sport_sensor` on thread 0 and `sport_poller` on thread 1 load together:
278 words. The poller's code spills into thread 2's quarter and its data
sits there too, so threads 2 and 3 must not be started.
`test_poller_to_sensor_on_two_threads_through_a_wire` runs them in one
image with the wire between their pads: one poll, the stuffed answer,
the poller's record, and no contention at either turn-around.

Weaker than a dedicated part, stated plainly:

- No source states the formula for the ID check bits. The model's
  formula reproduces all 28 IDs in the FrSky S-Port library's table and
  Betaflight's four; the check bits of IDs 28 to 31 are its
  extrapolation.
- The 12 ms poll interval and the answer windows are not checked
  against any receiver.
- The sensor's answer delay is fixed at half a bit, not configurable.
  It sends only data frames (0x10), one data ID per sensor (a real
  multi-value sensor rotates data IDs), and an update is taken between
  bytes: its second and third words must already be in INQ.
- The poller spills out of its quarter (above).
- One record waits for OUTQ room, so a host that does not pop delays the
  next poll (the schedule then restarts at the late poll; nothing is
  lost).
- A scan of the mask takes up to 32 x 9 slots (1.5 bits), so an interval
  shorter than a poll and its answer polls as soon as the record is out,
  not on the grid.
- The poller does not answer for itself (a real receiver also sends its
  own RSSI and battery as ID 25).

`--strict`: `sport_sensor` 8 deadline pairs, worst slack 16 clocks at
its `.tick` floor of 80 clocks (it runs at 394.57); `sport_poller` 18
pairs, worst slack 16 clocks at its floor of 48 (it runs at 98.64). No
`.bounded`, no `.staged_late`.

Reference: `tools/protomodels/sport.py`. Tests:
`tools/tests/test_fw_sport.py`, at 45.45 MHz and 57600 baud: 14 on the
model (12 scenarios, the check-bit table and the `--strict` check), 3 of
them also on the RTL, 548 k clocks in all, no divergence from the model:
`test_poller_polls_records_and_times_out` (a good answer and a timeout,
234 k clocks), `test_poller_to_sensor_on_two_threads_through_a_wire`
(180 k) and `test_sensor_answers_a_poll_with_stuffing` (134 k). On the
model only: a wrong ID, bad check bits and an ID byte not after 0x7E, a
value update, rate errors both ways for each program, a bad checksum and
a broken answer, the ID-mask scan with wrap, and an interval shorter
than the answer. PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5):
`test_sensor_answers_a_poll_with_stuffing` (one poll and a 12-byte
answer with two stuffed bytes, every edge measured against the
57600-baud grid and the answer delay against its window; about 0.12 M
clocks after the load).

## ccTalk: cctalk_host.loom and cctalk_device.loom

Written on 2026-12-17, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). ccTalk (Money Controls, now
Crane Payment Innovations) connects a gaming or vending machine to its
coin acceptors, note validators and hoppers. It is one open-collector
data line with a pull-up at the host, 9600 baud 8N1, half duplex, so
every node hears its own bytes. A message is destination, data length
n, source, header (the command), n data bytes and a checksum that makes
the byte sum zero modulo 256 (the "simple" checksum). The device answers
the message's source with header 0 (ACK) and its data. The host's
address is 1; a simple poll is header 254 with no data (02 00 01 FE FF
to a coin acceptor at address 2).

The ccTalk specification itself was not read. The Generic Specification
(issue 4.7, Part 1) is public, but its download answered 404 and no copy
could be read, so every protocol figure here is from secondary sources:
Wikipedia's ccTalk article (8N1, 9600 baud, open collector with the
pull-up at the host), the README of libcctalk 0.1.0 (the 50 ms limit
between bytes, a 1000 ms answer time-out, the echo check) and Hackaday.io
project 194826 with the `cc_talk_core` crate (the simple checksum and
the poll above). The reference, `tools/protomodels/cctalk.py`, cites
each, and marks as unchecked the baud-rate tolerance, the reply delay
and the reply shapes of headers 254, 245 and 229.

Hardware it borrows: the M2 core (pins, `WAITD` deadlines, `INQ` and
`OUTQ`); the tick divider, built so the host could pick a rate, on a
half-bit tick the program sets (2367 + 48/256 clocks, exactly 9600.0
baud at 45.45 MHz); the restart of the tick grid on a `TICK_INT` write
(SEMANTICS 4, built so that a receiver can lock to a start bit), which
puts each received byte on its own start edge and each sent byte's start
edge on the grid; and data memory (`LD`/`ST`) for the frame, so a
command or a reply of up to 24 data bytes goes out back to back whatever
the host interface does. Nothing in Loom was built for ccTalk, and Loom
has no UART: every bit is a `SETP` or a `JP` on a deadline. The framing
by the length byte, the checksum, the address match, the 50 ms limit
between bytes, the reply time-out, the simple poll's ACK and the echo
check are firmware. The echo check reads each bit sent back from the
line in its middle, so a collision is seen in the byte it happens in.

The TX pins drive an NPN transistor (1 pulls the line low), the driver
ccTalk describes. Loom's pads reset to 0, so the line stays free while
Loom is reset or loaded; a non-inverting open-drain buffer would hold
the whole bus low then (the test bench's line decoder found this). The
3.3 V pads read the 5 V line through a divider or a 5 V tolerant buffer.

### cctalk_host.loom: the host

Thread 0, 160 words at 0x000-0x09F (32 of them in thread 1's quarter),
and a 29-word frame buffer at 0x0E3-0x0FF. INQ[0] takes
{destination, header}, {reply time-out in 12.5 ms units, n} and then n
data words. The program reads the whole command before the first bit
goes out. OUTQ[0] gets the reply's bytes, one a word, then a status word,
the only one with bit 15 set: bits 14:12 say good, a collision (an echo
differed; nothing more is sent and no reply awaited), no reply in time,
a reply cut by a gap over 50 ms, a bad checksum, a framing error, the
wrong address or source, or too long; bits 7:0 count the bytes reported.
The reply time-out counts from the end of the checksum's stop bit.

### cctalk_device.loom: the device

Thread 2, 157 words at 0x100-0x19C (29 of them in thread 3's quarter),
and a 29-word frame buffer at 0x1E3-0x1FF. INQ[2] takes the device's
address once. A simple poll to that address is answered with an ACK at
once and not reported. Every other good request to the address goes to
OUTQ[2] ({header, n} and the data), and the host's reply ({header, n}
and the data; n above 24 means "no reply") goes out to the request's
source with the checksum. Every frame on the line is followed to its
end by its length byte, whatever its address, so the device stays in
step with other devices' replies.

Measured on the line (model, the 9600-baud build, at 45.45 MHz, where a
bit is 4734.375 clocks): every edge either program sends lies within 4.9
clocks (0.10 % of a bit) of its byte's nominal grid; the host's command
bytes follow each other after 64 to 72 clocks (1.5 us) of idle; the
device's ACK starts 220 clocks (4.8 us) after the end of the poll's stop
bit (no source read gives a required delay). The host program reads a
device 2 % fast or slow, and the device program a host 2 % off.

Together the two programs take 375 of the 512 words, so threads 1 and 3
must not be started beside them. The test bench joins OUT0 and OUT1
into one line that both RX pins see.

Weaker than a dedicated ccTalk interface, stated plainly:

- The specification was not read (above). The ACK and the reply shapes
  of headers 254, 245 and 229 come from common usage and are unchecked.
- The simple checksum only: no CRC-16 mode, no encryption.
- Broadcast messages and the address poll (header 253, with its random
  reply delay) are ignored.
- One address per device thread, and at most 24 data bytes a message
  (a longer one is followed to its end and ignored).
- While the device thread waits for the host's reply it does not listen
  to the line. A ccTalk host sends nothing before the reply, so a
  correct exchange loses nothing.
- The host does not wait for a quiet line after a collision.
- The 50 ms limit is timed from the middle of the last stop bit, so it
  fires half a bit (52 us) before 50 ms after that bit's end.
- The RTL scenarios run a scaled build, not 9600 baud (below).

`--strict` (proved at a `.tick` of 100 clocks, far below the 2367-clock
half bit): `cctalk_host` 8 deadline pairs, worst slack 76 clocks;
`cctalk_device` 11 pairs, worst slack 24. No `.bounded`, no
`.staged_late`.

Reference: `tools/protomodels/cctalk.py` (bus, host, device, line
decoder). Tests: `tools/tests/test_fw_cctalk.py`, 22 on the model (20
scenarios and the `--strict` check of each program), 11 of them also on
the RTL. Two builds, made by changing three rate lines of each program
(`.equ HBI`, `HBF` and `UNIT`): `real` (9600 baud, a 12.5 ms unit) and
`rtl`, a scaled bit time of 300 clocks (151.5 kbaud at 45.45 MHz) with
the time-outs scaled with it, so the "50 ms" limit is 48 bits. The
deadline checker proves both. On the model the timing scenarios run the
9600-baud build and the time-out paths the scaled one. On the RTL every
scenario runs the scaled build: the RTL has not run either program at
9600 baud. On the RTL (scaled build), 11 of 11 passed, 790 k clocks in
all, no divergence from the model: the host's simple poll, its command
with data that nobody answers (the time-out), a collision and a device
2 % fast and slow; the device's simple poll, a command with data both
ways, a bad checksum and another address ignored; and the two programs
together (a poll, and a command with data both ways through both host
interfaces). On the model only, with the reason in each mark: the
equipment category (18 bytes back) and buffered credit at 9600 baud, a
bad reply (checksum, cut short, wrong source), a message cut by a gap
over 50 ms, a host 2 % fast and slow, and the device's recovery from a
glitch. PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5):
`test_cctalk_host_and_device_together_poll` (scaled build: both
programs, ten bytes on the line, the ACK reported; about 83 k clocks
with the image load).

## Atari 8-bit SIO: sio_device.loom and sio_computer.loom

Written on 2026-12-17, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035): the serial bus of the Atari
400/800 and XL/XE computers and their disk drives, printers and
interfaces. The computer sends on DATA OUT and receives on DATA IN, both
asynchronous 8N1, and pulls COMMAND low while it sends a five-byte
command frame: device ID, command, aux1, aux2 and a checksum, the 8-bit
sum with every carry added back in. The rate is about 19,200 baud:
19,040 from an NTSC POKEY (the Atari's sound and serial chip) at divisor
$28. The addressed device answers ACK ('A') or NAK ('N') once COMMAND
rises, then Complete ('C') or Error ('E'), and for a read a data frame
with its checksum; a write's data frame goes from the computer after the
ACK and is ACKed itself.

Sources: the Altirra Hardware Reference Manual (2026-01-02 edition),
chapter 9.1 (pp. 217-226) and its Figure 18, which follows the Atari OS
manual's XL addendum, section 9, and its chapter 5 for the POKEY rate.
The Atari OS manual itself was not read. The windows are COMMAND low to
the first byte 750 us to 1.6 ms, the frame's end to COMMAND's rise 650
to 950 us, the rise to the ACK 0 to 16 ms, the ACK to a write's data
1.0 to 1.8 ms, the data to its ACK 850 us to 16 ms, and at least 250 us
before Complete. Altirra contradicts itself on the ACK to a write's
data: 10 to 18 ms in its steps, 1.0 to 1.8 ms in Figure 18. The
programs take 1.0 to 1.8 ms (the FujiNet wiki agrees); that is
unchecked. A command frame with a bad checksum gets silence (p. 223).
The reference is `tools/protomodels/atari_sio.py`, with a wired DATA IN
bus model.

Hardware it borrows: the M2 core (pins, deadlines, FIFOs); the bit
engine's manual mode (`SHO`/`SHI`, SEMANTICS 6.9, built for the
synchronous serial programs) for the bits of each byte; `OEP` to release
DATA IN between commands, so devices can share it; `LD`/`ST` (6.11,
built for device emulation such as the EEPROM) for the write and read
buffers; and the tick divider's restart on a `TICK_INT` write
(SEMANTICS 4), which locks a receiver's half-bit grid to every start
edge. No hardware knows SIO or a UART: the framing, the COMMAND
handshake, the checksum, the ACK/NAK decision, every delay and every
time-out are firmware. Both programs run at the signed-off 45.45 MHz
clock on a half-bit tick T the host sets (1193 + 169/256 clocks, 26.26
us; a bit is 2387.3 clocks). The SIO bus is 5 V TTL and Loom's pads are
3.3 V, so a board needs level shifting.

### sio_device.loom: a peripheral

Thread 0. Pins: DATA OUT in on IN0, COMMAND on IN1, DATA IN on BIDIR0
(push-pull from the ACK to the end of the command, released otherwise;
the bus pull-up holds it high). 182 words of code at 0x000-0x0B5, the
command frame at 0x0D8-0x0DB and a 32-word write buffer at 0x0E0-0x0FF,
all past thread 0's quarter, so thread 1 must not be started. The host
gives the device ID ($31 for D1:) and a sector length L of 1 to 32
bytes. Status ($53) is a read of 4 bytes, Read ($52) a read of L, Write
($57) and Put ($50) writes of L; anything else is NAKed. A frame for
another ID, with a bad checksum or with a broken byte is ignored, never
NAKed: a NAK there would collide with the addressed device. After an
accepted frame the program pushes a record, (answer << 8) | command and
(aux2 << 8) | aux1. For a read the host then pushes 'C' or 'E' and the
data, and the program sends them with the checksum, Complete 10 T (263
us) or more after the ACK and the data back to back after it. For a
write it reads the frame into the buffer, ACKs it 35 T (919 us) after
its end or NAKs a bad one, pushes the bytes and ('A' << 8) | 'C', and
sends Complete.

### sio_computer.loom: the computer's side

Thread 2. Pins: DATA OUT on OUT2, COMMAND on OUT3 (both push-pull, idle
high), DATA IN on IN2. 173 words of code at 0x100-0x1AC, the completion
time-out at 0x1DF and a 32-word read buffer at 0x1E0-0x1FF, all past
thread 2's quarter, so thread 3 must not be started. The host gives four
words per command (device ID and command, the aux bytes, the data length
with a write bit, a completion time-out in 6.7 ms windows) and, for a
write, the data. The program drops COMMAND, sends the frame 38 T (998
us) later, raises COMMAND 30 T (788 us) after its end, waits 20 ms for
the ACK, sends a write's data 45 T (1.18 ms) after the ACK or receives a
read's after C or E, checks the checksum, and pushes the data and a
status word (ACKed, NAKed, time-out, bad data frame, data frame NAKed,
and the last answer byte). What the POKEY and the OS's SIO routine do
together on the real machine, it does on one thread.

Measured (model, at 45.45 MHz and 19,040 baud; the RTL scenarios assert
the same windows): every edge of a byte, and of bytes sent back to back,
within 3.4 clocks of its bit grid (the tests allow 5); the bit time
within 0.1 % of 19,040 baud. Device: the ACK 41.0 us after COMMAND's
rise (window 0 to 16 ms), Complete 262.6 us after the ACK's end (at
least 250 us), the data frame back to back after Complete, a write's
data ACK 919.7 us after the frame's end (850 us to 16 ms). Computer:
COMMAND low to the first byte 991.7 us (750 us to 1.6 ms), the frame's
end to COMMAND's rise 787.8 us (650 to 950 us), the ACK's end to the
write data 1182.3 us (1.0 to 1.8 ms). The device reads a computer 2 %
slow or fast, and the computer a device 2 % off.

Weaker than the real thing, stated plainly:

- The device has no command logic of its own: the host supplies every
  status and sector byte and must answer a read within the computer's
  operation time-out.
- A host that keeps OUTQ full stalls the device into a write's data
  frame (it pushes the record after the ACK).
- The device does not check that COMMAND stays low through the frame,
  only that it rose after it.
- The computer makes no retries (the OS makes up to 28 attempts; here
  the host sees the status and decides), has one byte format, and does
  not switch to a high-speed rate after the command frame as US
  Doubler-style drives do.
- Each program needs more than a quarter of the 512-word memory, so the
  pair, on threads 0 and 2, spreads over all four quarters.
- The checksum add is written out three times in each program instead
  of as a subroutine. The deadline checker treats every `RET` as
  returning after every `CALL`, so a receive call and a checksum call in
  turn would have made a loop with no deadline on it. The checker was
  not changed.
- The ACK-to-write-data window rests on Figure 18 against Altirra's own
  steps (above).

`--strict` (proved at a `.tick` of 100 clocks): `sio_device` 33
deadline pairs, worst slack 12 clocks; `sio_computer` 18 pairs, worst
slack 40. Each has one `.bounded` `POP`, guarded by a `WAITB` that
completed by condition. No `.staged_late`.

Reference: `tools/protomodels/atari_sio.py`. Tests:
`tools/tests/test_fw_atari_sio.py`, every scenario at 45.45 MHz and
19,040 baud: 16 on the model (14 scenarios, the checksum and frame check
and the `--strict` check), 2 of them also on the RTL, 847 k clocks in
all, both passed, no divergence from the model:
`test_device_answers_status` (the device answering Status to a model
computer, every bit and window measured; 404 k clocks) and
`test_computer_to_device_on_two_threads` (the two programs on two
threads through the board wires, the computer's own windows measured;
443 k). On the model only, with the reason in each mark: a sector read
and a sector write on each side, a bad write frame NAKed, other IDs,
bad checksums and a short frame ignored, an unknown command NAKed, each
side with the other 2 % off, a bad read frame, a NAK, an Error answer,
and the computer's time-out (20 ms). PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5):
`test_device_answers_status` (seven bytes, every edge against its bit
grid, and the ACK and Complete windows; about 400 k clocks).

## Amiga keyboard link: amiga_kbd.loom and amiga_host.loom

Written on 2026-12-17, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035): no design document names the
Amiga keyboard. The link is two open-collector lines with pull-ups. The
keyboard owns KCLK and sends one byte at a time on KDAT: the key code in
bits 6:0 and the up flag in bit 7, rotated left by one so the flag goes
last, most significant bit first, active low. Each bit is three phases
of about 20 us (KDAT set, KCLK low, KCLK high). After the eighth bit the
computer pulls KDAT low as a handshake (at least 85 us from software).
With no handshake in 143 ms the keyboard is out of sync: it clocks out a
1 every 143 ms until the handshake comes, then sends 0xF9 (lost sync)
and the byte again. At power-up it syncs the same way and sends 0xFD and
0xFE.

The source is the Amiga Hardware Reference Manual, 3rd edition,
appendix H "Keyboard Interface", read from an online mirror. No
keyboard converter or FPGA core was used as a second source.
`tools/protomodels/amiga_kbd.py` cites the manual figure by figure and
marks the one band that is its own reading (15 to 25 us for each
"about 20 us").

Hardware it borrows: the M2 core (pins, deadlines on a tick, `INQ` and
`OUTQ`, `WAITP` and `WAITE` with a time-out), the open-drain pin mode
(`OD_MASK`, built for I2C) on both lines, `OUT` with a one-pin group
(built for parallel buses) to put a bit on KDAT, and `REV` (put in for
bit order) to turn the byte into wire order in one instruction. In an
Amiga the computer side is the CIA-A serial port and an interrupt
routine, and the keyboard side a 6500/1 microcontroller. No hardware in
Loom knows this link: on the keyboard the rotation and inversion, the
three-phase clocking, the handshake watch (a level poll every slot
through 55 deadline-bounded `WAITP`s of 130 ticks, 143.0 ms in all), the
resync, the 0xF9 retransmit and the power-up sync and pair; on the
computer the sampling on the KCLK rise, the decode (rotate right) and
the handshake pulse. All of it is firmware.

### amiga_kbd.loom: the keyboard

Thread 1. Pins: KCLK on BIDIR0, KDAT on BIDIR1, both open drain
(`OD_MASK` bits 0 and 1, set by a read-modify-write so another thread's
bits survive); the board has the pull-ups. 73 words at 0x080-0x0C8.
Tick Q = 909 clocks, set by the program: 20.0 us at 45.45 MHz (18.2 us
at 50 MHz, still "about 20"). A bit: KDAT at t = 0, KCLK low at Q, high
at 2Q, next bit at 3Q (60 us, 16.7 kbit/s). KDAT is released 20 us
after the eighth rise, then watched for the handshake; after the pull
the keyboard waits for KDAT to go high before the next byte. Host words:
`INQ[1]`, one byte per word (bit 7 the up flag); nothing to `OUTQ`.

### amiga_host.loom: the computer

Thread 0. Pins: KCLK on BIDIR2 (input), KDAT on BIDIR3 (open drain,
`OD_MASK` bit 3 by read-modify-write). 27 words at 0x000-0x01A. Eight
`WAITE KCLK, RISE`, each followed by a read of KDAT (a low is a 1);
then KDAT pulled for 6 ticks (100 to 120 us at 45.45 MHz: a deadline
counts whole ticks), released, and the byte rotated right and pushed to
`OUTQ[0]` (bit 7 the up flag, bits 6:0 the code; 0xF9, 0xFD and 0xFE
come out as themselves). No time-out, as in the Amiga: a lost bit is
put right by the keyboard's resync, and the host side drops the garbage
byte that comes just before an 0xF9.

**Together.** Two Loom threads never share a pin, so the keyboard is on
BIDIR0/1 and the computer on BIDIR2/3 and the board wires them (the
test's `Board` model: a pad the chip pulls low pulls its partner one
clock later). 100 words in all, in quarters 0 and 1.

Measured against the manual (45.45 MHz, the signed-off clock, model and
RTL): KCLK low 19.98 to 20.07 us, KDAT set-up before the fall 19.89 to
20.07 us, the KCLK rise to the next KDAT change 20.07 to 20.15 us
("about 20 us"); fall to fall 59.93 to 60.02 us ("about 60 us"); the
computer's handshake 100 to 120 us (at least 85), starting under 1 us
after the eighth rise; the keyboard's time-out 143.0 ms after the last
clock (143 ms; model only). The keyboard sees a 1 us handshake that
starts 25 us after the rise (model).

Weaker than a real keyboard and computer, stated plainly:

- The keyboard holds KDAT for 20 us after the eighth rise before it
  watches, so a handshake that starts and ends in those 20 us is missed.
  The manual asks a keyboard to see 1 us; software must give 85 us,
  which always reaches past the release.
- No scan matrix (keys held at power-up are not sent between 0xFD and
  0xFE; `INQ` bytes follow the 0xFE), no reset warning (0x78) or hard
  reset (KCLK held 500 ms), no self-test code (0xFC), no buffer-overflow
  code (0xFA): `INQ`'s four words are the buffer.
- A computer that never releases KDAT holds the keyboard.
- The computer program has no time-out (nor has the Amiga). It reads
  KDAT on its slot after the rise, through the synchroniser, not on the
  edge itself; the keyboard holds KDAT 20 us after the rise, so this is
  far inside the window. A full `OUTQ` stops it after the handshake:
  bits that arrive meanwhile are lost and the keyboard's resync puts the
  link right.
- A power-up sync against a computer that has no bits counted takes
  eight 1s, 143 ms apart (about 1 s, as the manual says); the tests
  start the computer seven bits in.

`--strict`: `amiga_kbd` 4 deadline pairs, worst slack 893 clocks;
`amiga_host` has no deadline pairs (it follows KCLK). No `.bounded`, no
`.staged_late`.

Reference: `tools/protomodels/amiga_kbd.py` (the encoding, a computer
model and a keyboard model, each checking every edge against the
manual's figures). Tests: `tools/tests/test_fw_amiga_kbd.py`,
L3-AMIGA-KBD, every scenario at 45.45 MHz: 10 on the model (9 scenarios
and the `--strict` and fit check of both programs), 3 of them also on
the RTL, 380 k clocks in all, all passed, no divergence from the model:
the keyboard's power-up and "B" down and up (123 k clocks), the computer
receiving three bytes from a model keyboard (86 k), and the two programs
on two threads through the board wires (168 k). On the model only, with
the reason in each mark: every bit position both ways, a 1 us and a
500 us handshake, the 143 ms time-out with the resync and 0xF9 (6.5 M
clocks), and the computer through a resync (the keyboard model's
time-out shortened to 2 ms). PHY-GL-SDF candidate (passed on the gate-level
netlist on 2026-12-18, docs/VERIFICATION.md L5): `test_amiga_host_key_down_and_up` (one thread, three bytes, a
KCLK-rise sample and an open-drain handshake on every byte; about 89 k
clocks).

## M-Bus: mbus_master.loom and mbus_meter.loom

Written on 2026-12-17, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). M-Bus (Meter-Bus, EN 13757-2
for the physical and link layer, EN 13757-3 for the application layer)
connects a master to heat, water, gas and electricity meters on a
two-wire bus: the master signals by switching the bus voltage, a meter by
switching its current. On the logic side, after the level converter, it
is asynchronous serial with separate TX and RX lines, 300 to 9600 baud
(2400 is the usual default), 8 data bits, even parity, 1 stop bit. The
link layer has three telegrams: the single character 0xE5 (an
acknowledgement), the short frame 0x10 C A CS 0x16 and the long frame
0x68 L L 0x68 C A CI data CS 0x16, where CS is the byte sum of C to the
data modulo 256 and L counts C, A, CI and the data. SND_NKE (C = 0x40)
resets a meter, which acknowledges it with 0xE5; REQ_UD2 (C = 0x5B, or
0x7B with the frame count bit set) asks for its data, which it sends as
RSP_UD (C = 0x08, CI = 0x72 for variable data). A slave answers no
sooner than 11 bit times and no later than 330 bit times + 50 ms after
the request; the master takes no answer within 330 bit times + 50 ms as
a fault; a slave sends nothing at all to a telegram with a fault.

EN 13757-2 itself (a paid standard) was not read. Every protocol figure
is from the open m-bus.com documentation, chapter 5 "Data Link Layer"
(rev. 4.8, which says it follows the late-1990s specification), and the
constants in libmbus's `mbus/mbus-protocol.h` (the frame characters, the
C fields, the addresses, CI 0x72 and the variable data header). The
reference, `tools/protomodels/mbus.py`, cites each by section or line,
and marks as unchecked the libmbus line numbers, the bit-rate tolerance,
the pause inside a telegram a receiver should take as its end (the
documentation says only that there must be none) and the record's EN
13757-3 coding.

Hardware it borrows: the M2 core (pins, `WAITD` deadlines, `INQ` and
`OUTQ`); the tick divider, built so the host could pick a rate, on a
half-bit tick the program sets (9468 + 192/256 clocks, exactly 2400.0
baud at 45.45 MHz); the restart of the tick grid on a `TICK_INT` write
(SEMANTICS 4), which puts each received character on its own start edge
and each sent character's start edge on the grid; `PAR` (built for
parity bits) for the even parity, sent and checked, one instruction
each way; and data memory (`LD`/`ST`) for the meter's record and the
master's answer, so a 27-byte RSP_UD goes out and comes in back to back
whatever the host interface does. Nothing in Loom was built for M-Bus,
and Loom has no UART: every bit is a `SETP` or a `JP` on a deadline.
The 8E1 character, the frame checks (start, stop, doubled L, check sum),
the address match, the C field decode, the answer delay, the time-out
and the status are firmware. The bus's voltage and current signalling is
not: each program drives a level converter (a TSS721A-class transceiver
at the meter, a master power stage at the master), as any M-Bus
microcontroller does.

### mbus_master.loom: the master

Thread 0. Pins: TX on OUT0 (to the TX input of the master's level
converter; 1 = mark), RX on IN0 (from its RX output). 162 words at
0x000-0x0A1, 34 of them in thread 1's quarter, and a 33-word answer
buffer at 0x0DF-0x0FF. The host pushes one word per exchange, {C, A}: 0x4005 sends
SND_NKE to address 5, 0x5B05 or 0x7B05 REQ_UD2 (the host keeps the frame
count bit). The program sends 0x10 C A CS 0x16 and waits for the
answer's start bit for 4 x 225 half bits, 450 bit times, which is 330
bit times + 50 ms at 2400 baud, timed from the end of the request's last
stop bit. It reads 0xE5, or a long frame: both L fields equal and at
least 3, the second 0x68, L bytes, the check sum and 0x16, with A the
address asked. Every byte received goes to the host, then a status
`0x8000 | code << 12 | n`: 0 good, 1 no answer, 2 a character fault
(parity, framing or a glitch), 3 a frame fault, 4 a wrong check sum, 5 a
pause of more than 11 bit times inside the answer, 6 more than 32
bytes, 7 another address. After a fault of code 2 or 3 it waits for the
line to be at mark for 11.5 bit times, and after every exchange it
waits 33 bit times (the link layer's idle time after a failure) before
the next request.

### mbus_meter.loom: the meter

Thread 2. Pins: TX on OUT1 (to the TX input of a slave transceiver
such as the TSS721A), RX on IN1 (from its RX output). 146 words at
0x100-0x191, 18 of them in thread 3's quarter, and n and the record (25
words) at 0x1E7-0x1FF. With `mbus_master` that is 366 of the 512 words,
so threads 1 and 3 must not be started. The host pushes the primary
address, then n (at most 24) and
the n bytes of user data: the record every RSP_UD carries. The tests use
18 bytes, the variable data structure's 12-byte fixed header
(identification number 12345678 in BCD, a manufacturer code, version,
medium water, access number, status, signature) and one record, DIF
0x04 VIF 0x13 (volume in litres, a 32-bit integer) and its value. The
meter reads every short frame, checks parity, framing, the stop
character and the check sum, and acts only on its own address or the
test address 254: SND_NKE gets 0xE5, REQ_UD2 (either frame count bit)
gets 0x68 0x15 0x15 0x68 0x08 A 0x72, the record, CS, 0x16, with A its
own address. Its answer's start bit comes 12 bit times and a few clocks
after the end of the request's last stop bit, inside the 11 to 330 bit
times + 50 ms window. Any other first character (another slave's 0xE5,
a long frame) and any fault make it wait until the line has been at
mark for 11.5 bit times, so it never reads a frame from the middle of
another one; a telegram has no pauses, so that skips it whole.

### Weaknesses

- The meter does not track the frame count bit: every REQ_UD2 gets the
  host's record. A repeated request after a lost answer gets the same
  data, as the link layer wants, but so does a new request. The record
  is set once at start; changing the value means restarting the thread.
- The meter does not answer SND_UD (a long frame to it is let pass, not
  acknowledged), REQ_UD1, secondary addressing (253) or a baud rate
  change; the master sends only short frames and does no retries (the
  link layer repeats a telegram up to twice: that is the host's).
- The master does not check that the answer came at least 11 bit times
  after the request, nor the answer's C and CI fields (the host has the
  bytes).
- A pause of up to 11 bit times inside a telegram is taken; the link
  layer allows none, and no source gives a figure for what a receiver
  must reject.
- One rate per build. The rate is three `.equ` lines; a different baud
  rate is a rebuild (the 330 bit times + 50 ms time-out is 450 bit times
  only at 2400 baud: at 300 baud it would be 345 bit times).
- The RTL scenarios run a scaled build, not 2400 baud (below).

`--strict` (proved at a `.tick` of 100 clocks, far below the 9468-clock
half bit): `mbus_master` 7 deadline pairs, worst slack 97 clocks;
`mbus_meter` 12 pairs, worst slack 36. No `.bounded`, no `.staged_late`.

Timings measured on the pins (model, 2400 baud at 45.45 MHz, 18,937.5
clocks a bit): every edge of every character either program sends lies
within 10 clocks of its start edge's nominal grid (two slots of the
4-clock grid, the divider's fractional step, and the half clock of a
18,937.5-clock bit on whole clocks); the characters of a frame follow
back to back; the meter's 0xE5 starts 12.004 bit times (227,324 clocks,
5.0 ms) after the end of SND_NKE's last stop bit (window: 11 to 450 bit
times at 2400 baud); the master's no-answer status reaches `OUTQ`
between 450.0 and 450.05 bit times (187.5 ms; the 330 bit times + 50 ms
are 8,521,875 clocks) after the end of its request's last stop bit.

Reference: `tools/protomodels/mbus.py` (the two lines, master, meter,
character decoder). Tests: `tools/tests/test_fw_mbus.py`, 21 on the
model (19 scenarios and the `--strict` check of each program), all
passing, 3 of them also on the RTL. The 2400-baud scenarios are slow
on the model (the time-out alone is 8.5 M clocks, about 4 to 13
minutes).
Two builds, made by changing each program's rate lines (`.equ HBI`,
`HBF`, and the master's `UNIT`): `real` (2400 baud) and `rtl`, a scaled
bit time of 300 clocks (151.5 kbaud at 45.45 MHz) with a time-out unit
of 45 half bits, so the master's time-out is 90 bit times instead of
450; every other time in the programs is in bits and the same in both.
The deadline checker proves both. On the RTL every scenario runs the
scaled build: the RTL has not run either program at 2400 baud.
On the RTL (scaled build), 3 of 3 passed, 352 k clocks in all (the
harness drives a 20 ns clock; every check counts clocks), no divergence
from the model: the meter's SND_NKE and 0xE5, the master's time-out,
and the two programs together (SND_NKE, then REQ_UD2 and the 27-byte
RSP_UD). A first full RTL run of all eight shared scenarios passed 8 of
8 (815 k clocks); five were then marked model only to keep the RTL set
to three: the master's SND_NKE and a meter 2 % fast and slow, the
meter's REQ_UD2, and its ignores (bad check sum, bad parity, another
address, broadcast). PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5):
`test_mbus_meter_acks_snd_nke` (scaled build: the meter program alone,
SND_NKE in, 0xE5 out, parity, grid and the answer window checked; about
63 k clocks with the image load).

## PROFIBUS DP: profibus_master.loom and profibus_slave.loom

Written on 2026-12-17, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). PROFIBUS DP (IEC 61158 and
IEC 61784, communication profile family 3; EN 50170) is the fieldbus
between a PLC and its remote I/O, drives and valves: RS-485 at 9.6 kbit/s
to 12 Mbit/s, with asynchronous 11-bit characters on the logic side (a
start bit, 8 data bits LSB first, an even parity bit, a stop bit). Its
data link layer, the FDL, has five telegrams: SD1 (0x10 DA SA FC FCS
0x16, no data), SD2 (0x68 LE LEr 0x68 DA SA FC data FCS 0x16, the length
sent twice), SD3 (8 data bytes), SD4 (the token, 0xDC DA SA) and the short
acknowledgement SC (0xE5). FCS is the byte sum of DA to the data modulo
256. The characters of a telegram follow with no idle bit between them;
before a request the line must have been idle for the sync time TSYN, 33
bit times; a station answers no sooner than its station delay min TSDR
(11 bit times at least) after the request, and the master waits for the
answer's first character for its slot time. The frame control byte FC
says request or response, the function (0x49 FDL Status, 0x4C or 0x4D
SRD low or high, the send-and-request that DP's Data_Exchange uses) and
carries the frame count bit and its valid bit; an address byte with bit 7
set announces a SAP (service access point) in the data, which is how
DP's parameter, configuration and diagnosis services are reached.

IEC 61158 and EN 50170 (paid standards) were not read. The telegram
formats, delimiters, FC codes, address extension bit and the receiver's
checks are from the open pyprofibus implementation (Michael Buesch,
`pyprofibus/fdl.py` lines 146-206, 293-327, 343-415 and 469-485, and
`pyprofibus/dp.py` lines 75-86 and 230-246, master 7b6fa3c, read
2026-12-17); the character format, the no-pause rule and the 33-bit SYN
pause from Wikipedia's "Profibus" (data link layer section); the
11-bit-time floor of min TSDR from the CODESYS PROFIBUS master help
(Schneider Electric) and Beckhoff's "Bus Parameters (DP)" page. Not
found in any source read, and marked unchecked in the model and here:
the bit-rate tolerance (no source read gives a figure; the tests
run a peer at +-0.3 % and +-2 %), the default slot time (the master
uses 200 bit times), max TSDR, and how long a pause inside a telegram a
receiver must reject (the programs take up to 1.5 bit times). The
reference, `tools/protomodels/profibus.py`, cites each figure by file
and line or section.

Hardware it borrows: the M2 core (pins, `WAITD` deadlines, `INQ` and
`OUTQ`); the tick divider, built so the host could pick a rate, on a
quarter-bit tick the program sets (22 + 186/256 clocks, 500 kbit/s at
45.45 MHz); the restart of the tick grid on a `TICK_INT` write
(SEMANTICS 4), which puts each received character on its own start
edge; staged pin writes (`SETP ... D`, built for clock-exact edges,
SEMANTICS 6.10), which put every bit of a telegram on one grid, so the
characters go back to back with each edge on its tick (measured within
a clock); `PAR` (built for parity bits) for the even parity, sent and
checked, one instruction each way; `WAITB` with a time-out (built to
wait on the FIFOs) to test INQ and OUTQ without waiting; and data memory
(`LD`/`ST`) for the telegram received, the request to send, the answer
and the slave's answer templates. Nothing in Loom was built for
PROFIBUS, and Loom has no UART: every bit is a pin write or a `JP` on a
deadline. The 11-bit character, the sync time, the delimiters and the
repeated length, the FCS, the address and FC decode, the station delay,
the slot time, the driver enable and the status are firmware. The
RS-485 line is not: each program drives a transceiver (TX, DE, RX), as
any PROFIBUS microcontroller or ASIC does.

What the two programs share with `mbus_master` and `mbus_meter` (M-Bus,
also 8E1 characters with a byte-sum check): the character format, the
resynchronisation on every start edge, `PAR`, the byte sum, the time-out
in units and the answer buffer and status word of the master. What they
add: the sync time before every request (M-Bus has none), SD2's length
and delimiter sent twice, SD1 answers, the address extension bit that
announces SAPs, the token frame recognised and let pass, staged
back-to-back characters (M-Bus sends each character on a restarted grid
and leaves a few slots between them, harmless at 2400 baud, not at 500
kbit/s), an RS-485 driver enable, and a quarter-bit tick with the stop
bit sampled a quarter in (below).

The quarter-bit tick is a finding. The first version used a half-bit
tick and sampled the stop bit in its middle, as the M-Bus programs do.
At 500 kbit/s that leaves half a bit, 45 clocks, from the stop bit's
sample to the next start edge, for the return, the caller's checks, the
next call and its `WAITP`: about 10 slots, so the `WAITP` often issued
after the edge, the restart of the grid came late, and the lateness
grew from character to character. With a master 0.3 % fast the slave
lost the second telegram. Sampling the stop bit a quarter in leaves
three quarters of a bit (68 clocks); both programs now pass with a peer
0.3 % and 2 % fast or slow.

### profibus_master.loom: the master

Thread 0, the master of a single-master DP bus (it never passes a
token). The host pushes this master's station address once, then per
request {FC, DA}, n (at most 8) and n data bytes, one per word. The
program builds the telegram in data memory (SD1 for n = 0, else SD2 with
LE = n + 3), waits until the line has been at idle level for 36 bit
times (the idle level can begin up to 3 bits before the last stop bit
ends, so this is at least 34 bit times after it: TSYN, 33, with a bit to
spare), raises DE, and sends the request one bit later, back to back.
DE falls at the end of the last stop bit. It then waits 4 x 200 quarter
bits, a 200-bit slot time, for the answer's start bit, and reads SC, an
SD1 answer or an SD2 answer (LE equal to LEr and at least 3, the
repeated SD2, the FCS and ED, DA this master and SA the station asked).
Every byte goes to the host, then a status `0x8000 | code << 12 | n`: 0
good, 1 no answer, 2 a character fault (parity, framing or a glitch), 3
a frame fault, 4 a wrong FCS, 5 a pause of more than 1.5 bit times
inside the answer, 6 an SD2 answer with more than 7 data bytes (reported
after SD2 and LE), 7 the wrong DA or SA. The rest of a faulty answer is
let pass by the next request's sync time.

### profibus_slave.loom: the slave

Thread 2. The host pushes the station address once, then, at any time,
one word per Data_Exchange answer holding its two input bytes. The
slave takes a telegram only after the line has been at idle level for
33 bit times (counted from the rise, so 30 to 33 bit times after the
last stop bit: lenient by up to 3 bits towards the master), reads SD1
and SD2 with every check (parity, framing, LE = LEr, the repeated SD2,
FCS, ED, at most 4 output bytes) and acts only on its own address with
no SAP: FDL Status (FC 0x49 in SD1) gets SD1 with FC 0x00 (a slave, OK);
Data_Exchange (SRD low or high, either frame count bit, in SD1 or SD2)
gets SD2 with FC 0x08 (DL) and the two input bytes from INQ, or SC when
INQ is empty. Its output bytes, packed two to a word, and a status
`0x8000 | d << 8 | n` (d = 1 if the answer carried data) go to OUTQ, each
word only if OUTQ has room: the slave never waits on the host. The
answer's start bit comes 11.5 bit times after the end of the request's
last stop bit (measured 11.62 to 11.64 with the receive latency), above
min TSDR's floor of 11; DE rises a bit before it. Every other telegram
(SD3, the token SD4, SC, another station's answer, an unsynchronised or
faulty one) is let pass until the next sync time. The master and the
slave together use 502 of the 512 words, so threads 1 and 3 must not be
started.

### Weaknesses

- No DP services. The slave answers FDL Status and Data_Exchange only;
  Set_Prm (SAP 61), Chk_Cfg (62), Slave_Diag (60), Get_Cfg (59),
  Global_Control (58) and the rest are ignored, not answered, and the
  DP state machine (Wait_Prm, Wait_Cfg, Data_Exch) and its watchdog are
  not there. A real DP master parameterises and configures a slave
  through those SAPs before it starts Data_Exchange, so a real master
  would never bring this slave into data exchange: the programs show the
  FDL, the layer DP sits on, not a conformant DP slave. A dedicated DP
  ASIC (SPC3, VPC3+) does all of that in hardware.
- The slave does not track the frame count bit (a repeated request gets a
  new answer, not the last one again), answers at a fixed 11.5 bit times
  whatever min TSDR the master set, has two input bytes and at most four
  output bytes, and is lenient by up to 3 bits on the sync time (it
  takes a request 30 bit times after the last stop bit when that
  character ends in two or three 1 bits).
- The master is the master of a single-master bus: no token, no SD3 or
  SD4 sent, no retries (that is the host's), no check of min TSDR or of
  the answer's FC.
- 500 kbit/s is the highest standard rate met. 1.5 Mbit/s is refused by
  the deadline checker (four pairs in the slave, three in the master:
  the step from one character to the next while sending, 72 clocks
  against a bit's 30, and the work between the parity and stop bit
  samples, 60 clocks against 23), and 3 to 12 Mbit/s are further out.
  The rates below 500 kbit/s are `.equ` changes that were not run. A
  slave-only build answering from one fixed template was not tried at
  1.5 Mbit/s.
- A pause of up to 1.5 bit times inside a telegram is taken; the FDL
  allows none, and no source read gives a figure for what a receiver
  must reject. The bit-rate tolerance, the slot time default and max
  TSDR are unchecked (above).
- The memory is nearly full: the master's code ends 2 words before its
  request buffer and the slave's 8 words before its telegram buffer, so
  neither program has room to grow without moving a buffer.

`--strict` (proved at the 22-clock quarter-bit `.tick` of 500 kbit/s):
`profibus_master` 13 deadline pairs, worst slack 6 clocks, no
`.bounded`; `profibus_slave` 14 pairs, worst slack 6 clocks, 3
`.bounded` (the INQ pop and two OUTQ pushes, each right after a `WAITB
..., T` that completed by its condition while TD was reached). No
`.staged_late`: every pair through a staged edge has at least 5 clocks of
slack, so every staged edge is exact. `PAR` is used, once a character
each way.

Timings measured on the pins (model, 500 kbit/s at 45.45 MHz, 90.9
clocks a bit; the same scenarios on the RTL check the same bounds):
every edge of every character either program sends lies within 0.91 of
a clock of its start edge's nominal grid, and each character starts 11
bits (plus 0.03 of a clock) after the last: back to back, no idle bit
(the FDL's rule). The slave's answers start 11.62 and 11.64 bit times
after the end of the request's last stop bit (min TSDR: 11 at least).
DE rises 81 to 83 clocks (0.9 bit) before a telegram's first start bit
and falls 5 to 7 clocks after its last stop bit ends. The master's
request starts 34.9 bit times after another station's token frame
(TSYN: 33) and 47.9 bit times after an idle start; its no-answer status
is pushed 201.2 bit times after the end of its request (its slot time
of 200, the program's own choice: no source read gives a default).
The slave takes a request 31 bit times after a frame ending in 0x7F and
not at 30 (it counts 33 from the line's rise, here at the parity bit).

Reference: `tools/protomodels/profibus.py` (the RS-485 line with each
node's DE, a master and a DP slave node, the character decoder, the
telegram builders and parser). Tests: `tools/tests/test_fw_profibus.py`,
28 on the model (24 scenarios, the `--strict` check of each program and
the 1.5 Mbit/s refusal of each), all passing, 3 of them also on the RTL.
Every scenario runs at the real 500 kbit/s on both backends: no scaled
build. On the RTL, 3 of 3 passed, 232 k clocks in all (the harness
drives a 20 ns clock; every check counts clocks), no divergence from the
model: the slave's FDL Status, the master's time-out, and the two
programs together (FDL Status, then Data_Exchange with SD2 both ways).
PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5):
`test_profibus_slave_answers_fdl_status` (the slave program alone, an
SD1 request in, the SD1 answer out, parity, every edge on its grid, back
to back, the station delay and DE checked; about 54 k clocks with the
image load).

## LocoNet: loconet_node.loom

### loconet_node.loom: a LocoNet node with CSMA/CD

Written on 2026-12-17, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). LocoNet is Digitrax's
peer-to-peer bus for model railway throttles, command stations and
detectors: one open-collector wire pulled high, 60 us bits (16.66 kbaud
+-1.5 %), 8N1 LSB first. A message is an opcode byte (bit 7 set), data
bytes (bit 7 clear) and a check byte, the ones' complement of the XOR of
the others, so that the XOR of a good message is 0xFF; opcode bits 6:5
set the length (2, 4 or 6 bytes, or a count byte next). Access is
CSMA/CD (carrier sense, multiple access, collision detection): a node
waits for the line to have been idle for CARRIER (20) + MASTER (6) + its
PRIORITY delay (up to 20) bit times, reads every bit back as it sends,
and on a difference holds the line low for a 15-bit BREAK, which every
receiver takes as the end of a bad message, then tries again with a
priority delay one bit time shorter, at least 25 times.

What it uses: pins, deadlines and the FIFOs of the M2 core; `LD`/`ST`
of slice B (built for the I2C EEPROM's array and USB's descriptors) to
hold the message for a retry; the tick restart of SEMANTICS 4 (a
`TICK_INT` write clears the accumulator) to lock the bit grid to every
start bit; and four registers of the bit engine (built for USB, CAN and
Manchester), SR, CNT, CRC_POLY and CRC_INIT, as plain storage for the
bad-message count, the attempt count and the priority delays, because
the eight general registers are all taken. The engine itself never
shifts a bit. What the firmware does that no hardware does: the UART
framing both ways, carrier detect and the access wait, the bit-by-bit
read-back, the break, the back-off and the retry limit, the length rule
and the XOR check, and the message framing on receive.

One thread is one node: TX = OUT0 (into the open-collector driver, 1 =
released), RX = IN0 (the line). The tick is half a bit (`TICK_INT`
1363, `TICK_FRAC` 128 at 45.45 MHz: 1363.5 clocks, a bit of exactly
2,727). The host sends one byte to an INQ word: the opcode, then the
data bytes, and the node appends the check byte; a word with bit 15 set
sets the priority delay for the messages that follow. Every message on
the line, its own included, comes back as byte words and a status word:
OWN, COLL, CKERR, CUT (cut short by an opcode, a count under 3, a
break, or a stray data byte), OVERRUN, GAVEUP, and the running count of
bad messages in bits 14:8.

A collision is found at the middle of the bit that differs: the node
pulls TX low at once and holds it for 15 bit times (30 to 31 ticks),
reports the fragment it read with COLL, lowers the priority delay by one
bit time (not below 0), and waits its access time again from the end of
the break or of any later activity; the 25th collision gives the
message up. A node whose own message is hit by another node's break
reads a 1 forced to 0, so it sees a collision itself and sends its own
break: that follows from the read-back and needs no extra rule.

Sources: "LocoNet Personal Use Edition 1.0" (Digitrax), pages 3, 4, 6,
8 and 10, and the MRRwA LocoNet library (`LocoNet.h` lines 102-107,
`utility/ln_sw_uart.h` lines 150-151; `ln_sw_uart.cpp` and `LocoNet.cpp`
by approximate line, counted by hand and marked unchecked), cited in
`tools/protomodels/loconet.py`. Readings taken where the text leaves a
point open, each the safer one on the wire and each unchecked: the
count byte is the whole length, opcode and check byte included (as the
14-byte slot messages use it; MRRwA's length function was not read);
the idle is measured from the end of the last stop bit or the last low
level, whichever is later, so the node never waits less than page 4
asks; an attempt is a start that collided, and waiting for a busy line
is not an attempt and has no time limit. Page 3 gives 60.0 us +-1.5 %
(and 16.457 kbaud for a PC UART); the tests use 60.0 us as nominal and
+-1.5 % for the peer.

### Weaknesses

- The program is 253 words, nearly two quarters: it runs on thread 0
  (or 2) and the next thread must not run. A small throttle program
  beside it did not fit and was not written.
- No collision between two Loom nodes was tested: every collision in
  the tests is forced by the bench's jammer. Two nodes on threads 0 and
  2 with equal priorities would collide on every retry, since nothing
  in them is random.
- The general registers ran out: four bit-engine registers serve as
  storage. It works and costs nothing, but it means the bit engine is
  not free for a second protocol on the same thread.
- A status word that finds OUTQ full is lost (a byte word sets OVERRUN
  in its message's status instead). The host must pop within a byte
  time, 600 us; waiting for room would break the bit timing of a
  message being sent.
- A start bit is seen within a few slots of its edge from the idle
  loop, later while the loop is reading INQ or deciding to send; every
  sample of that byte sits that much after the middle of its bit.
  Negligible at 2,727 clocks a bit.
- The node starts within a tick and a few slots of its access time,
  never before; the idle count is in half-bit ticks.
- Sending is limited to 16-byte messages (the longest common ones, the
  14-byte slot reads and writes and the 16-byte peer transfer, fit); a
  longer count is refused. Receiving has no limit: bytes are passed on
  as they arrive, and the status word decides.
- PIN_OUT resets to 0, which holds the line low: the host sets the TX
  pin high before the driver is enabled or the thread runs.
- The priority delay is lowered only after a collision (as the MRRwA
  library does), not when another device takes the line first (as the
  specification's page 4 also allows): the node waits longer, never
  shorter.
- The yield path (the line falls in the slot before the node's own
  start bit) is not exercised by a test.
- The RTL scenarios run a scaled build (below), not 60 us bits.

`--strict` (proved at a `.tick` of 320 clocks, the half bit of the
scaled build): 19 deadline pairs, none unbounded or infeasible, worst
slack 8 clocks; 5 `.bounded` (two INQ pops and three OUTQ pushes, each
after a `WAITB` that found the FIFO ready); no late staged edges.

Tests (`tools/tests/test_fw_loconet.py`), all at the signed-off 45.45
MHz. The bench's `LocoNetBus` is the wired AND of the chip's TX pin,
model nodes and a `Jammer`, which forces a collision by pulling the line
low over a chosen bit of a chosen byte. Scenarios: OPC_GPON (2 bytes)
and OPC_LOCO_SPD (4 bytes) sent, with every edge on its byte's grid,
every bit interval within 1.5 % of the bit and each start after its
access time; good 4-byte, variable-length (count 8) and 2-byte messages
received, then a spoiled check byte, a message cut short by an opcode
and a count of 2, each rejected with the bad count rising; a collision
forced on data bit 2 of the second byte, with the break timed on the TX
pad and the resend timed from its end against the access time of the
lowered priority delay; 25 jammed attempts in a row and the give-up;
the wait for another node's 16-byte message; a refused count of 17; and
the reference model on its own (priority order between two model nodes,
a model node's break and resend). 10 tests on the model, all passing.

Rates: LocoNet's own 60 us bits (2,727 clocks, a tick of 1363.5) for
the send scenario and for reception from a sender 1.5 % fast and 1.5 %
slow, model only; the other scenarios on a scaled build of 640 clocks a
bit (a tick of 320 clocks, the shortest the schedule is proved for),
stated in the test names (`_fast`). Every rule is checked in bit times,
so only the bit is shorter.

Measured on the model at 60 us: bit intervals 2,724 to 2,728 clocks
(2,727 +- 40.9 allowed); the second message starts 46.52 bit times
after the first ends, priority delay 20 (46 required); the break is
15.50 bit times (15 required; the MRRwA library gives 15 to 16); the
resend starts 45.52 bit times after the break ends (45 required, the
priority delay now 19); TX falls 1.0 to 1.5 clocks before the line
middle of the jammed bit (the node reads on its own tick). At 640
clocks a bit: every bit exactly 640 clocks, the access wait 29.59 bit
times for a priority delay of 3 (29 required), the break 15.49 bit
times, the resend 28.60 (28 required).

On the RTL (scaled build), 3 of 3 passed, 607,199 clocks in all (the
harness drives a 20 ns clock; every check counts clocks), no divergence
from the model: the send (147,178 clocks), the receive with the rejects
(307,706) and the collision (152,314). The 60 us scenarios, the give-up,
the wait for another node and the refused count are model only; the RTL
has not run the program at 60 us. PHY-GL-SDF candidate (passed on the gate-level
netlist on 2026-12-18, docs/VERIFICATION.md L5): `test_loconet_sends_gpon_and_speed_fast` (two messages out with
every edge and both access waits timed, 147,178 clocks on the RTL).

## IBM PC/XT keyboard link: xt_kbd.loom and xt_host.loom

Written on 2026-12-18, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035): no design document names
the XT keyboard. The IBM PC and PC/XT keyboard (model F, scan code set
1) talks to the computer on two open-collector lines with pull-ups, CLK
and DATA, both driven by the keyboard. It sends only: a frame is
start(0) (DATA low), start(1) (DATA high), then the scan code, least
significant bit first, with no parity and no stop bit. Many clones send
start(1) only. DATA is valid while CLK is low. A break code is the make
code with bit 7 set. The computer can do two things: hold DATA low
while it is busy (the keyboard waits), and hold CLK low for about 20 ms
to ask for a reset (the keyboard answers 0xAA).

Why it is its own protocol and not PS/2 (`ps2_host.loom`,
`ps2_device.loom`): the XT link is one way, so there are no
host-to-device frames, no request-to-send and no acknowledge bit; a
frame has no parity and no stop bit; it starts with two start bits, a 0
and a 1, where PS/2 has one 0; the computer stops the keyboard by
holding DATA low, where PS/2 inhibits with CLK; and a reset is CLK held
low for 20 ms, where PS/2 sends the command byte 0xFF.

Sources: the IBM PC XT Technical Reference (March 1986, p. 4-33 for the
clock and data timing; the BIOS listing, p. 5-98 KBD_RESET and p. 5-32
for 0xAA), not read in the original but as quoted on the TMK wiki page
"IBM PC XT Keyboard Protocol"; TMK's `tmk_core/protocol/xt_interrupt.c`
(lines 59 to 67 the reset, 91 to 97 the frame and start bits, 112 to 114
start(0) ignored, 125 the busy hold) and `converter/xt_usb/matrix.c`
(lines 105 to 108, break = make with bit 7). `tools/protomodels/xt_kbd.py`
cites them figure by figure. Unchecked, and marked so in the model: the
CLK high time (about 60 us, no source found), the keyboard's reset
threshold, its delay to 0xAA, and the +-10 % of the off-nominal
keyboards, which are chosen figures. Every manual figure is second-hand.

Hardware it borrows: the M2 core (pins, deadlines on a tick, `INQ` and
`OUTQ`, `WAITP` and `WAITE` with a time-out, `WAITB INQ_NE` and
`WAITB OUTQ_NF` as tests on a reached deadline), the open-drain pin mode
(`OD_MASK`, built for I2C) on all four lines, and `OUT` with a one-pin
group (built for parallel buses) to put a bit on DATA. In an IBM PC the
computer side is a shift register, a flip-flop that holds DATA low until
the BIOS reads the byte and 8255 port B bit 6 for the clock hold; the
keyboard side is an 8048 microcontroller. No hardware in Loom knows this
link: on the keyboard the ten-bit framing, the two-phase clocking, the
busy wait and the reset detection (a 10 ms count of a CLK low it did not
make); on the computer the start-bit forms, the sampling, the frame
time-out, the busy hold and the 20 ms reset pull. All of it is firmware.

### xt_kbd.loom: the keyboard

Thread 1. Pins: CLK on BIDIR0, DATA on BIDIR1, both open drain
(`OD_MASK` bits 0 and 1, set by a read-modify-write so another thread's
bits survive); the board has the pull-ups. 52 words at 0x080-0x0B3.
Tick Q = 909 clocks, set by the program: 20.0 us at 45.45 MHz. A bit:
DATA at t = 0, CLK low at Q, high at 3Q, next bit at 5Q (CLK low 40 us,
high 60 us, 100 us a bit, a ten-bit frame 1.0 ms). DATA is steady from
20 us before the fall to 40 us after the rise, so a computer may read it
at the fall or at the rise. Before each frame the keyboard waits for
DATA high (a busy computer), keeping the byte. In idle and while it
waits it watches CLK: a low it did not make that lasts 500 ticks
(10.0 ms) is a reset, and 50 ticks (1.0 ms) after the release it sends
0xAA; a shorter low is ignored, and a byte waiting on a busy computer is
dropped by a reset. Host words: `INQ[1]`, one scan code per word; nothing
to `OUTQ`.

### xt_host.loom: the computer

Thread 0. Pins: CLK on BIDIR2, DATA on BIDIR3, both open drain
(`OD_MASK` bits 2 and 3 by read-modify-write). 51 words at 0x000-0x032.
In idle it polls CLK low (a frame) and `INQ[0]` (a reset command) once a
tick. A frame starts at a CLK fall: DATA low there is the IBM start(0),
and the next fall must read start(1); DATA high is a clone's single
start(1). Eight `WAITE CLK, FALL` with a 10-tick (200 us) time-out
follow, each with a read of DATA right after the fall (through the
synchroniser, well under a microsecond): reading at the fall, as TMK
does, also catches the original keyboard's start(0), which that keyboard
lets go about 5 us after the fall. After the eighth bit's rise the code
goes to `OUTQ[0]`; if `OUTQ` is full, DATA is pulled low until the push
goes through. A word in `INQ[0]` pulls CLK low for 1000 ticks (four
deadlines of 250 ticks: 19.98 to 20.0 ms, a deadline counting whole
ticks) and lets go; the 0xAA comes in as an ordinary byte.

**Together.** The keyboard on BIDIR0/1 and the computer on BIDIR2/3,
wired by the board (the test's `Board` model). 103 words in all, in
quarters 0 and 1. The test starts the computer's thread first and the
keyboard's a few ticks later, because both set `OD_MASK` by a
read-modify-write.

Measured against the sources (45.45 MHz, the signed-off clock; measured
on the model, and the RTL scenarios check the same bands): CLK low 39.96
to 40.04 us (25 to 50 us); CLK high 59.93 to 60.02 us (about 60,
unchecked); fall to fall 99.98 to 100.07 us; DATA set-up before the fall
19.89 to 19.98 us and held after the rise 40.04 to 40.13 us (at least
2.5 us each); the computer's reset hold 19.98 to 20.0 ms (20 ms; model);
the keyboard's 0xAA 1.00 to 1.04 ms after the release (a chosen figure;
model). The computer program reads keyboards at -10 % and +10 % timing
and a clone with one start bit (model).

### Weaknesses

- The IBM Technical Reference itself was not read: every figure from it
  is the TMK wiki's quotation. The CLK high time, about 60 us, has no
  source at all (unchecked).
- Which CLK edge the computer reads DATA on is not settled by a source
  read. The computer program reads it at the fall, as TMK does, because
  the original keyboard lets go of start(0) about 5 us after the fall,
  and a computer reading at the rise would see that bit as a 1. The
  keyboard program holds DATA from 20 us before the fall to 40 us after
  the rise, so a computer that reads at the rise also works with it.
- The keyboard holds start(0) for the whole bit, like any other bit;
  the original lets it go about 5 us after the fall. Both are read by a
  computer that reads at the fall.
- The keyboard's reset threshold (10 ms) and its delay to 0xAA (1 ms)
  are this program's choices: the sources give only the BIOS's 20 ms.
  The -10 % and +10 % of the off-nominal keyboard tests are chosen too.
  No self-test is run, no scan matrix, no typematic repeat; `INQ`'s four
  words are the buffer.
- The computer holds DATA only while `OUTQ` is full, not after every
  byte as the PC's flip-flop does; a keyboard is not slowed by a drained
  queue. It sends a reset only between frames, does not check the
  keyboard's timing (the reference model does), and drops a frame that
  stops for 200 us or whose start(0) is not followed by start(1).
- An XT keyboard is said to idle with DATA low (clones high); the
  computer program does not depend on DATA's idle level, but no
  scenario has a keyboard that idles low.
- The keyboard's candidate scenario passed on the gate-level netlist on
  2026-12-18; the computer program has not run there.

`--strict`: `xt_kbd` 4 deadline pairs, worst slack 893 clocks, one
`.bounded` (the `POP` after `WAITB INQ_NE`); `xt_host` no deadline
pairs (it follows CLK; its reset hold is `SETD 250` and `WAITD 0`), two
`.bounded` (the `POP` after `WAITB INQ_NE`, the `PUSH` after
`WAITB OUTQ_NF`). No `.staged_late`.

Reference: `tools/protomodels/xt_kbd.py` (the framing, a computer model
that reads at both edges and checks every edge the keyboard makes, and a
keyboard model in the IBM or the clone form, at any timing scale, that
checks the computer's pulls). Tests: `tools/tests/test_fw_xtkbd.py`,
every scenario at 45.45 MHz: 14 on the model (13 scenarios and the
`--strict` and fit check of both programs), all passing, 3 of them also
on the RTL, 339 k clocks in all, all passed, no divergence from the
model: the keyboard's "A" make and break with every edge in its window
(104 k clocks), the computer receiving the same from an IBM-form model
keyboard (113 k), and the two programs on two threads through the board
wires (121 k). Every scenario runs at the real 10 kbit/s: no scaled
build. On the model only, with the reason in each mark: every bit
position, a 2 ms busy hold, a 1 ms CLK pull ignored and the 20 ms reset
with 0xAA (keyboard); a clone and keyboards at -10 % and +10 % timing,
DATA held while `OUTQ` is full, the reset command (computer); the reset
across two threads. PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5):
`test_xt_kbd_make_and_break` (one thread, two frames, every CLK and DATA
edge measured against the windows; about 104 k clocks).

## Maerklin-Motorola: mm_central.loom and mm_decoder.loom

Written on 2026-12-18, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). Nothing in Loom was built for
Maerklin-Motorola (MM), the older of the two digital model-railway track
formats.

How MM differs from NMRA DCC (`dcc_station`, `dcc_decoder`): DCC codes a
bit as two equal half-bits of opposite polarity, 58 us for a 1 and 100
us for a 0, frames bytes with a preamble of 1s and start bits, and
checks them with an error-detection byte. MM codes a bit as one high
pulse in a fixed 208 us period, short (26 us) for a 0 and long (182 us)
for a 1, as the Motorola MC145026 remote-control encoder did; two bits
make a trit (00 = 0, 11 = 1, 10 = open), and a packet is always 9
trits, 18 bits: four address trits, one function trit, four speed
trits. There is no preamble, no start bit and no checksum: a low of more
than 500 us marks a packet's start, and a decoder trusts a packet only
when two copies in a row are equal, so the central sends each packet
twice. MM2 keeps MM1's first bits and puts the direction and functions
F1-F4 in the second bits of the speed trits.

Sources. No primary source could be read: the MC145026 datasheet and
the usual open description (Dr. Koenig's "Maerklin-Motorola-Format"
page) could not be fetched on 2026-12-18. The rules that are checked
come from an open decoder, Laserlicht's MaerklinMotorola Arduino library
(`MaerklinMotorola.cpp`, commit 6e7eab1), cited by line in
`tools/protomodels/mm.py`: the bit rule (lines 49-50), the trits
(58-95), the address, function and speed fields (102-110), MM2's
direction and function codes (111-155), the 500 us resynchronising low
(198, 219) and the two-copy check (177). The 208 us bit and its 26 and
182 us high parts, the 104 us accessory bit, the 1248 us gap between
copies and the 4160 us pause after a pair are unchecked: the first three
are the commonly quoted figures, the last two this pair's choices, each
over the source's 500 us.

What they use: pins, deadlines and the FIFOs of the M2 core; the
deadline-latched pin write (`SETP pin, v, D`, SEMANTICS 6.10, built for
WS2812) for every edge of the central, the timed edge wait (`WAITE`,
SEMANTICS 6.4, built for PS/2 and the bit-banged receivers) and `NOW` for
the decoder, and `LD`/`ST` (built for the I2C EEPROM) for the decoder's
held copy, address and counters. What the firmware does that no hardware
does: the pulse coding and decoding, the 18-bit framing, the double send
with its gap and pause, the resynchronisation on the long low, the
two-copy check an MC145027 decoder makes, and the address filter.

### mm_central.loom: MM central unit

Thread 0, MM = OUT0 (the logic input of a booster). The host pushes a
packet as two words, together: word 0 bits 9:0 the packet's bits 0..9
(address and function trits, bit 0 sent first, in bit 9), word 1 bits
7:0 bits 10..17 (the speed trits). The program does not compose
packets, so MM1 and MM2 go out alike; `tools/protomodels/mm.py` builds
both. Each packet is sent twice: 18 bits, 1248 us of extra low, the 18
bits again, then at least 4160 us of low before the next packet. The
tick is 2 us, so every figure is whole (13, 91 and 104 ticks); every
edge is a staged `SETP` landed by its `WAITD`, on the exact clock of its
tick. At 45.45 MHz (TICK_INT 90, TICK_FRAC 230) the model measured high
parts of 25.985 to 26.007 us and 181.980 to 182.002 us, bits of 207.987
to 208.009 us (one clock either way), a gap of 1247.97 us and a pause of
4167.9 us (the pause runs 8 us long: the two `POP`s and the re-anchoring
`SETD` after it). 53 words, 24 deadline pairs, worst slack 20 clocks at
the 8-clock tick floor.

### mm_decoder.loom: MM locomotive decoder

Thread 1, RX = IN0. It hunts for 500 us of quiet line, then takes 18
bits: a high part of 8 to 103 us is a 0, 104 to 499 us a 1 (half the
208 us period is the split, as in the source); a high under 8 us (this
program's noise floor) or of 500 us, a low of 500 us inside the copy, or
a rise less than 500 us after the 18th bit's fall drops the copy
(`cbad`) and starts the hunt again. A whole copy is held; the next copy
either equals it (a pair: `cok`, and the copy after starts a new pair)
or does not (`cmis`, and it is held in its place). A pair whose bits
0..7 equal the host-set `addr` is pushed as two words in the central's
format, so the host sees MM1 and MM2 bits whole; the first word only if
OUTQ has room (else `clost`).

Timing: each high part is the difference of two `NOW` reads taken the
same number of slots after their edge waits, good to a tick plus 3
clocks. The longest work between a fall and the next edge wait is 22
slots (88 clocks, 93 with the edge seen 5 clocks late); the shortest low
it must fit in is a 1's 26 us, 1181 clocks at 45.45 MHz, 208 at the
RTL's scaled tick and 104 at the 8-clock floor. The pairing and the
report run in the 500 us after the last bit. 96 words, inside thread
1's quarter: the two programs fit together (149 words).

### Weaknesses

- No primary source was read (above). The 208, 26 and 182 us figures,
  the gap and the pause are unchecked; only the rules taken from
  Laserlicht's decoder are checked against a source.
- No idle packet. With INQ empty the central's line stays low after the
  pause. No source read names an MM idle packet, so the program sends
  none; a real central refreshes every locomotive continuously, and a
  track held at one polarity is DC to a decoder, so the host must keep
  the refresh going.
- MM2 direction codes: the source decodes both 4 and 5 (forward) and 10
  and 11 (backward), which differ only in bit 17; the reference model
  sends bit 17 equal to bit 16, the MM1 value of that bit. That choice is
  unchecked. The central sends whatever 18 bits the host gives it.
- No source gives a decoder tolerance: the +-5 % test is this pair's
  choice, and the decoder's windows come from the source's half-period
  rule and its 500 us low.
- A decoder started while a packet is on the line misses that pair's
  first copy and so the pair: it needs 500 us of quiet first (the
  two-thread test lets the decoder hunt before the first push).
- The decoder does not check the trit patterns (a 01 in the address or
  function trits cannot match a host address, but a 01 function trit
  is delivered as it came), does not tell accessory packets from
  locomotive ones (a 104 us bit's high parts, 13 and 91 us, classify the
  same way), and pairs copies by order, so a lone copy shifts the
  pairing by one: after a single copy X and a pair of A, X counts
  against the first A and A against the second, which still delivers A.
- No accessory packets on the central (a 104 us bit, unchecked): that
  would take a second set of routines or a host-set bit time. One
  booster input only, as for DCC. The gap and the pause are fixed in the
  program, not set by the host.
- The RTL scenarios run a scaled build (below), not the real 2 us tick.
  The central's candidate scenario passed on the gate-level netlist on
  2026-12-18; the decoder has not run there.

`--strict` (proved at the 8-clock `.tick`): `mm_central` 24 deadline
pairs, none unbounded or infeasible, worst slack 20 clocks, no
`.bounded`, no late staged edge; `mm_decoder` no deadline pairs (no
`WAITD`), one `.bounded` (the `PUSH` after `WAITB OUTQ_NF, T`).

### Tests

`tools/tests/test_fw_mm.py`, every test at the signed-off 45.45 MHz,
15 on the model, all passing: 3 for the central, 4 scenarios for the
decoder (5 tests: one runs with the central 5 % fast and 5 % slow), 2 with both programs on two
threads, the `--strict` check of each program, the fit check and 2
self-tests of the reference model. The real rate (2 us ticks, TICK 90 +
230/256) runs on the model only: a packet pair with its pause is about
590 k clocks. The RTL runs a scaled build, the same words with a
16-clock tick, so the line runs 5.68 times faster than a real track and
every width is the same number of ticks; the model runs those scenarios
too. On the RTL, 3 of 3 passed, 9.85 ms of simulated time in all, no
divergence from the model: the central sending one packet twice with
every pulse checked, the decoder pairing a single copy, a pair and a
pair for another address, and the central and decoder on two threads.
Model only, with the reason in each mark: the real rate (an MM1 and an
MM2 packet), the line held low with nothing to send, a central 5 % fast
and 5 % slow, bad bits and gaps, a full OUTQ, and MM2 with another
address on two threads. PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18, docs/VERIFICATION.md L5):
`test_mm_central_sends_a_packet_twice` (the scaled build, every edge a
staged `SETP`, checked to 1 %; 1.88 ms of simulated time on the RTL).

## PJON SoftwareBitBang: pjon_node.loom

Written on 2026-12-18, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). Nothing in Loom was built for
PJON. PJON is an open multi-master network protocol; SoftwareBitBang
(its physical layer, specified as PJDL) runs it on one wire with a
pull-down, which any node may drive high while it sends. This program is
one node in PJDL v5.0 mode 1: a data bit of 44 us, a padding bit of
110 us, a keep-busy bit of 11 us. Every byte is a synchronization pad (a
padding bit high, then one data bit low) and eight data bits, least
significant bit first, high = 1. A frame is a frame initializer of three
pads, then the bytes. A packet in local mode with CRC8 is the recipient
id, a header, the length of the whole packet, a CRC8 of those three, the
payload and a CRC8 of everything before it. When the header asks for it,
the receiver answers at once with a synchronous acknowledgement: two pads
and the byte 6.

Nearest relatives in this repository: 1-Wire (`onewire_master`,
`onewire_device`) is also one wire with timed slots, but with a master
and an open-drain low; LIN (`lin_master`, `lin_slave`) has a single
master and a sync field to lock to; LocoNet (`loconet_node`) is the other
multi-master bus here, with collision detection where PJON checks that
the line is free before it sends.

Sources: the PJON repository, master 309a7fd:
`PJDL-specification-v5.0.md` (the mode table, the tolerance table, the
byte, frame and response sections), `SoftwareBitBang.h` (`can_start`,
`send_frame`, `send_response`, `receive_response`, `pulse`), `Timing.h`
(SWBB_ACCEPTANCE 56 us, SWBB_RESPONSE_OFFSET 20 us, SWBB_PREAMBLE 1),
`PJON-protocol-specification-v4.0.md` (the packet, the header bits,
broadcast id 0) and `PJON_CRC8.h`. `tools/protomodels/pjon.py` cites them
file by file. Unchecked against the text: the end CRC covering every
byte before it (the text says only that it is appended; the reading is
the implementation's, `PJON_CRC8::compute(data, length - 1)`), and the
acknowledgement value 6, taken from the specification's drawings.

What it uses: the M2 core (pins, the deadline grid, the FIFOs), the tick
restart of SEMANTICS 4 (a write of TICK_INT clears the tick accumulator,
built for UART receivers) to lock the bit grid to the falling edge of
every received padding bit, and `LD`/`ST` (SEMANTICS 6.11, built for the
I2C EEPROM's array and USB's descriptors) to hold the packet being sent.
What the firmware does that no hardware does: the synchronization pads,
the frame initializer, the bus-free check, the keep-busy pulses, the
two-pad response, the CRC8 (polynomial 0x97, reflected, computed bit by
bit and unrolled so the deadline checker can bound it), the packet length
and both CRCs added on send and checked on receive.

### pjon_node.loom: one node

Thread 0, TX = OUT0 (1 drives the line high, 0 lets the pull-down have
it; the bench ORs the nodes' TX pins onto the line), RX = IN0 (the
line). 295 words from thread 0's reset vector, 0x000-0x126, with the
packet buffer (12 words) and the received header (2) inside it so `LDI`
reaches them. That fills thread 0's quarter and runs into threads 1 and
2's, so those two threads must stay stopped and a chip holds one node.

The host first writes a config word (bit 15 set, bits 7:0 the node's
device id; after reset the id is 255, not assigned, and only broadcasts
are taken). A send is `0x4000 | k` for k = 0 to 10 payload bytes, then
the recipient id, the header and the k bytes, pushed together; the node
adds the length (k + 5) and both CRC8s. After a packet that asks for no
acknowledgement it reports 0xC000; after one that does, 0xC001 when the
6 came back and 0xC002 when nothing came before the response time-out.
A packet received for its id or for 0 goes to `OUTQ` byte by byte (id
first, end CRC last), then a status word: 0x8000 with bit 0 GOOD (both
CRCs good), bit 1 ACKED (it sent the acknowledgement) and bit 2 BAD (a
CRC failed, a length under 5, or the synchronization was lost; the bytes
so far come first).

Timing. The tick is a quarter data bit: the host writes TICK_INT 500 at
45.45 MHz, 11.0 us. A padding bit is 10 ticks, a data bit 4, a keep-busy
bit 1. A received pad is accepted when the line is high within 2 ticks
of where it is due, stays high 5 ticks (55 us; SWBB_ACCEPTANCE is 56) and
falls within 12 (132 us; the padding bit's tolerance ends at 127 us);
the grid restarts at that fall, the low data bit is checked at its middle
and the data bits are read at theirs. Before a frame the line must have
been low for 50 ticks (550 us), never shorter than `can_start`'s 541 us.
After a packet that asks for an acknowledgement the sender pulses the
line high for one tick in every two, for length + 1 cycles, and reads a
response that starts in that time; the receiver checks both CRCs, waits
for a keep-busy pulse to rise and fall, then sends two pads and 6. The
schedule is proved for ticks of 128 clocks or more.

Measured on the model at the real mode 1 rate (45.45 MHz, a sent frame
to id 12 with the payload 0x40, 0x41, every line run): padding bits 0.09
to 0.35 us short, single data bits up to 0.18 us long, merged runs of 2
to 9 bits from 0.26 us short to 0.35 us long, all inside the
specification's -5/+17 us a bit (the PJDL v5.0 tolerance table);
keep-busy bits inside 11 us -5/+10 us; a frame starts at least 541 us
after RUN and after another node's frame.

### Weaknesses

- No random back-off. The bus-free wait has no random part (the
  reference adds `PJON_RANDOM(SWBB_COLLISION_DELAY)`; there is no random
  number source in the firmware), so two Loom nodes that become ready
  together start together and collide. A retry after a missing
  acknowledgement is left to the host.
- Only local-mode CRC8 packets with up to 10 payload bytes are sent; a
  received packet with the CRC32 bit set is checked as CRC8 and reported
  BAD. Shared mode is not supported.
- While the node pops the words of a send command it does not watch the
  line; the host must push them together.
- A false synchronization inside another node's frame is possible, as in
  the reference; the id compare and the header CRC reject what follows.
- The end CRC's coverage is read from the code, not the specification
  text, and the acknowledgement value 6 from the specification's
  drawings (unchecked). The low gap between keep-busy bits is loop
  overhead in the reference, unspecified; the program uses one tick.
- One node per chip: 295 words, so the two-nodes-on-two-threads scenario
  does not fit; the second node in every test is the reference model.
- The RTL scenarios run the 128-clock tick, not mode 1's real 11.0 us
  tick; only the model ran the real rate.

`--strict`: 21 deadline pairs, none unbounded or infeasible, worst slack
16 clocks at the 128-clock floor, three `.bounded` (`PUSH` and `POP`), no
late staged edge.

Reference: `tools/protomodels/pjon.py` (CRC8, the packet, the cells, the
per-run width checks, a bus and a model node). Tests:
`tools/tests/test_fw_pjon.py`, every scenario at 45.45 MHz: 7 on the
model, all passing. One runs at the real mode 1 tick of 500 clocks
(11.0 us): a packet sent without acknowledgement. The others run a tick
of 128 clocks (2.8 us, mode 1 scaled 3.9 times faster) so the RTL can
afford them; every width check scales its microseconds by the same
factor. On the RTL, 2 of 2 passed, 5.87 ms of simulated time in all, no
divergence from the model: a packet sent with its acknowledgement read,
and a packet received with both CRCs checked and the acknowledgement
sent. Model only, with the reason in each mark: the real rate, no
acknowledgement, another id then a broadcast, a bad end CRC, and the
wait while another node sends. PHY-GL-SDF candidate (passed on the gate-level
netlist on 2026-12-18, docs/VERIFICATION.md L5): `test_pjon_receives_with_ack_fast` (a frame received, both CRCs
checked, the two-pad acknowledgement sent).

## HART over Bell 202 FSK: hart_master.loom

Written on 2026-12-18, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). Nothing in Loom was built for
HART or for frequency-shift keying (FSK, a tone that switches between two
frequencies). HART (Highway Addressable Remote Transducer) puts 1200 baud
Bell 202 FSK, 1200 Hz for a 1 and 2200 Hz for a 0, on a 4-20 mA
instrument loop. Its data link layer sends 8-O-1 characters (eight data
bits, odd parity, one stop bit): a preamble of 0xFF characters, a
delimiter, a short (1 byte) or long (5 byte) address, a command, a byte
count, the data and a check byte, the XOR of every byte before it.

Nearest relatives in this repository: Bell 202 itself (`bell202_mod`,
`bell202_demod`), whose oscillator thread 0 reuses; Modbus (`modbus_client`, `modbus_server`),
another master-and-field-device request and answer protocol with a check
on every frame; M-Bus (`mbus_master`, `mbus_meter`), a meter bus with a
master polling devices by address.

Sources. The HART specifications (HCF_SPEC-081, the data link layer, and
HCF_SPEC-054, the FSK physical layer) are not public and were not read.
The frame layout and the check byte follow the yaq-project
hart-protocol master (`hart_protocol/tools.py`, lines 8-10 and 27-36) and
Wikipedia's "Highway Addressable Remote Transducer Protocol", section 3
(a preamble of 5 to 20 bytes, the delimiter's bit 7 for the address
length, frame types 2 and 6, the XOR check byte). The 8-O-1 character,
the tones and the 1200 bit/s rate are the sources of
`tools/protomodels/bell202.py`. Unchecked: the short address byte's
layout (bit 7 the primary master, bits 3-0 the polling address, so
command 0 to device 0 is 02 80 00 00 82), the minimum preamble a master
sends (5 taken), the allowed gap between characters, the +-1 % tone
tolerance, and every section number of the HCF documents.

What it uses: the per-thread fractional tick (TICK_INT and TICK_FRAC,
built for UART baud rates), the proved deadline schedule and the
deadline-latched pin write (`SETP ... D`, SEMANTICS 6.10, built for
clock-exact UART and WS2812 edges). What the firmware does that no
hardware does: the tone synthesis and the switch between tones at a bit
boundary with no phase jump, the 8-O-1 framing, the preamble, the check
byte on both sides and the frame parse.

### hart_master.loom: a master on two threads

Thread 0 sends. It is `bell202_mod.loom`'s software oscillator with HART
framing round it: 66 ticks a bit, so a mark half-period is 33 ticks and
a space half-period 18, and every crossing of the ideal continuous-phase
wave falls on a tick. TX = OUT0, a square wave; the usual external
filter makes it the loop's sine. The host queues a frame from the
delimiter on, one byte a word, with bit 8 set on the last; the firmware
sends five preamble characters first, odd parity on every character, and
the check byte after the last. 74 words at 0x000-0x049.

Thread 1 receives. RXD = IN1 is the output of an external Bell 202
demodulator (1 = mark, idles high): this thread reads bits, not the
tone. It is a software 8-O-1 receiver (`WAITE` for the start edge,
`WAITD` to the middle of every bit, `JP` to read) and a frame parser: it
skips the preamble, takes the address length from the delimiter's bit 7
and the data length from the byte count, pushes every byte from the
delimiter to the check byte to `OUTQ`, and ends with a status word: bit
15 set, bit 8 the check byte is wrong, bit 9 a character had a parity or
stop-bit error. 61 words at 0x080-0x0BC. Threads 2 and 3 are free.

Clocks. At the signed-off 45.45 MHz the host sets TICK_INT 573 and
TICK_FRAC 221 on both threads (573.863 clocks, 0.5 ppm slow). At 1200
baud one character is 0.42 M clocks at 45.45 MHz, so the RTL runs the
same waveform in microseconds on slower board clocks: the transmitter on
a 15.05 MHz board (a whole tick of 190 clocks, the thread's proved
`.tick`) with a scaled build of one preamble character instead of five,
and the receiver alone on a 1.90 MHz board (a tick of 24 clocks). Every
45.45 MHz scenario is model only.

Measured on the model, command 0: at 45.45 MHz every mark half-period
within 11 ns of 416.667 us and every space half-period within 12 ns of
227.273 us (about half a clock either way), every edge within 60.5 ns
(2.75 clocks) of the ideal continuous-phase wave over the ten-character
frame, inside the bound of 2 clocks plus the tick's 0.5 ppm drift;
characters 11 bits apart. At 15.05 MHz, with a whole tick, every
half-period is exact.

### Weaknesses

- The HART specifications are not public: every figure that only they
  fix is unchecked (above), including the short address layout, the
  minimum preamble, the gap between characters and all section numbers.
- Receive needs an external demodulator. Loom's own,
  `bell202_demod.loom` (81 words), does not fit in one quarter beside
  the 61-word parser, and it hands bytes to `OUTQ` rather than bits to a
  pin, so it cannot feed this parser except through the host (not
  tested).
- The carrier stays on between frames: thread 0 keeps a mark tone on the
  line, where a real master switches its carrier off (a carrier-enable
  pin would be about six more words).
- No answer time-out and no retry: the master does not time the field
  device's answer; the host does, and resends.
- The receiver's `PUSH` waits for room in `OUTQ`, so the host must drain
  `OUTQ` within four bytes (37 ms at 1200 bit/s).
- The master sends characters back to back while the host keeps `INQ`
  fed; words that arrive late leave mark bits between characters. The
  receiver accepts any gap.
- The RTL ran the transmitter at 15.05 MHz with one preamble character
  and the receiver at 1.90 MHz; the signed-off 45.45 MHz clock and the
  full exchange on both threads ran on the model only.

`--strict`: thread 0 (`.tick 190`) 2 deadline pairs, none unbounded or
infeasible, worst slack 6 clocks, one `.bounded` (the `POP` after
`WAITB INQ_NE`), no late staged edge; thread 1 (`.tick 24`) 3 pairs,
worst slack 768 clocks.

Reference: `tools/protomodels/hart.py` (the frame, the check byte and
the sources, with what could not be checked marked). Tests:
`tools/tests/test_fw_hart.py`, the board clock named in each: 7 on the
model, all passing. On the RTL, 2 of 2 passed, no divergence from the
model: command 0 decoded from the tone with every timing check (15.05
MHz, the scaled build with one preamble character),
and an answer with a wrong check byte flagged (1.90 MHz, thread 1
alone). Model only, with the reason in each mark: command 0 at 45.45 MHz
with five preamble characters, a long-frame command with data and the
parity of every character checked, a good answer, an answer with a
parity error, and a full exchange at 45.45 MHz with both threads
running. PHY-GL-SDF candidate (passed on the gate-level netlist on 2026-12-18,
docs/VERIFICATION.md L5):
`test_hart_answer_bad_check_flagged` (thread 1 alone on the 1.90 MHz
board, about 0.15 M clocks: a whole answer frame through the sampler and
parser and the bad-check flag).

## SAE J1850 PWM: j1850_pwm.loom

Written on 2026-12-18, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035): J1850 is in no design
document, and nothing in Loom was built for its PWM physical layer. It is
Ford's Standard Corporate Protocol, the OBD-II bus of Ford vehicles: a
differential pair (BUS+, BUS-), a fixed 24 us bit that always begins with
a rising edge, a 1 active for 8 us and a 0 for 16 us (so a 0 dominates and
the lower header wins arbitration), a start of frame (SOF) active for
32 us of 48 us, the same CRC-8 as VPW, and an in-frame response (IFR) in
which the receiver acknowledges a frame with a byte of its own. It is a
new protocol here: J1850 VPW (`j1850_vpw.loom`) is a different physical
layer, and the two share only the CRC-8 and the idea of the frame.
Program written 23:25 to 23:33 ET on 2026-12-18 (first line to assembled
clean with `--strict`), green on the model at 23:36 and on the RTL at
23:42.

**Hardware it reuses.** The timed waits and `NOW`, at a fractional tick of
0.5 us (`TICK_INT` 22, `TICK_FRAC` 186 at 45.45 MHz); the per-thread output
group (`OUTGRP` and `OUT`, built for parallel buses), here two pins wide,
so one `OUT` writes BUS+ and BUS- in the same slot and one copy of the
code drives OUT0/OUT1 in thread 0 and OUT2/OUT3 in thread 2; the FIFOs;
`LD` and `ST` (built for the 24C02 emulation) for the frame buffers; and
the bit engine's CRC unit (built for USB and CAN) for J1850's CRC-8,
x^8+x^4+x^3+x^2+1, fed with `SHO` to a pin index that is not writable. The
firmware does everything PWM-specific: the coding by pulse length in a
fixed bit, sampling each received bit against the bus's own rising edge,
arbitration by sampling the bus after its own short pulse, following the
earliest rising edge on the bus so two transmitters stay in one bit grid,
SOF, the end of data (EOD), the end of frame (EOF), the gap between frames
(IFS) and the IFR with its timing.

**Pins.** A PWM transceiver's two driver inputs and its receive output, at
logic level: BUS+ 1 and BUS- 0 drive the bus active, BUS+ 0 and BUS- 1
leave it passive; RX (IN0) is 1 while the bus is active. One pin would do
for a transceiver that makes the complement itself (the ELM320 drives a
single active-low line and the board makes the other); the second costs
nothing, since one `OUT` writes both, and the tests check on every cycle
that BUS- is the complement of BUS+. Thread 2 drives its own pair; the
board ORs the BUS+ lines into one bus (the bench's `PwmBus`), and both
nodes read it on IN0 (`WAITP` and `JP` take the pin as an immediate).

**Sources (all secondary; SAE J1850 is not free and was not read).** The
avrobdii J1850 PWM driver (github.com/rookie/avrobdii, `code/J1850.c`,
lines 48-57: bit 24 us, TP1 8, TP2 16, TP3 24, TP4 48, TP5 72, TP7 32 us,
96 us to idle; lines 225-247: its receiver takes a 7 to 19.5 us pulse as a
bit, a 1 up to 12 us, and a SOF's active part of 30 to 33 us); the
OnBoardDiagnostics.com page "OBD-II Network Standards" (J1850 PWM: the bit
coding, BUS+ high and BUS- low when active, up to 12 message bytes; it
gives the SOF as 48 us active, which disagrees with avrobdii's 32 us
active part of a 48 us SOF, and the program follows avrobdii); the ELM320
data sheet (page 2, the single bus output and its complement; page 5, the
IFR acknowledge sent to the receive address, and the default header
61 6A F1); Intel's "Implementing the J1850 Protocol" (the K bit, IFR types).
Unchecked, from memory: the transmit tolerances (each nominal +-1 us), the
IFR's first bit rising 48 us after the last data bit's rise with no
normalization bit, and that the IFR byte is the responder's physical
address.

| symbol | transmit nominal (window, +-1 us unchecked) | receive (avrobdii) | program, ticks of 0.5 us | measured on the bus (model, 45.45 MHz) |
|---|---|---|---|---|
| 1 | active 8 us (7..9) | 7 to 12 us | sends 16; active at 5 us, passive at 12 us | 7.83 to 7.97 us |
| 0 | active 16 us (15..17) | 12 to 19.5 us | sends 32; active at 5 and 12, passive at 20 us | 15.84 to 16.06 us |
| bit | 24 us rise to rise (23..25) | - | 48; next rise 20 to 36 us on | 23.94 to 24.07 us |
| SOF | active 32 (31..33) of 48 us (47..49) | active 30 to 33 us | 64 of 96; active at 5 and 26, passive at 36 us, first bit by 60 us | 31.86 to 31.90 of 47.88 to 47.97 us |
| EOD | no rise 24 to 48 us after the last | - | no rise by 36 us | - |
| IFR | first rise 48 us after the last data rise (47..49) | - | sends at 96; takes 36 to 60 us | 48.01 (model ECU), 48.32 us (chip) |
| EOF | no rise for 72 us | - | no rise 60 us after the last data rise | - |
| IFS | 96 us after the last rise | - | 88 us passive before a SOF | - |

The receiver samples the bus three times a bit, at 5, 12 and 20 us after
the rise it saw (a tick or so late), so it takes a 1 of up to about 11.5
us and a 0 of at least about 12.5 us, and rejects pulses shorter than about
5 us or longer than about 19.5 us; the tests drive frames with every pulse
at avrobdii's window ends (1 of 7 and 11 us, 0 of 13 and 19 us, SOF of 30
and 33 us, bit periods of 23 and 25 us).

**Host words and reports:** as in the program header (a configuration word
with the target byte the node acknowledges in 15:8, 0 for none, and its
IFR byte in 7:0; frames as a count and one byte a word; one report per
frame sent or received: status, byte count, bytes).

**Limits, against a dedicated J1850 PWM controller.** A node that loses
arbitration lets go and waits for idle, but does not receive the winner's
frame, and a node with a frame waiting ignores other frames unless it
joins one at its SOF. A received bit is classed by three samples, not a
measured pulse length, so a glitch between samples is not seen (a
hardware receiver filters and times every edge). The edges come from `OUT`
in the slot after the deadline (no deadline latch: its pin is an
immediate, and the shared code picks its pins by thread), so they are 4 to
11 clocks after their tick. When two nodes transmit together, the one
whose bit grid is behind follows the earlier rising edge and re-anchors on
its next tick, so its falling edges can be up to one tick (0.5 us) later
than the leader's; the measured bus times above include that case. The
IFR answer checks the target byte and K, not the header type. The two
nodes share the RX input. The `PUSH` of a report waits for room in
`OUTQ`: a host that leaves `OUTQ` full holds the node between frames.

**Memory.** 274 words: the code at 0x000-0x0FB and 0x101-0x115 (thread 0's
section), thread 2's reset vector at 0x100 (`JMP start`), node data at
0x180 (thread 0) and 0x1C0 (thread 2), 32 words each. Threads 1 and 3 must
not run. It cannot run beside another program in the 512-word build.

`--strict`: 274 words, 29 deadline pairs, none unbounded or infeasible,
worst slack 72 clocks at `.tick 22`, one `.bounded` (the `POP` after
`WAITB INQ_NE`).

**Tests** (`tools/tests/test_fw_j1850pwm.py` with
`tools/protomodels/j1850pwm.py`, which takes the CRC-8 from
`tools/protomodels/j1850.py`; all at 45.45 MHz and the real 41.6 kbit/s
rate except one named 50 MHz scenario): 9 on the model, all passing. On
the RTL, 3 of 3 passed, 12.19 ms of simulated time, no divergence from the
model: the chip sends 61 6A F1 01 00 to a model ECU that acknowledges it,
with every pulse and bit time checked against the windows and BUS-
checked against BUS+ on every cycle; the chip as a tester receives a good
and a bad-CRC response, acknowledging only the good one with its IFR,
whose timing is checked; two Loom nodes on threads 0 and 2 arbitrate (the
lower header wins at the third bit, the other retries after IFS, both
frames in the windows). Model only, with the reason in each mark: pulses
at both ends of avrobdii's receive windows, frames the IFR answer must
ignore (another target, K = 1), a pulse too long for a bit, arbitration
lost to a model node, and the request at 50 MHz (`TICK_INT` 25).
PHY-GL-SDF candidate, not run on the netlist: `test_pwm_tx_gets_ifr` (one
short frame and a one-byte IFR, every transmitted pulse and bit time
checked against the windows, about 1.5 ms of bus time).

## OpenTherm: opentherm_master.loom and opentherm_slave.loom

Written on 2026-12-18, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). OpenTherm is the point-to-point
link between a room thermostat (the master) and a boiler (the slave):
Manchester (bi-phase-L) at 1000 bit/s, a frame of a start bit 1, 32 bits
most significant first and a stop bit 1, the 32 bits being an even-parity
bit, a 3-bit message type, 4 spare bits, an 8-bit data id and a 16-bit
value. The master sends a request at least once a second, the slave
answers 20 to 800 ms later, and the master waits 100 ms after an answer
before its next request. The physical layer is a current loop (the master
signals with current, the slave with voltage); Loom drives and reads the
logic side of an interface, with 1 meaning the active state, so a chip in
reset leaves the line idle. Nothing in Loom was built for OpenTherm.
`opentherm_master`: first line 23:28 ET on 2026-12-18, assembled clean
with `--strict` 23:29, green on the model 23:35. `opentherm_slave`: first
line 23:30, assembled clean 23:31, green on the model 23:35. Both green on
the RTL at 23:40.

Hardware used, and what it was built for: the bit engine's Manchester
encoder (slice A, `ENC` = 2, built for the 2 Mbit/s Manchester loopback
of L3-MANCH) sends every frame, with `INV` so that a 1 is active then
idle, at eight ticks a half-bit; the per-thread fractional tick (built for
UART baud rates) makes the 62.5 us tick exact at 45.45 MHz; the proved
deadline schedule places every edge; `NOW` timestamps every received
edge; `WAITB INQ_NE` with a deadline (built for the FIFOs) bounds how long
the slave waits for its host; `PAR` (an M1 ALU instruction) gives the
parity.

What the firmware does that no hardware does: the 34-bit frame (split over
three loads of `SR`, each made between the two halves of a bit, off the
edges), the even parity on both sides, the receive decoder (each interval
between edges timed with `NOW` and classified as one half-bit, two
half-bits or a violation, the bit read from the level after each mid-bit
edge, the frame ended by 22 ticks of idle; `SHI` is not used because it
samples on the thread's fixed tick grid), the length and stop-bit checks,
the 100 ms gap, the 800 ms window, the 20 ms minimum before an answer and
the 750 ms limit on the host.

Sources: the OpenTherm Protocol Specification v2.2 is published to members
of the OpenTherm Association only (opentherm.eu, checked 2026-12-18), and
the copies said to circulate could not be fetched, so none of its figures
was read. Read: the ihormelnyk OpenTherm Arduino library
(github.com/ihormelnyk/opentherm_library, `src/OpenTherm.cpp`, master
branch; function names, since the copy read had no line numbers):
`sendBit` (a 1 is active for 500 us then idle for 500 us),
`sendRequestAsync` (start bit 1, bits 31 down to 0, stop bit 1), `parity`,
`buildRequest` and `isValidResponse` (even parity over the 32 bits), the
frame accessors (parity bit 31, message type bits 30:28, data id 23:16,
value 15:0), `handleInterrupt` (a mid-bit edge is one more than 750 us
after the last) and `process` (100 ms after an answer as master, 20 ms as
slave, a 1 s time-out). The library confirms the bit order, the even
parity, the 750 us rule and the 100 ms gap; its time-out is 1 s, where the
programs use the 800 ms recalled from v2.2 (an answer after 800 ms is
outside the slave's window anyway). Unchecked, from recollection of v2.2
(section numbers included): the line code and polarity (4.3.1), the bit
timing used as the test windows (mid-bit transitions 900 to 1150 us
apart, a boundary transition 400 to 650 us after the mid-bit one, 4.3.1),
the spare bits and the message-type codes (READ-DATA 0, WRITE-DATA 1,
INVALID-DATA 2, READ-ACK 4, WRITE-ACK 5, DATA-INVALID 6, UNKNOWN-DATAID 7;
4.2), the communication timing (a request at least every second, an
answer 20 to 800 ms after the request, 100 ms after an answer before the
next request, no answer to a frame with an error; 4.3.2), which edges the
20 to 800 ms is measured between (taken: from the end of the request's
stop bit to the answer's first edge), and data id 0's layout (master
status high byte, slave status low byte; 5.3.1).

### opentherm_master.loom: the thermostat's side

Thread 0, TX = OUT0, RX = IN0. The host queues two words per request
(bits 31:16, then 15:0; the parity bit is computed, whatever the host
gave). The request goes out no sooner than 100.06 ms after the end of the
previous answer (or of the previous window; one tick of margin because
that end is known to a tick). The master listens 800 ms for a start bit
and always reports four words: a status (bit 0 PARITY, bit 1 MANCH, bit 2
TIMEOUT), the answer's two words, and the delay from the end of the
request to the answer's first edge in ticks, so the host can judge an
answer earlier than 20 ms. 139 words from 0x000: it spills 11 words into
thread 1's quarter.

### opentherm_slave.loom: the boiler's side

Thread 0 alone, or thread 2 beside the master on OUT1 and IN1. Each frame
received gives a three-word record (status, high, low). A good request
(status 0) must be answered by the host with two words within 750 ms of
the request's end; the answer goes out on the first tick 322 ticks
(20.1 ms) or more after that end, or as soon as the words are in. A frame
with odd parity (PARITY) or a coding error, a wrong length or a missing
stop bit (MANCH) is reported and not answered, and the line must be idle
for 2 ms before the next start bit is looked for. A host that misses the
750 ms gets a MISSED record and no answer goes out; words it queues too
late are dropped when the next good request arrives. 141 words: it spills
13 words into the next thread's quarter, so beside the master (thread 0
at 0x000, the slave thread 2 at 0x100) threads 1 and 3 stay stopped.

### Clocks and timing

At the signed-off 45.45 MHz the host sets `TICK_INT` 2840, `TICK_FRAC` 160
on each thread (2840.625 clocks, exactly 62.5 us, so a half-bit is exactly
500 us). Every time in the programs is in ticks. Receive thresholds: 5 to
10 ticks a half-bit (312.5 to 687.5 us), 11 to 21 two half-bits (687.5 to
1375 us), 22 ticks idle ends a frame. The deadline pairs are proved for
ticks of 24 clocks or more (the `.tick` line); 24 also lets the decoder
loop (at most 24 slots from an edge back to its `WAITE`) finish before the
shortest half-bit it accepts. Measured on the pins at 45.45 MHz on the
model: every mid-bit period of the master's request and the slave's
answer 999.956 to 1000.044 us (one clock of dither on the 4-clock slot
grid; window 900 to 1150 us, unchecked), every boundary transition
499.978 to 500.066 us after its mid-bit transition (window 400 to 650 us,
unchecked), the library receiver's 750 us rule met throughout; the
slave's answer started 20.17 ms after the request (window 20 to 800 ms);
the master reported a 25 ms answer as 400 ticks, exactly what the wire
showed. At the scaled rate (the together test): answers 20.40 ms after
their requests, the next request 100.35 ms after the answer (at least
100 ms).

### Weaknesses

- The OpenTherm v2.2 specification was not read: every figure from it,
  and its section numbers, are unchecked (above), including the bit-timing
  windows the tests use as limits.
- The one-second request rate is the host's to keep; the master does not
  retry.
- The slave knows no data ids: the host answers everything, including
  UNKNOWN-DATAID, and must answer within 750 ms.
- The current-loop and voltage interfaces are external; an interface with
  the other polarity changes `INV` and the RX levels.
- Neither program fits a 128-word quarter (the receive decoder alone is
  41 words, and both programs carry one), so each spills into the next
  thread's quarter, and the pair runs on threads 0 and 2 with threads 1
  and 3 stopped.
- The RTL ran a scaled bit time (below); the real 1000 bit/s ran on the
  model only.

`--strict`: `opentherm_master` 139 words, 5 deadline pairs, none
unbounded or infeasible, worst slack 156 clocks, no `.bounded`;
`opentherm_slave` 141 words, 5 pairs, worst slack 156 clocks, three
`.bounded` (the three `POP`s after `WAITB INQ_NE, T`); neither has a late
staged edge.

Reference: `tools/protomodels/opentherm.py` (the frame, the parity, model
master and boiler nodes, the figures not checked marked). Tests:
`tools/tests/test_fw_opentherm.py`: 11 on the model, all passing. A 34 ms
frame at the real rate is about 1.5 million clocks, so the RTL runs the
whole link on a scaled bit time, TICK 24 (a half-bit of 192 clocks), with
every time in the model nodes scaled with it, as the module docstring
says. On the RTL, 3 of 3 passed (412,000 clocks in all), no divergence
from the model: the master reading a READ-DATA of data id 0 answered by a
model boiler; the slave answering it from its host and rejecting a
request with odd parity; the master and the slave together on threads 0
and 2, two exchanges. Model only, with the reason in each mark: one
master exchange at the real rate on the 45.45 MHz clock (every half-bit
within 0.2 us of 500 us), parity and Manchester errors in the answer, the
800 ms time-out with the gap after it, coding errors in a request, and a
host that misses its 750 ms. PHY-GL-SDF candidate, not run on the
netlist: `test_master_reads_the_status_answer` (scaled tick, about 80,000
clocks: one request with computed parity out through the Manchester
encoder and one answer through the edge-timing decoder, on one thread).

## TI graphing-calculator link: tilink_node.loom

Written on 2026-12-18, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035). Nothing in Loom was built for
the link port of TI's graphing calculators (the 2.5 mm jack of the TI-82,
83, 84, 89 and their relatives, sometimes called D-BUS). It has two
open-drain lines, red (tip) and white (ring), pulled high, and no clock:
to send a bit the sender pulls one line low (red for a 0, white for a 1),
the receiver acknowledges by pulling the other, the sender lets go, the
receiver lets go. Every step waits for the other end; only time-outs
bound it. Bytes go least significant bit first, with no framing. Above
the bytes is a packet layer: machine id, command id, a 16-bit little
endian length, the data and a 16-bit checksum (the low 16 bits of the sum
of the data bytes), with commands such as RTS, VAR, CTS, DATA, ACK and
EOT; ACK, CTS, EOT and the checksum error carry no data.
First line 23:38 ET on 2026-12-18, assembled clean with `--strict` 23:41,
green on the model 23:44 (four scenarios) and on the RTL 23:49 (3 of 3);
after the guard below was added, nine on the model at 00:03 on
2026-12-19 and the RTL again 3 of 3 at 00:07.

Nearest relatives here: the Commodore serial bus (`cbm_iec_host`,
`cbm_iec_device`), also handshaked on open-drain lines but with a clock
line and timed bit phases, and Centronics (`centronics_host`,
`centronics_printer`), a strobe/acknowledge handshake on a parallel bus.
The TI link is the only fully self-timed one: there is no bit time at
all.

Sources: [G] T. Singer and R. Lievin, "TI Link Guide" (link_guide, the
tilp project), sections "Hardware Link Protocol" and "The Texas
Instruments Hardware Byte-Transfer Protocol" (the lines, the handshake,
which wire is a 0, LSB first, the abort of about 250 us, a maximum bit
time of 2 seconds, 16 to 50 kbit/s); [G83] the same guide, TI-83+ "Packet
formats" (layout, checksum, little endian, command and machine ids); [L]
libticables (tilibs commit 6dba390), `src/linux/link_par.cc` lines
118-251 (the handshake as code, both directions, and a 10 us inter-bit
delay after every bit) and `src/ticables.h` lines 52-53 (1.5 s time-out
per wait, 10 us delay); [P] libticalcs, `src/dbus_pkt.cc` lines 184-239
(a packet without data is four bytes with length 0; length 0 with data
means 65536) and 505-514 (the commands read with data).
`tools/protomodels/tilink.py` cites them by section and line. Unchecked:
no source gives a minimum time for any phase of a bit, nor a
calculator's own time-out ([G]'s 2 s and [L]'s 1.5 s are the computer
side's); the minimum release time a real calculator needs to see a line
go high is not stated anywhere read, nor which packets a calculator
answers with ACK (taken: every packet but ACK and the checksum error, as
the guide's TI-83+ transfer sequences show).

What it uses: two open-drain BIDIR pins (`OD_MASK`, built for I2C); the IN
pin group (built for parallel buses such as the HD44780's), so one `IN`
reads both lines at the same edge, which is how the receiver tells a 0
from a 1 and both-low from either; `WAITP` with the deadline time-out for
every wait on the partner, and `NOW` and `TD` read back as a time-out
test inside the two-line poll, which no single wait instruction can
express; `WAITB INQ_NE` against a reached deadline as a test, so an idle
node watches the host and the wire at once; the FIFOs; and the shift
register `SR`, unused otherwise, as a spare register for a packet's
command id. What the firmware does that no hardware does: the whole bit
handshake both ways, the time-outs, packet framing, the checksum and the
ACK or checksum-error answer.

### tilink_node.loom: one end

Thread 0, TIP = BIDIR0, RING = BIDIR1 (adjacent, TIP first). 212 words:
the main loop and the bit layer at 0x000-0x077 (120 words), the packet
layer and the send error path at 0x100-0x15B (92 words, thread 2's
quarter, so thread 2 must stay stopped). A second node runs in thread 1
with `.thread 1`, the spill at 0x180 and `--pin TIP=BIDIR2 --pin
RING=BIDIR3`; the two load together and use all four quarters. The same
program is either end: a computer's link cable or the calculator side.

The host first writes three words: `TICK_INT`; the time-out per bit in
ticks (1 to 32767); and the mode: bits 7:0 the machine id the node puts
on its answers, bit 8 packet mode, bits 15:9 GUARD, the ticks it keeps
both lines idle after each byte it receives (10 us is [L]'s inter-bit
delay). Then one word per byte to send, bit 8 set on the last byte of a
block; the node reports 0x40xx when the block's last byte xx went out.
Every byte received goes to `OUTQ` as 0x00xx. In packet mode the node
also frames what it receives: after a packet it reports 0x41cc (good: no
data, or the checksum matched; cc the command id) or 0x83cc (bad
checksum), and answers with its machine id, ACK 0x56 or checksum error
0x5A and length 0, except that it never answers an ACK or a 0x5A. Errors:
0x81xx, the partner did not acknowledge a bit of byte xx within the
time-out (lines released, the rest of the block dropped); 0x82nb,
receiving, the partner stopped after n bits (bits 3:0), or pulled both
lines (bit 4, the abort of [G]); the node then waits for both lines high.
A full `OUTQ` stalls the node between bytes, which holds the partner in
the handshake: nothing is lost if the host reads within the partner's
time-out.

Where the byte layer ends and the host's job begins: the firmware does
bits, bytes, time-outs, the framing and checking of received packets and
the ACK or checksum-error answer. The host builds the packets it sends
(header, data and checksum: the node sends bytes as given), resends after
a 0x5A, and runs the transfer sequences above the packets (RTS or VAR,
CTS, DATA, EOT; the variable headers; silent and manual transfers).

Timing. Nothing on the wire is timed except the time-outs. The time-out
is armed at the start of each bit and covers the whole bit ([G]'s maximum
bit time); with `TICK_INT` 45450 (1 ms at 45.45 MHz) a time-out of 2000
is [G]'s 2 s. Measured on the model at 45.45 MHz (`TICK_INT` 45, a
partner with [L]'s 10 us delay): as sender the node lets go 12 to 16
clocks after the acknowledge and starts the next bit 39 to 83 clocks
after the receiver lets go; as receiver it acknowledges 53 to 125 clocks
(1.2 to 2.8 us) after the sender pulls. Two Loom threads move 78 clocks a
bit inside a byte (0.58 Mbit/s) and a ten-byte packet in 11854 clocks
(0.31 Mbit/s); a calculator runs at 16 to 50 kbit/s ([G]), so it sets
the pace. Every bit on the wire, in every scenario, goes idle, one line,
both, the first line released, idle, the order of [G] and [L]
(`tilink.check` fails any other).

### Weaknesses

- The end of a bit is a released line going high, and the node looks at
  a line once a slot: a high shorter than 4 clocks (88 ns) can be missed.
  A partner that lets go of its acknowledge and pulls the same line again
  for its own first bit within that time makes the node time out on its
  last bit. [L] waits 10 us after every bit, so a computer never does;
  the node itself waits GUARD ticks after each byte it receives before it
  may answer, for the same reason. Found by the tests: the first model
  calculator turned round in one clock and hung the packet exchange.
- Polled, not interrupt-driven: the node sees a new bit within a poll of
  32 clocks (0.7 us), plus its own path; [G]'s calculators take tens of
  microseconds a bit, so this is far inside them.
- It never sends the abort (both lines low for about 250 us); it reports
  one it sees. A both-low inside a bit (a collision) is reported the same
  way.
- Half duplex, as the link is: if the host starts a send while the
  partner starts one, both ends take the other's first line for an
  acknowledge, as two calculators would. The host must wait for a reply
  before it sends.
- After a receive error the node waits for both lines high with no
  time-out; a partner that holds a line for ever keeps it there (the host
  resets the thread).
- The packet layer knows which commands carry data from a table of eight
  ([P] and [G83]); an unknown command with data is read as a four-byte
  packet and the rest as new packets. A data packet of length 0 (65536
  bytes, [P]) is followed but not tested (about 4 M clocks).
- The send side does not build packets or checksums; the host does.
- A calculator's own time-outs and minimum phase times are unchecked
  (above); the tests use a model calculator, not a real one.

`--strict`: no diagnostic, no deadline pair (the link is self-timed; the
one `WAITD` is a `WAITD 0` on a `TD` written by `CSRW`, the guard, which
the checker counts as no anchor), no `.bounded`, no `.staged_late`.

Reference: `tools/protomodels/tilink.py` (the bus with both lines and who
pulls them, a model calculator or computer with acknowledge, hold and
inter-bit delays, a packet layer that answers ACK or 0x5A, a hang and a
quit, and the wire checker). Tests: `tools/tests/test_fw_tilink.py`,
every scenario at 45.45 MHz (22 ns a clock) with a 45-clock tick (0.99
us) unless named: 9 tests on the model (8 scenarios and the
`--strict` check), all passing; on the RTL 3 of 3 passed (about 333,000
clocks in all, no divergence from the model): bytes both ways with a
model calculator (0x00, 0xFF and mixed bytes, so both lines lead), a
partner that stops answering (the time-out held 100 ticks, the block's
rest dropped), and two Loom threads exchanging a good and a bad DATA
packet with ACK and 0x5A answers. Model only, with the reason in each
mark: a slow partner (200 us acknowledge, 150 us holds, 100 us gaps,
every delay checked on the wire), packets with a model TI-83+ (RTS, CTS,
DATA good and bad, every answer at least GUARD after the bit it answers),
a partner that stops sending (0x8204, then the next sender is heard), the
abort, and the time-out on a 1 ms tick. The RTL runs the real link, not
a scaled one: a self-timed link has no rate to scale; only the time-outs
are short (100 ticks of 0.99 us instead of [G]'s 2 s, which changes when
a time-out fires, not what it does). PHY-GL-SDF candidate, not run on
the netlist: `test_tilink_two_loom_threads_exchange_packets` (both
directions, both lines leading, the packet layer, the ACK and the
checksum-error answer, about 155,000 clocks on the RTL).

## AS-Interface: asi_master.loom and asi_slave.loom

Written on 2026-12-19, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). AS-Interface (AS-i, EN 50295 /
IEC 62026-2) is the actuator-sensor bus: a master polls up to 31 slaves
(62 with A/B addressing) on an unshielded two-wire cable that also carries
their power, about every 5 ms. A bit is 6 us (166.7 kbit/s). On the cable
every transition of a Manchester-II signal becomes a current pulse
(alternating pulse modulation); at the logic side of an AS-i modem (an
ASI4U or SAP5 in master mode, for example) it is the Manchester-II signal
itself: idle high, a falling transition in the middle of a 0, a rising one
in the middle of a 1. A master request is 14 bits (start 0, control bit,
5-bit address, 5-bit information, even parity, end 1), a slave answer 7
(start, 4 data bits, parity, end). Loom drives and reads the modem's logic
side; the analog side (pulse shaping, the powered cable, the slave's
supply) is the modem's. Nothing in Loom was built for AS-i.
`asi_master`: first line 00:19 ET on 2026-12-19, assembled clean with
`--strict` 00:20; `asi_slave`: first line 00:20, clean 00:21; both green
on the model 00:27 and on the RTL 00:32.

Hardware used, and what it was built for: the bit engine's Manchester
encoder and decoder (slice A, `ENC = 2`, built for the 2 Mbit/s
Manchester loopback): IEEE 802.3's Manchester is AS-i's Manchester-II, so
`SHO` sends a whole request from one load of SR and `SHI` reads each bit
from two samples and flags a bit with no mid-bit transition (`T`); `INV`
turns it into the modem's active-high pin polarity, so that a chip in
reset leaves the line idle. The fractional tick (built for UART baud
rates) makes the 1.5 us quarter-bit tick at 45.45 MHz; the `TICK_INT`
write-back that clears the tick accumulator (SEMANTICS 4) hard-synchronises
the receiver to the first edge of a telegram, as `manchester_loopback`
does; the proved deadline schedule places every edge and every sample;
timed `WAITE` gives the answer window and the length check; `PAR` (an M1
ALU instruction) gives the parity; `WAITB INQ_NE` and `OUTQ_NF` with a
reached deadline (built for the FIFOs) let the slave take a new setting
and report without ever blocking.

What the firmware does that no hardware does: the start and end bits and
the even parity on both sides, the address match and the data exchange
decode, the answer window (a master pause of up to 10 bit times), the
length check (the bit time after an end bit must be quiet, as the ASI4U's
receiver checks), the 3-bit-time master pause before the slave's answer,
the slave pause before the next request, the wait for a quiet line after
a bad telegram, and the result and report words.

### asi_master.loom: the master

Thread 0, TX = OUT0, RX = IN0. The host queues one word per request, bits
10:0 = CB, A4..A0, I4..I0 (a data exchange to slave a with outputs d is
(a << 5) | d); the firmware adds ST, PB and EB. The request goes out from
one load of SR, one `SHO` a slot after each half-bit's tick. The master
then waits until 44 ticks (66 us) after the end of the request's end bit
for the middle of the answer's start bit (a pause of 10 bit times puts it
at 42), restarts its tick grid on that edge, samples the six remaining
bits a quarter bit either side of their middles, checks that the next bit
time is quiet, the end bit is 1 and the parity even, and reports two
words: the status (bits 3:0 the answer's data, bit 4 its parity bit, bit 8
PARITY, bit 9 MANCH, bit 10 NONE) and the delay from the end of the
request to the middle of the answer's start bit in ticks (the master
pause is the delay less 2 ticks). A request the host queued in time goes
7 ticks (10.5 us) after the end of the answer, inside the slave pause of
1.5 to 2 bit times; after a bad answer the master first waits for 8 quiet
ticks. 101 words, 0x000 to 0x064.

### asi_slave.loom: one slave

Thread 0 alone, or thread 2 beside the master (OUT1, IN1, from 0x100).
The host's first word (bits 8:4 the address, 3:0 the input bits) starts
it; a later word is taken after the next valid request, before the answer
is made. Every request is received as the master's answer is, checked
(Manchester, end bit, the quiet bit time after it, parity) and reported in
one word: bits 10:0 CB, A4..A0, I4..I0, bit 13 ANSWERED, bit 14 PARITY,
bit 15 MANCH. A valid data exchange (CB = 0, I4 = 0) to its address is
answered with the input bits and their parity, the answer's start bit 12
ticks (3 bit times, 18 us) after the end of the request: inside the
master pause, and after the three quiet bit times that a slave not yet
synchronised checks. A report that finds OUTQ full is dropped rather than
block the receiver. 95 words. Master and slave together leave threads 1
and 3 free; neither spills, and neither uses data memory.

### Clocks and timing

At the signed-off 45.45 MHz the host writes `TICK_INT` 68, `TICK_FRAC` 45
(68.176 clocks, a tick of 1.50002 us, a bit of 272.7 clocks): the real
AS-i rate. A whole exchange is about 7,000 clocks, so every scenario runs
at the real rate on the RTL too; no scaled bit time is needed. The
deadline pairs are proved for ticks of 68 clocks or more.

Measured on the pins by the model at 45.45 MHz, against the ASI4U windows
(the RTL scenarios check the same windows): every edge of every request
and answer the chip sent lay within -0.08 / +0.07 us of its multiple of
3 us (window -0.875 / +1.5 us); a request's first to last edge 77.98 to
78.06 us (78), an answer's 36.00 us (36); the master pause of the chip
slave 18.39 to 18.44 us (3 to 10 bit times, 18 to 60 us, unchecked; the
0.4 us is the receiver's restart lag); the slave pause of the chip master
11.00 us (about 9 to 12 us); the master's delay word read 14 ticks (21 us)
for an answer whose start bit began 18 us after the request.

### Sources

The standard and the AS-International Complete Specification are not
free; no figure was read in them and none of their section numbers is
cited. Read: the IDT ASI4U / ASI4U-E / ASI4U-F data sheet (26 January
2016, renesas.com) section 4.12.1 (the receiver's checks: pulses at
multiples of 3 us after the first within -0.875 / +1.5 us, the end pulse
at 78 us in a request and 36 us in an answer, the length check), section
4.12.2 (the logic-side Manchester-II and its -1.0 / +2.0 us mid-bit
window), Table 3.2 (the fields of the request and the answer), Tables 4.6
and 4.21 (pin polarity); the IDT SAP5 data sheet (the same length rule);
the Lenze E84DGFCA AS-i manual section 7.1 (6 us bit, 14 and 7 bits, a
master pause of typically 16 us for a synchronised slave, a slave pause of
about 9 to 12 us); Wikipedia's AS-Interface article (5 ms for 31 slaves).
Unchecked: the master pause of 3 to 10 bit times (no open source gave it;
its lower end agrees with the ASI4U's length check for a slave that is not
yet synchronised, and the Lenze typical 16 us is under it), and that the
field order of Table 3.2 (a field list, not a timing diagram) is the order
on the wire. Also open: whether the slave pause is measured from the end
of the answer's end bit (as here) or from its last edge, and whether a
master modem's receive output repeats the master's own request (the
master listens only from the end of its request, so an echo delayed by
less than a half-bit does no harm).

### Weaknesses

- The master polls nothing by itself: the host gives every request, so
  the cycle, the list of slaves, repeats and the management phases are
  the host's.
- The receivers sample each bit at its quarter points rather than check
  every pulse's timing as the ASI4U does (the master modem's receive
  output is re-synchronised, which is what makes sampling enough).
- The slave answers only data exchange: write parameter (a real slave
  echoes its parameter), the addressing, reset, ID and status calls and
  A/B addressing are not done, and it has no watchdog.
- A slave report that finds OUTQ full is dropped.
- The programs use the modem's active-high pin setting; a board using the
  A2SI-compatible active-low default changes `INV`, the idle `SETP` and
  the receive edge.

`--strict`: `asi_master` 101 words, 8 deadline pairs, none unbounded or
infeasible, worst slack 124 clocks, no `.bounded`; `asi_slave` 95 words,
9 pairs, worst slack 124 clocks, two `.bounded` (the `POP` after
`WAITB INQ_NE, T` and the `PUSH` after `WAITB OUTQ_NF, T`); no late staged
edge in either.

Reference: `tools/protomodels/asi.py`. Tests: `tools/tests/test_fw_asi.py`,
10 on the model, all at the real rate and all passing. On the RTL 3 of 3
passed (242,585 clocks in all), no divergence from the model:
`test_master_exchange_parity_and_no_answer` (a good exchange with the next
request queued, a parity error, no answer), `test_slave_answers_and_rejects`
(an answer, a parity error, a Manchester error, another address, a write
parameter, new input bits) and `test_master_and_slave_together` (thread 0
and thread 2, three requests, one to an absent slave). Model only, with
the reason in each mark: the master's Manchester and length errors, the
answer window's edge at 10 and 11 bit times, and the slave's length and
end-bit errors. PHY-GL-SDF candidate, not run on the netlist:
`test_master_exchange_parity_and_no_answer` (the real rate, 65,620 clocks
on the RTL).

## PlayStation controller: psx_pad.loom and psx_host.loom

Written on 2026-12-19, after the hardware was complete (D-032), for a
protocol Loom was not designed for (D-035): no design document names the
PlayStation controller port. It is a synchronous serial link with five
lines: ATT (select, active low), CLK (about 250 kHz, idle high) and CMD
from the console; DAT and /ACK from the pad, both open drain with the
pull-ups on the console side. Bytes go least significant bit first; each
end changes its data line on the falling clock edge and the other samples
it on the following rise. After every byte but the last the pad pulls
/ACK low for at least 2 us to ask for the next one; a console that sees
no /ACK within 100 us of the last clock pulse decides there is no pad. A
read is 01h (the controller's address; the pad answers nothing), 42h
(read; the pad answers its ID, 41h digital or 73h analog), then 5Ah and
the two button bytes, 0 = pressed, and in analog mode four stick bytes.
`psx_pad`: first line 00:20 ET on 2026-12-19, assembled clean with
`--strict` 00:22, green on both backends 00:53; `psx_host`: first line
00:23, assembled clean 00:24, green on both backends 00:53.

Why it is its own protocol and not SPI (`spi_master.loom`,
`spi_slave.loom`): the bytes are LSB first with the clock idle high, but
what makes the link is the handshake between bytes, the pad's /ACK pulse:
it has a delay and a width the console checks, it is missing after the
last byte, and its absence is how a console finds an empty port. The
frame's length comes from the pad's own ID byte. Nor is it the SNES link
(`snes_pad.loom`): that is a shift register with a latch and no answer
from the console's side.

Hardware it borrows: the M2 core (pins, deadlines on a tick, `INQ` and
`OUTQ`, `WAITP` with a time-out, `WAITB INQ_NE` as a test on a reached
deadline), the open-drain pin mode (`OD_MASK`, built for I2C) for the
pad's DAT and /ACK, the deadline-latched pin write (`SETP ... D`, built
for the serial transmitters' exact edges) for the console's ATT and CLK,
the bit engine's shift register in manual mode (`SHI`, built for the
synchronous serial programs) as the sampler on both sides, and `OUT`
with a one-pin group to shift a byte onto CMD and DAT. In a PlayStation
the console side is the SIO0 serial port with an /ACK interrupt and the
pad is a small microcontroller. No hardware in Loom knows this link: the
address and command checks, the /ACK pulse and its timing, the frame
length from the ID, the time-out, and the reply are all firmware.

### psx_pad.loom: the controller

Thread 1. Pins: DAT on BIDIR0 and /ACK on BIDIR1, both open drain
(`OD_MASK` bits 0 and 1, set by a read-modify-write and read back); ATT
on IN2, CLK on IN3, CMD on IN4. 115 words at 0x080-0x0F2. Tick 1.000 us,
set by the program (`TICK_INT` 45, `TICK_FRAC` 115). It keeps no
schedule: every CLK level is waited for in one-tick pieces, and between
pieces it looks at ATT, so a console that deselects it in the middle of a
byte is noticed within about a microsecond. On ATT low it lets the
address byte go by with DAT released; only 01h selects it (a memory
card's 81h does not). It answers 41h or 73h while it reads the command;
only 42h is answered further. Each fall puts the next reply bit on DAT
(`OUT` of bit 0, then `SHRI`), each rise samples CMD (`SHI`). After a
byte it lets DAT go (nothing samples it between bytes), waits 4 ticks
and pulls /ACK low, and lets it go 3 ticks later or at the console's next
fall, whichever is first. After the last byte (the fifth, or the ninth in
analog mode) it sends no /ACK. Host words: `INQ[1]`, a record taken
between frames: 0x0000 and the buttons (digital, ID 5A41h), or 0x0001,
the buttons and the two sticks (analog, ID 5A73h), buttons 1 = pressed in
psx-spx's bit layout, sent inverted as the wire wants. Nothing to `OUTQ`.

### psx_host.loom: the console

Thread 0. Pins: ATT on OUT0, CLK on OUT1, CMD on OUT2, push-pull and high
at start; DAT on IN0 and /ACK on IN1 (the board pulls them up). 93 words
at 0x000-0x05C. Tick 0.500 us, set by the program (`TICK_INT` 22,
`TICK_FRAC` 186). A host word 0x8000 runs one read: ATT falls (a staged
edge), 50 us later the first CLK fall, then each bit H ticks low and H
ticks high (H = 4, 250 kHz, after reset; 0x4000 | H sets 2 to 63, 500 kHz
to 7.9 kHz), every CLK edge staged on its tick, CMD put out with `OUT`
just after the fall and DAT sampled by `SHI` just after the rise. After
every byte but the last it waits up to 99 us for /ACK low and as long for
/ACK high, pushes the byte, and starts the next byte 2 us after the
release. The frame is 3 + 2n bytes, n from the pad's ID. Reply: one word
a byte on `OUTQ[0]`, the byte in bits 7:0, bit 8 on the last, bit 15 on
a byte after which no /ACK came (the frame ends there with ATT high;
0x80FF alone means no pad).

**Together.** The console on thread 0, the controller on thread 1, wired
by the board (OUT0 to IN2, OUT1 to IN3, OUT2 to IN4, BIDIR0 to IN0,
BIDIR1 to IN1; pull-ups on BIDIR0 and BIDIR1). 208 words in quarters 0
and 1. Only the controller sets `OD_MASK`.

### Clocks and timing

Every scenario runs at 45.45 MHz (22 ns a clock) and the real rate: a
read frame is about 0.3 ms, cheap enough for the RTL. Measured on the
pins by the model against the sources (the RTL scenarios check the same
bands): the console's CLK halves 1.98 to 2.00 us (2 us, about 250 kHz);
ATT to the first fall 50.01 us (50 us, PsxNewLib); CMD changes 0.13 to
0.20 us after the fall (out on the fall); ATT rises 3.0 to 3.5 us after
the last rise; with no pad ATT rises 99.8 us after the address byte's
last rise (100 us). The controller's DAT changes 0.29 to 0.46 us after
the fall (out on the fall; 1.5 us of set-up before the rise at 250 kHz);
/ACK falls 4.36 to 5.02 us after the byte's last rise (after the 2 to
3 us blanking, well inside 100 us; no source gives a figure) and is
2.90 us wide (at least 2 us; "around 100 clk cycles", 2.95 us); no /ACK
after the last byte.

### Sources

Sony published no specification; both sources are secondary. The Nocash
PSX specifications (psx-spx), chapter "Controllers and Memory Cards":
"Controller and Memory Card Signals" (LSB first, about 250 kHz, CPOL=1,
out on the fall and sampled on the rise, /ACK at least 2 us, none after
the last byte, the kernel's 100 us time-out and 2 to 3 us blanking,
devices wait for the address), "Controllers - Communication Sequence"
(the frame, the ID's low nibble as the number of halfwords that follow,
0 meaning 16), "Standard Controllers" (the button bits and the analog
bytes) and the Mouse section ("around 100 clk cycles" of /ACK, 2.95 us);
and PsxNewLib, an open driver that ignores /ACK (`src/PsxControllerBitBang.h`
line 9, 50 us from ATT to the first clock; line 16, a 40 us clock period;
lines 52 to 74, the bit loop; `src/PsxNewLib.h` line 43, 50 us between
bytes; line 165, the poll command; lines 75 to 91, the button bits).
`tools/protomodels/psx.py` cites them figure by figure. Unchecked, and
marked so in the model: the pad's /ACK delay (no source gives one; the
model uses 4 us, after the blanking), the console's gap from /ACK to the
next byte (10 us in the model; not found), the pad's DAT delay, and the
2 us the checker allows a pad to let DAT go after ATT rises. What a
digital pad does with a command other than 42h is not in the sources
read; the program's reading is no /ACK after the command byte.

### Weaknesses

- Neither source is Sony's; psx-spx is a reverse-engineered reference
  and PsxNewLib an open driver that ignores /ACK. The pad's /ACK delay
  has no source (unchecked), only the window it must fall in.
- The controller answers only the read command 42h. The DualShock's
  configuration commands (43h config mode, 44h analog on/off, 45h, 4Dh
  rumble) are not done: analog mode is chosen by the host word, as the
  pad's ANALOG button would, and the console's rumble bytes are ignored.
  Any other command ends the pad's part of the frame with no /ACK, which
  a console reads as a digital pad that does not know the command.
- The controller follows CLK in software: DAT changes up to about 0.6 us
  after the fall, so it works up to about 700 kHz (tested at 667 kHz). A
  console that clocks the next byte less than 2 us after the /ACK fall
  gets the pulse cut at that byte's first fall, shorter than psx-spx's
  2 us (tested: no bit is lost; the checker reports the widths).
- While ATT is low the controller does not look at `INQ`: new buttons are
  taken between frames (the kernel polls once a video frame).
- The console program clocks the next byte only after the pad has let
  /ACK go (2 us after), which costs a few microseconds a byte and suits
  every pad; it takes an /ACK at once, where the kernel ignores one in
  the first 2 to 3 us. It sends only the read; the multitap, the memory
  card and the configuration commands are not done.

`--strict`: `psx_pad` 115 words, no deadline pair (every wait is on the
console), no `.bounded`; `psx_host` 93 words, 13 deadline pairs, none
unbounded or infeasible, worst slack 6 clocks, no `.bounded`, no late
staged edge.

Reference: `tools/protomodels/psx.py` (a model console, a model pad, the
five wires, and `psx.check`, which decodes every frame from the five
lines and fails any edge outside the sources' windows). Tests:
`tools/tests/test_fw_psx.py`, 9 on the model (8 scenarios and the
`--strict` check), all passing. On the RTL 4 of 4 passed (4.92 ms
simulated), no divergence from the model: the controller against a model
console (two reads and a memory-card address, every edge checked); the
console against a model pad; the console with no pad (the time-out); and
both programs on two threads, analog then digital. Model only, with the
reason in each mark: a console that does not wait for the /ACK release;
the 43h command, a frame cut short and a 667 kHz console; the console at
500 kHz and 7.9 kHz; a pad that stops acknowledging.
PHY-GL-SDF candidate, not run on the netlist:
`test_psx_host_and_pad_on_two_loom_threads` (both programs, an analog and
a digital read, every edge of both sides checked; 1.91 ms simulated on
the RTL).

## Pulse dialing: pulse_dial_tx.loom and pulse_dial_rx.loom

Written on 2026-12-19, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). A rotary telephone dials by
breaking the line's loop: digit n is n breaks, 0 is ten, at about 10 a
second with the loop open for about 60 % of each period (66 % in the UK
and much of Europe), and a pause of several hundred milliseconds between
digits. The exchange, or a line interface, counts the breaks, rejects any
too short or too long to be a dial pulse, and ends a digit on the pause.
Loom works at logic level: one output that opens the loop through a relay
or a transistor, and one input from a loop-current detector. Nothing in
Loom was built for pulse dialing. `pulse_dial_tx`: first line 00:47 ET on
2026-12-19, assembled clean with `--strict` 00:52, green on the model
01:08, on the RTL 01:09. `pulse_dial_rx`: first line 00:54, assembled
clean 00:57, green on the model 01:08, on the RTL 01:09.

Hardware used, and what it was built for: the per-thread tick (built for
UART baud rates) as a 1 ms time base, exact at 45.45 MHz; the proved
deadline schedule (`WAITD 1` every tick); the deadline-latched pin write
(`SETP ... D`, D-016, built so that UART and SPI edges land on the exact
tick) for every break and make edge; the input synchroniser and `JP` for
the loop-current samples; the FIFOs with `WAITB` for the digits in and the
reports out. Both programs use only the M2 core.

What the firmware does that no hardware does: the digit-to-pulse mapping,
the break, make and pause timing, the host's timing words (sender); the
debounce, the measurement of each break, the acceptance window, the end of
a digit on the pause, the flags and the report (receiver).

### pulse_dial_tx.loom: the dial

Thread 0, BRK = OUT0. The host queues one word per digit (0x0000 | d: 1
to 9 breaks that many times, 0 ten times, 10 to 15 that many) and, at any
point, timing words: 0x4000 | n the break, 0x8000 | n the make between
breaks, 0xC000 | n the pause after a digit, each n ticks (1 to 16383).
The defaults are 60, 40 and 750 ticks: at 1 ms a tick, 10 pulses a second
at 60/40 with a 750 ms pause. Every edge is a staged write that lands on
its tick, so a break is exactly its count of ticks and so are the make and
the pause; a digit's first break starts when the pause has run and the
digit is queued. The digit word is pushed back to OUTQ when its last break
ends. Timing words are read between digits in queue order, each adding
one tick to the pause it is read in; a pause of 1 tick is 2. A chip in
reset or halted leaves the loop made, as a dial at rest does; the hook
switch is the board's. 61 words.

### pulse_dial_rx.loom: the exchange's side

Thread 0 alone, or thread 1 beside the sender (with its own LOOP pin; the
test wires the sender's BRK through a model loop to the receiver's LOOP).
One sample a tick. A new level counts after 5 samples in a row (contact
bounce and glitches shorter than that are ignored either way) and is
dated from the first of them. A break of 30 to 130 ms is a dial pulse and
is counted; 5 to 29 ms sets SHORT and 131 ms or more sets LONG, and
neither is counted. A make of 200 ms ends the digit: one OUTQ word, bits
7:0 the breaks counted (stopping at 63), bit 8 SHORT, bit 9 LONG, bit 10
LOST (an earlier word was dropped because OUTQ was full). A digit is good
with bits 10:8 clear and a count of 1 to 10 (10 is the digit 0). A loop
held open longer than a break (on hook, or a hook flash) reads as a count
of 0 with LONG when it closes. 57 words. The sender and the receiver
together take 118 words in two quarters.

### Clocks and timing

Both programs count ticks of 1 ms; the host sets `TICK_INT` 45450 on each
thread at the signed-off 45.45 MHz (exact; 50000 at 50 MHz). The deadline
pairs are proved for ticks of 80 clocks or more. Measured on the pins on
the model at 45.45 MHz: a break of the default 60 ms was 2,727,000 clocks,
60.000 ms exactly (CEPT Table 2 at 10 pulses a second: 45 to 71 ms; 60 %
of the 100 ms period, inside 2.2 (b)'s 58 to 66 %). At the scaled rate (80
clocks a tick, RTL and model) every break, make and pause was exactly its
count of ticks, with no clock of dither, because every edge is a staged
write: 60/40 ms at the defaults with a 750 ms pause (inside 2.2 (b) and
Table 2, and longer than DAHDI's 250 ms digit end); 83/42 ms (8.000
pulses a second, 66.4 %, inside the UK's unchecked 7 to 12 and 63 to
72 %, and Table 2's 45 to 96.5 ms interpolated at 8); 50/33 ms (12.05
pulses a second, 60.2 %, inside Table 2's 45 to 52 ms at 12). The
receiver's windows, measured on the model by sweeping one break in 1 ms
steps, with and without 2.5 ms of chatter at both ends: 4 ms or less
ignored, 5 to 29 ms SHORT, 30 to 130 ms counted, 131 ms or more LONG,
exactly the constants; CEPT Table 3 asks 35 to 122 ms accepted and under
25 ms rejected, so the window holds 5 ms of margin below and 8 ms above.
Dials at 8, 10 and 12 pulses a second at 60/40 and 66/33 (breaks 50 to
83 ms, makes 28 to 50 ms) were all read without a flag.

### Sources

Read: CEPT Recommendation T/CS 49-02 (1979, revised 1982 and 1984;
edition of 15 May 1986), "System L1 decadic pulsing interregister
signalling", free from ETSI. It is written for dial pulses carried
between a PABX and the network as tone-on pulses, but its limits are on
the break periods of the dial pulses: section 2.1 (the inter-digit pause
is not specified and is agreed between the parties); 2.2 and Table 2,
sending (break 45 to 112 ms at 7 pulses a second, 45 to 81 at 9, 45 to 61
at 11, 45 to 52 at 12; digits made in a PABX at 10 +- 0.5 pulses a second
with a 60 to 68 % break, or 10 +- 1 with 58 to 66 %); 2.3 and Table 3,
detecting (breaks of 35 to 122 ms at 7, 35 to 91 at 9, 35 to 71 at 11 and
35 to 62 at 12 shall be accepted, adjacent pulses may differ, breaks
under 25 ms shall not be accepted; the persistence time before a level is
recognised is not given). The tables have four columns; between them the
model interpolates the maximum linearly, which is the author's reading.
Read: the Linux DAHDI driver (github.com/asterisk/dahdi-linux, master),
an open-source exchange-side implementation: `include/dahdi/kernel.h`
lines 664 to 666 (sender defaults: 50 ms break, 50 ms make, 750 ms after
a digit) and 668 to 676 (a break is counted if 15 to 200 ms; the digit
timer is 200 + 50); `drivers/dahdi/dahdi-base.c` lines 3813 to 3818 (0 is
ten breaks), 8544 to 8556 (a break is measured when the loop closes and
counted inside the window; longer is a flash) and 10204 to 10223 (the
digit ends when the timer runs out; 10 breaks are 0, 11 and 12 are * and
#). That the timer counts milliseconds is a reading of the receive path,
unchecked. Unchecked, from Wikipedia's "Pulse dialing" (a secondary
source): 10 pulses a second in most systems, the Bell System's 9.5 to
10.5 for dials and 8 to 11 for switches, the UK Post Office's 10 pulses a
second (7 to 12) with a 66 % break (63 to 72 %). Unchecked: the US 60/40
ratio, and any figure for a dial contact's bounce (the model's 2.5 ms of
chatter is a deliberately harsh choice). No free primary source for the
subscriber-line figures of a national network was read; the inter-digit
pause has no figure in any source read, so the sender takes DAHDI's
750 ms as its default and the receiver ends a digit on a 200 ms make
(above the longest make Table 3 allows, about 108 ms at 7 pulses a second
with a 35 ms break, and below DAHDI's 250 ms).

### Weaknesses

- No free primary source for the subscriber line itself was read: CEPT
  T/CS 49-02 sets the break limits for decadic pulsing carried between a
  PABX and the network, and the UK and US figures are from Wikipedia or
  recollection, unchecked. No source read gives an inter-digit pause or
  a dial's bounce.
- Every length the receiver measures is known to 1 ms (one sample a
  tick), and its windows are constants of the source, not set by the host.
- The receiver does not detect hanging up while it happens: a long break
  is reported as LONG with a count of 0 when the loop closes again.
- A report can be dropped if the host leaves OUTQ full for four digits;
  the next report then carries LOST.
- The sender drives one logic pin: the relay or transistor, the hook
  switch and the line current are the board's, and it cannot see whether
  the exchange counted its breaks. Timing words are read only between
  digits, each adding a tick to the pause it is read in.
- The RTL ran a scaled tick (80 clocks for 1 ms); the real tick ran on
  the model only, for one break.

`--strict`: `pulse_dial_tx` 61 words, 20 deadline pairs, none unbounded or
infeasible, worst slack 12 clocks, two `.bounded` (the `POP` after
`WAITB INQ_NE, T` and the `PUSH` after `WAITB OUTQ_NF, T`), no late staged
edge; `pulse_dial_rx` 57 words, 5 pairs, worst slack 4 clocks, one
`.bounded` (the `PUSH` after `WAITB OUTQ_NF, T`). Together 118 words on
threads 0 and 1, each in its own quarter.

Reference: `tools/protomodels/pulse_dial.py` (CEPT's tables and limits,
DAHDI's figures, a model dial with a settable rate, ratio and contact
bounce, the loop and its detector, the train analysis, a reference
receiver; the figures not checked marked). Tests:
`tools/tests/test_fw_pulse_dial.py`: 14 on the model, all passing. One
dial pulse at the real rate is 4.5 million clocks, so the RTL runs at a
scaled tick of 80 clocks for 1 ms, with every time in the model dial
scaled with it, as the module docstring says. On the RTL, 3 of 3 passed
(about 378,000 clocks in all, image loads included), no divergence from
the model: the sender dialing 3 1 into the receiver on thread 1 over the
loop; the receiver reading 3 1 from a bouncing dial at 12 pulses a second,
66/33; the receiver flagging a 15 ms break SHORT, a 160 ms break LONG and
ignoring a 3 ms one. Model only, with the reason in each mark: one break
at the real 1 ms tick on the 45.45 MHz clock, the sender at 8, 10 and 12
pulses a second, the receiver at 8, 10 and 12 pulses a second at 60/40
and 66/33, and the on-hook and full-OUTQ flags.
PHY-GL-SDF candidate, not run on the netlist:
`test_receiver_reads_a_bouncing_dial` (about 92,000
clocks: the synchroniser, the debounce through 2.5 ms of chatter, the
break window and a FIFO report, on one thread).
