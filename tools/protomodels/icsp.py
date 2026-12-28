"""Microchip PIC In-Circuit Serial Programming (ICSP), low-voltage entry, of the
enhanced mid-range PIC12(L)F1501/PIC16(L)F150X: a device and a programmer,
written from the programming specification.

Source: Microchip, "PIC12(L)F1501/PIC16(L)F150X Memory Programming
Specification", DS41573C (2011), read in full:

  3.1  (p. 8)   user ID words at 8000h-8003h
  3.2  (p. 8)   device ID word at 8006h: DEV<8:0> in bits 13:5, REV<4:0> in 4:0
  Table 3-1 (p. 9) device ID values: PIC16F1503 DEV = 10 1100 111 (0x2CE0 | REV)
  3.3  (p. 9)   Configuration Words 1 and 2 at 8007h and 8008h
  3.4  (p. 9)   Calibration Words at 8009h and 800Ah (never erased)
  4.0  (p. 14)  commands and data LSb first; data changes on the rising edge
                of ICSPCLK and is latched on the falling edge
  4.2  (p. 14)  LVP entry: MCLR to VIL, then the 32-bit key 0100 1101 0100
                0011 0100 1000 0101 0000 ("MCHP", 0x4D434850) on ICSPDAT,
                "the LSb of the Least Significant nibble must be shifted in
                first" (the note says this differs from other parts); MCLR
                held at VIL for as long as the mode is wanted; exit by
                releasing MCLR
  4.3  (p. 15)  6-bit commands; a command with data is followed, after at
                least TDLY, by 16 clocks: a Start bit, the 14-bit word, a Stop
                bit. Table 4-1: Load Configuration 00h, Load Data 02h, Read
                Data 04h, Increment Address 06h, Reset Address 16h, Begin
                Internally Timed Programming 08h, Begin Externally Timed 18h,
                End Externally Timed 0Ah, Bulk Erase 09h, Row Erase 11h; the
                command's MSb (bit 5) is a don't-care
  4.3.1 (p. 15) Load Configuration sets the address to 8000h
  4.3.3 (p. 16) Read Data: ICSPDAT becomes an output at the first falling
                edge of the payload, the data bits go out from its second
                rising edge, and the pin is released after the 16th falling
                edge
  4.3.4 (p. 17) Increment Address wraps 7FFFh to 0000h and FFFFh to 8000h
  4.3.6 (p. 18) Begin Internally Timed Programming; the word is not erased
                first (flash can only clear bits); wait TPINT
  4.3.9 (p. 19) Bulk Erase: program memory and the Configuration Words (and
                the user IDs when the address is 8000h-8008h); wait TERAB
  4.3.10 (p. 20) Row Erase; Table 4-2: PIC16(L)F1503 rows of 16 words, 16
                latches, PC<15:4> select the row
  5.0  (p. 21)  the latches hold the loaded words, aligned with the PC's LSbs
  Table 8-1 (p. 33): TENTS >= 100 ns, TENTH >= 250 us, TCKL >= 100 ns,
                TCKH >= 100 ns, TDS >= 100 ns, TDH >= 100 ns, TCO <= 80 ns,
                TLZD <= 80 ns, THZD <= 80 ns, TDLY >= 1.0 us, TERAB <= 5 ms,
                TERAR <= 2.5 ms, TPINT <= 2.5 ms (program memory) and 5 ms
                (Configuration Words), TEXIT >= 1 us
  Figure 8-8 (p. 36): LVP entry (powered) with 33 clocks, the key's LSb first

Cross-check with an open programmer: jaromir-sukuba/a-p-prog,
``fw/pp/pp.ino`` (commit 6cc12aa): ``enter_progmode`` (lines 662-673) pulls
MCLR low, waits 300 us, sends 0x50, 0x48, 0x43, 0x4D each LSb first
(``isp_send``, lines 539-561) and then one more clock with data 0 (the 33rd
clock of Figure 8-8); ``isp_read_pgm`` (lines 411-420) sends 04h, reads 16
bits and sends 06h; ``isp_read_14s`` (lines 527-534) keeps bits 14:1 of the
16 read.

Model choices (the specification leaves them open): the 33rd clock of the
entry is required and its data ignored; a key is matched over any 32
consecutive bits (a wrong key leaves the device in Reset); the device
answers at TCO after each edge (default the specification's worst, 80 ns);
programming finishes after ``tpint`` clocks (default the specification's
2.5 ms); no code protection.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

from .bench import Drive, Lines, Model, PinSpec, pad_of

CLOCK = 45_450_000                  # the signed-off Loom clock

KEY = 0x4D434850                    # "MCHP", 4.2: shifted LSb first
KEY_CLOCKS = 33                     # Figure 8-8

# Table 4-1 (the command's bit 5 is a don't-care)
LOAD_CONFIG = 0x00
LOAD_DATA = 0x02
READ_DATA = 0x04
INC_ADDR = 0x06
RESET_ADDR = 0x16
BEGIN_INT = 0x08
BEGIN_EXT = 0x18
END_EXT = 0x0A
BULK_ERASE = 0x09
ROW_ERASE = 0x11

CONFIG_BASE = 0x8000                # 4.3.1
USER_ID = 0x8000                    # 3.1, 8000h-8003h
DEVICE_ID_ADDR = 0x8006             # 3.2
CONFIG1, CONFIG2 = 0x8007, 0x8008   # 3.3
CALIB1, CALIB2 = 0x8009, 0x800A     # 3.4
DEV_PIC16F1503 = 0b101100111        # Table 3-1, DEV<8:0>
REV_MODEL = 0x02                    # model choice: REV<4:0>
DEVICE_ID = (DEV_PIC16F1503 << 5) | REV_MODEL      # 0x2CE2
ROW = 16                            # Table 4-2, PIC16(L)F1503
FLASH_WORDS = 2048                  # PIC16F1503: 2K words
WORD_MASK = 0x3FFF

# Table 8-1, seconds
T_ENTS = 100e-9
T_ENTH = 250e-6
T_CKL = 100e-9
T_CKH = 100e-9
T_DS = 100e-9
T_DH = 100e-9
T_CO = 80e-9
T_DLY = 1.0e-6
T_ERAB = 5e-3
T_ERAR = 2.5e-3
T_PINT = 2.5e-3
T_PINT_CONFIG = 5e-3
T_EXIT = 1e-6


def clocks(seconds: float, clock: int = CLOCK) -> int:
    """A minimum time in whole clocks (rounded up)."""
    return math.ceil(seconds * clock - 1e-9)


def key_bits(key: int = KEY) -> List[int]:
    """The 32 key bits in wire order (LSb first, 4.2)."""
    return [(key >> i) & 1 for i in range(32)]


def command_bits(cmd: int) -> List[int]:
    """A 6-bit command in wire order (LSb first, 4.0)."""
    return [(cmd >> i) & 1 for i in range(6)]


def payload_bits(word: int) -> List[int]:
    """Start bit 0, the 14-bit word LSb first, Stop bit 0 (4.3)."""
    return [0] + [(word >> i) & 1 for i in range(14)] + [0]


class IcspDevice(Model):
    """A PIC16F1503 in low-voltage ICSP, clocked by the programmer's ICSPCLK.

    Args:
        clk, data, mclr: the pads of ICSPCLK (an input), ICSPDAT (a ``uio``
            pad the device drives push-pull while it answers a Read Data) and
            MCLR.
        clock: the bench clock in Hz, to turn Table 8-1's times into clocks.
        tco: clocks from an edge to the device's new ICSPDAT level
            (default the specification's worst, 80 ns).
        tpint: clocks a Begin Internally Timed Programming or an erase keeps
            the device busy (default 2.5 ms, TPINT and TERAR).
        flash: initial program-memory words ``{address: word}``.

    Records: ``commands`` (``(cycle, code)``), ``loads`` (``(cycle, code,
    word)``), ``reads`` (``(cycle, address, word)``), ``timing`` (the
    programmer's violations of Table 8-1, as text), ``rises`` and ``falls``.
    ``in_program`` is True in Program/Verify mode; ``pc`` is the address.
    """

    def __init__(self, clk: PinSpec = "OUT0", data: PinSpec = "BIDIR0",
                 mclr: PinSpec = "OUT1", *, clock: int = CLOCK,
                 tco: Optional[int] = None, tpint: Optional[int] = None,
                 flash: Optional[Dict[int, int]] = None) -> None:
        self.clk, self.data, self.mclr = pad_of(clk), pad_of(data), pad_of(mclr)
        self.clock = clock
        self.tco = tco if tco is not None else clocks(T_CO, clock)
        self.tpint = tpint if tpint is not None else clocks(T_PINT, clock)
        self.min_ckl, self.min_ckh = clocks(T_CKL, clock), clocks(T_CKH, clock)
        self.min_ds, self.min_dh = clocks(T_DS, clock), clocks(T_DH, clock)
        self.min_dly, self.min_enth = clocks(T_DLY, clock), clocks(T_ENTH, clock)
        self.flash = [WORD_MASK] * FLASH_WORDS
        for a, v in (flash or {}).items():
            self.flash[a] = v & WORD_MASK
        self.config = {a: WORD_MASK for a in range(USER_ID, USER_ID + 4)}
        self.config.update({DEVICE_ID_ADDR: DEVICE_ID, CONFIG1: WORD_MASK,
                            CONFIG2: WORD_MASK, CALIB1: 0x2A55, CALIB2: 0x1F80})
        self.commands: List[Tuple[int, int]] = []
        self.loads: List[Tuple[int, int, int]] = []
        self.reads: List[Tuple[int, int, int]] = []
        self.timing: List[str] = []
        self.rises: List[int] = []
        self.falls: List[int] = []
        self.entered_at: Optional[int] = None
        self._clk, self._data, self._mclr = 0, 0, 1
        self._data_change = -10**9
        self._quiet_until = -1
        self._mclr_low: Optional[int] = None
        self._out: Optional[int] = None
        self._due: List[Tuple[int, Optional[int]]] = []
        self._reset_state()

    def _reset_state(self) -> None:
        self.in_program = False
        self.pc = 0
        self.latches: Dict[int, int] = {}
        self.busy_until = -1
        self._key = 0
        self._key_n = 0
        self._extra = False             # the 33rd clock is owed
        self._phase = "cmd"
        self._bits: List[int] = []
        self._cmd: Optional[int] = None
        self._word = 0
        self._edge = 0                  # payload clocks so far (read)
        self._dly_from: Optional[int] = None
        self._first_edge = True

    # ------------------------------------------------------------ driver
    def _set_out(self, cycle: int, level: Optional[int]) -> None:
        self._due.append((cycle + self.tco, level))

    def drive(self, drive: Drive, cycle: int) -> None:
        while self._due and self._due[0][0] <= cycle:
            self._out = self._due.pop(0)[1]
        if self._out is not None:
            drive.set(self.data, self._out)

    @property
    def driving(self) -> bool:
        return self._out is not None or any(lv is not None for _, lv in self._due)

    # ------------------------------------------------------------- pads
    def observe(self, lines: Lines) -> None:
        c = lines.cycle
        clk, data, mclr = (lines.get(self.clk), lines.get(self.data),
                           lines.get(self.mclr))
        if mclr != self._mclr:
            self._mclr = mclr
            if mclr == 0:
                self._mclr_low = c
                self._reset_state()
            else:                                   # 4.2: exit
                self._mclr_low = None
                self._due, self._out = [], None
                self._reset_state()
        if data != self._data:
            if (self._mclr_low is not None and not self.driving and self.falls
                    and self._phase != "read" and c > self._quiet_until
                    and c - self.falls[-1] < self.min_dh):
                self.timing.append("TDH %d clocks at %d" % (c - self.falls[-1], c))
            self._data, self._data_change = data, c
        if clk == self._clk:
            return
        self._clk = clk
        if self._mclr_low is None:
            return
        if self._first_edge:
            self._first_edge = False
            if c - self._mclr_low < self.min_enth:
                self.timing.append("TENTH %d clocks" % (c - self._mclr_low))
        if clk:
            if self.falls and c - self.falls[-1] < self.min_ckl:
                self.timing.append("TCKL %d clocks at %d" % (c - self.falls[-1], c))
            if self._dly_from is not None and c - self._dly_from < self.min_dly:
                self.timing.append("TDLY %d clocks at %d" % (c - self._dly_from, c))
            self._dly_from = None
            if c < self.busy_until:
                self.timing.append("clock while busy at %d" % c)
            self.rises.append(c)
            if self._phase == "read":
                self._read_rise(c)
        else:
            if self.rises and c - self.rises[-1] < self.min_ckh:
                self.timing.append("TCKH %d clocks at %d" % (c - self.rises[-1], c))
            self.falls.append(c)
            if self._phase == "read":
                self._read_fall(c)
                return
            if not self.driving and c - self._data_change < self.min_ds:
                self.timing.append("TDS %d clocks at %d" % (c - self._data_change, c))
            self._latch(c, data)

    # ------------------------------------------------------ serial layer
    def _latch(self, c: int, b: int) -> None:
        """A bit latched at a falling edge (4.0)."""
        if not self.in_program:
            if self._extra:                         # the 33rd clock
                self._extra = False
                self.in_program = True
                self.entered_at = c
                return
            self._key = (self._key >> 1) | (b << 31)    # LSb first (4.2)
            self._key_n = min(self._key_n + 1, 32)
            if self._key_n == 32 and self._key == KEY:
                self._extra = True
            return
        self._bits.append(b)
        if self._phase == "cmd" and len(self._bits) == 6:
            code = sum(v << i for i, v in enumerate(self._bits)) & 0x1F
            self._bits = []
            self.commands.append((c, code))
            self._dly_from = c
            self._command(c, code)
        elif self._phase == "load" and len(self._bits) == 16:
            word = sum(v << i for i, v in enumerate(self._bits[1:15]))
            self._bits = []
            self._phase = "cmd"
            self.loads.append((c, self._cmd, word))
            if self._cmd == LOAD_CONFIG:
                self.pc = CONFIG_BASE               # 4.3.1
            self.latches[self.pc % ROW] = word      # 5.0

    def _command(self, c: int, code: int) -> None:
        if code in (LOAD_CONFIG, LOAD_DATA):
            self._phase, self._cmd = "load", code
        elif code == READ_DATA:
            self._phase, self._edge = "read", 0
            self._word = self.read(self.pc)
            self.reads.append((c, self.pc, self._word))
        elif code == INC_ADDR:                      # 4.3.4
            if self.pc == 0x7FFF:
                self.pc = 0
            elif self.pc == 0xFFFF:
                self.pc = CONFIG_BASE
            else:
                self.pc += 1
        elif code == RESET_ADDR:
            self.pc = 0
        elif code in (BEGIN_INT, BEGIN_EXT):
            self._program()
            self.busy_until = c + self.tpint
        elif code == BULK_ERASE:                    # 4.3.9
            self.flash = [WORD_MASK] * FLASH_WORDS
            self.config[CONFIG1] = self.config[CONFIG2] = WORD_MASK
            if CONFIG_BASE <= self.pc <= CONFIG2:
                for a in range(USER_ID, USER_ID + 4):
                    self.config[a] = WORD_MASK
            self.busy_until = c + self.tpint
        elif code == ROW_ERASE:                     # 4.3.10
            if self.pc < CONFIG_BASE:
                base = (self.pc & ~(ROW - 1)) % FLASH_WORDS
                for a in range(base, base + ROW):
                    self.flash[a] = WORD_MASK
            elif self.pc <= CONFIG2:
                for a in range(USER_ID, USER_ID + 4):
                    self.config[a] = WORD_MASK
            self.busy_until = c + self.tpint
        # END_EXT and the undefined codes: nothing to model

    def _read_fall(self, c: int) -> None:
        """4.3.3: output from the first falling edge, released after the 16th."""
        if self._edge == 0:
            self._set_out(c, 0)                     # the Start bit
        elif self._edge == 15:
            self._set_out(c, None)
            self._quiet_until = c + self.tco + 1    # its own release settles
            self._phase = "cmd"
        self._edge += 1

    def _read_rise(self, c: int) -> None:
        """Rising edges 2 .. 15 put the word out LSb first; 16 the Stop bit."""
        k = self._edge + 1                          # this rise's number
        if 2 <= k <= 15:
            self._set_out(c, (self._word >> (k - 2)) & 1)
        elif k == 16:
            self._set_out(c, 0)

    # ------------------------------------------------------------ memory
    def read(self, addr: int) -> int:
        if addr < CONFIG_BASE:
            return self.flash[addr] if addr < FLASH_WORDS else 0
        return self.config.get(addr, 0)

    def _program(self) -> None:
        """4.3.6 and 5.0: the loaded latches into the row the PC is in; flash
        is not erased first, so a write can only clear bits."""
        if self.pc >= CONFIG_BASE:
            if self.pc in (USER_ID, USER_ID + 1, USER_ID + 2, USER_ID + 3,
                           CONFIG1, CONFIG2):
                word = self.latches.get(self.pc % ROW)
                if word is not None:
                    self.config[self.pc] &= word
        elif self.pc < FLASH_WORDS:
            base = self.pc & ~(ROW - 1)
            for off, word in self.latches.items():
                self.flash[base + off] &= word
        self.latches = {}


class IcspHost(Model):
    """A low-voltage ICSP programmer written from the specification: the
    checking partner of :class:`IcspDevice` and the bench's programmer for
    ``firmware/icsp_device.loom``.

    ``ops`` is a list of ``("mclr", level)`` (low: then TENTH and more;
    high: then TEXIT and more), ``("key", value)`` (32 bits LSb first and the
    33rd clock with data 0, Figure 8-8), ``("cmd", code)``, ``("load",
    code, word)``, ``("read",)`` (Read Data: the payload's 16 bits sampled,
    the 14-bit word kept), ``("delay", clocks)``. ICSPCLK is high for
    ``high`` clocks and low for ``low``; ICSPDAT changes in the first clock
    of the high phase (4.0: data changes on the rising edge) and a read
    samples it in the last clock of the high phase, before the falling edge.
    After every command the clock rests low for ``dly`` clocks (TDLY).
    ``answers`` gets each read's word; ``raw`` its 16 sampled bits.
    """

    def __init__(self, ops, *, clk: PinSpec = ("ui", 0), data: PinSpec = "BIDIR0",
                 mclr: PinSpec = ("ui", 1), clock: int = CLOCK, high: int = 40,
                 low: int = 40, dly: Optional[int] = None) -> None:
        self.clk, self.data, self.mclr = pad_of(clk), pad_of(data), pad_of(mclr)
        self.clock, self.high, self.low = clock, high, low
        self.dly = dly if dly is not None else clocks(T_DLY, clock) + 2
        self.answers: List[int] = []
        self.raw: List[List[int]] = []
        self.done = False
        self._gen = self._run(list(ops))
        self._cur = next(self._gen)

    def drive(self, drive: Drive, cycle: int) -> None:
        clk, mclr, data = self._cur
        drive.set(self.clk, clk)
        drive.set(self.mclr, mclr)
        if data is not None:
            drive.set(self.data, data)

    def observe(self, lines: Lines) -> None:
        try:
            self._cur = self._gen.send(lines.get(self.data))
        except StopIteration:
            self.done = True

    def _run(self, ops):
        mclr = 1
        for _ in range(8):
            yield (0, mclr, 0)

        def bit(value):
            """One ICSPCLK cycle, high then low; returns the line sampled in
            the last clock of the high phase."""
            line = None
            for _ in range(self.high):
                line = yield (1, mclr, value)
            for _ in range(self.low):
                yield (0, mclr, value)
            return line

        def rest(n, value=0):
            for _ in range(n):
                yield (0, mclr, value)

        for op in ops:
            kind = op[0]
            if kind == "mclr":
                mclr = op[1]
                wait = T_ENTH if mclr == 0 else T_EXIT
                yield from rest(clocks(wait, self.clock) + 8)
            elif kind == "key":
                for b in key_bits(op[1]) + [0]:
                    yield from bit(b)
                yield from rest(self.dly)
            elif kind in ("cmd", "load", "read"):
                code = {"cmd": None, "load": None, "read": READ_DATA}[kind]
                code = op[1] if code is None else code
                for b in command_bits(code):
                    yield from bit(b)
                yield from rest(self.dly, None if kind == "read" else 0)
                if kind == "load":
                    for b in payload_bits(op[2]):
                        yield from bit(b)
                    yield from rest(self.dly)
                elif kind == "read":
                    got = []
                    for _ in range(16):
                        got.append((yield from bit(None)))
                    self.raw.append(got)
                    self.answers.append(sum(got[1 + i] << i for i in range(14)))
                    yield from rest(self.dly, None)
            elif kind == "delay":
                yield from rest(op[1])
        yield from rest(16)


def run_models(models, cycles: int, pullups: int = 1) -> None:
    """Step pin models with no chip (the device model's own checks)."""
    from .bench import resolve_pads
    lines = Lines()
    d = Drive()
    for cycle in range(cycles):
        d.clear()
        for m in models:
            m.drive(d, cycle)
        ui, uio, _ = resolve_pads(d, 0, 0, pullups, 0)
        lines.cycle, lines.ui, lines.uio = cycle, ui, uio
        lines.uo = 0
        for m in models:
            m.observe(lines)
        if all(getattr(m, "done", True) for m in models):
            return


class DataBridge(Model):
    """The board wire between two chip pins that carry one ICSPDAT, for a
    programmer thread and a device thread on the same Loom (two threads
    never share a pin). Whichever pin the chip drives is copied to the
    other one clock later; when neither is driven the pull-ups hold both.
    ``both`` counts cycles in which the chip drove both pins."""

    def __init__(self, a: PinSpec = "BIDIR0", b: PinSpec = "BIDIR1") -> None:
        self.a, self.b = pad_of(a), pad_of(b)
        self._to: Optional[Tuple[Tuple[str, int], int]] = None
        self.both = 0

    def drive(self, drive: Drive, cycle: int) -> None:
        if self._to is not None:
            drive.set(*self._to)

    def observe(self, lines: Lines) -> None:
        oe_a = (lines.uio_oe >> self.a[1]) & 1
        oe_b = (lines.uio_oe >> self.b[1]) & 1
        if oe_a and oe_b:
            self.both += 1
        if oe_a and not oe_b:
            self._to = (self.b, (lines.uio_out >> self.a[1]) & 1)
        elif oe_b and not oe_a:
            self._to = (self.a, (lines.uio_out >> self.b[1]) & 1)
        else:
            self._to = None


class Wire(Model):
    """A board wire from a chip output to a chip input, one clock late."""

    def __init__(self, src: PinSpec, dst: PinSpec, level: int = 1) -> None:
        self.src, self.dst, self.level = pad_of(src), pad_of(dst), level

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.dst, self.level)

    def observe(self, lines: Lines) -> None:
        self.level = lines.get(self.src)
