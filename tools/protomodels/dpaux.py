"""Reference model of the DisplayPort AUX channel (native transactions).

Written from the VESA DisplayPort Standard, Version 1, Revision 1a (11 January
2008), the last revision VESA gave away; sections and pages below are that
document's. Cross-checked against two open implementations:

* Linux ``include/drm/display/drm_dp.h`` (master, read 2026-12-27): lines 85
  (``DP_AUX_MAX_PAYLOAD_BYTES 16``), 91-92 (native write 0x8, read 0x9), 94-97
  (native reply ACK 0, NACK 1, DEFER 2, mask 3), 107-116 (``DP_DPCD_REV``
  0x000, ``DP_MAX_LINK_RATE`` 0x001, ``DP_MAX_LANE_COUNT`` 0x002), 588 and 598
  (``DP_LINK_BW_SET`` 0x100, ``DP_LANE_COUNT_SET`` 0x101);
* hamsternz/DisplayPort_Verilog ``src/auxch/aux_interface.v`` (MIT, Mike
  Field): line 109 (half-bit 50 clocks at 100 MHz, 0.5 us), 248-254 (preamble
  half-bits 0101..., a 0 is low then high), 264 and 288 (sync end and STOP as
  half-bits 1111 0000), 276-279 (a data bit b is the half-bits b, ~b, most
  significant bit first), 408 (its receiver locks on 0101010111110000). It
  sends 16 zeros before the sync end, fewer than the 26 the standard asks.

Figures and where they are (all from the standard; those with no second
source are marked "standard only"):

* Line code (1.6.1.2 p.27, 3.4 figure 3-3 p.149): Manchester-II, most
  significant bit first; a 0 is a low-to-high transition in the middle of the
  bit (so low then high) and a 1 high then low. Same in aux_interface.v.
* UI (table 3-3 p.151): 0.4 / 0.5 / 0.6 us min / nominal / max, "the bit rate
  of 1Mbps including the overhead of ManchesterII coding", so the UI is a
  half-bit and a bit is two UI. Variation inside one transaction at most
  0.04 UI at the transmitter, 0.05 UI at the receiver (standard only).
* Preamble (3.4.1 p.149-150): 10 to 16 pre-charge zeros, then the AUX Sync
  pattern: 16 zeros (26 to 32 zeros in all), then AUX+ high for two bit
  periods and low for two (2 us each at 1 Mbit/s), a Manchester violation.
* STOP (3.4.1 p.150): high two bit periods, low two, then release at once.
  The replier lets the bus park at least 10 ns before its own pre-charge.
* Syntax (2.4 p.95-96, 2.4.3 and 2.4.4 p.99-100): request = SYNC,
  COMM3:0|ADDR19:16, ADDR15:8, ADDR7:0, LEN7:0, then for a write LEN+1 data
  bytes, STOP. Reply = SYNC, COMM3:0|0000, then data, STOP. At most 16 data
  bytes (table 2-45 p.96).
* Commands (2.4.1 p.96-97): request bit 3 = 1 native, bits 2:0 000 write,
  001 read. Reply bits 1:0 native: 00 ACK, 01 NACK, 10 DEFER; bits 3:2 the
  I2C-over-AUX field, 00 unless the native field is ACK. A NACK to a write is
  followed by M, the bytes written; a write to an address the sink does not
  support is NACKed with M = 0; a READ of an unsupported address is ACKed
  with zeros, not NACKed.
* Time-outs (2.4.2 p.98): the replier starts its reply within 300 us of the
  end of the request's STOP; the requester waits 400 us from the end of its
  STOP before it may start again (standard only).
* DPCD receiver capability field (table 2-52 p.120-123): 00000h DPCD_REV
  (11h for 1.1), 00001h MAX_LINK_RATE (06h 1.62, 0Ah 2.7 Gbit/s per lane),
  00002h MAX_LANE_COUNT (bits 4:0, bit 7 ENHANCED_FRAME_CAP), 00003h
  MAX_DOWNSPREAD (bit 0 must be 1 for a 1.1 sink), 00004h NORP, 00005h
  DOWNSTREAMPORT_PRESENT, 00006h MAIN_LINK_CHANNEL_CODING (bit 0 8B/10B),
  00007h DOWN_STREAM_PORT_COUNT, 00008h to 0000Bh receiver port capabilities.

The line here is single-ended: the level of AUX+ as a board's differential
transceiver gives it (1 = AUX+ above AUX-). Idle (nobody driving) reads 0:
the source's 100 kohm pull-down on AUX+ (3.4 p.149) is the program's choice
of fail-safe level, stated in the firmware headers.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Model, pad_of

UI_US = (0.4, 0.5, 0.6)          # table 3-3
TX_UI_VARIATION = 0.04           # of a UI, table 3-3
PRECHARGE = (10, 16)             # 3.4.1
SYNC_ZEROS = 16
TOTAL_ZEROS = (26, 32)
REPLY_START_US = 300.0           # 2.4.2, replier
REPLY_TIMEOUT_US = 400.0         # 2.4.2, requester
MAX_BYTES = 16                   # table 2-45

NATIVE_WRITE, NATIVE_READ = 0x8, 0x9
ACK, NACK, DEFER = 0x0, 0x1, 0x2

SYNC_END = (1, 1, 1, 1, 0, 0, 0, 0)     # half-bits: high 2 bits, low 2 bits
STOP = SYNC_END

#: A DPCD 1.1 sink's receiver capability field (table 2-52): rev 1.1,
#: 2.7 Gbit/s, four lanes with enhanced framing, 0.5 % down-spread, one
#: receiver port, no downstream port, 8B/10B, no local EDID.
RECEIVER_CAPS = (0x11, 0x0A, 0x84, 0x01, 0x00, 0x00, 0x01, 0x00,
                 0x00, 0x00, 0x00, 0x00)
LINK_CONFIG = 0x100              # LINK_BW_SET .. TRAINING_LANE0_SET, writable
LINK_CONFIG_SIZE = 4


def request(cmd: int, addr: int, length: int = 1,
            data: Sequence[int] = ()) -> List[int]:
    """The bytes of a native request (2.4.3): ``length`` bytes to read, or
    the ``data`` to write (its length then sets LEN)."""
    if data:
        length = len(data)
    assert 1 <= length <= MAX_BYTES and 0 <= addr < 1 << 20
    head = [(cmd << 4) | (addr >> 16), (addr >> 8) & 0xFF, addr & 0xFF,
            length - 1]
    return head + [d & 0xFF for d in data]


def reply(code: int, data: Sequence[int] = ()) -> List[int]:
    """The bytes of a reply (2.4.4): COMM3:0|0000 then the data."""
    return [(code & 0xF) << 4] + [d & 0xFF for d in data]


def halves(data: Sequence[int], zeros: int = 32) -> List[int]:
    """The half-bit levels of a whole transaction (3.4.1): ``zeros`` zeros
    (pre-charge and sync), the sync end, the bytes MSB first, the STOP."""
    out: List[int] = []
    for _ in range(zeros):
        out += [0, 1]
    out += SYNC_END
    for byte in data:
        for i in range(7, -1, -1):
            b = (byte >> i) & 1
            out += [b, 1 - b]
    out += STOP
    return out


# ------------------------------------------------------------------ the sink
class Dpcd:
    """A small DPCD: the receiver capability field at 00000h (read only) and
    the link configuration at 00100h..00103h (read and write); every other
    address reads 0 and refuses writes, as 2.4.1.2 says a sink must."""

    def __init__(self, caps: Sequence[int] = RECEIVER_CAPS) -> None:
        self.caps = list(caps)
        self.link = [0] * LINK_CONFIG_SIZE

    def read(self, addr: int) -> int:
        if addr < len(self.caps):
            return self.caps[addr]
        if LINK_CONFIG <= addr < LINK_CONFIG + LINK_CONFIG_SIZE:
            return self.link[addr - LINK_CONFIG]
        return 0

    def write(self, addr: int, value: int) -> bool:
        if LINK_CONFIG <= addr < LINK_CONFIG + LINK_CONFIG_SIZE:
            self.link[addr - LINK_CONFIG] = value & 0xFF
            return True
        return False

    def answer(self, req: Sequence[int]) -> Optional[List[int]]:
        """The reply to the request bytes ``req``, or None for a request
        that is not well formed (no reply: the source times out)."""
        if len(req) < 4:
            return None
        cmd = req[0] >> 4
        addr = ((req[0] & 0xF) << 16) | (req[1] << 8) | req[2]
        n = req[3] + 1
        if cmd == NATIVE_READ and len(req) == 4:
            return reply(ACK, [self.read(addr + i) for i in range(n)])
        if cmd == NATIVE_WRITE and len(req) == 4 + n:
            for i in range(n):
                if not self.write(addr + i, req[4 + i]):
                    return reply(NACK, [i])
            return reply(ACK)
        if cmd in (NATIVE_READ, NATIVE_WRITE):
            return None
        return reply(NACK)          # I2C-over-AUX: not held by this sink


# ---------------------------------------------------------------- the decoder
class Transaction:
    """One transaction seen on the line."""

    def __init__(self) -> None:
        self.edges: List[Tuple[int, int]] = []    # (cycle, level after)
        self.zeros = 0
        self.data: List[int] = []
        self.errors: List[str] = []
        self.ui: List[float] = []                 # each run / its half-bits
        self.u = 0.0
        self.start = self.stop_end = 0            # cycles

    @property
    def ok(self) -> bool:
        return not self.errors

    def __repr__(self) -> str:
        return "Transaction(%s, zeros=%d, %s)" % (
            [hex(b) for b in self.data], self.zeros, self.errors or "ok")


def parse_halves(h: Sequence[int], tr: Transaction) -> None:
    i = 0
    while list(h[i:i + 2]) == [0, 1]:
        tr.zeros += 1
        i += 2
    if tuple(h[i:i + 8]) != SYNC_END:
        tr.errors.append("no sync end after %d zeros" % tr.zeros)
        return
    i += 8
    bits: List[int] = []
    while i + 2 <= len(h) and h[i] != h[i + 1]:
        bits.append(h[i])
        i += 2
    if tuple(h[i:i + 8]) != STOP:
        tr.errors.append("no STOP after %d bits" % len(bits))
    if len(bits) % 8:
        tr.errors.append("%d bits is not whole bytes" % len(bits))
    for k in range(0, len(bits) - 7, 8):
        tr.data.append(int("".join(map(str, bits[k:k + 8])), 2))


class AuxDecoder:
    """Cuts the line into transactions by its edges and decodes each: the UI
    comes from the first runs of the preamble, every run is rounded to whole
    UI (the measured length of each is kept in ``ui``), and the half-bits are
    parsed against 3.4.1 and 2.4. A transaction ends when the line has been
    low for 8 UI after a falling edge."""

    def __init__(self) -> None:
        self.done: List[Transaction] = []
        self.cur: Optional[Transaction] = None
        self.level = 0
        self.last_edge = 0

    def clock(self, level: int, cycle: int) -> None:
        if level != self.level:
            if self.cur is None:
                self.cur = Transaction()
            self.cur.edges.append((cycle, level))
            self.level, self.last_edge = level, cycle
        elif self.cur is not None and level == 0 and len(self.cur.edges) > 4:
            e = self.cur.edges
            u = sorted(b[0] - a[0] for a, b in zip(e[:9], e[1:9]))[3]
            if cycle - self.last_edge > 8 * u:
                self._close(self.cur, u)
                self.cur = None

    def _close(self, tr: Transaction, u: float) -> None:
        e = tr.edges
        h = [0]
        for (c0, lv), (c1, _) in zip(e, e[1:]):
            n = max(1, int(round((c1 - c0) / u)))
            tr.ui.append((c1 - c0) / n)
            h += [lv] * n
        h += [0] * 4
        tr.u = sum(tr.ui) / len(tr.ui)
        tr.start = int(e[0][0] - tr.u)
        tr.stop_end = int(e[-1][0] + 4 * tr.u)
        parse_halves(h, tr)
        self.done.append(tr)


# ------------------------------------------------------------ line and nodes
class _Sender:
    """Plays half-bit levels at a UI in clocks (a float, so any UI)."""

    def __init__(self) -> None:
        self.marks: List[Tuple[int, int]] = []    # (cycle, level) changes
        self.end = -1

    def schedule(self, start: int, levels: Sequence[int], ui: float) -> None:
        self.marks = [(start + int(round(i * ui)), lv) for i, lv in enumerate(levels)]
        self.end = start + int(round(len(levels) * ui))

    def driving(self, cycle: int) -> bool:
        return bool(self.marks) and self.marks[0][0] <= cycle < self.end

    def level(self, cycle: int) -> int:
        lv = 0
        for c, v in self.marks:
            if c > cycle:
                break
            lv = v
        return lv


class AuxNode:
    """Base of the model ends: a sender and its own decoder of the line."""

    def __init__(self, us: float, ui_us: float = UI_US[1], zeros: int = 32) -> None:
        self.us, self.ui, self.zeros = us, ui_us * us, zeros
        self.tx = _Sender()
        self.rx = AuxDecoder()
        self.seen = 0

    def send(self, data: Sequence[int], at: int) -> None:
        self.tx.schedule(at, halves(data, self.zeros), self.ui)

    def clock(self, level: int, cycle: int) -> None:
        self.rx.clock(level, cycle)
        while self.seen < len(self.rx.done):
            tr = self.rx.done[self.seen]
            self.seen += 1
            self.heard(tr, cycle)

    def heard(self, tr: Transaction, cycle: int) -> None:
        """A transaction (possibly its own) has ended on the line."""


class AuxSinkNode(AuxNode):
    """A model sink: answers well-formed requests from ``dpcd`` after
    ``delay_us`` from the end of the STOP; DEFERs the first ``defer``
    requests; ``silent`` never answers."""

    def __init__(self, us: float, dpcd: Optional[Dpcd] = None, *,
                 delay_us: float = 20.0, defer: int = 0, silent: bool = False,
                 **kw) -> None:
        super().__init__(us, **kw)
        self.dpcd = dpcd or Dpcd()
        self.delay_us, self.defer, self.silent = delay_us, defer, silent
        self.requests: List[Transaction] = []
        self.mine = False

    def heard(self, tr: Transaction, cycle: int) -> None:
        if self.mine:
            self.mine = False
            return
        self.requests.append(tr)
        if self.silent or not tr.ok:
            return
        if self.defer:
            self.defer -= 1
            ans: Optional[List[int]] = reply(DEFER)
        else:
            ans = self.dpcd.answer(tr.data)
        if ans is not None:
            self.mine = True
            self.send(ans, max(cycle + 1, tr.stop_end + int(self.delay_us * self.us)))


class AuxSourceNode(AuxNode):
    """A model source: sends requests; the replies are its decoder's."""

    def request(self, data: Sequence[int], at: int) -> None:
        self.send(data, at)


class AuxLine(Model):
    """The AUX line between the chip and model ends. Each chip end is a
    ``(TX, DE, RX)`` pin triple: TX the data level, DE the transceiver's
    direction (1 = the chip drives), RX the line as the transceiver's
    receiver gives it. The line is the driving end's level, 0 when nobody
    drives; two ends driving at once are counted in ``contention``. The
    chip pins are registered outputs, so the line follows them a cycle
    later, as a transceiver would."""

    def __init__(self, ends: Sequence[Tuple[str, str, str]] = (("OUT0", "OUT1", "IN0"),),
                 nodes: Sequence[AuxNode] = ()) -> None:
        self.ends = [tuple(pad_of(p) for p in e) for e in ends]
        self.nodes = list(nodes)
        self.decoder = AuxDecoder()
        self.chip = [(0, 0)] * len(self.ends)     # (tx, de) last seen
        self.line = 0
        self.contention = 0
        self.trace: List[Tuple[int, int]] = []    # (cycle, level) changes

    def _resolve(self, cycle: int) -> int:
        drivers = [tx for tx, de in self.chip if de]
        drivers += [n.tx.level(cycle) for n in self.nodes if n.tx.driving(cycle)]
        if len(drivers) > 1:
            self.contention += 1
        return drivers[0] if drivers else 0

    def drive(self, drive, cycle: int) -> None:
        self.line = self._resolve(cycle)
        for _, _, rx in self.ends:
            drive.set(rx, self.line)

    def observe(self, lines) -> None:
        cycle = lines.cycle
        self.chip = [(lines.get(tx), lines.get(de)) for tx, de, _ in self.ends]
        if not self.trace or self.trace[-1][1] != self.line:
            self.trace.append((cycle, self.line))
        self.decoder.clock(self.line, cycle)
        for n in self.nodes:
            n.clock(self.line, cycle)
