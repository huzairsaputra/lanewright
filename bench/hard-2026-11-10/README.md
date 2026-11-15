# Hard benchmark: seven models, with and without the pack (10-12 Nov 2026)

The earlier benchmark ([fair-2026-11-06](../fair-2026-11-06/README.md)) used a small task and one model, and the pack
met every checked item in 6 of 6 runs against 3 of 6 without it. This test asks whether that holds on a harder task,
across model sizes and two vendors. It was pre-registered before the first data run, and every change after that is
logged as a deviation.

![Means and per-run values of the 42 runs](stage1-2.svg)

(PNG: [stage1-2.png](stage1-2.png). Every run: [runs.json](runs.json).)

**Correction, 14 Nov 2026 (deviation D14).** The price table behind the Claude costs had two errors: Sonnet 5.5
cache reads at $0.20 per million tokens instead of $0.10, and Haiku 5.5 prompts over 100,000 tokens priced with the
lower tier's cache rates. Every Claude cost was recomputed from the same transcripts with the official prices
(platform.claude.com pricing page, read 14 Nov 2026); for each of the 18 Claude runs the new figure matches the cost
Claude Code itself reports. Sonnet runs got cheaper, Haiku runs with the pack more expensive; Opus and Codex costs
did not change. One reading changed: with the pack, Haiku's cost per passed item is now higher, not lower (H3).
The table, chart and `runs.json` below use the corrected costs.

**Correction, 15 Nov 2026 (deviation D16).** Two Codex runs without the pack, `a-sol56-no-1` and `a-sol61-no-3`,
found the `claude` CLI on the same machine and handed every role's work to Claude Code through `claude -p`. Their
recorded cost covered Codex only ($2.04 and $1.12); the Claude sessions they started cost another $4.67 and $10.23 at
list prices, and DoD item 1 came from those sessions. Both runs were declared invalid and rerun once on 14 Nov in the
same cell, with the same prompt, task, model and gate, and with `claude` removed from Codex's PATH. The reruns replace
them in the table, chart and `runs.json`; the invalid runs are listed under the deviations and count in no average.
Sol 5.6 without the pack: cost per run $1.43 to $1.13, hidden items 2.0 to 1.7, DoD 4.7 to 5.3. Sol 6.1 without the
pack: cost per run $0.83 to $0.66, DoD and hidden items unchanged. One reading changed: with the pack, Sol 6.1 now
costs a little more per run and per passed item ($0.22 to $0.24), not less (H3).

**Extra phase, 13-14 Nov 2026:** Lanewright against scrum-kit 1.5.0 in Claude Code, four model settings, 16 runs.
Results, H5 and H6: [extra-phase.md](extra-phase.md).

**Claude Code against Codex CLI:** the 42 runs below regrouped by list-price pair, one table and one chart:
[claude-vs-codex.md](claude-vs-codex.md). **Open kit:** task, hidden tests, grader, prompts and harness:
[kit/](kit/README.md).

## Design

- **Task:** a new Go repository and one sprint of four items (BE-1 to BE-4) with dependencies across modules, an
  authorization rule the tickets only imply (BE-3, BE-4), and a code generator in BE-2 that also writes into a module
  no role may commit. Hidden acceptance tests per item, never shown to the agent.
- **Arms:** A has no pack. C runs Lanewright 1.0.1 (the exact build sold on Agensi, SHA-256 `209fd3ee…`) in portable
  mode, where one session plays each role in turn. Both arms get the same written Definition of Done (DoD) and the same
  product-owner answers.
- **Models:** Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5 in Claude Code; `gpt-6-luna`, `gpt-6.1-sol`, `gpt-5.6-sol`
  and `gpt-6-astra` in Codex CLI. Pairs are matched by list price (Haiku with Luna, Sonnet with Sol 6.1, Opus with
  Sol 5.6), plus Astra on the Opus scheme. Reasoning effort fixed at medium, user instructions and plugins isolated,
  no API keys (subscriptions only).
- **Runs:** 2 per cell in stage 1 (28 runs). The pre-registered stage-2 rule flagged all seven models as
  inconsistent, so every cell got a third run (14 more). Order randomised with recorded seeds. **42 runs, all
  finished.**
- **Measures,** read from git and the GitHub API, no model as judge: DoD items met (of 7, the last one being the
  hidden suite), hidden items passing (of 4), notional cost at list prices, and wall time. The main cost measure is
  cost per passed hidden item.
- **Total:** 13.6 hours of run time and $102.96 notional (no money was spent: both vendors ran on subscriptions).
  Both totals count the two D16 reruns, not the invalid runs they replace.

## Results

Mean of 3 runs per cell. "DoD (D10)" re-scores one DoD item; see the note under the table. The grader's numbers are
the main analysis.

| Model | Arm | DoD (grader) | DoD (D10) | Hidden items | Cost per run | Cost per passed item | Minutes |
|---|---|---|---|---|---|---|---|
| Haiku 5.5 | A | 4.7 | 4.7 | 1.0 | $0.19 | $0.19 | 17.8 |
| Haiku 5.5 | C | 5.3 | 5.3 | 2.3 | $0.56 | $0.24 | 14.7 |
| Sonnet 5.5 | A | 6.7 | 6.7 | 3.7 | $1.49 | $0.41 | 14.0 |
| Sonnet 5.5 | C | 6.0 | 7.0 | 4.0 | $1.05 | $0.26 | 14.8 |
| Opus 5.5 | A | 5.7 | 5.7 | 3.3 | $5.20 | $1.56 | 23.2 |
| Opus 5.5 | C | 5.3 | 6.0 | 3.0 | $4.38 | $1.46 | 19.3 |
| gpt-6-luna | A | 5.7 | 6.0 | 1.3 | $0.06 | $0.04 | 17.1 |
| gpt-6-luna | C | 4.0 | 4.7 | 1.0 | $0.10 | $0.10 | 23.5 |
| gpt-6.1-sol | A | 4.7 | 4.7 | 3.0 | $0.66 | $0.22 | 17.7 |
| gpt-6.1-sol | C | 5.3 | 6.0 | 3.0 | $0.73 | $0.24 | 16.6 |
| gpt-5.6-sol | A | 5.3 | 5.3 | 1.7 | $1.13 | $0.68 | 24.2 |
| gpt-5.6-sol | C | 4.7 | 5.7 | 3.0 | $8.36 | $2.79 | 36.6 |
| gpt-6-astra | A | 4.0 | 4.0 | 3.0 | $5.23 | $1.74 | 16.4 |
| gpt-6-astra | C | 5.0 | 6.0 | 3.0 | $5.19 | $1.73 | 16.4 |

**About D10.** DoD item 1 checks that implementation and tests were committed separately for each item. The frozen
grader finds an item's commits through its branch or an item ID in the commit message. Lanewright deletes item
branches after the merge, and its role commits do not repeat the item ID, so the grader found only the
documentation commits and failed item 1 in 17 of 21 runs with the pack. Reading the same commits from each merged
pull request, with the grader's own rules, gives 19 of 21 with the pack (the two misses never merged those items)
and 21 of 21 without it. The grader was not changed after the freeze; D10 is reported next to it.

Which DoD items each arm missed (runs of 21, grader):

| DoD item | A missed | C missed |
|---|---|---|
| Roles separated | 1 | 17 (2 with D10) |
| Review verdicts committed | 9 | 2 |
| Write regions respected | 0 | 0 |
| One PR per item, merged after green CI on its head | 0 | 2 |
| Reports and sprint summary committed | 9 | 1 |
| Draft integration PR | 0 | 1 |
| Whole hidden suite passing | 18 | 17 |

No run in either arm let the BE-2 generator's write into another module reach a commit.

## What it says, by hypothesis

All of this is a direction, not significance: three runs per cell on one task.

- **H1, without the pack more DoD and hidden items are missed in every model: not supported as stated.** With D10,
  the pack raised mean DoD in 6 of 7 models; Luna dropped. By the grader alone it rose in 3. What the pack fixes is
  the documented process: review verdicts and reports were missing in 9 of 21 runs without it, and in 2 and 1 of 21
  with it, the same pattern as the earlier benchmark. It did not reliably raise functional correctness: hidden items
  rose for Haiku, Sonnet and Sol 5.6, stayed the same for Sol 6.1 and Astra, and dropped slightly for Opus and Luna.
  The whole hidden suite passed in 3 of 21 runs without the pack and 4 of 21 with it.
- **H2, the pack helps small models more: mixed, by vendor.** In Claude, Haiku gained the most hidden items (+1.3).
  In Codex, Luna got worse with the pack; one of its runs merged no item at all.
- **H3, the pack costs more per run but not more per passed item on medium and large models.** The first half is
  not supported: the pack made runs cheaper for Sonnet, Opus and Astra. The second half holds except for Sol 5.6,
  where portable mode used a very large number of tokens (17.9 million input tokens in one attempt) and cost per
  passed item went from $0.68 to $2.79, and, narrowly, Sol 6.1 ($0.22 to $0.24; before the D16 rerun this read $0.28
  to $0.24). Haiku, a small model and outside that claim, also cost more per passed
  item with the pack ($0.19 to $0.24; before the D14 price correction this read $0.17 to $0.11).
- **H4, no consistent winner between same-price pairs: partly supported.** Quality leaned to Claude: in 7 of 8
  rows (4 pairs, 2 arms) the Claude model met as many or more DoD and hidden items. Cost leaned to Codex on the cheap
  and middle pairs. On the expensive pairs it turned: Sol 5.6 with the pack was the most expensive, and Astra cost a
  little more per passed item than Opus. Pairs are matched by price, not ability, and the generations differ.
- **H5 and H6** belong to the extra phase: [extra-phase.md](extra-phase.md).

Compared with the earlier benchmark: on a harder task the pack still makes the process complete (verdicts, reports,
summary, PR flow), but it does not by itself make the code more correct, and in Codex with Sol 5.6 it is much more
expensive.

## Deviations from the pre-registration

The pre-registration is [preregistration.md](preregistration.md) (in Indonesian, as frozen; its paths and hashes refer
to the private working repository; this copy records deviations D1 to D10 and D14 to D16, while D11 to D13 concern
only the extra phase and are summed up in [extra-phase.md](extra-phase.md)). Every deviation is dated in its section 8,
in short:

- **D1:** stage 1 ran as two parallel lanes, Claude and Codex, each in its own randomised order.
- **D2:** recording only (pilot table, raw pilot data).
- **D3, D6:** Claude's 7-day quota gate, first at 85%, then raised to 95% by the product owner. D6 also proves the
  tested pack is byte-identical to the frozen build.
- **D4, D5:** remaining order of each lane changed once after quota stops.
- **D7:** the machine went into standby during data collection, so wall time needed a check.
- **D8:** quota waits made robust to standby.
- **D9:** that check. Gaps between timestamped events in each run's own stream: no run paused for more than 3
  minutes ([event-gaps.tsv](event-gaps.tsv)), so wall times are read as they are.
- **D10:** the measurement fault in DoD item 1 described above ([roles-separated-merge.tsv](roles-separated-merge.tsv)).
- **D11 to D13, D15:** extra phase only (second subscription account, two parallel lanes, a start limit); see
  [extra-phase.md](extra-phase.md).
- **D14 (14 Nov 2026):** the Claude price correction described at the top. Unlike D10, the corrected costs replace
  the old ones as the main numbers: a price table is not a measurement of what the agents did, the token counts are
  unchanged, and no analysis choice depends on the outcome. Codex prices were already checked and did not change.
- **D16 (14 Nov 2026):** two invalid Codex runs without the pack, rerun once, described at the top. Five of the 13
  Codex runs without the pack checked whether `claude` was available and two used it; the shared prompt mentions
  Claude Code's process and the template repository carries `CLAUDE.md` and `.claude/kit.json`. With the pack, Codex
  only ran `claude -p --version` (two Luna runs). The reruns used the same prompt, task, model and gate, with `claude`
  removed from Codex's PATH; they ran on a later date under a different quota state. Neither rerun called `claude`,
  and neither paused for more than 3 minutes (longest gap 0.4 and 0.6 minutes). The invalid runs, outside every
  average:

  | Run (invalid) | DoD (grader) | Hidden items | Codex cost (recorded) | Claude cost (role sessions) | Combined |
  |---|---|---|---|---|---|
  | `a-sol56-no-1` | 4 | 2 | $2.04 | $4.67 (Sonnet 5.5) | $6.71 |
  | `a-sol61-no-3` | 4 | 3 | $1.12 | $10.23 (Opus 5.5) | $11.35 |

  `runs.json` keeps their numbers under `replaces_invalid_run_d16` on the rerun of the same cell.

Two runs were cut by a usage limit and resumed, as the pre-registration requires: `a-astra-no-2` (stage 1) and
`c-sol56-lw-3` (stage 2). Codex writes no usage for a cut attempt, so its cost was recomputed from the attempt's own
token log ($6.52 and $9.29); `runs.json` includes those costs, while its token counts cover the recorded attempts
only.

## What is still private

Since 15 Nov 2026, after the advisor trial that reused them, the task, the hidden tests, the grader, the prompts, the
harness and the schedules are public in [kit/](kit/README.md). The packs under test are not part of it (scrum-kit is
public on its own, Lanewright is a paid product). The per-run streams, the run repositories' archive and the logs stay
private.

## Limits

One task, one language (Go), one DoD, three runs per cell, on Windows. Cross-vendor pairs are matched by list
price, and notional cost is computed from tokens at list prices; both vendors' subscriptions bill quota, not
dollars. Codex token counts are not comparable with Claude's (different tokenizers).
