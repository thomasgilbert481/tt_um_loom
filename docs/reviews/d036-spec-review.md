# D-036 spec review (W-115, 2026-11-08)

The independent review of the Ethernet serializer spec (SEMANTICS 6.12,
draft 0.1) by a different model, and the spec author's response. Copied
unchanged from the agents' working files on 2026-11-15.

---

# W-115 REVIEW of SPEC.md draft 0.1 (section 6.12, Ethernet serializer)

Reviewer: Fable 5.1, 2026-11-08. Read: SPEC.md, DECISION.md, QUESTIONS.md
(all recommendations approved by Thomas on 2026-11-08); in `tt_um_loom`:
CLAUDE.md, docs/SEMANTICS.md (whole), docs/ARCHITECTURE.md 3, 3.1, 5.1, 7,
isa/isa.yaml, docs/VERIFICATION.md (L1, L2, L4, the "where the checks live"
table), formal/README.md (ISO-1, PIN-2 rows), src/loom_pins.v,
src/loom_top.v (CAPS), src/loom_core.v (CSR read mux, pin read path),
src/loom_decode.v (generated CSR selects), tools/loomisa (CSR schema use),
W-113 PROGRESS.md and W-114 STUDY.md sections 1 to 3. IEEE 802.3 itself is
still unreachable; I checked what I could against the UNH-IOL 10BASE-T MAU
knowledge-base slides and the UNH-IOL 10BASE-Te MAU test suite v1.1 (which
cite clause and figure numbers of 802.3-2008), Wikipedia "Ethernet frame"
and "Manchester code", and the FCS arithmetic in Python. Section E below
says what is confirmed and what is not.

Verdict: the spec is close. The edge rules of 6.12.4 and 6.12.5 are written
the right way (pre-edge values, one rule per case, the write and the advance
resolved at the same edge) and a literal transcription of them is
unambiguous **except** at four places, listed as must-fix. Section 6.12.6,
the "consequences" section, contradicts 6.12.4 and 6.12.5 at the load edge,
and since 6.12.6 is what a model agent will write its assertions from and an
RTL agent will build its L1 expectations from, that one would have produced
a divergence that each side could defend from the text. Fix the four
must-fix items, apply the should-fix items that touch SEMANTICS, and the
text is ready for step 2 of D-036.

Counts: **4 must-fix, 12 should-fix, 9 notes.**

---

## A. Must-fix

### MF-1. The acceptance window in 6.12.6 contradicts 6.12.4 and 6.12.5 at the load edge

Quoted (6.12.6):

> Word `m + 1` is accepted by a write that commits at any edge from the load
> of word `m` to the load of word `m + 1`, both included: a window of
> `32 N + 1` edges (65 at N = 2).

and

> A write that commits one edge after its window is the underrun: the load
> edge found `HV == 0`, the tail began there, and that write is refused
> because `PH` after its edge is TAIL.

What 6.12.4 and 6.12.5 actually say: at the load edge of word `m + 1`,
`HV == 0` before the edge (word `m + 1` is the word being written now, it is
not in `HOLD` yet). Rule 3 of 6.12.5 tests `HV` before the edge, finds 0,
and declares the underrun; the tail begins at that edge; the accept rule of
6.12.4 then refuses the write because `PH` after the edge is TAIL. So the
write **at** the load edge is refused, not accepted, and the window is
`32 N` edges (from the load of word `m`, included, to the edge before the
load of word `m + 1`). 6.12.6 says `32 N + 1` and puts the underrun one edge
later. Without `PRE` the window for word 1 is `s + 1 .. s + 32 N - 1`, that
is `32 N - 1` edges, not `s + 1 .. s + 32 N`.

The two readings differ in whether there is a bypass from the W-stage write
bus into `SH` at the load edge. 6.12.4/6.12.5 have none (SH loads only from
HOLD; a bypass would be 16 more muxes, a second source for the CRC bit and a
new path from the write bus into the shift logic). I recommend keeping the
rules of 6.12.4/6.12.5 as they are and fixing 6.12.6, the ETX-3 bound (fine)
and the test vectors of section C ("a write one edge late and one edge early
at each window end" is right only once the window ends are correct).

Replacement text for the first three bullets of 6.12.6:

> - Call `L_m` the edge at which word `m` (`m` = 0 for the start word) is
>   loaded into `SH`. With `PRE`, `L_m = s + 2 N (64 + 16 m)` while every word
>   before it was full; without `PRE`, `L_0 = s` and `L_m = s + 32 N m`.
> - Word `m + 1` is accepted by a write that commits at any edge from `L_m`
>   (included: the load takes `HOLD` at that edge, so the write is accepted
>   through the second case of the accept rule) to `L_{m+1} - 1` (included):
>   a window of `32 N` edges (64 at N = 2). With `PRE`, `HOLD` holds word 0
>   from `s` until `L_0 = s + 128 N`, so a write of word 1 before `L_0` is
>   refused (`REF`); its window is `L_0 .. L_0 + 32 N - 1` (the 6.4 us of
>   preamble in which the thread has nothing to do but fetch word 1).
>   Without `PRE`, word 0 goes straight to `SH` at `s` and the window for
>   word 1 is `s + 1 .. s + 32 N - 1`.
> - A write that commits at `L_{m+1}` itself, or later, with nothing in
>   `HOLD` is the underrun: the load at `L_{m+1}` finds `HV == 0`, the tail
>   begins at that edge, and the write is refused because `PH` after its
>   edge is TAIL. There is no bypass from the write bus into `SH`: `SH` is
>   only ever loaded from `HOLD`, or from the write at the start edge when
>   `PRE == 0`.

If Thomas prefers the bypass (window `32 N + 1`), then rule 3 of 6.12.5
needs a third case ("`HV == 0` and a data write `w` commits at `e`: `SH <=
w`, `SL <= last`, `S1 <= one`, `POS <= 0`, `PH <= DATA`, begin data bit
`w[0]`; the write is accepted, `LSEEN <= last`, `HV` stays 0") and the
accept rule needs the matching disjunct. One or the other; not the present
mixture.

### MF-2. Two assignments to `C` at the start edge when `PRE == 0`

Quoted (6.12.4, Start):

> **Start** (edge `s`): `C <= 0xFFFF_FFFF`, `LSEEN <= last`, `DIV <= N - 1`,
> `POS <= 0`, and ... else: `PH <= DATA`; `SH <= w`, ...; begin data bit
> `w[0]`.

and (Begin bit):

> and if it is a data bit, the CRC update of 6.12.3 with `x`.

With `PRE == 0` the start edge both initialises `C` and begins a data bit,
whose rule updates `C`. Two non-blocking assignments to the same register
at the same edge; a model written as a dict update and an RTL written as
two `always` statements (or one, in either order) can differ by exactly the
first data bit's contribution, and every FCS of every `PRE = 0` frame then
differs. Replacement, in Start:

> `C <= 0xFFFF_FFFF`, except when the start begins a data bit (`PRE == 0`):
> then `C` takes the CRC update of 6.12.3 applied to `0xFFFF_FFFF` with
> `x = w[0]`, so that after edge `s` the register already includes the first
> data bit, as it does after every later data-bit boundary.

And in 6.12.3 after "`C` is set to 0xFFFF_FFFF when a frame starts": add
"(with the first data bit's update folded in when the frame has no
preamble, 6.12.4)".

### MF-3. The pad rule must say the mux is after the registers, not before

Quoted (6.12.7):

> **Pads.** In every cycle `k`: if `BUSY`, `uo_out[0] = TDP` and
> `uo_out[1] = TDN` with `(TDP, TDN) = (L, ~L)` in PRE, DATA and FCS and
> `(1, 0)` in TAIL; if not, `uo_out[0] = PIN_OUT[8]` and `uo_out[1] =
> PIN_OUT[9]` as today (section 3).

Read literally this is a combinational function of the state in cycle `k`,
and that is the right definition (it makes the pad change at edge `s = x +
2`, like a pin write). But SEMANTICS 2 says "Pad outputs (`uo_out`,
`uio_out`, `uio_oe`) are registers", `loom_pins.v`'s header says a pin write
"lands on the pad register", and the natural RTL habit is to register a mux
output. An RTL agent that does so puts `uo_out[1:0]` one cycle behind the
model on every frame, and can quote SEMANTICS 2 in its defence. Add to the
Pads bullet:

> `uo_out[0]` and `uo_out[1]` are a mux of registers (`BUSY`, `PH`, `L`,
> `PIN_OUT[9:8]`), evaluated in the cycle in which they are seen, and are
> **not** re-registered: the value on the pad in cycle `k` is the function
> above of the state in cycle `k`. The frame's first half bit is therefore
> on the pad in cycle `s` (`TD+ = 0`, `TD- = 1`), and `PIN_OUT[9:8]` is back
> on the pad in the cycle after the release edge.

And amend SEMANTICS 2's bullet "Pad outputs ... are registers" with "(for
`uo_out[1:0]`, a two-way mux of registers selected by the serializer's
`BUSY`, 6.12.7; the pad still changes only at an edge)". L1-PINS and PIN-2
are stated on `loom_pins` and are unaffected if the mux is the last thing
before the port; say in 6.12.8 that the mux lives in `loom_pins` (D-036 step
2 already says "two bits of the pad mux in `loom_pins`").

### MF-4. "Release leaves `UNDER` as it is" is ambiguous at an `IDL == 0` underrun

Quoted (6.12.5):

> **Release** at `e`: `PH <= IDLE`, `HV <= 0`, `LSEEN <= 0`, `DONE <= 1`.
> `UNDER` is left as it is.

With `IDL == 0`, rule 3's underrun (`UNDER <= 1`, enter the tail) and the
release happen at the same edge. "Left as it is" can be transcribed as
`UNDER <= UNDER` (pre-edge value 0), which cancels the set, or as "no
assignment", which keeps it. Both are literal readings. Replacement:

> **Release** at `e`: `PH <= IDLE`, `HV <= 0`, `LSEEN <= 0`, `DONE <= 1`.
> The release writes neither `UNDER` nor `REF`; an `UNDER <= 1` from rule 3
> at the same edge (an underrun with `IDL == 0`) stands, so that frame ends
> with `UNDER` and `DONE` both set at `e`.

The same "set wins" sentence already exists for the `ETX_STAT` clear; this
makes the release consistent with it.

---

## B. Should-fix

### SF-1. `RDY`'s gloss is not exactly true

Quoted (6.12.1): "`RDY = ... `: a data write committing now would be
accepted." Two exceptions: (i) `RDY` is 0 during the cycle before a load
edge when `HV == 1`, yet a write committing at that load edge is accepted
(second disjunct of the accept rule); (ii) `RDY` is 1 in the cycle before a
load edge when `HV == 0`, yet a write committing at that edge is refused
(the load underruns, MF-1). Firmware never sees the difference because a
`WAITP` in X cycle `x` leads to a `CSRW` committing at `x + 6` at the
earliest, but the model agent will assert the gloss. Replace with: "`RDY` is
the level firmware polls; it is a conservative hint, not the acceptance
rule. Acceptance is decided only by 6.12.4 at the commit edge."

### SF-2. Self-termination bound forgets the FCS

Quoted (6.12.6): "A frame whose feeder stops ... always ends by itself
within `32 N + N IDL` clocks of its last accepted word's load." If the last
accepted word was a last word and `FCS == 1`, the frame ends normally `32 N
+ 64 N + N IDL` after its load, not by underrun. Say "within `32 N + N IDL`
clocks of its last accepted word's load if that word was not a last word
(the underrun), and `96 N + N IDL` if it was and `FCS` is set (a normal
end)". ETX-3's bound `2 N (64 + 16 + 32) + N IDL` is correct and unaffected.

### SF-3. The `CAPS` value

Quoted (6.12.8): "the current build's value with bit 10 set (0x92BA if that
is what main reads today; the RTL agent confirms on the board build)". Main
reads **0x92BA** today (`loom_top.v`: `[15:12] = 9`, bits 9, 7, 5, 4, 3 set,
`[2:0] = 2`); with bit 10 set it reads **0x96BA**. The sentence as written
names today's value as if it were the new one. Write "0x96BA (today's 0x92BA
with bit 10 set)" and update SEMANTICS 5's list of example values ("... and
0x92BA with slice B, 0x96BA with the serializer").

### SF-4. The co-simulation harness already compares the pads

Quoted (6.12.9): "The co-simulation harness compares retire records today;
with this block it must also compare these two pads every cycle". Not so:
VERIFICATION's "where the checks live" table says L2 runs "lockstep on every
cycle: retire record, pads, `HOST_IRQ`, guard registers, periodic full
state". Rewrite as: "The harness already compares `uo_out`, `uio_out` and
`uio_oe` every cycle (VERIFICATION, L2 row); the model's `uo_out[1:0]` must
therefore follow 6.12.7 from the first frame, or every Ethernet program
diverges at edge `s`." The recommendation stands; the premise was wrong.

### SF-5. State names collide with names SEMANTICS already uses

6.12.1 names its state `HALF`, `C`, `X`, `L`, `HB`. SEMANTICS already has
`HALF` (6.9.1, the per-thread Manchester half-bit phase), `C` (the carry
flag, everywhere), `X` (the pipeline stage) and `LVL` (6.9.1). A model agent
that already has `self.HALF` and `self.C` per thread will trip, and a
reader of 6.12.5 rule 5 ("begin bit `~C[31]`") has to decide that this `C`
is not the flag. Suggest `HALFN` (or keep the CSR field name `HALF` but call
the derived count `N` only), `CRC32` for the register, `TXB` for the bit
being sent and `TXL` for the level. Pure renaming; no semantic change.

### SF-6. Say how the CSR decode and read mux are reached

The RTL agent must not compare `f_csr` to 0x16..0x1A: CLAUDE.md requires
every decode signal to come from `loom_decode`, and `tools/loomisa gen`
already emits one `csr_<name>` select per `csrs:` entry (`loom_decode.v`
lines 253 ff., generated from the YAML). Add to 6.12.8: "After the YAML
edit and `python -m tools.loomisa gen`, `loom_decode` provides
`csr_etx_cfg`, `csr_etx_data`, `csr_etx_last`, `csr_etx_last1`,
`csr_etx_stat`; the write is `is_csrw & csr_etx_*` in W with `w_csr_val`,
the read joins the `csr_rdata` mux in `loom_core` with the value visible in
X." Also: `loomisa` loads `csrs:` entries as plain dicts and prints only
`name`, `rw`, `bits`, `doc`, so `optional: ETX` is accepted and silently
ignored; the spec's fallback ("say ETX in `doc`") is what actually happens.
Say so rather than "if `loomisa` does not take it".

### SF-7. The other SEMANTICS edits the section needs, listed

6.12 says it "replaces" certain lines but a docs commit needs the list:
(a) section 2, the pad-register bullet (MF-3); (b) section 3's table: a row
"`pin_in(13)`, `pin_in(14)`: `RDY`, `BUSY` of 6.12 as visible in cycle `x`"
and "any other index: 0" narrowed to 15 and 22..31; (c) section 5: `CAPS[10]`
and the example value (SF-3); the global reset list gains "the serializer's
state, 6.12.1"; (d) 6.6: the list "CSRs that belong to a feature that is not
built (`SR`, `CNT`, `CRC`, `BE_*`, `CRC_*`)" gains `ETX_*`; (e) 6.4: `WAITE`
"`pin > 12` are never true" already covers 13 and 14, but say so in 6.12.7
with the reason (`PREV_PINS` is 13 bits); (f) ARCHITECTURE 3.1 index list
and the `loom_pins.v` header comment ("13..15 reserved, read 0"); (g)
ARCHITECTURE 7 ownership paragraph gains the ETX CSRs.

### SF-8. `IDL`'s legal range against the TP_IDL template

The 250 ns minimum is not confirmed by a primary source (section E), but
the secondary sources agree on the shape: a start-of-idle pulse of 2.5 to
4.5 bit times (250 to 450 ns; a patent citing clause 14), measured as 300 ns
after a last 0 and 350 ns after a last 1 (Agilent app note), and "after the
voltage has gone below -50 mV it shall remain below +50 mV" (UNH test
14.1.7, citing 802.3-2008 14.3.1.2.1 and Figure 14-10). The block's SOI is
`N IDL` half bits of HI after a last 0 and `N (IDL + 1)` after a last 1 (the
second half of a 1 is already HI), so at N = 2 and 40 MHz the reset `IDL =
6` gives exactly 300 ns and 350 ns, the two figures the app note shows. Say
in 6.12.2 or 6.12.6: "At 10 Mbit/s `IDL` should be 5 to 8 (250 to 400 ns
after a last 0, 50 ns more after a last 1); values above that put the pulse
outside the Figure 14-10 template; 0 is for loopback tests only." Keep the
`[S, unchecked]` tag on the 250 ns until someone reads 14.3.1.2.1.

### SF-9. Confirm W-113's pin assignment

Section A says TD+ is `uo_out[0]` because "the pads W-113 already uses". The
W-113 firmware is in its worktree, not in `firmware/` on main (my `ls` found
no `tenbaset_link.loom` there), and its PROGRESS.md names the pin only as
`TD+`. Before the pads are fixed in SEMANTICS, check `tenbaset_link.loom`'s
`.equ`/pin for TD+ is index 16 and that it drives TD- (17) to 0 or not at
all; if W-113 chose OUT4/OUT5 the spec, not the firmware, should move.

### SF-10. ETX-3 "from any state" needs the reachable-state qualifier

Rule 7 compares `POS + 1 == IDL` with `POS` 6 bits and `IDL` 4 bits. From an
unreachable TAIL state with `POS >= IDL`, `POS` counts to 63 and wraps (or
the RTL's narrower counter does something else) and the property fails
spuriously. Write ETX-3 as "from any reachable state" or add the invariant
"in TAIL, `POS < IDL`" as an assumption the induction proves. Likewise ETX-2
should allow the pad pair to change at the start edge and the release edge,
which are not of the form `s + i N` for the second.

### SF-11. Test vectors and co-sim bins missing

Section C and 6.12.9 should add: (a) a write committing exactly at a load
edge with `HV == 1` (the only case that exercises the second disjunct of
the accept rule and the "SH gets the old HOLD, HOLD the new word" sentence);
(b) a write committing exactly at `L_{m+1}` with `HV == 0` (the MF-1
underrun edge) and one edge before it (accepted); (c) an `ETX_STAT` clear
committing at the same edge as the set it clears (`REF` is the easy one:
refuse a `CFG` write at edge `e` and clear `REF` at `e`; only an L1 test
with controlled timing can hit it; the model and the Python transcription
can too); (d) a data write while `UNDER == 1` in IDLE (refused, `REF`), then
the clear, then a successful start; (e) a `CFG` write and a data write
committing at the release edge (both refused, `REF`); (f) `CTRL.RESET` or
`HALT` of the feeder mid-frame (the frame ends by underrun, the pads return
to `PIN_OUT`); (g) `CSRR ETX_STAT`, `IN` with `INGRP` spanning 13..14, and
`JP 14` in the cycle of a release and of a start; (h) a `PRE = 0` frame's
FCS (MF-2); (i) a `SETP 16`/`OUT`/`SHO DIFF` to pins 16/17 during a frame
(commits to `PIN_OUT`, not seen on the pad, seen on the pad at release).
The 9-byte `123456789` check value is naturally an `ETX_LAST1` frame; use it
for (h) with `PRE = 0`, `FCS = 1`.

### SF-12. Clause numbers to mark or fix

"clause 14.2.1.6 (jabber)" is unverified and probably 14.2.1.5 or .6
depending on the edition; keep the tag. "clause 3.3" for octet and bit
order and "3.2.9" for the FCS are consistent with the secondary sources
(Wikipedia cites 802.3-2018 3.2.9 for "FCS transmitted MSB first, data LSB
first"). "7.3.1.1" for Manchester is the 10BASE5 clause; the 10BASE-T text
is 14.1.3.1 or so. Fine to cite either; tag both.

---

## C. Notes

- N-1. `pin_in(13)`/`pin_in(14)` read the serializer while `PIN_IN` (CSR
  0x13, host 0x0018) keeps reading 0 in bits 15:13. Deliberate and stated;
  add the one-line reason ("`PIN_IN` is the view of the pads") so a model
  agent does not "fix" it.
- N-2. In the preamble the first thing on the wire is `TD- = 1`, `TD+ = 0`
  (bit 1 is LO then HI). Correct per 802.3's Manchester; the UNH slides only
  require the start of idle, not the start of frame, to begin positive.
- N-3. My grep of `firmware/*.loom` finds no literal `WAITP`/`JP`/`WAITE` on
  pin 13 or 14. Symbolic names could hide one; D-036 step 9's assembler
  audit is still right.
- N-4. `isa.yaml` says `version: "0.4.0"` and "Frozen as 1.0 at milestone
  M1" in its header. Going to 0.5.0 is fine; touch the header comment too.
- N-5. `ETX_CFG` reset 0x01B1 (computed: `IDL = 6` in 9:6, `FCS`, `PRE`,
  `HALF = 1`) and `ETX_STAT` reset 0x0002 are right.
- N-6. The two-writer case ("not undefined, commit order") is stated but
  the generator only ever uses one writer, so it is untested. Acceptable
  for a convention; say "untested" in 6.12.9 or add one co-sim bin.
- N-7. Size (section E): `HOLD` + `SH` 32, `C` 32, config 10, counters and
  phase about 13, flags about 13 is about 100 flops; plausible. The cones
  listed are the right ones. The W-stage write decode gains five selects,
  all from `loom_decode`.
- N-8. 6.12.7 says a staged `SETP ... D` to 16/17 commits to `PIN_OUT` while
  `BUSY`; true, and the NLP program must not have one staged across a frame
  (the fall of a link pulse landing during a frame changes nothing on the
  pad but leaves `PIN_OUT[8] = 0`, which is what idle wants anyway). Worth
  one sentence in the firmware note, not in SEMANTICS.
- N-9. Byte packing "`{B1, B0}`, little-endian" matches how the host loads
  a data image word by word; the ARP/UDP frame builder in the firmware
  tooling needs that rule once. Fine as written.

---

## D. Checks that came out clean

- Manchester polarity (0: HI then LO; 1: LO then HI) matches 6.9.1 and the
  IEEE 802.3 convention as the Manchester-code secondary source states it.
- Preamble/SFD: `p_k` as defined gives octets 0x55 x 7, 0xD5 LSB first
  (computed); `p_62 = p_63 = 1` is the SFD's trailing `11`.
- FCS: polynomial 0x04C11DB7, init all ones, bits entering LSB-first per
  octet, output complemented, `x^31` first. Computed: `123456789` gives the
  FCS value 0xCBF43926 (`zlib.crc32` agrees), octets 0x26 0x39 0xF4 0xCB on
  the wire, receiver residue 0xC704DD7B. All three figures in 6.12.3 are
  right.
- Minimum frame 64 octets with FCS (60 before), IPG 96 bit times: confirmed
  by the secondary source; the 30-word arithmetic in section B is right.
- Commit timing: `CSRW` in X cycle `x` commits at `x + 2` (W-stage write
  bus, `cw_valid`), `CSRR` reads the value visible in `x`: matches
  SEMANTICS 2 and 3 and the existing global CSRs. One slot in W per cycle
  so at most one ETX write per edge: true.
- The SRAM port is untouched; no F-cycle theft; SCHED-1/2 unaffected.
- `BADOP`: ETX CSRs are reached by `CSRR`/`CSRW`, which are built; a build
  without `ETX` reads 0 and ignores writes without `BADOP`, as 6.6 says.
- `WAITE` on 13/14 never true: `pin_edge_ok = (f_pin < 13)` in the RTL and
  6.4's text agree.
- Half-bit length: `DIV <= N - 1` at begin, `bnd` at `DIV == 0`, gives
  exactly N clocks for every N in 1..16, including N = 1.
- 6.12.5 is exhaustive for every (`PH`, `HB`, `POS`, `SL`, `S1`) combination
  reachable from the start rule; rules 3, 4 and 5 partition DATA at
  `HB == 1`.
- The FCS bit index `~C[30 - POS]` in rule 6 with pre-edge `POS` yields
  `f_{POS+1}`: right.
- ISO-1: the new precondition ("no other thread writes `ETX_*`") is the
  same shape as the existing "no other thread writes shared state" and
  F-7's data-memory precondition; the miter extension is as described.

---

## E. Ethernet figures: what is confirmed, from where

| Figure in SPEC | Status | Source |
|---|---|---|
| Preamble 7 x 10101010, SFD 10101011, LSB first = 0x55, 0xD5 | confirmed | Wikipedia "Ethernet frame" (cites 802.3-2018 3.2.2, 3.3) |
| FCS poly 0x04C11DB7, init 0xFFFFFFFF, complemented, MSB first; data LSB first | confirmed | same page (cites 3.2.9); computed here |
| Check value 0xCBF43926, residue 0xC704DD7B | confirmed | computed, `zlib.crc32` |
| Manchester 0 = HI/LO, 1 = LO/HI | confirmed (secondary) | Wikipedia "Manchester code" |
| HI = positive TD+ relative to TD- | not confirmed | no source reached; consistent with every 10BASE-T transmitter I know of |
| TP_IDL template is Figure 14-10, subclause 14.3.1.2.1 | confirmed | UNH-IOL 10BASE-Te MAU test suite v1.1, test 14.1.7 (802.3-2008) |
| SOI at least 250 ns positive | secondary only | patent text "2.5 BT to 4.5 BT"; Agilent note "300 ns / 350 ns"; UNH slides: "shall always begin with a positive waveform" |
| After SOI the line stays within +-50 mV | confirmed | UNH test 14.1.1 and 14.1.7 |
| Link pulse 16 ms +- 8 ms, timer restarts at the end of a frame | confirmed | UNH test 14.1.1 (802.3-2008 14.2.1.1): "time between start of TP_IDL and first link test pulse shall be 16 ms +- 8 ms" |
| Link pulse width 100 ns | secondary | TI PHY datasheets, UNH slides |
| Transmit clock 10 MHz +- 0.01 % | not confirmed | no source reached; jitter is 14.3.1.2.3 (UNH tests 14.1.10/11) |
| IPG 96 bit times; minimum frame 64 octets | confirmed | Wikipedia "Ethernet frame" |

Sources: https://www.iol.unh.edu/sites/default/files/knowledgebase/ethernet/10basetmau.pdf ,
https://www.iol.unh.edu/sites/default/files/testsuites/ethernet/CL14_MAU/10BASE-Te_MAU_Test_Suite_v1.1.pdf ,
https://en.wikipedia.org/wiki/Ethernet_frame , https://en.wikipedia.org/wiki/Manchester_code .

---

## F. Order of work

1. Apply MF-1 to MF-4 to SPEC.md (6.12.4, 6.12.5, 6.12.6, 6.12.7) and the
   SEMANTICS 2 sentence.
2. Apply SF-1 to SF-7 (text only) and SF-10 to SF-12 to the spec; SF-8 after
   Thomas decides whether to constrain `IDL` or only document it; SF-9 is a
   five-minute check in the W-113 worktree.
3. Then the docs commit of D-036 step 1, then the two agents. Both should
   be told, in their briefs, that 6.12.6 is derived and 6.12.4/6.12.5 are
   normative, so a disagreement between them is a spec bug to log in
   `docs/spec-questions/`, not a thing to resolve locally.


---

# Response to the review

# W-115 response to REVIEW.md (SPEC v1 to v2)

v1 is kept as `SPEC_v1.md`; `SPEC.md` is v2. Nothing declined outright.
Two items were applied differently from the reviewer's text, and say why
(SF-8, SF-11 c).

## Must-fix

| Item | Done | Where in v2 |
|---|---|---|
| MF-1 window | Applied with the reviewer's text (no bypass; window `32 N` edges, `K_m .. K_{m+1} - 1`; the write at `K_{m+1}` is the underrun). Load edges renamed `K_m` (v1's `L` and the instruction `LD` both collide). Added a sentence to 6.12.4 that `SH` has no bypass, and a note that 6.12.4/6.12.5 are normative and 6.12.6 derived. Test vectors C3 and C4 give the exact edges at N = 2 | 6.12.4, 6.12.6, C3, C4 |
| MF-2 two `C` assignments | Applied: with `PRE = 0` the start makes one assignment, the update applied to 0xFFFF_FFFF; with `PRE = 1` it initialises only. 6.12.3 says so too. Test C1 is this case | 6.12.3, 6.12.4, C1 |
| MF-3 pad mux | Applied: a mux of registers, not re-registered, the first half bit on the pad in cycle `s`, `PIN_OUT` back from the cycle after the release, mux last in `loom_pins`. The SEMANTICS 2 amendment is item 1 of 6.12.8's edit list | 6.12.7, 6.12.8 |
| MF-4 release and `UNDER` | Applied with the reviewer's text. Test C5 | 6.12.5, C5 |

## Should-fix

| Item | Done |
|---|---|
| SF-1 `RDY` gloss | Applied: "a conservative hint, not the acceptance rule", with both exceptions named (6.12.1). |
| SF-2 termination bound | Applied: `32 N + N IDL` after an underrun, `96 N + N IDL` after a last word with `FCS` (`32 N + N IDL` without) (6.12.6). ETX-3 unchanged. |
| SF-3 `CAPS` | Applied: 0x96BA, today's 0x92BA with bit 10 set; SEMANTICS 5's example values in the edit list; DECISION.md updated. |
| SF-4 co-sim premise | Applied: the harness already compares `uo_out`, `uio_out`, `uio_oe` every cycle (VERIFICATION L2); the consequence is restated (6.12.9). |
| SF-5 name collisions | Applied and extended. `HALF` to `HALFN`, `C` to `CRC32`, `X` to `TXB`, `L` to `TXL` as suggested; also `PH` to `EPH` (SEMANTICS 1 has `ph`), the phase values to `P_IDLE .. P_TAIL` (they collided with the config bits `PRE` and `FCS`), `DONE` to `FDONE` (`done` is the instruction-completes term), the frame size `W`/`D` to `M`/`NB` (stages), `T` bits sent to `NBITS` (the flag), the bit argument `x` to `v` (the X cycle). A "Names" paragraph says why. |
| SF-6 decode and loomisa | Applied: the generated `csr_etx_*` selects, the read mux in `loom_core`, no hand comparison; `optional:` dropped from the YAML since `loomisa` ignores it, and the reset value and feature name live in `doc` (6.12.8). |
| SF-7 other SEMANTICS edits | Applied as a numbered list in 6.12.8 (SEMANTICS 2, 3, 5, 6.6; ARCHITECTURE 3.1, 5.1, 7, 8.2; the `loom_pins.v` comment in the RTL commit). I added ARCHITECTURE 8.2, whose "the host computes" the FCS is now wrong. 6.4's `WAITE` reason is stated in 6.12.7. |
| SF-8 `IDL` range | Applied as documentation, not enforcement: 6.12.2 gives 5 to 8 at 10 Mbit/s with the 300/350 ns figures and says the block does not enforce it. The reviewer left the choice to Thomas; enforcing would add a clamp for a value firmware sets once, and 0 is needed for loopback tests. The 250 ns stays tagged unchecked. |
| SF-9 W-113 pins | Checked in the W-113 worktree on 2026-11-08: `tenbaset_link.loom` has `.pins TDP = OUT0, TDN = OUT1` and drives TD- to 0. The spec stands; 6.12.7 cites it. |
| SF-10 reachable states | Applied: properties stated over reachable states, with the invariant "in `P_TAIL`, `POS < IDL`" (6.12.1, 6.12.10); ETX-2 allows the start and release edges. |
| SF-11 vectors and bins | Applied as tests C1 to C12 and the generator bins of 6.12.9, with one correction: (c)'s example, a refused `CFG` write and a clear of `REF` at the same edge, cannot happen, because `REF` is set only by a write and only one ETX write commits an edge. The set-against-clear cases that can happen are the block's own sets, `FDONE` at a release and `UNDER` at an underrun, against an `ETX_STAT` clear at that edge (C7). |
| SF-12 clause numbers | Applied: tags now say "secondary" or "unchecked" per REVIEW.md section E; Manchester cited as 7.3.1.1 (10BASE5) and about 14.1.3 (10BASE-T), number unchecked; jabber stays unchecked. |

## Notes

| Note | Done |
|---|---|
| N-1 `PIN_IN` | Reason added: "`PIN_IN` is the view of the pads and these two are not pads" (6.12.7). |
| N-2 first thing on the wire | One sentence added to 6.12.3. |
| N-3 audit | No change; D-036 step 9's assembler audit stays. |
| N-4 isa.yaml header | Added to 6.12.8. |
| N-5 reset values | No change (confirmed). |
| N-6 two writers | 6.12.9 says the case is untested. |
| N-7 size | No change. |
| N-8 staged write across a frame | Agreed it belongs in the firmware note, not SEMANTICS; left for the `eth_tx` README (D-036 step 6). |
| N-9 byte packing | No change. |

## Also changed

- DECISION.md: Thomas's approvals, `CAPS` 0x96BA, the pushed tag
  `fallback-fdd16ef` and the 2026-12-20 cut-off, step 1 (the IEEE check and
  the edit list), step 2 (the briefs say 6.12.4/6.12.5 are normative; the
  generated selects; the pad mux not re-registered), step 3 (the corrected
  co-sim premise and the bins).
- The v2 header lists the four behaviour changes from v1.
