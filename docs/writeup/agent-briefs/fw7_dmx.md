# Brief fw7_dmx: DMX512 controller and fixture (D-035)

Read `C:\Users\Thoma\asic\.loom_agent_scratch\fw7_common\COMMON.md` first and
follow it: the rules, the environment, the bar and the framing are there.

- Worktree: `C:\Users\Thoma\asic\tt_um_loom_fw7_dmx` (branch `fw7-dmx`).
- Scratch: `C:\Users\Thoma\asic\.loom_agent_scratch\fw7_dmx\`.
- Build directory: `/home/homa/loom_fw7_dmx_build`. Test module:
  `tools/tests/test_fw_dmx.py`.

DMX512 is the stage-lighting bus, defined by ANSI E1.11 (USITT DMX512-A).
On the wire it is an RS-485 line at 250 kbit/s carrying 8N2 slots, but a
packet is framed by a break (the line low for at least 88 us at the
receiver; transmitters send more, see the standard's timing table), a
mark after break (at least 8 us at the receiver), then a start code (0 for
dimmer data) and up to 512 slots. Take every figure from E1.11's timing
table (transmitted and received columns differ: use the right one for
each side) and cite the table in the model's docstring.

Loom was not designed for DMX. The UART programs are the closest, but
none of them makes or detects a break, sends two stop bits, frames 513
slots or filters by address. The obvious reuse: the fractional tick and
the shift register's UART path (`uart_tx_fifo`, `uart_rx`), the timed
waits for the break and the mark after break, and `LD`/`ST` if a buffer
is needed. 512 bytes are 256 words, half of all instruction memory, so a
controller should stream slots from INQ and a fixture should keep only
its own slots: say what you chose and why.

Examples to read: `firmware/uart_tx_fifo.loom`, `firmware/uart_rx.loom`,
`firmware/lin_master.loom` and `firmware/lin_slave.loom` (a break, timed
fields, a table in memory), `tools/protomodels/uart.py`,
`tools/protomodels/lin.py`, `tools/tests/test_fw_uart.py`.

## Steps

- **X1** `PROGRESS.md` (COMMON.md says how).
- **X2** `firmware/dmx_controller.loom`: a DMX512 transmitter on one
  thread and one pin (TX to an RS-485 driver's DI). Host interface via
  INQ: a packet as a start code, a slot count n (1 to 512) and n slots,
  fed while it sends (say how the program waits if the host is late:
  E1.11 allows a mark time between slots, within limits). Break, mark
  after break, 8N2 slots and the inter-packet idle all from E1.11's
  transmit column, proved by the deadline checker at 250 kbit/s.
- **X3** `firmware/dmx_fixture.loom`: a receiver (RX from an RS-485
  receiver's RO) that detects the break by its length, checks the mark
  after break, reads the start code, counts slots and keeps a window of
  slots set by the host (a start address 1 to 512 and a count), pushing
  them to OUTQ once per packet with a status word (start code, slots
  received, framing errors, a break too short). It must follow a sender
  at the edges of E1.11's receive windows and at the bit-rate tolerance
  the standard gives.
- **X4** `tools/protomodels/dmx.py`, from E1.11: a transmitter with
  settable break, mark after break, inter-slot mark and bit rate; a
  receiver that checks every timing against the receive column; error
  injection (a short break, a framing error, a short packet).
- **X5** `tools/tests/test_fw_dmx.py` on both backends: full and short
  packets, non-zero start codes, the fixture's window at slot 1 and slot
  512, timings at the standard's limits both ways, errors reported, and
  the controller decoded by the model with every field timed. Keep RTL
  scenarios short (a 512-slot packet is about 23 ms, 1.1 M clocks: model
  only). Add the module to MODULES in `test/test_fw.py`.
- **X6** `FW_README.md` (rows: pins, words, `.tick` proved, worst slack,
  rates tested; a section per program; the PHY-GL-SDF candidate) and
  `QUESTIONS.md`.
- **X7** Green, as COMMON.md says.
- **X8** PROGRESS.md summary, as COMMON.md says.
