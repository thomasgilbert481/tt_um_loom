"""HART data link layer reference models: frame building and parsing, the
longitudinal check byte, and a source that drives a demodulated 8O1
answer onto a chip input (what a HART modem's receive data pin gives).

Written from the sources below, not from ``firmware/hart_master.loom``.
The HART specifications (FieldComm Group HCF_SPEC-081, data link layer,
and HCF_SPEC-054, FSK physical layer) are not public; every figure only
they fix is marked *unchecked*.

Sources:

* yaq-project ``hart-protocol`` (open Python HART master, MIT licence),
  file ``hart_protocol/tools.py``: lines 8-10 compute the check byte as
  the XOR of every byte; line 27 sends a preamble of five 0xFF bytes;
  line 28 the long-frame delimiter 0x82; line 29 the five-byte long
  address with bit 39 (the top bit of its first byte) set; lines 30-34
  the command, then the byte count, then the data; line 36 the check
  byte over everything after the preamble.
* Wikipedia, "Highway Addressable Remote Transducer Protocol", section 3
  ("Packet structure"): 3.1 a preamble of 5 to 20 0xFF bytes; 3.2 the
  delimiter, bit 7 set for the 5-byte (unique) address, clear for the
  1-byte (polling) address, bits 2-0 the frame type, 2 = STX (master to
  field device), 6 = ACK (field device's answer), 1 = BACK (burst); 3.3
  the address; 3.4 one command byte; 3.5 the byte count of what follows;
  3.6 two status bytes in a field device's answer only (counted in the
  byte count); 3.8 the check byte, the XOR of all bytes from the
  delimiter to the last data byte.
* ``tools/protomodels/bell202.py`` (its sources): 1200 bit/s, the 8O1
  character (start, 8 data bits LSB first, odd parity, one stop bit,
  HCF_SPEC-81 *unchecked* section), the tones.

*Unchecked*: the short address byte's layout (bit 7 the primary master,
bit 6 the burst-mode flag, bits 3-0 the polling address) and therefore the
command 0 frame 02 80 00 00 82 used by the tests (address 0x80, the
primary master polling device 0): the open sources show bit 7 of the
long address as the master bit (tools.py line 29), not the short form;
the minimum preamble a master must send (5 is what tools.py and section
3.1 give); the gap allowed between characters.
"""

from __future__ import annotations

from collections import deque
from typing import Iterable, List, Optional, Sequence

from . import bell202 as B
from .bench import Drive, Model, PinSpec, pad_of

PREAMBLE = 0xFF
STX, ACK = 2, 6                         # frame types, delimiter bits 2-0
LONG = 0x80                             # delimiter bit 7: 5-byte address
PRIMARY_MASTER = 0x80                   # address bit 7 (unchecked, see above)
BIT_S = B.BIT_S
CHAR_BITS = 11                          # 8O1


def check_byte(data: Iterable[int]) -> int:
    """The XOR of ``data`` (tools.py lines 8-10; section 3.8)."""
    lrc = 0
    for b in data:
        lrc ^= b & 0xFF
    return lrc


def frame(delimiter: int, address: Sequence[int], command: int,
          data: Sequence[int] = (), *, preamble: int = 5,
          check: Optional[int] = None) -> List[int]:
    """A whole frame: ``preamble`` 0xFF bytes, then delimiter, address,
    command, byte count, data and the check byte (``check`` overrides it,
    to make a bad one)."""
    long_form = bool(delimiter & LONG)
    if len(address) != (5 if long_form else 1):
        raise ValueError("address length does not match the delimiter")
    body = [delimiter, *address, command, len(data), *data]
    lrc = check_byte(body) if check is None else check
    return [PREAMBLE] * preamble + body + [lrc]


def command0(poll: int = 0, *, preamble: int = 5) -> List[int]:
    """Command 0 (read unique identifier) from the primary master to the
    polling address ``poll``, short frame, no data."""
    return frame(STX, [PRIMARY_MASTER | (poll & 0x0F)], 0, (), preamble=preamble)


def split(stream: Sequence[int]) -> List[int]:
    """The frame from the delimiter to the check byte: the preamble
    dropped, the length taken from the delimiter and the byte count."""
    i = 0
    while i < len(stream) and stream[i] == PREAMBLE:
        i += 1
    delim = stream[i]
    head = 1 + (5 if delim & LONG else 1) + 1      # delimiter, address, command
    count = stream[i + head]
    end = i + head + 1 + count + 1
    if end > len(stream):
        raise ValueError("frame truncated")
    return list(stream[i:end])


def check_ok(fr: Sequence[int]) -> bool:
    """A frame from delimiter to check byte is good when its XOR is 0."""
    return check_byte(fr) == 0


def answer_bits(stream: Sequence[int], *, parity_errors: Iterable[int] = (),
                lead: int = 4, tail: int = 4) -> List[int]:
    """The demodulated bit stream of ``stream`` sent back to back in 8O1
    (1 = mark, idle high); the characters at the indices in
    ``parity_errors`` carry the wrong parity bit."""
    bad = set(parity_errors)
    bits = [1] * lead
    for i, byte in enumerate(stream):
        ch = B.char_bits(byte, B.ODD)
        if i in bad:
            ch[9] ^= 1
        bits += ch
    return bits + [1] * tail


class RxdSource(Model):
    """Drives a demodulated answer onto a pad: ``bits`` of ``bit_s`` each
    from ``start_us`` after cycle 0, high before and after (the receive
    data pin of a HART modem idles on mark)."""

    def __init__(self, pin: PinSpec, clock_hz: float, bits: Sequence[int], *,
                 bit_s: float = BIT_S, start_us: float = 100.0) -> None:
        self.pad = pad_of(pin)
        self.edges = deque()
        level = 1
        for k, b in enumerate(bits):
            if b != level:
                t = start_us * 1e-6 + k * bit_s
                self.edges.append((int(round(t * clock_hz)), b))
                level = b
        self.end_cycle = int(round((start_us * 1e-6 + len(bits) * bit_s) * clock_hz))
        self.level = 1

    def drive(self, drive: Drive, cycle: int) -> None:
        while self.edges and self.edges[0][0] <= cycle:
            self.level = self.edges.popleft()[1]
        drive.set(self.pad, self.level)
