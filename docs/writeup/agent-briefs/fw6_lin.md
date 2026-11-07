# Brief fw6_lin: LIN master and auto-baud slave (D-035)

Read `C:\Users\Thoma\asic\.loom_agent_scratch\fw6_common\COMMON.md` first and
follow it: the rules, the environment, the bar and the framing are there.

- Worktree: `C:\Users\Thoma\asic\tt_um_loom_fw6_lin` (branch `fw6-lin`).
- Scratch: `C:\Users\Thoma\asic\.loom_agent_scratch\fw6_lin\`.
- Build directory: `/home/homa/loom_fw6_lin_build`. Test module:
  `tools/tests/test_fw_lin.py`.

Nothing in Loom was designed for LIN. The interesting part is the slave: a
LIN slave may run on an inaccurate clock and must measure the master's bit
rate from the sync byte, then work at that rate. Loom has no baud-rate
detector; the slave measures the sync field with its timed waits and `NOW`,
and reprograms its own `TICK_INT`/`TICK_FRAC`. That is clock recovery done
in firmware, and the write-up will want its arithmetic and worst-case error.

Examples to read: `firmware/uart_rx.loom` and `uart_tx_fifo.loom` (byte
framing, sampling), `firmware/can_loopback.loom` (TX and RX pins on a bus,
two threads), `tools/protomodels/can.py` and `uart.py`,
`tools/tests/test_fw_can.py` and `test_fw_uart.py`.

## Steps

- **L1** `PROGRESS.md` (COMMON.md says how).
- **L2** `firmware/lin_master.loom`: a LIN 2.2A / ISO 17987 master with a TX
  pin and an RX pin, as for a transceiver such as the TJA1021 (RX reads the
  bus back). Bytes 8N1, LSB first. Rates 9600, 10417 and 19200 bit/s at
  50 MHz (the host sets the tick, as the M2 convention has it, unless you
  have a reason). Frame: break of at least 13 dominant bits and a break
  delimiter of at least one recessive bit (say which lengths), sync byte
  0x55, protected identifier (P0 = ID0 ^ ID1 ^ ID2 ^ ID4,
  P1 = ~(ID1 ^ ID3 ^ ID4 ^ ID5)), then either the master's own response (1 to
  8 data bytes and the checksum) or a slave's response read back and
  checked. Enhanced checksum (over the PID and the data) except for IDs 0x3C
  and 0x3D, which use the classic checksum. Reports per frame through OUTQ:
  the data received, checksum error, no response, bit error (the RX pin
  differs from what TX sent).
- **L3** `firmware/lin_slave.loom`: a LIN slave that does not know the bus
  rate in advance. It detects a break (a dominant run of at least 11 nominal
  bit times at any rate from 1 to 20 kbit/s), measures the sync byte (8 bit
  times between its first and fifth falling edges), sets its own
  TICK_INT/TICK_FRAC from that (document the arithmetic and its worst-case
  error), checks the PID's parity, then publishes or subscribes according to
  a table the host gives at start (up to N IDs; document N), with the right
  checksum. Reports to OUTQ: frames received, parity errors, checksum
  errors, and the measured bit time.
- **L4** `tools/protomodels/lin.py`, from the LIN / ISO 17987 specification:
  a LIN bus (wired-AND, recessive high) with a master model and slave
  models, a settable bit rate, a master clock off by a given percentage, and
  error injection (bad parity, bad checksum, a slave that does not answer).
- **L5** `tools/tests/test_fw_lin.py` on both backends. Master: frames at
  the three rates, both directions, every length 1 to 8, classic and
  enhanced checksums, no response, a checksum error from the model slave, a
  bit error. Slave: the model master at 9600, 10417 and 19200 bit/s and with
  its clock off by -14 % to +14 % from nominal; after the sync byte, the
  slave's own bit edges are within the specification's synchronised
  tolerance (measure them against the master's bit time); bad parity
  ignored and reported; publish and subscribe. Together: master on thread 0
  and slave on thread 1, each with its own TX and RX pins, the bench wiring
  the two TX pins as one wired-AND bus seen by both RX pins. Add the module
  to MODULES in `test/test_fw.py`.
- **L6** `FW_README.md` (rows: pins, words, `.tick` proved, worst slack,
  rates tested; a section per program; the PHY-GL-SDF candidate) and
  `QUESTIONS.md`.
- **L7** Green, as COMMON.md says.
- **L8** PROGRESS.md summary, as COMMON.md says.
