"""Philips RC-MM infrared reference model, for firmware/rcmm_tx.loom and rcmm_rx.loom.

Philips's RC-MM specification is not public. This model is written from
three open sources, read on 2026-12-28, not from the firmware:

* San Bergmans, "Philips RC-MM Protocol", SB-Projects
  (www.sbprojects.net/knowledge/ir/rcmm.php): a 36 kHz carrier, duty 1:3 or
  1:4; a header mark of 416.7 us (15 carrier periods) and a header space of
  277.8 us (10 periods); every 2-bit symbol a mark of 166.7 us (6 periods)
  followed by a space of 277.8, 444.4, 611.1 or 777.8 us (10, 16, 22 or 28
  periods) for 00, 01, 10, 11; data most significant bit first. A 12-bit
  message is 2 mode bits (00 extended, 01 mouse, 10 keyboard, 11 game pad),
  2 address bits and 8 data bits; a 24-bit (extended) message starts with
  4 mode bits (0000 OEM, 0001 mouse, 0010 keyboard, 0011 game pad); an OEM
  message starts 000011, then a 6-bit customer ID, then 12 payload bits.
  Repetition every 27.778 ms is "only a recommendation"; signal-free time
  1 ms (Philips) or 3.36 ms (the page's author).
* Linux, drivers/media/rc/ir-rcmm-decoder.c: lines 9-14 the same times in
  microseconds (417, 278, 444, 611, 778; unit 166); line 82 the header mark
  within +-166 us, line 94 the header space within +-166 us, line 104 a
  symbol mark within +-83 us, lines 114-123 each symbol space within +-83 us;
  lines 31-47 a message that ends after 12 or 24 bits is RCMM12 or RCMM24, a
  full one 32 bits (lines 136-159); lines 186-198 the encoder: header,
  symbols most significant first, a final 166 us mark.
* IRremoteESP8266 (src/ir_RCMM.cpp lines 17-37 and 47: the same periods,
  36 kHz at 33 % duty, a 27.778 ms repeat and a 3.36 ms minimum gap; line
  81 the gap rule) and its test/ir_RCMM_test.cpp: lines 15-21 the 24-bit
  message 0xE0A600, lines 24-30 the 32-bit message 0x28E0A600, line 105 a
  12-bit 0x600, lines 242-245 a real 32-bit capture (Issue 281) decoding to
  0x26702610.

The three agree on every time. The field layout of the 12-bit message (mode,
address, data from the top) is the order SB-Projects lists the fields in;
its figure could not be read, so the order is unchecked. Nothing published
gives a field layout for 32-bit messages: they are raw 32 bits here (Linux
reads bit 15 as a toggle when bits 19:18 are not both 1).

Pulse lists are ``[(level, microseconds)]`` with ``MARK``/``SPACE`` from
:mod:`tools.protomodels.ir_nec`, whose carrier analyser, receiver-module
model and demodulated source the tests reuse.
"""

from __future__ import annotations

import dataclasses
from typing import List, Optional, Sequence, Tuple

from .ir_nec import MARK, SPACE, Pulses

CARRIER_HZ = 36_000.0
PERIOD_US = 1e6 / CARRIER_HZ                 # 27.778 us
HEADER_MARK, HEADER_SPACE = 15, 10           # periods
SYMBOL_MARK = 6
SYMBOL_SPACE = (10, 16, 22, 28)              # periods, for 00 01 10 11
REPEAT_PERIODS = 1000                        # 27.778 ms start to start
MIN_GAP_US = 3360.0                          # IRremoteESP8266 kRcmmMinGap
LENGTHS = (12, 24, 32)

# Linux ir-rcmm-decoder.c tolerances (eq_margin: strictly inside +-margin)
TOL_HEADER_US = 166.0
TOL_US = 83.0


def periods(n: float) -> float:
    return n * PERIOD_US


def symbols(value: int, nbits: int) -> List[int]:
    """The 2-bit symbols of a message, most significant first."""
    if nbits not in LENGTHS:
        raise ValueError("RC-MM messages are 12, 24 or 32 bits")
    return [(value >> s) & 3 for s in range(nbits - 2, -1, -2)]


def encode(value: int, nbits: int) -> Pulses:
    """Header, the symbols and the final mark, in nominal microseconds."""
    out: Pulses = [(MARK, periods(HEADER_MARK)), (SPACE, periods(HEADER_SPACE))]
    for v in symbols(value, nbits):
        out += [(MARK, periods(SYMBOL_MARK)), (SPACE, periods(SYMBOL_SPACE[v]))]
    out.append((MARK, periods(SYMBOL_MARK)))
    return out


def message_periods(value: int, nbits: int) -> int:
    """Header rise to final-mark rise, in carrier periods."""
    return HEADER_MARK + HEADER_SPACE + sum(
        SYMBOL_MARK + SYMBOL_SPACE[v] for v in symbols(value, nbits))


@dataclasses.dataclass
class Message:
    nbits: int
    value: int

    @property
    def fields(self) -> dict:
        return fields(self.value, self.nbits)


def fields(value: int, nbits: int) -> dict:
    """The fields SB-Projects names (12-bit layout unchecked, see above)."""
    if nbits == 12:
        return {"mode": value >> 10 & 3, "address": value >> 8 & 3,
                "data": value & 0xFF}
    if nbits == 24:
        out = {"mode": value >> 20 & 0xF, "data": value & 0xFFFFF}
        if value >> 18 == 0b000011:
            out.update(customer=value >> 12 & 0x3F, payload=value & 0xFFF)
        return out
    return {"data": value & 0xFFFFFFFF}


def _near(us: float, nominal: float, margin: float) -> bool:
    return nominal - margin < us < nominal + margin


def decode_pulses(pulses: Sequence[Tuple[int, float]]) -> Optional[Message]:
    """Linux's decoder (ir-rcmm-decoder.c) over a pulse list: None when a
    pulse is outside its window or the message stops at a length that is not
    12, 24 or 32 bits."""
    p = list(pulses)
    if len(p) < 4 or p[0][0] != MARK:
        return None
    if not _near(p[0][1], periods(HEADER_MARK), TOL_HEADER_US):
        return None
    if not _near(p[1][1], periods(HEADER_SPACE), TOL_HEADER_US):
        return None
    value, count, i = 0, 0, 2
    while i < len(p):
        if not _near(p[i][1], periods(SYMBOL_MARK), TOL_US):
            return None
        if i + 1 == len(p):                       # the final mark
            break
        sp = p[i + 1][1]
        v = [k for k, n in enumerate(SYMBOL_SPACE) if _near(sp, periods(n), TOL_US)]
        if not v:
            return None
        value, count, i = value << 2 | v[0], count + 2, i + 2
        if count == 32:
            if i + 1 != len(p) or not _near(p[i][1], periods(SYMBOL_MARK), TOL_US):
                return None
            break
    return Message(count, value) if count in LENGTHS else None


def from_raw(raw_us: Sequence[float]) -> Pulses:
    """An IRremoteESP8266-style raw list (mark, space, mark, ...) as pulses."""
    return [(MARK if k % 2 == 0 else SPACE, float(us)) for k, us in enumerate(raw_us)]


# IRremoteESP8266 test/ir_RCMM_test.cpp lines 242-245 (Issue 281): a real
# 32-bit capture, the last value (the gap) dropped. It decodes to 0x26702610.
ISSUE_281_RAW = (448, 276, 150, 285, 164, 613, 163, 447, 162, 613,
                 164, 445, 164, 776, 167, 278, 163, 280, 163, 280,
                 162, 611, 168, 444, 163, 612, 164, 277, 168, 447,
                 157, 282, 165, 276, 165)
ISSUE_281_VALUE = 0x26702610
