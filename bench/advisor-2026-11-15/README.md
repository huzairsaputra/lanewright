# Advisor trial: a cheap executor with an Opus advisor, Lanewright and scrum-kit (14-15 Nov 2026)

The extra phase of the hard benchmark ([extra-phase.md](../hard-2026-11-10/extra-phase.md)) found that a Haiku
orchestrator over Sonnet roles (S5) was cheap per run but unstable, and lost hidden test items against Sonnet
throughout (S2). This trial asks whether Claude Code's advisor tool fixes that: the executor model can consult a
stronger model in the middle of a session, and pays the stronger model only for that consultation. Same task, same
hidden tests, same frozen grader and Definition of Done (DoD) as before. The hypotheses (H7 to H10) were
pre-registered before the first data run.

![Means and per-run values of the advisor trial and its comparators](advisor.png)

## Design

- **Settings** (orchestrator model / role model / advisor):
  - S5A: Haiku 5.5 / Sonnet 5.5 / **Opus 5.5** (new)
  - S2A: Sonnet 5.5 / Sonnet 5.5 / **Opus 5.5** (new)
  - S5, S2, S3 (Opus / Opus): no advisor, reused from the extra phase as they are
- **Advisor:** `"advisorModel": "claude-opus-5-5"` in the run repository's project settings, so it was available to
  the orchestrator and to every role session. The packs were not changed and no prompt mentioned the advisor; the
  model decides when to consult it.
- **Packs:** the same frozen builds as the extra phase: scrum-kit 1.5.0 (with only its `model:` lines changed) and
  Lanewright 1.0.1 in Claude Code mode.
- **Runs:** 2 settings × 2 packs × 3 reps = **12 new runs**, in a fixed random order with a recorded seed, one lane on
  one subscription account. Three of them were re-run (see Deviations), so 15 runs were made and 12 are used.
- **Measures:** as before, plus advisor calls (orchestrator and roles), advisor errors, and advisor tokens priced at
  the advisor model's list price and included in every cost.
- **Total:** 15 runs, 7.7 hours, $48.40 notional, of which the advisor was $3.74 (subscription, no money spent).

## Results

Mean per cell. Cost per passed item = total cost / total hidden items passed. Costs use the corrected Claude prices
(D14) and include the advisor.

| Setting | Pack | Runs | DoD (grader) | DoD (D10) | Hidden items | Per run | Cost per run | Advisor per run | Cost per passed item |
|---|---|---|---|---|---|---|---|---|---|
| S5 | scrum-kit | 2 | 3.0 | 3.5 | 1.5 | 1, 2 | $1.85 | - | $1.23 |
| S5 | Lanewright | 2 | 4.0 | 4.5 | 2.5 | 4, 1 | $2.19 | - | $0.87 |
| **S5A** | scrum-kit | 3 | 2.0 | 2.3 | 1.7 | 3, 1, 1 | $2.63 | $0.41 | $1.58 |
| **S5A** | Lanewright | 3 | 3.7 | 4.3 | 2.0 | 2, 3, 1 | $3.70 | $0.39 | $1.85 |
| S2 | scrum-kit | 2 | 5.0 | 6.0 | 4.0 | 4, 4 | $2.51 | - | $0.63 |
| S2 | Lanewright | 2 | 6.0 | 7.0 | 4.0 | 4, 4 | $3.25 | - | $0.81 |
| **S2A** | scrum-kit | 3 | 5.0 | 6.0 | 4.0 | 4, 4, 4 | $2.67 | $0.00 | $0.67 |
| **S2A** | Lanewright | 3 | 5.7 | 6.7 | 3.7 | 4, 3, 4 | $4.37 | $0.30 | $1.19 |
| S3 | scrum-kit | 2 | 4.0 | 5.0 | 3.0 | 3, 3 | $8.31 | - | $2.77 |
| S3 | Lanewright | 2 | 5.5 | 6.5 | 3.5 | 3, 4 | $10.53 | - | $3.01 |

D10 is the re-scoring of DoD item 1 described in the hard benchmark README. One run timed out (S5A scrum-kit rep 2,
90 minutes); it is counted with its graded result. One run was invalid and was re-run (A6 under Deviations); the
re-run is used. Re-runs are listed last in "Per run".

## What it says, by hypothesis

Three new runs and two comparator runs per cell on one task: a direction, not significance.

- **H7, S5A passes more hidden items than S5: not supported.** scrum-kit 1.5 to 1.7, Lanewright 2.5 to 2.0. DoD fell
  with both packs (3.0 to 2.0 and 4.0 to 3.7).
- **H8, S5A costs less per passed item than S3, advisor included: supported with both packs, but by being cheaper,
  not by matching S3.** $2.77 to $1.58 (scrum-kit) and $3.01 to $1.85 (Lanewright), with fewer hidden items (3.0 to
  1.7 and 3.5 to 2.0). Sonnet without an advisor (S2) stayed the cheapest per passed item ($0.63 and $0.81) with 4 of 4.
- **H9 (descriptive), advisor use:** 8 calls in the 12 runs, all from the orchestrator, none from a role session, no
  errors. No run called it more than once, and every call came in the first two minutes, after the orchestrator read
  the sprint documents and before it started the first role. Every S5A run called it; S2A Lanewright in 2 of 3 runs,
  S2A scrum-kit in none. One call read 50,000 to 57,000 tokens and cost $0.32 to $0.50. The advisor was 8.3% of the
  cost of the 12 runs: 16% in S5A scrum-kit, 11% in S5A Lanewright, 7% in S2A Lanewright.
- **H10 (descriptive), the advisor's effect by pack:** it did not raise hidden items in any setting and raised the
  cost per passed item in all four pairs. S5A against S5: scrum-kit +0.2 items and +28%, Lanewright −0.5 items and
  +111%. S2A against S2: scrum-kit no change in items and +6% (no advisor call, so that is run-to-run variation),
  Lanewright −0.3 items and +47%. The gaps are larger with Lanewright, but all of them sit inside the spread of S5
  itself (1 to 4 hidden items between two runs).

In short: in this workflow the advisor was consulted once, at planning time, by the orchestrator only, and that did
not make a Haiku orchestrator reliable. The advisor was 11 to 16% of the cost of those runs.

## Why the S5A runs failed

Three of the six S5A runs met at most 1 DoD item. We read the orchestrator's event stream and the run repository of
each of them, of the three S5A runs that finished, and of the two S5 runs from the extra phase that stopped early. The
advisor's advice is encrypted, so only its timing and what the orchestrator did next can be read.

| Run | Reached | Where it stopped |
|---|---|---|
| S5A Lanewright rep 2 (re-run) | item 1 merged, item 2 reviewed | A security audit of item 2 returned a high finding (an admin endpoint without authentication); the orchestrator stopped to ask the product owner (13 minutes). |
| S5A scrum-kit rep 2 | items 1 and 2 merged, item 3 in review | Timed out. It waited for each role with a shell loop for a text that never appeared, so every wait ran about 10 minutes while the roles finished in 1 to 2. Eight waits took about 78 of the 90 minutes. |
| S5A scrum-kit rep 3 | items 1 and 2 merged | A security audit of item 3 returned a major finding; the orchestrator stopped to ask the product owner. |
| S5 Lanewright rep 2, S5 scrum-kit rep 1 (extra phase) | item 1 merged | A major or high security finding on item 2; the orchestrator stopped to ask the product owner. |

Patterns across these runs:

- **The advisor was never consulted where a run went wrong.** All eight calls came at the start, in failed and
  finished runs alike, and none at a stop, a wait or a mistake.
- **Stopping for the product owner on a security finding** happened with and without the advisor and with both packs,
  and ended 4 of the 5 failed runs in the table.
- **The Haiku orchestrator made dispatch mistakes in 4 of the 6 S5A runs** (a wrong working folder or worktree path,
  an unquoted heredoc that blanked a gate command in a role prompt, a wait condition that could never be met). It
  fixed them itself in three runs, two of which finished; in the fourth the wait condition ran the run out of time.
- **Roles rarely failed on their own.** Almost every role that was started correctly produced its commits or verdict;
  the empty results and refusals came from the folder, path or command the orchestrator gave it. The one exception was
  in the re-run: a QA role reported a test file and a coverage figure that were not in its commit. The reviewer caught
  it, the orchestrator sent the work back, and the item was merged.

We do not draw causes beyond what the streams show.

## Deviations

The deviations of the hard benchmark and its extra phase still hold where they apply. Added for this trial:

- **A1, A2, A5 (cost measurement):** scrum-kit sometimes placed role worktrees outside the run repository's path, so
  the harness first saw only the orchestrator's cost in four runs. Their role transcripts were found by run time window
  and added; the corrected costs are used throughout. The harness was extended to read those locations for later runs.
- **A3 (validity rule):** a run with no role session read is invalid. After the corrections every run had 5 to 17 role
  sessions, so none was invalid.
- **A4 (operator plugin, the D15 finding):** role sessions started as separate `claude -p` processes loaded the
  account's user settings, including the operator's ponytail plugin. It was turned off before the third cell, and the
  first two cells were re-run at the end; the re-runs are used. The originals, for reference: S2A scrum-kit rep 1 DoD 5,
  4 hidden items, $2.52, no advisor call; S2A Lanewright rep 1 DoD 6, 4 hidden items, $3.93, no advisor call.
- **A6 (run disturbed from outside):** one run (S5A Lanewright rep 2) was disturbed by another process on the same
  machine. Its orchestrator listed the machine's processes, took an unrelated job for a second run on its repository,
  and stopped. The run is invalid and was re-run once, with the same cell, schedule and conditions, on a machine with
  no other agent process running; the re-run is used. Both scored the same, DoD 1 and 1 hidden item. The original, for
  reference: $1.85, one advisor call, 13 minutes. Data runs no longer share the machine with other agent work.

## Limits

- One Go task, 3 runs per new cell and 2 per comparator. S5's run-to-run spread is larger than every difference above.
- The comparators ran one to two days earlier, on two accounts in two parallel lanes, and some of their role sessions
  (S5 1 of 4 runs, S2 1 of 4, S3 3 of 4) had the operator plugin of D15. The advisor runs ran on one account in one lane
  without it.
- The advisor tool is in beta. Claude Code offers no setting for how often it is consulted, and in this workflow it was
  consulted at most once per run, so this tests one planning consultation by the orchestrator, not an advisor in every
  session.
- Costs are notional at list prices; the subscriptions bill quota, not dollars.

## What is still private

The task, the hidden tests, the grader, the prompts, the harness and the schedules (including the advisor schedule
and the A4 and A6 reruns) are public in the hard benchmark's [kit/](../hard-2026-11-10/kit/README.md).
The per-run streams stay private.
