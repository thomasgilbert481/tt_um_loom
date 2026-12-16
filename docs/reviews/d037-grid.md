# D-037 jitter grid: the receiver's large model runs

Gate 5 of D-037 (`docs/DECISIONS.md`) tested the receiver's clock
recovery on the golden model of the spec with a fixed set of lines,
called the grid. Thomas set the pass rule: no frame lost in 25,000 a
corner for each jitter shape at 13.5 ns, for one sender and after a change
of sender, and none at 14.0 ns at the worst corner of each shape. The
grid was run on several drafts of the spec (SEMANTICS 6.13) as the design
changed. This page lists every grid-sized line the records give, with the
draft it ran on. Smaller screens (4,000 or 8,000 frames a point) are in
SEMANTICS [6.13.7](../SEMANTICS.md#6137-consequences-derived-from-6134-to-6136),
not here.

These are simulations of the model, a program written from the spec. No
line here ran on the RTL, a netlist or silicon. The built design is
draft 0.12 (commit be7f449).

## How to read the table

- **Frame**: 64 octets (60 and the frame check sequence) after the
  preamble and SFD, eight samples a clock (`OCT = 1`, the board's delay
  line in use). A frame is **lost** unless exactly one end word arrives
  with `CAUSE = 0`, `FCSOK = 1` and every octet right.
- **Shape** of the jitter `J` on each line crossing: `uni` uniform in
  +-J; `two` each crossing at +J or -J at random; `dcd` duty-cycle
  distortion, rising crossings at +J and falling at -J. `dcdm` is `dcd`
  with the sign swapped (a "mirrored" sender).
- **Corners**: one setting of the board's clock duty (45, 50 or 55 %),
  the three delay taps' errors (up to 1 ns each) and the clock rate (+200,
  -200 or 0 ppm against Loom's). "Ten corners" are the ten of SEMANTICS
  6.13.7.
- **Line**:
  - *one sender*: the ten corners; each run starts from reset, sends 40
    frames that are not counted, then 20 that are.
  - *change of rate*: twenty corners (the ten, with the rate change in
    each direction); 40 frames from one sender, then 20 counted from a
    sender at the opposite rate, 400 ppm away. The records also call this
    "change of sender" or "hub".
  - *mirrored*: 40 frames from a `dcd` sender, then 20 counted from a
    `dcdm` sender (or the other way round).
  - *cold start*: counted from the first frame after reset.
  - *plain two-level*: every frame counted from reset, all ones or mixed.
- **Payload**: random octets, or mixed (broadcast-address frames,
  zero-padded frames, all ones and all zeros, a quarter each).
- **Seeds**: before draft 0.11, run `i` had the same random seed at every
  corner, so the corners of a line decoded the same payloads and jitter
  draws, and a 250,000-frame line held 25,000 different sequences. From
  draft 0.11 each corner has its own seeds (SEMANTICS 6.13.7, method
  paragraph).

## Draft 0.12, the built design (2026-12-05, Hazel)

Hazel jobs 2342145 to 2342152 (random), 2342457 to 2342464 (mixed) and
2342667 to 2342674 (mirrored, cold start, plain two-level); per-corner
seeds; every job exited 0. Counts from the jobs' logs.

| Line | Payload | Shape | J (ns) | Frames | Lost |
|---|---|---|---|---|---|
| one sender | random | uni, two, dcd | 13.5 | 250,000 each | 0, 0, 0 |
| one sender | random | uni, two, dcd | 14.0 | 250,000 each | 0, 0, 0 |
| one sender | mixed | uni, two, dcd | 13.5 | 250,000 each | 0, 0, 0 |
| one sender | mixed | uni, two, dcd | 14.0 | 250,000 each | 0, 0, 0 |
| change of rate | random | uni, two, dcd | 13.5 | 500,000 each | 0, 0, 0 |
| change of rate | random | uni, two, dcd | 14.0 | 500,000 each | 0, **1**, 0 |
| change of rate | mixed | uni, two, dcd | 13.5 | 500,000 each | 0, 0, 0 |
| change of rate | mixed | uni, two, dcd | 14.0 | 500,000 each | 0, 0, 0 |
| mirrored, change of rate | mixed (two payload sets) | dcd to dcdm | 13.5 | 2 x 500,000 | 0 |
| mirrored, change of rate | mixed (two payload sets) | dcd to dcdm | 14.0 | 2 x 500,000 | 0 |
| mirrored, ten corners | broadcast (both directions), zero-padded | dcd and dcdm | 13.5 | 3 x 250,000 | 0 |
| mirrored, ten corners | broadcast (both directions), zero-padded | dcd and dcdm | 14.0 | 3 x 250,000 | 0 |
| mirrored, change of rate | broadcast | dcd to dcdm | 13.5 | 500,000 | 0 |
| mirrored, change of rate | broadcast | dcd to dcdm | 14.0 | 500,000 | 0 |
| cold start, ten corners | broadcast, zero-padded, mixed (dcd); broadcast (dcdm) | dcd, dcdm | 13.5 | 4 x 250,000 | 0 |
| plain two-level, ten corners | all ones | two | 13.5 | 250,000 | 0 |
| plain two-level, ten corners | mixed | two | 13.5 | 250,000 | 0 |
| plain two-level, ten corners | all ones | two | 14.0 | 250,000 | 0 |
| plain two-level, ten corners | mixed | two | 14.0 | 250,000 | 0 |

The one lost frame: corner 20, run 1186, seed 196186, counted frame 8.
It is the same frame draft 0.11 lost on that line: a run of about 18
preamble crossings at the same limit looks like a phase step and the SFD
is missed. It is disclosed, not fixed (`docs/ETHERNET.md`, Limits). On
the plain two-level lines, 263 (all ones) and 240 (mixed) frames had
every crossing of one direction at one limit in the preamble, the case
that made draft 0.10 load its offset wrong ([`d037-spec-review.md`](d037-spec-review.md),
round 6); none of them was lost.

Earlier draft 0.12 runs on the laptop, before the Hazel grid (SEMANTICS
6.13.7 table):

| Date | Line | Payload | Shape | J (ns) | Frames | Lost |
|---|---|---|---|---|---|---|
| 2026-12-03 | change of rate, corners 5, 6 and 20 only | random, mixed | two | 13.5 | 75,000 each | 0, 0 |
| 2026-12-03 | the same | random, mixed | two | 14.0 | 75,000 each | **1** (corner 20), 0 |
| 2026-12-03 | the same | random, mixed | uni | 13.5 | 75,000 each | 0, 0 |
| 2026-12-03 | the same | random, mixed | uni | 14.0 | 75,000 each | 0, 0 |
| 2026-12-04 | one sender | mixed | uni, two, dcd | 14.0 | 250,000 each | 0, 0, 0 |
| 2026-12-04 | one sender | random | uni, two, dcd | 14.0 | 250,000 each | 0, 0, 0 |

The three-corner rows ran the rule before it was named draft 0.12; they
are the corners where draft 0.11 lost its three 14.0 ns frames. `dcd` was
not run there.

## Draft 0.11 (2026-12-03, Hazel)

The same lines as draft 0.12 above, per-corner seeds. Random payloads:
Hazel jobs 2285908 to 2285915. The mixed and mirrored jobs ran the same
day; their job ids were not recorded. Counts from SEMANTICS 6.13.7.

| Line | Payload | Shape | J (ns) | Frames | Lost |
|---|---|---|---|---|---|
| one sender | random | uni, two, dcd | 13.5 | 250,000 each | 0, 0, 0 |
| one sender | random | uni, two, dcd | 14.0 | 250,000 each | 0, 0, 0 |
| one sender | mixed | uni, two, dcd | 13.5 | 250,000 each | 0, 0, 0 |
| one sender | mixed | uni, two, dcd | 14.0 | 250,000 each | 0, 0, 0 |
| change of rate | random | uni, two, dcd | 13.5 | 500,000 each | 0, 0, 0 |
| change of rate | random | uni, two, dcd | 14.0 | 500,000 each | 0, **1** (corner 20, counted frame 8), 0 |
| change of rate | mixed | uni, two, dcd | 13.5 | 500,000 each | 0, 0, 0 |
| change of rate | mixed | uni, two, dcd | 14.0 | 500,000 each | **2** (corners 5 and 6, each the first counted frame), 0, 0 |
| mirrored, change of rate | mixed | dcd to dcdm | 13.5 | 2 x 500,000 | 0 |
| mirrored, change of rate | mixed | dcd to dcdm | 14.0 | 2 x 500,000 | 0 |
| mirrored, ten corners | broadcast, zero-padded | dcd and dcdm | 13.5 | 3 x 250,000 | 0 |
| mirrored, ten corners | broadcast, zero-padded | dcd and dcdm | 14.0 | 3 x 250,000 | 0 |
| mirrored, change of rate | broadcast | dcd to dcdm | 13.5 | 500,000 | 0 |
| mirrored, change of rate | broadcast | dcd to dcdm | 14.0 | 500,000 | 0 |
| cold start, ten corners | as draft 0.12 | dcd, dcdm | 13.5 | 4 x 250,000 | 0 |
| plain two-level, ten corners | all ones, mixed | two | 13.5 | 250,000 each | 0, 0 |
| plain two-level, ten corners | all ones, mixed | two | 14.0 | 250,000 each | 0, 0 |

On the plain two-level 13.5 ns lines, 503 frames had one direction's
preamble crossings all at one limit; none was lost. The laptop ran the
plain two-level lines and the change-of-rate two-level 14.0 ns mixed line
first (2026-12-02), with the same results.

Draft 0.12 changed two rules so that the two uniform-jitter frames are
decoded (0 of 500,000 on those lines above); the two-level frame is lost
by both drafts.

## Drafts 0.9 and 0.10 (2026-12-02, laptop)

One line each was run before the draft changed again; seeds shared by
every corner (SEMANTICS 6.13.7).

| Draft | Line | Payload | Shape | J (ns) | Frames | Lost |
|---|---|---|---|---|---|---|
| 0.9 | change of rate | mixed | dcd | 14.0 | 500,000 | 0 |
| 0.10 | change of rate | mixed | dcd | 14.0 | 500,000 | 0 |

## Draft 0.8 (2026-12-01, Hazel)

Random payloads: Hazel jobs 2183666 to 2183673. Mixed payloads: Hazel
jobs 2189609 to 2189616 (SEMANTICS 6.13.7). Seeds shared by every corner.

| Line | Payload | Shape | J (ns) | Frames | Lost |
|---|---|---|---|---|---|
| one sender | random | uni, two, dcd | 13.5 | 250,000 each | 0, 0, 0 |
| one sender | random | uni, two, dcd | 14.0 | 250,000 each | 0, 0, 0 |
| change of rate | random | uni, two, dcd | 13.5 | 500,000 each | 0, 0, 0 |
| change of rate | random | uni, two, dcd | 14.0 | 500,000 each | 0, **1**, 0 |
| one sender | mixed | uni, two, dcd | 13.5 | 250,000 each | 0, 0, **188,437** |
| one sender | mixed | uni, two, dcd | 14.0 | 250,000 each | **1**, 0, **190,416** |
| change of rate | mixed | uni, two, dcd | 13.5 | 500,000 each | 0, 0, **381,296** |

The 14.0 ns change-of-rate mixed line of draft 0.8 was not collected.
The mixed `dcd` losses are the payload failure the spec review found in
draft 0.8 (frames with long runs of equal bits under duty-cycle
distortion, [`d037-spec-review.md`](d037-spec-review.md), round 4). It
led to the learned offset `RDO` in draft 0.9 and to mixed payloads on
every later line.

## What was not run at grid counts

From `docs/ETHERNET.md` (Limits) and SEMANTICS 6.13.7: `OCT = 0` (no
delay line), the carrier input in use, the rate term switched off
(`FOFF = 1`), frames longer than 64 octets, two threads reading the FIFO,
comparator offset and pad skew, and a line with both a real pulse-width
offset and two-level jitter (the second disclosed limit, estimated from
forced-event lines only).
