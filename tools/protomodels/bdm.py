"""Freescale/NXP single-wire background debug (the HCS08 BDC on BKGD)
reference models: a debug host (a "pod"), an HCS08-style target and a
classifier of the host's lows.

Written from the documents, never from ``firmware/bdm_*.loom``:

* Freescale MC9S08GB/GT Data Sheet, Rev. 2.3, chapter 15 "Development
  Support" (read):

  - 15.3.1: BKGD is a pseudo-open-drain pin with an on-chip pull-up; all
    communication is started by the host with a falling edge; MSB first.
  - 15.3.2: 16 BDC clock cycles a bit; the interface times out if 512 BDC
    clock cycles pass between falling edges from the host, aborting the
    command. Figure 15-2 (host to target): the target perceives the start
    0 to 1 cycle after the host's fall and senses the level 10 cycles
    later; the drawing shows a 1 released about 4 cycles after the fall
    and a 0 about 13, and the earliest next bit at 16 (the 4 and 13 are
    read off the drawing, not given as numbers in the text). Figure 15-3
    (target sends a 1): the host holds the line low "at least two target
    BDC cycles" and must release it before the target's speedup pulse 7
    cycles after the perceived start; the host samples about 10 cycles
    after it started the bit. Figure 15-4 (target sends a 0): the target
    drives BKGD low for 13 cycles, then a speedup pulse.
  - 15.3.3 and Table 15-1: command codes and coding structures, ``d`` =
    a delay of 16 BDC cycles; BACKGROUND 90/d, READ_STATUS E4/SS,
    WRITE_CONTROL C4/CC, READ_BYTE E0/AAAA/d/RD, WRITE_BYTE C0/AAAA/WD/d,
    ACK_ENABLE D5/d, ACK_DISABLE D6/d (both "refer to HCS08RMv1", which
    could not be fetched). SYNC: the host drives BKGD low at least 128
    cycles of the slowest possible BDC clock, then releases it; the target
    waits for BKGD high, delays 16 cycles, drives it low 128 cycles, then
    a one-cycle speedup pulse; the host measures that low.
  - 15.5.1.1 BDCSCR: ENBDM 7, BDMACT 6, BKPTEN 5, FTS 4, CLKSW 3, WS 2,
    WSF 1, DVF 0; normal reset 0x00; BDMACT, WS, WSF, DVF read-only.
    BACKGROUND enters active background mode only if ENBDM is 1.
  - Chapter 1: ICGLCLK, the alternate BDC clock source, is about 8 MHz.

* NXP "S12BDM V4 Block Guide" (the HCS12 BDM of the same protocol, read):
  4.6 a host 1 must be high again no later than 8 target cycles after the
  fall; 4.7 the ACK pulse: 16 BDC cycles low then a speedup pulse, issued
  no earlier than 32 cycles after the 16th tick of the command's last bit;
  read commands ACK when the data is ready, writes when done; ACK_ENABLE
  is itself ACKed; 4.8 a pending ACK is aborted by a SYNC.

Speedup pulses are not modelled: the line here rises by its pull-up in
one clock, and nothing on it drives high.

Times are in clocks of the chip (45.45 MHz unless ``clock`` says
otherwise); ``cyc`` is one BDC cycle in clocks.
"""

from __future__ import annotations

from typing import Dict, Iterator, List, Optional, Sequence, Tuple

from .onewire import Agent, OneWireBus  # noqa: F401  (the line model)

CLOCK = 45_450_000
BDC_HZ = 8_000_000          # chapter 1: ICGLCLK, about 8 MHz
BIT = 16                    # 15.3.2
SAMPLE = 10                 # 15.3.2, Figures 15-2 to 15-4
HOST_LOW1, HOST_LOW0 = 4, 13    # Figure 15-2's drawing (module doc)
RELEASE1_MAX = 8            # S12BDMV4 4.6
HOLD_MIN = 2                # 15.3.2, Figure 15-3 text
SPEEDUP = 7                 # 15.3.2, Figure 15-3 text
TARGET_LOW0 = 13            # 15.3.2, Figure 15-4 text
SYNC_REQ = 128              # 15.3.3: the host's SYNC low, at least
SYNC_DELAY = 16             # 15.3.3: the target's delay after the rise
SYNC_RESP = 128             # 15.3.3: the target's sync response low
TIMEOUT = 512               # 15.3.2
D = 16                      # Table 15-1 "d"
ACK_LOW, ACK_MIN = 16, 32   # S12BDMV4 4.7

BACKGROUND, READ_STATUS, WRITE_CONTROL = 0x90, 0xE4, 0xC4
READ_BYTE, WRITE_BYTE = 0xE0, 0xC0
ACK_ENABLE, ACK_DISABLE = 0xD5, 0xD6
ENBDM, BDMACT, CLKSW = 0x80, 0x40, 0x08
STATUS_RO = 0x47            # BDMACT, WS, WSF, DVF (15.5.1.1)

#: Table 15-1 coding structures: (16-bit word sent, WD sent, d, RD count).
STRUCTURE = {
    BACKGROUND: (False, False, True, 0),
    READ_STATUS: (False, False, False, 1),
    WRITE_CONTROL: (False, True, False, 0),
    READ_BYTE: (True, False, True, 1),
    WRITE_BYTE: (True, True, True, 0),
    ACK_ENABLE: (False, False, True, 0),
    ACK_DISABLE: (False, False, True, 0),
}


def classify(low: float, cyc: float) -> object:
    """A host low of ``low`` clocks, for a BDC cycle of ``cyc`` clocks: 1
    (released by cycle 8, held at least 2), 0 (held past the sample point,
    10 plus the 1-cycle uncertainty, and released before 16), "sync" (128
    cycles or more), or "bad"."""
    c = low / cyc
    if HOLD_MIN <= c <= RELEASE1_MAX:
        return 1
    if SAMPLE + 1 <= c < BIT:
        return 0
    if c >= SYNC_REQ:
        return "sync"
    return "bad"


def command_bits(cc: int, word: Optional[int] = None, wd: Optional[int] = None) -> List[int]:
    """The host's bits of a command (Table 15-1): CC, then AAAA (or WD16),
    then WD, all MSB first."""
    out = [(cc >> (7 - i)) & 1 for i in range(8)]
    if word is not None:
        out += [(word >> (15 - i)) & 1 for i in range(16)]
    if wd is not None:
        out += [(wd >> (7 - i)) & 1 for i in range(8)]
    return out


class _Abort(Exception):
    """A SYNC request (a low of 128 cycles or more) or the 512-cycle timeout
    seen while a command was in progress."""


class _Gen(Agent):
    """An agent run by a generator, which sets ``self.pull`` (in effect from
    the next cycle) and yields ``("t", cycle)`` to sleep until ``cycle`` or
    ``("l", level, cycle)`` to sleep until the line is at ``level`` or
    ``cycle`` comes."""

    def __init__(self, clock: int, bdc_hz: float) -> None:
        self.clock_hz = clock
        self.cyc = clock / bdc_hz           # chip clocks per BDC cycle
        self.pull = False
        self.level, self.now = 1, 0
        self.violations: List[tuple] = []
        self._gen: Optional[Iterator] = None
        self._req: Optional[tuple] = None
        self.wake = 0

    def clock(self, level: int, cycle: int) -> bool:
        self.level, self.now = level, cycle
        if self._gen is None:
            self._gen = self.run()
        while True:
            r = self._req
            if r is not None:
                if r[0] == "t" and cycle < r[1]:
                    break
                if r[0] == "l" and level != r[1] and cycle < r[2]:
                    break
            try:
                self._req = next(self._gen)
            except StopIteration:
                self._req = ("t", 1 << 62)
        self.wake = self._req[1] if self._req[0] == "t" else self._req[2]
        return self.pull

    def run(self) -> Iterator:
        yield ("t", 1 << 62)

    def until(self, cycle: float) -> Iterator:
        yield ("t", max(self.now + 1, round(cycle)))

    def wait_level(self, level: int, timeout: Optional[float] = None) -> Iterator:
        """Until the line is at ``level``; True, or False on the timeout
        (``timeout`` in clocks from now)."""
        end = 1 << 62 if timeout is None else self.now + max(1, round(timeout))
        if self.level != level:
            yield ("l", level, end)
        return self.level == level


class BdmTarget(_Gen):
    """An HCS08-style BDC on the line (module doc), its BDC clock at
    ``bdc_hz``. ``memory`` maps 16-bit addresses to bytes (others read 0x00;
    writes to them are kept too); ``bdcscr`` is BDCSCR.

    Each host fall is its perceived start of a bit (the 0-to-1 cycle
    uncertainty taken as 0): it senses the level 10 cycles later, sends a 0
    by holding the line 13 cycles, and checks the host's lows (a 1 or a
    receive slot released by cycle 8 and held 2, a 0 held past 11 and
    released before 16, the next fall at least 16 after). A low of 128
    cycles is a SYNC: after the rise it waits 16 cycles and answers 128
    low; any command in progress is dropped. 512 cycles between host falls
    inside a command abort it. With ACK enabled, a command with a ``d``
    (and ACK_ENABLE itself; not ACK_DISABLE) is answered by a 16-cycle low
    ``ack_delay`` cycles (at least 32) after the 16th tick of its last bit.

    Records: ``syncs`` (the response's fall, rise), ``log`` ``(cc, word, wd,
    read bytes)``, ``aborts`` (cycle, why), ``acks`` (fall cycles),
    ``violations`` ``(what, cycle, value in cycles)``. ``silent`` never
    answers anything (a pod with no target)."""

    name = "target"

    def __init__(self, memory: Optional[Dict[int, int]] = None, *, bdcscr: int = 0,
                 clock: int = CLOCK, bdc_hz: float = BDC_HZ, ack_delay: float = 40,
                 silent: bool = False) -> None:
        super().__init__(clock, bdc_hz)
        self.memory = dict(memory or {})
        self.bdcscr = bdcscr
        self.ack = False
        self.ack_delay = max(ACK_MIN, ack_delay)
        self.silent = silent
        self.syncs: List[Tuple[int, int]] = []
        self.log: List[tuple] = []
        self.aborts: List[Tuple[int, str]] = []
        self.acks: List[int] = []
        self._last_fall: Optional[int] = None
        self._sync_due = False

    # ------------------------------------------------------------- bits
    def _bit(self, send: Optional[int] = None) -> Iterator:
        """One bit from the host's next fall: sends ``send`` (0 holds the
        line 13 cycles; 1 or None leaves it to the host) and returns the
        level sensed 10 cycles after the fall. Raises :class:`_Abort` on a
        SYNC request or the 512-cycle timeout."""
        cyc = self.cyc
        yield from self.wait_level(1)
        timeout = None
        if self._last_fall is not None:
            timeout = self._last_fall + TIMEOUT * cyc - self.now
        ok = yield from self.wait_level(0, timeout)
        if not ok:
            self.aborts.append((self.now, "timeout"))
            raise _Abort()
        fall = self.now
        if self._last_fall is not None and fall - self._last_fall < 0.97 * BIT * cyc:
            self.violations.append(("bit_time", fall, round((fall - self._last_fall) / cyc, 2)))
        if self._d_end is not None and fall < self._d_end:
            self.violations.append(("d", fall, round((self._d_end - fall) / cyc, 2)))
        self._d_end = None
        self._last_fall = fall
        rise = None
        if send == 0 and not self.silent:
            self.pull = True
        else:
            ok = yield from self.wait_level(1, SAMPLE * cyc)
            rise = self.now if ok else None
        yield from self.until(fall + SAMPLE * cyc)
        sensed = self.level
        if self.pull:
            yield from self.until(fall + TARGET_LOW0 * cyc)
            self.pull = False
            yield from self.until(self.now + 1)
        ok = yield from self.wait_level(1, fall + SYNC_REQ * cyc - self.now)
        if not ok:
            yield from self.wait_level(1)
            self.aborts.append((fall, "sync"))
            self._sync_due = True
            raise _Abort()
        if rise is None:
            rise = self.now
        low = (rise - fall) / cyc
        if send == 1 and not HOLD_MIN <= low < SPEEDUP:
            self.violations.append(("host_low", fall, round(low, 2)))
        if send is None and classify(rise - fall, cyc) != sensed:
            self.violations.append(("host_bit", fall, round(low, 2)))
        return sensed

    def _rx(self, n: int) -> Iterator:
        value = 0
        for _ in range(n):
            bit = yield from self._bit()
            value = value << 1 | bit
        return value

    def _tx(self, value: int) -> Iterator:
        for i in range(8):
            yield from self._bit((value >> (7 - i)) & 1)

    # -------------------------------------------------------------- run
    def run(self) -> Iterator:
        self._d_end: Optional[float] = None
        while True:
            try:
                if self._sync_due:
                    yield from self._sync()
                self._last_fall = None
                yield from self._command()
            except _Abort:
                self._d_end = None

    def _sync(self) -> Iterator:
        """15.3.3: the line is high again; 16 cycles, then 128 low."""
        self._sync_due = False
        yield from self.until(self.now + SYNC_DELAY * self.cyc)
        if self.silent:
            return
        fall = self.now + 1
        self.pull = True
        yield from self.until(fall + SYNC_RESP * self.cyc)
        self.pull = False
        self.syncs.append((fall, self.now + 1))
        yield from self.until(self.now + 1)

    def _command(self) -> Iterator:
        cc = yield from self._rx(8)
        st = STRUCTURE.get(cc)
        if st is None:
            self.log.append((cc, None, None, None))
            return
        word = (yield from self._rx(16)) if st[0] else None
        wd = (yield from self._rx(8)) if st[1] else None
        end = self._last_fall + BIT * self.cyc      # the 16th tick of the last bit
        data: List[int] = []
        if cc == BACKGROUND and self.bdcscr & ENBDM:
            self.bdcscr |= BDMACT
        elif cc == WRITE_CONTROL:
            self.bdcscr = (self.bdcscr & STATUS_RO) | (wd & ~STATUS_RO & 0xFF)
        elif cc == WRITE_BYTE:
            self.memory[word] = wd
        elif cc == ACK_ENABLE:
            self.ack = True
        elif cc == ACK_DISABLE:
            self.ack = False
        elif cc == READ_STATUS:
            data = [self.bdcscr]
        elif cc == READ_BYTE:
            data = [self.memory.get(word, 0) & 0xFF]
        if st[2] and self.ack and not self.silent:
            yield from self.until(end + self.ack_delay * self.cyc)
            fall = self.now + 1
            self.pull = True
            yield from self.until(fall + ACK_LOW * self.cyc)
            self.pull = False
            self.acks.append(fall)
            self._last_fall = fall
            yield from self.until(self.now + 1)
        elif st[2]:
            self._d_end = end + D * self.cyc - 1
        for byte in data:
            yield from self._tx(byte)
        self.log.append((cc, word, wd, data))


class BdmHost(_Gen):
    """A debug pod on the line (module doc), run over ``ops``:

    * ``("sync",)``: BKGD low ``sync_us`` (128 cycles of the slowest clock
      it allows), released; the target's response measured and its cycle,
      low / 128, used from then on; the next fall one bit time (16
      cycles) after the response's rise (the documents set no minimum;
      this pod's choice). Result ``("sync", low in clocks)`` or
      ``("nosync",)``.
    * ``("cmd", cc, word, wd, ack)``: the command of Table 15-1 with its
      16-bit word and WD if given, then its ``d`` (16 cycles, or the ACK
      pulse if ``ack``), then its RD bytes. Result ``("cmd", cc, [bytes])``
      or ``("noack", cc)``.
    * ``("bits", [b, ...])``: bare bits (a command cut short);
      ``("pause", us)``: the next fall ``us`` later.

    After an ACK the next fall is one bit time (16 cycles) after its rise
    (no minimum is given; this pod's choice). Bits: a fall every 16 cycles
    or later, a 1 released after 4 cycles, a
    0 after 13, a receive slot released after 4 and sampled at 10. It
    records the target's lows it saw in ``target_lows`` (cycles) and
    ``violations``: an ACK before 32 cycles, an ACK low not 16 +- 2, a sync
    response not 16 +- 3 cycles after the rise."""

    name = "host"

    def __init__(self, ops: Sequence[tuple], *, clock: int = CLOCK,
                 bdc_hz: float = BDC_HZ, sync_us: float = 130,
                 ack_timeout_us: float = 500, start: int = 100) -> None:
        super().__init__(clock, bdc_hz)
        self.ops = list(ops)
        self.us = clock / 1_000_000
        self.sync_us, self.ack_timeout_us, self.start = sync_us, ack_timeout_us, start
        self.results: List[tuple] = []
        self.done = False
        self._next = 0.0

    def run(self) -> Iterator:
        yield from self.until(self.start)
        self._next = self.now
        for op in self.ops:
            if op[0] == "sync":
                yield from self._sync()
            elif op[0] == "bits":
                for b in op[1]:
                    yield from self._slot(HOST_LOW1 if b else HOST_LOW0)
            elif op[0] == "pause":
                self._next += op[1] * self.us
            else:
                yield from self._cmd(*op[1:])
        self.done = True

    def _sync(self) -> Iterator:
        yield from self.until(self._next)
        self.pull = True
        yield from self.until(self.now + self.sync_us * self.us)
        self.pull = False
        yield from self.until(self.now + 2)
        rise = self.now
        ok = yield from self.wait_level(0, 64 * self.us)
        if not ok:
            self.results.append(("nosync",))
            self._next = self.now
            return
        fall = self.now
        yield from self.wait_level(1)
        low = self.now - fall
        self.cyc = low / SYNC_RESP
        delay = (fall - rise) / self.cyc
        if not SYNC_DELAY - 3 <= delay <= SYNC_DELAY + 3:
            self.violations.append(("sync_delay", fall, round(delay, 2)))
        self.results.append(("sync", low))
        self._next = self.now + BIT * self.cyc      # one bit time (a choice)

    def _slot(self, low: float) -> Iterator:
        """A fall at the next bit time, released after ``low`` cycles;
        returns the level 10 cycles after the fall."""
        yield from self.until(self._next)
        fall = self.now
        self.pull = True
        yield from self.until(fall + low * self.cyc)
        self.pull = False
        yield from self.until(fall + SAMPLE * self.cyc)
        level = self.level
        self._next = fall + BIT * self.cyc
        return level

    def _cmd(self, cc: int, word: Optional[int] = None, wd: Optional[int] = None,
             ack: bool = False) -> Iterator:
        st = STRUCTURE[cc]
        for b in command_bits(cc, word, wd):
            yield from self._slot(HOST_LOW1 if b else HOST_LOW0)
        if st[2] and ack:
            yield from self.until(self._next)
            end = self.now
            yield from self.until(self.now + 1)
            ok = yield from self.wait_level(0, self.ack_timeout_us * self.us)
            if not ok:
                self.results.append(("noack", cc))
                self._next = self.now
                return
            fall = self.now
            if fall - end < ACK_MIN * self.cyc - 2:
                self.violations.append(("ack_early", fall, round((fall - end) / self.cyc, 2)))
            yield from self.wait_level(1)
            low = (self.now - fall) / self.cyc
            if abs(low - ACK_LOW) > 2:
                self.violations.append(("ack_low", fall, round(low, 2)))
            self._next = self.now + BIT * self.cyc  # one bit time (a choice)
        elif st[2]:
            self._next += D * self.cyc
        data = []
        for _ in range(st[3]):
            value = 0
            for _ in range(8):
                bit = yield from self._slot(HOST_LOW1)
                value = value << 1 | bit
            data.append(value)
        self.results.append(("cmd", cc, data))
