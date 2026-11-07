# Brief fw6_hdlc: HDLC transmitter and receiver (D-035)

Read `C:\Users\Thoma\asic\.loom_agent_scratch\fw6_common\COMMON.md` first and
follow it: the rules, the environment, the bar and the framing are there.

- Worktree: `C:\Users\Thoma\asic\tt_um_loom_fw6_hdlc` (branch `fw6-hdlc`).
- Scratch: `C:\Users\Thoma\asic\.loom_agent_scratch\fw6_hdlc\`.
- Build directory: `/home/homa/loom_fw6_hdlc_build`. Test module:
  `tools/tests/test_fw_hdlc.py`.

Nothing in Loom was designed for HDLC, and that is the point of this one:
it reuses hardware built for other protocols and fills the gap in firmware.
The bit engine's NRZI encoder and decoder were built for USB (0 = a
transition, the same convention SDLC and AX.25 use), and the CRC unit can
carry the FCS-16 (CRC-CCITT). The bit stuffing hardware knows only USB's
rule (a 0 after six 1s) and CAN's (the opposite bit after five equal bits);
HDLC inserts a 0 after five 1s, so the firmware does it, and the stuff bit
must stay out of the CRC. Read `docs/SEMANTICS.md` 6.9 and 6.9.1 closely
before designing that part: what `SHO`/`SHI` do to `SR`, `CNT`, the CRC and
the NRZI level, and what a `CSRW` of `BE_CFG` costs.

Examples to read: `firmware/can_loopback.loom` (the CRC unit, the stuffing
engine for comparison, two threads, receiver resynchronisation),
`firmware/manchester_loopback.loom` (the encoder, two threads),
`firmware/usb_ls_device.loom` (the NRZI encoder in use, re-phasing the
tick on an edge), `tools/protomodels/can.py`, `manchester.py`, `usb.py`,
`tools/tests/test_fw_can.py` and `test_fw_manchester.py`.

## Steps

- **H1** `PROGRESS.md` (COMMON.md says how).
- **H2** `firmware/hdlc_loopback.loom` (or two programs; say which and why):
  a transmitter on thread 0 and a receiver on thread 1, HDLC frames as
  ISO/IEC 13239 defines them: opening and closing flags 0x7E, address,
  control and 0 to N information bytes from the host via INQ (document N
  and the host interface), FCS-16 (x^16 + x^12 + x^5 + 1, initial value all
  ones, sent complemented, in the bit order the standard gives), zero-bit
  insertion after five consecutive 1s between the flags, NRZI line coding by
  the engine's encoder, idle flags (or marks; say which) between frames,
  and an abort (seven or more 1s) on request. Say how the program keeps the
  stuff bit out of the CRC and what that costs in slots, and make the
  deadline checker prove the worst path. Receiver: NRZI decoding by the
  engine, flag detection, zero-bit deletion with the deleted bit kept out of
  the CRC, abort detection, the FCS checked on the CRC unit (the good-frame
  residue), and per frame the bytes plus a status word (good, bad FCS,
  abort, too long, not a whole number of octets). Clock recovery: re-phase
  the tick on line transitions, as `can_loopback` and `usb_ls_device` do;
  say what clock offset it tolerates. Rates: the fastest the checker proves
  at 50 MHz, and 64 kbit/s.
- **H3** `tools/protomodels/hdlc.py`, from ISO/IEC 13239 (RFC 1662 gives
  the FCS-16 with test vectors): an encoder and decoder with zero-bit
  insertion, NRZI, a bit-level line model with a clock offset, and error
  injection (a flipped bit, an abort, a stuffing violation).
- **H4** `tools/tests/test_fw_hdlc.py` on both backends: loopback frames of
  random lengths and contents, including stuff-heavy payloads (all 0xFF,
  runs of 1s across byte boundaries) and 0x7E inside the data; the FCS
  against a known vector; a bad FCS reported; an abort; frames from the
  model into Loom's receiver with a clock offset (measure what the recovery
  tolerates and test inside it); Loom's transmitter decoded by the model,
  with every stuff bit where the standard puts it. Add the module to MODULES
  in `test/test_fw.py`.
- **H5** `FW_README.md` (rows: pins, words, `.tick` proved, worst slack,
  rates tested; a section per program; the PHY-GL-SDF candidate) and
  `QUESTIONS.md`.
- **H6** Green, as COMMON.md says.
- **H7** PROGRESS.md summary, as COMMON.md says.
