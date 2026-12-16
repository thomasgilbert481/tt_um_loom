"""tools.try_eth_rx: send one 10BASE-T frame into the Ethernet receiver and
print what the chip's program reports.

    python -m tools.try_eth_rx [options]        (scripts/try_eth_rx.sh wraps it)

The frame comes from ``tools/protomodels/ethernet_tx_ref.py``, a 10BASE-T
transmitter written from IEEE 802.3 alone (preamble, SFD, Manchester code,
an FCS from ``zlib.crc32``, TP_IDL), with link pulses and noise before it and
every line crossing moved by up to 13.5 ns, the jitter 802.3 says a
receiver must take. The board between the line and the pads is the one of
``tools/tests/test_fw_eth_rx.py`` (``docs/SEMANTICS.md`` 6.13.1): IN0 = RXD
(the data comparator), IN1 = RXC (the squelch comparator, high while a signal
is on the pair), IN2 to IN4 = RXD through a tapped delay line of 3.125,
6.25 and 9.375 ns, which gives the receiver eight samples a clock.

By default ``firmware/eth_rx.loom`` runs on the golden model
(``tools/loomsim``), in a few seconds. ``--echo`` runs
``firmware/eth_echo.loom`` instead, which sends every good frame of 64 bytes
or more back on TD+/TD- with the two addresses swapped. ``--rtl`` runs the
same thing on the Verilog of ``src/`` (Icarus Verilog and cocotb, through
the SPI host pads, as ``scripts/try_rtl.sh`` does).

What is printed: the frame sent, the bytes the program left in its buffer,
LEN and STATUS (the two words the program reports per frame) with every
STATUS bit named, and the FCS (the frame's CRC-32) received against the one
``zlib.crc32`` computes over the bytes before it.

Options:
  --text TEXT      the payload (default a short greeting), padded to 802.3's
                   64-byte minimum frame
  --len N          instead of --text, a test frame of N bytes, FCS included
                   (18 to 2000; above 768 the buffer is full: TRUNC, 512 with
                   --echo; above 1518 the receiver's length limit: LONG)
  --bad-crc        flip one payload bit after the FCS is computed
  --slow-reader    the program slowed on purpose (a 120-clock pause after
                   every word it takes), so the receiver's FIFO overflows
  --echo           eth_echo.loom instead of eth_rx.loom
  --jitter-ns J    the crossing jitter, uniform in +-J ns (default 13.5)
  --seed S         the seed of the jitter and the noise (default 1)
  --rtl            run on the RTL (needs iverilog, cocotb-config, make)
  --trace DIR      model only: write a pin trace of the frame start to DIR
                   (pads.json, start.svg, zoom.svg) with tools/waves.py
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import zlib

from tools.loomisa import REPO
from tools.protomodels import ethernet_tx_ref as ref
from tools.tests import test_fw_eth_rx as erx

DST = bytes.fromhex("021122334455")
SRC = bytes.fromhex("020000000001")
ETYPE = 0x88B5                      # IEEE 802 local experimental EtherType
TEXT = "Hello from a 10BASE-T frame, received by Loom."
ECHO_IDLE_PS = 140_000_000          # time for the echo, as test_fw_eth_echo


# ------------------------------------------------------------------ the line
def make_frame(cfg):
    """The frame as sent (FCS included) and whether its FCS was broken."""
    if cfg.get("len"):
        f = bytearray(erx.frame_of(cfg["len"], cfg["seed"]))
    else:
        f = bytearray(ref.mac_frame(DST, SRC, ETYPE, cfg["text"].encode()))
    if cfg.get("bad_crc"):
        f[20] ^= 0x10               # a payload bit, after the FCS was computed
    return bytes(f)


def make_line(cfg, frame):
    """Link pulses and noise, then the frame with jitter, then quiet."""
    line = erx.noisy(cfg["seed"])
    line.frame(frame, jitter_ps=round(cfg["jitter_ns"] * 1000))
    line.idle(ECHO_IDLE_PS if cfg.get("echo") else 2_000_000)
    line.nlp().idle(500_000)
    return line


# ------------------------------------------------------------------ the run
class _Recorder:
    """Pad values and the receiver's state, once a clock (model only)."""

    def __init__(self, machine):
        self.machine = machine
        self.rows = []
        self.last = None
        self.bit = 0

    def drive(self, drive, cycle):
        pass

    def observe(self, lines):
        e = self.machine.erx
        if e.rev == 1 and e.rph in (2, 3):          # Q_SFD, Q_DATA: a bit decided
            self.bit = e.rbit & 1
        state = e.rlck | (e.rfrm << 1) | (self.bit << 2)
        v = (lines.ui, 0, state)
        if v != self.last:
            self.rows.append((lines.cycle,) + v)
            self.last = v


def run(backend, cfg, record=False):
    """One frame into the program on ``backend``; a dict of what came back."""
    frame = make_frame(cfg)
    line = make_line(cfg, frame)
    rec = None
    if cfg.get("echo"):
        from tools.tests import test_fw_eth_echo as echo
        bench, board, trace, loom = echo.boot(backend)
        buf, maxb = echo.BUF, echo.MAXB
    else:
        prog = erx.slow_program() if cfg.get("slow_reader") else erx.RX
        bench, board, loom = erx.boot(backend, prog)
        trace = None
        buf, maxb = erx.BUF, erx.MAXB
    if record:
        rec = bench.add(_Recorder(bench.machine))
    t0 = time.time()
    erx.play(bench, board, line, loom, tail=6000 if cfg.get("slow_reader") else 2000)
    (n, status), = erx.results(loom, 1)
    out = {"backend": backend.name, "frame": frame.hex(), "len": n, "status": status,
           "maxb": maxb, "clocks": bench.cycle, "line_start": board.at,
           "first_edge_ps": line.frames[0][0]}
    if trace is not None:
        es = trace.frames()
        out["echo"] = [{"data": e.data.hex(), "ok": bool(e.ok), "errors": list(e.errors)}
                       for e in es]
        out["send_reports"] = loom.pop_available(1)
    loom.halt([0, 1] if trace is not None else [0])
    nbytes = min(n, maxb)
    words = loom.read_imem(buf, (nbytes + 1) // 2)
    out["buffer"] = b"".join(w.to_bytes(2, "little") for w in words)[:nbytes].hex()
    out["seconds"] = round(time.time() - t0, 1)
    if rec is not None:
        out["pads"] = rec.rows
    return out


# ------------------------------------------------------------------ printing
FLAGS = [   # (mask, name, meaning), docs in the header of firmware/eth_rx.loom
    (0x0008, "ONE", "an odd byte at the end (LEN is odd)"),
    (0x0010, "FCSOK", "CRC ok: the FCS matches the bytes"),
    (0x0020, "WLOST", "a word was lost: the FIFO was full"),
    (0x0100, "LONG", "too long: over 1518 bytes, the receiver stopped counting"),
    (0x0200, "OVFL", "FIFO overflow (sticky, since the last report)"),
    (0x0400, "ELOST", "an end word was lost (FIFO full)"),
    (0x0800, "FALSC", "a false start: carrier without an SFD (not an error)"),
    (0x1000, "TRUNC", "more bytes than the buffer holds; the rest dropped"),
    (0x8000, "ERR", "this frame is not good"),
]
CAUSES = {0: "end of the signal (the normal end)", 1: "carrier lost",
          2: "receiver control written", 3: "(reserved)"}


def hexdump(data, indent="    ", limit=96):
    out = []
    for i in range(0, min(len(data), limit), 16):
        chunk = data[i:i + 16]
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        out.append("%s%04x  %-47s  %s" % (indent, i, chunk.hex(" "), text))
    if len(data) > limit:
        out.append("%s....  (%d more bytes)" % (indent, len(data) - limit))
    return "\n".join(out)


def describe_status(s):
    lines = ["  STATUS 0x%04X" % s]
    drib = s & 7
    for mask, name, meaning in FLAGS:
        if s & mask:
            lines.append("    %-6s %s" % (name, meaning))
    if not s & 0x0010:
        lines.append("    (FCSOK clear: bad CRC%s)"
                     % (", with dribble bits: an alignment error" if drib else ""))
    if drib:
        lines.append("    DRIB=%d %d odd bits after the last whole byte, dropped" % (drib, drib))
    lines.append("    CAUSE=%d %s" % ((s >> 6) & 3, CAUSES[(s >> 6) & 3]))
    return "\n".join(lines)


def report(r, cfg):
    frame = bytes.fromhex(r["frame"])
    buf = bytes.fromhex(r["buffer"])
    n, s = r["len"], r["status"]
    prog = "eth_echo.loom" if cfg.get("echo") else "eth_rx.loom"
    print("Sent: %d bytes (FCS included) after link pulses and noise, jitter +-%.1f ns%s"
          % (len(frame), cfg["jitter_ns"], ", one payload bit flipped after the FCS"
             if cfg.get("bad_crc") else ""))
    print("  to %s  from %s  type/length 0x%s"
          % (frame[0:6].hex(":"), frame[6:12].hex(":"), frame[12:14].hex()))
    print("\nReceived by firmware/%s on the %s (%d clocks of 25 ns; the line took %.1f s"
          " to simulate):"
          % (prog, "RTL" if r["backend"] == "rtl" else "golden model", r["clocks"], r["seconds"]))
    print("  LEN    %d bytes (FCS included)" % n)
    print(describe_status(s))
    print("\n  Buffer (%d bytes%s):" % (len(buf), ", the first MAXB" if n > r["maxb"] else ""))
    print(hexdump(buf))
    if cfg.get("echo") and len(buf) >= 12 and buf[0:6] == frame[6:12] and buf[6:12] == frame[0:6]:
        print("  (eth_echo swapped the two addresses in the buffer for the send;"
              " swapped back below)")
        buf = buf[6:12] + buf[0:6] + buf[12:]
    same = buf == frame[:len(buf)]
    print("  Buffer %s the frame sent%s" % ("equals" if same else "DIFFERS from",
                                             "" if len(buf) == len(frame) else
                                             " (its first %d bytes)" % len(buf)))
    if len(buf) == n and n >= 5:
        got = int.from_bytes(buf[-4:], "little")
        want = zlib.crc32(buf[:-4]) & 0xFFFFFFFF
        print("  FCS received   0x%08X (the last 4 bytes, low byte first)" % got)
        print("  CRC computed   0x%08X (zlib.crc32 over the %d bytes before them): %s"
              % (want, n - 4, "match" if got == want else "MISMATCH"))
    if s & 0x0020:
        print("  (WLOST: words were dropped, so the buffer is not the frame; the")
        print("   receiver's own CRC check, FCSOK, saw every bit on the line)")
    ok = not s & 0x8000
    print("\nVerdict: %s" % ("a good frame (ERR clear)" if ok else
                             "the program reports an error (ERR set)"))
    if cfg.get("echo"):
        print("\nSent back on TD+/TD- (decoded by tools/protomodels/ethernet.py):")
        if not r["echo"]:
            print("  nothing (eth_echo sends back good frames of 64 bytes or more only)")
        for e in r["echo"]:
            d = bytes.fromhex(e["data"])
            swapped = frame[6:12] + frame[0:6] + frame[12:-4]
            print("  %d bytes, FCS %s, addresses swapped: %s"
                  % (len(d), "ok" if e["ok"] else "BAD %s" % e["errors"],
                     "yes" if d[:-4] == swapped else "NO"))
            print(hexdump(d))
        print("  OUTQ[1] (the sender's reports): %s"
              % " ".join("0x%04X" % w for w in r["send_reports"]))


# ------------------------------------------------------------------ the trace
def write_trace(r, out_dir):
    """pads.json in tools/waves.py's format, and two SVGs of the frame start.
    Time 0 is the frame's first line crossing; one value a clock (25 ns), the
    pads as sampled at the rising edge."""
    from tools import waves
    os.makedirs(out_dir, exist_ok=True)
    c0 = r["line_start"] + round(r["first_edge_ps"] / 25_000)
    rows = [[c - c0] + list(v) for c, *v in r["pads"]]
    js = os.path.join(out_dir, "pads.json")
    with open(js, "w") as fh:
        json.dump({"module": "tools.try_eth_rx", "scenario": "one frame",
                   "clk_ns": 25, "benches": [rows],
                   "note": "cycle 0 is the frame's first crossing; ui holds the "
                           "pads; uo holds the golden model's receiver state, "
                           "not pads: bit 0 RLCK (locked), bit 1 RFRM (in "
                           "frame), bit 2 the last bit decided"},
                  fh)
    sfd_end = 6.4                    # 56 preamble bits and the 8-bit SFD, 100 ns each
    specs = ["RXD IN0=ui0", "RXC IN1=ui1", "RXD1 IN2=ui2", "RXD2 IN3=ui3",
             "RXD3 IN4=ui7", "bit=uo2", "locked=uo0", "in frame=uo1"]
    start = os.path.join(out_dir, "start.svg")
    zoom = os.path.join(out_dir, "zoom.svg")
    clk, waves.CLK_NS = waves.CLK_NS, 25     # the 40 MHz board clock (6.13.1)
    try:
        waves.draw(js, start, sfd_end - 2.0, sfd_end + 1.5, specs)
        waves.draw(js, zoom, sfd_end - 0.5, sfd_end, specs)
    finally:
        waves.CLK_NS = clk
    return js, start, zoom


# ------------------------------------------------------------------ RTL
def run_rtl(cfg):
    """The same run under cocotb on the RTL; the result comes back as JSON."""
    out = os.path.join(tempfile.mkdtemp(prefix="loom_try_eth_rx_"), "result.json")
    env = dict(os.environ, LOOM_TRY_ETH_RX=json.dumps(cfg), LOOM_TRY_ETH_RX_OUT=out)
    build = "sim_build/try_eth_rx"
    log = os.path.join(REPO, "test", build, "try_eth_rx.log")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    print("RTL: make -C test COCOTB_TEST_MODULES=tools.try_eth_rx (log %s)" % log,
          flush=True)
    with open(log, "w") as fh:
        p = subprocess.run(["make", "--no-print-directory",
                            "COCOTB_TEST_MODULES=tools.try_eth_rx",
                            "SIM_BUILD=" + build],
                           cwd=os.path.join(REPO, "test"), env=env,
                           stdout=fh, stderr=subprocess.STDOUT)
    if not os.path.exists(out):
        sys.exit("try_eth_rx: the RTL run left no result (make exited %d); see %s"
                 % (p.returncode, log))
    with open(out) as fh:
        return json.load(fh)


if os.environ.get("LOOM_TRY_ETH_RX"):          # imported by cocotb (run_rtl)
    import cocotb

    _TEST = os.path.join(str(REPO), "test")
    if _TEST not in sys.path:
        sys.path.insert(0, _TEST)
    from rtl_bench import RtlBackend, run_body  # noqa: E402

    @cocotb.test()
    async def try_eth_rx(dut):
        cfg = json.loads(os.environ["LOOM_TRY_ETH_RX"])
        r = await run_body(dut, run, RtlBackend(dut), cfg)
        with open(os.environ["LOOM_TRY_ETH_RX_OUT"], "w") as fh:
            json.dump(r, fh)


# ------------------------------------------------------------------ main
def parse(argv):
    ap = argparse.ArgumentParser(prog="try_eth_rx", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 usage="python -m tools.try_eth_rx [options]")
    ap.add_argument("--text", default=TEXT, help=argparse.SUPPRESS)
    ap.add_argument("--len", type=int, default=0, help=argparse.SUPPRESS)
    ap.add_argument("--bad-crc", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--slow-reader", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--echo", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--jitter-ns", type=float, default=13.5, help=argparse.SUPPRESS)
    ap.add_argument("--seed", type=int, default=1, help=argparse.SUPPRESS)
    ap.add_argument("--rtl", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--trace", metavar="DIR", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.len and not 18 <= a.len <= 2000:
        ap.error("--len must be 18 to 2000")
    if a.echo and a.slow_reader:
        ap.error("--slow-reader applies to eth_rx.loom, not --echo")
    if a.trace and a.rtl:
        ap.error("--trace runs on the golden model only")
    if not 0 <= a.jitter_ns <= 20:
        ap.error("--jitter-ns must be 0 to 20")
    cfg = {"text": a.text, "len": a.len, "bad_crc": a.bad_crc,
           "slow_reader": a.slow_reader, "echo": a.echo,
           "jitter_ns": a.jitter_ns, "seed": a.seed}
    return a, cfg


def main(argv=None):
    a, cfg = parse(sys.argv[1:] if argv is None else argv)
    if a.rtl:
        r = run_rtl(cfg)
    else:
        from tools.tests.fw_backend import MODEL
        r = run(MODEL, cfg, record=bool(a.trace))
    report(r, cfg)
    if a.trace:
        js, start, zoom = write_trace(r, a.trace)
        print("\nPin trace of the frame start (tools/waves.py, times in us of line time):")
        print("  %s  4.4 to 7.9 us: the last 12 preamble bits, the SFD, 15 data bits" % start)
        print("  %s  5.9 to 6.4 us: the SFD's last 5 bits, one value a clock" % zoom)
        print("  %s  the pads and the receiver state at every change" % js)
        print("  Time 0 is the frame's first crossing. The pads are drawn as sampled at")
        print("  each rising edge (25 ns); 'bit', 'locked' and 'in frame' are the golden")
        print("  model's receiver state (the last bit decided, RLCK, RFRM), not pads.")
    return r


if __name__ == "__main__":
    main()
