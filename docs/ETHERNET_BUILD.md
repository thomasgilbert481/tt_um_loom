# How the chip with the Ethernet receiver was built

The submission is `main` 033939f. Its GDS, LEF and netlist (`gds/`,
`lef/`, `verilog/`) were hardened on NC State's Hazel cluster as job
2790134 (build "v16"), not by GitHub's `gds` job, and packaged by Tiny
Tapeout's custom GDS action, which also ran the hosted precheck (GitHub
run 49629084110). This page says why, how the build was reached, and
what checks it. The build record itself (configuration, scripts, tool
and PDK versions, timing and LVS reports, file hashes) is
[`hardening/README.md`](../hardening/README.md). What the receiver does
is in [`docs/ETHERNET.md`](ETHERNET.md).

Words used here. A chip is checked at three **corners**: slow (low supply
voltage, hot), typical and fast. **Setup**: a signal must reach a flop a
little before the clock edge; negative **slack** means the chip is too
slow at that clock. **Hold**: it must stay put a little after the edge.
**LVS** (layout versus schematic): the drawn layout is the same circuit
as the netlist. **DRC** (design rule check): the layout obeys the
foundry's spacing and width rules. **Antenna**: a long wire can collect
charge during manufacture and damage a gate; the flow adds diodes to
stop it. **Routing guides**: the boxes global routing plans for each
net, which detailed routing must then lay real wires inside. **False
path**: a chain of gates that exists but that the logic never uses in
one clock, so the timing tool is told not to check it. **SDF**: every
cell's delay from a build, used for gate-level simulation with real
timing.

## The result

| Item | Result |
|---|---|
| Build | Hazel job 2790134, source 1fba210 with the v16 configuration (`src/config.json`, `src/loom.sdc`); LibreLane 3.1.0.dev8, IHP-Open-PDK e73adb40, tt-support-tools 53ac72e; 20 CPUs, 19.7 h (2026-12-14 12:48 to 2026-12-15 08:33 ET) |
| Clock | 22 ns (45.45 MHz); Ethernet runs at 40 MHz, inside this |
| Setup | slow (1.08 V, 125 C) +0.363 ns; typical (1.20 V, 25 C) +6.679 ns; fast (1.32 V, -40 C) +6.574 ns; 0 violations |
| Hold | slow +0.514 ns; typical +0.229 ns; fast +0.067 ns; 0 violations |
| Design rules | 4 max-slew violations (slow corner), 1 max-fanout (each corner), 0 max-capacitance; not fixed |
| LVS, routing DRC, antenna | 0 errors, 0, 0 violating nets |
| Magic DRC | 57,924 errors and 12 illegal overlaps, the same as the v2 build below; 57,924 is also the count of the transmit-only submission 19a5513 (`docs/AREA.md`). Magic reads the inside of the IHP SRAM macro, which the reference SRAM project's configuration notes triggers massive DRC in Magic, so the flow does not stop on it (`ERROR_ON_MAGIC_DRC` false, `docs/tt_cmos5l_facts.md`). The precheck for this process does not run Magic; it runs the foundry's KLayout DRC deck, and that passed |
| Size | 50,136 standard cells (114,989 instances with fill and tap cells), 57.7 % utilisation, die 1724.16 x 710.64 um |
| Packaging and precheck | `main` 033939f, run 49629084110: packaging, hosted ttihp27a precheck and viewer all pass. The packaged netlist, GDS and LEF have the same SHA-256 as the Hazel build's (`hardening/SHA256SUMS`; netlist 9dcb8c94...d143). The same files passed on `erx` 634bd41, run 49607293025 |
| Gate level | Hazel job 2790176, on that netlist with its typical-corner SDF: 74 of 74 PHY-GL-SDF groups, 137 of 137 firmware scenarios, including the receiver's groups e3, e4 and e5 (6 h 26 min on 20 CPUs). This stands in for the hosted `gl_test`, which the custom GDS route does not run |

One timing exception is applied at sign-off: setup is not checked on one
host debug path, which is proved false (below). The margin at the slow
corner, +0.363 ns, is thin; the worst path is a real one from the
instruction memory.

## Why off GitHub

GitHub stops a job at 6 hours. With the receiver in, the `gds` job did
not finish: two runs on branch `erx` (47493913935 and 47867519482) were
cancelled at the limit, both in detailed routing, on 2026-12-05 and
after. Timing those runs against the cluster's logs gave about 16.4 h
for a whole build on GitHub's 4-core runner (an estimate; the same
method gives 5.46 h for 19a5513, which measured 5.15 h). Per core the
two machines were about equally fast: over 42 detailed-routing steps
found in both machines' logs, the CPU time was 55,619 s on the cluster
and 55,032 s on GitHub (a measurement from those logs, which are not
committed). The cluster has more cores and lets a
job run up to 30 h, which is why it was used. The settings that could
shorten the job safely would have saved about 2.2 h, leaving an estimated 14 h.

The cluster was checked first: it rebuilt the transmit-only submission
19a5513 (job 2314884) and produced exactly its netlist, byte for byte
(SHA-256 86f0d222...d80c, as in `docs/AREA.md`).

Thomas asked the organisers whether a design built this way can be
submitted. They answered by email on 2026-12-13; the answer below is
paraphrased from that email, as recorded in `docs/DECISIONS.md` D-037.
Yes, if the GDS, LEF and netlist
are committed and packaged with Tiny Tapeout's custom GDS action, the
repository also holds the build scripts and configuration, the tool and
PDK versions and the timing and LVS reports, and the hosted precheck
passes on the packaged files. A gate-level simulation is recommended,
not required. D-037's amendment of 2026-12-14 records the route.
`.github/workflows/gds.yaml` now only packages the committed files and
runs the precheck; it never runs the flow.

### Why LibreLane 3.1.0.dev8, not dev4

LibreLane is the open-source flow that turns the Verilog into a layout.
In the same email the organisers recommend version 3.1.0.dev4 for
designs that use the IHP SRAM macro, because dev6 and later have a
power-grid check that reports false shorts around that macro. They fix
no version; they ask only that the hosted precheck pass. The submission
uses dev8, for two reasons:

- the power-grid check is already answered: `src/pdn_cfg.tcl` (merged
  in 6012bcb) replaces the flow's default power-grid setup for the SRAM
  macro, and with it the check passes (`docs/DECISIONS.md` D-037). The
  submitted build's IR-drop report (the supply voltage lost in the
  power wires; `hardening/reports/misc/irdrop.rpt`, typical corner)
  shows a worst drop of 0.03 % on both the supply and the ground net;
- dev4 does not close timing on this design: the dev4 build (v0 below,
  Hazel job 2501338) routed but missed setup at the slow corner by
  6.371 ns.

## How the build was reached

No build changed the logic in `src/`; they differ only in flow settings.
The main builds:

| Build | Hazel job | What changed | Result |
|---|---|---|---|
| first | 2342030 | the receiver's first build | 9.2 h; slow-corner setup -5.9 ns, from long detoured wires on weak drivers |
| v0 | 2501338 | the older flow version the transmit-only submission used | routed; slow-corner setup -6.371 ns |
| v1, v7 to v10 | 2501342, 2745353, 2745358, 2753596, 2753599 | raised wire-load estimates, slew limits, margins | each stopped about 1.2 to 1.5 h in, at the start of detailed routing, on a broken routing guide |
| v2 | 2501345 | shorter wire length before a repeater is added | routed clean in 21.6 h; slow-corner setup -1.629 ns on 4 paths; typical and fast met; hold met; LVS 0 |
| v5, v11, v12, v14 | 2501352, 2753603, 2754994, 2756518 | v2 or v9 plus a moved memory macro, raised estimates, the guide fix or the false path during routing | out of the 30 h limit in detailed routing, no result |
| v15 | 2771073 | v2 plus the guide fix and the false path during routing | cancelled at about iteration 61 of 64 with 722 routing violations |
| v16 | 2790134 | v2's configuration plus the false path at sign-off only | the submission: every corner met (table above) |

Three findings came out of these builds. None could have been found in
simulation.

**The wire-load estimate was too low.** Before routing, the flow
estimates each wire's load and repairs paths that look slow. Replaying
v2's timing at the step after that repair (running the timing tool
again on v2's saved design as it stood just after the repair, before
detailed routing, with the estimated wire loads), the worst endpoint showed
+3.558 ns; after routing, with real wires, the same endpoint showed
-1.629 ns. On every net of that path the real load was 1.6 to 2.4 times
the estimate. The repair margins tried (1 to 2 ns) were smaller than
that error, so the repair never saw the violation. Raising the estimate
(v1, v11, v12, v14) found real violations but seemed to crowd routing
into not finishing; no build isolates that one change, so it is a
reading of the logs, not proved.

**The routing guides were broken.** Five builds stopped as detailed
routing began, each on one net whose guide "is not connected to design"
(the router's DRT-0218 error). It looked random. A replay on the same
placement settled it: the step that writes the guides routes, repairs
timing, places new buffers and routes again in one process, and leaves
a few guides wrong. A fresh global route in a new process passed the
guide check. That fix (one extra global routing step) removed the stop,
but no build with it routed clean, so v16 does not carry it, just as v2
did not.

**The last four failing paths cannot happen.** v2's four failing paths
all start at the instruction memory's output and end in the register
that holds a host debug read of a thread register (`h_dbg_rdata`). The
chain exists in the gates: the instruction's register field can pick the
register-file read address, and the read value can load the debug
register. But not in one clock. The read address takes the instruction's
field only while a thread has an instruction in decode, and a debug read
loads from the register file only when no instruction is in decode; if
one is there, the debug register holds or takes a source with no
instruction-memory input. So `src/loom.sdc` is the flow's default
constraints plus one exception: setup is not checked from the memory's
16 output pins to the 16 debug-register flops. Hold stays checked, and
every other path stays checked. If the build does not find exactly 16
pins and 16 flops, the file warns and applies nothing.

The argument was then proved on the whole chip, not only argued
(`formal/dbgfp.sby`, section DBG-FP of `formal/README.md`). The proof
evaluates the chip's next-state function twice on the same state and
pads with two different memory outputs, and asserts that the debug
register's next value is the same. It holds in every state (k-induction,
8 s) and in every state reachable from reset (`abc pdr`, 12 s). A cover
shows a debug read completing while the two memory outputs differ, so
the assertion is not true for an empty reason, and two broken versions
of the read logic fail it, as they must. `scripts/formal.sh` runs it and
checks both controls fail; CI formal passes with it (`erx` run
49362924785, `main` run 49629084148). The proof is about the value the
flops capture, not glitches, which is why hold stays timed. The
constraint's object lists in the netlist are exactly the 16 memory pins
and 16 flops.

The three proof terms, one line each:

- **k-induction**: a proof that a property holds in any state at all,
  reachable or not, by showing that it can never go from true to false
  in one step (here the property is about one step, so depth 1 is the
  whole proof).
- **`abc pdr`**: a proof engine (property-directed reachability, in the
  ABC tool) that shows the property holds in every state the chip can
  reach from reset, however many clocks later.
- **cover**: the opposite question, asked to the same tool: find one
  run in which a given event happens. If none existed, the assertion
  could be true only because the case it talks about never occurs.

**Why v2's routing was kept.** v2 was the only receiver build that
routed clean, and its one fault was on this false path. Four attempts to
fix the miss by changing settings (v11, v12, v14, v15) each ran 22 to 30
h and ended without a routed chip. So v16 is v2's configuration with the
exception added only at sign-off, not during placement and routing. Its
netlist came out byte-identical to v2's, its LEF identical and its GDS
different, and its own sign-off met every corner.

## Packaging

The packaging route was tried before any build passed, with v2's files:
on `erx` the workflow copied from the organisers' template packaged them
and the hosted precheck passed all 10 checks (run 49160951205,
2026-12-13). v16's files then passed on `erx` 634bd41 (run 49607293025)
and on `main` 033939f (run 49629084110), with the packaged files equal to
the Hazel build's.

## Not done

- An RTL change that removes the debug path altogether (finish a debug
  read one clock later) was written and checked off the branch, but not
  applied: it would have needed a new build and its full verification.
- The routing-guide fix is not in the submitted configuration.
- The hosted `gl_test` does not run on the custom GDS route; gate 7 above
  is the gate-level evidence.
- The full timing path reports are megabytes each and are not committed;
  `hardening/reports/sta/` has the per-corner summaries.
- Nothing has run on silicon.
