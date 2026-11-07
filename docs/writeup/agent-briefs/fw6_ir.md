# Brief fw6_ir: NEC infrared transmitter and receiver (D-035)

Read `C:\Users\Thoma\asic\.loom_agent_scratch\fw6_common\COMMON.md` first and
follow it: the rules, the environment, the bar and the framing are there.

- Worktree: `C:\Users\Thoma\asic\tt_um_loom_fw6_ir` (branch `fw6-ir`).
- Scratch: `C:\Users\Thoma\asic\.loom_agent_scratch\fw6_ir\`.
- Build directory: `/home/homa/loom_fw6_ir_build`. Test module:
  `tools/tests/test_fw_ir_nec.py`.

Nothing in Loom was designed for infrared. The transmitter has to make the
38 kHz carrier itself: Loom has no PWM, but its deadline-latched pin write
(`SETP pin, v, D`, built for WS2812's exact pulses) on a fractional tick can
put each carrier edge on the right clock, and the burst/space envelope rides
on top. The receiver decodes pulse-distance coding from a demodulator's
output with the timed waits and timeouts (built for PS/2 and the UART).

Examples to read: `firmware/ws2812.loom` (`SETP ... D`, a program that sets
its own tick), `firmware/uart_rx.loom` (sampling), `firmware/ps2_host.loom`
(timeouts), `firmware/manchester_loopback.loom` (transmitter and receiver
on two threads), `tools/protomodels/ws2812.py`, `ps2.py`, `manchester.py`,
`tools/tests/test_fw_ws2812.py` and `test_fw_manchester.py`.

## Steps

- **N1** `PROGRESS.md` (COMMON.md says how).
- **N2** `firmware/ir_nec_tx.loom`: an NEC transmitter on one OUT pin
  driving an IR LED through a transistor. The 38 kHz carrier is made by the
  program with `SETP pin, v, D` on a fractional tick: at 50 MHz the half
  period is 657.9 clocks; say what TICK_INT/TICK_FRAC give, the resulting
  frequency error and the edge jitter. Duty 1/3 or 1/2 (choose and say
  why). Frame: 9 ms leader burst, 4.5 ms space, address, inverted address,
  command, inverted command (LSB first), each bit a 562.5 us burst then a
  562.5 us (0) or 1687.5 us (1) space, and a final 562.5 us burst; extended
  NEC (16-bit address, no inverse) as an option; repeat codes (9 ms burst,
  2.25 ms space, 562.5 us burst) every 108 ms from the frame's start while
  the host asks. Host interface via INQ, documented in the header.
- **N3** `firmware/ir_nec_rx.loom`: a receiver for a demodulated input (a
  TSOP38238-style receiver: output low while a carrier burst is present) on
  one IN pin. It measures marks and spaces with the timed waits, accepts
  NEC timing within a tolerance you choose and state (for example +-25 %),
  checks the inverted bytes (or accepts extended NEC), recognises repeat
  codes, rejects glitches shorter than a stated length, and reports
  address/command, repeat and error words to OUTQ.
- **N4** `tools/protomodels/ir_nec.py`, from the NEC protocol description
  and a TSOP datasheet: an NEC encoder and decoder; a carrier analyser
  (frequency, duty and burst envelope from the TX pin's edges); a TSOP-like
  demodulator model (output low while the carrier is present, with the
  datasheet's delays and some jitter) to feed the receiver; a generator of
  NEC frames with timing variations and glitches.
- **N5** `tools/tests/test_fw_ir_nec.py` on both backends. TX: the carrier
  within +-1 % of 38 kHz measured over whole bursts, the duty, each burst
  and space length within a stated tolerance of nominal, frames and repeats
  decoded by the model. RX: frames from the model at nominal timing and at
  the edges of the stated tolerance, repeats, glitches rejected, a bad
  inverse reported, a timeout. Together: transmitter on thread 0, the
  demodulator model between its pin and the receiver's, receiver on
  thread 1. A full NEC frame is about 68 ms (3.4 M clocks): on the RTL run
  one frame and one repeat, the rest on the model. Add the module to
  MODULES in `test/test_fw.py`.
- **N6** `FW_README.md` (rows: pins, words, `.tick` proved, worst slack,
  rates tested; a section per program; the PHY-GL-SDF candidate) and
  `QUESTIONS.md`.
- **N7** Green, as COMMON.md says.
- **N8** PROGRESS.md summary, as COMMON.md says.
