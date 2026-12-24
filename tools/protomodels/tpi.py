"""TPI reference models: an ATtiny10's Tiny Programming Interface and a host.

TPI is the three-wire programming interface of the ATtiny4/5/9/10 (RESET,
TPICLK, TPIDATA). Written from the data sheet, never from
``firmware/tpi_host.loom``:

Microchip, "ATtiny4/5/9/10 Data Sheet Complete", DS40002060A (2018),
chapter 15 "Programming interface" and chapter 16 "Memory Programming":

* 15.3.1 Enabling: RESET low (after tTOUT), wait tRST, then TPIDATA high
  for 16 TPICLK cycles. Table 17-4: tRST >= 400 ns at 5 V (2000 ns at
  1.8 V). 15.3.2: with NVMEN cleared, RESET high disables the TPI; with
  NVMEN set only a power-down does.
* 15.3.3, 15.3.4 frame: start bit (low), D0..D7 LSB first, even parity
  (P = D0 ^ .. ^ D7), two stop bits (high).
* 15.3.5 BREAK: 12 or more bits low.
* 15.3.6: data changes at falling edges of TPICLK and is sampled at rising
  edges; receive mode by default.
* 15.3.7: frame error (a stop bit read as zero), parity error and BREAK
  (a frame of all zeros) are exceptions: the access layer enters the error
  state and the physical layer waits for a BREAK.
* 15.3.8, 15.3.9: the target's TPIDATA driver is push-pull with an
  internal pull-up; it drives every 0 and only the first of successive 1s,
  then tri-states; while tri-stated in transmit mode a low line is a
  collision: the driver turns off and the access layer enters the error
  state.
* 15.3.10: on the turn from receive to transmit the target inserts GT + 2
  idle bits before its start bit (GT from TPIPCR, default 128); the host
  inserts at least one idle bit on its own turn back.
* 15.4.1, 15.4.2: every message is an instruction and its operands; two
  BREAKs resynchronise in every state.
* 15.5, Tables 15-1 .. 15-9: SLD 0x20, SLD+ 0x24, SST 0x60, SST+ 0x64,
  SSTPR 0x68 | a, SIN 0aa1aaaa, SOUT 1aa1aaaa, SLDCS 1000aaaa, SSTCS
  1100aaaa, SKEY 0xE0 followed by 8 bytes.
* 15.6, Table 15-10: the NVM key is 0x1289AB45CDD888FF; NVMEN in TPISR is
  then polled until set; writing NVMEN 0 disables NVM programming.
* 15.7, Tables 15-11 .. 15-13: TPISR CSS 0x00 (NVMEN bit 1), TPIPCR CSS
  0x02 (GT[2:0]: 0 +128, 1 +64, 2 +32, 3 +16, 4 +8, 5 +4, 6 +2, 7 +0 idle
  bits), TPIIR CSS 0x0F reads 0x80.
* 16.3, Tables 16-3, 16-7, 16-8, Figure 6-1: the code section is 1024
  bytes at 0x4000 (ATtiny9/10), the signature section at 0x3FC0 holds the
  manufacturer ID, device ID 1, device ID 2 (ATtiny10: 0x1E 0x90 0x03),
  lock bits at 0x3F00, configuration at 0x3F40, calibration at 0x3F80.
* 16.4.3 .. 16.4.5, 16.7, Table 16-10: NVMCSR (I/O 0x32, NVMBSY bit 7) and
  NVMCMD (I/O 0x33): NO_OPERATION 0x00, CHIP_ERASE 0x10, SECTION_ERASE
  0x14, WORD_WRITE 0x1D; a word is written low byte then high byte, the
  high byte starts the write; chip erase starts with a dummy write to a
  high byte in the code section; NVMBSY stays set until done.
* Table 17-9 (serial programming, VCC 5 V): TPICLK at most 2 MHz (period
  >= 500 ns), low and high pulses >= 200 ns, data setup to the rising edge
  >= 50 ns, hold after it >= 100 ns, target output valid <= 200 ns after
  the falling edge.

The order of the eight SKEY bytes is not in the data sheet: they go least
significant byte first, ``0xFF 0x88 0xD8 0xCD 0x45 0xAB 0x89 0x12``, as
avrdude sends them (``src/tpi.h`` lines 69-70, ``tpi_skey_cmd``). The
pointer-register byte selected by SSTPR's bit ``a`` (0 the low byte) is
from avrdude too (``src/avr.c`` lines 171-179, ``avr_tpi_setup_rw``:
``TPI_CMD_SSTPR | 0`` with the address's low byte, ``| 1`` with its high
byte): unchecked against the data sheet, which says only that bit ``a``
selects the byte.

Model choices the data sheet does not fix (unchecked, stated so tests do not
lean on them as facts): NVMEN is set ``nvmen_after`` TPICLK cycles after the
key's last byte; NVMBSY lasts ``busy_cycles`` TPICLK cycles; NVM reads are
allowed without NVMEN, NVM writes and NVMCMD writes are not; a Flash write
can only clear bits (16.4.3: writing an un-erased word corrupts it).
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence, Tuple

from .bench import Drive, Lines, Model, PinSpec, pad_of

CLOCK = 45_450_000          # the signed-off clock, 22 ns

# Instructions (Tables 15-2 .. 15-9)
SLD, SLD_INC, SST, SST_INC, SSTPR = 0x20, 0x24, 0x60, 0x64, 0x68
SIN, SOUT, SLDCS, SSTCS, SKEY = 0x10, 0x90, 0x80, 0xC0, 0xE0
KEY = 0x1289AB45CDD888FF                       # Table 15-10
KEY_BYTES = tuple((KEY >> (8 * i)) & 0xFF for i in range(8))   # LSB first
# Control and status space (Table 15-11)
TPISR, TPIPCR, TPIIR = 0x00, 0x02, 0x0F
NVMEN = 0x02
TPIIR_CODE = 0x80                              # Table 15-12
GUARD_BITS = (128, 64, 32, 16, 8, 4, 2, 0)     # Table 15-13, by GT[2:0]
# I/O registers and NVM commands (16.7, Table 16-10)
NVMCSR, NVMCMD = 0x32, 0x33
NVMBSY = 0x80
NO_OPERATION, CHIP_ERASE, SECTION_ERASE, WORD_WRITE = 0x00, 0x10, 0x14, 0x1D
# Data space (Figure 6-1, Tables 16-3, 16-7, 16-8)
LOCK_ADDR, CONFIG_ADDR, CALIB_ADDR, SIG_ADDR = 0x3F00, 0x3F40, 0x3F80, 0x3FC0
FLASH_ADDR, FLASH_SIZE = 0x4000, 1024          # ATtiny9/10
SIGNATURE = (0x1E, 0x90, 0x03)                 # ATtiny10
# Timing (Table 17-4, Table 17-9), seconds
T_RST = 400e-9              # at VCC = 5 V, the only voltage NVM programs at
T_CLCL_MIN = 500e-9         # 2 MHz
T_CLCH_MIN = T_CHCL_MIN = 200e-9
T_IVCH_MIN = 50e-9
T_CHIX_MIN = 100e-9
T_CLOV_MAX = 200e-9
FRAME_BITS = 12


def parity(byte: int) -> int:
    """Even parity of the eight data bits (15.3.4)."""
    return bin(byte & 0xFF).count("1") & 1


def frame_bits(byte: int, bad_parity: bool = False) -> List[int]:
    """The 12 bits of a frame in wire order: ST, D0..D7, P, SP1, SP2."""
    p = parity(byte) ^ int(bad_parity)
    return [0] + [(byte >> i) & 1 for i in range(8)] + [p, 1, 1]


def sio_opcode(base: int, addr: int) -> int:
    """SIN or SOUT with a 6-bit I/O address: ``x aa 1 aaaa`` (Tables 15-5, 15-6)."""
    return base | ((addr & 0x30) << 1) | (addr & 0x0F)


def guard_bits(tpipcr: int) -> int:
    """Idle bits the target adds on its turn to transmit, on top of the 2
    the turn always takes (15.3.10, Table 15-13)."""
    return GUARD_BITS[tpipcr & 7]


class TpiTarget(Model):
    """An ATtiny10's TPI, clocked by the host's TPICLK.

    Args:
        clk, data, reset: the pads of TPICLK (an input to the target),
            TPIDATA (a ``uio`` pad: the target drives it push-pull and the
            bench's pull-up stands for its internal pull-up) and RESET.
        clock: the bench clock in Hz, to turn the data sheet's times into
            clocks.
        tclov: clocks from a falling edge of TPICLK to the target's new
            TPIDATA level; default the data sheet's worst, 200 ns.
        nvmen_after, busy_cycles: model choices (module docstring).
        bad_parity, bad_stop: sets of answer numbers (0 the first answer)
            sent with the parity bit inverted, or with the second stop bit
            low (test faults).

    Records: ``answers`` (the bytes sent, with the cycle of their start
    bit's falling edge), ``received`` (bytes taken by the access layer),
    ``errors`` (``(cycle, kind)``: parity, frame, break, collision),
    ``timing`` (host-side violations of Table 17-9 and of the enable
    sequence), ``rises`` and ``falls`` (TPICLK edge cycles).
    """

    def __init__(self, clk: PinSpec = "OUT0", data: PinSpec = "BIDIR0",
                 reset: PinSpec = "OUT1", *, clock: int = CLOCK,
                 tclov: Optional[int] = None, nvmen_after: int = 30,
                 busy_cycles: int = 40, signature: Sequence[int] = SIGNATURE,
                 flash: Optional[Dict[int, int]] = None,
                 bad_parity: Sequence[int] = (),
                 bad_stop: Sequence[int] = ()) -> None:
        self.clk, self.data, self.reset = pad_of(clk), pad_of(data), pad_of(reset)
        self.clock = clock
        self.tclov = tclov if tclov is not None else math.ceil(T_CLOV_MAX * clock)
        self.setup_clk = math.ceil(T_IVCH_MIN * clock)
        self.hold_clk = math.ceil(T_CHIX_MIN * clock)
        self.trst_clk = math.ceil(T_RST * clock)
        self.nvmen_after, self.busy_cycles = nvmen_after, busy_cycles
        self.bad_parity = set(bad_parity)
        self.bad_stop = set(bad_stop)
        self.flash = bytearray([0xFF] * FLASH_SIZE)
        for a, v in (flash or {}).items():
            self.flash[a] = v & 0xFF
        self.sig = bytearray([0xFF] * 16)
        self.sig[0:3] = bytes(signature)
        self.lock, self.config, self.calib = 0xFF, 0xFF, 0x5A
        self.sram = bytearray(32)
        # records
        self.answers: List[Tuple[int, int]] = []
        self.received: List[int] = []
        self.errors: List[Tuple[int, str]] = []
        self.timing: List[Tuple[int, str]] = []
        self.rises: List[int] = []
        self.falls: List[int] = []
        self.enabled_at: Optional[int] = None
        # pad history
        self._clk = 0
        self._data = 1
        self._data_change = -10**9
        self._reset = 1
        self._reset_low = None
        self._enable_count = 0
        # driver: level now, and a change due at a cycle
        self._out: Optional[int] = None
        self._due: List[Tuple[int, Optional[int]]] = []
        self._power_on()

    # ------------------------------------------------------------ state
    def _power_on(self) -> None:
        self.enabled = False
        self.nvmen = False
        self.tpipcr = 0
        self.pr = 0
        self.nvmcmd = NO_OPERATION
        self.busy_until = -1
        self.bits = 0                   # TPICLK cycles since enabled
        self.nvmen_at: Optional[int] = None
        self._buffer: Optional[Tuple[int, int]] = None
        self._default()

    def _default(self) -> None:
        """Receive mode, access layer idle (after enabling or a BREAK)."""
        self.mode = "rx"
        self.error = False
        self._need_high = True          # a BREAK may be extended: wait for idle
        self._rx: Optional[List[int]] = None
        self._zeros = 0
        self._instr: Optional[int] = None
        self._operands: List[int] = []
        self._tx: List[int] = []
        self._tx_prev = 1
        self._tx_first = True
        self._tx_sent = self._tx_done = False
        self._driving = False

    def _fail(self, cycle: int, kind: str) -> None:
        self.errors.append((cycle, kind))
        self.error = True
        self.mode = "rx"
        self._rx = None
        self._zeros = 0
        self._tx = []
        self._release(cycle, now=True)

    # ----------------------------------------------------------- driver
    def _set_out(self, cycle: int, level: Optional[int]) -> None:
        self._due.append((cycle + self.tclov, level))

    def _release(self, cycle: int, now: bool = False) -> None:
        if now:
            self._due = []
            self._out = None
        else:
            self._set_out(cycle, None)
        self._driving = False

    def drive(self, drive: Drive, cycle: int) -> None:
        while self._due and self._due[0][0] <= cycle:
            self._out = self._due.pop(0)[1]
        if self._out is not None:
            drive.set(self.data, self._out)

    # ---------------------------------------------------------- the pads
    def observe(self, lines: Lines) -> None:
        c = lines.cycle
        clk = lines.get(self.clk)
        data = lines.get(self.data)
        rst = lines.get(self.reset)
        if data != self._data:
            if self.rises and c - self.rises[-1] < self.hold_clk \
                    and not self._driving and self._out is None:
                self.timing.append((c, "hold %d clocks after the rise" % (c - self.rises[-1])))
            self._data = data
            self._data_change = c
        if rst != self._reset:
            self._reset = rst
            if rst == 0:
                self._reset_low = c
                self._enable_count = 0
            elif not self.nvmen:
                self._power_on()
                self._release(c, now=True)
                self._reset_low = None
            # NVMEN still set: only a power-down leaves the TPI (15.3.2)
        if clk == self._clk:
            return
        self._clk = clk
        if clk:
            if self.falls and c - self.falls[-1] < math.ceil(T_CLCH_MIN * self.clock):
                self.timing.append((c, "low pulse %d clocks" % (c - self.falls[-1])))
            if self.rises and c - self.rises[-1] < math.ceil(T_CLCL_MIN * self.clock):
                self.timing.append((c, "period %d clocks" % (c - self.rises[-1])))
            self.rises.append(c)
            self._rise(c, data)
        else:
            if self.rises and c - self.rises[-1] < math.ceil(T_CHCL_MIN * self.clock):
                self.timing.append((c, "high pulse %d clocks" % (c - self.rises[-1])))
            self.falls.append(c)
            if self.enabled and self.mode == "tx":
                self._fall_tx(c)

    def _rise(self, c: int, data: int) -> None:
        if not self.enabled:
            if self._reset_low is None:
                return
            if c - self._reset_low < self.trst_clk:
                self.timing.append((c, "TPICLK within tRST of RESET low"))
                return
            self._enable_count = self._enable_count + 1 if data else 0
            if self._enable_count >= 16:            # 15.3.1
                self.enabled = True
                self.enabled_at = c
                self._default()
                self._need_high = False      # the 16 cycles were high
            return
        self.bits += 1
        if self.nvmen_at is not None and self.bits >= self.nvmen_at:
            self.nvmen, self.nvmen_at = True, None
        if self.mode == "tx":
            if not self._driving and self._tx_sent and data == 0:
                self._fail(c, "collision")          # 15.3.9
                return
            if self._tx_done:
                self.mode = "rx"                    # receive: driver off
                self._release(c, now=True)
                self._need_high = False
            return
        if not self._driving and self._out is None and \
                c - self._data_change < self.setup_clk:
            self.timing.append((c, "setup %d clocks" % (c - self._data_change)))
        self._rx_bit(c, data)

    def _rx_bit(self, c: int, b: int) -> None:
        if self.error or self._need_high:
            # error state: wait for a BREAK (12 lows); after one, for a high
            self._zeros = self._zeros + 1 if b == 0 else 0
            if self.error and self._zeros >= 12:
                self.errors.append((c, "break"))
                self._default()
                return
            if b == 1 and not self.error:
                self._need_high = False
            return
        if self._rx is None:
            if b == 0:
                self._rx = [0]
            return
        self._rx.append(b)
        if len(self._rx) < FRAME_BITS:
            return
        f, self._rx = self._rx, None
        if not any(f):                              # 15.3.7: a BREAK
            self.errors.append((c, "break"))
            self._default()
            return
        if f[10] == 0 or f[11] == 0:
            self._fail(c, "frame")
            return
        byte = sum(f[1 + i] << i for i in range(8))
        if f[9] != parity(byte):
            self._fail(c, "parity")
            return
        self.received.append(byte)
        self._access(c, byte)

    def _fall_tx(self, c: int) -> None:
        if not self._tx:
            return
        b = self._tx.pop(0)
        if b == 0:
            self._set_out(c, 0)
            self._driving = True
        elif self._tx_prev == 0 or self._tx_first:
            self._set_out(c, 1)                     # the first 1 is driven
            self._driving = True
        else:
            self._release(c)                        # then the pull-up
        self._tx_prev, self._tx_first = b, False
        self._tx_sent = True
        if not self._tx:
            self._tx_done = True

    def _send(self, c: int, byte: int) -> None:
        """Turn to transmit: GT + 2 idle bits, then the frame (15.3.10)."""
        n = len(self.answers)
        self.answers.append((c, byte))
        bits = frame_bits(byte, bad_parity=n in self.bad_parity)
        if n in self.bad_stop:
            bits[11] = 0                            # SP2 low: a frame error
        self._tx = [1] * (guard_bits(self.tpipcr) + 2) + bits
        self.mode = "tx"
        self._tx_prev, self._tx_first = 1, True
        self._tx_sent = self._tx_done = False

    # ------------------------------------------------------ access layer
    def _access(self, c: int, byte: int) -> None:
        if self._instr is None:
            op = byte
            if op & 0x10:                           # SIN 0aa1aaaa, SOUT 1aa1aaaa
                a = ((op >> 1) & 0x30) | (op & 0x0F)
                if op & 0x80:
                    self._instr = op
                else:
                    self._send(c, self.io_read(a))
                return
            hi = op & 0xF0
            if op in (SLD, SLD_INC):
                v = self.read(self.pr)
                if op == SLD_INC:
                    self.pr = (self.pr + 1) & 0xFFFF
                self._send(c, v)
            elif op in (SST, SST_INC) or op & 0xFE == SSTPR or hi == SSTCS:
                self._instr = op
            elif hi == SLDCS:
                self._send(c, self.css_read(op & 0x0F))
            elif op == SKEY:
                self._instr = op
            else:
                self.errors.append((c, "unknown instruction 0x%02X" % op))
            return
        op = self._instr
        self._operands.append(byte)
        if op == SKEY:
            if len(self._operands) < 8:
                return
            if tuple(self._operands) == KEY_BYTES:
                self.nvmen_at = self.bits + self.nvmen_after
        elif op & 0x90 == 0x90:
            self.io_write(((op >> 1) & 0x30) | (op & 0x0F), byte)
        elif op in (SST, SST_INC):
            self.write(self.pr, byte)
            if op == SST_INC:
                self.pr = (self.pr + 1) & 0xFFFF
        elif op & 0xFE == SSTPR:
            sh = 8 * (op & 1)
            self.pr = (self.pr & ~(0xFF << sh) | (byte << sh)) & 0xFFFF
        else:                                       # SSTCS
            self.css_write(op & 0x0F, byte)
        self._instr, self._operands = None, []

    # ------------------------------------------------- the target's spaces
    def css_read(self, a: int) -> int:
        if a == TPISR:
            return NVMEN if self.nvmen else 0
        if a == TPIPCR:
            return self.tpipcr
        if a == TPIIR:
            return TPIIR_CODE
        return 0

    def css_write(self, a: int, v: int) -> None:
        if a == TPISR:
            self.nvmen = bool(v & NVMEN) and self.nvmen
        elif a == TPIPCR:
            self.tpipcr = v & 7

    @property
    def busy(self) -> bool:
        return self.bits < self.busy_until

    def io_read(self, a: int) -> int:
        if a == NVMCSR:
            return NVMBSY if self.busy else 0
        if a == NVMCMD:
            return self.nvmcmd
        return 0

    def io_write(self, a: int, v: int) -> None:
        if a == NVMCMD and self.nvmen and not self.busy:
            self.nvmcmd = v & 0x3F

    def read(self, addr: int) -> int:
        """A byte of the data space (Figure 6-1)."""
        if addr < 0x40:
            return self.io_read(addr)
        if 0x40 <= addr < 0x60:
            return self.sram[addr - 0x40]
        if addr >= 0x3F00 and self.busy:
            return 0x00                     # 16.4: reading is inhibited
        if FLASH_ADDR <= addr < FLASH_ADDR + FLASH_SIZE:
            return self.flash[addr - FLASH_ADDR]
        if SIG_ADDR <= addr < SIG_ADDR + 4:
            return self.sig[addr - SIG_ADDR]
        if addr == LOCK_ADDR:
            return self.lock
        if addr == CONFIG_ADDR:
            return self.config
        if addr == CALIB_ADDR:
            return self.calib
        return 0xFF if addr >= 0x3F00 else 0

    def write(self, addr: int, value: int) -> None:
        if addr < 0x40:
            self.io_write(addr, value)
            return
        if 0x40 <= addr < 0x60:
            self.sram[addr - 0x40] = value
            return
        if addr < 0x3F00 or not self.nvmen or self.busy:
            return
        high = addr & 1
        cmd = self.nvmcmd
        code = FLASH_ADDR <= addr < FLASH_ADDR + FLASH_SIZE
        if cmd == WORD_WRITE:
            if not high:
                self._buffer = (addr, value)
                return
            lo_addr, lo = self._buffer or (addr - 1, 0xFF)
            if lo_addr != addr - 1:
                lo = 0xFF
            if code:
                i = addr - FLASH_ADDR
                self.flash[i - 1] &= lo      # Flash bits only go 1 -> 0
                self.flash[i] &= value
            elif addr - 1 == LOCK_ADDR:
                self.lock &= lo
            elif addr - 1 == CONFIG_ADDR:
                self.config &= lo
            else:
                return                      # signature, calibration: read-only
        elif cmd == CHIP_ERASE and high and code:
            self.flash[:] = bytes([0xFF] * FLASH_SIZE)
            self.lock = 0xFF
        elif cmd == SECTION_ERASE and high and code:
            self.flash[:] = bytes([0xFF] * FLASH_SIZE)
        elif cmd == SECTION_ERASE and high and CONFIG_ADDR <= addr < CONFIG_ADDR + 8:
            self.config = 0xFF
        else:
            return
        self._buffer = None
        self.busy_until = self.bits + self.busy_cycles


class TpiHost(Model):
    """A TPI programmer written from the data sheet: the checking partner for
    the target model and the bench's host for ``firmware/tpi_target.loom``.

    ``ops`` is a list of ``("reset", level)``, ``("idle", n)`` (n cycles,
    TPIDATA high), ``("break",)`` (12 cycles low, then 2 high), ``("send",
    byte)`` and ``("read",)`` (release TPIDATA, clock idle bits until a start
    bit or ``timeout`` cycles, take the frame, then drive TPIDATA high for 2
    idle bits: 15.3.10 asks for at least one). TPICLK is low for ``half``
    clocks and high for ``half``; TPIDATA changes in the first clock of the
    low phase and is sampled in its last (the target changes it at the
    falling edge, 15.3.6). ``answers`` gets each read's ``(byte, ok)`` or
    ``(None, "timeout")``; ``starts`` the cycle of each answer's start bit.
    """

    def __init__(self, ops, *, clk: PinSpec = ("ui", 0), data: PinSpec = "BIDIR0",
                 reset: PinSpec = ("ui", 1), half: int = 24,
                 timeout: int = 255) -> None:
        self.clk, self.data, self.reset = pad_of(clk), pad_of(data), pad_of(reset)
        self.half, self.timeout = half, timeout
        self.answers: List[Tuple[Optional[int], object]] = []
        self.starts: List[int] = []
        self.gaps: List[int] = []          # idle bits seen before each answer
        self.done = False
        self._line = 1
        self._cycle = 0
        self._gen = self._run(list(ops))
        self._cur = next(self._gen)

    def drive(self, drive: Drive, cycle: int) -> None:
        clk, rst, data = self._cur
        drive.set(self.clk, clk)
        drive.set(self.reset, rst)
        if data is not None:
            drive.set(self.data, data)

    def observe(self, lines: Lines) -> None:
        self._line = lines.get(self.data)
        self._cycle = lines.cycle
        try:
            self._cur = self._gen.send(self._line)
        except StopIteration:
            self.done = True

    def _run(self, ops):
        rst, data = 1, 1
        for _ in range(8):
            yield (0, rst, data)

        def bit(value):
            """One TPICLK cycle; returns the line sampled before the rise."""
            line = None
            for i in range(self.half):
                line = yield (0, rst, value)
            for _ in range(self.half):
                yield (1, rst, value)
            return line

        for op in ops:
            kind = op[0]
            if kind == "reset":
                rst = op[1]
                for _ in range(4 * self.half):          # tRST and more
                    yield (0, rst, data)
            elif kind == "idle":
                for _ in range(op[1]):
                    yield from bit(1)
            elif kind == "break":
                for b in [0] * 12 + [1, 1]:
                    yield from bit(b)
            elif kind == "send":
                for b in frame_bits(op[1], bad_parity=len(op) > 2 and op[2]):
                    yield from bit(b)
            elif kind == "read":
                got = None
                for n in range(self.timeout):
                    s = yield from bit(None)
                    if s == 0:
                        got = [0]
                        self.starts.append(self._cycle)
                        self.gaps.append(n)
                        break
                if got is None:
                    self.answers.append((None, "timeout"))
                else:
                    for _ in range(11):
                        got.append((yield from bit(None)))
                    byte = sum(got[1 + i] << i for i in range(8))
                    ok = got[9] == parity(byte) and got[10] == got[11] == 1
                    self.answers.append((byte, ok))
                for _ in range(2):
                    yield from bit(1)
        for _ in range(4 * self.half):
            yield (0, rst, data)


def run_models(models, cycles: int, pullups: int = 1) -> None:
    """Step pin models with no chip (the target model's own checks)."""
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
