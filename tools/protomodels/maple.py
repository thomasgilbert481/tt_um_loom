"""Sega Dreamcast Maple bus reference models.

A frame codec, a two-line decoder with timing checks, a waveform planner and
a model peripheral (a controller on port A) for the Maple bus, the
two-wire link between a Dreamcast and its controllers and memory cards.
Written from the sources below, never from ``firmware/maple_*.loom``.
Sources, read 2026-12-20:

* **W** Marcus Comstedt, "Maple Bus Wire Protocol"
  (http://mc.pp.se/dc/maplewire.html, last modified 2000-09-20), text and
  its three diagrams (phases.gif, leadin.gif, leadout.gif). Two lines, pin 1
  and pin 5, idle high, take turns as clock and data. Phase 1: pin 1 is
  clock, pin 5 data; phase 2 the reverse. Each phase "lasts for 0.5 us" and
  moves one bit. At the start of phase 1 pin 1 is high and pin 5 low; pin 5
  takes the bit, then pin 1 is driven low ("a valid bit"); the data "must
  now remain stable on pin 5 for at least 1/4 us" (the diagram marks
  "> 0.25 us" from the clock fall); then pin 5 goes high. Phase 2 the same
  with the pins exchanged. "A negative flank on any of the pins will always
  mean a valid bit on the other pin". Bits in groups of eight, MSB first;
  "the order of the four bytes is reversed, so the byte sent first is
  actually the last of the four bytes". Sync: both high, pin 1 pulled low,
  pin 5 pulled low and high four times, pin 1 back high, pin 5 low again;
  pin 5's cycles "about as long as a normal phase (0.5 us)"; a receiver
  takes four falls of pin 5 as the start. Checksum: "a bytewise XOR of all
  the bytes of the packet", sent right after the data. Lead-out: the bit
  sequence 100 sent with phase 2, 1 and 1; "two consequent phase 1 cycles
  can be used to detect an end of transmission".
* **M** Comstedt, "Maple Bus" (http://mc.pp.se/dc/maplebus.html): header bits
  31-24 command, 23-16 recipient, 15-8 sender, 7-0 number of additional
  words; header and numeric parameters big endian; address byte bits 7-6
  port, bit 5 main peripheral, bits 4-0 sub-peripherals, the Dreamcast
  itself with bits 5-0 clear; commands 1 request device information (answer
  5, the 28-word deviceinfo structure), 9 get condition (parameter func,
  answer 8 data transfer), negative codes errors (-3 unknown command);
  function code 0x001 controller.
* **C** Comstedt, "Controllers" (http://mc.pp.se/dc/controller.html): the
  controller condition: int16 buttons (little endian, 0 = pressed), then
  right and left trigger, joystick X and Y, second joystick X and Y, a byte
  each: two words.
* **L** Linux ``drivers/sh/maple/maple.c``, ``maple_build_block``: the header
  word ``mq->command | (to << 8) | (from << 16) | (len << 24)`` (a
  little-endian CPU, so the command is the first byte in memory), ``from =
  port << 6``, ``to = (port << 6) | 0x20`` for the main unit; the get
  condition parameter written with ``cpu_to_be32(function)``;
  ``maple_dma_reset`` sets ``MAPLE_2MBPS | MAPLE_TIMEOUT(0xFFFF)``, the
  timeout "in units of 20 nsec" by its comment (1.31 ms).
* **K** dreamcast.wiki, "Maple bus" (https://dreamcast.wiki/Maple_bus): pin
  names SDCKA and SDCKB (the sync pulls SDCKA low and toggles SDCKB, so
  pin 1 is SDCKA and pin 5 SDCKB); a word's bytes sent length, sender,
  recipient, command; the CRC byte "after starting with 0 and applying XOR
  against each byte"; both lines pulled up weakly; "the minimum amount of
  time between an edge of one line and an edge of the other is about 125
  nanoseconds"; host about 160 ns a phase, controllers about 250 ns a
  phase. UNCHECKED: a wiki, figures from measurement, not a specification.
* **P** OrangeFox86, DreamcastControllerUsbPico, README ("Maple Bus
  Implementation"): "a device on the Maple Bus starts responding some time
  after 50 microseconds from the point of the bus going neutral after an end
  sequence".

The three byte orders agree: on the wire a header goes out length, sender,
recipient, command (W's reversal of M's big-endian word, L's little-endian
word sent MSB first, K's table). Checked against no captured frame: no
source gives one in text (K's example is a picture), so :data:`EXAMPLE` is
computed here from M's header and W's checksum rule.

What is checked and what is not:

* phase 0.5 us and the hold of 0.25 us after the clock fall: W only (text
  and diagram agree); no tolerance is given anywhere. K's 125 ns between
  edges of the two lines is shorter than W's 0.25 us: UNCHECKED and not used
  as a limit, reported by :func:`check_bits` as measured;
* setup before the clock fall: W gives no figure ("when the data has
  stabilized"); :data:`SETUP_MIN_NS` (40 ns) is this model's own, UNCHECKED;
* sync pulse width: W "about as long as a normal phase", no limit;
* reply delay: P's "some time after 50 us" (the model answers after
  :data:`REPLY_US` = 60 us, UNCHECKED); host timeout 1.31 ms from L.

Lines: ``a`` is SDCKA (pin 1), ``b`` SDCKB (pin 5). Times are chip clocks
(45.45 MHz, the signed-off clock, unless ``clock`` says otherwise).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Model, pad_of

CLOCK = 45_454_545              # the signed-off clock, 22 ns
PHASE_US = 0.5                  # W
HOLD_MIN_NS = 250               # W: "at least 1/4 us" after the clock fall
SETUP_MIN_NS = 40               # UNCHECKED: this model's own
EDGE_MIN_K_NS = 125             # K, UNCHECKED: reported, not enforced
REPLY_US = 60.0                 # P says "after 50 us": UNCHECKED figure
HOST_TIMEOUT_US = 0xFFFF * 0.02  # L: 1310.7 us

CMD_DEVINFO_REQ = 1             # M
CMD_DEVINFO = 5
CMD_DATA = 8
CMD_GETCOND = 9
CMD_UNKNOWN = 0xFD              # M: -3, unknown command
FUNC_CONTROLLER = 0x001         # M
HOST_A = 0x00                   # M: the Dreamcast, port A
CTRL_A = 0x20                   # M: port A main peripheral


def clocks(us: float, clock: int = CLOCK) -> int:
    return int(round(us * clock / 1e6))


def checksum(frame: Sequence[int]) -> int:
    """W, K: the XOR of every byte of the packet, from 0."""
    value = 0
    for byte in frame:
        value ^= byte
    return value & 0xFF


def header(cmd: int, dst: int, src: int, nwords: int) -> bytes:
    """M: the header word's bytes, big endian (command first)."""
    return bytes([cmd & 0xFF, dst & 0xFF, src & 0xFF, nwords & 0xFF])


def frame(cmd: int, dst: int, src: int, payload: bytes = b"") -> bytes:
    """Header and payload, M's big-endian byte order (no checksum)."""
    if len(payload) % 4:
        raise ValueError("a payload is whole 32-bit words")
    return header(cmd, dst, src, len(payload) // 4) + bytes(payload)


def be32(value: int) -> bytes:
    """M: a numeric parameter, big endian."""
    return (value & 0xFFFFFFFF).to_bytes(4, "big")


def wire_bytes(frame_bytes: bytes) -> bytes:
    """W: each 4-byte group reversed on the wire, then the checksum byte."""
    out = bytearray()
    for i in range(0, len(frame_bytes), 4):
        out += bytes(reversed(frame_bytes[i:i + 4]))
    out.append(checksum(frame_bytes))
    return bytes(out)


def frame_of_wire(wire: bytes) -> Tuple[bytes, int]:
    """Inverse of :func:`wire_bytes`: ``(frame bytes, checksum byte)``."""
    body = wire[:-1]
    out = bytearray()
    for i in range(0, len(body), 4):
        out += bytes(reversed(body[i:i + 4]))
    return bytes(out), wire[-1]


def bits_of(data: Sequence[int]) -> List[int]:
    """W: MSB first."""
    return [(byte >> (7 - i)) & 1 for byte in data for i in range(8)]


def bytes_of(bits: Sequence[int]) -> bytes:
    out = bytearray()
    for i in range(0, len(bits) - len(bits) % 8, 8):
        value = 0
        for bit in bits[i:i + 8]:
            value = value << 1 | bit
        out.append(value)
    return bytes(out)


#: Device Request to the port A controller (M header, W checksum):
#: frame bytes 01 20 00 00, wire 00 00 20 01 then checksum 0x21.
EXAMPLE = wire_bytes(frame(CMD_DEVINFO_REQ, CTRL_A, HOST_A))


# ------------------------------------------------------------- waveforms
def plan_frame(wire: bytes, start: int, *, phase: int, fall: int,
               sync_half: Optional[int] = None) -> List[Tuple[int, int, int]]:
    """W's waveform for ``wire`` (bytes in wire order, checksum included):
    ``[(cycle, a, b)]``, the levels from that cycle on.

    Each phase is ``phase`` clocks: at its start the phase's clock line goes
    high and its data line takes the bit (no fall happens there, W's diagram
    1), at ``start + fall`` the clock line falls. The sync (W's diagram 2)
    uses ``sync_half`` clocks for each level of pin 5 (default ``phase``),
    the lead-out (diagram 3) is the bits 1, 0, 0 in phases 2, 1, 1."""
    half = sync_half or phase
    ev: List[Tuple[int, int, int]] = []
    t = start
    ev.append((t, 0, 1))                    # SDCKA low
    for _ in range(4):                      # SDCKB low and high four times
        t += half
        ev.append((t, 0, 0))
        t += half
        ev.append((t, 0, 1))
    t += half
    ev.append((t, 1, 1))                    # SDCKA back high
    t += half
    ev.append((t, 1, 0))                    # SDCKB low: phase 1 levels
    t += half

    def phase_out(t: int, which: int, bit: int) -> int:
        if which == 1:                      # clock SDCKA, data SDCKB
            ev.append((t, 1, bit))
            ev.append((t + fall, 0, bit))
        else:                               # clock SDCKB, data SDCKA
            ev.append((t, bit, 1))
            ev.append((t + fall, bit, 0))
        return t + phase

    which = 1
    for bit in bits_of(wire):
        t = phase_out(t, which, bit)
        which = 3 - which
    t = phase_out(t, 2, 1)                  # lead-out 1, 0, 0 in phases 2, 1, 1
    t = phase_out(t, 1, 0)
    t = phase_out(t, 1, 0)
    ev.append((t, 1, 0))                    # SDCKA up
    ev.append((t + half, 1, 1))             # SDCKB up: idle
    return ev


# -------------------------------------------------------------- decoding
def decode(edges: Sequence[Tuple[int, int, int]]) -> List[Dict]:
    """Frames in a record of the two lines, ``[(cycle, a, b)]`` at every
    change (the first entry gives the levels at the start).

    W: a fall of either line clocks the other; after SDCKA falls, four falls
    of SDCKB start a frame at the next phase 1 (SDCKA's next fall, after it
    has risen); two SDCKA falls with no SDCKB fall between end it, and the
    last three bits (the lead-out's 1, 0, 0) are not data. Each frame:
    ``wire`` (bytes), ``frame``, ``cs``, ``cs_ok``, ``bits``
    (``[(fall cycle, line, bit, setup, hold)]``, the clocks from the data
    line's last change to the fall and from the fall to its next change,
    ``None`` where there is none), ``start`` and ``end`` cycles,
    ``complete`` (lead-out seen)."""
    frames: List[Dict] = []
    if not edges:
        return frames
    a, b = edges[0][1], edges[0][2]
    last = {0: edges[0][0], 1: edges[0][0]}     # last change of a (0), b (1)
    state, nb, cur = "idle", 0, None
    pending: List[list] = []                    # bits waiting for their hold
    for cycle, na, nb_ in edges[1:]:
        fa = a == 1 and na == 0
        fb = b == 1 and nb_ == 0
        changed = [i for i, (o, n) in enumerate(((a, na), (b, nb_))) if o != n]
        for i in changed:                       # holds of bits clocked before
            for p in pending:
                if p[1] != i and p[4] is None:
                    p[4] = cycle - p[0]
        if state == "idle":
            if fa and nb_ == 1:
                state, nb = "sync", 0
        elif state == "sync":
            if fb and na == 0:
                nb += 1
            if na == 1 and a == 0:
                state = "lead" if nb >= 4 else "idle"
                if state == "lead":
                    cur = {"start": cycle, "bits": [], "complete": False}
        elif state in ("lead", "data"):
            if fa or fb:
                if fa and fb:
                    cur["bits"].append([cycle, 2, None, 0, 0])
                elif state == "lead" and fb:
                    pass                        # the sync's fifth fall
                else:
                    line = 0 if fa else 1       # the clock line
                    data = nb_ if fa else na
                    setup = (0 if (1 - line) in changed
                             else cycle - last[1 - line])
                    bit = [cycle, line, data, setup, None]
                    cur["bits"].append(bit)
                    pending.append(bit)
                    state = "data"
                    bits = cur["bits"]
                    if (fa and len(bits) >= 2 and bits[-2][1] == 0):
                        cur["complete"] = True
                        cur["end"] = cycle
                        frames.append(cur)
                        state, cur = "idle", None
        for i in changed:
            last[i] = cycle
        pending = [p for p in pending if p[4] is None]
        a, b = na, nb_
    if cur is not None and cur["bits"]:
        cur["end"] = None
        frames.append(cur)
    for f in frames:
        bits = [tuple(x) for x in f["bits"]]
        data = bits[:-3] if f["complete"] else bits
        f["bits"] = bits
        f["data_bits"] = data
        f["wire"] = bytes_of([x[2] or 0 for x in data])
        f["nbits"] = len(data)
        if f["wire"]:
            f["frame"], f["cs"] = frame_of_wire(f["wire"])
            f["cs_ok"] = (f["nbits"] % 32 == 8 and
                          checksum(f["frame"]) == f["cs"])
        else:
            f["frame"], f["cs"], f["cs_ok"] = b"", None, False
    return frames


def check_bits(fr: Dict, *, clock: int = CLOCK) -> Dict:
    """W's windows on a decoded frame's data bits: every hold at least
    0.25 us, every setup at least :data:`SETUP_MIN_NS` (UNCHECKED), the
    clock falls' spacing; the lead-out ends it. Returns the violations and
    the measured extremes in clocks (``min_hold``, ``min_setup``,
    ``periods``: fall-to-fall spacing)."""
    ns = 1e9 / clock
    bits = fr["bits"]
    out = {"violations": [], "min_hold": None, "min_setup": None,
           "periods": sorted({y[0] - x[0] for x, y in zip(bits, bits[1:])})}
    for cycle, line, data, setup, hold in bits:
        if line == 2:
            out["violations"].append(("both lines fell", cycle))
            continue
        if hold is not None:
            out["min_hold"] = hold if out["min_hold"] is None else min(out["min_hold"], hold)
            if hold * ns < HOLD_MIN_NS:
                out["violations"].append(("hold", cycle, hold))
        out["min_setup"] = setup if out["min_setup"] is None else min(out["min_setup"], setup)
        if setup * ns < SETUP_MIN_NS:
            out["violations"].append(("setup", cycle, setup))
    if not fr["complete"]:
        out["violations"].append(("no lead-out", fr.get("end")))
    return out


# ---------------------------------------------------------------- models
class LineRecorder(Model):
    """Records the two resolved lines at every change: ``edges``, the
    ``[(cycle, a, b)]`` that :func:`decode` reads."""

    def __init__(self, a="BIDIR0", b="BIDIR1") -> None:
        self.pa, self.pb = pad_of(a), pad_of(b)
        self.edges: List[Tuple[int, int, int]] = []

    def observe(self, lines) -> None:
        a, b = lines.get(self.pa), lines.get(self.pb)
        if not self.edges or self.edges[-1][1:] != (a, b):
            self.edges.append((lines.cycle, a, b))

    def frames(self) -> List[Dict]:
        return decode(self.edges)


#: The model controller's deviceinfo (M's 28-word structure). Synthetic
#: content: the function word is M's controller code; function_data,
#: strings and power figures are this model's own, not a real device's.
FUNC_DATA = 0x000F06FE          # UNCHECKED: a plausible control mask
DEVINFO = (be32(FUNC_CONTROLLER) + be32(FUNC_DATA) + be32(0) + be32(0)
           + bytes([0xFF, 0x00])
           + b"LOOM MAPLE MODEL CONTROLLER".ljust(30)
           + b"Produced for the Loom test bench, not a Sega product".ljust(60)
           + (0x01AE).to_bytes(2, "little") + (0x01F4).to_bytes(2, "little"))
assert len(DEVINFO) == 28 * 4

#: C's condition: buttons (little endian, 1 = released), triggers, sticks.
IDLE_COND = bytes([0xFF, 0xFF, 0x00, 0x00, 0x80, 0x80, 0x80, 0x80])


class MapleDevice(Model):
    """A controller on port A (M: main peripheral, address 0x20).

    It decodes every frame on the lines (W's rules, :func:`decode`). A frame
    addressed to it with a good checksum gets one reply ``reply_us`` after
    the lead-out (P): command 1, the deviceinfo (command 5); command 9 with
    the controller function, data transfer (command 8: the function word and
    ``cond``); any other command -3. It drives both lines push-pull only
    while it sends (the ``planned`` waveform of :func:`plan_frame` with
    ``phase`` and ``fall`` clocks) and releases them otherwise, the board's
    pull-ups holding the bus high. ``received`` and ``sent`` keep what went
    by, ``answer=False`` makes it mute."""

    def __init__(self, a="BIDIR0", b="BIDIR1", *, clock: int = CLOCK,
                 phase: Optional[int] = None, fall: Optional[int] = None,
                 reply_us: float = REPLY_US, cond: bytes = IDLE_COND,
                 address: int = CTRL_A, answer: bool = True,
                 corrupt: bool = False) -> None:
        self.pa, self.pb = pad_of(a), pad_of(b)
        self.clock = clock
        self.phase = phase or clocks(PHASE_US, clock)
        self.fall = fall or self.phase // 2
        self.reply = clocks(reply_us, clock)
        self.cond = bytes(cond)
        self.address = address
        self.answer = answer
        self.corrupt = corrupt
        self.rec = LineRecorder(a, b)
        self.received: List[Dict] = []
        self.sent: List[bytes] = []
        self.plan: List[Tuple[int, int, int]] = []
        self.level: Optional[Tuple[int, int]] = None
        self._fall_line = None

    def response(self, fr: bytes) -> Optional[bytes]:
        cmd, dst, src = fr[0], fr[1], fr[2]
        if dst != self.address:
            return None
        if cmd == CMD_DEVINFO_REQ:
            return frame(CMD_DEVINFO, src, self.address, DEVINFO)
        if cmd == CMD_GETCOND and fr[4:8] == be32(FUNC_CONTROLLER):
            return frame(CMD_DATA, src, self.address,
                         be32(FUNC_CONTROLLER) + self.cond)
        return frame(CMD_UNKNOWN, src, self.address)

    def drive(self, drive, cycle: int) -> None:
        while self.plan and self.plan[0][0] <= cycle:
            _, a, b = self.plan.pop(0)
            self.level = (a, b)
            if not self.plan:
                self.level = None           # the last event is idle: release
        if self.level is not None:
            drive.set(self.pa, self.level[0])
            drive.set(self.pb, self.level[1])

    def observe(self, lines) -> None:
        a, b = lines.get(self.pa), lines.get(self.pb)
        prev = self.rec.edges[-1] if self.rec.edges else None
        self.rec.observe(lines)
        if prev is None or self.level is not None or self.plan:
            return
        if prev[1] == 1 and a == 0:         # an SDCKA fall
            if self._fall_line == 0:        # two in a row: a lead-out (W)
                self._frame_end(lines.cycle)
            self._fall_line = 0
        elif prev[2] == 1 and b == 0:
            self._fall_line = 1

    def _frame_end(self, cycle: int) -> None:
        frames = decode(self.rec.edges)
        self.rec.edges = self.rec.edges[-1:]
        self._fall_line = None
        if not frames or not frames[-1]["complete"]:
            return
        fr = frames[-1]
        self.received.append(fr)
        if not (self.answer and fr["cs_ok"]):
            return
        reply = self.response(fr["frame"])
        if reply is None:
            return
        wire = wire_bytes(reply)
        if self.corrupt:
            wire = wire[:-1] + bytes([wire[-1] ^ 0x01])
        self.sent.append(wire)
        # the lead-out's last rise comes after this fall: start from there
        start = cycle + self.reply
        self.plan = plan_frame(wire, start, phase=self.phase, fall=self.fall)


class MapleHost(Model):
    """A Dreamcast-side host: :meth:`send` plays one frame (W's waveform,
    :func:`plan_frame`, ``phase`` and ``fall`` clocks) from a given cycle,
    driving both lines push-pull, and releases them after the end pattern.
    The replies are read back from a :class:`LineRecorder`."""

    def __init__(self, a="BIDIR0", b="BIDIR1", *, clock: int = CLOCK,
                 phase: Optional[int] = None, fall: Optional[int] = None) -> None:
        self.pa, self.pb = pad_of(a), pad_of(b)
        self.phase = phase or clocks(PHASE_US, clock)
        self.fall = fall or self.phase // 2
        self.plan: List[Tuple[int, int, int]] = []
        self.level: Optional[Tuple[int, int]] = None

    def send(self, frame_bytes: bytes, start: int, *, corrupt: bool = False) -> int:
        """Schedule ``frame_bytes`` (M's order, no checksum) from ``start``;
        returns the cycle the bus is released."""
        wire = wire_bytes(frame_bytes)
        if corrupt:
            wire = wire[:-1] + bytes([wire[-1] ^ 0x80])
        self.plan = plan_frame(wire, start, phase=self.phase, fall=self.fall)
        return self.plan[-1][0]

    def busy(self) -> bool:
        return bool(self.plan) or self.level is not None

    def drive(self, drive, cycle: int) -> None:
        while self.plan and self.plan[0][0] <= cycle:
            _, a, b = self.plan.pop(0)
            self.level = (a, b) if self.plan else None
        if self.level is not None:
            drive.set(self.pa, self.level[0])
            drive.set(self.pb, self.level[1])
