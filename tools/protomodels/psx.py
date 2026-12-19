"""Reference model of the original PlayStation controller port: a model
console, a model pad, a line monitor and a checker (D-035).

Written from the sources below, never from ``firmware/psx_pad.loom`` or
``firmware/psx_host.loom``. Sony published no specification of the port;
both sources are public and secondary.

SOURCES
    [N] Nocash PSX specifications (psx-spx), chapter "Controllers and Memory
        Cards", read 2026-12-19:
        - "Controller and Memory Card Signals", Notes: all bytes LSB first;
          the kernel's rate is about 250 kHz; the clock is high when idle
          (CPOL=1); each bit is output on a falling clock edge and sampled
          by the other end on the following rising edge; the device pulls
          /ACK low for at least 2 us to ask for the next byte; after the
          last byte of the packet it no longer pulses /ACK; the kernel times
          out if /ACK is not low within 100 us of the last SCK pulse and
          ignores /ACK pulses within the first 2-3 us (100 cycles) of it;
          devices do not answer when /CS (ATT) falls but wait for the
          address byte, and keep DAT idle before it.
        - "Controllers - Communication Sequence": 01h / Hi-Z (address),
          42h / idlo (read command), TAP / idhi (5Ah), MOT / swlo, MOT /
          swhi; the transfer stops there for a digital pad. "Controller ID
          (Halfword Number 0)": the low nibble of idlo is the number of
          halfwords that follow, 00h = 16.
        - "Controllers - Standard Digital/Analog Controllers", "Standard
          Controllers": halfword 1 bit 0 Select, 1 L3, 2 R3, 3 Start, 4 Up,
          5 Right, 6 Down, 7 Left, 8 L2, 9 R2, 10 L1, 11 R1, 12 Triangle,
          13 Circle, 14 Cross, 15 Square, 0 = pressed (L3 and R3 in analog
          mode only); 5A73h is the analog pad in analog mode, followed by
          RightJoyX, RightJoyY, LeftJoyX, LeftJoyY (00h left/up, 80h centre,
          FFh right/down).
        - "Controllers - Mouse": normal devices set /ACK low "only for
          around 100 clk cycles" (2.95 us at the 33.8688 MHz system clock).
    [P] PsxNewLib (SukkoPera/PsxNewLib, master, read 2026-12-19):
        src/PsxControllerBitBang.h line 9 ``ATTN_DELAY = 50`` (us from ATT
        to the first clock edge), line 16 ``CLK_PERIOD = 40`` (us), line 19
        ``HOLD_TIME = 2``, lines 52-74 ``shiftInOut`` (CMD set after the
        fall, DAT read after the rise); src/PsxNewLib.h line 43
        ``INTER_CMD_BYTE_DELAY = 50`` (us), line 165 ``poll[] = {0x01, 0x42,
        0x00, 0xFF, 0xFF}``, lines 75-91 the button enum (Select 0x0001 ..
        Square 0x8000, as [N]). PsxNewLib ignores /ACK.

UNCHECKED (no source read gives them; chosen inside the read windows):
    the pad's /ACK delay after a byte (this model: 4 us, after [N]'s 2-3 us
    blanking); the console's gap from /ACK to the next byte (this model:
    10 us by default); the pad's DAT delay after the fall (0.1 us); the
    console's idle time between frames; the checker's 2 us allowance for a
    pad to let DAT go after ATT rises. The /ACK width uses [N]'s "around
    100 clk cycles"; its minimum, 2 us, is [N]'s.

Lines: ATT, CLK and CMD are driven by the console; DAT and /ACK are open
drain, pulled up on the console side, driven low by the pad. All five idle
high.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.bench import UI, Drive, Lines, Model, pad_of

LINES = ("ATT", "CLK", "CMD", "DAT", "ACK")
RATE_KHZ = 250                 # [N] the kernel's rate
ACK_MIN_US = 2.0               # [N] /ACK low at least 2 us
ACK_TIMEOUT_US = 100.0         # [N] the kernel's time-out from the last SCK pulse
ACK_BLANK_US = 3.0             # [N] pulses within 2-3 us of it are ignored
ACK_TYPICAL_US = 100 / 33.8688  # [N] "around 100 clk cycles"
ATT_DELAY_US = 50.0            # [P] ATTN_DELAY
DESELECT_US = 2.0              # unchecked: DAT let go within 2 us of ATT high
ADDRESS = 0x01                 # [N] standard controller
READ = 0x42                    # [N] read command
ID_DIGITAL, ID_ANALOG, ID_HI = 0x41, 0x73, 0x5A
CENTRE = 0x80


def reply_bytes(buttons: int = 0, analog: bool = False,
                right: int = 0x8080, left: int = 0x8080) -> List[int]:
    """What a pad sends in a read frame ([N] "Communication Sequence"):
    Hi-Z (FFh with the pull-up), idlo, 5Ah, swlo, swhi and, in analog
    mode, RX RY LX LY. ``buttons`` is 1 = pressed; the wire has 0 =
    pressed. ``right`` and ``left`` are sticks, X in bits 7:0, Y in 15:8."""
    sw = ~buttons & 0xFFFF
    out = [0xFF, ID_ANALOG if analog else ID_DIGITAL, ID_HI, sw & 0xFF, sw >> 8]
    if analog:
        out += [right & 0xFF, right >> 8, left & 0xFF, left >> 8]
    return out


def frame_length(idlo: int) -> int:
    """Bytes in a read frame from the first ID byte ([N] "Controller ID"):
    3 + 2n, n the low nibble, 0 meaning 16."""
    n = idlo & 0x0F
    return 3 + 2 * (n or 16)


def read_command(length: int) -> List[int]:
    """The console's bytes for a read frame of ``length`` bytes: 01h 42h and
    zeros (TAP 00h, rumble off, [N])."""
    return [ADDRESS, READ] + [0x00] * (length - 2)


class Monitor(Model):
    """Records every change of the five lines, from given pads, as
    ``(cycle, name, value)``; ``edges`` starts with the levels of the first
    cycle seen."""

    def __init__(self, pads: Dict[str, object]) -> None:
        self.pads = {name: pad_of(pin) for name, pin in pads.items()}
        self.edges: List[Tuple[int, str, int]] = []
        self.level: Dict[str, int] = {}

    def observe(self, lines: Lines) -> None:
        for name, pad in self.pads.items():
            v = lines.get(pad)
            if self.level.get(name) != v:
                self.level[name] = v
                self.edges.append((lines.cycle, name, v))


class Wire(Model):
    """Board wires from chip pads to ``ui`` pads, one clock of delay (the
    value seen in one cycle is driven in the next)."""

    def __init__(self, pairs: Sequence[Tuple[object, object]], idle: int = 1) -> None:
        self.pairs = [(pad_of(a), pad_of(b)) for a, b in pairs]
        self.value = [idle] * len(self.pairs)

    def drive(self, drive: Drive, cycle: int) -> None:
        for (_, dst), v in zip(self.pairs, self.value):
            drive.set(dst, v)

    def observe(self, lines: Lines) -> None:
        self.value = [lines.get(src) for src, _ in self.pairs]


class PsxConsole(Model):
    """A model console ([N], [P]): ATT, CLK, CMD driven push-pull on ``ui``
    pads; DAT and /ACK read from the (pulled-up) chip pads.

    A frame (:meth:`poll`): ATT falls; ``att_us`` later ([P] ATTN_DELAY)
    the first byte; each bit CLK falls with CMD changed at the same clock,
    stays low ``half_us``, rises (DAT sampled in the first cycle CLK is
    high) and stays high ``half_us``. After every byte but the last the
    console waits for /ACK low, at most ``ACK_TIMEOUT_US`` from the last
    rise ([N]); an /ACK within ``ACK_BLANK_US`` of it is ignored ([N]); no
    /ACK ends the frame. The next byte starts ``gap_us`` after the /ACK
    fall, whether or not the pad has released it (the console reacts to
    the edge). ``end_us`` after the last byte's last rise ATT rises; the
    next frame starts no sooner than ``idle_us`` later. With
    ``length=None`` the frame is a read of the length the pad's ID asks
    for; ``cmds`` gives the bytes outright.

    ``frames``: one dict a frame: ``sent``, ``got`` (bytes sampled on DAT),
    ``acks`` (cycle of each /ACK fall seen), ``timeout`` (index of the byte
    with no /ACK, or None).
    """

    def __init__(self, us: float, *, att="IN2", clk="IN3", cmd="IN4",
                 dat="BIDIR0", ack="BIDIR1", half_us: float = 2.0,
                 att_us: float = ATT_DELAY_US, gap_us: float = 10.0,
                 end_us: float = 2.0, idle_us: float = 20.0) -> None:
        self.us = us
        self.out_pads = [pad_of(att), pad_of(clk), pad_of(cmd)]
        self.dat_pad, self.ack_pad = pad_of(dat), pad_of(ack)
        self.half = max(1, round(half_us * us))
        self.att_c = round(att_us * us)
        self.gap_c = round(gap_us * us)
        self.end_c = round(end_us * us)
        self.idle_c = round(idle_us * us)
        self.out = [1, 1, 1]                 # ATT, CLK, CMD
        self.queue: List[Optional[List[int]]] = []
        self.frames: List[dict] = []
        self._gen = None
        self.dat = self.ack = 1
        self.cycle = 0

    def poll(self, cmds: Optional[Sequence[int]] = None) -> None:
        """Queue a frame: ``cmds`` bytes, or a read (None)."""
        self.queue.append(None if cmds is None else list(cmds))

    @property
    def busy(self) -> bool:
        return self._gen is not None or bool(self.queue)

    def drive(self, drive: Drive, cycle: int) -> None:
        for pad, v in zip(self.out_pads, self.out):
            drive.set(pad, v)

    def observe(self, lines: Lines) -> None:
        self.cycle = lines.cycle
        self.dat = lines.get(self.dat_pad)
        self.ack = lines.get(self.ack_pad)
        if self._gen is None and self.queue:
            self._gen = self._frame(self.queue.pop(0))
        if self._gen is not None:
            try:
                next(self._gen)
            except StopIteration:
                self._gen = None

    def _wait(self, n):
        for _ in range(n):
            yield

    def _frame(self, cmds):
        rec = dict(sent=[], got=[], acks=[], timeout=None)
        self.frames.append(rec)
        self.out[0] = 0                       # ATT falls
        yield from self._wait(self.att_c)
        i, length = 0, (len(cmds) if cmds is not None else 3)
        while i < length:
            b = cmds[i] if cmds is not None else read_command(64)[i]
            got = 0
            for bit in range(8):
                self.out[1], self.out[2] = 0, (b >> bit) & 1
                yield from self._wait(self.half)
                self.out[1] = 1
                yield                         # the first cycle CLK is high
                got |= self.dat << bit
                yield from self._wait(self.half - 1)
            rec["sent"].append(b)
            rec["got"].append(got)
            if cmds is None and i == 1:
                length = frame_length(got)
            i += 1
            if i == length:
                break
            # /ACK, measured from the last rise (half cycles ago).
            waited, seen = self.half, None
            limit = round(ACK_TIMEOUT_US * self.us)
            blank = round(ACK_BLANK_US * self.us)
            while waited <= limit:
                if self.ack == 0 and waited >= blank:
                    seen = self.cycle
                    break
                yield
                waited += 1
            if seen is None:
                rec["timeout"] = i - 1
                break
            rec["acks"].append(seen)
            yield from self._wait(self.gap_c)
        yield from self._wait(self.end_c)
        self.out[0], self.out[2] = 1, 1       # ATT rises; CMD idles high
        yield from self._wait(self.idle_c)


class PsxPad(Model):
    """A model pad ([N]): reads ATT, CLK, CMD from chip pads and drives DAT
    and /ACK on ``ui`` pads as open drain behind a pull-up (released = 1).

    On ATT low it waits for the address byte with DAT released ([N]); only
    01h selects it. Each CLK fall puts the next reply bit on DAT
    ``dat_us`` later; each rise samples CMD. After every byte but the last
    of :func:`reply_bytes` it pulls /ACK low ``ack_delay_us`` after the
    byte's last rise, for ``ack_us``. A command other than 42h ends its
    part of the frame (no /ACK). ``mute_after`` = k stops the /ACKs after
    the k-th byte (a pad that hangs). ATT high releases everything.

    ``frames``: the console's bytes, one list per ATT-low period.
    """

    def __init__(self, us: float, *, att="OUT0", clk="OUT1", cmd="OUT2",
                 dat="IN0", ack="IN1", buttons: int = 0, analog: bool = False,
                 right: int = 0x8080, left: int = 0x8080,
                 dat_us: float = 0.1, ack_delay_us: float = 4.0,
                 ack_us: float = ACK_TYPICAL_US,
                 mute_after: Optional[int] = None) -> None:
        self.in_pads = [pad_of(att), pad_of(clk), pad_of(cmd)]
        self.dat_pad, self.ack_pad = pad_of(dat), pad_of(ack)
        for p in (self.dat_pad, self.ack_pad):
            if p[0] != UI:
                raise ValueError("the model pad drives ui pads")
        self.buttons, self.analog = buttons, analog
        self.right, self.left = right, left
        self.dat_c = max(1, round(dat_us * us))
        self.ack_delay_c = round(ack_delay_us * us)
        self.ack_c = round(ack_us * us)
        self.mute_after = mute_after
        self.frames: List[List[int]] = []
        self.prev: Optional[List[int]] = None
        self.dat = self.ack = 1
        self._dat_at: Optional[Tuple[int, int]] = None   # (cycle, value)
        self._ack_at: Optional[Tuple[int, int]] = None   # (fall, rise)
        self._reset()

    def _reset(self) -> None:
        self.selected = False
        self.dead = False
        self.index = 0
        self.bit = 0
        self.shift = 0
        self.reply = reply_bytes(self.buttons, self.analog, self.right, self.left)

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.dat_pad, self.dat)
        drive.set(self.ack_pad, self.ack)

    def observe(self, lines: Lines) -> None:
        c = lines.cycle
        att, clk, cmd = (lines.get(p) for p in self.in_pads)
        if self.prev is None:                 # the levels at the start
            self.prev = [att, clk, cmd]
        if self._dat_at is not None and c >= self._dat_at[0]:
            self.dat, self._dat_at = self._dat_at[1], None
        if self._ack_at is not None:
            self.ack = 0 if self._ack_at[0] <= c < self._ack_at[1] else 1
            if c >= self._ack_at[1]:
                self._ack_at = None
        if att and not self.prev[0]:          # ATT rises: let go
            self.dat, self._dat_at, self.ack, self._ack_at = 1, None, 1, None
            self._reset()
        elif not att and self.prev[0]:        # ATT falls: a new frame
            self._reset()
            self.frames.append([])
        elif not att and not self.dead:
            if self.prev[1] and not clk:      # fall: the next bit out
                v = 1
                if self.selected and self.index < len(self.reply):
                    v = (self.reply[self.index] >> self.bit) & 1
                self._dat_at = (c + self.dat_c, v)
            elif clk and not self.prev[1]:    # rise: CMD in
                self.shift |= cmd << self.bit
                self.bit += 1
                if self.bit == 8:
                    self._byte(c)
        self.prev = [att, clk, cmd]

    def _byte(self, c: int) -> None:
        b, i = self.shift, self.index
        self.frames[-1].append(b)
        self.bit, self.shift = 0, 0
        if i == 0:
            self.selected = b == ADDRESS
        elif i == 1 and b != READ:
            self.selected = False
        if not self.selected:
            self.dead = True
            self._dat_at, self.dat = None, 1
            return
        self.index = i + 1
        last = self.index >= len(self.reply)
        muted = self.mute_after is not None and self.index > self.mute_after
        if not last and not muted:
            start = c + self.ack_delay_c
            self._ack_at = (start, start + self.ack_c)


def check(edges: Sequence[Tuple[int, str, int]], us: float) -> dict:
    """Decode a :class:`Monitor` record into frames and check it against
    [N]. Returns ``{"frames": [...], "violations": [(cycle, text)]}``.

    A frame (one ATT-low period) has ``cmd`` and ``dat`` (bytes sampled at
    the CLK rises, LSB first), ``att`` (fall, rise), ``first_fall``,
    ``falls`` and ``rises`` (cycles), ``acks`` as ``(byte index, delay
    from the byte's last rise, width)`` in cycles (width None if still
    low), ``cmd_lag`` and ``dat_lag`` (cycles from a CLK fall to a change
    of that line in the same low half).

    Violations ([N]): CMD or DAT changing while CLK is high inside a byte
    (data change on the fall and are sampled on the rise; between bytes
    nothing is sampled); DAT low during the address byte (devices keep DAT
    idle before it), or still low ``DESELECT_US`` after ATT rose (the
    checker's allowance, unchecked: no source gives one); an /ACK narrower than 2 us, later than 100 us or within the 3 us
    blanking after the byte's last rise, after the last byte of a read
    frame, after an address other than 01h, or with no byte done.
    """
    level = {name: 1 for name in LINES}
    frames: List[dict] = []
    bad: List[Tuple[int, str]] = []
    cur: Optional[dict] = None
    last: Optional[dict] = None              # the frame the next /ACK belongs to
    fall_at = None
    ack_open = None
    dat_low = None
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
    for c in order:
        old = dict(level)
        for name, v in by_cycle[c]:
            level[name] = v
        changed = {n for n in LINES if old[n] != level[n]}
        if "ATT" in changed and level["ATT"] == 0:
            cur = dict(att=[c, None], cmd=[], dat=[], first_fall=None, falls=[],
                       rises=[], acks=[], cmd_lag=[], dat_lag=[], _n=0, _sc=0,
                       _sd=0, _last_rise=None)
            frames.append(cur)
            last = cur
        if cur is not None and level["ATT"] == 0:
            if "CLK" in changed and level["CLK"] == 0:
                fall_at = c
                cur["falls"].append(c)
                if cur["first_fall"] is None:
                    cur["first_fall"] = c
            elif "CLK" in changed:
                cur["rises"].append(c)
                cur["_sc"] |= level["CMD"] << cur["_n"]
                cur["_sd"] |= level["DAT"] << cur["_n"]
                cur["_n"] += 1
                if cur["_n"] == 8:
                    cur["cmd"].append(cur["_sc"])
                    cur["dat"].append(cur["_sd"])
                    cur["_n"] = cur["_sc"] = cur["_sd"] = 0
                    cur["_last_rise"] = c
            for line, key in (("CMD", "cmd_lag"), ("DAT", "dat_lag")):
                if line in changed:
                    if level["CLK"] == 1 and cur["_n"]:
                        bad.append((c, "%s changes while CLK is high" % line))
                    elif level["CLK"] == 0 and fall_at is not None:
                        cur[key].append(c - fall_at)
            if level["DAT"] == 0 and len(cur["cmd"]) == 0:
                bad.append((c, "DAT low during the address byte"))
        elif level["ATT"] == 1:
            if level["DAT"] == 0 and ("DAT" in changed or "ATT" in changed):
                dat_low = c                  # DAT low with ATT high from here
            elif "DAT" in changed and dat_low is not None:
                if c - dat_low > DESELECT_US * us:
                    bad.append((dat_low, "DAT low %d clocks while ATT is high"
                                % (c - dat_low)))
                dat_low = None
        if "ACK" in changed and level["ACK"] == 0:
            ack_open = (c, last)
            _ack_start(last, c, us, bad)
        elif "ACK" in changed and ack_open is not None:
            start, owner = ack_open
            if owner is not None and owner["acks"]:
                i, d, _ = owner["acks"][-1]
                owner["acks"][-1] = (i, d, c - start)
            if c - start < ACK_MIN_US * us:
                bad.append((c, "/ACK low only %d clocks" % (c - start)))
            ack_open = None
        if "ATT" in changed and level["ATT"] == 1 and cur is not None:
            cur["att"][1] = c
            cur = None
    for f in frames:
        for k in ("_n", "_sc", "_sd", "_last_rise"):
            f.pop(k, None)
    return dict(frames=frames, violations=bad)


def _ack_start(f: Optional[dict], c: int, us: float, bad: list) -> None:
    if f is None or not f["cmd"]:
        bad.append((c, "/ACK with no byte done"))
        return
    i = len(f["cmd"]) - 1
    d = c - f["_last_rise"]
    f["acks"].append((i, d, None))
    if d > ACK_TIMEOUT_US * us:
        bad.append((c, "/ACK %d clocks after byte %d" % (d, i)))
    if d < ACK_BLANK_US * us:
        bad.append((c, "/ACK inside the blanking after byte %d" % i))
    if f["cmd"][0] != ADDRESS:
        bad.append((c, "/ACK after address %02Xh" % f["cmd"][0]))
    elif len(f["dat"]) >= 2 and f["cmd"][1] == READ and i >= frame_length(f["dat"][1]) - 1:
        bad.append((c, "/ACK after the last byte (%d)" % i))
