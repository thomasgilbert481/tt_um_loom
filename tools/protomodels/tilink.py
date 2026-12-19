"""The TI graphing-calculator link (the 2.5 mm "D-BUS" jack of the TI-82,
83, 84, 89 and their relatives): two open-drain lines, a model calculator
and a wire checker, at the clock level, for ``tools.protomodels.bench``.

Written from the sources below, never from the Loom firmware
(``firmware/tilink_node.loom``):

* [G] T. Singer and R. Lievin, "TI Link Guide" (link_guide, tilp project;
  read at merthsoft.com/linkguide), "Hardware Link Protocol": a red/tip and
  a white/ring line, both open drain with a pull-up, high only when nobody
  pulls; "The Texas Instruments Hardware Byte-Transfer Protocol": the
  sender activates one line, the receiver acknowledges on the other, the
  sender releases, the receiver releases; a 0 changes the red wire first,
  a 1 the white wire first; eight bits a byte, least significant first, no
  byte framing; an error is both lines active "for ~250us"; "a maximum bit
  time of 2 seconds else link time-out will occur"; 16 to 18 kbit/s on the
  6 MHz Z80 models, 45 to 50 on the 10 MHz ones.
* [G83] the same guide, TI-83+ "Packet formats": machine id (1 byte),
  command id (1), length of data (2), data (n), checksum (2, only with
  data) = the low 16 bits of the sum of the data bytes; all 2-byte integers
  little endian; ACK 0x56, checksum error 0x5A, CTS 0x09, EOT 0x92, RDY
  0x68 carry no data; VAR 0x06, DATA 0x15, SKIP/EXIT 0x36, DEL 0x88, REQ
  0xA2, RTS 0xC9 do; machine ids 0x23 (computer to a TI-83+/84+) and 0x73
  (a TI-83+/84+).
* [L] libticables (tilp, tilibs commit 6dba390), src/linux/link_par.cc
  lines 118-186 (``par_put``: pull, wait for the other line low, release,
  wait for it high) and 188-251 (``par_get``: wait for either line low,
  white low = 1, acknowledge on the other line, wait for the sender's line
  high, release); src/ticables.h line 52, ``DFLT_TIMEOUT 15``, 1.5 s for
  each wait (timeout.h: tenths of a second).
* [P] libticalcs (same commit), src/dbus_pkt.cc lines 214-223: a packet
  without data goes as four bytes, length 0; 228-239: data and the
  checksum, low byte first; 188: length 0 on a data packet is 65536;
  505-514: the commands read with data (VAR, DATA, SKIP, 0x47, REQ, 0xB7,
  RTS).

Unchecked: no source gives a minimum time for any phase of a bit (the link
is self-timed) nor the calculators' own time-outs; [G]'s 2 s bit time and
[L]'s 1.5 s wait are the computer side's. The model calculator's speed is a
parameter, not a property of a real calculator.

Times are in microseconds; a bench converts with ``us``, the clocks per
microsecond (45.45 at the signed-off 45.45 MHz, 22 ns a clock).

:func:`check` decodes the wire alone (the edges :class:`TiBus` records,
with who pulled which line), so it judges a Loom node and a model by the
same rules: every bit must go idle, one line low, both low, the first line
released, idle, in that order.
"""

from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.bench import UIO, Drive, Lines, Model, PinSpec, pad_of

TIP, RING = 0, 1                       # red, white ([G])
LINES = ("tip", "ring")

#: (value, source)
TIMING: Dict[str, Tuple[float, str]] = {
    "bit_time_max": (2_000_000, "[G] 'maximum bit time of 2 seconds'"),
    "wait_max_pc": (1_500_000, "[L] ticables.h:52 DFLT_TIMEOUT 15 (tenths of s)"),
    "abort_low": (250, "[G] both lines active ~250 us (approximate)"),
}

C_VAR, C_CTS, C_DATA, C_SKIP = 0x06, 0x09, 0x15, 0x36
C_ACK, C_ERR, C_RDY, C_DEL, C_EOT, C_REQ, C_RTS = 0x56, 0x5A, 0x68, 0x88, 0x92, 0xA2, 0xC9
#: Commands followed by data and a checksum ([P] 505-514, [G83] for DEL).
DATA_CMDS = frozenset({0x06, 0x15, 0x36, 0x47, 0x88, 0xA2, 0xB7, 0xC9})
MID_PC_83P, MID_83P = 0x23, 0x73


def checksum(data: Sequence[int]) -> int:
    """[G83]: the low 16 bits of the sum of the data bytes."""
    return sum(data) & 0xFFFF


def packet(mid: int, cid: int, data: Optional[Sequence[int]] = None,
           *, bad_sum: bool = False) -> List[int]:
    """The bytes of one packet ([G83], [P]); ``bad_sum`` spoils the checksum."""
    if data is None:
        return [mid, cid, 0, 0]
    n = len(data) & 0xFFFF
    s = checksum(data) ^ (0x0101 if bad_sum else 0)
    return [mid, cid, n & 0xFF, n >> 8] + list(data) + [s & 0xFF, s >> 8]


def parse(stream: Sequence[int]) -> Tuple[List[dict], List[int]]:
    """Split a byte stream into packets. Returns ``(packets, rest)``; each
    packet ``{"mid", "cid", "length", "data", "sum_ok", "bytes"}``."""
    out, i, b = [], 0, list(stream)
    while len(b) - i >= 4:
        mid, cid, n = b[i], b[i + 1], b[i + 2] | b[i + 3] << 8
        if cid not in DATA_CMDS:
            out.append(dict(mid=mid, cid=cid, length=n, data=None, sum_ok=True,
                            bytes=b[i:i + 4]))
            i += 4
            continue
        size = n or 65536
        if len(b) - i < 4 + size + 2:
            break
        data = b[i + 4:i + 4 + size]
        got = b[i + 4 + size] | b[i + 5 + size] << 8
        out.append(dict(mid=mid, cid=cid, length=n, data=data,
                        sum_ok=got == checksum(data), bytes=b[i:i + 6 + size]))
        i += 6 + size
    return out, b[i:]


def _od_pad(pin: PinSpec):
    pad = pad_of(pin)
    if pad[0] != UIO:
        raise ValueError("TI link lines must be bidirectional (uio) pads, got %r" % (pin,))
    return pad


class Agent:
    """A model on the link: each cycle it sees both lines (1 = released)
    and says which it pulls low from the next cycle on."""

    name = "agent"

    def clock(self, tip: int, ring: int, cycle: int) -> Tuple[bool, bool]:
        return False, False


class TiBus(Model):
    """Tip and ring, each an open-drain line on one or more ``uio`` pads
    with the board's pull-up ([G]). A Loom thread's pull on one of a line's
    pads reaches the line's other pads one cycle later, as through a board
    wire; agents pull the whole line. Build the bench with
    ``pullups=bus.pullups``.

    Recorded: :attr:`edges`, ``(cycle, tip, ring, tip_by, ring_by)`` at every
    change of either line, ``*_by`` the set of drivers pulling that line
    (``"chip:uio<n>"`` with ``n`` the tip pad of that Loom end, or an
    agent's name), and the idle state at cycle -1.
    """

    def __init__(self, tip: Sequence[PinSpec] = ("BIDIR0",),
                 ring: Sequence[PinSpec] = ("BIDIR1",)) -> None:
        self.lines = [[_od_pad(p) for p in tip], [_od_pad(p) for p in ring]]
        self.masks = [sum(1 << b for _, b in pads) for pads in self.lines]
        if len(self.lines[0]) != len(self.lines[1]):
            raise ValueError("one tip pad and one ring pad for each Loom end")
        # A Loom end is named by its tip pad, on both lines.
        self._names = ["chip:uio%d" % b for _, b in self.lines[0]]
        self.agents: List[Agent] = []
        self.level = (1, 1)
        self.edges: List[tuple] = [(-1, 1, 1, frozenset(), frozenset())]
        self._agent = (False, False)
        self._chip = 0
        self._by: List[set] = [set(), set()]

    @property
    def pullups(self) -> int:
        return self.masks[0] | self.masks[1]

    def add(self, agent: Agent) -> Agent:
        self.agents.append(agent)
        return agent

    def drive(self, drive: Drive, cycle: int) -> None:
        for i in (TIP, RING):
            for pad in self.lines[i]:
                if self._agent[i] or self._chip & self.masks[i] & ~(1 << pad[1]):
                    drive.pull_low(pad)

    def observe(self, lines: Lines) -> None:
        cycle = lines.cycle
        level = tuple(int((lines.uio & m) == m) for m in self.masks)
        chip = lines.uio_oe & ~lines.uio_out & self.pullups
        by = [set(self._names[k] for k, (_, b) in enumerate(self.lines[i]) if chip >> b & 1)
              | (self._by[i] if self._agent[i] else set()) for i in (TIP, RING)]
        if level != self.level:
            self.edges.append((cycle,) + level + (frozenset(by[0]), frozenset(by[1])))
            self.level = level
        pull = [False, False]
        names: List[set] = [set(), set()]
        for agent in self.agents:
            got = agent.clock(level[0], level[1], cycle)
            for i in (TIP, RING):
                if got[i]:
                    pull[i] = True
                    names[i].add(agent.name)
        self._agent, self._chip, self._by = tuple(pull), chip, names


class TiCalc(Agent):
    """A model calculator (or computer) on the link, run by a generator that
    yields cycle counts; its pulls are registered (driven the next cycle).

    It sends what :meth:`send` queues and receives everything else into
    :attr:`received`. ``ack_us`` is how long it takes to acknowledge a bit
    and ``hold_us`` how long it keeps a line after the other end moved
    (both 0 for the fastest partner; long for a slow one); ``gap_us``, the
    pause after every bit it sends or receives, is [L]'s inter-bit delay
    (link_par.cc 178-181 and 241-244, 10 us by default, ticables.h:53), so
    a released line stays high at least that long. With ``answer``
    it is a calculator's packet layer: every packet it receives is checked
    and answered with ACK (bad checksum: 0x5A), except ACK and 0x5A
    themselves ([G83]); its machine id is ``mid``. ``mute_after`` bits
    received, it stops answering for good (a partner that hangs);
    ``quit_after`` bits sent, it stops sending for good, lines released.
    ``timeout_us`` is its own time-out for every wait inside a bit ([L]).

    :attr:`events`: ``("tx", byte)``, ``("rx", byte)``, ``("timeout",
    where, bits)``, ``("abort", cycle)``.
    """

    def __init__(self, *, us: float = 45.45, name: str = "calc",
                 ack_us: float = 0.0, hold_us: float = 0.0, gap_us: float = 10.0,
                 answer: bool = False, mid: int = MID_83P,
                 mute_after: Optional[int] = None, quit_after: Optional[int] = None,
                 timeout_us: float = TIMING["wait_max_pc"][0]) -> None:
        self.us, self.name = us, name
        self.ack, self.hold, self.gap = self._t(ack_us), self._t(hold_us), self._t(gap_us)
        self.answer, self.mid, self.mute_after = answer, mid, mute_after
        self.quit_after = quit_after
        self.bits_out = 0
        self.timeout = self._t(timeout_us)
        self.pull = [False, False]
        self.lv = (1, 1)
        self.cycle = 0
        self.queue: deque = deque()
        self.received: List[int] = []
        self.sent: List[int] = []
        self.events: List[tuple] = []
        self.packets: List[dict] = []
        self.bits_in = 0
        self._stream: List[int] = []
        self._gen = self._main()
        self._wait = 0

    def _t(self, us: float) -> int:
        return max(0, int(round(us * self.us)))

    def send(self, data: Sequence[int]) -> None:
        self.queue.extend(data)

    @property
    def idle(self) -> bool:
        return not self.queue and not any(self.pull)

    def clock(self, tip: int, ring: int, cycle: int) -> Tuple[bool, bool]:
        self.lv = (tip, ring)
        self.cycle = cycle
        if self._wait > 1:
            self._wait -= 1
        else:
            self._wait = next(self._gen)
        return tuple(self.pull)

    def _until(self, cond, limit: Optional[int] = None):
        left = limit
        while not cond():
            if left is not None:
                if left <= 0:
                    return False
                left -= 1
            yield 1
        return True

    def _pause(self, n: int):
        if n > 0:
            yield n

    # ----------------------------------------------------------- the ends
    def _send_byte(self, value: int):
        """[G], [L] par_put: per bit pull the line (red for 0, white for 1),
        wait for the acknowledge on the other, release, wait for it to go."""
        for i in range(8):
            line = RING if value >> i & 1 else TIP
            other = 1 - line
            if self.quit_after is not None and self.bits_out >= self.quit_after:
                self.events.append(("quit", self.bits_out))
                while True:                     # gone: never sends again
                    yield 1000
            yield from self._pause(self.gap)
            self.pull[line] = True
            yield 1
            ok = yield from self._until(lambda: self.lv[other] == 0, self.timeout)
            if ok:
                yield from self._pause(self.hold)
                self.pull[line] = False
                yield 1
                ok = yield from self._until(lambda: self.lv[other] == 1, self.timeout)
            if not ok:
                self.pull = [False, False]
                self.events.append(("timeout", "send", i))
                return False
            self.bits_out += 1
        self.sent.append(value)
        self.events.append(("tx", value))
        return True

    def _recv_byte(self):
        """[G], [L] par_get: entered with a line low (bit 0 started)."""
        value = 0
        for i in range(8):
            if i:
                ok = yield from self._until(lambda: self.lv != (1, 1), self.timeout)
                if not ok:
                    self.events.append(("timeout", "recv", i))
                    return
            if self.lv == (0, 0):               # both: an abort ([G])
                self.events.append(("abort", self.cycle))
                yield from self._until(lambda: self.lv == (1, 1))
                return
            if self.mute_after is not None and self.bits_in >= self.mute_after:
                self.events.append(("mute", self.bits_in))
                while True:                     # hung: never answers again
                    yield 1000
            bit = 1 if self.lv == (1, 0) else 0   # white low first: a 1
            sender = RING if bit else TIP
            ack = 1 - sender
            yield from self._pause(self.ack)
            self.pull[ack] = True
            yield 1
            ok = yield from self._until(lambda: self.lv[sender] == 1, self.timeout)
            yield from self._pause(self.hold)
            self.pull[ack] = False
            yield 1
            if not ok:
                self.events.append(("timeout", "recv", i))
                return
            yield from self._until(lambda: self.lv[ack] == 1, self.timeout)
            self.bits_in += 1
            yield from self._pause(self.gap)    # [L] par_get: the delay after a bit
            value |= bit << i
        self.received.append(value)
        self.events.append(("rx", value))
        if self.answer:
            self._stream.append(value)
            got, self._stream = parse(self._stream)
            for p in got:
                self.packets.append(p)
                if p["cid"] not in (C_ACK, C_ERR):
                    self.send(packet(self.mid, C_ACK if p["sum_ok"] else C_ERR))

    def _main(self):
        while True:
            if self.lv != (1, 1):
                yield from self._recv_byte()
            elif self.queue:
                yield from self._send_byte(self.queue.popleft())
            else:
                yield 1


def check(edges: Sequence[tuple], us: float = 45.45,
          bit_time_max_us: float = TIMING["bit_time_max"][0]) -> dict:
    """Decode the wire from :attr:`TiBus.edges` alone and check every bit's
    handshake order ([G]): idle (both high); the sender pulls one line (tip
    for 0, ring for 1); the receiver pulls the other (both low); the sender
    releases its line; the receiver releases (idle). Any other change is a
    violation, and so is a bit longer than ``bit_time_max_us`` ([G]).

    Returns ``{"bits": [...], "bytes": [...], "violations": [...]}``. A bit
    is ``dict(value, sender, receiver, start, ack, release, end)`` (cycles;
    ``end`` None if the bit never finished); a byte ``(sender, value)`` from
    eight bits of one sender in a row, LSB first; a run that is not a
    multiple of eight leaves ``(sender, None, nbits)``.
    """
    bits: List[dict] = []
    bad: List[tuple] = []
    state, cur = "idle", None
    for cycle, tip, ring, tip_by, ring_by in edges[1:]:
        lv = (tip, ring)
        if state == "idle":
            if lv in ((0, 1), (1, 0)):
                value = 0 if lv == (0, 1) else 1
                by = tip_by if value == 0 else ring_by
                cur = dict(value=value, sender=",".join(sorted(by)), receiver=None,
                           start=cycle, ack=None, release=None, end=None)
                bits.append(cur)
                state = "pulled"
            else:
                bad.append((cycle, "both lines fell together (abort?)", lv))
                state = "resync"
        elif state == "pulled":
            if lv == (0, 0):
                by = ring_by if cur["value"] == 0 else tip_by
                cur["receiver"] = ",".join(sorted(by))
                cur["ack"] = cycle
                state = "acked"
            elif lv == (1, 1):
                bad.append((cycle, "sender let go before the acknowledge", cur["start"]))
                state = "idle"
            else:
                bad.append((cycle, "the other line instead", lv))
                state = "resync"
        elif state == "acked":
            want = (1, 0) if cur["value"] == 0 else (0, 1)
            if lv == want:
                cur["release"] = cycle
                state = "released"
            else:
                bad.append((cycle, "receiver let go before the sender", lv))
                state = "idle" if lv == (1, 1) else "resync"
        elif state == "released":
            if lv == (1, 1):
                cur["end"] = cycle
                state = "idle"
            else:
                bad.append((cycle, "sender pulled again before the receiver let go", lv))
                state = "resync"
        elif state == "resync" and lv == (1, 1):
            state = "idle"
    limit = bit_time_max_us * us
    for b in bits:
        if b["end"] is not None and b["end"] - b["start"] > limit:
            bad.append((b["start"], "bit longer than the maximum bit time", b["end"] - b["start"]))
    out: List[tuple] = []
    run: List[dict] = []
    for b in bits:
        if run and b["sender"] != run[0]["sender"]:
            out.append((run[0]["sender"], None, len(run)))
            run = []
        run.append(b)
        if b["end"] is None:
            out.append((b["sender"], None, len(run)))
            run = []
        elif len(run) == 8:
            out.append((b["sender"], sum(x["value"] << i for i, x in enumerate(run))))
            run = []
    if run:
        out.append((run[0]["sender"], None, len(run)))
    return {"bits": bits, "bytes": out, "violations": bad}


def stream(result: dict, sender: str) -> List[int]:
    """The whole bytes ``sender`` put on the wire, in order."""
    return [b[1] for b in result["bytes"] if b[0] == sender and b[1] is not None]
