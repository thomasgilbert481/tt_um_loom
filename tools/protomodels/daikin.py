"""Daikin air-conditioner infrared reference models (the DAIKIN / ARC433
remote's 35-byte message), for firmware/daikin_tx.loom and daikin_rx.loom.

Daikin publishes no specification of its remote protocol. This model is
written from two open implementations, read on 2026-12-26, never from the
firmware:

* [IRR] crankyoldgit/IRremoteESP8266, branch master:
  - src/ir_Daikin.h lines 155-180: kDaikinHeaderLength = 5 (leader bits),
    kDaikinSections = 3, kDaikinSection1Length = 8, kDaikinSection2Length =
    8, section 3 = the rest; kDaikinByteChecksum1 = 7, kDaikinByteChecksum2
    = 15; kDaikinTolerance = 35 (per cent); kDaikinHdrMark = 3650,
    kDaikinHdrSpace = 1623, kDaikinBitMark = 428, kDaikinZeroSpace = 428,
    kDaikinOneSpace = 1280, kDaikinGap = 29000 (microseconds).
  - src/IRremoteESP8266.h line 1218: kDaikinStateLength = 35.
  - src/ir_Daikin.cpp lines 67-110, IRsend::sendDaikin: the leader is five
    0 bits (bit mark, zero space) with no header, a footer mark and a space
    of kDaikinZeroSpace + kDaikinGap; then each section is a header mark and
    space, its bytes least significant bit first (sendGeneric with MSBfirst
    false), a footer mark and a kDaikinZeroSpace + kDaikinGap space, at
    38 kHz, 50 % duty. Lines 132-157: each section's last byte is the low
    8 bits of the sum of the section's other bytes (bytes 7, 15 and 34).
    Lines 161-185, stateReset: the default state.
  - test/ir_Daikin_test.cpp: TestSendDaikin.SendDataOnly (lines 13-70) and
    TestDaikinClass.MessageConstuction (lines 725-792) give the sender's
    output as "m<mark>s<space>" strings; TestDecodeDaikin.RealExample
    (lines 798-870) a state decoded from a real remote's capture.
* [TON] ToniA/arduino-heatpumpir, branch master: DaikinHeatpumpIR.h lines
  11-16 (3360 / 1760 / 360 / 1370 / 520 / 32300 us, with 3300 / 1600 / 310
  / 1220 / 400 / 30800 in comments), DaikinHeatpumpIR.cpp lines 89-145 (the
  same three sections of 8, 8 and 19 bytes, the same sum for byte 34, 38 kHz,
  no five-bit leader) and IRSender.cpp sendIRbyte (least significant bit
  first). The two sources agree on the frame structure, the bit order and
  the checksum; their times differ by up to 20 %, which is why receivers
  (IRremoteESP8266's 35 %) use wide windows. This model and the programs use
  [IRR]'s times.

What is here: the constants, the checksum, the pulse list of a message
(:func:`message_pulses`, nominal [IRR] times) and a decoder
(:func:`decode_pulses`) that splits a pulse list into frames and checks
each one, for both the transmitter's measured envelope and the receiver's
expected reports. The carrier analyser, the receiver-module model and the
demodulated source are ``ir_nec``'s.
"""

from __future__ import annotations

import dataclasses
from typing import List, Optional, Sequence, Tuple

from .ir_nec import (MARK, SPACE, CarrierAnalysis, EdgeRecorder, IrSource,  # noqa: F401
                     TsopModel)

CARRIER_HZ = 38_000.0
HDR_MARK_US = 3650.0                # [IRR] ir_Daikin.h l.175
HDR_SPACE_US = 1623.0               # l.176
BIT_MARK_US = 428.0                 # l.177
ZERO_SPACE_US = 428.0               # l.178
ONE_SPACE_US = 1280.0               # l.179
GAP_US = 29000.0                    # l.180; sent as ZERO_SPACE_US + GAP_US
LEADER_BITS = 5                     # l.155
TOLERANCE = 0.35                    # l.173, the decoder's window
STATE_LENGTH = 35                   # IRremoteESP8266.h l.1218
SECTIONS = ((0, 8), (8, 8), (16, 19))   # (first byte, length), l.156-160
SUM_BYTES = (7, 15, 34)

Pulses = List[Tuple[int, float]]

# [IRR] ir_Daikin.cpp l.161-185, stateReset (checksums filled in below).
RESET_STATE = [0] * STATE_LENGTH
for _i, _v in ((0, 0x11), (1, 0xDA), (2, 0x27), (4, 0xC5), (8, 0x11), (9, 0xDA),
               (10, 0x27), (12, 0x42), (16, 0x11), (17, 0xDA), (18, 0x27),
               (21, 0x49), (22, 0x1E), (24, 0xB0), (27, 0x06), (28, 0x60),
               (31, 0xC0)):
    RESET_STATE[_i] = _v

# [IRR] test/ir_Daikin_test.cpp l.804-808, TestDecodeDaikin.RealExample:
# decoded from a real remote (Cool, 29 C, fan auto, powerful, timers).
REAL_EXAMPLE = [
    0x11, 0xDA, 0x27, 0x00, 0xC5, 0x00, 0x00, 0xD7,
    0x11, 0xDA, 0x27, 0x00, 0x42, 0x3A, 0x05, 0x93,
    0x11, 0xDA, 0x27, 0x00, 0x00, 0x3F, 0x3A, 0x00, 0xA0, 0x00,
    0x0A, 0x25, 0x17, 0x01, 0x00, 0xC0, 0x00, 0x00, 0x32]

# [IRR] test/ir_Daikin_test.cpp l.13-21, TestSendDaikin.SendDataOnly. Its
# bytes 15 and 34 are not the sums (0x20 and 0xE3 where the sums are 0x02
# and 0xE1): sendDaikin sends what it is given, so this vector checks the
# sender's timing only.
SEND_DATA_ONLY = [
    0x11, 0xDA, 0x27, 0x00, 0xC5, 0x00, 0x00, 0xD7,
    0x11, 0xDA, 0x27, 0xF0, 0x00, 0x00, 0x00, 0x20,
    0x11, 0xDA, 0x27, 0x00, 0x00, 0x41, 0x1E, 0x00, 0xB0, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0xC0, 0x00, 0x00, 0xE3]


def checksum(state: Sequence[int]) -> List[int]:
    """``state`` with its three sum bytes set ([IRR] cpp l.153-157)."""
    out = [b & 0xFF for b in state]
    for first, length in SECTIONS:
        out[first + length - 1] = sum(out[first:first + length - 1]) & 0xFF
    return out


def valid(state: Sequence[int]) -> bool:
    """[IRR] validChecksum for the full 35-byte state."""
    return len(state) == STATE_LENGTH and list(state) == checksum(state)


def section_ok(frame: Sequence[int]) -> bool:
    """One frame's own check: its last byte is the sum of the others."""
    return len(frame) >= 2 and sum(frame[:-1]) & 0xFF == frame[-1]


RESET_STATE = checksum(RESET_STATE)     # stateReset ends with checksum()

# [IRR] test/ir_Daikin_test.cpp l.725-792, TestDaikinClass.MessageConstuction
# (fan 1, Cool, 27 C, swing H on, power on, from stateReset): the bytes are
# those of its expected "m..s.." string, decoded least significant bit first
# (the test's check is reproduced pulse for pulse in tools/tests/test_fw_daikin.py).
MESSAGE_CONSTRUCTION = [
    0x11, 0xDA, 0x27, 0x00, 0xC5, 0x00, 0x00, 0xD7,
    0x11, 0xDA, 0x27, 0x00, 0x42, 0x00, 0x00, 0x54,
    0x11, 0xDA, 0x27, 0x00, 0x00, 0x39, 0x36, 0x00, 0x30, 0x0F,
    0x00, 0x06, 0x60, 0x00, 0x00, 0xC0, 0x00, 0x00, 0xE6]


def _bits(data: Sequence[int], nbits: int) -> List[int]:
    return [(data[i // 8] >> (i % 8)) & 1 for i in range(nbits)]


def message_pulses(state: Sequence[int], *, gap_after_last: bool = False) -> Pulses:
    """The demodulated envelope of one message as [IRR] sendDaikin sends it:
    ``(MARK, us)`` / ``(SPACE, us)``, nominal times, no repeat. The space
    after the last footer mark is left off unless ``gap_after_last``."""
    out: Pulses = []

    def bits(values):
        for b in values:
            out.append((MARK, BIT_MARK_US))
            out.append((SPACE, ONE_SPACE_US if b else ZERO_SPACE_US))
        out.append((MARK, BIT_MARK_US))                         # footer
        out.append((SPACE, ZERO_SPACE_US + GAP_US))

    bits([0] * LEADER_BITS)
    for first, length in SECTIONS:
        out.append((MARK, HDR_MARK_US))
        out.append((SPACE, HDR_SPACE_US))
        bits(_bits(state[first:first + length], 8 * length))
    return out if gap_after_last else out[:-1]


def irr_string(pulses: Pulses) -> str:
    """The pulse list in [IRR]'s test notation (``m428s428...``), whole us."""
    return "".join(("m%d" if lv == MARK else "s%d") % int(round(us))
                   for lv, us in pulses)


@dataclasses.dataclass
class Frame:
    """One decoded frame: ``header`` (a header mark opened it), the whole
    bytes, and the bits left over after the last whole byte (least
    significant first). ``ok`` is the frame's sum check."""

    header: bool
    data: List[int]
    extra_bits: List[int]

    @property
    def ok(self) -> bool:
        return self.header and not self.extra_bits and section_ok(self.data)


def _near(us: float, nominal: float, tol: float, extra_us: float) -> bool:
    return abs(us - nominal) <= nominal * tol + extra_us


def decode_pulses(pulses: Sequence[Tuple[int, float]], *, tol: float = TOLERANCE,
                  extra_us: float = 0.0, gap_min_us: float = 5000.0) -> List[Frame]:
    """Split an envelope into frames at every space of ``gap_min_us`` or
    more (or the end) and decode each: an optional header mark and space,
    then bit marks, each followed by a 0 or 1 space, the last by the gap.
    Every time must be within ``tol`` of nominal plus ``extra_us``;
    anything else raises ``ValueError``."""
    frames: List[Frame] = []
    i, n = 0, len(pulses)
    while i < n:
        if pulses[i][0] != MARK:
            raise ValueError("pulse %d: a frame starts with a space" % i)
        header = _near(pulses[i][1], HDR_MARK_US, tol, extra_us)
        if header:
            if i + 1 >= n or not _near(pulses[i + 1][1], HDR_SPACE_US, tol, extra_us):
                raise ValueError("pulse %d: header space out of window" % (i + 1))
            i += 2
        bits: List[int] = []
        while True:
            if i >= n or not _near(pulses[i][1], BIT_MARK_US, tol, extra_us):
                raise ValueError("pulse %d: bit mark out of window" % i)
            i += 1
            if i >= n or pulses[i][1] >= gap_min_us:
                i += 1
                break
            us = pulses[i][1]
            if _near(us, ZERO_SPACE_US, tol, extra_us):
                bits.append(0)
            elif _near(us, ONE_SPACE_US, tol, extra_us):
                bits.append(1)
            else:
                raise ValueError("pulse %d: space %.1f us out of window" % (i, us))
            i += 1
        whole = len(bits) // 8 * 8
        data = [sum(b << k for k, b in enumerate(bits[j:j + 8]))
                for j in range(0, whole, 8)]
        frames.append(Frame(header, data, bits[whole:]))
    return frames


def frames_of(state: Sequence[int]) -> List[Frame]:
    """What a whole message decodes to: the leader (no header, five 0 bits)
    and the three sections."""
    return [Frame(False, [], [0] * LEADER_BITS)] + [
        Frame(True, list(state[f:f + n]), []) for f, n in SECTIONS]


def frame_pulses(data: Sequence[int], *, header: bool = True, nbits: Optional[int] = None,
                 times: Optional[Sequence[float]] = None) -> Pulses:
    """One frame's envelope up to its footer mark (no gap): an optional
    header, ``nbits`` bits of ``data`` (default all), the footer mark.
    ``times`` replaces (hdr mark, hdr space, bit mark, 0 space, 1 space)."""
    hm, hs, bm, zs, os_ = times or (HDR_MARK_US, HDR_SPACE_US, BIT_MARK_US,
                                    ZERO_SPACE_US, ONE_SPACE_US)
    out: Pulses = [(MARK, hm), (SPACE, hs)] if header else []
    for b in _bits(data, 8 * len(data) if nbits is None else nbits):
        out += [(MARK, bm), (SPACE, os_ if b else zs)]
    return out + [(MARK, bm)]


# [TON] DaikinHeatpumpIR.h lines 11-16: its sender's times, in the order of
# frame_pulses' ``times``, and its message gap.
TONIA_TIMES = (3360.0, 1760.0, 360.0, 520.0, 1370.0)
TONIA_GAP_US = 32300.0
# [TON] DaikinHeatpumpIR.cpp lines 89-93: its template (power off, auto),
# byte 34 the sum as its lines 102-108 compute it.
TONIA_TEMPLATE = checksum([
    0x11, 0xDA, 0x27, 0x00, 0xC5, 0x00, 0x00, 0xD7,
    0x11, 0xDA, 0x27, 0x00, 0x42, 0x49, 0x05, 0xA2,
    0x11, 0xDA, 0x27, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x06, 0x60, 0x00, 0x00, 0xC0, 0x00, 0x00, 0x00])
