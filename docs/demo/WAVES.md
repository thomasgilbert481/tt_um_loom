# Timing diagrams of the demos

These diagrams are pin traces of three shipped scenarios, drawn at clock
resolution (20 ns, the 50 MHz board clock). They were recorded on
2026-11-07 from the golden model (`tools/loomsim`) at main 84723d0. A
recorder was attached to every bench a scenario builds, logging each
change of `ui_in`, `uio` and `uo_out[5:0]`. The scenarios themselves are
unchanged. Each one also passes on the RTL in every CI run (for example
run 42356974706 on 84723d0). These pictures are therefore what those tests
check; they are not a separate measurement. The recorder and renderer are
`tools/waves.py` (5a68aa9); `scripts/waves.sh` captures and draws this
whole set, and on 2026-11-07 at 5a68aa9 it regenerated every SVG here
byte for byte. Times on the axes are microseconds from reset.

## 1. Four post-hardware protocols on four threads

Scenario `test_four_d035_at_50mhz_ticks` (`tools/tests/test_fw_four_at_once_d035.py`).
None of the four programs was a design target. Thread 0 receives DMX512
on `IN0`, thread 1 sends DShot600 on `OUT0`, thread 2 sends NEC IR with
its 38 kHz carrier on `OUT1`, and thread 3 reads a Wiegand card on
`BIDIR0`/`BIDIR1`.

![Four protocols, 1.15 to 2.9 ms](waves/four_overview.svg)

Zoomed in to 100 us, the DShot bits and the NEC carrier cycles are
visible side by side:

![Four protocols, 1.6 to 1.7 ms](waves/four_zoom.svg)

Edges in the whole recorded run: DMX in 26, DShot 10,400, NEC 904,
Wiegand D0 8, D1 8. The test checks that every one of these edges lands
on the same clock as when that program runs alone (the other benches of
the same scenario).

## 2. Replacing a protocol while three keep running

Scenario `test_swap_dshot_for_ws2812_while_three_run`
(`tools/tests/test_fw_hot_swap.py`). Threads 0 to 2 run a UART, a DMX
controller and an I2C master. Thread 3 sends two DShot frames, takes a
swap word, writes `ws2812.loom` over its own code with `ST`, and then
sends a WS2812 frame (protocol B, from about 2,050 us).

With the swap:

![Hot swap, 1.64 to 2.45 ms](waves/swap_with.svg)

The same image and queue contents, with no swap:

![No swap, 1.64 to 2.45 ms](waves/swap_without.svg)

The two DShot frames:

![Protocol A, 1.64 to 1.8 ms](waves/swap_zoom.svg)

Protocol B's WS2812 frame:

![Protocol B, 2.04 to 2.12 ms](waves/swap_b.svg)

Measured from the two traces: threads 0 to 2 make 25 (UART), 21 (DMX),
74 (SCL) and 24 (SDA) edges in each run, and every edge is on the same
clock in both. Thread 3 makes 160 edges with the swap and 64 without.

## 3. A remote control drives an LED strip, with no host

Scenario `test_bridge_a_frame_and_its_repeat_change_the_strip_as_mapped`
(`tools/tests/test_fw_bridge_ir_ws2812.py`). Thread 0 of one program
decodes an NEC frame and its repeat on `IN0`, and thread 1 sends WS2812
frames on `OUT0`; nothing passes through the host. To keep this scenario
short enough for the RTL, its NEC waveform is generated 27.4 times faster
than a real remote, with thread 0's tick scaled to match (the module
docstring explains this). So the IR row is time-compressed and the WS2812
row is at true 50 MHz timing. The 50 MHz bodies with a real-speed remote
run on the model only.

![IR to WS2812, 1.8 to 6.6 ms](waves/irws_overview.svg)

![IR to WS2812, 1.84 to 1.9 ms](waves/irws_zoom.svg)

## 4. A VGA frame (added 2026-11-07)

`firmware/vga_bars.loom` (main 81d5b32), written that day after the hardware was
complete, drives 640x480 at 60 Hz on a TinyVGA Pmod (in the uio socket).
The image below is frame 0 of scenario
`test_vga_bars_whole_frame_then_a_pattern_change`
(`tools/tests/test_fw_vga.py`). The monitor model `tools/protomodels/vga.py`
built it by sampling the colour pins at each pixel time while it checked
the sync timing against VESA DMT. It comes from the golden model, not a
monitor. On the RTL, the module checks the sync timing and the first two
active rows.

![Frame 0 of vga_bars, from the monitor model](waves/vga_bars_frame.png)

Every line is 1588 clocks (31.760 us, 0.056 % short of DMT's 31.778 us),
and colour can change only every 4 clocks (about 2 pixels).

## What these do not show

Every trace is from simulation. Nothing has run on silicon or an FPGA
(README, Limitations). The pads and the Tiny Tapeout mux are outside the
model, and `uo_out[7:6]` (the host IRQ pins) are not recorded.
