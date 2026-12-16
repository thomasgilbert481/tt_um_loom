# D-037 gate 7: gate level on the submitted netlist

Gate 7 of D-037 (`docs/DECISIONS.md`) asked for every PHY-GL-SDF group to
be run again on the new netlist, plus groups for the receiver, and for all
of them to pass. This page says what was run and how to read and repeat
it. The per-group results are in
[`d037-gate7-results.txt`](d037-gate7-results.txt).

Terms used here:

- **Netlist**: the chip as a list of standard cells and the wires between
  them, written out by the hardening flow (`verilog/tt_um_loom.nl.v`).
- **SDF** (Standard Delay Format): a file of the delay of every cell and
  wire, for one process corner. The typical corner is 1.20 V and 25 C.
- **Group**: one line of `scripts/gl/sdf_groups.txt`, a set of cocotb
  tests run together in one simulator build.
- **Scenario**: one cocotb test, for example one firmware program sending
  one frame, judged at the chip's pins.

## What ran

| Item | Value |
|---|---|
| Where | Hazel job 2790176, NC State's Hazel cluster, one node with 20 CPUs, 20 groups at a time |
| When | 2026-12-14, 13:01 to 19:27 ET: 6 h 26 min. The longest group, d1d (AX.25), took 385 min |
| Netlist | SHA-256 `9dcb8c94884aa6ece782e19956611ace421701b74577315a5b0ab71a7062d143`, the netlist in `verilog/` and in `hardening/SHA256SUMS` |
| Delays | the typical-corner SDF of the same netlist, cell delays only (`scripts/gl/sdf_filter.py --cells-only`); SHA-256 of the file the simulator read `8fa3c23aab5fb77514d68a8f5e338f8470f20593541402cd9f63f389e2e2d186` |
| Test bench | commit f0162cb (`scripts/gl/`, `test/`); the group list there is the one in the repository now |
| Simulator | Icarus Verilog through cocotb, as CI's `gl_test` job |
| Groups | 74 of 74 passed |
| Scenarios | 137 of 137 passed, none failed, none skipped |

The 74 groups are the 71 groups that passed on the previous submission's
netlist (130 scenarios, `docs/VERIFICATION.md`, PHY-GL-SDF), run again,
plus three receiver groups:

- e3: `test_erx_chip_ids_csrs_and_a_frame`, the receiver's ID and control
  registers and one frame through the pads (1 scenario);
- e4: five `eth_rx` scenarios: frames of 64, 65 and 128 bytes at the
  jitter limit, a bad frame check sequence reported, and a receive FIFO
  overflow reported;
- e5: `eth_echo`, `test_eth_echo_one_frame` (1 scenario).

**Which build the netlist came from.** The job was set up from Hazel
build 2501345 ("v2"). The submitted build, Hazel 2790134, used the same
placement and routing settings and added only the sign-off timing file.
Its netlist came out byte-identical (same SHA-256). Its full typical SDF
differs from 2501345's in one line only, the file's creation date:

| File | SHA-256 |
|---|---|
| typical SDF of build 2501345 (`tt_um_loom__nom_typ_1p20V_25C.sdf`) | `d4ec71a74a45b365548756aafb6a4731364be5ccac31115d321cd2ad579da8f2` |
| typical SDF of build 2790134, the submission | `89164341cfcbe54f5f28a59db72a905bb4fe43c145a3895f4eee90b313504666` |
| cells-only file made from 2501345's, read by gate 7 | `8fa3c23aab5fb77514d68a8f5e338f8470f20593541402cd9f63f389e2e2d186` |
| cells-only file made from 2790134's | `b61efeec84465bd5f7f88262c312e28db20cbcdc7275ed61451c9b8949d4d53c` |

The last two were made again on 2026-12-15 with `scripts/gl/sdf_filter.py
--cells-only` from the two builds' result files. The first came out byte
for byte as the file gate 7 read; the two differ only in the date line.
So the delays gate 7 used are the submitted build's delays.

## What gate 7 does not cover

- One corner only, the typical one. The slow and fast corners are covered
  by static timing analysis (`hardening/reports/sta/`), not by simulation.
- Cell delays only. Wire delays were left out, as in every earlier
  PHY-GL-SDF run, because they make Icarus tens of times slower
  (`scripts/gl/README.md`).
- Icarus applies the delays but not the timing checks (setup and hold
  violations are not flagged by the simulator; its log warns "Timing
  checks are not supported"). Setup and hold are the job of static timing analysis.
- The SRAM macro has no delay model in the SDF; `sdf_filter.py` drops it.
- Scenarios are judged at the pins. `test/rtl_bench.py` has no retire
  record on the netlist, so only tests that check pins mean anything at
  gate level (`scripts/gl/README.md`).
- The typical SDF files are build outputs and are not committed. Their
  hashes above are the record.

## How to read the results file

[`d037-gate7-results.txt`](d037-gate7-results.txt) starts with comment
lines (`#`): the job, the times, the commit, every hash above and the
three cell-model files' hashes. Then one line a group, in the order of
`scripts/gl/sdf_groups.txt`:

```
e5    PASS test_fw   scenarios 1 passed 1 failed 0  sim_us 1517  wall_min 25  exit 0  test_eth_echo_one_frame
```

`PASS` means the group's run exited 0 and no scenario failed.
`scenarios`, `passed` and `failed` are cocotb's own counts for the group.
`sim_us` is the simulated time in microseconds, `wall_min` the minutes it
took. The rest of the line names the scenarios that ran. The columns
`scenarios` add up to 137 and `passed` to 137.

## How to run it again

The scripts are in `scripts/gl/` (see its `README.md`). They run in Linux
or WSL with the repository's tool setup (`scripts/dev_env.sh`).

1. Make a directory `FETCH` with the netlist and the cell models, laid out
   as `scripts/gl/fetch.sh` lays them out:
   `FETCH/tt_submission/tt_um_loom.v` (a copy of
   `verilog/tt_um_loom.nl.v`) and the three IHP cell-model files under
   `FETCH/pdk/ihp-sg13cmos5l/libs.ref/`. Gate 7 used IHP-Open-PDK commit
   `e73adb4045731ddec21634146d536380057f6a26`, the build's PDK.
   `fetch.sh RUN_ID FETCH` does this from a CI run's `tt_submission`
   artifact and takes the PDK commit that run pinned.
2. Get the build's typical SDF
   (`final/sdf/nom_typ_1p20V_25C/tt_um_loom__nom_typ_1p20V_25C.sdf`). It is
   not in the repository: it comes from rebuilding with `hardening/`
   (19.7 h on 20 CPUs for the submitted build, `hardening/README.md`) or from the build's
   result files. Check it against the hashes above.
3. Make the cells-only file:
   `python scripts/gl/sdf_filter.py RAW.sdf FETCH/typ_cells.sdf --cells-only`.
4. Run every group, N at a time:
   `scripts/gl/sdf_groups.sh FETCH FETCH/typ_cells.sdf N`. It prints one
   line a group (`TAG exit RC ** TESTS=.. PASS=.. FAIL=.. SKIP=.. **`), the
   source of the results file's counts. Give tags after N to run only
   those groups. With 20 at a time it took 6 h 26 min on Hazel; d1d alone
   simulates for more than 6 h.
