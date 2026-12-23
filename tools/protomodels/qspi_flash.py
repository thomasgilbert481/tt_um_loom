"""Quad-SPI NOR flash reference model (Winbond W25Q128JV class), pin level.

Written from the Winbond W25Q128JV-DTR data sheet, Revision C (2018-03-27),
never from the Loom firmware. What it models, with the section that says so:

* SPI mode 0 or 3 (6.1.1): the flash latches IO0 on the rising edge of CLK
  and shifts its output on the falling edge. Instructions, addresses and
  input data are MSB first (8.2.30, Figures 5 to 20).
* ``0x9F`` Read JEDEC ID (8.2.30): the manufacturer byte EFh and the two
  device ID bytes, memory type then capacity, out on IO1 (DO). The ID table
  of 8.1.1 gives 7018h for the W25Q128JV in this revision; other revisions
  list 4018h for the IQ/JQ parts, so the ID is a constructor argument.
* ``0x05``/``0x35`` Read Status Register-1/-2 (8.2.4), on IO1, repeated
  while CS_n stays low.
* ``0x06`` Write Enable (8.2.1), ``0x50`` Write Enable for Volatile Status
  Register (8.2.2) and ``0x31`` Write Status Register-2 (8.2.5): the write
  takes effect when CS_n rises after exactly 16 bits, and only after 06h or
  50h. Writable bits of Status Register-2 (Figure 4b): SRL (bit 0), QE (bit
  1), LB1..LB3 (bits 3..5, one-time: 0 to 1 only) and CMP (bit 6). The
  model does not tell volatile from non-volatile copies (no power cycle is
  modelled) and does not model BUSY or tW: both writes take effect at once.
* ``0x6B`` Fast Read Quad Output (8.2.10, Figure 20): 24-bit address on
  IO0, eight dummy clocks, then one nibble a clock on IO3..IO0 (IO0 carries
  bits 4 then 0, IO3 bits 7 then 3), the address incrementing through the
  24-bit space. The flash drives the IO lines only from the falling edge
  after the eighth dummy clock; Figure 20 asks the host to have released
  them before that edge. With QE = 0 the flash does not accept 6Bh (8.2.10,
  7.1.10): it drives nothing and the instruction is recorded in
  :attr:`ignored`.
* ``0x03`` Read Data (8.2.6): single-bit data on IO1 after the address.
* QE = 0 makes IO3 the /HOLD input (6.1.6): a rising CLK edge with IO3 low
  while selected is recorded in :attr:`errors`, since this model does not
  implement a hold.

Checks the bench needs: every cycle in which this model drives a ``uio``
line that the chip also drives (``uio_oe``) is recorded in
:attr:`collisions`, whatever the two levels, so a test can show that host
and flash never drive one line at once (the bench's own
:attr:`~tools.protomodels.bench.Bench.contentions` sees only opposite
levels). :attr:`edges` keeps the cycle of every CS_n and CLK edge for the
timing checks of 9.6 (tSLCH, tCHSH, tSHSL), which the tests make.

The output appears from the cycle after the edge that shifts it (one clock,
22 ns at 45.45 MHz, against tCLQV = 6 ns max in 9.6) and the lines are
released from the cycle after CS_n rises (tSHQZ = 7 ns max).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from .bench import Drive, Lines, Model, PinSpec, UIO, pad_of

SR2_WRITABLE = 0x7B          # CMP, LB3..LB1, QE, SRL (Figure 4b)
SR2_OTP = 0x38               # LB3..LB1 (7.1.9)
QE = 0x02


class QspiFlash(Model):
    """A W25Q-class quad-SPI NOR flash on six pins.

    Args:
        cs, sck, io0..io3: the pins (``"BIDIR0"`` .. or pads).
        memory: initial contents from address 0; the rest of the 16 MiB
            reads as erased (0xFF).
        jedec_id: the three 9Fh bytes.
        sr2: Status Register-2 at power-up (QE is bit 1).
    """

    def __init__(self, cs: PinSpec, sck: PinSpec, io0: PinSpec, io1: PinSpec,
                 io2: PinSpec, io3: PinSpec, *, memory: bytes = b"",
                 jedec_id: Sequence[int] = (0xEF, 0x70, 0x18), sr2: int = 0x00,
                 sr1: int = 0x00) -> None:
        self.cs, self.sck = pad_of(cs), pad_of(sck)
        self.io = [pad_of(p) for p in (io0, io1, io2, io3)]
        self.memory = bytearray(memory)
        self.jedec_id = [b & 0xFF for b in jedec_id]
        self.sr1, self.sr2 = sr1 & 0xFF, sr2 & 0xFF
        self.wel = False             # Write Enable Latch (06h)
        self.vwe = False             # volatile write enabled (50h)
        self.selected = False
        self.prev_sck = 0
        self.rises = 0               # rising edges since CS_n fell
        self.shift = 0               # bits in on IO0, MSB first
        self.cmd: Optional[int] = None
        self.addr = 0
        self.out: Dict[Tuple[str, int], int] = {}     # pad -> level driven
        self._driven = 0             # uio bits driven in the current cycle
        self.transactions: List[Tuple[int, int, int]] = []  # (cmd, bits, cycle)
        self.ignored: List[Tuple[int, int]] = []      # (cmd, cycle)
        self.errors: List[str] = []
        self.collisions: List[Tuple[int, int]] = []   # (cycle, uio bits)
        self.edges: List[Tuple[int, str]] = []        # (cycle, "cs_fall" ...)
        self.data_out: List[int] = []                  # quad bytes sent

    # ------------------------------------------------------------- helpers
    @property
    def qe(self) -> bool:
        return bool(self.sr2 & QE)

    def read_byte(self, addr: int) -> int:
        addr &= 0xFFFFFF
        return self.memory[addr] if addr < len(self.memory) else 0xFF

    def _out_byte(self, index: int) -> Optional[int]:
        """The ``index``-th single-bit output byte of the current command."""
        if self.cmd == 0x9F:
            return self.jedec_id[index] if index < 3 else 0xFF
        if self.cmd == 0x05:
            return self.sr1
        if self.cmd == 0x35:
            return self.sr2
        return None

    def _end(self, cycle: int) -> None:
        """CS_n rose: finish the instruction (8.2.1, 8.2.2, 8.2.5)."""
        bits = self.rises
        if self.cmd is not None:
            self.transactions.append((self.cmd, bits, cycle))
        if self.cmd == 0x06 and bits == 8:
            self.wel = True
        elif self.cmd == 0x50 and bits == 8:
            self.vwe = True
        elif self.cmd == 0x31 and bits == 16:
            if self.wel or self.vwe:
                new = self.shift & 0xFF
                keep = self.sr2 & ~SR2_WRITABLE
                otp = self.sr2 & SR2_OTP            # one-time bits stay set
                self.sr2 = keep | (new & SR2_WRITABLE) | otp
            self.wel = self.vwe = False
        elif self.cmd is not None and self.cmd != 0x50:
            self.vwe = False         # 50h is good for the next instruction only
        self.selected = False
        self.cmd = None
        self.out = {}

    # ---------------------------------------------------------------- pins
    def drive(self, drive: Drive, cycle: int) -> None:
        mask = 0
        for pad, level in self.out.items():
            drive.set(pad, level)
            if pad[0] == UIO:
                mask |= 1 << pad[1]
        self._driven = mask

    def observe(self, lines: Lines) -> None:
        cycle = lines.cycle
        if self._driven & lines.uio_oe:
            self.collisions.append((cycle, self._driven & lines.uio_oe))
        cs = lines.get(self.cs)
        sck = lines.get(self.sck)
        if self.selected and cs:
            self.edges.append((cycle, "cs_rise"))
            self._end(cycle)
        elif not self.selected and not cs:
            self.edges.append((cycle, "cs_fall"))
            self.selected = True
            self.rises = self.shift = self.addr = 0
            self.cmd = None
            self.out = {}
        if self.selected and sck != self.prev_sck:
            if sck:
                self.edges.append((cycle, "rise"))
                self._rise(lines, cycle)
            else:
                self.edges.append((cycle, "fall"))
                self._fall(cycle)
        self.prev_sck = sck

    def _rise(self, lines: Lines, cycle: int) -> None:
        if not self.qe and not lines.get(self.io[3]):
            self.errors.append("cycle %d: CLK rose with /HOLD (IO3) low and QE = 0" % cycle)
        self.rises += 1
        n = self.rises
        bit = lines.get(self.io[0])
        if n <= 8 or (self.cmd == 0x31 and n <= 16):
            self.shift = ((self.shift << 1) | bit) & 0xFFFF
            if n == 8:
                self.cmd = self.shift & 0xFF
                if self.cmd == 0x6B and not self.qe:
                    self.ignored.append((self.cmd, cycle))
        elif self.cmd in (0x03, 0x6B) and n <= 32:
            self.addr = ((self.addr << 1) | bit) & 0xFFFFFF

    def _fall(self, cycle: int) -> None:
        n = self.rises
        if n < 8 or self.cmd is None:
            return
        if self.cmd in (0x9F, 0x05, 0x35):
            j = n - 8
            byte = self._out_byte(j // 8)
            self.out = {self.io[1]: (byte >> (7 - j % 8)) & 1}
        elif self.cmd == 0x03 and n >= 32:
            j = n - 32
            byte = self.read_byte(self.addr + j // 8)
            self.out = {self.io[1]: (byte >> (7 - j % 8)) & 1}
        elif self.cmd == 0x6B and self.qe and n >= 40:
            k = n - 40                       # nibble index, high nibble first
            byte = self.read_byte(self.addr + k // 2)
            if k % 2 == 0:
                self.data_out.append(byte)
            nib = byte >> 4 if k % 2 == 0 else byte & 0x0F
            self.out = {pad: (nib >> i) & 1 for i, pad in enumerate(self.io)}
