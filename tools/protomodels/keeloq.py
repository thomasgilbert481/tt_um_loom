"""KeeLoq rolling-code reference model (Microchip HCS301 encoder and a
decoding receiver): the block cipher, the 66-bit code word, its
pulse-width coded OOK waveform, a checking decoder, the receiver's
counter window, and the host words of ``firmware/keeloq_tx.loom`` and
``firmware/keeloq_rx.loom``.

Written from the sources below, never from the firmware; read 2026-12-24:

* [DS] Microchip, "HCS301 KEELOQ Code Hopping Encoder", DS21143B (2001).
  Section 1.0 (p3): the 16-bit synchronization counter "increments each
  time a button is pressed"; section 3.6, Table 3-2 (p7): the
  configuration word, DISC0..DISC9 in bits 9:0, OVR0, OVR1 in bits
  11:10; Table 3-3 (p8): TE of 400, 200 or 100 us by BSL1:BSL0. Section
  4.2, Figure 4-2 (p9): the 66-bit code word, sent LSb first: the 32-bit
  encrypted portion (from its MSb: button status S2 S1 S0 S3, OVR (2),
  DISC (10), sync counter (16)) and the 34-bit fixed portion (serial
  number (28), button status S2 S1 S0 S3, VLOW, Repeat). Figure 4-1 (p9):
  a logic 0 is 2 TE high then 1 TE low, a logic 1 is 1 TE high then 2 TE
  low. Figure 8-4 (p21): a 50 % duty cycle preamble of 23 TE, pulses P1
  to P12, then a 10 TE header. Figure 8-5 (p21): bit 0..31 the encrypted
  portion, 32..59 the serial number, 60 S3, 61 S0, 62 S1, 63 S2, 64
  VLOW, 65 RPT, then the guard time. Table 8-4 (p21): TE 260 / 400 / 660
  us (min / typ / max, "All" column), bit 3 TE, preamble 23 TE, header 10
  TE, hopping code 96 TE, fixed code 102 TE, guard time 39 TE, total 270
  TE. Section 5.3 (p11): RPT is low in the first code word and set in
  the repeated words while the button is held. Section 7.3 and Figure
  7-3 (p16-17): the decoder's synchronization window, a "Single
  Operation" window of 16 codes forward of the stored counter, a "Double
  Operation" (resynchronization) window up to 32K codes forward that
  needs a second, sequential code word, and a blocked window behind
  (which holds the previously used codes); the note says the method "is
  only a typical implementation".
* [WIKI] Wikipedia, "KeeLoq" (read 2026-12-24): 64-bit key, 32-bit block,
  528 rounds of a single-bit NLFSR; NLF table 0x3A5C742E; inputs bits 1,
  9, 20, 26, 31 on encryption and 0, 8, 19, 25, 30 on decryption; the
  NLF output XORed with state bits 0 and 16 and key bit 0 on encryption,
  bits 31 and 15 and key bit 15 on decryption.
* [HAD] hadipourh/KeeLoq at a7f26a5, ``keeloq.c`` L8-20 (encrypt: index
  bits 31, 26, 20, 9, 1 from MSb, key bit ``i % 64``, state shifted right,
  the new bit into bit 31) and L22-33 (decrypt: index bits 30, 25, 19, 8,
  0, key bit ``15 - i`` mod 64, state shifted left, the new bit into bit
  0); ``keeloq.h`` L6 ``NLF_LOOKUP_CONSTANT 0x3a5c742e``; ``README.md``
  L232-238 two test vectors under key 0x5cec6701b79fd949.
* [FZ] flipperdevices/flipperzero-firmware at 9862876,
  ``lib/subghz/protocols/keeloq_common.c`` L16-23 (encrypt) and L30-36
  (decrypt), ``keeloq_common.h`` L13 ``KEELOQ_NLF 0x3A5C742E``: the same
  cipher written independently (bit macros, ``r & 63``, ``(15 - r) & 63``).

The cipher here is written from [WIKI] and agrees bit for bit with [HAD]
and [FZ]; :data:`VECTORS` are [HAD]'s, which this model reproduces (the
test checks them). No Microchip document of the cipher was read.

Unchecked or the model's choice: the HCS301 data sheet says both that the
counter increments "each time a button is pressed" (p3) and "after every
transmission" (section 3.2, p7); this model takes one increment a press, with the
repeated code words of a held button carrying the same encrypted portion
and RPT set (section 5.3). The receiver's acceptance rules beyond [DS] 7.3
are the model's: a resynchronizing pair must be exactly consecutive, the
discrimination check compares the 10 DISC bits only (not OVR), and a
repeated code word (same counter) is reported as blocked like any replay.
The receiver's pulse windows (:func:`decode`) are the model's too; [DS]
gives none for a decoder.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.somfy import EdgeLog, Player, Wire, merge  # noqa: F401
from tools.protomodels.somfy import mismatches, pulses_of_edges  # noqa: F401

Pulses = List[Tuple[int, float]]

# ------------------------------------------------------------------ cipher
NLF = 0x3A5C742E                # [WIKI]; [HAD] keeloq.h L6; [FZ] h L13
ROUNDS = 528                    # [WIKI]
MASK32 = 0xFFFFFFFF
#: [HAD] README L236-237: (key, plaintext, ciphertext).
VECTORS = [
    (0x5CEC6701B79FD949, 0xF741E2DB, 0xE44F4CDF),
    (0x5CEC6701B79FD949, 0x0CA69B92, 0xA6AC0EA2),
]


def _bit(x: int, n: int) -> int:
    return (x >> n) & 1


def _nlf(a: int, b: int, c: int, d: int, e: int) -> int:
    """The NLF table read at index ``a*16 + b*8 + c*4 + d*2 + e``."""
    return _bit(NLF, (a << 4) | (b << 3) | (c << 2) | (d << 1) | e)


def encrypt(block: int, key: int) -> int:
    """528 rounds: the new bit is NLF(s31, s26, s20, s9, s1) ^ s16 ^ s0 ^
    k[i mod 64], shifted in at bit 31 ([WIKI], [HAD] L13-18)."""
    x = block & MASK32
    for i in range(ROUNDS):
        nb = (_nlf(_bit(x, 31), _bit(x, 26), _bit(x, 20), _bit(x, 9), _bit(x, 1))
              ^ _bit(x, 16) ^ _bit(x, 0) ^ _bit(key, i % 64))
        x = (x >> 1) | (nb << 31)
    return x


def decrypt(block: int, key: int) -> int:
    """528 rounds: the new bit is NLF(s30, s25, s19, s8, s0) ^ s31 ^ s15 ^
    k[(15 - i) mod 64], shifted in at bit 0 ([WIKI], [HAD] L27-31)."""
    x = block & MASK32
    for i in range(ROUNDS):
        nb = (_nlf(_bit(x, 30), _bit(x, 25), _bit(x, 19), _bit(x, 8), _bit(x, 0))
              ^ _bit(x, 31) ^ _bit(x, 15) ^ _bit(key, (15 - i) % 64))
        x = ((x << 1) & MASK32) | nb
    return x


# --------------------------------------------------------------- code word
BITS = 66                       # [DS] 4.2
TE_US = 400.0                   # [DS] Table 3-3 BSL = 00; Table 8-4 typ
TE_MIN_US, TE_MAX_US = 260.0, 660.0     # [DS] Table 8-4, "All"
PREAMBLE_PULSES = 12            # [DS] Figure 8-4, P1..P12
PREAMBLE_TE = 23                # [DS] Table 8-4 TP
HEADER_TE = 10                  # [DS] Table 8-4 TH
BIT_TE = 3                      # [DS] Table 8-4 TBP
GUARD_TE = 39                   # [DS] Table 8-4 TG
WORD_TE = 270                   # [DS] Table 8-4 total
ZERO = (2, 1)                   # [DS] Figure 4-1: TE high, TE low
ONE = (1, 2)


def hop_plain(buttons: int, conf: int, counter: int) -> int:
    """The encrypted portion before encryption ([DS] Figure 4-2): the
    button nibble (bit 3 S2, bit 2 S1, bit 1 S0, bit 0 S3) in bits 31:28,
    OVR and DISC (the configuration word's bits 11:0, [DS] Table 3-2) in
    27:16, the counter in 15:0."""
    return ((buttons & 15) << 28) | ((conf & 0xFFF) << 16) | (counter & 0xFFFF)


def code_word(hop: int, serial: int, buttons: int, vlow: int = 0, rpt: int = 0) -> int:
    """The 66 bits as an integer, bit i sent i-th ([DS] Figure 8-5): the
    hopping code in 31:0, the serial number in 59:32, the button nibble in
    63:60 (bit 60 S3, 61 S0, 62 S1, 63 S2), VLOW 64, RPT 65."""
    fixed = (serial & 0xFFFFFFF) | ((buttons & 15) << 28) | ((vlow & 1) << 32) | ((rpt & 1) << 33)
    return (hop & MASK32) | (fixed << 32)


def fields(word: int) -> dict:
    return dict(hop=word & MASK32, serial=(word >> 32) & 0xFFFFFFF,
                buttons=(word >> 60) & 15, vlow=(word >> 64) & 1, rpt=(word >> 65) & 1)


def word_te(word: int) -> Pulses:
    """One code word in TE, ``(level, TE)``: the preamble P1..P12 (1 TE
    high, 1 TE low, 23 TE in all), the header (10 TE low), the 66 bits of
    3 TE, then the guard time (39 TE low, after the last bit's own low)."""
    out: Pulses = []
    for k in range(PREAMBLE_PULSES):
        out.append((1, 1))
        if k < PREAMBLE_PULSES - 1:
            out.append((0, 1))
    out.append((0, HEADER_TE))
    for i in range(BITS):
        hi, lo = ONE if (word >> i) & 1 else ZERO
        out += [(1, hi), (0, lo)]
    out.append((0, GUARD_TE))
    return merge(out)


def burst(words: Sequence[int], te_us: float = TE_US) -> Pulses:
    """Code words back to back, each followed by its guard time, in us."""
    out: Pulses = []
    for w in words:
        out += [(lv, n * te_us) for lv, n in word_te(w)]
    return merge(out)


def press_words(key: int, serial: int, buttons: int, conf: int, counter: int,
                count: int = 1, vlow: int = 0) -> List[int]:
    """The code words of one button press held for ``count`` words: one
    hopping code (the counter as given, already incremented) and RPT set
    from the second word on ([DS] p3, 5.3)."""
    hop = encrypt(hop_plain(buttons, conf, counter), key)
    return [code_word(hop, serial, buttons, vlow, int(k > 0)) for k in range(count)]


# ----------------------------------------------------------------- decoder
MIN_PREAMBLE = 8                # short-low preamble pulses before the header


def decode(pulses: Sequence[Tuple[int, float]]) -> List[dict]:
    """The code words in ``(level, us)`` pulses, by the receiver's windows
    (the model's, as [DS] gives none). A preamble pulse is a high of H
    followed by a low below 2 H; after at least MIN_PREAMBLE of them, a low
    of 4 H up to 16 H is the header, and U = H, the last preamble high
    (1 TE). Each bit is a rise, a high and a low, each below 4 U and the
    high at least U / 2: a 0 when the high is longer than the low ([DS]
    Figure 4-1), else a 1; the 66th bit's low runs into the guard time, so
    it is a 0 when its high is at least 1.5 U. Anything else drops the
    word and the hunt starts again at the next rise."""
    edges, t = [], 0.0
    for lv, us in pulses:
        edges.append((t, lv))
        t += us
    edges.append((t, 0))
    rises = [t for (t, lv), (_, pl) in zip(edges[1:], edges) if lv == 1 and pl == 0]
    if edges and edges[0][1] == 1:
        rises.insert(0, edges[0][0])
    falls = {}
    for (t0, lv), (t1, _) in zip(edges, edges[1:]):
        if lv == 1:
            falls[t0] = t1
    rises = sorted(r for r in rises if r in falls)
    out, i, n = [], 0, 0
    while i < len(rises):
        r = rises[i]
        h = falls[r] - r
        nxt = rises[i + 1] if i + 1 < len(rises) else None
        low = (nxt - falls[r]) if nxt is not None else float("inf")
        if low < 2 * h:
            n, i = n + 1, i + 1
            continue
        if not (n >= MIN_PREAMBLE and 4 * h <= low < 16 * h):
            n, i = 0, i + 1
            continue
        u, n, i = h, 0, i + 1
        word, ok = 0, True
        for b in range(BITS):
            if i >= len(rises):
                ok = False
                break
            r = rises[i]
            hi = falls[r] - r
            if not (u / 2 <= hi < 4 * u):
                ok = False
                break
            if b == BITS - 1:
                bit = 0 if hi >= 1.5 * u else 1
            else:
                lo = rises[i + 1] - falls[r] if i + 1 < len(rises) else float("inf")
                if not lo < 4 * u:
                    ok = False
                    break
                bit = 0 if hi > lo else 1
            word |= bit << b
            i += 1
        if ok:
            out.append(dict(word=word, u_us=u, **fields(word)))
    return out


# ---------------------------------------------------------------- receiver
ACCEPT, RESYNC, PENDING, BLOCKED, BAD_SERIAL, BAD_DISC = 1, 2, 3, 4, 5, 6
SINGLE = 16                     # [DS] 7.3: the Single Operation window
DOUBLE = 0x8000                 # [DS] 7.3: up to 32K codes forward


class Receiver:
    """One learned transmitter: its key, serial number, discrimination
    value (10 bits) and the stored counter ([DS] 7.1-7.3)."""

    def __init__(self, key: int, serial: int, disc: int, last: int) -> None:
        self.key, self.serial, self.disc = key, serial & 0xFFFFFFF, disc & 0x3FF
        self.last, self.pending = last & 0xFFFF, None

    def take(self, word: int) -> Tuple[int, int]:
        """``(status, counter)`` for one received code word, updating the
        stored counter as [DS] 7.3 does: accepted within 16 ahead; 17 to
        32767 ahead held as pending until the next consecutive code word;
        the rest (a replay, an old code) blocked."""
        f = fields(word)
        if f["serial"] != self.serial:
            return BAD_SERIAL, 0
        plain = decrypt(f["hop"], self.key)
        cnt = plain & 0xFFFF
        if (plain >> 16) & 0x3FF != self.disc:
            return BAD_DISC, cnt
        diff = (cnt - self.last) & 0xFFFF
        if 1 <= diff <= SINGLE:
            self.last, self.pending = cnt, None
            return ACCEPT, cnt
        if SINGLE < diff < DOUBLE:
            if self.pending is not None and cnt == (self.pending + 1) & 0xFFFF:
                self.last, self.pending = cnt, None
                return RESYNC, cnt
            self.pending = cnt
            return PENDING, cnt
        return BLOCKED, cnt


# -------------------------------------------------------------- host words
def tx_config(key: int, serial: int, conf: int, counter: int) -> List[int]:
    """keeloq_tx's configuration command: 0x8000, the key from bits 15:0
    up, the serial number's bits 15:0 and 27:16, the configuration word's
    bits 11:0 (DISC, OVR) and the stored counter (the next press sends it
    plus one)."""
    return ([0x8000] + [(key >> (16 * k)) & 0xFFFF for k in range(4)]
            + [serial & 0xFFFF, (serial >> 16) & 0xFFF, conf & 0xFFF, counter & 0xFFFF])


def tx_press(buttons: int, count: int = 1, vlow: int = 0) -> List[int]:
    """keeloq_tx's press command: bits 14:8 the number of code words (0 is
    taken as 1), bit 4 VLOW, bits 3:0 the button nibble."""
    return [((count & 0x7F) << 8) | ((vlow & 1) << 4) | (buttons & 15)]


def rx_config(key: int, serial: int, disc: int, last: int) -> List[int]:
    """keeloq_rx's eight configuration words, popped once at start."""
    return ([(key >> (16 * k)) & 0xFFFF for k in range(4)]
            + [serial & 0xFFFF, (serial >> 16) & 0xFFF, disc & 0x3FF, last & 0xFFFF])


def rx_report(status: int, counter: int, word: int) -> List[int]:
    """keeloq_rx's two-word report: status in bits 15:12, RPT bit 5, VLOW
    bit 4, the fixed portion's button nibble in 3:0; then the counter
    (0 for a wrong serial number, which is not decrypted)."""
    f = fields(word)
    return [(status << 12) | (f["rpt"] << 5) | (f["vlow"] << 4) | f["buttons"], counter]
