"""FlexRay frame coding reference models, for firmware/flexray_tx.loom and
flexray_rx.loom.

Written from the FlexRay Communications System Protocol Specification,
Version 2.1 Revision A, 15 December 2005 (FlexRay Consortium; the PDF read
2026-12-23 is a registered copy mirrored by a university), not from the
firmware. Sections cited are that document's:

* Coding (3.2.1.1.1 to 3.2.1.1.6): a frame is a TSS (LOW for
  gdTSSTransmitter bits), an FSS (one HIGH bit), every byte as an extended
  byte sequence (a BSS, one HIGH bit then one LOW bit, then the eight bits),
  then an FES (one LOW bit, one HIGH bit). TxEN (active LOW, 1.9.4) is set
  HIGH at the end of the FES's second bit for a static-segment frame.
  gdTSSTransmitter is 3 to 15 bits (Table B-1).
* Frame format (4.2.1 to 4.2.9, 4.3, 4.4, Figure 4-1): a 5-byte header
  (reserved bit, payload preamble, null frame, sync frame and startup frame
  indicators, an 11-bit frame ID, a 7-bit payload length in two-byte words,
  an 11-bit header CRC, a 6-bit cycle count), 0 to 254 payload bytes, a
  24-bit frame CRC; every field and byte most significant bit first.
* Header CRC (4.2.8, 4.5.1, 4.5.2, Table A-1): polynomial 0x385, initial
  value 0x01A, 11 bits, over the sync and startup indicators, the frame ID
  and the payload length (20 bits). The transmitter does NOT compute it:
  "the CC shall be configured with the appropriate header CRC for a given
  frame by the host" (4.5.2); the receiver checks it.
* Frame CRC (4.4, 4.5.1, 4.5.3, Table A-1): polynomial 0x5D6DCB, 24 bits,
  initial value 0xFEDCBA on channel A and 0xABCDEF on channel B, over the
  header and payload from the reserved bit on, no final inversion.
* Decoding (3.2.2, 3.2.3, 3.2.6.3, Table A-1): the receiver samples RxD
  cSamplesPerBit = 8 times a bit, votes over the last cVotingSamples = 5,
  strobes at sample cStrobeOffset = 5, and resets its sample counter on the
  voted falling edge between the two bits of every BSS (and after the TSS's
  HIGH bits); one or three HIGH bits after the TSS are accepted. Channel
  idle is cChannelIdleDelimiter = 11 HIGH bits (3.2.4). The bit time at
  2.5 Mbit/s is 400 ns (gdBit = cSamplesPerBit * gdSampleClockPeriod,
  B.4, with a 50 ns sample clock period; derived).
* Check values from the RevEng CRC catalogue (reveng.sourceforge.io,
  read 2026-12-23): CRC-11/FLEXRAY check 0x5A3, CRC-24/FLEXRAY-A check
  0x7979BD, CRC-24/FLEXRAY-B check 0x1F23B8, and the catalogue's five
  channel-A codewords, whole frames it quotes from the FlexRay Protocol
  Conformance Test Specification 3.0.1, section 2.7.5 (:data:`CODEWORDS_A`;
  that document itself was not read).

Not modelled (not in the firmware either): startup, wakeup, clock
synchronisation, the schedule (static and dynamic segments, the DTS),
symbols (CAS/MTS, WUS) and the electrical physical layer.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from .bench import Drive, Model, PinSpec, pad_of
from .irig import EdgeRecorder, Wire                     # noqa: F401 (re-exported)

HCRC_POLY, HCRC_INIT, HCRC_BITS = 0x385, 0x01A, 11      # Table A-1
FCRC_POLY, FCRC_BITS = 0x5D6DCB, 24                     # Table A-1
FCRC_INIT = {"A": 0xFEDCBA, "B": 0xABCDEF}              # Table A-1, 4.4
SAMPLES_PER_BIT, VOTING, STROBE = 8, 5, 5               # Table A-1
IDLE_BITS = 11                                          # cChannelIdleDelimiter
TSS_MIN, TSS_MAX = 3, 15                                # gdTSSTransmitter, Table B-1
PAYLOAD_WORDS_MAX = 127                                 # cPayloadLengthMax
BIT_RATE = 2.5e6                                        # the slowest rate

#: The RevEng catalogue's CRC-24/FLEXRAY-A codewords (whole frames, header,
#: payload and frame CRC), from the Conformance Test Specification 3.0.1.
CODEWORDS_A = (
    "18020209880000F339C1",
    "600A0248C80102646D70",
    "205606C848102030405060474380",
    "202E06C84810203040506096C9D1",
    "201A06C848102030405060B072EB",
)


def crc(bits: Sequence[int], width: int, poly: int, init: int) -> int:
    """4.5.1's algorithm: MSB-first shift register, no reflection, no final
    XOR."""
    top = 1 << (width - 1)
    mask = (1 << width) - 1
    reg = init
    for b in bits:
        fb = (1 if reg & top else 0) ^ (b & 1)
        reg = (reg << 1) & mask
        if fb:
            reg ^= poly
    return reg


def byte_bits(data: Sequence[int]) -> List[int]:
    """Bytes as bits, most significant first."""
    return [(b >> (7 - i)) & 1 for b in data for i in range(8)]


def header_crc(sync: int, startup: int, frame_id: int, length: int) -> int:
    """4.5.2: the 20 bits sync, startup, ID[10:0], length[6:0]."""
    bits = [sync & 1, startup & 1]
    bits += [(frame_id >> (10 - i)) & 1 for i in range(11)]
    bits += [(length >> (6 - i)) & 1 for i in range(7)]
    return crc(bits, HCRC_BITS, HCRC_POLY, HCRC_INIT)


def frame_crc(data: Sequence[int], channel: str = "A") -> int:
    """4.5.3 over the header and payload bytes."""
    return crc(byte_bits(data), FCRC_BITS, FCRC_POLY, FCRC_INIT[channel])


def header(frame_id: int, length: int, cycle: int, *, reserved: int = 0,
           ppi: int = 0, nfi: int = 1, sync: int = 0, startup: int = 0,
           hcrc: Optional[int] = None) -> List[int]:
    """The 5 header bytes of Figure 4-1. ``hcrc`` defaults to the right one
    (the host's offline value, 4.5.2)."""
    if hcrc is None:
        hcrc = header_crc(sync, startup, frame_id, length)
    v = (reserved & 1) << 39 | (ppi & 1) << 38 | (nfi & 1) << 37
    v |= (sync & 1) << 36 | (startup & 1) << 35 | (frame_id & 0x7FF) << 24
    v |= (length & 0x7F) << 17 | (hcrc & 0x7FF) << 6 | (cycle & 0x3F)
    return [(v >> (32 - 8 * i)) & 0xFF for i in range(5)]


def frame(frame_id: int, payload: Sequence[int], cycle: int = 0,
          channel: str = "A", **kw) -> List[int]:
    """Header, payload and frame CRC as bytes. ``payload`` has an even
    number of bytes (4.3)."""
    assert len(payload) % 2 == 0 and len(payload) <= 2 * PAYLOAD_WORDS_MAX
    data = header(frame_id, len(payload) // 2, cycle, **kw) + list(payload)
    c = frame_crc(data, channel)
    return data + [(c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF]


def fields(data: Sequence[int]) -> Dict[str, int]:
    """The header fields of a frame's first five bytes."""
    v = 0
    for b in data[:5]:
        v = v << 8 | b
    return {"reserved": v >> 39 & 1, "ppi": v >> 38 & 1, "nfi": v >> 37 & 1,
            "sync": v >> 36 & 1, "startup": v >> 35 & 1,
            "frame_id": v >> 24 & 0x7FF, "length": v >> 17 & 0x7F,
            "hcrc": v >> 6 & 0x7FF, "cycle": v & 0x3F}


def coded_bits(data: Sequence[int], tss: int = TSS_MIN) -> List[int]:
    """3.2.1.1.6: TSS, FSS, an extended byte sequence for every byte (frame
    CRC included), FES. The TxD levels, one a bit."""
    bits = [0] * tss + [1]
    for b in data:
        bits += [1, 0] + byte_bits([b])
    return bits + [0, 1]


# ------------------------------------------------------- the 3.2 decoder
def sample(edges: Sequence[Tuple[int, int]], start: float, period: float,
           count: int, idle: int = 1) -> List[int]:
    """The level of a recorded pin (``EdgeRecorder.edges``) at ``start +
    n * period`` for ``n`` in ``0 .. count - 1``: a receiver's sample
    clock."""
    out, level, i = [], idle, 0
    for n in range(count):
        t = start + n * period
        while i < len(edges) and edges[i][0] <= t:
            level = edges[i][1]
            i += 1
        out.append(level)
    return out


class Decoder:
    """The specification's receiver, fed one RxD sample at a time (8 a bit).

    Majority over the last 5 samples (3.2.2); a cyclic sample counter that
    strobes at 5 and is set to 2 for the sample after an enabled voted
    falling edge (3.2.3); bit synchronisation enabled by every HIGH strobe
    except the data bits of a byte (3.2.3). Frame decoding (3.2.4, 3.2.6):
    idle after 11 HIGH bits, a TSS of 1 to ``tss_max`` + 1 LOW bits, 1 to 3
    HIGH bits (the FSS and the BSS's HIGH bit, 3.2.6.3), then the BSS's LOW
    bit and 8 data bits, then either a BSS (HIGH, LOW: another byte) or the
    FES (LOW, HIGH). ``bytes`` are the bytes decoded; ``result`` is None
    while decoding, then "ok", "length" (the FES not after 8 + 2 * length
    bytes) or the element that was wrong ("tss", "fss", "bss", "fes")."""

    def __init__(self, tss_max: int = TSS_MAX) -> None:
        self.tss_max = tss_max
        self.win = [1] * VOTING
        self.voted, self.counter, self.sync_en = 1, 1, True
        self.state, self.count = "active", 0
        self.bytes: List[int] = []
        self.result: Optional[str] = None
        self.cur = 0

    def feed(self, samples: Sequence[int]) -> "Decoder":
        for s in samples:
            self.win = self.win[1:] + [s & 1]
            new = 1 if sum(self.win) > VOTING // 2 else 0
            fell = self.voted == 1 and new == 0
            self.voted = new
            if fell and self.sync_en:
                self.counter, self.sync_en = 1, False
                continue
            self.counter = self.counter % SAMPLES_PER_BIT + 1
            if self.counter == STROBE:
                self._bit(self.voted)
                if self.voted and self.state != "data":
                    self.sync_en = True
        return self

    def _end(self, why: str) -> None:
        if self.result is None:
            self.result = why
        self.state, self.count = "active", 0

    def _bit(self, b: int) -> None:
        st = self.state
        if st == "active":                          # 3.2.4: wait for idle
            self.count = self.count + 1 if b else 0
            if self.count >= IDLE_BITS:
                self.state = "idle"
        elif st == "idle":
            if not b and self.result is None:
                self.state, self.count = "tss", 1
        elif st == "tss":
            if b:
                self.state, self.count = "high", 1
            else:
                self.count += 1
                if self.count > self.tss_max + 1:
                    self._end("tss")
        elif st == "high":
            if b:
                self.count += 1
                if self.count > 3:
                    self._end("fss")
            else:                                   # the BSS's LOW bit after 1 to 3 HIGH
                self.state, self.count, self.cur = "data", 0, 0
        elif st == "data":
            self.cur = self.cur << 1 | b
            self.count += 1
            if self.count == 8:
                self.bytes.append(self.cur)
                self.state = "sep1"
        elif st == "sep1":
            self.state = "bss2" if b else "fes2"
        elif st == "bss2":
            if b:
                self._end("bss")
            else:
                self.state, self.count, self.cur = "data", 0, 0
        elif st == "fes2":
            if not b:
                self._end("fes")
                return
            n = len(self.bytes)
            want = 8 + 2 * fields(self.bytes)["length"] if n >= 5 else -1
            self._end("ok" if n == want else "length")


def decode(samples: Sequence[int], tss_max: int = TSS_MAX) -> Tuple[List[int], Optional[str]]:
    """Run :class:`Decoder` over ``samples``; the first frame's bytes and
    result."""
    d = Decoder(tss_max).feed(samples)
    return d.bytes, d.result


# ----------------------------------------------------------- the line
class LineSource(Model):
    """Drives RxD: idle HIGH, :meth:`send` queues levels at ``bit`` clocks a
    bit (a float; edges rounded from the burst's start, so no drift).
    ``changes`` may be given directly (glitches). :attr:`free_at` is the
    cycle after the last bit."""

    def __init__(self, pin: PinSpec) -> None:
        self.pad = pad_of(pin)
        self.level = 1
        self.free_at = 0
        self.changes: List[Tuple[int, int]] = []

    def send(self, bits: Sequence[int], bit: float, at: int) -> int:
        start = max(int(at), self.free_at)
        level = self.changes[-1][1] if self.changes else self.level
        for n, lv in enumerate(list(bits) + [1]):
            if lv != level:
                self.changes.append((start + int(round(n * bit)), lv))
                level = lv
        self.free_at = start + int(round(len(bits) * bit))
        return start

    def drive(self, drive: Drive, cycle: int) -> None:
        changes = self.changes
        while changes and changes[0][0] <= cycle:
            self.level = changes.pop(0)[1]
        drive.set(self.pad, self.level)


# ------------------------------------------- the programs' host words
# Defined here for the firmware's interface, not by the specification.
HCRC_ERR, FCRC_ERR, CODE_ERR, LEN_ERR = 1, 2, 4, 8      # status bits


def pack(data: Sequence[int]) -> List[int]:
    """Bytes two to a word, the first in 15:8; an odd last byte in 15:8."""
    data = list(data) + ([0] if len(data) % 2 else [])
    return [data[i] << 8 | data[i + 1] for i in range(0, len(data), 2)]


def tx_words(data: Sequence[int]) -> List[int]:
    """What the host pushes to flexray_tx for one frame: the header and the
    payload bytes (header CRC included, the host's offline value), two to a
    word; the last word's low byte is ignored (the frame CRC goes there)."""
    assert len(data) % 2 == 1                       # 5 + 2 * length
    return pack(data)


def report(line: Sequence[int], result: str, channel: str = "A") -> List[int]:
    """What flexray_rx pushes for a frame the line carried: the status word
    ``n << 8 | flags`` then n words, the bytes decoded two to a word (frame
    CRC included). ``line`` and ``result`` are :func:`decode`'s. Both CRCs
    are checked only when the frame ended with its FES in place ("ok")."""
    flags = 0
    if result == "length":
        flags = LEN_ERR
    elif result != "ok":
        flags = CODE_ERR
    else:
        f = fields(line)
        if header_crc(f["sync"], f["startup"], f["frame_id"], f["length"]) != f["hcrc"]:
            flags |= HCRC_ERR
        if frame_crc(line[:-3], channel) != (line[-3] << 16 | line[-2] << 8 | line[-1]):
            flags |= FCRC_ERR
    words = pack(line)
    return [len(words) << 8 | flags] + words
