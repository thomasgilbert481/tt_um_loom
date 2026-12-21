# Try Loom: one command, then your own protocol

Loom is a chip you program for protocols it was not built for. This page
lets you check that claim yourself. First one command runs a program from
a fresh clone. Then you write a small protocol of your own, test it on
the golden model, and run the same test on the RTL. It takes about 15
minutes.

## 1. The one command

You need Linux, macOS or WSL, Python 3.10 or later, and git. The RTL
runs also need `make` and Icarus Verilog (below). Nothing is installed
outside the clone and nothing needs sudo.

```
git clone https://github.com/thomasgilbert481/tt_um_loom
cd tt_um_loom
./scripts/quickstart.sh
```

(`bash scripts/quickstart.sh` does the same.) It does three things:

1. It makes a venv in `.venv` and installs PyYAML and pytest into it.
2. It assembles `firmware/uart_tx_fifo.loom` with `--strict`, loads it into
   the golden model through the host API, sends `Hello, judge` as UART on
   pin OUT0, decodes the pin, and prints the first byte as a trace:

   ```
                           S       0       1       2       3       4       5       6       7       P
           ________________                                 _______                 _______         _______
      OUT0                 |_______________________________|       |_______________|       |_______|       |_______
      edge to edge, clocks: [128, 32, 64, 32, 32] (every one a multiple of 32: exact)
   PASS: 12 bytes sent and decoded, every edge on the bit grid
   ```

   The whole trace is also drawn as `firmware/build/quickstart_uart.svg`.
3. It runs the tests of the new-protocol scaffold and of the worked example
   below. If `iverilog` is on your PATH, it adds cocotb to the venv and runs
   one worked-example scenario on the RTL, through the chip's real SPI pads.
   Without Icarus it skips that step and says so. `--no-rtl` skips it too.

Measured on 2026-12-15 from a fresh clone of branch `win` at 57105d7, in
the WSL Ubuntu home directory (Python 3.12.3, Icarus Verilog 12.0 from
apt): 18 seconds in all, including the venv, the package installs and the
RTL scenario. pip's local download cache was not cleared first. The
earlier figure, from 2026-11-08 before either Ethernet block was in the
tree, was 26 seconds (58 on a busy laptop). To get Icarus: `sudo apt install
iverilog` on Debian or Ubuntu, `brew install icarus-verilog` on macOS. The
tests are known to pass with Icarus 12 (CI) and 14.

On Windows, clone inside WSL (for example in your WSL home directory), not
under `/mnt/c`. The same command took 177 seconds on `/mnt/c`, because
every small file goes through the Windows file system.

### No Linux machine: the devcontainer and Codespaces

The repository has a devcontainer (`.devcontainer/`, Ubuntu 24.04 with
Python, Icarus Verilog from apt and the Tiny Tapeout tools). On GitHub,
choose **Code, Codespaces, Create codespace on main**, wait for the
container to build, and type `./scripts/quickstart.sh` in its terminal.
The container has what the command needs: `python3` (3.12, from the
container's own venv), the venv module and `iverilog`. The first build
takes a while, because the container also installs LibreLane and the
Tiny Tapeout support tools, which this page does not use. Pick a machine
with at least 4 cores: the container asks for 10 GB of memory.

This was checked against the Dockerfile, not yet by building the
container: its apt packages give the same Python and Icarus versions as
the WSL run measured above.

### Try the Ethernet receiver

`bash scripts/try_eth_rx.sh` sends one 10BASE-T frame into `firmware/eth_rx.loom` on the golden model and prints the bytes received, the length, the status bits by name and the CRC check, in 1 to 5 s. Run `./scripts/quickstart.sh` once first; it makes the `.venv` the script uses. Add `--rtl` to run the same frame on the Verilog (13 to 25 s on a laptop, build included), `--bad-crc` for the error path, `--echo` for `eth_echo.loom`, or `--trace DIR` for a pin trace. [docs/ETHERNET.md, "Try the receiver"](ETHERNET.md#try-the-receiver) shows the output and the trace.

## 2. Write your own protocol in 15 minutes

The first examples on this page use ten instructions. [ISA.md](ISA.md) has
all 64, and [demo/LISTINGS.md](demo/LISTINGS.md) shows three real
listings with their timing annotated.

| Instruction | What it does |
|---|---|
| `LDI rd, n` | load an 8-bit constant into a register |
| `POP rd` | take the next word the host pushed (INQ); waits while it is empty |
| `PUSH ra` | send a word to the host (OUTQ); waits while it is full |
| `CSRW csr, ra` | write a control register, for example `TICK_INT`, the tick length in clocks |
| `SETD n` | set the deadline `n` ticks from now: anchors a schedule |
| `WAITD n` | move the deadline on by `n` ticks and wait for it, so the schedule never drifts |
| `SETP pin, v` | drive a pin now; `SETP pin, v, D` stages the write so it lands on the next deadline's exact clock |
| `WAITP pin, v` | wait until the pin reads `v`; with `, T` give up at the deadline and set the T flag |
| `JP pin, v, label` | jump if the pin reads `v` |
| `DJNZ rd, label` | decrement and jump if not zero: a counted loop |

### Start from the scaffold

```
python -m tools.loomnew blink
```

Run this inside the venv (`source .venv/bin/activate` first). It writes three
files that work as they are:

| File | What it holds |
|---|---|
| `firmware/blink.loom` | the header every program carries, `.imem 512`, one pin, one host command, one report, and a timed loop: a square wave on OUT0 |
| `tools/protomodels/blink.py` | the model stub: `EdgeLog`, which records a pin's edges, and `check_square`, which says what the wave must be, edge by edge |
| `tools/tests/test_fw_blink.py` | the test: `--strict` and `--staged-edges` are clean, and eight periods at a 25-clock half period (1 MHz at 50 MHz) come out with every edge exactly 25 clocks after the last |

Options: `--pin OUT3` for another pin, `--tick 50` for the test's half
period (17 clocks at least, so every staged edge has 5 clocks of slack),
`--force` to overwrite. The name must be lower case.

For a receiver, `python -m tools.loomnew blink_rx --rx` writes the same
three files the other way round: an 8N1 byte receiver on IN0 (the pattern
of the next section, after `baudot_rx` and `uart_rx`), a pin model that
drives the input, and a test that sends bytes, a framing error and a
sender 3 % off rate. `--pin` takes an IN or BIDIR pin.

Then "edit, assemble, test" is three commands:

```
$EDITOR firmware/blink.loom
python -m tools.loomasm --strict firmware/blink.loom -o firmware/build/blink.json --listing
python -m pytest -q tools/tests/test_fw_blink.py
```

And on the RTL, with Icarus Verilog and cocotb (the quickstart installs
cocotb in the venv when it finds Icarus):

```
bash scripts/try_rtl.sh test_fw_blink
```

Measured in the fresh clone: the scaffold 0.1 s, the assembly 0.1 s,
pytest 0.5 s, the RTL run 3 s.

### The worked example: a stepper motor's STEP/DIR input

`firmware/stepper_step_dir.loom` is the scaffold grown into a real
interface: the STEP and DIR inputs of a stepper driver such as the
Allegro A4988. Nothing in Loom was built for it. The host sends a step
period and a signed step count; the program sets DIR, sends that many
pulses on STEP and reports the position. Its model,
`tools/protomodels/stepper.py`, is written from the A4988 datasheet
(A4988-DS Rev. 8, Figure 1 and its table on page 6): STEP high and low at
least 1 us (tA, tB), DIR set up at least 200 ns before a STEP rise (tC)
and held 200 ns after it (tD). Here is the path from the scaffold, step
by step.

1. **Pins.** One line in the source names them:
   `.pins STEP = OUT0, DIR = OUT1`.
2. **Commands.** The scaffold pops one word. The stepper pops two: the
   half period P, then the count S. P is raised to 50 clocks if it is
   lower, because 50 clocks is 1 us at 50 MHz. That clamp is what keeps
   tA and tB whatever the host sends.

   ```
   cmd:    POP     r3                      ; P
           CMPI    r3, PMIN                ; C = (P >= PMIN)
           BC      pok
           LDI     r3, PMIN
   pok:    POP     r1                      ; S
   ```
3. **Direction.** The sign of S picks DIR, with an ordinary `SETP`
   before the move is anchored, so DIR is set up three ticks (at least
   150 clocks) before the first STEP rise: tC is kept by the structure.
4. **Rate.** `CSRW TICK_INT, r3` makes the tick the half period, and
   restarts the tick grid at that edge. Then `SETD 2` anchors the move.
5. **The loop is the scaffold's loop**, on STEP instead of WAVE:

   ```
   pulse:  SETP    STEP, 1, D              ; staged: lands on the next deadline
           WAITD   1
           SETP    STEP, 0, D
           WAITD   1
           DJNZ    r1, pulse
   done:   PUSH    r0                      ; report the position
   ```
6. **The model** replaces `EdgeLog` with `StepDirDriver`: it counts the
   position on each STEP rise from the DIR level, keeps every pulse, and
   lists every violation of tA, tB, tC and tD at the board clock it is
   given.
7. **The test** (`tools/tests/test_fw_stepper.py`) moves five steps
   forward and three back at the clamp (500 k steps a second) and checks
   every pulse: high exactly P clocks, low exactly P clocks, the right
   DIR, the position reports 5 and then 2, and no datasheet violation.
   Other scenarios: a short P raised to the clamp, a zero-step move, a
   slow move, and a check that the reference flags a pulse that is too
   short.

The result: 27 words, `--strict` clean at a 50-clock tick, 7 scenarios
green on the model and the 3 that are not `model_only` green on the RTL.
Writing it took about ten minutes, most of them on the datasheet and the
model.

Ideas of the same size for your own: a buzzer melody from a table of notes, or a
Manchester or pulse-width code you know.

### Reading a pin: the receive pattern

The worked example only drives pins. Most receivers in `firmware/` use
one pattern: wait for the first edge, re-anchor the deadline schedule on
it, then sample in the middle of each bit. This is the core of
`firmware/baudot_rx.loom` (a 5-bit start-stop receiver, 32 ticks a bit;
`firmware/uart_rx.loom` is the same idea with 8 data bits).

The rest of this page, and most programs in `firmware/`, also use these.
Each line is the meaning given in [ISA.md](ISA.md):

| Instruction | What it does |
|---|---|
| `JMP label` | jump, always |
| `SHRI rd, n` / `ORI rd, n` | shift a register right by `n` / OR a 6-bit constant into it |
| `WAITE pin, edge` | wait for an edge (`RISE`, `FALL` or `ANY`) seen on the pin since the thread's previous slot; `, T` gives up at the deadline as `WAITP` does |
| `BT label` | jump if the T flag is set, for example after a wait gave up |
| `WAITB cond, T` | wait for one of: bit engine idle, OUTQ not full, INQ not empty, a tick since the previous slot |
| `IN rd` / `OUT ra` | read the input pin group into a register / write a register's low bits to the output pin group |
| `OEP pin, v` | set a pin's output enable (`PIN_OE`); pins 0 to 7 only |
| `SHO` / `SHI` | bit engine: shift one bit of SR out to its pin / sample its pin into SR, and count CNT down; Z is set when CNT reaches 0 |
| `LD rd, ra, n` / `ST rd, ra, n` | read / write the word at `ra + n` of the instruction memory, which is also the data memory; two slots each |

The receiver:

```
        .pins   RX = IN0
        .equ    TPB = 32                ; ticks a bit

rearm:  WAITP   RX, 0                   ; wait for the start bit's edge
        SETD    0                       ; re-anchor the schedule on it
        WAITD   TPB / 2                 ; middle of the start bit
        JP      RX, 1, rearm            ; back high already: a glitch
        LDI     r0, 0
        LDI     r1, 5
bit:    WAITD   TPB                     ; middle of the next bit
        JP      RX, 1, one              ; sample the pin
        SHRI    r0, 1                   ; a 0 enters at the top
        DJNZ    r1, bit
        JMP     stop
one:    SHRI    r0, 1
        ORI     r0, 0x10                ; a 1 enters at the top
        DJNZ    r1, bit
stop:   ...                             ; check the stop bit, PUSH r0 to the host
```

Three things to know:

- `WAITP pin, val` waits for a level, `WAITE pin, edge` for an edge seen
  since the thread's previous slot. Both take an optional `T`: give up
  when the current deadline is reached and set the T flag, which `BT`
  tests. Use it for a line that may go quiet.
- `SETD 0` puts the deadline at the tick boundary just passed, so every
  later `WAITD` counts from the edge, not from when the program started.
  The sample then sits between one tick (less 12 clocks) early and 12
  clocks late of the bit's middle (`baudot_rx.loom`'s header works this
  out).
- `IN rd` reads several pins at once into a register, for parallel
  buses. Results go to the host with `PUSH` (check `WAITB OUTQ_NF, T`
  first, as `baudot_rx.loom` does, so a slow host costs a dropped word
  and an overrun flag, not a stall).

Copy a receiver close to yours from `firmware/` and change the timing
and the framing; `docs/FAMILIES.md` says which program first used each
idiom.

## 3. What you need to know while you write

Every instruction, its encoding and its timing are in
[ISA.md](ISA.md); the pin and timer rules the checker relies on are in
`docs/SEMANTICS.md`. This section covers only what a first program needs.

### The host API

A test drives the chip through `tools.loomhost.Loom`, the same class the
demo board's bridge uses. `backend.loom(bench, isa=ISA)` gives you one on
either backend.

| Call | What it does | Cost on the model |
|---|---|---|
| `loom.load(prog)` | writes the image while every thread is halted, then reads it back | about 9,400 clocks for 27 words (4,900 with `verify=False`) |
| `loom.write_csr(t, "TICK_INT", n)` | sets a CSR of thread `t` through the debug space, before or after `run` | about 740 clocks |
| `loom.run(t)` | starts thread `t` (or a list of threads) | about 740 clocks |
| `loom.push(t, words)` | pushes words (or the bytes of a `bytes`) into thread `t`'s INQ, waiting while it is full | about 740 clocks a transaction |
| `loom.pop(t, n, max_polls=None)` | pops exactly `n` words from OUTQ, polling for them | 400 clocks a poll |
| `loom.pop_available(t)` | whatever OUTQ holds now, possibly nothing | one poll |

`pop` gives up with `LoomTimeout` after `max_polls` empty polls: 10,000 on
the model (about 4 M clocks, over a minute of Python), 200 on the RTL. If
a reply may not come, pass a small `max_polls`. `loom.read_reg(t, "r3")`
reads 0 for `r0` to `r7` while the thread runs, so debug a running program
with a `PUSH` of the register you want to see, not with register reads.

The bench is `backend.bench(...)`. On the model, name the hardware the
program uses: `features=("FIFO", "SETPD")` for FIFOs and `SETP ... D`, add
`"BE"` for the bit engine and `"DMEM"` for `LD` and `ST`, and pass
`imem_words=512`. The RTL has everything built in, so its bench takes no
arguments; the scaffold's `bench_for` shows the pattern. `bench.add(model)`
puts a pin model on the bench, `bench.step(n)` runs `n` clocks, and
`bench.cycle` is the current clock.

### Where `.tick` goes

`.tick N` tells the deadline checker the shortest tick, in clocks, that
the thread will run at. It emits nothing and belongs to the current
thread, so put it after `.thread N`. Placed before `.thread 1`, it belongs
to thread 0, and thread 1 is reported with "tick period unknown". A
`.csr TICK_INT, <constant>` declares the tick too. If the host sets the
rate, declare the shortest rate the program supports, and clamp in the
program (as the stepper does) or say the limit in the header.

### Reading the `--strict` report

`--listing` prints each thread's deadline analysis. The stepper's:

```
thread 0 deadline analysis (tick period 50 clocks)
  from                   to                      slots   clocks  ticks    budget     slack
  0x013 SETD 2           0x015 WAITD 1               2        8      3       151       143  (SETD phase <= 2)
  0x015 WAITD            0x017 WAITD 1               2        8      1        50        42
  0x017 WAITD            0x015 WAITD 1               3       12      1        50        38
  3 deadline pairs, 0 unbounded, 0 infeasible, worst slack 38 clocks
```

Each row is a pair: from one deadline instruction to the next. `slots` is
the instructions strictly between them plus the target, and `clocks` is
slots times 4, since a thread issues once every 4 clocks. `ticks` is how
far the target moves the deadline, and `budget` is the time that gives:
ticks times the tick for a pair that starts at a `WAITD`. A pair that
starts at `SETD m` counts the `m` ticks too, minus how late in its tick
the `SETD` can run (the `SETD phase` the row prints) plus 3 clocks of
grace, so here 3 x 50 - 2 + 3 = 151 (`tools/loomasm/README.md`, section 7).
`slack` is
budget minus clocks: it must not be negative. `--strict` fails on any
infeasible pair (negative slack) and on any unbounded one, a `PUSH` or
`POP` between two deadlines that could stall. Move such a `PUSH` or `POP`
outside the pair, or guard it and declare it with `.bounded "<reason>"`
(`tools/loomasm/README.md`, section 4).

### The early staged edge

`SETP pin, v, D` does not write the pin. It stages the write, and the
write lands on the thread's next deadline, whichever instruction set that
deadline (SEMANTICS 6.10). That is why every edge of the scaffold is
exact. A thread has one staged write: a second `SETP ... D` before the
deadline replaces the first, so two pins cannot move on the same tick
with staged writes (a 74HC595's SER and SRCLK take a tick each, or SER
moves with an ordinary `SETP` while SRCLK is high). The staged write
also hides two traps, an early one and a late one.

After `SETD m` the deadline is `m` ticks ahead. If that deadline arrives
before the `WAITD` after your staged `SETP` has issued, the staged write
lands on the `SETD`'s own deadline, one tick early, and the checker still
proves the interval. The general rule: count the clocks from the `SETD`
to the issue of the `WAITD` that follows the staged `SETP`; they must be
fewer than `(m - 1)` ticks, because the first of the `m` ticks can come at
once after the `SETD`. So `SETD 1` is never safe in front of a staged
edge, and `SETD 2` is safe when the stretch to the `WAITD` is shorter than
one tick. The scaffold has 2 slots (8 clocks) there, safe for any tick of
16 clocks or more (its shortest tick is 17 anyway, for the late edge below). Whatever you choose, measure the first edge after every
anchor on the pins: the scaffold's test does, since it checks every edge
from the first.

The early edge with `SETD 2` and `WAITD 1`. `N` is the tick boundary
just passed when the `SETD` runs; `^` marks where an instruction issues.

```
tick boundary:  N          N+1        N+2        N+3
                |----------|----------|----------|
SETD 2                   ^                          TD = N+2
SETP pin, v, D            ^                         write staged
WAITD 1, safe                ^                      before N+2: TD = N+3,
                                                    the edge lands on N+3
WAITD 1, too late                       ^           after N+2: the edge
                                                    already landed on N+2,
                                                    one tick early
```

N+1 can come right after the `SETD`. That is why the stretch from the
`SETD` to the `WAITD` must be shorter than `m - 1` ticks: here, shorter
than one tick.

### The late staged edge

In one line: `python -m tools.loomasm --strict <file>` also checks
that every staged `SETP ... D` edge lands on its tick. One that may land
late is an error unless the thread declares how late with
`.staged_late N, "<reason>"`. Fix the timing instead where you can. The
explanation follows.

The deadline proof counts a deadline as met with a grace
of 3 clocks: a `WAITD` that issues up to 3 clocks after its tick is on
time, and the grid does not slip. A staged write does slip, though. If
the deadline has already been reached when the `WAITD` after your
`SETP ... D` issues, the write lands at that `WAITD`'s own commit (rule 2
of SEMANTICS 6.10), and the deadline report still says the pair is clean. Add
the 2 clocks a `WAITD` takes to write its deadline (SEMANTICS 2) and the
worst case, over the thread's slot phase, is `5 - slack` clocks late. So
for an exact staged edge, the pair that ends at the `WAITD` after the
`SETP ... D` needs a slack of at least 5 clocks, not 0. A 74HC595 driver
written this way passed `--strict` (before W-208) with "worst slack 0 clocks" at a
24-clock tick and put SER 1 to 3 clocks late at ticks of 24 to 26 in the
thread it ran on. Moving the decision about the next bit into the stretch
while SRCLK is high raised the slack and made every edge exact.
Since W-208, `--strict` runs the late staged-edge check: such a pair is
an error unless the thread's `.staged_late N, "<reason>"` allows it,
with `N` equal to the worst lateness (19 shipped programs carry one,
each with its reason; `tools/loomasm/README.md`, section 4).
`--staged-edges` without `--strict` runs the same check as warnings.
If `--strict` stops on a late staged edge, read the `slack` column of
the marked pair in the listing and add slack, or write the pin
unstaged; declare `.staged_late` only when the lateness is within the
protocol's tolerance. Test every edge, not only the decoded bits.
That driver is now in the tree as `firmware/hc595_seg7.loom`, with its model and tests, the late tail fixed.

The late edge, in clocks. `D` is the clock on which the deadline after
the staged `SETP` is reached; `*` is where the edge lands in the worst
case.

```
clock:             D    D+1  D+2  D+3  D+4  D+5
                   |----|----|----|----|----|
slack 5 or more:   *                              exact, on D
slack 0:           |<-- grace --->|<-- 2 -->*     up to 5 clocks late
```

`grace` is the 3 clocks after D in which the `WAITD` may issue and still
count as on time; `2` is the clocks the `WAITD` takes to write its
deadline. Each clock of slack takes one clock off the worst case,
`5 - slack`.

To look at edges outside pytest, capture a scenario and draw it
(`tools.waves`, at the end of this page), or print `bench.cycle` from a
pin model's `observe` in a scratch test.

### Scaling time for the RTL

Icarus runs about 6,400 clocks a second, so one millisecond of chip time
at 50 MHz is about eight seconds of simulation. Keep a module's RTL
scenarios to about two minutes in all (about 770 k clocks). Three ways to
stay inside it:

- **Run the fast case on the RTL and the rest on the model.** Mark a body
  `@model_only("<reason>")` (from `tools.tests.fw_backend`): pytest still
  runs it, the RTL run skips it and prints the reason. The stepper runs
  its 500 k steps a second case on the RTL and its 10 k steps a second
  case on the model only.
- **Put the board clock in the model.** Write the model's windows in
  seconds and give it `clock_hz`, as `StepDirDriver` does. A test can
  then run the program at a short tick against a slower board clock, so
  the same windows hold in fewer clocks. The stepper's last scenario uses
  this to check that the reference flags a short pulse.
- **Scale a slow protocol by its tick.** Most programs take the rate from
  the host (`TICK_INT`), so the RTL can run them at a much shorter tick
  than the real one, with the real rate checked on the model only. Say so
  in the test's docstring.

`bash scripts/try_rtl.sh test_fw_<name> <substring>` runs only the
scenarios whose name contains the substring, and `LOOM_FW_SET=all` runs
the `model_only` ones on the RTL too, when you have the time.

### Into CI, and the rules the shipped programs keep

`scripts/try_rtl.sh` runs one module on the RTL without touching
`test/test_fw.py`. To make a module part of every CI run, add it to
`MODULES` there. Every shipped program also keeps these rules
(the porting guide, `firmware/PORTING.md`, has the long form):

- the header says what hardware the program uses and what that hardware
  was built for, and every timing cites its source;
- the model is written from the specification, never from the firmware,
  and the tests' expected values come from the specification too;
- a new scenario's name starts with the protocol's name, since CI loads
  every module together and refuses a duplicate (the rule dates from
  2026-12-19; older names such as `test_device_answers_status` (SIO)
  were kept, because the gate-level records cite them; they are still
  unique, since `test/test_fw.py` stops with an error when two
  scenarios share a name);
- two Loom threads never share one pin as a wired-AND: give each thread
  its own pin and let the bench wire them.

To see a scenario as a timing diagram:
`python -m tools.waves capture test_fw_stepper test_stepper_moves_forward_then_back /tmp/s.json`,
then `python -m tools.waves draw /tmp/s.json /tmp/s.svg 220 280 STEP=OUT0 DIR=OUT1`
(times in microseconds; this scenario's moves start about 224 us in, after the load).
