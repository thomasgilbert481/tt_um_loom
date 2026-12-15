# YouTube video outline (agreed with Thomas 2026-12-12; parked until the chip is done)

Long-form "how the chip works" video, about 10 to 12 minutes, landscape. It replaces nothing:
VIDEO_SCRIPT.md stays the short competition demo script. Built in the shorts-studio Remotion
pipeline (C:/Users/Thoma/shorts-studio) with 16:9 scenes; Thomas records the narration.
Not published until Thomas makes the write-up public (submission window).

## Direction (Thomas, 2026-12-12)
- The chip is the story, not "AI built it every night". That framing would cost us with the judges.
- AI use is still described, consistent with the write-up's AI section (the rules require it), in
  one short segment that frames it as tools inside a checked process Thomas set up.
- Strongest material: Thomas on camera explaining the design in his own words, plus one program he
  writes by hand.
- Say once that everything shown is simulation of the hardened design (no silicon yet).

## Segments
1. The problem (about 1 min). Chips hard-wire UART, SPI, I2C; a protocol nobody planned for means
   new silicon.
2. The idea (about 2 min). Four hardware threads; every bit on a pin is an instruction. Animated:
   instruction stream -> pin edges, thread interleaving.
3. Proof it is flexible (3 to 4 min). Protocols it was not designed for; four at once
   (docs/demo/waves/four_*.svg); swap a protocol while the others run (swap_*.svg); bridges with no
   host; 10BASE-T Ethernet both ways, with line coding and CRC on chip for send (D-036) and line
   coding, CRC and clock recovery on chip for receive (D-037), and `eth_echo` sending every good
   frame back with no host.
4. Why you can trust it (about 2 min). Spec first (SEMANTICS); model and RTL written separately;
   formal proofs (ISO-1, scheduler); mutation testing; gate-level simulation with SDF on the Hazel
   cluster; why the laptop and GitHub could not run the builds.
5. How it was built (about 1 min). Thomas as architect, with real decisions he made: RTL freeze
   held 2026-11-08, Ethernet receive chosen 2026-11-29, the 13.5 ns jitter bar, which Hazel
   builds to run. AI as tools with guardrails: separate agents for model and RTL (neither saw the
   other), a different model reviewing the spec, nothing counted until a test or proof passed.
6. Try it yourself (about 30 s). TRY_IT.md, quickstart.

## Thomas's parts
- Narration in his own words (record from these notes, not a word-for-word script).
- One protocol program written by hand and walked through on screen (also the judge pass's ask).
- One design trade-off explained: why the receiver samples 8 times a clock (dual-edge alone at
  40 MHz did not meet the jitter margin; delayed copies on IN2 to IN4 fixed it; docs/ETHERNET.md, "Eight samples a clock").

## Reuse
docs/demo/WAVES.md and waves/*.svg, docs/demo/loom_block.svg, the GDS render (docs/AREA.md),
firmware listings (docs/demo/LISTINGS.md), test runs from VIDEO_SCRIPT.md.
