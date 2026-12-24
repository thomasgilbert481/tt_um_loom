"""PT2262 / PT2272 and EV1527 433 MHz remote-control codes: reference model.

The encoder side of both chips (a word as pulse cycles and a sync), a
checking decoder that does what the PT2272 does (find the sync, take the
oscillator period from it, read the pulse cycles, accept a word only when
two consecutive words match), host-word helpers for ``firmware/pt2262_tx``
and ``pt2262_rx``, and two words captured from real remotes.

Written from the sources below, never from ``firmware/pt2262_*.loom``. Read
2026-12-23:

* [PT2262] Princeton Technology, PT2262 Remote Control Encoder, V3.8,
  September 2008. p4 "Address/Data (AD) Bit Waveform": an AD bit is "0", "1"
  or "f" for a pin tied low, high or left floating; "One bit waveform
  consists of 2 pulse cycles. Each pulse cycle has 16 oscillating time
  periods", 1 bit = 32 alpha, alpha the oscillating clock period. p5 "Sync.
  Bit Waveform": "4 bits long with 1/8 bit width pulse": 1/8 bit width = 4
  alpha, 4 bits width = 128 alpha. p5 "Code Word": 12 AD bits (A0 first)
  followed by one sync bit. p6 "Code Frame": four continuous code words, and
  another frame while /TE is still low. p6: the PT2272's oscillator must
  run 2.5 to 8 times the PT2262's. p4 (pin table, p3): DOUT is low when not
  transmitting.
* [PT2272] Princeton Technology, PT2272 Remote Control Decoder, V3.6, July
  2005 (the copy in rtl_433_tests ``tests/PT2262/PT2272.pdf``). p6 the bit
  drawing: bit 0 = 4 alpha high, 12 low, 4 high, 12 low; bit 1 = 12 high, 4
  low, 12 high, 4 low; bit f = 4 high, 12 low, 12 high, 4 low. p7 the sync
  drawing: a 4 alpha pulse in a 128 alpha bit. p6 "If both addresses match
  for 2 consecutive code words" the PT2272 drives its data pins and VT; p8
  "Valid Transmission": a word is valid if it is a complete code word and
  its address matches; "After two consecutive valid transmissions" VT rises.
* [RT1527] Rato RT1527 OTP Encoder, 2000.06.20 (EV1527 compatible), p2
  "Output Format": preamble, C0..C19, D0..D3; preamble 4 lck high, 124 lck
  low; Data(H) 12 lck high, 4 low; Data(L) 4 high, 12 low; "1 lck = 8 OSC
  clock". [EV1527] Silvan Chip EV1527 OTP Encoder (3-page sheet), p2: the
  same frame; preamble 1 high, 31 low; data (H) 3 high, 1 low; data (L) 1
  high, 3 low; "Ick=256clk" (an EV1527 unit is 4 lck = 32 OSC clocks; the
  256 is not checked). The LCSC Chinese EV1527 sheet p3: 1LCK = 8 OSC
  clocks; its sync drawing labels the low 12LCK, against 124 lck in [RT1527]
  and 31 units in [EV1527]: taken as a drawing error.
* [RTL433] merbanan/rtl_433 at 48bcaf7, ``src/devices/generic_remote.c``
  ("PT2260/PT2262 SC2260/SC2262 EV1527"): L29 a short pulse is 0, a long
  one 1; L37 25 bits (24 and the sync pulse); L49-57 the pulse pairs 00
  '0', 01 'Z' (floating), 11 '1', and 10 "invalid code for SC226x but valid
  in EV1527"; L84-89 OOK_PULSE_PWM, short 464 us, long 1404 us, reset
  1800 us, tolerance 200 us.
* [TESTS] merbanan/rtl_433_tests at 2631210: ``tests/PT2262/01/gfile001``
  (.json: Generic-Remote, id 30037, cmd 85, tristate "Z1ZZZZZZZZZZ", 14
  times) and ``tests/EV1527-Universal-Remote/g018_433.92M_250k`` (.json:
  rtl_433's GS 558 decoder, code "8d3cf6", which is the 24 received bits
  reversed byte by byte, smoke_gs558.c L92-103). Demodulated here
  (magnitude, 20 us average, threshold half way between noise and peak,
  4 us resolution): :data:`CAPTURES` holds one word of each. Measured:
  PT2262 pulses 492 and 1480 us, sync low 15300 us (alpha 123.3 us);
  EV1527 pulses 352 and 1056 us, sync low 10540 us (lck about 86 us).

The model's waveform is [PT2272]'s and [RT1527]'s: with alpha the
oscillator period of the PT2262 or the lck of the EV1527, a pulse cycle is
16 alpha, short (4 high, 12 low, a 0) or long (12 high, 4 low, a 1); a word
is 24 pulse cycles and a sync (4 high, 124 low), 512 alpha. A PT2262 word
is the 12 bits' pulse pairs, then its sync; an EV1527 word is its preamble
(the same sync), then C0..C19, D0..D3, one pulse cycle each.

The receiver's windows (no document gives the PT2272's; these are this
model's, stated so the firmware can be held to them): a sync is a pulse of
H and a low of L with 8 H <= L < 64 H; its period S = H + L (128 alpha)
sets U = S / 32 (4 alpha); a data pulse cycle's rise-to-rise R lies in
[3U, 5U] (12 to 20 alpha) and its high H in [U/2, R - U/2]; H < 2U is a
short pulse (0), else long (1). A word is a sync, 24 pulse cycles and then
either the next sync (its rise within [3U, 5U] of the last rise) or no rise
by 5U (the end of an EV1527 burst). Two consecutive equal words are
accepted once; the decoder forgets the word at a bad pulse or the end of
a burst.

Unchecked: the PT2262's alpha for a given resistor (the data sheet gives
only a chart; the capture measures 123.3 us); the EV1527's "Ick=256clk";
where a real chip ends a burst (both captures stop inside a word, the
key let go: the EV1527 two pulse cycles after its fifth preamble, the
PT2262 with a 168 us pulse, so a burst's last word is often broken and
the decoder drops it); whether the PT2272 drops a word with a
bad pulse at once (its data sheet says only that a valid word is
complete).
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.somfy import EdgeLog, Player, Wire, merge  # noqa: F401
from tools.protomodels.somfy import mismatches, pulses_of_edges  # noqa: F401

Pulses = List[Tuple[int, float]]

SHORT_HI, SHORT_LO = 4, 12      # [PT2272] p6 bit 0; [RT1527] p2 Data(L)
LONG_HI, LONG_LO = 12, 4        # [PT2272] p6 bit 1; [RT1527] p2 Data(H)
SYNC_HI, SYNC_LO = 4, 124       # [PT2262] p5 / [PT2272] p7; [RT1527] p2
CYCLE = 16                      # [PT2262] p4: 16 oscillating periods a pulse cycle
PULSES = 24                     # 12 AD bits x 2 ([PT2262] p4-5); C0..C19 D0..D3 ([RT1527])
WORD = PULSES * CYCLE + SYNC_HI + SYNC_LO   # 512 alpha
FRAME_WORDS = 4                 # [PT2262] p6
TRIT = {"0": (0, 0), "1": (1, 1), "f": (0, 1)}   # [PT2272] p6; [RTL433] L49-57
PT2262 = 1                      # the format bit of the host words (bit 15)
EV1527 = 0


# ------------------------------------------------------------ the code
def pulses_of_trits(trits: str) -> List[int]:
    """[PT2262] p4-5, [PT2272] p6: twelve AD bits ("0", "1", "f"), A0
    first, as 24 pulse cycles (0 short, 1 long)."""
    assert len(trits) == 12 and set(trits) <= set(TRIT)
    return [p for t in trits for p in TRIT[t]]


def trits_of_pulses(pulses: Sequence[int]) -> Optional[str]:
    """The AD bits of 24 pulse cycles, or None if a pair is long-short
    (no PT2262 bit: [RTL433] L53)."""
    inv = {v: k for k, v in TRIT.items()}
    pairs = [tuple(pulses[i:i + 2]) for i in range(0, PULSES, 2)]
    return None if (1, 0) in pairs else "".join(inv[p] for p in pairs)


def pulses_of_ev1527(code: int, data: int) -> List[int]:
    """[RT1527] p2: C0..C19 then D0..D3. ``code`` holds C0 in bit 19 and
    ``data`` D0 in bit 3, so the pulses read as the two numbers, first sent
    most significant."""
    v = (code & 0xFFFFF) << 4 | (data & 15)
    return [v >> (23 - i) & 1 for i in range(PULSES)]


def masks_of_trits(trits: str) -> Tuple[int, int]:
    """The host words of the PT2262 format: bits 11:0 the pins tied high,
    and the pins left floating, A0 in bit 11."""
    hi = sum(1 << (11 - i) for i, t in enumerate(trits) if t == "1")
    fl = sum(1 << (11 - i) for i, t in enumerate(trits) if t == "f")
    return hi, fl


def halves_of_pulses(pulses: Sequence[int]) -> Tuple[int, int]:
    """The host words of the EV1527 format: pulses 1..12 and 13..24 in
    bits 11:0, the first in bit 11."""
    v = sum(b << (23 - i) for i, b in enumerate(pulses))
    return v >> 12, v & 0xFFF


# ------------------------------------------------------------ waveform
def cycle(bit: int) -> Pulses:
    return [(1, LONG_HI), (0, LONG_LO)] if bit else [(1, SHORT_HI), (0, SHORT_LO)]


SYNC: Pulses = [(1, SYNC_HI), (0, SYNC_LO)]


def word_alpha(pulses: Sequence[int], fmt: int) -> Pulses:
    """One word in alpha: the cycles then the sync (PT2262), or the
    preamble then the cycles (EV1527)."""
    body = [lv for b in pulses for lv in cycle(b)]
    return body + SYNC if fmt == PT2262 else SYNC + body


def burst(pulses: Sequence[int], fmt: int, words: int, alpha_us: float) -> Pulses:
    """``words`` words back to back, in us; low before and after."""
    out = [lv for _ in range(words) for lv in word_alpha(pulses, fmt)]
    return merge([(lv, a * alpha_us) for lv, a in out])


def tx_command(fmt: int, words: int, pulses: Sequence[int]) -> List[int]:
    """The three host words of pt2262_tx: control (bit 15 the format, bits
    7:0 the number of words), then the two 12-bit words."""
    if fmt == PT2262:
        trits = trits_of_pulses(pulses)
        assert trits is not None
        a, b = masks_of_trits(trits)
    else:
        a, b = halves_of_pulses(pulses)
    return [fmt << 15 | words, a, b]


def tx_words(words: int) -> int:
    """The words sent for a control count (0 is taken as a code frame)."""
    return words or FRAME_WORDS


# ------------------------------------------------------------ decoder
def _edges(pulses: Sequence[Tuple[int, float]]) -> List[Tuple[float, int]]:
    """(time, new level) of every change, low before the first pulse."""
    t, lv, out = 0.0, 0, []
    for level, us in merge(pulses):
        if level != lv:
            out.append((t, level))
            lv = level
        t += us
    if lv:
        out.append((t, 0))
    return out


def is_sync(h: float, low: float) -> bool:
    """The windows of the module docstring: 8 H <= L < 64 H."""
    return 8 * h <= low < 64 * h


def decode(pulses: Sequence[Tuple[int, float]]) -> List[dict]:
    """Every accepted word: ``dict(pulses, fmt, trits, s_us)`` with
    ``fmt`` PT2262 when every pair is a PT2262 bit, ``trits`` its AD bits
    (None for EV1527), ``s_us`` the sync period that clocked it."""
    ev = _edges(pulses)
    rises = [t for t, lv in ev if lv == 1]
    falls = [t for t, lv in ev if lv == 0]
    out: List[dict] = []
    prev, reported = None, False
    i, n = 0, len(rises)
    while i < n:
        h = falls[i] - rises[i]
        low = rises[i + 1] - falls[i] if i + 1 < n else float("inf")
        if not is_sync(h, low):                 # hunt
            prev, reported = None, False
            i += 1
            continue
        s = h + low
        u = s / 32
        i += 1                                  # the first data rise
        got: List[int] = []
        ok, end = True, False
        while len(got) < PULSES:
            r, f = rises[i], falls[i]
            nxt = rises[i + 1] if i + 1 < n else float("inf")
            hi = f - r
            last = len(got) == PULSES - 1
            if hi < u / 2 or hi > 5 * u - u / 2:
                ok = False
            elif nxt - r > 5 * u:
                ok, end = last, True            # no rise by 5U: the burst ends
            elif nxt - r < 3 * u or nxt - f < u / 2:
                ok = False
            if not ok:
                break
            got.append(0 if hi < 2 * u else 1)
            i += 1
            if end:
                break
        if not ok:
            prev, reported = None, False
            continue                            # hunt from this rise on
        if prev == got and not reported:
            trits = trits_of_pulses(got)
            out.append(dict(pulses=got, trits=trits, s_us=s,
                            fmt=PT2262 if trits is not None else EV1527))
            reported = True
        elif prev != got:
            prev, reported = got, False
        if end:
            prev, reported = None, False
        # i now indexes the sync pulse after the word (or the end)
    return out


def rx_report(rep: dict, tick_us: float) -> List[int]:
    """The three report words of pt2262_rx: format bit 15 and the two
    12-bit words of the host layout, then the sync period in ticks (as
    measured, within a tick or two)."""
    if rep["fmt"] == PT2262:
        a, b = masks_of_trits(rep["trits"])
    else:
        a, b = halves_of_pulses(rep["pulses"])
    return [rep["fmt"] << 15 | a, b, int(round(rep["s_us"] / tick_us))]


# ------------------------------------------------------------ captures
#: One word of each [TESTS] capture, high and low runs in us from the
#: demodulation the docstring describes, starting high.
CAPTURES = {
    "PT2262/01/gfile001": dict(fmt=PT2262, runs=[
        492, 1480, 1480, 496, 1484, 496, 1484, 496, 496, 1488, 1480, 496,
        496, 1488, 1480, 496, 496, 1484, 1484, 496, 492, 1488, 1480, 496,
        496, 1488, 1480, 496, 496, 1488, 1480, 496, 496, 1484, 1484, 496,
        492, 1488, 1484, 492, 496, 1488, 1476, 500, 492, 1488, 1480, 500,
        492, 15300],
        json=dict(id=30037, cmd=85, tristate="Z1ZZZZZZZZZZ")),
    "EV1527-Universal-Remote/g018": dict(fmt=EV1527, runs=[
        352, 10536, 348, 1020, 1056, 344, 1052, 340, 356, 1016, 1060, 336,
        1060, 340, 1060, 336, 1056, 352, 344, 1016, 356, 1016, 1060, 340,
        1052, 344, 1060, 340, 1056, 340, 352, 1020, 356, 1020, 1056, 340,
        352, 1020, 1060, 340, 1052, 344, 356, 1016, 352, 1020, 356, 1020,
        1056, 340],
        json=dict(code="8d3cf6")),
}


def capture_pulses(name: str, words: int, lead_us: float = 3000.0,
                   tail_us: float = 30000.0) -> Pulses:
    """The captured word ``words`` times back to back, low around it."""
    c = CAPTURES[name]
    one = [(1 - k % 2, float(us)) for k, us in enumerate(c["runs"])]
    return merge([(0, lead_us)] + one * words + [(0, tail_us)])


def rtl433_generic(pulses: Sequence[int]) -> dict:
    """[RTL433] L29-57 on 24 pulse cycles: id, cmd and the tristate."""
    v = sum(b << (23 - i) for i, b in enumerate(pulses))
    tri = "".join("0ZX1"[v >> (22 - 2 * k) & 3] for k in range(12))
    return dict(id=v >> 8, cmd=v & 255, tristate=tri)


def gs558_code(pulses: Sequence[int]) -> str:
    """smoke_gs558.c L92-103: each received byte reversed, printed last
    byte first."""
    v = sum(b << (23 - i) for i, b in enumerate(pulses))
    rev = [int("{:08b}".format(v >> (16 - 8 * k) & 255)[::-1], 2) for k in range(3)]
    return "%02x%02x%02x" % (rev[2], rev[1], rev[0])
