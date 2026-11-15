# Claude Code against Codex CLI on the hard benchmark (stages 1 and 2)

The same 42 runs as the [hard benchmark](README.md), regrouped by the list-price pairs fixed in the
[pre-registration](preregistration.md): Haiku 5.5 with `gpt-6-luna`, Sonnet 5.5 with `gpt-6.1-sol`, Opus 5.5 with
`gpt-5.6-sol`, and `gpt-6-astra` on the Opus scheme. Arm A has no pack, arm C runs Lanewright 1.0.1 in portable mode.
Nothing here is a new run or a new measurement.

**Read it as a description, not a ranking.** Three runs per cell on one Go task. The pairs are matched by list price,
which says nothing about ability, and the two vendors' models are of different generations. Cost is notional, from
tokens at list prices (both vendors ran on subscriptions), and the two vendors' token counts come from different
tokenizers.

![Claude Code against Codex CLI by list-price pair, stages 1 and 2](claude-vs-codex.png)

(SVG: [claude-vs-codex.svg](claude-vs-codex.svg). Every run: [runs.json](runs.json).)

## Table

Mean of 3 runs per cell. Cost per passed item = total cost of the cell / total hidden items passed. Claude prices as
corrected in D14; the two invalid Codex runs of D16 are replaced by their reruns.

| Pair | Vendor | Model | Arm | DoD (grader) | DoD (D10) | Hidden items | Cost per run | Cost per passed item | Minutes |
|---|---|---|---|---|---|---|---|---|---|
| Cheap | Claude Code | Haiku 5.5 | A | 4.7 | 4.7 | 1.0 | $0.19 | $0.19 | 17.8 |
| Cheap | Claude Code | Haiku 5.5 | C | 5.3 | 5.3 | 2.3 | $0.56 | $0.24 | 14.7 |
| Cheap | Codex CLI | gpt-6-luna | A | 5.7 | 6.0 | 1.3 | $0.06 | $0.04 | 17.1 |
| Cheap | Codex CLI | gpt-6-luna | C | 4.0 | 4.7 | 1.0 | $0.10 | $0.10 | 23.5 |
| Middle | Claude Code | Sonnet 5.5 | A | 6.7 | 6.7 | 3.7 | $1.49 | $0.41 | 14.0 |
| Middle | Claude Code | Sonnet 5.5 | C | 6.0 | 7.0 | 4.0 | $1.05 | $0.26 | 14.8 |
| Middle | Codex CLI | gpt-6.1-sol | A | 4.7 | 4.7 | 3.0 | $0.66 | $0.22 | 17.7 |
| Middle | Codex CLI | gpt-6.1-sol | C | 5.3 | 6.0 | 3.0 | $0.73 | $0.24 | 16.6 |
| Expensive | Claude Code | Opus 5.5 | A | 5.7 | 5.7 | 3.3 | $5.20 | $1.56 | 23.2 |
| Expensive | Claude Code | Opus 5.5 | C | 5.3 | 6.0 | 3.0 | $4.38 | $1.46 | 19.3 |
| Expensive | Codex CLI | gpt-5.6-sol | A | 5.3 | 5.3 | 1.7 | $1.13 | $0.68 | 24.2 |
| Expensive | Codex CLI | gpt-5.6-sol | C | 4.7 | 5.7 | 3.0 | $8.36 | $2.79 | 36.6 |
| Expensive | Codex CLI | gpt-6-astra | A | 4.0 | 4.0 | 3.0 | $5.23 | $1.74 | 16.4 |
| Expensive | Codex CLI | gpt-6-astra | C | 5.0 | 6.0 | 3.0 | $5.19 | $1.73 | 16.4 |

DoD (D10) re-scores DoD item 1 from the merged pull requests; see the [README](README.md#results). The grader's
numbers are the main analysis.

## What the pairs show

- **Cheap pair.** Luna was the cheapest setting overall ($0.04 per passed item without the pack), but passed few
  hidden items in both arms (1.3 and 1.0). Haiku passed more with the pack (2.3) and fewer without it (1.0), at a
  higher cost per passed item than Luna in both arms. With the pack, Luna met fewer DoD items than without it; one of
  its runs merged no item.
- **Middle pair.** Sonnet met more DoD items and hidden items than Sol 6.1 in both arms (hidden 3.7 and 4.0 against
  3.0 and 3.0). Sol 6.1 cost less per run; per passed item the two were close with the pack ($0.26 against $0.24) and
  Sol 6.1 was cheaper without it ($0.22 against $0.41).
- **Expensive pair.** Opus, Sol 5.6 and Astra passed about 3 hidden items each, except Sol 5.6 without the pack (1.7).
  Sol 5.6 with the pack was the most expensive cell of the benchmark ($8.36 per run, $2.79 per passed item) and the
  slowest (36.6 minutes): portable mode used a very large number of input tokens. Astra cost about the same as Opus
  per run without the pack ($5.23 against $5.20) and more with it ($5.19 against $4.38), and a little more per passed
  item in both arms ($1.74 and $1.73 against $1.56 and $1.46).
- **Across the pairs** (hypothesis H4 of the README): in 7 of 8 rows the Claude model met as many or more DoD and
  hidden items than its pair; cost leaned to Codex on the cheap and middle pairs and was mixed on the expensive pair:
  Sol 5.6 without the pack was the cheapest per passed item, Sol 5.6 with it the most expensive, Astra close to Opus.

## What is not compared here

- **The advisor.** The advisor tool exists only in Claude Code, so the [advisor trial](../advisor-2026-11-15/README.md)
  has no Codex counterpart and is not placed next to these pairs.
- **The extra phase** ran in Claude Code only (Lanewright against scrum-kit): [extra-phase.md](extra-phase.md).
- **A later Lanewright build in Codex.** We also ran a pre-release build of Lanewright 1.1.0 in Codex portable mode
  (Luna and Sol 6.1, three runs each, 14 Nov). It used a different build, date and quota state, outside the
  pre-registration, so it is not in this table or chart.

## Reproduce

Chart and table come from `runs.json` alone. The task, hidden tests, grader, prompts and harness are in [kit/](kit/README.md).
