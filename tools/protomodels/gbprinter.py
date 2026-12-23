"""Reference model of the Game Boy link port and the Game Boy Printer
protocol: packet build and parse, the checksum, the printer's answers, a
model console, a model printer and a line checker (D-035).

Written from the sources below, never from ``firmware/gbprinter_dev.loom``
or ``firmware/gbprinter_host.loom``. Nintendo's own manual is not free; the
sources are public and secondary.

SOURCES
    [S] Pan Docs (gbdev.io), "Serial Data Transfer (Link Cable)", read
        2026-12-22: one byte is exchanged both ways per transfer; the master
        makes the clock; SB shifts its leftmost bit out and the other side's
        bit in, bit 7 first (MSB first); non-CGB internal clock 8192 Hz only;
        an external clock may run at any speed with no lower limit, pulses
        need not be regular, and a transfer with no clock never completes;
        a disconnected master reads $FF (its input pulled to 1); "the master
        should wait a short delay after each transfer" for the slave to
        re-arm. The page gives no clock edges and no idle level.
    [P] Pan Docs (gbdev.io), "Game Boy Printer", read 2026-12-22: the packet
        (GB -> printer / printer -> GB): magic $88 $33 / $00; command / $00;
        compression flag 0 or 1 / $00; data length LSB, MSB / $00; data /
        $00; checksum LSB, MSB / $00; $00 / acknowledge $81; $00 / status.
        Checksum: the sum of every byte sent except the magic bytes and the
        checksum itself, low byte first. Commands $01 initialize (no data),
        $02 print (4 data bytes: sheets, margins, palette, exposure), $04
        fill buffer (at most $280 bytes, 160 x 16 pixels at 2 bits a pixel,
        tiles of 16 bytes), $0F read status (no data). Status bits: 7 low
        battery, 6 other error, 5 paper jam, 4 packet error, 3 unprocessed
        data, 2 image data full, 1 currently printing, 0 checksum error.
        Detection: $88 $33 $0F $00 $00 $00 $0F $00 then $00 answered by
        $81. Packet time-out 100 ms (no packet in that time resets the
        printer); "an undocumented timeout" per byte inside a packet.
        Compression: possibly RLE, not described.
    [E] arduino-gameboy-printer-emulator (mofosyne, master, read 2026-12-22):
        GameBoyPrinterEmulator/gbp_serial_io.cpp lines 315-317 (citing the
        Game Boy Programming Manual v1.0, page 30, "SIO Timing Chart"): "CPOL=1
        : Clock Polarity 1. Idle on high." and "CPHA=1 : Clock Phase 1. Change
        on falling. Check bit on rising edge."; lines 520-541: the checksum
        adds command, compression and both length bytes to the data sum; the
        status byte's bit 0 is set when it differs. gameboy_printer_protocol.h
        lines 114-160: sync $88 $33, commands, device ID $81 ("MSB always 1,
        device number 1"), the eight status bits as [P]. README "timing"
        table, measured with an Analog Discovery: bit period 127.63 us,
        byte 1.153 ms, inter-symbol gap 229.26 us.

UNCHECKED (no source read gives them, or only a measurement does):
    the console's gap between bytes (measured 229 us in [E]; [S] only says
    "a short delay"); the printer's delay from a clock fall to its next bit
    (this model: 1 us); the per-byte time-out inside a packet ([P]:
    undocumented; this model uses [P]'s 100 ms for every wait); the printer's
    busy and print time (no figure in [P]; the model printer reports what
    the test sets); what a printer does with a length over $280 (this model
    takes it). [E]'s measured 127.63 us bit differs from [S]'s 8192 Hz
    (122.07 us) by 4.6 per cent; the checks use [S].

Lines (named from the console): SCK, made by the console, idles high; SO,
the console's serial out (the printer's input); SI, the console's serial in
(the printer's output), pulled up at the console ([S]: a disconnected master
reads 1).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.bench import UI, Drive, Lines, Model, pad_of

LINES = ("SCK", "SO", "SI")
CLOCK_HZ = 8192                    # [S] non-CGB internal clock
HALF_US = 1e6 / CLOCK_HZ / 2       # 61.035 us
MAGIC = (0x88, 0x33)               # [P]
INIT, PRINT, DATA, STATUS = 0x01, 0x02, 0x04, 0x0F   # [P]
ACK = 0x81                         # [P] printer acknowledge; [E] device ID
BAND = 0x280                       # [P] most data bytes in one fill packet
TIMEOUT_MS = 100                   # [P] packet time-out
ST_LOWBAT, ST_OTHER, ST_JAM, ST_PACKET = 0x80, 0x40, 0x20, 0x10   # [P]
ST_UNPROC, ST_FULL, ST_BUSY, ST_SUM = 0x08, 0x04, 0x02, 0x01      # [P]


def checksum(cmd: int, comp: int, data: Sequence[int]) -> int:
    """[P]: the 16-bit sum of command, compression flag, both length bytes
    and the data (everything sent but the magic and the checksum)."""
    n = len(data)
    return (cmd + comp + (n & 0xFF) + (n >> 8) + sum(data)) & 0xFFFF


def packet(cmd: int, data: Sequence[int] = (), comp: int = 0,
           bad: bool = False) -> List[int]:
    """Every byte the console sends for one packet ([P]), the two trailing
    $00 included. ``bad`` adds 1 to the checksum (a corrupted packet)."""
    n = len(data)
    cs = (checksum(cmd, comp, data) + (1 if bad else 0)) & 0xFFFF
    return ([MAGIC[0], MAGIC[1], cmd, comp, n & 0xFF, n >> 8] + list(data)
            + [cs & 0xFF, cs >> 8, 0x00, 0x00])


def parse(sent: Sequence[int]) -> dict:
    """The fields of one packet as :func:`packet` lays it out."""
    if tuple(sent[:2]) != MAGIC:
        raise ValueError("no magic: %r" % (list(sent[:2]),))
    cmd, comp = sent[2], sent[3]
    n = sent[4] | sent[5] << 8
    data = list(sent[6:6 + n])
    cs = sent[6 + n] | sent[7 + n] << 8
    return dict(cmd=cmd, comp=comp, length=n, data=data, checksum=cs,
                ok=cs == checksum(cmd, comp, data))


def reply(sent: Sequence[int], state: int = 0) -> List[int]:
    """What a printer sends during one packet ([P]): $00 on every byte but
    the last two, then $81 and the status: ``state`` (the printer's own
    bits 7:1) with bit 0 set if the checksum did not match ([E] 520-541)."""
    p = parse(sent)
    status = (state & 0xFE) | (0 if p["ok"] else ST_SUM)
    return [0x00] * (len(sent) - 2) + [ACK, status]


def band(seed: int = 0) -> List[int]:
    """A $280-byte fill payload ([P]): 40 tiles of 16 bytes, here a
    repeatable pattern (no picture)."""
    return [(seed + 37 * i + (i >> 4)) & 0xFF for i in range(BAND)]


def split(sent: Sequence[int]) -> List[List[int]]:
    """Cut a console byte stream into packets: each starts at $88 $33 and
    is 10 + length bytes long ([P]); bytes before a magic are skipped."""
    out, i = [], 0
    while i + 6 <= len(sent):
        if sent[i] != MAGIC[0] or sent[i + 1] != MAGIC[1]:
            i += 1
            continue
        n = sent[i + 4] | sent[i + 5] << 8
        out.append(list(sent[i:i + 10 + n]))
        i += 10 + n
    return out


class GbConsole(Model):
    """A model console, clock master ([S], [E]): SCK and SO driven
    push-pull on ``ui`` pads, SI read from a chip pad.

    Each byte, MSB first ([S]): per bit SCK falls with SO changed at the
    same clock ([E]: change on the fall), stays low ``half_us``, rises (SI
    sampled in the first cycle SCK is high, [E]: check on the rise) and
    stays high ``half_us``; ``gap_us`` after a byte's last high half the
    next byte starts. :meth:`send` queues a byte list (one packet, or any
    bytes); ``idle_us`` separates two queued lists. ``half_us`` defaults
    to [S]'s 8192 Hz; ``gap_us`` to [E]'s measured 229 us (unchecked).

    ``sent`` and ``got``: one list per queued list, the bytes out and in.
    """

    def __init__(self, us: float, *, sck="IN2", so="IN3", si="OUT2",
                 half_us: float = HALF_US, gap_us: float = 229.26,
                 idle_us: float = 500.0) -> None:
        self.out_pads = [pad_of(sck), pad_of(so)]
        self.si_pad = pad_of(si)
        self.half = max(2, round(half_us * us))
        self.gap_c = round(gap_us * us)
        self.idle_c = round(idle_us * us)
        self.out = [1, 1]                    # SCK idles high ([E]); SO high
        self.queue: List[List[int]] = []
        self.sent: List[List[int]] = []
        self.got: List[List[int]] = []
        self._gen = None
        self.si = 1

    def send(self, data: Sequence[int]) -> None:
        self.queue.append(list(data))

    @property
    def busy(self) -> bool:
        return self._gen is not None or bool(self.queue)

    def drive(self, drive: Drive, cycle: int) -> None:
        for pad, v in zip(self.out_pads, self.out):
            drive.set(pad, v)

    def observe(self, lines: Lines) -> None:
        self.si = lines.get(self.si_pad)
        if self._gen is None and self.queue:
            self._gen = self._run(self.queue.pop(0))
        if self._gen is not None:
            try:
                next(self._gen)
            except StopIteration:
                self._gen = None

    def _wait(self, n):
        for _ in range(n):
            yield

    def _run(self, data):
        sent, got = [], []
        self.sent.append(sent)
        self.got.append(got)
        for k, b in enumerate(data):
            if k:
                yield from self._wait(self.gap_c)
            v = 0
            for bit in range(7, -1, -1):
                self.out[0], self.out[1] = 0, (b >> bit) & 1
                yield from self._wait(self.half)
                self.out[0] = 1
                yield                        # the first cycle SCK is high
                v = v << 1 | self.si
                yield from self._wait(self.half - 1)
            sent.append(b)
            got.append(v)
        yield from self._wait(self.idle_c)


class GbPrinter(Model):
    """A model printer, clock slave ([P], [S], [E]): reads SCK and SO from
    chip pads, drives SI on a ``ui`` pad push-pull.

    Each SCK fall puts the next bit of the byte it is sending on SI
    ``dat_us`` later (MSB first); each rise shifts SO in. Bytes are parsed
    as [P]'s packet: $88 $33 starts one, the length says where the checksum
    is; it sends $00 until the checksum's high byte is in, then $81 and the
    status (``state`` bits 7:1, bit 0 for a bad checksum, :func:`reply`).
    No clock edge for ``TIMEOUT_MS`` ([P]) drops a half-received byte and
    packet. A rise before the first fall it sees is not a clock (a chip
    pin rising from its reset level to SCK's idle high). ``mute`` sends $00 in the answer slots too (a dead printer).

    ``packets``: :func:`parse` of every packet completed, with ``reply``.
    """

    def __init__(self, us: float, *, sck="OUT0", so="OUT1", si="IN0",
                 state: int = 0, dat_us: float = 1.0) -> None:
        self.sck_pad, self.so_pad = pad_of(sck), pad_of(so)
        self.si_pad = pad_of(si)
        if self.si_pad[0] != UI:
            raise ValueError("the model printer drives a ui pad")
        self.state = state
        self.mute = False
        self.dat_c = max(1, round(dat_us * us))
        self.timeout_c = round(TIMEOUT_MS * 1000 * us)
        self.packets: List[dict] = []
        self.si = 1
        self.prev_sck: Optional[int] = None
        self.last_edge = 0
        self._si_at: Optional[Tuple[int, int]] = None
        self._reset()

    def _reset(self) -> None:
        self.buf: List[int] = []
        self.tx = 0x00
        self.bit = 0
        self.shift = 0
        self.answer: List[int] = []

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.si_pad, self.si)

    def observe(self, lines: Lines) -> None:
        c = lines.cycle
        sck, so = lines.get(self.sck_pad), lines.get(self.so_pad)
        if self.prev_sck is None:
            self.prev_sck = sck
        if self._si_at is not None and c >= self._si_at[0]:
            self.si, self._si_at = self._si_at[1], None
        if c - self.last_edge > self.timeout_c and (self.bit or self.buf):
            self._reset()
        if self.prev_sck and not sck:                     # fall: next bit out
            self.last_edge = c
            self._si_at = (c + self.dat_c, (self.tx >> (7 - self.bit)) & 1)
        elif sck and not self.prev_sck and self.last_edge:  # rise: SO in
            self.last_edge = c
            self.shift = (self.shift << 1 | so) & 0xFF
            self.bit += 1
            if self.bit == 8:
                self._byte(self.shift)
                self.bit = self.shift = 0
        self.prev_sck = sck

    def _byte(self, b: int) -> None:
        buf = self.buf
        if len(buf) < 2:                                  # hunting the magic
            if b == MAGIC[len(buf)]:
                buf.append(b)
            else:
                buf[:] = [b] if b == MAGIC[0] else []
            self.tx = 0x00
            return
        buf.append(b)
        if len(buf) < 6:
            return
        n = buf[4] | buf[5] << 8
        if len(buf) == 8 + n:                             # checksum in
            self.answer = reply(buf + [0, 0], self.state)[-2:]
            if self.mute:
                self.answer = [0x00, 0x00]
            self.tx = self.answer[0]
        elif len(buf) == 9 + n:
            self.tx = self.answer[1]
        elif len(buf) == 10 + n:
            p = parse(buf)
            p["reply"] = list(self.answer)
            self.packets.append(p)
            self._reset()


def check(edges: Sequence[Tuple[int, str, int]], us: float) -> dict:
    """Decode a ``psx.Monitor`` record of SCK, SO and SI into bytes and
    check it against [S] and [E]. Returns ``{"so": [...], "si": [...],
    "bytes": [...], "violations": [(cycle, text)]}``.

    ``so`` and ``si`` are the bytes sampled at the SCK rises, MSB first
    ([S]); ``bytes`` has one dict a byte: ``falls`` and ``rises`` (cycles),
    ``so_lag`` and ``si_lag`` (cycles from a fall to a change of that line
    in the same low half). Violations: SO or SI changing while SCK is high
    inside a byte ([E]: change on the fall, sampled on the rise; between
    bytes nothing is sampled).
    """
    level = {name: 1 for name in LINES}
    by_cycle: Dict[int, List[Tuple[str, int]]] = {}
    order: List[int] = []
    for c, name, v in edges:
        if c not in by_cycle:
            by_cycle[c] = []
            order.append(c)
        by_cycle[c].append((name, v))
    if order:                                # the levels the record starts with
        for name, v in by_cycle.pop(order.pop(0)):
            level[name] = v
    so, si, out, bad = [], [], [], []
    cur = None
    n = vso = vsi = 0
    fall_at = None
    for c in order:
        old = dict(level)
        for name, v in by_cycle[c]:
            level[name] = v
        changed = {k for k in LINES if old[k] != level[k]}
        if "SCK" in changed and level["SCK"] == 0:
            fall_at = c
            if cur is None:
                cur = dict(falls=[], rises=[], so_lag=[], si_lag=[])
                out.append(cur)
            cur["falls"].append(c)
        elif "SCK" in changed and cur is not None:
            cur["rises"].append(c)
            vso = vso << 1 | level["SO"]
            vsi = vsi << 1 | level["SI"]
            n += 1
            if n == 8:
                so.append(vso)
                si.append(vsi)
                n = vso = vsi = 0
                cur = None
        for line, key in (("SO", "so_lag"), ("SI", "si_lag")):
            if line in changed:
                if level["SCK"] == 1 and n:
                    bad.append((c, "%s changes while SCK is high" % line))
                elif level["SCK"] == 0 and cur is not None and fall_at is not None:
                    cur[key].append(c - fall_at)
    return dict(so=so, si=si, bytes=out, violations=bad)
