# Porting a protocol to Loom

Loom has no protocol peripherals (D-032), with one exception: two blocks
built for 10BASE-T Ethernet, a serializer that sends frames and a receiver
that receives them (D-036, D-037, `docs/ETHERNET.md`). Everywhere else,
every bit is a firmware instruction in one thread's slot. Most of the programs in this
directory were written after the hardware was complete, for protocols it
was never designed for (D-035, `docs/FLEXIBILITY.md`). They all came out of
the same short list of decisions and the same handful of idioms. This page
writes them down, so the next protocol starts from them instead of from a
blank file. `docs/CAPABILITY.md` says whether a protocol is in reach at
all; this page says how to write it once it is. If this is your first
program, start with [docs/TRY_IT.md](../docs/TRY_IT.md) (the scaffold,
the host API and a worked example); every instruction is in
[docs/ISA.md](../docs/ISA.md).

## 1. Decide whether it fits, on paper

Do the arithmetic before the firmware (`docs/CAPABILITY.md`):

- **Slot rate.** A thread issues once every 4 clocks (SEMANTICS 2), 12.5 M
  instructions a second at 50 MHz, whatever the other threads do. Count the
  instructions the tightest stretch of the protocol needs (a half bit, a
  sample and its decision) and multiply by 4 clocks. The fastest shipped
  loops spend 12 clocks a half bit (`manchester_loopback`, `i2s_tx`).
- **Edge precision is not edge rate.** `SETP ... D` stages a pin change on
  the thread's deadline (SEMANTICS 6.10), so an edge lands on an exact
  clock even though at most one edge a slot can be issued. WS2812's 20- and
  40-clock highs and the 38 kHz NEC carrier rest on this.
- **Words, not time, are usually the limit.** The instruction memory is 512
  words for all four threads, 128 a quarter. Modbus RTU was easy on timing
  at the fastest tick and tight on words: a server and a client together
  take 502 of 512 (`firmware/README.md`, "the memory is the limit").
  Estimate the words before the timing, and if two programs are meant to
  run together, check they fit together.
- **Pins.** Count the pins the protocol needs and their direction; an
  open-drain line costs one pin per Loom thread on it (section 4).

If it does not fit, say so with the numbers: an honest "does not fit" is a
result (`docs/CAPABILITY.md`, "Out of reach").

## 2. Read the standard, not someone's firmware

- Write the reference model in `tools/protomodels/<name>.py` from the
  standard, never from your firmware. Every timing in the model, the
  program header and the tests cites its document, section and table.
- Where the standard is not public (KNX, DShot), use public secondary sources, cite each, and mark every figure you
  could not cross-check as unchecked (`docs/SOURCES.md`).
- Expected values in tests come from the standard and SEMANTICS, never
  from what the model or the RTL happens to do. Measure edges on the pins
  and check them against the standard's windows, with min and max.

## 3. Skeleton of a program

Every program in this directory has the same outline:

1. A header comment: the date; that it was written after the hardware was
   complete (D-032) as a protocol Loom was not designed for (D-035); which
   hardware it uses and what that hardware was built for (for example "the
   NRZI encoder, built for USB"); what firmware does that no hardware
   does; the cited sources; the decisions on open spec questions; words
   used and the rates tested.
2. `.imem 512`, so thread t starts at t * 128 (the assembler default is
   1024).
3. Configuration from the host through `INQ` (rate, address, mode), so one
   image covers several rates and roles. The tick is a fixed point
   `TICK n + f/256`, which lets 115200 baud come out of 50 MHz without a
   new clock (`uart_tx_fifo`, `uart_rx`).
4. The bit loop, with each deadline pair proved by the assembler.
5. Results and error codes to `OUTQ`, one word each, documented in the
   header, so the host and the tests read them the same way.

Assemble with `--strict`: no diagnostic may remain, and every deadline
pair must be proved. `.bounded "<reason>"` is for a PUSH or POP you have
discharged by hand, with the reason.

## 4. Open-drain buses between Loom threads

- **One pin per thread.** A pin's output register holds whichever thread
  wrote it last, so two Loom threads never share one pin as a wired-AND.
  Give each thread its own pin and let the board (in the tests, the bench
  in `tools/protomodels/bench.py`) wire them together with the pull-up.
- **OD_MASK: set first, read back, set again (BUGS 14).** `OD_MASK` is one
  register for all threads, and `CSRR`, `ORI`, `CSRW` is not atomic across
  threads (SEMANTICS 2, 6.6). Two programs started by one `RUN` write can
  erase each other's bit, and the shipped test may hit the one start phase
  that passes. Set your bit in your first instructions; if another program
  on the chip does the same, read it back three slots later and write it
  again if it is missing (eight words, `dht22_host`, `tm1637_device`). Test
  the pair at all four start phases of the slot grid.

## 5. Timing hazards found the hard way

- **An early staged edge after `SETD m`.** A pin change staged with
  `SETP ... D` after `SETD m` can land on that `SETD`'s own deadline,
  one tick early, while the deadline checker still proves the interval.
  The general rule (`docs/TRY_IT.md`, "The early staged edge"): the
  clocks from the `SETD` to the issue of the `WAITD` after the staged
  `SETP` must be fewer than `m - 1` ticks. So `SETD 1` is never safe in
  front of a staged edge, and `SETD 2` only when that stretch is shorter
  than one tick (the quadrature generator found the first case, the X10
  trial the second). Measure the first edge after every reconfiguration
  on the pins.
- **A late staged edge.** A staged edge is exact only when the pair
  ending at the `WAITD` after it has at least 5 clocks of slack; with
  less, it can land up to `5 - slack` clocks late, although the deadline
  itself is met (`docs/TRY_IT.md`, "The late staged edge"; `i2s_tx` met
  it with short fractional ticks, and its header gives the numbers).
  `python -m tools.loomasm --strict` checks for this: such a pair is an
  error unless the thread declares `.staged_late N, "<reason>"` with `N`
  the worst lateness (`tools/loomasm/README.md`, section 4). Add slack
  or write the pin unstaged first; declare the allowance only when the
  lateness is inside the protocol's tolerance. Test every edge, not only
  the decoded bits.

## 6. Tests: the same bodies on two backends

- One module `tools/tests/test_fw_<name>.py`, written with the `backend`
  pattern of `tools/tests/fw_backend.py`: each scenario runs on the golden
  model under pytest and on the RTL under cocotb (through the real SPI
  host pads) from one body. Add the module to `MODULES` in
  `test/test_fw.py`.
- Cover: the program against the model's other end, the model's end
  against the program, both programs together where there are two, and
  one injected error per error code.
- RTL time is expensive (Icarus runs about 6,400 clocks a second): keep a
  module's RTL scenarios to about two minutes, about 770 k clocks. Mark the
  rest `model_only` with the reason. Plan this budget before writing the
  bodies: shrinking a 1.1 M-clock set to the budget later costs a rewrite.
- Name one RTL scenario as the PHY-GL-SDF candidate: it runs again on the
  hardened netlist with typical-corner delays (`scripts/gl/README.md`,
  results in `docs/VERIFICATION.md`).
- If the RTL and the model disagree, do not work around it: record the
  program, scenario, cycle, what each did and the SEMANTICS text that
  decides it, and if it is a bug, give it an entry in `docs/BUGS.md`.

## 7. Two protocols on two threads: bridges

The bridges (`bridge_uart_dmx`, `bridge_wiegand_uart`, `bridge_ir_ws2812`,
`bridge_dshot_uart`, `bridge_sbus_servo`) put a receiver on one thread
and a transmitter on another, with no host in the data path. Start from
the closest one: their headers say how the two threads hand data over and
what each costs in words.

## 8. Checklist

- [ ] Fits on paper: slots, words, pins (section 1).
- [ ] Model written from the standard; every timing cited (section 2).
- [ ] Header as in section 3; `.imem 512`; `--strict` clean, which
      includes the late staged-edge check, with a `.staged_late` and
      its reason only where the protocol tolerates the lateness
      (section 5).
- [ ] Open-drain rules if a bus is shared (section 4).
- [ ] First edge after each reconfiguration measured (section 5).
- [ ] Test module green on the model and the RTL; budget kept; a
      PHY-GL-SDF candidate named (section 6).
- [ ] A row and a section in `firmware/README.md`; the times from blank
      file to green in `docs/FLEXIBILITY.md`.
