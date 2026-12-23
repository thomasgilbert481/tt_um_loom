"""L3 tests of ``firmware/qspi_flash.loom``: a quad-SPI NOR flash reader on
the Tiny Tapeout QSPI Pmod pins, against ``tools/protomodels/qspi_flash.py``
(written from the Winbond W25Q128JV data sheet).

Every body takes a ``backend`` (``tools/tests/fw_backend.py``): pytest runs
them on the golden model, ``test/test_fw.py`` runs the ones not marked
``model_only`` on the RTL. All run at the signed-off clock, 45.45 MHz
(22 ns), with TICK_INT 16, the fastest the program's schedule is proved for.

Timing windows come from the data sheet's AC characteristics (section 9.6)
and the program's schedule (one tick of TICK_INT clocks is half an SCK
period in the dummy and data phases, three ticks in the single-bit phases;
the high phase after each byte may be longer, while the byte is stored).
"""

import random

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.qspi_flash import QspiFlash
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
CLOCK_NS = 22.0                          # 45.45 MHz, the signed-off clock
TICK_INT = 16
HS, HQ = 3 * TICK_INT, TICK_INT          # half SCK periods in clocks
PINS = ("BIDIR0", "BIDIR3", "BIDIR1", "BIDIR2", "BIDIR4", "BIDIR5")  # CS SCK IO0..3
PULLUPS = 0b1111_0111                    # CS lines and IO0..IO3: every uio but SCK
JEDEC, RDSR2, SETQE, QREAD = 0x9F, 0x35, 0x31, 0x6B

# 9.6 AC characteristics (ns)
T_SLCH, T_CHSH, T_SHSL1, T_SHSL2 = 3, 3, 10, 50
F_R_MAX_MHZ = 133                        # FR, 3.0 V to 3.6 V


def boot(backend, flash, tick_int=TICK_INT):
    program = assemble_file(FIRMWARE / "qspi_flash.loom", isa=ISA, strict=True)
    bench = backend.bench(pullups=PULLUPS)
    bench.add(flash)
    loom = backend.loom(bench, isa=ISA)
    loom.load(program)
    loom.write_csr(0, "TICK_INT", tick_int)
    loom.write_csr(0, "TICK_FRAC", 0)
    loom.run(0)
    return bench, loom


def make_flash(**kwargs):
    return QspiFlash(*PINS, **kwargs)


def check_clean(bench, loom, flash):
    assert flash.collisions == [], "host and flash drove one line at once"
    assert flash.errors == []
    assert bench.contention_free() and loom.badop() == 0
    assert bench.lines.uio_oe == 0b1111_1011   # idle: all but IO1 driven
    assert bench.lines.uio >> 6 == 0b11        # both PSRAMs deselected


def check_timing(flash, half, single_half=HS):
    """CS_n and SCK edges against 9.6 and the program's schedule."""
    edges = flash.edges
    last_rise = None
    prev = None
    for cycle, kind in edges:
        if kind == "cs_fall":
            first = next(c for c, k in edges if c > cycle and k == "rise")
            assert (first - cycle) * CLOCK_NS >= T_SLCH
        if kind == "rise":
            last_rise = cycle
        if kind == "cs_rise" and last_rise is not None:
            assert (cycle - last_rise) * CLOCK_NS >= T_CHSH
            nxt = next((c for c, k in edges if c > cycle and k == "cs_fall"), None)
            if nxt is not None:
                assert (nxt - cycle) * CLOCK_NS >= max(T_SHSL1, T_SHSL2)
        if kind in ("rise", "fall") and prev is not None and prev[1] in ("rise", "fall"):
            span = cycle - prev[0]
            assert span >= min(half, single_half)     # never shorter than a half period
            assert 1e3 / (2 * span * CLOCK_NS) < F_R_MAX_MHZ
        prev = (cycle, kind)


def test_qspi_jedec_id(backend):
    """9Fh, single-bit: EFh 70h 18h, with every edge in its window."""
    flash = make_flash()
    bench, loom = boot(backend, flash)
    loom.push(0, [JEDEC])
    assert loom.pop(0, 3) == [0xEF, 0x70, 0x18]
    bench.step(200)
    assert flash.transactions and flash.transactions[-1][:2] == (0x9F, 32)
    check_timing(flash, HQ)
    check_clean(bench, loom, flash)


def quad_read(loom, address, count):
    loom.push(0, [QREAD, (address >> 16) & 0xFF, address & 0xFFFF, count & 0xFFFF])
    return loom.pop(0, count or 0x10000)


def test_qspi_quad_enable_then_16_byte_read(backend):
    """An IM/JM part (QE = 0 from the factory): 31h sets QE (volatile, after
    50h), then a 16-byte 6Bh read is checked against the model's memory."""
    rng = random.Random(6)
    memory = bytes(rng.randrange(256) for _ in range(0x400))
    flash = make_flash(memory=memory, sr2=0x00)
    bench, loom = boot(backend, flash)
    loom.push(0, [SETQE])
    assert loom.pop(0, 1) == [0x02]                    # SR2 read back: QE = 1
    assert [t[:2] for t in flash.transactions] == [
        (0x35, 16), (0x50, 8), (0x31, 16), (0x35, 16)]
    data = quad_read(loom, 0x000123, 16)
    assert data == list(memory[0x123:0x133])
    assert flash.data_out[:16] == data      # (+ the nibble the final fall shifts)
    bench.step(200)
    assert flash.transactions[-1][:2] == (0x6B, 40 + 2 * 16)
    check_timing(flash, HQ)
    check_clean(bench, loom, flash)


@model_only("a 256-byte read; the 16-byte read runs on the RTL")
def test_qspi_long_read_across_a_64k_boundary(backend):
    """256 bytes from 0x01FF80, so the flash's address counter carries into
    bit 16; an IQ/JQ part, QE already 1."""
    rng = random.Random(7)
    memory = bytes(rng.randrange(256) for _ in range(0x20100))
    flash = make_flash(memory=memory, sr2=0x02, jedec_id=(0xEF, 0x40, 0x18))
    bench, loom = boot(backend, flash)
    data = quad_read(loom, 0x01FF80, 256)
    assert data == list(memory[0x1FF80:0x20080])
    check_timing(flash, HQ)
    check_clean(bench, loom, flash)


@model_only("the reported failure case; the RTL runs the read with QE set")
def test_qspi_read_without_qe_is_ignored(backend):
    """With QE = 0 the flash does not accept 6Bh (8.2.10): it drives nothing,
    the host reads the pull-ups (0xFF), and the model reports it."""
    flash = make_flash(memory=bytes(range(64)), sr2=0x00)
    bench, loom = boot(backend, flash)
    data = quad_read(loom, 0x000010, 8)
    assert data == [0xFF] * 8
    assert [c for c, _ in flash.ignored] == [0x6B]
    assert flash.data_out == []
    check_clean(bench, loom, flash)


@model_only("status reads and a dropped word; the RTL covers both paths")
def test_qspi_status_reads_and_unknown_words(backend):
    """35h returns Status Register-2 as it stands; a word the program does
    not know is dropped without touching the bus; QE set keeps the other
    writable bits."""
    flash = make_flash(sr2=0x40)                        # CMP set
    bench, loom = boot(backend, flash)
    loom.push(0, [0x1234, RDSR2])
    assert loom.pop(0, 1) == [0x40]
    loom.push(0, [SETQE])
    assert loom.pop(0, 1) == [0x42]
    assert flash.sr2 == 0x42
    assert len(flash.transactions) == 5                 # 35h; 35h 50h 31h 35h
    check_clean(bench, loom, flash)


@model_only("a slower clock, same schedule; TICK_INT 16 runs on the RTL")
def test_qspi_quad_read_at_tick_32(backend):
    """TICK_INT 32: SCK half periods double, the data are the same."""
    memory = bytes((i * 37 + 11) & 0xFF for i in range(0x100))
    flash = make_flash(memory=memory, sr2=0x02)
    bench, loom = boot(backend, flash, tick_int=32)
    assert quad_read(loom, 0x000040, 24) == list(memory[0x40:0x58])
    check_timing(flash, 32, 96)
    check_clean(bench, loom, flash)
