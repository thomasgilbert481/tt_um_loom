"""Reference model of PJON over SoftwareBitBang (PJDL), mode 1.

Written from the PJON repository (github.com/gioblu/PJON, master 309a7fd,
read 2026-12-18), never from firmware/pjon_node.loom:

* ``src/strategies/SoftwareBitBang/specification/PJDL-specification-v5.0.md``
  "Communication modes": mode 1 padding bit 110 us, data bit 44 us,
  keep-busy bit 11 us, latency 13 us, timeout 20 us a byte; the tolerance
  table: padding bit and data bit -5 us +17 us, keep-busy bit -5 us +10 us.
  "Byte transmission": a synchronization pad (a high padding bit and a low
  data bit) before every byte, 8 data bits LSB first, high = 1. "Frame
  transmission": a frame initializer of 3 pads before the bytes; the line is
  analysed before sending. "Synchronous response": the sender cyclically
  sends a high 1/4 data bit; the receiver synchronises to the falling edge
  of the last high bit and sends its response prepended with an additional
  pad; the response timeout is 20 us times the frame length plus the
  latency. "Physical layer": a pull-down on the line (idle low).
* ``src/strategies/SoftwareBitBang/SoftwareBitBang.h``: ``can_start`` (the
  line low for SPACER/2 + SPACER/2 + WIDTH/2 + 9 WIDTH, then LATENCY, then
  a random part: 541 us before the random part in mode 1), ``send_frame``
  (``pulse(3)`` then ``send_byte`` per byte; ``SWBB_PREAMBLE`` 1 in
  ``Timing.h`` means no preamble), ``send_response`` (``pulse(1)`` then
  ``send_byte(response)``: two pads, then the byte), ``receive_response``.
  ``Timing.h`` gives ``SWBB_ACCEPTANCE`` 56 us for a padding bit's minimum
  (the ATmega328 16 MHz table and the default), ``SWBB_RESPONSE_OFFSET`` 20.
* ``specification/PJON-protocol-specification-v4.0.md``: the packet (id,
  header, length of the whole packet, CRC8 of those three, payload, end
  CRC8 for packets up to 15 bytes); header bit 2 is ACK, id 0 broadcast
  (never acknowledged); the acknowledgement byte is 6, as the "Packet
  transmission" drawing of the PJON text and the "Synchronous response"
  drawing of the PJDL text show it (``PJON_ACK`` in ``PJONDefines.h`` was
  not read: unchecked).
* ``src/utils/crc/PJON_CRC8.h``: CRC8 0x97 in the implicit +1 notation,
  reflected, initial value 0, ``crc = roll(byte, crc)`` LSB first; the end
  CRC is computed over every byte before it (the implementation's
  ``compute(data, length - 1)``; unchecked against the text, which says
  only "appended at the end").

Times are in microseconds; ``cpu`` is the bench's clocks per microsecond
of the protocol (45.45 at the real rate, less in a scaled run).
"""

from __future__ import annotations

from typing import Iterable, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

PAD_US = 110.0              # padding bit, mode 1
BIT_US = 44.0               # data bit
KEEP_BUSY_US = 11.0         # keep-busy bit
LATENCY_US = 13.0
TOL = (-5.0, 17.0)          # padding and data bit tolerance, mode 1
ACCEPTANCE_US = 56.0        # Timing.h SWBB_ACCEPTANCE
RESPONSE_OFFSET_US = 20.0   # Timing.h SWBB_RESPONSE_OFFSET
CAN_START_US = PAD_US + BIT_US / 2 + 9 * BIT_US + LATENCY_US     # 541 us
ACK = 6
HEADER_ACK = 0x04


def crc8(data: Iterable[int], crc: int = 0) -> int:
    """PJON_CRC8.h ``compute``."""
    for b in data:
        for _ in range(8):
            mix = (crc ^ b) & 1
            crc >>= 1
            if mix:
                crc ^= 0x97
            b >>= 1
    return crc


def packet(dest: int, header: int, payload: Sequence[int]) -> List[int]:
    """A local-mode CRC8 packet: id, header, length, CRC8, payload, CRC8."""
    head = [dest, header, len(payload) + 5]
    head.append(crc8(head))
    body = head + list(payload)
    return body + [crc8(body)]


def response_timeout_us(length: int) -> float:
    return length * RESPONSE_OFFSET_US + LATENCY_US


def byte_cells(b: int) -> List[Tuple[int, float]]:
    """One byte on the line: ``[(level, us)]``, its pad first."""
    cells = [(1, PAD_US), (0, BIT_US)]
    cells += [((b >> i) & 1, BIT_US) for i in range(8)]
    return cells


def frame_cells(data: Sequence[int], pads: int = 3) -> List[Tuple[int, float]]:
    """``pads`` lone pads (3: the frame initializer; 1: the response's
    extra pad), then every byte."""
    cells: List[Tuple[int, float]] = []
    for _ in range(pads):
        cells += [(1, PAD_US), (0, BIT_US)]
    for b in data:
        cells += byte_cells(b)
    return cells


def runs(cells: Sequence[Tuple[int, float]]) -> List[Tuple[int, float, int]]:
    """Merge equal neighbours: ``[(level, us, cells merged)]``. The last
    low run ends with the frame (the line stays low after it)."""
    out: List[Tuple[int, float, int]] = []
    for level, us in cells:
        if out and out[-1][0] == level:
            out[-1] = (level, out[-1][1] + us, out[-1][2] + 1)
        else:
            out.append((level, us, 1))
    return out


def line_runs(edges: Sequence[Tuple[int, int]], start: int, n: int
              ) -> List[Tuple[int, int]]:
    """``n`` runs of the line from the edge at cycle ``start``:
    ``[(level, clocks)]``."""
    i = [c for c, _ in edges].index(start)
    out = []
    for k in range(n):
        c0, lv = edges[i + k]
        c1 = edges[i + k + 1][0]
        out.append((lv, c1 - c0))
    return out


def check_runs(measured, expected, cpu: float) -> List[str]:
    """Every run within the tolerance of its nominal width: each cell of a
    run may be up to 5 us short or 17 us long (PJDL tolerance table)."""
    bad = []
    for k, ((lv, clk), (elv, us, cells)) in enumerate(zip(measured, expected)):
        lo = (us + TOL[0]) * cpu
        hi = (us + TOL[1] * cells) * cpu
        if lv != elv or not lo <= clk <= hi:
            bad.append("run %d: level %d %.1f us, want level %d %.1f us"
                       % (k, lv, clk / cpu, elv, us))
    return bad


class PjonBus(Model):
    """The line: the OR of every driver (a node drives it only high, or
    holds it while it sends; the pull-down has it otherwise). The chip's TX
    pins count as they were in the cycle before. :attr:`edges` records
    every change as ``(cycle, level)``."""

    def __init__(self, nodes: Iterable = (), tx: Sequence[PinSpec] = ("OUT0",),
                 rx: Sequence[PinSpec] = ("IN0",)) -> None:
        self.nodes = list(nodes)
        self.tx_pads = [pad_of(p) for p in tx]
        self.rx_pads = [pad_of(p) for p in rx]
        self.level = 0
        self.edges: List[Tuple[int, int]] = []
        self._chip = 0

    def drive(self, drive: Drive, cycle: int) -> None:
        level = self._chip
        for node in self.nodes:
            level |= node.level
        if level != self.level:
            self.edges.append((cycle, level))
        self.level = level
        for pad in self.rx_pads:
            drive.set(pad, level)

    def observe(self, lines: Lines) -> None:
        chip = 0
        for pad in self.tx_pads:
            chip |= lines.get(pad)
        self._chip = chip
        for node in self.nodes:
            node.clock(self.level, lines.cycle)


class PjonNode:
    """A model node, written from the specification text above.

    :meth:`send` plays a frame (3 pads and the bytes) from a given cycle,
    then, if ``keep_busy`` cycles are asked for, the keep-busy bit (high 11
    us, then low 11 us while it looks at the line) until the line is high
    in a low half (a response has begun) or the response timeout is over.
    With ``ack_id`` set it answers a packet addressed to that id with ACK
    in its header, decoded from the line, as ``send_response`` does: after
    the line has risen and fallen, two pads and the byte 6."""

    def __init__(self, cpu: float, ack_id: Optional[int] = None) -> None:
        self.cpu = cpu
        self.ack_id = ack_id
        self.level = 0
        self.plan: List[Tuple[int, int]] = []       # (level, until cycle)
        self.kb_left = 0
        self.kb_low_until = 0
        self.saw_response = False
        self._seen: List[Tuple[int, int]] = []
        self._prev = 0
        self._armed = 0      # 1 waiting for a rise, 2 for the fall, then send

    def _clk(self, us: float) -> int:
        return int(round(us * self.cpu))

    def send(self, data: Sequence[int], at: int, keep_busy: bool = False,
             pads: int = 3) -> None:
        t = at
        for level, us in frame_cells(data, pads):
            t += self._clk(us)
            self.plan.append((level, t))
        if keep_busy:
            self.kb_left = int(response_timeout_us(len(data))
                               // (2 * KEEP_BUSY_US)) + 1

    def clock(self, line: int, cycle: int) -> None:
        if line != self._prev:
            self._seen.append((cycle, line))
            self._prev = line
        if self.plan:
            level, until = self.plan[0]
            self.level = level
            if cycle + 1 >= until:
                self.plan.pop(0)
                if not self.plan:
                    self.level = 0
                    self.kb_low_until = cycle
            return
        if self.kb_left and not self.saw_response:
            if self.level == 1 and cycle >= self.kb_low_until:
                self.level = 0
                self.kb_low_until = cycle + self._clk(KEEP_BUSY_US)
            elif self.level == 0 and line and cycle > self.kb_low_until \
                    - self._clk(KEEP_BUSY_US) + 2:
                self.saw_response = True
            elif self.level == 0 and cycle >= self.kb_low_until:
                self.kb_left -= 1
                if self.kb_left:
                    self.level = 1
                    self.kb_low_until = cycle + self._clk(KEEP_BUSY_US)
            return
        if self._armed == 1 and line:
            self._armed = 2
        elif self._armed == 2 and not line:
            self._armed = 0
            self.send([ACK], cycle, pads=1)

    def arm_response(self) -> None:
        """Answer the packet now ending: wait for the line to rise and fall
        (a keep-busy bit), then send the response."""
        self._armed = 1
