# Lanewright `codex exec` mode on the hard task (16 Nov 2026)

Six valid cells on the Go task of the [hard benchmark](../hard-2026-11-10/README.md), Codex only. This is a **descriptive** report of a new execution mode, not a test of any hypothesis: three runs per model cannot reach a two-sided exact permutation p below 0.10.

## What was run

- **Mode.** Lanewright's `codex exec` mode: the orchestrating Codex session starts each role (implementer, tester, reviewer, schema owner) as its own `codex exec` process, instead of one session playing the roles in turn. Build SHA-256 `57446872…`, cut from a feature branch; not a release.
- **Task, grader, prompt.** The same four-item Go backlog, hidden acceptance tests and frozen grader as the hard benchmark. The hidden-test result is graded on the integration branch.
- **Models.** `gpt-6-luna` and `gpt-6.1-sol`, three valid runs each, on a Codex subscription (cost is notional, at list prices; it covers the orchestrator and every role process).
- **Validity rule.** A cell counts as data for this mode only if every role process shows the writable sandbox policy and no rejected shell. All 84 role processes in the six cells did.

## Results

| Cell | Wall min | DoD (of 7) | Hidden items (of 4) | Notional $ | Role processes | Longest event gap (min) |
|---|---|---|---|---|---|---|
| luna 1 | 75 | 5 | 1 | 0.37 | 18 | 0.5 |
| luna 2 | 48 | 4 | 1 | 0.38 | 10 | 0.8 |
| luna 3 | 56 | 3 | 1 | 0.28 | 14 | 0.5 |
| sol 6.1 rep 2 | 52 | 4 | 1 | 3.17 | 12 | 1.4 |
| sol 6.1 rep 3 | 42 | 5 | 3 | 2.92 | 16 | 0.8 |
| sol 6.1 rerun of rep 1 | 54 | 5 | 3 | 2.92 | 14 | 0.6 |

Per-run times, tokens, exit codes and quota use are in [`results.tsv`](results.tsv), including the two excluded cells.

For context, the same task without the pack (arm A) and with the pack in one session (arm C), from the hard benchmark:

| Model | Arm | DoD per run | Hidden items per run | Mean notional $ | Mean wall min |
|---|---|---|---|---|---|
| gpt-6-luna | A, no pack | 5, 6, 6 | 2, 1, 1 | 0.06 | 17.1 |
| gpt-6-luna | C, pack, one session | 5, 2, 5 | 2, 0, 1 | 0.10 | 23.5 |
| gpt-6-luna | D, `codex exec` | 5, 4, 3 | 1, 1, 1 | 0.34 | 59.5 |
| gpt-6.1-sol | A | 6, 4, 4 | 3, 3, 3 | 0.66 | 17.7 |
| gpt-6.1-sol | C | 5, 6, 5 | 3, 3, 3 | 0.73 | 16.6 |
| gpt-6.1-sol | D | 4, 5, 5 | 1, 3, 3 | 3.00 | 49.5 |

Arms A and C ran earlier (10 to 12 Nov) with an earlier version of the harness, so read the table as a picture, not a comparison.

## What it shows

- Separate processes per role cost about 3 to 6 times more for Luna and about 4 times more for Sol, and take about 3 times longer, with no score that is clearly better for either model in samples this small.
- The cost is mostly input: up to 23 million input tokens in one cell, almost all cached, because each role process reads its context again. Output stayed between 84 thousand and 161 thousand tokens.
- The hidden suite is never fully passed: item BE-2 reached at most 8 of 9 tests in every cell, and in three cells two of the four items did not build.
- DoD item 1 ("roles separated") is not read as agent behaviour: the frozen grader passes it in one cell, an attribution from merged pull requests passes it in two, and they disagree on three.

## What did not count, and why

- **First attempt (three cells, discarded).** The sandbox of the child processes was disabled in the throwaway Codex home, so the first role of every cell ran read-only and every shell command was rejected. The orchestrator fell back to the portable mode, and the score table looked normal. The harness now copies the sandbox state, probes one tiny turn before each cell and refuses to start otherwise. This is a general lesson: check per process that the treatment ran before reading outcomes.
- **Sol rep 1 (timeout).** The machine lost its network for about an hour; the agent logged repeated "waiting for network" lines and the 90-minute limit fired. Excluded as an external failure before any other cell of that model finished, and rerun.
- **First rerun (cut off).** The rerun hit 95% of the 5-hour quota window because cells had run back to back in one window. Excluded for that reason, not for its scores; the second rerun completed.
- **One recorded irregularity in a counted cell.** In luna 1, two role processes had one PowerShell cleanup command (a recursive delete of a build cache) rejected by policy and carried on; the sandbox itself was writable.

## Limits

One task in one language, three runs per model, one machine. Five orphaned interpreter processes started by agent shell commands (one by the experimenter) held about four cores for one to six days, so every cell ran on a loaded machine; the event-gap check shows no pause above three minutes, but it cannot see a uniform slowdown, so absolute wall times should not be read finely. The pack is paid and its text is not published; the harness, task template, hidden tests and grader are in the [open benchmark kit](../hard-2026-11-10/kit/).
