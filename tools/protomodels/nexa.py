"""Nexa / HomeEasy / KlikAanKlikUit "self-learning" remote reference model:
the 32-bit command, its pulse-position waveform with the dim symbol and the
optional dim level, a checking decoder, and two frames captured from real
remotes.

Written from the sources below, never from ``firmware/nexa_*.loom``. No
vendor specification is public; every figure is from an open decoder or
transmitter, named by file and line, read 2026-12-21:

* [PROOVE] merbanan/rtl_433 at 657f24e, ``src/devices/proove.c``: L28-37
  the layout ``HHHH .. HHGO CCEE [DDDD]``: 26 house-code bits the receiver
  learns, the group bit, the on/off bit (1 = on), two channel and two unit
  bits (rtl_433 prints both inverted), an optional 4-bit dim value; L39-43
  every bit sent as two physical bits, the second the inverse of the first
  (0 -> 01, 1 -> 10); L44-46 a sync bit, the packet bits, a pause bit, the
  message repeated "about 5-15 times", a packet gap of 10 ms; L56-61 one
  sync and exactly 64 physical bits; L65 the pairs decoded by
  ``bitbuffer_manchester_decode``, L72 inverted; L76-80 the fields;
  L109-115 ``OOK_PULSE_PPM``, short 270 us, long 1300 us, sync 2650 us
  ("tuned to widely match 2450 to 2850"), tolerance 200 us, reset 2800 us.
  ``src/pulse_slicer.c`` L318-330: in PPM a short gap is a 0, a long gap a
  1, a gap in the sync window a sync. ``src/bitbuffer.c`` L270-295: a pair
  of equal bits ends the decode; the second bit of each pair is kept.
* [NEXA] the same tree, ``src/devices/nexa.c``: the same timing for the
  LMST-606 sensor, 64 or 72 physical bits, a packet gap of 10 ms.
* [KAKU] the same tree, ``src/devices/newkaku.c``: L9-17 the frame (start
  pulse 1T high and 10.44T low, 26 address bits, group, on/off/[dim], 4
  unit bits, [4 dim bits], stop pulse 1T high and 40T low); L31 64 or 72
  physical bits; L51-55 the fields, the unit as sent; L87-91 short 300,
  long 1400, sync 2650 us. L10 and L35 take a dim command as the physical
  bits "11" at the on/off bit (two long gaps): this disagrees with [NRS]
  and [NCTRL]; see Unchecked.
* [NRS] Randy Simons' NewRemoteSwitch v1.2.0 (mirror 1technophile/
  NewRemoteSwitch at c3ca4cb): ``NewRemoteTransmitter.h`` L41-44 the
  period T defaults to 260 us ("measured ... with an oscilloscope, using
  a A-series KAKU transmitter", L25), repeats 2^4; ``.cpp`` L114-119 the
  start pulse T high, 10.5T low; L121-131 address then unit, most
  significant bit first; L133-138 the stop pulse T high, 40T low;
  L140-161 a 1 as T, 5T, T, T (high, low, high, low) and a 0 as T, T, T,
  5T; L56-83 a dim command: group bit 0, then T, T, T, T in place of the
  on/off bit, the unit, then the 4-bit dim level most significant first.
  ``NewRemoteReceiver.cpp`` L20-22 the same three symbols ("dim: T,T,T,T");
  L170 the start gap accepted from 7T to 15T; L242-245 any other pair is
  "inconsistent data".
* [NCTRL] oddstr13/NexaCtrl at 177a7bf, ``NexaCtrl.cpp``: L16-18 pulse 275
  us, short low 275 us, long low 1225 us; L22-37 bits 0-25 the controller
  id, 26 group, 27 on/off/dim, 28-31 device, 32-35 dim level; L142-153 data
  0 = wire 01 (short then long low), data 1 = wire 10; L77-96 dim: both
  lows short at bit 27; L163-191 each of two transmissions is a 275 us
  pulse and 9900 us low, the 275 us pulse and 2675 us sync low, the 64 (or
  72) pulses, a stop pulse with 2675 us low, then 10 ms; L216-224 values
  sent most significant bit first.
* [TESTS] merbanan/rtl_433_tests at 38fe4da: ``tests/newkaku/01/
  gfile001.cu8`` (a KlikAanKlikUit APA3-1500R, top left button, "first
  group on"; the .json says id 19529034, unit 0, group No, On, no dim) and
  ``tests/proove/01/gfile002.cu8`` (.json: Proove-Security id 55067306,
  channel 0, ON, unit 0, group 0), both at 250 k samples/s. :data:`CAPTURES`
  holds each one's first frame as high/low runs, demodulated here
  (magnitude, 20 us average, threshold half way between noise and peak,
  4 us resolution). Measured: pulses 275 and 246 us; short gaps 303 and
  287; long gaps 1382 and 1332; syncs 2842 and 2645; frames repeat every
  85.8 and 81.0 ms (the .json times), pauses 10.87 and 10.29 ms.

The model's timing is [NRS]'s: T = 260 us; pulse T, short gap T, long gap
5T, sync gap 10.5T, pause 40T. Every one of them sits inside [PROOVE]'s
windows (gaps 270 +-200, 1300 +-200, 2650 +-200 us).

Unchecked: no figure was checked against a vendor document (none is
public). T is 260 us in [NRS], 275 in [NCTRL], 270 in [PROOVE] and 300 in
[KAKU]; the two captures measure 275 and 246 us pulses. The sync gap is
10.5T in [NRS], 10.44T in [KAKU] (L11), 2675 us in [NCTRL]. The pause is
40T (10.4 ms) in [NRS] and [KAKU], 10 ms in [PROOVE] and [NCTRL]. [NCTRL]
also sends a 9900 us lead-in before every sync, which no other source has
and neither capture shows. The dim symbol is two short gaps in [NRS] (both
files) and [NCTRL], two long gaps in [KAKU]; the model follows the two
transmitters and the receiver of [NRS], and its decoder reports two long
gaps as a bad pair. No dim frame was captured.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.somfy import EdgeLog, Player, Wire, merge  # noqa: F401
from tools.protomodels.somfy import mismatches, pulses_of_edges  # noqa: F401

Pulses = List[Tuple[int, float]]

T_US = 260.0                # [NRS] h L44
PULSE_T = 1                 # [NRS] cpp L140-161; [KAKU] L11, L17
SHORT_T = 1                 # [NRS] cpp L150, L156
LONG_T = 5                  # [NRS] cpp L146, L160; [PROOVE] L111 "1:5"
SYNC_T = 10.5               # [NRS] cpp L118; [KAKU] L11 says 10.44T
PAUSE_T = 40                # [NRS] cpp L137; [KAKU] L17
ON_BIT = 27                 # [NCTRL] L26, counted from the first bit sent
DIM_BITS = 4                # [NCTRL] L28; [NRS] cpp L77-79
REPEATS = 16                # [NRS] h L44: 2^4

#: [PROOVE] L110-115: the PPM windows rtl_433 decodes by (us).
RTL433_SHORT, RTL433_LONG, RTL433_SYNC, RTL433_TOL = 270.0, 1300.0, 2650.0, 200.0


def frame_of(house: int, group: int, on: int, unit: int) -> int:
    """The 32-bit command, bit 31 sent first ([PROOVE] L30; [NCTRL] L22-37)."""
    assert 0 <= house < 1 << 26 and 0 <= unit < 16
    return house << 6 | (group & 1) << 5 | (on & 1) << 4 | unit


def fields(frame: int) -> dict:
    """House code, group, on/off and unit as sent ([KAKU] L51-54)."""
    return dict(house=frame >> 6, group=frame >> 5 & 1, on=frame >> 4 & 1,
                unit=frame & 15)


def proove_fields(frame: int) -> dict:
    """[PROOVE] L76-80: what rtl_433's Proove decoder prints."""
    return dict(id=frame >> 6, group=frame >> 5 & 1,
                state="ON" if frame >> 4 & 1 else "OFF",
                channel=(frame >> 2 & 3) ^ 3, unit=(frame & 3) ^ 3)


def symbols(frame: int, dim: bool = False,
            dim_level: Optional[int] = None) -> str:
    """The gaps after the data pulses, "S" short or "L" long: each bit a
    1 as "LS", a 0 as "SL" ([PROOVE] L41; [NRS] cpp L140-161); with
    ``dim`` the on/off bit as "SS" ([NRS] cpp L65-73; [NCTRL] L84-85);
    with ``dim_level`` four more bits ([NRS] cpp L77-79)."""
    out = []
    for i in range(32):
        b = frame >> (31 - i) & 1
        out.append("SS" if dim and i == ON_BIT else ("LS" if b else "SL"))
    if dim_level is not None:
        out += ["LS" if dim_level >> (3 - i) & 1 else "SL" for i in range(4)]
    return "".join(out)


def frame_pulses(frame: int, dim: bool = False, dim_level: Optional[int] = None,
                 *, t_us: float = T_US, pause: bool = True) -> Pulses:
    """One frame as ``(level, us)``: the sync pulse and gap, a pulse and a
    gap per symbol, the stop pulse and (with ``pause``) the pause
    ([NRS] cpp L114-138; [KAKU] L11-17)."""
    gap = {"S": SHORT_T * t_us, "L": LONG_T * t_us}
    levels = [(1, PULSE_T * t_us), (0, SYNC_T * t_us)]
    for s in symbols(frame, dim, dim_level):
        levels += [(1, PULSE_T * t_us), (0, gap[s])]
    levels.append((1, PULSE_T * t_us))
    if pause:
        levels.append((0, PAUSE_T * t_us))
    return levels


def command_pulses(frame: int, repeats: int, dim: bool = False,
                   dim_level: Optional[int] = None, **kw) -> Pulses:
    """``repeats`` frames back to back, each with its pause ([NRS] cpp
    L38-54: the frame, its stop pulse and pause, again)."""
    out: Pulses = []
    for _ in range(repeats):
        out += frame_pulses(frame, dim, dim_level, **kw)
    return merge(out)


def gaps_after_pulses(pulses: Sequence[Tuple[int, float]]) -> List[float]:
    """The length of the low run after every high run (inf at the end)."""
    out = []
    for i, (lv, _) in enumerate(pulses):
        if lv == 1:
            nxt = pulses[i + 1] if i + 1 < len(pulses) else None
            out.append(nxt[1] if nxt and nxt[0] == 0 else float("inf"))
    return out


def rtl433_rows(pulses: Sequence[Tuple[int, float]]) -> List[Tuple[int, str]]:
    """[PROOVE]'s PPM slicer (pulse_slicer.c L299-330 with L110-115's
    widths): each gap a "0" (short window), "1" (long) or a sync; a gap
    past the reset limit (2800 us) ends a row. Rows as (syncs before, bits)."""
    rows, syncs, bits = [], 0, ""
    for g in gaps_after_pulses(pulses):
        if abs(g - RTL433_SHORT) < RTL433_TOL:
            bits += "0"
        elif abs(g - RTL433_LONG) < RTL433_TOL:
            bits += "1"
        elif abs(g - RTL433_SYNC) < RTL433_TOL:
            syncs += 1
        elif g > 2800.0:
            if bits:
                rows.append((syncs, bits))
            syncs, bits = 0, ""
    return rows


def rtl433_proove(row: Tuple[int, str]) -> Optional[int]:
    """[PROOVE] L56-72: one sync, 64 bits, pairs decoded (stop at an equal
    pair, keep the second, bitbuffer.c L281-291), inverted; the 32-bit
    command or None."""
    syncs, bits = row
    if syncs != 1 or len(bits) != 64:
        return None
    out = ""
    for a, b in zip(bits[0::2], bits[1::2]):
        if a == b:
            break
        out += "1" if b == "0" else "0"
    return int(out, 2) if len(out) >= 32 else None


def decode(pulses: Sequence[Tuple[int, float]], t_us: float = T_US) -> List[dict]:
    """Every frame in ``pulses``, as [NRS]'s receiver reads it (cpp L20-22,
    L170, L242-245): a sync gap (7T to 15T, L170) after a pulse, then gaps
    of under 3T (short) or 3T to 7T (long; these two thresholds are this
    model's own, between T, 5T and 10.5T), two a bit, "LS" a 1, "SL" a 0,
    "SS" at bit 27 the dim symbol (the bit read as 0), anything else a bad
    pair (the bit read as the first symbol: long a 1); the gap after the
    64th (or 72nd) symbol's next pulse ends it. Each frame: the 32-bit
    command, ``dim`` (the dim symbol came), ``level`` (the dim level, or
    None for a 32-bit frame), ``good`` (every pair right)."""
    gaps = gaps_after_pulses(pulses)
    frames, i = [], 0
    while i < len(gaps):
        if not 7 * t_us <= gaps[i] <= 15 * t_us:
            i += 1
            continue
        syms = ""
        j = i + 1
        while j < len(gaps) and len(syms) < 72 and gaps[j] < 7 * t_us:
            syms += "S" if gaps[j] < 3 * t_us else "L"
            j += 1
        if len(syms) not in (64, 72):
            i = j
            continue
        word, dim, good = 0, False, True
        for k in range(len(syms) // 2):
            pair = syms[2 * k:2 * k + 2]
            if pair == "SS" and k == ON_BIT:
                dim, b = True, 0
            else:
                good &= pair in ("LS", "SL")
                b = 1 if pair[0] == "L" else 0
            word = word << 1 | b
        level = word & 15 if len(syms) == 72 else None
        frames.append(dict(frame=word >> 4 if level is not None else word,
                           dim=dim, level=level, good=good))
        i = j
    return frames


# ----------------------------------------------- the captured frames
#: [TESTS]: the first frame of each capture as high/low runs in us, from
#: the sync pulse's rise to the stop pulse's fall (66 pulses: sync, 64
#: data, stop), then the pause measured after it, and what the .json says
#: rtl_433 decoded.
CAPTURES = {
    "newkaku/01/gfile001": dict(runs=[
        280, 2840, 280, 292, 280, 1380, 280, 1376, 276, 300, 280, 296, 272,
        1388, 280, 292, 280, 1380, 280, 1372, 280, 304, 276, 296, 280, 1376,
        284, 1368, 284, 300, 284, 292, 280, 1392, 280, 292, 284, 1384, 276,
        1368, 284, 304, 276, 1372, 280, 300, 284, 1368, 284, 300, 280, 1372,
        284, 300, 280, 1372, 280, 300, 280, 1372, 280, 304, 280, 1372, 280,
        312, 280, 292, 284, 1376, 284, 1368, 284, 300, 280, 292, 284, 1380,
        280, 1368, 284, 300, 284, 288, 280, 1380, 284, 292, 280, 1380, 280,
        1372, 280, 304, 272, 296, 284, 1396, 276, 1372, 280, 304, 272, 300,
        276, 1384, 280, 296, 276, 1380, 276, 1376, 280, 304, 280, 292, 284,
        1384, 276, 292, 280, 1376, 288, 288, 284, 1376, 284, 292, 280, 1376,
        276], pause=10872.0,
        json=dict(id=19529034, unit=0, group_call="No", command="On", dim="No")),
    "proove/01/gfile002": dict(runs=[
        244, 2648, 248, 1320, 244, 296, 248, 1320, 244, 296, 248, 276, 248,
        1336, 252, 1320, 244, 296, 248, 276, 248, 1340, 248, 276, 244, 1340,
        248, 1320, 248, 292, 248, 280, 248, 1360, 244, 280, 244, 1340, 248,
        276, 248, 1340, 244, 276, 248, 1340, 248, 1320, 248, 296, 244, 276,
        252, 1332, 252, 276, 248, 1336, 248, 276, 248, 1340, 248, 276, 248,
        1356, 248, 1316, 248, 296, 248, 276, 248, 1340, 248, 1320, 244, 292,
        248, 280, 248, 1340, 248, 1316, 248, 296, 248, 276, 244, 1344, 244,
        1320, 248, 292, 248, 276, 248, 1356, 248, 1320, 248, 292, 248, 280,
        248, 1336, 248, 276, 248, 1340, 244, 1324, 244, 300, 244, 1320, 248,
        292, 248, 1320, 248, 292, 248, 1320, 248, 296, 248, 1316, 248, 296,
        248], pause=10296.0,
        json=dict(id=55067306, channel=0, state="ON", unit=0, group=0)),
}


def capture_pulses(name: str, lead_us: float = 2000.0, frames: int = 1) -> Pulses:
    """The captured frame ``frames`` times, each followed by its pause,
    after ``lead_us`` of silence."""
    c = CAPTURES[name]
    one = [(1 - i % 2, float(us)) for i, us in enumerate(c["runs"])]
    return merge([(0, lead_us)] + (one + [(0, c["pause"])]) * frames)


def kaku_fields(frame: int) -> dict:
    """[KAKU] L51-64: what rtl_433's KlikAanKlikUit decoder prints (no dim)."""
    return dict(id=frame >> 6, unit=frame & 15,
                group_call="Yes" if frame >> 5 & 1 else "No",
                command="On" if frame >> 4 & 1 else "Off", dim="No")
