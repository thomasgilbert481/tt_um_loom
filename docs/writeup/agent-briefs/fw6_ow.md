# Brief fw6_ow: 1-Wire master and device (D-035)

Read `C:\Users\Thoma\asic\.loom_agent_scratch\fw6_common\COMMON.md` first and
follow it: the rules, the environment, the bar and the framing are there.

- Worktree: `C:\Users\Thoma\asic\tt_um_loom_fw6_ow` (branch `fw6-ow`).
- Scratch: `C:\Users\Thoma\asic\.loom_agent_scratch\fw6_ow\`.
- Build directory: `/home/homa/loom_fw6_ow_build`. Test module:
  `tools/tests/test_fw_onewire.py`.

Nothing in Loom was designed for 1-Wire: one wire carries both directions,
the master times every bit slot, and a device has to answer inside a few
microseconds of the master's falling edge. What Loom has that fits: open-drain
BIDIR pins (built for I2C), the timed waits and deadlines, and the CRC unit
(used so far for CAN and USB), which can carry Maxim's CRC-8.

Examples to read: `firmware/i2c_master.loom` (open drain on BIDIR, timed
waits), `firmware/i2c_slave_eeprom.loom` (a target role that reacts to the
master's edges), `firmware/can_loopback.loom` (the CRC unit, two threads),
`tools/protomodels/i2c.py` and `i2c_master.py` (wired-AND bus models),
`tools/tests/test_fw_i2c.py` and `test_fw_i2c_slave.py`.

## Steps

- **O1** `PROGRESS.md` (COMMON.md says how).
- **O2** `firmware/onewire_master.loom`: a standard-speed 1-Wire master on
  one BIDIR pin in open-drain mode (the board's pull-up, 4.7 kOhm typical).
  Timing from Maxim's application note 126, standard speed (reset low
  480 us, presence sampled 70 us after release, write-1 low 6 us, write-0
  low 60 us, read slot low 6 us and sampled 9 us after release, the
  recovery times it gives), at 50 MHz. Say whether the program sets its own
  tick (as `ws2812` does) or the host does, and why. Host interface through
  INQ/OUTQ, documented in the header: reset (answers presence or not),
  write bytes, read bytes, and SEARCH ROM in firmware (Maxim application
  note 187's algorithm) returning each 64-bit ROM ID to OUTQ in turn with an
  end marker. Each ROM ID's CRC-8 (x^8 + x^5 + x^4 + 1, as Maxim defines it)
  is checked on the CRC unit and reported in a status word.
- **O3** `firmware/onewire_device.loom`: Loom as a DS18B20-style device on
  one open-drain BIDIR pin. The host gives the 64-bit ROM ID (family code
  0x28) and the scratchpad at start. Presence pulse; READ ROM, MATCH ROM
  (silent when the ID is not its own), SKIP ROM, SEARCH ROM (both bits, then
  follow the master's choice and drop out when it differs), READ SCRATCHPAD
  answering 9 bytes whose last is the CRC-8 the program computes on the CRC
  unit, WRITE SCRATCHPAD passing the 3 bytes to the host through OUTQ.
  Device-side timing per the DS18B20 datasheet (wait 15 to 60 us, then a
  presence pulse of 60 to 240 us; sample the master's write slots 15 to
  60 us after its falling edge; in a read slot drive a 0 within 15 us of the
  falling edge and release it before the slot ends).
- **O4** `tools/protomodels/onewire.py`, from AN126, AN187 and the DS18B20
  datasheet, not from your firmware: a 1-Wire bus (wired-AND, pull-up,
  open-drain drivers) with DS18B20 device models (any number, each with its
  own ROM and scratchpad) for testing the master, and a master model (AN126
  timing, AN187 search) for testing Loom's device.
- **O5** `tools/tests/test_fw_onewire.py` on both backends. Master: no
  device (no presence), one device (READ ROM, CRC good), SEARCH with 1, 2, 3
  and 8 devices (every ID found, in AN187's order), a device with a
  corrupted ROM CRC reported, READ SCRATCHPAD with its CRC checked. Device:
  the model master's READ ROM, MATCH ROM to it and to another ID (stays
  silent), SEARCH finding it among model devices, READ SCRATCHPAD and its
  CRC, WRITE SCRATCHPAD reaching the host. Together: master on thread 0 and
  device on thread 1, each on its own BIDIR pin, the two pins wired together
  by the bench as one bus; the master finds the device and reads its
  scratchpad. Measure every slot's timing from the pin edges and check it
  against AN126 and the datasheet windows. Add the module to MODULES in
  `test/test_fw.py`.
- **O6** `FW_README.md` (rows: pins, words, `.tick` proved, worst slack,
  rates tested; a section per program in the style of the existing ones;
  the PHY-GL-SDF candidate) and `QUESTIONS.md`.
- **O7** Green, as COMMON.md says.
- **O8** PROGRESS.md summary, as COMMON.md says.
