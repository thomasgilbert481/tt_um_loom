# Where the FLEXIBILITY.md times come from

Every time in [FLEXIBILITY.md](FLEXIBILITY.md) (first line written,
assembled clean, green on both backends) was copied from the agent's own
`PROGRESS.md` log, written as the work happened. Those logs live in the
director's scratch directory, which is not in the repository. This page
quotes, for each time, the first log line that carries it, so a reader
can check the table without the scratch directory.

Generated on 2026-11-16 by a script that reads each FLEXIBILITY.md row,
finds the `PROGRESS.md` files that name the program, and takes the first
line holding each time (the line naming the program when there is one).
153 of the 157 rows have every time found this way. The other four:

- `ax25_tx`, `ax25_rx`, green 11:21: the log's summary is stamped 11:22;
  11:21 (model 11:20, RTL 11:21) is in the same agent's write-up,
  `win/W-066/FW_README.md` lines 101 to 103.
- `mbp_rx`, first line "about 18:09": the log says the line was written
  between 18:07 and 18:14 and that the clock was not read in that window
  (`win/W-093/PROGRESS.md` lines 29 to 31). The row says "about" for this
  reason.
- `wspr_tx`, first line "about 18:05": the log has the session start,
  17:57, and no time for the first line; it also says the interim times
  it first wrote were guessed and wrong (`win/W-096/PROGRESS.md` lines 16
  to 29). Counted from the session start, the time to green is 43
  minutes, not about 35.

The two MFM rows (2026-11-24, outside the 157 and inside the 161) were
added by hand on 2026-11-25 (W-131) from the same kind of log. The
agent's own write-up gave `mfm_read` clean at 23:44 and the model green
at 23:46 (23:39 for `mfm_write`); its log says 23:47 and 23:38, and the
table uses the log.

The two EPC Gen2 rows (2026-11-25, inside the 161) were added by hand on
2026-11-25 (W-133) the same way. The log entry written at 02:02 gives
`gen2_tag`'s first line as "~01:50" and `--strict` clean as "~01:58";
the agent's later summary and write-up say 01:49 and 01:58, and the
write-up gives the model green at 02:04, which no log line carries. The
table uses the log: "about 01:50", "about 01:58", first model tests at
02:02 (the entry that records them), and about 17 minutes to green.
Where the time sits past 200 characters of a log entry, the line is
quoted with "..." for the part left out.

The two IEEE 802.15.4 rows and the two RDS rows (2026-11-26, inside the
165) were added by hand on 2026-11-26/27 (W-136) the same way. The
802.15.4 log has a line for every time in its rows. The RDS log gives
most times with "~", so the table says "about". `rds_dec` was shipped
in a second, 256-word version: the log carries the first version's
times (first line, clean, model and RTL green at 20:29), and the second
version's model green (20:39) and RTL green (20:41) are only in the
agent's summary at the end of the same file (the RTL log file
`win/W-135/rtl.log` was last written at 20:41). The RDS log also puts
the line "~20:30 ET: RTL run started" before the line "20:29 ET: v1
(294 words) RTL 3/3 PASS"; the table uses 20:29, the time on the result.
The summary gives `rds_enc` green on the model at "~20:18"; the log
says "~20:20", and the table uses the log.

The two NFC-A rows (2026-11-26/27, inside the 167) were added by hand on
2026-11-27 (W-138) the same way. The log has a line for every time in
the rows. Both programs first passed on the RTL at 23:55; the reader's
detector was then changed from counting edges to counting high runs and
the card's reply lag from 8 to 11 clocks (23:58), and the shipped
programs passed on the RTL at 00:01. The table gives both times. The
agent's write-up says "about 40 minutes" for the pair; that is its
estimate, and the table uses the log.

Log lines are cut at 200 characters. Paths are relative to
`.loom_agent_scratch/`.

| Program | Date | Time | Log | Line |
|---|---|---|---|---|
| `ir_nec_tx` | 2026-10-11 | 11:58 | `fw6_ir/PROGRESS.md` | - 2026-10-11 11:58 EDT: coordinator: max ~120 lines per tool call, write programs in chunks. N2 started: firmware/ir_nec_tx.loom header + constants written (chunk 1). Next: start/idle/frame setup (chu |
| `ir_nec_tx` | 2026-10-11 | 12:04 | `fw6_ir/PROGRESS.md` | - 2026-10-11 12:04 EDT: ir_nec_tx.loom chunks 2-4 written (start/idle/frame setup, bits + burst subroutine, gap/chain/repeat). Assembles --strict, no diagnostic: 71 words, 19 pairs, worst slack 8 cloc |
| `ir_nec_tx` | 2026-10-11 | 13:02 | `fw6_ir/PROGRESS.md` | green RTL 13:02; RX first line 12:06, clean 12:12, green model 12:47, |
| `ir_nec_rx` | 2026-10-11 | 12:06 | `fw6_ir/PROGRESS.md` | green RTL 13:02; RX first line 12:06, clean 12:12, green model 12:47, |
| `ir_nec_rx` | 2026-10-11 | 12:12 | `fw6_ir/PROGRESS.md` | - 2026-10-11 12:12 EDT: ir_nec_rx.loom written in chunks (first version 140 words, over the quarter; restructured around filtered-wait subroutines wlow/whigh that also restart the tick grid on each co |
| `ir_nec_rx` | 2026-10-11 | 13:02 | `fw6_ir/PROGRESS.md` | green RTL 13:02; RX first line 12:06, clean 12:12, green model 12:47, |
| `onewire_master` | 2026-10-11 | 11:47 | `fw6_ow/PROGRESS.md` | \| onewire_master.loom \| 11:47 \| 11:53 (157 words, 18 pairs, worst slack 288 clocks) \| 12:55 (model 24/24 at 12:40, the three edited tests again at 12:55; RTL 4/4 at 12:54) \| |
| `onewire_master` | 2026-10-11 | 11:53 | `fw6_ow/PROGRESS.md` | \| onewire_master.loom \| 11:47 \| 11:53 (157 words, 18 pairs, worst slack 288 clocks) \| 12:55 (model 24/24 at 12:40, the three edited tests again at 12:55; RTL 4/4 at 12:54) \| |
| `onewire_master` | 2026-10-11 | 12:55 | `fw6_ow/PROGRESS.md` | \| onewire_master.loom \| 11:47 \| 11:53 (157 words, 18 pairs, worst slack 288 clocks) \| 12:55 (model 24/24 at 12:40, the three edited tests again at 12:55; RTL 4/4 at 12:54) \| |
| `onewire_device` | 2026-10-11 | 12:11 | `fw6_ow/PROGRESS.md` | \| onewire_device.loom \| 12:11 \| 12:13 (157 words incl. 8 data, 4 pairs, worst slack 1446 clocks) \| 12:55 (same runs) \| |
| `onewire_device` | 2026-10-11 | 12:13 | `fw6_ow/PROGRESS.md` | \| onewire_device.loom \| 12:11 \| 12:13 (157 words incl. 8 data, 4 pairs, worst slack 1446 clocks) \| 12:55 (same runs) \| |
| `onewire_device` | 2026-10-11 | 12:55 | `fw6_ow/PROGRESS.md` | \| onewire_device.loom \| 12:11 \| 12:13 (157 words incl. 8 data, 4 pairs, worst slack 1446 clocks) \| 12:55 (same runs) \| |
| `lin_master` | 2026-10-11 | 11:59 | `fw6_lin/PROGRESS.md` | \| lin_master.loom \| 11:59 (10-11) \| 12:28 (10-11) \| 10-12 23:41 (RTL 6/6 at 10-11 13:09; model 30/30 re-run on final sources 10-12 23:41) \| |
| `lin_master` | 2026-10-11 | 12:28 | `fw6_lin/PROGRESS.md` | \| lin_master.loom \| 11:59 (10-11) \| 12:28 (10-11) \| 10-12 23:41 (RTL 6/6 at 10-11 13:09; model 30/30 re-run on final sources 10-12 23:41) \| |
| `lin_master` | 2026-10-11 | 13:09 | `fw6_lin/PROGRESS.md` | \| lin_master.loom \| 11:59 (10-11) \| 12:28 (10-11) \| 10-12 23:41 (RTL 6/6 at 10-11 13:09; model 30/30 re-run on final sources 10-12 23:41) \| |
| `lin_slave` | 2026-10-11 | 12:40 | `fw6_lin/PROGRESS.md` | \| lin_slave.loom \| 12:40 (10-11) \| 12:44 (10-11) \| 10-12 23:41 (same runs) \| |
| `lin_slave` | 2026-10-11 | 12:44 | `fw6_lin/PROGRESS.md` | \| lin_slave.loom \| 12:40 (10-11) \| 12:44 (10-11) \| 10-12 23:41 (same runs) \| |
| `lin_slave` | 2026-10-11 | 13:09 | `fw6_lin/PROGRESS.md` | \| lin_master.loom \| 11:59 (10-11) \| 12:28 (10-11) \| 10-12 23:41 (RTL 6/6 at 10-11 13:09; model 30/30 re-run on final sources 10-12 23:41) \| |
| `hdlc_loopback` | 2026-10-11 | 12:16 | `fw6_hdlc/PROGRESS.md` | \| hdlc_loopback \| 12:16 \| 12:35 (both threads) \| 13:09 (model 13:08, RTL 13:09) \| |
| `hdlc_loopback` | 2026-10-11 | 12:35 | `fw6_hdlc/PROGRESS.md` | \| hdlc_loopback \| 12:16 \| 12:35 (both threads) \| 13:09 (model 13:08, RTL 13:09) \| |
| `hdlc_loopback` | 2026-10-11 | 13:09 | `fw6_hdlc/PROGRESS.md` | \| hdlc_loopback \| 12:16 \| 12:35 (both threads) \| 13:09 (model 13:08, RTL 13:09) \| |
| `wiegand_reader` | 2026-10-28 | 23:15 | `fw7_wieg/PROGRESS.md` | - reader: first line 23:15, assembled clean 23:18 (107 words, 37 pairs, worst slack 4 at .tick 100), green both backends 23:34 |
| `wiegand_reader` | 2026-10-28 | 23:18 | `fw7_wieg/PROGRESS.md` | - reader: first line 23:15, assembled clean 23:18 (107 words, 37 pairs, worst slack 4 at .tick 100), green both backends 23:34 |
| `wiegand_reader` | 2026-10-28 | 23:34 | `fw7_wieg/PROGRESS.md` | - reader: first line 23:15, assembled clean 23:18 (107 words, 37 pairs, worst slack 4 at .tick 100), green both backends 23:34 |
| `wiegand_panel` | 2026-10-28 | 23:19 | `fw7_wieg/PROGRESS.md` | - panel: first line 23:19, assembled clean 23:21 (109 words, no deadline pairs by design), green both backends 23:34 |
| `wiegand_panel` | 2026-10-28 | 23:21 | `fw7_wieg/PROGRESS.md` | - panel: first line 23:19, assembled clean 23:21 (109 words, no deadline pairs by design), green both backends 23:34 |
| `wiegand_panel` | 2026-10-28 | 23:34 | `fw7_wieg/PROGRESS.md` | - reader: first line 23:15, assembled clean 23:18 (107 words, 37 pairs, worst slack 4 at .tick 100), green both backends 23:34 |
| `dmx_controller` | 2026-10-28 | 23:19 | `fw7_dmx/PROGRESS.md` | \| dmx_controller \| 2026-10-28 23:19 \| 2026-10-28 23:23 \| 2026-10-28 23:40 \| |
| `dmx_controller` | 2026-10-28 | 23:23 | `fw7_dmx/PROGRESS.md` | \| dmx_controller \| 2026-10-28 23:19 \| 2026-10-28 23:23 \| 2026-10-28 23:40 \| |
| `dmx_controller` | 2026-10-28 | 23:40 | `fw7_dmx/PROGRESS.md` | \| dmx_controller \| 2026-10-28 23:19 \| 2026-10-28 23:23 \| 2026-10-28 23:40 \| |
| `dmx_fixture` | 2026-10-28 | 23:24 | `fw7_dmx/PROGRESS.md` | \| dmx_fixture \| 2026-10-28 23:24 \| 2026-10-28 23:28 \| 2026-10-28 23:40 \| |
| `dmx_fixture` | 2026-10-28 | 23:28 | `fw7_dmx/PROGRESS.md` | \| dmx_fixture \| 2026-10-28 23:24 \| 2026-10-28 23:28 \| 2026-10-28 23:40 \| |
| `dmx_fixture` | 2026-10-28 | 23:40 | `fw7_dmx/PROGRESS.md` | \| dmx_fixture \| 2026-10-28 23:24 \| 2026-10-28 23:28 \| 2026-10-28 23:40 \| |
| `dshot_tx` | 2026-10-28 | 23:22 | `fw7_dshot/PROGRESS.md` | - dshot_tx: first line 23:22, assembled clean 23:24 (loop reworked 23:28); green on the model 23:33. |
| `dshot_tx` | 2026-10-28 | 23:24 | `fw7_dshot/PROGRESS.md` | - dshot_tx: first line 23:22, assembled clean 23:24 (loop reworked 23:28); green on the model 23:33. |
| `dshot_tx` | 2026-10-28 | 23:45 | `fw7_dshot/PROGRESS.md` | clean 23:24, model green 23:33, RTL green 23:45; dshot_bidir first line |
| `dshot_bidir` | 2026-10-28 | 23:25 | `fw7_dshot/PROGRESS.md` | - dshot_bidir: first line 23:25, assembled clean 23:27 (final 23:39); green on the model 23:39. |
| `dshot_bidir` | 2026-10-28 | 23:27 | `fw7_dshot/PROGRESS.md` | - dshot_bidir: first line 23:25, assembled clean 23:27 (final 23:39); green on the model 23:39. |
| `dshot_bidir` | 2026-10-28 | 23:45 | `fw7_dshot/PROGRESS.md` | clean 23:24, model green 23:33, RTL green 23:45; dshot_bidir first line |
| `sent_tx` | 2026-11-02 | 23:20 | `win/W-001/PROGRESS.md` | \| sent_tx \| 23:20 \| 23:26 \| 23:46 (model 23:41) \| |
| `sent_tx` | 2026-11-02 | 23:26 | `win/W-001/PROGRESS.md` | \| sent_tx \| 23:20 \| 23:26 \| 23:46 (model 23:41) \| |
| `sent_tx` | 2026-11-02 | 23:46 | `win/W-001/PROGRESS.md` | \| sent_tx \| 23:20 \| 23:26 \| 23:46 (model 23:41) \| |
| `sent_rx` | 2026-11-02 | 23:29 | `win/W-001/PROGRESS.md` | \| sent_rx \| 23:29 \| 23:33 \| 23:46 (model 23:41) \| |
| `sent_rx` | 2026-11-02 | 23:33 | `win/W-001/PROGRESS.md` | \| sent_rx \| 23:29 \| 23:33 \| 23:46 (model 23:41) \| |
| `sent_rx` | 2026-11-02 | 23:46 | `win/W-001/PROGRESS.md` | \| sent_rx \| 23:29 \| 23:33 \| 23:46 (model 23:41) \| |
| `bridge_uart_dmx` | 2026-11-02 | 23:27 | `win/W-009/PROGRESS.md` | - 2026-11-02 23:27 X2 done: design note below, `check_triple.py` (420 |
| `bridge_uart_dmx` | 2026-11-02 | 23:29 | `win/W-009/PROGRESS.md` | - 2026-11-02 23:29 X3 done: `firmware/bridge_uart_dmx.loom` (first line |
| `bridge_uart_dmx` | 2026-11-02 | 23:50 | `win/W-009/PROGRESS.md` | - 2026-11-02 23:50 RTL module green: TESTS=2 PASS=2 FAIL=0, 288 s of |
| `dali_controller` | 2026-11-02 | 23:25 | `win/W-002/PROGRESS.md` | \| dali_controller \| 23:25 \| 23:27 \| 23:45 (model 23:38, RTL 23:45) \| |
| `dali_controller` | 2026-11-02 | 23:27 | `win/W-002/PROGRESS.md` | \| dali_controller \| 23:25 \| 23:27 \| 23:45 (model 23:38, RTL 23:45) \| |
| `dali_controller` | 2026-11-02 | 23:45 | `win/W-002/PROGRESS.md` | \| dali_controller \| 23:25 \| 23:27 \| 23:45 (model 23:38, RTL 23:45) \| |
| `dali_gear` | 2026-11-02 | 23:28 | `win/W-002/PROGRESS.md` | \| dali_gear \| 23:28 \| 23:29 \| 23:45 (model 23:39, RTL 23:45) \| |
| `dali_gear` | 2026-11-02 | 23:29 | `win/W-002/PROGRESS.md` | \| dali_gear \| 23:28 \| 23:29 \| 23:45 (model 23:39, RTL 23:45) \| |
| `dali_gear` | 2026-11-02 | 23:45 | `win/W-002/PROGRESS.md` | \| dali_gear \| 23:28 \| 23:29 \| 23:45 (model 23:39, RTL 23:45) \| |
| `dcc_station` | 2026-11-02 | 23:23 | `win/W-003/PROGRESS.md` | \| dcc_station \| 2026-11-02 23:23 \| 2026-11-02 23:24 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `dcc_station` | 2026-11-02 | 23:24 | `win/W-003/PROGRESS.md` | \| dcc_station \| 2026-11-02 23:23 \| 2026-11-02 23:24 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `dcc_station` | 2026-11-02 | 00:10 | `win/W-003/PROGRESS.md` | \| dcc_station \| 2026-11-02 23:23 \| 2026-11-02 23:24 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `dcc_decoder` | 2026-11-02 | 23:25 | `win/W-003/PROGRESS.md` | \| dcc_decoder \| 2026-11-02 23:25 \| 2026-11-02 23:28 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `dcc_decoder` | 2026-11-02 | 23:28 | `win/W-003/PROGRESS.md` | \| dcc_decoder \| 2026-11-02 23:25 \| 2026-11-02 23:28 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `dcc_decoder` | 2026-11-02 | 00:10 | `win/W-003/PROGRESS.md` | \| dcc_decoder \| 2026-11-02 23:25 \| 2026-11-02 23:28 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `ir_rc_tx` | 2026-11-02 | 23:20 | `win/W-004/PROGRESS.md` | \| ir_rc_tx \| 23:20 \| 23:24 \| 00:02 (model 23:58, RTL 00:02) \| |
| `ir_rc_tx` | 2026-11-02 | 23:24 | `win/W-004/PROGRESS.md` | \| ir_rc_tx \| 23:20 \| 23:24 \| 00:02 (model 23:58, RTL 00:02) \| |
| `ir_rc_tx` | 2026-11-02 | 00:02 | `win/W-004/PROGRESS.md` | \| ir_rc_tx \| 23:20 \| 23:24 \| 00:02 (model 23:58, RTL 00:02) \| |
| `ir_rc_rx` | 2026-11-02 | 23:27 | `win/W-004/PROGRESS.md` | \| ir_rc_rx \| 23:27 \| 23:34 \| 00:02 (model 23:58, RTL 00:02) \| |
| `ir_rc_rx` | 2026-11-02 | 23:34 | `win/W-004/PROGRESS.md` | \| ir_rc_rx \| 23:27 \| 23:34 \| 00:02 (model 23:58, RTL 00:02) \| |
| `ir_rc_rx` | 2026-11-02 | 00:02 | `win/W-004/PROGRESS.md` | \| ir_rc_rx \| 23:27 \| 23:34 \| 00:02 (model 23:58, RTL 00:02) \| |
| `hot_swap_dshot` | 2026-11-03 | 00:47 | `win/W-030/PROGRESS.md` | 8 clocks, 0 errors 0 warnings. (00:47 first line written; 00:48 clean) |
| `hot_swap_dshot` | 2026-11-03 | 00:48 | `win/W-030/PROGRESS.md` | - [x] X3 Sources, `--strict`, word map (00:48) |
| `hot_swap_dshot` | 2026-11-03 | 01:00 | `win/W-030/PROGRESS.md` | PASS 103 s wall, 5.02 ms sim = 251k clocks, 01:00) |
| `modbus_server` | 2026-11-03 | 00:47 | `win/W-005/PROGRESS.md` | \| modbus_server \| 2026-11-03 00:47 \| 2026-11-03 00:55 \| 2026-11-03 01:27 (model 01:07, RTL 01:27) \| |
| `modbus_server` | 2026-11-03 | 00:55 | `win/W-005/PROGRESS.md` | \| modbus_server \| 2026-11-03 00:47 \| 2026-11-03 00:55 \| 2026-11-03 01:27 (model 01:07, RTL 01:27) \| |
| `modbus_server` | 2026-11-03 | 01:27 | `win/W-005/PROGRESS.md` | \| modbus_server \| 2026-11-03 00:47 \| 2026-11-03 00:55 \| 2026-11-03 01:27 (model 01:07, RTL 01:27) \| |
| `modbus_client` | 2026-11-03 | 00:58 | `win/W-005/PROGRESS.md` | \| modbus_client \| 2026-11-03 00:58 \| 2026-11-03 01:00 \| 2026-11-03 01:27 (model 01:14, RTL 01:27) \| |
| `modbus_client` | 2026-11-03 | 01:00 | `win/W-005/PROGRESS.md` | \| modbus_client \| 2026-11-03 00:58 \| 2026-11-03 01:00 \| 2026-11-03 01:27 (model 01:14, RTL 01:27) \| |
| `modbus_client` | 2026-11-03 | 01:27 | `win/W-005/PROGRESS.md` | \| modbus_client \| 2026-11-03 00:58 \| 2026-11-03 01:00 \| 2026-11-03 01:27 (model 01:14, RTL 01:27) \| |
| `sdi12_recorder` | 2026-11-03 | 00:45 | `win/W-006/PROGRESS.md` | \| sdi12_recorder \| 2026-11-03 00:45 \| 2026-11-03 00:54 (WAKE change 01:45, clean) \| model 01:47, RTL 01:52 \| |
| `sdi12_recorder` | 2026-11-03 | 00:54 | `win/W-006/PROGRESS.md` | \| sdi12_recorder \| 2026-11-03 00:45 \| 2026-11-03 00:54 (WAKE change 01:45, clean) \| model 01:47, RTL 01:52 \| |
| `sdi12_recorder` | 2026-11-03 | 01:52 | `win/W-006/PROGRESS.md` | \| sdi12_recorder \| 2026-11-03 00:45 \| 2026-11-03 00:54 (WAKE change 01:45, clean) \| model 01:47, RTL 01:52 \| |
| `sdi12_sensor` | 2026-11-03 | 00:55 | `win/W-006/PROGRESS.md` | \| sdi12_sensor \| 2026-11-03 00:55 \| 2026-11-03 00:57 \| model 01:47, RTL 01:52 \| |
| `sdi12_sensor` | 2026-11-03 | 00:57 | `win/W-006/PROGRESS.md` | \| sdi12_sensor \| 2026-11-03 00:55 \| 2026-11-03 00:57 \| model 01:47, RTL 01:52 \| |
| `sdi12_sensor` | 2026-11-03 | 01:52 | `win/W-006/PROGRESS.md` | \| sdi12_sensor \| 2026-11-03 00:55 \| 2026-11-03 00:57 \| model 01:47, RTL 01:52 \| |
| `quad_decoder` | 2026-11-03 | 01:08 | `win/W-007/PROGRESS.md` | \| quad_decoder \| 01:08 \| 01:12 \| 01:43 (model 01:24) \| |
| `quad_decoder` | 2026-11-03 | 01:12 | `win/W-007/PROGRESS.md` | \| quad_decoder \| 01:08 \| 01:12 \| 01:43 (model 01:24) \| |
| `quad_decoder` | 2026-11-03 | 01:43 | `win/W-007/PROGRESS.md` | \| quad_decoder \| 01:08 \| 01:12 \| 01:43 (model 01:24) \| |
| `quad_generator` | 2026-11-03 | 01:14 | `win/W-007/PROGRESS.md` | \| quad_generator \| 01:14 \| 01:16 (SETD 2 fix 01:38) \| 01:43 (model 01:38) \| |
| `quad_generator` | 2026-11-03 | 01:16 | `win/W-007/PROGRESS.md` | \| quad_generator \| 01:14 \| 01:16 (SETD 2 fix 01:38) \| 01:43 (model 01:38) \| |
| `quad_generator` | 2026-11-03 | 01:43 | `win/W-007/PROGRESS.md` | \| quad_generator \| 01:14 \| 01:16 (SETD 2 fix 01:38) \| 01:43 (model 01:38) \| |
| `mdio_manager` | 2026-11-03 | 01:10 | `win/W-033/PROGRESS.md` | \| mdio_manager \| 01:10 \| 01:12 (final 66 words 01:37) \| 01:42 \| |
| `mdio_manager` | 2026-11-03 | 01:12 | `win/W-033/PROGRESS.md` | \| mdio_manager \| 01:10 \| 01:12 (final 66 words 01:37) \| 01:42 \| |
| `mdio_manager` | 2026-11-03 | 01:42 | `win/W-033/PROGRESS.md` | \| mdio_manager \| 01:10 \| 01:12 (final 66 words 01:37) \| 01:42 \| |
| `mdio_phy` | 2026-11-03 | 01:16 | `win/W-033/PROGRESS.md` | \| mdio_phy \| 01:16 \| 01:22 (final 123+32 words 01:37) \| 01:42 \| |
| `mdio_phy` | 2026-11-03 | 01:22 | `win/W-033/PROGRESS.md` | \| mdio_phy \| 01:16 \| 01:22 (final 123+32 words 01:37) \| 01:42 \| |
| `mdio_phy` | 2026-11-03 | 01:42 | `win/W-033/PROGRESS.md` | \| mdio_phy \| 01:16 \| 01:22 (final 123+32 words 01:37) \| 01:42 \| |
| `i2s_tx` | 2026-11-03 | 02:39 | `win/W-008/PROGRESS.md` | - 02:39 i2s_tx.loom first line written; 02:41 assembled clean with |
| `i2s_tx` | 2026-11-03 | 02:41 | `win/W-008/PROGRESS.md` | - 02:39 i2s_tx.loom first line written; 02:41 assembled clean with |
| `i2s_tx` | 2026-11-03 | 02:55 | `win/W-008/PROGRESS.md` | - 02:52-02:55 RTL (v1 of i2s_tx): 6 of 6 pass, 122 s, 5.63 ms simulated |
| `pdm_rx` | 2026-11-03 | 02:42 | `win/W-008/PROGRESS.md` | - 02:42 pdm_rx.loom first line written; 02:44 assembled clean with |
| `pdm_rx` | 2026-11-03 | 02:44 | `win/W-008/PROGRESS.md` | - 02:42 pdm_rx.loom first line written; 02:44 assembled clean with |
| `pdm_rx` | 2026-11-03 | 02:55 | `win/W-008/PROGRESS.md` | 02:55-02:57 (v2), green on both backends 02:59. pdm_rx first line 02:42, |
| `bridge_wiegand_uart` | 2026-11-03 | 02:37 | `win/W-010/PROGRESS.md` | - 2026-11-03 02:43 X3: firmware/bridge_wiegand_uart.loom assembles --strict, no diagnostic (first line written 02:37, clean 02:43). Thread 0 122 words (no WAITD pairs, timeouts only, as wiegand_panel) |
| `bridge_wiegand_uart` | 2026-11-03 | 02:43 | `win/W-010/PROGRESS.md` | - 2026-11-03 02:43 X3: firmware/bridge_wiegand_uart.loom assembles --strict, no diagnostic (first line written 02:37, clean 02:43). Thread 0 122 words (no WAITD pairs, timeouts only, as wiegand_panel) |
| `bridge_wiegand_uart` | 2026-11-03 | 02:54 | `win/W-010/PROGRESS.md` | - 2026-11-03 02:54 X4 done: RTL green, 2 of 2 (test_bridge_sends_26_and_34_bit_cards_as_lines 3.66 ms sim = 183 k clocks, 100 s; test_bridge_threads_do_not_disturb_each_other 6.89 ms = 345 k clocks, 1 |
| `bridge_ir_ws2812` | 2026-11-03 | 03:54 | `win/W-011/PROGRESS.md` | - 2026-11-03 03:56 X3 done. firmware/bridge_ir_ws2812.loom (first line 03:54, assembled clean --strict 03:56): thread 1 49 pairs, 0 unbounded, 0 infeasible, worst slack 8 clocks; thread 0 no WAITD pai |
| `bridge_ir_ws2812` | 2026-11-03 | 03:56 | `win/W-011/PROGRESS.md` | - 2026-11-03 03:56 X3 done. firmware/bridge_ir_ws2812.loom (first line 03:54, assembled clean --strict 03:56): thread 1 49 pairs, 0 unbounded, 0 infeasible, worst slack 8 clocks; thread 0 no WAITD pai |
| `bridge_ir_ws2812` | 2026-11-03 | 04:15 | `win/W-011/PROGRESS.md` | - 2026-11-03 04:16 RTL: TESTS=2 PASS=2 (frame+repeat 7.24 ms sim / 168 s; edges same with/without IR 10.03 ms / 233 s; 863 k clocks in all, about 12 % over the 770 k guide; the edge test's two 150 k-c |
| `bridge_dshot_uart` | 2026-11-04 | 00:47 | `win/W-012/PROGRESS.md` | - 2026-11-04 00:47 ET: program first line written. |
| `bridge_dshot_uart` | 2026-11-04 | 00:50 | `win/W-012/PROGRESS.md` | - 2026-11-04 00:50 ET: X2 done, assembled `--strict` clean: 279 words, |
| `bridge_dshot_uart` | 2026-11-04 | 01:06 | `win/W-012/PROGRESS.md` | - 2026-11-04 01:06 ET: RTL (Icarus/cocotb), module only: TESTS=3 PASS=3 |
| `arinc429_tx` | 2026-11-04 | 00:51 | `win/W-038/PROGRESS.md` | \| arinc429_tx \| 2026-11-04 00:51 \| 2026-11-04 00:53 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `arinc429_tx` | 2026-11-04 | 00:53 | `win/W-038/PROGRESS.md` | \| arinc429_tx \| 2026-11-04 00:51 \| 2026-11-04 00:53 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `arinc429_tx` | 2026-11-04 | 01:07 | `win/W-038/PROGRESS.md` | \| arinc429_tx \| 2026-11-04 00:51 \| 2026-11-04 00:53 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `arinc429_rx` | 2026-11-04 | 00:55 | `win/W-038/PROGRESS.md` | \| arinc429_rx \| 2026-11-04 00:55 \| 2026-11-04 00:55 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `arinc429_rx` | 2026-11-04 | 00:55 | `win/W-038/PROGRESS.md` | \| arinc429_rx \| 2026-11-04 00:55 \| 2026-11-04 00:55 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `arinc429_rx` | 2026-11-04 | 01:07 | `win/W-038/PROGRESS.md` | \| arinc429_rx \| 2026-11-04 00:55 \| 2026-11-04 00:55 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `mil1553_bc` | 2026-11-04 | 01:01 | `win/W-039/PROGRESS.md` | - 2026-11-04 01:01 mil1553_bc.loom first line written. |
| `mil1553_bc` | 2026-11-04 | 01:03 | `win/W-039/PROGRESS.md` | - 2026-11-04 01:03 X2 done: mil1553_bc.loom assembles --strict clean, 216 |
| `mil1553_bc` | 2026-11-04 | 23:25 | `win/W-039/PROGRESS.md` | - 2026-11-04 23:25 session 2. WSL answers again. One test bug fixed (the |
| `mil1553_rt` | 2026-11-04 | 01:04 | `win/W-039/PROGRESS.md` | - 2026-11-04 01:04 mil1553_rt.loom first line written. |
| `mil1553_rt` | 2026-11-04 | 01:06 | `win/W-039/PROGRESS.md` | - 2026-11-04 01:06 X3 done (assembly): mil1553_rt.loom --strict clean, 287 |
| `mil1553_rt` | 2026-11-04 | 23:25 | `win/W-039/PROGRESS.md` | - 2026-11-04 23:25 session 2. WSL answers again. One test bug fixed (the |
| `biss_master` | 2026-11-04 | 00:57 | `win/W-040/PROGRESS.md` | \| biss_master \| 00:57 (11-04) \| 01:00 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `biss_master` | 2026-11-04 | 01:00 | `win/W-040/PROGRESS.md` | \| biss_master \| 00:57 (11-04) \| 01:00 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `biss_master` | 2026-11-04 | 23:14 | `win/W-040/PROGRESS.md` | \| biss_master \| 00:57 (11-04) \| 01:00 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `biss_slave` | 2026-11-04 | 01:01 | `win/W-040/PROGRESS.md` | \| biss_slave \| 01:01 (11-04) \| 01:04 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `biss_slave` | 2026-11-04 | 01:04 | `win/W-040/PROGRESS.md` | \| biss_slave \| 01:01 (11-04) \| 01:04 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `biss_slave` | 2026-11-04 | 23:14 | `win/W-040/PROGRESS.md` | \| biss_slave \| 01:01 (11-04) \| 01:04 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `sbus_rx` | 2026-11-04 | 00:57 | `win/W-041/PROGRESS.md` | - sbus_rx: 00:57 / 00:59 / 23:23 |
| `sbus_rx` | 2026-11-04 | 00:59 | `win/W-041/PROGRESS.md` | - sbus_rx: 00:57 / 00:59 / 23:23 |
| `sbus_rx` | 2026-11-04 | 01:12 | `win/W-041/PROGRESS.md` | - 2026-11-04 05:11 the background pytest (holds_the_servos, full_rate, assemble) started 01:12 produced no output; at 05:11 every wsl call fails with 'Catastrophic failure Wsl/Service/E_UNEXPECTED' (t |
| `sbus_tx` | 2026-11-04 | 00:59 | `win/W-041/PROGRESS.md` | - sbus_tx: 00:59 / 01:00 / 23:23 |
| `sbus_tx` | 2026-11-04 | 01:00 | `win/W-041/PROGRESS.md` | - sbus_tx: 00:59 / 01:00 / 23:23 |
| `sbus_tx` | 2026-11-04 | 01:12 | `win/W-041/PROGRESS.md` | - 2026-11-04 05:11 the background pytest (holds_the_servos, full_rate, assemble) started 01:12 produced no output; at 05:11 every wsl call fails with 'Catastrophic failure Wsl/Service/E_UNEXPECTED' (t |
| `bridge_sbus_servo` | 2026-11-04 | 01:01 | `win/W-041/PROGRESS.md` | - bridge_sbus_servo: 01:01 / 01:03 / 23:23 |
| `bridge_sbus_servo` | 2026-11-04 | 01:03 | `win/W-041/PROGRESS.md` | - bridge_sbus_servo: 01:01 / 01:03 / 23:23 |
| `bridge_sbus_servo` | 2026-11-04 | 01:12 | `win/W-041/PROGRESS.md` | Late edits not yet re-run: bridge_sbus_servo.loom header comment wording only (no code change since its tests passed at 01:12). |
| `dht22_host` | 2026-11-04 | 00:52 | `win/W-042/PROGRESS.md` | \| dht22_host \| 2026-11-04 00:52 \| 2026-11-04 00:53 \| model 01:05, RTL 01:11 \| |
| `dht22_host` | 2026-11-04 | 00:53 | `win/W-042/PROGRESS.md` | \| dht22_host \| 2026-11-04 00:52 \| 2026-11-04 00:53 \| model 01:05, RTL 01:11 \| |
| `dht22_host` | 2026-11-04 | 01:11 | `win/W-042/PROGRESS.md` | \| dht22_host \| 2026-11-04 00:52 \| 2026-11-04 00:53 \| model 01:05, RTL 01:11 \| |
| `dht22_sensor` | 2026-11-04 | 00:53 | `win/W-042/PROGRESS.md` | \| dht22_sensor \| 2026-11-04 00:53 \| 2026-11-04 00:54 \| model 01:05, RTL 01:08 \| |
| `dht22_sensor` | 2026-11-04 | 00:54 | `win/W-042/PROGRESS.md` | \| dht22_sensor \| 2026-11-04 00:53 \| 2026-11-04 00:54 \| model 01:05, RTL 01:08 \| |
| `dht22_sensor` | 2026-11-04 | 01:08 | `win/W-042/PROGRESS.md` | \| dht22_sensor \| 2026-11-04 00:53 \| 2026-11-04 00:54 \| model 01:05, RTL 01:08 \| |
| `hx711_host` | 2026-11-05 | 01:27 | `win/W-046/PROGRESS.md` | \| hx711_host \| 2026-11-05 01:27 \| 2026-11-05 01:28 \| 2026-11-05 01:59 \| |
| `hx711_host` | 2026-11-05 | 01:28 | `win/W-046/PROGRESS.md` | \| hx711_host \| 2026-11-05 01:27 \| 2026-11-05 01:28 \| 2026-11-05 01:59 \| |
| `hx711_host` | 2026-11-05 | 01:59 | `win/W-046/PROGRESS.md` | \| hx711_host \| 2026-11-05 01:27 \| 2026-11-05 01:28 \| 2026-11-05 01:59 \| |
| `hx711_device` | 2026-11-05 | 01:28 | `win/W-046/PROGRESS.md` | \| hx711_device \| 2026-11-05 01:28 \| 2026-11-05 01:29 (rewritten tail: 01:45) \| 2026-11-05 01:59 \| |
| `hx711_device` | 2026-11-05 | 01:29 | `win/W-046/PROGRESS.md` | \| hx711_device \| 2026-11-05 01:28 \| 2026-11-05 01:29 (rewritten tail: 01:45) \| 2026-11-05 01:59 \| |
| `hx711_device` | 2026-11-05 | 01:59 | `win/W-046/PROGRESS.md` | \| hx711_device \| 2026-11-05 01:28 \| 2026-11-05 01:29 (rewritten tail: 01:45) \| 2026-11-05 01:59 \| |
| `tm1637_controller` | 2026-11-05 | 01:22 | `win/W-047/PROGRESS.md` | - tm1637_controller: first line 01:22, assembled clean 01:27, green on both backends: 01:54 |
| `tm1637_controller` | 2026-11-05 | 01:27 | `win/W-047/PROGRESS.md` | - tm1637_controller: first line 01:22, assembled clean 01:27, green on both backends: 01:54 |
| `tm1637_controller` | 2026-11-05 | 01:54 | `win/W-047/PROGRESS.md` | - tm1637_controller: first line 01:22, assembled clean 01:27, green on both backends: 01:54 |
| `tm1637_device` | 2026-11-05 | 01:28 | `win/W-047/PROGRESS.md` | - tm1637_device: first line 01:28, assembled clean 01:31, green on both backends: 01:54 (first version 01:31; reworked report 01:47) |
| `tm1637_device` | 2026-11-05 | 01:31 | `win/W-047/PROGRESS.md` | - tm1637_device: first line 01:28, assembled clean 01:31, green on both backends: 01:54 (first version 01:31; reworked report 01:47) |
| `tm1637_device` | 2026-11-05 | 01:54 | `win/W-047/PROGRESS.md` | - tm1637_device: first line 01:28, assembled clean 01:31, green on both backends: 01:54 (first version 01:31; reworked report 01:47) |
| `ir_sirc_tx` | 2026-11-05 | 01:21 | `win/W-045/PROGRESS.md` | \| ir_sirc_tx \| 01:21 \| 01:25 (76 words, 10 pairs, worst slack 8) \| 01:37 \| |
| `ir_sirc_tx` | 2026-11-05 | 01:25 | `win/W-045/PROGRESS.md` | \| ir_sirc_tx \| 01:21 \| 01:25 (76 words, 10 pairs, worst slack 8) \| 01:37 \| |
| `ir_sirc_tx` | 2026-11-05 | 01:37 | `win/W-045/PROGRESS.md` | \| ir_sirc_tx \| 01:21 \| 01:25 (76 words, 10 pairs, worst slack 8) \| 01:37 \| |
| `ir_sirc_rx` | 2026-11-05 | 01:26 | `win/W-045/PROGRESS.md` | \| ir_sirc_rx \| 01:26 \| 01:28 (109 words, no pairs) \| 01:37 \| |
| `ir_sirc_rx` | 2026-11-05 | 01:28 | `win/W-045/PROGRESS.md` | \| ir_sirc_rx \| 01:26 \| 01:28 (109 words, no pairs) \| 01:37 \| |
| `ir_sirc_rx` | 2026-11-05 | 01:37 | `win/W-045/PROGRESS.md` | \| ir_sirc_rx \| 01:26 \| 01:28 (109 words, no pairs) \| 01:37 \| |
| `knx_device` | 2026-11-05 | 01:21 | `win/W-048/PROGRESS.md` | - knx_device.loom: first line 2026-11-05 01:21, assembled clean 01:32 (final form 02:02 after the pulse-width fix), green on both backends 02:11 (model 02:05, RTL 02:11) |
| `knx_device` | 2026-11-05 | 01:32 | `win/W-048/PROGRESS.md` | - knx_device.loom: first line 2026-11-05 01:21, assembled clean 01:32 (final form 02:02 after the pulse-width fix), green on both backends 02:11 (model 02:05, RTL 02:11) |
| `knx_device` | 2026-11-05 | 02:11 | `win/W-048/PROGRESS.md` | - knx_device.loom: first line 2026-11-05 01:21, assembled clean 01:32 (final form 02:02 after the pulse-width fix), green on both backends 02:11 (model 02:05, RTL 02:11) |
| `iolink_master` | 2026-11-05 | 02:49 | `win/W-044/PROGRESS.md` | \| iolink_master \| 2026-11-05 02:49 \| 2026-11-05 02:51 \| 2026-11-05 03:27 \| |
| `iolink_master` | 2026-11-05 | 02:51 | `win/W-044/PROGRESS.md` | \| iolink_master \| 2026-11-05 02:49 \| 2026-11-05 02:51 \| 2026-11-05 03:27 \| |
| `iolink_master` | 2026-11-05 | 03:27 | `win/W-044/PROGRESS.md` | \| iolink_master \| 2026-11-05 02:49 \| 2026-11-05 02:51 \| 2026-11-05 03:27 \| |
| `iolink_device` | 2026-11-05 | 02:54 | `win/W-044/PROGRESS.md` | \| iolink_device \| 2026-11-05 02:54 \| 2026-11-05 02:59 \| 2026-11-05 03:27 \| |
| `iolink_device` | 2026-11-05 | 02:59 | `win/W-044/PROGRESS.md` | \| iolink_device \| 2026-11-05 02:54 \| 2026-11-05 02:59 \| 2026-11-05 03:27 \| |
| `iolink_device` | 2026-11-05 | 03:27 | `win/W-044/PROGRESS.md` | \| iolink_device \| 2026-11-05 02:54 \| 2026-11-05 02:59 \| 2026-11-05 03:27 \| |
| `cec_initiator` | 2026-11-05 | 23:24 | `win/W-049/PROGRESS.md` | \| cec_initiator \| 2026-11-05 23:24 \| 2026-11-05 23:28 (start-fall fix reassembled 23:55) \| model 2026-11-06 16:57, RTL 17:00 \| |
| `cec_initiator` | 2026-11-05 | 23:28 | `win/W-049/PROGRESS.md` | \| cec_initiator \| 2026-11-05 23:24 \| 2026-11-05 23:28 (start-fall fix reassembled 23:55) \| model 2026-11-06 16:57, RTL 17:00 \| |
| `cec_initiator` | 2026-11-05 | 23:56 | `win/W-049/PROGRESS.md` | (First green on both backends was 2026-11-05 23:56; rerun after the |
| `cec_follower` | 2026-11-05 | 23:30 | `win/W-049/PROGRESS.md` | \| cec_follower \| 2026-11-05 23:30 \| 2026-11-05 23:34 \| model 2026-11-06 16:57, RTL 17:00 \| |
| `cec_follower` | 2026-11-05 | 23:34 | `win/W-049/PROGRESS.md` | \| cec_follower \| 2026-11-05 23:30 \| 2026-11-05 23:34 \| model 2026-11-06 16:57, RTL 17:00 \| |
| `cec_follower` | 2026-11-05 | 23:56 | `win/W-049/PROGRESS.md` | (First green on both backends was 2026-11-05 23:56; rerun after the |
| `hdq_host` | 2026-11-05 | 23:27 | `win/W-050/PROGRESS.md` | \| hdq_host \| 2026-11-05 23:27 \| 23:29 \| 2026-11-06 00:10 (model 23:45, RTL 23:58 first run) \| |
| `hdq_host` | 2026-11-05 | 23:29 | `win/W-050/PROGRESS.md` | - 23:29 X2 done: hdq_host.loom assembles --strict with no diagnostic at |
| `hdq_host` | 2026-11-05 | 00:10 | `win/W-050/PROGRESS.md` | \| hdq_host \| 2026-11-05 23:27 \| 23:29 \| 2026-11-06 00:10 (model 23:45, RTL 23:58 first run) \| |
| `hdq_gauge` | 2026-11-05 | 23:30 | `win/W-050/PROGRESS.md` | \| hdq_gauge \| 2026-11-05 23:30 \| 23:33 \| 2026-11-06 00:10 (model 23:45, RTL 23:58 first run) \| |
| `hdq_gauge` | 2026-11-05 | 23:33 | `win/W-050/PROGRESS.md` | - 23:33 X3 done: hdq_gauge.loom clean. First try had two unbounded pairs: |
| `hdq_gauge` | 2026-11-05 | 00:10 | `win/W-050/PROGRESS.md` | \| hdq_gauge \| 2026-11-05 23:30 \| 23:33 \| 2026-11-06 00:10 (model 23:45, RTL 23:58 first run) \| |
| `joybus_host` | 2026-11-05 | 23:27 | `win/W-051/PROGRESS.md` | - joybus_host: first line 2026-11-05 23:27, strict clean 23:31, green on both backends 23:58 (re-confirmed 2026-11-06 17:00). |
| `joybus_host` | 2026-11-05 | 23:31 | `win/W-051/PROGRESS.md` | - 2026-11-05 23:31 X2 joybus_host.loom written and `--strict` clean (164 |
| `joybus_host` | 2026-11-05 | 23:58 | `win/W-051/PROGRESS.md` | - joybus_host: first line 2026-11-05 23:27, strict clean 23:31, green on both backends 23:58 (re-confirmed 2026-11-06 17:00). |
| `joybus_device` | 2026-11-05 | 23:32 | `win/W-051/PROGRESS.md` | - joybus_device: first line 2026-11-05 23:32, strict clean 23:33, green on both backends 23:58 (re-confirmed 2026-11-06 17:00). |
| `joybus_device` | 2026-11-05 | 23:33 | `win/W-051/PROGRESS.md` | - joybus_device: first line 2026-11-05 23:32, strict clean 23:33, green on both backends 23:58 (re-confirmed 2026-11-06 17:00). |
| `joybus_device` | 2026-11-05 | 23:58 | `win/W-051/PROGRESS.md` | - joybus_device: first line 2026-11-05 23:32, strict clean 23:33, green on both backends 23:58 (re-confirmed 2026-11-06 17:00). |
| `irda_sir_tx` | 2026-11-05 | 23:26 | `win/W-052/PROGRESS.md` | - irda_sir_tx: first line 2026-11-05 23:26; assembled clean (--strict, 0 diagnostics, 64 words, 28 pairs, worst slack 24 clocks at .tick 16, 1 bounded POP) 2026-11-05 23:27; green on model and RTL 202 |
| `irda_sir_tx` | 2026-11-05 | 23:27 | `win/W-052/PROGRESS.md` | - 2026-11-05 23:27 X2 done: firmware/irda_sir_tx.loom (64 words). Sources: Vishay 82513 rev 1.5 (IrPHY 1.4 tables 2, 3; saved in src/), Cirrus DS785UM1 15.2.2; IrPHY_1p4.pdf at irda.org gave HTTP 522. |
| `irda_sir_tx` | 2026-11-05 | 23:42 | `win/W-052/PROGRESS.md` | - irda_sir_tx: first line 2026-11-05 23:26; assembled clean (--strict, 0 diagnostics, 64 words, 28 pairs, worst slack 24 clocks at .tick 16, 1 bounded POP) 2026-11-05 23:27; green on model and RTL 202 |
| `irda_sir_rx` | 2026-11-05 | 23:28 | `win/W-052/PROGRESS.md` | - 2026-11-05 23:28 X3 done: firmware/irda_sir_rx.loom (38 words). Next: X4 tools/protomodels/irda.py. |
| `irda_sir_rx` | 2026-11-05 | 23:28 | `win/W-052/PROGRESS.md` | - 2026-11-05 23:28 X3 done: firmware/irda_sir_rx.loom (38 words). Next: X4 tools/protomodels/irda.py. |
| `irda_sir_rx` | 2026-11-05 | 23:42 | `win/W-052/PROGRESS.md` | - irda_sir_rx: first line 2026-11-05 23:28; assembled clean (--strict, 0 diagnostics, 38 words, no deadline pairs: timeouts only, 1 bounded PUSH) 2026-11-05 23:28; green on model and RTL 2026-11-05 23 |
| `bridge_uart_irda` | 2026-11-05 | 23:37 | `win/W-052/PROGRESS.md` | - bridge_uart_irda: first line 2026-11-05 23:37; assembled clean (--strict, 0 diagnostics) 2026-11-05 23:38; green on model and RTL 2026-11-05 23:42 (re-checked 2026-11-06 16:54) |
| `bridge_uart_irda` | 2026-11-05 | 23:38 | `win/W-052/PROGRESS.md` | - 2026-11-05 23:38 X6 done: firmware/bridge_uart_irda.loom (129 words: thread 0 59 at 0x000 with a 16-word ring + HEAD/TAIL, thread 1 70 at 0x080; 4 + 35 pairs, worst slack 48 / 20 clocks at .tick 16) |
| `bridge_uart_irda` | 2026-11-05 | 23:42 | `win/W-052/PROGRESS.md` | - bridge_uart_irda: first line 2026-11-05 23:37; assembled clean (--strict, 0 diagnostics) 2026-11-05 23:38; green on model and RTL 2026-11-05 23:42 (re-checked 2026-11-06 16:54) |
| `adb_host` | 2026-11-05 | 23:29 | `win/W-053/PROGRESS.md` | \| adb_host \| 2026-11-05 23:29 \| 2026-11-05 23:33 \| 2026-11-05 23:45 \| 2026-11-06 00:03 (rerun 00:19) \| |
| `adb_host` | 2026-11-05 | 23:33 | `win/W-053/PROGRESS.md` | \| adb_host \| 2026-11-05 23:29 \| 2026-11-05 23:33 \| 2026-11-05 23:45 \| 2026-11-06 00:03 (rerun 00:19) \| |
| `adb_host` | 2026-11-05 | 00:03 | `win/W-053/PROGRESS.md` | \| adb_host \| 2026-11-05 23:29 \| 2026-11-05 23:33 \| 2026-11-05 23:45 \| 2026-11-06 00:03 (rerun 00:19) \| |
| `adb_device` | 2026-11-05 | 23:34 | `win/W-053/PROGRESS.md` | \| adb_device \| 2026-11-05 23:34 \| 2026-11-05 23:36 \| 2026-11-05 23:53 \| 2026-11-06 00:19 (rerun after the Tlt restart) \| |
| `adb_device` | 2026-11-05 | 23:36 | `win/W-053/PROGRESS.md` | \| adb_device \| 2026-11-05 23:34 \| 2026-11-05 23:36 \| 2026-11-05 23:53 \| 2026-11-06 00:19 (rerun after the Tlt restart) \| |
| `adb_device` | 2026-11-05 | 00:19 | `win/W-053/PROGRESS.md` | \| adb_device \| 2026-11-05 23:34 \| 2026-11-05 23:36 \| 2026-11-05 23:53 \| 2026-11-06 00:19 (rerun after the Tlt restart) \| |
| `hd44780_4bit` | 2026-11-05 | 23:31 | `win/W-054/PROGRESS.md` | X2 started 23:31 (hd44780_4bit.loom first line). |
| `hd44780_4bit` | 2026-11-05 | 23:33 | `win/W-054/PROGRESS.md` | - hd44780_4bit.loom: first line 23:31 EST 2026-11-05; assembled --strict clean 23:33 (6 pairs, worst slack 38 at US 50; proved down to US 12). |
| `hd44780_4bit` | 2026-11-05 | 23:47 | `win/W-054/PROGRESS.md` | - 23:47 EST: RTL run of test_fw_hd44780 (before the bridge): TESTS=5 PASS=5, 243 s wall, 12.6 ms sim |
| `bridge_uart_lcd` | 2026-11-05 | 23:44 | `win/W-054/PROGRESS.md` | - bridge_uart_lcd.loom: first line 23:44; assembled --strict clean 23:46 (t0 6 pairs slack 38, t1 4 pairs slack 48 at tick 16); green on the model 23:48, on the RTL 23:59 (bridge test 187 s wall). |
| `bridge_uart_lcd` | 2026-11-05 | 23:46 | `win/W-054/PROGRESS.md` | - bridge_uart_lcd.loom: first line 23:44; assembled --strict clean 23:46 (t0 6 pairs slack 38, t1 4 pairs slack 48 at tick 16); green on the model 23:48, on the RTL 23:59 (bridge test 187 s wall). |
| `bridge_uart_lcd` | 2026-11-05 | 23:59 | `win/W-054/PROGRESS.md` | - bridge_uart_lcd.loom: first line 23:44; assembled --strict clean 23:46 (t0 6 pairs slack 38, t1 4 pairs slack 48 at tick 16); green on the model 23:48, on the RTL 23:59 (bridge test 187 s wall). |
| `psi5_sensor` | 2026-11-07 | 01:44 | `win/W-056/PROGRESS.md` | \| psi5_sensor \| 2026-11-07 01:44 \| 2026-11-07 01:46 (final form 01:55) \| 2026-11-07 02:07 \| |
| `psi5_sensor` | 2026-11-07 | 01:46 | `win/W-056/PROGRESS.md` | \| psi5_sensor \| 2026-11-07 01:44 \| 2026-11-07 01:46 (final form 01:55) \| 2026-11-07 02:07 \| |
| `psi5_sensor` | 2026-11-07 | 02:07 | `win/W-056/PROGRESS.md` | \| psi5_sensor \| 2026-11-07 01:44 \| 2026-11-07 01:46 (final form 01:55) \| 2026-11-07 02:07 \| |
| `psi5_ecu` | 2026-11-07 | 01:46 | `win/W-056/PROGRESS.md` | \| psi5_ecu \| 2026-11-07 01:46 \| 2026-11-07 01:48 (final form 01:57) \| 2026-11-07 02:07 \| |
| `psi5_ecu` | 2026-11-07 | 01:48 | `win/W-056/PROGRESS.md` | \| psi5_ecu \| 2026-11-07 01:46 \| 2026-11-07 01:48 (final form 01:57) \| 2026-11-07 02:07 \| |
| `psi5_ecu` | 2026-11-07 | 02:07 | `win/W-056/PROGRESS.md` | \| psi5_ecu \| 2026-11-07 01:46 \| 2026-11-07 01:48 (final form 01:57) \| 2026-11-07 02:07 \| |
| `cppm_tx` | 2026-11-07 | 01:35 | `win/W-055/PROGRESS.md` | - 01:38 X2 cppm_tx.loom written (first line 01:35) and assembled --strict |
| `cppm_tx` | 2026-11-07 | 01:38 | `win/W-055/PROGRESS.md` | - 01:38 X2 cppm_tx.loom written (first line 01:35) and assembled --strict |
| `cppm_tx` | 2026-11-07 | 02:04 | `win/W-055/PROGRESS.md` | - 02:04 RTL: 4/4 PASS (test_fw_cppm, LOOM_FW_ONLY, build dir |
| `cppm_rx` | 2026-11-07 | 01:40 | `win/W-055/PROGRESS.md` | - 01:45 X3 cppm_rx.loom written (first line 01:40), assembled --strict clean |
| `cppm_rx` | 2026-11-07 | 01:45 | `win/W-055/PROGRESS.md` | - 01:45 X3 cppm_rx.loom written (first line 01:40), assembled --strict clean |
| `cppm_rx` | 2026-11-07 | 02:04 | `win/W-055/PROGRESS.md` | changes 01:44), green model 01:54, RTL 02:04. cppm_rx first line 01:40, |
| `bell202_mod` | 2026-11-07 | 01:34 | `win/W-057/PROGRESS.md` | \| bell202_mod \| 01:34 \| 01:36 \| 02:08 (model 01:47, RTL 02:00 and 02:08) \| |
| `bell202_mod` | 2026-11-07 | 01:36 | `win/W-057/PROGRESS.md` | \| bell202_mod \| 01:34 \| 01:36 \| 02:08 (model 01:47, RTL 02:00 and 02:08) \| |
| `bell202_mod` | 2026-11-07 | 02:08 | `win/W-057/PROGRESS.md` | \| bell202_mod \| 01:34 \| 01:36 \| 02:08 (model 01:47, RTL 02:00 and 02:08) \| |
| `bell202_demod` | 2026-11-07 | 01:38 | `win/W-057/PROGRESS.md` | \| bell202_demod \| 01:38 \| 01:39 \| 02:08 (model 01:47, RTL 01:55 and 02:08) \| |
| `bell202_demod` | 2026-11-07 | 01:39 | `win/W-057/PROGRESS.md` | \| bell202_demod \| 01:38 \| 01:39 \| 02:08 (model 01:47, RTL 01:55 and 02:08) \| |
| `bell202_demod` | 2026-11-07 | 02:08 | `win/W-057/PROGRESS.md` | \| bell202_demod \| 01:38 \| 01:39 \| 02:08 (model 01:47, RTL 01:55 and 02:08) \| |
| `ds1302_host` | 2026-11-07 | 01:41 | `win/W-058/PROGRESS.md` | \| ds1302_host \| 01:41 \| 01:44 \| 02:25 (RTL 8/8) \| |
| `ds1302_host` | 2026-11-07 | 01:44 | `win/W-058/PROGRESS.md` | \| ds1302_host \| 01:41 \| 01:44 \| 02:25 (RTL 8/8) \| |
| `ds1302_host` | 2026-11-07 | 02:25 | `win/W-058/PROGRESS.md` | \| ds1302_host \| 01:41 \| 01:44 \| 02:25 (RTL 8/8) \| |
| `ds1302_device` | 2026-11-07 | 01:46 | `win/W-058/PROGRESS.md` | \| ds1302_device \| 01:46 \| 01:49 (reworked, final 02:13) \| 02:25 (RTL 8/8) \| |
| `ds1302_device` | 2026-11-07 | 01:49 | `win/W-058/PROGRESS.md` | \| ds1302_device \| 01:46 \| 01:49 (reworked, final 02:13) \| 02:25 (RTL 8/8) \| |
| `ds1302_device` | 2026-11-07 | 02:25 | `win/W-058/PROGRESS.md` | \| ds1302_device \| 01:46 \| 01:49 (reworked, final 02:13) \| 02:25 (RTL 8/8) \| |
| `morse_tx` | 2026-11-07 | 02:59 | `win/W-059/PROGRESS.md` | \| morse_tx \| 02:59 \| 03:02 (strict, no diagnostic; final form 03:05) \| model 03:06; RTL 03:20 \| |
| `morse_tx` | 2026-11-07 | 03:02 | `win/W-059/PROGRESS.md` | \| morse_tx \| 02:59 \| 03:02 (strict, no diagnostic; final form 03:05) \| model 03:06; RTL 03:20 \| |
| `morse_tx` | 2026-11-07 | 03:20 | `win/W-059/PROGRESS.md` | \| morse_tx \| 02:59 \| 03:02 (strict, no diagnostic; final form 03:05) \| model 03:06; RTL 03:20 \| |
| `morse_rx` | 2026-11-07 | 03:07 | `win/W-059/PROGRESS.md` | \| morse_rx \| 03:07 \| 03:08 (strict, no diagnostic) \| model 03:10; RTL 03:20 \| |
| `morse_rx` | 2026-11-07 | 03:08 | `win/W-059/PROGRESS.md` | \| morse_rx \| 03:07 \| 03:08 (strict, no diagnostic) \| model 03:10; RTL 03:20 \| |
| `morse_rx` | 2026-11-07 | 03:20 | `win/W-059/PROGRESS.md` | \| morse_rx \| 03:07 \| 03:08 (strict, no diagnostic) \| model 03:10; RTL 03:20 \| |
| `microwire_host` | 2026-11-07 | 02:57 | `win/W-061/PROGRESS.md` | - microwire_host: first line 02:57, assembled --strict clean 02:59 |
| `microwire_host` | 2026-11-07 | 02:59 | `win/W-061/PROGRESS.md` | - microwire_host: first line 02:57, assembled --strict clean 02:59 |
| `microwire_host` | 2026-11-07 | 03:21 | `win/W-061/PROGRESS.md` | - [x] X7 Green: pytest module 13/13 (03:20), RTL module 9/9 (03:21). Whole tools suite and check_all not run (director runs them at integration, per instruction) |
| `microwire_device` | 2026-11-07 | 02:59 | `win/W-061/PROGRESS.md` | - microwire_device: first line 02:59, assembled --strict clean 03:00 (first design), final design clean 03:13 |
| `microwire_device` | 2026-11-07 | 03:00 | `win/W-061/PROGRESS.md` | - microwire_device: first line 02:59, assembled --strict clean 03:00 (first design), final design clean 03:13 |
| `microwire_device` | 2026-11-07 | 03:21 | `win/W-061/PROGRESS.md` | - [x] X7 Green: pytest module 13/13 (03:20), RTL module 9/9 (03:21). Whole tools suite and check_all not run (director runs them at integration, per instruction) |
| `baudot_tx` | 2026-11-07 | 10:46 | `win/W-065/PROGRESS.md` | - Timestamps (ET): baudot_tx first line 10:46, assembled clean 10:48; |
| `baudot_tx` | 2026-11-07 | 10:48 | `win/W-065/PROGRESS.md` | - Timestamps (ET): baudot_tx first line 10:46, assembled clean 10:48; |
| `baudot_tx` | 2026-11-07 | 11:04 | `win/W-065/PROGRESS.md` | Timestamps (ET): baudot_tx first line 10:46, clean 10:48, green both 11:04; |
| `baudot_rx` | 2026-11-07 | 10:48 | `win/W-065/PROGRESS.md` | baudot_rx first line 10:48, clean 10:49; bridge first line 10:49, clean |
| `baudot_rx` | 2026-11-07 | 10:49 | `win/W-065/PROGRESS.md` | baudot_rx first line 10:48, clean 10:49; bridge first line 10:49, clean |
| `baudot_rx` | 2026-11-07 | 11:04 | `win/W-065/PROGRESS.md` | baudot_rx 10:48 / 10:49 / 11:04; bridge 10:49 / 10:51 / 11:04. |
| `bridge_uart_baudot` | 2026-11-07 | 10:49 | `win/W-065/PROGRESS.md` | baudot_rx first line 10:48, clean 10:49; bridge first line 10:49, clean |
| `bridge_uart_baudot` | 2026-11-07 | 10:51 | `win/W-065/PROGRESS.md` | 10:51. Green on both backends: pending. |
| `bridge_uart_baudot` | 2026-11-07 | 11:04 | `win/W-065/PROGRESS.md` | ## Summary (11:04 ET) |
| `x10_tx` | 2026-11-07 | 10:46 | `win/W-067/PROGRESS.md` | - 10:46 x10_tx first line; 10:47 assembled --strict clean (54 words). |
| `x10_tx` | 2026-11-07 | 10:47 | `win/W-067/PROGRESS.md` | - 10:46 x10_tx first line; 10:47 assembled --strict clean (54 words). |
| `x10_tx` | 2026-11-07 | 11:05 | `win/W-067/PROGRESS.md` | - 11:05 RTL green (4/4); 11:06 final --strict and model run green. |
| `x10_rx` | 2026-11-07 | 10:47 | `win/W-067/PROGRESS.md` | - 10:47 x10_rx first line; 10:48 assembled --strict clean (65 words). |
| `x10_rx` | 2026-11-07 | 10:48 | `win/W-067/PROGRESS.md` | - 10:47 x10_rx first line; 10:48 assembled --strict clean (65 words). |
| `x10_rx` | 2026-11-07 | 11:05 | `win/W-067/PROGRESS.md` | - 11:05 RTL green (4/4); 11:06 final --strict and model run green. |
| `snes_host` | 2026-11-07 | 10:44 | `win/W-064/PROGRESS.md` | \| snes_host \| 10:44 \| 10:46 \| \| |
| `snes_host` | 2026-11-07 | 10:46 | `win/W-064/PROGRESS.md` | \| snes_host \| 10:44 \| 10:46 \| \| |
| `snes_host` | 2026-11-07 | 11:09 | `win/W-064/PROGRESS.md` | \| snes_pad \| 10:47 \| 10:48 \| 11:09 \| |
| `snes_pad` | 2026-11-07 | 10:47 | `win/W-064/PROGRESS.md` | \| snes_pad \| 10:47 \| 10:48 \| 11:09 \| |
| `snes_pad` | 2026-11-07 | 10:48 | `win/W-064/PROGRESS.md` | \| snes_pad \| 10:47 \| 10:48 \| 11:09 \| |
| `snes_pad` | 2026-11-07 | 11:09 | `win/W-064/PROGRESS.md` | \| snes_pad \| 10:47 \| 10:48 \| 11:09 \| |
| `sega6_host` | 2026-11-07 | 10:49 | `win/W-064/PROGRESS.md` | \| sega6_host \| 10:49 \| 10:52 (4 pulses 10:59) \| 11:09 \| |
| `sega6_host` | 2026-11-07 | 10:52 | `win/W-064/PROGRESS.md` | \| sega6_host \| 10:49 \| 10:52 (4 pulses 10:59) \| 11:09 \| |
| `sega6_host` | 2026-11-07 | 11:09 | `win/W-064/PROGRESS.md` | \| sega6_host \| 10:49 \| 10:52 (4 pulses 10:59) \| 11:09 \| |
| `sega6_pad` | 2026-11-07 | 10:52 | `win/W-064/PROGRESS.md` | \| sega6_pad \| 10:52 \| 10:54 \| 11:09 \| |
| `sega6_pad` | 2026-11-07 | 10:54 | `win/W-064/PROGRESS.md` | - 2026-11-07 10:54 X2/X3 done: four programs assemble --strict clean. snes_host 65 w (worst slack 1 clk at TK 25), snes_pad 32 w (no pairs), sega6_host 92 w (worst slack 1), sega6_pad 101 w (no pairs) |
| `sega6_pad` | 2026-11-07 | 11:09 | `win/W-064/PROGRESS.md` | \| sega6_pad \| 10:52 \| 10:54 \| 11:09 \| |
| `em4100_tag` | 2026-11-07 | 10:51 | `win/W-063/PROGRESS.md` | X2 start (first line of em4100_tag.loom): 10:51. |
| `em4100_tag` | 2026-11-07 | 10:52 | `win/W-063/PROGRESS.md` | - 10:52 em4100_tag.loom assembled --strict clean: 97 words (0x100..0x160), no deadline |
| `em4100_tag` | 2026-11-07 | 11:10 | `win/W-063/PROGRESS.md` | - 11:10 full model run: 26 passed, 1 failed (stop bit = 1: the second report after |
| `em4100_reader` | 2026-11-07 | 10:52 | `win/W-063/PROGRESS.md` | pair (no SETD/WAITD: the tag is clocked by RF). em4100_reader.loom first line 10:52, |
| `em4100_reader` | 2026-11-07 | 10:52 | `win/W-063/PROGRESS.md` | pair (no SETD/WAITD: the tag is clocked by RF). em4100_reader.loom first line 10:52, |
| `em4100_reader` | 2026-11-07 | 11:10 | `win/W-063/PROGRESS.md` | - 11:10 full model run: 26 passed, 1 failed (stop bit = 1: the second report after |
| `ax25_tx` | 2026-11-07 | 10:49 | `win/W-066/PROGRESS.md` | - 10:49 ET: ax25_tx.loom first line written. 10:53 assembled --strict clean (162 words; |
| `ax25_tx` | 2026-11-07 | 10:53 | `win/W-066/PROGRESS.md` | - 10:49 ET: ax25_tx.loom first line written. 10:53 assembled --strict clean (162 words; |
| `ax25_tx` | 2026-11-07 | 11:21 | (not found) | |
| `ax25_rx` | 2026-11-07 | 10:54 | `win/W-066/PROGRESS.md` | - 10:54 ET: ax25_rx.loom first line written; 10:55 assembled --strict clean (119 words). |
| `ax25_rx` | 2026-11-07 | 10:55 | `win/W-066/PROGRESS.md` | - 10:54 ET: ax25_rx.loom first line written; 10:55 assembled --strict clean (119 words). |
| `ax25_rx` | 2026-11-07 | 11:21 | (not found) | |
| `pocsag_tx` | 2026-11-07 | 10:58 | `win/W-062/PROGRESS.md` | - pocsag_tx: first line ~10:58; v1 strict clean 11:00; v2 strict clean ~11:13; |
| `pocsag_tx` | 2026-11-07 | 11:00 | `win/W-062/PROGRESS.md` | - pocsag_tx: first line ~10:58; v1 strict clean 11:00; v2 strict clean ~11:13; |
| `pocsag_tx` | 2026-11-07 | 11:24 | `win/W-062/PROGRESS.md` | green on the model 11:15; green on the RTL 11:24. |
| `pocsag_rx` | 2026-11-07 | 11:05 | `win/W-062/PROGRESS.md` | - pocsag_rx: first line ~11:05; strict clean (v2) ~11:15; green on the |
| `pocsag_rx` | 2026-11-07 | 11:15 | `win/W-062/PROGRESS.md` | - pocsag_rx: first line ~11:05; strict clean (v2) ~11:15; green on the |
| `pocsag_rx` | 2026-11-07 | 11:24 | `win/W-062/PROGRESS.md` | green on the model 11:15; green on the RTL 11:24. |
| `hub75` | 2026-11-07 | 11:40 | `win/W-073/PROGRESS.md` | - 11:40 hub75.loom first line written. 11:41 assembled clean with |
| `hub75` | 2026-11-07 | 11:41 | `win/W-073/PROGRESS.md` | - 11:40 hub75.loom first line written. 11:41 assembled clean with |
| `hub75` | 2026-11-07 | 11:49 | `win/W-073/PROGRESS.md` | model 11:47 (first full pass), on RTL 11:49 (run 11:47-11:49); final |
| `vga_bars` | 2026-11-07 | 11:36 | `win/W-068/PROGRESS.md` | Wall clock: vga_bars first line 11:36, clean 11:37, green both 11:52. |
| `vga_bars` | 2026-11-07 | 11:37 | `win/W-068/PROGRESS.md` | Wall clock: vga_bars first line 11:36, clean 11:37, green both 11:52. |
| `vga_bars` | 2026-11-07 | 11:52 | `win/W-068/PROGRESS.md` | Wall clock: vga_bars first line 11:36, clean 11:37, green both 11:52. |
| `vga_sync` | 2026-11-07 | 11:38 | `win/W-068/PROGRESS.md` | line 11:36, clean 11:37; vga_sync first line 11:38, clean 11:39. |
| `vga_sync` | 2026-11-07 | 11:39 | `win/W-068/PROGRESS.md` | line 11:36, clean 11:37; vga_sync first line 11:38, clean 11:39. |
| `vga_sync` | 2026-11-07 | 11:52 | `win/W-068/PROGRESS.md` | vga_sync first line 11:38, clean 11:39, green both 11:52. |
| `iec62056_client` | 2026-11-07 | 11:41 | `win/W-069/PROGRESS.md` | Wall clock (ET): client first line 11:41, clean 11:50, green both 12:10; |
| `iec62056_client` | 2026-11-07 | 11:50 | `win/W-069/PROGRESS.md` | Wall clock (ET): client first line 11:41, clean 11:50, green both 12:10; |
| `iec62056_client` | 2026-11-07 | 12:10 | `win/W-069/PROGRESS.md` | ## Summary (2026-11-07 12:10 ET) |
| `iec62056_meter` | 2026-11-07 | 11:53 | `win/W-069/PROGRESS.md` | meter first line 11:53, clean 11:56, green both 12:10. |
| `iec62056_meter` | 2026-11-07 | 11:56 | `win/W-069/PROGRESS.md` | meter first line 11:53, clean 11:56, green both 12:10. |
| `iec62056_meter` | 2026-11-07 | 12:10 | `win/W-069/PROGRESS.md` | ## Summary (2026-11-07 12:10 ET) |
| `lego_pf_tx` | 2026-11-07 | 11:37 | `win/W-070/PROGRESS.md` | - 11:37 lego_pf_tx first line; 11:39 assembled clean (--strict). |
| `lego_pf_tx` | 2026-11-07 | 11:39 | `win/W-070/PROGRESS.md` | - 11:37 lego_pf_tx first line; 11:39 assembled clean (--strict). |
| `lego_pf_tx` | 2026-11-07 | 12:03 | `win/W-070/PROGRESS.md` | \| lego_pf_tx \| 11:37 \| 11:39 \| 12:03 (first TX scenario passed about 11:45) \| 12:03 \| |
| `lego_pf_rx` | 2026-11-07 | 11:39 | `win/W-070/PROGRESS.md` | - 11:39 lego_pf_rx first line; 11:41 assembled clean (--strict). Next: model tools/protomodels/lego_pf.py. |
| `lego_pf_rx` | 2026-11-07 | 11:41 | `win/W-070/PROGRESS.md` | - 11:39 lego_pf_rx first line; 11:41 assembled clean (--strict). Next: model tools/protomodels/lego_pf.py. |
| `lego_pf_rx` | 2026-11-07 | 12:03 | `win/W-070/PROGRESS.md` | \| lego_pf_rx \| 11:39 \| 11:41 \| 12:03 (RX scenarios first passed about 11:50) \| 12:03 \| |
| `dtmf_gen` | 2026-11-07 | 11:39 | `win/W-072/PROGRESS.md` | - 11:43 ET: X2 dtmf_gen.loom: first line 11:39, assembled --strict clean 11:43 (125 words: 61 code+data |
| `dtmf_gen` | 2026-11-07 | 11:43 | `win/W-072/PROGRESS.md` | - 11:43 ET: X2 dtmf_gen.loom: first line 11:39, assembled --strict clean 11:43 (125 words: 61 code+data |
| `dtmf_gen` | 2026-11-07 | 12:12 | `win/W-072/PROGRESS.md` | Timestamps: dtmf_gen first line 11:39, assembled clean 11:43, model green 12:08, RTL green 12:12. |
| `swim_host` | 2026-11-07 | 11:48 | `win/W-071/PROGRESS.md` | - swim_host:   11:48 / 11:51 / 12:24 (RTL), model green 12:20 |
| `swim_host` | 2026-11-07 | 11:51 | `win/W-071/PROGRESS.md` | - swim_host:   11:48 / 11:51 / 12:24 (RTL), model green 12:20 |
| `swim_host` | 2026-11-07 | 12:24 | `win/W-071/PROGRESS.md` | - swim_host:   11:48 / 11:51 / 12:24 (RTL), model green 12:20 |
| `swim_target` | 2026-11-07 | 11:51 | `win/W-071/PROGRESS.md` | - swim_target: 11:51 / 11:53 / 12:24 (RTL), model green 12:20 |
| `swim_target` | 2026-11-07 | 11:53 | `win/W-071/PROGRESS.md` | - swim_target: 11:51 / 11:53 / 12:24 (RTL), model green 12:20 |
| `swim_target` | 2026-11-07 | 12:24 | `win/W-071/PROGRESS.md` | - swim_target: 11:51 / 11:53 / 12:24 (RTL), model green 12:20 |
| `centronics_host` | 2026-11-07 | 12:35 | `win/W-079/PROGRESS.md` | - 12:35 X1 done. Sources found (all secondary): Tektronix wiki "Parallel |
| `centronics_host` | 2026-11-07 | 12:37 | `win/W-079/PROGRESS.md` | - ~12:35 host program first line written; ~12:37 assembled --strict clean |
| `centronics_host` | 2026-11-07 | 12:50 | `win/W-079/PROGRESS.md` | - 12:50 (read) RTL: 10 of 10 passed, 185.5 s wall, 5.01 ms simulated |
| `centronics_printer` | 2026-11-07 | 12:37 | `win/W-079/PROGRESS.md` | - ~12:35 host program first line written; ~12:37 assembled --strict clean |
| `centronics_printer` | 2026-11-07 | 12:39 | `win/W-079/PROGRESS.md` | - ~12:37 printer program first line; ~12:39 assembled --strict clean |
| `centronics_printer` | 2026-11-07 | 12:50 | `win/W-079/PROGRESS.md` | - 12:50 (read) RTL: 10 of 10 passed, 185.5 s wall, 5.01 ms simulated |
| `gpib_device` | 2026-11-07 | 12:33 | `win/W-077/PROGRESS.md` | - 12:33 X1 done (pin plan below). 12:33 first line of gpib_device.loom. |
| `gpib_device` | 2026-11-07 | 12:41 | `win/W-077/PROGRESS.md` | - 12:41 X2: gpib_device.loom assembles --strict, 196 words, 0 errors, 0 |
| `gpib_device` | 2026-11-07 | 13:03 | `win/W-077/PROGRESS.md` | ## Summary (end 13:03 Eastern, start 12:29; first line 12:33) |
| `zxtape_save` | 2026-11-07 | 12:41 | `win/W-078/PROGRESS.md` | - 12:41 zxtape_save.loom first line; 12:42 assembled --strict clean (90 words, |
| `zxtape_save` | 2026-11-07 | 12:42 | `win/W-078/PROGRESS.md` | - 12:41 zxtape_save.loom first line; 12:42 assembled --strict clean (90 words, |
| `zxtape_save` | 2026-11-07 | 13:06 | `win/W-078/PROGRESS.md` | - 13:06 green: model 13 passed (324 s); RTL 6/6 passed (699 s real, |
| `zxtape_load` | 2026-11-07 | 12:44 | `win/W-078/PROGRESS.md` | - 12:44 zxtape_load.loom first line; 12:45 assembled --strict clean (94 words, |
| `zxtape_load` | 2026-11-07 | 12:45 | `win/W-078/PROGRESS.md` | - 12:44 zxtape_load.loom first line; 12:45 assembled --strict clean (94 words, |
| `zxtape_load` | 2026-11-07 | 13:06 | `win/W-078/PROGRESS.md` | - 13:06 green: model 13 passed (324 s); RTL 6/6 passed (699 s real, |
| `cbm_iec_host` | 2026-11-07 | 12:35 | `win/W-076/PROGRESS.md` | - 12:35 X2 started: cbm_iec_host.loom first line written. |
| `cbm_iec_host` | 2026-11-07 | 12:38 | `win/W-076/PROGRESS.md` | - 12:38 X2 host assembles --strict clean: 180 words (main 0x000.., subroutines 0x100..0x157), 9 deadline pairs, worst slack 190 clocks at .tick 10. Sources fetched: Butterfield COMPUTE! 38 (atarimagaz |
| `cbm_iec_host` | 2026-11-07 | 13:06 | `win/W-076/PROGRESS.md` | - 13:06 RTL: TESTS=5 PASS=5 FAIL=0 (LOOM_FW_ONLY=test_fw_cbm_iec, SIM_BUILD=/home/homa/loom_w076_build), 14.9 ms sim, 543 s real. Green per DAY_2026-11-07.md. Whole tools suite and check_all.sh not ru |
| `cbm_iec_device` | 2026-11-07 | 12:38 | `win/W-076/PROGRESS.md` | - 12:38 X3 started: cbm_iec_device.loom first line written. |
| `cbm_iec_device` | 2026-11-07 | 12:40 | `win/W-076/PROGRESS.md` | - 12:40 X3 device assembles --strict clean: 151 words (main 0x080.., subroutines 0x180..0x1BC), 8 pairs, worst slack 190 clocks. Next: X4 model. |
| `cbm_iec_device` | 2026-11-07 | 13:06 | `win/W-076/PROGRESS.md` | - 13:06 RTL: TESTS=5 PASS=5 FAIL=0 (LOOM_FW_ONLY=test_fw_cbm_iec, SIM_BUILD=/home/homa/loom_w076_build), 14.9 ms sim, 543 s real. Green per DAY_2026-11-07.md. Whole tools suite and check_all.sh not ru |
| `irig_b_gen` | 2026-11-07 | 12:45 | `win/W-075/PROGRESS.md` | - irig_b_gen.loom: first line 12:45, assembled --strict clean 12:47 (160 |
| `irig_b_gen` | 2026-11-07 | 12:47 | `win/W-075/PROGRESS.md` | - irig_b_gen.loom: first line 12:45, assembled --strict clean 12:47 (160 |
| `irig_b_gen` | 2026-11-07 | 13:10 | `win/W-075/PROGRESS.md` | model 13:08, RTL 13:10; rx first line 12:46, clean 12:48, green model 13:08, |
| `irig_b_rx` | 2026-11-07 | 12:46 | `win/W-075/PROGRESS.md` | - irig_b_rx.loom: first line 12:46, assembled --strict clean 12:48 (118 |
| `irig_b_rx` | 2026-11-07 | 12:48 | `win/W-075/PROGRESS.md` | - irig_b_rx.loom: first line 12:46, assembled --strict clean 12:48 (118 |
| `irig_b_rx` | 2026-11-07 | 13:10 | `win/W-075/PROGRESS.md` | model 13:08, RTL 13:10; rx first line 12:46, clean 12:48, green model 13:08, |
| `dcf77_gen` | 2026-11-07 | 12:35 | `win/W-074/PROGRESS.md` | - dcf77_gen: first line ~12:35, assembled clean ~12:40, green on both 13:14 |
| `dcf77_gen` | 2026-11-07 | 12:40 | `win/W-074/PROGRESS.md` | - dcf77_gen: first line ~12:35, assembled clean ~12:40, green on both 13:14 |
| `dcf77_gen` | 2026-11-07 | 13:14 | `win/W-074/PROGRESS.md` | - dcf77_gen: first line ~12:35, assembled clean ~12:40, green on both 13:14 |
| `dcf77_rx` | 2026-11-07 | 12:41 | `win/W-074/PROGRESS.md` | - dcf77_rx: first line ~12:41, assembled clean 12:45, green on both 13:14 |
| `dcf77_rx` | 2026-11-07 | 12:45 | `win/W-074/PROGRESS.md` | - dcf77_rx: first line ~12:41, assembled clean 12:45, green on both 13:14 |
| `dcf77_rx` | 2026-11-07 | 13:14 | `win/W-074/PROGRESS.md` | - dcf77_rx: first line ~12:41, assembled clean 12:45, green on both 13:14 |
| `kcs_enc` | 2026-11-07 | 13:26 | `win/W-084/PROGRESS.md` | - 13:26 kcs_enc.loom first line written. 13:31 assembled --strict clean |
| `kcs_enc` | 2026-11-07 | 13:31 | `win/W-084/PROGRESS.md` | - 13:26 kcs_enc.loom first line written. 13:31 assembled --strict clean |
| `kcs_enc` | 2026-11-07 | 15:48 | `win/W-084/PROGRESS.md` | - 15:48 RTL: TESTS=5 PASS=5 FAIL=0, 502 s wall, 12.72 ms sim (~636 k |
| `kcs_dec` | 2026-11-07 | 13:33 | `win/W-084/PROGRESS.md` | - 13:33 kcs_dec.loom first line written. 13:38 assembled --strict clean |
| `kcs_dec` | 2026-11-07 | 13:38 | `win/W-084/PROGRESS.md` | - 13:33 kcs_dec.loom first line written. 13:38 assembled --strict clean |
| `kcs_dec` | 2026-11-07 | 15:48 | `win/W-084/PROGRESS.md` | - 15:48 RTL: TESTS=5 PASS=5 FAIL=0, 502 s wall, 12.72 ms sim (~636 k |
| `j1708_node` | 2026-11-07 | 13:45 | `win/W-082/PROGRESS.md` | - 13:45 X2 first line written (firmware/j1708_node.loom). |
| `j1708_node` | 2026-11-07 | 14:05 | `win/W-082/PROGRESS.md` | - 14:05 X2 assembled clean with --strict. |
| `j1708_node` | 2026-11-07 | 15:50 | `win/W-082/PROGRESS.md` | - 15:50 X4/X6 6 of 6 passed on the RTL (426 s wall, 568,831 clocks). X5 written. Done. |
| `bldc_6step` | 2026-11-07 | 13:28 | `win/W-085/PROGRESS.md` | - 13:28 ET: first line of firmware/bldc_6step.loom written (program start). |
| `bldc_6step` | 2026-11-07 | 13:30 | `win/W-085/PROGRESS.md` | - 13:30 ET: bldc_6step.loom assembles --strict, 0 diagnostics: 207 words |
| `bldc_6step` | 2026-11-07 | 15:52 | `win/W-085/PROGRESS.md` | - 15:43-15:52 ET: RTL run, LOOM_FW_ONLY=test_fw_bldc: TESTS=7 PASS=7 FAIL=0 |
| `j1850_vpw` | 2026-11-07 | 15:33 | `win/W-080/PROGRESS.md` | program line 15:33 (after the usage-limit pause); assembled clean 15:45; |
| `j1850_vpw` | 2026-11-07 | 15:45 | `win/W-080/PROGRESS.md` | - 15:45 ET: X2 code assembles with --strict and no diagnostic: 290 words |
| `j1850_vpw` | 2026-11-07 | 16:10 | `win/W-080/PROGRESS.md` | - 16:10 ET: RTL: TESTS=8 PASS=8 FAIL=0 (520 s wall, 21.06 ms simulated). |
| `callerid_gen` | 2026-11-07 | 13:28 | `win/W-083/PROGRESS.md` | - 13:28 X2 started (first line of callerid_gen.loom). |
| `callerid_gen` | 2026-11-07 | 15:33 | `win/W-083/PROGRESS.md` | - 15:33 X2 gen assembles --strict clean: 122 words 0x000-0x079, data at |
| `callerid_gen` | 2026-11-07 | 16:11 | `win/W-083/PROGRESS.md` | - 16:11 RTL (LOOM_FW_ONLY=test_fw_callerid): TESTS=2 PASS=2, 1038 s wall |
| `callerid_rx` | 2026-11-07 | 15:35 | `win/W-083/PROGRESS.md` | on the RTL 16:11. callerid_rx first line 15:35, assembled clean 15:38, |
| `callerid_rx` | 2026-11-07 | 15:38 | `win/W-083/PROGRESS.md` | on the RTL 16:11. callerid_rx first line 15:35, assembled clean 15:38, |
| `callerid_rx` | 2026-11-07 | 16:11 | `win/W-083/PROGRESS.md` | on the RTL 16:11. callerid_rx first line 15:35, assembled clean 15:38, |
| `lanc_ctrl` | 2026-11-07 | 16:52 | `win/W-087/PROGRESS.md` | \| lanc_ctrl \| 16:52 \| 16:53 (97 words, 7 pairs, worst slack 89 clocks) \| 17:19 (model 16:59, RTL 17:19) \| |
| `lanc_ctrl` | 2026-11-07 | 16:53 | `win/W-087/PROGRESS.md` | \| lanc_ctrl \| 16:52 \| 16:53 (97 words, 7 pairs, worst slack 89 clocks) \| 17:19 (model 16:59, RTL 17:19) \| |
| `lanc_ctrl` | 2026-11-07 | 17:19 | `win/W-087/PROGRESS.md` | \| lanc_ctrl \| 16:52 \| 16:53 (97 words, 7 pairs, worst slack 89 clocks) \| 17:19 (model 16:59, RTL 17:19) \| |
| `lanc_cam` | 2026-11-07 | 16:53 | `win/W-087/PROGRESS.md` | \| lanc_cam \| 16:53 \| 16:54 (104 words incl. 6 table words, 16 pairs, worst slack 8) \| 17:19 (model 17:00, RTL 17:19) \| |
| `lanc_cam` | 2026-11-07 | 16:54 | `win/W-087/PROGRESS.md` | \| lanc_cam \| 16:53 \| 16:54 (104 words incl. 6 table words, 16 pairs, worst slack 8) \| 17:19 (model 17:00, RTL 17:19) \| |
| `lanc_cam` | 2026-11-07 | 17:19 | `win/W-087/PROGRESS.md` | \| lanc_cam \| 16:53 \| 16:54 (104 words incl. 6 table words, 16 pairs, worst slack 8) \| 17:19 (model 17:00, RTL 17:19) \| |
| `rdm_responder` | 2026-11-07 | 16:56 | `win/W-089/PROGRESS.md` | - 16:56 rdm_responder.loom first line written. 16:58 assembled --strict |
| `rdm_responder` | 2026-11-07 | 16:58 | `win/W-089/PROGRESS.md` | - 16:56 rdm_responder.loom first line written. 16:58 assembled --strict |
| `rdm_responder` | 2026-11-07 | 17:24 | `win/W-089/PROGRESS.md` | --strict clean 16:58; green on the model 17:11; green on the RTL 17:24. |
| `ltc_gen` | 2026-11-07 | 16:47 | `win/W-086/PROGRESS.md` | \| ltc_gen \| 16:47 \| 16:55 (128 words at 17:01 after a re-layout) \| 17:04 (its tests), 17:19 (whole module) \| 17:26 \| |
| `ltc_gen` | 2026-11-07 | 16:55 | `win/W-086/PROGRESS.md` | \| ltc_gen \| 16:47 \| 16:55 (128 words at 17:01 after a re-layout) \| 17:04 (its tests), 17:19 (whole module) \| 17:26 \| |
| `ltc_gen` | 2026-11-07 | 17:26 | `win/W-086/PROGRESS.md` | \| ltc_gen \| 16:47 \| 16:55 (128 words at 17:01 after a re-layout) \| 17:04 (its tests), 17:19 (whole module) \| 17:26 \| |
| `ltc_rx` | 2026-11-07 | 17:00 | `win/W-086/PROGRESS.md` | \| ltc_rx \| 17:00 \| 17:08 \| 17:10 (its tests), 17:19 (whole module) \| 17:26 \| |
| `ltc_rx` | 2026-11-07 | 17:08 | `win/W-086/PROGRESS.md` | \| ltc_rx \| 17:00 \| 17:08 \| 17:10 (its tests), 17:19 (whole module) \| 17:26 \| |
| `ltc_rx` | 2026-11-07 | 17:26 | `win/W-086/PROGRESS.md` | \| ltc_rx \| 17:00 \| 17:08 \| 17:10 (its tests), 17:19 (whole module) \| 17:26 \| |
| `endat_master` | 2026-11-07 | 17:02 | `win/W-090/PROGRESS.md` | - 17:10 ET: X2 endat_master.loom: first line 17:02, --strict clean 17:07 (232 words: |
| `endat_master` | 2026-11-07 | 17:07 | `win/W-090/PROGRESS.md` | - 17:10 ET: X2 endat_master.loom: first line 17:02, --strict clean 17:07 (232 words: |
| `endat_master` | 2026-11-07 | 17:31 | `win/W-090/PROGRESS.md` | - 17:31 ET: RTL (LOOM_FW_ONLY=test_fw_endat) TESTS=11 PASS=11 FAIL=0, 17:18 to 17:31. |
| `endat_encoder` | 2026-11-07 | 17:11 | `win/W-090/PROGRESS.md` | - 17:18 ET: X3 endat_encoder.loom: first line ~17:11, --strict clean ~17:13 (169 words, |
| `endat_encoder` | 2026-11-07 | 17:13 | `win/W-090/PROGRESS.md` | - 17:18 ET: X3 endat_encoder.loom: first line ~17:11, --strict clean ~17:13 (169 words, |
| `endat_encoder` | 2026-11-07 | 17:31 | `win/W-090/PROGRESS.md` | - 17:31 ET: RTL (LOOM_FW_ONLY=test_fw_endat) TESTS=11 PASS=11 FAIL=0, 17:18 to 17:31. |
| `mdb_ctrl` | 2026-11-07 | 16:50 | `win/W-088/PROGRESS.md` | \| mdb_ctrl \| 16:50 \| 16:52 (final 128-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `mdb_ctrl` | 2026-11-07 | 16:52 | `win/W-088/PROGRESS.md` | \| mdb_ctrl \| 16:50 \| 16:52 (final 128-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `mdb_ctrl` | 2026-11-07 | 17:22 | `win/W-088/PROGRESS.md` | \| mdb_ctrl \| 16:50 \| 16:52 (final 128-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `mdb_cashless` | 2026-11-07 | 16:53 | `win/W-088/PROGRESS.md` | \| mdb_cashless \| 16:53 \| 16:56 (final 174-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `mdb_cashless` | 2026-11-07 | 16:56 | `win/W-088/PROGRESS.md` | \| mdb_cashless \| 16:53 \| 16:56 (final 174-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `mdb_cashless` | 2026-11-07 | 17:22 | `win/W-088/PROGRESS.md` | \| mdb_cashless \| 16:53 \| 16:56 (final 174-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `kline_tester` | 2026-11-07 | 13:28 | `win/W-081/PROGRESS.md` | - 13:28 ET: kline_tester.loom first line written. |
| `kline_tester` | 2026-11-07 | 15:34 | `win/W-081/PROGRESS.md` | Wall clock (ET, 2026-11-07): kline_tester first line 13:28, assembled clean 15:34 (a usage-limit pause of about 2 h came between), green on both backends 16:10. kline_ecu first line 15:33, assembled c |
| `kline_tester` | 2026-11-07 | 16:10 | `win/W-081/PROGRESS.md` | Wall clock (ET, 2026-11-07): kline_tester first line 13:28, assembled clean 15:34 (a usage-limit pause of about 2 h came between), green on both backends 16:10. kline_ecu first line 15:33, assembled c |
| `kline_ecu` | 2026-11-07 | 15:33 | `win/W-081/PROGRESS.md` | - 15:33 ET: kline_ecu.loom first line written; 15:37 assembles --strict clean, 208 words at 0x100..0x1CF (spills into thread 3), BUF 0x1D7, TABLE 0x1DF..0x1FF. Next: tools/protomodels/kline.py. |
| `kline_ecu` | 2026-11-07 | 15:37 | `win/W-081/PROGRESS.md` | - 15:33 ET: kline_ecu.loom first line written; 15:37 assembles --strict clean, 208 words at 0x100..0x1CF (spills into thread 3), BUF 0x1D7, TABLE 0x1DF..0x1FF. Next: tools/protomodels/kline.py. |
| `kline_ecu` | 2026-11-07 | 16:10 | `win/W-081/PROGRESS.md` | Wall clock (ET, 2026-11-07): kline_tester first line 13:28, assembled clean 15:34 (a usage-limit pause of about 2 h came between), green on both backends 16:10. kline_ecu first line 15:33, assembled c |
| `bridge_nmea_lcd` | 2026-11-07 | 17:28 | `win/W-091/PROGRESS.md` | - ~17:28 ET: first line of bridge_nmea_lcd.loom written. ~17:35 ET: |
| `bridge_nmea_lcd` | 2026-11-07 | 17:35 | `win/W-091/PROGRESS.md` | - ~17:28 ET: first line of bridge_nmea_lcd.loom written. ~17:35 ET: |
| `bridge_nmea_lcd` | 2026-11-07 | 17:51 | `win/W-091/PROGRESS.md` | - 17:44-17:51 ET: RTL run (LOOM_FW_ONLY=test_fw_nmea): 1/1 PASS, |
| `mbp_tx` | 2026-11-07 | 18:07 | `win/W-093/PROGRESS.md` | - 18:07 ET: mbp_tx.loom first line written. Assembled --strict clean (97 words, 15 pairs) before 18:14 |
| `mbp_tx` | 2026-11-07 | 18:14 | `win/W-093/PROGRESS.md` | - 18:07 ET: mbp_tx.loom first line written. Assembled --strict clean (97 words, 15 pairs) before 18:14 |
| `mbp_tx` | 2026-11-07 | 18:21 | `win/W-093/PROGRESS.md` | - 18:21 ET: RTL (LOOM_FW_ONLY=test_fw_mbp) TESTS=8 PASS=8 FAIL=0, 14.70 ms simulated (~735 k clocks at 20 ns), |
| `mbp_rx` | 2026-11-07 | 18:09 | (not found) | |
| `mbp_rx` | 2026-11-07 | 18:14 | `win/W-093/PROGRESS.md` | - mbp_rx.loom first line written after the TX assembled (between 18:07 and 18:14); --strict clean at |
| `mbp_rx` | 2026-11-07 | 18:21 | `win/W-093/PROGRESS.md` | - 18:21 ET: RTL (LOOM_FW_ONLY=test_fw_mbp) TESTS=8 PASS=8 FAIL=0, 14.70 ms simulated (~735 k clocks at 20 ns), |
| `magstripe_reader` | 2026-11-07 | 18:05 | `win/W-094/PROGRESS.md` | - 18:05 reader: first line written. 18:07 reader assembles --strict clean, 192 words (spills 64 into thread 1's quarter; buffer at 192..231). Next: X3 emu. |
| `magstripe_reader` | 2026-11-07 | 18:07 | `win/W-094/PROGRESS.md` | - 18:05 reader: first line written. 18:07 reader assembles --strict clean, 192 words (spills 64 into thread 1's quarter; buffer at 192..231). Next: X3 emu. |
| `magstripe_reader` | 2026-11-07 | 18:23 | `win/W-094/PROGRESS.md` | - 18:23 RTL (LOOM_FW_ONLY=test_fw_magstripe): TESTS=6 PASS=6, 16.05 ms simulated (802 k clocks), 326 s wall. Both programs green on both backends. |
| `magstripe_emu` | 2026-11-07 | 18:08 | `win/W-094/PROGRESS.md` | - 18:08 emu: first line written; 18:12 emu assembles --strict clean (107 words, 27 pairs proved at 80 clocks, slack 0) after removing a second subroutine (the checker's RET-to-every-CALL made 16 unbou |
| `magstripe_emu` | 2026-11-07 | 18:12 | `win/W-094/PROGRESS.md` | - 18:08 emu: first line written; 18:12 emu assembles --strict clean (107 words, 27 pairs proved at 80 clocks, slack 0) after removing a second subroutine (the checker's RET-to-every-CALL made 16 unbou |
| `magstripe_emu` | 2026-11-07 | 18:23 | `win/W-094/PROGRESS.md` | - 18:23 RTL (LOOM_FW_ONLY=test_fw_magstripe): TESTS=6 PASS=6, 16.05 ms simulated (802 k clocks), 326 s wall. Both programs green on both backends. |
| `wspr_tx` | 2026-11-07 | 18:05 | (not found) | |
| `wspr_tx` | 2026-11-07 | 18:15 | `win/W-096/PROGRESS.md` | Wall clock: start 17:57 ET; first clean --strict assembly about 18:15; green on the model about 18:30; |
| `wspr_tx` | 2026-11-07 | 18:40 | `win/W-096/PROGRESS.md` | - ~18:30 model green (10 passed); 18:40 RTL green (3/3); 18:43 model rerun green after text edits. |
| `psk31_tx` | 2026-11-07 | 18:07 | `win/W-095/PROGRESS.md` | - ~18:07 X2 first line of firmware written (psk31_tx.loom header). |
| `psk31_tx` | 2026-11-07 | 18:12 | `win/W-095/PROGRESS.md` | - ~18:12 X2 assembles clean with --strict (354 words, 10 pairs, worst |
| `psk31_tx` | 2026-11-07 | 18:48 | `win/W-095/PROGRESS.md` | - ~18:48 first RTL run green: shaped_text PASS (12.7 ms sim, 628 s), |
| `unio_master` | 2026-11-07 | 18:12 | `win/W-092/PROGRESS.md` | 0x100). Writing unio_master.loom (first line 18:12). |
| `unio_master` | 2026-11-07 | 18:18 | `win/W-092/PROGRESS.md` | - ~18:18 unio_master.loom assembles --strict clean: 204 words (0x000..0x07B, |
| `unio_master` | 2026-11-07 | 19:10 | `win/W-092/PROGRESS.md` | - 19:10 RTL (LOOM_FW_ONLY=test_fw_unio): 5 of 5 pass, 825 k clocks |
| `unio_device` | 2026-11-07 | 18:19 | `win/W-092/PROGRESS.md` | - ~18:22 unio_device.loom (first line ~18:19) assembles --strict clean: 238 |
| `unio_device` | 2026-11-07 | 18:22 | `win/W-092/PROGRESS.md` | - ~18:22 unio_device.loom (first line ~18:19) assembles --strict clean: 238 |
| `unio_device` | 2026-11-07 | 19:10 | `win/W-092/PROGRESS.md` | - 19:10 RTL (LOOM_FW_ONLY=test_fw_unio): 5 of 5 pass, 825 k clocks |
| `tlc5940_host` | 2026-11-07 | 19:17 | `win/W-101/PROGRESS.md` | 19:17; assembled clean 19:20; green on the model 19:24; green on the RTL |
| `tlc5940_host` | 2026-11-07 | 19:20 | `win/W-101/PROGRESS.md` | 19:17; assembled clean 19:20; green on the model 19:24; green on the RTL |
| `tlc5940_host` | 2026-11-07 | 19:27 | `win/W-101/PROGRESS.md` | 19:27; done 19:29. |
| `feldhell_tx` | 2026-11-07 | 19:15 | `win/W-097/PROGRESS.md` | - ~19:15 first line of firmware/feldhell_tx.loom written. |
| `feldhell_tx` | 2026-11-07 | 19:21 | `win/W-097/PROGRESS.md` | - 19:21 X2 done: feldhell_tx.loom assembles --strict clean (68 code words 0x000..0x043 + 192-word font at 320..511; 10 deadline pairs, worst slack 4 clocks at .tick 64). Model tools/protomodels/feldhe |
| `feldhell_tx` | 2026-11-07 | 19:31 | `win/W-097/PROGRESS.md` | - 19:31 RTL green (3/3, 287 s), model 7/7 re-run, strict clean re-run. Done. |
| `sstv_m1` | 2026-11-07 | 19:22 | `win/W-098/PROGRESS.md` | - ~19:27: X1 done. X2 firmware/sstv_m1.loom written (first line ~19:22), |
| `sstv_m1` | 2026-11-07 | 19:27 | `win/W-098/PROGRESS.md` | - ~19:27: X1 done. X2 firmware/sstv_m1.loom written (first line ~19:22), |
| `sstv_m1` | 2026-11-07 | 19:42 | `win/W-098/PROGRESS.md` | - 19:42: RTL (LOOM_FW_ONLY=test_fw_sstv): TESTS=1 PASS=1 FAIL=0, |
| `xy2_ctrl` | 2026-11-07 | 19:26 | `win/W-100/PROGRESS.md` | - 19:40 X2 xy2_ctrl.loom written (19:26 first line), assembles --strict |
| `xy2_ctrl` | 2026-11-07 | 19:33 | `win/W-100/PROGRESS.md` | Wall clock (ET): xy2_ctrl first line 19:26, clean 19:33, green on both |
| `xy2_ctrl` | 2026-11-07 | 19:44 | `win/W-100/PROGRESS.md` | backends 19:44. xy2_rx first line 19:28, clean 19:36 (Z bug fixed 19:38), |
| `xy2_rx` | 2026-11-07 | 19:28 | `win/W-100/PROGRESS.md` | - 19:40 X3 xy2_rx.loom: first line 19:28 (header), thread bodies generated |
| `xy2_rx` | 2026-11-07 | 19:36 | `win/W-100/PROGRESS.md` | backends 19:44. xy2_rx first line 19:28, clean 19:36 (Z bug fixed 19:38), |
| `xy2_rx` | 2026-11-07 | 19:44 | `win/W-100/PROGRESS.md` | backends 19:44. xy2_rx first line 19:28, clean 19:36 (Z bug fixed 19:38), |
| `mstp_master` | 2026-11-07 | 19:30 | `win/W-099/PROGRESS.md` | ## Plan change (19:30): one copy of the code for both masters |
| `mstp_master` | 2026-11-07 | 19:48 | `win/W-099/PROGRESS.md` | assembled clean 19:35 (final 19:48); green on the model 19:52; green on |
| `mstp_master` | 2026-11-07 | 19:55 | `win/W-099/PROGRESS.md` | - 19:55 X5 FW_README.md and QUESTIONS.md written. Trimmed RTL cost: load |
| `composite_ntsc` | 2026-11-07 | 23:25 | `win/W-103/PROGRESS.md` | - 2026-11-07 23:25 X1 done (plan above). X2 started (first line of composite_ntsc.loom written 23:25; the 23:27 first noted here was a guess before the clock check). |
| `composite_ntsc` | 2026-11-07 | 23:26 | `win/W-103/PROGRESS.md` | - 2026-11-07 23:26 X2 done: firmware/composite_ntsc.loom assembles --strict clean first time after one operand fix: 112 words (0x000..0x06F, thread 0 quarter), 62 deadline pairs, worst slack 2 clocks  |
| `composite_ntsc` | 2026-11-07 | 23:40 | `win/W-103/PROGRESS.md` | - 2026-11-07 23:41 X6 green: --strict 110 words, 0 errors, 0 warnings (62 pairs, worst slack 6, 1 bounded); pytest tools/tests/test_fw_composite.py 5 passed (128 s); RTL LOOM_FW_ONLY=test_fw_composite |
| `spdif_tx` | 2026-11-07 | 23:37 | `win/W-104/PROGRESS.md` | - 23:36 X1 done (fits at 49.152 MHz). Program spdif_tx: first line written 23:37. |
| `spdif_tx` | 2026-11-07 | 23:38 | `win/W-104/PROGRESS.md` | - 23:38 X2 draft `firmware/spdif_tx.loom` assembles --strict clean: 173 words, |
| `spdif_tx` | 2026-11-07 | 23:47 | `win/W-104/PROGRESS.md` | --strict clean 23:38, green on the model 23:42, green on the RTL 23:47. |
| `i3c_controller` | 2026-11-07 | 23:28 | `win/W-102/PROGRESS.md` | - 2026-11-07 23:31 X2 i3c_controller.loom: first line 23:28, assembles --strict clean 23:31 (234 words: 0x000-0x072 = 115, 0x100-0x176 = 119 in thread 2's quarter; .tick 4). Next X3 target. |
| `i3c_controller` | 2026-11-07 | 23:31 | `win/W-102/PROGRESS.md` | - 2026-11-07 23:31 X2 i3c_controller.loom: first line 23:28, assembles --strict clean 23:31 (234 words: 0x000-0x072 = 115, 0x100-0x176 = 119 in thread 2's quarter; .tick 4). Next X3 target. |
| `i3c_controller` | 2026-11-07 | 23:55 | `win/W-102/PROGRESS.md` | - 2026-11-07 23:55 X7 green: both programs assemble --strict with no diagnostic; pytest tools/tests/test_fw_i3c.py 7 passed (model); LOOM_FW_ONLY=test_fw_i3c on the RTL: TESTS=6 PASS=6 FAIL=0 (15.97 m |
| `i3c_target` | 2026-11-07 | 23:33 | `win/W-102/PROGRESS.md` | - 2026-11-07 23:35 X3 i3c_target.loom: first line 23:33, assembles --strict clean 2026-11-07 23:35 (171 words: 0x080-0x0E2 = 99, data 0x180-0x183, code spill 0x1A0-0x1E3 = 68 in thread 3's quarter; no |
| `i3c_target` | 2026-11-07 | 23:35 | `win/W-102/PROGRESS.md` | - 2026-11-07 23:35 X3 i3c_target.loom: first line 23:33, assembles --strict clean 2026-11-07 23:35 (171 words: 0x080-0x0E2 = 99, data 0x180-0x183, code spill 0x1A0-0x1E3 = 68 in thread 3's quarter; no |
| `i3c_target` | 2026-11-07 | 23:55 | `win/W-102/PROGRESS.md` | - 2026-11-07 23:55 X7 green: both programs assemble --strict with no diagnostic; pytest tools/tests/test_fw_i3c.py 7 passed (model); LOOM_FW_ONLY=test_fw_i3c on the RTL: TESTS=6 PASS=6 FAIL=0 (15.97 m |
| `tenbaset_link` | 2026-11-08 | 11:31 | `win/W-113/PROGRESS.md` | - 11:31 tenbaset_link.loom first line; 11:33 assembled --strict clean |
| `tenbaset_link` | 2026-11-08 | 11:33 | `win/W-113/PROGRESS.md` | - 11:31 tenbaset_link.loom first line; 11:33 assembled --strict clean |
| `tenbaset_link` | 2026-11-08 | 11:54 | `win/W-113/PROGRESS.md` | - 11:54 RTL green: 5 of 5 scenarios passed (make exit 0), 365 s wall, |
| `tenbaset_link_rx` | 2026-11-08 | 11:36 | `win/W-113/PROGRESS.md` | - 11:36 tenbaset_link_rx.loom first line; 11:39 assembled --strict clean |
| `tenbaset_link_rx` | 2026-11-08 | 11:39 | `win/W-113/PROGRESS.md` | - 11:36 tenbaset_link_rx.loom first line; 11:39 assembled --strict clean |
| `tenbaset_link_rx` | 2026-11-08 | 11:54 | `win/W-113/PROGRESS.md` | - 11:54 RTL green: 5 of 5 scenarios passed (make exit 0), 365 s wall, |
| `stepper_step_dir` | 2026-11-08 | 11:32 | `win/W-112/PROGRESS.md` | - 11:25 PROGRESS written. 11:25-~11:32 read COMMON, DAY, CLAUDE.md, README, |
| `stepper_step_dir` | 2026-11-08 | 11:40 | `win/W-112/PROGRESS.md` | - ~11:40 (estimated; corrected at 11:51, see note) written: tools/loomnew/{__init__,__main__,templates,trace,quickstart,rtl}.py, |
| `stepper_step_dir` | 2026-11-08 | 11:40 | `win/W-112/PROGRESS.md` | - ~11:40 (estimated; corrected at 11:51, see note) written: tools/loomnew/{__init__,__main__,templates,trace,quickstart,rtl}.py, |
| `mfm_write` | 2026-11-24 | 23:30 | `win/W-130/PROGRESS.md` | - 23:30 mfm_write.loom first line. Model tools/protomodels/mfm.py written (crc check 0x29B1, A1A1A1 0xCDB4). |
| `mfm_write` | 2026-11-24 | 23:38 | `win/W-130/PROGRESS.md` | - 23:38 mfm_write assembles --strict --staged-edges clean: 152 words (spills 24 words into thread 1's quarter, 0x080-0x097), worst slack 6 clocks at tick 18. First model test green (8-byte sector, eve |
| `mfm_write` | 2026-11-24 | 23:55 | `win/W-130/PROGRESS.md` | - 23:55 RTL: 4/4 pass (LOOM_FW_ONLY=test_fw_mfm), 11.66 ms simulated = 583 k clocks, 346 s wall on a loaded machine. |
| `mfm_read` | 2026-11-24 | 23:42 | `win/W-130/PROGRESS.md` | - 23:42 mfm_read.loom first line. |
| `mfm_read` | 2026-11-24 | 23:47 | `win/W-130/PROGRESS.md` | - 23:47 mfm_read assembles --strict --staged-edges clean (166 words, spills into thread 1's quarter; no WAITD). First reader test green on the model. |
| `mfm_read` | 2026-11-24 | 23:55 | `win/W-130/PROGRESS.md` | - 23:55 RTL: 4/4 pass (LOOM_FW_ONLY=test_fw_mfm), 11.66 ms simulated = 583 k clocks, 346 s wall on a loaded machine. |
| `gen2_tag` | 2026-11-25 | 01:48 | `win/W-132/PROGRESS.md` | - 01:48 read the standard (PDF via web fetch; text with pdftotext, figures 6-11 and 6-15 rendered and checked by eye). X1 done. |
| `gen2_tag` | 2026-11-25 | 01:50 | `win/W-132/PROGRESS.md` | - 02:02 X2 first program written (gen2_tag.loom, first line ~01:50), --strict --staged-edges clean at ~01:58 (351 words; worst slack 9 clocks at tick 128). |
| `gen2_tag` | 2026-11-25 | 01:58 | `win/W-132/PROGRESS.md` | - 02:02 X2 first program written (gen2_tag.loom, first line ~01:50), --strict --staged-edges clean at ~01:58 (351 words; worst slack 9 clocks at tick 128). |
| `gen2_tag` | 2026-11-25 | 02:02 | `win/W-132/PROGRESS.md` | - 02:02 X2 first program written (gen2_tag.loom, first line ~01:50) ... X4 started: 4 model tests pass (model checks, Query->RN16 FM0, Miller-4, ACK->EPC). |
| `gen2_tag` | 2026-11-25 | 02:07 | `win/W-132/PROGRESS.md` | - 02:07 tag GREEN. Model: 24 passed (tools/tests/test_fw_gen2.py). RTL (LOOM_FW_ONLY=test_fw_gen2): 3 passed, 88 s wall, 10.3 ms simulated (516 k clocks) |
| `gen2_reader` | 2026-11-25 | 02:13 | `win/W-132/PROGRESS.md` | - 02:13-02:20 reader gen2_reader.loom: first line 02:13, --strict --staged-edges clean 02:16 (after making `frame` a jump target: a nested CALL made a RET-to-RET cycle the checker cannot bound) |
| `gen2_reader` | 2026-11-25 | 02:16 | `win/W-132/PROGRESS.md` | - 02:13-02:20 reader gen2_reader.loom: first line 02:13, --strict --staged-edges clean 02:16 (after making `frame` a jump target: a nested CALL made a RET-to-RET cycle the checker cannot bound) |
| `gen2_reader` | 2026-11-25 | 02:19 | `win/W-132/PROGRESS.md` | - 02:13-02:20 reader gen2_reader.loom: first line 02:13 ... model green 02:19 (FM0 round), 10 reader model tests green 02:20. |
| `gen2_reader` | 2026-11-25 | 02:22 | `win/W-132/PROGRESS.md` | - 02:22 RTL green for the whole module: 4 passed (tag FM0 134 k clocks, tag Miller-4 168 k, tag ACK->EPC 214 k, reader FM0 round 221 k; 738 k clocks, 109 s wall), under the 770 k budget. |
| `zb868_tx` | 2026-11-26 | 20:06 | `win/W-134/PROGRESS.md` | - 20:06 TX first line. 20:07 TX assembled clean (83 words). |
| `zb868_tx` | 2026-11-26 | 20:07 | `win/W-134/PROGRESS.md` | - 20:06 TX first line. 20:07 TX assembled clean (83 words). |
| `zb868_tx` | 2026-11-26 | 20:15 | `win/W-134/PROGRESS.md` | - 20:15 TX model tests green (6). Next: RX tests. |
| `zb868_tx` | 2026-11-26 | 20:27 | `win/W-134/PROGRESS.md` | - 20:27 module green on the model: 24 passed (210 s). |
| `zb868_tx` | 2026-11-26 | 20:30 | `win/W-134/PROGRESS.md` | - 20:30 module green on the RTL: 2 of 2 (88 s Icarus); header notes final. |
| `zb868_rx` | 2026-11-26 | 20:08 | `win/W-134/PROGRESS.md` | - 20:08 RX first line. 20:12 RX clean after retiming: 1/16-chip tick gave |
| `zb868_rx` | 2026-11-26 | 20:12 | `win/W-134/PROGRESS.md` | - 20:08 RX first line. 20:12 RX clean after retiming: 1/16-chip tick gave |
| `zb868_rx` | 2026-11-26 | 20:27 | `win/W-134/PROGRESS.md` | - 20:27 module green on the model: 24 passed (210 s). |
| `zb868_rx` | 2026-11-26 | 20:30 | `win/W-134/PROGRESS.md` | - 20:30 module green on the RTL: 2 of 2 (88 s Icarus); header notes final. |
| `rds_enc` | 2026-11-26 | 20:03 | `win/W-135/PROGRESS.md` | - rds_enc.loom first line ~20:03; assembled clean (--strict, --staged-edges) ~20:05: 103 words (82 code, 21 data), 8 pairs, worst slack 44 at tick 256. |
| `rds_enc` | 2026-11-26 | 20:05 | `win/W-135/PROGRESS.md` | - rds_enc.loom first line ~20:03; assembled clean (--strict, --staged-edges) ~20:05: 103 words (82 code, 21 data), 8 pairs, worst slack 44 at tick 256. |
| `rds_enc` | 2026-11-26 | 20:20 | `win/W-135/PROGRESS.md` | - ~20:20 ET: test_fw_rds.py written (16 bodies). Encoder green on the model first run; decoder matched the model receiver on sync, correction, loss and regain at once. |
| `rds_enc` | 2026-11-26 | 20:29 | `win/W-135/PROGRESS.md` | - 20:29 ET: v1 (294 words) RTL 3/3 PASS (161 s wall in sim, 17.1 ms simulated). v1 kept as scratch rds_dec_v1_294.loom. |
| `rds_dec` | 2026-11-26 | 20:06 | `win/W-135/PROGRESS.md` | - rds_dec.loom first line ~20:06. First cut 326 words with CALL/RET: the checker's context-insensitive RET made spurious anchor-free loops (a subroutine called twice on one path) |
| `rds_dec` | 2026-11-26 | 20:13 | `win/W-135/PROGRESS.md` | - rds_dec.loom first line ~20:06. ... Now 294 words on thread 1 (0x080-0x1A5, spills over threads 2 and 3). Clean under --strict and --staged-edges ~20:13: 2 pairs, worst slack 36 at tick 64 |
| `rds_dec` | 2026-11-26 | 20:20 | `win/W-135/PROGRESS.md` | - ~20:20 ET: test_fw_rds.py written (16 bodies). Encoder green on the model first run; decoder matched the model receiver on sync, correction, loss and regain at once. |
| `rds_dec` | 2026-11-26 | 20:29 | `win/W-135/PROGRESS.md` | - 20:29 ET: v1 (294 words) RTL 3/3 PASS (161 s wall in sim, 17.1 ms simulated). v1 kept as scratch rds_dec_v1_294.loom. |
| `rds_dec` | 2026-11-26 | 20:39 | `win/W-135/PROGRESS.md` (summary, not log) | Per program: rds_enc first line ~20:03, ... v2 (256 words) clean 20:33, green model 20:39, green RTL 20:41. |
| `rds_dec` | 2026-11-26 | 20:41 | `win/W-135/PROGRESS.md` (summary, not log) | Per program: rds_enc first line ~20:03, ... v2 (256 words) clean 20:33, green model 20:39, green RTL 20:41. |
| `nfca_card` | 2026-11-26 | 23:17 | `win/W-137/PROGRESS.md` | - 2026-11-26 23:17 ET: started. PROGRESS.md written. |
| `nfca_card` | 2026-11-26 | 23:22 | `win/W-137/PROGRESS.md` | - 23:33 ET: X1 done; nfca_card.loom first line 23:22, assembles clean (--strict --staged-edges: 23 pairs, worst slack 10, 407 words) 23:32. Next: model. |
| `nfca_card` | 2026-11-26 | 23:32 | `win/W-137/PROGRESS.md` | - 23:33 ET: X1 done; nfca_card.loom first line 23:22, assembles clean (--strict --staged-edges: 23 pairs, worst slack 10, 407 words) 23:32. Next: model. |
| `nfca_card` | 2026-11-26 | 23:38 | `win/W-137/PROGRESS.md` | - 23:38 ET: card REQA/ANTICOLL/SELECT green on the model at 50 and 45 MHz (fix on the way: pauses timed rise to rise, the fall-stamped version was late on the rise after a long decode). Model iso14443 |
| `nfca_card` | 2026-11-26 | 23:55 | `win/W-137/PROGRESS.md` | - 23:55 ET: first RTL run 4/4 PASS but 899 k clocks (324 s on the loaded machine): loads now verify=False on the RTL (431/402-word images, about 70 k clocks each saved). |
| `nfca_card` | 2026-11-26 | 23:58 | `win/W-137/PROGRESS.md` | - 23:58 ET: reader detector changed from edge counting (WAITE ANY) to high-run counting (WAITP 1/0, T): ... Card LAG 8 -> 11 (FDT 8.5..10.5 clocks into the 20-clock window at 50 MHz, 5.6..7.6 of 18 at 45). RTL rerun started. |
| `nfca_card` | 2026-11-27 | 00:01 | `win/W-137/PROGRESS.md` | - 00:01 ET: RTL rerun with the final programs 4/4 PASS. Done. |
| `nfca_reader` | 2026-11-26 | 23:40 | `win/W-137/PROGRESS.md` | - 23:47 ET: nfca_reader.loom (first line 23:40, clean 23:44) green on the model: 1, 2 (early/late split), 3 cards, bad BCC, bad CRC, no card. test_fw.py MODULES has test_fw_iso14443a. |
| `nfca_reader` | 2026-11-26 | 23:44 | `win/W-137/PROGRESS.md` | - 23:47 ET: nfca_reader.loom (first line 23:40, clean 23:44) green on the model: 1, 2 (early/late split), 3 cards, bad BCC, bad CRC, no card. test_fw.py MODULES has test_fw_iso14443a. |
| `nfca_reader` | 2026-11-26 | 23:47 | `win/W-137/PROGRESS.md` | - 23:47 ET: nfca_reader.loom (first line 23:40, clean 23:44) green on the model: 1, 2 (early/late split), 3 cards, bad BCC, bad CRC, no card. test_fw.py MODULES has test_fw_iso14443a. |
| `nfca_reader` | 2026-11-26 | 23:55 | `win/W-137/PROGRESS.md` | - 23:55 ET: first RTL run 4/4 PASS but 899 k clocks (324 s on the loaded machine): loads now verify=False on the RTL (431/402-word images, about 70 k clocks each saved). |
| `nfca_reader` | 2026-11-26 | 23:58 | `win/W-137/PROGRESS.md` | - 23:58 ET: reader detector changed from edge counting (WAITE ANY) to high-run counting (WAITP 1/0, T): two cards 20 clocks apart (the two ends of the FDT window) OR into a wave with a 9.5-clock low g |
| `nfca_reader` | 2026-11-27 | 00:01 | `win/W-137/PROGRESS.md` | - 00:01 ET: RTL rerun with the final programs 4/4 PASS. Done. |
