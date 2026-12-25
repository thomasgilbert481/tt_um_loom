"""Reference model of Arm ITM trace packets on SWO (Manchester and NRZ).

Written from the specifications, never from the firmware
(``firmware/itm_swo_tx.loom``, ``firmware/itm_swo_rx.loom``):

* ARMv7-M Architecture Reference Manual, ARM DDI 0403D (errata markup
  2010_Q3), Appendix D "Debug ITM and DWT Packet Protocol":
  D.1.2 Table D-1 (header byte forms: 0b00000000 synchronization,
  0bxxxxxx00 protocol, 0bxxxxxxSS source); D.1.3 (header byte first, each
  byte least significant bit first); D.2.1 (a Synchronization packet is at
  least forty-seven 0 bits followed by a single 1 bit; Figure D-2, the
  smallest, is bytes 0x00 x 5 then 0x80); D.2.2 (continuation bit C in
  bit 7 of every byte but the last; at most 5 bytes) and Table D-2
  (Overflow 0b01110000; Local timestamp 0bCDDD0000, DDD not 000 or 111;
  Extension 0bCDDD1S00; Global timestamp 0b10T10100; reserved
  0b0xxx0100, 0bx1110000, 0b10x00100, 0b11xx0100); D.2.4 (Local
  timestamp format 1: header 0b11TC0000 with C = 1 and bit 6 = 1, TC[1:0]
  in bits 5:4, payload TS[6:0], TS[13:7], TS[20:14], TS[27:21] with C in
  bit 7; format 2: one byte 0b0TTT0000, TS 1..6, only when synchronous);
  D.2.5 (GTS1 TS[25:0] with ClkCh and Wrap in the last byte, GTS2
  TS[47:26]); D.2.7 Table D-3 (Instrumentation 0bAAAAA0SS, Hardware
  source 0bAAAAA1SS; SS 01 = 1 byte, 10 = 2 bytes, 11 = 4 bytes);
  D.2.8 Figure D-11 (payload byte 0 is Payload[7:0], little-endian).
  C1.10 Table C1-44: TPIU_SPPR.TXMODE 0b01 = asynchronous SWO with
  Manchester encoding, 0b10 = asynchronous SWO with NRZ encoding.
* CoreSight Components Technical Reference Manual, ARM DDI 0314H,
  11.11.2 "Physical pin protocol": Table 11-11 (Manchester: logic 0 is
  LOW-HIGH, logic 1 is HIGH-LOW, idle LOW; a frame is a start bit (logic
  1), 1 to 8 bytes, and a stop "output LOW, not a valid Manchester
  symbol") and Table 11-12 (UART: idle HIGH, logic 0 LOW, logic 1 HIGH, a
  10-bit sequence of a 0, 8 data bits and a 1), Figure 11-11 (D0 first).
  11.11.1: every packet is a whole number of bytes in both modes.

Cross-check (an independent decoder, read, not copied): orbuculum,
``Src/itmDecoder.c`` (github.com/orbcode/orbuculum): a 48-bit sync
window matching ``0x000000000080`` (five zero bytes then 0x80), overflow
``c == 0b01110000``, source ``c & 3`` with port ``(c & 0xF8) >> 3`` and
bit 2 for hardware, local timestamp ``!(c & 0x0F)`` with ``c & 0x80``
continuing, GTS ``(c & 0b11011111) == 0b10010100``, at most 5 bytes a
packet. Line numbers were not available in the copy read.

Not given by the documents, so the programs' choices (said again in
their headers): the bit rate (the TPIU's prescaler sets it; Loom's tick
is half a Manchester bit or one NRZ bit), how long the Manchester stop
lasts (the table says only "output LOW"; Loom holds LOW at least one bit
time), and the unit of the local timestamp (the ITM counts a prescaled
processor clock; Loom counts its own ticks).
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Lines, Model, PinSpec, pad_of

# ---------------------------------------------------------------- constants
SYNC = bytes([0, 0, 0, 0, 0, 0x80])     # D.2.1 Figure D-2: 47 zeros then a 1
OVERFLOW = 0x70                          # D.2.2 Table D-2, 0b01110000
LTS1 = 0xC0                              # D.2.4 format 1, C = 1, bit 6 = 1
GTS1, GTS2 = 0x94, 0xB4                  # D.2.2 Table D-2, 0b10T10100
SIZE_OF_SS = {1: 1, 2: 2, 3: 4}          # D.2.7: SS -> payload bytes
SS_OF_SIZE = {1: 1, 2: 2, 4: 3}
TXMODE_MANCHESTER, TXMODE_NRZ = 1, 2     # C1.10 Table C1-44
MAX_FRAME = 8                            # DDI 0314H Table 11-11: 1..8 bytes


# ---------------------------------------------------------------- packets
def source(port: int, payload: int, size: int, hardware: bool = False) -> bytes:
    """An Instrumentation (or Hardware source) packet, D.2.7 and D.2.8."""
    assert 0 <= port < 32 and size in SS_OF_SIZE
    header = port << 3 | (4 if hardware else 0) | SS_OF_SIZE[size]
    return bytes([header]) + (payload & ((1 << 8 * size) - 1)).to_bytes(size, "little")


def lts(value: int, tc: int = 0) -> bytes:
    """A Local timestamp packet for ``value`` (D.2.4): format 2 when the
    value is 1..6 and the stamp is synchronous (``tc == 0``), else format
    1 with as few payload bytes as the value needs (Figure D-5)."""
    assert 0 <= value < 1 << 28 and 0 <= tc < 4
    if tc == 0 and 1 <= value <= 6:
        return bytes([value << 4])
    groups = []
    while True:
        groups.append(value & 0x7F)
        value >>= 7
        if not value:
            break
    out = [LTS1 | tc << 4]
    for i, g in enumerate(groups):
        out.append(g | (0x80 if i < len(groups) - 1 else 0))
    return bytes(out)


def parse(stream: Sequence[int]) -> List[Tuple]:
    """Split a byte stream into packets (D.1.2 and D.2): a list of
    ``("sync",)``, ``("overflow",)``, ``("lts", value, tc)``,
    ``("source", port, payload, size, hardware)``, ``("gts1", ...)``,
    ``("gts2", ...)``, ``("ext", ...)`` or ``("reserved", byte)``.
    A synchronization packet is a run of at least five zero bytes ended by
    0x80 (the byte-aligned case; D.2.1 allows other bit lengths)."""
    data, i, out = list(stream), 0, []
    while i < len(data):
        h = data[i]
        if h == 0:
            j = i
            while j < len(data) and data[j] == 0:
                j += 1
            assert j < len(data) and data[j] == 0x80 and j - i >= 5, "bad sync"
            out.append(("sync",))
            i = j + 1
            continue
        if h & 3:                                    # source packet
            n = SIZE_OF_SS[h & 3]
            payload = int.from_bytes(bytes(data[i + 1:i + 1 + n]), "little")
            assert i + 1 + n <= len(data), "short source packet"
            out.append(("source", h >> 3, payload, n, bool(h & 4)))
            i += 1 + n
            continue
        if h == OVERFLOW:
            out.append(("overflow",))
            i += 1
            continue
        body, j = [], i                              # C-continued protocol packet
        while data[j] & 0x80 and j - i < 4:
            j += 1
            body.append(data[j])
        if h & 0x0F == 0 and (h >> 4) & 7 not in (0, 7):
            if h & 0x80:
                v = 0
                for k, b in enumerate(body):
                    v |= (b & 0x7F) << 7 * k
                out.append(("lts", v, (h >> 4) & 3))
            else:
                out.append(("lts", (h >> 4) & 7, 0))
        elif h & 0xDF == GTS1:
            out.append(("gts2" if h & 0x20 else "gts1", body))
        elif h & 0x0B == 0x08:
            out.append(("ext", h, body))
        else:
            out.append(("reserved", h))
        i = j + 1
    return out


# ---------------------------------------------------------------- the line
def manchester_halves(frame: Sequence[int]) -> List[int]:
    """The half-bit levels of one Manchester frame (DDI 0314H Table
    11-11): the start bit (a logic 1, HIGH-LOW), each byte LSB first
    (D.1.3) with 1 = HIGH-LOW and 0 = LOW-HIGH, then the stop, LOW."""
    assert 1 <= len(frame) <= MAX_FRAME
    bits = [1] + [(b >> k) & 1 for b in frame for k in range(8)]
    out: List[int] = []
    for x in bits:
        out += [1, 0] if x else [0, 1]
    return out + [0, 0]


def nrz_bits(frame: Sequence[int]) -> List[int]:
    """The bit levels of NRZ (UART) bytes, Table 11-12: per byte a 0, the
    eight data bits D0 first, a 1. Idle is HIGH."""
    out: List[int] = []
    for b in frame:
        out += [0] + [(b >> k) & 1 for k in range(8)] + [1]
    return out


class SwoRecorder(Model):
    """Records every level change of the SWO pad: ``changes`` is a list
    of ``(cycle, level)``, starting with the level of the first cycle."""

    def __init__(self, pin: PinSpec) -> None:
        self.pad = pad_of(pin)
        self.changes: List[Tuple[int, int]] = []

    def observe(self, lines: Lines) -> None:
        v = lines.get(self.pad)
        if not self.changes or self.changes[-1][1] != v:
            self.changes.append((lines.cycle, v))


class SwoSource(Model):
    """Drives an input pad with a precomputed level list, one level every
    ``unit`` clocks from cycle ``t0`` (``idle`` before and after)."""

    def __init__(self, pin: PinSpec, levels: Sequence[int], unit: int,
                 t0: int, idle: int) -> None:
        self.pad, self.levels, self.unit = pad_of(pin), list(levels), unit
        self.t0, self.idle = t0, idle
        self.end_cycle = t0 + unit * len(self.levels)

    def drive(self, drive, cycle: int) -> None:
        k = (cycle - self.t0) // self.unit
        ok = cycle >= self.t0 and k < len(self.levels)
        drive.set(self.pad, self.levels[k] if ok else self.idle)


class Wire(Model):
    """A board wire: ``dst`` follows ``src`` one clock later."""

    def __init__(self, src: PinSpec, dst: PinSpec) -> None:
        self.src, self.dst = pad_of(src), pad_of(dst)
        self.level = 0

    def drive(self, drive, cycle: int) -> None:
        drive.set(self.dst, self.level)

    def observe(self, lines: Lines) -> None:
        self.level = lines.get(self.src)


def _level(changes, cycle: int) -> int:
    v = changes[0][1]
    for c, lv in changes:
        if c > cycle:
            break
        v = lv
    return v


def decode_manchester(changes, half: int):
    """Frames on a recorded Manchester SWO line with ``half`` clocks a
    half bit. Returns ``[(t0, bytes, off_grid)]``: the cycle of the start
    bit's rising edge, the frame's bytes, and the edges inside the frame
    (start to stop) that are not exactly on ``t0 + n * half``."""
    frames, i = [], 1
    while i < len(changes):
        t0, lv = changes[i]
        if lv != 1:
            i += 1
            continue
        bits, k = [], 0
        while True:
            a = _level(changes, t0 + (2 * k) * half + half // 2)
            b = _level(changes, t0 + (2 * k + 1) * half + half // 2)
            if (a, b) == (0, 0):
                break
            assert a != b, "no mid-bit transition at bit %d of frame at %d" % (k, t0)
            bits.append(a)
            k += 1
        end = t0 + 2 * k * half
        assert bits[0] == 1, "start bit is not a logic 1"
        data = bits[1:]
        assert len(data) % 8 == 0 and 1 <= len(data) // 8 <= MAX_FRAME, len(data)
        frame = bytes(sum(data[8 * j + m] << m for m in range(8))
                      for j in range(len(data) // 8))
        edges = [c for c, _ in changes if t0 <= c <= end]
        frames.append((t0, frame, [c for c in edges if (c - t0) % half]))
        while i < len(changes) and changes[i][0] <= end:
            i += 1
    return frames


def decode_nrz(changes, bit: int):
    """Bytes on a recorded NRZ SWO line with ``bit`` clocks a bit:
    ``[(t0, byte, off_grid)]`` as for :func:`decode_manchester`, one entry
    per 10-bit character (start 0, D0..D7, stop 1)."""
    out, i = [], 1
    while i < len(changes):
        t0, lv = changes[i]
        if lv != 0:
            i += 1
            continue
        lv = [_level(changes, t0 + k * bit + bit // 2) for k in range(10)]
        assert lv[0] == 0 and lv[9] == 1, "bad start or stop at %d" % t0
        end = t0 + 9 * bit + bit // 2
        edges = [c for c, _ in changes if t0 <= c <= end]
        out.append((t0, sum(lv[1 + m] << m for m in range(8)),
                    [c for c in edges if (c - t0) % bit]))
        while i < len(changes) and changes[i][0] <= end:
            i += 1
    return out
