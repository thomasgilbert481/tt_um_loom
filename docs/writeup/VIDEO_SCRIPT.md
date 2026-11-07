# Video script (draft, optional video)

Draft of 2026-11-05 for Thomas to record. Target about four minutes. Not
public yet. Nothing has run on silicon (VERIFICATION_REPORT section 2), so
every shot is the RTL, the golden model or the hardened layout, and the
voice-over says so once, at the start. Every number in brackets is to be
re-measured on the day of recording, not read from this draft.

## 0:00 to 0:20. The claim

*Shot:* the GDS render of the 8x4 tile (`docs/AREA.md`), then the
`firmware/` directory listing scrolling.

*Voice:* "Loom is a protocol emulator for Tiny Tapeout on IHP's open
process. It has no UART, no SPI, no I2C block. Four hardware threads run
firmware, and every bit of every protocol is an instruction. That is the
point: it can be reprogrammed for protocols nobody designed it for. This is
all simulation of the hardened design, built for the March 2027
shuttle; there is no silicon yet."

## 0:20 to 1:10. Four protocols at once, none of them design targets

*Shot:* `test_fw_four_at_once_d035` running on the RTL; then a waveform
(GTKWave on its VCD) with four pin groups, one per thread.

*Voice:* "These four programs were all written after the hardware was
frozen, for protocols that are in no design document. They run on the four
threads together. The test checks that every pin edge of each lands on the
same clock as when it runs alone: the threads cannot disturb each other's
timing. That isolation is also proved formally."

## 1:10 to 2:00. From a blank file to green

*Shot:* `docs/FLEXIBILITY.md`'s table, then one program's header (pick a
recent one, for example KNX or IO-Link) and its test going green on the
model and on the RTL.

*Voice:* "Each row is a protocol added after the hardware was complete,
with the time from an empty file to passing on the RTL. The agent that
wrote each one could not change the hardware, the assembler or the
model. It had the standard, the instruction set, and the porting rules in
`firmware/PORTING.md`." (The AI part is told at 3:50.)

## 2:00 to 2:40. Replace a protocol while the others run

*Shot:* `hot_swap_dshot` on the RTL: three threads' waveforms steady while
thread 3 switches from DShot to WS2812.

*Voice:* "Thread 3 receives a new program over its input queue and writes
it over itself. Threads 0 to 2 keep every edge on its clock during the
swap."

## 2:40 to 3:20. Bridges: two protocols, no host

*Shot:* `bridge_ir_ws2812` (an IR remote frame in, the LED strip colours
change) and `bridge_uart_dmx`.

*Voice:* "One thread receives, another transmits, with no host in the
data path."

## 3:20 to 3:50. How it was checked

*Shot:* `docs/VERIFICATION_REPORT.md` section 4, then the gate-level SDF
run log.

*Voice:* "A golden model written separately from the RTL, compared on
every clock; formal proofs; mutation testing; every protocol test on both
the model and the RTL; and one scenario per program again on the
routed netlist with real cell delays. [N] of [N] pass."

## 3:50 to 4:10. How AI was used, and close

*Voice:* "Almost all of this was written by Claude models, a directing
session and background agents, under rules that kept the model and the RTL
independent. I made the owner's calls and every commit went through my
account. The write-up says what went wrong as well as what worked."

## Before recording

- Re-measure every bracketed number and the scenario and program counts.
- Pick the waveform tool and export settings once, for every shot.
- Thomas records and narrates; the voice-over is a suggestion, in his
  words.
