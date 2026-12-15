# Area and timing log

One row per hardening or synthesis run that matters. Cells = standard cells after synthesis; util = placement utilisation reported by the TT flow.

| Date | Milestone | Config | Cells | Flops | Util | WNS @20ns | Notes |
|---|---|---|---|---|---|---|---|
| 2026-09-17 | M0 | hard-wired UART TX, 6x4, CI run 35244479499 | 214 synth / 314 placed | 33 | 0.52% | +13.22 ns setup, +0.13 ns hold | die 916,214 um2, core 902,417 um2; DRC 0, LVS 0, antenna 0; precheck pass; DFF `dfrbpq_1` = 49.0 um2; LibreLane 3.1.0.dev3 |
| 2026-09-17 | M1, before hardening | Yosys generic `synth`, flop imem 256x16 | 27,662 generic | 6,034 | n/a | n/a | imem 13,911 cells / 4,112 flops (50% of cells, 68% of flops); core pipeline 7,807 / 731; regfile 2,730 / 512; timers 1,723 / 388; ALU 946; host_ctl 826 / 238; decode x2 714; pins 132 / 56; SPI 61 / 35. Logic without imem about 13.7K generic cells. Mapped cell count and utilisation come from the first CI hardening of this commit. |
| 2026-09-18 | M1 hardened | CI run 35272974272, commit 03a1bca, 6x4, flop imem 256x16 | 30,988 synth / 42,559 placed | 6,039 (`dfrbpq_1`) | 78.8% | typ +1.45 ns (0 violations); slow 1.08 V 125 C -9.95 ns (1,084 endpoints, TNS -3,219 ns); fast +7.96 ns; worst hold +0.12 ns | stdcell area 710,760 um2 of 902,417 um2 core; synth area 559,128 um2, of which flops 296K (53%); DRC 0, LVS 0, antenna 0; precheck pass; gl_test pass; 188 max-slew and 17 max-cap violations; wall time: gds 4 h 39 min (detailed routing at 79% on Metal1-Metal4), precheck 3 h 27 min |

Reading of the M1 row: the design fits and is tape-out clean at the sign-off corner, but 79% utilisation leaves no room for the M2 features (FIFOs and bit engines are about 80-100K um2 more), makes each CI hardening take hours, and costs timing margin. The flop instruction memory is about half the cell area, so the M2 memory decision is also the area decision.

| Date | Milestone | Config | Cells | Flops | Util | Timing | Notes |
|---|---|---|---|---|---|---|---|
| 2026-09-18 | M0.5 SRAM smoke | branch sram-smoke 565673f, run 35377845679, 2x2, 512x16 macro FS at (12, 40) | 494 stdcells + 1 macro | (tester only) | 41.5% | setup +11.07 slow / +11.32 typ / +11.46 fast; hold +0.124 worst | macro 45,309 um2 of 126,685 um2 core; stdcells 7,203 um2; hardening about 5 min; precheck 9/9 incl. KLayout SG13CMOS5L DRC 0 violations; gl_test 5/5; recipe in facts section 11 |
| 2026-09-19 | M2 + macro hardened | branch macro-core d41fe34 (M2 RTL of 52ee9f8 + D-020/D-021), run 35419160398, 6x4, macro FS at (12, 40) | 28,825 stdcells + 1 macro (75,908 instances with fill and taps) | 3,027 | 51.5% (stdcells 48.9%) | typ +6.21 ns; fast +11.07 ns; slow -2.07 ns (23 endpoints, TNS -26.9 ns); hold +0.28 typ / +0.61 slow / +0.10 fast, 0 violations | stdcell area 419,165 um2 + macro 45,309 um2 of 902,417 um2 core; DRC 0, LVS 0, antenna 0; precheck pass; gl_test 14/15 (a test bug, BUGS 4; 15/15 locally with the fix); max-slew 156 slow / 57 typ, max-cap 28-29; Magic illegal overlaps 10 (the smoke test's four stripe crossings, two boxes each, facts 12); worst path launched by the macro +2.07 ns slow; power 11.8 mW typ; wall time gds 3 h 53 min, precheck about 2 h |

Reading of the macro row: the macro freed a third of the core (stdcell area 710,760 -> 419,165 um2) and the whole typical-corner margin came back (+1.45 -> +6.21 ns). The slow corner is down to two paths, both far more buffering than logic: 22 endpoints behind the deadline-latch fire logic, whose host thread decode went through `buf_1` fanout buffers with slews up to 1.85 ns ahead of a 16-bit subtract (D-022 moved the decode behind the subtract and was then reverted: it cost more in routing than it bought in slack, see the section below), and one `tx_th` path through a series chain of six `buf_1` (-0.26 ns). The flow's settings explain the weak buffering: `SYNTH_STRATEGY` "AREA 0", `MAX_FANOUT_CONSTRAINT` 10, `RUN_POST_GRT_RESIZER_TIMING` false, `PL_TIMING_DRIVEN` false; only the typical corner is sign-off (`TIMING_VIOLATION_CORNERS` `*typ*`). Knobs to try if slow-corner closure is wanted: a DELAY synthesis strategy, post-GRT resizer timing, timing-driven placement (each costs one 4-hour hardening to evaluate, and `src/config.json` changes need a DECISIONS entry).
| 2026-09-20 | M2 + macro + D-023, everything green | main f081f4a (D-023 pads, D-022 reverted, TICK_SEEN fix), run 35524275302, 6x4 | 28,842 stdcells + 1 macro | 3,028 | 51.4% | typ +5.98 ns; fast +10.92 ns; slow -2.48 ns (23 endpoints, TNS -38.7 ns); hold +0.28 typ, 0 violations | **every job passed**: gds 4 h 45 min, precheck 1 h 47 min, gl_test 71/71 in 12.7 min (the widened list), viewer. DRC 0, LVS 0, antenna 0; Magic illegal overlaps 10, the same four stripe crossings D-021 watches; stdcell area 418,678 um2; power 11.8 mW; detailed routing 3 h 37 min, Metal3 overflow 3,169; +17 cells against the run before it, which is D-023's pad gate |

| 2026-09-23 | M2 + D-028 (the host's TD write out of the latch-fire cone) | main e64f18a (ccc03b0's netlist), run 35779039938, 6x4 | 28,803 stdcells + 1 macro | 3,028 | 51.4% | typ +3.56 ns; fast +9.38 ns; slow -6.36 ns (36 endpoints, TNS -137.6 ns); hold +0.28 typ / +0.61 slow / +0.09 fast, 0 violations | **every job passed**: gds 4 h 05 min, precheck 1 h 46 min, gl_test pass, viewer; DRC 0, LVS 0, antenna 0; Magic overlaps 10 (D-021's four crossings); stdcell area 418,872 um2; power 11.6 mW; detailed routing 2 h 57 min, Metal3 overflow 1,248 (total 1,277), the lowest yet; max-slew 116 slow / 23 typ, max-cap 31-32. The 22 latch-fire endpoints of the previous rows are gone, as D-028 intended, and the worst path at both corners is now host debug thread select -> a 4:1 select of per-thread state -> a long, weakly buffered chain (buf_1 fanout buffers with slews of 1.9 to 3.2 ns, two hold-fix delay cells at the end) -> `pin_oe_reg[6]`. Typical margin fell from +5.98 to +3.56 ns on a change that only deleted logic, which says the earlier margin was partly placement luck: judge the typical corner's margin with that variance in mind before adding logic |

| 2026-09-23 | M3 slice A: encoders, stuffing, DIFF (D-026) on D-028 | main 8c487cc, run 35812463112, 6x4 | 30,008 stdcells + 1 macro (+1,205) | 3,089 | 52.7% | typ +4.80 ns; fast +10.13 ns; slow -4.04 ns (50 endpoints); hold +0.31 typ / +0.65 slow / +0.12 fast, 0 violations | **every job passed**: gds 4 h 36 min, precheck 1 h 57 min, gl_test pass (the slice A tests at gate level too), viewer; DRC 0, LVS 0, antenna 0; Magic overlaps 10; stdcell area 430,316 um2; power 11.7 mW; detailed routing 3 h 27 min, Metal3 overflow 2,924 (total 3,004); max-slew 160 slow / 34 typ. D-025's reading: routing under 4 h and overflow under 4,000, so slice A stays; the baseline is also under 3,500 and 3 h 45 min, so slice B may stack on it. Typical margin +4.80 against +3.56 on the run before (a logic deletion) and +5.98 before that: three runs within 2.4 ns of each other are the flow's variance, not the design's trend |
| 2026-09-23 | M3 slice B: LD/ST on the instruction memory (D-027) on slice A | main 54ebaa1, run 35871222851, 6x4 | 30,869 stdcells + 1 macro (+861) | 3,225 | 54.7% | typ +3.56 ns; fast +9.37 ns; slow -6.08 ns (93 endpoints, TNS -293.8 ns); hold +0.30 typ / +0.64 slow / +0.10 fast, 0 violations | **every job passed**: gds 4 h 38 min, precheck 1 h 52 min, gl_test pass, viewer; DRC 0, LVS 0, antenna 0; Magic illegal overlaps 10 (the stripe crossings D-021 watches); stdcell area 448,160 um2; power 12.7 mW; detailed routing 3 h 29 min, Metal3 overflow 2,252: under D-025's four hours, so slice B stays |
| 2026-09-24 | D-031: one-hot host debug thread select, on slice B | main d1ea0ac, run 35940928210, 6x4 | 31,393 stdcells + 1 macro (+524 placed; generic synthesis -156) | 3,227 | 54.7% | typ +5.38 ns; fast +10.60 ns; slow -3.53 ns (96 endpoints, TNS -135.6 ns); hold +0.29 typ / +0.63 slow / +0.09 fast, 0 violations | **every job passed**: gds 5 h 02 min, precheck 1 h 59 min, gl_test pass, viewer; DRC 0, LVS 0, antenna 0; Magic illegal overlaps 10; stdcell area 447,957 um2; power 12.5 mW; detailed routing 3 h 54 min, Metal3 overflow 1,945 (total 2,019): under D-025's four hours, by six minutes, on less congestion than slice B's run, so D-031 stays; max-slew 215 slow / 65 typ, max-cap 30-31. The debug-thread family is gone from the worst paths: slow -6.08 -> -3.53 ns (about 38 -> 42.5 MHz at that corner), typical +3.56 -> +5.38 ns. The gds job's 5 h 02 min is the longest yet, 58 minutes inside GitHub's six hours |
| 2026-09-28 | the same netlist again, dispatched by hand to measure run-to-run variance (no change to `src/`, `info.yaml` or `macro/` since d1ea0ac) | main 3832179, run 36366875261, 6x4 | 31,393 stdcells + 1 macro | 3,227 (same netlist) | 54.7% | identical to the row above: typ +5.38 ns; fast +10.60 ns; slow -3.53 ns (96 endpoints, TNS -135.6 ns); hold +0.29 typ / +0.63 slow / +0.09 fast | **every job passed**, and every number the report reads equals run 35940928210's to the last digit (cells, stdcell area 447,957 um2, power 12.5 mW, Metal3 overflow 1,945 / 2,019, slew and cap counts): the flow is deterministic for identical inputs. Only time moved, which is the runner: detailed routing 4 h 00 min (3 h 54 before), `gds` job 5 h 11 min (5 h 02), precheck 2 h 26 min (1 h 59), gl_test 44 min |
| 2026-09-28 | experiment: the same design on the **8x4** block (branch `exp-8x4`, only `tiles` changed; not on main) | branch exp-8x4 48eeef6 (main ec28c56's `src/`), run 36427897067, 8x4 | 31,407 stdcells + 1 macro (+14) | same RTL | 40.8% | typ +6.78 ns; fast +11.47 ns; slow -1.14 ns (23 endpoints, TNS -11.8 ns); hold +0.30 typ / +0.62 slow / +0.09 fast | **every job passed**: gds 4 h 02 min, precheck 2 h 31 min, gl_test 35 min, viewer; DRC 0, LVS 0, antenna 0; Magic illegal overlaps 12 (10 at 6x4); stdcell area 448,213 um2; power 12.4 mW; global-routing overflow Metal3 2, total 3 (1,945 / 2,019 at 6x4); detailed routing 2 h 53 min; max-slew 83 slow / 18 typ, max-cap 8-10. The slow corner's 23 endpoints are one family, the host's debug register address into thread 3's `NOW` and the pin registers; the X-stage family is gone |
| 2026-10-06 | BUGS 11 fix: a completion stores when `MEM_LD` is 0; `mem_we_all` removed | main e52759a, run 37475045879, 6x4 | 31,197 stdcells + 1 macro (-196) | four fewer | 54.8% | typ +5.16 ns; fast +10.44 ns; slow -3.65 ns (56 endpoints, TNS -84.8 ns); hold +0.29 typ / +0.62 slow / +0.11 fast | **every job passed**: gds 4 h 43 min, precheck 2 h 14 min, gl_test 109 of 109 (the flop-build test skipped), viewer; DRC 0, LVS 0, antenna 0; Magic overlaps 10; stdcell area 449,378 um2; power 12.7 mW; detailed routing 3 h 25 min, Metal3 overflow 2,100 (total 2,131): inside D-025's four hours, and the `gds` job 1 h 17 min inside GitHub's six; max-slew 161 slow / 22 typ, max-cap 25-29. A change that only removed logic routed 35 minutes faster than the unchanged design on more overflow: placement variance again. The slow corner is still about 42 MHz. This is the freeze candidate |
| 2026-10-07 | **8x4 on main** (D-034 adopted): the BUGS 11 fix's design, only `tiles` changed | main fdd16ef, run 37547764383, 8x4 | 31,268 stdcells + 1 macro | same RTL | 41.1% | typ +5.49 ns; fast +10.64 ns; slow -3.05 ns (24 endpoints, TNS -48.8 ns); hold +0.28 typ / +0.60 slow / +0.09 fast | **every job passed**: gds 4 h 04 min, precheck 2 h 10 min, gl_test 109 of 109 (the flop-build test skipped), viewer; DRC 0, LVS 0, antenna 0; Magic overlaps 10; stdcell area 451,082 um2; power 12.6 mW; global-routing overflow Metal3 48, total 48; detailed routing 2 h 52 min, so the `gds` job has 1 h 56 min of GitHub's six hours left; max-slew 109 slow / 25 typ, max-cap 11-13. The slow corner is about 43 MHz, not the 47 the branch run of the pre-fix design showed: placement variance again. This is the freeze candidate |
| 2026-11-09 | **Ethernet transmit serializer** (D-036, `loom_etx`) on the fdd16ef design | branch eth 35fb307, run 42552064139, 8x4 | 32,231 stdcells + 1 macro (+963 placed, +3.1 %) | see synthesis-stats | 42.1% | typ +4.73 ns; fast +10.10 ns; slow -4.24 ns (71 endpoints, TNS -78.6 ns); hold +0.28 typ / +0.61 slow / +0.09 fast, 0 violations | gds 2 h 50 min, precheck 2 h 26 min, viewer pass; gl_test did not test (the TT action could not download iverilog; the netlist was run locally instead, docs/VERIFICATION.md on the write-up branch); DRC 0 (route), LVS 0, antenna 0; Magic illegal overlaps 10; stdcell area 463,234 um2 (+12,152); power 12.5 mW; global-routing overflow Metal3 731, total 740; detailed routing 1 h 56 min (2 h 52 min on fdd16ef); max-slew 87 slow / 28 typ, max-cap 10 typ. Numbers from the run's `tt_submission/stats/metrics.csv` and the GDS_logs artifact, read 2026-11-12. Typical corner, the sign-off corner, keeps +4.73 ns at 50 MHz; the slow corner is about 41 MHz (43 before). Placement variance on fdd16ef-era rows was about 2.4 ns, so the typical change is inside it |
| 2026-11-13 | **eth merged into main** (D-036): the row above's design | main 060094f, run 43388136956, 8x4 | 32,231 stdcells + 1 macro | same netlist | 42.1% | identical to the row above (typ +4.73 ns; fast +10.10 ns; slow -4.24 ns, TNS -78.6 ns; hold +0.28 typ / +0.61 slow / +0.09 fast) | **every job passed**: gds 3 h 03 min, gl_test 129 tests (128 passed, `test_mem_on_the_flops_backend` skipped, 0 failed) in 56 min, precheck 2 h 17 min, viewer. The netlist `tt_um_loom.v` has the same SHA-256 as run 42552064139's and all 209 values in `stats/metrics.csv` are equal (the flow is deterministic, as in 2026-09-28's rerun). This is the new freeze candidate |
| 2026-11-17 | **the same design on tt-gds-action @ttihp27a** (the template's tag; LibreLane 3.1.0.dev4, ciel PDK ihp-sg13 89d42ee) | main de4ea1b (060094f's `src/`, `info.yaml`, `macro/`), run 44156905244, 8x4 | 40,392 stdcells + 1 macro (the newer PDK and flow count differently; RTL unchanged) | same RTL | 48.2% (stdcells 46.2%) | typ +6.57 ns; fast +10.62 ns; slow -1.78 ns (1 endpoint, the SRAM macro's output into a flop); hold +0.27 typ / +0.59 slow / +0.09 fast, 0 violations | **gds FAILED**, precheck and gl_test not run. This flow signs off timing at every corner (`TIMING_VIOLATION_CORNERS` `*`; @ihp-cmos5l used `*typ*`), so the slow-corner miss every Loom hardening has had since M1 (row 2026-09-18) now stops the flow. It also runs Magic DRC on the new deck: 57,924 findings (30,721 Metal2 minimum area, 25,944 "can't overlap those layers", the rest SRAM and latch-up rules), reported but not fatal (`ERROR_ON_MAGIC_DRC` false); route DRC 0, LVS 0, antenna 0, illegal overlaps 10. Power 13.9 mW; max-slew 381 slow / 36 typ, max-cap 145-152. Reverted to @ihp-cmos5l in 8198bb5 (gds run 44235579436); the submission design stays 060094f. Numbers from the run's GDS_logs artifact, read 2026-11-17 night |
| 2026-11-18 | **ttihp27a trials, first versions** (config only: design and timing repair after global routing) | branches t27-repair 005d09f (CLOCK_PERIOD 20) and t27-clk22 eb7b35a (22), runs 44370914865 and 44370916112 | same RTL | same RTL | n/a | the 22 ns run had met setup and hold at every corner after routing | both **cancelled at GitHub's 6 h job limit**: the two post-global-routing steps added about 2.5 h. Not a check failing. Timing repair after routing (`RUN_POST_GRT_RESIZER_TIMING`) dropped for the next trials |
| 2026-11-18 | **ttihp27a trial, 20 ns**: `RUN_POST_GRT_DESIGN_REPAIR` only | t27-repair c0b399d (`src/config.json` only), run 44431260603, 8x4 | 40,419 stdcells + 1 macro | same RTL | 48.3% (stdcells 46.2%) | typ +6.91 ns; fast +10.12 ns; slow **-1.24 ns** (2 endpoints, TNS -1.33 ns); hold +0.23 typ / +0.54 slow / +0.05 fast, 0 violations | **gds FAILED** after 4 h 35 min (setup at nom_slow_1p08V_125C, which this flow signs off); precheck, gl_test not run. The repair after routing narrowed the slow-corner miss from 1.78 to 1.24 ns but did not close it. Magic DRC 57,924 (same deck findings as 44156905244, not fatal); route DRC 0, LVS 0, antenna 0. Power 13.9 mW; max-slew 327, max-cap 154 (warnings). Numbers from the run's GDS_logs artifact (`final/metrics.json`, `56-openroad-stapostpnr/summary.rpt`), read 2026-11-19 night |
| 2026-11-18 | **ttihp27a trial, 22 ns**: CLOCK_PERIOD 22 and `RUN_POST_GRT_DESIGN_REPAIR` | t27-clk22 19a5513 (`src/config.json` only; RTL, `info.yaml`, `macro/` unchanged), run 44431260638, 8x4 | 40,414 stdcells + 1 macro | same RTL | 48.3% (stdcells 46.2%) | typ +8.91 ns; fast +11.66 ns; slow **+1.08 ns**; hold +0.30 typ / +0.62 slow / +0.10 fast; 0 setup and 0 hold violations at every corner | **every job passed**: gds 5 h 15 min, precheck 11 min, gl_test 129 tests (128 passed, `test_mem_on_the_flops_backend` skipped, 0 failed) in 51 min, viewer. Magic DRC 57,924 (not fatal, as above); route DRC 0, LVS 0, antenna 0. Power 12.6 mW; max-slew 373, max-cap 152 (warnings). Signed off at every corner at 45.45 MHz (22 ns); the slow corner's +1.08 ns means about 47.8 MHz there, and the typical corner's path (22 - 8.91 = 13.1 ns) leaves 50 MHz with about 6.9 ns to spare. Netlist SHA-256 86f0d222...d80c. Chosen on 2026-11-19 and fast-forwarded onto main (19a5513, gds run 44475555796); see the next row |
| 2026-11-19 | **main on the ttihp27a flow**: the row above's commit | main 19a5513, run 44475555796 (attempt 2), 8x4 | 40,414 stdcells + 1 macro | same netlist (SHA-256 86f0d222...d80c) | 48.3% | identical to the row above (`metrics.json` byte for byte) | attempt 1 was cancelled at GitHub's 6 h job limit (gds 06:54 to 12:54 UTC: global-routing repair 1 h 42 min and detailed routing 2 h 48 min against the trial's 1 h 20 and 1 h 54, then Magic DRC about 1 h). Attempt 2, rerun unchanged: **every job passed**, gds 5 h 10 min, precheck 10 min, gl_test 129 tests (128 passed, 1 skipped, 0 failed) in 66 min, viewer. **Submission hash 19a5513, run 44475555796**, until 2026-12-15 (now tag `fallback-19a5513`; the next row is the submission). The same build took over 6 h on one runner and 5 h 10 min on the next, so any rebuild can time out |
| 2026-12-15 | **the Ethernet receiver (D-037), hardened on Hazel: the submission** | source 1fba210 with `src/config.json` and the sign-off SDC `src/loom.sdc` of erx b406b54; Hazel (NC State HPC) job 2790134, LibreLane 3.1.0.dev8, IHP-Open-PDK e73adb4, tt-support-tools 53ac72e, 20 CPUs, 19.7 h; committed in 634bd41, merged to main as 033939f; packaged and prechecked by `gds` run 49629084110, 8x4 | 50,136 stdcells + 1 macro (114,989 instances with fill and taps) | 3,611 `dfrbpq_1` (synthesis) | 57.7% (stdcells 56.1%) | CLOCK_PERIOD 22 ns. typ +6.679 ns; fast +6.574 ns; slow **+0.363 ns**; hold +0.229 typ / +0.514 slow / +0.067 fast; 0 setup and 0 hold violations at every corner, with one setup-only false path in the sign-off SDC (below) | LVS 0 errors, routing DRC 0, antenna 0 violating nets; the hosted ttihp27a precheck (KLayout DRC among its checks) passed on the packaged GDS. Magic DRC 57,924 and 12 illegal overlaps, the same count as every ttihp27a build in this table (not fatal, `ERROR_ON_MAGIC_DRC` false). Die 1,225,260 um2; power 15.2 mW; max-slew 4 (slow), max-fanout 1, max-cap 0. Signed off at 45.45 MHz at every corner; the slow corner's +0.363 ns means about 46.2 MHz there, and the typical corner's path (22 - 6.679 = 15.3 ns) leaves 50 MHz with about 4.7 ns to spare. Netlist SHA-256 9dcb8c94...d143, byte-identical to the earlier Hazel build 2501345, which used the same placement and routing settings without the sign-off SDC. Gate level on this netlist: 74 of 74 PHY-GL-SDF groups, 137 of 137 firmware scenarios with typical-corner cell delays (Hazel job 2790176). Numbers from `hardening/reports/` (`sta/summary.rpt`, `misc/metrics.csv`, `misc/synthesis_stat.rpt`) |

### The receiver build, off GitHub, 2026-12-15

GitHub's `gds` job stops at six hours. With the receiver (about 3,290
more generic cells and 270 more flops before hardening) the design was
estimated at 16.4 hours on GitHub's four CPUs, so it was hardened on
NC State's Hazel cluster instead, and the organisers accepted a locally
hardened GDS, LEF and netlist packaged with Tiny Tapeout's custom GDS
action, with only the hosted precheck run on GitHub (D-037). Four
builds with other routing settings (Hazel jobs 2753603, 2754994,
2756518 and 2771073) did not finish detailed routing: three stopped at
their 30 h limit and one was cancelled near the end with 722
violations left. `docs/ETHERNET.md` links the full build history.

The submitted build routes the same way as the earlier Hazel build
2501345, whose slow corner missed setup by 1.629 ns on four endpoints.
All four were bits of `h_dbg_rdata`, the result register of the host's
debug read. The failing path runs from the instruction memory's output
through the decoder into the register file's read address and on to
`h_dbg_rdata`. It cannot carry a value in one cycle: `h_dbg_rdata` loads
from the register file only in a cycle with no instruction in decode,
and in that cycle the read address is the host's register number, not
the memory output. Static timing cannot see that. `src/loom.sdc`
declares it false for setup only (the 16 macro outputs to the 16
flops), and `formal/dbgfp.sby` proves on the whole chip that the path is
false, with two broken variants that fail as they must. With that file
the slow corner has +0.363 ns and no violation.

### Routing time is the binding constraint, 2026-09-20

| Run | Design | GRT overflow (Metal3 / total) | Detailed routing | gds job |
|---|---|---|---|---|
| 35419160398 | macro core, d41fe34 | 1,768 / 1,804 | 3 h 03 min | 3 h 53 min, finished |
| 35470401774 | the same plus D-022 (+2.2% cells) | 5,776 / 5,883 | 5 h 15 min for the first pass, 0 violations, antenna pass still to run | **cancelled at GitHub's 6 h limit** |
| 35524275302 | D-022 reverted, plus D-023's 17 cells | 3,169 / 3,271 | 3 h 37 min | 4 h 45 min, finished |
| 35779039938 | D-028 (host TD writes out of the latch-fire cone; 39 cells fewer) | 1,248 / 1,277 | 2 h 57 min | 4 h 05 min, finished |
| 35812463112 | slice A on that (+1,205 cells, +61 flops) | 2,924 / 3,004 | 3 h 27 min | 4 h 36 min, finished |
| 35871222851 | slice B on that (+861 cells, +136 flops) | 2,252 / 2,289 | 3 h 29 min | 4 h 38 min, finished |
| 35940928210 | D-031 on that (generic synthesis -156 cells, +2 flops) | 1,945 / 2,019 | 3 h 54 min | 5 h 02 min, finished |
| 36366875261 | the same netlist again, by hand, 3832179 | 1,945 / 2,019 | 4 h 00 min | 5 h 11 min, finished |
| 36427897067 | the same design on **8x4** (branch exp-8x4) | 2 / 3 | 2 h 53 min | 4 h 02 min, finished |
| 37475045879 | BUGS 11 fix, e52759a (6x4) | 2,100 / 2,131 | 3 h 25 min | 4 h 43 min, finished |
| 37547764383 | **8x4 on main**, fdd16ef (the BUGS 11 fix's design) | 48 / 48 | 2 h 52 min | 4 h 04 min, finished |
| 42552064139 | Ethernet transmit (D-036), eth 35fb307, 8x4 | 731 / 740 | 1 h 56 min | 2 h 50 min, finished |

Detailed routing is the long pole of the whole flow and it is superlinear in
congestion: two per cent more cells, concentrated in the timers, tripled the
Metal3 overflow and nearly doubled the routing time. The third run says how
much of that to trust: two designs seventeen cells apart came out at 1,768 and
3,169 Metal3 overflow and 3 h 03 min and 3 h 37 min of routing, so placement
varies by that much on its own. D-022's 5,776 is still well outside that
spread, but the practical reading is that the margin under the six-hour limit
is one to two hours and partly luck, not a comfortable three. Tiny Tapeout re-runs this
flow when a project is submitted, so six hours is a hard budget, not a CI
inconvenience. Judge an RTL change that adds wiring by what it does to
`Metal3 overflow` in the global-routing report, not only by cell count.
Knobs if a future change needs the room: `PL_TARGET_DENSITY_PCT` (60 today,
and the placer has space at 51.5 per cent utilisation), cell padding, or a
smaller version of the change itself (D-022's outcome note).

### The same netlist twice, 2026-09-28

Run 36366875261 hardened the design of run 35940928210 again, with nothing
changed in `src/`, `info.yaml` or `macro/`, to find out what the freeze run
of an unchanged design will do. Two answers:

- **The flow is deterministic.** Every number the report reads came out
  identical: cells, area, power, Metal3 overflow 1,945 and total 2,019,
  slack at all three corners, 96 slow-corner endpoints, slew and cap counts.
  The "half an hour of placement variance" of D-025 therefore comes from
  changes to the input, however small, and not from the flow. The freeze
  run of an unchanged design reproduces this netlist, as long as the
  `ihp-cmos5l` branch of the Tiny Tapeout action (a branch, not a pinned
  version) does not change underneath it.
- **Time is the runner's.** The same work took 4 h 00 min 07 s of detailed
  routing against 3 h 54 min (2.6 per cent), 5 h 11 min 22 s of `gds` job
  against 5 h 02 min (3 per cent), and 2 h 26 min of precheck against
  1 h 59 min (a separate job with its own six hours).

The margin that is left: the `gds` job spent 71 minutes outside detailed
routing this time, so on a runner like this one it fails GitHub's six
hours if routing passes about 4 h 49 min, and the unchanged design sits 49
minutes inside the limit. Its routing also measured 4 h 00 min 07 s, so
D-025's four-hour line for accepting a change is inside the runner's noise
for this design. That line gates changes only, and D-032 plans none.

### The same design on 8x4, 2026-09-28

The organisers said on 2026-09-28 to keep designing to 6x4 and treat 8x4 as
an upgrade; the cmos5l tools have had the 8x4 block since 2026-09-21
(`docs/tt_cmos5l_facts.md` section 2). Run 36427897067 hardened main's
design with nothing changed but `tiles`, on branch `exp-8x4`, to see what
the upgrade buys. Against the same design at 6x4 (run 36366875261):

| | 6x4 | 8x4 |
|---|---|---|
| Utilisation | 54.7 % | 40.8 % |
| Global-routing overflow, Metal3 / total | 1,945 / 2,019 | 2 / 3 |
| Detailed routing | 4 h 00 min | 2 h 53 min |
| `gds` job (GitHub's limit is 6 h) | 5 h 11 min | 4 h 02 min |
| Setup slack, typical / fast | +5.38 / +10.60 ns | +6.78 / +11.47 ns |
| Setup slack, slow (1.08 V, 125 C) | -3.53 ns, 96 endpoints (about 42.5 MHz) | -1.14 ns, 23 endpoints (about 47.3 MHz) |
| Max-slew violations, slow / typical | 215 / 65 | 83 / 18 |

Every job passed at 8x4. The congestion is gone, the `gds` job has almost
two hours of margin instead of 49 minutes, and the X-stage path family
(`tx_th` into the W stage) no longer violates at any corner; the one family
left at the slow corner is the host's debug register address into thread
3's `NOW` and the pin registers, whose fix is already noted above. What
did not shrink as much as the overflow: detailed routing still takes almost
three hours, so its time follows the amount of wiring more than the
congestion once the congestion is low. Two things to read before adopting
it: Magic's illegal-overlap count is 12 against 10 (the stripe crossings
D-021 watches; precheck passes), and main moves only when the organisers
confirm 8x4 (a DECISIONS entry and the `tiles` line; the macro and stripe
keys carried over unchanged).

Main moved to 8x4 on 2026-10-06 (D-034 adopted), on the design with the
BUGS 11 fix, and its run (37547764383) repeated the routing result: every
job passed, overflow 48, detailed routing 2 h 52 min, the `gds` job 4 h 04
min. It did not repeat the slow corner: -3.05 ns on 24 endpoints (about 43
MHz) against the branch run's -1.14 ns. The two netlists differ only by the
BUGS 11 fix, so the 4 ns spread between these runs is placement, not
design; the datasheet states what the run on main measured.

### M2 RTL, Yosys generic synthesis (not hardened), 2026-09-18

| Step | Flat cells | Flops | Longest path (ltp, generic cells) | Notes |
|---|---|---|---|---|
| M1 baseline | 27,560 | 6,039 | 48 | timer compare path |
| D-019 one-hot W rings | 26,966 | 6,076 | 48 | core 7,807 -> 6,512 cells; thread-select cone depth 22 -> 5, fanout 308 -> 33 |
| + FIFOs | 29,240 | 6,695 | 48 | +2,274 cells, +619 flops |
| + IRQ fix | 29,323 | 6,702 | 49 | |
| + bit engine (manual) | 31,917 | 7,099 | 48 | loom_be 792 cells |
| + deadline-latched SETP, VERSION 2 | 33,425 | 7,138 | 63 | watch: the latch-fire compare (NOW against the next TD) is a new deep path; imem is still 13,905 of the cells until the macro replaces it |
| + SRAM macro instruction memory, 512 words (D-020, branch macro-core) | 19,456 (19,455 + the macro) | 3,027 | 61 | the macro as a blackbox (read like LibreLane reads the MACROS `nl` view): -13,969 cells, -4,111 flops against the line above (4,096 array bits and 16 read-data flops go; the 9th host write-address bit adds one); `loom_imem_macro` is 11 generic cells (address mux, `~we`, the macro); flattened instance `u_loom.u_imem.g_macro.u_macro.sram` |
| main after the macro-core merge (06bf925, adds the TICK_SEEN fix) | 19,493 | 3,028 | 62 | |
| + D-022 latch-fire restructure (reverted 2026-09-20) | 19,921 | 3,028 | 60 | three subtractors per thread instead of one; the TD' mux and `tick` move behind them. Reverted on routing cost: see the row below |
| + M3 slice A: encoders, stuffing, DIFF (D-026, 2026-09-22) | 19,850 (from 19,164 before it) | 3,089 (+61) | 62 | measured by the RTL agent with `synth -top tt_um_loom -flatten` on the macro's port stub read as a blackbox, which reproduces the flop count and the ltp of the rows above but not their cell count (19,164 for the same design the row above the D-022 one reports as 19,493: a different Yosys read of the macro stub), so the delta is the number: +686 cells (+3.6 per cent), of which 52 flops are narrow per-thread state in `loom_be` and the rest one shared encoder/stuffer/decoder cone in the X stage behind `xsel`. No new deep path. Its hardening, after run 35779039938, is the D-025 reading |
| + M3 slice B: LD/ST on the instruction memory (D-027, 2026-09-22) | 20,512 (+662 at the chip level; +593 in `loom_core`) | 3,154 (+65 at the chip level, +136 in `loom_core`: 104 for the per-thread held access, 20 for the section-5 state, 12 in the W stage; the port-only macro stub prunes the write-data path at the top) | 60 | measured by the RTL agent with the recipe of the row above (its base reproduces slice A's 3,089 flops). Per-thread held address and store word after the D-027 amendment; `dec_ok` gates every decode-driven effect off in a completion slot. Its hardening, after slice A's, is the D-025 reading |


### The slow corner after D-028, 2026-09-23

D-028 removed the family it aimed at (the 22 endpoints behind the latch-fire
subtractor), and the run also routed fastest of any so far. The corner did
not close: the worst path (-6.36 ns slow, +3.56 ns typical, `pin_oe_reg[6]`)
still starts at the host's debug thread select, `h_dbg_thread`, which the
host side decodes with a 2-bit compare that fans out to every per-thread
register's write enable and to the 4:1 selects of the debug read path,
exactly the shape D-019 removed from the W stage. The cells on the path
show what costs the time: `buf_1` fanout buffers driving 0.3 pF with slews
of 1.9 to 3.2 ns, and two hold-fix delay cells (1.3 ns) inserted for the
fast corner. The structural fix to try, as D-031 after slices A and B have
their D-025 readings, is the host-side twin of D-019: a registered one-hot
thread select for the debug port, loaded from the ADDR byte cycles before
the write strobe, so no thread-number decode sits on a host write path.
Four flops, less fanout, and the E+4 rule of HOST_PROTOCOL untouched.

### The slow corner after D-031, 2026-09-24

D-031 (run 35940928210) took its family off the list: no path in the slow
corner's report starts at the debug thread select any more, the worst slack
went from -6.08 to -3.53 ns and the negative slack from -293.8 to -135.6 ns,
and the typical margin from +3.56 to +5.38 ns. The 96 violating endpoints
that remain are two families, both the same shape as the one D-031 removed,
a registered select fanned out through `buf_1` chains:

- 63 start at the X stage's thread number `tx_th[1]` and end at the W
  stage's result and flag registers (`tr_val`, `tr_flags`), worst -3.53 ns:
  the 4:1 selects of per-thread state in X, a `nor2_1` driving the select
  (3.9 ns) and a ripple chain after it. The fix of the same kind would be an
  X-stage one-hot ring, the X-stage twin of D-019.
- 33 start at the host's debug register address `h_dbg_reg[5]` and end at
  thread 3's `NOW` counter and `pin_out_reg[7]`, worst -2.53 ns: the 8-bit
  compare that makes a host `TICK_INT` or `TICK_FRAC` write still sits in the
  `acc_clr -> tick -> NOW` cone D-031 took the thread compare out of. The fix
  would be a pre-decoded write class registered in `loom_host_ctl`.

Neither is planned. The typical corner, which is the one the datasheet signs
at 50 MHz, has +5.38 ns; the slow corner is stated at its measured clock
(PLAN M4); and this run's detailed routing, 3 h 54 min, is six minutes inside
D-025 on the lowest overflow since D-028, which says the placement variance
of about half an hour is now the whole margin. Each fix would cost a
hardening of its own and add logic to a design whose `gds` job already takes
5 h 02 min of GitHub's six hours.
