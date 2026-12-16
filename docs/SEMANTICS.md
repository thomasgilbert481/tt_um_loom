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
| `pin_in(15)` | `RRDY` of 6.13 as visible in cycle `x` |
| `pin_in(i)` for index 16..21 | the `PIN_OUT` bit for that pin as visible in cycle `x` |
| `pin_in(22)` | `REND` of 6.13 as visible in cycle `x` |
| `pin_in(i)` for index 23..31 | 0 |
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
`OD_MASK = 0`, `PIN_OUT = 0`, `PIN_OE = 0`, the serializer's state (6.12.1), the receiver's state (6.13.3). `BADOP` is a 16-bit register, reset
0: bits 3:0 are per thread, bit 14 is the host FIFO error (6.7, M2), bit 15 is
the host access error, the rest read 0; the host writes 1 to clear a bit. `RESET_PC[t] = t * (IMEM_WORDS / 4)`, so the
four threads never alias whatever the memory size (0, 64, 128, 192 for 256
words; `t * 0x100` for 1024). Instruction memory is **not** reset.

`CAPS` (read-only, 16 bits): `[2:0]` log2 of the FIFO depth, `[3]` FIFOs built,
`[4]` bit engine built (manual mode), `[5]` data memory built, `[6]` boot ROM
built, `[7]` deadline-latched `SETP` built (M2), `[8]` bit engine auto mode
built (M3 slice C; never set, because slice C is not built: D-032), `[9]`
bit-engine encoders, stuffing and DIFF built (M3 slice A, 6.9.1), `[10]`
Ethernet serializer built (6.12, D-036), `[11]` Ethernet receiver built
(6.13, D-037), `[15:12]` log2 of `IMEM_WORDS`. The M1
build with 256 words reads 0x8000; the M2 build with the 512-word macro reads
0x909A, and 0x929A with slice A, 0x92BA with slice B, 0x96BA with the
serializer, 0x9EBA with the receiver.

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
that is not built (`SR`, `CNT`, `CRC`, `BE_*`, `CRC_*`, `ETX_*`, `ERX_*`) read 0 and ignore
writes **without** setting `BADOP`: only instructions set `BADOP`. `NOW` reads `NOW` in X.
`TID` reads `t`. `CSRR ERX_DATA` also pops (6.13.4). `CSRW SFLAGS` ORs `ra[7:0]` into `SFLAGS`. `CSRW HOST_IRQ`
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
  Index 23..31 still read 0 (15 and 22 are the receiver's, 6.13). `PIN_IN` (CSR 0x13, host 0x0018) keeps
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

### 6.13 Ethernet receiver **[ERX]** (D-037)

Draft 0.12, 2026-12-04 (draft 0.11 with W-183's `c1n`, the end word's
`LONG` bit, the gate 5 rows and the readings of gate 2's questions).

One shared receive block. It samples the receive line, recovers the bit
phase with a digital PLL, finds the preamble and the SFD, decodes the
Manchester bits, checks the CRC-32, finds the end of the frame, and
delivers the frame as 16-bit words through a 4-entry FIFO that firmware
reads with `CSRR ERX_DATA`, followed by one end word that says how the
frame ended. It drives no pad and reads no memory. `CAPS[11]` reads 1 and
`VERSION` reads 6 when it is built; a build without it reads the CSRs
below as unimplemented (0, writes ignored, no `BADOP`, 6.6) and
`pin_in(15)`, `pin_in(22)` as 0. The golden model builds it as the
feature `ERX`.

**6.13.2 and 6.13.4 to 6.13.6 are normative.** 6.13.7 is derived from them. A
disagreement between 6.13.7 (or any example) and those sections is a
spec bug to log in `docs/spec-questions/`, not a thing to resolve locally.

Names. Every receiver name starts with `R` or `Q_` or is listed here, and
none collides with a name this file already uses (`POS`, `CRC32`, `RDY`,
`BUSY` and the `P_*` phases of 6.12; `CNT`, `CRC`, `SR` of 6.9; `ph`;
the stages; the X cycle `x`; `rd`, the destination register). Phases are
`Q_OFF`, `Q_HUNT`, `Q_SFD`, `Q_DATA`, `Q_E1`, `Q_E2`. The sticky status
bits are `OVFL`, `ELOST` and `FALSC`; the live status bits `RRDY` and
`REND`; the end word's fields `DRIB`, `ONE`, `FCSOK`, `WLOST`, `CAUSE`
and `LONG` (6.13.6; `LONG` is fed by the octet counter `RLEN`). Also used: `OCT`, `NOCD`, `FOFF`, `FLUSH`; the board signals
`RXD`, `RXC`, `RXD1`, `RXD2`, `RXD3`; the carrier `CR`; the constants
`SPB`, `PM`, `PA`, `PB`, `NLOCK`, `NREC`, `NWALK`, `KS`, `KD`; the filter
limit `K` (local to 6.13.5, not 6.12.6's load edge `K_m`) and shift `S`;
the frequency vote `f`; the vote sum `vs` (not 6.9's received bit `s`);
`FOFF` is the bit draft 0.4 called `HOLD`, which 6.12 already uses for a
register; `OCT` is the mode bit (eight samples a clock), not the octet
flag `ROCT`; the end word `EW`; the samples `q0 .. q7`. A sample value
is `v`. 6.13.5 also uses `r`, `m`, `err`, `ph0` and `anyx`, and the
midrange and block detectors' local `t` (a sum of `RMN` and `RMX`, not
6.13.8's thread `t`), `d` (the block's phase vote), `B` (the block
length), `up` (a run's crossing direction), `tU`, `tD` (the sums of a
block's or the midrange record's rising and falling pairs) and `dc` (`RDO` rounded to samples;
not 6.13.5a's `c_i`, and named so that it does not collide with
6.13.5a's `u`); 6.13.5a lists
its own local names (`N`, `P`, `A`, `M`, `W`, `G`, `V`, `F`, `ce`, `u`,
`st`, `Ae`, `We`, `c_i`, `i1`, `iz`, `iv`), chosen so that none collides
with the edge `e`, the falling samples `Fi(e)`, the X cycle `x` or
6.13.8's thread `t`.

#### 6.13.1 The line, the board and the pins

The chip reads up to five logic inputs, all five dedicated inputs that
the host SPI leaves (`ui[4]` to `ui[6]` are the host's). The analog
front end (magnetics, termination, the receive filter, two comparators
and a tapped delay) is on the board, as the line driver is for 6.12.

| Pin index | Pad | Board signal | Used |
|---|---|---|---|
| 8 (IN0) | `ui[0]` | **RXD**: the data comparator, 1 while RD+ is above RD-; symmetric hysteresis and no offset | always |
| 9 (IN1) | `ui[1]` | **RXC**: the carrier (squelch) comparator, 1 while the pair carries signal above the squelch threshold | unless `NOCD` |
| 10 (IN2) | `ui[2]` | **RXD1**: RXD delayed by the board, about 3.125 ns | only if `OCT` |
| 11 (IN3) | `ui[3]` | **RXD2**: RXD delayed about 6.25 ns | only if `OCT` |
| 12 (IN4) | `ui[7]` | **RXD3**: RXD delayed about 9.375 ns | only if `OCT` |

With `OCT = 0` (the 2-sample mode, for a board without the delay line)
the block reads IN0 and IN1 only, and IN2 to IN4 are free for any other
use. With `OCT = 1` the block reads all five; they stay readable by
every thread (`pin_in(10..12)`, `WAITP`, `WAITE` behave as before), but
a program that needs IN2 to IN4 for something else cannot run beside
the receiver in that mode. BIDIR0 to 7 and the transmitter's outputs are
untouched in both modes.

**The data comparator has no offset.** An offset moves rising crossings
one way and falling crossings the other: at the smallest signal 802.3
asks for, 585 mV peak, a 5 MHz wave crosses zero at about 18.4 mV/ns, so
50 mV of offset is 2.7 ns on every crossing [E: W-141 SF-1]. Symmetric
hysteresis delays both directions alike and costs nothing. An idle line
may then read either value on RXD; the block ignores it, because a frame
needs 41 cells of mid crossings to start (6.13.5) and, unless `NOCD`, a
carrier.

**The carrier.** The squelch levels belong to the board: 802.3 asks the
receiver to reject pulses below 300 mV peak and to accept 585 mV to 3.1 V
[2nd: Intel 82555 manual; UNH-IOL 10BASE-Te test 14.2.2, citing
14.3.1.3.1]. RXC, a level comparator, drops around each zero crossing (a
585 mV signal against a 440 mV threshold is below it for about 27 ns of
each crossing [E: W-141 MF-4]). The block therefore takes carrier as "RXC
high within the last 8 clocks" (`CR`, 6.13.5), and uses it only as a
qualifier.

**Link pulses are read on RXC, not RXD** (W-146 SF-4).
`firmware/tenbaset_link_rx.loom` needs a pin that is "high while a
positive pulse is on the pair" and low otherwise (its header; it waits
for the level, `WAITP RD, 1` then `WAITP RD, 0`). RXD, with no offset,
does not give that: after a frame the line ends positive and decays to
zero inside the hysteresis, so RXD may stay 1, and a positive link pulse
then moves RXD only if its undershoot is deeper than the hysteresis,
which nothing guarantees. RXC is the squelch comparator the firmware's
header describes, so on this front end the firmware is built with
`.pins RD = IN1`. If the board's squelch is two-sided (high on the
undershoot as well), the firmware's pulse-width check sees the pulse and
its undershoot as one pulse or two; which one, and whether the check
still passes, is [U] until the board note fixes the squelch (W-148
`QUESTIONS.md` Q5). The block reads its inputs without changing them.
6.13.7 shows that link pulses cannot start a frame.

**The delay line.** Let `d1`, `d2`, `d3` be the delays of RXD1, RXD2,
RXD3 behind RXD as the sampling flops see them: the board's tap delays
plus the differences of the pads' input paths [U: the TT pad-to-pad
skew, including `ui[7]` against `ui[0]`, is not known]. 6.13.2 orders
the eight samples correctly for every `0 < d1 < d2 < d3 < min(t_hi,
t_lo)`, where `t_hi` and `t_lo` are the clock's high and low times. The
tolerance figures of 6.13.7 are stated **at the sampling flops**: `t_lo
/ 25 ns` within 45 to 55 %, and `d1`, `d2`, `d3` each within +-1 ns of
3.125, 6.25 and 9.375 ns (nominal: a quarter of a half clock apart). The
board's share of that is [E, until D-037 gate 6]: an oscillator at 48 to
52 % duty and taps within +-0.5 ns of the values chosen after STA; the
rest is the chip's: its clock path's duty distortion (QUESTIONS U2), the
offset of the falling branch's inverter after CTS (6.13.2, which moves
`q0 .. q3` against `q4 .. q7` exactly as a duty error does) and the pad
paths over the corners (the board can trim to one STA corner, not to
all). The order needs `d3 < min(t_hi, t_lo)` at the flops; at 45 % duty
that leaves 0.875 ns above the largest `d3` in the box (10.375 against
11.25 ns), and past it a single line edge reads as three crossings: a
cliff, not a slope, which no run has measured (W-152 SF-4). The board
note: a 4-tap delay (RXD and three taps about 3.125 ns apart) built as a
tapped delay line driven by the data comparator, the part named in the
note (QUESTIONS Q16: [U]; a logic buffer chain moves by tens of percent
over voltage and temperature and is not a way to meet +-0.5 ns), with
the tap values chosen after the first build's STA gives the `ui[0]` to
`ui[2]`, `ui[3]`, `ui[7]` path differences at the flops; the note says
which values were assumed. A board without the delay line leaves IN2 to IN4
free and runs `OCT = 0`.

**The clock.** Receive, like transmit (6.12), needs 40 MHz. The board
supplies it from a 40 MHz oscillator with 48 to 52 % duty (above) and within
+-100 ppm of 40 MHz over temperature and ageing (the tolerance figures of
6.13.7 are stated for that: 100 ppm here and 100 ppm at the sender,
W-146 SF-5), not from the
demo board's divided clock, whose odd divisors do not give 50 % [E: W-141
N-5]. The duty cycle sets `t_lo` (6.13.2).

#### 6.13.2 The sampler (normative)

For pad `ui[i]` (`i` = 0, 1, 2, 3, 7) and rising edge `e`:

- `Ri(e)` is the pad value sampled at rising edge `e`;
- `Fi(e)` is the pad value sampled at the **falling** clock edge that lies
  between rising edges `e - 1` and `e`.

Flops. The rising samples of the five inputs are the synchroniser of
section 3, unchanged: after edge `e`, its first flop holds `Ri(e)` and its
second `Ri(e - 1)` (the RTL reuses those flops; `pin_in(8..12)` still read
the second). New for the four data inputs IN0, IN2, IN3, IN4 (`i` = 0, 2,
3, 7): `FAi`, clocked on the falling edge, samples the pad (no reset: its
value is first used at edge 1, and edge 0 resets `FBi`); `FBi <= FAi` and
`FCi <= FBi` at every rising edge, both reset to 0. So from edge 2 on,
after edge `e`, `FBi = Fi(e)` and `FCi = Fi(e - 1)`. The `FAi -> FBi`
path is the only half-cycle path; STA checks it (12.5 ns at 40 MHz), and
`FBi` gives a second, full-cycle stage against metastability, as the
rising path has. `FA0`, `FA2`, `FA3` and `FA7` are the only flops in the
design with no reset and clocked on the falling edge (CLAUDE.md's Verilog
subset gains this exception, 6.13.9). The RTL puts the twelve flops
`FAi`, `FBi`, `FCi` (`i` = 0, 2, 3, 7) and the four synchroniser first
flops of the data inputs in one small module, so that they are placed
together and easy to find in the timing reports. The library has no
falling-edge flop; synthesis maps `FAi` onto a rising flop behind a clock
inverter [2nd: W-141 section F, Yosys 0.63 on a test library], so the
instant the falling sample is taken depends on where CTS puts that
inverter (D-037 gate 6 checks it). These twelve flops (four on the
falling edge) replace draft 0.5's six.

**What the block sees in cycle `k`** (`k >= 2`), oldest first:

| Sample | Value | Line time it shows, with the rising edge `k - 1` at 0 |
|---|---|---|
| `q0` | `F7(k - 1)` (RXD3) | `-t_lo - d3` |
| `q1` | `F3(k - 1)` (RXD2) | `-t_lo - d2` |
| `q2` | `F2(k - 1)` (RXD1) | `-t_lo - d1` |
| `q3` | `F0(k - 1)` (RXD) | `-t_lo` |
| `q4` | `R7(k - 1)` | `-d3` |
| `q5` | `R3(k - 1)` | `-d2` |
| `q6` | `R2(k - 1)` | `-d1` |
| `q7` | `R0(k - 1)` | `0` |

and `RXC(k) = R1(k - 1)`, the value `pin_in(9)` reads in cycle `k`. In
cycles 0 and 1 all eight samples are 0, and `RXC` is 0 (edge 0 is the
last edge with `rst_n` low, so after edge 1 the synchroniser's second flop
and `FCi` still hold their reset values). With `OCT = 1` the cycle's
samples are `q0 .. q7`, in that order; with `OCT = 0` they are `q3, q7`
(IN0 on both edges). The order is the line's time order for every `d1`,
`d2`, `d3` in the range of 6.13.1: at 8 samples a 25 ns clock the
spacings are `d3 - d2`, `d2 - d1`, `d1`, `t_lo - d3`, `d3 - d2`, `d2 -
d1`, `d1`, `t_hi - d3`, nominally 3.125 ns each at 50 % duty. At 45 or
55 % duty and taps 1 ns off the largest spacing is about 5.4 ns (the
sweeps of 6.13.7 cover those corners).

Metastability (W-152 N-6): the eight flops resolve independently, so
around one line edge the samples need not be a clean step (0, 1, 0, 1
is possible). In `Q_DATA` the first crossing in the window is taken and
the rest ignored, an error of at most one sample; in `Q_HUNT` a second
crossing in a cell is a chain start, so a torn edge restarts the chain.
It is rare, and the line model of 6.13.7 cannot show it.

The model is given `R0` to `R3` and `R7` (as today, the pad values at
every rising edge) and also `F0`, `F2`, `F3`, `F7` at every edge (section
10); it never needs the delays.

#### 6.13.3 State

All global, reset by `rst_n` to the values given (section 5's global reset
list includes them), touched by nothing else: not by `CTRL.RESET`, not by
the host (the host has no window on CSRs 0x1B to 0x1D).

| State | Bits | Reset | Meaning |
|---|---|---|---|
| `REN`, `OCT`, `NOCD`, `FOFF` | 1 each | 0 | enable; eight samples a clock (else two); ignore RXC; hold `RFRQ` at 0 (6.13.4) |
| `RPH` | 6 values | `Q_OFF` | phase: `Q_OFF`, `Q_HUNT`, `Q_SFD`, `Q_DATA`, `Q_E1`, `Q_E2` |
| `RHLD` | 1 | 0 | `Q_HUNT` is in its hold-off: no cell rules yet |
| `RQT` | 5 | 0 | consecutive cycles with no crossing during the hold-off, 0 .. 16 |
| `RPV` | 1 | 0 | the previous sample |
| `RPOS` | 5 | 0 | the next sample's position in its bit cell, 0 .. `SPB - 1` |
| `RNG` | 6 | 0 | the length of the current chain of good cells (`Q_HUNT`), 0 .. 41 |
| `RMC` | 1 | 0 | the current cell's mid crossing has been seen |
| `RVA` | 1 | 0 | the sample at position `PA` of the current cell |
| `RADJ` | 2 (-1, 0, +1) | 0 | cell length change pending at the cell's end |
| `RVOTE` | 12 (-2047 .. +2047) | 0 | the phase filter's accumulator, in sixteenths of a sample |
| `RFRQ` | 14 (-8191 .. +8191) | 0 | the frequency term: with `OCT = 1` the sum of `64 t` over the blocks of `Q_DATA` (6.13.5), halved at every lock (`RFRQ - (RFRQ >>> 1)`, 6.13.5's chain rule), with `OCT = 0` the sum of the phase errors seen in `Q_DATA`; since reset, the last change of `OCT` or the last write of `FOFF = 1`, saturating; not cleared between frames; not changed at a lock with `OCT = 0` |
| `RMN`, `RMX` | 5 each (-15 .. +15) | 0 | the smallest and largest phase error recorded by the midrange lock (`Q_HUNT`) or, with `OCT = 1`, in the current block of `Q_SFD` or `Q_DATA` (6.13.5) |
| `RBK` | 4 | 0 | with `OCT = 1`, the number of runs in the current block: 0 .. 7 in `Q_SFD`, 0 .. 15 in `Q_DATA` (6.13.5) |
| `RU0`, `RU1`, `RD0`, `RD1` | 5 each, signed (-15 .. +15) | 0 | with `OCT = 1`, min and max `err` of the rising (`RU`) and falling (`RD`) runs of the hunt's midrange record (`Q_HUNT`, -15 .. +15) or of the current `Q_DATA` block (-7 .. +7) (6.13.5) |
| `RUP`, `RDN` | 1 each | 0 | with `OCT = 1`, the midrange record, resp. the current `Q_DATA` block, holds a rising (`RUP`) or falling (`RDN`) run |
| `RDO` | 9, signed | 0 | with `OCT = 1`, the line's distortion offset (rising minus falling, samples, times 16): loaded at every lock from the record's limit differences (6.13.5, the offset load) and followed in `Q_DATA`; within -224 .. +224 (ERX-10: the load saturates and the `Q_DATA` pairs are within +-7), so no clamp |
| `RWLK` | 5 (-15 .. +15) | 0 | the walk still to do: cell steps owed to the midrange lock, signed |
| `RLOW` | 4 | 8 | consecutive cycles with `RXC == 0`, saturating at 8 |
| `REV` | 2 | 0 | the registered decision: 0 none, 1 a bit, 2 a missing transition |
| `RBIT` | 1 | 0 | the bit of a registered decision |
| `RSFR` | 8 | 0 | the last 8 bits decoded, newest in bit 7 (`Q_SFD`) |
| `RSW`, `RWB` | 16, 4 | 0 | the word being assembled; its bit count |
| `ROCT` | 1 | 0 | at least one whole octet in this frame |
| `RLEN` | 11 | 0 | the whole octets of this frame after the SFD, saturating at 1519: cleared when the SFD is found, plus 1 at every completed octet in `Q_DATA` until it reads 1519 (6.13.5); read only by the end word's `LONG` (6.13.6) |
| `RCRC` | 32 | 0 | the CRC-32 register (its own, not 6.12's `CRC32`) |
| `RCRCB` | 1 | 0 | the residue matched at the last octet boundary |
| `ROVF` | 1 | 0 | a word of this frame was dropped |
| `RCAUSE` | 2 | 0 | how this frame ended (6.13.6) |
| `RQ[0..3]` | 17 each | not reset | FIFO entries `{RQE, RQD[15:0]}`: `RQE = 0` a data word, `RQE = 1` the end word |
| `RQN` | 3 | 0 | FIFO occupancy, 0 .. 4 |
| `OVFL`, `ELOST`, `FALSC` | 1 each | 0 | sticky: a data word dropped; an end word dropped; a false start |

plus the sampler flops of 6.13.2: about 281 flops in all [E: W-141 SF-6
counted 185 for draft 0.1; draft 0.3 about 190; draft 0.4 about 207 with
`RFRQ` and `FOFF`; draft 0.6 adds 6 sampler flops, one bit of `RPOS`,
two of `RFRQ` and the 15 of `RMN`, `RMX`, `RWLK`; draft 0.8 adds the 4
of `RBK`; draft 0.9 the 28 of `RU0`, `RU1`, `RD0`, `RD1`, `RUP`, `RDN`
and `RDO`; draft 0.10 one more bit on each pair register and one fewer
on `RDO` (+3); draft 0.12 the 11 of `RLEN` (about 270 before it; its 11-bit increment and compare sit in part (b) beside the CRC, off the path through the samples); W-151's throwaway synthesis of the line logic counted 69 state
bits and 20 sampler flops for W-149's loop]. Mode constants, from `OCT` as visible in the cycle (the
limits `KS`, `KD` and every `K` are in sixteenths of a sample):

| | `SPB` (samples a bit) | `PM` (mid) | `PA` (first-half sample) | `PB` (decision) | `KS` (`Q_SFD`) | `KD` (`Q_DATA`) | `NREC` | `NWALK` |
|---|---|---|---|---|---|---|---|---|
| `OCT = 0` | 8 | 4 | 2 | 5 | 1024 | 2048 | 41 | 41 |
| `OCT = 1` | 32 | 16 | 8 | 23 | 1024 | 2048 | 9 | 33 |

`PA = PM - SPB/4`, `PB = PM + SPB/4 - 1`; `NLOCK = 41` in both modes.
`KS` and `KD` are the same in both modes (in sixteenths of the mode's
sample: the proportional loop then removes the same fraction, `16 / K`,
of a phase error a cell in both modes; W-149 had them doubled at 8
samples, and W-150 `LOOPS.md`
rows 9 and 10: with them doubled, as W-149 had them, the loop without
its frequency term lags a 200 ppm line by about 5 ns and lost up to 10
of 1,000 at 13.5 ns). `NREC` and `NWALK` are the chain lengths at which the midrange lock
starts recording and starts walking (6.13.5); with `OCT = 0` they equal
`NLOCK` and the lock is draft 0.5's (no midrange lock; the reasons are in
6.13.7). In `Q_HUNT` the limit is geared (6.13.5) and the same in both
modes. The **window**, where a mid crossing is looked for, is the
positions `PA + 1 .. PB` in `Q_SFD` and `Q_DATA`, and `1 .. SPB - 1` in
`Q_HUNT` (wide, so that a chain survives the preamble's jitter while its
phase is still being pulled in). A bit cell lasts `SPB` samples, `SPB -
1` or `SPB + 1` (the `RADJ` step), so a cell is about 4 clocks in both
modes, and one cell has at most one decision: at most one bit is decided
in any cycle.

Only `ERX_CTRL`, `ERX_STAT`, `ERX_DATA`, `pin_in(15)` and `pin_in(22)`
observe the block (6.13.4); the RTL may encode the state any way that
reproduces them. The FIFO's head pointer is an encoding detail.

#### 6.13.4 CSRs and status pins (normative)

| # | Name | R/W | Bits | Read value | Write |
|---|---|---|---|---|---|
| 0x1B | `ERX_CTRL` | RW | 5 | `{FOFF}` in bit 4, `{NOCD, OCT, REN}` in bits 2:0; bit 3 reads 0 | bits 4 and 2:0 stored; bit 3 (`FLUSH`) written as 1 empties the FIFO; every write also restarts the receiver (6.13.6), so a write in `Q_DATA`, `FLUSH` or not, also ends the frame |
| 0x1C | `ERX_STAT` | RW | 11 | `{FALSC, ELOST, OVFL, RCR, RFRM, RLCK, REND, RRDY, RQN[2:0]}` in bits 10:0 | bits 10:8 written as 1 clear `FALSC`, `ELOST`, `OVFL`; the rest ignored |
| 0x1D | `ERX_DATA` | R | 16 | `RQD` of the head entry if `RQN > 0`, else 0 | ignored |

Live bits of `ERX_STAT`, all functions of the state in the cycle read:
`RRDY = RQN > 0 && RQE(head) == 0`; `REND = RQN > 0 && RQE(head) == 1`;
`RLCK = RPH in {Q_SFD, Q_DATA}`; `RFRM = (RPH == Q_DATA)`; `RCR = CR`, the
filtered carrier of 6.13.5. `ERX_CTRL` reads 0x0000 after reset.
`ERX_STAT` reads 0x0000 after reset: its registered bits (10:8) reset to
0, the FIFO is empty, `RPH` is `Q_OFF`, and `RCR` is 0 because `RLOW`
resets to 8 and `NOCD` to 0. Bit 7 then follows the filtered carrier: it
reads 1 from the cycle after the first edge whose `RXC(k)` is 1 (at the
earliest cycle 3, 6.13.2). CSRs 0x1E and 0x1F stay free. The
ERX CSRs join 6.6's list of CSRs of a feature that may not be built.

**Reading `ERX_DATA` pops.** A `CSRR rd, ERX_DATA` in X cycle `x` writes
`rd` with the value above, as visible in cycle `x`; if `RQN > 0` was
visible in `x` it is a **pop**, which removes the head at the slot's commit
edge `x + 2` (6.13.6). A `CSRR` is one slot and never stalls, so every
such read is done. Only a thread's `CSRR` pops: no other instruction reads
CSRs, and the host's debug window (CSR 0x00 .. 0x0F) does not reach 0x1D.
A stepped `CSRR` pops exactly as a running one (section 7). No tool may
issue `CSRR ERX_DATA` to display state (the debugger, a trace printer, a
disassembler example): it would take a word from the owner.

**Status pins.** `pin_in(15) = RRDY` and `pin_in(22) = REND`, as visible in
cycle `x`, no synchroniser, like 13 and 14 (6.12.7). `WAITP`, `JP`, `IN`
and `SHI` read them; `WAITE` on them is never true (index above 12).
`PIN_IN` (CSR 0x13, host 0x0018) is unchanged and keeps reading 0 in bits
15:13. Index 23 .. 31 still read 0.

Timing: a `CSRW` to `ERX_CTRL` or `ERX_STAT` with X cycle `x` commits at
edge `x + 2`; a `CSRR` in X cycle `x` reads the cycle-`x` value. At most
one ERX write or one ERX pop commits at any edge (one slot is in W).

#### 6.13.5 Every cycle (normative)

At every edge `e`, the new state is computed in three steps, each from the
result of the one before, starting from the values in cycle `k = e - 1`:

1. **The line**, in four parts, in this order: (a) the carrier and the
   cycle's starting phase; (b) the registered decision; (c) the cycle's
   samples (6.13.2: eight with `OCT = 1`, two with `OCT = 0`), in time
   order, each through `step(v)`; (d) the cycle rules.
2. **The FIFO** (6.13.6): this edge's push (from step 1), pop and `FLUSH`.
3. **The CSR write** committing at `e`, if any (6.13.6), which wins over
   step 1 where both set a register.

**Order inside step 1.** The parts, the samples and the rules inside
`step(v)` are applied in the order written, and each reads the state as
everything before it in the same cycle left it. `<=` in 6.13.5 means "is
set to, for the rules and samples that follow"; only the state after the
last rule of step 3 is registered at the edge. Where two rules set one
register in the same cycle, the later one wins. `OCT`, `NOCD`, `FOFF`
and `REN` in step 1 are the values in cycle `k`, so a write's new values
apply from cycle `e` on.

**(a) Carrier and starting phase.** `CR = NOCD | (RLOW < 8)` from the
cycle-`k` values: carrier is RXC high within the last 8 cycles. `ph0` is
`RPH` in cycle `k`. Both are fixed for the rest of step 1.

**(b) The registered decision.** If `REV != 0` and `RPH` is `Q_SFD` or
`Q_DATA`, the decision is applied (below, "Applying a decision"). In every
case `REV <= 0`. So a decision taken by a sample of cycle `k - 1` acts at
edge `k + 1` (W-141 SF-7: the decision is registered, which takes the
CRC, the SFD compare and the FIFO push off the path through the samples).

**(c) `step(v)`** begins with `cross = (v != RPV)` and ends with `RPV <= v`
(every phase, every sample). In between, by `RPH` as left by everything
before: in `Q_OFF`, `Q_E1`, `Q_E2`, and in `Q_HUNT` while `RHLD == 1`,
nothing else. In `Q_HUNT` with `RHLD == 0`, `Q_SFD` and `Q_DATA`, the
**cell rules**, with `p = RPOS`:

1. If `p == PA`: `RVA <= v`.
2. If `cross` and `p` is in the window (6.13.3) and `RMC == 0`, and, in
   `Q_HUNT`, `CR == 1` and no detector run has happened earlier in this
   cycle (rule 2 of an earlier sample of the cycle ran the detector, as
   a vote or as a midrange record): a **mid crossing**. `RMC <= 1`, and
   the phase detector (below) runs with `err = p - PM`. ("Earlier in this
   cycle" is a cycle-local fact, not a register: it is false at the
   start of part (c). Every firing of this rule is a detector run,
   including one at `r >= NWALK`, where the midrange lock writes
   nothing: it still counts as a midrange record, as 6.13.5a's "a run"
   says (W-181 Q1).)

   Why. In `Q_HUNT` a second crossing in the window in one cycle is not a
   mid crossing, so rule 3 makes it a chain start: one run a cycle is
   what 6.13.5a needs to keep a single vote, and no vote that reads
   another, on the path through the samples (W-155 section 4 item 8; in
   `Q_SFD` and `Q_DATA` it holds already, 6.13.5a CF-3). With `CR == 0`
   a run in `Q_HUNT` is never observable, so none is taken: every
   crossing with `CR == 0` sets `RNG <= 0` (rule 3), so the first
   crossing after the carrier returns finds `RNG == 0` and is a chain
   start, which rewrites every register a run writes (`RVOTE`, `RADJ`,
   `RWLK`, `RMC`, `RPOS`; `RMN`, `RMX` are written before they are read)
   and nothing leaves `Q_HUNT` before it except an `ERX_CTRL` write,
   which clears the same registers; a cycle with `CR == 0` and no
   crossing runs nothing in either draft. So draft 0.7 and this text
   differ only in registers that no CSR, pin or later decision reads
   before they are rewritten. A second mid crossing in one hunt cycle
   needs two crossings within 8 samples, while a preamble's are a cell
   (32 samples) apart: on every line W-156 swept the rule never fired
   (its results are bit-identical with and without it, W-156
   `scr_base0.log`, `scr_base1.log`, at `OCT = 1` with `NOCD = 1`).
3. Only in `Q_HUNT`, and only if `cross`: the chain rule (below). It may
   set the cell position `p` used by rules 4 and 5.
4. Only if `RPH` (as rule 3 left it) is `Q_SFD` or `Q_DATA`, and `p ==
   PB`: a **decision**. If `RVA == v`, `REV <= 2` (a missing transition);
   else `REV <= 1` and `RBIT <= v` (a bit). The decision is only recorded
   here; it is applied in part (b) of the next cycle. Rule 5 and `RPV <=
   v` are done for this sample as for every other.
5. The position advances: if `p < SPB - 1`, `RPOS <= p + 1`. If `p >= SPB
   - 1` the cell ends: first, if `RPH` is `Q_HUNT` and `RMC == 0`, `RNG <=
   0` and `RWLK <= 0` (a cell with no mid crossing breaks the chain);
   then, if `RADJ == 0` and `RWLK != 0`, a **walk step**: `RADJ <=
   sign(RWLK)` and `RWLK <= RWLK - sign(RWLK)` (in every phase in which
   cell rules run); then, with `RADJ ==
   +1`, `RPOS <= SPB - 1` again and `RADJ <= 0` (the cell is one sample
   longer; `RMC` keeps its value, so the repeated visit ends the cell
   without breaking a chain); with `RADJ == -1`, `RPOS <= 1`, `RADJ <= 0`,
   `RMC <= 0` (one sample shorter); with `RADJ == 0`, `RPOS <= 0`, `RMC <=
   0`. (A repeated position `SPB - 1` decides nothing, since `PB < SPB -
   1`. It is a cell end again, so a positive walk can lengthen one cell
   by several samples, one a sample, while a negative walk shortens a
   cell by one sample and waits for the next cell end.)

**Phase detector** (rule 2). Let `r` be `RNG` as rule 2 sees it (before
rule 3). In `Q_HUNT` with `r >= NREC` the detector does not vote: it is
the **midrange lock** (below), and `RVOTE`, `RADJ` and `RFRQ` are
unchanged. With `OCT = 1` in `Q_SFD` and `Q_DATA` it is the **block
detector** (below), which votes the same way from a block's errors.
Otherwise (in `Q_SFD` and `Q_DATA` with `OCT = 0`, and in `Q_HUNT` with
`r < NREC`) it is a proportional detector with an accumulator, plus a
frequency vote in `Q_SFD` and `Q_DATA`. Both count in sixteenths of a
sample. The limit `K` is `KS` in `Q_SFD` and `KD` in `Q_DATA` (6.13.3:
1024 and 2048); in `Q_HUNT`
it is geared by `r`: 16 for `r` 0 or 1, 32 for 2 to 7, 64 for 8 to 15,
128 for 16 to 23, 256 from 24 on (with `OCT = 1` only the first three
are reached, since `NREC = 9`). The **frequency vote** `f` is 0 in
`Q_HUNT`; in `Q_SFD` and `Q_DATA` it is `f = floor((RFRQ + 2^(S - 1)) /
2^S)` with the shift `S` 9 in `Q_SFD` and 8 in `Q_DATA`: `RFRQ / 2^S`
rounded to the nearest integer, halves up, with `RFRQ` a signed 14-bit
number, from `RFRQ` as everything before this rule left it. That is
`(RFRQ >>> 8) + RFRQ[7]` in `Q_DATA` (-32 .. +32) and `(RFRQ >>> 9) +
RFRQ[8]` in `Q_SFD` (-16 .. +16), in both modes: two fixed shifts. (Draft
0.5's frequency vote in the hunt is dropped: with the midrange lock the
hunt votes only at `r` = 1 to 8 (the chain's crossings 2 to 9), at
gears 16 to 64, where draft 0.5's formula gave at most +-1; W-150's figures are measured on this
text, `f = 0` in `Q_HUNT` in both modes.) Let `vs = RVOTE + 16 * err + f`, formed exactly (it reaches
+-2,095 in `Q_DATA` with `OCT = 0`, so the adder needs 13 bits; only the
clamped result is stored; with `OCT = 1` `Q_SFD` and `Q_DATA` use the
block detectors' 15-bit sum below).

- If `vs >= K`: `RADJ <= +1`, `RVOTE <= min(vs - K, K - 1)`;
- else if `vs <= -K`: `RADJ <= -1`, `RVOTE <= max(vs + K, 1 - K)`;
- else `RVOTE <= vs` (`RADJ` unchanged).

Then, in `Q_DATA` with `OCT = 0` only and only if `FOFF == 0`, `RFRQ <=
max(-8191, min(8191, RFRQ + err))`.

**Block detectors** (rule 2 in `Q_SFD` and `Q_DATA` with `OCT = 1`; they
replace the vote above in those phases and that mode). With `err` the
run's error, `F` the value of `RFRQ` before the run, and `B` 8 in
`Q_SFD`, 16 in `Q_DATA`:

- the run's **direction** `up` is the sample that follows its crossing
  (`up = v`, the new level: 1 a rising crossing, a data bit 1; 0 a
  falling one, a data bit 0);
- in `Q_DATA`, for the run's direction (`RU0`, `RU1` if `up == 1`, else
  `RD0`, `RD1`): if `RBK == 0` or the block has no run of that
  direction yet (`RUP`, resp. `RDN`, before this run, is 0), both
  become `err`; else `RU0 <= min(RU0, err)`, `RU1 <= max(RU1,
  err)` (resp. `RD0`, `RD1`). The other pair is unchanged;
- if `RBK == 0`: `RMN <= err`, `RMX <= err`, and in `Q_DATA` `RUP <=
  up`, `RDN <= !up`; else `RMN <= min(RMN, err)`, `RMX <= max(RMX,
  err)`, and in `Q_DATA` `RUP <= RUP | up`, `RDN <= RDN | !up`;
- `RBK <= (RBK + 1) mod B`;
- if that makes `RBK == 0` (the block's last run, a **block end**;
  the same as `RBK == B - 1` before the run, CF-3's form, in every
  state of ERX-10, where `RBK <= 7` in `Q_SFD`; the two differ only
  outside it, so the model may use this form and the RTL CF-3's, and
  ERX-12 compares them on ERX-10's states only; W-181 Q6, W-182 Q3): `t =
  RMN + RMX` (the values just written, -14 .. +14). In `Q_DATA`, with
  `tU = RU0 + RU1` and `tD = RD0 + RD1` (the values just written):
  - if `RUP` and `RDN` are both 1 (the block has runs of both
    directions): `RDO <= RDO + floor((8 (tU - tD) - RDO + 8) / 16)`
    (the sixteenth of the difference rounded, halves up: an add of 8
    and an arithmetic shift right by 4; no clamp, ERX-10); `t` is
    unchanged;
  - else (one direction only) `dc = floor((RDO + 8) / 16)` (`RDO / 16`
    rounded, halves up, -14 .. +14), and `t <= t - dc` if `RUP`, `t <=
    t + dc` if `RDN`;

  then, still in `Q_DATA`, `d = 256 t`, and if `FOFF == 0`, `RFRQ <=
  max(-8191, min(8191, F + 64 t))`, with this `t` (-28 .. +28). In
  `Q_SFD`, `d = 256 t` if `|t| <= 6`, else `d = 0` (a block that saw
  one limit of two-level jitter only; `RFRQ` and `RDO` are not changed
  in `Q_SFD`). The block end is a **hit** if `t > 0` and `RMX == PB -
  PM` (+7), or `t < 0` and `RMN == PA + 1 - PM` (-7), with `t` as above
  (in `Q_DATA` after the correction of a one-direction block, if any;
  a two-direction block is not corrected) and `RMN`, `RMX` the values just written,
  in both phases and whatever `|t|`: a `Q_SFD` block that touched the
  window edge it leans toward is a hit even when `|t| > 6`, where its
  `d` is 0 (draft 0.11 counted a `Q_SFD` hit only with `|t| <= 6`;
  W-183 `sfdnc`). At every other run `d = 0` and there
  is no hit;
- the vote: at a hit, `RADJ <= sgn t` and `RVOTE <= 0` (the vote
  **saturates**: one sample's correction at this cell's end, whatever
  `RVOTE` and `f` were). Otherwise `vs = RVOTE + d + f`, formed exactly (`|vs| <= 2047 + 256 *
  28 + 32 = 9,247` in `Q_DATA`, a 15-bit adder, since a one-direction
  block's `t` can reach +-28 with `RDO` at +-224; `2047 + 1536 + 16`
  in `Q_SFD`), with `f` from `F` (the shift `S` and the limit
  `K` of the phase: 9 and `KS` in `Q_SFD`, 8 and `KD` in `Q_DATA`), and
  the three cases of the vote above (`RADJ` and `RVOTE`). `f` is taken
  from `RFRQ` before the run, so a block end's new term votes from the
  next run on (W-157: this keeps the 14-bit add of `RFRQ` out of series
  with the vote).

So every run adds the frequency vote `f`, and the phase error enters
once a block, as the block's midpoint times 512: in `Q_DATA` (sixteen
cells of `32 * midpoint` sixteenths) twice the proportional gain of
draft 0.7's `16 * err` a cell, with the error of the block's extremes
instead of each crossing's jitter. A block end corrects at most one
sample at its own cell end (`RADJ` is one step; the vote keeps at most
`K - 1`, which the next runs carry on), so "midpoint times 512" does not
mean several samples a block. The frequency term moves `64 t` a
block, eight times draft 0.7's `err` a cell (`8 t` a block) [E: the
proportional time constant is about 64 cells, and the term settles over
about five 64-octet frames from 0 without draft 0.12's halving (with it, on one run, the end-of-frame value was level from the third or fourth frame, W-183 `t813_c1.log`: 1,344, 1,504, 2,160, 1,976), 6.13.7; what removes the losses is
that the block midpoint carries almost none of the crossing jitter,
W-156 `RESULT.md` section 2]. In `Q_SFD` (blocks of 8, eight cells of
`64 * midpoint` against `KS` 1024) the same vote pulls the lock's phase
in within a few blocks: the hunt's midrange record can miss an extreme
of uniform jitter and lock up to about 2.5 samples off, which draft 0.7's
`Q_SFD` vote (`16 * err` a cell against 1024) could not remove before the
SFD (W-156 `RESULT.md` section 3, run 34). The clip at `|t| <= 6`
ignores a block of 8 that saw only one limit of two-level jitter (one
block in 128); blocks of 4 without it lost frames, and blocks of 4 with
it lost `d3d` frames at 8.0 ns (W-156 `RESULT.md` section 2). The block
length and the clip were each chosen on one screen, not swept. The clip
does not stop a hit (above): a block whose run reached the edge it
leans toward has a crossing one sample from a missing transition, and
leaving it unvoted lost a frame in draft 0.11's gate 5 grid (uni 14.0
ns, hub corner 5, run 266, the first frame after the change of sender:
the lock was about 2.5 samples off, the one `Q_SFD` block that reached
-7 read `t = -7` and did not vote, and the frame was lost after 24 data
bits; W-183 `RESULT.md` section 2). The clip cannot tell a phase step
from a run of crossings of one sign under two-level jitter: a block of
8 such crossings at one level 3 samples off reads `t = -6` and votes,
which is draft 0.12's second limit (6.13.7, W-183 section 1). A smaller
clip (4) removes that loss but loses a real lock residue that 6 keeps
(W-183 section 4, run 813), so the clip stays 6.

A hit saturates the vote because the window clips the record: a
crossing past `PB` (or before `PA + 1`) is not a run but a missing
transition, so a block that reached `+7` may come from a line lagging
by more than `t / 2`, and a crossing one sample later ends the frame.
In W-159's lost frame (14.0 ns, two-level jitter, the first frames
after a change of sender with `f` still learned on the old sender) the
line sat about 2.5 samples late with its late level at `+7`: the block
read `t = 5` (`-2 + 7`), `256 t` stayed under `KD` against `f = -4` a
run, and the next block was too late. A hit corrects one sample at
that block end. [E: measured on the model only.]

A run of equal data bits has all its mid crossings one way. Under
pulse-width distortion (`dcd`; 802.3 7.5.2.2's NOTE: "a steady shift
of the mid-bit transitions", W-140 `IEEE_7522.md`) they all sit at one
limit, so the midrange of such a block is off by that shift: without
`RDO` (draft 0.8) a `Q_DATA` block of 16 equal bits voted and learned
toward that limit, and draft 0.8 lost 214 of 4,000 broadcast frames
(48 destination bits all ones) at 13.5 ns (W-160 MF-1) and about 75 %
of mixed-payload frames under `dcd` (W-161 jobs 2189609-2189616, W-162
`RESULT.md` section 1). Random data gives blocks with both directions,
whose two midranges measure the shift, and so does every preamble: its
alternating bits cross mid-bit rising and falling in turn. So the
hunt's midrange record keeps the two directions apart, and the lock
loads `RDO` from them in sixteenths of a sample (the **offset load**):
every frame starts with its own sender's offset, measured on 12
crossings each way. The load compares the two directions' minima (`dl
= RU0 - RD0`) and their maxima (`dh = RU1 - RD1`) and takes the
difference nearer zero, 0 if they disagree in sign. Under pulse-width
distortion, and under two-level jitter once each direction has shown
both of its limits, `dl` and `dh` agree (to one sample) and the load is
the difference of the midranges, draft 0.10's value. Otherwise they
differ and the load is the smaller in size: never more than draft
0.10's load in size and never of the other sign. Under uniform jitter
that leaves the load a little short of a real offset (about 0.1 J in
the mean [E]; uniform jitter with pulse-width distortion was not run).
With two-level
jitter 1 frame in 1,024 has one direction's 12 crossings all at one
limit (probability `2 * 2^-12` a direction); then one of `dl`, `dh` is
the true difference and the other is `2 J` off. Draft 0.10 loaded
their mean, `J` samples off (about +-70 counts at 13.5 ns): that
frame's one-direction blocks were corrected 4 or 5 units of `t` the
wrong way, and a frame with no two-direction block did not relearn it
(W-171 MF-1: 6 of 14,000 all-ones frames lost at 14.0 ns `two`, every
one such a frame; draft 0.9 none). On a line with no real offset the
minmod takes the true one (0). With a real offset `D`, the two kinds of
event that move the directions apart leave `D` as the smaller
difference and the load is right; the two that move them together (1
frame in 2,048) make the smaller one `D - 2 J`, and the load is that,
or 0 if `2 J >= D`: short by `min(2 J, D)`, where draft 0.10 was short
by `J`. The load is never more than the true offset in size; a frame
of equal bits does not relearn it. With 6.75 ns of two-level jitter
and 6.75 ns of shift each way, 24 of 480 such all-ones and all-zeros
frames were lost (draft 0.10: 10 of 480; W-176 `r1.log`). A
per-direction mean of the 12 crossings (W-173 `hsm`) is no answer:
under two-level jitter its own spread (about +-28 counts at 13.5 ns)
lost frames that were not such events (W-173 `RESULT.md`). In
`Q_DATA` `RDO` follows
the difference of each two-direction block's midranges with a time
constant of 16 such blocks (about 260 bits); a one-direction block
subtracts it before it votes and learns. Holding such a block open
instead (W-161 `bd`) lost 6-10 % of frames after a change of sender
(the old `f` steered 400 bits), and a reference taken from the first
one-direction block (W-161 `dif`) lost frames under uniform jitter.
Draft 0.9 learned `RDO` in `Q_DATA` only and kept it across frames:
after a change to a sender whose pulse-width distortion is mirrored, a
frame that begins with a run of equal bits (a broadcast destination)
was corrected the wrong way and lost before any two-direction block
ended, frame after frame (W-166 MF-1: at 13.5 ns 440 to 760 of 800
broadcast frames, no recovery); and the first frame after `rst_n` was
decoded with `RDO = 0`, as draft 0.8 (W-166 SF-5: 5 of 40 first
broadcast frames, 13 of 40 first zero-padded ones). With the offset
load both measure 0 (6.13.7). The load replaces `RDO` rather than
moving it part way: moving it half way at the lock, or a quarter at
each `Q_SFD` block end, lost a mirrored sender's first frame (up to 58
of 800 at 13.5 ns and 61 at 14.0 ns; an all-ones first frame 40 of 40)
(W-167 `RESULT.md` section 3). The load assumes that the preamble's
crossings carry the data's pulse-width offset; W-171 SF-6 and W-173
measured what a mismatch costs (6.13.7). The load quantizes `RDO` to
steps of 16 (one sample of a limit difference), so `dc` is the loaded
`dm` (after its saturation to -14 .. +14) exactly, until the first
`Q_DATA` update. The `Q_DATA` gain (1/16) and the
saturation at +-224 were chosen on one screen, not swept; the update is
rounded (halves up), so a steady target is reached within -7 .. +8
counts from either side (draft 0.9's floor stopped a rising `RDO` up to
15 short, W-166 SF-2), and `Q_DATA` updates alone keep `RDO` within
-216 .. +217 (W-171 SF-2: +-224 is reached only by the load's
saturation).

`RBK` is set to 0 at the lock (chain rule) and when the SFD is found
("Applying a decision"), so the blocks of `Q_SFD` start at the lock and
those of `Q_DATA` at the frame's first data bit; a frame that ends
inside a block leaves `RBK`, `RMN`, `RMX` for the next lock to clear
(and `RMN`, `RMX` for the hunt to overwrite at `r == NREC`), and `RUP`,
`RDN`, `RU0`, `RU1`, `RD0`, `RD1` for the next midrange record or the
first run of the next `Q_DATA` block to overwrite (they are read only
at the lock, after the record's first run `r == NREC` has written
them, and in `Q_DATA`, after a run of the block has written them).
`RDO` is written only at a `Q_DATA` two-direction block end and at a
lock (the offset load), and cleared only by `rst_n` and by an
`ERX_CTRL` write that changes `OCT` (6.13.6); ERX-13 states it.
Entering `Q_HUNT`, a false start, `REN = 0` and `FLUSH` do not touch
it. With `FOFF = 1` it is loaded, learned and used as with `FOFF = 0`:
`FOFF` holds `RFRQ` only.

A late crossing (`err > 0`) lengthens the cell, an early one shortens it.
Each correction moves the cell by one sample (3.125 ns at `OCT = 1`,
12.5 ns at `OCT = 0`) and is applied at the cell's end. `RVOTE` is not
cleared at the lock or at the SFD: it enters `Q_SFD` within `+-63`
(`OCT = 1`) or `+-255` (`OCT = 0`) and `Q_DATA` within `+-1023`, and
simply continues. At most one correction is pending at a time, since a
cell has at most one mid crossing (`RMC`) and a walk step waits for
`RADJ == 0`.

**Midrange lock** (rule 2 in `Q_HUNT` with `r >= NREC`; only with `OCT =
1`, since `NREC = NLOCK` at `OCT = 0`). From the crossing that finds
`RNG == NREC` (the chain's 10th) on, the phase is held, and the errors of the next crossings are
recorded instead of voted; their midpoint then corrects the phase:

- if `r == NREC`: `RMN <= err`, `RMX <= err`;
- if `NREC < r < NWALK`: `RMN <= min(RMN, err)`, `RMX <= max(RMX,
  err)`;
- if `NREC <= r < NWALK`, the same per direction, with
  `up` the run's direction (as in the block detectors): if `r == NREC`,
  `RUP <= up`, `RDN <= !up`, and the pair of direction `up` (`RU0`,
  `RU1` if `up == 1`, else `RD0`, `RD1`) becomes `err`, `err`; else
  `RUP <= RUP | up`, `RDN <= RDN | !up`, and the pair of direction `up`
  becomes `err`, `err` if its flag (`RUP`, resp. `RDN`) before this run
  is 0, else the min and max of the pair with `err`. The other pair is
  unchanged;
- if `r == NWALK - 1`, after the line above: `RWLK <= m`, the midpoint
  `(RMN + RMX) / 2` rounded to the nearest integer, halves away from
  zero: with `t = RMN + RMX` (from the values just written), `m = (t + 1)
  >>> 1` if `t >= 0`, else `m = -((1 - t) >>> 1)`;
- if `r >= NWALK`: nothing (the phase is held while the walk runs).
  The crossing is still a mid crossing and a detector run (rule 2:
  `RMC <= 1`, and no second run in the cycle; W-181 Q1).

So with `OCT = 1` the crossings that find `RNG` = 9 to 32 (the chain's
10th to 33rd, 24 of them) are recorded, `RWLK` is written at the 33rd,
eight cell ends follow (after crossings 33 to 40), and the 41st crossing
locks. The cell is walked to the midpoint at the cell ends of rule 5: a
positive walk is taken whole at the next cell end (up to 15 repeated
visits in a row), a negative one a sample a cell: up to 8 before the
lock, the rest in `Q_SFD`. `err` is -15 .. +15 in `Q_HUNT` (the window is `1 .. SPB -
1`), so `RMN`, `RMX` and `RWLK` are 5-bit signed values. `RMN`, `RMX` are
read only by these rules and, with `OCT = 1` in `Q_SFD` and `Q_DATA`, by
the block detectors, which write them before they read them (`RBK == 0`
at the lock and at the SFD); `RWLK` is cleared wherever `RNG` is set to
0 or 1 (rule 5, the chain rule, the hold-off's end, entering `Q_HUNT`).
The 24 recorded runs are consecutive crossings, so 12 are rising and
12 falling on any line, preamble or not, and the offset load always has
both directions.
Why a midrange: for two-level jitter the mean of the preamble crossings
follows runs of crossings at one limit as if they were a phase; the
midrange is exact once both limits have appeared, and limited by the
sample grid for uniform jitter and pulse-width distortion (W-150
`LOOPS.md`).

**One cycle at a time.** The rules above define a cycle sample by
sample; 6.13.5a gives the same cycle in closed form, which the RTL must
use (W-151 `RESULT.md`: the literal chain does not fit 25 ns).

`RFRQ` is the loop's frequency term. In `Q_DATA` it adds `RFRQ / 256` of
vote a cell and a correction takes `KD`, so in steady state `RFRQ /
(256 * KD)` is the line's drift against the samples, in samples a cell:
200 ppm is 0.0064 samples a cell at `OCT = 1` (3.125 ns samples) and
0.0016 at `OCT = 0`, `RFRQ` about 3,355 and 839 [E]. With `OCT = 1` it
learns from the `Q_DATA` block detector, `64 t` a block (at most 896 a
block end of both directions, 1,792 a one-direction block end with
`RDO` at +-224); with `OCT = 0` it learns `err` a cell, as in draft 0.7. It
is not cleared between frames. With `OCT = 1` it is **halved at every
lock**: `RFRQ <= RFRQ - (RFRQ >>> 1)`, that is `RFRQ - floor(RFRQ /
2)`, which is `ceil(RFRQ / 2)`, half the value rounded toward plus
infinity (3 becomes 2, -3 becomes -1, -8191 becomes -4095, +8191
becomes +4096; 0 stays 0; +1 stays +1 and -1 becomes 0, so a positive
term never halves to 0, which does not matter to a vote since `f` is 0
below 128 in `Q_DATA`). With `OCT = 0` the lock leaves it alone.
Draft 0.7 had a quarter decay at the lock (`RFRQ - (RFRQ >>> 2)`);
drafts 0.8 to 0.11 had none, since the block detector carried the
first frame after a change of sender without it and the decay cost
one-sender margin (W-156 `RESULT.md` section 2). Draft 0.11's gate 5
grid then lost two first frames after a change of sender at 14.0 ns
(`uni`, mixed payloads, hub corners 5 and 6), each because the old
sender's term, of the wrong sign, worked against the phase votes: in
the corner 6 frame it took back about 3,000 sixteenths over 250 bits
where the votes needed 2,048 (W-183 `RESULT.md` sections 2 and 3). The
halving (W-183 `hdec`, with `sfdnc` its candidate `c1n`) keeps both
frames. A change of sender 400 ppm away therefore starts the next frame
with half the old sender's term, still of the wrong sign; the block
detector carries that frame through and relearns the term within a few
frames (6.13.7). The halving also lowers a settled sender's term: on
one `uni` 14.0 ns hub run (one sender at +200 ppm, warm-up frames 5 to
39) the term ended each frame at 1,827 to 2,523 (about 2,130 in the
middle) and so started the next, after the lock, at 914 to 1,262,
where draft 0.11's ended and started at 3,584 to 4,224 (about 3,840);
the rate's own value is 3,355, so with the halving the term of a
64-octet frame runs from about 32 % to about 63 % of the rate and the
block detector's `d` carries the rest on every frame (W-183
`logs/t813_c1.log` against `t813_d011.log`, `c1` being the halving
alone; one run, one corner, random payloads) [C]. Measured at `OCT = 1` without the halving
(drafts 0.8 to 0.11) it holds the rate plus what each frame's pull-in
adds: from `rst_n`, at +-200 ppm, it settles at 3,100 to 4,500 (median
about 3,750, 112 % of the rate's value), well inside its +-8,191 limit
(about +-490 ppm) (6.13.7), for random payloads; with the halving these
settling figures were not measured [U]; without `RDO` (draft 0.8), frames padded
with 46 zero octets under 12 ns of pulse-width distortion drove it to
the limit (W-160 `pay.log`). Draft 0.9's `RFRQ` on such frames was not
recorded [U: W-162 logged lost frames, not `RFRQ`]. At `OCT = 0` the limit is about +-1,950 ppm, and the learning
figures are draft 0.6's and older (W-150 `rfrq7.log`; draft 0.5's
4-sample mode, W-146 `long.log`, `learnt.log`, `big.log`); with `OCT =
0` a change of sender is not measured, so hub segments in that mode set
`FOFF = 1`. Entering `Q_HUNT` does not clear it; `rst_n` does, and so
does an `ERX_CTRL` write that changes `OCT` or writes `FOFF = 1`
(6.13.6). The same rate is a different `RFRQ` in the other mode. With
`FOFF = 1`, `RFRQ` stays 0, `f` is 0, and with `OCT = 1` the block
detectors' `d` is the only phase correction (6.13.7 measures it);
`RDO` goes on being loaded, learned and used: `FOFF` does not touch it. `FOFF
= 1` clears `RFRQ`, so there is no way to keep a learnt value while
pausing the term; firmware that toggles the bit pays the settling time
again (W-146 N-9).

**Chain rule** (rule 3; `Q_HUNT`, a sample with `cross`):

- if `CR == 0`: `RNG <= 0`, `RWLK <= 0`, and nothing else in this rule;
- else if `RNG == 0`, or the crossing was not a mid crossing (rule 2 did
  not fire: outside the window, or a second crossing in the cell): a
  **chain start**. `RNG <= 1`, `RMC <= 1`, `RADJ <= 0`, `RVOTE <= 0`,
  `RWLK <= 0` (`RFRQ` is not touched), `RVA <= ~v`, and `p` is taken as
  `PM` for rules 4 and 5 (so `RPOS <= PM + 1`): this sample is the new
  cell's mid;
- else (a mid crossing with `RNG >= 1`): `RNG <= RNG + 1`; if that makes
  `RNG == NLOCK` (41), **lock**: `RPH <= Q_SFD`, `RSFR <= 0`, `RBK <= 0`
  (`RWLK` keeps its value); with `OCT = 1`, `RFRQ <= RFRQ - (RFRQ >>>
  1)` (the **halving**, `ceil(RFRQ / 2)`; with `OCT = 0` `RFRQ` keeps
  its value), and `RDO <= 16 * max(-14, min(14, dm))` (the **offset
  load**), where, from the pairs as the midrange record left them (the
  registered values: the record's last run was at `r = NWALK - 1`, at
  least eight cells earlier), `dl = RU0 - RD0` and `dh = RU1 - RD1`
  (each -30 .. +30, six bits signed), and
  `dm = 0` if either of `dl`, `dh` is 0 or they have opposite signs (`dl <= 0 <= dh`
  or `dh <= 0 <= dl`), else `dm = min(dl, dh)` if both are positive and
  `dm = max(dl, dh)` if both are negative (the one nearer 0). `RUP` and
  `RDN` are both 1 at every lock (the record's 24 runs are consecutive
  crossings and alternate in direction) and the load does not read them.
  Rules 4 and 5 then run for this sample in `Q_SFD`, with `p` unchanged, so the lock cell decides its bit when its `PB`
  sample comes, in this sample or a later one (W-141 SF-10), if the
  locking crossing is at `p <= PB`; a locking crossing at `p > PB` (24
  to 31 at `OCT = 1`, 6 or 7 at `OCT = 0`) leaves the lock cell
  undecided, since its `PB` sample went by in `Q_HUNT` (W-146 SF-8).

**Applying a decision** (part (b); `RPH` is `Q_SFD` or `Q_DATA`):

- `REV == 2`, a missing transition: in `Q_DATA` the end of the frame with
  `RCAUSE <= 0` (6.13.6); in `Q_SFD` a false start.
- `REV == 1`, the bit `b = RBIT`, in `Q_SFD`: `RSFR <= {b, RSFR[7:1]}`. If
  the new `RSFR == 0xD5` (the SFD 10101011 in line order, clause 3.2.2
  [2nd: as 6.12.3]): `RPH <= Q_DATA`, `RCRC <= 0xFFFF_FFFF`, `RSW <= 0`,
  `RWB <= 0`, `ROCT <= 0`, `RCRCB <= 0`, `ROVF <= 0`, `RLEN <= 0`, `RBK <= 0` (the
  first block of `Q_DATA` starts at the first data bit). There is no limit on
  the bits searched (W-141 SF-9): a steady 5 MHz tone keeps `RPH ==
  Q_SFD`, and `RLCK` then reads 1, which is true.
- `REV == 1`, the bit `b = RBIT`, in `Q_DATA`: `RSW[RWB] <= b`; the CRC
  update of 6.12.3 on `RCRC` with `v = b` (`fb = RCRC[31] ^ b; RCRC <=
  {RCRC[30:0], 0} ^ (fb ? 0x04C1_1DB7 : 0)`); `RWB <= RWB + 1` (mod 16).
  If the old `RWB` is 7 or 15 (an octet is complete): `ROCT <= 1`,
  `RCRCB <= 1` iff the updated `RCRC == 0xC704_DD7B`, else 0 [R: the
  residue of 6.12.3], and `RLEN <= RLEN + 1` if `RLEN < 1519`, else
  `RLEN` unchanged (it saturates at 1519: "more than 1518 octets" is
  all the end word needs). If the old `RWB == 15`: a **data push** of `{0, RSW
  with bit 15 = b}` at this edge.

Since part (b) comes before the samples, a bit that finds the SFD puts
the same cycle's samples in `Q_DATA` (filter limit `KD`, shift 8).

**Entering `Q_HUNT`** (from a false start, from `Q_E2`, or by an
`ERX_CTRL` write): `RPH <= Q_HUNT`, `RHLD <= 1`, `RQT <= 0`, `RNG <= 0`,
`REV <= 0`, `RPOS <= 0`, `RMC <= 0`, `RADJ <= 0`, `RVOTE <= 0`, `RWLK
<= 0` (`RMN` and `RMX` need no clear: they are written before they are
read, at `r == NREC`; nor does `RBK`, which the lock clears). `RFRQ` is not cleared: it carries the rate learned from earlier frames; nor is `RDO`, which the next lock's offset load replaces. A
**false start** is entering `Q_HUNT` and `FALSC <= 1`. The hold-off (W-141 SF-2)
keeps a frame that was cut short from being hunted again inside its own
payload: no cell rule runs until the line has shown no crossing for 16
consecutive cycles (400 ns; the gap between frames is 9.6 us).

**(d) The cycle rules**, after the last sample, in this order:

1. **Carrier lost.** If `RPH` is `Q_SFD` and `CR == 0`: a false start. If
   `RPH` is `Q_DATA` and `CR == 0`: the end of the frame with `RCAUSE <=
   1` (6.13.6).
2. **Hold-off.** If `ph0 == Q_HUNT`, `RPH == Q_HUNT` and `RHLD == 1`:
   `RQT <= 0` if any of this cycle's samples had `cross`, else `RQT <= RQT
   + 1`; if that makes `RQT == 16`, `RHLD <= 0`, `RNG <= 0` and `RWLK <=
   0`.
3. If `ph0 == Q_E1`: if `RWB >= 8`, a data push of `{0, {8'h00,
   RSW[7:0]}}` at this edge. `RPH <= Q_E2`.
4. If `ph0 == Q_E2`: an **end push** of `{1, EW}` at this edge (6.13.6).
   Then, if `REN`, enter `Q_HUNT`; else `RPH <= Q_OFF` and nothing else:
   `RNG`, `RPOS`, `RMC`, `RADJ`, `RVOTE`, `RWLK`, `REV`, `RHLD` and
   `RQT` keep their values (W-181 Q5, W-182 Q4). No rule reads them in
   `Q_OFF`, and the only way out of `Q_OFF` is an `ERX_CTRL` write with
   `w[0] = 1`, which enters `Q_HUNT` with its clears, so an RTL that also clears them here
   is equal at every CSR and pin.
5. **The carrier filter**, in every phase: `RLOW <= 0` if `RXC(k)`, else
   `RLOW <= min(RLOW + 1, 8)`.

Rules 3 and 4 test `ph0`, so a `Q_E1` reached during this cycle (by part
(b) or by rule 1) waits for the next cycle. At most one push happens at an
edge: a data push from part (b) needs `ph0 == Q_DATA`, and rules 3 and 4
need `ph0` `Q_E1` or `Q_E2`.

**Timing that follows.** A decision recorded by a sample of cycle `k`
acts at edge `k + 2`: a word whose last bit is decided in cycle `k` is
pushed at edge `k + 2`; a missing transition decided in cycle `k` puts
`RPH` in `Q_E1` at edge `k + 2`, a one-byte last word is pushed at edge
`k + 3` and the end word at edge `k + 4`.

#### 6.13.5a One clock in closed form (normative for the RTL)

6.13.5 part (c) **defines** a cycle as `step(v)` applied to its samples
one after another, and the golden model computes it that way. **The RTL
must not.** W-151 synthesised one `OCT = 1` cycle of **W-149's loop
(draft 0.5's loop on 8 samples: no midrange lock, no walk)** three ways
(Yosys and ABC on the sg13cmos5l liberty, no wires; W-151 `RESULT.md`):
eight chained `step(v)` took 37.1 ns at the slow corner, eight chained
steps with the vote adders moved after the chain 26.5 ns, and a closed
form of the kind below 11.1 ns, against 25 ns (22 ns at sign-off),
before routing, which on Loom has made paths 2 to 3 times slower.
**This subsection's closed form adds the walk (CF-1's run of visits),
the midrange record and the block detectors.** W-157 synthesised a
throwaway RTL of it as draft 0.8 reads (`fin`: one hunt run a cycle and
none with `CR == 0`, both block detectors, `f` from the registered
`RFRQ`, no decay) with the same flow (Yosys, ABC `&nf -D 1000`, the
sg13cmos5l liberty, **no wires**): 7.80 ns of combinational delay at the
slow corner (8.29 ns at `-D 25000`), 8.28 ns flop to flop (typical 5.29,
fast 3.53), 9,582 cells (the line logic only: no CRC, word register,
FIFO or CSRs, W-155 `RESULT.md`); the critical path is `RPOS` -> CF-1's cell end
and walk steps -> the next `RWLK` (32 gates), with neither a hunt vote
nor the block detector on it (W-157 `RESULT.md` section "fin") [E:
throwaway pre-wire ABC estimates, noisy by about +-1 ns between similar
netlists; at W-151's 2.5 to 3x post-route factor 8.28 ns becomes 20.7 to
24.8 ns against 25 ns, and above 22 ns, the sign-off figure, from a
factor of 2.66 up; draft 0.9's additions (CF-3) were not timed]. Draft 0.8 before `f` was taken from the
registered `RFRQ` and without the `Q_SFD` blocks timed 8.85 ns (9.33 ns
flop to flop), with the block end's `RFRQ` add on the critical path.
D-037 gate 2 repeats the synthesis on the real RTL. So the RTL computes the state after
part (c) by this subsection: every quantity below is a function of the
registered state (after part (b)), `CR` and the cycle's samples, through
comparisons and priority selects over the sample index, and **no logic
may depend on the result of sample `i - 1`'s rules except through the
quantities named here**. This subsection is equal to `step(v)` applied
in order, for every state that meets the invariants of ERX-10; where the
two could be read differently `step(v)` decides, and the difference is a
spec bug (ERX-12 fails).

Notation, local to this subsection. `N` is the number of samples (8 or
2), `v_0 .. v_(N-1)` the samples in order (6.13.2), `v_(-1) = RPV`,
`c_i = (v_i != v_(i-1))`; sample `i` is a **crossing** if `c_i`. `P`,
`A`, `M`, `W`, `G`, `V`, `F` are `RPOS`, `RADJ`, `RMC`, `RWLK`, `RNG`,
`RVOTE`, `RFRQ` after part (b). `ce` is the cell-end index, `u` the
number of repeated visits, `st` the step of the cell's last visit, `Ae`
and `We` what the cell end reads, `i1` the cycle's first crossing, `iz`
its last chain start, `iv` a repeated visit; 6.13.5's `r`, `err`, `vs`,
`f`, `K`, `S`, `m`, `t`, `d`, `B`, `up`, `dc`, `tU`, `tD` keep their meaning. "A run" is a detector run of 6.13.5
rule 2 (a vote, or in `Q_HUNT` with `r >= NREC` a midrange record); a
run at sample `i` has `err` = (the position of sample `i`) `- PM`. After
the cycle `RPV = v_(N-1)`, and part (d) uses `anyx = OR c_i`. In
`Q_OFF`, `Q_E1`, `Q_E2`, and in `Q_HUNT` with `RHLD == 1`, nothing else
changes. The rest of this subsection is for the phases in which cell
rules run.

**CF-1. Positions and the cell end.** Until a chain start (CF-4), sample
`i` is at position `P + i` while `P + i <= SPB - 1`. Let `ce = SPB - 1 -
P`, the index of the first visit of position `SPB - 1` (the cell end;
there is none in the cycle if `ce > N - 1`). At the cell end, let `Ae`
and `We` be `RADJ` and `RWLK` as the samples before `ce`, and rules 1 to
3 of sample `ce` itself, left them (in `Q_SFD` and `Q_DATA` they are `A`
and `W`; in `Q_HUNT` see CF-4 and CF-5: a run at or before `ce`, the
break below, and with `CR == 0` any crossing at or before `ce`).

- **The break.** In `Q_HUNT`, if the cell end is in the cycle (`ce <= N
  - 1`) and `RMC` entering sample `ce`'s rule 5 is 0, the chain breaks
  there: `RNG = 0` from sample `ce` on and `We = 0`. This holds whether
  or not the cycle has a crossing; a cycle with no crossing changes
  nothing else but positions, `RADJ`, `RWLK` and `RMC` as below, and
  `RVA` by CF-2.
- **The visits.** Rule 5's visits form one run of position `SPB - 1`:
  with `u = [Ae == +1] + (Ae != -1 && We > 0 ? We : 0)`, samples `ce ..
  ce + u` are at `SPB - 1`, and sample `ce + u`, the **terminal visit**,
  ends the cell with the step `st = -1` if `Ae == -1`, or `Ae != -1` and
  `We < 0`; else `st = 0`. A sample `j > ce + u` is at position `j - ce -
  u - 1 + (st == -1 ? 1 : 0)`. (With `CR == 0` a crossing at a repeated
  visit ends the visits early, CF-5.)
- **Walk steps.** With `Ae != -1` and `We > 0`, a walk step is taken at
  each visit from `ce + [Ae == +1]` to `ce + u - 1` (`We` of them); with
  `Ae != -1` and `We < 0`, at the terminal visit only; otherwise at none.
  Each moves `RWLK` one toward 0. Only the visits with index at most `N -
  1` belong to this cycle; the rest are taken in the next cycle, which
  starts at `P = SPB - 1` with `RADJ = 0`. So with the cell end in the
  cycle (`ce <= N - 1`), `Ae != -1` and `We > 0`, the cycle takes
  `min(We, N - ce - [Ae == +1])` walk steps; that count is never
  negative, since `ce <= N - 1` gives `N - ce >= 1` (it is 0 when `Ae ==
  +1` and `ce == N - 1`). With `Ae != -1` and `We < 0` it takes one if
  the terminal visit `ce + [Ae == +1]` is at most `N - 1`, else none.
  With `Ae == -1`, or `We == 0`, it takes none. With no cell
  end in the cycle (`ce > N - 1`) it takes none, and the count above is
  not formed (W-182 Q5).
- **After the cycle.** `RPOS` is `P + N` if `ce > N - 1`; `SPB - 1` if
  `ce <= N - 1 < ce + u` (the visits go on into the next cycle; with `ce + u == N - 1` the terminal visit is the cycle's last sample and the formula below applies, giving 0 or 1);
  else the position formula above with `j = N`. `RWLK` is `We` less the
  walk steps of this cycle (CF-4 and CF-5 say where a run, a chain
  start or a crossing with `CR == 0` writes it instead). `RADJ` is 0 after visit `ce` (every visit
  consumes it), so after the cycle it is 0 if `ce <= N - 1`, unless a
  vote after the terminal visit set it (CF-4); if `ce > N - 1` it
  is `A` as the cycle's run, if any, left it.
- **`RMC`.** Entering sample `i`, `RMC` is `M`, or 1 after a run earlier
  in the cycle, for `i <= ce + u`; for `i > ce + u` it is 0, or 1 after a
  run after the terminal visit. After the cycle it is the same with `i =
  N`, unless a chain start set it (CF-4).

Proof sketch: a cell lasts at least `SPB - 1 >= N` samples, so a cycle
holds at most one cell end with its repeated visits; positions after the
terminal visit are at most `N - 1`, below `PA` (8 or 2); and a chain
start puts the position at `PM`, from which `N - 1` more samples stay
below `SPB - 1`. Repeated visits happen only with `RMC == 1`: `Ae == +1`
needs `RMC == 1` (ERX-10), and a walk step needs no break.

**CF-2. Rules 1 and 4.** Rule 1 fires only at sample `PA - P`, if `0 <=
PA - P <= N - 1` and no chain start came before it. Rule 4 fires only at
sample `PB - P`, if `0 <= PB - P <= N - 1`: in `Q_SFD` and `Q_DATA`, and
in the lock cell after a lock at run A at or before that sample (CF-4).
Neither fires after a chain start or after the terminal visit (positions
there are above `PM` or below `PA`). The two samples are `SPB / 2 - 1`
(15 or 3) apart, more than `N - 1`, so rule 4 always reads the
registered `RVA`: `REV <= 2` if `RVA == v_(PB - P)`, else `REV <= 1`,
`RBIT <= v_(PB - P)`. After the cycle `RVA` is `~v_iz` after a chain
start, else `v_(PA - P)` if rule 1 fired, else unchanged; `REV` and
`RBIT` are rule 4's, else `REV = 0` and `RBIT` unchanged.

**CF-3. `Q_SFD` and `Q_DATA`: at most one run.** No chain rule. The run
is at the smallest `i` with `c_i`, `PA + 1 <= P + i <= PB` and `M ==
0`, if any, with `err = P + i - PM`: one evaluation of the phase
detector (6.13.5). With `OCT = 0`, `vs = V + 16 * err + f` is formed
once by one 13-bit adder after the select, with `f` and `K` of the
phase, and in `Q_DATA` with `FOFF == 0` `RFRQ = max(-8191, min(8191, F
+ err))`. With `OCT = 1` the run is the block detector of its phase
(`B` 8 in `Q_SFD`, 16 in `Q_DATA`): `RMN = err` and `RMX = err` if `RBK
== 0`, else the min and max of the registered `RMN`, `RMX` with `err`;
in `Q_DATA`, with `up = v_i` (the run's sample): `RUP = up` and `RDN =
!up` if `RBK == 0`, else `RUP | up` and `RDN | !up` (registered flags);
the pair of direction `up` (`RU0`, `RU1` if `up == 1`, else `RD0`,
`RD1`) is `err`, `err` if `RBK == 0` or the registered flag of that
direction (`RUP` if `up == 1`, else `RDN`) is 0, else the min and max
of the registered pair with `err`, and the other pair is unchanged;
`RBK = (RBK + 1) mod B`; at a block end (`RBK == B - 1` before the
run; the two forms agree under ERX-10's `RBK <= 7` in `Q_SFD`, and
differ outside it, as W-157's first co-simulation found with `RBK = 13`
in `Q_SFD`; ERX-12 compares the two only on ERX-10's states, so the
RTL uses this form and the model may use 6.13.5's, W-181 Q6, W-182 Q3) `t = RMN + RMX` (the new values); in `Q_DATA`, from the new
`RUP`, `RDN` and the new pairs, with the registered `RDO`: if `RUP` and
`RDN`, `RDO = RDO + ((8 (tU - tD) - RDO + 8) >>> 4)` and `t`
unchanged, else `t - dc` if `RUP`, `t + dc` if `RDN`, with `dc =
(RDO + 8) >>> 4`; `d` as 6.13.5 gives it from this `t` (in `Q_SFD` 0 if
`|t| > 6`), else (no block end) `d = 0`. The hit is 6.13.5's, from this
`t` and the new `RMN`, `RMX`, in both phases and whatever `|t|`
(since draft 0.12 a `Q_SFD` block end with `|t| > 6` is a hit if it
touched the edge it leans toward; its `d` is 0 but a hit does not read
`d`): at a
hit `RADJ = sgn t`, `RVOTE = 0`; otherwise `vs = V + d + f` with `f`
from `F` (the registered `RFRQ`), then the vote against `K` of the
phase; in `Q_DATA` at a block end with `FOFF == 0`, `RFRQ =
max(-8191, min(8191, F + 64 t))` with this `t`, which no other
quantity of the cycle reads; `RDO` likewise is read by no other
quantity of the cycle (a one-direction block end reads the registered
`RDO` and does not write it). Every quantity
is a function of the registers and of `err`, so it may be computed for
each candidate `i` and selected (W-155 section 4 item 3). The longest
chain is the block end's: the min/max with `err`, the 5-bit sum `t`, and
the 15-bit add `V + 256 t + f` (14 bits in draft 0.8), then the vote's compares (W-157 timed
the earlier form, with `f` from the new `RFRQ`, at 9.33 ns flop to flop,
that add on the critical path; this form, with `f` from the registered
`RFRQ`, at 8.28 ns, with the block detector off the critical path [E:
throwaway pre-wire ABC estimates, see the start of this subsection]).
Draft 0.9 adds to the block end's chain (5-bit pairs since draft
0.10): two min/max on the run's direction pair (beside `RMN`, `RMX`);
at the end, two sums `tU`, `tD` (5 bits, -14 .. +14, when read in
`Q_DATA`, ERX-10; since draft 0.11 the lock's load takes no sums, so
nothing is shared with it, W-171 SF-4.9), a 10-bit subtract (`8 (tU - tD) - RDO
+ 8`, -440 .. +456), a shift and a 9-bit add (and the rounding
constant) for `RDO` (registered, not on the vote's path), and for the
vote a 5-bit rounded `RDO >>> 4` added to or
subtracted from `t` (a 7-bit add) before `256 t`, so the vote's adder
becomes 15 bits (6.13.5); two 4-bit equality compares (`RMX == 7`,
`RMN == -7`) and the sign of `t` for the hit, and a final 2-way select
of `RADJ` and `RVOTE` after the vote's compares. W-157's critical
path was `RPOS` -> CF-1 -> the next `RWLK`, but its block end was the
critical path (8.85 ns) while one 14-bit add sat in series before the
vote, and the `t` correction puts one 7-bit adder in series before the
vote's adder again: whether the block end is again the critical path
is not known (W-166 N-5; to be timed before gate 2) [E:
not re-timed; since `dc` comes from the registered `RDO`, `-+256 dc`
can instead enter the vote's adder as one more operand (W-162
`RESULT.md` section 5)]. A
run implies `ce >= i + SPB - 1 - PB > N - 1`: no cell end in that cycle,
so its `RADJ` is not read in the cycle; and no run follows a cell end in
the cycle (positions after it are below `PA + 1`). So `Ae = A`, `We =
W`. `RMC` after the cycle is 1 if there was a run, else as CF-1 gives
it. Without a run, `RBK`, `RMN`, `RMX`, `RUP`, `RDN`, `RU0`, `RU1`,
`RD0`, `RD1`, `RDO` and `RFRQ` are unchanged; in `Q_SFD` the run leaves
`RUP`, `RDN`, the pairs, `RDO` and `RFRQ` unchanged. CF-4's
lock also sets `RBK = 0`.

**CF-4. `Q_HUNT` (`RHLD == 0`) with `CR == 1`: run A, then chain
starts.**

- **Entering `i1`.** Its position is given by CF-1 with `Ae = A`, and
  `We = W`, or 0 after the break (no run comes before it); `RMC` is `M`
  if `i1 <= ce + u`, else 0; `RNG` is `G`, or 0 if the cell end came
  before `i1` with `M == 0` (the break).
- **Run A.** `i1` is run A if it is a mid crossing (position in `1 ..
  SPB - 1` and `RMC == 0` entering it) and `RNG >= 1` entering it; `r`
  is that `RNG`. Run A is the detector of 6.13.5 (a vote with `K(r)` and
  `f = 0` while `r < NREC`; otherwise the midrange record, and at `r ==
  NWALK - 1` the new `RWLK = m`), with `OCT = 1` and `NREC <= r <
  NWALK` also the record per direction (6.13.5: `up = v_i1`; `RUP = up`,
  `RDN = !up` and the pair of `up` = `err`, `err` if `r == NREC`; else
  `RUP | up`, `RDN | !up` and the pair of `up` = `err`, `err` if the
  registered flag of `up` is 0, else the min and max of the registered
  pair with `err`; the other pair unchanged), then `RNG <= r + 1`, and the lock if
  that is `NLOCK`. If the cell end is at or after A in the cycle, it
  reads `RADJ` and `RWLK` as A left them (`Ae`, `We`; no break, since
  `RMC == 1`): this is the one detector result used inside a cycle, and
  it is computed from the registers alone (for each `i`, `V + 16 * (P +
  i - PM)` against `K(G)`, and the midpoint of `RMN`, `RMX` with `P + i -
  PM`), 5- to 10-bit compares off the path through the samples. It
  decides only positions, `RADJ`, `RWLK` and `RMC` after the cycle (CF-1):
  no later crossing of the cycle runs the detector (6.13.5 rule 2), so no
  later vote reads it. Otherwise `i1` is a chain start (a mid crossing
  at `RNG == 0` runs the detector, but the chain start then clears all
  it wrote).
- **After a lock.** If A locks, the rest of the cycle is in `Q_SFD`:
  rule 3 does not run, so no later crossing does anything (`RMC` is 1
  until the terminal visit, and positions after it are below `PA + 1`);
  rule 4 decides the lock cell at sample `PB - P` if `i1 <= PB - P <= N -
  1` (CF-2); the cell end, if it is in the cycle, follows CF-1 with
  `Ae`, `We` as A left them and no break. A lock sets `RPH = Q_SFD`,
  `RSFR = 0`, `RBK = 0`, with `OCT = 1` sets `RDO = 16 * max(-14,
  min(14, dm))` from the registered pairs (run A, at `r = NLOCK - 1 >=
  NWALK`, does not write them): `dl = RU0 - RD0`, `dh = RU1 - RD1`; `dm
  = 0` if `dl <= 0 <= dh` or `dh <= 0 <= dl`; else `dm = min(dl, dh)`
  when `dl > 0` and `dm = max(dl, dh)` when `dl < 0`. `RUP` and `RDN`
  are not read (ERX-10: both 1 at `RNG >= NREC + 2`). With `OCT = 1`
  the lock sets `RFRQ = F - (F >>> 1)` (6.13.5's halving, `ceil(F /
  2)`), with `OCT = 0` it leaves `RFRQ` at `F`; no run in the cycle
  touches `RFRQ` in `Q_HUNT`, and no run follows the lock in the same
  cycle (above), so nothing in the cycle reads the halved value (`f`
  of the first `Q_SFD` run, in a later cycle, is taken from it).
  [E: the offset load is two 6-bit subtracts (`dl`, `dh` in -30 ..
  +30), a 6-bit compare of `dl` with `dh` and their sign bits to select
  `dl`, `dh` or 0, and a saturate to -14 .. +14 (`|dm| > 14`), times 16
  by wiring; the halving is a 14-bit subtract of `F` shifted right by 1
  (or `F >>> 1` plus `F[0]`, an increment); both from registers only,
  selected into `RDO` and `RFRQ` by the lock; they are
  off every path through the samples except the lock select itself,
  which `RPH` already has. Not timed.]
- **Chain starts.** Every crossing of the cycle that is not run A and
  not after a lock is a chain start (`CR == 1`): every crossing when
  `i1` is not run A, and **every crossing after a run A that did not
  lock**, whatever its position (at or before A's terminal visit `RMC`
  is 1; after it, 6.13.5 rule 2 allows no second run in the cycle).
  After a chain start at sample `i` the position is `PM` and `RMC` is 1,
  and `PM + N - 1 < SPB - 1`, so every later crossing of the cycle is a
  chain start too and no cell end follows. A crossing at sample `ce`
  that is not run A is a chain start, so the cell does not end in that
  cycle. The cycle's result is then that of its **last** crossing `iz`:
  `RNG = 1`, `RMC = 1`, `RADJ = 0`, `RVOTE = 0`, `RWLK = 0`, `RVA =
  ~v_iz`, `RPOS = PM + N - iz` (24 - `iz` at `OCT = 1`); `RFRQ`, `RMN`,
  `RMX` as run A, if any, left them; `REV` 0. Which crossing is a chain
  start therefore needs only "is `i1` run A" and "is there a second
  crossing": neither depends on run A's vote. A chain start leaves
  `RUP`, `RDN`, the pairs and `RDO` as run A left them (the next
  record's `r == NREC` run overwrites the flags and pairs).
- **Without a chain start**, after the cycle: `RNG` is `G` plus the run
  (or 0 after a break, which leaves no run: a crossing after it is a
  chain start); `RVOTE` is `V` as A's vote left it; `RWLK` is 0 after a
  break, else `W` taken through, in sample order, A's write of `m` (if
  any) and CF-1's walk steps: A's write comes before the walk steps if A
  is at or before the cell end and after them if A follows the terminal
  visit; `RADJ`, `RMC` and `RPOS` by CF-1.

**CF-5. `Q_HUNT` (`RHLD == 0`) with `CR == 0`: no runs, no chain
starts.** No crossing is a mid crossing (6.13.5 rule 2), so nothing
writes `RVOTE`, `RMN` or `RMX` (nor `RUP`, `RDN`, the pairs or `RDO`),
and every crossing sets `RNG <= 0` and
`RWLK <= 0` (rule 3). Positions follow CF-1 throughout with `Ae = A`.

- **The cell end** reads `Ae = A` and `We = W` if no crossing came at or
  before `ce`, else `We = 0`. It breaks (CF-1) if `M == 0`. A crossing
  at a repeated visit `iv` (`ce < iv <= ce + u`) clears `RWLK` there, so
  the visits end at `iv` with `st = 0` (`RADJ` is 0 at every repeated
  visit), and no walk step is taken at or after `iv`: positions after it
  follow CF-1 with `ce + u` replaced by `iv` and `st = 0`.
- After the cycle: `RNG` is 0 if the cycle has a crossing or a break,
  else `G`; `RWLK` is 0 if the cycle has a crossing or a break, else `W`
  less CF-1's walk steps; `RVOTE` is `V`; `RADJ`, `RMC`, `RPOS` by CF-1
  (`RMC` is `M` up to the terminal visit and 0 after it); `RVA` by CF-2;
  no lock.

**CF-6. What is serial.** Only "first" and "last" selects over the `N`
sample indices (the first crossing, the first run, the run after the
cell end, the last chain start, `RPV`), the run of visits of CF-1 (its
length `u` comes from `Ae` and `We`, which run A can write in the same
cycle), the comparisons of CF-4 that the registers alone determine, and
after the selects **one** detector evaluation: with `OCT = 0` one 13-bit
add (`Q_SFD`, `Q_DATA`), with `OCT = 1` one min/max stage, a 5-bit sum
and one 15-bit add, after the `RDO` correction of `t` (the block detectors, CF-3), or, in `Q_HUNT`, one
narrow vote or one min/max stage, a 6-bit sum `t` (-30 .. +30) and its 5-bit midpoint `m` (W-160 N-2), beside it the record run's direction pair min/max; at the lock, the two subtracts, the compare and the saturate of CF-4's [E] note, and the halving of `RFRQ`. No vote reads
another vote's result in the same cycle (draft 0.7 had run B's vote read
run A's `RVOTE`, and run B's position read A's `RADJ`/`RWLK` through
`u`). Run A's result reaches only the cell end's `u`, `st` and the walk
steps, and through them `RPOS`, `RMC` and `RWLK` after the cycle; it
decides no other run and no chain start. The selects of CF-1 to CF-5 for
`Q_SFD`, `Q_DATA` and `Q_HUNT` may all be computed and the phase after
part (b) chosen last (W-151 `RESULT.md` 5(a); W-155 section 4 item 1).
W-157's throwaway synthesis of this form found the critical path in
CF-1's cell end and walk steps (`RPOS` to the next `RWLK`), not in any
detector (the start of this subsection).

The proof obligation is ERX-12 (6.13.11), over the states of ERX-10.
W-150 checked a Python case analysis written beside an earlier wording
of this subsection (`scripts/cf7.py`; where it and that wording
differed, W-152 MF-1, the text was corrected to it). W-153 rewrote the
subsection with W-152's corrections and checked a transcription written
from this text alone (`W-153/scripts/cf8.py`) against a fresh
transcription of 6.13.5's `step(v)` (`erx8.py`) on random states of
ERX-10 (`cf8.log`). W-151 checked an RTL of the earlier form (no
`RWLK`, at most one repeated visit) against W-149's model on about
580,000 clocks with random-state injection. For draft 0.8, W-156 wrote
CF-3 to CF-6 and checked its transcription (`W-156/scripts/cf11.py`)
against its `step(v)` (`erx10.py`, run as the chosen loop) on 1,000,020
random ERX-10 states a mode (`cf11_fin.log`; four planted mutants
found, `mutfin.log`); W-158 checked a fresh transcription of this
subsection as it reads here (`W-158/cf12.py`) against the same
`step(v)` on 1,000,020 random ERX-10 states a mode, comparing every
register ERX-12 names: 0 differ (`W-158/cf12.log`; with `step(v)`
changed to no `Q_SFD` clip, to `f` from the new `RFRQ` or to draft
0.7's decay, it differs on 30, 15 and 352 of 60,000 `OCT = 1` states,
`W-158/cf12_neg.log`); W-157 co-simulated its throwaway RTL of
the same form against that `step(v)` with random-state injection, 0
mismatches in 14,000 vectors (W-157 `RESULT.md`, "fin"). For draft
0.9, W-162 checked `cf13.py` (W-161's `cf13.py` plus `rdc`) against
`erx11.py` `step(v)` with `CAND=sat,rdc`: 0 differ in 1,000,020 states a
mode (`W-162/scripts/cf13_satrdc.log`). W-164 wrote a fresh
transcription of this subsection as it reads here (`W-164/cf14.py`,
from the text, not from `cf13.py`) and ran it with W-162's state
generator (`W-164/scripts/cmp14.py`, at most four processes) against
the same `step(v)`: its first run differed in `RPOS` on 1,069 of 24,000
`OCT = 1` states, all with the terminal visit at the cycle's last
sample, a text error in CF-1 since corrected; after it, 0 differ in
1,000,020 random ERX-10 states a mode (`W-164/cf14.log`), comparing
every register ERX-12 names; with `step(v)` run as draft 0.8 (`fin`)
it differs on 4,033 of 1,000,020 `OCT = 1` states
(`W-164/cf14_neg_fin.log`) and as `sat` alone on 3,441
(`W-164/cf14_neg_sat.log`; 0 at `OCT = 0` in both, where draft 0.9
changes nothing). The generator reaches 2,498 `Q_DATA` block ends of
both directions, 1,233 of one direction and 1,755 hits a million
`OCT = 1` states; gate 2's RTL writer remains the independent test.
For draft 0.10, W-167 checked `cf15.py` (`cf14.py` with the draft
0.10 delta applied from its text) against `erx12.py` `step(v)` with
`CAND=sat,rdc,hlk,rnd,nclp`: 0 differ in 1,000,020 states a mode
(`W-167/logs/cf15.log`). W-169 wrote a fresh transcription of this
subsection as it reads here (`W-169/cf16.py`, from the text, not from
`cf15.py`; by the agent that consolidated the text) and ran it with
W-167's state generator (`W-169/cmp16.py`, two processes) against the
same `step(v)`: 0 differ in 1,000,020 random ERX-10 states a mode (`W-169/cf16.log`), comparing every register ERX-12 names; with `step(v)` run as draft 0.9 (`CAND=sat,rdc`) it differs on 62,714 `OCT = 1` states, without the rounding on 1,227, without the record and offset load (`sat,rdc,rnd,nclp`) on 61,487 (0 at `OCT = 0` in each; `cf16_neg_d09.log`, `cf16_neg_nornd.log`, `cf16_neg_nohlk.log`). The generator reaches 3,848 offset loads, 11,535 locks, 68,699 record runs, 2,511 two-direction and 1,212 one-direction `Q_DATA` block ends and 1,773 hits a million `OCT = 1` states. No difference between this text and `step(v)` was found, so no text was changed by the check.
For draft 0.11, W-173 checked `cf17.py` (W-169's `cf16.py` with CF-4's
load transcribed from W-173 `SPEC_DELTA.md`) against `step(v)` of
`W-173/scripts/erx13.py` (`CAND=sat,rdc,hmm,rnd,nclp`): 0 differ in
1,000,020 states a mode (`W-173/logs/cf17.log`). W-175 wrote a fresh
transcription of this subsection as it reads here (`W-175/cf18.py`,
from the text, not from `cf17.py`; by the agent that consolidated the
text) and ran it with W-173's state generator (`W-175/cmp18.py`, two
processes) against the same `step(v)`: 0 differ in 1,000,020 random
ERX-10 states a mode (`W-175/cf18.log`), comparing every register
ERX-12 names. Negative controls: with `step(v)` run as draft 0.10
(`hlk`) it differs on 9,890 `OCT = 1` states, as draft 0.9 (`sat,rdc`)
on 65,362, without the offset load (`sat,rdc,rnd,nclp`) on 64,109 (0 at
`OCT = 0` in each; `cf18_neg_hlk.log`, `cf18_neg_d09.log`,
`cf18_neg_noload.log`). The generator (`cmp17.py`) draws the hunt's
flags as ERX-10 now states them (from `RNG = NREC + 1` on) and, after
W-171 N-2, stale pairs in -15 .. +15 in `Q_SFD` and in `Q_DATA` for a
pair whose flag is 0 or with `RBK == 0`, and all four flag values at
`RBK == 0`. It reaches 11,505 locks and offset loads a million `OCT =
1` states (`dl`, `dh` of opposite signs or 0: 4,635; both positive
3,439; both negative 3,431; `dl != dh` 10,895; saturated 676), 68,734
record runs, 2,496 two-direction and 1,241 one-direction `Q_DATA` block
ends and 1,821 hits. No difference between this text and `step(v)` was
found, so no text was changed by the check.
For draft 0.12 (the halving at the lock in CF-4, the `Q_SFD` hit
without the clip in CF-3; `RLEN` is part (b)'s, outside this
subsection), W-201 (2026-12-07) wrote a fresh transcription of this
subsection as it reads here (`W-201/cf19.py`, from the text alone, by
an agent that opened no earlier `cf*.py` and no `erx*.py`) and ran it
with W-175's state generator extended (`W-201/cmp19.py`, two processes)
against `step(v)` of W-183 `hazel_code/erx13.py` with
`CAND=sat,rdc,hmm,rnd,nclp,sfdnc,hdec`: 0 differ in 1,000,020 random
ERX-10 states a mode (`W-201/cf19.log`), comparing every register
ERX-12 names. Negative controls: with `step(v)` run without `sfdnc`
(draft 0.11's `Q_SFD` hit) it differs on 1,186 `OCT = 1` states,
exactly the `Q_SFD` block ends with `|t| > 6` that hit; without `hdec`
(no halving) on 19,517, exactly the locks at which the halving changes
`RFRQ` (0 at `OCT = 0` in each; `cf19_neg_nosfdnc.log`,
`cf19_neg_nohdec.log`). The generator adds to `cmp18.py` `Q_SFD`
states at a block end leaning on an edge and `OCT = 1` states one run
before the lock with `RFRQ` odd, and clamps `RNG` to 40 (ERX-10;
`cmp18.py` also drew `RNG = 41` at `OCT = 0`, outside ERX-10, where
`NREC = NWALK = 41` and 6.13.5's `r == NREC` and `r >= NWALK` lines
overlap: with those states kept, 7,860 `OCT = 0` states differ, in
`RMN`, `RMX` only, `cf19_keep41.log`). It reaches 26,892 locks and
offset loads a million `OCT = 1` states (`RFRQ` odd and positive
8,121, odd and negative 8,134; halving changes `RFRQ` 19,517;
saturated loads 1,493), 62,287 record runs, 3,261 `Q_SFD` block ends
(1,275 with `|t| > 6`, 1,186 of them hits), 2,548 two-direction and
1,177 one-direction `Q_DATA` block ends and 3,562 hits. No difference
between this text and `step(v)` was found on ERX-10's states, so no
text was changed by the check.

#### 6.13.6 End of frame, the FIFO and the CSR writes (normative)

**End of frame** (in `Q_DATA`): a missing transition, applied from the
registered decision (`RCAUSE <= 0`, 6.13.5 part (b)), the carrier lost
(`RCAUSE <= 1`, cycle rule 1) or an `ERX_CTRL` write (`RCAUSE <= 2`,
below). At that edge `RPH <= Q_E1`. The next cycle's edge pushes the
last, one-byte word if there is one, and the edge after that pushes the
end word, then the receiver enters `Q_HUNT` with its hold-off, or
`Q_OFF` (cycle rules 3 and 4). In `Q_SFD` the first two are a false
start instead (6.13.5), the third a restart, and nothing is pushed.

**A frame that just stops** (a clarification, W-195 Q1, 2026-12-06; no
change of behaviour) reads `CAUSE = 0`, not 1. When the pair goes quiet,
the missing mid-cell transition ends the frame before the carrier does:
the next decision position `PB` comes about 1.2 cells (about 5 clocks)
after the last mid crossing and its registered decision is applied one
edge later (6.13.5 rule 4 and part (b)), while `CR` falls only after 8
consecutive cycles with `RXC == 0` (part (a), `RLOW`). The cut shows in
the end word's `DRIB` (the bits after the last whole octet) and
`FCSOK`, not in `CAUSE`. `CAUSE = 1` appears only when `CR` falls while
the frame is still in `Q_DATA`, that is when `RXC` falls while crossings
continue; with `NOCD = 1`, `CR` is 1 and `CAUSE = 1` never occurs.

**The end word** `EW`, computed from the state in the `Q_E2` cycle:

| Bits | Field | Value |
|---|---|---|
| 2:0 | `DRIB` | `RWB mod 8`: bits after the last whole octet, discarded |
| 3 | `ONE` | `RWB >= 8`: the frame's last data word carries one byte, in bits 7:0 (bits 15:8 read 0) |
| 4 | `FCSOK` | `ROCT & RCRCB`: the CRC residue matched at the last octet boundary |
| 5 | `WLOST` | `ROVF`: a data word of this frame was dropped |
| 7:6 | `CAUSE` | `RCAUSE`: 0 missing transition (the normal end), 1 carrier lost, 2 `ERX_CTRL` written |
| 8 | `LONG` | `RLEN == 1519`: the frame had more than 1518 whole octets after the SFD |
| 15:9 | | 0 |

The four FCS octets are delivered as data like every other octet; a frame
of `n` octets including the FCS is `ceil(n / 2)` data words, the last with
`ONE` when `n` is odd. Firmware drops the last four octets. The odd-bit
rule: bits after the last whole octet (`DRIB`) are never delivered and the
CRC check is the one taken at that octet boundary, so a frame with up to 7
dribble bits whose octets are good reads `FCSOK = 1, DRIB != 0` [U: the
802.3 MAC rule for dribble bits, 4.2.4.2.1 from memory, is firmware's to
apply].

**Frame too long.** 1518 octets from the destination address to the
FCS is 802.3's largest basic frame (`maxBasicFrameSize`, `maxUntaggedFrameSize` before 802.3as, 4.4.2
[U: clause and value from memory]). `LONG` reports a frame with more
whole octets than that after the SFD; dribble bits do not count. It is
a report only: delivery does not change, every word of a long frame is
delivered as of any other (with `FCSOK` as its CRC gives), and firmware
decides what it keeps (its frame buffer is 768 bytes, W-185's brief
[U: the receive firmware is not written]). A tagged frame (up to 1522
octets) or an envelope frame (up to 2000, 802.3as) reads `LONG = 1`
[U: sizes from memory]; firmware that accepts them ignores the bit.
`LONG` is the same whatever ended the frame (`CAUSE` 0, 1 or 2): it
counts the octets decoded before the end. `RLEN` saturates at 1519, so
an 11-bit counter suffices; it is cleared at the SFD match (and otherwise by `rst_n` only) and is not
read anywhere else (6.13.5; draft 0.11 had no length rule, W-181 Q4,
W-182 Q2).

**The FIFO at edge `e`** (step 2 of 6.13.5). Let `n = RQN` before `e`.

- A data push is **accepted** iff `n < 3`; an end push iff `n < 4`. So one
  entry is always kept for an end word while data arrives. A refused data
  push sets `OVFL <= 1` and `ROVF <= 1`; a refused end push sets `ELOST
  <= 1`. At most one push happens at an edge (6.13.5).
- A **pop** (6.13.4) committing at `e` removes the head iff `n > 0`.
- A `FLUSH` committing at `e` empties the FIFO; a pop at `e` then does
  nothing, and a push at `e` is applied after the flush.
- The new count is `(FLUSH ? 0 : n - pop) + push`, the pushed entry goes
  to the tail, and acceptance is decided from `n` alone, whatever the pop
  or `FLUSH` at `e` do. Entries are not reset; an empty FIFO reads 0.

With one thread doing all ERX accesses (6.13.8) nothing but block pushes
can change the FIFO between a `CSRR`'s X cycle and its commit edge, so the
word it read is the word it pops; a second reader is defined by these
rules but can pop a word another thread read. That case is untested: no
bin of 6.13.10 has two readers.

**`ERX_STAT` write at `e`**: clears the sticky bits written as 1. A sticky
bit whose set condition occurs at the same edge (`OVFL` and `ELOST` at a
refused push, `FALSC` at a false start) is 1 after `e` (set wins over
clear), whatever it held before.

**`ERX_CTRL` write at `e`** of value `w` (step 3 of 6.13.5, after the line
and the FIFO):

- `REN <= w[0]`, `OCT <= w[1]`, `NOCD <= w[2]`, `FOFF <= w[4]`; `w[3]`
  is `FLUSH` (step 2). If `w[1] != OCT` (the old value) or `w[4] == 1`:
  `RFRQ <= 0` (this wins over step 1's update at the same edge,
  including a lock's halving). A
  write that changes `OCT` (`w[1] != OCT`) also clears `RDO` (likewise
  winning over step 1, including a lock's offset load); `w[4] == 1`
  alone does not. The clear is defensive: every lock loads `RDO`, and `RDO` is read only in
  `Q_DATA`, after a lock (W-171 N-6). `RBK` needs no clear (the lock and the SFD match clear
  it before it is read), nor do `RUP`, `RDN`, `RU0`, `RU1`, `RD0`, `RD1`
  (read only at the lock, after the record's `r == NREC` run has
  written them, and in a `Q_DATA` block, whose first run writes them).
- The receiver restarts. If `RPH` after step 1 is `Q_DATA`: end of frame
  with `RCAUSE <= 2` (`RPH <= Q_E1`). If it is `Q_E1` or `Q_E2`: unchanged
  (the end sequence completes and then reads the new `REN`). Otherwise
  (`Q_OFF`, `Q_HUNT`, `Q_SFD`): if `w[0]`, enter `Q_HUNT` (6.13.5, with
  its hold-off and its clears of `RNG`, `RPOS`, `RMC`, `RADJ`, `RVOTE`,
  `RWLK`,
  `REV`); else the writes of "Entering `Q_HUNT`" with `RPH <= Q_OFF`
  in place of `Q_HUNT`: the seven clears and `RHLD <= 1`, `RQT <= 0`,
  as gate 2's model and RTL do (W-182 Q4). `Q_OFF` runs no cell rule
  and every way out of it is a write that enters `Q_HUNT`, which sets
  both, so an implementation that leaves `RHLD` and `RQT` here is equal
  at every CSR and pin. `FALSC` is not set.
  Nothing else is cleared: the FIFO (unless `FLUSH`), the sticky bits,
  `RLOW`, `RPV`, `RLEN`, `RFRQ` when `OCT` is unchanged and `w[4] == 0`, and
  `RDO` when `OCT` is unchanged, keep their values; a lock at the same
  edge still loads `RDO` and, with `OCT = 1` (the old value), still
  halves `RFRQ` (step 1), though the write then restarts the hunt
  (W-171 SF-4.3): after such an edge `RFRQ` is the halved value if the
  write keeps `OCT` and has `w[4] == 0`, and 0 otherwise. The clears keep `RPOS` inside 0 .. `SPB - 1` after a
  `OCT` change before any cell rule runs (W-141 SF-4; a write in `Q_DATA`,
  `Q_E1` or `Q_E2` leaves `RPOS` as it was until the end sequence enters
  `Q_HUNT`, and no cell rule runs in between, W-146 N-4).

So a disable during a frame ends it with an end word (`CAUSE = 2`), and
the FIFO still holds every word delivered; firmware drains it with `REN =
0`. A write that keeps `REN` set restarts the hunt, which is how `OCT`,
`NOCD` or `FOFF` is changed; a write that keeps `OCT` and `FOFF = 0`
keeps the learned rate. Firmware writes `ERX_CTRL` between frames.


#### 6.13.7 Consequences (derived from 6.13.4 to 6.13.6)

**Jitter tolerance (measured).** Draft 0.12's figures (the rows
labelled "draft 0.12") are measured by the same `s13.py`, `SFDC=6`,
seeds per corner, on the laptop, 2026-12-03/04, by the author of the
draft 0.12 change's model (W-183), so not an independent
transcription: W-184's rows (`logs/c10_*.log`, the ten one-sender
corners) on W-184 `erx13.py` (identical to W-183 `hazel_code/erx13.py`:
W-173's with the token `hdec`) with
`CAND=sat,rdc,hmm,rnd,nclp,sfdnc,hdec`; W-183's three-corner rows
(`logs/g_c1n_*.log`, `two` and `uni` on hub corners 5, 6 and 20) on
W-173's `erx13.py` unchanged with `ERX10VAR=h:1:0:1:0` and
`CAND=sat,rdc,hmm,rnd,nclp,sfdnc`, the same rule by another switch
(the two agree on W-183's three frames, `hz_sanity.log`; no line was
run both ways). No other line, and no 6.13.5a
check, has been run on draft 0.12. Draft 0.11's figures (the table "draft
0.11" below and the rows after it) are measured on W-173
`scripts/erx13.py` (W-167's `erx12.py` with the candidate `hmm`, by
W-173, the author of the draft 0.11 change, so not an independent
transcription) with `CAND=sat,rdc,hmm,rnd,nclp`, by W-173's copies of
the harnesses (`s13.py`, `x173.py`, `x173c.py`, `x173f.py`, `x173b.py`;
W-173 `RESULT.md`), with seeds per corner (below); the closed form of
6.13.5a equals its `step(v)` on random ERX-10 states (W-173 `cf17.log`,
W-175 `cf18.log`). Draft 0.10's figures (the row "draft
0.10" below and the paragraphs that name it) are measured on W-167 `scripts/erx12.py` (W-162's
`erx11.py` with the candidate `hlk` and the switches `rnd`, `nclp`,
written by W-167, the author of the draft 0.10 change, so not an
independent transcription) with `CAND=sat,rdc,hlk,rnd,nclp` and the
same switches as draft 0.8, by the harness `s12.py` (W-162's `s11.py`),
whose log header prints every switch (`MR`, `FOLD`, `SFDB`, `SFDC`,
`CAND`, `PAY`; W-160 SF-2), and, for a change of line shape, by
`x167.py` (W-166's `x166.py`), whose every log line prints the warm-up
and counted shapes and payloads it used (W-166 N-8); the closed form
of 6.13.5a equals its `step(v)` on random ERX-10 states (W-167
`cf15.log`, W-169 `cf16.log`). Draft 0.9's figures (W-162 `erx11.py`,
`CAND=sat,rdc`) are kept where marked. Draft 0.10's figures are given for
random payloads and, separately, for mixed payloads with runs of equal
bits (`PAY=mix`: broadcast destination then random, 46 zero octets of
padding, all ones, all zeros, in turn frame by frame). Every other
figure in this subsection is for random payloads only. The draft 0.8 figures below are
measured on W-156 `scripts/erx10.py` (W-154's `erx9.py`, itself W-153's
transcription of draft 0.7, with this draft's rule 2 and block detectors
added by W-156, the author of this text, so not an independent
transcription), run as `ONEV=1 MR=16:8:64 ERX10VAR=n:1:0:1:0 FOLD=1
SFDB=8 SFDC=6`, with W-148's line model. With part B switched off its
`step(v)` reproduces draft 0.7's results line for line (`scr_base0.log`,
`scr_base1.log` against W-154 `scr_q34.log`); the closed form of 6.13.5a
equals it on random ERX-10 states (W-156 `cf11_fin.log`, W-158
`cf12.log`). Draft 0.7 figures (W-153 `scripts/erx8.py`, a
transcription of draft 0.7 written by W-153 from the text) and draft 0.6
figures (W-150 `erx7.py`, written by the draft's author in the same
session; W-150 `cmp7.log` compared it with the tuning harness at `KS`
2048 and `KD` 4096, before they were halved) are kept where marked. Method (W-148's): each run starts from
`rst_n` and carries 40 frames from one sender over the same line (same
shape, `J`, corner and rate; not counted), then 20 are counted; the
runs of a point start at different clock phases, the frames of a run
7.7 ns apart in phase. Before W-173, run `i` had the seed `5000 + i` at
every corner, in both sets and at every `J`, so the corners of a point
decoded the same payloads and jitter draws (a point of 4,000 held 400
different counted sequences, a gate 5 line of 250,000 held 25,000;
W-171 SF-7). From draft 0.11 on, run `i` of corner `c` (from 0) has the
seed `5000 + i + 10000 c`; the two `J` values of a shape still share
their draws. Draft 0.8 to 0.11 rows use **20 starting clock
phases 1.25 ns apart (400 counted a corner)**, except the 25,000-frame
gate 5 rows (**1,250 phases 0.02 ns apart**) and `foff_mrn.log` (50
phases); draft 0.6 and 0.7 rows used 50 phases 0.5 ns apart (1,000
frames a point) where marked (W-160 SF-1, from the logs' headers).
Every figure of the tables is after the 40 uncounted frames; the first
frames after `rst_n` are given separately (the paragraph after the
draft 0.10 table, W-166 SF-5).
64-octet frames (60 octets and the FCS) after 7 octets of preamble and the SFD, with
the carrier input ignored (`NOCD = 1`; the default `NOCD = 0`, with the
carrier filter in the path, has carried no frame in any run of W-142 to
W-153), the owner reading `ERX_DATA` every fourth cycle. A frame counts
as lost unless exactly one end word arrives, with `CAUSE = 0`, `FCSOK =
1` and every octet right. Shapes: `uni` each crossing uniform in +-J;
`two` each at +J or -J at random; `dcd` rising crossings at +J, falling
at -J (pulse widths `100 +- 2J` and `50 +- 2J` ns, the standard's
extreme widths at `J = 13.5`); `pat` the preamble at one limit and the
data averaging out (`pat+`, `pat-`); `d3d` the IEEE 802.3d receive test
signal's shape laid over a frame, `dcd` with its sign swapped every 600
ns and measured against one grid (W-142 `U9.md`).

**Corners (`OCT = 1`)**: ten, chosen as the worst of W-149's tap-tolerance
sweep of the earlier, mean-tracking loop with two-level jitter (W-150
`LOOPS.md`): duty 45, 50 and 55 %, each of the three taps up to 1 ns off
its nominal delay in the patterns that lost most there, at +200 or -200
ppm (eight corners), and two at 0 ppm. They were not searched again for
the midrange loop or for the other shapes. W-152 ran the box's 48
corners (all eight sign patterns of +-1 ns on the three taps x duty 45,
50, 55 % x +-200 ppm, 400 frames a corner, one sender, draft 0.6): `two`
and `uni` at 13.5 ns lost 0 of 19,200 each (`box.log`); `dcd` there was
not run. Tap errors inside the box (not at +-1 or 0) and duty values
between the three are not run. Each row below gives its own count.

| `OCT = 1`, lost of the count, 13.5 / 14.0 ns, **draft 0.11** unless the row names another draft (in the gate 5 rows "/" is random / mixed payloads and each row names its `J`) | `uni` | `two` | `dcd` |
|---|---|---|---|
| one sender, ten corners, random payloads, 4,000 a point | 0 / 0 | 0 / 0 | 0 / 0 |
| one sender, ten corners, mixed payloads, 4,000 a point | 0 / 0 | 0 / 0 | 0 / 0 |
| change of rate (the sender's distortion and its sign unchanged; as draft 0.8's row below: ten corners x both directions), random payloads, 8,000 a point | 0 / 0 | 0 / 0 | 0 / 0 |
| change of rate (the sender's distortion and its sign unchanged), mixed payloads, 8,000 a point | 0 / 0 | 0 / 0 | 0 / 0 |
| change of rate, mixed payloads, 14.0 ns only, 24,000 (60 phases) | draft 0.9: 0 | not run | draft 0.9: 0 |
| draft 0.10, the four screen rows above (seeds the same at every corner) | 0 everywhere | 0 everywhere | 0 everywhere |
| draft 0.9, the four screen rows above (seeds the same at every corner) | 0 everywhere | 0 everywhere | 0 everywhere |
| **gate 5, draft 0.11** (Hazel, W-173 `run9.sh` jobs 1 to 8), one sender, ten corners, 250,000 a shape a line, random / mixed payloads, 13.5 ns | 0 / 0 | 0 / 0 | 0 / 0 |
| the same, 14.0 ns | 0 / 0 | 0 / 0 | 0 / 0 |
| **gate 5, draft 0.11**, change of rate (hub, twenty corners), 500,000 a shape a line, random / mixed payloads, 13.5 ns | 0 / 0 | 0 / 0 | 0 / 0 |
| the same, 14.0 ns | 0 / **2** (corners 5 and 6, each the first counted frame after the change) | **1** (corner 20, counted frame 8) / 0 | 0 / 0 |
| **gate 5, draft 0.12** (W-184, laptop), one sender, ten corners, 250,000 a shape a line, mixed payloads, 14.0 ns | 0 | 0 | 0 |
| draft 0.12 (W-184), one sender, ten corners, 250,000 a shape a line, random payloads, 14.0 ns | 0 | 0 | 0 |
| **gate 5, draft 0.12** (Hazel, W-193 jobs 2342145-2342152 random, 2342457-2342464 mixed; per-corner seeds), one sender, ten corners, 250,000 a shape a line, random / mixed payloads, 13.5 ns | 0 / 0 | 0 / 0 | 0 / 0 |
| the same, 14.0 ns | 0 / 0 | 0 / 0 | 0 / 0 |
| draft 0.12 (W-183), change of rate, hub corners 5, 6 and 20 only, 75,000 a shape a line, random / mixed payloads, 13.5 ns | 0 / 0 | 0 / 0 | not run |
| the same, 14.0 ns | 0 / 0 | **1** (corner 20, the frame draft 0.11 lost) / 0 | not run |
| **gate 5, draft 0.12** (W-193, the same jobs), change of rate (hub, every corner, as the draft 0.11 rows), 500,000 a shape a line, random / mixed payloads, 13.5 ns | 0 / 0 | 0 / 0 | 0 / 0 |
| the same, 14.0 ns | 0 / 0 | **1** (corner 20, run 1186, seed 196186, counted frame 8: the frame draft 0.11 lost) / 0 | 0 / 0 |
| **gate 5, draft 0.12** (W-193 jobs 2342667-2342674), a mirrored sender, broadcast and zero-padded frames, cold start, the lines of the draft 0.11 row below | | | every line 0 (of 250,000 ten corners, 500,000 hub) |
| gate 5, draft 0.12 (W-193), plain `two` (W-171 MF-1's line, `x173c`), 250,000 a line | not run | 13.5 and 14.0 ns, all ones and mixed: 0 each (240 and 263 frames tagged with one direction's record at one limit, 0 of them lost) | not run |
| gate 5, W-173 jobs 15 and 16 (plain `two`, ten corners, 250,000 a line; per-corner seeds), draft 0.11 | not run | 13.5 ns all ones 0, mixed 0 (503 frames tagged with one direction's record at one limit, 0 of them lost); 14.0 ns all ones 0, mixed 0 (W-174 locally, and the Hazel grid) | not run |
| **gate 5, draft 0.11**, W-173 `run9.sh` jobs 9 to 14 (a sender whose pulse-width distortion is mirrored, `dcd` to `dcdm` and back, and cold start), per-corner seeds | | | mirrored, mixed payloads, hub: 0 of 2 x 500,000 at 13.5 ns and 0 of 2 x 500,000 at 14.0 ns; broadcast and zero-padded, ten corners: 0 of 3 x 250,000 at 13.5 ns and 0 of 3 x 250,000 at 14.0 ns; broadcast, hub: 0 of 500,000 at 13.5 and at 14.0 ns; cold start (`WARM=0`), ten corners, 13.5 ns: 0 of 4 x 250,000 |
| draft 0.8 (`fin`), one sender, ten corners, mixed payloads, 250,000 (W-161 jobs 2189609-2189612) | 0 / 1 | 0 / 0 | 188,437 / 190,416 |
| draft 0.8 (`fin`), change of sender, mixed payloads, 13.5 ns, 500,000 (W-161 jobs 2189613-2189616; 14.0 ns not collected) | 0 | 0 | 381,296 |

| `OCT = 1`, lost of the count | draft 0.11 | draft 0.10 | draft 0.9 |
|---|---|---|---|
| one sender, `two` 13.5 / 14.0 ns, all ones from `rst_n`, 14,000 a line (W-171 MF-1's line; 14 frames a line with one direction's record at one limit) | 0 / 0 | 4 / 8 (every one such a frame) | not run / 0 |
| the same, mixed payloads, 14,000 a line (6 such frames) | 0 / 0 | 3 / 4 | not run |
| the same, 56,000 a line: 13.5 ns mixed (48 such frames), 14.0 ns all ones (58) | 0 / 0 | not run | not run |
| the record event forced (W-171 `x171.py`), 160 event frames a line, nine lines (ones, zeros, mixed; 13.5 and 14.0 ns; both directions, both signs) | 0 on every line | 5 to 115 a line | one line (13.5 ns ones, rising late): 0 (W-171) |
| the record event forced against a real offset (`two` J plus pulse-width shift D each way, W-173 `x173f.py` with `DTW`), 160 event frames a line: 9 + 4.5 ns ones; 6.75 + 6.75 ns ones (rising early, falling late), zeros, mixed; 7 + 7 ns ones (rising early, falling late); 4.5 + 9, 5.5 + 8, 8 + 5.5 ns ones | 1; 6, 9, 9, 5; 29, 20; 1, 2, 1 | 1; 4, 3, 3, 4; 15, 8; 0, 0, 0 | not run |
| change to a mirrored sender (W-167's twelve lines) and cold start (five lines), 800 a line | 0 on every line | 0 on every line (W-167) | 120 to 760; 0 to 14 |

[C: gate 5, draft 0.11: Hazel, `CAND=sat+rdc+hmm+rnd+nclp`, finished
2026-12-03 14:01 ET, logs in the cluster job directory `agents/loom-w173/`
`run_d011_{rand,mix,mir}/results` (on the cluster, not in the
repository), summarised in the director's night log for the day of
2026-12-03 (the three lost frames: `uni` corner 5 run 266 and corner 6
run 1145, mixed payloads; `two` corner 20 run 1186, random payloads)
and diagnosed in an agent's result note; gate 5, draft 0.12: the
agents' run logs `c10_140_mix.log`, `c10_140_rand.log`,
`g_c1n_rand.log` and `g_c1n_mix.log`. The night log, the result note
and these run logs are in a private working folder and are not in the
repository. Draft 0.11's local rows: W-173 `logs/s_hmm_c10_rand.log`, `s_hmm_c10_mix.log`,
`s_hmm_hub_rand.log`, `s_hmm_hub_mix.log` (`n 20`, W-162's points and
phases, seeds per corner); `p_*.log`, `f_*.log`, `m_hmm.log`,
`c_hmm.log`. Draft 0.10: W-167 `logs/s3_hlk_c10_rand.log`,
`s3_hlk_c10_mix.log`, `s3_hlk_hub_rand.log`, `s3_hlk_hub_mix.log` (`n
20`, the points, seeds and phases of W-162's); W-171 (MF-1 lines) and
W-173 `p_*.log` on the same seeds as draft 0.11 for the rows of the
second table; draft 0.9: W-162 `s2_sat+rdc_*.log` and
`big_dcd_hub140_mix.log`, `big_uni_hub140_mix.log` (`n 60`, not re-run
on draft 0.10); draft 0.8: W-162 `results_fin_mix/`.] The "change of
rate" rows change the rate between the warm-up and the counted frames
and keep the line's shape, its distortion and its sign (W-166 MF-1);
they are not a change to a sender of other distortion, which the next
paragraph gives. Gate 5's eight lines (W-173 `hazel_code/run9.sh` jobs
1 to 8, as W-167 `run8.sh` for draft 0.10) hold no such change either;
its jobs 9 to 14 run one (draft 0.11: none lost, the table), and jobs
15 and 16 are W-171 MF-1's plain
`two` lines (`x173c.py`, ten corners, all ones and mixed payloads, 13.5
and 14.0 ns, 250,000 frames a line).

**Gate 5 on draft 0.11** (the director's reading, NIGHTS 2026-12-03
day): Q15's 13.5 ns rule passes on the model (0 lost on every 13.5 ns
line); the 14.0 ns rule ("0 at 14.0 ns on each shape's worst corner")
does not, since `uni` lost 2 frames and `two` 1 on hub corners at
14.0 ns. W-183 reproduced all three alone, on the same frames; drafts
0.8 and 0.10 lose the same three at the same bit, the offset load
plays no part (it loaded 0 in all three), and none is W-176's limit.
Two of them (`uni`, corners 5 and 6) are the old sender's `RFRQ` and
the `Q_SFD` clip; draft 0.12's halving at the lock and its `Q_SFD` hit
without the clip (6.13.5) keep both. The third is a limit, below.

**A run of one sign under two-level jitter (the second limit, W-183
section 1).** With two-level jitter (each crossing at `+J` or `-J` at
random), a run of crossings all at one level in the preamble looks to
the `Q_SFD` block detector like a phase step. In the lost frame (`two`
14.0 ns, random payloads, hub corner 20, run 1186, counted frame 8, a
settled frame of one sender) the lock left the two levels at -3 and +5
samples; 18 consecutive crossings drew `-J`; two `Q_SFD` blocks of 8
read `t = -6` and `t = -4`, within the clip, and each moved the sample
point one sample early; the next `+J` crossing then fell at +8, past
`PB`, a missing transition in `Q_SFD`: a false start, the SFD missed,
the frame lost. Draft 0.11's grid lost 1 of 500,000 two-level 14.0 ns
frames after a change of rate (random payloads) and 0 of 500,000 mixed,
0 of 250,000 random and 0 of 250,000 mixed from one sender; draft 0.12
loses the same frame (W-183 `g_c1n_rand.log`, `hz_sanity.log`), and so
do drafts 0.8 and 0.10. The run of 18 of one sign has a probability
of about 2^-17 at a given place [E: W-183]; the loss also needs the
lock a sample off centre toward the run. Seen: 1 of 500,000 on the
line where it fell, 1 of 2,000,000 over every two-level 14.0 ns line
of draft 0.11's grid (hub random and mixed, one sender random and
mixed, jobs 16's plain lines) [E: one event]; the frame was a settled
one (counted frame 8), so the change of rate is not part of the
mechanism. Draft 0.12 has 500,000 two-level one-sender 14.0 ns frames
(random and mixed, W-184), 0 lost. At 13.5 ns none of 2,000,000
two-level frames of draft 0.11's grid was lost (150,000 on draft
0.12); the mechanism is not excluded there [U]. A
clip of 4 removes it but loses a frame that 6 keeps (W-183 section 4),
and no clip value separates the two, since a lock residue and a run
of one sign give the same block: there is no small fix. It is
disclosed, as W-176's is (the next paragraphs). As Q15's 14.0 ns rule
is written, this one frame fails it on draft 0.12 too; whether the rule
is met with the limit disclosed was decided by the director on
2026-12-07: gate 5 is judged at 13.5 ns, the standard's figure, where
no frame was lost; the 14.0 ns margin line is not met by this one frame
and is disclosed here and in the write-up.

On draft 0.11, locally [C: W-173 `logs/`, W-176 `r1.log`, `r3.log`]:
on a two-level line with no pulse-width distortion the forced event
frames ended with `RDO` within -14 .. +14 (`f_hmm.log`): a record with
one direction at one limit loads the other limit difference (draft
0.10 loaded about +-70 there and lost 3 to 8 of 14,000 all-ones or
mixed frames, the table above). Where such an event opposes a real
offset, the load is short by `min(2 J, D)` (6.13.5). Forced, 160 event
frames a line (W-173 `dt_*.log`, W-176 `r1.log`, `r3.log`): `two` 9 ns
plus 4.5 ns of shift, all ones, 1 lost on each draft (the point where
the two drafts load the same value); `two` 6.75 ns plus 6.75 ns, 6, 9
and 9 lost on three all-ones and all-zeros lines and 5 on a mixed line
(draft 0.10: 4, 3, 3 and 4); `two` 7 ns plus 7 ns, 29 and 20 (draft
0.10: 15 and 8); `two` 4.5 ns plus 9 ns, 5.5 plus 8 and 8 plus 5.5, 1,
2 and 1 (draft 0.10: 0, 0, 0). A plain line of this kind was run at 9 +
4.5 ns only (14,000 frames, 0 lost on both). On a line with 6.75 ns of
two-level jitter and 6.75 ns of shift draft 0.11 is therefore worse
than draft 0.10 on these events, about twice; opposing events come 1
frame in 2,048, so such a line should lose about 2 in 100,000 frames of
equal octets and about 1.5 in 100,000 mixed frames, and at 7 + 7 ns
about 7 in 100,000 [E: W-176 MF-1; not run at a count that could show
it]. That is a tenth of what draft 0.10 lost on a plain two-level line.
Gate 5's lines are pure shapes and cannot see this case. A
two-level-plus-shift line (W-176 MF-1 item 5) is measured and
disclosed, not part of gate 5's pass rule (director's decision,
2026-12-02): the forced lines above are its measurement so far, and a
plain line at a count that could show it has not been run. A preamble whose distortion differs
from its data's (W-171 SF-6, `x171b.py`'s six lines, 800 a line): 4,
0, 164, 0, 0, 0 (`b_hmm.log`; draft 0.10 on the same seeds the same 4,
0, 164, 0, 0, 0, `b_hlk.log`; the 164 is the line with no distortion
on the preamble and 13.5 ns on the data, broadcast then random, where
draft 0.9, which kept `RDO` across frames, lost 0; W-171's own run of
that line on draft 0.10 lost 170). The load assumes that the preamble
carries the data's offset; the line model gives both the same `J`, and
how far a real cable separates them (the preamble's 100 ns pulses and a
run's 50 ns pulses see different slopes) is unknown [U]; gate 6 should
record the two offsets separately if it can. W-162's 24-point screen
(the table above) and the limits: `pat+`, `pat-` 9.0 / 9.5 ns and
`d3d` 8.0 / 8.5 ns lost 0 of 4,000 each (`lim_hmm.log`); W-140's
7.5.2.2 model (below), random octets, per-corner seeds, 4,000 a point:
`ieee` 13.5 / 15.0 / 16.5 / 18.0 ns 0 / 0 / 1 / 12, the same frames as
draft 0.10 on the same seeds (`ieee_hmm.log`, `ieee_hlk.log`; W-167's 0
/ 0 / 0 / 9 below was on seeds shared by all corners).

Also on draft 0.10, locally [C: W-167 `logs/`]: W-159's lost frame
(hub corner 1, `two`, 14.0 ns, run 1124) is decoded
(`t_1124_hlk.log`); `pat+`, `pat-` at 9.0 / 9.5 ns and `d3d` at 8.0 /
8.5 ns lost 0 of 4,000 each (`lim_hlk.log`); W-140's model of 7.5.2.2
(below) lost 0 / 0 / 0 / 9 of 4,000 at 13.5 / 15.0 / 16.5 / 18.0 ns,
the same nine frames as draft 0.9 (`ieee_hlk.log`; draft 0.8 0 / 0 /
0 / 12). **A new sender whose pulse-width distortion is mirrored**
(W-166 `x166.py`, as W-167 `x167.py`: 40 warm-up frames `dcd`, then 20
counted with rising -J, falling +J; 800 counted a line) lost 0 at 13.5
and at 14.0 ns in every line: mixed payloads after mixed (hub), the
same rotated so that the first counted frame is all ones, broadcast
frames only after random ones (ten corners at one rate, and hub),
the other sign (`dcdm` warm-up, `dcd` counted), and zero-padded frames
only (`m_hlk.log`). Draft 0.9 on the same lines at 13.5 ns: 120, 230,
720, 440, 760 and 81 of 800 (W-166 `mir.log`, `latch.log`,
`thr.log`); draft 0.8 on the broadcast line 46. Mirrored
broadcast-only lines at 12 and 11 ns lost 0 (draft 0.9: 477, 129); a
change from `dcd` 13.5 ns to `two`, to `uni` or to `dcdm` 6.75 ns, and
from `two` to `dcd`, lost 0 (draft 0.9 from `two` to `dcd`: 11);
1,518-octet all-zero and all-one frames after the mirror lost 0 of 18
each (`x_hlk.log`; 18 to 24 frames a line, tiny counts). Five of these
lines at 4,000 counted (`big_hlk.log`: ten corners broadcast and hub
all-ones-first at 13.5 and 14.0 ns, and the cold zero-padded line)
lost 0. **The first frames after `rst_n`** (no warm-up, 20 counted
from the first, ten corners, 800 a line, `dcd` 13.5 ns): broadcast,
zero-padded, mixed, broadcast under the mirrored line and random
payloads lost 0 each (`c_hlk.log`; draft 0.9: 5, 14, 5, not run, 0,
W-166 `cold.log`: 5 and 13 of 40 first frames, 1 of 40 second
zero-padded ones, none later). W-162's `dsw2_*.log`, which draft 0.9
cited as a mirrored sender, flipped the sampler's duty and not the
line, and are not a sender test (W-166 MF-1). These local points are
1/62 of gate 5's count and are not the gate.

Draft 0.8 with fixed payloads, `dcd`, one sender (W-160 MF-1, `x160.py
sw`, `pay.log`, `pay2.log`, 400 counted a corner; lost of the count):

| Payload, `dcd` | Loop | 8.0 ns | 10.0 ns | 12.0 ns | 12.5 ns | 13.0 ns | 13.5 ns |
|---|---|---|---|---|---|---|---|
| destination FF x 6, then 54 random octets; ten corners (4,000) | draft 0.8 | | | | 8 | 60 | 214 |
| the same | draft 0.7 | | | | | | 0 |
| the same; three corners (1,200) | draft 0.8 | 0 | 0 | 0 | | | 53 |
| 14 random octets, then 46 zero octets; three corners (1,200) | draft 0.8 | 0 | 87 | 1,200 | | | 1,200 |
| the same | draft 0.7 | 0 | 395 | 928 | | | 1,200 |

With `two` and `uni` at 13.5 ns both payloads lost 0 of 1,200 on draft
0.8. Draft 0.9 was not run on these payloads alone; its mixed payloads
hold both, every frame of a run (warm-up frames too) in turn, and lost
none at 13.5 and 14.0 ns (the rows above). W-160 read the zero-padded
frame as the `pat` shape made by the payload; with `RDO` the reference
no longer follows the one-direction runs, so the bound below does not
apply to it as it did to draft 0.8 [E: from the mixed rows; the
zero-padded payload at 10 to 12.5 ns was not run on draft 0.9 or 0.10; at 13.5 ns, draft 0.10, it lost 0 of 800 after a mirrored sender and from `rst_n`, above].

| `OCT = 1`, draft 0.8, lost of the count | `uni` | `two` | `dcd` |
|---|---|---|---|
| change of sender (40 frames at +-200 ppm, 20 counted at the opposite rate), ten corners x both directions, 8,000 a shape, 13.5 / 14.0 ns | 0 / 0 | 0 / 0 | 0 / 0 |
| one sender, ten corners, 15.0 / 15.5 ns, 4,000 a point | not run (15.0 ns only in the 7.5.2.2 model: 0 of 4,000) | 0 / 0 | 0 / 0 |
| **gate 5 slice**: corner 3 (45 %, taps -1/0/+1 ns), change of sender at 14.0 ns, 25,000 a shape in each direction | 0 of 50,000 | 0 of 50,000 | 0 of 50,000 |
| **gate 5 slice**: corner 3, one sender at 14.0 ns, +200 and -200 ppm, 25,000 a shape a rate | 0 of 50,000 | 0 of 50,000 | 0 of 50,000 |
| **gate 5 slice**: corner 3, one sender at 13.5 ns, +200 ppm, 25,000 a shape | 0 | 0 | 0 |
| **gate 5**: one sender at 13.5 ns, the ten corners, 25,000 a shape a corner | 0 of 250,000 | 0 of 250,000 | 0 of 250,000 |
| without the `Q_SFD` blocks (`mrn`, W-156's first choice), change of sender at corner 3, 14.0 ns, 25,000 a shape a direction | 1 of 50,000 | 0 of 50,000 | 0 of 50,000 |
| draft 0.7, the same | 1 of 50,000 | 27 of 50,000 | 19 of 50,000 |
| draft 0.7, one sender at 14.0 ns, corner 3, +200 ppm, 25,000 | 0 | 7 | 2 |

[C: W-156 `full_fin.log`, `g5_fin_hub140.log` (`two`), `g5_fin_hub140b.log`
(`uni`, `dcd`), `g5_fin_one140.log`, `g5_fin_one135.log`,
`g5_fin_c10one135_<shape>.log`, `g5_mrn_hub140.log`; W-154
`g5_q34_hub140.log`, `g5_q34_one140.log`. The loop's switches are set by
`final.sh`, `fullfin.sh`, `g5fin2.sh`, `c10fin2.sh`, not recorded in
these logs (W-160 SF-2 checked the scripts); `g5_fin_hub140.log` was
stopped after `two`, and `g5_fin_hub140b.log` holds `uni` and `dcd`.]
Of each 8,000 change-of-sender frames, 400 are first frames after the
change (40 a corner and direction); W-152 found the losses of earlier
drafts in frames 1 to 3, so the 95 % bound for the first frame after a
change at 13.5 ns is about 3 in 400 at the nine corners other than 3
(W-160 SF-1). The one `uni` loss of `mrn`
and of draft 0.7 is the same frame (a false start in `Q_SFD` after a
midrange lock about 2.5 samples off; W-156 `RESULT.md` section 3); the
`Q_SFD` blocks remove it. `FOFF = 1` (no term), from `rst_n`, ten
corners, 10,000 a shape: none lost at 13.5 and 14.0 ns in any shape,
measured on `mrn` (W-156 `foff_mrn.log`; `fin` differs only in `Q_SFD`;
not re-run on `fin`). Draft 0.7, one sender, ten corners, 1,000 a
corner: none lost of 10,000 a shape at 12.5, 13.5, 14.0 and 14.5 ns in
any shape (W-153 `e8_c10_135.log`, `e8_c10_125_145.log`); those lines
were not re-run on draft 0.8 except as the rows above give.

| `OCT = 1`, one sender, 400 frames a point, ten corners | clean to | lost of 4,000 (worst of 400), by `J` |
|---|---|---|
| `pat+` | 9.5 ns | 9.0: 0; 9.5: 0 (draft 0.7: 26) |
| `pat-` | 9.5 ns | 9.0: 0; 9.5: 0 (draft 0.7: 28) |
| `d3d` | 8.5 ns | 8.0: 0; 8.5: 0 (draft 0.7: 8); 9.0: 12 (draft 0.7: 477) |

[C: W-156 `scr_mrnfs8c6.log`, `lim_fin_*.log`; draft 0.7: W-153
`e8_pat.log`, `e8_d3d.log`; draft 0.6: `pat` clean to 9.0 ns, `d3d` to
8.5 ns, W-150 `t5_pat.log`, `t2_pat.log`.] The bound below is 9.8 ns at
the worst of these corners and 10.9 ns at nominal taps and 50 %. The
block detectors gain on both, and the bound (9.8 ns at the worst
corner) is now closer for `pat`. `pat` above 9.5 ns and `d3d` above 9.0
ns were not run on draft 0.8.

| `OCT = 0`, 400 frames a point, duty 45 / 50 / 55 % x +200 / -200 / 0 ppm | `uni` | `two` | `pat` | `d3d` | `dcd` |
|---|---|---|---|---|---|
| draft 0.8 | as draft 0.6: with `OCT = 0` draft 0.8 is draft 0.7 apart from rule 2's hunt rule, and draft 0.7 is draft 0.6 (the same `step(v)`, W-153 `cf8.log`); not re-run | as draft 0.6 | as draft 0.6 | as draft 0.6 | as draft 0.6 |
| draft 0.6 (W-150) | 6.5: 0; 7.0: 4 (1) | 4.0: 0; 4.5: 1 (1) | 4.0: 0; 4.5: 18 (6) | 4.0: 0; 4.5: 25 (8) | 4.0: 0; 4.5: 5 (3) |
| draft 0.6 with the midrange lock (`NREC` 9, `NWALK` 33; not adopted) | 6.5: 305 (61) | 4.0: 0; 4.5: 20 (8) | as above | 4.0: 611 (118) | 4.0: 0; 4.5: 19 (6) |

`J` in ns: lost of 3,600 (worst point of 400), one sender as above;
`pat` is `pat+` and `pat-` together (7,200) [C: W-150 `t2_oct0.log`,
`t2_oct0mr.log`]. Rule 2's hunt rule (6.13.5) never fired on a line
W-156 swept, all at `OCT = 1`; with `OCT = 0` it was not swept. On the 12.5 ns grid the midrange
is quantised too coarsely and loses at the limits loop C holds, so with
`OCT = 0` the lock is draft 0.5's (`NREC = NWALK = NLOCK`).

**Before the midrange lock** (W-149 `RESULT.md`, `oct.log`, `octtol05.log`,
`octtol10.log`; draft 0.5's loop with its limits doubled on the same 8
samples, 20 runs of 20 counted frames, 400 a point): at nominal taps,
duty 45 / 50 / 55 % and +200 / -200 / 0 ppm, `uni` and `dcd` lost 0 of
400 at 12.5, 13.5 and 14.5 ns at every corner, `two` 0 at 12.5 ns, 0 to
1 at 13.5 ns and 0 to 4 at 14.5 ns; with the taps 0.5 ns off (seven
patterns) `uni` 13.5 ns lost 0 and `two` 13.5 ns 0 to 3 of 400, and 1 ns
off `two` 0 to 2. At 1,000 frames a point the worst corner lost 4
(W-150 `LOOPS.md`). The same loop on draft 0.5's 4 samples a clock lost
up to 1 (`uni`), 54 (`two`) and 8 (`dcd`) of 400 at 13.5 ns.

**The bound for `pat` and `d3d`** [E: W-143 `LOOPS.md`, after MARGIN
3.2]. A receiver knows its reference only to the sample interval `q` that
holds the ideal crossing, and the sample a quarter bit before the mid
crossing must clear every crossing within `X` of its ideal place: `X <=
25 - q`. In `pat` the preamble's crossings all sit at one limit, so the
reference learnt from them is `J` off, and the first data bits, at `+-J`,
are up to `2J` from it; in `d3d` a boundary and the next mid crossing
alternate in direction, so one is on the grid and the other `2J` off. In
both `X = 2J`, so **`J <= (25 - q) / 2`**: 10.9 ns with `OCT = 1` at
nominal taps and 50 % duty (`q` 3.125 ns), 10.3 ns at 45 or 55 % (`q`
4.375), and 9.8 ns with a tap 1 ns off at 45 or 55 % (`q` 5.375, the
largest gap in the tolerance box of 6.13.1); 6.25 ns with `OCT = 0` at
50 % (`q` 12.5) and 5.6 ns at 45 or 55 %. No receiver that keeps one
phase reference from the crossings before a bit and decides the bit from
samples at fixed offsets from it (6.13.5 with any loop filter or lock
rule) can do better on these grids, since the first data bits are
decided before any loop could pull the reference to the data's mean; a
continuous-time receiver of that kind (`q = 0`) is bounded at 12.5 ns.
Receivers of another kind are not covered: a decoder that measures pulse
widths decodes `pat`, and one that times rising crossings only decodes
`d3d`, at 13.5 ns (W-146 `width.log`), and do worse elsewhere; one beside
the loop, the frame chosen by its FCS, was rejected (W-147: it needs a
frame buffer of up to 759 words a path that the block does not have,
about 150 more flops, and a mixed shape defeats it at 10 ns). The bound
is for the worse of the two signs, which the receiver cannot tell apart.

**What 802.3 asks** [S: 802.3-2022, read 2026-11-30, W-140
`IEEE_7522.md`]. 14.3.1.3.1 is the MAU's clause: it passes RD signals
with zero-crossing jitter up to +-13.5 ns from the ideal on to DI,
adding at most +-1.5 ns. The decoder's clause is 7.5.2.2: no FCS error
with random edge jitter of 0 to 12 ns on the preamble's transitions
and 0 to 18 ns on every other transition, after 47 preamble bits and
the SFD; its NOTE expects 16.5 ns at the DTE, much of it a steady
shift of the mid-bit transitions. The reference is the ideal crossing,
so `pat` and `d3d` at 13.5 ns are inside 14.3.1.3.1's signal set, and
the bound above says this receiver cannot decode them past 9.8 to
10.9 ns. In W-140's model of 7.5.2.2's test (47 preamble bits, uniform
+-12 ns on the preamble's crossings and uniform +-J on the rest, ten
corners, 400 counted a corner, random payloads, `NOCD = 1`; whether
"random edge jitter of 0 to 18 ns" is uniform in +-18 ns is W-140's
reading) draft 0.8 lost 0 of 4,000 at 13.5, 15.0 and 16.5 ns and 12 of
4,000 at 18 ns (W-160 `ieee.log`); draft 0.9 lost 0 / 0 / 0 / 9 of
4,000 at 13.5 / 15.0 / 16.5 / 18.0 ns (W-162 `ieee_sat+rdc.log`), and
draft 0.10 the same, the same nine frames (W-167 `ieee_hlk.log`; every
corner on the same seeds); with a different seed at each corner, drafts
0.10 and 0.11 lost 0 / 0 / 1 / 12, the same frames (W-173
`ieee_hlk.log`, `ieee_hmm.log`). With mixed payloads drafts 0.9 and
0.10 lost 0 / 0 / 0 at 13.5 / 15.0 / 16.5 ns (W-171 `ieee_mix.log`, 800
a point, 80 different sequences; not run at 4,000 nor on draft 0.11).
This
model was not run at gate 5's count. As a steady shift (`dcd`, the
NOTE's own form), draft 0.9 lost none of 800 random-payload frames at
16.5 and at 18.0 ns (ten corners, W-166 `hi.log`; `RDO` ended at 156
to 168 and 170 to 179), and none of 800 at 15.0 and 15.5 ns under
`dcd` and `two`, nor `dcd` 15.0 ns with mixed payloads (the same log);
mixed payloads above 15.0 ns, and drafts 0.10 and 0.11 above 14.0 ns under
`dcd`, were not run. [U: commercial 10BASE-T parts are
said to state +-18 ns of receive jitter tolerance; no data sheet named,
W-149 `RESULT.md`.]

**The frequency term and a change of sender.** `RFRQ` starts at 0 after
`rst_n`, a change of `OCT` or a write of `FOFF = 1`, and at `OCT = 1`
learns `64 t` a block: from `rst_n`, at +-200 ppm, it holds about 45 %
of its settled value after one 64-octet frame, 70 % after two and 95 %
after five, and settles at 3,100 to 4,500 (median about 3,750, 112 % of
the rate's 3,355; with no rate error within +-830) [C: W-156
`rfrq_mrn_two.log`, `rfrq_mrn_uni.log`, 13.5 ns, 30 runs a corner;
measured without the `Q_SFD` blocks, which do not touch `RFRQ`, and
without draft 0.12's halving at the lock; with the halving the learning
curve and the settled range were not measured [U]]. Draft 0.12 halves
it at every lock (6.13.5): a change of sender (a hub or repeater
segment) starts the next frame with half the old sender's term, still
the wrong sign for a sender 400 ppm away, and the block detector
carries that frame through while relearning (the table above: draft
0.11, with no halving, lost two such first frames at 14.0 ns, `uni`,
mixed payloads, of 500,000; draft 0.12 on the three hub corners
where they were lost, none of 75,000 a line, and on the ten
one-sender corners at 14.0 ns, random and mixed payloads, none of 250,000 a
shape; its whole grid, W-193: none lost of 500,000 on any hub uniform line). `RFRQ` follows the line's jitter
pattern as well as its rate (6.13.5), so a change of cable or traffic
on a one-sender link moves it as a change of sender does. Sender steps
smaller than 400 ppm were not run. A change of sender whose earlier
frames carried a pattern (the old sender can leave `RFRQ` at its limit,
about 490 ppm wrong) was not run from that state. `RDO` is not kept
across a change of sender: the lock loads it from each frame's
preamble (6.13.5), and a sender whose pulse-width distortion is
mirrored lost no frame locally (the draft 0.10 and 0.11 paragraphs
above) nor on draft 0.11's gate 5 grid (W-173 `hazel_code/run9.sh`
jobs 9 to 14, the table above); not run on draft 0.12.

**Long frames** (1,518 octets) were run on draft 0.5's loops, and on
draft 0.8 by W-160 (`long.log`, random octets, 2 uncounted and 4
counted frames, 40 runs, three corners, 160 counted a corner): 0 of 480
at each of `two`, `uni`, `dcd` at 13.5 and 14.0 ns, and 0 of 320 `two`
and `dcd` at 13.5 ns after a change of sender at corner 3. A long frame
has 759 blocks; with `two` about 1 frame in 43 holds a block that saw
one limit only, so about 11 of each 480 should have held one: nothing
shows at this count, which is small. Not run at gate 5's count. On
draft 0.9 only W-166 `long.log` (`dcd` 13.5 ns, corners 1, 3 and 9:
three random frames then three of 1,514 zero octets, of one octets, or
random; from `rst_n` four mixed): 0 of 18, 18, 18 and 24, `RDO` ending
at 128 to 131 and `RFRQ` within -256 .. +3,776. On draft 0.10 only
W-167 `x_hlk.log`: all-zero and all-one frames after a mirrored
sender, 0 of 18 each; from `rst_n` long mixed frames 0 of 24. These
are tiny counts; the line that would show a slow wind-up (1,518-octet
all-zero and all-one frames under `dcd` and `uni` at 13.5 ns, a few
thousand frames, one sender and after a change of rate) is not in the
gate 5 grid (W-166 SF-5). No long frame was run on draft 0.11 or
0.12. A frame of 1,518 octets reads `LONG = 0` and one of 1,519 or more
`LONG = 1` (6.13.6); the bit only reports, so these loss figures are
unchanged by it. Gate 2's model and RTL tests deliver 1,518-, 200- and
2,000-octet frames whole (W-181 Q4, W-182 Q2), as draft 0.12 still
requires.

**Rate.** 802.3 allows 10 Mb/s +-0.01 % [S 7.3.2 via R], and the board
clock adds 100 ppm: up to 200 ppm, one 3.125 ns sample of drift in about
156 bits at `OCT = 1`. Without the halving (drafts 0.8 to 0.11) the
frequency term supplies the votes the drift needs once it has learnt
the sender (about 112 % of the rate's value, above). With draft 0.12's
halving it holds about a third to two thirds of the rate's value
through a 64-octet frame on the one run logged (6.13.5), and the block
detectors' `d` supplies the rest; longer frames were not run [U].
Without it (`FOFF = 1`) the block detectors alone hold the
phase: without the `Q_SFD` blocks (`mrn`) they lost none of 10,000 a
shape at 13.5 and 14.0 ns from `rst_n` (the paragraph under the first
table above), where draft 0.7's proportional loop with `FOFF = 1` lost
none at 13.5 ns and was not run at 14.0.

**What may be claimed** (for `docs/ETHERNET.md` and the write-up). Draft
0.11's gate 5 grid has reported (W-173 `hazel_code/run9.sh` jobs 1 to
16 with `CAND=sat+rdc+hmm+rnd+nclp`, seeds per corner, on Hazel; the
table above): 0 lost on every 13.5 ns line, 3 frames lost at 14.0 ns
on the change-of-rate lines. Draft 0.12 is draft 0.11 with the halving
and the `Q_SFD` hit (6.13.5); draft 0.11's counts are not draft 0.12's,
since the two rules change the loop. Draft 0.12's gate 5 grid has
reported too (W-193, 2026-12-05, Hazel jobs 2342145-2342152,
2342457-2342464, 2342667-2342674, `CAND` = draft 0.12's, the same 16
lines and per-corner seeds; the table above): 0 lost on every 13.5 ns
line, random and mixed payloads, one sender and change of rate, and on
every mirrored-sender, broadcast, zero-padded and cold-start line; at
14.0 ns 1 frame lost, hub (change of rate), two-level, random payloads,
1 of 500,000 (corner 20, counted frame 8), the same single frame draft
0.11 lost there (the two-level limit below, not a regression); draft
0.11's two uniform-jitter losses at 14.0 ns are not lost (0 of 500,000). Lines that reported for earlier drafts only, on seeds shared by
all corners: draft 0.9, hub (change of rate), mixed payloads, `dcd`
14.0 ns, 0 of 500,000 (W-163 `local_g5/mix/results/hub140_dcd.log`);
draft 0.10, the same line, 0 of 500,000 (W-168
`local_g5/run/results/hub140_dcd.log`). Neither is a draft 0.12 count.
The quoted sentences carry draft 0.8's measured gate 5 counts, marked
as such, for random payloads, beside draft 0.12's counts; the mixed
grid lost none on draft 0.12, so the sentence on payloads stands. Every
figure is simulated [C], at 20 to 1,250 starting clock phases, at the ten corners
above (duty 45 to 55 %, each tap within +-1 ns, the two ends' clocks up
to 200 ppm apart or matched), with the carrier input ignored (`NOCD =
1`), and leaves out comparator offset, the falling clock branch and pad
skew beyond the tap budget (W-141 SF-1). The quoted sentences carry
those caveats themselves, since 6.13.9 item 7 sends only them to
ETHERNET.md. Gate 5's pass rule (Thomas, 2026-11-30, QUESTIONS Q15) is
stricter than anything run on draft 0.8 (draft 0.11's grid ran it in
full, above): zero frames lost in 25,000 per jitter
shape (uniform, two-level, duty-cycle) at 13.5 ns at each corner (duty
45/50/55 %, taps +-1 ns, +-200 and 0 ppm), both for one sender and for a
change of sender, and zero lost in 25,000 at 14.0 ns at the worst corner
of each shape. Q15's rule as written does not name the payload; this
text proposes "random payloads and the mixed payloads of 6.13.10" (W-160
MF-1). The draft 0.8 figures here are 400 frames a corner (20 phases;
4,000 a point at the ten corners, 8,000 for the change of sender)
except the corner-3 rows, which are the first slice
of gate 5 (25,000 a shape), and one sender at 13.5 ns at the ten
corners (25,000 a shape a corner); the rest of gate 5 (the change of
sender at 13.5 ns at the other nine corners at 25,000, and the 14.0 ns
line at any corner but 3) is not run. Corner 3 was taken as the worst
corner of every shape because it was the only one that lost frames in
draft 0.7; no search for draft 0.8's worst corner was made. Also not
run, and not covered by the quoted sentences: `FOFF = 1` with the
`Q_SFD` blocks (measured on `mrn` only); `NOCD = 0` with the new `CR ==
0` rule (unobservable by argument only); `OCT = 0` on draft 0.8 or 0.9
(draft 0.6's loop with one hunt rule changed, not re-run, and that rule
never swept there); 7.5.2.2's jitter at gate 5's count; a change of
sender starting from `RFRQ` at its limit; a sender
whose distortion differs between preamble and data, beyond W-171's six
lines (W-171 SF-6); random jitter together with pulse-width
distortion, beyond forced-event lines (with two-level jitter about 1
frame in 2,000 on such a line loads too small an offset, and 5 % of
those with 60 equal octets were lost at 6.75 + 6.75 ns, 15 % at 7 + 7
ns; uniform jitter with a shift was not run) (W-176 MF-1); and
two-level jitter at 14.0 ns with a long run of crossings of one sign in
the preamble (about 1 frame in 500,000 lost [E]: 1 of 500,000 on draft
0.11's change-of-rate line, random payloads, the same frame lost on
drafts 0.8, 0.10 and 0.12; none of 2,000,000 at 13.5 ns, the mechanism not excluded there) (W-183, the second limit
above). The first quote names these itself (W-166 SF-7).

> With `OCT = 1` (RXD and three copies delayed about 3.125, 6.25 and
> 9.375 ns, each within +-1 ns, on IN0 and IN2 to IN4, and a 40 MHz
> clock at 45 to 55 % duty at the sampling flops), the simulated
> receiver (draft 0.8's loop; draft 0.12's loop: none of 250,000 a shape a line from one sender and none of 500,000 a shape after a change of rate at +-13.5 ns, random and mixed payloads, W-193)
> lost no 64-octet frame of random octets when each zero crossing moved by up to
> +-13.5 ns, independently and uniformly, at random at either limit, or
> as a fixed pulse-width distortion (rising and falling crossings at
> opposite limits): for each of the three shapes, none of 250,000
> frames from one sender (after 40 frames from it) at +-13.5 ns (25,000
> at each of ten corners), none of 25,000 at each of +200 and -200 ppm
> at +-14.0 ns at the corner that had lost frames before (45 % duty,
> taps -1/0/+1 ns), and none of
> 4,000 two-level or pulse-width frames at +-15.0 and +-15.5 ns (400 a
> corner; draft 0.8's loop); none of 8,000 at +-13.5 ns or at +-14.0 ns after a change of
> sender 400 ppm away (40 frames from one sender, then 20 counted from
> the other), and none of 25,000 a shape in each direction at +-14.0 ns
> at the corner that had lost frames before. The pulse-width result
> depends on the payload: with draft 0.8's loop, frames starting with
> the broadcast address (48 equal bits) lost 214 of 4,000 at +-13.5 ns
> and 8 of 4,000 at +-12.5 ns, and frames padded with 46 zero octets
> were all lost at +-12 ns (87 of 1,200 at +-10 ns, none at +-8 ns);
> draft 0.11 removes the pulse-width offset, measured on each frame's
> own preamble, from runs of equal bits and lost none of 4,000 or 8,000
> such mixed frames a point (a quarter of each kind) at +-13.5 and
> +-14.0 ns, nor any of 140,000 all-ones or mixed frames on a
> two-level line (112,000 different sequences, 126 of them with such a
> record; where draft 0.10 lost 2 to 6 in 10,000) (draft 0.9 also none of 24,000 at +-14.0 ns after a change
> of rate; draft 0.12 none of 500,000 a shape at +-14.0 ns after a change of rate except one two-level frame, below, W-193). The
> runs cover 20 to 1,250 starting clock phases at ten corners of duty,
> tap error and rate (the two ends' clocks up to 200 ppm apart or
> matched; the corners chosen as the worst of an earlier loop's sweep),
> with the carrier input ignored. 802.3's decoder test (7.5.2.2) is
> random jitter of up to 18 ns on the frame and 12 ns on a 47-bit
> preamble; in a model of it, with a different seed at each corner, the
> simulated receiver (drafts 0.10 and 0.11 alike, the same frames) lost
> 1 of 4,000 frames of random octets at 16.5 ns and 12 of 4,000 at 18
> ns (with every corner on the same seeds, drafts 0.9 and 0.10: none
> at 16.5 ns, 9 at 18 ns). 14.3.1.3.1's +-13.5 ns is what the front
> end must pass on. These are simulation results (at 95 %, a loss rate
> below about 3 in 250,000 a shape for losses that depend on the
> corner; for losses that depend on the jitter pattern the ten corners
> of draft 0.8's grid repeat the same 25,000 sequences, so about 3 in
> 25,000; about 4 in 10,000 on the 8,000-frame lines, where none was
> lost), not conformance. Not simulated on this loop at those counts:
> the carrier input in use, the frequency term switched off, frames
> longer than 64 octets, a new sender whose pulse-width distortion
> differs from the last one's (800 to 4,000 frames a line locally, none
> lost; with the previous draft's loop none of 250,000 or 500,000 a
> line on twelve such lines), and a preamble whose pulse-width distortion differs from its
> data's (800 frames a line locally on six lines; with none on the
> preamble and 13.5 ns on the data, 164 of 800 broadcast frames were
> lost), and random jitter together with pulse-width distortion, beyond
> forced-event lines (with two-level jitter about 1 frame in 2,000 on
> such a line loads too small an offset, and 5 % of those with 60 equal
> octets were lost at 6.75 + 6.75 ns, 15 % at 7 + 7 ns; uniform jitter
> with a shift was not run). On the larger grid (500,000 frames a
> shape after a change of rate, 250,000 from one sender, the previous
> draft's loop) none was lost at +-13.5 ns and three at +-14.0 ns, all
> after a change of rate: two of 500,000 mixed frames under uniform
> jitter, each the first frame from the new sender, which this draft's
> loop keeps (none of 500,000 on the hub uniform lines, W-193; the rest
> of its grid none either, but for the frame next); and one of 500,000 frames of
> random octets under two-level jitter, where a run of about 18
> crossings at one limit in the preamble moves the receiver's phase,
> which this draft's loop loses too (none of 2,000,000 two-level frames
> at +-13.5 ns on that grid, though the mechanism is not excluded
> there). Two other shapes, the preamble
> and the data at opposite limits and the alternating pulse widths of the
> IEEE 802.3d test signal, are decoded to +-9.5 and +-8.5 ns (400
> frames a point, no loss): no receiver that sets its phase on the
> preamble and decides each bit from samples at fixed offsets from that
> phase can pass about 9.8 to 10.9 ns on these samples (12.5 ns with
> continuous ones); these shapes at +-13.5 ns are inside what
> 14.3.1.3.1 lets a line carry, so on such a line the receiver loses
> frames above the figures given. The simulation
> samples at the board's delay taps and the clock edges; comparator
> offset, the clock inverter of the falling samples and input-pad skew
> beyond the taps' +-1 ns are not modelled.

> With `OCT = 0` (IN0 alone, both clock edges; no delay line) the
> receiver (draft 0.6's loop; draft 0.8 changes one hunt rule there and
> was not re-run) decoded every frame in simulation (400 frames of 64 octets at
> each point, duty 45 to 55 %, up to 200 ppm) with up to +-6.5 ns of uniform jitter and +-4 ns in every other shape tried (at 0.5 ns more it lost up to 8 of 400; one sender, or the frequency term off): a
> third to a half of 802.3's +-13.5 ns. It is meant for loopback and
> short cables.

Shorter, for ETHERNET.md's table: "`OCT = 1`: +-13.5 ns uniform and two-level jitter, pulse-width jitter with random payloads, none lost of 250,000 a shape from one sender (25,000 a corner; 4,000 two-level and pulse-width at 15.5 ns) and of 8,000 after a change of rate (draft 0.8; draft 0.12: none of 250,000 a shape a line from one sender and of 500,000 after a change of rate, W-193); pulse-width jitter with runs of equal bits: none lost of 4,000 to 8,000 a point at 13.5 and 14.0 ns, and none of 140,000 all-ones or mixed frames on a two-level line with no steady shift (draft 0.11; draft 0.8 lost broadcast frames above +-12 ns; two-level jitter with a steady shift as well loses about 2 in 100,000 such frames at 6.75 + 6.75 ns [E], forced-event lines only); two-level jitter at 14.0 ns loses about 1 frame in 500,000 to a long run of one sign in the preamble [E] (1 of 500,000 after a change of rate; none of 2,000,000 at 13.5 ns, mechanism not excluded there); uniform jitter at 14.0 ns after a change of rate: 2 of 500,000 mixed frames lost with draft 0.11's loop, none of 75,000 a line on three corners with draft 0.12's, and none of 500,000 on its whole grid (W-193); +-9.5 and +-8.5 ns preamble-offset and 802.3d shapes; `OCT = 0`:
+-6.5 ns uniform, +-4 ns every other shape; simulated, 64-octet frames, 20 to 1,250 clock phases, 200 ppm, taps
+-1 ns, duty 45 to 55 %, offset and pad skew not modelled; 802.3
7.5.2.2 tests a decoder with 18 ns of random jitter: random octets, 12 of
4,000 lost there and 1 at 16.5 ns with a seed per corner (drafts 0.10
and 0.11), 9 of 4,000
and none at 16.5 ns with the corners on shared seeds (drafts 0.9 and
0.10)." Not to be written: "conforms to
802.3", "compliant", or "meets 14.3.1.3.1" in either mode: 7.5.2.2's
18 ns is not met in simulation, and gate 6 has not given the real
sample instants (draft 0.5's rule, restored by W-152 MF-3).

**Preamble.** A lock needs 41 consecutive cells with a mid crossing, and
the SFD must then be decoded whole after the lock, so the lock cell may be
the SFD's first bit at the latest: 40 preamble bits and that cell. Of the
56 preamble bits the receiver may therefore lose up to 16. At `OCT = 1`,
16 bits lost lost no frame of 3,600 at 13.5 ns two-level or uniform
(draft 0.6)
(nominal taps, duty 45 to 55 %, +-200 and 0 ppm), and 17 lost lost 2,714
of 3,600 even at 12.5 ns [C: W-150 `t2_pre16.log`]. With 16 bits lost the
midrange lock still records its 24 crossings and walks before the lock;
it shares the 40 bits with the hunt, it does not need more. 7.5.2.2
tests with 47 preamble bits (9 lost); the receiver needs 40 [S: W-140
`IEEE_7522.md`]. On draft 0.8 with 9 and with 16 bits lost, none of
4,000 a shape was lost at 13.5 ns `two`, `uni`, `dcd`, ten corners
(W-160 `pre.log`); not run on draft 0.9 except within the 7.5.2.2
model (47 bits); on draft 0.10 with 16 bits lost, mixed payloads, 13.5
ns, `dcd` and `two` each lost 0 of 800 (W-171 `pre16.log`, ten corners,
80 different sequences); not run on draft 0.11 or 0.12 except within the 7.5.2.2
model (47 bits). (CS8900A loses 1 to 2 bits [2nd].) The lock cell decides its bit at its `PB` sample if the
locking crossing is at `p <= PB`; a later locking crossing leaves the
lock cell undecided (6.13.5, chain rule; W-146 SF-8), and when the lock
cell is the SFD's first bit, that bit and the frame are lost. There is
no SFD search limit: a preamble of any length is received.

**Link pulses cannot start a frame.** A chain needs a mid crossing in each
of 41 consecutive cells, about 4.1 us; a cell with none sets `RNG <= 0`,
and every entry to `Q_HUNT` waits for 16 cycles without a crossing first.
An NLP is one positive pulse 0.6 to 2.0 BT wide with an undershoot [2nd:
UNH-IOL 14.2.4, Figure 14-12], so its crossings fall within about 3 cells,
and the next pulse is 16 ms +- 8 ms away [S 14.2.1.1 via R]. An FLP burst
is pulses of the same shape 62.5 us apart [R: `firmware/tenbaset_link.loom`].
Neither can reach `RNG == 41`, whatever RXC does (link pulses pass the
squelch). A chain that did lock would still need the SFD, and only
`Q_DATA` delivers words. `tenbaset_link_rx` reads the same pulses on
RXC, `pin_in(9)` (6.13.1). (Formal: ERX-3.)

**A frame cut short is not hunted again inside itself.** After a false
start or an end word, the hold-off waits for 16 cycles (400 ns) with no
crossing on the line, which data never gives (it crosses at least every
100 ns); the gap between frames (9.6 us) and TP_IDL's one crossing do. A
payload that carries a preamble and an SFD is therefore not delivered as
a second frame (W-141 SF-2).

**The end of a frame.** After the last bit the line is the start of TP_IDL,
positive for at least 2.25 BT [S 14.3.1.2.1 via R]; after a final 0 its
rising edge is a boundary crossing at the next cell's start, before `PA`.
So the next cell reads high at `PA` and at `PB`: a missing transition,
`CAUSE = 0`, and TP_IDL is never decoded as a bit. If the `PB` sample is
in cycle `k`, `Q_E1` begins at edge `k + 2` (the registered decision), a
one-byte last word is pushed at edge `k + 3` and the end word at edge
`k + 4`, about 0.7 BT plus 100 ns after the frame's last bit. The carrier
filter is a backup for this end because it is **longer**: RXC must stay
low for 8 cycles (200 ns) after the squelch closes, so it ends a frame
only when the missing transition did not. RXC dropouts shorter than 8
cycles do nothing.

**Pace.** One data word every 16 bits: 1.6 us, 64 clocks, 16 slots of the
owner at 40 MHz. The FIFO holds 3 data words (4.8 us) beside the end word.
A loop `JP 22, 1, end; JP 15, 0, loop; CSRR rd, ERX_DATA; ST; ADDI; JMP`
takes 7 slots a word (`ST` is two). Between frames firmware has the
9.6 us gap, 6.4 us of preamble and 1.6 us to the first word: about 175
slots.

#### 6.13.8 Isolation, ownership and the scheduler

- **No memory.** The block has no port on the instruction memory; every
  F cycle still fetches for its thread (SCHED-1, SCHED-2 and 6.11 are
  unchanged). Words reach data memory only by the owner's `ST`.
- **No pin output.** The block writes none of `PIN_OUT`, `PIN_OE`,
  `OD_MASK`, `uo_out`, `uio_out`, `uio_oe`. It reads up to five pads, which
  stay readable by every thread exactly as before (6.13.1).
- **Observed only through** `ERX_CTRL`, `ERX_STAT`, `ERX_DATA` and
  `pin_in(15)`, `pin_in(22)`. The host has no access to it.
- **Ownership is by convention**, as for 6.12: one thread does every ERX
  access, reads included, since a read pops. ISO-1's precondition gains
  "no other thread reads or writes `ERX_*`"; the owner's view then depends
  only on its own accesses, the pads IN0 to IN4 (rising and falling
  samples) and the clock. ISO-1's "thread `t`'s inputs" gain the falling
  samples of IN0, IN2, IN3 and IN4, and the miter compares the ERX state when `t`
  is the owner. A second accessor is not undefined (6.13.6 orders it), and
  the assembler's whole-program check can flag it.
- `CTRL.RESET` and the host's run control do not touch the block. A halted
  owner leaves the receiver running: words fill the FIFO, later ones are
  dropped (`OVFL`), end words are kept while there is room.

#### 6.13.9 Declarations and the edits elsewhere

`isa/isa.yaml`, as the RTL change would add them:

```yaml
  0x1B: {name: ERX_CTRL, rw: RW, bits: 5,  doc: "ERX (Ethernet receiver, SEMANTICS 6.13) {FOFF[4], FLUSH[3] (write 1, reads 0), NOCD[2], OCT[1] (8 samples a clock on IN0, IN2..IN4; else 2 on IN0), REN[0]}; reset 0; every write restarts the receiver; an OCT change or FOFF=1 clears the frequency term"}
  0x1C: {name: ERX_STAT, rw: RW, bits: 11, doc: "ERX: {FALSC, ELOST, OVFL, RCR, RFRM, RLCK, REND, RRDY, RQN[2:0]}; write 1 to clear bits 10:8; reads 0 after reset, bit 7 (RCR) then follows the filtered carrier"}
  0x1D: {name: ERX_DATA, rw: R,  bits: 16, doc: "ERX: the FIFO head, 0 if empty; a CSRR pops it"}
```

and in `pins:`

```yaml
  15: {name: ERX_RDY, dir: status, pad: "none (Ethernet receiver: a data word at the FIFO head, SEMANTICS 6.13)"}
  22: {name: ERX_END, dir: status, pad: "none (Ethernet receiver: the end word at the FIFO head, SEMANTICS 6.13)"}
```

with the comments of IN0 to IN4 naming RXD, RXC, RXD1, RXD2 and RXD3. `meta.version`
goes to "0.6.0" (new CSRs and pins, no new instruction) and the header
comment gains "0.6.0 adds the Ethernet receiver's CSRs and status pins
(D-037)". CSR numbers 0x1E and 0x1F stay free. Section 9 is unchanged.

Decode: after `python -m tools.loomisa gen`, `loom_decode` provides
`csr_erx_ctrl`, `csr_erx_stat`, `csr_erx_data`. Writes are `is_csrw &
csr_erx_*` in W with the W-stage value; the pop is `is_csrr &
csr_erx_data` in W, qualified like a write, with the X-cycle `RQN > 0`
carried to W; reads join `loom_core`'s `csr_rdata` mux with the value
visible in X. Hand-written RTL never compares the CSR field itself.

`CAPS` reads **0x9EBA** with the block: 0x96BA (`src/loom_top.v`, with
the serializer) with bit 11 set. `VERSION` reads 6.

The other edits of the docs commit:

1. Section 3, the table: rows "`pin_in(15)`: `RRDY` of 6.13" and
   "`pin_in(22)`: `REND` of 6.13", both as visible in cycle `x`; "index 15
   and 22..31: 0" becomes "23..31". The same in 6.12.7's sentence "Index
   15 and 22..31 still read 0".
2. Section 5: `CAPS[11]` Ethernet receiver built (no longer "zero"); the
   example values gain "0x9EBA with the receiver"; the global reset list
   gains "the receiver's state, 6.13.3".
3. Section 6.6: the list of CSRs of a feature that may not be built gains
   `ERX_*`; and "`CSRR ERX_DATA` also pops (6.13.4)".
4. Section 10: the model is also given the values of `ui[0]`, `ui[2]`,
   `ui[3]` and `ui[7]`
   at every falling clock edge.
5. ARCHITECTURE 3.1: the index list (15 `ERX_RDY`, 22 `ERX_END`) and the
   notes for `ui[0..3]` and `ui[7]`; 5.1: the three CSRs; 7: the ownership paragraph
   names the ERX CSRs and says reads count; 8: the receiver beside the
   serializer.
6. `loom_pins.v`'s header comment (lines 12 and 14, "15 reserved" and
   "22..31") changes in the RTL commit; the `pin_in_vec` assignment gains
   bits 15 and 22.
7. `docs/ETHERNET.md`: "No receive" is replaced, with the two modes and
   their tolerances in the words of 6.13.7 "What may be claimed", and a
   line saying that with `OCT = 1` no frame was lost in simulation at +-13.5 ns after
   a change of sender 400 ppm away, and at +-14.0 ns the losses of 6.13.7's second limit and table (6.13.7's counts: 64-octet frames,
   `NOCD = 1`, one step size), so a hub segment is run with `FOFF = 0`;
   `FOFF = 1` remains for segments where that is found not to hold; and
   that with `OCT = 0` a hub segment sets `ERX_CTRL.FOFF`.
8. `CLAUDE.md`, the Verilog subset ("synchronous active-low reset"): one
   exception, the four falling-edge sampling flops `FA0`, `FA2`, `FA3` and
   `FA7` of
   6.13.2, with no reset, and the reason (their value is first used at
   edge 1, after `FBi`'s reset), so that lint reviews do not "fix" them.
9. Re-read, not expected to change: PIN-1 and PIN-2 in `formal/` and the
   L1 pin tests, which must not assume bits 15 and 22 of `pin_in_vec` are
   0 (no literal assertion found by grep, W-141 SF-11).
10. The tools: the debugger, `loomsim`'s trace printer and the
    disassembler's examples never issue `CSRR ERX_DATA` (6.13.4).

#### 6.13.10 What the golden model must model, clock by clock

- All of 6.13.3 as state, updated at every edge exactly as 6.13.5 and
  6.13.6 say, part by part and sample by sample in the order 6.13.5 gives
  (each rule sees the rules before it); where two rules touch one register
  at an edge the text says which wins (the later rule, the CSR write after
  the line, `FLUSH` before a push, a sticky set against its clear).
- The sampler: `q0 .. q7` of cycle `k` from the pad values of edge `k - 1`
  (6.13.2), including the falling ones, and `q = 0`, `RXC = 0` in cycles 0
  and 1. The co-simulation harness gives the model the values it drove on
  `ui[0]`, `ui[1]`, `ui[2]`, `ui[3]` and `ui[7]` at each rising and each
  falling edge; it
  changes `ui_in` only at quarter-cycle points, at least 5 ns from either
  edge. For the gate-level runs with delays, the clock reaches the flops
  up to about 1.5 ns after the pin and the falling branch at a different
  time (6.13.2), so the drive points must clear both.
- The read values of `ERX_CTRL`, `ERX_STAT`, `ERX_DATA`, `pin_in(15)` and
  `pin_in(22)` in every X cycle, since `CSRR`, `JP`, `WAITP`, `IN` and
  `SHI` that read them land in the retire record (section 8), and the pop
  of every `CSRR ERX_DATA` at its commit edge.
- Not required: the encoding of `RPH`, the FIFO's pointer, `RVOTE`,
  `RFRQ`, `RDO`, `RCRC`, which no read exposes. The model must not read RTL state.
- At gate level `RQ` and `FAi` are not reset: `ERX_DATA` is masked by
  `RQN > 0`, but a mux tree can still pass X from an unwritten entry
  (BUGS 4 was this kind). The first gate-level run watches for it.
- The generator: one thread owns the ERX CSRs; a line model sends frames
  in both modes with random phase, rate offset up to 200 ppm, jitter up to
  the 6.13.7 limits in each shape, preambles cut to the minimum (40 bits),
  link pulses (NLP, FLP bursts) and noise between frames, frames cut
  mid-word and mid-octet, and RXC as a level comparator (low around each
  crossing) with real carrier drops. It sends runs of frames from one
  sender, at least 40 frames each (so `RFRQ` settles; ten leave it
  moving), and changes sender between runs (each sender within +-200
  ppm, so steps of up to 400 ppm), with `FOFF` both ways; it also
  changes the jitter shape within a run of one sender (`RFRQ` follows
  the pattern as well as the rate, 6.13.5), and changes sender to one
  whose pulse-width distortion is mirrored (W-166 MF-1), followed by
  mixed payloads and by broadcast frames only. In each jitter shape it sends, besides random payloads,
  payloads with fixed runs: destination `FF` x 6 then random; 14 random
  octets then 46 zero octets; 60 x `FF`; 60 x `00` (W-160 MF-1; W-161
  `PAY=mix` cycles these four frame by frame); and `0x55` fill, which
  has no run of equal bits. Bins: every end cause; `ONE` and every
  `DRIB`; `LONG` (draft 0.12): frames of 1,518 octets (`LONG = 0`),
  1,518 octets and 1 to 7 dribble bits (`LONG = 0`), 1,519 octets
  (`LONG = 1`) and 2,000 or more (`RLEN` held at 1519, `LONG = 1`),
  each delivered whole; a long frame ended by the carrier and by an
  `ERX_CTRL` write after its 1,519th octet (`LONG = 1` with `CAUSE` 1,
  2); a short frame after a long one (`RLEN` cleared at the SFD, `LONG
  = 0`); the 1,519th octet completed by part (b) at the edge where the
  carrier is lost (cycle rule 1) and at the edge where an `ERX_CTRL`
  write commits, with and without `FLUSH` (`LONG = 1` in each: part (b)
  comes first); the same for the 1,518th (`LONG = 0`); an `ERX_CTRL`
  write in `Q_E1` and in `Q_E2` of a long frame (`RLEN` kept, `LONG =
  1`); a write in `Q_HUNT` and `Q_SFD` after a long frame (`RLEN` stays
  1519 until the next SFD, and no end word reads it); a refused data push and a refused end push; `FLUSH` at an edge
  with a push and with a pop; `ERX_CTRL` writes in every phase, including
  `Q_E1` and `Q_E2`, and one that changes `OCT`; `ERX_STAT` clears at the
  edge of a set; `CSRR ERX_DATA` on an empty FIFO; `RADJ` both ways and a
  `+1` at `p == SPB - 1` in `Q_HUNT`; every gear of `K`; a false start by
  each of its two causes (a missing transition and the carrier lost in
  `Q_SFD`); a hold-off broken by a crossing; a decision registered in the
  cycle the frame ends by the carrier; `RFRQ` at each saturation limit
  (about +-490 ppm at `OCT = 1`, so the generator needs a 500 ppm line,
  or `pat` jitter on a 300 ppm one; binned at `OCT = 1` only); a detector run in `Q_SFD` and in `Q_DATA` with `RFRQ < 0` and
  with `RFRQ > 0`, and one with `RFRQ` odd multiple of 128 and 256 (the
  rounding of `f`); the lock's halving (draft 0.12, `OCT = 1`) with
  `RFRQ` positive and negative, odd and even, at +-1 (+1 stays 1, -1
  becomes 0), at 0 and at +-8191 (4096, -4095), a lock with `OCT = 0`
  (`RFRQ` unchanged), and an `ERX_CTRL` write committing at the edge
  of a lock with `OCT = 1`: one that keeps `OCT` and has `w[4] == 0`
  (`RFRQ` is halved, `RDO` loaded, `RPH` is `Q_HUNT` or `Q_OFF`), one
  that changes `OCT` and one with `w[4] == 1` (`RFRQ` is 0); an `ERX_CTRL` write that changes `OCT` while `RFRQ !=
  0`, one with `FOFF = 1` while `RFRQ != 0`, and one of either kind at the
  edge of a `Q_DATA` detector run. The midrange lock (`OCT = 1`): a chain
  reaching `NREC`, `NWALK` and `NLOCK`; `RWLK` set to each sign and to 0,
  and to its extremes +-15; `t = RMN + RMX` odd and negative (the
  rounding away from zero); a walk not finished at the lock (steps left
  for `Q_SFD`); a walk step at a cell end with `RADJ != 0` (it waits); a
  chain broken while `RWLK != 0` (by a cell with no mid crossing, a chain
  start, `CR == 0`); two positive walk steps in one cell; a `Q_HUNT`
  cycle with two crossings in the window, the second a chain start
  (rule 2); and a cycle whose eight samples hold a cell end and a mid
  crossing. The block detectors (`OCT = 1`): a block end in `Q_SFD` with
  `|t| <= 6` and with `|t| > 6`; a block end in `Q_DATA` with `FOFF = 0`
  and `FOFF = 1`, and one that saturates `RFRQ`; a `Q_DATA` block end
  with both directions (`RDO` moves) and with one direction, each way
  (rising: `t - dc`, falling: `t + dc`), with `RDO` of either sign, at
  0, at +-224 and at the rounding steps of `dc` (`RDO = 7, 8, -8, -9`);
  a `Q_DATA` update at its rounding steps (`8 (tU - tD) - RDO` = 7, 8,
  -8, -9); `RDO` at +-224 by the offset load's saturation (`|dm| >=
  14`; by state injection: it needs 14 samples between the two
  directions' limits, about 22 ns of `dcd`); a `Q_DATA` update with
  `8 (tU - tD) = +-224` that leaves `RDO` at +-224, and one that stops
  at +217 and at -216 (the update's own extremes, W-171 SF-2); an
  offset load with `dl` and `dh` of opposite signs (`RDO <= 0`); with
  one of them 0; with `dl == dh`; with `|dl| < |dh|` and with `|dl| >
  |dh|`, of each sign; with `|dm| > 14` (the saturation acting); a lock
  whose record has one direction's 12 runs at one value and the other's
  spread over 8 or more samples, followed by a `Q_DATA` block of one
  direction (W-171 MF-1's event on a line with no pulse-width
  distortion: `RDO` loads within one sample of 0, draft 0.10 loaded
  about +-70); a lock whose `dl` and `dh` have one sign and differ by 4
  or more samples (the load takes the smaller), and one whose `dl` and
  `dh` have opposite signs with the larger at 4 or more in size (the
  load is 0), each followed by a `Q_DATA` block of one direction
  (W-176 MF-1, SF-5); an
  offset load that changes the sign of `RDO`; the record's pair at -15
  and at +15; the first frame after `rst_n` with a broadcast destination
  under `dcd` (its first `Q_DATA` block ends one-direction with the
  loaded `RDO`; W-166 SF-5); a frame lost in its first three `Q_DATA`
  blocks with `RDO` of the wrong sign (W-166 MF-1, which the offset
  load should make unreachable on a Manchester preamble); `RUP = RDN =
  0` with `RBK == 0` (the state after reset; W-166 N-3); a run whose direction is the block's
  first of that direction at `RBK != 0`; a `Q_DATA` block whose 16 runs
  have one direction; a hit in `Q_SFD` and in `Q_DATA`, at each edge,
  with `RVOTE` of either sign before it, including a one-direction
  block whose correction flips the sign of `t` (no hit, or a hit at
  the other edge); a block that reached both edges; a block in `Q_SFD`
  that reached `+7` with `t > 6` and one that reached `-7` with `t < -6`
  (each a hit since draft 0.12: `RADJ <= sgn t`, `RVOTE <= 0`; draft
  0.11 gave no vote and no hit), and one with `|t| > 6` that did not
  reach the edge it leans toward (for example `RMN = 3`, `RMX = 4`: `d = 0`,
  no hit); an `ERX_CTRL` write
  that changes `OCT` while `RDO != 0`; a frame that ends
  inside a block (`RBK != 0` at the next lock); the SFD found with `RBK
  != 0` in `Q_SFD`; an `ERX_CTRL` write at the edge of a `Q_DATA` block
  end; an `ERX_CTRL` write with `OCT` unchanged at the edge of a lock
  (W-171 SF-4.3: `RDO` is loaded). The closed form's corners (W-152 SF-11), at `OCT = 1` unless
  said: a crossing after a run A that did not lock (a chain start) in
  the same cycle, before and after A's terminal visit; a lock at run A
  with a later crossing in the same cycle; a lock at run A with the lock
  cell's `PB` sample later in the same cycle; run A at the cell-end
  sample `ce`; run A at `r == NWALK - 1` with the cell end in the same
  cycle, `m > 0` and `m < 0`; a positive walk whose visits cross a clock
  boundary; a `Q_HUNT` cycle with a cell end, `RMC == 0` and no crossing
  (both modes); with `CR == 0`: a crossing at a repeated visit, a
  crossing at sample `ce`, and a crossing in the window (no run); a
  chain start after run A in the same cycle. Random frames reach these
  rarely (W-152 MF-1), so the harness may force the block's state
  between frames to states meeting ERX-10 (W-151's random-state
  injection; its generator draws `RDO` in -224 .. +224 and, in
  `Q_HUNT`, the pairs in -15 .. +15, as W-167 `cmp15.py`). Sender changes (W-152 MF-4): frames from a sender 400 ppm
  from the last with `FOFF = 0` (the case that lost frames in W-152
  `hub.log` with draft 0.6's term and in W-154's sweeps of draft 0.7),
  so that the co-simulation sees `RFRQ` unlearning. All-ones and
  all-zeros payloads on the `two` shape with seeds that differ by corner
  (W-171 MF-1.3), and the preamble/data mismatch shape of W-171
  `x171b.py` (W-171 SF-6). The `two` shape with pulse-width distortion
  added (rising `+D`, falling `-D`, `J + D` up to the 6.13.7 limit, with
  `D` below, at and above `J / 2`), all-ones and all-zeros payloads,
  seeds by corner (W-173 `x173.py`'s `DTW`; W-176 SF-5). W-183's three
  frames as directed tests (draft 0.12 keeps the two `uni` first frames
  after a change of sender and loses the `two` frame of the second
  limit, 6.13.7): a preamble with a run of crossings of one sign under
  two-level jitter, and a first frame after a change of sender whose
  `Q_SFD` block reaches the edge with `|t| > 6`. Not binned: two
  readers (6.13.6).

#### 6.13.11 Properties for `formal/` (proposed IDs)

Over reachable states, from reset.

- ERX-1 (no outputs): `uo_out`, `uio_out`, `uio_oe`, `PIN_OUT`, `PIN_OE`
  and every thread's state are the same with and without the block, except
  through the three CSRs and `pin_in(15)`, `pin_in(22)` (an extension of
  SCHED-2 and ETX-5).
- ERX-2 (FIFO): `RQN <= 4`; at most 3 data entries; `RRDY` and `REND` are
  never both 1; every push is applied or sets `OVFL` / `ELOST` at its edge;
  the head moves only at the commit edge of a `CSRR ERX_DATA` slot whose X
  cycle saw `RQN > 0`, or at a `FLUSH`.
- ERX-3 (no start from a short burst): `RPH` becomes `Q_SFD` only at a
  sample that ends a run of 41 consecutive cells each with exactly one
  crossing, at a position 1 to `SPB - 1`, with `CR == 1` at each of those
  crossings, after a hold-off of 16 cycles with no crossing; so any input
  with a cell of no crossing among the last 41 cannot lock (bounded, depth
  about 190 cycles).
- ERX-4 (termination): in `Q_DATA` with the line held constant, `RPH`
  leaves `Q_DATA` within two cells and one cycle (the registered
  decision; a cell is at most `SPB + 16` samples while a walk is owed, so
  "two cells" is at most 80 samples at `OCT = 1`; in `Q_DATA` no walk is
  owed in practice, since `RWLK` is 0 before the SFD's last bit, W-152
  N-2, but the bound does not need that), and `Q_E1` is followed by `Q_E2` and then `Q_HUNT` or `Q_OFF`
  on the next two edges.
- ERX-5 (one bit a cycle): at most one decision is recorded in any cycle,
  and at most one push happens at any edge.
- ERX-6 (the end word follows the data): between two end words, data
  words are pushed in line order and the end word is the last push of its
  frame.
- ERX-7 (the frequency term): `RFRQ` changes only at an edge whose
  step 1 ran the phase detector in `Q_DATA` with `FOFF == 0` (with `OCT
  = 0` by that run's `err`, at most 1; with `OCT = 1` only at a block
  end, by `64 t` (`t` after the `RDO` correction of a one-direction
  block), `|64 t| <= 896` at a block end of both directions and `<=
  1,792` at a one-direction one; saturating at `+-8191`), or at an
  edge whose step 1 locked with `OCT = 1`, to `RFRQ - (RFRQ >>> 1)`
  (the halving, draft 0.12), unless an `ERX_CTRL` write at the same
  edge clears it, or by `rst_n`, or by an `ERX_CTRL` write that changes
  `OCT` or writes `FOFF = 1` (to 0); it changes at most once an edge
  (a lock and a `Q_DATA` run never share an edge), and not at a lock
  with `OCT = 0`; while `FOFF == 1`, `RFRQ == 0`.
- ERX-8 (one detector run, W-146 SF-6; one hunt run, W-156): in every
  phase at most one detector run happens in a cycle. In `Q_SFD` and
  `Q_DATA` no cell end in that cycle reads `RADJ` after it; in `Q_HUNT`
  `|vs| <= 303`, and no run happens in a cycle with `CR == 0`; at most
  one cell end a cycle apart from repeated visits of `SPB - 1`. These
  are the facts 6.13.5a's closed form rests on.
- ERX-9 (the midrange lock): with `OCT = 0`, `RWLK == 0` in the phases
  of ERX-10. With `OCT = 1`: in `Q_HUNT`, `RWLK != 0` only with `RNG >=
  NWALK`; across an edge `RWLK` either moves toward 0 by at most `N`, or
  becomes 0, or is written by the run with `r == NWALK - 1`; an edge
  that starts and ends in `Q_HUNT` with `RNG >= NREC` and has no chain
  start, at which no `ERX_CTRL` write commits and step 1 does not lock, leaves `RVOTE` and `RFRQ` unchanged; in `Q_HUNT` with `RNG >
  NREC`, `RADJ == 0`.
- ERX-10 (the invariants): in every reachable state with `RPH` in
  `Q_SFD`, `Q_DATA`, or `Q_HUNT` with `RHLD == 0`: `RPOS <= SPB - 1`;
  `RADJ != 0` only with `RMC == 1`; `|RVOTE| < KS` in `Q_SFD`, `< KD` in
  `Q_DATA`, and in `Q_HUNT` `< 64` with `OCT = 1` and `< 256` with `OCT =
  0`; `|RWLK| <= 15`; `RWLK == 0` with `OCT = 0`; `RNG <= 40` in
  `Q_HUNT`; `RBK <= 15`, and `RBK <= 7` in `Q_SFD` with `OCT = 1`; in
  `Q_SFD` and `Q_DATA` with `OCT = 1` and `RBK != 0`, `-7 <= RMN <= RMX
  <= 7`; in `Q_DATA` with `OCT = 1` and `RBK != 0`, `RUP | RDN`, `-7 <=
  RU0 <= RU1 <= 7` while `RUP` and `-7 <= RD0 <= RD1 <= 7` while `RDN`;
  in `Q_HUNT` with `OCT = 1` and `RNG > NREC`: `RU0 <= RU1` while `RUP`
  and `RD0 <= RD1` while `RDN`; with `RNG == NREC + 1`, `RUP == RPV` and
  `RDN == !RPV`; with `RNG >= NREC + 2`, `RUP & RDN`; and
  in every state `RMN`, `RMX`, `RU0`, `RU1`, `RD0`, `RD1` in -15 .. +15,
  `RFRQ` in -8,191 .. +8,191 (the halving keeps it inside), `RLEN` in
  0 .. 1519, `RDO` in -224 .. +224 (inductive together
  with the `Q_DATA` pair clause above: the offset load is `16 dm` with
  `dm` saturated to -14 .. +14; at a two-direction `Q_DATA` block end
  both pairs are within -7 .. +7, so the target `8 (tU - tD)` is within
  +-224, and the rounded update moves `RDO` toward it by at most the
  distance; W-171 SF-3), `RADJ` in -1
  .. +1 (the encodings 6.13.3 does not use, such as `RMN = -16`, `RU0 =
  -16`, `RFRQ = -8,192`, `RLEN` above 1519, `RDO` outside -224 .. +224, `RADJ`'s fourth
  code and `RPH`'s two spare codes, are never written). (Stated for the phases in which cell rules run, it is a
  one-step fact: every way into them after an `ERX_CTRL` write goes
  through the clears of "Entering `Q_HUNT`". In `Q_E1`, `Q_E2` and
  `Q_OFF` after a write that changes `OCT`, `RPOS` and `RWLK` may hold
  values outside it, W-152 MF-5.)
- ERX-10A (no stale block at `OCT = 0`, W-191 finding F-8; stated
  2026-12-06, W-196, no change of behaviour): in every reachable state
  with `RPH` in `Q_SFD` or `Q_DATA` and `OCT = 0`, `RBK == 0`. With
  `OCT = 0` no run writes `RBK`; the lock and the SFD match clear it; and
  an `ERX_CTRL` write that changes `OCT` restarts the hunt in `Q_SFD`
  and ends the frame in `Q_DATA` (6.13.6). ERX-10 alone does not
  exclude a stale block there: in draft 0.11 the RTL's block end and hit
  read `RBK`, `RMN`, `RMX` whatever `OCT` was, and from the unreachable
  state `OCT = 0`, `Q_SFD`, `RBK = 7`, `RMX = 7` it voted `RADJ`
  differently from `step(v)` (draft 0.12 gates the hit by `OCT`; the
  block-end decode still reads `RBK`). ERX-12 is stated over states
  meeting this invariant too. Proved unbounded from reset: the assertion marked
  ERX-10A in `formal/props/loom_erx_props.v` (`erx012.sby:prove`), and
  assumed by ERX-12 in `formal/erx_cf.v`.
- ERX-12 (the closed form, W-151): for every state meeting the
  invariants of ERX-10 and ERX-10A, every `OCT`, every `FOFF`, every `CR` and every
  sample vector, `RPH`, `RPV`, `RPOS`, `RNG`, `RMC`, `RVA`, `RADJ`,
  `RVOTE`, `RFRQ`, `RWLK`, `REV`, `RBIT`, `RSFR`, `RBK`, `RUP`, `RDN`,
  `RU0`, `RU1`, `RD0`, `RD1`, `RDO` and `anyx` after part (c), and
  `RMN`, `RMX` whenever `RPH` is `Q_HUNT` and `RNG > NREC` after the
  cycle, and also whenever `RPH` is `Q_SFD` or `Q_DATA`, `OCT = 1` and
  `RBK != 0` after the cycle, computed by 6.13.5a equal those of
  `step(v)` applied to the samples in order. The encodings 6.13.3 does
  not use are excluded by the harness (ERX-10). A SymbiYosys equivalence
  of the RTL's cycle block against a reference block written as the
  literal `step(v)` chain (which need not meet timing; it is never
  built), or, until that runs, random-state co-simulation as W-153
  `cmp8.py`, W-156 `cmp11.py`, W-158 `cmp12.py`, W-162 `cmp13.py`, W-164
  `cmp14.py`, W-167 `cmp15.py`, W-169 `cmp16.py`, W-173 `cmp17.py`, W-175 `cmp18.py`, W-151 and W-157 did. ERX-12 is an equivalence under ERX-10's
  assumptions, so it means something for the RTL only with ERX-10
  proved. (ERX-11 is not used; the number is W-151's.)
- ERX-13 (the distortion offset, W-166 SF-3): `RDO` changes only (a) at
  an edge whose step 1 ran, with `OCT = 1`, a `Q_DATA` block end with
  `RUP & RDN` after the run, by `floor((8 (tU - tD) - RDO + 8) / 16)`
  (at most 28 in size); (b) at an edge whose step 1 locked with `OCT =
  1`, to `16 * max(-14, min(14, minmod(RU0 - RD0, RU1 - RD1)))` from the
  registered pairs (`minmod(a, b)` = 0 if either is 0 or they have
  opposite signs, else the one of smaller size), unless (c) applies at
  the same edge; (c) by `rst_n`, or by an
  `ERX_CTRL` write with `w[1] != OCT` (to 0). It does not change at an
  edge whose cycle had `RPH == Q_SFD` (W-171 SF-4.1), in `Q_HUNT`
  without a lock, at a one-direction block end, or by `FOFF` (`FOFF =
  1` neither holds nor clears it). At most once an edge. The positive
  list (a) to (c) is what formal proves; the negative list is
  commentary.
- ERX-14 (the offset load's bound, proposed, W-173): at every edge whose
  step 1 locked with `OCT = 1`, `RDO` after the edge is a multiple of
  16 and `|RDO| <= 16 * min(|RU0 - RD0|, |RU1 - RD1|)` from the
  registered pairs, and `RDO` is 0 or has the sign of both `RU0 - RD0`
  and `RU1 - RD1` (the load never exceeds either limit difference in
  size nor takes the other sign; the property the design rests on; a
  corollary of ERX-13 (b) by arithmetic alone, W-176 N-2). An `ERX_CTRL` write with
  `w[1] != OCT` at the same edge clears `RDO` to 0, which meets it.
- ERX-15 (the length report, proposed, draft 0.12): `RLEN <= 1519`;
  `RLEN` changes only to 0 at an edge whose part (b) found the SFD, to
  `RLEN + 1` at an edge whose part (b) completed an octet in `Q_DATA`
  with `RLEN < 1519` before it, or to 0 by `rst_n`; every end word
  pushed has bit 8 equal to `RLEN == 1519` in its `Q_E2` cycle and bits
  15:9 equal to 0. So `LONG` is 1 exactly when more than 1518 octets
  were completed after the frame's SFD (`RLEN` counts them from 0 at
  the SFD, and `Q_E1`, `Q_E2` are reached only from `Q_DATA`).
- ERX-16 (the halving, proposed, draft 0.12): at an edge whose step 1
  locked with `OCT = 1` and with no `ERX_CTRL` write committing, `RFRQ`
  after the edge is `RFRQ - (RFRQ >>> 1)` of the cycle before; so its
  size is at most `floor((|RFRQ| + 1) / 2)`, that is `ceil(|RFRQ| / 2)`
  (equal for every positive value and 0; a negative one gives
  `floor(|RFRQ| / 2)`), and it never takes the other sign. With a write
  committing at that edge that keeps `OCT` and has `w[4] == 0` the same
  holds; with any other write `RFRQ` is 0 (ERX-7).
- Re-proved: SCHED-1..4, TIMER-1B/C, TIMER-2, PIN-1, PIN-2, ETX-1..5 and
  ISO-1 with the new precondition (6.13.8).

The `formal/*.sby` files use the default single-clock mode, in which every
flop steps once a time step whatever its edge, so `FAi` behaves as one more
rising stage. The pads are free inputs, so the reachable behaviour is the
same and ERX-1 to ERX-9 and ERX-12 stay sound, but no proof covers the half-cycle
path: STA and the gate-level runs do (W-141 N-4).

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
co-simulation, chosen freely in stand-alone use), the pad input values at
every edge, and the values of `ui[0]`, `ui[2]`, `ui[3]` and `ui[7]` at every
falling clock edge (the receiver's sampler, 6.13.2). It must never read RTL
state to decide an outcome.
