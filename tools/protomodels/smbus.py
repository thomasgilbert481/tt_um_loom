"""SMBus reference models: PEC, a host, a device and the Address Resolution Protocol.

Written from the System Management Bus (SMBus) Specification, Version 3.1
(System Management Interface Forum, 2018-03-19; free from smbus.org), never
from Loom firmware. Every constant below names its section or table:

* **Timing, 100 kHz class** (Table 2, "SMBus AC specifications"): fSMB 10 to
  100 kHz; tBUF 4.7 us; tHD:STA 4.0 us; tSU:STA 4.7 us; tSU:STO 4.0 us;
  tHD:DAT 0; tSU:DAT 250 ns; tLOW 4.7 us minimum; tHIGH 4.0 us minimum and
  50 us maximum; tTIMEOUT 25 ms minimum, 35 ms maximum; tLOW:SEXT 25 ms and
  tLOW:MEXT 10 ms maximum. The specification gives no data-valid time
  (I2C's tVD); a bit a device drives must be on SDA tSU:DAT before the
  rise, so with the master's shortest low phase the check here is
  ``tLOW - tSU:DAT`` after the fall.
* **Timeout** (Table 2 note 3, section 4.2.2): a device that sees SCL held
  low longer than tTIMEOUT,MIN should release the bus and must reset its
  interface and accept a new START no later than tTIMEOUT,MAX.
* **PEC** (section 6.4, 6.4.1.3): a CRC-8 with C(x) = x^8 + x^2 + x + 1
  over every byte of the message from the first START, address bytes (with
  the R/W bit) included, ACK/NACK and START/STOP not; computed in the order
  the bits are sent (MSB first, section 6.3), so it is the RevEng
  catalogue's CRC-8/SMBUS (init 0, no reflection, no final XOR, check
  0xF4 over "123456789", the value ``test/test_be.py`` checks the CRC
  unit's ``smbus8`` preset against). The PEC is appended by whoever sent
  the last data byte. A slave "must ... verify the correctness of the PEC
  if present, and only process the message if the PEC is correct", and
  implementations are encouraged to NACK a bad PEC (6.4.1).
* **Protocols** (6.5.4 to 6.5.7): Write/Read Byte and Word (the word low
  byte first), Process Call (a Write Word and a Read Word joined by a
  repeated START), Block Write/Read (a byte count, not counting the PEC,
  0 to 255 bytes). A read ends with the master's NACK.
* **ARP** (6.6): the SMBus Device Default Address 1100 001b = 0x61
  (Table 10, 6.2.2.7); general commands 01h Prepare to ARP, 02h Reset
  Device, 03h Get UDID, 04h Assign Address; directed commands: odd = Get
  UDID of address c >> 1, even = Reset Device of address c >> 1 (Table 10).
  All ARP packets carry a PEC (6.6.3). The UDID is 128 bits (6.6.1, Table
  5: capabilities 127:120, version 119:112, vendor 111:96, device 95:80,
  interface 79:64, subsystem vendor 63:48, subsystem device 47:32,
  vendor-specific 31:0) sent UDID byte 15 first (Figure 56). Get UDID
  (6.6.3.4) is a Block Read with count 11h: 16 UDID bytes and Data 17 = the
  device's address with bit 0 = 1, or FFh while its AV flag is clear; only
  devices with AR clear answer; each one watches SDA while it sends and
  stops at the first bit it sent as 1 that reads 0 (6.6.3.12 step 22: "If a
  collision is detected at any time the device must stop transmitting"), so
  the lowest UDID wins. Assign Address (6.6.3.5) is a Block Write of count
  11h, the UDID and the new address (bit 0 ignored); a device NACKs the
  first UDID byte that differs (or the next), and a matching device ACKs
  the PEC only if it is right, else NACKs it and ignores the command; a
  match sets AR and AV. Prepare to ARP (6.6.3.2) clears AR; Reset Device
  (6.6.3.3) clears AR and, for a device with no persistent address, AV.
"""

from __future__ import annotations

import math
from collections import deque
from typing import Dict, List, Optional, Sequence

from .bench import UIO, Drive, Lines, Model, PinSpec, pad_of
from .i2c_master import I2cBusMaster, Transaction

CLOCK = 45_450_000                       # the signed-off clock (22 ns)

#: Table 2, per speed class, in seconds (the 1 MHz class is not used here).
SPEC = {
    100_000: dict(buf=4.7e-6, hd_sta=4.0e-6, su_sta=4.7e-6, su_sto=4.0e-6,
                  hd_dat=0.0, su_dat=250e-9, low=4.7e-6, high_min=4.0e-6,
                  high_max=50e-6),
    400_000: dict(buf=1.3e-6, hd_sta=0.6e-6, su_sta=0.6e-6, su_sto=0.6e-6,
                  hd_dat=0.0, su_dat=100e-9, low=1.3e-6, high_min=0.6e-6,
                  high_max=50e-6),
}
F_MIN = 10_000                           # fSMB minimum, every class
TIMEOUT_MIN, TIMEOUT_MAX = 25e-3, 35e-3  # tTIMEOUT, every class
LOW_SEXT, LOW_MEXT = 25e-3, 10e-3        # tLOW:SEXT, tLOW:MEXT maxima

DEFAULT_ADDRESS = 0x61                   # SMBus Device Default Address (Table 10)
ARP_PREPARE, ARP_RESET, ARP_GET_UDID, ARP_ASSIGN = 0x01, 0x02, 0x03, 0x04
UDID_COUNT = 0x11                        # 16 UDID bytes + the address (6.6.3.4)


def pec(data: Sequence[int], crc: int = 0) -> int:
    """CRC-8/SMBUS of ``data`` (6.4.1.3), continuing from ``crc``."""
    for byte in data:
        crc ^= byte & 0xFF
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


assert pec(b"123456789") == 0xF4         # the catalogue check value


def wr(addr: int) -> int:
    return (addr & 0x7F) << 1


def rd(addr: int) -> int:
    return ((addr & 0x7F) << 1) | 1


def udid_bytes(udid: int) -> List[int]:
    """The 16 UDID bytes in wire order, byte 15 (bits 127:120) first."""
    return [(udid >> (8 * (15 - i))) & 0xFF for i in range(16)]


class SmbusTiming:
    """The host's intervals in clocks: Table 2's minima for the speed class
    ``rate`` falls in (100 kHz class up to 100 kHz, else 400 kHz class).

    Same attribute names as :class:`~tools.protomodels.i2c_master.I2cTiming`
    so :class:`I2cBusMaster` can run on it. ``vd`` is where a bit the device
    drives is first checked: tSU:DAT before the rise (the module doc)."""

    def __init__(self, rate: int = 100_000, clock: int = CLOCK) -> None:
        cls = 100_000 if rate <= 100_000 else 400_000
        s = SPEC[cls]
        if not F_MIN <= rate <= 400_000:
            raise ValueError("%d Hz is outside the 100 and 400 kHz classes" % rate)

        def clocks(seconds: float) -> int:
            return int(math.ceil(seconds * clock - 1e-9))

        self.mode, self.rate, self.clock = "SMBus%dk" % (cls // 1000), rate, clock
        self.period = int(math.ceil(clock / rate))      # never above fSMB,max
        self.low = clocks(s["low"])
        self.high = self.period - self.low
        if not clocks(s["high_min"]) <= self.high <= int(s["high_max"] * clock):
            raise ValueError("SCL high %d clocks is outside tHIGH" % self.high)
        self.su_sta, self.hd_sta = clocks(s["su_sta"]), clocks(s["hd_sta"])
        self.su_sto, self.buf = clocks(s["su_sto"]), clocks(s["buf"])
        self.su_dat = clocks(s["su_dat"])
        self.vd = self.low - self.su_dat - 1
        self.hold = 0                                    # tHD:DAT minimum
        self.timeout_min = clocks(TIMEOUT_MIN)
        self.timeout_max = int(TIMEOUT_MAX * clock)

    def __repr__(self) -> str:
        return ("SmbusTiming(%d Hz: low %d, high %d, valid by %d clocks)"
                % (self.rate, self.low, self.high, self.vd))


# ---------------------------------------------------------------- the host
class SmbusHost(I2cBusMaster):
    """An SMBus host (master) at Table 2's minima, for device firmware.

    It is :class:`I2cBusMaster` (every bit a device drives is checked on SDA
    from ``vd`` after the fall to the end of the high phase; every bit the
    host drives must read back) on :class:`SmbusTiming`, with SMBus's
    transactions as helpers and three more operations:

    * ``("read_count", pec)``: a Block Read's byte count, ACKed, then that
      many data bytes, then the PEC if ``pec`` (the last byte NACKed);
    * ``("hold", clocks)``: keep SCL low ``clocks`` clocks with SDA let go,
      then let SCL go with no STOP (the timeout test of section 4.2.2);
    * ``("idle", clocks)``: the bus left free that long.

    ``scl`` and ``sda`` may be lists of pads (one board net on several
    pins): the host pulls all of them and reads the first. Every byte on
    the wire, written or read, is kept in the transaction's ``wire`` list,
    so :func:`pec_ok` can check a PEC the device sent.
    """

    def __init__(self, scl, sda, *, rate: int = 100_000, clock: int = CLOCK) -> None:
        scls = scl if isinstance(scl, (list, tuple)) and not isinstance(scl[0], int) else [scl]
        sdas = sda if isinstance(sda, (list, tuple)) and not isinstance(sda[0], int) else [sda]
        super().__init__(scls[0], sdas[0], rate=100_000 if rate <= 100_000 else 400_000,
                         clock=clock)
        self.t = SmbusTiming(rate, clock)
        self.scl_pads = [pad_of(p) for p in scls]
        self.sda_pads = [pad_of(p) for p in sdas]
        self.current: Optional[Transaction] = None

    def drive(self, drive: Drive, cycle: int) -> None:
        if not self.scl_rel:
            for p in self.scl_pads:
                drive.pull_low(p)
        if not self.sda_rel:
            for p in self.sda_pads:
                drive.pull_low(p)

    # ------------------------------------------------------- transactions
    def _q(self, ops) -> Transaction:
        tr = self.transaction(ops)
        tr.wire = []
        return tr

    def write_byte(self, addr, cmd, value, use_pec=True, bad_pec=False):
        """Write Byte (6.5.4), with a PEC (corrupted if ``bad_pec``)."""
        return self._write_msg(addr, [cmd, value], use_pec, bad_pec)

    def write_word(self, addr, cmd, word, use_pec=True, bad_pec=False):
        """Write Word (6.5.4): low byte first."""
        return self._write_msg(addr, [cmd, word & 0xFF, word >> 8], use_pec, bad_pec)

    def block_write(self, addr, cmd, data, use_pec=True, bad_pec=False):
        """Block Write (6.5.7): count, then the bytes."""
        return self._write_msg(addr, [cmd, len(data)] + list(data), use_pec, bad_pec)

    def send_byte(self, addr, cmd, use_pec=True, bad_pec=False):
        """Send Byte (6.5.2): Prepare to ARP and Reset Device use it."""
        return self._write_msg(addr, [cmd], use_pec, bad_pec)

    def _write_msg(self, addr, body, use_pec, bad_pec):
        msg = [wr(addr)] + [b & 0xFF for b in body]
        if use_pec:
            msg.append(pec(msg) ^ (0x01 if bad_pec else 0))
        return self._q([("start", None)] + [("write", b) for b in msg] + [("stop", None)])

    def read_byte(self, addr, cmd, use_pec=True):
        """Read Byte (6.5.5): command, repeated START, one byte (+ PEC)."""
        return self._read_msg(addr, [cmd], 1 + int(use_pec))

    def read_word(self, addr, cmd, use_pec=True):
        """Read Word (6.5.5): low byte first."""
        return self._read_msg(addr, [cmd], 2 + int(use_pec))

    def process_call(self, addr, cmd, word, use_pec=True):
        """Process Call (6.5.6): a word written, a word read back."""
        return self._read_msg(addr, [cmd, word & 0xFF, word >> 8], 2 + int(use_pec))

    def block_read(self, addr, cmd, use_pec=True):
        """Block Read (6.5.7): the device sends the count."""
        ops = [("start", None), ("write", wr(addr)), ("write", cmd & 0xFF),
               ("start", None), ("write", rd(addr)), ("read_count", use_pec),
               ("stop", None)]
        return self._q(ops)

    def _read_msg(self, addr, body, nread):
        ops = [("start", None), ("write", wr(addr))]
        ops += [("write", b & 0xFF) for b in body]
        ops += [("start", None), ("write", rd(addr))]
        ops += [("read", i + 1 < nread) for i in range(nread)] + [("stop", None)]
        return self._q(ops)

    # ARP (6.6.3), every packet with a PEC
    def prepare_to_arp(self):
        return self.send_byte(DEFAULT_ADDRESS, ARP_PREPARE)

    def reset_device(self):
        return self.send_byte(DEFAULT_ADDRESS, ARP_RESET)

    def get_udid(self):
        return self.block_read(DEFAULT_ADDRESS, ARP_GET_UDID)

    def assign_address(self, udid: int, addr: int, bad_pec=False):
        body = [ARP_ASSIGN, UDID_COUNT] + udid_bytes(udid) + [wr(addr)]
        return self._write_msg(DEFAULT_ADDRESS, body, True, bad_pec)

    def hold_scl(self, addr, cmd, clocks):
        """Address and command written, then SCL held low ``clocks``."""
        return self._q([("start", None), ("write", wr(addr)), ("write", cmd & 0xFF),
                        ("hold", clocks)])

    def idle(self, clocks):
        return self._q([("idle", clocks)])

    # ---------------------------------------------------------- sequencer
    def _main(self):
        t = self.t
        while True:
            if not self.queue:
                yield 1
                continue
            tr = self.queue.popleft()
            self.current = tr
            ops = deque(tr.ops)
            while ops:
                op, arg = ops.popleft()
                if op == "start":
                    yield from self._start()
                elif op == "stop":
                    yield from self._stop()
                elif op == "write":
                    ack = yield from self._write(arg)
                    tr.wire.append(arg)
                    tr.acks.append(ack)
                    if not ack:                          # give up: STOP now
                        tr.aborted = True
                        yield from self._stop()
                        break
                elif op == "read":
                    value = yield from self._read(bool(arg))
                    tr.wire.append(value)
                    tr.data.append(value)
                elif op == "read_count":
                    count = yield from self._read(True)
                    tr.wire.append(count)
                    tr.data.append(count)
                    n = count + int(bool(arg))
                    for i in range(n):
                        value = yield from self._read(i + 1 < n)
                        tr.wire.append(value)
                        tr.data.append(value)
                elif op == "hold":
                    self.sda_rel = 1                     # SCL stays low
                    tr.hold_start = self._cycle()
                    yield arg
                    self.scl_rel = 1                     # no STOP: SDA is high
                    self._own_bus = False
                    yield "scl"
                    yield t.buf
                else:                                    # "idle"
                    yield arg
            tr.done = True
            self.current = None


def pec_ok(tr: Transaction) -> bool:
    """True if the last byte of a read ``tr`` is the PEC of the rest."""
    return len(tr.wire) >= 2 and pec(tr.wire[:-1]) == tr.wire[-1]


# -------------------------------------------------------------- the device
class SmbusDevice(Model):
    """An ARP-capable SMBus device at bit level, written from section 6.6.

    It answers the four general ARP commands at the Device Default Address
    (Prepare to ARP, Reset Device, Get UDID with bitwise arbitration on
    SDA, Assign Address with the UDID compare and the PEC check) and, once
    its address is valid (AV), Write Byte and Read Byte of a 256-byte
    register file at that address. A received PEC that is wrong is NACKed
    and the message is not processed (6.4.1); a Write Byte with no PEC is
    applied at the STOP; a Read Byte sends the PEC when clocked for it. It
    has no persistent address (Table 9, "Non-PSA / Non-Random Number": AR
    and AV clear at reset), unless ``addr`` gives it one to start with.

    It changes SDA ``delay`` clocks after SCL falls and samples at the
    rise. While it sends it compares each bit it let go (1) with the line:
    a 0 there is a collision, and it stops sending at once (6.6.3.12 step
    22) and waits for the next START. ``lost`` counts those.
    """

    def __init__(self, scl, sda, udid: int, *, delay: int = 12,
                 addr: Optional[int] = None) -> None:
        self.scl, self.sda = pad_of(scl), pad_of(sda)
        self.udid, self.delay = udid, delay
        self.addr: Optional[int] = addr          # the address, when AV
        self.ar = False
        self.regs = bytearray(256)
        self.lost = 0
        self.pull = False
        self._pending = None                     # (cycle, pull)
        self.prev_scl = self.prev_sda = 1
        self.phase = "idle"
        self.msg: List[int] = []
        self._new_message()

    def _new_message(self):
        self.msg = []                            # every byte since the START
        self.cmd = None
        self.target = None
        self.udid_ok = True
        self.done = False                        # PEC seen: NACK the rest
        self.data: List[int] = []
        self.pec_seen = False

    def drive(self, drive: Drive, cycle: int) -> None:
        if self._pending is not None and cycle >= self._pending[0]:
            self.pull = self._pending[1]
            self._pending = None
        if self.pull:
            drive.pull_low(self.sda)

    def _set(self, cycle, pull):
        self._pending = (cycle + self.delay, bool(pull))

    def _release_now(self):
        self.pull = False
        self._pending = None

    def observe(self, lines: Lines) -> None:
        scl, sda, cycle = lines.get(self.scl), lines.get(self.sda), lines.cycle
        if scl and self.prev_scl and sda != self.prev_sda:
            self._release_now()
            if not sda:                          # START / repeated START
                if self.phase == "idle" and not self.msg:
                    self._new_message()
                self.phase, self.nbits, self.bits, self.first = "rx", 0, 0, True
            else:                                # STOP
                if self.target == "core" and self.cmd is not None \
                        and len(self.data) == 1 and not self.pec_seen:
                    self.regs[self.cmd] = self.data[0]
                self.phase = "idle"
                self._new_message()
        elif scl and not self.prev_scl:
            self._rise(sda)
        elif not scl and self.prev_scl:
            self._fall(cycle)
        self.prev_scl, self.prev_sda = scl, sda

    def _rise(self, sda):
        if self.phase == "rx":
            self.bits = (self.bits << 1) | sda
            self.nbits += 1
        elif self.phase == "tx":
            if (self.tx[0] >> (7 - self.nbits)) & 1 and not sda:
                self.lost += 1                   # collision: stop sending
                self._release_now()
                self.phase = "lost"
            else:
                self.nbits += 1
        elif self.phase == "ack_tx":
            self.master_ack = (sda == 0)

    def _fall(self, cycle):
        if self.phase == "rx" and self.nbits == 8:
            byte = self.bits & 0xFF
            self.msg.append(byte)
            first, self.first = self.first, False
            ack = self._rx(byte, first)
            self.ignore = ack is None
            self.read_addr = bool(ack) and first and (byte & 1)
            self._set(cycle, bool(ack))
            self.phase = "ack_rx"
        elif self.phase == "ack_rx":
            if self.ignore:
                self._set(cycle, False)
                self.phase = "lost"
            elif self.read_addr:
                self._next_tx(cycle)
            else:
                self._set(cycle, False)
                self.phase, self.nbits, self.bits = "rx", 0, 0
        elif self.phase == "tx":
            if self.nbits == 8:
                self.msg.append(self.tx.pop(0))
                self._set(cycle, False)          # the master's ACK bit
                self.phase = "ack_tx"
            else:
                self._set(cycle, not (self.tx[0] >> (7 - self.nbits)) & 1)
        elif self.phase == "ack_tx":
            if self.master_ack and self.tx:
                self._next_tx(cycle)
            else:
                self._set(cycle, False)
                self.phase = "lost"

    def _next_tx(self, cycle):
        if self.tx[0] == "PEC":
            self.tx[0] = pec(self.msg)
        self.phase, self.nbits = "tx", 0
        self._set(cycle, not (self.tx[0] >> 7) & 1)

    def _rx(self, byte, first):
        """ACK (True), NACK (False), or NACK and ignore the rest (None)."""
        if first:                                # an address byte
            a, read = byte >> 1, byte & 1
            if a == DEFAULT_ADDRESS:
                self.target = "arp"
            elif self.addr is not None and a == self.addr:
                self.target = "core"
            else:
                return None
            if not read:
                return True
            if self.target == "arp" and self.cmd == ARP_GET_UDID and not self.ar:
                me = ((self.addr << 1) | 1) if self.addr is not None else 0xFF
                self.tx = [UDID_COUNT] + udid_bytes(self.udid) + [me, "PEC"]
                return True
            if self.target == "core" and self.cmd is not None:
                self.tx = [self.regs[self.cmd], "PEC"]
                return True
            return None
        if self.done:
            return None
        if self.cmd is None:
            self.cmd = byte
            if self.target == "core":
                return True
            if byte in (ARP_PREPARE, ARP_RESET, ARP_ASSIGN):
                return True
            if byte == ARP_GET_UDID:
                return True if not self.ar else None
            return None                          # directed commands: not here
        self.data.append(byte)
        k = len(self.data)
        if self.target == "core":
            if k == 1:
                return True
            self.pec_seen, self.done = True, True
            if pec(self.msg) != 0:
                return False
            self.regs[self.cmd] = self.data[0]
            return True
        if self.cmd in (ARP_PREPARE, ARP_RESET):
            self.done = True
            if pec(self.msg) != 0:
                return False
            self.ar = False
            if self.cmd == ARP_RESET:
                self.addr = None
            return True
        if self.cmd == ARP_ASSIGN:
            if k == 1:
                return byte == UDID_COUNT or None
            if 2 <= k <= 17:
                if byte != udid_bytes(self.udid)[k - 2]:
                    self.udid_ok = False
                    return None
                return True
            if k == 18:
                return True
            self.done = True
            if pec(self.msg) != 0 or not self.udid_ok:
                return False
            self.addr = self.data[17] >> 1
            self.ar = True
            return True
        return None


class WireNet(Model):
    """One board wire on several ``uio`` pins (open drain, one pull-up).

    Two Loom threads never share a pin as a wired AND (a pin's output
    register holds whichever thread wrote last), so each device thread has
    its own SDA pin and this model is the copper joining them: when the
    chip pulls any pin of the net low, every pin of the net is pulled low
    from the next clock. Models on the net pull all its pins themselves.
    """

    def __init__(self, pins) -> None:
        self.pads = [pad_of(p) for p in pins]
        self.mask = 0
        for port, bit in self.pads:
            if port != UIO:
                raise ValueError("a wire net joins uio pads")
            self.mask |= 1 << bit
        self.low = False

    def drive(self, drive: Drive, cycle: int) -> None:
        if self.low:
            for p in self.pads:
                drive.pull_low(p)

    def observe(self, lines: Lines) -> None:
        self.low = bool(lines.uio_oe & ~lines.uio_out & self.mask)


class BusTiming(Model):
    """Measures a host's SCL/SDA timing on the wire against Table 2.

    Inside a message (START to STOP) it keeps every SCL low and high time,
    every SCL period (rise to rise), the START hold (SDA fall to SCL fall),
    the repeated-START set-up (SCL rise to SDA fall), the STOP set-up (SCL
    rise to SDA rise) and the bus-free time (STOP to the next START), in
    clocks, and :meth:`violations` lists each that breaks the class's
    limits. It looks at the resolved lines only, so it judges the bus, not
    who drives it.
    """

    def __init__(self, scl, sda, rate: int = 100_000, clock: int = CLOCK) -> None:
        self.scl, self.sda = pad_of(scl), pad_of(sda)
        self.spec = SPEC[100_000 if rate <= 100_000 else 400_000]
        self.f_max = 100_000 if rate <= 100_000 else 400_000
        self.clock = clock
        self.prev_scl = self.prev_sda = 1
        self.in_msg = False
        self.t_fall = self.t_rise = self.t_start = self.t_stop = None
        self.lows: List[int] = []
        self.highs: List[int] = []
        self.periods: List[int] = []
        self.hd_sta: List[int] = []
        self.su_sta: List[int] = []
        self.su_sto: List[int] = []
        self.buf: List[int] = []

    def observe(self, lines: Lines) -> None:
        scl, sda, c = lines.get(self.scl), lines.get(self.sda), lines.cycle
        if scl and self.prev_scl and sda != self.prev_sda:
            if not sda:                                  # START / Sr
                if self.in_msg and self.t_rise is not None:
                    self.su_sta.append(c - self.t_rise)
                elif self.t_stop is not None:
                    self.buf.append(c - self.t_stop)
                self.in_msg, self.t_start = True, c
            else:                                        # STOP
                if self.t_rise is not None:
                    self.su_sto.append(c - self.t_rise)
                self.in_msg, self.t_stop = False, c
        elif not scl and self.prev_scl:                  # fall
            if self.t_start is not None and self.t_start >= (self.t_rise or -1):
                self.hd_sta.append(c - self.t_start)
            elif self.in_msg and self.t_rise is not None:
                self.highs.append(c - self.t_rise)
            self.t_fall = c
        elif scl and not self.prev_scl:                  # rise
            if self.in_msg and self.t_fall is not None:
                self.lows.append(c - self.t_fall)
                if self.t_rise is not None and self.t_rise > (self.t_start or 0):
                    self.periods.append(c - self.t_rise)
            self.t_rise = c
        self.prev_scl, self.prev_sda = scl, sda

    def _clk(self, seconds: float) -> float:
        return seconds * self.clock

    def violations(self) -> List[tuple]:
        s, out = self.spec, []

        def check(name, values, lo=None, hi=None):
            for v in values:
                if (lo is not None and v < self._clk(lo)) or \
                        (hi is not None and v > self._clk(hi)):
                    out.append((name, v))

        check("tLOW", self.lows, lo=s["low"])
        check("tHIGH", self.highs, lo=s["high_min"], hi=s["high_max"])
        check("fSMB", self.periods, lo=1.0 / self.f_max)
        check("tHD:STA", self.hd_sta, lo=s["hd_sta"])
        check("tSU:STA", self.su_sta, lo=s["su_sta"])
        check("tSU:STO", self.su_sto, lo=s["su_sto"])
        check("tBUF", self.buf, lo=s["buf"])
        return out
