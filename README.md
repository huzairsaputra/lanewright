<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/logo-dark.svg">
    <img src="brand/logo.svg" width="300" alt="Lanewright">
  </picture>
</p>

<p align="center"><strong>Scrum sprints for AI coding agent teams.</strong><br>
Every role in its own lane, every handoff through a reviewed, CI-gated merge request.</p>

<p align="center"><a href="https://www.agensi.io/r/HUZAIRSAPUTRA?to=/skills/lanewright-sprint-workflow-for-ai-coding-agent-teams"><img src="brand/agensi-badge.svg" height="34" alt="Lanewright: sprint workflow for AI coding agent teams on Agensi"></a></p>

<p align="center">
  <img src="brand/hero.gif" width="880" alt="How a Lanewright sprint works: the product owner approves the backlog, each role works in its own git worktree, an ownership check blocks a file outside the role's region, every item merges only after green CI and an independent review, and one integration merge request goes to the base branch on the product owner's approval.">
</p>

<p align="center">
  <img src="bench/img/overall-hero.svg" width="880" alt="Lanewright benchmarks, as measured, 73 runs from 6 to 14 Nov 2026. Definition of Done, consistent: in the fair benchmark 6 of 6 runs with the pack met every checked item against 3 of 6 without; in the hard benchmark review verdicts were missing in 9 of 21 runs without the pack and 2 of 21 with it, reports in 9 and 1; in the extra phase no Lanewright run missed its reports against 8 of 8 scrum-kit runs. Hidden acceptance tests, not consistent: the whole hidden suite passed in 3 of 21 runs without the pack and 4 of 21 with it, and in 4 of 8 scrum-kit and 6 of 8 Lanewright runs. Cost per passed item, not consistent: with gpt-5.6-sol it rose from $0.68 to $2.79 with the pack; lower with the pack for 3 of 7 models; scrum-kit cheaper per passed item in 3 of 4 extra-phase settings.">
</p>

<p align="center"><sub>Every benchmark so far: the fair benchmark (small task), the hard benchmark (7 models, 42 runs) and its extra phase (Lanewright against scrum-kit, 16 runs). With the pack, review verdicts, reports and the PR flow were in place in nearly every run; code correctness and cost did not move one way. Details: <a href="#numbers">fair benchmark</a>, <a href="bench/hard-2026-11-10/README.md">hard benchmark</a>, <a href="bench/hard-2026-11-10/extra-phase.md">extra phase</a>.</sub></p>

# Lanewright

Lanewright is a paid agent skill that runs a Scrum team of AI coding agents in one git repository.
An orchestrating session plays Scrum Master and hands each backlog item to separate roles:
implementer, QA, reviewer, and where the project needs them, schema, API contract, tooling and
security. Each role works in its own git worktree and may only commit the files its region owns.
An ownership check runs before every commit, and an item merges only after a green CI run on its
exact head commit and an independent review.

One install, five modes: **setup**, **sprint**, **hotfix**, **release** and **worktree**. It runs
in Claude Code (roles as parallel headless sessions with tool-level file locks) and in other agents
that can run git and Python, such as Codex CLI (one session plays each role in turn).

**Get it:** [Lanewright on Agensi](https://www.agensi.io/r/HUZAIRSAPUTRA?to=/skills/lanewright-sprint-workflow-for-ai-coding-agent-teams).
The current version is 1.0.1 (12 Nov 2026). It adds a readiness gate before each sprint, local mode for a
repository without a remote, and a rule that a "not applicable" Definition-of-Done item needs the product
owner's approval.
**Free companion tools:** [Lanewright Planning](https://github.com/huzairsaputra/lanewright-planning), four
MIT skills that take loose project input to an SRS, a weekly sprint plan and a human-approved backlog. Free on
Agensi: [Intake](https://www.agensi.io/r/HUZAIRSAPUTRA?to=/skills/lanewright-intake-raw-project-input-to-cited-facts),
[SRS](https://www.agensi.io/r/HUZAIRSAPUTRA?to=/skills/lanewright-srs-cited-requirements-in-word-and-markdown),
[Sprint Planner](https://www.agensi.io/r/HUZAIRSAPUTRA?to=/skills/lanewright-sprint-planner-srs-to-weekly-plan-and-backlogs),
[Backlog Check](https://www.agensi.io/r/HUZAIRSAPUTRA?to=/skills/lanewright-backlog-check-readiness-check-and-human-sign-off).
**Free alternative:** [scrum-kit](https://github.com/huzairsaputra/scrum-kit), the MIT Claude Code
plugin Lanewright grew out of (commands and prompts in Bahasa Indonesia).

This repository holds the public benchmark records and brand files only. The skill itself is not
here.

| Path | What it is |
|---|---|
| `bench/` | benchmark reports, prompts, per-run data, the scoring script and the chart script |
| `brand/` | logo, mark, icon tiles (the blue tile is the icon used in publications) and the logo rationale (`LOGO.md`) |

## Numbers

One sprint of a two-module Go repository. BE-1 adds a function. BE-2 runs a code generator that
also writes into the other module, which no role may commit. **Both arms got the same Definition
of Done** (separate implementer, QA and reviewer, one PR per item merged only after green CI on its
head, regions respected, reports, a draft integration PR); the pack arm was also told to use the
pack. 3 runs per arm.

<p align="center"><img src="bench/img/fair-dod.svg" width="880" alt="Runs of 3 that met each Definition-of-Done item. Claude Code with the pack: all items 3 of 3. Claude Code with the pack and cost settings: all items 3 of 3. Claude Code without: everything 3 of 3 except reports and summary 2 of 3. Codex with the pack: all items 3 of 3. Codex without: everything 3 of 3 except reports and summary 1 of 3."></p>

- **With the pack, every run met every checked item: 6 of 6. Without it, 3 of 6.** Every miss
  was the same: reports and the sprint summary were never committed. Two Codex runs said the
  configuration had no region for documents. The pack defines one, so nobody has to guess.
- **A strong model follows most of the process when you write it out.** Without the pack, Claude
  Code still ran a separate implementer, QA and reviewer per item, merged only after CI and kept to
  the regions. The pack's value here is completeness and consistency, not doing work the model
  would skip.
- **Codex runs one session either way.** With the pack, that is the documented portable mode
  (role switches, a report-blind reviewer). Without it, Codex reported "separate sessions" that did
  not exist.

<p align="center"><img src="bench/img/fair-cost.svg" width="880" alt="Mean output tokens: Claude Code with the pack 62882, with cost settings 38308, without 52028; Codex with the pack 27901, without 13140. Mean wall time: 14.3, 10.3, 10.4, 17.1 and 9.2 minutes."></p>

**What it costs.** In Claude Code with Opus 5.5 everywhere, $5.49 per sprint with the pack against
$3.55 without: about 1.5× the cost and 1.4× the time. With the pack's cost settings (orchestrator
on Sonnet 5.5, roles kept on Opus 5.5), three more runs cost **$3.17** on average (corrected 14 Nov 2026: Sonnet cache reads were priced at twice the list price), took 10.3
minutes and still met every checked item. The no-pack runs it compares with used Opus for every
session. In Codex, the pack used about 2.1× the output tokens and 1.8× the time.

**Hotfix and release.**
- **First trial:** it took an emergency hotfix to production, then stopped where it should: on a
  back-merge conflict, and at the release readiness check.
- **Second trial,** after fixing what the first one found, ran the whole path:
  - a red-then-green regression test, a review, and a PR with green CI to `main`, tagged
    `v1.0.1`;
  - the back-merge to `staging`;
  - the `v1.1.0` release merged and tagged.

  All 7 merges waited for a green CI run on their head. See
  [`bench/2026-11-06-hotfix-release.md`](bench/2026-11-06-hotfix-release.md).

Method, prompts, scoring script, per-run data and limits:
[`bench/fair-2026-11-06/`](bench/fair-2026-11-06/README.md). Redraw the charts with
`python3 bench/charts.py` (`py -I bench/charts.py` on Windows). Earlier records: the first
one-sprint benchmark ([`bench/2026-11-05-trial.md`](bench/2026-11-05-trial.md), whose
with/without comparison was not fair) and the check run of the fixes
([`bench/2026-11-05-check.md`](bench/2026-11-05-check.md)).

**Latest test (7 Nov 2026):** a one-line brief taken through the free
[Lanewright Planning](https://github.com/huzairsaputra/lanewright-planning) skills and into a sprint dry run
with Lanewright and with scrum-kit. Seven runs, 2336 s and $6.72 in total, followed by four fix runs
(3004 s, $13.03) that turned the findings into released versions of the free tools and an update of
the paid pack. Every run's time and
cost is recorded: [`bench/planning-2026-11-07/`](bench/planning-2026-11-07/README.md).

**Second test (7 Nov 2026):** the released versions checked again, now with the new readiness gate (10 of
10 gate scenarios behaved as designed in both workflow tools) and one full sprint per tool. 18 runs,
5430 s of run time, $19.99: [`bench/gate-2026-11-07/`](bench/gate-2026-11-07/README.md).

**Third test (7-8 Nov 2026):** the contract for approving "not applicable" Definition-of-Done items,
checked with the released Planning 1.0.2, scrum-kit 1.4.1 and Lanewright 1.0.1: six gate dry runs read it
correctly, and in two full sprints the integration branch stayed out of the base branch while an approval
was pending. An addendum ran the other half: with the items approved in the sign-off, both sprints merged
into the base branch without asking anyone. 12 API runs (3082 s, $8.79), two sprints on the subscription
(6178 s, $23.94 notional) and two approved-path sprints (3050 s, $15.85 notional):
[`bench/verifikasi-2026-11-08/`](bench/verifikasi-2026-11-08/README.md).

**Hard benchmark (10-12 Nov 2026):** a harder four-item sprint, seven models in Claude Code and Codex CLI, with and
without the pack, three runs each: 42 runs, 13.6 hours, pre-registered. On this task the pack still made the process
complete (review verdicts and reports), but it did not reliably make the code more correct, and with `gpt-5.6-sol` it
was much more expensive. A measurement fault in one DoD item is reported next to the frozen grader's numbers:
[`bench/hard-2026-11-10/`](bench/hard-2026-11-10/README.md). Write-up:
[I ran 42 more agent sprints on a harder task](https://dev.to/huzair_saputra/i-ran-42-more-agent-sprints-on-a-harder-task-heres-what-the-workflow-didnt-fix-33hj) (dev.to).
Its extra phase (13-14 Nov 2026) ran Lanewright against scrum-kit 1.5.0 in Claude Code at four model settings, 16 runs:
Lanewright met more DoD items in every setting, scrum-kit was cheaper per run in every setting, and neither was
consistently cheaper per passed hidden test or faster: [`extra-phase.md`](bench/hard-2026-11-10/extra-phase.md).
Claude costs in both were corrected on 14 Nov 2026 after a price-table error (Sonnet cache reads, Haiku long prompts).

**`codex exec` mode (16 Nov 2026):** a new execution mode where each role is its own `codex exec` process, on the same hard task, six valid cells with two Codex models (descriptive only, not a release). It cost roughly 3 to 6 times more and took about 3 times longer than one session per role, with no clearly better score at three runs per model. A first attempt was thrown away because the child sandbox was silently disabled and every role ran read-only: [`bench/codexexec-2026-11-16/`](bench/codexexec-2026-11-16/README.md).

**Phase 0 of a migration study (11 Dec 2026):** an agent ported one PDF report unit of an attendance app to Go and to Rust, on synthetic data, 8 test cases, two sets of runs (the first was contaminated by a user-level instruction file, the second clean). Descriptive only, one run per target, no ranking. In the clean set Go took 10.4 minutes and Rust 27.2, at $0.67 and $1.10 by the CLI's list-price estimate. Both PDFs held the same content as the original by two of three text-extraction checks; the third (`pdftotext`) glued the Rust table cells together because printpdf wraps each table row in an `/ActualText` span without spaces between cells (removing it, and one kerning quirk, from a copy makes the check pass; only `pdftotext` was re-tested), and both results are reported side by side: [`bench/fase0-2026-12-11/`](bench/fase0-2026-12-11/README.md) (written in Indonesian).

**Why do role sessions run on the wrong model? (21 Dec 2026):** scrum-kit S5, a Haiku orchestrator and Sonnet role sessions, four runs per condition, with and without an explicit per-role model and effort instruction. Without it, 14 of 41 role sessions ran on another model (4 of 4 runs); with it, 0 of 32 (0 of 4 runs), but the second group is thin (13, 13, 3 and 3 sessions) and CI was blocked by a billing problem, so only the model counts are findings. Descriptive only, n=4, no hypothesis test; a later correction of two cells' counts is in the page: [`bench/penyebab-2026-12-21/`](bench/penyebab-2026-12-21/README.md) (written in Indonesian).

**A pilot that hit the ceiling (13 to 16 Dec 2026):** a small Python-to-Rust port task, two pilot runs of Claude Haiku 5.5 with no skill. Parity with the original on hidden calls was 100 and 100 (98.54 on the first run once the hidden set grew from 335 to 343 calls; five misses in one rounding function at the int64 boundary), at about 20 minutes and about US$0.9 per run by list price. Since the baseline was already near 100, no comparison could show a difference, so the planned 18-run comparison was never started. Two runs, one model, one small task; no other workflow was run: [`bench/n1-jenuh-2026-12-16/`](bench/n1-jenuh-2026-12-16/README.md) (written in Indonesian).

**How many runs failed?** A tally of every run that was asked to deliver a whole job with the pack, and
how each ended (22 runs, 20 finished, 2 stopped where a human decides, 1 interrupted by a usage limit and
resumed), with what the tally does not show: [`bench/runs-with-the-pack.md`](bench/runs-with-the-pack.md).

**Limits.** Six runs per side on one small repository, on Windows: read the numbers as a direction,
not a precise rate. The records use the working name of the time, scrum-kit; the pack was renamed
Lanewright on 2026-11-06.

---

© 2026 Huzair Saputra. All rights reserved. The benchmark records may be quoted with a link to this
repository.
