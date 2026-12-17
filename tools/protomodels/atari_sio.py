"""Atari 8-bit SIO bus reference models: the command frame, the
end-around-carry checksum, the protocol windows, a line decoder, and a
computer and a device that sit on pads.

Written from the protocol's sources, never from the firmware. The
primary source is the Atari OS manual (Atari Home Computer System
Operating System Manual, XL Addendum, section 9), which could not be
fetched; every figure below is taken from the Altirra Hardware Reference
Manual (Avery Lee, 2026-01-02 edition, fetched 2026-12-17), which cites
it for the protocol ("[ATAXL] section 9", footnote 43):

* Chapter 5 (POKEY), page 116: "for disk operation at 19200 baud, [the
  divisor] is $0028 ... the actual transmission rate for the SIO bus is
  19040 baud" (``BAUD_NTSC``; 1.79 MHz / (2 * (40 + 7))).
* Chapter 9.1 "Basic SIO protocol", page 217: DATA OUT (computer to
  devices) and DATA IN (devices to computer) are separate lines; 8N1, LSB
  first, no parity; COMMAND is active low, its fall starts a command
  frame and its rise tells the device the computer is ready for the
  answer. Page 218: the frame is device ID, command, aux1, aux2,
  checksum, "a simple 8-bit carry wrap-around checksum" (:func:`checksum`);
  Table 29: disk drives $31-$3F, printer $40, 850 serial ports $50-$53.
* Page 219, the command protocol, and page 221, Figure 18 "SIO command
  timing" (``T0`` .. ``T5`` below are this module's names for its rows):

  ========  ==============================================  ======  ==========
  name      interval                                        side    window
  ========  ==============================================  ======  ==========
  ``T0``    COMMAND asserted to the frame's first start     host    750 us - 1.6 ms
  ``T1``    end of the frame to COMMAND released            host    650 - 950 us
  ``T2``    COMMAND released to the ACK/NAK's start         device  0 - 16 ms
  ``T3``    end of the ACK to the write data's start        host    1.0 - 1.8 ms
  ``T4``    end of the write data to its ACK's start        device  850 us - 16 ms
  ``T5``    end of an ACK to the start of C/E (dead time)   device  250 us or more
  ========  ==============================================  ======  ==========

  Page 219 says "peripherals should assume no minimum" for ``T1`` (the
  OS violates 650 us), and gives the write data's start as "10-18ms"
  after the ACK where Figure 18 says 1.0-1.8 ms; this model takes the
  figure (``T3``), which also matches the FujiNet firmware wiki's t3 of
  1000 to 1800 us. **Unchecked**: neither could be compared with the OS
  manual itself.
  No delay is specified between C/E and a read's data frame; "may be
  zero" (page 221 and the warning on page 223).
* Page 223: the ACK is held off until COMMAND rises; a NAK answers an
  unsupported command or arguments, or a data frame with a bad checksum
  or a framing error; "A NAK is never sent for an unsupported device ID
  ... They are similarly not sent for command frame checksum errors.
  Devices ignore the invalid command frame in these cases." The computer
  waits about one video frame (16.7 ms) plus up to another for the ACK.
* Page 224: a write's data frame follows the command ACK and is itself
  ACKed (or NAKed, then no C/E) before Complete ($43) or Error ($45); a
  read's frame follows C/E and is sent even after Error. Page 225: Status
  ($53) returns a four-byte frame.

The byte values: ACK $41 'A', NAK $4E 'N', Complete $43 'C', Error $45
'E' (pages 219 and 223-224). Bit periods are in core clocks and may be
fractional (2387.3 clocks at 19,040 baud and 45.45 MHz).
"""

from __future__ import annotations

import dataclasses
from collections import deque
from typing import Iterable, List, Optional, Sequence, Tuple

from .bench import Drive, Lines, Model, PinSpec, pad_of

BAUD = 19200                    # nominal (page 217)
BAUD_NTSC = 19040               # POKEY divisor $28 on an NTSC machine (page 116)
ACK, NAK, COMPLETE, ERROR = 0x41, 0x4E, 0x43, 0x45
STATUS, READ, WRITE, PUT = 0x53, 0x52, 0x57, 0x50
DISK1 = 0x31                    # D1: (Table 29)
STATUS_LEN = 4                  # page 225

# Figure 18, in microseconds: (minimum, maximum); None is no limit.
T0 = (750.0, 1600.0)
T1 = (650.0, 950.0)
T2 = (0.0, 16000.0)
T3 = (1000.0, 1800.0)
T4 = (850.0, 16000.0)
T5 = (250.0, None)
ACK_WAIT_US = 16700.0           # one NTSC video frame (page 223)


def checksum(data: Iterable[int]) -> int:
    """The carry wrap-around checksum: the byte sum with every carry out
    of bit 7 added back in (page 218, ADC then ADC #0)."""
    c = 0
    for b in data:
        c += b & 0xFF
        c = (c & 0xFF) + (c >> 8)
    return c


def command_frame(device: int, command: int, aux1: int = 0, aux2: int = 0) -> List[int]:
    """The five bytes of a command frame."""
    body = [device & 0xFF, command & 0xFF, aux1 & 0xFF, aux2 & 0xFF]
    return body + [checksum(body)]


def data_frame(data: Sequence[int]) -> List[int]:
    """A data frame: the bytes and their checksum."""
    return [b & 0xFF for b in data] + [checksum(data)]


def frame_ok(frame: Sequence[int]) -> bool:
    """Whether the last byte of ``frame`` is the checksum of the others."""
    return len(frame) >= 2 and checksum(frame[:-1]) == frame[-1]


def wire_bits(byte: int) -> List[int]:
    """The ten line levels of one 8N1 byte: start low, the data bits LSB
    first, stop high (the line idles high)."""
    return [0] + [(byte >> k) & 1 for k in range(8)] + [1]


@dataclasses.dataclass
class WireByte:
    value: int
    start: int                          # cycle of the falling start edge
    framing_ok: bool                    # the stop bit was high at its middle
    edges: List[Tuple[int, int]]        # (cycle, level) of every edge in the byte
    end: float = 0.0                    # nominal end of the stop bit


class SioLine(Model):
    """Decodes every 8N1 byte on a pad, sampling each bit at its middle
    from the start edge; never drives. A byte starts on a falling edge
    from high; the start bit must still be low at its middle (else it was
    a glitch); a low stop bit is recorded as a framing error. ``edges``
    keeps every edge on the pad, so a level line (COMMAND) can be read
    from it too."""

    def __init__(self, pin: PinSpec, bit_clocks: float) -> None:
        self.pad = pad_of(pin)
        self.bit_clocks = float(bit_clocks)
        self.prev = 0                   # armed once the line has been high
        self.level = 0
        self.bytes: List[WireByte] = []
        self.edges: List[Tuple[int, int]] = []
        self._start: Optional[int] = None
        self._samples: List[int] = []
        self._next = 0
        self._frame_edges: List[Tuple[int, int]] = []

    def _at(self, k: int) -> int:
        return self._start + int(round((k + 0.5) * self.bit_clocks))

    def observe(self, lines: Lines) -> None:
        v, cycle = lines.get(self.pad), lines.cycle
        self.level = v
        if v != self.prev:
            self.edges.append((cycle, v))
            if self._start is not None:
                self._frame_edges.append((cycle, v))
        if self._start is None:
            if self.prev == 1 and v == 0:
                self._start, self._samples = cycle, []
                self._frame_edges = [(cycle, 0)]
                self._next = self._at(0)
        elif cycle >= self._next:
            self._samples.append(v)
            k = len(self._samples)
            if k == 1 and v != 0:
                self._start = None      # a glitch
            elif k == 10:
                value = sum(b << i for i, b in enumerate(self._samples[1:9]))
                self.bytes.append(WireByte(value, self._start, v == 1,
                                           list(self._frame_edges),
                                           self._start + 10 * self.bit_clocks))
                self._start = None
            else:
                self._next = self._at(k)
        self.prev = v

    def values(self, after: float = -1) -> List[int]:
        return [b.value for b in self.bytes if b.start > after]

    def after(self, cycle: float) -> List[WireByte]:
        return [b for b in self.bytes if b.start > cycle]

    def edge_offsets(self, first: WireByte, byte: WireByte) -> List[float]:
        """Every edge of ``byte``, in clocks off the nominal bit grid that
        starts at ``first``'s start edge (bytes sent back to back)."""
        out = []
        for cycle, _ in byte.edges:
            pos = (cycle - first.start) / self.bit_clocks
            out.append((cycle - first.start) - round(pos) * self.bit_clocks)
        return out


class LineDriver:
    """Push-pull drive of one pad: a level at given cycles and 8N1 bytes
    back to back. ``idle`` is the level before anything is queued (1: an
    SIO line idles high; a ``ui`` pad has no pull-up, so the model that
    stands for the bus drives it)."""

    def __init__(self, pin: PinSpec, idle: int = 1) -> None:
        self.pad = pad_of(pin)
        self.level = idle
        self.now = 0
        self._changes: deque = deque()          # (cycle, level), in order

    def at(self, cycle: float, level: int) -> None:
        self._changes.append((int(round(cycle)), level))

    def send(self, data: Sequence[int], start: float, bit_clocks: float) -> float:
        """``data`` from cycle ``start``; returns the end of the last stop bit."""
        t = max(float(start), float(self.now + 1))
        for byte in data:
            for k, bit in enumerate(wire_bits(byte)):
                self._changes.append((int(round(t + k * bit_clocks)), bit))
            t += 10 * bit_clocks
        return t

    @property
    def busy(self) -> bool:
        return bool(self._changes)

    def advance(self, cycle: int) -> int:
        """The level this driver puts out in ``cycle``."""
        self.now = cycle
        while self._changes and self._changes[0][0] <= cycle:
            self.level = self._changes.popleft()[1]
        return self.level

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.pad, self.advance(cycle))


def us(micro: float, clock_hz: float) -> float:
    """Microseconds in clocks."""
    return micro * clock_hz / 1e6


@dataclasses.dataclass
class Transaction:
    """What a :class:`SioComputer` command did on the wire (cycles)."""
    frame: List[int]
    cmd_fall: float
    frame_start: float
    frame_end: float
    cmd_rise: float
    write: Optional[List[int]] = None
    write_start: Optional[float] = None
    write_end: Optional[float] = None


class SioComputer(Model):
    """The computer: drives DATA OUT and COMMAND (idle high), decodes DATA
    IN. :meth:`command` asserts COMMAND, sends the frame ``t0_us`` later,
    releases COMMAND ``t1_us`` after its end; with ``write`` given, the
    data frame goes out ``t3_us`` after the end of the first ACK heard
    after the release. The defaults sit inside Figure 18's windows."""

    def __init__(self, do_pin: PinSpec, cmd_pin: PinSpec, di_pin: PinSpec,
                 bit_clocks: float, clock_hz: float) -> None:
        self.bit_clocks, self.clock_hz = float(bit_clocks), clock_hz
        self.do = LineDriver(do_pin)
        self.cmd = LineDriver(cmd_pin)
        self.rx = SioLine(di_pin, bit_clocks)
        self.log: List[Transaction] = []

    def command(self, device: int, command: int, aux1: int = 0, aux2: int = 0, *,
                at: Optional[float] = None, t0_us: float = 1000.0, t1_us: float = 800.0,
                write: Optional[Sequence[int]] = None, t3_us: float = 1200.0,
                frame: Optional[Sequence[int]] = None) -> Transaction:
        """Run one command; ``frame`` replaces the five bytes (a bad
        checksum, say)."""
        f = list(frame) if frame is not None else command_frame(device, command, aux1, aux2)
        c = float(self.do.now + 1 if at is None else at)
        self.cmd.at(c, 0)
        first = c + us(t0_us, self.clock_hz)
        end = self.do.send(f, first, self.bit_clocks)
        rise = end + us(t1_us, self.clock_hz)
        self.cmd.at(rise, 1)
        tr = Transaction(f, c, first, end, rise,
                         write=data_frame(write) if write is not None else None)
        self._t3 = us(t3_us, self.clock_hz)
        self.log.append(tr)
        return tr

    def answers(self, tr: Optional[Transaction] = None) -> List[WireByte]:
        """The bytes heard on DATA IN after ``tr``'s COMMAND fall."""
        tr = tr or self.log[-1]
        return self.rx.after(tr.cmd_fall)

    def drive(self, drive: Drive, cycle: int) -> None:
        self.do.drive(drive, cycle)
        self.cmd.drive(drive, cycle)

    def observe(self, lines: Lines) -> None:
        self.rx.observe(lines)
        tr = self.log[-1] if self.log else None
        if tr is not None and tr.write is not None and tr.write_start is None:
            got = self.rx.after(tr.cmd_rise)
            if got and got[0].value == ACK:
                tr.write_start = got[0].end + self._t3
                tr.write_end = self.do.send(tr.write, tr.write_start, self.bit_clocks)


class SioDevice(Model):
    """A device with ID ``ident``: decodes DATA OUT, watches COMMAND (both
    on pads the computer drives) and drives DATA IN (high when idle, as
    the bus pull-up holds it). A frame is the bytes that started while
    COMMAND was low; on COMMAND's rise, a frame for ``ident`` with a good
    checksum is answered ``ack_us`` later: ACK for Status (a read of
    ``status``), Read (``sector``), Write and Put (a write of
    ``len(sector)`` bytes), NAK for anything else; other frames are
    ignored (page 223). A read's C/E (``complete``) comes ``complete_us``
    after the ACK's end with the data frame back to back after it; a
    write's data frame is ACKed ``data_ack_us`` after its end (NAKed if
    its checksum or a stop bit is bad) and completed ``complete_us`` after
    that. ``bit_clocks`` is the device's own rate; ``corrupt`` adds 1 to a
    read's data checksum; ``nak_data`` NAKs every write frame (a device
    that finds it bad); ``mute`` hears and never answers."""

    def __init__(self, do_pin: PinSpec, cmd_pin: PinSpec, di_pin: PinSpec,
                 bit_clocks: float, clock_hz: float, ident: int, *,
                 status: Sequence[int] = (0x10, 0xFF, 0xE0, 0x00),
                 sector: Sequence[int] = (), complete: int = COMPLETE,
                 ack_us: float = 500.0, data_ack_us: float = 1000.0,
                 complete_us: float = 400.0, corrupt: bool = False,
                 mute: bool = False, nak_data: bool = False,
                 hear_clocks: Optional[float] = None) -> None:
        self.bit_clocks, self.clock_hz = float(bit_clocks), clock_hz
        self.nak_data = nak_data
        self.bus: Optional["DataInBus"] = None
        self.rx = SioLine(do_pin, hear_clocks or bit_clocks)
        self.cmdline = SioLine(cmd_pin, bit_clocks)
        self.tx = LineDriver(di_pin)
        self.ident, self.status, self.sector = ident, list(status), list(sector)
        self.complete, self.corrupt, self.mute = complete, corrupt, mute
        self.ack_us, self.data_ack_us, self.complete_us = ack_us, data_ack_us, complete_us
        self.frames: List[List[int]] = []       # every non-empty frame heard
        self.written: List[List[int]] = []      # the data of good write frames
        self._fall: Optional[int] = None
        self._write: Optional[Tuple[float, int]] = None     # (after cycle, bytes)
        self._level = 1

    def _reply(self, data: Sequence[int], at: float) -> float:
        return self.tx.send(data, at, self.bit_clocks)

    def drive(self, drive: Drive, cycle: int) -> None:
        if self.bus is None:
            self.tx.drive(drive, cycle)

    def observe(self, lines: Lines) -> None:
        self.rx.observe(lines)
        self.cmdline.observe(lines)
        level, cycle = self.cmdline.level, lines.cycle
        if self._level == 1 and level == 0:
            self._fall = cycle
            self._write = None
        elif self._level == 0 and level == 1 and self._fall is not None:
            self._on_rise(cycle)
        self._level = level
        if self._write is not None:
            after, n = self._write
            got = self.rx.after(after)
            if len(got) >= n:
                self._write = None
                data = [b.value for b in got[:n]]
                good = (frame_ok(data) and all(b.framing_ok for b in got[:n])
                        and not self.nak_data)
                end = self._reply([ACK if good else NAK],
                                  got[n - 1].end + us(self.data_ack_us, self.clock_hz))
                if good:
                    self.written.append(data[:-1])
                    self._reply([self.complete], end + us(self.complete_us, self.clock_hz))

    def _on_rise(self, cycle: int) -> None:
        got = self.rx.after(self._fall)
        frame = [b.value for b in got]
        if frame:
            self.frames.append(frame)
        if (len(frame) != 5 or not frame_ok(frame) or frame[0] != self.ident
                or not all(b.framing_ok for b in got) or self.mute):
            return
        cmd = frame[1]
        at = cycle + us(self.ack_us, self.clock_hz)
        if cmd in (STATUS, READ):
            end = self._reply([ACK], at)
            data = list(self.status if cmd == STATUS else self.sector)
            out = data_frame(data)
            if self.corrupt:
                out[-1] = (out[-1] + 1) & 0xFF
            self._reply([self.complete] + out, end + us(self.complete_us, self.clock_hz))
        elif cmd in (WRITE, PUT):
            end = self._reply([ACK], at)
            self._write = (end - self.bit_clocks / 2, len(self.sector) + 1)
        else:
            self._reply([NAK], at)


class DataInBus(Model):
    """DATA IN shared by several model devices on one ``ui`` pad: the line
    is low while any device drives it low, else high (the bus pull-up);
    a ``ui`` pad takes one drive, so the bus drives it for them. Add it
    to the bench after the devices."""

    def __init__(self, pin: PinSpec, devices: Sequence[SioDevice]) -> None:
        self.pad = pad_of(pin)
        self.devices = list(devices)
        for d in self.devices:
            d.bus = self

    def drive(self, drive: Drive, cycle: int) -> None:
        level = 1
        for d in self.devices:
            level &= d.tx.advance(cycle)
        drive.set(self.pad, level)
