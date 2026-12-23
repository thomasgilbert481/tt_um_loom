"""ISO/IEC 15693 (NFC-V, the 13.56 MHz vicinity card) at baseband: the reader's
(VCD's) "1 out of 4" pulse-position coding, the card's (VICC's) Manchester
load modulation on one 423.75 kHz subcarrier at the high data rate, frames,
the CRC, INVENTORY and READ SINGLE BLOCK, and models of both ends.

Written from the sources below, never from ``firmware/nfcv_card.loom`` or
``firmware/nfcv_reader.loom`` (METH-1). ISO/IEC 15693-2 and -3 are sold and
were not read: every figure names the free document it was read in.

Sources
-------
[LRI2K]  STMicroelectronics LRI2K data sheet, DocID12112 Rev 9 (an ISO/IEC
         15693 tag; it restates the standard's air interface).
         3.2 and Figure 6: 1 out of 4, the pause in 1 of 4 periods of 256/fc
         (18.88 us), the least significant pair first, 75.52 us a symbol,
         26.48 kbit/s (fc/512); pulses at 9.44, 28.32, 47.20 and 66.08 us for
         00, 01, 10, 11. Figure 9: the SOF, pauses of 9.44 us at 0 and at
         47.20 us of 75.52 us. Figure 10: the EOF, a pause from 18.88 to 28.32
         us of 37.76 us. 5.1.1: logic 0 = 8 pulses of fc/32 then 18.88 us
         unmodulated; logic 1 = 18.88 us unmodulated then 8 pulses. 6.1.1: the
         SOF = 56.64 us unmodulated, 24 pulses, a logic 1. 6.3.1 (Figure 29):
         the EOF = a logic 0, 24 pulses, 56.64 us unmodulated. 9.1 and Table
         6: CRC per ISO/IEC 13239, preset FFFFh, least significant byte first,
         every byte least significant bit first. 10: whole bytes only. 13.1,
         Tables 11 to 13: request flags (01h two subcarriers, 02h high data
         rate, 04h inventory, 08h protocol extension; with 04h: 10h AFI, 20h
         one slot, 40h option; without: 10h select, 20h address, 40h
         option). 14.1 Table 15: response flag 01h = error. 15.1 and Table
         17: the mask length, the mask value in whole bytes, LSB first.
         19.1 and Table 19: t1, from the rising edge of the VCD's EOF to the
         VICC's response, 318.6 / 320.9 / 323.3 us min / nom / max, "the
         tolerance of specific timings is +/- 32/fC". 20, Table 20: INVENTORY
         01h, READ SINGLE BLOCK 20h. 20.1 Tables 21/22: INVENTORY request
         (flags, 01h, [AFI], mask length, mask, CRC) and response (flags,
         DSFID, 64-bit UID, CRC). 20.3 Tables 24 to 27: READ SINGLE BLOCK
         (flags, 20h, [UID], block number, CRC); the response flags, [block
         locking status if the option flag is set], 4 data bytes, CRC; error:
         flags 01h and code 10h "block not available". Annex B, Table 93:
         polynomial 8408h (x^16 + x^12 + x^5 + 1, backward), preset FFFFh,
         the ones' complement sent, residue F0B8h; the example 01 02 03 04
         is sent with 91h 39h. Figure 35 (AFI decision tree).
[PM3]    Proxmark3 (RfidResearchGroup), armsrc/iso15693.c,
         CodeIso15693AsReader: SOF 84h (10000100), the pairs (b >> 0, 2, 4,
         6) & 3 through encode15_lut {40h, 10h, 04h, 01h}, EOF 20h (0010):
         one bit per 9.44 us, 1 = a pause; CodeIso15693AsTag: SOF 1Dh, EOF
         B8h, a logic 1 = 01, a logic 0 = 10 (unmodulated, modulated halves),
         the low nibble first. include/protocols.h: ISO15693_INVENTORY 01h,
         ISO15693_READBLOCK 20h, and "260100+2bytes ISO15693-CRC - answer:
         12bytes". common/iso15693tools.h: ISO15_REQ_DATARATE_HIGH 02h,
         ISO15_REQ_INVENTORY 04h, ISO15_REQINV_SLOT1 20h, ISO15_REQ_ADDRESS
         20h, ISO15_REQ_OPTION 40h, ISO15_RES_ERROR 01h.
[REVENG] Greg Cook, the RevEng CRC catalogue, 16-bit page: CRC-16/IBM-SDLC
         width=16 poly=0x1021 init=0xffff refin=true refout=true
         xorout=0xffff check=0x906e residue=0xf0b8, aliases CRC-16/ISO-HDLC,
         CRC-16/ISO-IEC-14443-3-B, CRC-16/X-25, CRC-B ("HDLC is defined in
         ISO/IEC 13239"). The catalogue names no 15693 entry; [LRI2K]'s
         parameters are this one's (0x8408 is 0x1021 reflected).

From memory, unchecked (no source above states it):
- the pause length's tolerance (the models use the figures' 9.44 us);
- that a card stays silent on a request it does not support (low data rate,
  two subcarriers, 16 slots, the select flag, an unknown command); the
  standard may ask for an error response to some of them;
- the AFI rule for a card whose AFI is 0: it answers a request with no AFI
  or AFI 0 (Figure 35 read that way).

Baseband: no carrier. The reader's line is the field, high = carrier, low =
a pause (100 % ASK). The card's line is its load switch, high = loaded, the
423.75 kHz subcarrier as a square wave (high first) in modulated halves.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

FC = 13.56e6
SLOT_FC = 256                 # [LRI2K] 3.2: a pulse-position period
PAUSE_FC = 128                # [LRI2K] Figure 6: 9.44 us
HALF_FC = 256                 # [LRI2K] 5.1.1: 18.88 us, 8 pulses of fc/32
SUB_FC = 32                   # [LRI2K] 5.1.1: the subcarrier, fc/32
T1_FC = (4320, 4352, 4384)    # [LRI2K] Table 19: 318.6 / 320.9 / 323.3 us
TOL_FC = 32                   # [LRI2K] Table 19 note 1
INVENTORY, READ_SINGLE = 0x01, 0x20                     # [LRI2K] Table 20
F_TWO_SUB, F_HIGH, F_INV, F_EXT = 0x01, 0x02, 0x04, 0x08  # [LRI2K] Table 11
F_AFI, F_SLOT1, F_OPTION = 0x10, 0x20, 0x40             # Table 13
F_SELECT, F_ADDRESS = 0x10, 0x20                        # Table 12
RES_ERROR = 0x01                                        # Table 15
ERR_NO_BLOCK = 0x10                                     # Table 16


def crc16(data: Sequence[int]) -> int:
    """[LRI2K] Annex B: preset FFFFh, 8408h backward, the ones' complement."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8408 if crc & 1 else crc >> 1
    return crc ^ 0xFFFF


def with_crc(data: Sequence[int]) -> List[int]:
    """``data`` and its CRC, least significant byte first ([LRI2K] 9.1)."""
    c = crc16(data)
    return list(data) + [c & 0xFF, c >> 8]


def crc_ok(frame: Sequence[int]) -> bool:
    """A frame with its CRC leaves the residue F0B8h before the complement
    ([LRI2K] Annex B), so ``crc16`` gives F0B8h ^ FFFFh = 0F47h."""
    return len(frame) >= 2 and crc16(frame) == 0xF0B8 ^ 0xFFFF


def inventory(mask_len: int = 0, mask: int = 0, afi: Optional[int] = None,
              flags: int = F_HIGH | F_INV | F_SLOT1) -> List[int]:
    """An INVENTORY request ([LRI2K] Table 21): 26h 01h 00h and the CRC with
    no mask ([PM3] protocols.h)."""
    req = [flags | (F_AFI if afi is not None else 0), INVENTORY]
    if afi is not None:
        req.append(afi)
    req.append(mask_len)
    req += [(mask >> (8 * i)) & 0xFF for i in range((mask_len + 7) // 8)]
    return with_crc(req)


def read_single(block: int, uid: Optional[Sequence[int]] = None,
                option: bool = False, flags: int = F_HIGH) -> List[int]:
    """A READ SINGLE BLOCK request ([LRI2K] Table 24)."""
    f = flags | (F_ADDRESS if uid is not None else 0) | (F_OPTION if option else 0)
    req = [f, READ_SINGLE] + (list(uid) if uid is not None else []) + [block]
    return with_crc(req)


# ------------------------------------------------------- reader to card
def vcd_ticks(data: Sequence[int]) -> List[int]:
    """The pauses of one request in ticks of 128/fc, each one tick long:
    the SOF's at 0 and 5 ([LRI2K] Figure 9; [PM3] 84h), symbol k's at 8 + 8k
    + 2v + 1 for the pair v, least significant pair first ([LRI2K] 3.2;
    [PM3] encode15_lut), the EOF's at 8 + 8N + 2 ([LRI2K] Figure 10; [PM3]
    20h)."""
    ticks, k = [0, 5], 0
    for byte in data:
        for shift in (0, 2, 4, 6):
            ticks.append(8 + 8 * k + 2 * ((byte >> shift) & 3) + 1)
            k += 1
    ticks.append(8 + 8 * k + 2)
    return ticks


def vcd_pauses(data: Sequence[int], t0: float, clock: float, fc: float = FC
               ) -> List[Tuple[int, int]]:
    """(fall, rise) in clocks of every pause, the SOF's first at ``t0``."""
    tick = clock * PAUSE_FC / fc
    return [(int(round(t0 + p * tick)), int(round(t0 + (p + 1) * tick)))
            for p in vcd_ticks(data)]


def decode_vcd(pauses: Sequence[Tuple[int, int]], clock: float, fc: float = FC,
               tol: float = 3.0) -> Tuple[List[int], List[str]]:
    """Bytes and violations of one request's pauses: every fall and rise on
    the 128/fc grid of the first fall within ``tol`` clocks, the SOF, one
    pause a symbol, whole bytes, the EOF last."""
    errs: List[str] = []
    if len(pauses) < 3:
        return [], ["%d pauses" % len(pauses)]
    tick = clock * PAUSE_FC / fc
    t0 = pauses[0][0]
    pos = []
    for n, (f, r) in enumerate(pauses):
        p = round((f - t0) / tick)
        if abs(f - t0 - p * tick) > tol or abs(r - t0 - (p + 1) * tick) > tol:
            errs.append("pause %d (%d..%d) off the 128/fc grid" % (n, f - t0, r - t0))
        pos.append(p)
    if pos[:2] != [0, 5]:
        errs.append("SOF pauses at ticks %s" % pos[:2])
    data, k, byte = [], 0, 0
    for n, p in enumerate(pos[2:]):
        off = p - 8 - 8 * k
        if off == 2 and n == len(pos) - 3 and k % 4 == 0:
            return data, errs                           # the EOF
        if off not in (1, 3, 5, 7):
            errs.append("pause at tick %d of symbol %d" % (off, k))
            return data, errs
        byte |= (off // 2) << (2 * (k % 4))
        k += 1
        if k % 4 == 0:
            data.append(byte)
            byte = 0
    errs.append("no EOF")
    return data, errs


# ------------------------------------------------------- card to reader
def vicc_halves(data: Sequence[int]) -> List[int]:
    """The response's half bits, 1 = modulated: the SOF (3 unmodulated, 3
    modulated, a logic 1), each bit LSB first (0 = modulated then not, 1 =
    the reverse), the EOF (a logic 0, 3 modulated, 3 unmodulated)
    ([LRI2K] 5.1.1, 6.1.1, 6.3.1; [PM3] SOF 1Dh, EOF B8h)."""
    halves = [0, 0, 0, 1, 1, 1, 0, 1]
    for byte in data:
        for i in range(8):
            halves += [0, 1] if (byte >> i) & 1 else [1, 0]
    return halves + [1, 0, 1, 1, 1, 0, 0, 0]


def vicc_changes(data: Sequence[int], t0: float, clock: float, fc: float = FC
                 ) -> List[Tuple[int, int]]:
    """(cycle, level) changes of the load line for a response whose SOF
    starts at ``t0``: in a modulated half, 8 periods of fc/32, high first."""
    hs = clock * SUB_FC / 2 / fc
    out: List[Tuple[int, int]] = []
    for j, m in enumerate(vicc_halves(data)):
        if m:
            for n in range(16):
                out.append((int(round(t0 + (16 * j + n) * hs)), 1 - n % 2))
    return out


def vicc_first_edge(t_sof: float, clock: float, fc: float = FC) -> float:
    """The first subcarrier edge: 3 unmodulated halves after the SOF's start."""
    return t_sof + 3 * HALF_FC * clock / fc


def decode_vicc(edges: Sequence[Tuple[int, int]], clock: float, fc: float = FC,
                tol: float = 2.0) -> Tuple[List[int], List[str], Optional[int]]:
    """Bytes, violations and the first edge's cycle of one response: every
    edge on the fc/32 half-period grid of the first rise and at the right
    level (high on even half periods), each half 8 whole pulses or none,
    then the SOF, Manchester bits and the EOF. Edge n may be ``tol`` clocks
    off its place plus n/400: a period set in 1/256 clocks (TICK_FRAC) is up
    to 1/512 clock off each half period, about 6 clocks (0.13 us, under a
    fifth of a half period) over a 12-byte answer at 45.45 MHz."""
    rises = [c for c, v in edges if v]
    if not rises:
        return [], ["no answer"], None
    t0 = rises[0]
    hs = clock * SUB_FC / 2 / fc
    errs: List[str] = []
    cnt: dict = {}
    for c, v in edges:
        n = round((c - t0) / hs)
        if abs(c - t0 - n * hs) > tol + n / 400 or v != (n % 2 == 0) or n < 0:
            errs.append("edge %d at %d clocks off the fc/32 grid" % (v, c - t0))
            return [], errs, t0
        if v:
            cnt[n // 16] = cnt.get(n // 16, 0) + 1
    last = max(cnt)
    bad = [j for j in cnt if cnt[j] != 8]
    if bad:
        return [], ["half %d has %d pulses" % (bad[0], cnt[bad[0]])], t0
    m = [1 if j in cnt else 0 for j in range(last + 3)]
    if m[:5] != [1, 1, 1, 0, 1]:
        return [], ["SOF halves %s" % m[:5]], t0
    bits: List[int] = []
    j = 5
    while True:
        pair = (m[j], m[j + 1])
        if pair == (1, 0):
            bits.append(0)
        elif pair == (0, 1):
            bits.append(1)
        elif pair == (1, 1):
            break
        else:
            return [], ["no subcarrier in bit %d" % len(bits)], t0
        j += 2
    # the EOF: the logic 0 just decoded, then 3 modulated halves, then none
    if not bits or bits[-1] != 0 or m[j:j + 4] != [1, 1, 1, 0] or j + 2 != last:
        errs.append("bad EOF after %d bits" % len(bits))
    bits = bits[:-1]
    if len(bits) % 8:
        errs.append("%d bits, not whole bytes" % len(bits))
    data = [sum(bits[8 * i + k] << k for k in range(8)) for i in range(len(bits) // 8)]
    return data, errs, t0


def t1_window(eof_rise: int, clock: float, fc: float = FC) -> Tuple[float, float]:
    """Where the response's first edge may fall: t1 from the EOF's rising
    edge ([LRI2K] 19.1, Table 19: 4320/fc to 4384/fc), then the SOF's 56.64
    us unmodulated (768/fc)."""
    lo, _, hi = T1_FC
    k = clock / fc
    return eof_rise + (lo + 3 * HALF_FC) * k, eof_rise + (hi + 3 * HALF_FC) * k


# ----------------------------------------------------------------- the card
class Vicc:
    """One card's logic: INVENTORY in one slot with a mask and AFI, and READ
    SINGLE BLOCK, addressed or not, with the option flag ([LRI2K] 20.1,
    20.3). ``uid`` is the 8 bytes in the order they are sent (UID0, the
    least significant byte, first). ``bad_crc`` corrupts the CRC it sends.
    Silent on anything else (from memory, unchecked: see the header)."""

    def __init__(self, uid: Sequence[int], dsfid: int = 0, afi: int = 0,
                 blocks: Sequence[Sequence[int]] = (), offset: int = 0,
                 bad_crc: bool = False) -> None:
        self.uid, self.dsfid, self.afi = list(uid), dsfid, afi
        self.blocks = [list(b) for b in blocks]
        self.offset, self.bad_crc = offset, bad_crc

    def handle(self, req: Sequence[int]) -> Optional[List[int]]:
        """The bytes this card answers ``req`` with (its CRC included)."""
        if len(req) < 4 or not crc_ok(req):
            return None
        f, cmd, body = req[0], req[1], list(req[2:-2])
        if f & (F_TWO_SUB | F_EXT) or not f & F_HIGH:
            return None
        if cmd == INVENTORY:
            if not f & F_INV or not f & F_SLOT1:
                return None
            i = 0
            if f & F_AFI:
                if not body or body[0] not in (0, self.afi):
                    return None
                i = 1
            if len(body) <= i or body[i] > 64:
                return None
            n = body[i]
            if len(body) != i + 1 + (n + 7) // 8:
                return None
            mask = int.from_bytes(bytes(body[i + 1:]), "little")
            uid = int.from_bytes(bytes(self.uid), "little")
            if (uid ^ mask) & ((1 << n) - 1):
                return None
            return self._out([0x00, self.dsfid] + self.uid)
        if cmd == READ_SINGLE:
            if f & (F_INV | F_SELECT):
                return None
            i = 0
            if f & F_ADDRESS:
                if body[:8] != self.uid:
                    return None
                i = 8
            if len(body) != i + 1:
                return None
            b = body[i]
            if b >= len(self.blocks):
                return self._out([RES_ERROR, ERR_NO_BLOCK])
            return self._out([0x00] + ([0x00] if f & F_OPTION else []) + self.blocks[b])
        return None

    def _out(self, data: List[int]) -> List[int]:
        out = with_crc(data)
        if self.bad_crc:
            out[-1] ^= 0x01
        return out


class CardField(Model):
    """Model cards in the reader's field: reads the reader's pause line
    ``tx`` (a chip output), decodes each request at its end, and drives the
    reader's receive line ``rx`` with the OR of the cards' load lines, each
    answering t1 nominal (4352/fc) after the EOF's rising edge plus its
    ``offset`` clocks. A request ends when the field has stayed on for 20 T
    (the longest gap inside one, from a pair 00 to a pair 11, is 13 T)."""

    def __init__(self, tx: PinSpec, rx: PinSpec, clock: float,
                 cards: Sequence[Vicc], fc: float = FC) -> None:
        self.tx, self.rx = pad_of(tx), pad_of(rx)
        self.clock, self.fc = clock, fc
        self.cards = list(cards)
        self.tick = clock * PAUSE_FC / fc
        self.frames: List[Tuple[List[Tuple[int, int]], List[int], List[str]]] = []
        self.answers: List[Tuple[int, List[int]]] = []
        self._prev = 0
        self._fall: Optional[int] = None
        self._open: List[Tuple[int, int]] = []
        self._sched: List[List[Tuple[int, int]]] = [[] for _ in self.cards]
        self._lvl = [0] * len(self.cards)

    def drive(self, drive: Drive, cycle: int) -> None:
        v = 0
        for n, ch in enumerate(self._sched):
            while ch and ch[0][0] <= cycle:
                self._lvl[n] = ch.pop(0)[1]
            v |= self._lvl[n]
        drive.set(self.rx, v)

    def observe(self, lines: Lines) -> None:
        v, c = lines.get(self.tx), lines.cycle
        if v != self._prev:
            if v == 0:
                self._fall = c
            elif self._fall is not None:
                self._open.append((self._fall, c))
                self._fall = None
            self._prev = v
        elif self._open and v == 1 and c - self._open[-1][1] > 20 * self.tick:
            pauses, self._open = self._open, []
            data, errs = decode_vcd(pauses, self.clock, self.fc)
            self.frames.append((pauses, data, errs))
            if errs:
                return
            t_sof = pauses[-1][1] + T1_FC[1] * self.clock / self.fc
            for n, card in enumerate(self.cards):
                ans = card.handle(data)
                if ans is not None:
                    self.answers.append((n, ans))
                    self._sched[n] = vicc_changes(ans, t_sof + card.offset,
                                                  self.clock, self.fc)


# --------------------------------------------------------------- the reader
class Vcd(Model):
    """A model reader for the card: drives the field line ``field`` (a chip
    input: high = carrier, low = a pause) and records the card's load line
    ``lm``. :meth:`send` lays out one request; :meth:`answer` decodes what
    came after it and holds its first edge to t1 (:func:`t1_window`) and
    every edge to the fc/32 grid."""

    def __init__(self, field: PinSpec, lm: PinSpec, clock: float,
                 fc: float = FC) -> None:
        self.field, self.lm = pad_of(field), pad_of(lm)
        self.clock, self.fc = clock, fc
        self.level = 1
        self._changes: List[Tuple[int, int]] = []
        self.lm_edges: List[Tuple[int, int]] = []
        self._lm = 0
        self.eof_rise = 0

    def send(self, data: Sequence[int], at: int) -> int:
        """One request whose SOF starts at ``at``; returns its EOF's rise."""
        pauses = vcd_pauses(data, at, self.clock, self.fc)
        for f, r in pauses:
            self._changes += [(f, 0), (r, 1)]
        self._changes.sort()
        self.eof_rise = pauses[-1][1]
        return self.eof_rise

    def frame_clocks(self, nbytes: int) -> float:
        """A request of ``nbytes``: SOF, 4 symbols a byte, EOF, in clocks."""
        return (8 + 32 * nbytes + 4) * PAUSE_FC * self.clock / self.fc

    def answer_clocks(self, nbytes: int) -> float:
        """t1 max and a response of ``nbytes``: SOF, 16 halves a byte, EOF."""
        return (T1_FC[2] + (16 + 16 * nbytes) * HALF_FC) * self.clock / self.fc

    def drive(self, drive: Drive, cycle: int) -> None:
        ch = self._changes
        while ch and ch[0][0] <= cycle:
            self.level = ch.pop(0)[1]
        drive.set(self.field, self.level)

    def observe(self, lines: Lines) -> None:
        v = lines.get(self.lm)
        if v != self._lm:
            self.lm_edges.append((lines.cycle, v))
            self._lm = v

    def answer(self) -> Tuple[List[int], List[str], Optional[float]]:
        """The answer to the last request: (bytes, violations, the first
        edge's distance from the EOF's rise in clocks)."""
        edges = [e for e in self.lm_edges if e[0] > self.eof_rise]
        data, errs, t0 = decode_vicc(edges, self.clock, self.fc)
        if t0 is None:
            return data, errs, None
        lo, hi = t1_window(self.eof_rise, self.clock, self.fc)
        if not lo <= t0 <= hi:
            errs.append("first edge %d clocks after the EOF, window %.1f..%.1f"
                        % (t0 - self.eof_rise, lo - self.eof_rise, hi - self.eof_rise))
        return data, errs, t0 - self.eof_rise
