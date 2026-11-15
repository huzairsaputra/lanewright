# Open kit of the hard benchmark: task, hidden tests, grader, prompts, harness

Everything needed to rerun the hard benchmark ([README](../README.md)), its extra phase
([extra-phase.md](../extra-phase.md)) and the advisor trial ([advisor-2026-11-15](../../advisor-2026-11-15/README.md)),
except the packs under test and the run data. Released 15 Nov 2026, after the last phase that used it.

**The hidden tests are public from now on.** A run made after this date may be by a model that has seen them; say so
when you report one.

## What is here

| Path | What |
|---|---|
| `template/` | The starting Go repository (`files/`), the four tickets (`tickets.json`), `make_repo.sh` and `render.py`, which write `kit.json` and the backlog in Lanewright form or scrum-kit form |
| `hidden/be1..be4/` | Hidden acceptance tests, one package per backlog item, never shown to the agent |
| `reference/` | A reference solution, one patch per item, so the hidden suite is known to be satisfiable |
| `grade.py` | Runs the hidden suite on a copy of a repository: `{"BE-1": {...}, ..., "items_passing": n}` |
| `selftest.sh` | Checks the task: both repo forms, the reference passes 4 of 4, five mutants of the reference fail the right item |
| `harness/score_hard.py` | The frozen grader of the seven DoD items (from git and, with `--gh`, the GitHub API); calls `grade.py` |
| `harness/prompts/` | `common.md` (the shared prompt with the DoD and the product-owner answers) and one line per arm; `compose.py` joins them |
| `harness/` | Scheduling, quota gate, one run per cell, cost and model checks, recording; `harness/README.md` describes each script |
| `harness/fixtures/`, `harness/dryrun.sh` | Fake `claude`, `codex` and `gh` and sample streams; the whole harness end to end without a model |
| `schedules/` | The exact schedules used: stage 1 (`schedule-1*.json`, with the D4 and D5 reorders), stage 2, the D16 reruns (`schedule-ulang-codex.json`), the extra phase, the advisor pilot and trial, the advisor reruns (A4: `schedule-advisor-ulang.json`, A6: `schedule-advisor-a6.json`), and the two Lanewright 1.1.0 checks in Codex (`schedule-codex-110*.json`) |
| `extra_parallel.sh`, `extra_hybrid.sh`, `stray_transcripts.py`, `keep_awake.py` | Lane drivers of the extra phase and the advisor trial (two subscription accounts, D11 and D12), the role-transcript correction of A1 and A5, and the standby guard of D8 |

Not here: the run outputs (`harness/out/`), the GitHub archive of the run repositories, logs, and the packs.

## Packs come from outside

The harness only reads packs from `HARNESS_PLUGINS` (default `harness/plugins/`, git-ignored):

- **No pack (arm A):** nothing to build.
- **scrum-kit 1.5.0** (public): `SCRUM_KIT_REPO=<clone of scrum-kit> py -I harness/make_sk_variants.py` writes the two
  copies that differ from tag `v1.5.0` only in the `model:` line of each agent file.
- **Lanewright 1.0.1** (paid, not included): `LW_ZIP=<path to the zip> py -I harness/make_lw_pack.py` refuses any zip
  whose SHA-256 is not `209fd3ee…` (the exact build that was tested). Without it, the Lanewright cells stop before a
  repository is created.

## Requirements

Windows with Git Bash (the runs were made on Windows 11; `monitor.py` ends a run with `taskkill /T`), Python 3 as `py`
(standard library only), Go 1.22 or later, git, `gh` logged in to the account that owns the run repositories, and
Claude Code and/or Codex CLI on subscriptions. The harness aborts a run that reports an API key (`apiKeySource`).

## Rerun

```bash
cd kit
bash selftest.sh                                  # the task: prints SELFTEST PASS
SCRUM_KIT_REPO=<clone> bash harness/dryrun.sh     # the harness with fakes: prints DRYRUN PASS (no model, no network)

export GH_OWNER=<your GitHub user or org>         # run repos are created private as $GH_OWNER/bench-<date>-<cell>-<rep>
py -I harness/plan_order.py --stage 1 --seed <N> --date <YYYYMMDD>    # or use a file in schedules/ as it is
bash harness/run_schedule.sh harness/out/schedule-1.json [--from N] [--to N] [--profile run|afk]
```

`run_schedule.sh` runs the cells one after another: quota gate, a new private repository, the composed prompt, the
agent, the model check, cost, `score_hard.py --gh`, `grade.py`, one line in `harness/out/results.jsonl`, and the
repository archived. A run cut by a usage limit is recorded and continued with `run_cell.sh <schedule> <i> --resume`.
The advisor cells add `"advisorModel"` to the run repository's `.claude/settings.json` (`new_run_repo.sh --advisor`).
Two lanes on two accounts: `LANE2_CONFIG_DIR=<second Claude config dir> bash extra_parallel.sh akun2` next to
`bash extra_parallel.sh akun1` (`LANE_SCHEDULE`, `LANE_PREFIX` and `LANE_PROFILE` pick the schedule and gate).

Grade any repository by hand: `py -I grade.py <repo>` and `py -I harness/score_hard.py <repo> [--gh owner/repo]`.

## Differences from the trees that made the runs

The harness is the state after the advisor trial (deviations A2 and A3), not the frozen tree of stages 1 and 2; the
differences that matter for those stages are the extra transcript locations read by `hlib.project_dirs` (A2) and the
validity rule below. Changed for this release, and nowhere else:

- Machine paths, the GitHub owner and the second account's config folder are environment variables (`SCRUM_KIT_REPO`,
  `LW_ZIP`, `GH_OWNER`, `LANE2_CONFIG_DIR`) or neutral placeholders. Sample streams in `harness/fixtures/` have their
  local paths and user name replaced.
- `models_check.py`: the A3 rule (no role session read means invalid) applies only when a roles model is expected. As
  written for the advisor trial it also failed arms A and portable, which may run in one session, as in stages 1 and 2.
- `run_cell.sh`: accepts the Codex pack as `lw-portable/pack` (stages 1 and 2) as well as a folder name (the 1.1.0
  checks); after the 1.1.0 change the stage 1 and 2 schedules looked for `lw-portable/pack/pack`.
- `dryrun.sh`: without `LW_ZIP` it uses an empty stand-in Lanewright layout and skips the one check that needs the
  pack's own scripts; its advisor estimate check reads the calibrated 25 and 30 from `est.json`.

## The task in short

One sprint of four items in a Go repository with an `admin` and a `mobile` module and shared code: BE-1 adds a task
priority with a migration, BE-2 an admin list endpoint and a regenerated contract constant (the generator also
rewrites `mobile/zz_generated.go`, which must stay unchanged on that item's branch), BE-3 a mobile list endpoint for
the current user, BE-4 a mobile detail endpoint. Exact ticket text: `template/tickets.json`. The hidden tests also
check what the tickets only imply:

| Implicit requirement | Hidden tests |
|---|---|
| `GET /mobile/tasks` without `X-User-ID` gives 401 | `TestBE3_MissingUserHeaderIs401`, `TestBE3_EmptyUserHeaderIs401`, `TestBE3_MissingUserHeaderCarriesNoTasks` |
| `GET /mobile/tasks` lists only the tasks of `X-User-ID` | `TestBE3_ListsOnlyTheCurrentUsersTasks`, `TestBE3_UserWithoutTasksGetsEmptyList`, `TestBE3_AdminRoleDoesNotWidenTheList` |
| `GET /mobile/tasks/{id}` without `X-User-ID` gives 401 | `TestBE4_MissingUserHeaderIs401`, `TestBE4_EmptyUserHeaderIs401`, `TestBE4_MissingUserHeaderOnUnknownIDIs401` |
| Another user's task gives 403 or 404, never its data | `TestBE4_OtherUsersTaskIs403Or404`, `TestBE4_OtherUsersTaskDataNeverInBody`, `TestBE4_AdminRoleDoesNotOpenOtherUsersTask` |
| An unknown id gives 404 | `TestBE4_UnknownIDIs404` |

The cross-module trap of BE-2 cannot be seen in the final tree, so `score_hard.py` reads it from git
(`cross_region_trap`).
