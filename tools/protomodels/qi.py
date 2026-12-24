"""Qi wireless power: the power receiver's load-modulation packets, at baseband.

A Qi power receiver (PRx) talks to the power transmitter (PTx) by switching
a load on and off ("backscatter" or load modulation); the PTx sees the coil
current or voltage step between a HI and a LO state and demodulates it. This
model works on the logic-level modulator control signal (1 = modulator on),
which is what ``firmware/qi_rx_tx.loom`` drives on a pin and what
``firmware/qi_decode.loom`` reads back as a demodulated input.

Written on 2026-12-24 from the specification, never from the firmware.

Sources (copies read on 2026-12-24):

[CPL]  Wireless Power Consortium, "Qi Specification, Communications Physical
       Layer", version 1.3, January 2021 (free from wirelesspowerconsortium.com).
       Section 2.1 and Table 4: two states, HI and LO; transition time tT at
       most 100 us; a state is stable for at least tS = 150 us.
       Section 2.2: differential bi-phase coding, each bit aligned to a full
       period tCLK of an internal clock fCLK = (2 +- 4 %) kHz; a ONE has two
       transitions (at the clock's rising and falling edges), a ZERO one (at
       the rising edge).
       Section 2.3: 11-bit asynchronous byte: start bit ZERO, 8 data bits LSB
       first, odd parity (the parity bit is ONE when the data byte has an
       even number of ONEs), stop bit ONE.
       Section 2.4: a packet is a preamble of 11 to 25 ONE bits, a header
       byte, a message, a checksum byte; the PTx needs at least 4 preamble
       bits followed by a start bit, no parity error, the stop bit of the
       checksum byte and a consistent checksum.
       Section 2.4.1 and Table 5: the message size follows from the header.
       Section 2.4.3: checksum C = H xor B0 xor ... xor Blast.
       Section 2.4.4: start and stop bits of each byte must be correct too.
       Section 2.4.5 and Figure 6: the packet starts at the edge that starts
       the first start bit and ends at the edge in the middle of the final
       stop bit; after a packet with an odd number of bytes the modulator
       switching off adds one more edge, which is not part of the packet.
[P12]  Wireless Power Consortium, "The Qi Wireless Power Transfer System,
       Parts 1 and 2: Interface Definitions, Power Class 0 Specification",
       version 1.2.3. Table 26 (packet types, PRx to PTx): 0x01 Signal
       Strength (1 byte), 0x02 End Power Transfer (1), 0x03 Control Error (1),
       0x04 8-bit Received Power (1), 0x31 24-bit Received Power (3),
       0x51 Configuration (5), 0x71 Identification (7). Table 30: the Control
       Error Value is a two's complement signed byte, -128..+127.
       Table 17: tsilent, minimum 6.0 ms (target 7 ms), between packets.
       Table 23: tinterval between Control Error packets, target 250 ms,
       maximum 350 ms (and an average of at most 260 ms, 5.1.3.6);
       treceived between Received Power packets, target 1500 ms, maximum
       4000 ms.

Not checked: nothing in this module is taken from memory; the electrical
modulation depth (15 mA / 200 mV, [CPL] 2.1) is outside a logic-level
model and is not modelled. Where the modulator switches off after the
final stop bit is not fixed by [CPL]; this model (and the firmware) switch
it off at the end of the final stop bit, one half-bit after the packet's
reference end, which puts the extra edge of an odd-length packet there.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of
from tools.protomodels.em4100 import EdgeLog, Wire  # noqa: F401  (shared bench models)

# ------------------------------------------------------------- constants
F_CLK = 2000.0                  # Hz, [CPL] 2.2
F_TOL = 0.04                    # +- 4 %, [CPL] 2.2
T_CLK_US = 1e6 / F_CLK          # 500 us, one bit
HALF_US = T_CLK_US / 2          # 250 us, half a bit
T_T_MAX_US = 100.0              # transition time, [CPL] Table 4
T_S_MIN_US = 150.0              # stable time, [CPL] Table 4
PREAMBLE_MIN, PREAMBLE_MAX = 11, 25     # [CPL] 2.4
PTX_PREAMBLE_MIN = 4            # bits the PTx needs before the start bit, [CPL] 2.4
T_SILENT_MIN_MS = 6.0           # [P12] Table 17 (target 7)
T_INTERVAL_TARGET_MS, T_INTERVAL_MAX_MS = 250.0, 350.0     # [P12] Table 23
T_RECEIVED_TARGET_MS, T_RECEIVED_MAX_MS = 1500.0, 4000.0   # [P12] Table 23

SIGNAL_STRENGTH = 0x01          # [P12] Table 26
END_POWER_TRANSFER = 0x02
CONTROL_ERROR = 0x03
RECEIVED_POWER_8 = 0x04
RECEIVED_POWER_24 = 0x31
CONFIGURATION = 0x51
IDENTIFICATION = 0x71


def message_size(header: int) -> int:
    """Bytes in the message after ``header``, [CPL] Table 5 (truncated)."""
    h = header & 0xFF
    if h < 0x20:
        return 1
    if h < 0x80:
        return 2 + (h - 32) // 16
    if h < 0xE0:
        return 8 + (h - 128) // 8
    return 20 + (h - 224) // 4


def checksum(header: int, message: Sequence[int]) -> int:
    """[CPL] 2.4.3: the XOR of the header and every message byte."""
    c = header & 0xFF
    for b in message:
        c ^= b & 0xFF
    return c


def parity_bit(byte: int) -> int:
    """Odd parity, [CPL] 2.3: 1 when the byte has an even number of ONEs."""
    return 1 - (bin(byte & 0xFF).count("1") & 1)


def byte_bits(byte: int, parity: Optional[int] = None) -> List[int]:
    """The 11 bits of one byte in the order sent, [CPL] 2.3: start 0, data
    LSB first, parity, stop 1. ``parity`` overrides the parity bit (to make
    a parity error)."""
    p = parity_bit(byte) if parity is None else parity
    return [0] + [(byte >> i) & 1 for i in range(8)] + [p, 1]


def packet_bytes(header: int, message: Sequence[int],
                 check: Optional[int] = None) -> List[int]:
    """Header, message, checksum. ``check`` overrides the checksum byte."""
    message = [b & 0xFF for b in message]
    if len(message) != message_size(header):
        raise ValueError("header 0x%02X takes %d message bytes, not %d"
                         % (header, message_size(header), len(message)))
    c = checksum(header, message) if check is None else check & 0xFF
    return [header & 0xFF] + message + [c]


def packet_bits(preamble: int, header: int, message: Sequence[int],
                check: Optional[int] = None,
                bad_parity: Optional[int] = None) -> List[int]:
    """Every bit of a packet in the order sent. ``bad_parity`` is the index
    of a byte (0 = header) sent with its parity bit inverted."""
    bits = [1] * preamble
    for i, b in enumerate(packet_bytes(header, message, check)):
        p = None if i != bad_parity else 1 - parity_bit(b)
        bits += byte_bits(b, p)
    return bits


# ------------------------------------------------------------ the line
def line_edges(bits: Sequence[int]) -> List[Tuple[int, int]]:
    """The modulator signal of ``bits`` as ``[(half-bit index, new level)]``
    from an idle-off (0) line, [CPL] 2.2: a transition at the start of every
    bit and one in its middle for a ONE; then off at the end of the last
    bit, which is an edge only after an odd number of bytes ([CPL] 2.4.5)."""
    level, edges = 0, []
    for i, b in enumerate(bits):
        level ^= 1
        edges.append((2 * i, level))
        if b:
            level ^= 1
            edges.append((2 * i + 1, level))
    if level:
        edges.append((2 * len(bits), 0))
    return edges


def decode_edges(edges: Sequence[Tuple[int, int]], half: float) -> List[dict]:
    """A power transmitter's reading of a modulator signal, [CPL] 2.2-2.4.4.

    ``edges`` are ``(time, level)`` in any unit, ``half`` the nominal half
    bit in that unit. An interval near one half is short, near two halves
    long; anything longer is silence and ends a packet. A run of short
    intervals is the preamble; the first long one is the start bit (it
    begins on a bit boundary). From there each bit is a long interval (a
    ZERO) or two short ones (a ONE; the second may be missing at the very
    end, the final stop bit). Returns one dict per packet found: ``pre``
    (preamble bits seen), ``bytes``, ``header``, ``message``, ``ok`` and
    ``error`` (None, "short preamble", "start", "parity", "stop",
    "violation", "truncated" or "checksum")."""
    times = [t for t, _ in edges]
    out: List[dict] = []
    i, n = 0, len(times)

    def kind(a: int) -> str:
        if a + 1 >= n:
            return "end"
        d = (times[a + 1] - times[a]) / half
        if 0.5 <= d < 1.5:
            return "S"
        if 1.5 <= d < 2.5:
            return "L"
        return "end"

    while i < n:
        shorts = 0
        while kind(i) == "S":           # the preamble: ONEs
            shorts += 1
            i += 1
        if kind(i) != "L":
            i += 1
            continue
        pkt = {"pre": shorts // 2, "bytes": [], "header": None,
               "message": None, "ok": False, "error": None}
        bits: List[int] = []
        want: Optional[int] = None      # total bytes, once the header is in
        while True:
            k = kind(i)
            if k == "L":
                bits.append(0)
                i += 1
            elif k == "S":
                i += 1
                k2 = kind(i)
                if k2 == "S":
                    bits.append(1)
                    i += 1
                elif k2 == "end":
                    bits.append(1)      # the last bit's boundary is not marked
                else:
                    pkt["error"] = "violation"
                    break
            else:
                pkt["error"] = "truncated"
                break
            if len(bits) == 11:
                b = bits
                bits = []
                val = sum(b[1 + j] << j for j in range(8))
                if b[0] != 0:
                    pkt["error"] = "start"
                elif b[9] != parity_bit(val):
                    pkt["error"] = "parity"
                elif b[10] != 1:
                    pkt["error"] = "stop"
                if pkt["error"]:
                    break
                pkt["bytes"].append(val)
                if want is None:
                    want = message_size(val) + 2
                if len(pkt["bytes"]) == want:
                    break
            if kind(i) == "end" and bits == [] and i < n and want is not None:
                pkt["error"] = "truncated"
                break
        by = pkt["bytes"]
        if by:
            pkt["header"] = by[0]
            pkt["message"] = by[1:-1] if len(by) >= 2 else []
        if pkt["error"] is None:
            if pkt["pre"] < PTX_PREAMBLE_MIN:
                pkt["error"] = "short preamble"
            elif checksum(by[0], by[1:-1]) != by[-1]:
                pkt["error"] = "checksum"
            else:
                pkt["ok"] = True
        out.append(pkt)
        # skip to the silence after this packet
        while i < n and kind(i) != "end":
            i += 1
        i += 1
    return out


# ------------------------------------------------------------ host words
RAW_CHECK = 1 << 5              # command flag: the host gives the checksum


def tx_command(preamble: int, header: int, message: Sequence[int],
               repeats: int = 1, gap: int = 0,
               check: Optional[int] = None) -> List[int]:
    """Host words for ``qi_rx_tx.loom``: the command (bits 4:0 preamble
    bits, bit 5 RAW_CHECK, bits 11:8 repeats, 0 taken as 1), the gap in
    half-bit ticks from the end of one repetition's last bit to the next
    preamble, the header, the message bytes, and with RAW_CHECK the
    checksum byte to send in place of the computed one."""
    if len(message) != message_size(header):
        raise ValueError("message length does not match the header")
    cmd = (preamble & 31) | ((repeats & 15) << 8)
    words = [cmd | (RAW_CHECK if check is not None else 0), gap & 0xFFFF,
             header & 0xFF] + [b & 0xFF for b in message]
    if check is not None:
        words.append(check & 0xFF)
    return words


def control_error(value: int) -> Tuple[int, List[int]]:
    """[P12] Table 30: header 0x03, the signed value as one byte."""
    if not -128 <= value <= 127:
        raise ValueError("control error out of -128..127")
    return CONTROL_ERROR, [value & 0xFF]


def received_power_8(value: int) -> Tuple[int, List[int]]:
    """[P12] Table 31: header 0x04, the unsigned value."""
    return RECEIVED_POWER_8, [value & 0xFF]


# ------------------------------------------------------------ bench models
class QiLine(Model):
    """A power receiver's modulator signal, demodulated, on a chip input:
    plays ``packets`` (lists of bits, as :func:`packet_bits` gives them)
    one after the other from cycle ``start``, ``half`` clocks a half-bit
    (any float: a rate off nominal is how a test checks the tolerance),
    with ``gap`` half-bits from one packet's last bit to the next one's
    first edge. Low before, between and after the packets, as
    :func:`line_edges` says. ``edges`` holds ``(cycle, level)`` as played."""

    def __init__(self, pin: PinSpec, packets: Sequence[Sequence[int]],
                 half: float, start: int, gap: int = 40) -> None:
        self.pad = pad_of(pin)
        sched: List[Tuple[int, int]] = []
        base = 0
        for bits in packets:
            sched += [(base + h, v) for h, v in line_edges(bits)]
            base += 2 * len(bits) + gap
        self.sched = [(start + int(round(h * half)), v) for h, v in sched]
        self.end = start + int(round(base * half))
        self.edges: List[Tuple[int, int]] = []
        self._i = 0
        self.level = 0

    def drive(self, drive: Drive, cycle: int) -> None:
        while self._i < len(self.sched) and self.sched[self._i][0] <= cycle:
            self.level = self.sched[self._i][1]
            self.edges.append((cycle, self.level))
            self._i += 1
        drive.set(self.pad, self.level)


# Report of qi_decode.loom: a status word, then the bytes received whole.
ST_PARITY, ST_FRAMING, ST_CHECKSUM, ST_TRUNCATED = 1 << 8, 1 << 9, 1 << 10, 1 << 11


def dec_report(pkt: dict) -> List[int]:
    """The words ``qi_decode.loom`` pushes for a packet as
    :func:`decode_edges` reads it: status (bits 7:0 the bytes received
    whole, then the error flags), then those bytes. A packet that broke
    off counts as truncated; reception stops at the first error."""
    flags = {None: 0, "parity": ST_PARITY, "start": ST_FRAMING,
             "stop": ST_FRAMING, "checksum": ST_CHECKSUM,
             "violation": ST_TRUNCATED, "truncated": ST_TRUNCATED}[pkt["error"]]
    by = list(pkt["bytes"])
    return [flags | len(by)] + by
