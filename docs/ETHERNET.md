# 10BASE-T Ethernet on Loom

The organisers name two stretch protocols: low-speed USB and 10 Mbit
Ethernet. Loom does USB low speed in firmware, with the bit engine's NRZI
coding and bit stuffing (`firmware/usb_ls_device.loom`). Ethernet needed
one piece of hardware. This page says what that piece is, why firmware
could not do the job, and what is and is not done. The full contract is
`docs/SEMANTICS.md` section 6.12. The decision and its alternatives are
D-036 in `docs/DECISIONS.md`.

## In the organisers' terms

The organisers say that for USB and Ethernet, "the more of the protocol
work the chip does itself (line coding, CRC, clock recovery), the better"
(FAQ, 2026-10-09, quoted in D-036). For Ethernet, Loom does two of the
three, for transmit only: the line coding (Manchester) and the CRC-32 are
done in hardware by the serializer. Receive is not in the submitted
design, so there is no clock recovery for Ethernet on the chip.

Ethernet and USB low speed need different board clocks. Ethernet needs
40 MHz (see "The clock" below). USB low speed needs 50 MHz: its tick is
fixed in the program, and at 45 MHz it fails every test (README,
Limitations). One board clock cannot serve both at once.

## Why firmware alone cannot send 10BASE-T

10BASE-T is Manchester coded at 10 Mbit/s. Every bit has two halves, so
the line changes up to 20 million times a second. At Loom's 50 MHz clock a
half bit is 2.5 clocks. A Loom thread acts once every four clocks. So no
program, however clever, can place every half bit: the thread is too slow
by a factor of 1.6 (4 clocks against 2.5) before it does any other work
(W-114, D-029).

The link pulses between frames are slow (a 100 ns pulse every 16 ms), and
those were done in firmware first (`tenbaset_link`, 2026-11-08).

## The hardware/firmware split

One new block, the Ethernet serializer (`src/loom_etx.v`), does the parts
that must happen every half bit. Firmware does the rest.

| Part of the job | Done by |
|---|---|
| Preamble and start-of-frame delimiter | serializer |
| Manchester coding, N clocks a half bit | serializer |
| CRC-32 frame check sequence | serializer |
| TP_IDL, the end-of-frame idle | serializer |
| The frame bytes, fed as 16-bit words through `CSRW ETX_DATA` | firmware |
| Padding short frames to the 60-byte minimum | firmware |
| Keeping pace with the serializer (a word every 16 slots, about 6 slots of work) | firmware |
| The 9.6 us interframe gap | firmware |
| Normal link pulses between frames, restarted after every frame | firmware |
| Detecting and reporting an underrun | firmware |

The serializer drives TD+ and TD- on `uo_out[0]` and `uo_out[1]` while a
frame is on the line. Between frames it hands those pins back to the
thread, which sends the link pulses with deadline-latched pin writes.
Firmware sees two status pins, ready (`pin_in(13)`) and busy
(`pin_in(14)`), so a thread can `WAITP` on the serializer like any pin.

Why it is fed by CSR writes and does not read memory itself: the one SRAM
port carries an instruction fetch every clock. A block that read memory
would steal fetch cycles and break the scheduling rules every timing
proof rests on (SEMANTICS 2 and 6.11).

The clock: exact 10 Mbit/s needs a 40 MHz board clock with N = 2 clocks a
half bit. The datasheet clock stays 50 MHz for everything else. At 40 MHz
a program written for 50 MHz runs 20 per cent slow unless the host loads
new ticks, and USB low speed then fails (W-114 section 1, in
[`docs/reviews/d036-cost-study.md`](reviews/d036-cost-study.md)). 10BASE-T
asks for 10 MHz within 0.01 per cent, so the board needs a 100 ppm
oscillator.

The block is also a general Manchester framer with CRC-32 at f_clk / 2N,
for any N from 1 to 16.

## What it does not do

- **No receive.** A receiver needs clock recovery from the line. At 40 MHz
  the chip gets two samples a half bit and has no analog squelch, which is
  too little to recover a 10 Mbit/s clock reliably (W-114 section 3, in
[`docs/reviews/d036-cost-study.md`](reviews/d036-cost-study.md)). So
  Loom sends frames and cannot receive them.
- No auto-negotiation in hardware (the fast link pulse bursts exist in
  firmware, `tenbaset_link`), no collision detection, no jabber function.
- Frames up to 768 bytes before the FCS, limited by data memory.
- The pins are 3.3 V logic. A board needs a line driver, the 10BASE-T
  filter, magnetics and termination to meet the clause 14 voltage template.
- Nothing has run on hardware.

## How it was built and checked

Spec first, then two independent implementations, then checks that do not
trust either. Each step is in `docs/writeup/AI_USE.md`, "The Ethernet
serializer".

| Step | Result |
|---|---|
| Spec (W-115) | SEMANTICS 6.12, reviewed by a different model (Fable 5.1): 4 must-fix and 12 should-fix findings, all applied before any code |
| Golden model and RTL | written by separate agents from 6.12, neither allowed to read the other |
| Random co-simulation | 200 seeds, RTL against model every clock, no divergence; 99 of 104 coverage bins hit, the other 5 unreachable with reasons |
| Formal | ETX-1 to ETX-5 proved; ISO-1 (thread isolation) and the scheduler properties re-proved with the block in |
| Mutation | 368 mutants of the changed RTL, every one killed or justified as equivalent |
| Firmware | `eth_tx`: frames from 60 to 768 bytes decoded by a reference receiver written from IEEE 802.3, not from the spec |
| Standards check | TP_IDL, clock tolerance and link-pulse figures checked against IEEE 802.3-2022 |
| Hardening, the submission | `main` 19a5513 (run 44475555796, ttihp27a flow): every job passes; 40,414 standard cells and the SRAM macro; setup met at every corner at 45 MHz (22 ns), so Ethernet's 40 MHz is inside the sign-off |
| Hardening, the first with the serializer | run 42552064139, earlier flow: 32,231 cells (+3.1 per cent), typical slack +4.73 ns at 50 MHz |
| Gate level | PHY-GL-SDF on the submitted netlist, with typical-corner cell delays: the `eth_tx` ARP frame and all five ETX chip tests, each judging the frame at the pads. Earlier, on the first hardening's netlist (run 42552064139; main 060094f's netlist is byte-identical): gl_test, no delays, 128 passed, 1 skipped, run locally on 2026-11-12/13 because that run's CI gl_test could not download iverilog, then in CI on 060094f (run 43388136956, 2026-11-13); and PHY-GL-SDF with typical-corner cell delays: the `eth_tx` frame and 11 scenarios of older protocols on 2026-11-12/13, growing to 83 of the 122 older scenarios by 2026-11-17/18 (the figure in the README) |
| Whole suite | CI test on branch `eth` (run 42643952634): 739 of 739 |

Numbers and run ids are in `docs/AREA.md` and `docs/VERIFICATION.md`.

The decision's own evidence is in the repository: the cost study that
recommended against the hardware change (`docs/reviews/d036-cost-study.md`),
the independent spec review and the response to it
(`docs/reviews/d036-spec-review.md`), and the questions the spec and model
agents raised (`docs/spec-questions/ethernet.md`).
