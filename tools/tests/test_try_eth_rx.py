"""tools.try_eth_rx, the "try the receiver" command: golden model only, a few seconds.

The command's own checks are the firmware tests (``test_fw_eth_rx.py``,
``test_fw_eth_echo.py``); these check that the command shows what they prove.
"""
import json
import zlib

import pytest

from tools import try_eth_rx as T

GOOD = 0x0010


def test_default_frame_received_and_crc_matches(capsys):
    r = T.main([])
    frame = bytes.fromhex(r["frame"])
    assert len(frame) == 64 and T.TEXT.encode() in frame
    assert (r["len"], r["status"]) == (64, GOOD)
    assert bytes.fromhex(r["buffer"]) == frame
    assert zlib.crc32(frame[:-4]).to_bytes(4, "little") == frame[-4:]
    out = capsys.readouterr().out
    assert "STATUS 0x0010" in out and ": match" in out and "ERR clear" in out


def test_bad_crc_shows_the_error_path(capsys):
    r = T.main(["--bad-crc"])
    s = r["status"]
    assert r["len"] == 64 and s & 0x8000 and not s & GOOD
    out = capsys.readouterr().out
    assert "MISMATCH" in out and "bad CRC" in out and "ERR set" in out


def test_echo_sends_the_frame_back_swapped(capsys):
    r = T.main(["--echo"])
    frame = bytes.fromhex(r["frame"])
    assert (r["len"], r["status"]) == (64, GOOD)
    (e,) = r["echo"]
    d = bytes.fromhex(e["data"])
    assert e["ok"] and d[:-4] == frame[6:12] + frame[0:6] + frame[12:-4]
    assert r["send_reports"] == [0x8004]
    assert "addresses swapped: yes" in capsys.readouterr().out


def test_trace_written(tmp_path, capsys):
    r = T.main(["--trace", str(tmp_path)])
    assert r["status"] == GOOD
    d = json.loads((tmp_path / "pads.json").read_text())
    rows = d["benches"][0]
    assert d["clk_ns"] == 25 and len(rows) > 100
    # the receiver is in the frame (RFRM, uo bit 1) from about the SFD's end, 6.4 us
    first = next(c for c, ui, uio, uo in rows if uo & 2)
    assert 6.0 <= first * 0.025 <= 7.0
    for name in ("start.svg", "zoom.svg"):
        s = (tmp_path / name).read_text()
        assert s.startswith("<svg") and "polyline" in s
    assert str(tmp_path / "start.svg") in capsys.readouterr().out


@pytest.mark.parametrize("argv", [["--len", "17"], ["--rtl", "--trace", "x"],
                                  ["--echo", "--slow-reader"]])
def test_bad_options_refused(argv):
    with pytest.raises(SystemExit):
        T.parse(argv)
