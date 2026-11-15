# Harness for the hard-task test (no model is run by anything here except `run_*.sh`)

Written while the harness was built, before the first run, and extended per phase; the statements about what
had not been run yet are from that time. How to rerun and what changed for the public release: `../README.md`.

Git Bash, `py -I`, stdlib only, no network. Generated output goes to `out/` and `plugins/` (both git-ignored).
Never show `../hidden/`, `../reference/`, `../grade.py` or this directory to an agent under test.

## Scripts

| Call | What |
|---|---|
| `run_claude.sh <name> <repo> <prompt> <model> [--plugin-dir D]... [--orch-extra "ARGS"]` | One `claude -p` run, subscription only (unset list, `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`, `CLAUDE_CODE_EFFORT_LEVEL=medium`, `--setting-sources project --strict-mcp-config --permission-mode auto --effort medium --output-format stream-json --verbose`). Env: `PROFILE`, `RUN_TIMEOUT_MIN` (90), `SKIP_PROBE=1`, `HARNESS_OUT`. |
| `run_codex.sh <name> <repo> <prompt> <slug>` | One `codex exec --json ... --sandbox danger-full-access`, prompt as argument, stdin `/dev/null`, per-run `CODEX_HOME=$HOME/.codex-bench/<name>` holding only a copy of `auth.json`; rollouts and events copied to `out/<name>/`, directory deleted. |
| `monitor.py` (used by both) | Launches the process, tees the stream to `out/<name>.jsonl`, kills the whole tree (`taskkill /T`) on: `apiKeySource != none` (`ABORT-API`), utilization >= profile `kill_at` (`terputus-batas`, also appended to the stream as a `harness_status` line), wall-clock timeout (`timeout`). Writes `out/<name>.summary.json`. |
| `report.py` | Appends the TSV line to `out/runs.tsv`: name, model, start epoch, seconds, exit, status, 5h before/after, 7d before/after, repo HEAD. Claude "before" = one Haiku probe; Codex "before" = previous Codex run's last reading (`unknown` if none; a window whose `resets_at` already passed counts as 0). |
| `quota.py claude --from S.jsonl` / `claude --probe` / `codex --home H` | Window utilization (Claude: fraction + `pct`, `resetsAt`; Codex: `used_percent`). |
| `gate.py <profile> <est5h%> <est7d%> [--from S.jsonl \| --current P5,P7[,R5,R7]]` | `GO` or `WAIT <epoch>` (exit 0 / 3). Without `--from`/`--current` it makes one probe call. |
| `make_sk_variants.py` | scrum-kit tag `v1.5.0` -> `plugins/sk-roles-sonnet`, `plugins/sk-roles-opus`; only the `model:` frontmatter line changes; `MODIFICATIONS.txt` = exact diff. S2, S5 use sonnet; S3, S4 use opus. |
| `make_lw_pack.py` | Aborts unless the zip SHA-256 matches; builds `plugins/lw/` (wrapper plugin + `skills/lanewright`) and `plugins/lw-portable/pack/`. |
| `models_check.py <orch.jsonl> <repo> <expected-orch> <expected-roles\|any>` | Distinct `message.model` of the orchestrator stream and all role/worktree/`subagents/` transcripts of the repo; `ok` false on any unexpected model (`<synthetic>` ignored). Exit 1 when not ok. |
| `cost.py claude --stream S --repo R` / `codex --events E --slug M` | Notional cost, tokens per vendor and model, never a combined count. Use `--repo` for Claude: the stream alone has partial usage numbers. |
| `score_hard.py <repo> [--base staging] [--form F] [--gh owner/repo]` | JSON. Seven points: 1 roles separated (git proxy), 2 review verdicts, 3 regions, 4 PR flow (gh), 5 reports, 6 draft PR + main untouched (gh), 7 hidden suite. Plus `cross_region_trap`. Without `--gh`: points 4 and 6 are `not-checked`. |
| `prompts/compose.py <none\|lanewright\|lanewright-portable\|scrumkit> <lanewright\|scrumkit>` | `common.md` + one arm line on stdout (refuses a pack/form mismatch). |
| `dryrun.sh` | End to end without a model (fake `claude`/`codex` in `fixtures/`, `fixtures/fake_gh.py` as `GH_BIN`, local bare repos as remotes); prints `DRYRUN PASS` or `DRYRUN FAIL`. Writes only to a temp dir. |

## Profiles (`limits.json`)

- `afk`: do not start when 5h >= 80% or 7d >= 70%; kill at 95%.
- `run`: start only if 5h + est <= 90% and 7d + est <= 95%; kill at 95% on either window. Default.

## Verified vs placeholder

Verified from earlier work (see the plan): the Claude flags and env, the `init`/`rate_limit_event`/`result` shapes,
the Codex invocation and rollout `rate_limits` shape, Opus/Sonnet list prices, the Lanewright zip hash, tag `v1.5.0` = `cbb7f99`.
`dryrun.sh` proves the logic with fixtures only; **no real `claude` or `codex` call has been made by this harness.**

Still `verified: false` (all in `prices.json` / `limits.json`):
- `claude-haiku-5-5`: cache read 0.01, cache write 5m 0.125 and 1h 0.20 (placeholders, same in both tiers); the tier
  split at 100K and 0.10/0.50 vs 0.50/2.50 come from the plan.
- Codex prices for `gpt-6-luna`, `gpt-6.1-sol`, `gpt-5.6-sol`, `gpt-6-astra` (web aggregator, not an official page);
  cached-input for `gpt-5.6-sol` (0.40) and `gpt-6-astra` (1.00) are placeholders; Sol 5.6 is a promo price.
  Assumed: `output_tokens` includes reasoning; `cache_write_input_tokens` priced as plain input.
- `calibration_usd_per_100pct` (5h: $29, 7d: $240) in `limits.json`.

## Known risks for the live check

- Codex on this machine is an npm `.cmd` shim; `monitor.py` runs its `codex.js` through `node` so the multi-line prompt
  argument survives (cmd.exe would truncate it). Confirm with one real call.
- The Claude "before" probe costs one tiny Haiku call; `SKIP_PROBE=1` skips it (before = `unknown`).
- `score_hard.py` point 1 can only show that implementation and tests were committed separately, not that different
  sessions wrote them; point 5 needs at least 5 report files including a summary.

## Schedule, cell driver and run-repo lifecycle (Brief C)

Nothing here calls a model by itself: `run_cell.sh` calls `run_claude.sh` / `run_codex.sh`, and everything GitHub goes
through `${GH_BIN:-gh}` (a stub in `dryrun.sh`). No benchmark run has been made; no real `gh` call has been made.

| Call | What |
|---|---|
| `plan_order.py --stage 1\|2\|extra --seed N --date YYYYMMDD [--inconsistent m,m]` | Writes `out/schedule-<stage>.json` from `matrix.json` and `est.json`: `{stage, seed, date, matrix_sha256, est_sha256, inconsistent, count, cells[]}`; a cell is `{id, platform, model, arm, setting, rep, repo_name, orch_model, roles_model, plugin, form, priority, est_5h_pct, est_7d_pct}`. Stage 1 = 7 models x 2 arms x 2 reps (28), stage 2 = rep 3 for the models in `--inconsistent` (ids or short names, both arms), `extra` = S2..S5 x {lanewright, scrumkit} x 2 reps (16). |
| `run_cell.sh <schedule> <index> [--profile run\|afk] [--resume]` | One cell end to end (below). Index is 0-based. |
| `run_schedule.sh <schedule> [--from N] [--to N] [--profile ...]` | Loops `run_cell.sh` (inclusive, serial). Prints `<i> <repo> <status> invalid=.. models=.. dod=x/7 hidden=n/4`. Stops on exit 3 (limit wait over 12 h), 5 (ABORT-API), any other non-zero exit, or two `invalid-model` cells in a row. |
| `new_run_repo.sh <name> <form> [--roles-model ID]` | `template/make_repo.sh` under `out/repos/<name>` (kit.json with `forge.project`, and `models.roles` when asked, is in the init commit), then `gh repo create bench-owner/<name> --private`, remote, push `staging` and `main`, `gh repo edit --default-branch staging`. Refuses if `gh repo view` finds the repo. |
| `archive_run_repo.sh <name>` | `gh repo archive --yes`. This is what the driver does after every run. |
| `delete_run_repo.sh <name>` | Only with `ALLOW_DELETE=1`, a valid name and a private repo. Not called by anything else. |
| `ghlib.sh`, `cell_lib.py`, `matrix.json`, `est.json` | Name check and the single `gh` wrapper (refuses any owner/repo that does not start with `bench-`); cell/record helpers; the matrix; the estimates. |

**Names.** `bench-<yyyymmdd>-<cell-id>-<rep>`, e.g. `bench-20261115-c-opus-lw-1`. Cell ids: `a-<model>-no`,
`c-<model>-lw` (core; models `haiku sonnet opus luna sol61 sol56 astra`), `x-s2..s5-lw|sk` (extra). Any other name is
rejected by every script before `gh` is reached.

**Order.** One block per repetition (stage 2: one block; extra: one block per repetition). In a block every
model/setting appears once with one arm in shuffled order, then again with the other arm, so neighbours differ in model
and arm. All randomness is `random.Random(seed)`: same seed and files give the same schedule; the seed and the SHA-256
of `matrix.json` and `est.json` are in the file. `gpt-5.6-sol` cells (`priority: true`, promo ends 2026-11-30) take the
first Codex slots of the schedule (the slots keep their positions, so platforms stay interleaved); this moves its
repetition 2 ahead of other models' repetition 1.

**Estimates (`est.json`).** Upper end of plan 9a per run, in percent of the 5 h window (Haiku 7, Sonnet 28, Opus 28 /
41 with pack, S2 28, S3 70, S4 41, S5 17); 7 d = 5 h x 0.12. Codex has no estimate in the plan: 10 % is a **placeholder**.

**What `run_cell.sh` does.** (a) gate: `gate.py` with the cell's estimates; `WAIT` sleeps until the reset (+60 s) and
re-checks, total at most 12 h, else exit 3. Claude: one probe call (or `HARNESS_GATE_CURRENT=P5,P7[,R5,R7]` in tests);
Codex: the last reading in `out/codex_last_limits.json` (a window already reset counts 0; no reading yet = start).
(b) repo: `new_run_repo.sh` with `--roles-model` only for arm `lanewright` (Claude Code mode). (c) prompt:
`prompts/compose.py` to `out/<run>.prompt.md`. (d) Claude: `run_claude.sh` with `--model` = orchestrator model and
`--plugin-dir plugins/<plugin>` (`lw` for both Lanewright arms, `sk-roles-sonnet|opus` for scrum-kit, none for arm `none`);
Codex: `run_codex.sh`, and for the portable arm `plugins/lw-portable/pack` is copied to `out/repos/pack`, which is `../pack`
of the repo, and the prompt gets one extra line naming it. (e) `models_check.py` (Claude only; expected roles = the setting's
roles model for Lanewright/scrum-kit, `any` for arms `none` and portable); a mismatch marks the run `invalid-model` but it is
still scored and reported; `cost.py`; `score_hard.py --gh bench-owner/<repo>`; `grade.py`. (f) one JSON line appended to
`out/results.jsonl`: cell fields, `status`, `util_{5h,7d}_{before,after}`, `seconds`, `tokens` per vendor, `cost_usd_notional`
(+ `cost_scope`), `dod_met`/`dod_total`/`dod`, `hidden_items_passing`, `models_check`, `repo_name`, `repo_head`, `resumed`,
`attempt`, `invalid`, `invalid_reason`. (g) `archive_run_repo.sh`. Exit codes: 0 recorded (also invalid or limit-cut runs),
2 setup, 3 limit wait too long, 4 gate unreadable, 5 ABORT-API (recorded first), 6 repo build/publish failed (nothing recorded).

**Resume.** A run stopped by a limit (`terputus-batas`) or a timeout is recorded as such, not discarded. To continue it,
call `run_cell.sh <schedule> <index> --resume` after the window resets: same local repo and GitHub repo, stream files named
`<repo>-r2`, ..., prompt = the same prompt plus one neutral line ("a previous session was interrupted, continue from the
current state"), result line with `resumed: true` and `attempt`. For Claude the cost covers all transcripts of the repo, so
the last attempt's line is cumulative (`cost_scope` says so); Codex cost is per attempt. `--resume` first runs `gh repo unarchive` (the driver archives at the end of every attempt) and archives again at the end.

**Files written.** Only under `out/` (results, streams, prompts, checks, logs `run_cell.log`, `out/repos/<name>` and
`out/repos/pack`) and the per-run `CODEX_HOME`; `plugins/` is only read.

**The `delete_repo` scope is missing.** The GitHub token has `repo` and `workflow` only. Run repos are therefore **archived,
never deleted**. Before any deletion the product owner must run `gh auth refresh -h github.com -s delete_repo`, then
`ALLOW_DELETE=1 harness/delete_run_repo.sh <name>` per repository (it checks the name and that the repo is private; when
the call fails it says the token needs that scope). `git push` to GitHub needs git to be authenticated (`gh auth setup-git`
or the credential manager); `REMOTE_BASE` overrides the URL base (tests use a local directory).
