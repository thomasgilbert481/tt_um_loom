"""Architectural state, commit records and trace records for the Loom model.

The shapes here follow ``docs/SEMANTICS.md`` sections 5 (per-thread state and
reset values) and 8 (the retire record used for co-simulation).

A :class:`Commit` is the model's implementation of the visibility rule in
SEMANTICS section 2: everything a slot does is collected while the slot is in X
and then applied at one edge, tagged with the cycle from which it is visible.
Host actions produce the same record, which is what makes "the thread wins on a
same-edge conflict" a matter of application order rather than special cases.
"""

from __future__ import annotations

import dataclasses
from typing import Dict, List, Optional, Tuple

WORD_MASK = 0xFFFF
PC_MASK = 0x3FF
THREADS = 4
SLOT_CLOCKS = 4

#: Per-thread CSRs that this milestone builds, CSR number -> attribute name.
THREAD_CSRS = {
    0x00: "tick_int",
    0x01: "tick_frac",
    0x02: "outgrp",
    0x03: "ingrp",
}

#: CSR numbers, as in ``isa/isa.yaml`` ``csrs``.
CSR_TICK_INT = 0x00
CSR_TICK_FRAC = 0x01
CSR_OUTGRP = 0x02
CSR_INGRP = 0x03
CSR_BE_CFG = 0x04
CSR_BE_PINS = 0x05
CSR_BE_RELOAD = 0x06
CSR_CRC_POLY = 0x07
CSR_CRC_INIT = 0x08
CSR_NOW = 0x09
CSR_TD = 0x0A
CSR_FLAGS = 0x0B
CSR_TID = 0x0C
CSR_SR = 0x0D
CSR_CNT = 0x0E
CSR_CRC = 0x0F
CSR_OD_MASK = 0x10
CSR_PIN_OUT = 0x11
CSR_PIN_OE = 0x12
CSR_PIN_IN = 0x13
CSR_SFLAGS = 0x14
CSR_HOST_IRQ = 0x15

#: CSRs built at M1 (SEMANTICS 6.6).  Every other CSR reads 0 and ignores
#: writes until its feature exists.
M1_CSRS = frozenset(
    list(range(0x00, 0x04)) + list(range(0x09, 0x0D)) + list(range(0x10, 0x16))
)

#: CSRs of the bit engine (SEMANTICS 6.9), built with feature ``"BE"``.
BE_CSRS = frozenset((CSR_BE_CFG, CSR_BE_PINS, CSR_BE_RELOAD, CSR_CRC_POLY,
                     CSR_CRC_INIT, CSR_SR, CSR_CNT, CSR_CRC))

#: ``BE_CFG`` fields that exist at M2 (SEMANTICS 6.9).  The other bits of the
#: 13-bit CSR read 0 and ignore writes until M3 builds them.
BE_CFG_DIR = 1 << 1          # 0 LSB first, 1 MSB first
BE_CFG_INV = 1 << 7          # invert the pin level
BE_CFG_CRC_EN = 1 << 9       # update the CRC with every shifted bit
BE_CFG_M2_MASK = BE_CFG_DIR | BE_CFG_INV | BE_CFG_CRC_EN

#: ``BE_CFG`` fields slice A adds (SEMANTICS 6.9.1, D-026).  ``MODE`` (bit 0),
#: ``RXTX`` (bit 2), ``AUTOPULL`` (bit 8) and bits 12:11 still read 0 and
#: ignore writes until slice C.
BE_CFG_ENC = 0b11 << 3       # bits 4:3: 0 NRZ, 1 NRZI, 2 Manchester (3 reserved)
BE_CFG_ENC_SHIFT = 3
BE_CFG_STUFF = 0b11 << 5     # bits 6:5: 0 none, 1 USB, 2 CAN (3 reserved)
BE_CFG_STUFF_SHIFT = 5
BE_CFG_DIFF = 1 << 10        # the complement on the next pin index
BE_CFG_ENC_MASK = BE_CFG_M2_MASK | BE_CFG_ENC | BE_CFG_STUFF | BE_CFG_DIFF

#: ``ENC`` values.  3 is reserved and is stored as 0 (6.9.1).
ENC_NRZ = 0
ENC_NRZI = 1
ENC_MANCHESTER = 2
ENC_RESERVED = 3
#: ``STUFF`` values.  3 is reserved and is stored as 0 (6.9.1).
STUFF_NONE = 0
STUFF_USB = 1
STUFF_CAN = 2
STUFF_RESERVED = 3
#: Run length at which a stuff bit becomes due, by ``STUFF`` value: six 1s for
#: USB, five equal bits of either value for CAN (6.9.1).
STUFF_RUN = {STUFF_USB: 6, STUFF_CAN: 5}


def be_cfg_stored(value: int, encoders: bool) -> int:
    """``BE_CFG`` as the CSR stores a written ``value`` (SEMANTICS 6.9, 6.9.1).

    Bits that are not built are dropped; with the slice-A encoders built the
    reserved value 3 of ``ENC`` and of ``STUFF`` is stored as 0, so a field
    never reads back a value the engine cannot act on.
    """
    if not encoders:
        return value & BE_CFG_M2_MASK
    value &= BE_CFG_ENC_MASK
    if (value & BE_CFG_ENC) == BE_CFG_ENC:
        value &= ~BE_CFG_ENC
    if (value & BE_CFG_STUFF) == BE_CFG_STUFF:
        value &= ~BE_CFG_STUFF
    return value

#: Register widths of the bit-engine state.
CNT_MASK = 0x1F              # CNT is 5 bits
BE_PINS_MASK = 0x3FF         # {in[9:5], out[4:0]}
BE_RELOAD_MASK = 0x1F        # CNT reload in auto mode (M3); stored at M2


@dataclasses.dataclass
class ThreadState:
    """Everything SEMANTICS section 5 lists as per-thread architectural state.

    Attributes are the committed values, i.e. what the thread's next slot sees
    in its X cycle.  ``regs`` is ``r0..r7``; ``flags`` is exposed as the three
    separate bits ``z``, ``c`` and ``t`` and as the packed ``{T, C, Z}`` word
    through :attr:`flags`.
    """

    tid: int
    reset_pc: int = 0

    regs: List[int] = dataclasses.field(default_factory=lambda: [0] * 8)
    pc: int = 0
    z: int = 0
    c: int = 0
    t: int = 0
    rs0: int = 0
    rs1: int = 0
    depth: int = 0
    wait_active: int = 0
    prev_pins: int = 0

    now: int = 0
    td: int = 0
    dt: int = 0
    acc: int = 0
    tick_seen: int = 0

    tick_int: int = 1
    tick_frac: int = 0
    outgrp: int = 0
    ingrp: int = 0

    steps: int = 0

    #: FIFO contents, head first; ``len()`` is ``INQ_CNT``/``OUTQ_CNT``
    #: (SEMANTICS 6.7, feature ``"FIFO"``).
    inq: List[int] = dataclasses.field(default_factory=list)
    outq: List[int] = dataclasses.field(default_factory=list)

    # --- bit engine, manual mode (SEMANTICS 6.9, feature "BE")
    sr: int = 0
    cnt: int = 0
    crc: int = 0
    be_cfg: int = 0
    be_pins: int = 0
    be_reload: int = 0
    crc_poly: int = 0
    crc_init: int = 0

    # --- bit-engine encoder state (SEMANTICS 6.9.1, feature "BEENC").  The
    # names of the document are ``LVL``, ``RUN``, ``RVAL``, ``PEND``, ``HALF``
    # and ``FIRST``; the prefix keeps ``RUN`` apart from the global run state.
    enc_lvl: int = 0             # the NRZI line level
    enc_run: int = 0             # length of the current run of equal bits (3 bits)
    enc_rval: int = 0            # the value of that run
    enc_pend: int = 0            # a stuff bit is due
    enc_half: int = 0            # the Manchester half-bit phase
    enc_first: int = 0           # the bit kept between the two halves

    # --- deadline-latched pin write (SEMANTICS 6.10, feature "SETPD")
    lat_valid: int = 0
    lat_pin: int = 0
    lat_val: int = 0

    # --- data memory (SEMANTICS 6.11, feature "DMEM").  ``MEM_PEND``,
    # ``MEM_LD`` and ``MEM_RD`` are the architectural state of section 5, read
    # and written at debug 0x28.  ``mem_addr`` and ``mem_data`` are the model's
    # side of D-027's holding register (the address the access presents and the
    # word an ``ST`` writes); neither is host-visible and neither is named in
    # section 5, so they are kept here rather than exposed.
    mem_pend: int = 0
    mem_ld: int = 0
    mem_rd: int = 0
    mem_addr: int = 0
    mem_data: int = 0

    @property
    def lat(self) -> int:
        """Debug 0x25: ``{LAT_VALID, LAT_VAL, LAT_PIN[4:0]}`` in bits 6:0."""
        return ((self.lat_valid & 1) << 6) | ((self.lat_val & 1) << 5) | (self.lat_pin & 0x1F)

    @property
    def mem(self) -> int:
        """Debug 0x28: ``{MEM_PEND, MEM_LD, MEM_RD[2:0]}`` in bits 4:0."""
        return (((self.mem_pend & 1) << 4) | ((self.mem_ld & 1) << 3)
                | (self.mem_rd & 7))

    @property
    def enc(self) -> int:
        """Debug 0x27: ``{FIRST, HALF, PEND, RVAL, RUN[2:0], LVL}`` in bits 7:0."""
        return (((self.enc_first & 1) << 7) | ((self.enc_half & 1) << 6)
                | ((self.enc_pend & 1) << 5) | ((self.enc_rval & 1) << 4)
                | ((self.enc_run & 7) << 1) | (self.enc_lvl & 1))

    def clear_encoder(self) -> None:
        """Clear the 6.9.1 encoder state (a ``BE_CFG`` write, ``CTRL.RESET``)."""
        self.enc_lvl = self.enc_run = self.enc_rval = 0
        self.enc_pend = self.enc_half = self.enc_first = 0

    @property
    def flags(self) -> int:
        """Packed ``{T, C, Z}`` in bits 2:0, the ``FLAGS`` CSR view."""
        return (self.t << 2) | (self.c << 1) | self.z

    @flags.setter
    def flags(self, value: int) -> None:
        self.z = value & 1
        self.c = (value >> 1) & 1
        self.t = (value >> 2) & 1

    @property
    def csrs(self) -> Dict[str, int]:
        """The per-thread CSR values this build implements, by name."""
        return {
            "TICK_INT": self.tick_int,
            "TICK_FRAC": self.tick_frac,
            "OUTGRP": self.outgrp,
            "INGRP": self.ingrp,
            "NOW": self.now,
            "TD": self.td,
            "FLAGS": self.flags,
            "TID": self.tid,
        }

    @property
    def tick_period(self) -> int:
        """``max(TICK_INT, 1) * 256 + TICK_FRAC`` in 1/256 clock units."""
        return max(self.tick_int, 1) * 256 + (self.tick_frac & 0xFF)

    def copy(self) -> "ThreadState":
        other = dataclasses.replace(self)
        other.regs = list(self.regs)
        other.inq = list(self.inq)
        other.outq = list(self.outq)
        return other


@dataclasses.dataclass
class RetireRecord:
    """SEMANTICS section 8, plus the X cycle the model knows and RTL does not.

    Returned by :meth:`~tools.loomsim.Machine.step_cycle` in the cycle where a
    valid slot is in W, which is the cycle the RTL's ``tr_valid`` is high.
    """

    x_cycle: int
    thread: int
    pc: int
    ir: int
    done: bool
    we: bool
    rd: int
    val: int
    flags: int
    next_pc: int

    #: Mnemonic of the decoded instruction, or ``None`` for a reserved word.
    mnemonic: Optional[str] = None

    @property
    def z(self) -> int:
        return self.flags & 1

    @property
    def c(self) -> int:
        return (self.flags >> 1) & 1

    @property
    def t(self) -> int:
        return (self.flags >> 2) & 1

    def as_tuple(self) -> Tuple:
        """The fields the RTL exposes, in the order of the SEMANTICS table."""
        return (self.thread, self.pc, self.ir, int(self.done), int(self.we),
                self.rd, self.val, self.flags, self.next_pc)

    def __str__(self) -> str:
        write = "r%d=%04X" % (self.rd, self.val) if self.we else "-"
        name = self.mnemonic or "reserved"
        return ("x=%-6d t%d pc=%03X ir=%04X %-6s %-4s %-9s flags=%d%d%d next=%03X"
                % (self.x_cycle, self.thread, self.pc, self.ir, name,
                   "done" if self.done else "stall", write,
                   self.t, self.c, self.z, self.next_pc))


@dataclasses.dataclass
class PadState:
    """The chip's pad outputs as they stand during one cycle."""

    uo_out: int = 0
    uio_out: int = 0
    uio_oe: int = 0


@dataclasses.dataclass
class CycleTrace:
    """One entry of the optional per-cycle trace callback.

    All values describe the state *during* ``cycle``, before the edge that ends
    it, so a pad write with X cycle ``x`` first shows up in the entry for cycle
    ``x + 2``.  ``uo_out`` is ``PIN_OUT[13:8]`` (pads ``uo_out[5:0]``), with
    bits 1:0 the Ethernet serializer's TD+/TD- while it is busy (6.12.7);
    ``host_irq`` is the registered ``HOST_IRQ`` output, pad ``uo_out[6]``
    (SEMANTICS 6.8).
    """

    cycle: int
    ph: int
    uo_out: int
    uio_out: int
    uio_oe: int
    ui_in: int
    uio_in: int
    retire: Optional[RetireRecord] = None
    host_irq: int = 0
    #: ``ui_in`` at the falling edge inside this cycle (SEMANTICS 10, the
    #: receiver's falling-edge samples, 6.13.2).
    ui_fall: int = 0


@dataclasses.dataclass
class Commit:
    """Everything one slot (or one host action) changes, applied at one edge.

    ``visible_from`` is the cycle number from which the effect is visible, which
    for a slot with X cycle ``x`` is ``x + 2`` (SEMANTICS section 2) and for a
    host action is the cycle after the one in which the host acted.  ``SFLAGS``
    is the documented exception: :attr:`sflags_set` and :attr:`sflags_clr` are
    forwarded to the X stage one cycle earlier, from W.
    """

    visible_from: int
    thread: Optional[int] = None
    is_slot: bool = False

    # --- per-thread ------------------------------------------------------
    reg_we: bool = False
    reg_rd: int = 0
    reg_val: int = 0
    pc: Optional[int] = None
    flags: Optional[int] = None
    wait_active: Optional[int] = None
    td: Optional[int] = None
    dt: Optional[int] = None
    rs0: Optional[int] = None
    rs1: Optional[int] = None
    depth: Optional[int] = None
    prev_pins: Optional[int] = None
    steps_inc: bool = False
    tick_int: Optional[int] = None
    tick_frac: Optional[int] = None
    outgrp: Optional[int] = None
    ingrp: Optional[int] = None
    acc_clear: bool = False
    #: ``TD`` is written at this edge in the sense of SEMANTICS 6.10 rule 2:
    #: a ``WAITD`` first issue, ``SETD`` or ``CSRW TD`` by the thread's own
    #: slot.  A ``WAITD`` re-issue commits ``TD <= TD`` and does not count,
    #: and a host debug write of ``TD`` is not a rule-2 write (D-028).
    td_written: bool = False
    #: Thread FIFOs: value pushed into OUTQ, and whether INQ is popped.
    outq_push: Optional[int] = None
    inq_pop: bool = False
    #: Bit engine (SEMANTICS 6.9).
    sr: Optional[int] = None
    cnt: Optional[int] = None
    crc: Optional[int] = None
    be_cfg: Optional[int] = None
    be_pins: Optional[int] = None
    be_reload: Optional[int] = None
    crc_poly: Optional[int] = None
    crc_init: Optional[int] = None
    #: Bit-engine encoder state (SEMANTICS 6.9.1).  Only the fields the
    #: instruction's rules touch are set; a commit that writes ``be_cfg``
    #: clears all six before these apply, because every write to ``BE_CFG``
    #: clears the encoder state (no instruction and no host write does both).
    enc_lvl: Optional[int] = None
    enc_run: Optional[int] = None
    enc_rval: Optional[int] = None
    enc_pend: Optional[int] = None
    enc_half: Optional[int] = None
    enc_first: Optional[int] = None
    #: Deadline latch load ``(valid, pin, val)``: a ``SETP ... D`` commit or a
    #: host write of debug 0x25 (SEMANTICS 6.10).
    lat_set: Optional[Tuple[int, int, int]] = None
    #: Data memory (SEMANTICS 6.11).  The first slot of ``LD``/``ST`` sets
    #: ``mem_pend``, ``mem_ld``, ``mem_rd`` and the model's holding-register
    #: fields ``mem_addr``/``mem_data``; the completion slot clears
    #: ``mem_pend``; ``CTRL.RESET`` and a debug ``PC`` write clear it too, and
    #: a host write of debug 0x28 sets all three architectural bits.
    mem_pend: Optional[int] = None
    mem_ld: Optional[int] = None
    mem_rd: Optional[int] = None
    mem_addr: Optional[int] = None
    mem_data: Optional[int] = None
    #: Ethernet serializer (SEMANTICS 6.12, feature ``"ETX"``): the
    #: ``(csr, value)`` of a ``CSRW`` to one of ``ETX_*``, committing at the
    #: slot's W edge.  Global state, but carried by the slot's commit.
    etx_write: Optional[Tuple[int, int]] = None
    #: Ethernet receiver (SEMANTICS 6.13, feature ``"ERX"``): the ``(csr,
    #: value)`` of a ``CSRW`` to ``ERX_CTRL`` or ``ERX_STAT``, and the pop of
    #: a ``CSRR ERX_DATA`` that saw ``RQN > 0`` in X (6.13.4), both at the
    #: slot's W edge.
    erx_write: Optional[Tuple[int, int]] = None
    erx_pop: bool = False
    #: Host debug writes of ``STEPS`` and ``TICK_SEEN`` (HOST_PROTOCOL space 4).
    steps: Optional[int] = None
    tick_seen: Optional[int] = None
    #: For a slot: TICK_SEEN as the slot read it in its X cycle. The commit
    #: clears only that (SEMANTICS 4, rtl-m2 question 4).
    seen_tick: int = 0

    # --- shared ----------------------------------------------------------
    pin_out_mask: int = 0
    pin_out_val: int = 0
    pin_oe_mask: int = 0
    pin_oe_val: int = 0
    #: Pin indices (bit ``i`` for index ``i``) this commit wrote through the
    #: pin-write rule of SEMANTICS 6.3; an ordinary pin write to an index beats
    #: a staged write to the same index at the same edge (SEMANTICS 6.10).
    pin_index_mask: int = 0
    od_mask: Optional[int] = None
    sflags_set: int = 0
    sflags_clr: int = 0
    run_set: Optional[int] = None
    run_clr: int = 0
    halted_set: int = 0
    halted_clr: int = 0
    step_req_set: int = 0
    step_req_clr: int = 0
    badop_set: int = 0
    badop_clr: int = 0
    swirq_set: int = 0
    swirq_clr: int = 0
    irq_en: Optional[int] = None
    irq_en2: Optional[int] = None
    reset_pc: Optional[Tuple[int, int]] = None
    imem_write: Optional[Tuple[int, int]] = None
    #: ``(address, word)`` of an ``ST`` (SEMANTICS 6.11).  Unlike
    #: :attr:`imem_write` it is a thread's access, not a host one, so it is
    #: never refused: it lands at the edge that ends the access slot's F
    #: cycle and is visible to fetches from the cycle after it.
    mem_store: Optional[Tuple[int, int]] = None
    #: Host FIFO side: value pushed into INQ, and whether OUTQ is popped.
    inq_push: Optional[int] = None
    outq_pop: bool = False
    #: Host thread reset (SEMANTICS 7, ``CTRL.RESET``).
    thread_reset: bool = False

    def touches_pin_out(self) -> bool:
        return self.pin_out_mask != 0

    def write_pin(self, index: int, value: int, od_mask: int) -> None:
        """Apply the pin-write rule of SEMANTICS 6.3 into this commit.

        ``index`` is a 5-bit pin index; writes to indices that are not writable
        are ignored.  ``od_mask`` is ``OD_MASK`` as visible in the X cycle.
        """
        value &= 1
        if 16 <= index <= 21:
            bit = index - 8
            self.pin_index_mask |= 1 << index
            self.pin_out_mask |= 1 << bit
            self.pin_out_val = (self.pin_out_val & ~(1 << bit)) | (value << bit)
        elif 0 <= index <= 7:
            self.pin_index_mask |= 1 << index
            if (od_mask >> index) & 1:
                self.pin_out_mask |= 1 << index
                self.pin_out_val &= ~(1 << index)
                self.pin_oe_mask |= 1 << index
                oe = (~value) & 1
                self.pin_oe_val = (self.pin_oe_val & ~(1 << index)) | (oe << index)
            else:
                self.pin_out_mask |= 1 << index
                self.pin_out_val = (self.pin_out_val & ~(1 << index)) | (value << index)
