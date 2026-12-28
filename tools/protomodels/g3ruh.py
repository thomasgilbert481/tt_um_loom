"""9600 baud packet radio (G3RUH scrambled baseband FSK) carrying AX.25:
reference models for ``firmware/g3ruh_tx.loom`` and ``firmware/g3ruh_rx.loom``.
The scrambler and descrambler, the line chain (AX.25 framing from
``tools.protomodels.ax25``, NRZI, scrambling), a reference receiver and an
NRZ line source for the bench.

Written from the sources, not from the firmware.

Sources (read 2026-12-28):

* James Miller G3RUH, "9600 Baud Packet Radio Modem Design", ARRL 7th
  Computer Networking Conference, October 1988 (text copy at
  qsl.net/n9zia/G3RUH-modem/MODEM.TXT). Section "Transmit randomiser /
  scrambler": data for transmission is first passed through a scrambler;
  the polynomial is 1 + X^12 + X^17, the currently transmitted bit is the
  EXOR of the current data bit with the bits *sent* 12 and 17 bits earlier
  (a 17-bit shift register and 3 EXOR gates). Section "Unscrambler": the
  unscrambler EXORs the bit received now with those received 12 and 17 bits
  earlier and "perforce requires 17 bits to synchronise". The paper's data
  rate is 9600 baud. The modem itself does not mention NRZI: the TNC's HDLC
  stream, already NRZI coded, is the modem's data.
* Direwolf (github.com/wb2osz/direwolf, master, read 2026-12-28), an open
  implementation that agrees: ``src/hdlc_send.c`` ``send_bit_nrzi`` (a 0
  inverts the output, a 1 keeps it) feeds ``src/gen_tone.c``
  ``tone_gen_put_bit``, which for MODEM_SCRAMBLE computes
  ``x = (dat ^ (lfsr >> 16) ^ (lfsr >> 11)) & 1; lfsr = (lfsr << 1) | x``;
  ``src/demod_9600.h`` ``descramble`` is the same with the received bit
  shifted in; ``src/hdlc_rec.c`` ``hdlc_rec_bit_new`` descrambles, then
  NRZI-decodes (``dbit = (descram == prev_descram)``). Line numbers were not
  read (the files were read through a page fetcher): *unchecked*.
* AX.25 2.2 and the FCS-16: as ``tools/protomodels/ax25.py`` cites them.

Conventions: a line bit is 1 for the high level. The scrambler state is an
int whose bit i is the line bit sent i + 1 bits ago (Direwolf's ``lfsr``).
"""

from __future__ import annotations

import random
from typing import List, Optional, Sequence, Tuple

from . import ax25 as A
from .bench import Drive, Model, PinSpec, pad_of

BAUD = 9600
BIT_S = 1.0 / BAUD
TAPS = (12, 17)                 # 1 + x^12 + x^17
SYNC_BITS = 17                  # the unscrambler's memory


def scramble(bits: Sequence[int], state: int = 0) -> Tuple[List[int], int]:
    """The G3RUH scrambler: each output is the input ^ the outputs 12 and
    17 bits earlier. Returns ``(outputs, state)``."""
    out = []
    for b in bits:
        s = (b ^ (state >> 11) ^ (state >> 16)) & 1
        state = ((state << 1) | s) & 0x1FFFF
        out.append(s)
    return out, state


def descramble(bits: Sequence[int], state: int = 0) -> Tuple[List[int], int]:
    """The unscrambler: each output is the input ^ the inputs 12 and 17
    bits earlier. Returns ``(outputs, state)``."""
    out = []
    for b in bits:
        out.append((b ^ (state >> 11) ^ (state >> 16)) & 1)
        state = ((state << 1) | b) & 0x1FFFF
    return out, state


def line_bits(hdlc_bits: Sequence[int], *, level: int = 0,
              state: int = 0) -> List[int]:
    """The transmitted line: NRZI (a 0 changes the level, AX.25's line
    code), then the scrambler."""
    return scramble(A.nrzi(hdlc_bits, level), state)[0]


def receive(line: Sequence[int], *, state: int = 0,
            level: int = 0) -> Tuple[List[int], List[A.Frame]]:
    """The reference receiver on sampled line bits: unscramble, NRZI
    decode, HDLC deframe. Returns ``(hdlc bits, frames)``."""
    d, _ = descramble(line, state)
    bits = A.un_nrzi(d, level)
    return bits, A.deframe(bits)


def sample_edges(edges: Sequence[Tuple[int, int]], first_cycle: int,
                 bit_cycles: float, nbits: int, initial: int = 0) -> List[int]:
    """The level of a recorded pad at the centre of each of ``nbits`` bits,
    the first starting at ``first_cycle``. ``edges`` are an EdgeRecorder's
    ``(cycle, level)``."""
    out, i, level = [], 0, initial
    for k in range(nbits):
        c = first_cycle + (k + 0.5) * bit_cycles
        while i < len(edges) and edges[i][0] <= c:
            level = edges[i][1]
            i += 1
        out.append(level)
    return out


class NrzSource(Model):
    """Drives line bits on a pad, one every ``bit_cycles`` (a float: the
    edges fall on the nearest clock of the ideal grid), starting
    ``start_cycle`` (a bench cycle, counted from when the source is built
    by the caller, not from cycle 0). ``rate`` scales the bit rate (1.01 is
    1 % fast); ``jitter`` moves every bit boundary by a uniform offset in
    +-``jitter`` bits. The pad holds ``idle`` before and after."""

    def __init__(self, pin: PinSpec, bits: Sequence[int], bit_cycles: float,
                 start_cycle: int, *, rate: float = 1.0, jitter: float = 0.0,
                 seed: int = 9600, idle: int = 0) -> None:
        self.pad = pad_of(pin)
        self.bits = list(bits)
        rng = random.Random(seed)
        T = bit_cycles / rate
        self.starts = []
        for k in range(len(self.bits) + 1):
            j = rng.uniform(-jitter, jitter) * T if (jitter and k) else 0.0
            self.starts.append(int(round(start_cycle + k * T + j)))
        self.idle = idle

    def level_at(self, cycle: int) -> int:
        if cycle < self.starts[0] or cycle >= self.starts[-1]:
            return self.idle
        lo, hi = 0, len(self.bits) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.starts[mid] <= cycle:
                lo = mid
            else:
                hi = mid - 1
        return self.bits[lo]

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.pad, self.level_at(cycle))

    def done(self, cycle: int) -> bool:
        return cycle >= self.starts[-1]
