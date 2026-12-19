"""Somfy RTS reference model: the frame, its checksum and obfuscation, the
baseband waveform, a checking decoder, and bench models.

Written from the sources below, never from ``firmware/somfy_*.loom``.
Somfy publishes no specification of RTS; every figure is from a
reverse-engineered description or from open implementations, named by
document and line, read 2026-12-19:

* [PS] pushstack.wordpress.com, "Somfy RTS protocol" (the write-up every
  implementation below cites). Frame: an optional wake-up pulse of 9415 us
  high and 89565 us of silence; hardware sync pulses of 2416 us high and
  2416 us low, 2 in the first frame and 7 in the repeats; a software sync
  of 4550 us high and half a symbol (~604 us) low; 56 bits, one per
  symbol of ~1208 us, Manchester coded, "rising edge = 1, falling edge =
  0", sent from the most significant bit of byte 0; then 30415 us of
  silence after the last symbol. Payload: byte 0 the key (high nibble
  0xA, low nibble a counter), byte 1 the command (high nibble) and the
  checksum (low nibble), bytes 2-3 the rolling code (big-endian), bytes
  4-6 the address (little-endian). Checksum: the XOR of all fourteen
  nibbles with the checksum nibble zero; a good frame XORs to 0.
  Obfuscation: each byte from byte 1 on is XORed with the previous
  obfuscated byte. Command codes: 1 My, 2 Up, 3 My+Up, 4 Down, 5 My+Down,
  6 Up+Down, 8 Prog, 9 Sun+Flag, 10 Flag.
* [RTL433] merbanan/rtl_433, ``src/devices/somfy_rts.c`` at 4ee527c: L21
  "A rising edge describes a data bit 1"; L25 a PCM character is "roughly
  604 us"; L29 and L36 the first-frame and repeat preambles (2 and 7 hardware
  syncs of 4 + 4 characters, then 8 high and 1 low); L40-48 the
  descrambling and the byte layout; L168-169 the descrambler; L172-175 the
  checksum; L180 the counter big-endian; L182 the address little-endian;
  L224-225 604 us nominal; L227 a wake-up of 9664 us and a gap of 6644 us
  before the first frame (this disagrees with [PS]; see WAKE_LOW_US);
  L228 the inter-frame space of 30415 us.
* [TESTS] merbanan/rtl_433_tests, ``tests/Somfy-RTS/codes_test.txt`` and
  ``codes_test.json`` at 9aaa057: four retransmission frames captured
  from a real remote as 604 us PCM characters, with the fields rtl_433
  decoded from them. :data:`RTL433_CODES` holds them; the test decodes
  them byte for byte (the checked source frame).
* [NICK] Nickduino/Somfy_Remote, ``Somfy_Remote.ino``: L24 ``SYMBOL 640``
  (a half-symbol of 640 us, 6 % longer than [PS]); L92-98 the frame;
  L108-113 the checksum; L129-132 the obfuscation; L149-155 the wake-up
  (9415 us, 89565 us) before the first frame only; L158-163 the hardware
  syncs of 4 half-symbols each; L166-169 the software sync 4550 us and
  one half-symbol; L173-186 the bits; L188-189 30415 us of silence.
  [NICK] puts the address high byte first in byte 4 (L96-98), the
  opposite of [PS] and [RTL433]; this model follows [PS] and [RTL433].
* [LIB] Legion2/Somfy_Remote_Lib, ``src/SomfyRemote.h`` and
  ``SomfyRemote.cpp`` at 741999c: the same command codes (h L8-16),
  ``SYMBOL 640`` (cpp L3) and a default of 4 frames (h L42).

Unchecked: the half-symbol is 604 us in [PS] and [RTL433] and 640 us in
[NICK] and [LIB]; this model uses 604 us and the receiver tests decode
both. [RTL433] L227's 9664 us / 6644 us wake-up is from a comment only;
the model uses [PS]'s and [NICK]'s 9415 / 89565 us. No figure here was
checked against Somfy's own documents (none are public).
"""

from __future__ import annotations

import dataclasses
from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

HALF_US = 604.0             # [PS] symbol ~1208 us / 2; [RTL433] L25, L224
HW_SYNC_US = 2416.0         # [PS]; [RTL433] L29, L36 (4 characters)
SW_SYNC_HIGH_US = 4550.0    # [PS]; [NICK] L167
SW_SYNC_LOW_US = 604.0      # [PS] "1/2 symbol width low"; [NICK] L169
WAKE_HIGH_US = 9415.0       # [PS]; [NICK] L152
WAKE_LOW_US = 89565.0       # [PS]; [NICK] L154
GAP_US = 30415.0            # [PS]; [NICK] L189; [RTL433] L228
HW_SYNCS_FIRST = 2          # [PS]; [RTL433] L29; [NICK] L157
HW_SYNCS_REPEAT = 7         # [PS]; [RTL433] L36; [NICK] L157

COMMANDS = {"MY": 1, "UP": 2, "MY_UP": 3, "DOWN": 4, "MY_DOWN": 5,
            "UP_DOWN": 6, "PROG": 8, "SUN_FLAG": 9, "FLAG": 10}   # [PS], [LIB]

Pulses = List[Tuple[int, float]]        # (level, microseconds)


def checksum(plain: Sequence[int]) -> int:
    """XOR of all nibbles of the seven bytes ([PS]; [NICK] L108-113)."""
    c = 0
    for b in plain:
        c ^= b ^ (b >> 4)
    return c & 0xF


def plain_frame(key: int, command: int, rolling: int, address: int) -> List[int]:
    """The seven bytes before obfuscation, checksum filled in ([PS])."""
    b = [key & 0xFF, (command & 0xF) << 4, (rolling >> 8) & 0xFF,
         rolling & 0xFF, address & 0xFF, (address >> 8) & 0xFF,
         (address >> 16) & 0xFF]
    b[1] |= checksum(b)
    return b


def obfuscate(plain: Sequence[int]) -> List[int]:
    """Each byte XOR the previous obfuscated byte ([PS]; [NICK] L129-132)."""
    out = list(plain)
    for i in range(1, 7):
        out[i] ^= out[i - 1]
    return out


def deobfuscate(sent: Sequence[int]) -> List[int]:
    """The inverse ([RTL433] L168-169)."""
    out = list(sent)
    for i in range(6, 0, -1):
        out[i] ^= out[i - 1]
    return out


def encode(key: int, command: int, rolling: int, address: int) -> List[int]:
    return obfuscate(plain_frame(key, command, rolling, address))


@dataclasses.dataclass
class SomfyFrame:
    key: int
    command: int
    checksum: int
    rolling: int
    address: int
    ok: bool                      # the nibbles XOR to 0


def decode(sent: Sequence[int]) -> SomfyFrame:
    """Fields of seven received bytes ([RTL433] L168-182)."""
    b = deobfuscate(sent)
    return SomfyFrame(key=b[0], command=b[1] >> 4, checksum=b[1] & 0xF,
                      rolling=b[2] << 8 | b[3],
                      address=b[6] << 16 | b[5] << 8 | b[4],
                      ok=checksum(b) == 0)


def bits_of(frame: Sequence[int]) -> List[int]:
    """56 bits, most significant bit of byte 0 first ([PS]; [NICK] L173-174)."""
    return [(frame[i // 8] >> (7 - i % 8)) & 1 for i in range(56)]


# ------------------------------------------------------------ the waveform
def frame_pulses(frame: Sequence[int], first: bool, *, half_us: float = HALF_US,
                 wake: bool = True, gap: bool = True) -> Pulses:
    """The baseband levels of one frame (1 = carrier on), merged into
    pulses: for a first frame the wake-up ([PS]; [NICK] L149-155), then
    2 (first) or 7 hardware syncs of 4 halves high and 4 low, the software
    sync, 56 Manchester bits (a 1 is low then high: [PS], [RTL433] L21,
    L40) and the silence after the last symbol ([PS]; [NICK] L188-189).
    The sync lengths scale with ``half_us`` as [NICK] L160-162 scale them;
    the software sync high and the wake-up do not (fixed in [NICK])."""
    levels: Pulses = []
    if first and wake:
        levels += [(1, WAKE_HIGH_US), (0, WAKE_LOW_US)]
    for _ in range(HW_SYNCS_FIRST if first else HW_SYNCS_REPEAT):
        levels += [(1, 4 * half_us), (0, 4 * half_us)]
    levels += [(1, SW_SYNC_HIGH_US), (0, half_us)]
    for bit in bits_of(frame):
        levels += [(1 - bit, half_us), (bit, half_us)]
    if gap:
        levels.append((0, GAP_US))
    return merge(levels)


def merge(levels: Sequence[Tuple[int, float]]) -> Pulses:
    out: Pulses = []
    for level, us in levels:
        if out and out[-1][0] == level:
            out[-1] = (level, out[-1][1] + us)
        else:
            out.append((level, us))
    return out


def command_pulses(frame: Sequence[int], repeats: int, **kw) -> Pulses:
    """A first frame then ``repeats`` repeat frames, back to back."""
    out: Pulses = []
    for k in range(repeats + 1):
        out += frame_pulses(frame, k == 0, **kw)
    return merge(out)


def pulses_of_edges(edges: Sequence[Tuple[int, int]], clock_hz: float,
                    end: Optional[int] = None) -> Pulses:
    """``(level, us)`` between logged edges ``(cycle, new level)``."""
    out: Pulses = []
    for (c0, lv), (c1, _) in zip(edges, edges[1:]):
        out.append((lv, (c1 - c0) * 1e6 / clock_hz))
    if end is not None and edges:
        out.append((edges[-1][1], (end - edges[-1][0]) * 1e6 / clock_hz))
    return out


def mismatches(got: Pulses, want: Pulses, tol_us: float) -> List[str]:
    """Each pulse's level and length (within ``tol_us``) against the
    reference; the last pulse of ``want`` (a silence) need only be reached."""
    bad = []
    if len(got) < len(want):
        bad.append("got %d pulses, want %d" % (len(got), len(want)))
    for i, ((gl, gu), (wl, wu)) in enumerate(zip(got, want)):
        last = i == len(want) - 1
        if gl != wl or (gu < wu - tol_us) or (not last and gu > wu + tol_us):
            bad.append("pulse %d: level %d for %.1f us, want %d for %.1f us"
                       % (i, gl, gu, wl, wu))
    return bad


# ------------------------------------------- the PCM decoder of [RTL433]
#: [TESTS] codes_test.txt L14-20 (retransmissions, 604 us characters) and
#: codes_test.json L1-4: (bit count, hex, id, counter, seed low nibble).
#: The remote has the quirk of [RTL433] L52-60: command 0xF, the button in
#: the key's low nibble (0x8 Down, 0x5 Stop, 0x6 Up, 0xC Prog).
RTL433_CODES = [
    (179, "f0f0f0f0f0f0f0fe696a965a966a9996a95aaa695a5a0", 12916042, 1086, 0x8),
    (180, "f0f0f0f0f0f0f0fe6999969996a9a6a99665955665650", 12916042, 1088, 0x5),
    (180, "f0f0f0f0f0f0f0fe6996969a96aaa6a99665955665650", 12916042, 1089, 0x6),
    (180, "f0f0f0f0f0f0f0fe695a969696a6a6a99665955665650", 12916042, 1091, 0xC),
]


def pcm_of_hex(nbits: int, text: str) -> str:
    return bin(int(text, 16))[2:].zfill(len(text) * 4)[:nbits]


def pcm_of_pulses(pulses: Sequence[Tuple[int, float]], half_us: float = HALF_US) -> str:
    """Characters of ``half_us`` ([RTL433] L25, L224): each pulse rounded."""
    return "".join(str(lv) * max(1, int(round(us / half_us))) for lv, us in pulses)


def decode_pcm(pcm: str) -> Optional[List[int]]:
    """The seven sent bytes after the software sync (a run of 6 to 10
    high characters and one low: [RTL433] L29, L36, L119), Manchester
    pairs "01" = 1, "10" = 0 ([RTL433] L40); None on a violation."""
    i = 0
    while i < len(pcm):
        if pcm[i] != "1":
            i += 1
            continue
        j = i
        while j < len(pcm) and pcm[j] == "1":
            j += 1
        if 6 <= j - i <= 10:
            data = (pcm[j + 1:] + "0" * 112)[:112]
            bits = []
            for k in range(0, 112, 2):
                pair = data[k:k + 2]
                if pair not in ("01", "10"):
                    return None
                bits.append(1 if pair == "01" else 0)
            return [int("".join(map(str, bits[8 * n:8 * n + 8])), 2) for n in range(7)]
        i = j
    return None


# ------------------------------------------------------------ bench models
class Player(Model):
    """A receiver module's data output: drives ``pin`` with ``pulses``
    given in clocks ``(level, clocks)`` from cycle ``start``; low before
    and after (no carrier)."""

    def __init__(self, pin: PinSpec, start: int = 0) -> None:
        self.pad = pad_of(pin)
        self.edges: List[Tuple[int, int]] = []      # (cycle, level), in order
        self.t = start
        self.level = 0

    def play(self, pulses: Sequence[Tuple[int, float]], clock_hz: float) -> None:
        """Queue ``(level, us)`` pulses after what is queued (rounded to
        whole clocks, without drift)."""
        acc = self.t * 1e6 / clock_hz
        for level, us in pulses:
            self.edges.append((int(round(acc * clock_hz / 1e6)), level))
            acc += us
        self.t = int(round(acc * clock_hz / 1e6))
        self.edges.append((self.t, 0))

    def drive(self, drive: Drive, cycle: int) -> None:
        while self.edges and self.edges[0][0] <= cycle:
            self.level = self.edges.pop(0)[1]
        drive.set(self.pad, self.level)


class EdgeLog(Model):
    """Every change of one line: ``(cycle, new level)``."""

    def __init__(self, pin: PinSpec, initial: int = 0) -> None:
        self.pad = pad_of(pin)
        self.level = initial
        self.edges: List[Tuple[int, int]] = []

    def observe(self, lines: Lines) -> None:
        v = lines.get(self.pad)
        if v != self.level:
            self.level = v
            self.edges.append((lines.cycle, v))


class Wire(Model):
    """The board wire from a transmitter output to a receiver input (one
    clock late, as a registered model is): the two threads' own pins."""

    def __init__(self, src: PinSpec, dst: PinSpec) -> None:
        self.src, self.dst = pad_of(src), pad_of(dst)
        self.level = 0

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.dst, self.level)

    def observe(self, lines: Lines) -> None:
        self.level = lines.get(self.src)
