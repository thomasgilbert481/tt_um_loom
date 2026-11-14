# Loom reference semantics (cycle-exact)

Version 1.0, 2026-09-17, Fable 5.1, amended by the decisions it cites. This document is the contract that
both the RTL (`src/`) and the golden model (`tools/loomsim`) implement. They
are written from this text and from `isa/isa.yaml`, never from each other
(`docs/VERIFICATION.md`, METH-1). Where `docs/ARCHITECTURE.md` and this file
differ, this file wins and the difference is a bug in ARCHITECTURE.md.

Scope markers: **[M1]** must exist at milestone M1. **[M2]**, **[M3]** are
specified now so that encodings and state are stable, but are built later.
Until a feature is built its instructions execute as `NOP` and set `BADOP[t]`
(section 9), and `CAPS` reports the feature absent.

## 1. Clock, reset, cycle numbering

- One clock, `clk`. Every register updates on the rising edge. `rst_n` is
  synchronous and active low.
- **Edge 0** is the last rising edge at which `rst_n` is sampled low. **Cycle
  k** is the interval between edge k and edge k+1. During cycle 0 all state
  holds its reset value.
- `ph` is a free-running 2-bit phase counter, 0 during cycle 0, incrementing
  every cycle: `ph(k) = k mod 4`. It never stalls.

## 2. Slots and pipeline stages

Thread `t` (0..3) owns the slot that starts in every cycle `k` with
`k mod 4 == t`. A slot has four stages, one cycle each:

| Stage | Cycle | What happens |
|---|---|---|
| F | k | slot is **valid** iff `RUN[t] == 1` or `STEP_REQ[t] == 1`, both as visible in cycle k. If valid, `imem_addr = PC[t]`. A valid slot consumes `STEP_REQ[t]`. |
| D | k+1 | `IR = imem[PC[t]]` (synchronous read). Decode. Read registers. |
| X | k+2 | Evaluate the instruction using the state **visible in cycle k+2** (section 3). Decide `done` (instruction completes) or `stall`. |
| W | k+3 | Present the commit. All effects of the slot are registered at **edge k+4** and are visible from cycle k+4 on, which is the same thread's next F. |

We call `x = k+2` the slot's **X cycle**. Exactly one slot is in each stage in
every cycle, and the four slots in flight always belong to four different
threads. An invalid slot is a bubble: it changes nothing.

Consequences that both implementations must reproduce:

- Every valid slot either completes its instruction (`done`) or re-issues the
  same `PC` in the thread's next slot (`stall`). Nothing takes more than one
  slot except by stalling.
- A thread's own state is never stale: it is read in D/X of a slot and the
  previous slot of that thread committed at edge k (before F).
- **Shared state visibility rule.** An effect of a slot with X cycle `x` on
  shared state (`PIN_OUT`, `PIN_OE`, `OD_MASK`, global CSRs, pads) is visible to
  other slots from cycle `x+2`. Exception: effects on `SFLAGS` are forwarded
  from W to X and are visible from cycle `x+1`, which makes `WAITS` an atomic
  test-and-clear across threads. The model implements this rule with a list
  of pending commits tagged with their visibility cycle.
- Pad outputs (`uo_out`, `uio_out`, `uio_oe`) are registers (for
  `uo_out[1:0]`, a two-way mux of registers selected by the serializer's
  `BUSY`, 6.12.7; the pad still changes only at an edge); a pin write in a
  slot with X cycle `x` changes the pad at edge `x+2`.
- **Slot grid.** A wait completes in the first X cycle at or after its
  condition becomes true, and a thread has an X cycle only every 4 clocks. So
  firmware-driven pin edges land on the thread's 4-clock grid. A `WAITD`
  schedule has **no accumulated drift** (deadlines are absolute in ticks), and
  each edge is late by 0 to 3 clocks relative to its deadline. When `k * period`
  is a multiple of 4 clocks the lateness is constant and the edges are exactly
  periodic; otherwise they dither (at 434 clocks per tick, UART bit edges
  alternate 432 and 436 clocks while the 10-bit frame spacing is exactly 4340).
  Clock-exact edges for any period are the job of deadline-latched pin writes
  (M2, D-016, section 6.10); the bit engine's auto mode, planned as a second
  way, is not built (D-032).

## 3. What an instruction sees in its X cycle

| Input | Value in X cycle `x` |
|---|---|
| Own registers, flags, `PC`, `TD`, `DT`, return stack, `WAIT_ACTIVE`, `PREV_PINS`, `TICK_SEEN`, per-thread CSRs | as committed by the thread's previous valid slot (or by the host while halted) |
| `NOW[t]` | the value of the `NOW` register during cycle `x` (section 4) |
| `pin_in(i)` for index 0..12 | the pad value sampled at **edge x-1** (two-flop synchroniser: FF1 samples the pad at every edge, FF2 samples FF1; logic uses FF2) |
| `pin_in(13)`, `pin_in(14)` | `RDY`, `BUSY` of 6.12 as visible in cycle `x` |
| `pin_in(i)` for index 16..21 | the `PIN_OUT` bit for that pin as visible in cycle `x` |
| `pin_in(i)` for index 15 and 22..31 | 0 |
| `SFLAGS` | committed value, plus the effect of the slot currently in W (forwarding) |
| Global CSRs | committed value visible in cycle `x` |
| FIFO status **[M2]** | occupancy visible in cycle `x` |

BIDIR pins always read the pad through the synchroniser, even while driven.
In simulation the testbench must loop `uio_out` back to `uio_in` for bits with
`uio_oe == 1`, as the Tiny Tapeout pad does.

The pads apply `OD_MASK`: for `i` in 0..7 the chip drives
`uio_oe[i] = PIN_OE[i] & ~(OD_MASK[i] & PIN_OUT[i])` and
`uio_out[i] = PIN_OUT[i] & ~OD_MASK[i]`. An open-drain pin therefore pulls low
when `PIN_OUT[i]` is 0 and `PIN_OE[i]` is 1, and is released otherwise: **it
never drives high**, whatever order the three registers were written in, and a
1 in `PIN_OUT[i]` under `OD_MASK[i]` means "released" exactly as it does in the
write rules of 6.3 (D-023; the register views still read back what was
written, and `OUT0..5` are not affected).

## 4. Time

Per thread: `ACC` (24 bits), `NOW` (16), `TD` (16), `DT` (16), `TICK_SEEN` (1).

```
period = max(TICK_INT, 1) * 256 + TICK_FRAC          # in 1/256 clock units
at every edge:
    if ACC + 256 >= period:  ACC <= ACC + 256 - period ; tick = 1
    else:                    ACC <= ACC + 256          ; tick = 0
    NOW <= NOW + tick                                  # wraps at 2^16
    if tick: TICK_SEEN <= 1                            # set wins over clear
```

- Reset: `ACC = 0`, `NOW = 0`, `TD = 0`, `DT = 0`, `TICK_INT = 1`,
  `TICK_FRAC = 0`, so one tick per clock.
- The tick generator runs whether or not the thread is running.
- Any write to `TICK_INT` or `TICK_FRAC`, by a committed `CSRW` or by a host
  debug-space write, also sets `ACC <= 0` at the same edge (the clear wins over
  the accumulate; `NOW` does not tick at that edge). Firmware relies on it:
  writing back the value already there restarts the thread's tick grid at
  that edge, which is how a receiver hard-synchronises to a start bit.
- `TICK_INT = 0` is stored and read back as 0; the divider treats it as 1.
- `reached(a, b)` is `((a - b) mod 2^16) < 2^15`. It is a half-window
  comparison, so it is not monotone in `NOW`: with `TD` unchanged it goes true
  at `NOW = TD` and back to false once `NOW - TD` reaches `2^15`, which is
  where the window wraps (formal TIMER-1B proves that is the only way it can
  fall). A deadline more than `2^15` ticks in the past therefore reads as not
  reached again, and a `WAITD` against such a stale `TD` blocks instead of
  completing at once; firmware that may sit idle that long re-anchors with
  `SETD` first, as `firmware/uart_tx.loom` does after an idle `POP`.
- At the commit edge of every valid slot of the thread, `TICK_SEEN` keeps only
  what the slot did not see: `TICK_SEEN <= tick | (TICK_SEEN & ~seen)`, where
  `seen` is the value the slot read in its X cycle. A tick at the same edge
  sets it. (Until 2026-09-18 the rule cleared `TICK_SEEN` outright, which lost
  a tick landing at edge `x + 1`, between a slot's X cycle and its commit, so
  `WAITB 3` could miss ticks indefinitely; rtl-m2 question 4. RTL and golden
  model changed in the same commit.)

## 5. Per-thread architectural state and reset values

| State | Bits | Reset | Notes |
|---|---|---|---|
| `r0..r7` | 16 each | 0 | |
| `PC` | 10 | `RESET_PC[t]` | |
| `Z, C, T` | 1 each | 0 | `FLAGS` CSR = `{T, C, Z}` in bits 2:0 |
| `RS0, RS1, DEPTH` | 10, 10, 2 | 0 | return stack, `DEPTH` in 0..2 |
| `WAIT_ACTIVE` | 1 | 0 | a stalled instruction is in progress |
| `PREV_PINS` | 13 | 0 | `pin_in(0..12)` as seen in the thread's previous valid slot |
| `NOW, TD, DT, ACC, TICK_SEEN` | section 4 | 0 | |
| `TICK_INT, TICK_FRAC, OUTGRP, INGRP` | 16, 8, 10, 10 | 1, 0, 0, 0 | |
| `STEPS` | 16 | 0 | +1 at the commit of every valid slot, done or stalled |
| BE state (`SR, CNT, CRC, BE_*`, `CRC_*`) **[M2]** | 16, 5, 16, ... | 0 | 6.9 |
| BE encoder state `LVL, RUN, RVAL, PEND, HALF, FIRST` **[M3 slice A]** | 1, 3, 1, 1, 1, 1 | 0 | 6.9.1; also cleared by every write to `BE_CFG` |
| `INQ_CNT, OUTQ_CNT` **[M2]** | log2(`FIFO_DEPTH`)+1 each | 0 | 6.7; entries are not reset |
| `LAT_VALID, LAT_PIN, LAT_VAL` **[M2]** | 1, 5, 1 | 0 | 6.10 |
| `MEM_PEND, MEM_LD, MEM_RD` **[M3 slice B]** | 1, 1, 3 | 0 | 6.11; the held access address and store word (9, 16) are per-thread too but not host-visible |

Global: `RUN[3:0] = 0`, `HALTED[3:0] = 0`, `STEP_REQ[3:0] = 0`, `SFLAGS = 0`,
`OD_MASK = 0`, `PIN_OUT = 0`, `PIN_OE = 0`, the serializer's state (6.12.1). `BADOP` is a 16-bit register, reset
0: bits 3:0 are per thread, bit 14 is the host FIFO error (6.7, M2), bit 15 is
the host access error, the rest read 0; the host writes 1 to clear a bit. `RESET_PC[t] = t * (IMEM_WORDS / 4)`, so the
four threads never alias whatever the memory size (0, 64, 128, 192 for 256
words; `t * 0x100` for 1024). Instruction memory is **not** reset.

`CAPS` (read-only, 16 bits): `[2:0]` log2 of the FIFO depth, `[3]` FIFOs built,
`[4]` bit engine built (manual mode), `[5]` data memory built, `[6]` boot ROM
built, `[7]` deadline-latched `SETP` built (M2), `[8]` bit engine auto mode
built (M3 slice C; never set, because slice C is not built: D-032), `[9]`
bit-engine encoders, stuffing and DIFF built (M3 slice A, 6.9.1), `[10]`
Ethernet serializer built (6.12, D-036), `[11]` zero, `[15:12]` log2 of
`IMEM_WORDS`. The M1
build with 256 words reads 0x8000; the M2 build with the 512-word macro reads
0x909A, and 0x929A with slice A, 0x92BA with slice B, 0x96BA with the
serializer.

ISA note: ISA 0.4.0 (2026-09-18) carries the encoding side of the M2 text:
bit 0 of `SETP` is the `D` field (assembler token `D`), `SHO` and `SHI` list
`Z` as a flag they set, and the CRC presets are stored in canonical `n`-bit
form for the assembler to left-align. The M1 RTL decodes `SETP ... D` as an
ordinary `SETP` until the M2 RTL builds the latch.

`PREV_PINS` is updated at the commit of every valid slot with the `pin_in`
values that slot saw in X, whatever the instruction was.

## 6. Instruction semantics

Notation: `next = (PC + 1) mod 2^10`; `rel` is sign-extended and branches go to
`(next + rel) mod 2^10`. Unless stated, an instruction is `done` in one slot,
commits `PC <= next`, and leaves flags and `WAIT_ACTIVE` alone. `Z` is always
"the 16-bit result is zero" for instructions listed as setting `Z`.

### 6.1 ALU, immediates, unary **[M1]**

| Instr | Result | C |
|---|---|---|
| ADD / ADDI | `a + b` | carry out of bit 15 |
| SUB / SUBI / CMP / CMPI | `a - b` (CMP, CMPI write nothing) | 1 if `a >= b` unsigned |
| AND OR XOR / ANDI ORI XORI | bitwise | 0 |
| SHL / SHLI by `n = amount[3:0]` | `a << n` | bit `16 - n` of `a` if `n > 0`, else 0 |
| SHR / SHRI | `a >> n` logical | bit `n - 1` of `a` if `n > 0`, else 0 |
| ROR | rotate right by `n` | bit 15 of the result if `n > 0`, else 0 |
| MOV | `a` | unchanged (MOV sets no flags) |
| NOT | `~a` | 0 |
| NEG | `0 - a` | 1 if `a == 0` |
| TEST | nothing written; `Z = ((rd & ra) == 0)` | 0 |
| REV | bit-reverse 16 | 0 |
| PAR | `rd = ra`; | XOR of all 16 bits of `ra` |
| SWAP | `{a[7:0], a[15:8]}` | 0 |
| LDI | `imm8` zero-extended | flags unchanged |
| LDIH | `{imm8, rd[7:0]}` | flags unchanged |

For three-operand ALU `a = ra, b = rb`. For ALUI `a = rd, b = imm6`
zero-extended, and the shift amount is `imm6[3:0]`. For unary `a = ra`; CMP and
TEST use `rd` as the left operand and `ra` as the right one. All except MOV,
LDI, LDIH set `Z`.

### 6.2 Control **[M1]**

- `JMP abs`: `PC <= abs`.
- `CALL abs`: `RS1 <= RS0; RS0 <= next; DEPTH <= min(DEPTH + 1, 2); PC <= abs`.
- `RET`: if `DEPTH > 0`: `PC <= RS0; RS0 <= RS1; DEPTH <= DEPTH - 1`; else
  `PC <= next`.
- `HALT`: `RUN[t] <= 0; HALTED[t] <= 1; PC <= next`.
- `Bcc rel8`: branch if the condition holds, else `next`.
- `DJNZ rd, rel8`: `rd <= rd - 1`; branch if the **new** `rd != 0`. No flags.
- `JP pin, v, rel6`: branch if `pin_in(pin) == v`.

### 6.3 Pins **[M1]**

Writable indices are 0..7 (BIDIR) and 16..21 (OUT). Writes to any other index
are ignored. A "pin write of value `b` to index `i`" means:

- `i` in 16..21: `PIN_OUT[i - 8] <= b` (register view in ARCHITECTURE 3.1).
- `i` in 0..7 with `OD_MASK[i] == 0`: `PIN_OUT[i] <= b`; `PIN_OE` unchanged.
- `i` in 0..7 with `OD_MASK[i] == 1`: `PIN_OUT[i] <= 0; PIN_OE[i] <= ~b`.

`OEP` and the host write `PIN_OE` with no open-drain qualification, and
`OD_MASK` can be set after a pin was driven high, so the promise that an
open-drain pin never drives high is kept at the pads, not by these rules; see
section 3.

All pin commits are bit-masked: a slot changes only the bits it writes.

- `SETP pin, v`: one pin write.
- `OEP pin, v`: `PIN_OE[pin] <= v` for `pin` in 0..7, else ignored.
- `OUT ra`: for `j` in `0 .. cnt-1`: pin write of `ra[j]` to index
  `(base + j) mod 32`, with `base = OUTGRP[4:0]`, `cnt = min(OUTGRP[9:5], 16)`.
- `IN rd`: `rd[j] = pin_in((base + j) mod 32)` for `j < cnt`, other bits 0,
  with `base = INGRP[4:0]`, `cnt = min(INGRP[9:5], 16)`. No flags.

### 6.4 Waits **[M1 except where noted]**

A wait-class instruction that does not complete commits `WAIT_ACTIVE <= 1`
and leaves `PC` unchanged; when it completes it commits `WAIT_ACTIVE <= 0` and
`PC <= next`. "First issue" means `WAIT_ACTIVE == 0` in X.

- `WAITD imm8`: on first issue `TD' = TD + imm8` (mod 2^16), otherwise
  `TD' = TD`. Commit `TD <= TD'`. `done` iff `reached(NOW, TD')`.
- `DLY imm8`: on first issue `DT' = NOW + imm8`, otherwise `DT' = DT`. Commit
  `DT <= DT'`. `done` iff `reached(NOW, DT')`. So `DLY 0` is a one-slot NOP.
- `SETD imm8`: `TD <= NOW + imm8`. Always one slot.
- `NOP`: nothing.
- Conditional waits. `cond` is:
  - `WAITP pin, v`: `pin_in(pin) == v`.
  - `WAITE pin, e`: with `p = PREV_PINS[pin]`, `c = pin_in(pin)`, for `pin` in
    0..12: rise `(!p & c)`, fall `(p & !c)`, any `(p != c)`; `e == 3` and
    `pin > 12` are never true.
  - `WAITS n`: `SFLAGS[n] == 1` (with forwarding). On `done` by condition,
    commit `SFLAGS[n] <= 0`.
  - `WAITB c` **[M2]**: 0 BE idle, 1 OUTQ not full, 2 INQ not empty,
    3 `TICK_SEEN == 1`. `WAITB` is built together with the FIFOs; condition 0
    additionally needs the bit engine and is `NOP` + `BADOP` without it, so for
    this one instruction `BADOP` depends on the operand.
  - Completion: if `cond`: `done`, and if the `T` bit of the instruction is set,
    commit `T <= 0`. Else if the `T` bit is set and `reached(NOW, TD)`: `done`,
    commit `T <= 1`. Else stall. Without the `T` bit the `T` flag is untouched.

Pulses shorter than one slot (4 clocks) can be missed by `WAITE`; this is a
documented property, not a bug.

Programming consequences worth knowing (all follow from the rules above):

- `TD` resets to 0 and `NOW` runs from reset, so the first `WAITD` of a program
  completes at once unless a `SETD` anchors the schedule first. Always `SETD`
  before the first deadline and after any unbounded wait.
- `PREV_PINS` resets to 0 and is refreshed by every valid slot, so a `WAITE`
  for a rising edge as the very first instruction of a thread fires
  immediately if the pin is already high. Execute any instruction first.

### 6.5 Shared flags **[M1]**

`SIG n`: `SFLAGS[n] <= 1`. `CLR n`: `SFLAGS[n] <= 0`. If the host writes
`SFLAGS` in the same cycle as a thread commit, the thread's effect wins on the
bits it touches.

### 6.6 CSR access **[M1 for 0x00-0x03, 0x09-0x0C, 0x10-0x15]**

`CSRR rd, n`: `rd <=` the CSR value visible in X, zero-extended; no flags.
`CSRW n, ra`: the CSR takes `ra` truncated to its width. Read-only CSRs ignore
writes; write-only and unimplemented CSRs read 0. CSRs that belong to a feature
that is not built (`SR`, `CNT`, `CRC`, `BE_*`, `CRC_*`, `ETX_*`) read 0 and ignore
writes **without** setting `BADOP`: only instructions set `BADOP`. `NOW` reads `NOW` in X.
`TID` reads `t`. `CSRW SFLAGS` ORs `ra[7:0]` into `SFLAGS`. `CSRW HOST_IRQ`
sets `SWIRQ[t]` (host-visible, host-cleared). `CSRW FLAGS` writes `{T, C, Z}`.
`CSRW TD` writes `TD`. `CSRW PIN_OUT/PIN_OE/OD_MASK` write the whole register.

### 6.7 FIFOs **[M2]**

Per thread `t`: `INQ[t]` (host to thread) and `OUTQ[t]` (thread to host), each
`FIFO_DEPTH` entries of 16 bits (a build parameter, a power of two from 2 to 8,
default 4, so the counts fit the 4-bit fields of the host status word)
with occupancy counts `INQ_CNT[t]` and `OUTQ_CNT[t]` in `0 .. FIFO_DEPTH`.
Counts reset to 0; entry contents are not reset. A push or pop takes effect at
an edge and is visible from the following cycle, like every other register.

- `PUSH ra`: `done` iff `OUTQ_CNT[t] < FIFO_DEPTH` as visible in X; the entry
  is appended at the commit edge. Otherwise stall.
- `POP rd`: `done` iff `INQ_CNT[t] > 0` as visible in X; `rd <=` the head
  entry and the entry is removed at the commit edge. Otherwise stall.
- Both use `WAIT_ACTIVE` exactly like the waits of 6.4 and change no flags.
  Between a thread's X cycle and its commit edge only the host can touch that
  thread's FIFOs, and the host can only pop OUTQ and push INQ, so the X-cycle
  decision can never be invalidated.
- Host push to `INQ[t]` (SPI FIFO space): accepted iff `INQ_CNT[t] <
  FIFO_DEPTH` as visible in the cycle before the commit edge; otherwise the
  word is dropped and `BADOP[14]` (host FIFO error) is set. Host pop from
  `OUTQ[t]`: the SPI port must present a word's first bit before it knows the
  host will clock the word out, so a pop is split in two. When the word is
  loaded into the shift register (at the end of the dummy byte or of the
  previous word) it **peeks**: the head if `OUTQ_CNT[t] > 0` then, else 0. The
  **pop** commits at the edge where the word's last bit has gone out, and only
  if the peek found an entry; an empty peek sets `BADOP[14]` at that edge. A
  word cut short by `CS_n` pops nothing. The word loaded while the previous
  word's pop is still in flight is the entry after the head, and needs
  `OUTQ_CNT[t] >= 2` as visible in the cycle the load is decided, a count that
  still includes the entry that pop is about to remove. Nothing is lost or
  read twice. A thread push or pop committing at the same edge is
  applied too: the new count is `count + pushes - pops`.
- `CTRL.RESET` of thread `t` also empties `INQ[t]` and `OUTQ[t]`.
- `WAITB c` conditions (6.4): 1 is `OUTQ_CNT[t] < FIFO_DEPTH`, 2 is
  `INQ_CNT[t] > 0`, 3 is `TICK_SEEN[t]`, 0 is "bit engine idle", which is
  always true: auto mode, which would have given it a meaning, is not built
  (D-032).

### 6.8 Host interrupt **[M2]**

`HOST_IRQ` (pad `uo_out[6]`) is a register, updated at every edge to
`any(IRQ_STAT & IRQ_EN) | any(IRQ_STAT2 & IRQ_EN2) | any(SWIRQ)` computed from
the values visible in the cycle before the edge, where `IRQ_STAT =
{SFLAGS[7:0], INQ_NOT_FULL[3:0], OUTQ_NOT_EMPTY[3:0]}` and `IRQ_STAT2 =
{12'b0, HALTED[3:0]}` (register addresses in `docs/HOST_PROTOCOL.md`). It is
level-sensitive: the host clears the cause, not the pin.

### 6.9 Bit engine, manual mode **[M2]**

Per-thread state: `SR` (16), `CNT` (5), `CRC` (16) and the CSRs `BE_CFG`,
`BE_PINS`, `BE_RELOAD`, `CRC_POLY`, `CRC_INIT`, all reset to 0. At M2 only
three `BE_CFG` fields exist: `DIR` (bit 1: 0 LSB first, 1 MSB first), `INV`
(bit 7: invert the pin level) and `CRC_EN` (bit 9). Writes to the other
`BE_CFG` bits are ignored and they read 0 until M3 builds them, so firmware can
detect what the engine supports; slice A (6.9.1) adds `ENC`, `STUFF` and
`DIFF`. `BE_PINS = {in[9:5], out[4:0]}` holds two pin indices.

- `SHO`: `b = DIR ? SR[15] : SR[0]`. One pin write (6.3 rules, open drain
  included) of `b ^ INV` to pin index `BE_PINS.out`. `SR <= DIR ? {SR[14:0],
  1'b0} : {1'b0, SR[15:1]}`. `CNT <= (CNT == 0) ? 0 : CNT - 1`, and `Z = (new
  CNT == 0)`; `C` and `T` unchanged. If `CRC_EN`, the CRC is updated with `b`.
- `SHI`: `s = pin_in(BE_PINS.in) ^ INV`. `SR <= DIR ? {SR[14:0], s} : {s,
  SR[15:1]}`, so after `n` LSB-first bits the value sits in `SR[15:16-n]` and
  `STSR r` then `SHRI r, 16-n` right-aligns it. `CNT` and `Z` as for `SHO`. If
  `CRC_EN`, the CRC is updated with `s`.
- CRC update with bit `x`, serial and MSB-first on a left-aligned register:
  `fb = CRC[15] ^ x; CRC <= {CRC[14:0], 1'b0} ^ (fb ? CRC_POLY : 16'h0000)`. An
  `n`-bit CRC lives in `CRC[15:16-n]` with its polynomial and initial value
  left-aligned the same way (`poly << (16 - n)`); the program does that
  alignment, from the canonical values `isa.yaml`'s `crc_presets` give. The
  bits enter the register in transmission order.
- `LDSR ra`: `SR <= ra`. `STSR rd`: `rd <= SR`. `CRCI`: `CRC <= CRC_INIT`.
  `STCRC rd`: `rd <= CRC`. None changes flags. `CSRR`/`CSRW` reach `SR`,
  `CNT`, `CRC` and the configuration CSRs as well.
- With `CNT` as the loop counter a transmit loop needs no general register:
  `load: LDSR r0; CSRW CNT, r1; bit: SHO; WAITD 1; BNZ bit` is three slots per
  bit.

Auto mode (`MODE`, `RXTX`, `AUTOPULL`) was **[M3 slice C]**, optional under
D-025 and D-026, and is **not built** (D-032): those fields read 0 and ignore
writes, `CAPS[8]` reads 0, and this document has no cycle-exact text for it
(`docs/ARCHITECTURE.md` 8 describes the shape it would have had). `SHO`/`SHI`
executed while the bit engine is not built are `NOP` + `BADOP`, as section 9
says.

#### 6.9.1 Encoders, stuffing and the differential output **[M3 slice A]** (D-026)

Slice A stores three more `BE_CFG` fields: `ENC` (bits 4:3: 0 NRZ, 1 NRZI,
2 Manchester; 3 is reserved and is stored as 0), `STUFF` (bits 6:5: 0 none,
1 USB, 2 CAN; 3 is reserved and is stored as 0) and `DIFF` (bit 10). `MODE`
(bit 0), `RXTX` (bit 2), `AUTOPULL` (bit 8) and bits 12:11 read 0 and ignore
writes (slice C is not built, D-032). `CAPS[9]` reads 1 and `VERSION` reads 3 from
slice A on; a build without slice A is the M2 engine of 6.9 exactly (the
golden model builds it as the feature `BEENC` on top of `BE`).

Per-thread encoder state, all reset to 0 and cleared by every write to
`BE_CFG` (by `CSRW` or by the host) and by `CTRL.RESET`, and by nothing
else (a write of `BE_PINS`, `SR` or `CNT` leaves it): `LVL` (1, the NRZI
line level), `RUN` (3) and `RVAL` (1, the length and the value of the current
run of equal bits), `PEND` (1, a stuff bit is due), `HALF` (1, the Manchester
half-bit phase) and `FIRST` (1, the bit kept between the two halves). The
host reads and writes them at debug 0x27 (`docs/HOST_PROTOCOL.md`).

Both instructions stay one slot, leave `C` alone, and set `Z = (CNT == 0)`
after the instruction whether or not `CNT` changed. A "data bit" is a bit
that enters or leaves `SR`; a stuff bit is not one, never touches the CRC,
and leaves `CNT` alone. With `STUFF == 0` the run state is not updated and
`PEND` stays 0; with `ENC != 2`, `HALF` and `FIRST` are not touched.

**Run accounting**, applied after a bit `x` has been sent or received, data
or stuff, when `STUFF != 0`: if `x == RVAL` then `RUN <= min(RUN + 1, 7)`,
else `RUN <= 1; RVAL <= x`. `PEND <= 1` when the new run is six 1s
(`STUFF = 1`, USB) or five equal bits of either value (`STUFF = 2`, CAN). The
stuff value is 0 for USB and `~RVAL` for CAN. A stuff bit starts the next run
(CAN's rule; for USB it is a 0, so the count of 1s restarts at 0).

`SHO`, in this order:

1. The bit sent, `x`. With `ENC = 2` and `HALF == 1` there is none: this is
   the second half of the bit kept in `FIRST` (step 3). Otherwise, if
   `STUFF != 0` and `PEND == 1`, `x` is the stuff value and `PEND <= 0`, with
   `SR`, `CNT` and the CRC unchanged; else `x = DIR ? SR[15] : SR[0]` is a
   data bit and `SR`, `CNT` and the CRC follow 6.9.
2. Run accounting on `x`, if there was one.
3. Encoding into the level `l`: NRZ `l = x`; NRZI `l = x ? LVL : ~LVL` (a 0
   toggles, as USB has it) and `LVL <= l`; Manchester (IEEE 802.3: a 0 is
   high then low, a 1 low then high), with `HALF == 0`: `FIRST <= x`,
   `l = ~x`, `HALF <= 1`, and with `HALF == 1`: `l = FIRST`, `HALF <= 0`. A
   Manchester bit is two `SHO`.
4. The pin write of `l ^ INV` to index `BE_PINS.out` (6.3 rules, open drain
   included). With `DIFF == 1` a second pin write, of `~(l ^ INV)` to index
   `(BE_PINS.out + 1) mod 32`, lands at the same edge, as one `OUT` of a
   two-pin group would; an index that is not writable is ignored, as in 6.3.

`SHI`, in this order:

1. The sample `p = pin_in(BE_PINS.in) ^ INV`.
2. Decoding into the bit received, `s`: NRZ `s = p`; NRZI `s = (p == LVL)`
   and `LVL <= p`; Manchester, with `HALF == 0`: `FIRST <= p`, `HALF <= 1`
   and there is no bit (steps 3 and 4 are skipped), and with `HALF == 1`:
   `s = p`, `HALF <= 0`, and `T <= 1` if `FIRST == p` (no transition in the
   middle of the bit).
3. If `STUFF != 0` and `PEND == 1`, `s` is a stuff bit: it is dropped (`SR`,
   `CNT` and the CRC unchanged), `PEND <= 0`, and `T <= 1` unless `s` is the
   stuff value (0 for USB, `~RVAL` for CAN). Otherwise `s` is a data bit and
   `SR`, `CNT` and the CRC follow 6.9.
4. Run accounting on `s`.

`T` is set by a violation and never cleared by `SHI`; firmware clears it with
`CSRW FLAGS` or lets a timed wait clear it. The timed waits of 6.4 set `T`
on a timeout too, so a receiver clears `T` before a frame and tests it after
the `SHI`s, not after a wait. `HALF` cannot be read by the thread either, so a
Manchester receiver that may have left a frame between the two halves of a
bit writes `BE_CFG` before the next frame, which clears it. The loops that
result: USB
low-speed transmit and receive are `SHO; WAITD 1; BNZ` and `SHI; WAITD 1;
BNZ` at a tick of 33.33 clocks (`TICK_INT = 33, TICK_FRAC = 85`), three of
the eight slots per bit, with NRZI, stuffing, CRC5/CRC16 and D+/D- done by
the engine and SYNC, PID, EOP (an `SE0` written with two `SETP`) and the
handshake done by firmware; Manchester is `SHO; WAITD 1; SHO; WAITD 1; BNZ`
at a half-bit tick; a data bit leaves `SR` on the first `SHO` of its two
and enters it on the second `SHI`, so a loop that ends on `Z` leaves the
transmitter between the halves of its last bit and the receiver after it.
The thread cannot read `PEND`, so a frame whose
stuffing runs up to a fixed-form field sends that field's first bit through
the engine as a data bit, and a due stuff bit goes out before it: CAN's CRC
delimiter is sent as a sixteenth bit of the CRC field (`SR = CRC | 1`).
Where the next field is not a data bit (USB's EOP), the program probes for a
due stuff bit instead (`firmware/README.md`, `usb_ls_device`).

### 6.10 Deadline-latched pin write **[M2]** (D-016)

`SETP pin, v, D` (the `D` form, encoding bit 0 set) does not write the pin.
It stages the write in the thread's latch `LAT = {LAT_VALID, LAT_PIN[4:0],
LAT_VAL}`: at the commit edge `LAT_VALID <= 1, LAT_PIN <= pin, LAT_VAL <= v`,
replacing any write already staged. A staged write is applied, and
`LAT_VALID` cleared, at the first later edge `e` at which either

1. `NOW` ticks at `e` to exactly the value of `TD` (TD not written at `e` by
   the thread's own slot), or
2. `TD` is written at `e` by the thread's own slot (a `WAITD` first issue,
   `SETD` or `CSRW TD`) and `reached(NOW', TD')` holds for the values `NOW'`
   and `TD'` visible after `e`.

A host debug write of `TD` is not a rule-2 write, and at its own edge it is
invisible to rule 1, which compares against the `TD` value before the edge;
from the next edge on rule 1 sees the written value. So a staged write lands
on the thread's own deadlines and on the exact tick, never on a host action.
(D-028, 2026-09-22. Until then a host `TD` write was a rule-2 write, which put
the host's thread decode and write data in the latch-fire logic, the
slow-corner path of `docs/AREA.md`. RTL and golden model changed in the same
commit.)

In words: the staged write lands on the thread's next deadline, whichever
instruction set it. So `SETP TX, v, D` followed by `WAITD k` changes the pad
on the exact edge at which that deadline is reached, for any tick period,
integer or fractional;
case 2 covers a thread that was already late, which then writes at its `WAITD`
commit edge exactly as an ordinary `SETP` would. The staged write follows the
pin-write rules of 6.3 (open drain included). At an edge where a staged write
and a slot's ordinary pin writes both touch a pin, the ordinary write wins.
`CTRL.RESET` of the thread clears `LAT_VALID`. The latch is readable through
the debug space (`docs/HOST_PROTOCOL.md`, address 0x25).

### 6.11 Data memory **[M3 slice B]** (D-027)

Data memory is the instruction memory. `LD rd, ra, imm5` reads and
`ST rd, ra, imm5` writes the word at address `a = (ra + imm5) mod 2^16`,
taken modulo `IMEM_WORDS` (bits 8:0 with the 512-word macro); `imm5` is
zero-extended. Each takes exactly two slots of its own thread and no cycle of
any other thread's, and is never "late": the pair is the same length whatever
the other threads do.

1. **First slot** (`MEM_PEND == 0` in X, X cycle `x`): computes `a` and, for
   `ST`, reads `rd`. Commit at edge `x+2`: `MEM_PEND <= 1`, `MEM_LD <= 1` for
   `LD` and `0` for `ST`, `MEM_RD <= rd`, `WAIT_ACTIVE <= 1`, `PC` unchanged,
   flags unchanged, and the thread's held access (`a`, and the `rd` value for
   `ST`; per-thread state that is not host-visible). Its record has
   `tr_done = 0`, as a stalled slot's does.
2. **Completion slot**: the thread's next **valid** slot (`MEM_PEND == 1` in
   X). Its F cycle makes the access: the memory port carries the held `a`
   instead of `PC`, with a write of the held `rd` value for `ST`, taking
   effect at the edge that ends that F cycle and visible to fetches from the
   cycle after it. No instruction is fetched or decoded. The word the D stage
   receives is the word read for `LD` and unspecified for `ST`. Commit at the
   slot's W edge: for `LD`, `r[MEM_RD] <= the word read`; `MEM_PEND <= 0`,
   `WAIT_ACTIVE <= 0`, `PC <= next` (the `next` of the `LD`/`ST`); flags
   unchanged. For a running thread that slot starts at `x+2`, so the access
   is in cycle `x+2`, the word arrives in `x+3`, the X cycle is `x+4` and the
   commit edge `x+6`; for a thread stepped through the first slot, the next
   `STEP` is the completion slot, so stepping stays identical to running
   (section 7) and debug 0x28 shows the pending access in between. The
   completion slot is a valid slot for every rule that speaks of valid slots:
   `STEPS` counts it, `TICK_SEEN` keeps only what it did not see in its X
   cycle (section 4), `PREV_PINS` is refreshed.

`MEM = {MEM_PEND, MEM_LD, MEM_RD[2:0]}` is per-thread state (section 5),
readable and writable at debug 0x28; a host write there sets those three
bits and leaves the held address and store word as the thread's last access
left them. A completion stores exactly when `MEM_LD` is 0 at that slot,
whoever wrote it, and the store word is the one the thread's last `ST` held
(an `LD` holds its address only). (BUGS 11: until 2026-10-05 the RTL decided
the store from a hidden copy of the access type and let an `LD` replace the
held word; the golden model followed this text.) `CTRL.RESET` and a debug write of `PC` clear `MEM_PEND` and
nothing else (section 7), so a thread never completes an access it did not
start. Host IMEM access stays as section 7 says: it needs no slot in
flight, and a data access is a valid slot. A word written by `ST` is an
instruction word like any other: a thread that writes its own code sees the
new word at the next fetch of that address. The retire record of a
completion slot is in section 8. `CAPS[5]` reads 1 from slice B on, and
`VERSION` advances.

The assembler places data with `.org` and `.word` in words the programs do
not use (each thread's quarter of the memory is 128 words; the M2 programs
use 18 to 105) and counts `LD`/`ST` as two slots in the deadline check
(`isa.yaml` timing class `two_slot`). The host loads and reads back a data
image with the IMEM space it already has, so a device-emulation program (a
24C02: 256 bytes, one per word, or two per word packed) is loaded and dumped
with no new host feature.

Until slice B is built, `LD` and `ST` are `NOP` + `BADOP` (section 9).

### 6.12 Ethernet serializer **[ETX]** (D-036)

One shared transmit block. It takes 16-bit words from CSR writes, sends
them as a Manchester-coded frame with the preamble, the SFD and the FCS
added, ends the frame with TP_IDL, and drives TD+ and TD- on `uo_out[0]`
and `uo_out[1]` while it does. `CAPS[10]` reads 1 and `VERSION` reads 5
when it is built; a build without it reads the CSRs below as unimplemented
(0, writes ignored, no `BADOP`, as 6.6 says) and `pin_in(13)`, `pin_in(14)`
as 0. The golden model builds it as the feature `ETX`.

**6.12.4 and 6.12.5 are normative.** 6.12.6 is derived from them. If an
implementer finds 6.12.6 (or any example) disagreeing with 6.12.4 or
6.12.5, that is a spec bug to log in `docs/spec-questions/`, not a thing to
resolve locally.

Names. Every name in this section belongs to the serializer and is chosen
not to collide with a name this file already uses (`HALF`, `LVL` of 6.9.1,
the `C` flag, the `ph` counter, the stages `X`, `D`, `W`, the X cycle
`x`). Phases are written `P_IDLE` .. `P_TAIL` so that they are not the
configuration bits `PRE` and `FCS`. A bit value is `v`.

#### 6.12.1 State

All global (one copy, not per thread), all reset by `rst_n` to the values
given (section 5's global reset list includes them), and touched by nothing
else: not by `CTRL.RESET`, not by the host.

| State | Bits | Reset | Meaning |
|---|---|---|---|
| `HALFN` | 4 | 1 | `N = HALFN + 1` clocks a half bit |
| `PRE` | 1 | 1 | send the preamble and SFD before the data |
| `FCS` | 1 | 1 | send the FCS after the data |
| `IDL` | 4 | 6 | TP_IDL length in half bits |
| `EPH` | 5 values | `P_IDLE` | phase: `P_IDLE`, `P_PRE`, `P_DATA`, `P_FCS`, `P_TAIL` |
| `DIV` | 4 | 0 | clocks left in the current half bit, minus 1 |
| `HB` | 1 | 0 | 0 in the first half of a bit, 1 in the second |
| `POS` | 6 | 0 | the current bit's position in its field; in `P_TAIL`, half bits completed |
| `TXB` | 1 | 0 | the value of the bit being sent |
| `TXL` | 1 | 0 | the line level in `P_PRE`, `P_DATA` and `P_FCS` |
| `SH`, `SL`, `S1` | 16, 1, 1 | 0 | the word being sent; it is the last word; it has one byte |
| `HOLD`, `HV`, `HL`, `H1` | 16, 1, 1, 1 | 0 | the next word; valid; last; one byte |
| `LSEEN` | 1 | 0 | a last word has been accepted in this frame |
| `CRC32` | 32 | 0 | the CRC-32 register |
| `FDONE`, `UNDER`, `REF` | 1 each | 0 | sticky: a frame ended; it ended by underrun; a write was refused |

`BUSY = (EPH != P_IDLE)`. `RDY = !UNDER && (EPH == P_IDLE || ((EPH ==
P_PRE || EPH == P_DATA) && !LSEEN && !HV))`. `RDY` is the level firmware
polls; it is a conservative hint, not the acceptance rule. Acceptance is
decided only by 6.12.4 at the commit edge (a write at a load edge can be
accepted while `RDY` read 0 in the cycle before, and refused while it read
1; firmware never meets either case, because a `WAITP` in X cycle `x` is
followed by a `CSRW` committing at `x + 6` at the earliest).

Only the values of `ETX_CFG`, `ETX_STAT`, `pin_in(13)`, `pin_in(14)` and
the two pads are observable (6.12.7, 6.12.9); the RTL may encode the
state any way that reproduces them. In every reachable state, `POS < IDL`
holds in `P_TAIL` (the start and the tail rules make it so), and formal
may use it as an invariant.

#### 6.12.2 CSRs

| # | Name | R/W | Bits | Read value | Write |
|---|---|---|---|---|---|
| 0x16 | `ETX_CFG` | RW | 10 | `{IDL[3:0], FCS, PRE, HALFN[3:0]}` in bits 9:0 | stores bits 9:0 if `EPH == P_IDLE`; else ignored and `REF <= 1` |
| 0x17 | `ETX_DATA` | W | 16 | 0 | a data word, both bytes (6.12.4) |
| 0x18 | `ETX_LAST` | W | 16 | 0 | the last data word, both bytes |
| 0x19 | `ETX_LAST1` | W | 16 | 0 | the last data word, low byte only (bits 15:8 are not sent) |
| 0x1A | `ETX_STAT` | RW | 5 | `{REF, UNDER, FDONE, RDY, BUSY}` in bits 4:0 | bits 4:2 written as 1 clear `REF`, `UNDER`, `FDONE` (write 1 to clear); bits 1:0 ignored |

`ETX_CFG` reads 0x01B1 after reset (N = 2, `PRE`, `FCS`, `IDL` = 6) and
`ETX_STAT` reads 0x0002 (`RDY`). Bits not listed read 0. The ETX CSRs join
6.6's list of CSRs that belong to a feature that may not be built.

`IDL` at 10 Mbit/s: the block holds TD+ high for `N * IDL` clocks after a
last 0 and `N * (IDL + 1)` after a last 1 (the second half of a 1 is
already high), so at N = 2 and 40 MHz the reset `IDL = 6` gives 300 ns and
350 ns. Use 5 to 8 (250 to 400 ns after a last 0, 50 ns more after a last
1); larger values put the start-of-idle pulse outside the TP_IDL template
of clause 14.3.1.2.1, Figure 14-10 [S: subclause and figure confirmed by
the UNH-IOL 10BASE-Te test suite, test 14.1.7; the 250 ns minimum from
secondary sources only, unchecked]; 0 is for loopback tests. The block
does not enforce the range.

**Checked against IEEE 802.3-2022 (Section One), 2026-11-09.** The start of
idle, 14.3.1.2.1 and its template (Figure 14-11 in the text, drawn as "Fig
14-10"): from the zero crossing of the last transition, TD+ is at least
585 mV from 0.25 BT to 2.25 BT and may cross zero from 2.5 BT, so it is
positive for at least about 2.5 BT (250 ns); full amplitude may last no
later than 4.5 BT and the voltage is below +50 mV by 6.0 BT; a negative
swing after 2.5 BT is back within +-50 mV by 45 BT. `IDL`'s reset value
of 6 half bits gives 3 BT after a final 1 and 3.5 BT after a final 0 (the
extra transition of 14.3.1.2.1's CD0 rule), both inside. The signalling
rate is 10 Mb/s +-0.01 % (7.3.2), so a board clock of 40 MHz +-100 ppm at
N = 2 meets it.

Byte order: bit `k` of a data word is sent `k`-th, `k` = 0..15 (0..7 for
`ETX_LAST1`), so the low byte goes first and each byte goes LSB first, the
octet and bit order of IEEE 802.3 clause 3.3 [S: secondary, Wikipedia
"Ethernet frame"]. A frame of bytes `B0, B1, B2, ...` is the words
`{B1, B0}, {B3, B2}, ...`: two bytes a word, packed little-endian.

Timing: a `CSRW` to one of these CSRs with X cycle `x` commits at edge
`x + 2` like every write to shared state (section 2), and a `CSRR` in X cycle
`x` reads the value in cycle `x`. Only one slot is in W at any edge, so at
most one ETX write commits at any edge.

#### 6.12.3 The bit sequence

A frame of `M` words, the last of which has `b` bytes (1 or 2), carries
`NB = 16 (M - 1) + 8 b` data bits `d_0 .. d_{NB-1}` in the order of 6.12.2.
It sends, in this order:

1. If `PRE`: 64 bits `p_0 .. p_63` with `p_k = 1` for even `k`, `p_k = 0`
   for odd `k`, except `p_63 = 1`: seven octets 0x55 and the SFD 0xD5,
   each LSB first (clause 3.2.2, 3.2.3 [S: secondary]).
2. The data bits.
3. If `FCS`: 32 bits `f_0 .. f_31` with `f_j = ~CRC32[31 - j]`, where
   `CRC32` is the register after the last data bit (clause 3.2.9 [S:
   secondary]: the complement, the `x^31` term first).

`CRC32` is set to 0xFFFF_FFFF when a frame starts (with the first data
bit's update folded in when the frame has no preamble, 6.12.4) and, for
every data bit `v` when it begins (6.12.4), `fb = CRC32[31] ^ v; CRC32 <=
{CRC32[30:0], 1'b0} ^ (fb ? 32'h04C1_1DB7 : 32'h0)`. It does not change
during the preamble or the FCS. Check values [C]: for the nine ASCII bytes
`123456789` the 32 FCS bits as sent, read LSB first as a 32-bit number, are
0xCBF4_3926 (`zlib.crc32`), the octets 0x26 0x39 0xF4 0xCB on the wire; a
receiver that runs the same update over the data and the FCS bits ends with
0xC704_DD7B.

Each bit `v` is two half bits: the line level is `~v` in the first and `v`
in the second (a 0 is high then low, a 1 low then high, as 6.9.1 already
has it; clause 7.3.1.1 for 10BASE5, about 14.1.3 for 10BASE-T [S: number
unchecked; polarity secondary, Wikipedia "Manchester code"]). "High" is TD+
above TD- [S: not confirmed by a source; every 10BASE-T transmitter known
to the reviewer and to me]. Each half bit lasts exactly N clocks. The first
thing on the wire is therefore `TD+ = 0, TD- = 1`, the first half of
`p_0 = 1`.

#### 6.12.4 Every edge (normative)

At every edge `e`, with every right-hand side the value before `e` (in
cycle `e - 1`) and `w` the ETX write committing at `e`, if any:

```
bnd = (EPH != P_IDLE) && (DIV == 0)       # e ends a half bit
if EPH == P_IDLE:
    w is ETX_CFG:          store it                       (6.12.2)
    w is a data write:     if UNDER: REF <= 1  else: start (below)
else:
    if not bnd:            DIV <= DIV - 1
    else:                  advance                        (6.12.5)
    w is ETX_CFG:          REF <= 1, nothing stored
    w is a data write:     accept or refuse               (below)
w is ETX_STAT:  clear the sticky bits written as 1; a sticky bit whose
                set condition occurs at the same edge (FDONE at a
                release, UNDER at an underrun) is 1 after that edge,
                whatever it held before (set wins over clear). REF is set
                only by an ETX write and one ETX write lands per edge, so
                it never meets a clear
```

A **data write** is a write of `ETX_DATA`, `ETX_LAST` or `ETX_LAST1`; its
kind gives `last = (kind != ETX_DATA)` and `one = (kind == ETX_LAST1)`.

**Start** (edge `s`): `LSEEN <= last`, `DIV <= N - 1`, `POS <= 0`, and

- if `PRE`: `EPH <= P_PRE`; `HOLD <= w`, `HV <= 1`, `HL <= last`,
  `H1 <= one`; `CRC32 <= 0xFFFF_FFFF`; begin bit `p_0` (not a data bit);
- else: `EPH <= P_DATA`; `SH <= w`, `SL <= last`, `S1 <= one`, `HV <= 0`;
  begin data bit `w[0]`, and `CRC32` takes the update of 6.12.3 applied to
  0xFFFF_FFFF with `v = w[0]` (one assignment, not an initialisation
  followed by an update), so that after edge `s` the register already
  includes the first data bit, as it does after every later data bit
  begins.

**Begin bit `v`** at an edge: `TXB <= v`, `HB <= 0`, `DIV <= N - 1`,
`TXL <= ~v`; and if it is a data bit (other than at the start, above), the
CRC update of 6.12.3 with `v`.

**Accept or refuse** a data write at an edge `e` where `EPH != P_IDLE`: it
is **accepted** iff `EPH` is `P_PRE` or `P_DATA` before `e` and also after
`e`, `LSEEN == 0` and `UNDER == 0` (both before `e`), and either `HV == 0`
before `e` or the advance at `e` is a load (6.12.5) that takes `HOLD`.
Accepted: `HOLD <= w`, `HV <= 1`, `HL <= last`, `H1 <= one`, `LSEEN <=
last`; when the load takes `HOLD` at the same edge, `SH` gets the old
`HOLD` and `HOLD` the new word, and `HV` stays 1. Otherwise it is
**refused**: nothing changes but `REF <= 1`.

There is no bypass from the write bus into `SH`: `SH` is only ever loaded
from `HOLD`, or from the write at the start edge when `PRE == 0`.

#### 6.12.5 The advance at a half-bit boundary (normative)

At an edge `e` where `bnd` holds:

1. `EPH` is `P_PRE`, `P_DATA` or `P_FCS` and `HB == 0`: the second half.
   `HB <= 1`, `DIV <= N - 1`, `TXL <= TXB`.
2. `EPH == P_PRE`, `HB == 1`, `POS < 63`: `POS <= POS + 1`; begin bit
   `p_{POS+1}`.
3. A **load**: `HB == 1` and either `EPH == P_PRE` with `POS == 63`, or
   `EPH == P_DATA` at the word's last bit (`POS == 15`, or `POS == 7` if
   `S1`) with `SL == 0`. If `HV == 1` (before `e`): `SH <= HOLD`,
   `SL <= HL`, `S1 <= H1`, `HV <= 0` (unless a write is accepted at `e`,
   6.12.4), `POS <= 0`, `EPH <= P_DATA`; begin data bit `HOLD[0]`. If
   `HV == 0`: **underrun**: `UNDER <= 1` and enter the tail.
4. `EPH == P_DATA`, `HB == 1`, not at the word's last bit: `POS <= POS +
   1`; begin data bit `SH[POS + 1]`.
5. `EPH == P_DATA`, `HB == 1`, at the last bit of a word with `SL == 1`: if
   `FCS`, `EPH <= P_FCS`, `POS <= 0`, begin bit `~CRC32[31]` (not a data
   bit), where `CRC32` already includes the last data bit; else enter the
   tail.
6. `EPH == P_FCS`, `HB == 1`: if `POS < 31`, `POS <= POS + 1` and begin bit
   `~CRC32[30 - POS]` (not a data bit); else enter the tail.
7. `EPH == P_TAIL`: if `POS + 1 == IDL`, release; else `POS <= POS + 1`,
   `DIV <= N - 1`.

**Enter the tail** at `e`: `HV <= 0`; if `IDL == 0`, release at `e`; else
`EPH <= P_TAIL`, `POS <= 0`, `DIV <= N - 1`.

**Release** at `e`: `EPH <= P_IDLE`, `HV <= 0`, `LSEEN <= 0`, `FDONE <= 1`.
The release writes neither `UNDER` nor `REF`; an `UNDER <= 1` from rule 3
at the same edge (an underrun with `IDL == 0`) stands, so that frame ends
with `UNDER` and `FDONE` both set at `e`.

#### 6.12.6 Consequences (derived from 6.12.4 and 6.12.5)

With the start at edge `s` (so `s = x + 2` for the `CSRW` whose X cycle is
`x`), half bit `i` of the frame, `i` = 0, 1, 2, ..., starts at edge
`s + i N` and lasts N clocks; with `NBITS` bits sent, the tail starts at
`s + 2 N NBITS` and the release is at `s + N (2 NBITS + IDL)`.

- Call `K_m` the edge at which word `m` (`m` = 0 for the start word) is
  loaded into `SH`. With `PRE`, `K_m = s + 2 N (64 + 16 m)` while every
  word before it was full; without `PRE`, `K_0 = s` and `K_m = s + 32 N m`.
- Word `m + 1` is accepted by a write that commits at any edge from `K_m`
  (included: the load takes `HOLD` at that edge, so the write is accepted
  through the second case of the accept rule) to `K_{m+1} - 1` (included):
  a window of `32 N` edges (64 at N = 2). With `PRE`, `HOLD` holds word 0
  from `s` until `K_0 = s + 128 N`, so a write of word 1 before `K_0` is
  refused (`REF`); its window is `K_0 .. K_0 + 32 N - 1` (the 6.4 us of
  preamble in which the thread has nothing to do but fetch word 1).
  Without `PRE`, word 0 goes straight to `SH` at `s` and the window for
  word 1 is `s + 1 .. s + 32 N - 1`.
- A write that commits at `K_{m+1}` itself, or later, with nothing in
  `HOLD` is the underrun: the load at `K_{m+1}` finds `HV == 0`, the tail
  begins at that edge, and the write is refused because `EPH` after its
  edge is `P_TAIL` (or `P_IDLE` if `IDL == 0`).
- A frame whose feeder stops (a halted or reset thread, a slow loop) ends
  by itself: within `32 N + N IDL` clocks of its last accepted word's load
  if that word was not a last word (the underrun), and `96 N + N IDL` if it
  was and `FCS` is set (a normal end; `32 N + N IDL` without `FCS`). The
  block never needs an abort.
- Firmware leaves `PIN_OUT[8]` and `PIN_OUT[9]` at 0 across a frame, so the
  pads fall to the idle line at the release; the block does not check it.
- The interframe gap (96 bit times, 9.6 us, clause 4.4.2 [S: secondary])
  is firmware's: wait for `BUSY == 0`, then `DLY`. After a packet and its
  start of idle, the link test pulse sequence starts with a period of
  silence of 16 ms +- 8 ms (802.3-2022 14.2.1.1), so the NLP timer counts
  from the end of the start of idle, that is from the release.

#### 6.12.7 Pads and pins

- **Pads.** In every cycle `k`: if `BUSY`, `uo_out[0] = TDP` and
  `uo_out[1] = TDN` with `(TDP, TDN) = (TXL, ~TXL)` in `P_PRE`, `P_DATA`
  and `P_FCS` and `(1, 0)` in `P_TAIL`; if not, `uo_out[0] = PIN_OUT[8]`
  and `uo_out[1] = PIN_OUT[9]` as today (section 3). `uo_out[0]` and
  `uo_out[1]` are a mux of registers (`EPH`, `TXL`, `PIN_OUT[9:8]`),
  evaluated in the cycle in which they are seen, and are **not**
  re-registered: the value on the pad in cycle `k` is the function above
  of the state in cycle `k`. The frame's first half bit is therefore on the
  pad in cycle `s` (`TD+ = 0`, `TD- = 1`), and `PIN_OUT[9:8]` is back on
  the pad in the cycle that the release edge begins (`BUSY` is 0 in it).
  "The cycle after the release" below means that cycle. The pad still changes only
  at an edge. The mux is the last thing in `loom_pins` before the port.
- **`PIN_OUT` is untouched.** The block never writes it, and pin writes to
  indices 16 and 17 (by `SETP`, staged `SETP ... D`, `OUT`, `SHO` with or
  without `DIFF`, `CSRW PIN_OUT` or the host) still commit to `PIN_OUT` as
  6.3 says; while `BUSY` they do not reach the pad, and they show there
  from the cycle after the release. The other 22 pads are unchanged.
- **Reading back.** `pin_in(16)` and `pin_in(17)` stay the `PIN_OUT` bits
  (section 3), not the line.
- **Status pins.** `pin_in(13) = RDY` and `pin_in(14) = BUSY`, as visible
  in cycle `x` (no synchroniser, like 16..21). `WAITP`, `JP`, `IN` (through
  `INGRP`) and `SHI` read them. `WAITE` on them is never true, as for any
  index above 12 (6.4), because `PREV_PINS` holds indices 0..12 only.
  Index 15 and 22..31 still read 0. `PIN_IN` (CSR 0x13, host 0x0018) keeps
  reading 0 in bits 15:13, because `PIN_IN` is the view of the pads and
  these two are not pads.
- **Why OUT0 and OUT1.** They are the pads W-113's NLP program drives
  (`tenbaset_link.loom`: `.pins TDP = OUT0, TDN = OUT1`, with TD- held at 0;
  checked 2026-11-08 in the W-113 worktree), so NLPs and frames share them
  with no reconfiguration; they are outputs with no OE and no open-drain
  gating (section 3), so the change touches two bits of the pad mux and
  nothing in the `uio` path; and idle needs TD+ = TD- = 0 between frames,
  NLPs need TD+ high with TD- low, and frames need complementary levels:
  three states, which one pin cannot give. (Approved by Thomas, 2026-11-08.)
- **Sharing with NLP firmware.** NLPs are written only while `BUSY == 0`
  (the program tests `pin_in(14)` before each pulse, or the same thread
  sends both, which is simplest).
- **`BE_PINS`.** Nothing changes: a bit engine pointed at index 16 or 17
  writes `PIN_OUT`, which shows on the pad only while the block is idle.
- **Ownership and ISO-1.** The block is shared state, like `PIN_OUT`.
  Ownership is by convention (ARCHITECTURE 7): one thread writes the ETX
  CSRs. ISO-1's precondition gains "no other thread writes `ETX_*`", and
  the owner's view (`pin_in(13/14)`, `ETX_STAT`, `ETX_CFG`) then depends
  only on its own writes and the clock. A second writer is not undefined:
  its writes follow the rules above in commit order, and the assembler's
  whole-program check (ARCHITECTURE 7) can flag it.

#### 6.12.8 Declarations and the edits elsewhere

`isa/isa.yaml`, as the RTL change would add them:

```yaml
  0x16: {name: ETX_CFG,   rw: RW, bits: 10, doc: "ETX (Ethernet serializer, SEMANTICS 6.12) config {IDL[9:6], FCS[5], PRE[4], HALFN[3:0]}; reset 0x01B1; written only while idle"}
  0x17: {name: ETX_DATA,  rw: W,  bits: 16, doc: "ETX: next frame word, low byte first; starts a frame when idle"}
  0x18: {name: ETX_LAST,  rw: W,  bits: 16, doc: "ETX: last frame word, both bytes"}
  0x19: {name: ETX_LAST1, rw: W,  bits: 16, doc: "ETX: last frame word, low byte only"}
  0x1A: {name: ETX_STAT,  rw: RW, bits: 5,  doc: "ETX: {REF, UNDER, FDONE, RDY, BUSY}; write 1 to clear bits 4:2; reset 0x0002"}
```

and in `pins:`

```yaml
  13: {name: ETX_RDY,  dir: in, pad: "none (Ethernet serializer status)"}
  14: {name: ETX_BUSY, dir: in, pad: "none (Ethernet serializer status)"}
```

The `csrs` schema has no `reset` or `optional` key: `tools/loomisa` loads
each entry as a plain dict and uses only `name`, `rw`, `bits` and `doc`, so
the reset value and the feature name live in `doc`. CSR numbers 0x1B to
0x1F stay free. `meta.version` goes to "0.5.0" (new CSRs and pins, no new
instruction), and the header comment's "Frozen as 1.0 at milestone M1" is
corrected with it. Section 9 is unchanged: the block adds no instruction.

Decode: after the YAML edit and `python -m tools.loomisa gen`,
`loom_decode` provides `csr_etx_cfg`, `csr_etx_data`, `csr_etx_last`,
`csr_etx_last1` and `csr_etx_stat`. The write is `is_csrw & csr_etx_*` in
W with the W-stage write value; the read joins the `csr_rdata` mux in
`loom_core` with the value visible in X. Hand-written RTL never compares
the CSR field to 0x16..0x1A itself (CLAUDE.md).

`CAPS` reads **0x96BA** with the block: today's 0x92BA (`[15:12]` = 9,
bits 9, 7, 5, 4, 3, `[2:0]` = 2, `src/loom_top.v`) with bit 10 set.
`VERSION` reads 5.

The other edits the docs commit makes (D-036 step 1):

1. Section 2, the bullet "Pad outputs ... are registers": add "(for
   `uo_out[1:0]`, a two-way mux of registers selected by the serializer's
   `BUSY`, 6.12.7; the pad still changes only at an edge)".
2. Section 3, the table: a row "`pin_in(13)`, `pin_in(14)`: `RDY`, `BUSY`
   of 6.12 as visible in cycle `x`", and "any other index: 0" narrowed to
   15 and 22..31.
3. Section 5: `CAPS[10]` Ethernet serializer built, `[11]` zero; the
   example values gain "0x92BA with slice B, 0x96BA with the serializer";
   the global reset list gains "the serializer's state, 6.12.1".
4. Section 6.6: the list of CSRs of a feature that may not be built
   (`SR`, `CNT`, `CRC`, `BE_*`, `CRC_*`) gains `ETX_*`.
5. ARCHITECTURE 3.1: the index list (13 `ETX_RDY`, 14 `ETX_BUSY`, 15
   reserved) and the pad table's notes for `uo_out[1:0]`; ARCHITECTURE 5.1:
   the five CSRs; ARCHITECTURE 7: the ownership paragraph names the ETX
   CSRs; ARCHITECTURE 8.2's "the host computes" the FCS is replaced.
6. The `loom_pins.v` header comment ("13..15 reserved, read 0") changes in
   the RTL commit, not the docs commit.

#### 6.12.9 What the golden model must model, clock by clock

- All of 6.12.1 as state, updated at every edge exactly as 6.12.4 and
  6.12.5 say, from pre-edge values. The rules are written so that a literal
  transcription is correct; where two rules touch the same register at one
  edge, the text says which wins (`HV` at a load with an accepted write,
  `UNDER` at a release, sticky set against clear).
- The write stream: which ETX CSR the slot in W writes, with what value,
  committing at `x + 2`; the read values of `ETX_CFG`, `ETX_STAT`,
  `pin_in(13)` and `pin_in(14)` in every X cycle, since a `CSRR`, `JP`,
  `WAITP` or `IN` that reads them lands in the retire record (`tr_val`,
  `tr_done`, `tr_next_pc`, section 8).
- `uo_out[0]` and `uo_out[1]` in every cycle (6.12.7). The co-simulation
  harness already compares `uo_out`, `uio_out` and `uio_oe` every cycle
  (`docs/VERIFICATION.md`, the L2 row: retire record, pads, `HOST_IRQ`, guard
  registers, periodic full state); the model's `uo_out[1:0]` must
  therefore follow 6.12.7 from the first frame, or every Ethernet program
  diverges at edge `s`.
- Not required: the internal encoding of `EPH`, `DIV`, `POS` or `CRC32`,
  which no read exposes. The model must not read RTL state (section 10).
- The co-simulation generator: one thread writes the ETX CSRs, from random
  `ETX_CFG` values (every N, `PRE`, `FCS`, `IDL` including 0) with random
  gaps, and with bins that hit: each window end and one write slot either
  side (the load-edge accept with `HV == 1`; the underrun edge `K_{m+1}` with
  `HV == 0`; the slot before it). One thread's writes land on every fourth
  edge and every load edge falls on that grid (section 2, 6.12.6), so a
  single writer reaches `K +- 4`, not `K +- 1`; `K +- 1` needs a second
  writer, which is untested (below). Refused writes (before `K_0`, after a
  last word, in `P_TAIL`, at the release edge, while `UNDER == 1`);
  `ETX_STAT` clears, including one at the edge of a set; `CFG` writes while
  busy; the feeder halted or reset mid-frame; `CSRR ETX_STAT`, `IN` over
  13..14 and `JP 14` in the cycles of a start and a release; and pin writes
  to 16 and 17 during a frame. Two writers are allowed by the text but not
  generated: that case is **untested**.

#### 6.12.10 Properties for `formal/` (proposed IDs)

All are stated over reachable states (from reset); the induction may use
the invariant "in `P_TAIL`, `POS < IDL`" of 6.12.1.

- ETX-1 (pad shape): while `BUSY`, `uo_out[0] != uo_out[1]`, and in
  `P_TAIL` they are `(1, 0)`; while not `BUSY` they equal `PIN_OUT[9:8]`.
- ETX-2 (half-bit length): while `BUSY`, the pad pair changes only at the
  start edge, at edges `s + i N`, and at the release edge; every Manchester
  bit has a transition at its middle.
- ETX-3 (termination): from any reachable state, with no data write
  accepted, `BUSY` falls within `2 N (64 + 16 + 32) + N IDL` clocks
  (bounded proof).
- ETX-4 (no silent loss): every data write is accepted or sets `REF` at its
  commit edge.
- ETX-5 (isolation of the rest): `PIN_OUT`, `PIN_OE`, every thread's state
  and the other 22 pads are unchanged by the block (an extension of
  SCHED-2 and PIN-1).
- Re-proved: SCHED-1..4, TIMER-1B/C, TIMER-2, PIN-1, PIN-2, ISO-1 with the
  new precondition (6.12.7). ISO-1's miter compares the ETX state when the
  thread under test is its owner.

## 7. Run control and the host **[M1 subset]**

- The host changes `RUN`, `STEP_REQ`, `RESET`, `RESET_PC`, `SFLAGS`, pin
  registers, and (while the target thread is halted) debug state. A host write
  commits at a clock edge like any other register and is visible from the next
  cycle. If a host write and a thread commit hit the same register bits at the
  same edge, the thread wins.
- `CTRL.RUN` write: `RUN <= value`; bits going 0 to 1 clear `HALTED[t]`.
- Definitions. Thread `t` is **halted** (for debug access) iff `RUN[t] == 0`,
  `STEP_REQ[t] == 0` and no valid slot of thread `t` is in F, D, X or W. **No
  step in flight** (for IMEM access) means `RUN == 0`, `STEP_REQ == 0` and no
  valid slot anywhere in the pipeline. `HALTED[t]` is only the sticky record
  that a `HALT` instruction ran; it is not the access condition, so registers
  can be preloaded before a thread's first run.
- `CTRL.RESET` bit `t`: `PC <= RESET_PC[t]`, flags `<= 0`, `DEPTH <= 0` (the
  contents of `RS0`/`RS1` are left alone), `WAIT_ACTIVE <= 0`, and `TD <=` the
  `NOW` value visible in the cycle in which the host write commits. Registers
  and CSRs are untouched. From M3, the encoder state of 6.9.1 and `MEM_PEND`
  of 6.11 are cleared too. The host must only reset a halted thread; resetting
  a running thread is undefined.
- A host `STEP` that commits on the same edge at which the thread's F stage
  consumes an earlier `STEP_REQ` is lost (thread wins). The SPI port needs far
  more than 4 clocks per command, so this cannot happen through the pins.
- `STEP` write for thread `t`: `STEP_REQ[t] <= 1`; ignored if `RUN[t] == 1`. The
  next slot of thread `t` is valid and clears `STEP_REQ[t]` in its F cycle. A
  stepped wait that stalls leaves `WAIT_ACTIVE = 1`, exactly as in free
  running, so stepping `n` times is observably identical to running `n` slots.
- Debug writes to `PC` also clear `WAIT_ACTIVE` (and `MEM_PEND`, 6.11).
- Instruction memory is single-port. Host IMEM reads and writes are valid only
  while `RUN == 0` and no step is in flight; otherwise writes are dropped, reads
  return 0, and `BADOP[15]` (host access error) is set.
- `r0..r7` of thread `t` are readable and writable by the host only while
  thread `t` is halted (the register file ports are borrowed during that
  thread's bubble slots). While it runs, reads return 0 and writes are dropped.
  All other debug registers are readable at any time.

M1 builds: CTRL (`ID, VERSION, RUN, HALTED, RESET, RESET_PC, BADOP, CAPS,
SFLAGS, SFLAGS_CLR, OD_MASK, PIN_OUT, PIN_OE, PIN_IN`), IMEM, DEBUG, STEP.
FIFO and DMEM spaces read 0 and ignore writes until M2.

## 8. Retire record (for co-simulation)

`loom_core` exposes, for simulation and debug only, a record that is valid
during the W cycle of every valid slot:

| Signal | Meaning |
|---|---|
| `tr_valid` | a valid slot is in W |
| `tr_thread[1:0]`, `tr_pc[9:0]`, `tr_ir[15:0]` | which slot |
| `tr_done` | 1 if the instruction completes, 0 if it stalls |
| `tr_we`, `tr_rd[2:0]`, `tr_val[15:0]` | register write, if any |
| `tr_flags[2:0]` | `{T, C, Z}` **after** this slot |
| `tr_next_pc[9:0]` | `PC` after this slot |

The golden model produces the same record per slot, plus the X cycle number.
The harness compares them slot by slot and reports the first difference.

A completion slot of `LD`/`ST` (6.11, slice B) is a valid slot and produces
a record: `tr_pc` is the instruction's `PC`, `tr_done` is 1, `tr_we`,
`tr_rd` and `tr_val` are the `LD` write (none for `ST`), `tr_flags` and
`tr_next_pc` are as after the slot, and `tr_ir` is the word the D stage
received: the word read for `LD`, and for `ST` a value the memory backend
leaves unspecified, which the harness does not compare.

## 9. Reserved and unbuilt instructions

Any word that matches no instruction in `isa.yaml`, and any instruction whose
feature is not built, executes as `NOP` (one slot, `PC <= next`) and commits
`BADOP[t] <= 1`. `BADOP` is sticky until the host clears it.

## 10. What the model must be given

The model is deterministic given: the instruction memory image, the host
actions with the cycle at which each commits (observed from the RTL in
co-simulation, chosen freely in stand-alone use), and the pad input values at
every edge. It must never read RTL state to decide an outcome.
