"""Z-Wave frames at baseband (ITU-T G.9959, data rates R1 and R2): the
reference for ``firmware/zwave_tx.loom`` and ``firmware/zwave_rx.loom``.

Written from the specification, not from the firmware. Every constant
below names the clause it was read from in

  [G9959] Recommendation ITU-T G.9959 (01/2015), "Short range narrow-band
          digital radiocommunication transceivers - PHY, MAC, SAR and LLC
          layer specifications", the edition in force, free from itu.int
          (T-REC-G.9959-201501-I, English PDF). Clauses read: 7.1.2.2
          (Table 7-2), 7.1.2.4 (Tables 7-4, 7-5, 7-6), 7.1.2.5.8 and
          7.1.2.5.9, 7.1.3 (bit order), 7.1.3.2 (Figures 7-5, 7-6, Table
          7-10), 7.1.3.3 (Table 7-11), 7.1.3.5 (Figure 7-7), Table 7-27,
          8.1.3 (Figure 8-5), 8.1.3.1 to 8.1.3.8 (Figure 8-11, Tables 8-13
          to 8-15), Table 8-18.

and checked against an open implementation:

  [WAVINGZ] waving-z, github.com/baol/waving-z, branch master, read
          2026-12-20: ``wavingz.h`` lines 91-93 (the checksum: XOR from
          0xFF), 166-184 (preamble 0x55, SOF 0xF0), 204 (MSB first), 244
          (the FCS covers every octet before it); ``wave-out.cpp`` lines
          59-68 (the example frame of :data:`WAVINGZ_FRAME`).

There is no Z-Wave decoder in rtl_433 and no Z-Wave capture in
rtl_433_tests (their source listings, read 2026-12-20), so the only frame
from a source is the waving-z example: a frame a Z-Wave tool prints as a
valid Switch Binary Set, not an over-the-air capture.

Baseband. The pins carry the logical bit waveform of [G9959] Figures 7-5
and 7-6, a 1 high: what goes into or comes out of the data line of an FSK
radio module. Which FSK tone a level becomes (Tables 7-5, 7-6) is the
radio's business; a module that inverts its data line needs the pin
inverted.

Figures not checked against a second document: the 27 ppm rate accuracy
(Table 7-2) and the 1 ms turnaround times (Table 7-27) are read from
[G9959] only. The EOF level (8 symbols with no transition, 7.1.3.5) is
drawn low in Figure 7-7 after a data bit 1; the text says only "without
transition", so this model sends it low after any last bit (the reading
the figure shows).
"""

from __future__ import annotations

import re
from functools import reduce
from typing import Dict, List, Optional, Sequence, Tuple

# Pin-level helpers shared with the other baseband radio models.
from tools.protomodels.somfy import EdgeLog, Player, Wire  # noqa: F401

R1_BPS = 9600                   # [G9959] Table 7-2: 9.6 kbit/s, 19.2 kbaud
R2_BPS = 40000                  # Table 7-2: 40 kbit/s, 40 kbaud
RATE_PPM = 27                   # Table 7-2: data rate accuracy, both rates
R1_BAUD = 2 * R1_BPS            # Manchester: two symbols a bit (7.1.2.4)
PREAMBLE_OCTET = 0x55           # 7.1.3.2: bytes of "01010101"
MIN_PREAMBLE = 10               # Table 7-10: singlecast R1 and R2, configs 1, 2
SOF = 0xF0                      # 7.1.3.3, Table 7-11: 1111 0000
EOF_SYMBOLS = 8                 # 7.1.3.5: 8 Manchester violations, R1 only
MAX_PSDU = 64                   # Table 7-27: aPhyMaxFrameSizeR1 and R2
MAX_MSDU = 54                   # Table 8-18: aMacMaxMSDUSizeR1 and R2
HEADER = 9                      # Figure 8-5: HomeID 4, Src 1, FC 2, Length 1, Dst 1
MIN_LEN = HEADER + 1            # the header and the 1-octet FCS, no payload
TURNAROUND_US = 1000            # Table 7-27: TX-to-RX max, RX-to-TX min
SINGLECAST, MULTICAST, ACK = 1, 2, 3    # Table 8-14, header type
BROADCAST = 0xFF                # Table 8-15

#: [WAVINGZ] wave-out.cpp lines 59-68: HomeID 0xD6B26208, source 1, frame
#: control 0x410F, length 13, destination 3, Switch Binary (0x25) Set
#: (0x01) 0xFF. The help text lists the last octet, 0x6B, as payload and
#: says the FCS is added automatically, but 0x6B is the [G9959] 8.1.3.8
#: FCS of the twelve octets before it and the length field (13) counts it,
#: so the thirteen octets are one whole MPDU.
WAVINGZ_FRAME = bytes.fromhex("d6b2620801410f0d032501ff6b")


def checksum(octets: Sequence[int]) -> int:
    """[G9959] 8.1.3.8 GenerateCheckSum: CheckSum = 0xFF, then XOR every
    octet from the HomeID to the end of the data payload."""
    return reduce(lambda acc, b: acc ^ (b & 0xFF), octets, 0xFF)


def frame_control(header_type: int = SINGLECAST, *, ack: bool = False,
                  low_power: bool = False, speed_modified: bool = False,
                  routed: bool = False, seq: int = 1, beam: int = 0) -> Tuple[int, int]:
    """The two frame-control octets of [G9959] Figure 8-11 (channel
    configurations 1, 2): octet 5 = Routed, ACK Req, Low power, Speed
    modified, header type[3:0]; octet 6 = reserved, beaming info[6:5],
    reserved, sequence number[3:0]."""
    fc0 = (routed << 7 | ack << 6 | low_power << 5 | speed_modified << 4
           | (header_type & 0xF))
    fc1 = (beam & 3) << 5 | (seq & 0xF)
    return fc0, fc1


def mpdu(home_id: int, src: int, dst: int, payload: Sequence[int],
         fc: Tuple[int, int] = (0x41, 0x01)) -> bytes:
    """A singlecast MPDU (Figure 8-5): HomeID MSB first (Figure 8-9), the
    source, frame control, the length of the whole MPDU (8.1.3.4), the
    destination, the payload and the FCS."""
    if len(payload) > MAX_MSDU:
        raise ValueError("payload longer than aMacMaxMSDUSize (Table 8-18)")
    head = list(home_id.to_bytes(4, "big")) + [src, fc[0], fc[1],
                                               HEADER + len(payload) + 1, dst]
    body = head + [b & 0xFF for b in payload]
    return bytes(body + [checksum(body)])


def parse(frame: Sequence[int]) -> Dict[str, object]:
    """The fields of an MPDU and whether its length and FCS are good."""
    f = bytes(frame)
    length = f[7] if len(f) > 7 else 0
    ok_len = MIN_LEN <= length <= MAX_PSDU and len(f) >= length
    return {
        "home_id": int.from_bytes(f[0:4], "big"), "src": f[4],
        "fc": (f[5], f[6]), "header_type": f[5] & 0xF, "ack": f[5] >> 6 & 1,
        "seq": f[6] & 0xF, "length": length, "dst": f[8] if len(f) > 8 else None,
        "payload": f[9:length - 1] if ok_len else b"",
        "length_ok": ok_len,
        "fcs_ok": ok_len and checksum(f[:length - 1]) == f[length - 1],
    }


def octet_bits(octets: Sequence[int]) -> List[int]:
    """MSB first ([G9959] 7.1.3, 8.1.3: bit 7 is the leftmost, sent first)."""
    return [(b >> (7 - i)) & 1 for b in octets for i in range(8)]


def ppdu_bits(frame: Sequence[int], preamble: int = MIN_PREAMBLE) -> List[int]:
    """Preamble, SOF and the MPDU as bits (Figure 7-4)."""
    return octet_bits([PREAMBLE_OCTET] * preamble + [SOF] + list(frame))


def symbols(bits: Sequence[int], rate: str) -> List[int]:
    """Line levels, one per symbol. R2: NRZ, the bit itself (7.1.2.4,
    Figure 7-6). R1: Manchester as Figures 7-5 and 7-7 draw it, a 1 high
    then low, a 0 low then high, then the EOF: 8 bit times with no
    transition, sent low (see the module docstring)."""
    if rate == "R2":
        return list(bits)
    out: List[int] = []
    for b in bits:
        out += [b, 1 - b]
    return out + [0] * (2 * EOF_SYMBOLS)


def symbol_us(rate: str) -> float:
    return 1e6 / (R2_BPS if rate == "R2" else R1_BAUD)


def pulses(levels: Sequence[int], sym_us: float) -> List[Tuple[int, float]]:
    """Merge equal neighbouring symbols into ``(level, us)`` pulses."""
    out: List[Tuple[int, float]] = []
    for lv in levels:
        if out and out[-1][0] == lv:
            out[-1] = (lv, out[-1][1] + sym_us)
        else:
            out.append((lv, sym_us))
    return out


def frame_pulses(frame: Sequence[int], rate: str = "R2",
                 preamble: int = MIN_PREAMBLE, *, scale: float = 1.0) -> List[Tuple[int, float]]:
    """A whole PPDU as pulses at ``rate``, symbol times multiplied by
    ``scale`` (an off-rate transmitter)."""
    return pulses(symbols(ppdu_bits(frame, preamble), rate), symbol_us(rate) * scale)


def symbols_of_pulses(got: Sequence[Tuple[int, float]], sym_us: float) -> str:
    """The symbol string a slicer at ``sym_us`` reads from pulses."""
    return "".join(str(lv) * max(1, int(round(us / sym_us))) for lv, us in got)


def _bits(text: str) -> str:
    return "".join(format(b, "08b") for b in bytes.fromhex(text))


def decode(sym: str, rate: str = "R2") -> Optional[bytes]:
    """The first MPDU in a symbol string: the last preamble octet and the
    SOF, then octets MSB first up to the length field's count. R1 symbol
    pairs "10" = 1, "01" = 0 (Figure 7-5); a violation inside the MPDU
    gives None. None too when no SOF is found or the length is outside
    MIN_LEN..MAX_PSDU (8.1.3.4: a receiver takes no more)."""
    sync = _bits("55f0")
    if rate == "R1":
        sync = "".join("10" if c == "1" else "01" for c in sync)
    m = re.search(sync, sym)
    if m is None:
        return None
    data = sym[m.end():]
    if rate == "R1":
        pairs = [data[i:i + 2] for i in range(0, len(data) - 1, 2)]
        bits = ""
        for p in pairs:
            if p not in ("10", "01"):
                break
            bits += "1" if p == "10" else "0"
        data = bits
    octets = [int(data[i:i + 8], 2) for i in range(0, len(data) - 7, 8)]
    if len(octets) < 8 or not MIN_LEN <= octets[7] <= MAX_PSDU:
        return None
    if len(octets) < octets[7]:
        return None
    return bytes(octets[:octets[7]])
