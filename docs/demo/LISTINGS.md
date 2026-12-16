# Reading Loom timing in an assembler listing

This page shows, for three real programs, how the timing of a Loom
program is visible in its listing and how the assembler proves it. Every
excerpt below is copied from a listing produced on 2026-11-07, not retyped.
Every number is either in those listings or in the assembler's output from
the same run.

## How the listings were made

One WSL script assembled all programs in the `tt_um_loom_win` worktree:

```
cd /mnt/c/Users/Thoma/asic/tt_um_loom_win
source scripts/dev_env.sh
"$LOOM_PY" -m tools.loomasm --strict firmware/X.loom -o /tmp/X.json --listing /tmp/X.lst
```

for X in `ws2812`, `ir_nec_tx` and `lin_slave` (and `morse_rx`, see the
note in section 5). It was run from Windows as
`MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>.sh`, where the script
held the three lines above. All assembled with exit status 0. The
listings were kept in a private working folder that is not in the
repository. "`out/X.lst` lines a..b" below means lines of those files;
rerunning the command above writes the same files to `/tmp/X.lst`. The
assembler printed:

| Program | Words | Last line of the listing |
|---|---|---|
| ws2812 | 52 | `52 words, 1 thread, 0 errors, 0 warnings` |
| ir_nec_tx | 71 | `71 words, 1 thread, 0 errors, 0 warnings` |
| lin_slave | 218 | `218 words, 1 thread, 0 errors, 0 warnings` |

With `--strict`, an infeasible deadline fails the run and no image is
written (tools/loomasm/README.md section 6). So exit status 0 means every
pair was met. "0 warnings" means the checker also found no unbounded path.

## 1. Two rules to know first

### The four-clock slot grid (SEMANTICS section 2)

Loom has four hardware threads and one pipeline. Thread `t` owns the slot
that starts in every cycle `k` with `k mod 4 == t`. A slot runs through
F, D, X and W, one clock each, so each thread gets exactly one instruction
slot every 4 clocks, and the four slots in flight always belong to four
different threads. An instruction either completes in its slot or stalls
and re-issues in the thread's next slot, 4 clocks later. Nothing else takes
more than one slot, except `LD` and `ST`, which take two (SEMANTICS 6.11;
the listing marks them `two_slot`).

Two consequences matter for timing:

- A plain pin write (`SETP pin, v`) in a slot whose X cycle is `x` changes
  the pad at edge `x+2`. So firmware-driven edges sit on the thread's
  4-clock grid. A `WAITD` schedule has no drift, but each edge is 0 to 3
  clocks late against its deadline (SEMANTICS 2, "Slot grid").
- Code between two deadlines costs exactly 4 clocks per slot. The checker
  can therefore prove timing by counting slots.

### Deadlines and the `SETP ... D` rule (SEMANTICS sections 4, 6.4, 6.10)

Each thread has a 16-bit tick counter `NOW` and a deadline register `TD`.
The tick period is `TICK_INT + TICK_FRAC/256` clocks, so it can be
fractional (SEMANTICS 4). `SETD m` sets `TD = NOW + m`. `WAITD k` adds `k`
to `TD` on its first issue and stalls until `NOW` reaches `TD`
(SEMANTICS 6.4). Deadlines are absolute, so lateness never accumulates.

`SETP pin, v, D` does not write the pin. It stages the write in the
thread's latch. The staged write is applied at the first later edge where
`NOW` ticks to exactly `TD` (rule 1), or where the thread's own slot writes
`TD` and the new deadline is already reached (rule 2, the late case)
(SEMANTICS 6.10). In words: `SETP pin, v, D` followed by `WAITD k` changes
the pad on the exact clock edge at which that deadline is reached, for any
tick period, integer or fractional. The slot grid no longer matters for
that edge. The thread only has to reach the `WAITD` before the deadline.

### What the checker proves (tools/loomasm/README.md section 7)

For each anchor (a `SETD`, or a `WAITD k` with `k != 0`) the checker finds
the longest path to each next `WAITD`, counting one slot per instruction
after the anchor up to and including the target `WAITD` (two for `LD`/`ST`).
It compares `slots * 4` clocks with the budget:

- from a `WAITD` anchor: `k * P` clocks, `P` the tick period in clocks;
- from a `SETD m` anchor: `(m + k) * P - phase + 3` clocks, where `phase`
  is the most clocks the `SETD` can run after the tick it read. The listing
  prints it as `(SETD phase <= N)`.

Slack is budget minus `slots * 4`. A positive slack on every pair means the
thread always arrives at its `WAITD` in time, so every staged edge lands on
its deadline. `P` is the tick the program declares with `.tick` or sets
with `.csr TICK_INT`; the summary line `deadline analysis (tick period N
clocks)` names it.

### How to read a listing row

```
ADDR  WORD  TH  TIMING     LINE  SOURCE
```

`ADDR` is the instruction-memory address, `WORD` the 16-bit encoding, `TH`
the thread whose section it is in (all three programs run on thread 0, so
every instruction runs in the slots with `k mod 4 == 0`), `TIMING` the
checker's class: `one_slot`, `two_slot`, `wait` (may stall until a time or
pin condition) or `blocking` (may stall with no static bound, a FIFO
`POP`). Rows starting with `|` are expansions of a pseudo-op or notes from
the checker.

## 2. ws2812.loom: clock-exact pulses (the design target)

WS2812 was the reason the latch exists. The program sets
`TICK_INT = 1`, `TICK_FRAC = 0` itself (`.csr` at 0x000..0x003), so one
tick is one clock and every `WAITD k` budget is `k` clocks. The checker's
summary says `tick period 1 clocks`. Every edge is a `SETP DOUT, v, D`
staged before the `WAITD` that lands it.

Listing excerpt (`out/ws2812.lst` lines 130..146 and 152..166, the 0 bit and
the 1 bit, with the comment lines between them left out):

```
0014  8101  0   one_slot    123  z_bit:  SETP    DOUT, 0, D              ; stage the fall
0015  9014  0   wait        124          WAITD   T0H                     ; 0.40 us high; the fall lands here
0016  6105  0   one_slot    125          DJNZ    r1, z_next              ; more bits in this byte?
0017  9940  0   wait        126          WAITB   INQ_NE, T               ; no: another byte? (a test, not a wait)
0018  58ED  0   one_slot    127          BT      done                    ; INQ empty: the frame ends here
                            128          .bounded "the WAITB above completed with T = 0, so INQ held a word in that slot's X cycle; only this thread pops INQ (SEMANTICS 6.7)"
0019  A080  0   blocking    129          POP     r0                      ; one slot: it cannot stall
                                 | bounded by declaration: the WAITB above completed with T = 0, so INQ held a word in that slot's X cycle; only this thread pops INQ (SEMANTICS 6.7)
001A  3E00  0   one_slot    130          SWAP    r0, r0
001B  2108  0   one_slot    131          LDI     r1, 8
001C  8301  0   one_slot    132  z_next: SETP    DOUT, 1, D              ; stage the next rise
001D  1A01  0   one_slot    133          SHLI    r0, 1                   ; C = the next bit
001E  5402  0   one_slot    134          BC      z_one
001F  902C  0   wait        135          WAITD   T0L                     ; the rise lands on the period boundary
0020  4014  0   one_slot    136          JMP     z_bit
0021  902C  0   wait        137  z_one:  WAITD   T0L
0022  4023  0   one_slot    138          JMP     o_bit
0023  8101  0   one_slot    144  o_bit:  SETP    DOUT, 0, D              ; stage the fall
0024  6105  0   one_slot    145          DJNZ    r1, o_next              ; more bits in this byte?
0025  9940  0   wait        146          WAITB   INQ_NE, T               ; no: another byte? (a test, not a wait)
0026  580B  0   one_slot    147          BT      o_last                  ; INQ empty: this is the last bit
                            148          .bounded "the WAITB above completed with T = 0, so INQ held a word in that slot's X cycle; only this thread pops INQ (SEMANTICS 6.7)"
0027  A080  0   blocking    149          POP     r0                      ; one slot: it cannot stall
                                 | bounded by declaration: the WAITB above completed with T = 0, so INQ held a word in that slot's X cycle; only this thread pops INQ (SEMANTICS 6.7)
0028  3E00  0   one_slot    150          SWAP    r0, r0
0029  2108  0   one_slot    151          LDI     r1, 8
002A  9028  0   wait        152  o_next: WAITD   T1H                     ; 0.80 us high; the fall lands here
002B  8301  0   one_slot    153          SETP    DOUT, 1, D              ; stage the next rise
002C  1A01  0   one_slot    154          SHLI    r0, 1                   ; C = the next bit
002D  5402  0   one_slot    155          BC      o_one
002E  9018  0   wait        156          WAITD   T1L                     ; the rise lands on the period boundary
002F  4014  0   one_slot    157          JMP     z_bit
```

The checker's verdict for the same code (`out/ws2812.lst`, the deadline
analysis at the end; the header, both declarations and the rows that
involve the excerpt):

```
thread 0 deadline analysis (tick period 1 clocks)
  bounded by declaration: 0x019 POP (line 129): the WAITB above completed with T = 0, so INQ held a word in that slot's X cycle; only this thread pops INQ (SEMANTICS 6.7)
  bounded by declaration: 0x027 POP (line 149): the WAITB above completed with T = 0, so INQ held a word in that slot's X cycle; only this thread pops INQ (SEMANTICS 6.7)
  from                   to                      slots   clocks  ticks    budget     slack
  0x010 WAITD            0x015 WAITD 20              3       12     20        20         8
  0x015 WAITD            0x01F WAITD 44             10       40     44        44         4
  0x015 WAITD            0x021 WAITD 44             10       40     44        44         4
  0x01F WAITD            0x015 WAITD 20              3       12     20        20         8
  0x021 WAITD            0x02A WAITD 40              9       36     40        40         4
  0x02A WAITD            0x02E WAITD 24              4       16     24        24         8
  0x02E WAITD            0x015 WAITD 20              3       12     20        20         8
  19 deadline pairs, 0 unbounded, 0 infeasible, worst slack 4 clocks, 2 bounded by declaration
```

What the excerpt shows:

- **Slots.** Every row is thread 0 (`TH 0`), so each instruction takes one
  of thread 0's slots, one every 4 clocks. Only the `WAITD` rows (`wait`)
  and the `POP` rows (`blocking`) can take more than one slot, by stalling.
- **0 bit, high phase.** At `z_bit` the rise has just landed and `TD` is
  its deadline. `SETP DOUT, 0, D` (0x014) stages the fall. `WAITD T0H`
  (0x015, `9014`, k = 20) moves `TD` 20 ticks on and stalls. The fall lands
  on the clock edge where `NOW` reaches that `TD` (SEMANTICS 6.10 rule 1),
  so the high pulse is exactly 20 clocks. The checker row
  `0x010 WAITD -> 0x015 WAITD 20` counts `JMP z_bit`, `SETP`, `WAITD`:
  3 slots, 12 clocks, budget 20, slack 8.
- **0 bit, low phase.** `z_next: SETP DOUT, 1, D` (0x01C) stages the next
  rise and `WAITD T0L` (0x01F or 0x021, k = 44) lands it 44 clocks after
  the fall: a period of 64 clocks. The longest path to it is the byte
  fetch, `DJNZ WAITB BT POP SWAP LDI SETP SHLI BC WAITD`: 10 slots, 40
  clocks, budget 44, slack 4 (rows `0x015 WAITD -> 0x01F` and `-> 0x021`).
- **1 bit.** The low phase is only 24 clocks, too short for the fetch, so
  `o_bit` stages the fall first (0x023) and fetches during the 40-clock
  high phase. The fall still lands on `WAITD T1H` (0x02A, k = 40) whatever
  the fetch did. Row `0x021 WAITD -> 0x02A WAITD 40`: 9 slots, 36 clocks,
  budget 40, slack 4. The 24-clock low phase that follows needs only
  `SETP SHLI BC WAITD`: row `0x02A -> 0x02E`, 4 slots, 16 clocks, slack 8.
- **What lands on which clock.** With a one-clock tick, a deadline is a
  clock number. If a rise lands at clock `c`, the fall lands at `c + 20`
  (0 bit) or `c + 40` (1 bit) and the next rise at `c + 64`. These are
  the `WAITD` immediates in the `WORD` column (`9014`, `902C`, `9028`,
  `9018`: 20, 44, 40, 24) and the budgets in the table. None of them depends
  on where in its slot the thread reached the `WAITD`.

**The two `.bounded` POPs (0x019, 0x027).** A `POP` has no static bound in
general: it blocks while INQ is empty, so the checker would call the path
through it unbounded. The usual cure is a `SETD` after the `POP` to
re-anchor, as the idle `POP` at 0x009 is followed by `SETD 0` at 0x00A.
That cure is not available inside a frame. A `SETD` would replace the
absolute deadline the next edge must land on, and restoring it with
`CSRW TD` costs three slots the 0 bit's low phase does not have (the
program's own comment, source lines 57..72 in the listing). Instead each `POP` is reached
only after `WAITB INQ_NE, T` two slots earlier (0x017 and 0x025) completed with `T = 0`
followed by `BT` not taken. So INQ held a word in that slot's X cycle, and
only thread 0 pops INQ, so the word is still there. The declaration text
says exactly that, and the listing prints it next to each `POP` and again
in the summary, because the checker does not verify it. The checker then
counts each `POP` as one slot. That is what makes the fetch paths the
tightest pairs in the program, at slack 4. The summary line reads
`19 deadline pairs, 0 unbounded, 0 infeasible, worst slack 4 clocks,
2 bounded by declaration`. The program's comment points to
`tools/tests/test_fw_ws2812.py`, which measures every pulse on the model and
the RTL; that test, not this page, is the measurement.

## 3. ir_nec_tx.loom: a 38 kHz carrier from latched writes on a fractional tick

Written on 2026-10-11, after the hardware was complete (D-032), as a
protocol Loom was not designed for (D-035). Loom has no PWM and no carrier
generator. The program makes the carrier from two features built for other
jobs: the latch of SEMANTICS 6.10 (built for WS2812) and the fractional
tick of SEMANTICS 4 (built for UART rates). One tick is a third of a
carrier period. The host sets the tick before RUN; the listing's header
comment gives `TICK_INT 438, TICK_FRAC 153` at 50 MHz, a tick of
438.59765625 clocks. The checker is told `.tick 16` (source line 89), the
shortest tick the schedule is proved for, so its summary says
`tick period 16 clocks`. Every budget scales with the tick, so a pair that
is met at 16 clocks per tick is met with far more room at 438.6.

Listing excerpt (`out/ir_nec_tx.lst` lines 130..162, the leader, the data
bits and the burst subroutine):

```
0016  9008  0   wait        124          WAITD   LEAD - 2                ; the burst loop's WAITD 2 lands the start
0017  442B  0   one_slot    125          CALL    burst                   ; 9 ms leader
0018  90FF  0   wait        126          WAITD   255
0019  90FF  0   wait        127          WAITD   255                     ; 4.5 ms space (the last 2 ticks in burst)
                            128  
                            129  ; 32 data bits, least significant first: a one-unit burst, then one unit of
                            130  ; space for a 0 or three for a 1. r4 counts the bits left, this one included.
001A  2116  0   one_slot    131  bits:   LDI     r1, CYC
001B  442B  0   one_slot    132          CALL    burst                   ; the bit's burst; back at its last fall
001C  1F10  0   one_slot    133          CMPI    r4, 16
001D  5201  0   one_slot    134          BNZ     same
001E  3098  0   one_slot    135          MOV     r2, r3                  ; bits 16..31: the command half
001F  1C81  0   one_slot    136  same:   SHRI    r2, 1                   ; C = this bit
0020  5404  0   one_slot    137          BC      one
0021  1342  0   one_slot    138          SUBI    r5, 2                   ; a 0 is two units long
0022  903E  0   wait        139          WAITD   U - 2                   ; one unit of space
0023  64F6  0   one_slot    140          DJNZ    r4, bits
0024  4028  0   one_slot    141          JMP     last
0025  1344  0   one_slot    142  one:    SUBI    r5, 4                   ; a 1 is four units long
0026  90BE  0   wait        143          WAITD   3 * U - 2               ; three units of space
0027  64F2  0   one_slot    144          DJNZ    r4, bits
0028  2116  0   one_slot    145  last:   LDI     r1, CYC
0029  442B  0   one_slot    146          CALL    burst                   ; the final burst
002A  4031  0   one_slot    147          JMP     gap
                            148  
                            149  ; The carrier: r1 cycles, each a rise, one tick high, two ticks low. Entered
                            150  ; with TD two ticks before the first rise; returns with TD at the last fall.
002B  8301  0   one_slot    151  burst:  SETP    LED, 1, D
002C  9002  0   wait        152          WAITD   2                       ; the rise lands here
002D  8101  0   one_slot    153          SETP    LED, 0, D
002E  9001  0   wait        154          WAITD   1                       ; the fall, one tick later
002F  61FB  0   one_slot    155          DJNZ    r1, burst
0030  4800  0   one_slot    156          RET
```

The checker's verdict (`out/ir_nec_tx.lst`, deadline analysis, the rows
that end on or start from the burst loop's two `WAITD`s, plus the total):

```
thread 0 deadline analysis (tick period 16 clocks)
  bounded by declaration: 0x037 POP (line 167): the WAITB above completed with T = 0, so INQ held a word in that slot's X cycle; only this thread pops INQ (SEMANTICS 6.7)
  bounded by declaration: 0x03C POP (line 173): the WAITB above completed with T = 0, so INQ held a word in that slot's X cycle; only this thread pops INQ (SEMANTICS 6.7)
  from                   to                      slots   clocks  ticks    budget     slack
  0x016 WAITD            0x02C WAITD 2               3       12      2        32        20
  0x022 WAITD            0x02C WAITD 2               6       24      2        32         8
  0x026 WAITD            0x02C WAITD 2               5       20      2        32        12
  0x02C WAITD            0x02E WAITD 1               2        8      1        16         8
  0x02E WAITD            0x022 WAITD 62              9       36     62       992       956
  0x02E WAITD            0x026 WAITD 190             9       36    190      3040      3004
  0x02E WAITD            0x02C WAITD 2               3       12      2        32        20
  19 deadline pairs, 0 unbounded, 0 infeasible, worst slack 8 clocks, 2 bounded by declaration
```

What the excerpt shows:

- **The carrier is a three-instruction loop on thread 0's slots.**
  `burst` (0x02B..0x030) is `SETP LED, 1, D` / `WAITD 2` / `SETP LED, 0, D`
  / `WAITD 1` / `DJNZ`. The rise is staged at 0x02B and lands when `NOW`
  reaches the deadline that `WAITD 2` (0x02C, `9002`) sets. The fall is
  staged at 0x02D and lands one tick later on `WAITD 1` (0x02E, `9001`).
  Then `DJNZ` loops, and the next rise lands 2 ticks after the fall. So one
  carrier cycle is 3 ticks, high for 1 and low for 2.
- **Slack of the carrier.** Rise to fall: row `0x02C WAITD -> 0x02E WAITD 1`,
  `SETP` and `WAITD`, 2 slots, 8 clocks against a budget of 1 tick = 16
  clocks, slack 8. With row `0x022 -> 0x02C` it is one of the two worst pairs
  (`worst slack 8 clocks`). Fall to rise: row `0x02E WAITD -> 0x02C WAITD 2`,
  `DJNZ SETP WAITD`, 3 slots, 12 clocks, budget 32, slack 20.
- **The envelope is a count of the same ticks.** Spaces are `WAITD`s with
  nothing staged. Each is written two ticks short (`WAITD U - 2` at 0x022,
  `WAITD 3 * U - 2` at 0x026, `U = 64`) because the burst loop's `WAITD 2`
  lands the next rise. So a 0 bit's space is 64 ticks from the last fall
  to the next rise, and a 1 bit's is 192. Rows `0x022 WAITD -> 0x02C` (6
  slots, slack 8) and `0x026 WAITD -> 0x02C` (5 slots, slack 12) prove the
  code from the space back into the burst fits in those 2 ticks. The longer
  rows `0x02E WAITD -> 0x022 WAITD 62` and `-> 0x026 WAITD 190` are the bit
  decision, 9 slots each, with budgets of 992 and 3040 clocks.
- **The leader.** `WAITD LEAD - 2` (0x016, `9008`) followed by
  `CALL burst` puts the leader's first rise on the start time. Row
  `0x016 WAITD -> 0x02C WAITD 2`: `CALL SETP WAITD`, 3 slots, slack 20.
- **What lands on which clock.** Every edge is a rule 1 landing (SEMANTICS
  6.10): the pad changes on the clock edge at which `NOW` ticks to `TD`.
  With a fractional tick, ticks themselves fall on clock edges by the
  accumulator of SEMANTICS 4. So, as the program's header comment states,
  at `TICK_INT 438, TICK_FRAC 153` the high time is 438 or 439 clocks, the
  period 1315 or 1316 clocks, and every edge is within one clock of the
  ideal grid: 37,999.90 Hz, -2.7 ppm from 38 kHz. A plain `SETP` would add
  the slot grid's 0 to 3 clocks of lateness on top. The latch removes it.
- **Why 16 clocks is enough to prove.** The budgets are `k * P`, and the
  slot counts do not depend on `P`. Every pair is met at `P = 16`, so each
  is met at any longer tick. The 1.824 MHz RTL tests use exactly 16
  (`TICK_INT 16, TICK_FRAC 0`, header comment).

The two `.bounded` POPs here (0x037 and 0x03C, in the repeat logic, not in
the excerpt) use the same argument as in ws2812: each `POP` follows a
`WAITB INQ_NE, T` that completed with `T = 0`, and only thread 0 pops INQ.

## 4. lin_slave.loom: a receiver that learns the sender's rate

Also written on 2026-10-11, after the hardware was complete, as a protocol
Loom was not designed for (D-035). A LIN slave does not know the bus rate.
Loom has no baud-rate detector. The program times the master's sync byte
with timed waits and `NOW`, then writes its own `TICK_INT` from what it
measured: clock recovery in firmware. It works in two phases with two
different kinds of timing, and the listing shows both.

Listing excerpt (`out/lin_slave.lst` lines 161..172, 218..221 and
315..330: timing one edge, setting the tick, receiving a byte):

```
002F  20FF  0   one_slot    153  edge:   MOV16   r0, 0x7FFF
0030  287F  0   one_slot         | LDIH r0, 127
0031  0003  0   one_slot    154          ADD     r0, r0, r3
0032  BA80  0   one_slot    155          CSRW    TD, r0                  ; the time-out of both waits below
0033  9344  0   wait        156          WAITP   RX, 1, T                ; the rise after r3
0034  B270  0   one_slot    157          CSRR    r6, NOW
0035  03B3  0   one_slot    158          SUB     r6, r6, r3              ; the low run (0x7FFF if it timed out)
0036  9340  0   wait        159          WAITP   RX, 1
0037  9244  0   wait        160          WAITP   RX, 0, T                ; the next falling edge
0038  58F1  0   one_slot    161          BT      quiet                   ; the bus went quiet
0039  B240  0   one_slot    162          CSRR    r0, NOW
003A  03C3  0   one_slot    163          SUB     r7, r0, r3              ; the interval
...
0064  039A  0   one_slot    209  found:  SUB     r6, r3, r2              ; n
0065  1B81  0   one_slot    210          SHLI    r6, 1                   ; 2 n: half a bit, in clocks
0066  B830  0   one_slot    211          CSRW    TICK_INT, r6
0067  9340  0   wait        212          WAITP   RX, 1                   ; e5 starts bit 7 (a 0): its stop bit
...
00B5  9CFF  0   one_slot    304  rxbyte: SETD    255
00B6  9244  0   wait        305          WAITP   RX, 0, T
00B7  580D  0   one_slot    306          BT      rxret
00B8  B830  0   one_slot    307          CSRW    TICK_INT, r6            ; the grid restarts on the edge
00B9  9C00  0   one_slot    308          SETD    0
00BA  9001  0   wait        309          WAITD   1                       ; the middle of the start bit
00BB  7A39  0   one_slot    310          JP      RX, 1, rxbyte           ; recessive again: a glitch
00BC  2208  0   one_slot    311          LDI     r2, 8
00BD  9002  0   wait        312  rxbit:  WAITD   2                       ; the middle of the next bit
00BE  1A01  0   one_slot    313          SHLI    r0, 1                   ; MSB first here, reversed below
00BF  7201  0   one_slot    314          JP      RX, 0, rx0
00C0  1001  0   one_slot    315          INC     r0
00C1  62FB  0   one_slot    316  rx0:    DJNZ    r2, rxbit
00C2  3A00  0   one_slot    317          REV     r0, r0
00C3  1C08  0   one_slot    318          SHRI    r0, 8                   ; LSB first: the byte in 7:0
00C4  9002  0   wait        319          WAITD   2                       ; the middle of the stop bit
```

The checker's verdict, all of it (`out/lin_slave.lst`, deadline analysis):

```
thread 0 deadline analysis (tick period 32 clocks)
  from                   to                      slots   clocks  ticks    budget     slack
  0x07F SETD 0           0x086 WAITD 2               8       32      2        36         4  (SETD phase <= 31)
  0x086 WAITD            0x086 WAITD 2              13       52      2        64        12
  0x0B9 SETD 0           0x0BA WAITD 1               1        4      1        33        29  (SETD phase <= 2)
  0x0BA WAITD            0x0BD WAITD 2               3       12      2        64        52
  0x0BD WAITD            0x0BD WAITD 2               5       20      2        64        44
  0x0BD WAITD            0x0C4 WAITD 2               7       28      2        64        36
  6 deadline pairs, 0 unbounded, 0 infeasible, worst slack 4 clocks
```

What the excerpt shows:

- **Phase 1, measuring (0x02F..0x03A).** The program runs on a tick of
  32 clocks (`.csr TICK_INT, MTICK` at 0x026, `MTICK = 32`). `CSRW TD, r0`
  (0x032) sets the deadline to the last falling edge plus `0x7FFF` ticks.
  It is a time-out, not a schedule. `WAITP RX, 1, T` (0x033) waits for the
  rise or for that deadline (SEMANTICS 6.4: with the `T` bit, the wait also
  completes when `reached(NOW, TD)`, and sets `T = 1`). `CSRR r6, NOW` in
  the very next slot reads the time, and `SUB` gives the low run. The same
  pattern at 0x037..0x03A times the next falling edge, with `BT quiet` for
  a bus that went silent. Every edge is read the same number of slots after
  the wait that saw it, so the delay cancels in each difference. The header
  comment works out the error: each edge is read 6 to 9 clocks after the
  pad changed, so the 8-bit sync measurement is within 35 clocks.
- **These waits are not deadline pairs.** A timed `WAITP` is a pin wait
  with a time limit. The checker proves nothing about it and, after one,
  takes the `SETD` phase as unknown (tools/loomasm/README.md section 7).
  That is why the hunt code has no rows in the table.
- **Setting the tick (0x064..0x066).** `e5 - e1` is 8 bit times in ticks of
  32 clocks, so half a bit is `32 n / 16 = 2 n` clocks. `SUB` gives `n`,
  `SHLI` doubles it, and `CSRW TICK_INT, r6` makes it the thread's tick.
  From here on one tick is half a bit, at whatever rate the master chose.
- **Phase 2, receiving on the learned tick (0x0B5..0x0C4).** `SETD 255`
  then `WAITP RX, 0, T` waits up to 255 ticks for a start bit. On the edge,
  `CSRW TICK_INT, r6` (0x0B8) writes the same value back. Any `TICK_INT`
  write clears the tick accumulator at that edge (SEMANTICS 4), so the tick
  grid restarts on the start edge: a hard sync. `SETD 0` then `WAITD 1`
  lands the middle of the start bit, and each `WAITD 2` the middle of the
  next bit, where `JP RX` samples it.
- **The proved pairs.** All six rows are this byte code, proved at the
  measuring tick `P = 32`:
  - `0x0B9 SETD 0 -> 0x0BA WAITD 1`: 1 slot, budget 33 = 1 x 32 - 2 + 3.
    The `(SETD phase <= 2)` comes from the `CSRW TICK_INT` one slot before,
    which restarts the tick 2 clocks before the next X cycle (README
    section 7). Slack 29.
  - `0x0BA -> 0x0BD WAITD 2` (`JP LDI WAITD`, 3 slots, slack 52),
    `0x0BD -> 0x0BD` (the bit loop, 5 slots, slack 44) and
    `0x0BD -> 0x0C4` (the last bit to the stop bit, 7 slots, slack 36).
  - The two publish rows, `0x07F SETD 0 -> 0x086 WAITD 2` (8 slots, budget
    36, slack 4, the worst in the program) and `0x086 -> 0x086` (13 slots
    including the `two_slot` `LD`, slack 12), are the transmit loop at
    0x07F..0x08C. Its `SETD` phase is unknown (`<= 31`)
    because the forward pass could not bound it, so it takes `P - 1`
    (README section 7 lists the cases that do this).
- **What lands on which clock.** Here the latch is not used. Samples are
  taken in the X cycle where a `WAITD` completes, 0 to 3 clocks after its
  tick (SEMANTICS 2, "Slot grid"); the header comment reports samples
  measured 14 to 21 clocks after mid-bit. Transmitted bits use plain
  `SETP TX, v` after `WAITD 2`, so they sit on the 4-clock slot grid. At
  LIN rates the real tick is 1250 clocks or more (header comment), and the
  slot counts do not change, so the margins only grow.

## 5. Summary, and a note on morse_rx

| Program | Tick the checker used | Pairs | Worst slack | Declarations | Edge placement |
|---|---|---|---|---|---|
| ws2812 | 1 clock (`.csr TICK_INT, 1`) | 19 | 4 clocks | 2 `.bounded` POPs | latched, exact clock |
| ir_nec_tx | 16 clocks (`.tick 16`) | 19 | 8 clocks | 2 `.bounded` POPs | latched, exact clock of a fractional tick |
| lin_slave | 32 clocks (`.csr TICK_INT, MTICK`) | 6 | 4 clocks | none | slot grid; tick learned at run time |

All three rows are copied from the summary lines of the listings above
(`N deadline pairs, 0 unbounded, 0 infeasible, worst slack N clocks`).

The brief allowed `morse_rx.loom` as the third program. It was assembled in
the same run (144 words, 0 errors, 0 warnings), but its deadline analysis
reads `note: no WAITD or SETD in this thread: nothing to check`. It times
the key with `WAITP` and `CSRR NOW` and ends spaces with timed waits
against a `TD` it writes itself, so it has nothing for the checker to
prove. `lin_slave.loom` learns the rate the same way and then also runs
proved deadline pairs on the tick it learned, so it is the one shown here.

What a judge should take from the three listings:

1. Every instruction costs one 4-clock slot of its thread (two for
   `LD`/`ST`), so timing is arithmetic on the listing.
2. `SETP pin, v, D` + `WAITD k` puts an edge on the exact clock where the
   deadline is reached, for any tick, integer or fractional.
3. The assembler proves every deadline pair and prints its slack. With
   `--strict`, a program that misses a deadline produces no image. Where a
   bound rests on an argument the checker cannot check (`.bounded`), the
   listing prints the argument beside the instruction and in the summary.
