# Brief fw7_dshot: DShot600 transmitter and telemetry receiver (D-035)

Read `C:\Users\Thoma\asic\.loom_agent_scratch\fw7_common\COMMON.md` first and
follow it: the rules, the environment, the bar and the framing are there.

- Worktree: `C:\Users\Thoma\asic\tt_um_loom_fw7_dshot` (branch `fw7-dshot`).
- Scratch: `C:\Users\Thoma\asic\.loom_agent_scratch\fw7_dshot\`.
- Build directory: `/home/homa/loom_fw7_dshot_build`. Test module:
  `tools/tests/test_fw_dshot.py`.

DShot is the digital protocol flight controllers use to command drone
motor ESCs. Nothing in Loom was built for it. A frame is 16 bits, MSB
first: an 11-bit throttle value (0 disarm, 1 to 47 special commands, 48 to
2047 throttle), a telemetry-request bit and a 4-bit checksum (the XOR of
the three nibbles above it). Each bit is a fixed period with a high pulse
whose width says 0 or 1; at DShot600 the period is 1.67 us, about 1.25 us
high for a 1 and 0.625 us for a 0. Bidirectional DShot inverts the line,
inverts the checksum, and the ESC answers on the same wire about 30 us
later with eRPM telemetry: GCR-encoded at 5/4 of the bit rate.

There is no formal standard. Take every figure from a named source and cite
it in the model's docstring: Betaflight's DShot documentation and source
(`src/main/drivers/dshot.c`, `dshot_command.c`), the BLHeli_32 /
Bluejay telemetry descriptions, or the community handbook
"DSHOT - the missing Handbook" (brushlesswhoop.com). Where sources
disagree on a tolerance, take the tighter one and say so in QUESTIONS.md.

The obvious reuse is the deadline-latched `SETP pin, v, D` (SEMANTICS 6.10,
D-016), built so that WS2812 pulses land on the exact clock, and the
fractional tick (SEMANTICS 4), built for UART rates: 1.67 us is 83.33
clocks at 50 MHz. Read how `ws2812.loom` makes clock-exact pulse widths.

Examples to read: `firmware/ws2812.loom`, `firmware/ir_nec_tx.loom` (a
carrier from deadline-latched writes), `firmware/ir_nec_rx.loom` and
`firmware/lin_slave.loom` (measuring a line with timed waits),
`tools/protomodels/ws2812.py`, `tools/tests/test_fw_ws2812.py`.

## Steps

- **D1** `PROGRESS.md` (COMMON.md says how).
- **D2** `firmware/dshot_tx.loom`: a DShot600 transmitter on thread 0, one
  pin. Host interface via INQ: a word with throttle and the telemetry bit
  (the program computes the checksum), plus a way to repeat the last frame
  at a host-set frame interval, since ESCs disarm without a steady stream
  (say what you chose). Every rising and falling edge must land on the
  exact clock the source's timing gives; the deadline checker proves it.
  Also DShot300 and DShot150 with only the tick changed, if the program
  allows it.
- **D3** Bidirectional DShot: the inverted frame, then turning the pin
  around to receive the GCR telemetry reply, decoding it (GCR 5b to 4b,
  the eRPM's checksum) and pushing the eRPM or an error to OUTQ. This may
  not fit the bit rate or the word budget: if it does not, say exactly why
  (slots per bit against the 750 kbit/s reply) in PROGRESS.md and
  FW_README.md. That is a finding too. Do D2 first and do not let D3
  break it.
- **D4** `tools/protomodels/dshot.py`, from the cited sources: a frame
  encoder and a pulse-width decoder that checks every period and high
  time against the windows, and an ESC model that answers bidirectional
  frames with GCR telemetry (with a settable delay and error injection).
- **D5** `tools/tests/test_fw_dshot.py` on both backends: throttle values
  across the range and the special commands; the checksum; every edge
  against the windows; the repeat stream's interval; for D3, telemetry
  decoded, a bad telemetry checksum and a missing reply. Add the module to
  MODULES in `test/test_fw.py`.
- **D6** `FW_README.md` (rows: pins, words, `.tick` proved, worst slack,
  rates tested; a section per program; the PHY-GL-SDF candidate) and
  `QUESTIONS.md`.
- **D7** Green, as COMMON.md says.
- **D8** PROGRESS.md summary, as COMMON.md says.
