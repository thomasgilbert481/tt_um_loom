# Where the FLEXIBILITY.md times come from

Every time in [FLEXIBILITY.md](FLEXIBILITY.md) (first line written,
assembled clean, green on both backends) was copied from the agent's own
`PROGRESS.md` log, written as the work happened. Those logs live in a
private working folder, which is not in the repository. This page
quotes, for each time, the first log line that carries it, so a reader
can check the table without that folder.

Generated on 2026-11-16 by a script that reads each FLEXIBILITY.md row,
finds the `PROGRESS.md` files that name the program, and takes the first
line holding each time (the line naming the program when there is one).
153 of the 157 rows have every time found this way. The other four:

- `ax25_tx`, `ax25_rx`, green 11:21: the log's summary is stamped 11:22;
  11:21 (model 11:20, RTL 11:21) is in the same agent's write-up
  (lines 101 to 103), which is not in the repository either.
- `mbp_rx`, first line "about 18:09": the log says the line was written
  between 18:07 and 18:14 and that the clock was not read in that window
  (lines 29 to 31 of that agent's log). The row says "about" for this
  reason.
- `wspr_tx`, first line "about 18:05": the log has the session start,
  17:57, and no time for the first line; it also says the interim times
  it first wrote were guessed and wrong (lines 16 to 29 of that agent's
  log). Counted from the session start, the time to green is 43
  minutes, not about 35.

The two MFM rows (2026-11-24, outside the 157 and inside the 161) were
added by hand on 2026-11-25 from the same kind of log. The
agent's own write-up gave `mfm_read` clean at 23:44 and the model green
at 23:46 (23:39 for `mfm_write`); its log says 23:47 and 23:38, and the
table uses the log.

The two EPC Gen2 rows (2026-11-25, inside the 161) were added by hand on
2026-11-25 the same way. The log entry written at 02:02 gives
`gen2_tag`'s first line as "~01:50" and `--strict` clean as "~01:58";
the agent's later summary and write-up say 01:49 and 01:58, and the
write-up gives the model green at 02:04, which no log line carries. The
table uses the log: "about 01:50", "about 01:58", first model tests at
02:02 (the entry that records them), and about 17 minutes to green.
Where the time sits past 200 characters of a log entry, the line is
quoted with "..." for the part left out.

The two IEEE 802.15.4 rows and the two RDS rows (2026-11-26, inside the
165) were added by hand on 2026-11-26/27 the same way. The
802.15.4 log has a line for every time in its rows. The RDS log gives
most times with "~", so the table says "about". `rds_dec` was shipped
in a second, 256-word version: the log carries the first version's
times (first line, clean, model and RTL green at 20:29), and the second
version's model green (20:39) and RTL green (20:41) are only in the
agent's summary at the end of the same file (the agent's RTL
simulation log, also not in the repository, was last written at 20:41). The RDS log also puts
the line "~20:30 ET: RTL run started" before the line "20:29 ET: v1
(294 words) RTL 3/3 PASS"; the table uses 20:29, the time on the result.
The summary gives `rds_enc` green on the model at "~20:18"; the log
says "~20:20", and the table uses the log.

The two NFC-A rows (2026-11-26/27, inside the 167) were added by hand on
2026-11-27 the same way. The log has a line for every time in
the rows. Both programs first passed on the RTL at 23:55; the reader's
detector was then changed from counting edges to counting high runs and
the card's reply lag from 8 to 11 clocks (23:58), and the shipped
programs passed on the RTL at 00:01. The table gives both times. The
agent's write-up says "about 40 minutes" for the pair; that is its
estimate, and the table uses the log.

The CRSF and S/PDIF receiver rows (2026-12-15/16, inside the 170) were
added by hand on 2026-12-16 the same way. The CRSF log has a line for
every time in its rows. Its first RTL run passed at 00:17; `crsf_rx`'s
reporting was then reworked and `crsf_tx`'s code moved so that both fit
in one image, and the second RTL run, on the final images, passed at
00:21. The table gives both times. The S/PDIF receiver's log gives the
first line (23:58; the agent's summary writes "~23:58"), the clean
assembly (00:05) and the RTL green (00:12). Its model green, about
00:08, is only in the summary at the end of the same file. The log's
own model entry is stamped 00:20 but sits above the 00:12 entry, and it
lists fixes made on the way to green (masking before the parity, a
one-half-cell slip, the hunt count reset on a W). The table uses the
summary's 00:08 for the model and the log's 00:12 for the RTL; the log
does not settle whether that RTL pass came before or after those fixes.
The shipped programs passed their modules on both backends in the
director's check of `main` at f95266d on 2026-12-16 (28 model tests;
7 of 7 RTL scenarios, 3 CRSF and 4 S/PDIF).

The MIDI and ISO 7816-3 rows (2026-12-16, inside the 174) were added by
hand on 2026-12-16 the same way. The MIDI file keeps its times in a
"Timestamps" list above its log; the first lines, the clean assemblies,
the model greens and the first RTL green (02:30, one run for both
programs) are in that list, and the RTL runs are in the log too. The
sender was revised for messages back to back from 02:28 to 02:33 (the
list) and passed again on the RTL at 02:37 (the log). The table gives
both RTL times for it. The ISO 7816 log has the first lines, the clean
assemblies (the card's at 238 words; the summary gives its final layout,
239 words, at 02:30), the model greens and both RTL runs of the reader's
module. The card's first RTL green, 02:50, is only in the summary table
at the end of the same file; the log says only that its scenarios passed
in the run started at 02:43. The first RTL runs used a test etu of 16
CLK (03:05, four scenarios, about 1.2 M clocks); the module was then cut
to three RTL scenarios at a test etu of 8 CLK, which passed at 03:40.
The table gives both. The shipped programs were checked by the director
before each commit (`--strict` clean at 199 and 124 words, and at 239
and 253; 16 MIDI and 20 ISO 7816 model tests passed).

The PS/2 device and S.Port rows (2026-12-16, inside the 177) were added
by hand on 2026-12-17 the same way. Both files keep a "Timestamps" list
below the log. The PS/2 device's list has every time in its row; its log
has the clean assembly (23:20, at 109 words, before the ack fix; the
list gives 110 after it), the model green (23:28) and the RTL green at
23:33, a minute after the list's 23:32. The table uses the list. The
S.Port list gives each program's first line, clean assembly, model green
(23:48) and RTL green (23:52); the log's 23:44 line already says the
tests were all green on the model, and its RTL line is stamped 23:53.
The table uses the list. The shipped programs were checked by the
director before each commit (`--strict` clean at 110 words, and at 119
and 159; 12 PS/2 device and 14 S.Port model tests passed).

The ccTalk and SIO rows (2026-12-17, inside the 181) were added by hand
on 2026-12-17 the same way. The ccTalk file keeps a "Timestamps" list
with each program's first line and clean assembly; its log has the
model green (01:25, 22 of 22), the first RTL green (01:32, 14 of 14)
and the trimmed RTL set's green (11 of 11), logged at 01:50, which the
step list above the log dates 01:47. The table uses 01:32 for green on
both backends and gives 01:47 as the rerun. The agent's draft write-up
gives the device's model green as 01:21; the log has no line at 01:21,
so the table uses the log's 01:25. The ccTalk RTL runs use a scaled
build with a 300-clock bit, not 9600 baud. The SIO times are all from
its log: the device's first line is in the 01:08 line (its continuation
says "Device first line written"), the computer's first line and clean
assembly in the 01:16 line, the first model tests (the device's 8) at
01:20, the whole module green on the model at 01:44 and the RTL green
at 02:09. The shipped programs were checked by the director before each
commit (`--strict` clean at 160 and 157 words, and at 182 and 173; 22
ccTalk and 16 SIO model tests passed).

The Amiga keyboard and M-Bus rows (2026-12-17, inside the 185) were
added by hand on 2026-12-17 the same way. The Amiga times are all from
its log, whose lines carry several times each: the keyboard's first
line and clean assembly in the line stamped 03:06, the computer side's
in the 03:14 line, and the model green (10 of 10) at 03:38 and the RTL
green (3 of 3) at 03:40 in one line. The M-Bus times are from its log
apart from the 2400-baud model green: the meter's first line at 03:08
and its clean assembly "~03:12", the master's first line "~03:13" and
clean assembly "~03:15" (the table says "about" for these), the model
green on the scaled build at 03:20 (17 of 17 then), the first RTL green
at 03:35 (8 of 8) and the trimmed set's at 03:46 (3 of 3). The
2400-baud model scenarios' green at 04:27 is in the agent's draft
write-up and in its summary, not in a log line of its own; the log's
03:51 line has those scenarios failing on the 9-clock edge tolerance.
The M-Bus RTL runs use a scaled build with a 300-clock bit, not 2400
baud. The Amiga programs were checked by the director before their
commit (`--strict` clean at 73 and 27 words; 10 model tests passed);
and the M-Bus programs before theirs (`--strict` clean at 162 and 146
words; 21 model tests passed).

The PROFIBUS DP and LocoNet rows (2026-12-17, inside the 188) were
added by hand on 2026-12-18 the same way, every time from a line of the
agent's log. The PROFIBUS log has the slave's first line and clean
assembly in the line stamped 23:21, the master's in the 23:26 line, the
slave's model tests green at 23:43, the master's at 23:50 and the RTL
green (3 of 3) at 23:59; the rework to a quarter-bit tick is in the
line stamped "~23:38", and its end, 23:41, only in the timestamps list
of the summary at the end of the same file. The words assembled at 23:25 and 23:30 (234 and
222) are those of the first versions; the table gives the shipped
programs' words, 234 (216 code words and 18 answer-template words) and
220, from the agent's summary. The LocoNet log has the first line at
23:27, the clean assembly at 23:32, the model module green (10 passed)
at 23:39 and the RTL green (3 of 3) at 23:45. The LocoNet RTL runs use
a scaled build with a 640-clock bit, not 60 us. The director's commits
record the checks before each commit: for PROFIBUS (763f54e) 28 model
tests passed, RTL 3 of 3 and `--strict` clean; for LocoNet (1f9cfea) 10
model tests passed, RTL 3 of 3 and `--strict` clean.

The IBM PC/XT keyboard and Maerklin-Motorola rows (2026-12-18, inside
the 192) were added by hand on 2026-12-18 the same way, every time from
a line of the agent's log. The XT log has each program's first line and
clean assembly in one line (`xt_kbd` 02:18 and 02:21, `xt_host` 02:19
and 02:21), the model module green (14 passed) at 02:33 and the RTL
green (3 of 3) at 02:34. The Maerklin-Motorola log gives the central's
first line and clean assembly as "~02:20" and "~02:21" and the
decoder's as "~02:21" and 02:23, in lines with no time stamp of their
own (the table says "about" for the "~" times); the model module green
(15 passed) at 02:27 and the RTL green (3 of 3) at 02:36. The
Maerklin-Motorola RTL runs use a scaled build with a 16-clock tick, not
the real 2 us tick. The director's commits record the checks before
each commit: for Maerklin-Motorola (1cfe920) `--strict` clean at 53 and
96 words, 15 model tests passed and RTL 3 of 3 on the scaled tick; for
the XT keyboard link (63939c5) `--strict` clean at 52 and 51 words, 14
model tests passed and RTL 3 of 3.

The PJON and HART rows (2026-12-18, inside the 194) were added by hand
on 2026-12-18 the same way. The PJON log gives the first line and clean
assembly as "~04:32" and "~04:36" (the table says "about"), the RTL
green (2 of 2) from 04:44 to 04:46 and the model green (7 of 7) at
04:47; its RTL scenarios and all but one model scenario use a 128-clock
tick, not mode 1's real 11.0 us. An earlier version of that log had
05:xx times from a misread clock; the agent corrected them from the
file times, and the corrected lines are the ones quoted. The HART log
gives the first line at 04:31 and the clean assembly as "~04:36"; the
summary at the end of the same file gives 04:31, 04:36, the RTL green
(2 of 2) at 04:51 and the model green (7 of 7) at 04:54, which the
table uses. The HART RTL scenarios run on 15.05 MHz and 1.90 MHz board
clocks, not the signed-off 45.45 MHz.

The J1850 PWM, OpenTherm and TI link rows (2026-12-18, inside the 198)
were added by hand on 2026-12-19 the same way. The J1850 PWM log gives
the first line as "~23:25" (the table says "about"), the clean assembly
at 23:33, the model green (9 passed) at 23:36 and the RTL green (3 of 3)
at 23:42; the 23:33 line gives an earlier word layout than the shipped
one (the word count, 274, is the same). The OpenTherm log has a
timestamps list, which the table uses: `opentherm_master` first line
23:28, clean 23:29, model green 23:35; `opentherm_slave` first line
23:30, clean 23:31, model green 23:35; both programs' RTL scenarios
green at 23:40 (3 of 3), on a scaled bit time, not the real 1000 bit/s.
The TI link log's summary gives the first line at 23:38, the clean
assembly at 23:41, the model green (four tests) at 23:44 and the RTL
green (3 of 3) at 23:49; then the guard fix from 23:50 to 00:01, the
model green (9 of 9) at 00:03 and the RTL again (3 of 3) at 00:07 on
2026-12-19, which the table gives as the shipped form.

The AS-Interface, PlayStation controller and pulse dialing rows
(2026-12-19, inside the 204) were added by hand on 2026-12-19 the same
way. The AS-i times come from the agent's draft write-up, which gives
both programs' first lines and clean assemblies, the model green at
00:27 and the RTL green at 00:32 (three scenarios, all at the real
rate); its log agrees. The PlayStation log has a timestamps list, which
the table uses: `psx_pad` first line 00:20, clean 00:22, `psx_host`
first line 00:23, clean 00:24, both green on both backends at 00:53;
its log adds a first RTL pass (4 of 4) at 00:37, before the fixes the
model tests found, and the RTL pass on the final instructions at 00:53.
The pulse dialing log has a timestamps list too: `pulse_dial_tx` first
line 00:47, clean 00:52; `pulse_dial_rx` first line 00:54, clean 00:57;
both green on the model at 01:08 and on the RTL at 01:09, on a scaled
tick of 80 clocks for 1 ms.

The Somfy RTS and Macintosh M0110 keyboard rows (2026-12-19, inside the
208) were added by hand on 2026-12-19 the same way. The Somfy log gives
each program's first line and its model pass as a span (`somfy_tx`
01:38 to 01:41, `somfy_rx` 01:40 to 01:43) and the RTL pass (3 of 3) at
01:48, with the real-rate frame on the model; the clean assemblies,
01:39 and 01:41, come from the agent's draft write-up. The M0110 times
come from the timestamps line in the summary at the end of its log
(`m0110_kbd` first line 01:33, clean 01:36; `m0110_host` first line
01:36, clean 01:37; both green on both backends at 02:01); its log adds
the model pass (10 of 10) at 01:57.

The UPDI and Oregon Scientific rows (2026-12-19, inside the 211) were
added by hand on 2026-12-19 the same way. The UPDI times come from the
timestamps line in the summary at the end of its log (`updi_host` first
line 02:22, clean 02:26, green on the model 02:41 and on the RTL 02:43)
and from its log's line at 02:51 for the shipped 127-word program. The
log's own line for the first line gives 02:17, which its summary gives
as the time the session started; the table takes the summary's 02:22,
which the agent's draft write-up also gives. The Oregon times come from
its log (`oregon_tx` first line 02:23, clean 02:25; `oregon_rx` first
line 02:26, clean 02:27; the RTL 3 of 3 at 02:39; the model module 15
of 15, the real-rate copy included, at 02:41); the model passes at
02:34 and 02:36 come from the agent's draft write-up.

The Bell 103 and DF1 rows (2026-12-19, inside the 214) were added by
hand on 2026-12-19 the same way. The Bell 103 times come from its log
(`bell103_orig` first line 03:47, clean 03:50; `bell103_answer_rx`
first line 03:51, clean 03:52; the model module, 13 passed, at 03:57;
both RTL scenarios at 04:00). The DF1 times come from its log (first
line 03:50, clean 03:56, the RTL 5 of 5 at 04:07) and from the
timestamps list in its summary (the final form clean at 03:59, green on
the model at 04:01).

The WWVB row (2026-12-19, inside the 215) was added by hand on
2026-12-19 the same way. Its times come from its log (first line 04:36,
clean at 128 words 04:43, the model 6 passed at 04:45, the RTL 2
passed at 04:50).

The HP-IL row (2026-12-19, inside the 216) was added by hand on
2026-12-20 the same way. The first version's times come from its log
(first line 04:34, the first receiver clean at 04:37, the final form
clean at 128 words at 04:46, the model green at 04:47, the RTL green at
04:51) and from the timestamps list in its summary. That version was
held off `main` until HP's specification had been read. The
correction's start and end (23:22 and 23:47 on 2026-12-19) are the
director's record of the correcting agent's run; no log line of that
run was kept. Its result is in commit 7362eb3 (23:55): 103 words, the
model 21 passed, the RTL 3 of 3.

The LocalTalk, Maple bus and Z-Wave rows (2026-12-20/21, inside the
222) were added by hand on 2026-12-21 the same way. The LocalTalk times
come from its log (`ltalk_node` first line 23:38, clean 23:45, model
23:50, RTL 00:01; `ltalk_send` first line 00:00, clean 00:03, model
00:09; the rerun on the final files at 00:28). The sender's RTL green,
00:21, is in the agent's draft write-up; the log's summary records the
run (3 of 3) without its time. The Maple log says its times before
23:58 were written ahead of the clock and gives true clock times only
for the RTL run (23:47 to 23:58); `maple_host`'s first line is 23:25 in
the log and about 23:38 in the draft write-up, and its clean assembly
(about 23:43) and model green (about 23:46) come from the draft
write-up, so the row gives both first-line times and a range. The
`maple_dev` times come from its log (first line 00:01, clean 00:08,
model 00:12) and from the draft write-up for the RTL green (00:25); the
log records that pass in its entry for the receiver sweeps of 00:30.
The Z-Wave times come from its log (first lines 23:21 and 23:23, clean
23:22 and 23:24, the model at 23:31, the first RTL run ending 23:48:55
with the receiver's scenarios passed, and the second RTL run ending
00:13:14 with 3 of 3).

The SD host and Disk II rows (2026-12-21, inside the 225) were added by
hand on 2026-12-21 the same way. Every time comes from the two agents'
logs: `sd_host` first line 01:06, clean 01:08, model 01:14, RTL 01:18;
`disk2_write` first line 01:02, clean 01:10, model 01:12, RTL 01:21;
`disk2_read` first line 01:13, clean 01:17, model 01:20, RTL 01:30.

The Nexa and ADS-B rows (2026-12-21, inside the 228) were added by hand
on 2026-12-21 the same way. Every time comes from the two agents' logs:
`nexa_tx` first line 02:12, clean 02:14, model 02:22, RTL 02:26;
`nexa_rx` first line 02:18, clean 02:19, model 02:22, RTL 02:26;
`adsb_rx` first line about 02:16, clean about 02:18 (the log gives both
with a "~"), model 02:19, RTL 02:21.

The ARINC 717 and C64 tape rows (2026-12-21, inside the 232) were added
by hand on 2026-12-21 the same way. Every time comes from the two
agents' logs: `a717_tx` first line 03:04, clean 03:06, model 03:11, RTL
03:18; `a717_rx` first line 03:07, clean 03:09, model 03:12, RTL 03:18;
`c64tape_save` first line about 03:10 and `c64tape_load` about 03:16
(the log's summary gives both with a "~"), both clean 03:19, model
03:20, RTL 03:25 (2 of 2; the third RTL scenario passed at 03:31).

The `eth_ping`, FDX-B and Game Boy Printer rows (2026-12-22, inside the
237) were added by hand on 2026-12-23 the same way. Every time comes
from the three agents' logs: `eth_ping` first line about 23:26, clean
about 23:30 (the log gives both with a "~"), model and RTL 23:33;
`fdxb_tag` first line 23:28, clean 23:30, model 23:32, RTL 23:34;
`fdxb_reader` first line 23:34, clean 23:35, model 23:37, RTL 23:44
(the log gives no time for the reader's first RTL pass, so that one is
from the agent's draft write-up; the final set of four passed at
00:03); `gbprinter_dev` first line 23:25, clean 23:27, model about
23:28, its RTL scenario 23:50; `gbprinter_host` first line about 23:32,
clean 23:36, model 23:40, both RTL scenarios 00:06 on 2026-12-23.

The line 21 caption and FlexRay rows (2026-12-23, inside the 241) were
added by hand on 2026-12-23 the same way. Every time comes from the two
agents' logs and draft write-ups: `cc608_enc` first line about 00:36
(the log gives it with a "~"), clean 00:38, model 00:39, RTL 00:43;
`cc608_dec` first line 00:45, clean 00:46, model 00:47, RTL 00:50 (the
log gives no time for the decoder's RTL pass, so that one is from the
agent's draft write-up); `flexray_tx` first line about 00:42, clean
about 00:44 (both from the draft write-up, which gives them "to within
a few minutes"), model 00:48, RTL 01:01; `flexray_rx` first line about
00:49, clean about 00:52 (the same), model 00:56, RTL 01:01.

The NFC-V and SRXL2 rows (2026-12-23, inside the 245) were added by
hand on 2026-12-23 the same way. The NFC-V times are all from the
agent's draft write-up, which takes them from WSL `date` and the log
stamps: `nfcv_card` first line about 01:26, clean about 01:31, model
about 01:33, RTL 01:36 (01:36:42); `nfcv_reader` first line about
01:36, clean about 01:38, model about 01:40, RTL 01:41 (01:41:38). The
agent's log gives earlier figures for the card (a first line "01:00
approx (real ~01:15)") and itself says its first times were estimates,
too late against the clock; the write-up's are used. The SRXL2 times
are all from that agent's log: `srxl2_device` first line 01:27, clean
01:33, model 01:40, RTL 01:41; `srxl2_master` first line 01:43, clean
01:45, model 01:46, RTL 01:49.

The quad-SPI flash and USB Power Delivery rows (2026-12-23, inside the
247) were added by hand on 2026-12-23 the same way, all from the
agents' logs. `qspi_flash`: first line 02:11, clean 02:12 and model
02:19 from the log, RTL 02:22 from the timestamps line in the summary
at the end of the same file. `usbpd_sink`: first line about 02:19,
clean about 02:21 and model about 02:23 (the log marks them "~"), RTL
02:27, the end of the RTL run the log gives as 02:24 to 02:27 by the
WSL clock.

The VITC and MSF rows (2026-12-23, inside the 250) were added by hand on
2026-12-23 the same way, all from the agents' logs. `vitc_enc`: first
line about 03:01 and clean about 03:07 (the log's step line is headed
"03:0x" and marks both "~"), model 03:10, RTL 03:11. `msf_gen`: first
line 03:02, clean 03:05, model 03:07 (the log line of the generator's
model run), RTL 03:10. `msf_rx`: first line 03:08, clean 03:11, model
03:13, RTL 03:14 (the run of all three RTL scenarios).

The TPI, DYNAMIXEL and PT2262/EV1527 rows (2026-12-23 and 2026-12-24,
inside the 326) were added by hand on 2026-12-24 the same way, all from
the agents' logs. `tpi_host`: first line 23:38, clean 23:41, model
23:42, RTL 23:44. `tpi_target`: first line 23:45, clean 23:48, model
23:50, RTL 23:53. The TPI agent's summary says that the first log
times in its file were guessed and later corrected from the clock.
`dxl_servo`: first line 23:36, clean 23:48,
model 23:57 (all ten scenarios; 23:52 for the first five), RTL 00:00 on
2026-12-24, all from the timestamps line of its log. `dxl_master`: first
line 23:58, clean 00:05, model 00:08, RTL 00:10, all from one log line;
the RTL time is past the line's 200th character, so that row quotes the
part of the line that holds it, marked "segment". `pt2262_tx`: first
line about 23:37 (the log marks it "~"), clean 23:38, model 23:41 (the
transmitter's model tests), RTL 23:56. `pt2262_rx`: first line about
23:43 and clean about 23:49 (both "~" in the log), model 23:52 (every
receiver scenario but the real-rate one, which passed at 00:16 on
2026-12-24), RTL 23:56 (the run of all four RTL scenarios).

The CAN FD, Qi and Wireless M-Bus rows (2026-12-24, inside the 332)
were added by hand on 2026-12-24 with durations only. The three agents'
wall clocks were unreliable that night, so FLEXIBILITY.md gives no clock
time for them and this page quotes no log line for them; each duration
is the agent's own count from its first line to green on both backends,
as its log and its final summary give it. `canfd_tx`: 6 minutes.
`qi_rx_tx`: 8 minutes; `qi_decode`: 9 minutes. `wmbus_t_tx`: 6 minutes;
`wmbus_t_rx`: 14 minutes, to its first green on both backends, before
the sample point was moved and it passed again.

The T5577, IEBus and SAME rows (2026-12-24, inside the 332) were added
by hand on 2026-12-24 the same way, with durations only: FLEXIBILITY.md
gives no clock time for them and this page quotes no log line for them.
Each duration is the agent's own count from its first line to green on
both backends, as its log and its final summary give it.
`t5577_writer`: 8 minutes; `t5577_tag`: 8 minutes. `iebus_node`: 15
minutes, after 5 minutes on its reference model. `same_enc`: 6 minutes;
`same_dec`: 4 minutes.

The DCS, NAVTEX and KeeLoq rows (2026-12-24, inside the 332) were added
by hand on 2026-12-25 the same way, with durations only: FLEXIBILITY.md
gives no clock time for them and this page quotes no log line for them.
Each duration is the agent's own count from its first line to green on
both backends, as its log and its final summary give it. `dcs_tx`:
about 7 minutes; `dcs_rx`: about 7 minutes. `navtex_tx`: about 5
minutes; `navtex_rx`: about 15 minutes. `keeloq_tx`: about 5 minutes;
`keeloq_rx`: about 7 minutes.

The CCSDS CLTU, JJY and SMBus rows (2026-12-25, inside the 332) were
added by hand on 2026-12-25 the same way, with durations only:
FLEXIBILITY.md gives no clock time for them and this page quotes no log
line for them. Each duration is the agent's own count from its first
line to green on both backends, as its log and its final summary give
it. `cltu_tx`: 7 minutes; `cltu_rx`: 6 minutes. `jjy_gen`: about 8
minutes; `jjy_rx`: about 9 minutes. `smbus_device`: 20 minutes;
`smbus_host`: 8 minutes.

The Bluetooth LE and O-QPSK rows (2026-12-25, inside the 332) were
added by hand on 2026-12-25 the same way, with durations only:
FLEXIBILITY.md gives no clock time for them and this page quotes no log
line for them. Each duration is the agent's own count from its first
line to green on both backends, as its log and its final summary give
it. `ble_adv_tx`: 6 minutes; `ble_adv_rx`: 7 minutes, with the
loopback. `oqpsk_tx`: 9 minutes; `oqpsk_rx`: 8 minutes.

The ITM trace rows (2026-12-25, inside the 332) were added by hand on
2026-12-25 the same way, from the agent's log and its write-up. Its
write-up gives `itm_swo_tx`: first line about 02:21, assembled clean
about 02:23, green on both backends 02:29 (about 8 minutes); and
`itm_swo_rx`: first line 02:31, assembled clean 02:33, green on the
model 02:34, on the RTL 02:36 (about 5 minutes). Its log carries a
clock note: its earliest times came from two clocks a few minutes
apart, so the `itm_swo_tx` times are given as "about". The log's line
for the second program's green reads: "02:36 itm_swo_rx GREEN on both
backends."

The CAN FD receiver row (2026-12-25, inside the 332) was added by hand
on 2026-12-25 the same way, from the agent's log and its write-up. Its
write-up gives `canfd_rx`: first line about 03:28, assembled clean
about 03:33, green on the model 03:41, on the RTL 03:43 (about 15
minutes). The log's line for the RTL green reads: "03:43 ET RTL 4/4
PASS".

The AIS, Mode A/C and DSC rows (2026-12-25, inside the 332) were added
by hand on 2026-12-26 the same way, from the three agents' logs (clock
times Eastern). `ais_tx`: first line 23:24, assembled clean 23:26, green
on the model 23:28, on the RTL 23:31 (7 minutes); `ais_rx`: first line
23:29, assembled clean 23:31, green on both 23:41 (12 minutes). The log
line for the second reads: "23:41 ET: ais_rx GREEN on RTL (with ais_tx):
3/3 RTL scenarios PASS (139 s Icarus)." `modeac_xpdr`: first line
23:26, clean about 23:28, green on the model 23:30, on the RTL about
23:33 (7 minutes); `modeac_rx`: first line about 23:33, clean about
23:34, green on the model 23:35, on the RTL 23:36 (3 minutes); the log
line reads: "RTL 23:36 (3 min); retune (rx finer tick, xpdr delay
centred) green both 23:39; final rerun 23:47." (segment). `dsc_tx`:
first line about 23:27, assembled clean 23:31, green on both 23:37
(about 10 minutes; the log's step ends "Green both 23:37."); `dsc_rx`:
first line 23:38, clean about 23:44, green on the model 23:46, on the
RTL 00:14 on 2026-12-26 after the change to report both format-specifier
copies (about 36 minutes); the log line reads: "00:14 RX RTL rerun: 3/3
PASS. All green. Stopped."

The SGPIO and eBUS rows (2026-12-26, inside the 332) were added by hand
on 2026-12-26 the same way, from the two agents' logs (clock times
Eastern). `sgpio_init`: first line 00:17, assembled clean 00:18, green
on the model about 00:20, on the RTL 00:24 (about 7 minutes); the log
line reads: "00:24 ET: RTL 4/4 PASS (rtl.log, 147 s wall). B3 green on
both backends." `sgpio_target`: first line about 00:22, assembled clean
00:24, green on the model 00:32, on the RTL 00:35 (about 13 minutes);
the log's summary gives "Target first line about 00:22 -> clean 00:24
-> model green 00:32 -> RTL green 00:35 (about 13 min)." `ebus_master`:
first line 00:17, rewritten twice for the word budget, the final form
assembled clean 00:33, green on the model 00:37, on the RTL 00:58
(about 41 minutes); `ebus_slave`: first line 00:33, clean 00:34, green
on the model 00:44, on the RTL 00:55 (about 22 minutes). The log's
summary line for both reads: "Durations (ET): master first line 00:17,
final form clean 00:33, model green 00:37, RTL green 00:58 (~41 min);
slave first line 00:33, clean 00:34, model green 00:44, RTL green 00:55
(~22 min)." The tests' first-SYN timing was then made relative to RUN
(01:00 to 01:07) and both programs' scenarios were run again, green at
01:14.

The i-BUS, INSTEON and ACARS rows (2026-12-26, inside the 332) were
added by hand on 2026-12-26 the same way, from the three agents' logs
(clock times Eastern). `ibus_servo_rx`: first line about 01:51,
assembled clean about 01:54, green on both backends 01:58 (about 7
minutes); the log line reads: "01:58 ET: B3 GREEN on both backends".
`ibus_sensor`: first line 01:58, assembled clean about 02:02, green on
the model 02:04, on the RTL 02:07 (about 9 minutes); the log reads:
"ibus_sensor green on both backends 02:07 (first line 01:58: about 9
minutes)." `insteon_tx`: first line 01:58, assembled clean 02:00, green
on the model 02:06, on the RTL 02:12 (first packet) and 02:16
(loopback), 18 minutes; `insteon_rx`: first line 02:07, assembled clean
02:09, green on the model 02:12, on the RTL 02:16, 9 minutes. The log's
summary reads: "18 minutes to green on both backends" and "RTL green
02:16. 9 minutes." `acars_tx`: first line about 01:55, assembled clean
01:56, green on the model 01:58, on the RTL 02:05 (about 10 minutes);
`acars_rx`: first line about 02:02, assembled clean 02:04, green on the
model 02:04, on the RTL 02:18 (about 16 minutes, most of it RTL wall
time). The log's summary reads: "About 10 minutes first line to green on
both." and "About 16 minutes, most of it RTL wall time."

The TPMS and Daikin rows (2026-12-26, inside the 332) were added by
hand on 2026-12-26 the same way, from the two agents' logs (clock times
Eastern). `tpms_tx`: first line 03:25, assembled clean 03:26, green on
the model 03:27, on the RTL 03:30 (5 minutes); the log reads: "tpms_tx
first line to green on both backends: 03:25 -> 03:30, 5 min."
`tpms_rx`: first line 03:32, assembled clean 03:33, green on the model
03:36, on both backends 03:39 (7 minutes); the log reads: "tpms_rx
first line to green on both backends: 03:32 -> 03:39, 7 min."
`daikin_tx`: first line about 03:25, assembled clean about 03:27, green
on the model about 03:36, on the RTL 03:39 (about 14 minutes); the log
reads: "TX green on both backends (B3 done ~03:39, about 14 min from
first line)". `daikin_rx`: first line about 03:27, assembled clean about
03:28, green on both backends 03:39 (about 12 minutes); the log's
summary reads: "daikin_rx first line ~03:27, clean ~03:28, green on both
03:39 (~12 min)".

The COSPAS-SARSAT, FLEX and DP AUX rows (2026-12-27/28, inside the 332)
were added by hand on 2026-12-28 the same way, from the three agents'
logs (clock times Eastern). `sarsat_tx`: first line 23:42, assembled
clean 23:44, green on the model 23:45, on the RTL 23:47 (5 minutes);
`sarsat_rx`: first line 23:47, assembled clean 23:49, green on the model
23:50, on the RTL 23:54 (7 minutes). The log's summary reads:
"Timestamps: TX first line 23:42, clean 23:44, model 23:45, RTL 23:47 (5
min)." and "RX first line 23:47, clean 23:49, model 23:50, RTL 23:54 (7
min)." `flex_tx`: first line 23:42, assembled clean 23:46, green on the
model 23:50, on the RTL 23:54 (12 minutes); `flex_rx`: first line 23:55,
assembled clean 23:57, green on the model 23:58, on the RTL 00:07 (12
minutes). The log's summary reads: "TX first line 23:42, clean 23:46,
model green 23:50, RTL green 23:54 (12 min);" and "RX first line 23:55,
clean 23:57, model green 23:58, RTL green 00:07 (12 min)."
`dpaux_source`: first line about 23:52, assembled clean 00:00, green on
the model 00:02, on the RTL 00:06 (about 15 minutes); the log reads:
"Source first line ~23:52 -> green both backends 00:06 (about 15 min)."
`dpaux_sink`: first line about 00:04, green on the model 00:08, on the
RTL 00:16 (about 12 minutes); the log reads: "Sink first line ~00:04 ->
green both backends 00:16 (about 12 min)."

The Wake-on-LAN, EnOcean and MAVLink rows (2026-12-28, inside the 332)
were added by hand on 2026-12-28 the same way, from the three agents'
logs (clock times Eastern). `eth_wol`: first line 01:19, assembled clean
01:23, green on the model 01:26, on the RTL 01:30 (11 minutes); the
log's summary reads: "Times: first line 01:19, strict-clean 01:23, model
green 01:26, RTL green 01:30 (11 min first line to green)."
`enocean_tx`: first line 01:22, assembled clean 01:27, green on both
backends 01:33 (11 minutes); `enocean_rx`: first line 01:34, assembled
clean 01:38, green on the model 01:41, on the RTL 01:47 after a rerun
(13 minutes). The log's summary reads: "TX first line 01:22, clean
01:27, green both 01:33. RX first line 01:34, clean 01:38, green model
01:41, green RTL 01:47 (rerun). Durations 11 and 13 minutes."
`mavlink_gcs`: first line about 01:27, assembled clean 01:31, green on
the model 01:40, on the RTL 01:45 (about 18 minutes); `mavlink_node`:
first line not logged, assembled clean 01:34, green on the model 01:40,
on the RTL 01:45. The log's summary reads: "GCS first line ~01:27,
clean 01:31; node clean 01:34; model green 01:40; RTL green 01:45". The
author's draft write-up gives "durations about 15 minutes for the
receiver and 15 for the node"; the node's row takes that figure, and
the receiver's row the 18 minutes its logged times give.

The RC-MM, PIC ICSP and HCS08 BDM rows (2026-12-28, inside the 332)
were added by hand on 2026-12-28 the same way, from the three agents'
logs and write-ups (clock times Eastern). `rcmm_tx`: first line 02:17,
assembled clean 02:19, green on the model 02:22, on the RTL 02:25
(about 8 minutes); `rcmm_rx`: first line 02:20, assembled clean 02:22,
green on the model 02:36 after the window fix, on the RTL 02:37 (about
17 minutes). The log's summary reads: "Timestamps: start 02:11; tx
first line 02:17, clean 02:19, green both 02:25; rx first line 02:20,
clean 02:22, green model 02:36 (after the inline-window fix), green RTL
02:37; done 02:42." `icsp_prog`: first line 02:17, assembled clean
02:19, green on the model 02:22, on the RTL 02:29 (12 minutes), as the
write-up gives it. Its last RTL scenario was rerun alone after a fix to
the test harness, and the log records that rerun at 02:34: "02:34 ET B3
green on both backends (RTL: 3/3, the row-write scenario rerun alone
PASS 6.32 ms sim)." `icsp_device`: first line 02:24, assembled clean
02:26, green on the model 02:32, on the RTL 02:37 (13 minutes); the log
reads: "02:37 ET full-module RTL: 6/6 PASS, 14,503,770 ns simulated,
211 s". `bdm_host`: first line about 02:20, assembled clean 02:24, green
on both backends 02:28 (about 8 minutes); `bdm_target`: first line
02:29, its redesign assembled clean 02:40, green on both backends 02:52
(about 23 minutes). The log's summary reads: "Timestamps: host first
line ~02:20, clean 02:24, green 02:28 (~8 min); target first line 02:29,
redesign clean 02:40, green 02:52 (~23 min)." The log's own lines put
the target's first RTL 5 of 5 at 02:48 and a rerun on the final sources
at 02:55; the row takes the summary's 02:52.

The G3RUH and DNP3 rows (2026-12-28, inside the 332) were added by hand
on 2026-12-28 the same way, from the two agents' logs and write-ups
(clock times Eastern). `g3ruh_tx`: first line 03:20, assembled clean
03:21, green on the model 03:25, on the RTL 03:31 (about 11 minutes);
`g3ruh_rx`: first line 03:21, assembled clean 03:22, green on the model
03:25, on the RTL 03:31 (about 10 minutes); test fixes until 03:45. The
G3RUH log's first clock times were wrong, and the log corrects them in
its own line: "Correction: real Eastern times (PowerShell): start 03:15,
TX first line 03:20, TX strict-clean 03:21, RX first line 03:21, RX
strict-clean 03:22." The rows take the corrected times. The model green
is the log's "loopback_short_frame and rx_locks_from_wrong_state pass on
the model 03:25"; the RTL green reads: "03:31 RTL run 1: both scenarios
PASS (loopback 4.37 ms sim, 85 s; locks 4.62 ms sim, 59 s)." The first
full model run, at 03:30, failed four receiver cases on the test bench;
the tests were changed and the RTL passed again at 03:44.
`dnp3_master`: first line 03:21, assembled clean 03:22, green on the
model 03:26, on the RTL 03:30 (9 minutes), as the write-up gives it. The
log records the RTL result at 03:32 and the earlier green in the same
line: "03:32 master green on RTL (2 scenarios, 9692890 ns, 218 s wall).
B3 done (first line 03:21, clean 03:22, green both 03:30: 9 min)."
`dnp3_outstation`: first line 03:27, assembled clean 03:29, green on the
model 03:32, on the RTL 03:40 (13 minutes); the log reads: "03:40 rtl2:
5 RTL scenarios pass (30,341,145 ns, 480 s sim, 503 s wall)."

The UBX, IEC 60870-5-101 and OSDP rows (2027-01-01/02, inside the 332)
were added by hand on 2027-01-02 the same way, from the three agents'
logs and write-ups (clock times Eastern). `ubx_host`: first line 23:45,
green on the model 23:59, on the RTL 01:05 (80 minutes); `ubx_gnss`:
first line 00:00, first scenario green on the model 00:15, the whole
module 00:42, on the RTL 01:05 (65 minutes). The UBX log's first clock
times were guesses, and the log says so in its own line: "Time
correction: the two lines above logged 23:55/00:00 are guesses; ET
clock: model tests green 23:59." The rows take the summary: "Durations:
host first line 23:45 -> model green 23:59 (14 min); gnss first line
00:00 -> first green 00:15, whole module 00:42; RTL green 01:05 (RTL
wall 44 min)." No clean-assembly time was logged on the real clock for
either program. The RTL green reads: "01:05 RTL: TESTS=3 PASS=3 FAIL=0".
`iec101_master`: first line 23:43, assembled clean 23:55 (the first
design) and 00:20 (the design that fits), green on the model 00:22;
`iec101_outstation`: first line about 00:05, assembled clean 00:20,
green on the model 00:33. The IEC 101 log also corrects its own clock
("Real clock correction: the redesign ran about 00:05-00:20 ET (not
01:10); the 01:15 line means 00:20."). The RTL greens are the summary's
approximate ones: "Durations: master 23:43 first line -> green both
about 01:01 (78 min, ...); outstation about 00:05 -> about 01:12 (67
min)." The log's RTL lines are stamped 00:54 (the two programs
together passed), 01:17 (the first run, 4 of 4) and 01:38 (the second
run, 2 of 2), so the rows keep the summary's times, marked "about".
`osdp_cp`: first line 23:47, assembled clean 00:05 ("osdp_cp.loom first
line 23:47; assembles --strict clean at 216 words (00:05)."), green on
the model 00:45 and again with the final code 01:10, on the RTL 01:17
(90 minutes); `osdp_pd`: first line 00:06, assembled clean at 194 words
00:40, green on the model 01:11, on the RTL 01:26 (80 minutes). The
model and RTL greens and the clean time at 194 words come from the
write-up; the log records "RTL run (3 scenarios) started ~01:00" and, in
its summary at 01:30, "RTL: TESTS=3 PASS=3, 15.08 ms simulated". The
log's line for the PD's first cut carries its own correction: "(correction:
the '00:20' line above was logged at 00:12 ET.)"

Log lines are cut at 200 characters. The Source column says whether the
line is from the agent's log, from the summary at the end of the same
file, or (MIDI, the PS/2 device, S.Port, ccTalk, OpenTherm, the PlayStation controller and pulse dialing) from the timestamps list in the same file, or (ccTalk) from the step list above its log, or (M-Bus, AS-Interface, two Somfy RTS lines, one UPDI line, two Oregon Scientific lines, one LocalTalk line, four Maple bus lines, one FDX-B line, one caption line, four FlexRay lines and eight NFC-V lines) from the agent's draft write-up, or (one quad-SPI flash line) from the summary at the end of the same file, or (one DYNAMIXEL line, marked "segment") from past the 200th character of a log line; each program's lines come from the log of the agent that wrote it.

| Program | Date | Time | Source | Line |
|---|---|---|---|---|
| `ir_nec_tx` | 2026-10-11 | 11:58 | log | - 2026-10-11 11:58 EDT: coordinator: max ~120 lines per tool call, write programs in chunks. N2 started: firmware/ir_nec_tx.loom header + constants written (chunk 1). Next: start/idle/frame setup (chu |
| `ir_nec_tx` | 2026-10-11 | 12:04 | log | - 2026-10-11 12:04 EDT: ir_nec_tx.loom chunks 2-4 written (start/idle/frame setup, bits + burst subroutine, gap/chain/repeat). Assembles --strict, no diagnostic: 71 words, 19 pairs, worst slack 8 cloc |
| `ir_nec_tx` | 2026-10-11 | 13:02 | log | green RTL 13:02; RX first line 12:06, clean 12:12, green model 12:47, |
| `ir_nec_rx` | 2026-10-11 | 12:06 | log | green RTL 13:02; RX first line 12:06, clean 12:12, green model 12:47, |
| `ir_nec_rx` | 2026-10-11 | 12:12 | log | - 2026-10-11 12:12 EDT: ir_nec_rx.loom written in chunks (first version 140 words, over the quarter; restructured around filtered-wait subroutines wlow/whigh that also restart the tick grid on each co |
| `ir_nec_rx` | 2026-10-11 | 13:02 | log | green RTL 13:02; RX first line 12:06, clean 12:12, green model 12:47, |
| `onewire_master` | 2026-10-11 | 11:47 | log | \| onewire_master.loom \| 11:47 \| 11:53 (157 words, 18 pairs, worst slack 288 clocks) \| 12:55 (model 24/24 at 12:40, the three edited tests again at 12:55; RTL 4/4 at 12:54) \| |
| `onewire_master` | 2026-10-11 | 11:53 | log | \| onewire_master.loom \| 11:47 \| 11:53 (157 words, 18 pairs, worst slack 288 clocks) \| 12:55 (model 24/24 at 12:40, the three edited tests again at 12:55; RTL 4/4 at 12:54) \| |
| `onewire_master` | 2026-10-11 | 12:55 | log | \| onewire_master.loom \| 11:47 \| 11:53 (157 words, 18 pairs, worst slack 288 clocks) \| 12:55 (model 24/24 at 12:40, the three edited tests again at 12:55; RTL 4/4 at 12:54) \| |
| `onewire_device` | 2026-10-11 | 12:11 | log | \| onewire_device.loom \| 12:11 \| 12:13 (157 words incl. 8 data, 4 pairs, worst slack 1446 clocks) \| 12:55 (same runs) \| |
| `onewire_device` | 2026-10-11 | 12:13 | log | \| onewire_device.loom \| 12:11 \| 12:13 (157 words incl. 8 data, 4 pairs, worst slack 1446 clocks) \| 12:55 (same runs) \| |
| `onewire_device` | 2026-10-11 | 12:55 | log | \| onewire_device.loom \| 12:11 \| 12:13 (157 words incl. 8 data, 4 pairs, worst slack 1446 clocks) \| 12:55 (same runs) \| |
| `lin_master` | 2026-10-11 | 11:59 | log | \| lin_master.loom \| 11:59 (10-11) \| 12:28 (10-11) \| 10-12 23:41 (RTL 6/6 at 10-11 13:09; model 30/30 re-run on final sources 10-12 23:41) \| |
| `lin_master` | 2026-10-11 | 12:28 | log | \| lin_master.loom \| 11:59 (10-11) \| 12:28 (10-11) \| 10-12 23:41 (RTL 6/6 at 10-11 13:09; model 30/30 re-run on final sources 10-12 23:41) \| |
| `lin_master` | 2026-10-11 | 13:09 | log | \| lin_master.loom \| 11:59 (10-11) \| 12:28 (10-11) \| 10-12 23:41 (RTL 6/6 at 10-11 13:09; model 30/30 re-run on final sources 10-12 23:41) \| |
| `lin_slave` | 2026-10-11 | 12:40 | log | \| lin_slave.loom \| 12:40 (10-11) \| 12:44 (10-11) \| 10-12 23:41 (same runs) \| |
| `lin_slave` | 2026-10-11 | 12:44 | log | \| lin_slave.loom \| 12:40 (10-11) \| 12:44 (10-11) \| 10-12 23:41 (same runs) \| |
| `lin_slave` | 2026-10-11 | 13:09 | log | \| lin_master.loom \| 11:59 (10-11) \| 12:28 (10-11) \| 10-12 23:41 (RTL 6/6 at 10-11 13:09; model 30/30 re-run on final sources 10-12 23:41) \| |
| `hdlc_loopback` | 2026-10-11 | 12:16 | log | \| hdlc_loopback \| 12:16 \| 12:35 (both threads) \| 13:09 (model 13:08, RTL 13:09) \| |
| `hdlc_loopback` | 2026-10-11 | 12:35 | log | \| hdlc_loopback \| 12:16 \| 12:35 (both threads) \| 13:09 (model 13:08, RTL 13:09) \| |
| `hdlc_loopback` | 2026-10-11 | 13:09 | log | \| hdlc_loopback \| 12:16 \| 12:35 (both threads) \| 13:09 (model 13:08, RTL 13:09) \| |
| `wiegand_reader` | 2026-10-28 | 23:15 | log | - reader: first line 23:15, assembled clean 23:18 (107 words, 37 pairs, worst slack 4 at .tick 100), green both backends 23:34 |
| `wiegand_reader` | 2026-10-28 | 23:18 | log | - reader: first line 23:15, assembled clean 23:18 (107 words, 37 pairs, worst slack 4 at .tick 100), green both backends 23:34 |
| `wiegand_reader` | 2026-10-28 | 23:34 | log | - reader: first line 23:15, assembled clean 23:18 (107 words, 37 pairs, worst slack 4 at .tick 100), green both backends 23:34 |
| `wiegand_panel` | 2026-10-28 | 23:19 | log | - panel: first line 23:19, assembled clean 23:21 (109 words, no deadline pairs by design), green both backends 23:34 |
| `wiegand_panel` | 2026-10-28 | 23:21 | log | - panel: first line 23:19, assembled clean 23:21 (109 words, no deadline pairs by design), green both backends 23:34 |
| `wiegand_panel` | 2026-10-28 | 23:34 | log | - reader: first line 23:15, assembled clean 23:18 (107 words, 37 pairs, worst slack 4 at .tick 100), green both backends 23:34 |
| `dmx_controller` | 2026-10-28 | 23:19 | log | \| dmx_controller \| 2026-10-28 23:19 \| 2026-10-28 23:23 \| 2026-10-28 23:40 \| |
| `dmx_controller` | 2026-10-28 | 23:23 | log | \| dmx_controller \| 2026-10-28 23:19 \| 2026-10-28 23:23 \| 2026-10-28 23:40 \| |
| `dmx_controller` | 2026-10-28 | 23:40 | log | \| dmx_controller \| 2026-10-28 23:19 \| 2026-10-28 23:23 \| 2026-10-28 23:40 \| |
| `dmx_fixture` | 2026-10-28 | 23:24 | log | \| dmx_fixture \| 2026-10-28 23:24 \| 2026-10-28 23:28 \| 2026-10-28 23:40 \| |
| `dmx_fixture` | 2026-10-28 | 23:28 | log | \| dmx_fixture \| 2026-10-28 23:24 \| 2026-10-28 23:28 \| 2026-10-28 23:40 \| |
| `dmx_fixture` | 2026-10-28 | 23:40 | log | \| dmx_fixture \| 2026-10-28 23:24 \| 2026-10-28 23:28 \| 2026-10-28 23:40 \| |
| `dshot_tx` | 2026-10-28 | 23:22 | log | - dshot_tx: first line 23:22, assembled clean 23:24 (loop reworked 23:28); green on the model 23:33. |
| `dshot_tx` | 2026-10-28 | 23:24 | log | - dshot_tx: first line 23:22, assembled clean 23:24 (loop reworked 23:28); green on the model 23:33. |
| `dshot_tx` | 2026-10-28 | 23:45 | log | clean 23:24, model green 23:33, RTL green 23:45; dshot_bidir first line |
| `dshot_bidir` | 2026-10-28 | 23:25 | log | - dshot_bidir: first line 23:25, assembled clean 23:27 (final 23:39); green on the model 23:39. |
| `dshot_bidir` | 2026-10-28 | 23:27 | log | - dshot_bidir: first line 23:25, assembled clean 23:27 (final 23:39); green on the model 23:39. |
| `dshot_bidir` | 2026-10-28 | 23:45 | log | clean 23:24, model green 23:33, RTL green 23:45; dshot_bidir first line |
| `sent_tx` | 2026-11-02 | 23:20 | log | \| sent_tx \| 23:20 \| 23:26 \| 23:46 (model 23:41) \| |
| `sent_tx` | 2026-11-02 | 23:26 | log | \| sent_tx \| 23:20 \| 23:26 \| 23:46 (model 23:41) \| |
| `sent_tx` | 2026-11-02 | 23:46 | log | \| sent_tx \| 23:20 \| 23:26 \| 23:46 (model 23:41) \| |
| `sent_rx` | 2026-11-02 | 23:29 | log | \| sent_rx \| 23:29 \| 23:33 \| 23:46 (model 23:41) \| |
| `sent_rx` | 2026-11-02 | 23:33 | log | \| sent_rx \| 23:29 \| 23:33 \| 23:46 (model 23:41) \| |
| `sent_rx` | 2026-11-02 | 23:46 | log | \| sent_rx \| 23:29 \| 23:33 \| 23:46 (model 23:41) \| |
| `bridge_uart_dmx` | 2026-11-02 | 23:27 | log | - 2026-11-02 23:27 X2 done: design note below, `check_triple.py` (420 |
| `bridge_uart_dmx` | 2026-11-02 | 23:29 | log | - 2026-11-02 23:29 X3 done: `firmware/bridge_uart_dmx.loom` (first line |
| `bridge_uart_dmx` | 2026-11-02 | 23:50 | log | - 2026-11-02 23:50 RTL module green: TESTS=2 PASS=2 FAIL=0, 288 s of |
| `dali_controller` | 2026-11-02 | 23:25 | log | \| dali_controller \| 23:25 \| 23:27 \| 23:45 (model 23:38, RTL 23:45) \| |
| `dali_controller` | 2026-11-02 | 23:27 | log | \| dali_controller \| 23:25 \| 23:27 \| 23:45 (model 23:38, RTL 23:45) \| |
| `dali_controller` | 2026-11-02 | 23:45 | log | \| dali_controller \| 23:25 \| 23:27 \| 23:45 (model 23:38, RTL 23:45) \| |
| `dali_gear` | 2026-11-02 | 23:28 | log | \| dali_gear \| 23:28 \| 23:29 \| 23:45 (model 23:39, RTL 23:45) \| |
| `dali_gear` | 2026-11-02 | 23:29 | log | \| dali_gear \| 23:28 \| 23:29 \| 23:45 (model 23:39, RTL 23:45) \| |
| `dali_gear` | 2026-11-02 | 23:45 | log | \| dali_gear \| 23:28 \| 23:29 \| 23:45 (model 23:39, RTL 23:45) \| |
| `dcc_station` | 2026-11-02 | 23:23 | log | \| dcc_station \| 2026-11-02 23:23 \| 2026-11-02 23:24 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `dcc_station` | 2026-11-02 | 23:24 | log | \| dcc_station \| 2026-11-02 23:23 \| 2026-11-02 23:24 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `dcc_station` | 2026-11-02 | 00:10 | log | \| dcc_station \| 2026-11-02 23:23 \| 2026-11-02 23:24 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `dcc_decoder` | 2026-11-02 | 23:25 | log | \| dcc_decoder \| 2026-11-02 23:25 \| 2026-11-02 23:28 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `dcc_decoder` | 2026-11-02 | 23:28 | log | \| dcc_decoder \| 2026-11-02 23:25 \| 2026-11-02 23:28 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `dcc_decoder` | 2026-11-02 | 00:10 | log | \| dcc_decoder \| 2026-11-02 23:25 \| 2026-11-02 23:28 \| 2026-11-03 00:10 (final trimmed RTL run; first green both 23:56) \| |
| `ir_rc_tx` | 2026-11-02 | 23:20 | log | \| ir_rc_tx \| 23:20 \| 23:24 \| 00:02 (model 23:58, RTL 00:02) \| |
| `ir_rc_tx` | 2026-11-02 | 23:24 | log | \| ir_rc_tx \| 23:20 \| 23:24 \| 00:02 (model 23:58, RTL 00:02) \| |
| `ir_rc_tx` | 2026-11-02 | 00:02 | log | \| ir_rc_tx \| 23:20 \| 23:24 \| 00:02 (model 23:58, RTL 00:02) \| |
| `ir_rc_rx` | 2026-11-02 | 23:27 | log | \| ir_rc_rx \| 23:27 \| 23:34 \| 00:02 (model 23:58, RTL 00:02) \| |
| `ir_rc_rx` | 2026-11-02 | 23:34 | log | \| ir_rc_rx \| 23:27 \| 23:34 \| 00:02 (model 23:58, RTL 00:02) \| |
| `ir_rc_rx` | 2026-11-02 | 00:02 | log | \| ir_rc_rx \| 23:27 \| 23:34 \| 00:02 (model 23:58, RTL 00:02) \| |
| `hot_swap_dshot` | 2026-11-03 | 00:47 | log | 8 clocks, 0 errors 0 warnings. (00:47 first line written; 00:48 clean) |
| `hot_swap_dshot` | 2026-11-03 | 00:48 | log | - [x] X3 Sources, `--strict`, word map (00:48) |
| `hot_swap_dshot` | 2026-11-03 | 01:00 | log | PASS 103 s wall, 5.02 ms sim = 251k clocks, 01:00) |
| `modbus_server` | 2026-11-03 | 00:47 | log | \| modbus_server \| 2026-11-03 00:47 \| 2026-11-03 00:55 \| 2026-11-03 01:27 (model 01:07, RTL 01:27) \| |
| `modbus_server` | 2026-11-03 | 00:55 | log | \| modbus_server \| 2026-11-03 00:47 \| 2026-11-03 00:55 \| 2026-11-03 01:27 (model 01:07, RTL 01:27) \| |
| `modbus_server` | 2026-11-03 | 01:27 | log | \| modbus_server \| 2026-11-03 00:47 \| 2026-11-03 00:55 \| 2026-11-03 01:27 (model 01:07, RTL 01:27) \| |
| `modbus_client` | 2026-11-03 | 00:58 | log | \| modbus_client \| 2026-11-03 00:58 \| 2026-11-03 01:00 \| 2026-11-03 01:27 (model 01:14, RTL 01:27) \| |
| `modbus_client` | 2026-11-03 | 01:00 | log | \| modbus_client \| 2026-11-03 00:58 \| 2026-11-03 01:00 \| 2026-11-03 01:27 (model 01:14, RTL 01:27) \| |
| `modbus_client` | 2026-11-03 | 01:27 | log | \| modbus_client \| 2026-11-03 00:58 \| 2026-11-03 01:00 \| 2026-11-03 01:27 (model 01:14, RTL 01:27) \| |
| `sdi12_recorder` | 2026-11-03 | 00:45 | log | \| sdi12_recorder \| 2026-11-03 00:45 \| 2026-11-03 00:54 (WAKE change 01:45, clean) \| model 01:47, RTL 01:52 \| |
| `sdi12_recorder` | 2026-11-03 | 00:54 | log | \| sdi12_recorder \| 2026-11-03 00:45 \| 2026-11-03 00:54 (WAKE change 01:45, clean) \| model 01:47, RTL 01:52 \| |
| `sdi12_recorder` | 2026-11-03 | 01:52 | log | \| sdi12_recorder \| 2026-11-03 00:45 \| 2026-11-03 00:54 (WAKE change 01:45, clean) \| model 01:47, RTL 01:52 \| |
| `sdi12_sensor` | 2026-11-03 | 00:55 | log | \| sdi12_sensor \| 2026-11-03 00:55 \| 2026-11-03 00:57 \| model 01:47, RTL 01:52 \| |
| `sdi12_sensor` | 2026-11-03 | 00:57 | log | \| sdi12_sensor \| 2026-11-03 00:55 \| 2026-11-03 00:57 \| model 01:47, RTL 01:52 \| |
| `sdi12_sensor` | 2026-11-03 | 01:52 | log | \| sdi12_sensor \| 2026-11-03 00:55 \| 2026-11-03 00:57 \| model 01:47, RTL 01:52 \| |
| `quad_decoder` | 2026-11-03 | 01:08 | log | \| quad_decoder \| 01:08 \| 01:12 \| 01:43 (model 01:24) \| |
| `quad_decoder` | 2026-11-03 | 01:12 | log | \| quad_decoder \| 01:08 \| 01:12 \| 01:43 (model 01:24) \| |
| `quad_decoder` | 2026-11-03 | 01:43 | log | \| quad_decoder \| 01:08 \| 01:12 \| 01:43 (model 01:24) \| |
| `quad_generator` | 2026-11-03 | 01:14 | log | \| quad_generator \| 01:14 \| 01:16 (SETD 2 fix 01:38) \| 01:43 (model 01:38) \| |
| `quad_generator` | 2026-11-03 | 01:16 | log | \| quad_generator \| 01:14 \| 01:16 (SETD 2 fix 01:38) \| 01:43 (model 01:38) \| |
| `quad_generator` | 2026-11-03 | 01:43 | log | \| quad_generator \| 01:14 \| 01:16 (SETD 2 fix 01:38) \| 01:43 (model 01:38) \| |
| `mdio_manager` | 2026-11-03 | 01:10 | log | \| mdio_manager \| 01:10 \| 01:12 (final 66 words 01:37) \| 01:42 \| |
| `mdio_manager` | 2026-11-03 | 01:12 | log | \| mdio_manager \| 01:10 \| 01:12 (final 66 words 01:37) \| 01:42 \| |
| `mdio_manager` | 2026-11-03 | 01:42 | log | \| mdio_manager \| 01:10 \| 01:12 (final 66 words 01:37) \| 01:42 \| |
| `mdio_phy` | 2026-11-03 | 01:16 | log | \| mdio_phy \| 01:16 \| 01:22 (final 123+32 words 01:37) \| 01:42 \| |
| `mdio_phy` | 2026-11-03 | 01:22 | log | \| mdio_phy \| 01:16 \| 01:22 (final 123+32 words 01:37) \| 01:42 \| |
| `mdio_phy` | 2026-11-03 | 01:42 | log | \| mdio_phy \| 01:16 \| 01:22 (final 123+32 words 01:37) \| 01:42 \| |
| `i2s_tx` | 2026-11-03 | 02:39 | log | - 02:39 i2s_tx.loom first line written; 02:41 assembled clean with |
| `i2s_tx` | 2026-11-03 | 02:41 | log | - 02:39 i2s_tx.loom first line written; 02:41 assembled clean with |
| `i2s_tx` | 2026-11-03 | 02:55 | log | - 02:52-02:55 RTL (v1 of i2s_tx): 6 of 6 pass, 122 s, 5.63 ms simulated |
| `pdm_rx` | 2026-11-03 | 02:42 | log | - 02:42 pdm_rx.loom first line written; 02:44 assembled clean with |
| `pdm_rx` | 2026-11-03 | 02:44 | log | - 02:42 pdm_rx.loom first line written; 02:44 assembled clean with |
| `pdm_rx` | 2026-11-03 | 02:55 | log | 02:55-02:57 (v2), green on both backends 02:59. pdm_rx first line 02:42, |
| `bridge_wiegand_uart` | 2026-11-03 | 02:37 | log | - 2026-11-03 02:43 X3: firmware/bridge_wiegand_uart.loom assembles --strict, no diagnostic (first line written 02:37, clean 02:43). Thread 0 122 words (no WAITD pairs, timeouts only, as wiegand_panel) |
| `bridge_wiegand_uart` | 2026-11-03 | 02:43 | log | - 2026-11-03 02:43 X3: firmware/bridge_wiegand_uart.loom assembles --strict, no diagnostic (first line written 02:37, clean 02:43). Thread 0 122 words (no WAITD pairs, timeouts only, as wiegand_panel) |
| `bridge_wiegand_uart` | 2026-11-03 | 02:54 | log | - 2026-11-03 02:54 X4 done: RTL green, 2 of 2 (test_bridge_sends_26_and_34_bit_cards_as_lines 3.66 ms sim = 183 k clocks, 100 s; test_bridge_threads_do_not_disturb_each_other 6.89 ms = 345 k clocks, 1 |
| `bridge_ir_ws2812` | 2026-11-03 | 03:54 | log | - 2026-11-03 03:56 X3 done. firmware/bridge_ir_ws2812.loom (first line 03:54, assembled clean --strict 03:56): thread 1 49 pairs, 0 unbounded, 0 infeasible, worst slack 8 clocks; thread 0 no WAITD pai |
| `bridge_ir_ws2812` | 2026-11-03 | 03:56 | log | - 2026-11-03 03:56 X3 done. firmware/bridge_ir_ws2812.loom (first line 03:54, assembled clean --strict 03:56): thread 1 49 pairs, 0 unbounded, 0 infeasible, worst slack 8 clocks; thread 0 no WAITD pai |
| `bridge_ir_ws2812` | 2026-11-03 | 04:15 | log | - 2026-11-03 04:16 RTL: TESTS=2 PASS=2 (frame+repeat 7.24 ms sim / 168 s; edges same with/without IR 10.03 ms / 233 s; 863 k clocks in all, about 12 % over the 770 k guide; the edge test's two 150 k-c |
| `bridge_dshot_uart` | 2026-11-04 | 00:47 | log | - 2026-11-04 00:47 ET: program first line written. |
| `bridge_dshot_uart` | 2026-11-04 | 00:50 | log | - 2026-11-04 00:50 ET: X2 done, assembled `--strict` clean: 279 words, |
| `bridge_dshot_uart` | 2026-11-04 | 01:06 | log | - 2026-11-04 01:06 ET: RTL (Icarus/cocotb), module only: TESTS=3 PASS=3 |
| `arinc429_tx` | 2026-11-04 | 00:51 | log | \| arinc429_tx \| 2026-11-04 00:51 \| 2026-11-04 00:53 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `arinc429_tx` | 2026-11-04 | 00:53 | log | \| arinc429_tx \| 2026-11-04 00:51 \| 2026-11-04 00:53 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `arinc429_tx` | 2026-11-04 | 01:07 | log | \| arinc429_tx \| 2026-11-04 00:51 \| 2026-11-04 00:53 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `arinc429_rx` | 2026-11-04 | 00:55 | log | \| arinc429_rx \| 2026-11-04 00:55 \| 2026-11-04 00:55 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `arinc429_rx` | 2026-11-04 | 00:55 | log | \| arinc429_rx \| 2026-11-04 00:55 \| 2026-11-04 00:55 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `arinc429_rx` | 2026-11-04 | 01:07 | log | \| arinc429_rx \| 2026-11-04 00:55 \| 2026-11-04 00:55 \| 2026-11-04 05:10 (model 01:07, RTL 05:10) \| |
| `mil1553_bc` | 2026-11-04 | 01:01 | log | - 2026-11-04 01:01 mil1553_bc.loom first line written. |
| `mil1553_bc` | 2026-11-04 | 01:03 | log | - 2026-11-04 01:03 X2 done: mil1553_bc.loom assembles --strict clean, 216 |
| `mil1553_bc` | 2026-11-04 | 23:25 | log | - 2026-11-04 23:25 session 2. WSL answers again. One test bug fixed (the |
| `mil1553_rt` | 2026-11-04 | 01:04 | log | - 2026-11-04 01:04 mil1553_rt.loom first line written. |
| `mil1553_rt` | 2026-11-04 | 01:06 | log | - 2026-11-04 01:06 X3 done (assembly): mil1553_rt.loom --strict clean, 287 |
| `mil1553_rt` | 2026-11-04 | 23:25 | log | - 2026-11-04 23:25 session 2. WSL answers again. One test bug fixed (the |
| `biss_master` | 2026-11-04 | 00:57 | log | \| biss_master \| 00:57 (11-04) \| 01:00 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `biss_master` | 2026-11-04 | 01:00 | log | \| biss_master \| 00:57 (11-04) \| 01:00 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `biss_master` | 2026-11-04 | 23:14 | log | \| biss_master \| 00:57 (11-04) \| 01:00 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `biss_slave` | 2026-11-04 | 01:01 | log | \| biss_slave \| 01:01 (11-04) \| 01:04 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `biss_slave` | 2026-11-04 | 01:04 | log | \| biss_slave \| 01:01 (11-04) \| 01:04 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `biss_slave` | 2026-11-04 | 23:14 | log | \| biss_slave \| 01:01 (11-04) \| 01:04 (11-04) \| 23:24 (11-04; model 23:14, RTL 23:24) \| |
| `sbus_rx` | 2026-11-04 | 00:57 | log | - sbus_rx: 00:57 / 00:59 / 23:23 |
| `sbus_rx` | 2026-11-04 | 00:59 | log | - sbus_rx: 00:57 / 00:59 / 23:23 |
| `sbus_rx` | 2026-11-04 | 01:12 | log | - 2026-11-04 05:11 the background pytest (holds_the_servos, full_rate, assemble) started 01:12 produced no output; at 05:11 every wsl call fails with 'Catastrophic failure Wsl/Service/E_UNEXPECTED' (t |
| `sbus_tx` | 2026-11-04 | 00:59 | log | - sbus_tx: 00:59 / 01:00 / 23:23 |
| `sbus_tx` | 2026-11-04 | 01:00 | log | - sbus_tx: 00:59 / 01:00 / 23:23 |
| `sbus_tx` | 2026-11-04 | 01:12 | log | - 2026-11-04 05:11 the background pytest (holds_the_servos, full_rate, assemble) started 01:12 produced no output; at 05:11 every wsl call fails with 'Catastrophic failure Wsl/Service/E_UNEXPECTED' (t |
| `bridge_sbus_servo` | 2026-11-04 | 01:01 | log | - bridge_sbus_servo: 01:01 / 01:03 / 23:23 |
| `bridge_sbus_servo` | 2026-11-04 | 01:03 | log | - bridge_sbus_servo: 01:01 / 01:03 / 23:23 |
| `bridge_sbus_servo` | 2026-11-04 | 01:12 | log | Late edits not yet re-run: bridge_sbus_servo.loom header comment wording only (no code change since its tests passed at 01:12). |
| `dht22_host` | 2026-11-04 | 00:52 | log | \| dht22_host \| 2026-11-04 00:52 \| 2026-11-04 00:53 \| model 01:05, RTL 01:11 \| |
| `dht22_host` | 2026-11-04 | 00:53 | log | \| dht22_host \| 2026-11-04 00:52 \| 2026-11-04 00:53 \| model 01:05, RTL 01:11 \| |
| `dht22_host` | 2026-11-04 | 01:11 | log | \| dht22_host \| 2026-11-04 00:52 \| 2026-11-04 00:53 \| model 01:05, RTL 01:11 \| |
| `dht22_sensor` | 2026-11-04 | 00:53 | log | \| dht22_sensor \| 2026-11-04 00:53 \| 2026-11-04 00:54 \| model 01:05, RTL 01:08 \| |
| `dht22_sensor` | 2026-11-04 | 00:54 | log | \| dht22_sensor \| 2026-11-04 00:53 \| 2026-11-04 00:54 \| model 01:05, RTL 01:08 \| |
| `dht22_sensor` | 2026-11-04 | 01:08 | log | \| dht22_sensor \| 2026-11-04 00:53 \| 2026-11-04 00:54 \| model 01:05, RTL 01:08 \| |
| `hx711_host` | 2026-11-05 | 01:27 | log | \| hx711_host \| 2026-11-05 01:27 \| 2026-11-05 01:28 \| 2026-11-05 01:59 \| |
| `hx711_host` | 2026-11-05 | 01:28 | log | \| hx711_host \| 2026-11-05 01:27 \| 2026-11-05 01:28 \| 2026-11-05 01:59 \| |
| `hx711_host` | 2026-11-05 | 01:59 | log | \| hx711_host \| 2026-11-05 01:27 \| 2026-11-05 01:28 \| 2026-11-05 01:59 \| |
| `hx711_device` | 2026-11-05 | 01:28 | log | \| hx711_device \| 2026-11-05 01:28 \| 2026-11-05 01:29 (rewritten tail: 01:45) \| 2026-11-05 01:59 \| |
| `hx711_device` | 2026-11-05 | 01:29 | log | \| hx711_device \| 2026-11-05 01:28 \| 2026-11-05 01:29 (rewritten tail: 01:45) \| 2026-11-05 01:59 \| |
| `hx711_device` | 2026-11-05 | 01:59 | log | \| hx711_device \| 2026-11-05 01:28 \| 2026-11-05 01:29 (rewritten tail: 01:45) \| 2026-11-05 01:59 \| |
| `tm1637_controller` | 2026-11-05 | 01:22 | log | - tm1637_controller: first line 01:22, assembled clean 01:27, green on both backends: 01:54 |
| `tm1637_controller` | 2026-11-05 | 01:27 | log | - tm1637_controller: first line 01:22, assembled clean 01:27, green on both backends: 01:54 |
| `tm1637_controller` | 2026-11-05 | 01:54 | log | - tm1637_controller: first line 01:22, assembled clean 01:27, green on both backends: 01:54 |
| `tm1637_device` | 2026-11-05 | 01:28 | log | - tm1637_device: first line 01:28, assembled clean 01:31, green on both backends: 01:54 (first version 01:31; reworked report 01:47) |
| `tm1637_device` | 2026-11-05 | 01:31 | log | - tm1637_device: first line 01:28, assembled clean 01:31, green on both backends: 01:54 (first version 01:31; reworked report 01:47) |
| `tm1637_device` | 2026-11-05 | 01:54 | log | - tm1637_device: first line 01:28, assembled clean 01:31, green on both backends: 01:54 (first version 01:31; reworked report 01:47) |
| `ir_sirc_tx` | 2026-11-05 | 01:21 | log | \| ir_sirc_tx \| 01:21 \| 01:25 (76 words, 10 pairs, worst slack 8) \| 01:37 \| |
| `ir_sirc_tx` | 2026-11-05 | 01:25 | log | \| ir_sirc_tx \| 01:21 \| 01:25 (76 words, 10 pairs, worst slack 8) \| 01:37 \| |
| `ir_sirc_tx` | 2026-11-05 | 01:37 | log | \| ir_sirc_tx \| 01:21 \| 01:25 (76 words, 10 pairs, worst slack 8) \| 01:37 \| |
| `ir_sirc_rx` | 2026-11-05 | 01:26 | log | \| ir_sirc_rx \| 01:26 \| 01:28 (109 words, no pairs) \| 01:37 \| |
| `ir_sirc_rx` | 2026-11-05 | 01:28 | log | \| ir_sirc_rx \| 01:26 \| 01:28 (109 words, no pairs) \| 01:37 \| |
| `ir_sirc_rx` | 2026-11-05 | 01:37 | log | \| ir_sirc_rx \| 01:26 \| 01:28 (109 words, no pairs) \| 01:37 \| |
| `knx_device` | 2026-11-05 | 01:21 | log | - knx_device.loom: first line 2026-11-05 01:21, assembled clean 01:32 (final form 02:02 after the pulse-width fix), green on both backends 02:11 (model 02:05, RTL 02:11) |
| `knx_device` | 2026-11-05 | 01:32 | log | - knx_device.loom: first line 2026-11-05 01:21, assembled clean 01:32 (final form 02:02 after the pulse-width fix), green on both backends 02:11 (model 02:05, RTL 02:11) |
| `knx_device` | 2026-11-05 | 02:11 | log | - knx_device.loom: first line 2026-11-05 01:21, assembled clean 01:32 (final form 02:02 after the pulse-width fix), green on both backends 02:11 (model 02:05, RTL 02:11) |
| `iolink_master` | 2026-11-05 | 02:49 | log | \| iolink_master \| 2026-11-05 02:49 \| 2026-11-05 02:51 \| 2026-11-05 03:27 \| |
| `iolink_master` | 2026-11-05 | 02:51 | log | \| iolink_master \| 2026-11-05 02:49 \| 2026-11-05 02:51 \| 2026-11-05 03:27 \| |
| `iolink_master` | 2026-11-05 | 03:27 | log | \| iolink_master \| 2026-11-05 02:49 \| 2026-11-05 02:51 \| 2026-11-05 03:27 \| |
| `iolink_device` | 2026-11-05 | 02:54 | log | \| iolink_device \| 2026-11-05 02:54 \| 2026-11-05 02:59 \| 2026-11-05 03:27 \| |
| `iolink_device` | 2026-11-05 | 02:59 | log | \| iolink_device \| 2026-11-05 02:54 \| 2026-11-05 02:59 \| 2026-11-05 03:27 \| |
| `iolink_device` | 2026-11-05 | 03:27 | log | \| iolink_device \| 2026-11-05 02:54 \| 2026-11-05 02:59 \| 2026-11-05 03:27 \| |
| `cec_initiator` | 2026-11-05 | 23:24 | log | \| cec_initiator \| 2026-11-05 23:24 \| 2026-11-05 23:28 (start-fall fix reassembled 23:55) \| model 2026-11-06 16:57, RTL 17:00 \| |
| `cec_initiator` | 2026-11-05 | 23:28 | log | \| cec_initiator \| 2026-11-05 23:24 \| 2026-11-05 23:28 (start-fall fix reassembled 23:55) \| model 2026-11-06 16:57, RTL 17:00 \| |
| `cec_initiator` | 2026-11-05 | 23:56 | log | (First green on both backends was 2026-11-05 23:56; rerun after the |
| `cec_follower` | 2026-11-05 | 23:30 | log | \| cec_follower \| 2026-11-05 23:30 \| 2026-11-05 23:34 \| model 2026-11-06 16:57, RTL 17:00 \| |
| `cec_follower` | 2026-11-05 | 23:34 | log | \| cec_follower \| 2026-11-05 23:30 \| 2026-11-05 23:34 \| model 2026-11-06 16:57, RTL 17:00 \| |
| `cec_follower` | 2026-11-05 | 23:56 | log | (First green on both backends was 2026-11-05 23:56; rerun after the |
| `hdq_host` | 2026-11-05 | 23:27 | log | \| hdq_host \| 2026-11-05 23:27 \| 23:29 \| 2026-11-06 00:10 (model 23:45, RTL 23:58 first run) \| |
| `hdq_host` | 2026-11-05 | 23:29 | log | - 23:29 X2 done: hdq_host.loom assembles --strict with no diagnostic at |
| `hdq_host` | 2026-11-05 | 00:10 | log | \| hdq_host \| 2026-11-05 23:27 \| 23:29 \| 2026-11-06 00:10 (model 23:45, RTL 23:58 first run) \| |
| `hdq_gauge` | 2026-11-05 | 23:30 | log | \| hdq_gauge \| 2026-11-05 23:30 \| 23:33 \| 2026-11-06 00:10 (model 23:45, RTL 23:58 first run) \| |
| `hdq_gauge` | 2026-11-05 | 23:33 | log | - 23:33 X3 done: hdq_gauge.loom clean. First try had two unbounded pairs: |
| `hdq_gauge` | 2026-11-05 | 00:10 | log | \| hdq_gauge \| 2026-11-05 23:30 \| 23:33 \| 2026-11-06 00:10 (model 23:45, RTL 23:58 first run) \| |
| `joybus_host` | 2026-11-05 | 23:27 | log | - joybus_host: first line 2026-11-05 23:27, strict clean 23:31, green on both backends 23:58 (re-confirmed 2026-11-06 17:00). |
| `joybus_host` | 2026-11-05 | 23:31 | log | - 2026-11-05 23:31 X2 joybus_host.loom written and `--strict` clean (164 |
| `joybus_host` | 2026-11-05 | 23:58 | log | - joybus_host: first line 2026-11-05 23:27, strict clean 23:31, green on both backends 23:58 (re-confirmed 2026-11-06 17:00). |
| `joybus_device` | 2026-11-05 | 23:32 | log | - joybus_device: first line 2026-11-05 23:32, strict clean 23:33, green on both backends 23:58 (re-confirmed 2026-11-06 17:00). |
| `joybus_device` | 2026-11-05 | 23:33 | log | - joybus_device: first line 2026-11-05 23:32, strict clean 23:33, green on both backends 23:58 (re-confirmed 2026-11-06 17:00). |
| `joybus_device` | 2026-11-05 | 23:58 | log | - joybus_device: first line 2026-11-05 23:32, strict clean 23:33, green on both backends 23:58 (re-confirmed 2026-11-06 17:00). |
| `irda_sir_tx` | 2026-11-05 | 23:26 | log | - irda_sir_tx: first line 2026-11-05 23:26; assembled clean (--strict, 0 diagnostics, 64 words, 28 pairs, worst slack 24 clocks at .tick 16, 1 bounded POP) 2026-11-05 23:27; green on model and RTL 202 |
| `irda_sir_tx` | 2026-11-05 | 23:27 | log | - 2026-11-05 23:27 X2 done: firmware/irda_sir_tx.loom (64 words). Sources: Vishay 82513 rev 1.5 (IrPHY 1.4 tables 2, 3; saved in src/), Cirrus DS785UM1 15.2.2; IrPHY_1p4.pdf at irda.org gave HTTP 522. |
| `irda_sir_tx` | 2026-11-05 | 23:42 | log | - irda_sir_tx: first line 2026-11-05 23:26; assembled clean (--strict, 0 diagnostics, 64 words, 28 pairs, worst slack 24 clocks at .tick 16, 1 bounded POP) 2026-11-05 23:27; green on model and RTL 202 |
| `irda_sir_rx` | 2026-11-05 | 23:28 | log | - 2026-11-05 23:28 X3 done: firmware/irda_sir_rx.loom (38 words). Next: X4 tools/protomodels/irda.py. |
| `irda_sir_rx` | 2026-11-05 | 23:28 | log | - 2026-11-05 23:28 X3 done: firmware/irda_sir_rx.loom (38 words). Next: X4 tools/protomodels/irda.py. |
| `irda_sir_rx` | 2026-11-05 | 23:42 | log | - irda_sir_rx: first line 2026-11-05 23:28; assembled clean (--strict, 0 diagnostics, 38 words, no deadline pairs: timeouts only, 1 bounded PUSH) 2026-11-05 23:28; green on model and RTL 2026-11-05 23 |
| `bridge_uart_irda` | 2026-11-05 | 23:37 | log | - bridge_uart_irda: first line 2026-11-05 23:37; assembled clean (--strict, 0 diagnostics) 2026-11-05 23:38; green on model and RTL 2026-11-05 23:42 (re-checked 2026-11-06 16:54) |
| `bridge_uart_irda` | 2026-11-05 | 23:38 | log | - 2026-11-05 23:38 X6 done: firmware/bridge_uart_irda.loom (129 words: thread 0 59 at 0x000 with a 16-word ring + HEAD/TAIL, thread 1 70 at 0x080; 4 + 35 pairs, worst slack 48 / 20 clocks at .tick 16) |
| `bridge_uart_irda` | 2026-11-05 | 23:42 | log | - bridge_uart_irda: first line 2026-11-05 23:37; assembled clean (--strict, 0 diagnostics) 2026-11-05 23:38; green on model and RTL 2026-11-05 23:42 (re-checked 2026-11-06 16:54) |
| `adb_host` | 2026-11-05 | 23:29 | log | \| adb_host \| 2026-11-05 23:29 \| 2026-11-05 23:33 \| 2026-11-05 23:45 \| 2026-11-06 00:03 (rerun 00:19) \| |
| `adb_host` | 2026-11-05 | 23:33 | log | \| adb_host \| 2026-11-05 23:29 \| 2026-11-05 23:33 \| 2026-11-05 23:45 \| 2026-11-06 00:03 (rerun 00:19) \| |
| `adb_host` | 2026-11-05 | 00:03 | log | \| adb_host \| 2026-11-05 23:29 \| 2026-11-05 23:33 \| 2026-11-05 23:45 \| 2026-11-06 00:03 (rerun 00:19) \| |
| `adb_device` | 2026-11-05 | 23:34 | log | \| adb_device \| 2026-11-05 23:34 \| 2026-11-05 23:36 \| 2026-11-05 23:53 \| 2026-11-06 00:19 (rerun after the Tlt restart) \| |
| `adb_device` | 2026-11-05 | 23:36 | log | \| adb_device \| 2026-11-05 23:34 \| 2026-11-05 23:36 \| 2026-11-05 23:53 \| 2026-11-06 00:19 (rerun after the Tlt restart) \| |
| `adb_device` | 2026-11-05 | 00:19 | log | \| adb_device \| 2026-11-05 23:34 \| 2026-11-05 23:36 \| 2026-11-05 23:53 \| 2026-11-06 00:19 (rerun after the Tlt restart) \| |
| `hd44780_4bit` | 2026-11-05 | 23:31 | log | X2 started 23:31 (hd44780_4bit.loom first line). |
| `hd44780_4bit` | 2026-11-05 | 23:33 | log | - hd44780_4bit.loom: first line 23:31 EST 2026-11-05; assembled --strict clean 23:33 (6 pairs, worst slack 38 at US 50; proved down to US 12). |
| `hd44780_4bit` | 2026-11-05 | 23:47 | log | - 23:47 EST: RTL run of test_fw_hd44780 (before the bridge): TESTS=5 PASS=5, 243 s wall, 12.6 ms sim |
| `bridge_uart_lcd` | 2026-11-05 | 23:44 | log | - bridge_uart_lcd.loom: first line 23:44; assembled --strict clean 23:46 (t0 6 pairs slack 38, t1 4 pairs slack 48 at tick 16); green on the model 23:48, on the RTL 23:59 (bridge test 187 s wall). |
| `bridge_uart_lcd` | 2026-11-05 | 23:46 | log | - bridge_uart_lcd.loom: first line 23:44; assembled --strict clean 23:46 (t0 6 pairs slack 38, t1 4 pairs slack 48 at tick 16); green on the model 23:48, on the RTL 23:59 (bridge test 187 s wall). |
| `bridge_uart_lcd` | 2026-11-05 | 23:59 | log | - bridge_uart_lcd.loom: first line 23:44; assembled --strict clean 23:46 (t0 6 pairs slack 38, t1 4 pairs slack 48 at tick 16); green on the model 23:48, on the RTL 23:59 (bridge test 187 s wall). |
| `psi5_sensor` | 2026-11-07 | 01:44 | log | \| psi5_sensor \| 2026-11-07 01:44 \| 2026-11-07 01:46 (final form 01:55) \| 2026-11-07 02:07 \| |
| `psi5_sensor` | 2026-11-07 | 01:46 | log | \| psi5_sensor \| 2026-11-07 01:44 \| 2026-11-07 01:46 (final form 01:55) \| 2026-11-07 02:07 \| |
| `psi5_sensor` | 2026-11-07 | 02:07 | log | \| psi5_sensor \| 2026-11-07 01:44 \| 2026-11-07 01:46 (final form 01:55) \| 2026-11-07 02:07 \| |
| `psi5_ecu` | 2026-11-07 | 01:46 | log | \| psi5_ecu \| 2026-11-07 01:46 \| 2026-11-07 01:48 (final form 01:57) \| 2026-11-07 02:07 \| |
| `psi5_ecu` | 2026-11-07 | 01:48 | log | \| psi5_ecu \| 2026-11-07 01:46 \| 2026-11-07 01:48 (final form 01:57) \| 2026-11-07 02:07 \| |
| `psi5_ecu` | 2026-11-07 | 02:07 | log | \| psi5_ecu \| 2026-11-07 01:46 \| 2026-11-07 01:48 (final form 01:57) \| 2026-11-07 02:07 \| |
| `cppm_tx` | 2026-11-07 | 01:35 | log | - 01:38 X2 cppm_tx.loom written (first line 01:35) and assembled --strict |
| `cppm_tx` | 2026-11-07 | 01:38 | log | - 01:38 X2 cppm_tx.loom written (first line 01:35) and assembled --strict |
| `cppm_tx` | 2026-11-07 | 02:04 | log | - 02:04 RTL: 4/4 PASS (test_fw_cppm, LOOM_FW_ONLY, build dir |
| `cppm_rx` | 2026-11-07 | 01:40 | log | - 01:45 X3 cppm_rx.loom written (first line 01:40), assembled --strict clean |
| `cppm_rx` | 2026-11-07 | 01:45 | log | - 01:45 X3 cppm_rx.loom written (first line 01:40), assembled --strict clean |
| `cppm_rx` | 2026-11-07 | 02:04 | log | changes 01:44), green model 01:54, RTL 02:04. cppm_rx first line 01:40, |
| `bell202_mod` | 2026-11-07 | 01:34 | log | \| bell202_mod \| 01:34 \| 01:36 \| 02:08 (model 01:47, RTL 02:00 and 02:08) \| |
| `bell202_mod` | 2026-11-07 | 01:36 | log | \| bell202_mod \| 01:34 \| 01:36 \| 02:08 (model 01:47, RTL 02:00 and 02:08) \| |
| `bell202_mod` | 2026-11-07 | 02:08 | log | \| bell202_mod \| 01:34 \| 01:36 \| 02:08 (model 01:47, RTL 02:00 and 02:08) \| |
| `bell202_demod` | 2026-11-07 | 01:38 | log | \| bell202_demod \| 01:38 \| 01:39 \| 02:08 (model 01:47, RTL 01:55 and 02:08) \| |
| `bell202_demod` | 2026-11-07 | 01:39 | log | \| bell202_demod \| 01:38 \| 01:39 \| 02:08 (model 01:47, RTL 01:55 and 02:08) \| |
| `bell202_demod` | 2026-11-07 | 02:08 | log | \| bell202_demod \| 01:38 \| 01:39 \| 02:08 (model 01:47, RTL 01:55 and 02:08) \| |
| `ds1302_host` | 2026-11-07 | 01:41 | log | \| ds1302_host \| 01:41 \| 01:44 \| 02:25 (RTL 8/8) \| |
| `ds1302_host` | 2026-11-07 | 01:44 | log | \| ds1302_host \| 01:41 \| 01:44 \| 02:25 (RTL 8/8) \| |
| `ds1302_host` | 2026-11-07 | 02:25 | log | \| ds1302_host \| 01:41 \| 01:44 \| 02:25 (RTL 8/8) \| |
| `ds1302_device` | 2026-11-07 | 01:46 | log | \| ds1302_device \| 01:46 \| 01:49 (reworked, final 02:13) \| 02:25 (RTL 8/8) \| |
| `ds1302_device` | 2026-11-07 | 01:49 | log | \| ds1302_device \| 01:46 \| 01:49 (reworked, final 02:13) \| 02:25 (RTL 8/8) \| |
| `ds1302_device` | 2026-11-07 | 02:25 | log | \| ds1302_device \| 01:46 \| 01:49 (reworked, final 02:13) \| 02:25 (RTL 8/8) \| |
| `morse_tx` | 2026-11-07 | 02:59 | log | \| morse_tx \| 02:59 \| 03:02 (strict, no diagnostic; final form 03:05) \| model 03:06; RTL 03:20 \| |
| `morse_tx` | 2026-11-07 | 03:02 | log | \| morse_tx \| 02:59 \| 03:02 (strict, no diagnostic; final form 03:05) \| model 03:06; RTL 03:20 \| |
| `morse_tx` | 2026-11-07 | 03:20 | log | \| morse_tx \| 02:59 \| 03:02 (strict, no diagnostic; final form 03:05) \| model 03:06; RTL 03:20 \| |
| `morse_rx` | 2026-11-07 | 03:07 | log | \| morse_rx \| 03:07 \| 03:08 (strict, no diagnostic) \| model 03:10; RTL 03:20 \| |
| `morse_rx` | 2026-11-07 | 03:08 | log | \| morse_rx \| 03:07 \| 03:08 (strict, no diagnostic) \| model 03:10; RTL 03:20 \| |
| `morse_rx` | 2026-11-07 | 03:20 | log | \| morse_rx \| 03:07 \| 03:08 (strict, no diagnostic) \| model 03:10; RTL 03:20 \| |
| `microwire_host` | 2026-11-07 | 02:57 | log | - microwire_host: first line 02:57, assembled --strict clean 02:59 |
| `microwire_host` | 2026-11-07 | 02:59 | log | - microwire_host: first line 02:57, assembled --strict clean 02:59 |
| `microwire_host` | 2026-11-07 | 03:21 | log | - [x] X7 Green: pytest module 13/13 (03:20), RTL module 9/9 (03:21). Whole tools suite and check_all not run (director runs them at integration, per instruction) |
| `microwire_device` | 2026-11-07 | 02:59 | log | - microwire_device: first line 02:59, assembled --strict clean 03:00 (first design), final design clean 03:13 |
| `microwire_device` | 2026-11-07 | 03:00 | log | - microwire_device: first line 02:59, assembled --strict clean 03:00 (first design), final design clean 03:13 |
| `microwire_device` | 2026-11-07 | 03:21 | log | - [x] X7 Green: pytest module 13/13 (03:20), RTL module 9/9 (03:21). Whole tools suite and check_all not run (director runs them at integration, per instruction) |
| `baudot_tx` | 2026-11-07 | 10:46 | log | - Timestamps (ET): baudot_tx first line 10:46, assembled clean 10:48; |
| `baudot_tx` | 2026-11-07 | 10:48 | log | - Timestamps (ET): baudot_tx first line 10:46, assembled clean 10:48; |
| `baudot_tx` | 2026-11-07 | 11:04 | log | Timestamps (ET): baudot_tx first line 10:46, clean 10:48, green both 11:04; |
| `baudot_rx` | 2026-11-07 | 10:48 | log | baudot_rx first line 10:48, clean 10:49; bridge first line 10:49, clean |
| `baudot_rx` | 2026-11-07 | 10:49 | log | baudot_rx first line 10:48, clean 10:49; bridge first line 10:49, clean |
| `baudot_rx` | 2026-11-07 | 11:04 | log | baudot_rx 10:48 / 10:49 / 11:04; bridge 10:49 / 10:51 / 11:04. |
| `bridge_uart_baudot` | 2026-11-07 | 10:49 | log | baudot_rx first line 10:48, clean 10:49; bridge first line 10:49, clean |
| `bridge_uart_baudot` | 2026-11-07 | 10:51 | log | 10:51. Green on both backends: pending. |
| `bridge_uart_baudot` | 2026-11-07 | 11:04 | log | ## Summary (11:04 ET) |
| `x10_tx` | 2026-11-07 | 10:46 | log | - 10:46 x10_tx first line; 10:47 assembled --strict clean (54 words). |
| `x10_tx` | 2026-11-07 | 10:47 | log | - 10:46 x10_tx first line; 10:47 assembled --strict clean (54 words). |
| `x10_tx` | 2026-11-07 | 11:05 | log | - 11:05 RTL green (4/4); 11:06 final --strict and model run green. |
| `x10_rx` | 2026-11-07 | 10:47 | log | - 10:47 x10_rx first line; 10:48 assembled --strict clean (65 words). |
| `x10_rx` | 2026-11-07 | 10:48 | log | - 10:47 x10_rx first line; 10:48 assembled --strict clean (65 words). |
| `x10_rx` | 2026-11-07 | 11:05 | log | - 11:05 RTL green (4/4); 11:06 final --strict and model run green. |
| `snes_host` | 2026-11-07 | 10:44 | log | \| snes_host \| 10:44 \| 10:46 \| \| |
| `snes_host` | 2026-11-07 | 10:46 | log | \| snes_host \| 10:44 \| 10:46 \| \| |
| `snes_host` | 2026-11-07 | 11:09 | log | \| snes_pad \| 10:47 \| 10:48 \| 11:09 \| |
| `snes_pad` | 2026-11-07 | 10:47 | log | \| snes_pad \| 10:47 \| 10:48 \| 11:09 \| |
| `snes_pad` | 2026-11-07 | 10:48 | log | \| snes_pad \| 10:47 \| 10:48 \| 11:09 \| |
| `snes_pad` | 2026-11-07 | 11:09 | log | \| snes_pad \| 10:47 \| 10:48 \| 11:09 \| |
| `sega6_host` | 2026-11-07 | 10:49 | log | \| sega6_host \| 10:49 \| 10:52 (4 pulses 10:59) \| 11:09 \| |
| `sega6_host` | 2026-11-07 | 10:52 | log | \| sega6_host \| 10:49 \| 10:52 (4 pulses 10:59) \| 11:09 \| |
| `sega6_host` | 2026-11-07 | 11:09 | log | \| sega6_host \| 10:49 \| 10:52 (4 pulses 10:59) \| 11:09 \| |
| `sega6_pad` | 2026-11-07 | 10:52 | log | \| sega6_pad \| 10:52 \| 10:54 \| 11:09 \| |
| `sega6_pad` | 2026-11-07 | 10:54 | log | - 2026-11-07 10:54 X2/X3 done: four programs assemble --strict clean. snes_host 65 w (worst slack 1 clk at TK 25), snes_pad 32 w (no pairs), sega6_host 92 w (worst slack 1), sega6_pad 101 w (no pairs) |
| `sega6_pad` | 2026-11-07 | 11:09 | log | \| sega6_pad \| 10:52 \| 10:54 \| 11:09 \| |
| `em4100_tag` | 2026-11-07 | 10:51 | log | X2 start (first line of em4100_tag.loom): 10:51. |
| `em4100_tag` | 2026-11-07 | 10:52 | log | - 10:52 em4100_tag.loom assembled --strict clean: 97 words (0x100..0x160), no deadline |
| `em4100_tag` | 2026-11-07 | 11:10 | log | - 11:10 full model run: 26 passed, 1 failed (stop bit = 1: the second report after |
| `em4100_reader` | 2026-11-07 | 10:52 | log | pair (no SETD/WAITD: the tag is clocked by RF). em4100_reader.loom first line 10:52, |
| `em4100_reader` | 2026-11-07 | 10:52 | log | pair (no SETD/WAITD: the tag is clocked by RF). em4100_reader.loom first line 10:52, |
| `em4100_reader` | 2026-11-07 | 11:10 | log | - 11:10 full model run: 26 passed, 1 failed (stop bit = 1: the second report after |
| `ax25_tx` | 2026-11-07 | 10:49 | log | - 10:49 ET: ax25_tx.loom first line written. 10:53 assembled --strict clean (162 words; |
| `ax25_tx` | 2026-11-07 | 10:53 | log | - 10:49 ET: ax25_tx.loom first line written. 10:53 assembled --strict clean (162 words; |
| `ax25_tx` | 2026-11-07 | 11:21 | (not found) | |
| `ax25_rx` | 2026-11-07 | 10:54 | log | - 10:54 ET: ax25_rx.loom first line written; 10:55 assembled --strict clean (119 words). |
| `ax25_rx` | 2026-11-07 | 10:55 | log | - 10:54 ET: ax25_rx.loom first line written; 10:55 assembled --strict clean (119 words). |
| `ax25_rx` | 2026-11-07 | 11:21 | (not found) | |
| `pocsag_tx` | 2026-11-07 | 10:58 | log | - pocsag_tx: first line ~10:58; v1 strict clean 11:00; v2 strict clean ~11:13; |
| `pocsag_tx` | 2026-11-07 | 11:00 | log | - pocsag_tx: first line ~10:58; v1 strict clean 11:00; v2 strict clean ~11:13; |
| `pocsag_tx` | 2026-11-07 | 11:24 | log | green on the model 11:15; green on the RTL 11:24. |
| `pocsag_rx` | 2026-11-07 | 11:05 | log | - pocsag_rx: first line ~11:05; strict clean (v2) ~11:15; green on the |
| `pocsag_rx` | 2026-11-07 | 11:15 | log | - pocsag_rx: first line ~11:05; strict clean (v2) ~11:15; green on the |
| `pocsag_rx` | 2026-11-07 | 11:24 | log | green on the model 11:15; green on the RTL 11:24. |
| `hub75` | 2026-11-07 | 11:40 | log | - 11:40 hub75.loom first line written. 11:41 assembled clean with |
| `hub75` | 2026-11-07 | 11:41 | log | - 11:40 hub75.loom first line written. 11:41 assembled clean with |
| `hub75` | 2026-11-07 | 11:49 | log | model 11:47 (first full pass), on RTL 11:49 (run 11:47-11:49); final |
| `vga_bars` | 2026-11-07 | 11:36 | log | Wall clock: vga_bars first line 11:36, clean 11:37, green both 11:52. |
| `vga_bars` | 2026-11-07 | 11:37 | log | Wall clock: vga_bars first line 11:36, clean 11:37, green both 11:52. |
| `vga_bars` | 2026-11-07 | 11:52 | log | Wall clock: vga_bars first line 11:36, clean 11:37, green both 11:52. |
| `vga_sync` | 2026-11-07 | 11:38 | log | line 11:36, clean 11:37; vga_sync first line 11:38, clean 11:39. |
| `vga_sync` | 2026-11-07 | 11:39 | log | line 11:36, clean 11:37; vga_sync first line 11:38, clean 11:39. |
| `vga_sync` | 2026-11-07 | 11:52 | log | vga_sync first line 11:38, clean 11:39, green both 11:52. |
| `iec62056_client` | 2026-11-07 | 11:41 | log | Wall clock (ET): client first line 11:41, clean 11:50, green both 12:10; |
| `iec62056_client` | 2026-11-07 | 11:50 | log | Wall clock (ET): client first line 11:41, clean 11:50, green both 12:10; |
| `iec62056_client` | 2026-11-07 | 12:10 | log | ## Summary (2026-11-07 12:10 ET) |
| `iec62056_meter` | 2026-11-07 | 11:53 | log | meter first line 11:53, clean 11:56, green both 12:10. |
| `iec62056_meter` | 2026-11-07 | 11:56 | log | meter first line 11:53, clean 11:56, green both 12:10. |
| `iec62056_meter` | 2026-11-07 | 12:10 | log | ## Summary (2026-11-07 12:10 ET) |
| `lego_pf_tx` | 2026-11-07 | 11:37 | log | - 11:37 lego_pf_tx first line; 11:39 assembled clean (--strict). |
| `lego_pf_tx` | 2026-11-07 | 11:39 | log | - 11:37 lego_pf_tx first line; 11:39 assembled clean (--strict). |
| `lego_pf_tx` | 2026-11-07 | 12:03 | log | \| lego_pf_tx \| 11:37 \| 11:39 \| 12:03 (first TX scenario passed about 11:45) \| 12:03 \| |
| `lego_pf_rx` | 2026-11-07 | 11:39 | log | - 11:39 lego_pf_rx first line; 11:41 assembled clean (--strict). Next: model tools/protomodels/lego_pf.py. |
| `lego_pf_rx` | 2026-11-07 | 11:41 | log | - 11:39 lego_pf_rx first line; 11:41 assembled clean (--strict). Next: model tools/protomodels/lego_pf.py. |
| `lego_pf_rx` | 2026-11-07 | 12:03 | log | \| lego_pf_rx \| 11:39 \| 11:41 \| 12:03 (RX scenarios first passed about 11:50) \| 12:03 \| |
| `dtmf_gen` | 2026-11-07 | 11:39 | log | - 11:43 ET: X2 dtmf_gen.loom: first line 11:39, assembled --strict clean 11:43 (125 words: 61 code+data |
| `dtmf_gen` | 2026-11-07 | 11:43 | log | - 11:43 ET: X2 dtmf_gen.loom: first line 11:39, assembled --strict clean 11:43 (125 words: 61 code+data |
| `dtmf_gen` | 2026-11-07 | 12:12 | log | Timestamps: dtmf_gen first line 11:39, assembled clean 11:43, model green 12:08, RTL green 12:12. |
| `swim_host` | 2026-11-07 | 11:48 | log | - swim_host:   11:48 / 11:51 / 12:24 (RTL), model green 12:20 |
| `swim_host` | 2026-11-07 | 11:51 | log | - swim_host:   11:48 / 11:51 / 12:24 (RTL), model green 12:20 |
| `swim_host` | 2026-11-07 | 12:24 | log | - swim_host:   11:48 / 11:51 / 12:24 (RTL), model green 12:20 |
| `swim_target` | 2026-11-07 | 11:51 | log | - swim_target: 11:51 / 11:53 / 12:24 (RTL), model green 12:20 |
| `swim_target` | 2026-11-07 | 11:53 | log | - swim_target: 11:51 / 11:53 / 12:24 (RTL), model green 12:20 |
| `swim_target` | 2026-11-07 | 12:24 | log | - swim_target: 11:51 / 11:53 / 12:24 (RTL), model green 12:20 |
| `centronics_host` | 2026-11-07 | 12:35 | log | - 12:35 X1 done. Sources found (all secondary): Tektronix wiki "Parallel |
| `centronics_host` | 2026-11-07 | 12:37 | log | - ~12:35 host program first line written; ~12:37 assembled --strict clean |
| `centronics_host` | 2026-11-07 | 12:50 | log | - 12:50 (read) RTL: 10 of 10 passed, 185.5 s wall, 5.01 ms simulated |
| `centronics_printer` | 2026-11-07 | 12:37 | log | - ~12:35 host program first line written; ~12:37 assembled --strict clean |
| `centronics_printer` | 2026-11-07 | 12:39 | log | - ~12:37 printer program first line; ~12:39 assembled --strict clean |
| `centronics_printer` | 2026-11-07 | 12:50 | log | - 12:50 (read) RTL: 10 of 10 passed, 185.5 s wall, 5.01 ms simulated |
| `gpib_device` | 2026-11-07 | 12:33 | log | - 12:33 X1 done (pin plan below). 12:33 first line of gpib_device.loom. |
| `gpib_device` | 2026-11-07 | 12:41 | log | - 12:41 X2: gpib_device.loom assembles --strict, 196 words, 0 errors, 0 |
| `gpib_device` | 2026-11-07 | 13:03 | log | ## Summary (end 13:03 Eastern, start 12:29; first line 12:33) |
| `zxtape_save` | 2026-11-07 | 12:41 | log | - 12:41 zxtape_save.loom first line; 12:42 assembled --strict clean (90 words, |
| `zxtape_save` | 2026-11-07 | 12:42 | log | - 12:41 zxtape_save.loom first line; 12:42 assembled --strict clean (90 words, |
| `zxtape_save` | 2026-11-07 | 13:06 | log | - 13:06 green: model 13 passed (324 s); RTL 6/6 passed (699 s real, |
| `zxtape_load` | 2026-11-07 | 12:44 | log | - 12:44 zxtape_load.loom first line; 12:45 assembled --strict clean (94 words, |
| `zxtape_load` | 2026-11-07 | 12:45 | log | - 12:44 zxtape_load.loom first line; 12:45 assembled --strict clean (94 words, |
| `zxtape_load` | 2026-11-07 | 13:06 | log | - 13:06 green: model 13 passed (324 s); RTL 6/6 passed (699 s real, |
| `cbm_iec_host` | 2026-11-07 | 12:35 | log | - 12:35 X2 started: cbm_iec_host.loom first line written. |
| `cbm_iec_host` | 2026-11-07 | 12:38 | log | - 12:38 X2 host assembles --strict clean: 180 words (main 0x000.., subroutines 0x100..0x157), 9 deadline pairs, worst slack 190 clocks at .tick 10. Sources fetched: Butterfield COMPUTE! 38 (atarimagaz |
| `cbm_iec_host` | 2026-11-07 | 13:06 | log | - 13:06 RTL: TESTS=5 PASS=5 FAIL=0 (LOOM_FW_ONLY=test_fw_cbm_iec, SIM_BUILD=/home/homa/loom_w076_build), 14.9 ms sim, 543 s real. Green per DAY_2026-11-07.md. Whole tools suite and check_all.sh not ru |
| `cbm_iec_device` | 2026-11-07 | 12:38 | log | - 12:38 X3 started: cbm_iec_device.loom first line written. |
| `cbm_iec_device` | 2026-11-07 | 12:40 | log | - 12:40 X3 device assembles --strict clean: 151 words (main 0x080.., subroutines 0x180..0x1BC), 8 pairs, worst slack 190 clocks. Next: X4 model. |
| `cbm_iec_device` | 2026-11-07 | 13:06 | log | - 13:06 RTL: TESTS=5 PASS=5 FAIL=0 (LOOM_FW_ONLY=test_fw_cbm_iec, SIM_BUILD=/home/homa/loom_w076_build), 14.9 ms sim, 543 s real. Green per DAY_2026-11-07.md. Whole tools suite and check_all.sh not ru |
| `irig_b_gen` | 2026-11-07 | 12:45 | log | - irig_b_gen.loom: first line 12:45, assembled --strict clean 12:47 (160 |
| `irig_b_gen` | 2026-11-07 | 12:47 | log | - irig_b_gen.loom: first line 12:45, assembled --strict clean 12:47 (160 |
| `irig_b_gen` | 2026-11-07 | 13:10 | log | model 13:08, RTL 13:10; rx first line 12:46, clean 12:48, green model 13:08, |
| `irig_b_rx` | 2026-11-07 | 12:46 | log | - irig_b_rx.loom: first line 12:46, assembled --strict clean 12:48 (118 |
| `irig_b_rx` | 2026-11-07 | 12:48 | log | - irig_b_rx.loom: first line 12:46, assembled --strict clean 12:48 (118 |
| `irig_b_rx` | 2026-11-07 | 13:10 | log | model 13:08, RTL 13:10; rx first line 12:46, clean 12:48, green model 13:08, |
| `dcf77_gen` | 2026-11-07 | 12:35 | log | - dcf77_gen: first line ~12:35, assembled clean ~12:40, green on both 13:14 |
| `dcf77_gen` | 2026-11-07 | 12:40 | log | - dcf77_gen: first line ~12:35, assembled clean ~12:40, green on both 13:14 |
| `dcf77_gen` | 2026-11-07 | 13:14 | log | - dcf77_gen: first line ~12:35, assembled clean ~12:40, green on both 13:14 |
| `dcf77_rx` | 2026-11-07 | 12:41 | log | - dcf77_rx: first line ~12:41, assembled clean 12:45, green on both 13:14 |
| `dcf77_rx` | 2026-11-07 | 12:45 | log | - dcf77_rx: first line ~12:41, assembled clean 12:45, green on both 13:14 |
| `dcf77_rx` | 2026-11-07 | 13:14 | log | - dcf77_rx: first line ~12:41, assembled clean 12:45, green on both 13:14 |
| `kcs_enc` | 2026-11-07 | 13:26 | log | - 13:26 kcs_enc.loom first line written. 13:31 assembled --strict clean |
| `kcs_enc` | 2026-11-07 | 13:31 | log | - 13:26 kcs_enc.loom first line written. 13:31 assembled --strict clean |
| `kcs_enc` | 2026-11-07 | 15:48 | log | - 15:48 RTL: TESTS=5 PASS=5 FAIL=0, 502 s wall, 12.72 ms sim (~636 k |
| `kcs_dec` | 2026-11-07 | 13:33 | log | - 13:33 kcs_dec.loom first line written. 13:38 assembled --strict clean |
| `kcs_dec` | 2026-11-07 | 13:38 | log | - 13:33 kcs_dec.loom first line written. 13:38 assembled --strict clean |
| `kcs_dec` | 2026-11-07 | 15:48 | log | - 15:48 RTL: TESTS=5 PASS=5 FAIL=0, 502 s wall, 12.72 ms sim (~636 k |
| `j1708_node` | 2026-11-07 | 13:45 | log | - 13:45 X2 first line written (firmware/j1708_node.loom). |
| `j1708_node` | 2026-11-07 | 14:05 | log | - 14:05 X2 assembled clean with --strict. |
| `j1708_node` | 2026-11-07 | 15:50 | log | - 15:50 X4/X6 6 of 6 passed on the RTL (426 s wall, 568,831 clocks). X5 written. Done. |
| `bldc_6step` | 2026-11-07 | 13:28 | log | - 13:28 ET: first line of firmware/bldc_6step.loom written (program start). |
| `bldc_6step` | 2026-11-07 | 13:30 | log | - 13:30 ET: bldc_6step.loom assembles --strict, 0 diagnostics: 207 words |
| `bldc_6step` | 2026-11-07 | 15:52 | log | - 15:43-15:52 ET: RTL run, LOOM_FW_ONLY=test_fw_bldc: TESTS=7 PASS=7 FAIL=0 |
| `j1850_vpw` | 2026-11-07 | 15:33 | log | program line 15:33 (after the usage-limit pause); assembled clean 15:45; |
| `j1850_vpw` | 2026-11-07 | 15:45 | log | - 15:45 ET: X2 code assembles with --strict and no diagnostic: 290 words |
| `j1850_vpw` | 2026-11-07 | 16:10 | log | - 16:10 ET: RTL: TESTS=8 PASS=8 FAIL=0 (520 s wall, 21.06 ms simulated). |
| `callerid_gen` | 2026-11-07 | 13:28 | log | - 13:28 X2 started (first line of callerid_gen.loom). |
| `callerid_gen` | 2026-11-07 | 15:33 | log | - 15:33 X2 gen assembles --strict clean: 122 words 0x000-0x079, data at |
| `callerid_gen` | 2026-11-07 | 16:11 | log | - 16:11 RTL (LOOM_FW_ONLY=test_fw_callerid): TESTS=2 PASS=2, 1038 s wall |
| `callerid_rx` | 2026-11-07 | 15:35 | log | on the RTL 16:11. callerid_rx first line 15:35, assembled clean 15:38, |
| `callerid_rx` | 2026-11-07 | 15:38 | log | on the RTL 16:11. callerid_rx first line 15:35, assembled clean 15:38, |
| `callerid_rx` | 2026-11-07 | 16:11 | log | on the RTL 16:11. callerid_rx first line 15:35, assembled clean 15:38, |
| `lanc_ctrl` | 2026-11-07 | 16:52 | log | \| lanc_ctrl \| 16:52 \| 16:53 (97 words, 7 pairs, worst slack 89 clocks) \| 17:19 (model 16:59, RTL 17:19) \| |
| `lanc_ctrl` | 2026-11-07 | 16:53 | log | \| lanc_ctrl \| 16:52 \| 16:53 (97 words, 7 pairs, worst slack 89 clocks) \| 17:19 (model 16:59, RTL 17:19) \| |
| `lanc_ctrl` | 2026-11-07 | 17:19 | log | \| lanc_ctrl \| 16:52 \| 16:53 (97 words, 7 pairs, worst slack 89 clocks) \| 17:19 (model 16:59, RTL 17:19) \| |
| `lanc_cam` | 2026-11-07 | 16:53 | log | \| lanc_cam \| 16:53 \| 16:54 (104 words incl. 6 table words, 16 pairs, worst slack 8) \| 17:19 (model 17:00, RTL 17:19) \| |
| `lanc_cam` | 2026-11-07 | 16:54 | log | \| lanc_cam \| 16:53 \| 16:54 (104 words incl. 6 table words, 16 pairs, worst slack 8) \| 17:19 (model 17:00, RTL 17:19) \| |
| `lanc_cam` | 2026-11-07 | 17:19 | log | \| lanc_cam \| 16:53 \| 16:54 (104 words incl. 6 table words, 16 pairs, worst slack 8) \| 17:19 (model 17:00, RTL 17:19) \| |
| `rdm_responder` | 2026-11-07 | 16:56 | log | - 16:56 rdm_responder.loom first line written. 16:58 assembled --strict |
| `rdm_responder` | 2026-11-07 | 16:58 | log | - 16:56 rdm_responder.loom first line written. 16:58 assembled --strict |
| `rdm_responder` | 2026-11-07 | 17:24 | log | --strict clean 16:58; green on the model 17:11; green on the RTL 17:24. |
| `ltc_gen` | 2026-11-07 | 16:47 | log | \| ltc_gen \| 16:47 \| 16:55 (128 words at 17:01 after a re-layout) \| 17:04 (its tests), 17:19 (whole module) \| 17:26 \| |
| `ltc_gen` | 2026-11-07 | 16:55 | log | \| ltc_gen \| 16:47 \| 16:55 (128 words at 17:01 after a re-layout) \| 17:04 (its tests), 17:19 (whole module) \| 17:26 \| |
| `ltc_gen` | 2026-11-07 | 17:26 | log | \| ltc_gen \| 16:47 \| 16:55 (128 words at 17:01 after a re-layout) \| 17:04 (its tests), 17:19 (whole module) \| 17:26 \| |
| `ltc_rx` | 2026-11-07 | 17:00 | log | \| ltc_rx \| 17:00 \| 17:08 \| 17:10 (its tests), 17:19 (whole module) \| 17:26 \| |
| `ltc_rx` | 2026-11-07 | 17:08 | log | \| ltc_rx \| 17:00 \| 17:08 \| 17:10 (its tests), 17:19 (whole module) \| 17:26 \| |
| `ltc_rx` | 2026-11-07 | 17:26 | log | \| ltc_rx \| 17:00 \| 17:08 \| 17:10 (its tests), 17:19 (whole module) \| 17:26 \| |
| `endat_master` | 2026-11-07 | 17:02 | log | - 17:10 ET: X2 endat_master.loom: first line 17:02, --strict clean 17:07 (232 words: |
| `endat_master` | 2026-11-07 | 17:07 | log | - 17:10 ET: X2 endat_master.loom: first line 17:02, --strict clean 17:07 (232 words: |
| `endat_master` | 2026-11-07 | 17:31 | log | - 17:31 ET: RTL (LOOM_FW_ONLY=test_fw_endat) TESTS=11 PASS=11 FAIL=0, 17:18 to 17:31. |
| `endat_encoder` | 2026-11-07 | 17:11 | log | - 17:18 ET: X3 endat_encoder.loom: first line ~17:11, --strict clean ~17:13 (169 words, |
| `endat_encoder` | 2026-11-07 | 17:13 | log | - 17:18 ET: X3 endat_encoder.loom: first line ~17:11, --strict clean ~17:13 (169 words, |
| `endat_encoder` | 2026-11-07 | 17:31 | log | - 17:31 ET: RTL (LOOM_FW_ONLY=test_fw_endat) TESTS=11 PASS=11 FAIL=0, 17:18 to 17:31. |
| `mdb_ctrl` | 2026-11-07 | 16:50 | log | \| mdb_ctrl \| 16:50 \| 16:52 (final 128-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `mdb_ctrl` | 2026-11-07 | 16:52 | log | \| mdb_ctrl \| 16:50 \| 16:52 (final 128-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `mdb_ctrl` | 2026-11-07 | 17:22 | log | \| mdb_ctrl \| 16:50 \| 16:52 (final 128-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `mdb_cashless` | 2026-11-07 | 16:53 | log | \| mdb_cashless \| 16:53 \| 16:56 (final 174-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `mdb_cashless` | 2026-11-07 | 16:56 | log | \| mdb_cashless \| 16:53 \| 16:56 (final 174-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `mdb_cashless` | 2026-11-07 | 17:22 | log | \| mdb_cashless \| 16:53 \| 16:56 (final 174-word form 17:24) \| 17:22 (first form); final form 17:31 \| |
| `kline_tester` | 2026-11-07 | 13:28 | log | - 13:28 ET: kline_tester.loom first line written. |
| `kline_tester` | 2026-11-07 | 15:34 | log | Wall clock (ET, 2026-11-07): kline_tester first line 13:28, assembled clean 15:34 (a usage-limit pause of about 2 h came between), green on both backends 16:10. kline_ecu first line 15:33, assembled c |
| `kline_tester` | 2026-11-07 | 16:10 | log | Wall clock (ET, 2026-11-07): kline_tester first line 13:28, assembled clean 15:34 (a usage-limit pause of about 2 h came between), green on both backends 16:10. kline_ecu first line 15:33, assembled c |
| `kline_ecu` | 2026-11-07 | 15:33 | log | - 15:33 ET: kline_ecu.loom first line written; 15:37 assembles --strict clean, 208 words at 0x100..0x1CF (spills into thread 3), BUF 0x1D7, TABLE 0x1DF..0x1FF. Next: tools/protomodels/kline.py. |
| `kline_ecu` | 2026-11-07 | 15:37 | log | - 15:33 ET: kline_ecu.loom first line written; 15:37 assembles --strict clean, 208 words at 0x100..0x1CF (spills into thread 3), BUF 0x1D7, TABLE 0x1DF..0x1FF. Next: tools/protomodels/kline.py. |
| `kline_ecu` | 2026-11-07 | 16:10 | log | Wall clock (ET, 2026-11-07): kline_tester first line 13:28, assembled clean 15:34 (a usage-limit pause of about 2 h came between), green on both backends 16:10. kline_ecu first line 15:33, assembled c |
| `bridge_nmea_lcd` | 2026-11-07 | 17:28 | log | - ~17:28 ET: first line of bridge_nmea_lcd.loom written. ~17:35 ET: |
| `bridge_nmea_lcd` | 2026-11-07 | 17:35 | log | - ~17:28 ET: first line of bridge_nmea_lcd.loom written. ~17:35 ET: |
| `bridge_nmea_lcd` | 2026-11-07 | 17:51 | log | - 17:44-17:51 ET: RTL run (LOOM_FW_ONLY=test_fw_nmea): 1/1 PASS, |
| `mbp_tx` | 2026-11-07 | 18:07 | log | - 18:07 ET: mbp_tx.loom first line written. Assembled --strict clean (97 words, 15 pairs) before 18:14 |
| `mbp_tx` | 2026-11-07 | 18:14 | log | - 18:07 ET: mbp_tx.loom first line written. Assembled --strict clean (97 words, 15 pairs) before 18:14 |
| `mbp_tx` | 2026-11-07 | 18:21 | log | - 18:21 ET: RTL (LOOM_FW_ONLY=test_fw_mbp) TESTS=8 PASS=8 FAIL=0, 14.70 ms simulated (~735 k clocks at 20 ns), |
| `mbp_rx` | 2026-11-07 | 18:09 | (not found) | |
| `mbp_rx` | 2026-11-07 | 18:14 | log | - mbp_rx.loom first line written after the TX assembled (between 18:07 and 18:14); --strict clean at |
| `mbp_rx` | 2026-11-07 | 18:21 | log | - 18:21 ET: RTL (LOOM_FW_ONLY=test_fw_mbp) TESTS=8 PASS=8 FAIL=0, 14.70 ms simulated (~735 k clocks at 20 ns), |
| `magstripe_reader` | 2026-11-07 | 18:05 | log | - 18:05 reader: first line written. 18:07 reader assembles --strict clean, 192 words (spills 64 into thread 1's quarter; buffer at 192..231). Next: X3 emu. |
| `magstripe_reader` | 2026-11-07 | 18:07 | log | - 18:05 reader: first line written. 18:07 reader assembles --strict clean, 192 words (spills 64 into thread 1's quarter; buffer at 192..231). Next: X3 emu. |
| `magstripe_reader` | 2026-11-07 | 18:23 | log | - 18:23 RTL (LOOM_FW_ONLY=test_fw_magstripe): TESTS=6 PASS=6, 16.05 ms simulated (802 k clocks), 326 s wall. Both programs green on both backends. |
| `magstripe_emu` | 2026-11-07 | 18:08 | log | - 18:08 emu: first line written; 18:12 emu assembles --strict clean (107 words, 27 pairs proved at 80 clocks, slack 0) after removing a second subroutine (the checker's RET-to-every-CALL made 16 unbou |
| `magstripe_emu` | 2026-11-07 | 18:12 | log | - 18:08 emu: first line written; 18:12 emu assembles --strict clean (107 words, 27 pairs proved at 80 clocks, slack 0) after removing a second subroutine (the checker's RET-to-every-CALL made 16 unbou |
| `magstripe_emu` | 2026-11-07 | 18:23 | log | - 18:23 RTL (LOOM_FW_ONLY=test_fw_magstripe): TESTS=6 PASS=6, 16.05 ms simulated (802 k clocks), 326 s wall. Both programs green on both backends. |
| `wspr_tx` | 2026-11-07 | 18:05 | (not found) | |
| `wspr_tx` | 2026-11-07 | 18:15 | log | Wall clock: start 17:57 ET; first clean --strict assembly about 18:15; green on the model about 18:30; |
| `wspr_tx` | 2026-11-07 | 18:40 | log | - ~18:30 model green (10 passed); 18:40 RTL green (3/3); 18:43 model rerun green after text edits. |
| `psk31_tx` | 2026-11-07 | 18:07 | log | - ~18:07 X2 first line of firmware written (psk31_tx.loom header). |
| `psk31_tx` | 2026-11-07 | 18:12 | log | - ~18:12 X2 assembles clean with --strict (354 words, 10 pairs, worst |
| `psk31_tx` | 2026-11-07 | 18:48 | log | - ~18:48 first RTL run green: shaped_text PASS (12.7 ms sim, 628 s), |
| `unio_master` | 2026-11-07 | 18:12 | log | 0x100). Writing unio_master.loom (first line 18:12). |
| `unio_master` | 2026-11-07 | 18:18 | log | - ~18:18 unio_master.loom assembles --strict clean: 204 words (0x000..0x07B, |
| `unio_master` | 2026-11-07 | 19:10 | log | - 19:10 RTL (LOOM_FW_ONLY=test_fw_unio): 5 of 5 pass, 825 k clocks |
| `unio_device` | 2026-11-07 | 18:19 | log | - ~18:22 unio_device.loom (first line ~18:19) assembles --strict clean: 238 |
| `unio_device` | 2026-11-07 | 18:22 | log | - ~18:22 unio_device.loom (first line ~18:19) assembles --strict clean: 238 |
| `unio_device` | 2026-11-07 | 19:10 | log | - 19:10 RTL (LOOM_FW_ONLY=test_fw_unio): 5 of 5 pass, 825 k clocks |
| `tlc5940_host` | 2026-11-07 | 19:17 | log | 19:17; assembled clean 19:20; green on the model 19:24; green on the RTL |
| `tlc5940_host` | 2026-11-07 | 19:20 | log | 19:17; assembled clean 19:20; green on the model 19:24; green on the RTL |
| `tlc5940_host` | 2026-11-07 | 19:27 | log | 19:27; done 19:29. |
| `feldhell_tx` | 2026-11-07 | 19:15 | log | - ~19:15 first line of firmware/feldhell_tx.loom written. |
| `feldhell_tx` | 2026-11-07 | 19:21 | log | - 19:21 X2 done: feldhell_tx.loom assembles --strict clean (68 code words 0x000..0x043 + 192-word font at 320..511; 10 deadline pairs, worst slack 4 clocks at .tick 64). Model tools/protomodels/feldhe |
| `feldhell_tx` | 2026-11-07 | 19:31 | log | - 19:31 RTL green (3/3, 287 s), model 7/7 re-run, strict clean re-run. Done. |
| `sstv_m1` | 2026-11-07 | 19:22 | log | - ~19:27: X1 done. X2 firmware/sstv_m1.loom written (first line ~19:22), |
| `sstv_m1` | 2026-11-07 | 19:27 | log | - ~19:27: X1 done. X2 firmware/sstv_m1.loom written (first line ~19:22), |
| `sstv_m1` | 2026-11-07 | 19:42 | log | - 19:42: RTL (LOOM_FW_ONLY=test_fw_sstv): TESTS=1 PASS=1 FAIL=0, |
| `xy2_ctrl` | 2026-11-07 | 19:26 | log | - 19:40 X2 xy2_ctrl.loom written (19:26 first line), assembles --strict |
| `xy2_ctrl` | 2026-11-07 | 19:33 | log | Wall clock (ET): xy2_ctrl first line 19:26, clean 19:33, green on both |
| `xy2_ctrl` | 2026-11-07 | 19:44 | log | backends 19:44. xy2_rx first line 19:28, clean 19:36 (Z bug fixed 19:38), |
| `xy2_rx` | 2026-11-07 | 19:28 | log | - 19:40 X3 xy2_rx.loom: first line 19:28 (header), thread bodies generated |
| `xy2_rx` | 2026-11-07 | 19:36 | log | backends 19:44. xy2_rx first line 19:28, clean 19:36 (Z bug fixed 19:38), |
| `xy2_rx` | 2026-11-07 | 19:44 | log | backends 19:44. xy2_rx first line 19:28, clean 19:36 (Z bug fixed 19:38), |
| `mstp_master` | 2026-11-07 | 19:30 | log | ## Plan change (19:30): one copy of the code for both masters |
| `mstp_master` | 2026-11-07 | 19:48 | log | assembled clean 19:35 (final 19:48); green on the model 19:52; green on |
| `mstp_master` | 2026-11-07 | 19:55 | log | - 19:55 X5 FW_README.md and QUESTIONS.md written. Trimmed RTL cost: load |
| `composite_ntsc` | 2026-11-07 | 23:25 | log | - 2026-11-07 23:25 X1 done (plan above). X2 started (first line of composite_ntsc.loom written 23:25; the 23:27 first noted here was a guess before the clock check). |
| `composite_ntsc` | 2026-11-07 | 23:26 | log | - 2026-11-07 23:26 X2 done: firmware/composite_ntsc.loom assembles --strict clean first time after one operand fix: 112 words (0x000..0x06F, thread 0 quarter), 62 deadline pairs, worst slack 2 clocks  |
| `composite_ntsc` | 2026-11-07 | 23:40 | log | - 2026-11-07 23:41 X6 green: --strict 110 words, 0 errors, 0 warnings (62 pairs, worst slack 6, 1 bounded); pytest tools/tests/test_fw_composite.py 5 passed (128 s); RTL LOOM_FW_ONLY=test_fw_composite |
| `spdif_tx` | 2026-11-07 | 23:37 | log | - 23:36 X1 done (fits at 49.152 MHz). Program spdif_tx: first line written 23:37. |
| `spdif_tx` | 2026-11-07 | 23:38 | log | - 23:38 X2 draft `firmware/spdif_tx.loom` assembles --strict clean: 173 words, |
| `spdif_tx` | 2026-11-07 | 23:47 | log | --strict clean 23:38, green on the model 23:42, green on the RTL 23:47. |
| `i3c_controller` | 2026-11-07 | 23:28 | log | - 2026-11-07 23:31 X2 i3c_controller.loom: first line 23:28, assembles --strict clean 23:31 (234 words: 0x000-0x072 = 115, 0x100-0x176 = 119 in thread 2's quarter; .tick 4). Next X3 target. |
| `i3c_controller` | 2026-11-07 | 23:31 | log | - 2026-11-07 23:31 X2 i3c_controller.loom: first line 23:28, assembles --strict clean 23:31 (234 words: 0x000-0x072 = 115, 0x100-0x176 = 119 in thread 2's quarter; .tick 4). Next X3 target. |
| `i3c_controller` | 2026-11-07 | 23:55 | log | - 2026-11-07 23:55 X7 green: both programs assemble --strict with no diagnostic; pytest tools/tests/test_fw_i3c.py 7 passed (model); LOOM_FW_ONLY=test_fw_i3c on the RTL: TESTS=6 PASS=6 FAIL=0 (15.97 m |
| `i3c_target` | 2026-11-07 | 23:33 | log | - 2026-11-07 23:35 X3 i3c_target.loom: first line 23:33, assembles --strict clean 2026-11-07 23:35 (171 words: 0x080-0x0E2 = 99, data 0x180-0x183, code spill 0x1A0-0x1E3 = 68 in thread 3's quarter; no |
| `i3c_target` | 2026-11-07 | 23:35 | log | - 2026-11-07 23:35 X3 i3c_target.loom: first line 23:33, assembles --strict clean 2026-11-07 23:35 (171 words: 0x080-0x0E2 = 99, data 0x180-0x183, code spill 0x1A0-0x1E3 = 68 in thread 3's quarter; no |
| `i3c_target` | 2026-11-07 | 23:55 | log | - 2026-11-07 23:55 X7 green: both programs assemble --strict with no diagnostic; pytest tools/tests/test_fw_i3c.py 7 passed (model); LOOM_FW_ONLY=test_fw_i3c on the RTL: TESTS=6 PASS=6 FAIL=0 (15.97 m |
| `tenbaset_link` | 2026-11-08 | 11:31 | log | - 11:31 tenbaset_link.loom first line; 11:33 assembled --strict clean |
| `tenbaset_link` | 2026-11-08 | 11:33 | log | - 11:31 tenbaset_link.loom first line; 11:33 assembled --strict clean |
| `tenbaset_link` | 2026-11-08 | 11:54 | log | - 11:54 RTL green: 5 of 5 scenarios passed (make exit 0), 365 s wall, |
| `tenbaset_link_rx` | 2026-11-08 | 11:36 | log | - 11:36 tenbaset_link_rx.loom first line; 11:39 assembled --strict clean |
| `tenbaset_link_rx` | 2026-11-08 | 11:39 | log | - 11:36 tenbaset_link_rx.loom first line; 11:39 assembled --strict clean |
| `tenbaset_link_rx` | 2026-11-08 | 11:54 | log | - 11:54 RTL green: 5 of 5 scenarios passed (make exit 0), 365 s wall, |
| `stepper_step_dir` | 2026-11-08 | 11:32 | log | - 11:25 PROGRESS written. 11:25-~11:32 read COMMON, DAY, CLAUDE.md, README, |
| `stepper_step_dir` | 2026-11-08 | 11:40 | log | - ~11:40 (estimated; corrected at 11:51, see note) written: tools/loomnew/{__init__,__main__,templates,trace,quickstart,rtl}.py, |
| `stepper_step_dir` | 2026-11-08 | 11:40 | log | - ~11:40 (estimated; corrected at 11:51, see note) written: tools/loomnew/{__init__,__main__,templates,trace,quickstart,rtl}.py, |
| `mfm_write` | 2026-11-24 | 23:30 | log | - 23:30 mfm_write.loom first line. Model tools/protomodels/mfm.py written (crc check 0x29B1, A1A1A1 0xCDB4). |
| `mfm_write` | 2026-11-24 | 23:38 | log | - 23:38 mfm_write assembles --strict --staged-edges clean: 152 words (spills 24 words into thread 1's quarter, 0x080-0x097), worst slack 6 clocks at tick 18. First model test green (8-byte sector, eve |
| `mfm_write` | 2026-11-24 | 23:55 | log | - 23:55 RTL: 4/4 pass (LOOM_FW_ONLY=test_fw_mfm), 11.66 ms simulated = 583 k clocks, 346 s wall on a loaded machine. |
| `mfm_read` | 2026-11-24 | 23:42 | log | - 23:42 mfm_read.loom first line. |
| `mfm_read` | 2026-11-24 | 23:47 | log | - 23:47 mfm_read assembles --strict --staged-edges clean (166 words, spills into thread 1's quarter; no WAITD). First reader test green on the model. |
| `mfm_read` | 2026-11-24 | 23:55 | log | - 23:55 RTL: 4/4 pass (LOOM_FW_ONLY=test_fw_mfm), 11.66 ms simulated = 583 k clocks, 346 s wall on a loaded machine. |
| `gen2_tag` | 2026-11-25 | 01:48 | log | - 01:48 read the standard (PDF via web fetch; text with pdftotext, figures 6-11 and 6-15 rendered and checked by eye). X1 done. |
| `gen2_tag` | 2026-11-25 | 01:50 | log | - 02:02 X2 first program written (gen2_tag.loom, first line ~01:50), --strict --staged-edges clean at ~01:58 (351 words; worst slack 9 clocks at tick 128). |
| `gen2_tag` | 2026-11-25 | 01:58 | log | - 02:02 X2 first program written (gen2_tag.loom, first line ~01:50), --strict --staged-edges clean at ~01:58 (351 words; worst slack 9 clocks at tick 128). |
| `gen2_tag` | 2026-11-25 | 02:02 | log | - 02:02 X2 first program written (gen2_tag.loom, first line ~01:50) ... X4 started: 4 model tests pass (model checks, Query->RN16 FM0, Miller-4, ACK->EPC). |
| `gen2_tag` | 2026-11-25 | 02:07 | log | - 02:07 tag GREEN. Model: 24 passed (tools/tests/test_fw_gen2.py). RTL (LOOM_FW_ONLY=test_fw_gen2): 3 passed, 88 s wall, 10.3 ms simulated (516 k clocks) |
| `gen2_reader` | 2026-11-25 | 02:13 | log | - 02:13-02:20 reader gen2_reader.loom: first line 02:13, --strict --staged-edges clean 02:16 (after making `frame` a jump target: a nested CALL made a RET-to-RET cycle the checker cannot bound) |
| `gen2_reader` | 2026-11-25 | 02:16 | log | - 02:13-02:20 reader gen2_reader.loom: first line 02:13, --strict --staged-edges clean 02:16 (after making `frame` a jump target: a nested CALL made a RET-to-RET cycle the checker cannot bound) |
| `gen2_reader` | 2026-11-25 | 02:19 | log | - 02:13-02:20 reader gen2_reader.loom: first line 02:13 ... model green 02:19 (FM0 round), 10 reader model tests green 02:20. |
| `gen2_reader` | 2026-11-25 | 02:22 | log | - 02:22 RTL green for the whole module: 4 passed (tag FM0 134 k clocks, tag Miller-4 168 k, tag ACK->EPC 214 k, reader FM0 round 221 k; 738 k clocks, 109 s wall), under the 770 k budget. |
| `zb868_tx` | 2026-11-26 | 20:06 | log | - 20:06 TX first line. 20:07 TX assembled clean (83 words). |
| `zb868_tx` | 2026-11-26 | 20:07 | log | - 20:06 TX first line. 20:07 TX assembled clean (83 words). |
| `zb868_tx` | 2026-11-26 | 20:15 | log | - 20:15 TX model tests green (6). Next: RX tests. |
| `zb868_tx` | 2026-11-26 | 20:27 | log | - 20:27 module green on the model: 24 passed (210 s). |
| `zb868_tx` | 2026-11-26 | 20:30 | log | - 20:30 module green on the RTL: 2 of 2 (88 s Icarus); header notes final. |
| `zb868_rx` | 2026-11-26 | 20:08 | log | - 20:08 RX first line. 20:12 RX clean after retiming: 1/16-chip tick gave |
| `zb868_rx` | 2026-11-26 | 20:12 | log | - 20:08 RX first line. 20:12 RX clean after retiming: 1/16-chip tick gave |
| `zb868_rx` | 2026-11-26 | 20:27 | log | - 20:27 module green on the model: 24 passed (210 s). |
| `zb868_rx` | 2026-11-26 | 20:30 | log | - 20:30 module green on the RTL: 2 of 2 (88 s Icarus); header notes final. |
| `rds_enc` | 2026-11-26 | 20:03 | log | - rds_enc.loom first line ~20:03; assembled clean (--strict, --staged-edges) ~20:05: 103 words (82 code, 21 data), 8 pairs, worst slack 44 at tick 256. |
| `rds_enc` | 2026-11-26 | 20:05 | log | - rds_enc.loom first line ~20:03; assembled clean (--strict, --staged-edges) ~20:05: 103 words (82 code, 21 data), 8 pairs, worst slack 44 at tick 256. |
| `rds_enc` | 2026-11-26 | 20:20 | log | - ~20:20 ET: test_fw_rds.py written (16 bodies). Encoder green on the model first run; decoder matched the model receiver on sync, correction, loss and regain at once. |
| `rds_enc` | 2026-11-26 | 20:29 | log | - 20:29 ET: v1 (294 words) RTL 3/3 PASS (161 s wall in sim, 17.1 ms simulated). v1 kept as scratch rds_dec_v1_294.loom. |
| `rds_dec` | 2026-11-26 | 20:06 | log | - rds_dec.loom first line ~20:06. First cut 326 words with CALL/RET: the checker's context-insensitive RET made spurious anchor-free loops (a subroutine called twice on one path) |
| `rds_dec` | 2026-11-26 | 20:13 | log | - rds_dec.loom first line ~20:06. ... Now 294 words on thread 1 (0x080-0x1A5, spills over threads 2 and 3). Clean under --strict and --staged-edges ~20:13: 2 pairs, worst slack 36 at tick 64 |
| `rds_dec` | 2026-11-26 | 20:20 | log | - ~20:20 ET: test_fw_rds.py written (16 bodies). Encoder green on the model first run; decoder matched the model receiver on sync, correction, loss and regain at once. |
| `rds_dec` | 2026-11-26 | 20:29 | log | - 20:29 ET: v1 (294 words) RTL 3/3 PASS (161 s wall in sim, 17.1 ms simulated). v1 kept as scratch rds_dec_v1_294.loom. |
| `rds_dec` | 2026-11-26 | 20:39 | summary, not log | Per program: rds_enc first line ~20:03, ... v2 (256 words) clean 20:33, green model 20:39, green RTL 20:41. |
| `rds_dec` | 2026-11-26 | 20:41 | summary, not log | Per program: rds_enc first line ~20:03, ... v2 (256 words) clean 20:33, green model 20:39, green RTL 20:41. |
| `nfca_card` | 2026-11-26 | 23:17 | log | - 2026-11-26 23:17 ET: started. PROGRESS.md written. |
| `nfca_card` | 2026-11-26 | 23:22 | log | - 23:33 ET: X1 done; nfca_card.loom first line 23:22, assembles clean (--strict --staged-edges: 23 pairs, worst slack 10, 407 words) 23:32. Next: model. |
| `nfca_card` | 2026-11-26 | 23:32 | log | - 23:33 ET: X1 done; nfca_card.loom first line 23:22, assembles clean (--strict --staged-edges: 23 pairs, worst slack 10, 407 words) 23:32. Next: model. |
| `nfca_card` | 2026-11-26 | 23:38 | log | - 23:38 ET: card REQA/ANTICOLL/SELECT green on the model at 50 and 45 MHz (fix on the way: pauses timed rise to rise, the fall-stamped version was late on the rise after a long decode). Model iso14443 |
| `nfca_card` | 2026-11-26 | 23:55 | log | - 23:55 ET: first RTL run 4/4 PASS but 899 k clocks (324 s on the loaded machine): loads now verify=False on the RTL (431/402-word images, about 70 k clocks each saved). |
| `nfca_card` | 2026-11-26 | 23:58 | log | - 23:58 ET: reader detector changed from edge counting (WAITE ANY) to high-run counting (WAITP 1/0, T): ... Card LAG 8 -> 11 (FDT 8.5..10.5 clocks into the 20-clock window at 50 MHz, 5.6..7.6 of 18 at 45). RTL rerun started. |
| `nfca_card` | 2026-11-27 | 00:01 | log | - 00:01 ET: RTL rerun with the final programs 4/4 PASS. Done. |
| `nfca_reader` | 2026-11-26 | 23:40 | log | - 23:47 ET: nfca_reader.loom (first line 23:40, clean 23:44) green on the model: 1, 2 (early/late split), 3 cards, bad BCC, bad CRC, no card. test_fw.py MODULES has test_fw_iso14443a. |
| `nfca_reader` | 2026-11-26 | 23:44 | log | - 23:47 ET: nfca_reader.loom (first line 23:40, clean 23:44) green on the model: 1, 2 (early/late split), 3 cards, bad BCC, bad CRC, no card. test_fw.py MODULES has test_fw_iso14443a. |
| `nfca_reader` | 2026-11-26 | 23:47 | log | - 23:47 ET: nfca_reader.loom (first line 23:40, clean 23:44) green on the model: 1, 2 (early/late split), 3 cards, bad BCC, bad CRC, no card. test_fw.py MODULES has test_fw_iso14443a. |
| `nfca_reader` | 2026-11-26 | 23:55 | log | - 23:55 ET: first RTL run 4/4 PASS but 899 k clocks (324 s on the loaded machine): loads now verify=False on the RTL (431/402-word images, about 70 k clocks each saved). |
| `nfca_reader` | 2026-11-26 | 23:58 | log | - 23:58 ET: reader detector changed from edge counting (WAITE ANY) to high-run counting (WAITP 1/0, T): two cards 20 clocks apart (the two ends of the FDT window) OR into a wave with a 9.5-clock low g |
| `nfca_reader` | 2026-11-27 | 00:01 | log | - 00:01 ET: RTL rerun with the final programs 4/4 PASS. Done. |
| `crsf_rx` | 2026-12-15 | 23:55 | log | - 23:55 crsf_rx.loom first line; ~23:58 assembles --strict clean. |
| `crsf_rx` | 2026-12-15 | 23:58 | log | - 23:55 crsf_rx.loom first line; ~23:58 assembles --strict clean. |
| `crsf_rx` | 2026-12-16 | 00:03 | log | - ~00:03 RX model tests green. LATE raised 3 -> 4 ticks after a 2 %-slow sender failed back to back. |
| `crsf_rx` | 2026-12-16 | 00:17 | log | - 00:13-00:17 first RTL run: 3/3 PASS. |
| `crsf_rx` | 2026-12-16 | 00:21 | log | - 00:18-00:21 second RTL run on the final images: 3/3 PASS (147 s wall). |
| `crsf_tx` | 2026-12-16 | 00:05 | log | - ~00:05 crsf_tx.loom first line; ~00:09 assembles clean; 00:13 all model tests green. |
| `crsf_tx` | 2026-12-16 | 00:09 | log | - ~00:05 crsf_tx.loom first line; ~00:09 assembles clean; 00:13 all model tests green. |
| `crsf_tx` | 2026-12-16 | 00:13 | log | - ~00:05 crsf_tx.loom first line; ~00:09 assembles clean; 00:13 all model tests green. |
| `crsf_tx` | 2026-12-16 | 00:17 | log | - 00:13-00:17 first RTL run: 3/3 PASS. |
| `crsf_tx` | 2026-12-16 | 00:21 | log | - 00:18-00:21 second RTL run on the final images: 3/3 PASS (147 s wall). |
| `spdif_rx` | 2026-12-15 | 23:58 | log | - 2026-12-16 00:05 ET: S2 first line written 23:58 (12-15), assembled clean --strict 00:05. |
| `spdif_rx` | 2026-12-16 | 00:05 | log | - 2026-12-16 00:05 ET: S2 first line written 23:58 (12-15), assembled clean --strict 00:05. |
| `spdif_rx` | 2026-12-16 | 00:08 | summary, not log | Timestamps (ET): first line ~23:58 12-15; assembled clean ~00:05; model green ~00:08; |
| `spdif_rx` | 2026-12-16 | 00:12 | log | - 00:12 ET: RTL module green (00:10 -> 00:12): audio 80.8k clocks, parity_and_bmc 79.2k, |
| `midi_in` | 2026-12-16 | 02:08 | timestamps list, not log | - midi_in: first line 02:08; assembled clean 02:10; model green 02:27; RTL green 02:30 (run 1) |
| `midi_in` | 2026-12-16 | 02:10 | timestamps list, not log | - midi_in: first line 02:08; assembled clean 02:10; model green 02:27; RTL green 02:30 (run 1) |
| `midi_in` | 2026-12-16 | 02:27 | timestamps list, not log | - midi_in: first line 02:08; assembled clean 02:10; model green 02:27; RTL green 02:30 (run 1) |
| `midi_in` | 2026-12-16 | 02:30 | log | - 02:30 RTL run 1: 6/6 passed, 194 s wall, 19.5 ms simulated (about 970 k clocks): over the 770 k budget, trimmed 3 RTL scenarios. |
| `midi_out` | 2026-12-16 | 02:13 | timestamps list, not log | - midi_out: first line 02:13; assembled clean 02:14; model green 02:20; RTL green 02:30 (run 1). |
| `midi_out` | 2026-12-16 | 02:14 | timestamps list, not log | - midi_out: first line 02:13; assembled clean 02:14; model green 02:20; RTL green 02:30 (run 1). |
| `midi_out` | 2026-12-16 | 02:20 | timestamps list, not log | - midi_out: first line 02:13; assembled clean 02:14; model green 02:20; RTL green 02:30 (run 1). |
| `midi_out` | 2026-12-16 | 02:30 | log | - 02:30 RTL run 1: 6/6 passed, 194 s wall, 19.5 ms simulated (about 970 k clocks): over the 770 k budget, trimmed 3 RTL scenarios. |
| `midi_out` | 2026-12-16 | 02:33 | timestamps list, not log | Revised 02:28-02:33 (back to back between queued messages, decode inlined): clean 02:32, model green 02:33. |
| `midi_out` | 2026-12-16 | 02:37 | log | - 02:34 RTL run 2 started (rtl.log); 02:37 6/6 passed, 185 s wall, 17.95 ms simulated (rtl_run2.log). |
| `iso7816_card` | 2026-12-16 | 02:12 | log | - 02:12 card first line written; 02:22 card assembles --strict clean (238 words). |
| `iso7816_card` | 2026-12-16 | 02:22 | log | - 02:12 card first line written; 02:22 card assembles --strict clean (238 words). |
| `iso7816_card` | 2026-12-16 | 02:38 | log | - 02:38 card green on the model: 9 tests (ATR+READ+UPDATE, pin timing, parity errors both |
| `iso7816_card` | 2026-12-16 | 02:50 | summary, not log | \| iso7816_card \| 02:12 \| 02:22 (final layout 02:30) \| 02:38 \| 02:50 (etu 16); 03:40 (etu 8, final) \| |
| `iso7816_card` | 2026-12-16 | 03:40 | log | - 03:40 RTL at etu 8: TESTS=3 PASS=3 FAIL=0, 13.64 ms simulated at 20 ns a cycle = 682 k |
| `iso7816_reader` | 2026-12-16 | 02:19 | log | - 02:19 reader first line written; 02:29 reader assembles --strict clean (253 words) after |
| `iso7816_reader` | 2026-12-16 | 02:29 | log | - 02:19 reader first line written; 02:29 reader assembles --strict clean (253 words) after |
| `iso7816_reader` | 2026-12-16 | 02:41 | log | - 02:41 reader green on the model (after fixing its first CLK period: SETD 0, not 1; the |
| `iso7816_reader` | 2026-12-16 | 03:05 | log | - 03:05 RTL at test etu 16: TESTS=4 PASS=4 FAIL=0, but 24.0 ms simulated (1.2 M clocks at |
| `iso7816_reader` | 2026-12-16 | 03:40 | log | - 03:40 RTL at etu 8: TESTS=3 PASS=3 FAIL=0, 13.64 ms simulated at 20 ns a cycle = 682 k |
| `ps2_device` | 2026-12-16 | 23:16 | timestamps list, not log | - first line written: 2026-12-16 23:16 ET |
| `ps2_device` | 2026-12-16 | 23:20 | timestamps list, not log | - assembled clean: 2026-12-16 23:20 ET (110 words after the ack fix, 19 pairs, worst slack 813 of 909 clocks) |
| `ps2_device` | 2026-12-16 | 23:20 | log | - 23:20 ET: P2 done, firmware/ps2_device.loom assembles --strict clean (thread 1, 0x080..0x0EC, 109 words). Next: P3 model tools/protomodels/ps2_device.py. |
| `ps2_device` | 2026-12-16 | 23:28 | timestamps list, not log | - green on model: 2026-12-16 23:28 ET (12 passed) |
| `ps2_device` | 2026-12-16 | 23:28 | log | - 23:28 ET: P3 model written; P4 tests 12/12 green on the model (ack pulse fixed: high half was 60 us). Next: RTL run of test_fw_ps2dev. |
| `ps2_device` | 2026-12-16 | 23:32 | timestamps list, not log | - green on RTL: 2026-12-16 23:32 ET (TESTS=5 PASS=5, 579 k clocks, 225 s wall with the shards running) |
| `ps2_device` | 2026-12-16 | 23:33 | log | - 23:33 ET: RTL 5/5 PASS. Waiting on the tools shards. |
| `sport_sensor` | 2026-12-16 | 23:25 | timestamps list, not log | - sport_sensor: 23:25 / 23:27 (strict clean; reassembled 23:37 after the update-path fix) / 23:52 (RTL), model 23:48 |
| `sport_sensor` | 2026-12-16 | 23:27 | timestamps list, not log | - sport_sensor: 23:25 / 23:27 (strict clean; reassembled 23:37 after the update-path fix) / 23:52 (RTL), model 23:48 |
| `sport_sensor` | 2026-12-16 | 23:37 | timestamps list, not log | - sport_sensor: 23:25 / 23:27 (strict clean; reassembled 23:37 after the update-path fix) / 23:52 (RTL), model 23:48 |
| `sport_sensor` | 2026-12-16 | 23:44 | log | - 23:44 ET: model (sport.py: check bits, packet, stuffing, SportWire decoder, |
| `sport_sensor` | 2026-12-16 | 23:48 | timestamps list, not log | - sport_sensor: 23:25 / 23:27 (strict clean; reassembled 23:37 after the update-path fix) / 23:52 (RTL), model 23:48 |
| `sport_sensor` | 2026-12-16 | 23:52 | timestamps list, not log | - sport_sensor: 23:25 / 23:27 (strict clean; reassembled 23:37 after the update-path fix) / 23:52 (RTL), model 23:48 |
| `sport_sensor` | 2026-12-16 | 23:53 | log | - 23:53 ET: RTL module 3/3 PASS (poller 234 k clocks, two threads 180 k, |
| `sport_poller` | 2026-12-16 | 23:28 | timestamps list, not log | - sport_poller: 23:28 / 23:32 / 23:52 (RTL), model 23:48 |
| `sport_poller` | 2026-12-16 | 23:32 | timestamps list, not log | - sport_poller: 23:28 / 23:32 / 23:52 (RTL), model 23:48 |
| `sport_poller` | 2026-12-16 | 23:44 | log | - 23:44 ET: model (sport.py: check bits, packet, stuffing, SportWire decoder, |
| `sport_poller` | 2026-12-16 | 23:48 | timestamps list, not log | - sport_poller: 23:28 / 23:32 / 23:52 (RTL), model 23:48 |
| `sport_poller` | 2026-12-16 | 23:52 | timestamps list, not log | - sport_poller: 23:28 / 23:32 / 23:52 (RTL), model 23:48 |
| `sport_poller` | 2026-12-16 | 23:53 | log | - 23:53 ET: RTL module 3/3 PASS (poller 234 k clocks, two threads 180 k, |
| `cctalk_device` | 2026-12-17 | 01:06 | timestamps list, not log | - cctalk_device: first line 01:06 ET, assembled clean 01:08 ET |
| `cctalk_device` | 2026-12-17 | 01:08 | timestamps list, not log | - cctalk_device: first line 01:06 ET, assembled clean 01:08 ET |
| `cctalk_device` | 2026-12-17 | 01:09 | log | - 01:09 ET: device (thread 2, 157 words 0x100..0x19C, buffer 0x1E3..0x1FF) and host (thread 0, 160 words 0x000..0x09F, buffer 0x0E3..0x0FF) written, --strict clean at tick 100. Next: C4 model tools/pr |
| `cctalk_device` | 2026-12-17 | 01:25 | log | - 01:25 ET: model 22/22 green. Fixes on the way: TX polarity inverted (NPN driver; reset 0 leaves line free, found by the decoder seeing the line low from reset); start-edge placement (LDI moved, edge |
| `cctalk_device` | 2026-12-17 | 01:32 | log | - 01:32 ET: RTL first run 14/14 PASS (25.29 ms sim at the bench's 20 ns period = 1.264 M clocks, 618 s wall with 8 pytest shards running). Over the 770 k budget: category read and device-side 2 % made |
| `cctalk_device` | 2026-12-17 | 01:47 | steps list, not log | - [x] C5 tools/tests/test_fw_cctalk.py: model 22/22 (230 s with shards running), RTL 11/11 (trimmed set, 01:47 ET); MODULES edited |
| `cctalk_device` | 2026-12-17 | 01:50 | log | - 01:50 ET: RTL trimmed run 11/11 PASS: 15.81 ms sim at 20 ns = 790 k clocks, 591 s wall (contended). check_all quick: ISA/gen/lints green; pytest step = 8 shards still running (started 01:22). Host h |
| `cctalk_host` | 2026-12-17 | 01:08 | timestamps list, not log | - cctalk_host: first line 01:08 ET, assembled clean 01:09 ET |
| `cctalk_host` | 2026-12-17 | 01:09 | timestamps list, not log | - cctalk_host: first line 01:08 ET, assembled clean 01:09 ET |
| `cctalk_host` | 2026-12-17 | 01:09 | log | - 01:09 ET: device (thread 2, 157 words 0x100..0x19C, buffer 0x1E3..0x1FF) and host (thread 0, 160 words 0x000..0x09F, buffer 0x0E3..0x0FF) written, --strict clean at tick 100. Next: C4 model tools/pr |
| `cctalk_host` | 2026-12-17 | 01:25 | log | - 01:25 ET: model 22/22 green. Fixes on the way: TX polarity inverted (NPN driver; reset 0 leaves line free, found by the decoder seeing the line low from reset); start-edge placement (LDI moved, edge |
| `cctalk_host` | 2026-12-17 | 01:32 | log | - 01:32 ET: RTL first run 14/14 PASS (25.29 ms sim at the bench's 20 ns period = 1.264 M clocks, 618 s wall with 8 pytest shards running). Over the 770 k budget: category read and device-side 2 % made |
| `cctalk_host` | 2026-12-17 | 01:47 | steps list, not log | - [x] C5 tools/tests/test_fw_cctalk.py: model 22/22 (230 s with shards running), RTL 11/11 (trimmed set, 01:47 ET); MODULES edited |
| `cctalk_host` | 2026-12-17 | 01:50 | log | - 01:50 ET: RTL trimmed run 11/11 PASS: 15.81 ms sim at 20 ns = 790 k clocks, 591 s wall (contended). check_all quick: ISA/gen/lints green; pytest step = 8 shards still running (started 01:22). Host h |
| `sio_device` | 2026-12-17 | 01:08 | log | - 01:08 ET: sources found: Altirra Hardware Reference Manual 2026-01-02 ed., ch. 9.1 pp. 217-226, |
| `sio_device` | 2026-12-17 | 01:12 | log | - 01:12 ET: sio_device assembled --strict clean (0 diagnostics, 33 pairs, worst slack 12 clocks at |
| `sio_device` | 2026-12-17 | 01:20 | log | - 01:20 ET: atari_sio.py model and test module written; device tests 8/8 green on the model |
| `sio_device` | 2026-12-17 | 01:44 | log | - 01:44 ET: all 16 model tests green (in 5 parallel jobs; serial ~10 min). Test bug fixed: several |
| `sio_device` | 2026-12-17 | 02:09 | log | - 02:09 ET: RTL: TESTS=2 PASS=2 (18.63 ms simulated, 847 k clocks, 932 s wall under the 8 shards' |
| `sio_computer` | 2026-12-17 | 01:16 | log | - 01:16 ET: sio_computer first line written; assembled clean 01:18 (18 pairs, worst slack 40). |
| `sio_computer` | 2026-12-17 | 01:18 | log | - 01:16 ET: sio_computer first line written; assembled clean 01:18 (18 pairs, worst slack 40). |
| `sio_computer` | 2026-12-17 | 01:20 | log | - 01:20 ET: atari_sio.py model and test module written; device tests 8/8 green on the model |
| `sio_computer` | 2026-12-17 | 01:44 | log | - 01:44 ET: all 16 model tests green (in 5 parallel jobs; serial ~10 min). Test bug fixed: several |
| `sio_computer` | 2026-12-17 | 02:09 | log | - 02:09 ET: RTL: TESTS=2 PASS=2 (18.63 ms simulated, 847 k clocks, 932 s wall under the 8 shards' |
| `amiga_kbd` | 2026-12-17 | 03:10 | log | - 03:06 start; 03:10 amiga_kbd first line; 03:14 clean --strict |
| `amiga_kbd` | 2026-12-17 | 03:14 | log | - 03:06 start; 03:10 amiga_kbd first line; 03:14 clean --strict |
| `amiga_kbd` | 2026-12-17 | 03:38 | log | - 03:38 model 10/10; 03:40 RTL 3/3; ~03:30 tools shards started (8 by file) |
| `amiga_kbd` | 2026-12-17 | 03:40 | log | - 03:38 model 10/10; 03:40 RTL 3/3; ~03:30 tools shards started (8 by file) |
| `amiga_host` | 2026-12-17 | 03:14 | log | - 03:14 amiga_host first line; 03:16 clean --strict |
| `amiga_host` | 2026-12-17 | 03:16 | log | - 03:14 amiga_host first line; 03:16 clean --strict |
| `amiga_host` | 2026-12-17 | 03:38 | log | - 03:38 model 10/10; 03:40 RTL 3/3; ~03:30 tools shards started (8 by file) |
| `amiga_host` | 2026-12-17 | 03:40 | log | - 03:38 model 10/10; 03:40 RTL 3/3; ~03:30 tools shards started (8 by file) |
| `mbus_meter` | 2026-12-17 | 03:08 | log | - 03:08 meter first line; ~03:12 meter assembled clean. |
| `mbus_meter` | 2026-12-17 | about 03:12 | log | - 03:08 meter first line; ~03:12 meter assembled clean. |
| `mbus_meter` | 2026-12-17 | 03:20 | log | - 03:20 rtl-build model tests 17/17 pass (after fixing test spacing and an edge tolerance of 9 clocks: |
| `mbus_meter` | 2026-12-17 | 03:35 | log | - 03:35 RTL first full run (8 shared scenarios, rtl build): 8/8 PASS, 16.31 ms sim at the harness's |
| `mbus_meter` | 2026-12-17 | 03:46 | log | - 03:46 RTL rerun, 3 scenarios (meter SND_NKE, master time-out, together): 3/3 PASS, 7.05 ms sim |
| `mbus_meter` | 2026-12-17 | 04:27 | draft write-up, not log | and on the RTL 03:35; the 2400-baud model scenarios green 04:27 (after |
| `mbus_master` | 2026-12-17 | about 03:13 | log | - ~03:13 master first line; ~03:15 master assembled clean. |
| `mbus_master` | 2026-12-17 | about 03:15 | log | - ~03:13 master first line; ~03:15 master assembled clean. |
| `mbus_master` | 2026-12-17 | 03:20 | log | - 03:20 rtl-build model tests 17/17 pass (after fixing test spacing and an edge tolerance of 9 clocks: |
| `mbus_master` | 2026-12-17 | 03:35 | log | - 03:35 RTL first full run (8 shared scenarios, rtl build): 8/8 PASS, 16.31 ms sim at the harness's |
| `mbus_master` | 2026-12-17 | 03:46 | log | - 03:46 RTL rerun, 3 scenarios (meter SND_NKE, master time-out, together): 3/3 PASS, 7.05 ms sim |
| `mbus_master` | 2026-12-17 | 04:27 | draft write-up, not log | and on the RTL 03:35; the 2400-baud model scenarios green 04:27 (after |
| `profibus_slave` | 2026-12-17 | 23:21 | log | - 23:21 slave first line; 23:25 slave assembled --strict clean (234 image words: code 0x100..0x1D7, |
| `profibus_slave` | 2026-12-17 | 23:25 | log | - 23:21 slave first line; 23:25 slave assembled --strict clean (234 image words: code 0x100..0x1D7, |
| `profibus_slave` | 2026-12-17 | about 23:38 | log | - ~23:38 slave at +-0.3 % failed: half-bit tick left only half a bit after the mid-stop sample |
| `profibus_slave` | 2026-12-17 | 23:43 | log | - 23:43 slave tests 13/13 on the model incl. +-0.3 % and +-2 %. Next: master tests. |
| `profibus_slave` | 2026-12-17 | 23:59 | log | - 23:59 RTL 3/3 PASS (together 2.34 ms, master time-out 1.22 ms, slave FDL Status 1.07 ms of sim |
| `profibus_master` | 2026-12-17 | 23:26 | log | - 23:26 master first line; 23:30 master assembled --strict clean (222 code words 0x000..0x0DD, request 0x0DE..0x0EE, answer 0x0EF..0x0FF; 13 pairs, worst slack 18; no .bounded). Next: model. |
| `profibus_master` | 2026-12-17 | 23:30 | log | - 23:26 master first line; 23:30 master assembled --strict clean (222 code words 0x000..0x0DD, request 0x0DE..0x0EE, answer 0x0EF..0x0FF; 13 pairs, worst slack 18; no .bounded). Next: model. |
| `profibus_master` | 2026-12-17 | 23:50 | log | - 23:50 master tests 19/19 (after: master SYN 136 -> 144, the idle level can start 3 bits before |
| `profibus_master` | 2026-12-17 | 23:59 | log | - 23:59 RTL 3/3 PASS (together 2.34 ms, master time-out 1.22 ms, slave FDL Status 1.07 ms of sim |
| `loconet_node` | 2026-12-17 | 23:27 | log | - 23:27 ET: firmware/loconet_node.loom first line written (header dated 2026-12-17). |
| `loconet_node` | 2026-12-17 | 23:32 | log | - 23:32 ET: loconet_node assembles clean with --strict: 253 words (0x000..0x0FC, thread 0 + most of |
| `loconet_node` | 2026-12-17 | 23:39 | log | - 23:39 ET: model module green: 10 passed in 139 s (pyt_all.log). 8 tools shards started (shard0..7.log). |
| `loconet_node` | 2026-12-17 | 23:45 | log | - 23:45 ET: RTL green: TESTS=3 PASS=3 FAIL=0, 12,143,975 ns = 607,199 clocks (20 ns tb clock), 426 s wall. |
| `xt_kbd` | 2026-12-18 | 02:18 | log | - 02:18 xt_kbd.loom first line; 02:21 assembles --strict clean (52 words, 4 deadline pairs, worst slack 893 clocks, 1 bounded). |
| `xt_kbd` | 2026-12-18 | 02:21 | log | - 02:18 xt_kbd.loom first line; 02:21 assembles --strict clean (52 words, 4 deadline pairs, worst slack 893 clocks, 1 bounded). |
| `xt_kbd` | 2026-12-18 | 02:33 | log | - 02:33 model: 14 passed (248 s). xt_kbd and xt_host green on the model 02:33. 02:34 tools shards (8) started. FW_README.md drafted. |
| `xt_kbd` | 2026-12-18 | 02:34 | log | - 02:34 RTL (test_fw_xtkbd only): TESTS=3 PASS=3 (xt_host_make_and_break 113 k clocks, xt_kbd_make_and_break 104 k, two_threads 121 k; 339 k clocks, 269 s wall). Both programs green on both backends 0 |
| `xt_host` | 2026-12-18 | 02:19 | log | - 02:19 xt_host.loom first line; 02:21 assembles --strict clean (51 words). |
| `xt_host` | 2026-12-18 | 02:21 | log | - 02:19 xt_host.loom first line; 02:21 assembles --strict clean (51 words). |
| `xt_host` | 2026-12-18 | 02:33 | log | - 02:33 model: 14 passed (248 s). xt_kbd and xt_host green on the model 02:33. 02:34 tools shards (8) started. FW_README.md drafted. |
| `xt_host` | 2026-12-18 | 02:34 | log | - 02:34 RTL (test_fw_xtkbd only): TESTS=3 PASS=3 (xt_host_make_and_break 113 k clocks, xt_kbd_make_and_break 104 k, two_threads 121 k; 339 k clocks, 269 s wall). Both programs green on both backends 0 |
| `mm_central` | 2026-12-18 | about 02:20 | log | - mm_central.loom: first line ~02:20, assembled --strict clean ~02:21. |
| `mm_central` | 2026-12-18 | about 02:21 | log | - mm_central.loom: first line ~02:20, assembled --strict clean ~02:21. |
| `mm_central` | 2026-12-18 | 02:27 | log | - 02:27 all 15 model tests pass (two_threads needed the decoder to hunt for 500 us before the |
| `mm_central` | 2026-12-18 | 02:36 | log | - 02:36 RTL green: LOOM_FW_ONLY=test_fw_mm, 3/3 PASS. |
| `mm_decoder` | 2026-12-18 | about 02:21 | log | - mm_decoder.loom: first line ~02:21, assembled --strict clean 02:23. |
| `mm_decoder` | 2026-12-18 | 02:23 | log | - mm_decoder.loom: first line ~02:21, assembled --strict clean 02:23. |
| `mm_decoder` | 2026-12-18 | 02:27 | log | - 02:27 all 15 model tests pass (two_threads needed the decoder to hunt for 500 us before the |
| `mm_decoder` | 2026-12-18 | 02:36 | log | - 02:36 RTL green: LOOM_FW_ONLY=test_fw_mm, 3/3 PASS. |
| `pjon_node` | 2026-12-18 | about 04:32 | log | - ~04:32 first line of pjon_node.loom. ~04:36 assembled clean under --strict (after unrolling the CRC loops). |
| `pjon_node` | 2026-12-18 | about 04:36 | log | - ~04:32 first line of pjon_node.loom. ~04:36 assembled clean under --strict (after unrolling the CRC loops). |
| `pjon_node` | 2026-12-18 | 04:44 to 04:46 | log | - 04:44-04:46 RTL: 2/2 PASS. 04:47 model 7/7, shards green, check_all quick steps green. |
| `pjon_node` | 2026-12-18 | 04:47 | log | - 04:44-04:46 RTL: 2/2 PASS. 04:47 model 7/7, shards green, check_all quick steps green. |
| `hart_master` | 2026-12-18 | 04:31 | log | - 04:31 B2 started: firmware/hart_master.loom first line written (program start 04:31 ET). |
| `hart_master` | 2026-12-18 | 04:36 | summary | Timestamps: first line 04:31, --strict clean 04:36, RTL green 04:51, model green 04:54. |
| `hart_master` | 2026-12-18 | 04:51 | summary | Timestamps: first line 04:31, --strict clean 04:36, RTL green 04:51, model green 04:54. |
| `hart_master` | 2026-12-18 | 04:54 | summary | Timestamps: first line 04:31, --strict clean 04:36, RTL green 04:51, model green 04:54. |
| `j1850_pwm` | 2026-12-18 | about 23:25 | log | - ~23:25 first line of firmware/j1850_pwm.loom written. |
| `j1850_pwm` | 2026-12-18 | 23:33 | log | - 23:33 j1850_pwm.loom assembles --strict clean: 274 words (0x000-0x0FF and 0x101-0x112 thread 0's section, 0x100 thread 2 vector), 29 deadline pairs, 0 unbounded, worst slack 72 clocks, 1 bounded by |
| `j1850_pwm` | 2026-12-18 | 23:36 | log | - 23:36 [x] B4 model: tools/tests/test_fw_j1850pwm.py 9 passed (model). One model fix on the way (the model ECU decided its IFR between SOF and the first bit). No firmware change was needed. test/test |
| `j1850_pwm` | 2026-12-18 | 23:42 | log | - 23:42 RTL (Icarus, LOOM_FW_ONLY=test_fw_j1850pwm): TESTS=3 PASS=3 FAIL=0. |
| `opentherm_master` | 2026-12-18 | 23:28 | timestamps list, not log | - opentherm_master: first line 23:28, assembled clean (--strict) 23:29 (139 words after a trim at about 23:30), model green 23:35 |
| `opentherm_master` | 2026-12-18 | 23:29 | timestamps list, not log | - opentherm_master: first line 23:28, assembled clean (--strict) 23:29 (139 words after a trim at about 23:30), model green 23:35 |
| `opentherm_master` | 2026-12-18 | 23:35 | timestamps list, not log | - opentherm_master: first line 23:28, assembled clean (--strict) 23:29 (139 words after a trim at about 23:30), model green 23:35 |
| `opentherm_master` | 2026-12-18 | 23:40 | timestamps list, not log | - RTL (both programs, 3 scenarios): started 23:36:43, all green 23:40:23 |
| `opentherm_slave` | 2026-12-18 | 23:30 | timestamps list, not log | - opentherm_slave: first line 23:30, assembled clean (--strict) 23:31, model green 23:35 |
| `opentherm_slave` | 2026-12-18 | 23:31 | timestamps list, not log | - opentherm_slave: first line 23:30, assembled clean (--strict) 23:31, model green 23:35 |
| `opentherm_slave` | 2026-12-18 | 23:35 | timestamps list, not log | - opentherm_slave: first line 23:30, assembled clean (--strict) 23:31, model green 23:35 |
| `opentherm_slave` | 2026-12-18 | 23:40 | timestamps list, not log | - RTL (both programs, 3 scenarios): started 23:36:43, all green 23:40:23 |
| `tilink_node` | 2026-12-18 | 23:38 | summary | Timestamps (Eastern): start 2026-12-18 23:34; first line 23:38; assembled clean 23:41; model green 23:44 (4 tests); RTL green 23:49 (3/3); guard fix 23:50-00:01; model 9/9 00:03; RTL rerun 3/3 00:07; |
| `tilink_node` | 2026-12-18 | 23:41 | summary | Timestamps (Eastern): start 2026-12-18 23:34; first line 23:38; assembled clean 23:41; model green 23:44 (4 tests); RTL green 23:49 (3/3); guard fix 23:50-00:01; model 9/9 00:03; RTL rerun 3/3 00:07; |
| `tilink_node` | 2026-12-18 | 23:44 | summary | Timestamps (Eastern): start 2026-12-18 23:34; first line 23:38; assembled clean 23:41; model green 23:44 (4 tests); RTL green 23:49 (3/3); guard fix 23:50-00:01; model 9/9 00:03; RTL rerun 3/3 00:07; |
| `tilink_node` | 2026-12-18 | 23:49 | summary | Timestamps (Eastern): start 2026-12-18 23:34; first line 23:38; assembled clean 23:41; model green 23:44 (4 tests); RTL green 23:49 (3/3); guard fix 23:50-00:01; model 9/9 00:03; RTL rerun 3/3 00:07; |
| `tilink_node` | 2026-12-19 | 00:03 | summary | Timestamps (Eastern): start 2026-12-18 23:34; first line 23:38; assembled clean 23:41; model green 23:44 (4 tests); RTL green 23:49 (3/3); guard fix 23:50-00:01; model 9/9 00:03; RTL rerun 3/3 00:07; |
| `tilink_node` | 2026-12-19 | 00:07 | summary | Timestamps (Eastern): start 2026-12-18 23:34; first line 23:38; assembled clean 23:41; model green 23:44 (4 tests); RTL green 23:49 (3/3); guard fix 23:50-00:01; model 9/9 00:03; RTL rerun 3/3 00:07; |
| `asi_master` | 2026-12-19 | 00:19 | draft write-up | Timestamps (Eastern, 2026-12-19): asi_master first line 00:19, assembled clean (--strict) 00:20; asi_slave first line 00:20, clean 00:21; both green on the model 00:27; both green on the RTL 00:32 (th |
| `asi_master` | 2026-12-19 | 00:20 | draft write-up | Timestamps (Eastern, 2026-12-19): asi_master first line 00:19, assembled clean (--strict) 00:20; asi_slave first line 00:20, clean 00:21; both green on the model 00:27; both green on the RTL 00:32 (th |
| `asi_master` | 2026-12-19 | 00:27 | draft write-up | Timestamps (Eastern, 2026-12-19): asi_master first line 00:19, assembled clean (--strict) 00:20; asi_slave first line 00:20, clean 00:21; both green on the model 00:27; both green on the RTL 00:32 (th |
| `asi_master` | 2026-12-19 | 00:32 | draft write-up | Timestamps (Eastern, 2026-12-19): asi_master first line 00:19, assembled clean (--strict) 00:20; asi_slave first line 00:20, clean 00:21; both green on the model 00:27; both green on the RTL 00:32 (th |
| `asi_slave` | 2026-12-19 | 00:20 | draft write-up | Timestamps (Eastern, 2026-12-19): asi_master first line 00:19, assembled clean (--strict) 00:20; asi_slave first line 00:20, clean 00:21; both green on the model 00:27; both green on the RTL 00:32 (th |
| `asi_slave` | 2026-12-19 | 00:21 | draft write-up | Timestamps (Eastern, 2026-12-19): asi_master first line 00:19, assembled clean (--strict) 00:20; asi_slave first line 00:20, clean 00:21; both green on the model 00:27; both green on the RTL 00:32 (th |
| `asi_slave` | 2026-12-19 | 00:27 | draft write-up | Timestamps (Eastern, 2026-12-19): asi_master first line 00:19, assembled clean (--strict) 00:20; asi_slave first line 00:20, clean 00:21; both green on the model 00:27; both green on the RTL 00:32 (th |
| `asi_slave` | 2026-12-19 | 00:32 | draft write-up | Timestamps (Eastern, 2026-12-19): asi_master first line 00:19, assembled clean (--strict) 00:20; asi_slave first line 00:20, clean 00:21; both green on the model 00:27; both green on the RTL 00:32 (th |
| `psx_pad` | 2026-12-19 | 00:20 | timestamps list, not log | - psx_pad: first line 00:20, assembled clean 00:22, green on both backends 00:53. |
| `psx_pad` | 2026-12-19 | 00:22 | timestamps list, not log | - psx_pad: first line 00:20, assembled clean 00:22, green on both backends 00:53. |
| `psx_pad` | 2026-12-19 | 00:37 | log | - 00:37 B4/B5: first RTL run 4/4 PASS. |
| `psx_pad` | 2026-12-19 | 00:53 | timestamps list, not log | - psx_pad: first line 00:20, assembled clean 00:22, green on both backends 00:53. |
| `psx_host` | 2026-12-19 | 00:23 | timestamps list, not log | - psx_host: first line 00:23, assembled clean 00:24, green on both backends 00:53. |
| `psx_host` | 2026-12-19 | 00:24 | timestamps list, not log | - psx_host: first line 00:23, assembled clean 00:24, green on both backends 00:53. |
| `psx_host` | 2026-12-19 | 00:37 | log | - 00:37 B4/B5: first RTL run 4/4 PASS. |
| `psx_host` | 2026-12-19 | 00:53 | timestamps list, not log | - psx_host: first line 00:23, assembled clean 00:24, green on both backends 00:53. |
| `pulse_dial_tx` | 2026-12-19 | 00:47 | timestamps list, not log | - pulse_dial_tx: first line 00:47, assembled clean 00:52, green model 01:08, RTL 01:09. |
| `pulse_dial_tx` | 2026-12-19 | 00:52 | timestamps list, not log | - pulse_dial_tx: first line 00:47, assembled clean 00:52, green model 01:08, RTL 01:09. |
| `pulse_dial_tx` | 2026-12-19 | 01:08 | timestamps list, not log | - pulse_dial_tx: first line 00:47, assembled clean 00:52, green model 01:08, RTL 01:09. |
| `pulse_dial_tx` | 2026-12-19 | 01:09 | timestamps list, not log | - pulse_dial_tx: first line 00:47, assembled clean 00:52, green model 01:08, RTL 01:09. |
| `pulse_dial_rx` | 2026-12-19 | 00:54 | timestamps list, not log | - pulse_dial_rx: first line 00:54, assembled clean 00:57, green model 01:08, RTL 01:09. |
| `pulse_dial_rx` | 2026-12-19 | 00:57 | timestamps list, not log | - pulse_dial_rx: first line 00:54, assembled clean 00:57, green model 01:08, RTL 01:09. |
| `pulse_dial_rx` | 2026-12-19 | 01:08 | timestamps list, not log | - pulse_dial_rx: first line 00:54, assembled clean 00:57, green model 01:08, RTL 01:09. |
| `pulse_dial_rx` | 2026-12-19 | 01:09 | timestamps list, not log | - pulse_dial_rx: first line 00:54, assembled clean 00:57, green model 01:08, RTL 01:09. |
| `somfy_tx` | 2026-12-19 | 01:38 | log | - 01:38-01:41 somfy_tx written, clean under --strict, green on the model (scaled). |
| `somfy_tx` | 2026-12-19 | 01:39 | draft write-up | `somfy_tx`: first line 01:38 ET on 2026-12-19, assembled clean with `--strict` 01:39, green on the model 01:41 (the real-rate frame 01:48), on the RTL 01:48. |
| `somfy_tx` | 2026-12-19 | 01:41 | log | - 01:38-01:41 somfy_tx written, clean under --strict, green on the model (scaled). |
| `somfy_tx` | 2026-12-19 | 01:48 | log | - 01:48 RTL 3/3 passed; real-rate tx on the model passed; shards passed. |
| `somfy_rx` | 2026-12-19 | 01:40 | log | - 01:40-01:43 somfy_rx written, clean, green on the model. |
| `somfy_rx` | 2026-12-19 | 01:41 | draft write-up | `somfy_rx`: first line 01:40, assembled clean 01:41, green on the model 01:43, on the RTL 01:48. |
| `somfy_rx` | 2026-12-19 | 01:43 | log | - 01:40-01:43 somfy_rx written, clean, green on the model. |
| `somfy_rx` | 2026-12-19 | 01:48 | log | - 01:48 RTL 3/3 passed; real-rate tx on the model passed; shards passed. |
| `m0110_kbd` | 2026-12-19 | 01:33 | summary | Timestamps: m0110_kbd first line 01:33, clean --strict 01:36, green both backends 02:01; |
| `m0110_kbd` | 2026-12-19 | 01:36 | summary | Timestamps: m0110_kbd first line 01:33, clean --strict 01:36, green both backends 02:01; |
| `m0110_kbd` | 2026-12-19 | 01:57 | log | - 01:57 model: 10 passed in 220 s. 02:01 RTL: TESTS=3 PASS=3 FAIL=0 (410 s wall). Shard |
| `m0110_kbd` | 2026-12-19 | 02:01 | summary | Timestamps: m0110_kbd first line 01:33, clean --strict 01:36, green both backends 02:01; |
| `m0110_host` | 2026-12-19 | 01:36 | summary | m0110_host first line 01:36, clean 01:37, green both backends 02:01. |
| `m0110_host` | 2026-12-19 | 01:37 | summary | m0110_host first line 01:36, clean 01:37, green both backends 02:01. |
| `m0110_host` | 2026-12-19 | 01:57 | log | - 01:57 model: 10 passed in 220 s. 02:01 RTL: TESTS=3 PASS=3 FAIL=0 (410 s wall). Shard |
| `m0110_host` | 2026-12-19 | 02:01 | summary | m0110_host first line 01:36, clean 01:37, green both backends 02:01. |
| `updi_host` | 2026-12-19 | 02:22 | summary | Timestamps (ET, 2026-12-19): start 02:17; first line 02:22; clean 02:26; model green 02:41; RTL green 02:43; |
| `updi_host` | 2026-12-19 | 02:22 | draft write-up | Written 2026-12-19: `updi_host` first line 02:22, clean under `--strict` 02:26, green on the model 02:41 and on the RTL 02:43; |
| `updi_host` | 2026-12-19 | 02:26 | summary | Timestamps (ET, 2026-12-19): start 02:17; first line 02:22; clean 02:26; model green 02:41; RTL green 02:43; |
| `updi_host` | 2026-12-19 | 02:41 | log | - 02:41 model: 17 passed in 121 s (pyt2.log). Import check ok (4 RTL scenarios collected), |
| `updi_host` | 2026-12-19 | 02:43 | log | - 02:43 RTL 4/4 PASS (126-word build). check_all quick steps: loomisa check, gen --check, |
| `updi_host` | 2026-12-19 | 02:51 | log | - 02:51 RTL 4/4 PASS on the 127-word build; model 18 passed (115 s); strict clean; import |
| `oregon_tx` | 2026-12-19 | 02:23 | log | - 02:25 oregon_tx.loom first line 02:23, clean under --strict 02:25. |
| `oregon_tx` | 2026-12-19 | 02:25 | log | - 02:25 oregon_tx.loom first line 02:23, clean under --strict 02:25. |
| `oregon_tx` | 2026-12-19 | 02:34 | draft write-up | `oregon_tx`: first line 02:23 ET on 2026-12-19, assembled clean with `--strict` 02:25, green on the model 02:34 (the real-rate copy 02:41), on the RTL 02:39. |
| `oregon_tx` | 2026-12-19 | 02:39 | log | - 02:39 RTL: TESTS=3 PASS=3 FAIL=0. |
| `oregon_tx` | 2026-12-19 | 02:41 | log | - 02:41 Model module: 15 passed in 330 s (real-rate copy 280 s). |
| `oregon_rx` | 2026-12-19 | 02:26 | log | - 02:27 oregon_rx.loom first line 02:26, clean 02:27. Model written; decoder checked on both captures. |
| `oregon_rx` | 2026-12-19 | 02:27 | log | - 02:27 oregon_rx.loom first line 02:26, clean 02:27. Model written; decoder checked on both captures. |
| `oregon_rx` | 2026-12-19 | 02:36 | draft write-up | `oregon_rx`: first line 02:26, assembled clean 02:27, green on the model 02:36, on the RTL 02:39. |
| `oregon_rx` | 2026-12-19 | 02:39 | log | - 02:39 RTL: TESTS=3 PASS=3 FAIL=0. |
| `bell103_orig` | 2026-12-19 | 03:47 | log | - 03:47 B2 first line written (firmware/bell103_orig.loom). 03:50 assembled clean --strict, .tick 88 (37 words). |
| `bell103_orig` | 2026-12-19 | 03:50 | log | - 03:47 B2 first line written (firmware/bell103_orig.loom). 03:50 assembled clean --strict, .tick 88 (37 words). |
| `bell103_orig` | 2026-12-19 | 03:57 | log | - 03:57 B5 tools/tests/test_fw_bell103.py: 13 passed on the model (155 s). test/test_fw.py: import + MODULES entry. RTL run started (rtl1.log). |
| `bell103_orig` | 2026-12-19 | 04:00 | log | - 04:00 RTL green: test_bell103_rx_fast_source PASS (72 s wall), test_bell103_together PASS (102 s wall); 0.57 M clocks in all. |
| `bell103_answer_rx` | 2026-12-19 | 03:51 | log | - 03:51 B3 first line written (firmware/bell103_answer_rx.loom). Next: B4 model, B5 tests. |
| `bell103_answer_rx` | 2026-12-19 | 03:52 | log | - 03:52 B3 assembled clean --strict (47 words, no WAITD). B4 tools/protomodels/bell103.py written (sources read by a web agent: 591-014-100 Table A, V.21 1988 sec 2/3/7, minimodem.c 911-921 |
| `bell103_answer_rx` | 2026-12-19 | 03:57 | log | - 03:57 B5 tools/tests/test_fw_bell103.py: 13 passed on the model (155 s). test/test_fw.py: import + MODULES entry. RTL run started (rtl1.log). |
| `bell103_answer_rx` | 2026-12-19 | 04:00 | log | - 04:00 RTL green: test_bell103_rx_fast_source PASS (72 s wall), test_bell103_together PASS (102 s wall); 0.57 M clocks in all. |
| `df1_node` | 2026-12-19 | 03:50 | log | - 03:50 ET: df1_node.loom first line written. |
| `df1_node` | 2026-12-19 | 03:56 | log | - 03:56 ET: df1_node.loom assembles clean with --strict: 242 words (241 code 0x000..0x0F0, thread 2 vector JMP at 0x100), 15 pairs, worst slack 92 clocks at .tick 32, 0 warnings. Reentrant: tw |
| `df1_node` | 2026-12-19 | 03:59 | summary | Timestamps (ET): start 03:45; first line 03:50; clean --strict 03:56 (final form 03:59); green model 04:01; green RTL 04:07. |
| `df1_node` | 2026-12-19 | 04:01 | summary | Timestamps (ET): start 03:45; first line 03:50; clean --strict 03:56 (final form 03:59); green model 04:01; green RTL 04:07. |
| `df1_node` | 2026-12-19 | 04:07 | log | - 04:07 ET: RTL (LOOM_FW_ONLY=test_fw_df1): TESTS=5 PASS=5 FAIL=0, 253 s wall, 16.31 ms simulated (815 k clocks at the testbench's 20 ns; about 6 % over the 770 k guide). |
| `wwvb_gen` | 2026-12-19 | 04:36 | log | - 04:36 first line of wwvb_gen.loom. |
| `wwvb_gen` | 2026-12-19 | 04:43 | log | - 04:43 assembled --strict clean at 128 words (first draft 162). |
| `wwvb_gen` | 2026-12-19 | 04:45 | log | - 04:45 model 6 passed; RTL and shard started. |
| `wwvb_gen` | 2026-12-19 | 04:50 | log | - 04:50 RTL 2 passed. 04:52 summary written; stopping. |
| `hpil_device` | 2026-12-19 | 04:34 | log | - 04:33 started. 04:34 program first line. 04:37 first assembly clean. |
| `hpil_device` | 2026-12-19 | 04:37 | log | - 04:33 started. 04:34 program first line. 04:37 first assembly clean. |
| `hpil_device` | 2026-12-19 | 04:46 | log | - 04:40 first receiver too slow (all frames 0x8000); rewritten with a JP look loop and pulse bits behind a sentinel. 04:46 clean at 128 words. 04:47 model green. 04:48 RTL started. 04:51 RTL green. |
| `hpil_device` | 2026-12-19 | 04:47 | log | - 04:40 first receiver too slow (all frames 0x8000); rewritten with a JP look loop and pulse bits behind a sentinel. 04:46 clean at 128 words. 04:47 model green. 04:48 RTL started. 04:51 RTL green. |
| `hpil_device` | 2026-12-19 | 04:51 | summary | Timestamps (ET, 2026-12-19): start 04:33; first line 04:34; assembled clean 04:37 (first receiver), 04:46 (final); green model 04:47; green RTL 04:51; summary 04:55. |
| `ltalk_node` | 2026-12-20 | 23:38 | log | - 23:38 first line of firmware/ltalk_node.loom written; 23:45 assembled --strict clean (270 words, 0x000-0x10D: thread 0 only; 15 pairs, worst slack 13 clocks, 1 .bounded). Next: B3 model. |
| `ltalk_node` | 2026-12-20 | 23:45 | log | - 23:38 first line of firmware/ltalk_node.loom written; 23:45 assembled --strict clean (270 words, 0x000-0x10D: thread 0 only; 15 pairs, worst slack 13 clocks, 1 .bounded). Next: B3 model. |
| `ltalk_node` | 2026-12-20 | 23:50 | log | - 23:50 model: 5 passed (assemble, FCS check, FM-0 model, rts_cts_data, bad_fcs). MODULES line added to test/test_fw.py. RTL run started (rtl1.log). Model-only tests added (enq_ack, ... |
| `ltalk_node` | 2026-12-21 | 00:01 | log | - 00:01 RTL GREEN (ltalk_node): test_ltalk_bad_fcs PASS (2.26 ms sim, 221 s wall), test_ltalk_rts_cts_data PASS (2.38 ms sim, 208 s wall); 429 s wall in all (about 520 clocks/s with ... |
| `ltalk_send` | 2026-12-21 | 00:00 | log | - 00:01 second program started: firmware/ltalk_send.loom (host packets out under CSMA/CA, RTS -> CTS -> data; broadcast). First line 00:00 (dated 2026-12-21 in its header). Assembled strict ... |
| `ltalk_send` | 2026-12-21 | 00:03 | log | - 00:01 second program started: firmware/ltalk_send.loom (host packets out under CSMA/CA, RTS -> CTS -> data; broadcast). First line 00:00 (dated 2026-12-21 in its header). Assembled strict clean 00:03 ... |
| `ltalk_send` | 2026-12-21 | 00:09 | log | - 00:09 model: all 6 sender tests pass (directed, retries without CTS, defers to traffic, broadcast, largest packet + assemble). ... |
| `ltalk_send` | 2026-12-21 | 00:21 | draft write-up | **Timestamps** (Eastern, 2026-12-21): first line 00:00; assembled `--strict` clean 00:03; green on the model 00:09; green on the RTL 00:21. |
| `ltalk_send` | 2026-12-21 | 00:28 | log | - 00:28 RTL rerun on the final files (rtl3.log): 3/3 PASS, 305 s wall (less load than run 2). |
| `maple_host` | 2026-12-20 | 23:25 | log | - 23:25 maple_host.loom first line written. 23:37 model maple.py written (B4), round trip ok. |
| `maple_host` | 2026-12-20 | about 23:38 | draft write-up | the model written 23:30 to 23:37; the program's first line about 23:38, assembled `--strict` clean about 23:43 (falls 20/24/28 apart, fixed about 23:45), green on the model 23:46 and on the RTL 23:58. |
| `maple_host` | 2026-12-20 | about 23:43 | draft write-up | the model written 23:30 to 23:37; the program's first line about 23:38, assembled `--strict` clean about 23:43 (falls 20/24/28 apart, fixed about 23:45), green on the model 23:46 and on the RTL 23:58. |
| `maple_host` | 2026-12-20 | about 23:46 | draft write-up | the model written 23:30 to 23:37; the program's first line about 23:38, assembled `--strict` clean about 23:43 (falls 20/24/28 apart, fixed about 23:45), green on the model 23:46 and on the RTL 23:58. |
| `maple_host` | 2026-12-20 | 23:58 | log | - 23:58 RTL: test_maple_host_get_condition PASS (215 s), test_maple_host_reads_device_info PASS (287 s), 502 s in all: over the 2-minute budget, so device_info is now model_only. |
| `maple_dev` | 2026-12-21 | 00:01 | log | - 00:01 (2026-12-21) B3 started: maple_dev.loom first line written (header dated 2026-12-21). MapleHost model added. |
| `maple_dev` | 2026-12-21 | 00:08 | log | - 00:08 maple_dev assembled --strict clean (472 words). 00:12 device model tests green first time. |
| `maple_dev` | 2026-12-21 | 00:12 | log | - 00:08 maple_dev assembled --strict clean (472 words). 00:12 device model tests green first time. |
| `maple_dev` | 2026-12-21 | 00:25 | draft write-up | **Timestamps** (Eastern, 2026-12-21, approximate): first line 00:01, assembled `--strict` clean 00:08, green on the model 00:12 and on the RTL 00:25. |
| `zwave_tx` | 2026-12-20 | 23:21 | log | - 23:21 zwave_tx.loom first line; 23:22 assembled clean --strict (88 words, thread 0, .tick 100, |
| `zwave_tx` | 2026-12-20 | 23:22 | log | - 23:21 zwave_tx.loom first line; 23:22 assembled clean --strict (88 words, thread 0, .tick 100, |
| `zwave_tx` | 2026-12-20 | 23:31 | log | - 23:31 model: first 10 tests passed (227 s). RTL run started 23:31:54 (3 scenarios). |
| `zwave_tx` | 2026-12-21 | 00:13 | log | - 00:13 RTL run 2 (23:50:38-00:13:14): 3/3 PASS. tx_r2_sends_the_wavingz_frame 5.03 ms sim, |
| `zwave_rx` | 2026-12-20 | 23:23 | log | - 23:23 zwave_rx.loom first line; 23:24 assembled clean --strict (77 words then 78 with CNT clear, |
| `zwave_rx` | 2026-12-20 | 23:24 | log | - 23:23 zwave_rx.loom first line; 23:24 assembled clean --strict (77 words then 78 with CNT clear, |
| `zwave_rx` | 2026-12-20 | 23:31 | log | - 23:31 model: first 10 tests passed (227 s). RTL run started 23:31:54 (3 scenarios). |
| `zwave_rx` | 2026-12-20 | 23:49 | log | - 23:49 RTL run 1 (23:31:54-23:48:55, 905 s wall, shared machine): rx_r2_receives_the_wavingz_frame PASS (5.21 ms sim), rx_flags_a_bad_checksum PASS (10-octet preamble version, 4.73 ms), ... |
| `sd_host` | 2026-12-21 | 01:06 | log | - 01:06 first line of sd_host.loom; 01:08 assembled --strict clean (first try, 119 words). |
| `sd_host` | 2026-12-21 | 01:08 | log | - 01:06 first line of sd_host.loom; 01:08 assembled --strict clean (first try, 119 words). |
| `sd_host` | 2026-12-21 | 01:14 | log | - 01:14 model 7/7 green. 01:18 RTL 2/2 green (84 s wall, 2.49 ms simulated). |
| `sd_host` | 2026-12-21 | 01:18 | log | - 01:14 model 7/7 green. 01:18 RTL 2/2 green (84 s wall, 2.49 ms simulated). |
| `disk2_write` | 2026-12-21 | 01:02 | log | - 01:02 disk2_write: first line written. 01:03 tools/protomodels/disk2.py written (self-check: rule |
| `disk2_write` | 2026-12-21 | 01:10 | log | - 01:10 disk2_write assembled --strict --staged-edges clean (265 words, 64 pairs, worst slack 73 |
| `disk2_write` | 2026-12-21 | 01:12 | log | - 01:12 test_disk2_write_sector green on the model (40 s). MODULES line added. RTL run started |
| `disk2_write` | 2026-12-21 | 01:21 | log | - 01:21 disk2_write GREEN ON RTL (test_disk2_write_sector, 432 s wall, 14.7 ms sim). Writer done: |
| `disk2_read` | 2026-12-21 | 01:13 | log | - 01:13 disk2_read: first line written. 01:17 assembled --strict clean (first 375 words overlapped |
| `disk2_read` | 2026-12-21 | 01:17 | log | - 01:13 disk2_read: first line written. 01:17 assembled --strict clean (first 375 words overlapped |
| `disk2_read` | 2026-12-21 | 01:20 | log | - 01:20 test_disk2_read_bad_data_checksum green on the model. finds_its_sector at jitter 0.2 gave |
| `disk2_read` | 2026-12-21 | 01:30 | log | - 01:30 disk2_read GREEN ON RTL: test_disk2_read_bad_data_checksum (490 s wall, 16.3 ms sim). |
| `nexa_tx` | 2026-12-21 | 02:12 | log | - 02:12 nexa_tx first line; 02:14 assembled clean (--strict, 73 words, worst slack 12 clocks at .tick 32). |
| `nexa_tx` | 2026-12-21 | 02:14 | log | - 02:12 nexa_tx first line; 02:14 assembled clean (--strict, 73 words, worst slack 12 clocks at .tick 32). |
| `nexa_tx` | 2026-12-21 | 02:22 | log | - 02:22 model: 15/15 passed (tools/tests/test_fw_nexa.py), test/test_fw.py import + MODULES line added. |
| `nexa_tx` | 2026-12-21 | 02:26 | log | - 02:26 RTL: LOOM_FW_ONLY=test_fw_nexa make: TESTS=3 PASS=3 FAIL=0 (100 s Icarus, 4.0 ms sim at 20 ns |
| `nexa_rx` | 2026-12-21 | 02:18 | log | - 02:18 nexa_rx first line; 02:19 assembled clean (79 words, no deadline pairs: WAITE/WAITP T windows). |
| `nexa_rx` | 2026-12-21 | 02:19 | log | - 02:18 nexa_rx first line; 02:19 assembled clean (79 words, no deadline pairs: WAITE/WAITP T windows). |
| `nexa_rx` | 2026-12-21 | 02:22 | log | - 02:22 model: 15/15 passed (tools/tests/test_fw_nexa.py), test/test_fw.py import + MODULES line added. |
| `nexa_rx` | 2026-12-21 | 02:26 | log | - 02:26 RTL: LOOM_FW_ONLY=test_fw_nexa make: TESTS=3 PASS=3 FAIL=0 (100 s Icarus, 4.0 ms sim at 20 ns |
| `adsb_rx` | 2026-12-21 | about 02:16 | log | - B2 adsb_rx.loom: first line ~02:16, assembled clean --strict ~02:18 (174 words, 0x000..0x0BF, |
| `adsb_rx` | 2026-12-21 | about 02:18 | log | - B2 adsb_rx.loom: first line ~02:16, assembled clean --strict ~02:18 (174 words, 0x000..0x0BF, |
| `adsb_rx` | 2026-12-21 | 02:19 | log | model 8/8 green 02:19 (first set); RTL 2/2 PASS 02:21 (WSL clock), 1.34 ms sim each, 67 s Icarus. |
| `adsb_rx` | 2026-12-21 | 02:21 | log | model 8/8 green 02:19 (first set); RTL 2/2 PASS 02:21 (WSL clock), 1.34 ms sim each, 67 s Icarus. |
| `a717_tx` | 2026-12-21 | 03:04 | log | - 03:04 a717_tx first line; 03:06 assembled clean --strict (52 words, 12 pairs, worst slack 8 clk at .tick 76). |
| `a717_tx` | 2026-12-21 | 03:06 | log | - 03:04 a717_tx first line; 03:06 assembled clean --strict (52 words, 12 pairs, worst slack 8 clk at .tick 76). |
| `a717_tx` | 2026-12-21 | 03:11 | log | - 03:10 model a717.py written; 03:11 TX green on model; 03:12 RX + together green on model (9 passed). |
| `a717_tx` | 2026-12-21 | 03:18 | log | - 03:18 RTL: 4/4 PASS (rtl.log), 152 s real, 10.9 ms simulated. |
| `a717_rx` | 2026-12-21 | 03:07 | log | - 03:07 a717_rx first line; 03:09 assembled clean --strict (128 words, no WAITD). |
| `a717_rx` | 2026-12-21 | 03:09 | log | - 03:07 a717_rx first line; 03:09 assembled clean --strict (128 words, no WAITD). |
| `a717_rx` | 2026-12-21 | 03:12 | log | - 03:10 model a717.py written; 03:11 TX green on model; 03:12 RX + together green on model (9 passed). |
| `a717_rx` | 2026-12-21 | 03:18 | log | - 03:18 RTL: 4/4 PASS (rtl.log), 152 s real, 10.9 ms simulated. |
| `c64tape_save` | 2026-12-21 | about 03:10 | summary | Timestamps (ET): saver first line ~03:10, loader ~03:16, both assembled clean 03:19, model green on main scenarios 03:20, RTL 2/2 03:25, RTL 3/3 03:31. |
| `c64tape_save` | 2026-12-21 | 03:19 | summary | Timestamps (ET): saver first line ~03:10, loader ~03:16, both assembled clean 03:19, model green on main scenarios 03:20, RTL 2/2 03:25, RTL 3/3 03:31. |
| `c64tape_save` | 2026-12-21 | 03:20 | log | - 03:03 start. 03:05-03:12 sources. 03:20 model passes. 03:25 RTL 2/2. 03:31 RTL 3/3 with fault scenario. 03:33 done. |
| `c64tape_save` | 2026-12-21 | 03:25 | log | - 03:03 start. 03:05-03:12 sources. 03:20 model passes. 03:25 RTL 2/2. 03:31 RTL 3/3 with fault scenario. 03:33 done. |
| `c64tape_load` | 2026-12-21 | about 03:16 | summary | Timestamps (ET): saver first line ~03:10, loader ~03:16, both assembled clean 03:19, model green on main scenarios 03:20, RTL 2/2 03:25, RTL 3/3 03:31. |
| `c64tape_load` | 2026-12-21 | 03:19 | summary | Timestamps (ET): saver first line ~03:10, loader ~03:16, both assembled clean 03:19, model green on main scenarios 03:20, RTL 2/2 03:25, RTL 3/3 03:31. |
| `c64tape_load` | 2026-12-21 | 03:20 | log | - 03:03 start. 03:05-03:12 sources. 03:20 model passes. 03:25 RTL 2/2. 03:31 RTL 3/3 with fault scenario. 03:33 done. |
| `c64tape_load` | 2026-12-21 | 03:25 | log | - 03:03 start. 03:05-03:12 sources. 03:20 model passes. 03:25 RTL 2/2. 03:31 RTL 3/3 with fault scenario. 03:33 done. |
| `eth_ping` | 2026-12-22 | about 23:26 | log | - B3 first line ~23:26, assembled --strict clean ~23:30: firmware/eth_ping.loom, 359 words |
| `eth_ping` | 2026-12-22 | about 23:30 | log | - B3 first line ~23:26, assembled --strict clean ~23:30: firmware/eth_ping.loom, 359 words |
| `eth_ping` | 2026-12-22 | 23:33 | log | - B4 test module written ~23:31, model green 23:33 (10 passed: 9 backend scenarios + layout). RTL run started ~23:32 (2 RTL scenarios), log rtl.log. |
| `eth_ping` | 2026-12-22 | 23:33 | summary | Times: first line ~23:26, --strict clean ~23:30, model green 23:33, RTL green 23:33. |
| `fdxb_tag` | 2026-12-22 | 23:28 | log | - 23:33 B2 model done (tools/protomodels/fdxb.py; KERMIT check 0x2189 ok). B3 tag: first line 23:28, assembled clean 23:30 (87 words, 0x100-0x156, buffer 0x170-0x17F), model green 23:32 |
| `fdxb_tag` | 2026-12-22 | 23:30 | log | - 23:33 B2 model done (tools/protomodels/fdxb.py; KERMIT check 0x2189 ok). B3 tag: first line 23:28, assembled clean 23:30 (87 words, 0x100-0x156, buffer 0x170-0x17F), model green 23:32 |
| `fdxb_tag` | 2026-12-22 | 23:32 | log | - 23:33 B2 model done (tools/protomodels/fdxb.py; KERMIT check 0x2189 ok). B3 tag: first line 23:28, assembled clean 23:30 (87 words, 0x100-0x156, buffer 0x170-0x17F), model green 23:32 |
| `fdxb_tag` | 2026-12-22 | 23:34 | log | - 23:34 tag RTL PASS (test_fdxb_tag_to_model_reader, 37 s wall). |
| `fdxb_reader` | 2026-12-22 | 23:34 | log | - B4 reader: first line 23:34, assembled clean 23:35 (122 words), first model run failed (the |
| `fdxb_reader` | 2026-12-22 | 23:35 | log | - B4 reader: first line 23:34, assembled clean 23:35 (122 words), first model run failed (the |
| `fdxb_reader` | 2026-12-22 | 23:37 | log | fixed with a half-bit phase shift before the header (126 words); model green 23:37. |
| `fdxb_reader` | 2026-12-22 | 23:44 | draft write-up | `fdxb_reader` first line 23:34, assembled clean 23:35, green on the model 23:37 (after the half-bit phase fix) and on the RTL 23:44 |
| `gbprinter_dev` | 2026-12-22 | 23:25 | log | - dev: first line 23:25; clean --strict 23:27; model green about 23:28. |
| `gbprinter_dev` | 2026-12-22 | 23:27 | log | - dev: first line 23:25; clean --strict 23:27; model green about 23:28. |
| `gbprinter_dev` | 2026-12-22 | about 23:28 | log | - dev: first line 23:25; clean --strict 23:27; model green about 23:28. |
| `gbprinter_dev` | 2026-12-22 | 23:50 | log | - 23:50 first RTL run: dev scenario passed on the RTL; pair hung on both backends (a |
| `gbprinter_host` | 2026-12-22 | about 23:32 | log | - host: first line about 23:32; clean --strict 23:36; model green 23:40. |
| `gbprinter_host` | 2026-12-22 | 23:36 | log | - host: first line about 23:32; clean --strict 23:36; model green 23:40. |
| `gbprinter_host` | 2026-12-22 | 23:40 | log | - host: first line about 23:32; clean --strict 23:36; model green 23:40. |
| `gbprinter_host` | 2026-12-23 | 00:06 | log | that no gap is short (longest under 1 ms). 00:06 RTL 2/2 green (dev and host). |
| `cc608_enc` | 2026-12-23 | about 00:36 | log | - 00:36 sources read (below); model and encoder written; encoder first line ~00:36. |
| `cc608_enc` | 2026-12-23 | 00:38 | log | - 00:38 cc608_enc assembled --strict clean: 152 words (0x000..0x097, spills 24 into thread 1's quarter), |
| `cc608_enc` | 2026-12-23 | 00:39 | log | - 00:39 model tests green (5). 00:43 RTL green (line21_pair, null_pair: 2 PASS, 44 s Icarus each). |
| `cc608_enc` | 2026-12-23 | 00:43 | log | - 00:39 model tests green (5). 00:43 RTL green (line21_pair, null_pair: 2 PASS, 44 s Icarus each). |
| `cc608_dec` | 2026-12-23 | 00:45 | log | - 00:45 cc608_dec.loom first line; 00:46 assembled --strict clean: 54 words (thread 2, 0x100..), |
| `cc608_dec` | 2026-12-23 | 00:46 | log | - 00:45 cc608_dec.loom first line; 00:46 assembled --strict clean: 54 words (thread 2, 0x100..), |
| `cc608_dec` | 2026-12-23 | 00:47 | log | 16 deadline pairs, worst slack 17 clocks, 1 bounded; 00:47 model green (7 quick tests). |
| `cc608_dec` | 2026-12-23 | 00:50 | draft write-up | **Wall clock** (2026-12-23, Eastern): first line written 00:45, assembled `--strict` clean 00:46, green on the model 00:47, green on the RTL 00:50. |
| `flexray_tx` | 2026-12-23 | about 00:42 | draft write-up | flexray_tx first line about 00:42, assembled clean about 00:44, green on the model about 00:48; |
| `flexray_tx` | 2026-12-23 | about 00:44 | draft write-up | flexray_tx first line about 00:42, assembled clean about 00:44, green on the model about 00:48; |
| `flexray_tx` | 2026-12-23 | 00:48 | log | - 00:42 model done; 00:48 TX green (model); 00:56 RX green (model); 00:59 all 11 model |
| `flexray_tx` | 2026-12-23 | 01:01 | log | tests; 01:01 RTL 3/3; 01:05 RTL rerun on final files 3/3. |
| `flexray_rx` | 2026-12-23 | about 00:49 | draft write-up | flexray_rx first line about 00:49, assembled clean about 00:52, green on the model 00:56 and with its error scenarios about 00:59; |
| `flexray_rx` | 2026-12-23 | about 00:52 | draft write-up | flexray_rx first line about 00:49, assembled clean about 00:52, green on the model 00:56 and with its error scenarios about 00:59; |
| `flexray_rx` | 2026-12-23 | 00:56 | log | - 00:42 model done; 00:48 TX green (model); 00:56 RX green (model); 00:59 all 11 model |
| `flexray_rx` | 2026-12-23 | 01:01 | log | tests; 01:01 RTL 3/3; 01:05 RTL rerun on final files 3/3. |
| `nfcv_card` | 2026-12-23 | about 01:26 | draft write-up | nfcv_card first line about 01:26, assembled clean about 01:31, green on the model about 01:33, on the RTL 01:36:42; |
| `nfcv_card` | 2026-12-23 | about 01:31 | draft write-up | nfcv_card first line about 01:26, assembled clean about 01:31, green on the model about 01:33, on the RTL 01:36:42; |
| `nfcv_card` | 2026-12-23 | about 01:33 | draft write-up | nfcv_card first line about 01:26, assembled clean about 01:31, green on the model about 01:33, on the RTL 01:36:42; |
| `nfcv_card` | 2026-12-23 | 01:36 | draft write-up | nfcv_card first line about 01:26, assembled clean about 01:31, green on the model about 01:33, on the RTL 01:36:42; |
| `nfcv_reader` | 2026-12-23 | about 01:36 | draft write-up | nfcv_reader first line about 01:36, assembled clean about 01:38, green on the model about 01:40, on the RTL 01:41:38 (both RTL scenarios, 117 s wall: card 6.70 ms simulated, |
| `nfcv_reader` | 2026-12-23 | about 01:38 | draft write-up | nfcv_reader first line about 01:36, assembled clean about 01:38, green on the model about 01:40, on the RTL 01:41:38 (both RTL scenarios, 117 s wall: card 6.70 ms simulated, |
| `nfcv_reader` | 2026-12-23 | about 01:40 | draft write-up | nfcv_reader first line about 01:36, assembled clean about 01:38, green on the model about 01:40, on the RTL 01:41:38 (both RTL scenarios, 117 s wall: card 6.70 ms simulated, |
| `nfcv_reader` | 2026-12-23 | 01:41 | draft write-up | nfcv_reader first line about 01:36, assembled clean about 01:38, green on the model about 01:40, on the RTL 01:41:38 (both RTL scenarios, 117 s wall: card 6.70 ms simulated, |
| `srxl2_device` | 2026-12-23 | 01:27 | log | - B2 01:30 model. B3 device: first line 01:27, clean --strict 01:33, model green 01:40, RTL green 01:41. |
| `srxl2_device` | 2026-12-23 | 01:33 | log | - B2 01:30 model. B3 device: first line 01:27, clean --strict 01:33, model green 01:40, RTL green 01:41. |
| `srxl2_device` | 2026-12-23 | 01:40 | log | - B2 01:30 model. B3 device: first line 01:27, clean --strict 01:33, model green 01:40, RTL green 01:41. |
| `srxl2_device` | 2026-12-23 | 01:41 | log | - B2 01:30 model. B3 device: first line 01:27, clean --strict 01:33, model green 01:40, RTL green 01:41. |
| `srxl2_master` | 2026-12-23 | 01:43 | log | - B4 master: first line 01:43, clean --strict 01:45, model green 01:46, RTL green 01:49. |
| `srxl2_master` | 2026-12-23 | 01:45 | log | - B4 master: first line 01:43, clean --strict 01:45, model green 01:46, RTL green 01:49. |
| `srxl2_master` | 2026-12-23 | 01:46 | log | - B4 master: first line 01:43, clean --strict 01:45, model green 01:46, RTL green 01:49. |
| `srxl2_master` | 2026-12-23 | 01:49 | log | - B4 master: first line 01:43, clean --strict 01:45, model green 01:46, RTL green 01:49. |
| `qspi_flash` | 2026-12-23 | 02:11 | log | - 02:11 program first line written; 02:12 assembled clean (147 words first, cut to 127, then 126). |
| `qspi_flash` | 2026-12-23 | 02:12 | log | - 02:11 program first line written; 02:12 assembled clean (147 words first, cut to 127, then 126). |
| `qspi_flash` | 2026-12-23 | 02:19 | log | - 02:19 model 6/6 green. MODULES line added. RTL run started 02:21 (background). |
| `qspi_flash` | 2026-12-23 | 02:22 | summary | Timestamps: first line 02:11, assembled clean 02:12, model green 02:19, RTL green 02:22 (run 81 s). |
| `usbpd_sink` | 2026-12-23 | about 02:19 | log | - ~02:19 first line of usbpd_sink.loom; ~02:21 assembled clean --strict. |
| `usbpd_sink` | 2026-12-23 | about 02:21 | log | - ~02:19 first line of usbpd_sink.loom; ~02:21 assembled clean --strict. |
| `usbpd_sink` | 2026-12-23 | about 02:23 | log | step had already run in the EOP's bit 1); removed. ~02:23 model green (8 passed). |
| `usbpd_sink` | 2026-12-23 | 02:27 | log | - 02:24-02:27 (WSL clock) RTL: 3/3 pass, 151 s. |
| `vitc_enc` | 2026-12-23 | about 03:01 | log | - 03:0x B3: firmware/vitc_enc.loom first line written ~03:01; assembled clean --strict ~03:07: |
| `vitc_enc` | 2026-12-23 | about 03:07 | log | - 03:0x B3: firmware/vitc_enc.loom first line written ~03:01; assembled clean --strict ~03:07: |
| `vitc_enc` | 2026-12-23 | 03:10 | log | - 03:10 model green (6/6, long ones 70 s); 03:11 RTL green (test_vitc_line14_field1 PASS, |
| `vitc_enc` | 2026-12-23 | 03:11 | log | - 03:10 model green (6/6, long ones 70 s); 03:11 RTL green (test_vitc_line14_field1 PASS, |
| `msf_gen` | 2026-12-23 | 03:02 | log | - msf_gen.loom: first line 03:02; assembled clean --strict 03:05 (118 words, 16 pairs, |
| `msf_gen` | 2026-12-23 | 03:05 | log | - msf_gen.loom: first line 03:02; assembled clean --strict 03:05 (118 words, 16 pairs, |
| `msf_gen` | 2026-12-23 | 03:07 | log | - 03:07 model: 6 passed (2 model, gen minute, leap+next, outage, real seconds). Gen RTL |
| `msf_gen` | 2026-12-23 | 03:10 | log | - 03:10 gen RTL: test_msf_gen_minute PASS (29 s wall). msf_gen green on both backends. |
| `msf_rx` | 2026-12-23 | 03:08 | log | - msf_rx.loom: first line 03:08; assembled clean --strict 03:11 (180 words, 0x100..0x1B3, |
| `msf_rx` | 2026-12-23 | 03:11 | log | - msf_rx.loom: first line 03:08; assembled clean --strict 03:11 (180 words, 0x100..0x1B3, |
| `msf_rx` | 2026-12-23 | 03:13 | log | error pass 03:13 (a test bug, the source scheduled at cycle 0, fixed). RTL run of the |
| `msf_rx` | 2026-12-23 | 03:14 | log | - 03:14 RTL all three PASS (rtl_all1.log). Model-only rx scenarios added and passing. |
| `tpi_host` | 2026-12-23 | 23:38 | log | - 23:38 tpi_host first line; 23:41 --strict clean (127 words; tick 17: at 16 a staged edge can land 1 clock late); |
| `tpi_host` | 2026-12-23 | 23:41 | log | - 23:38 tpi_host first line; 23:41 --strict clean (127 words; tick 17: at 16 a staged edge can land 1 clock late); |
| `tpi_host` | 2026-12-23 | 23:42 | log | 23:42 green on the model; 23:44 green on the RTL (3/3). |
| `tpi_host` | 2026-12-23 | 23:44 | log | 23:42 green on the model; 23:44 green on the RTL (3/3). |
| `tpi_target` | 2026-12-23 | 23:45 | log | - 23:45 tpi_target first line; 23:48 --strict clean; 23:50 green on the model; 23:53 green on the RTL (5/5 module). |
| `tpi_target` | 2026-12-23 | 23:48 | log | - 23:45 tpi_target first line; 23:48 --strict clean; 23:50 green on the model; 23:53 green on the RTL (5/5 module). |
| `tpi_target` | 2026-12-23 | 23:50 | log | - 23:45 tpi_target first line; 23:48 --strict clean; 23:50 green on the model; 23:53 green on the RTL (5/5 module). |
| `tpi_target` | 2026-12-23 | 23:53 | log | - 23:45 tpi_target first line; 23:48 --strict clean; 23:50 green on the model; 23:53 green on the RTL (5/5 module). |
| `dxl_servo` | 2026-12-23 | 23:36 | log | Timestamps dxl_servo: first line 23:36 ET 12-23, assembled clean 23:48, green on model 23:52 (first 5 bodies) / 23:57 (all 10), green on RTL 00:00 12-24. |
| `dxl_servo` | 2026-12-23 | 23:48 | log | Timestamps dxl_servo: first line 23:36 ET 12-23, assembled clean 23:48, green on model 23:52 (first 5 bodies) / 23:57 (all 10), green on RTL 00:00 12-24. |
| `dxl_servo` | 2026-12-23 | 23:57 | log | Timestamps dxl_servo: first line 23:36 ET 12-23, assembled clean 23:48, green on model 23:52 (first 5 bodies) / 23:57 (all 10), green on RTL 00:00 12-24. |
| `dxl_servo` | 2026-12-24 | 00:00 | log | Timestamps dxl_servo: first line 23:36 ET 12-23, assembled clean 23:48, green on model 23:52 (first 5 bodies) / 23:57 (all 10), green on RTL 00:00 12-24. |
| `dxl_master` | 2026-12-23 | 23:58 | log | - 00:11 ET: dxl_master.loom: first line 23:58 ET 12-23, assembled clean 00:05 (288 words, 8 pairs, worst slack 20 at the 60-clock floor, no .bounded), green on the model 00:08 (4 bodies: PING/stuffed |
| `dxl_master` | 2026-12-24 | 00:05 | log | - 00:11 ET: dxl_master.loom: first line 23:58 ET 12-23, assembled clean 00:05 (288 words, 8 pairs, worst slack 20 at the 60-clock floor, no .bounded), green on the model 00:08 (4 bodies: PING/stuffed |
| `dxl_master` | 2026-12-24 | 00:08 | log | - 00:11 ET: dxl_master.loom: first line 23:58 ET 12-23, assembled clean 00:05 (288 words, 8 pairs, worst slack 20 at the 60-clock floor, no .bounded), green on the model 00:08 (4 bodies: PING/stuffed |
| `dxl_master` | 2026-12-24 | 00:10 | log, segment | ... mute and corrupt servo), RTL test_dxl_master_ping_write_read PASS 00:10 (4.21 ms sim). |
| `pt2262_tx` | 2026-12-23 | about 23:37 | log | readings). B3: pt2262_tx.loom first line ~23:37, assembled clean --strict 23:38 (86 words, 24 |
| `pt2262_tx` | 2026-12-23 | 23:38 | log | readings). B3: pt2262_tx.loom first line ~23:37, assembled clean --strict 23:38 (86 words, 24 |
| `pt2262_tx` | 2026-12-23 | 23:41 | log | 23:41. Next: pt2262_rx.loom (B4). |
| `pt2262_tx` | 2026-12-23 | 23:56 | log | - 23:56 RTL: test_fw_pt2262 4/4 PASS (rx captured EV1527 2.22 ms sim 29 s; corrupted word 2.99 ms |
| `pt2262_rx` | 2026-12-23 | about 23:43 | log | - 23:53 B4: pt2262_rx.loom first line ~23:43, assembled clean --strict ~23:49 (161 words: 89 in |
| `pt2262_rx` | 2026-12-23 | about 23:49 | log | - 23:53 B4: pt2262_rx.loom first line ~23:43, assembled clean --strict ~23:49 (161 words: 89 in |
| `pt2262_rx` | 2026-12-23 | 23:52 | log | deadline pairs). Model: all RX scenarios green 23:52 except the real-rate one (still running). |
| `pt2262_rx` | 2026-12-23 | 23:56 | log | - 23:56 RTL: test_fw_pt2262 4/4 PASS (rx captured EV1527 2.22 ms sim 29 s; corrupted word 2.99 ms |
