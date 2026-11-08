# The weekly AI judge pass

The nightly routine runs a judge pass on Saturday nights, or when no report
is younger than seven days. A fresh agent, with no context from the
director session, gets only the judging criteria and the path of the
hidden write-up worktree. It is not told what the director thinks is
strong or weak. When it returns, the director re-ranks the backlog with
its findings.

The routine's instruction (the nightly task's step 2, as written):

> Launch one fresh background agent (general-purpose, model opus) whose
> prompt gives it only the judging criteria above and the path of the win
> worktree, tells it to read it as a competition judge would (README
> first, then what a judge would open), score each criterion 1 to 10 with
> reasons, and list the five changes that would raise the score most,
> writing win/judge/YYYY-MM-DD.md. Do not tell it what we think is strong
> or weak.

The criteria it is given, from the organisers' update of 2026-10-09, in
their order: flexibility (reprogrammable for protocols it was not
designed for), protocols shown, unique architecture, design and
verification; the write-up must describe how AI was used; a video is
optional.

The prompt of the 2026-11-08 pass, as sent:

> You are a judge for the Jane Street protocol emulator ASIC competition
> (Tiny Tapeout, IHP CMOS5L). Read one entry, "Loom", as a competition
> judge would, and score it.
>
> The entry is the local worktree C:/Users/Thoma/asic/tt_um_loom_win (read
> only: change nothing in it, make no git state changes, run nothing that
> writes there). Start with README.md, then open whatever a judge would
> open from there (docs, firmware, tests, write-up). You may run read-only
> commands such as git log.
>
> Judging criteria, in the organisers' order of weight:
> 1. Flexibility: can it be reprogrammed for protocols it was NOT designed
>    for?
> 2. Protocols shown.
> 3. Unique architecture.
> 4. Design and verification.
> The write-up must describe how AI was used; a video is optional.
>
> Score each criterion 1 to 10 with concrete reasons (cite files), give a
> total out of 40, separately rate the AI-use write-up 1 to 10, and list
> the five changes that would raise the score most, most valuable first,
> each with what exactly a judge would want to see. Be a skeptical,
> demanding judge: note anything that looks overclaimed, inconsistent,
> hard to find, or unverified.
>
> Write the report to C:/Users/Thoma/asic/.loom_agent_scratch/win/judge/2026-11-08.md
> (the only file you write). Keep each tool call that writes under about
> 120 lines. Finish with a short summary: the scores and the five changes.

An AI judge is not a human judge. Its scores partly measure how well the
backlog answered the previous pass.
