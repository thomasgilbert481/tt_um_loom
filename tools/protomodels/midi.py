"""MIDI 1.0 reference model: byte framing on the wire, a receiver-side
message parser with running status, Real-Time and System Exclusive, and a
sender that applies running status.

Written from the specification, never from the firmware (D-035):

* MIDI 1.0 Detailed Specification 4.2 (MIDI Manufacturers Association,
  now the MIDI Association), "Hardware" section: "The hardware MIDI
  interface operates at 31.25 (+/- 1%) Kbaud, asynchronous, with a start
  bit, 8 data bits (D0 to D7), and a stop bit. This makes a total of 10
  bits for a period of 320 microseconds per serial byte." Data are sent
  LSB first, as in any asynchronous serial link. The MIDI 1.0 Electrical
  Specification Update (CA-033, 2014) keeps the rate and the framing and
  changes only the electrical side (3.3 V and 5 V drivers): on the logic
  side of the receiver's opto-isolator the line idles high (current off),
  and a 0 bit is current on, low at the UART input.
* Detailed Specification, "Data Format" and Table I / Table II (message
  summary): a status byte has bit 7 set, a data byte has it clear. Data
  byte counts: 8n Note Off 2, 9n Note On 2, An Poly Pressure 2,
  Bn Control Change 2, Cn Program Change 1, Dn Channel Pressure 1,
  En Pitch Bend 2; F0 System Exclusive (data until EOX), F1 MTC Quarter
  Frame 1, F2 Song Position Pointer 2, F3 Song Select 1, F4 and F5
  undefined 0, F6 Tune Request 0, F7 EOX 0; F8 .. FF System Real-Time 0
  (F9 and FD undefined).
* "Running Status": for Voice and Mode messages a transmitter may omit
  the status byte when it equals the last status sent; the receiver keeps
  the last channel status and applies it to data bytes that follow.
  Running status is cleared by a System Exclusive or System Common status
  byte, and is not affected by System Real-Time messages. Data bytes
  received with no running status in effect are ignored.
* "System Real-Time Messages": may be sent at any time, even between the
  bytes of another message, which they do not interrupt; the receiver
  acts on them at once and resumes the message.
* "System Exclusive": F0, any number of data bytes, terminated by F7 (EOX)
  or by any other status byte except Real-Time, which may be interleaved.

Cross-check against an open implementation (figures marked *unchecked*
could not be re-read tonight; the source was not available offline):
Linux ``sound/core/seq/seq_midi_event.c``, the ``status_event[]`` table
(qlen per status, *unchecked* line numbers ~70 to 110) and
``snd_midi_event_encode_byte()`` (Real-Time passes through at once,
running status kept for 0x80 .. 0xEF only, *unchecked* ~250 to 300); the
Arduino MIDI Library ``src/MIDI.hpp`` ``parse()`` (*unchecked*) applies the
same rules.
"""

from __future__ import annotations

import dataclasses
from typing import Iterable, List, Optional, Sequence

from .uart import UartRx, UartTx

BAUD = 31250                        # bits per second
BAUD_TOLERANCE = 0.01               # +-1 %, Detailed Specification "Hardware"
FRAME_BITS = 10                     # start, 8 data LSB first, stop


def bit_clocks(clock_hz: float, baud: float = BAUD) -> float:
    """Core clocks per bit: 1454.4 at the signed-off 45.45 MHz."""
    return clock_hz / baud


def data_length(status: int) -> int:
    """Number of data bytes after ``status`` (Table I / II); 0 for SysEx,
    whose length is open-ended."""
    if status < 0x80 or status > 0xFF:
        raise ValueError("not a status byte: 0x%02X" % status)
    high = status >> 4
    if high in (0xC, 0xD):
        return 1
    if high != 0xF:
        return 2
    return {0xF1: 1, 0xF2: 2, 0xF3: 1}.get(status, 0)


def is_realtime(byte: int) -> bool:
    return byte >= 0xF8


def is_channel_status(byte: int) -> bool:
    """Voice and Mode status (0x80 .. 0xEF): the only ones running status covers."""
    return 0x80 <= byte <= 0xEF


# ------------------------------------------------------------------ parser
@dataclasses.dataclass(frozen=True)
class Event:
    """One thing a receiver reports.

    kind is one of
      ``"msg"``       a complete channel or System Common message:
                      ``status`` and ``data`` (0 .. 2 bytes)
      ``"rt"``        a System Real-Time byte, ``status``
      ``"sysex"``     a complete System Exclusive body: ``data`` (the body,
                      at most ``limit`` bytes), ``status`` the byte that
                      ended it (0xF7 or another status), ``truncated``
      ``"stray"``     a data byte with no status in effect, in ``status``
      ``"framing"``   a byte whose stop bit was low, in ``status`` (not parsed)
    """

    kind: str
    status: int
    data: tuple = ()
    truncated: bool = False


class Parser:
    """Receiver-side parser: bytes in, :class:`Event` out, in wire order.

    Policies the specification leaves open, each the reading that is safest
    on the wire:

    * a byte with a framing error is reported and not parsed; it abandons a
      message in progress and clears running status, so the data bytes after
      it are reported as stray until a status byte arrives (a lost status
      byte must not make later data bytes count under the old status); a
      System Exclusive in progress stays open (its lost byte is reported);
    * a status byte that arrives before a message is complete abandons it;
    * System Exclusive bodies longer than ``limit`` keep only the first
      ``limit`` bytes and are marked truncated;
    * F4, F5 and F7 outside a System Exclusive are reported as messages with
      no data (and clear running status, as every System Common status does).
    """

    def __init__(self, limit: Optional[int] = None) -> None:
        self.limit = limit
        self.status = 0                 # running status, or the System Common in progress
        self.need = 0                   # data bytes still needed
        self.data: List[int] = []
        self.sysex: Optional[List[int]] = None
        self.sysex_truncated = False
        self.events: List[Event] = []

    def _start(self, status: int) -> None:
        self.status = status
        self.need = data_length(status)
        self.data = []

    def _end_sysex(self, by: int) -> None:
        self.events.append(Event("sysex", by, tuple(self.sysex), self.sysex_truncated))
        self.sysex = None

    def framing_error(self, byte: int) -> None:
        self.events.append(Event("framing", byte & 0xFF))
        if self.sysex is None:
            self.status, self.need, self.data = 0, 0, []

    def feed(self, byte: int) -> None:
        byte &= 0xFF
        if is_realtime(byte):
            self.events.append(Event("rt", byte))
            return
        if byte & 0x80:
            if self.sysex is not None:
                self._end_sysex(byte)
                if byte == 0xF7:            # EOX: consumed by the end
                    return
            if byte == 0xF0:
                self.sysex, self.sysex_truncated = [], False
                self.status, self.need, self.data = 0, 0, []
                return
            self._start(byte)
            if self.need == 0:              # F4, F5, F6, F7
                self.events.append(Event("msg", byte))
                self.status = 0
            return
        if self.sysex is not None:
            if self.limit is None or len(self.sysex) < self.limit:
                self.sysex.append(byte)
            else:
                self.sysex_truncated = True
            return
        if self.need == 0:
            self.events.append(Event("stray", byte))
            return
        self.data.append(byte)
        self.need -= 1
        if self.need == 0:
            self.events.append(Event("msg", self.status, tuple(self.data)))
            if is_channel_status(self.status):
                self._start(self.status)     # running status: ready for the next
            else:
                self.status = 0              # System Common: no running status

    def feed_all(self, data: Iterable[int]) -> List[Event]:
        for b in data:
            self.feed(b)
        return self.events


def parse(data: Iterable[int], limit: Optional[int] = None) -> List[Event]:
    return Parser(limit).feed_all(data)


# ------------------------------------------------------------------ sender
def encode(messages: Iterable[Sequence[int]], running_status: bool = True) -> bytes:
    """The bytes a transmitter sends for ``messages`` (each a status byte and
    its data bytes, or for System Exclusive F0, the body and F7 as one
    sequence). With ``running_status`` a Voice or Mode status equal to the
    last one sent is omitted; a System Exclusive or System Common status
    clears it; Real-Time leaves it alone (Detailed Specification,
    "Running Status")."""
    out = bytearray()
    last = 0
    for msg in messages:
        status = msg[0]
        if is_channel_status(status):
            if not (running_status and status == last):
                out.append(status)
            last = status
        else:
            out.append(status)
            if not is_realtime(status):
                last = 0
        out.extend(msg[1:])
    return bytes(out)


# ------------------------------------------------------------ bench models
class MidiLineTx(UartTx):
    """A MIDI sender on a chip input (the logic side of the opto-isolator:
    idle high, 8N1, LSB first) at ``baud`` (default 31,250; pass a skewed
    rate to model a sender at the edge of the +-1 % tolerance)."""

    def __init__(self, pin, clock_hz: float, baud: float = BAUD, **kwargs) -> None:
        super().__init__(pin, bit_clocks(clock_hz, baud), **kwargs)


class MidiLineRx(UartRx):
    """Watches a chip output that drives a MIDI OUT (through the current
    loop driver): decodes 8N1 frames by sampling each bit at its middle and
    keeps every edge for timing checks (:meth:`UartRx.edge_offsets`)."""

    def __init__(self, pin, clock_hz: float, baud: float = BAUD) -> None:
        super().__init__(pin, bit_clocks(clock_hz, baud))
