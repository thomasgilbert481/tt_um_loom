# Brief fw7_wieg: Wiegand reader and panel (D-035)

Read `C:\Users\Thoma\asic\.loom_agent_scratch\fw7_common\COMMON.md` first and
follow it: the rules, the environment, the bar and the framing are there.

- Worktree: `C:\Users\Thoma\asic\tt_um_loom_fw7_wieg` (branch `fw7-wieg`).
- Scratch: `C:\Users\Thoma\asic\.loom_agent_scratch\fw7_wieg\`.
- Build directory: `/home/homa/loom_fw7_wieg_build`. Test module:
  `tools/tests/test_fw_wiegand.py`.

Wiegand is the interface between access-control card readers and door
controllers. Two open-collector lines, D0 and D1, idle high: a 0 is a low
pulse on D0, a 1 a low pulse on D1, never both at once. The pulse width
and the interval between pulses have wide windows (tens of microseconds
for the pulse, around a millisecond or two between pulses), and a frame
ends when no pulse comes for a while. The common format is 26 bits: an
even-parity bit over the next 12, an 8-bit facility code, a 16-bit card
number, and an odd-parity bit over the 12 before it. Longer formats (34,
35, 37 bits and others) exist. Take the windows from the Security
Industry Association's Wiegand standard (SIA AC-01, 1996) where you can
reach it, otherwise from a named reader datasheet, and cite the source in
the model's docstring; mark any figure you could not check as unchecked.

Loom was not designed for Wiegand: there is no pulse counter on two pins
and no inter-frame timeout in hardware. The obvious reuse: the open-drain
BIDIR pins (built for I2C), the timed waits against `SETD` deadlines
(built for the PS/2 and I2C timeouts), `WAITE` on a set of pins, and the
deadline-latched `SETP ... D` for exact pulse widths.

Examples to read: `firmware/ps2_host.loom` (a clocked receiver with a
timeout), `firmware/ir_nec_rx.loom` (pulse widths with timed waits),
`firmware/onewire_master.loom` (open drain), `tools/protomodels/ps2.py`,
`tools/tests/test_fw_ps2.py`.

## Steps

- **W1** `PROGRESS.md` (COMMON.md says how).
- **W2** `firmware/wiegand_reader.loom`: a reader (transmitter) on one
  thread, D0 and D1 open drain. Host interface via INQ: a bit count (1 to
  at least 37; say the maximum) and the bits, MSB first; for the 26-bit
  format the program may compute the parities (say whether it does).
  Pulse width and interval set by the host within the source's windows,
  every edge proved by the deadline checker.
- **W3** `firmware/wiegand_panel.loom`: a controller (receiver) on D0 and
  D1 as inputs. It counts bits of any length, ends a frame on the
  inter-frame timeout, rejects pulses that are too short (glitches) or a
  low on both lines at once, and pushes per frame a status word (bit
  count, a parity result for 26 bits, errors) and the bits to OUTQ.
- **W4** `tools/protomodels/wiegand.py`, from the cited source: a reader
  with settable pulse width, interval and per-bit jitter, a panel that
  checks every pulse against the windows, the 26-bit format with
  parities (and one longer format, such as HID's 37-bit H10304, if a
  source gives it), and error injection (a glitch, both lines low, a
  missing bit).
- **W5** `tools/tests/test_fw_wiegand.py` on both backends: 26-bit cards
  with good and bad parity, 34- and 37-bit frames, the reader decoded by
  the model with every pulse timed, the panel at the windows' limits,
  glitches and both-low faults reported, and the reader and panel together
  on two threads with the bench wiring their pins. Keep RTL scenarios short
  (a 26-bit frame at 2 ms intervals is 52 ms, 2.6 M clocks at 50 MHz: use
  a host-set short interval on the RTL, or a slow test clock as the NEC
  infrared tests do, and say which). Add the module to MODULES in
  `test/test_fw.py`.
- **W6** `FW_README.md` (rows: pins, words, `.tick` proved, worst slack,
  rates tested; a section per program; the PHY-GL-SDF candidate) and
  `QUESTIONS.md`.
- **W7** Green, as COMMON.md says.
- **W8** PROGRESS.md summary, as COMMON.md says.
