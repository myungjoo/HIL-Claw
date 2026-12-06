---
id: T-0583
title: PLAN P3-12 (4) — ADR-0206 slice 4, the command `python -m hilclaw.llm_eval <file>` that runs `model_check` unchanged, then R timed graph-program runs in containers, ties their tokens and binding to the judged generation, and appends one line to `db/<hw_profile_key>/llm_eval.ndjson` through T-0582's writer; check P3-12
phase: P3
status: IN_PROGRESS
commitMode: code
coversReq: ["PLAN P3-12", "ADR-0206", "HQ-0102", "HQ-0103", "HQ-0096", FR-19, FR-13, NFR-2, NFR-3, OD-33, OD-31]
dependsOn: [T-0582]
touchesFiles:
  - hilclaw/llm_eval.py
  - tests/test_llm_eval.py
estimatedSize: {loc: 450, files: 1}
hq: []
---
## Why

**PLAN P3-12** (line ~73) is checked after slice 4 of [ADR-0206](../../ARCHITECTURE/decisions/ADR-0206-od33-llm-level-evaluation.md) decision 7. Slices 1 and 2 landed (T-0570, T-0571: the timed form of the graph program and its container path with the waiter's peak memory). Slice 3 is **T-0582** (the record `db/<hw_profile_key>/llm_eval.ndjson`, its validator, line builder and append-and-commit writer, and the §9 ADR — ADR-0209 unless renumbered — that records the owner's answers). This task is **slice 4**: the command.

The owner's answers it applies (`PROCESS/STATE.json`):

- **HQ-0102** ① (a): no given whole-LLM code now — the command evaluates the Llama model built from run kernels only; ② (a): key = the `hw_profile` key shared by every bound run plus the model identity; refuse when the bound runs have more than one `hw_profile` key, or when the document's stated `hw_profile` key differs from theirs; ③ (a) (가): one line per evaluation that reached figures (`verdict` `match` or `no_match`), appended and committed to the data repository; every other outcome is told on standard output only.
- **HQ-0103** (a): S from the prompt, G = `model_check`'s `n`, R odd, all the user's per evaluation with **no defaults**.

The command's flow is ADR-0206 decisions 2 to 5 and the slice-4 row of decision 7, which this task implements without a new ADR. If T-0582's ADR placed a choice differently (for example where the identity helpers live), follow that ADR.

**Size.** One module of about 400–450 lines, near the recommendation (D30); no natural split.

**Order check (D27 ①)** at planning time (main `2396bd9d`): no open PR, no open `nightly-failure` issue, no `실패` item in `PROCESS/RuntimeAcceptance.md`, no unresolved HQ. At start, redo the check; if T-0582 landed something that makes a criterion below wrong, follow the landed ADR and say so in `Result`.

**Brake (D31 ②).** PLAN item work, exempt. Do not harden other paths.

**Open questions (D27 ⑥ ⑦).** If an owner-only part appears (a member beyond ADR-0206 decision 6.4, a default value, a different place of the record), write it in `## Result` as an HQ in the DRIVER §8 structure (Korean; the issue; options with the executor's recommendation; what it blocks and what it does not), land the rest and return `DONE`. Do not ask again: HQ-0102, HQ-0103, HQ-0088 ④, HQ-0090.

## Required Reading

- `PROCESS/DRIVER.md`:
  - **§3-5 and §5**: branch `claude/T-0583-<slug>`, the `Task: T-0583` trailer and the PR body's last line, size D30, tests D12, list assertions D21, **storage D29** (temporary files only under `${TMPDIR:-/tmp}/hilclaw-driver/T-0583/`).
  - §6 lines **D25** (a test run is a whole-loop run only on the owner's request; this task needs none), **D27 ⑥ ⑦**, **D29** (the executor checks the machine for the toolchain the task needs before writing code — here the clang the existing graph tests use) and **D31**.
  - §8.
- `PROCESS/PLAN.md` P3-12 (line ~73).
- `PROCESS/STATE.json` `humanQuestions`: **HQ-0102**, **HQ-0103** (whole `decision`), HQ-0096 ① (b), HQ-0084 (② ③ — the model directory outside the data plane; `transformers` stays out of CI).
- ADRs:
  - [ADR-0206](../../ARCHITECTURE/decisions/ADR-0206-od33-llm-level-evaluation.md): all; especially decisions 2 (which program is timed), 3, 4, 5 (one evaluation, the binding derived twice, the token tie), 6.3 (a), 6.4 and 7 (slice 4 and its runtime acceptance item).
  - The ADR T-0582 landed (ADR-0209 unless renumbered) and T-0582's `## Result` (the functions to call).
  - [ADR-0192](../../ARCHITECTURE/decisions/ADR-0192-od31-model-check-command.md) decisions 1, 6, 7 and 8 (the document, the answer line and exit statuses); [ADR-0189](../../ARCHITECTURE/decisions/ADR-0189-od31-binding-from-run-incumbents.md) (the binding); [ADR-0193](../../ARCHITECTURE/decisions/ADR-0193-od32-generalization-design.md) decisions 3 and 5 (`model_run`, the graph file, and that `model_forward.c`, `model_forward_run.py` and `model_check` are not changed while P2-15 is open); [ADR-0182](../../ARCHITECTURE/decisions/ADR-0182-od14-model-executor-container.md) decisions 5, 7 and 8; [ADR-0145](../../ARCHITECTURE/decisions/ADR-0145-od14-first-case-container-measurement.md); [ADR-0018](../../ARCHITECTURE/decisions/ADR-0018-od8-instance-record-hw-profile.md) decision 2 and [ADR-0076](../../ARCHITECTURE/decisions/ADR-0076-od8-instance-start-required-members.md) (how a `hw_profile` record is stated).
- Code:
  - `hilclaw/model_check.py` (the whole module docstring, `main`, `EXIT_STATUS`, the document members) and `tests/test_model_check.py` (its stand-in reference and stub container client, which this task's tests reuse);
  - `hilclaw/model_graph_container.py` (`execute_timed`, `TimedRunFailed`, `TimedContainerExecution`), `hilclaw/model_graph.py`, `hilclaw/graphs/llama.json`;
  - `hilclaw/model_run_binding.py` (`binding_from_runs`), `hilclaw/model_files.py`, `hilclaw/model_binding.py`, `hilclaw/targets.py` (`model_run`), `hilclaw/instance.py` (`hw_profile_of`), `hilclaw/keys.py`, `hilclaw/data_root_source.py`, `hilclaw/new_run.py` (the decoding and telling helpers `model_check` reuses);
  - `hilclaw/given_eval.py` as the shape of an earlier out-of-loop command.
- `PROCESS/tasks/T-0570-…`, `T-0571-…` and `T-0582-…` `## Result`.

## Acceptance Criteria

1. **The command** `python -m hilclaw.llm_eval <file>` in `hilclaw/llm_eval.py`. A person runs it; it is no FR-10 tool, has no registry entry and no MCP name, and starts no `claude`. The module docstring is the command's document (members, outcomes and statuses, what is written), in the style of `model_check`'s.
2. **The document**: `model_check`'s members plus the command's own — `repetitions` (R, an odd `int` ≥ 1, no default; HQ-0103 (a)) and the stated `hw_profile` record of the evaluating machine (ADR-0206 6.3 (a)); plus anything else ADR-0206 decision 5 needs for the timed runs that `model_check`'s document lacks (for example the waiter's flags if they are not the run flags) — name each and its reason in the docstring; **no member has a default**. Unknown or missing members are refused before any long work.
3. **One evaluation**, in ADR-0206 decision 5's order, stopping at the first failure:
   1. decode and check the document; compute the stated key; refuse a target with `model_run` false;
   2. derive the binding (first derivation); refuse when the bound runs' `hw_profile` keys are more than one, or differ from the stated key (HQ-0102 ②);
   3. write `model_check`'s own document (without the command's own members) under the task's/the user's build parent, call `hilclaw.model_check.main` with a standard output of the command's own, and read its one answer line; any outcome other than `match`/`no_match` ends the evaluation with that outcome told (and its status mapped as the docstring states);
   4. run the timed graph program R times through `model_graph_container.execute_timed` with `hilclaw/graphs/llama.json` and the same binding at `lm_head_rows` `"last"`; a failed run ends the evaluation with no figure, as an outcome of its own;
   5. the token tie: each timed run's G tokens equal `model_check`'s `executor_tokens`, else an outcome of its own with no figure;
   6. derive the binding again; if it differs from the first, an outcome of its own with no figure;
   7. compute the model identity and build the line through T-0582's builder (`toolchain`, `graph_sha256`, `prompt_token_ids`, `rtol`/`atol`, `source_commit` as `instance.json`'s rule, `batch_size` and `concurrent_requests` 1), append and commit through T-0582's writer, and tell the evaluation on standard output (one compact JSON line, as `model_check` does) with the `eval_id`.

   Only step 7 writes to the data plane (HQ-0102 ③ (가)). `hilclaw/model_check.py`, `model_forward.c` and `model_forward_run.py` are **not touched**, so `model_check`'s answer, statuses, verdict and tests stay as they are.
4. **Outcomes and statuses**: every outcome has a name and an exit status, listed in the docstring's table; `model_check`'s outcomes are passed through by name. Standard error gets nothing except the two cases `model_check` and `new_run` also use it for.
5. **Tests** (D12): `tests/test_llm_eval.py` with happy, error, branch and negative cases for every public function. The reference is the stand-in `model_check`'s tests use (`transformers` stays out of CI, HQ-0084 ③), the container client a stub as in `tests/test_model_graph_container.py`, and the data repository a temporary git repository. Cover at least: a `match` and a `no_match` evaluation each leaving exactly one valid line and one commit; G = 1; an even or missing R; an unknown member; two `hw_profile` keys among the runs; a stated key that differs; a target with `model_run` false; each non-verdict `model_check` outcome leaving no line; a failed timed run; a token tie that fails; a binding that moves between the two derivations; a data root that is no repository. Where the existing tests already build the timed program with the real clang, one test runs the whole command end to end with real clang and the stub client's real-waiter fallback, as T-0571's tests did.

   Existing tests stay unchanged except list assertions under D21 (none foreseen; if a test pins the set of package modules or commands, that pin). List each changed assertion in the PR body.

   Verification: the full suite passes; `hilclaw/` line and function coverage ≥ 80%; `ruff check` and `ruff format --check` pass. No model file, no Docker image pull and no test run are needed.
6. **Process**: follow the dev-item-address steps. Open a Draft PR (code mode) and run a context-isolated review to Approve (≤ 14 rounds, D28). The review prompt names: `model_check` and the P2-15 programs untouched; no default values; a line only for `match`/`no_match`; summaries from T-0582's builder. Once CI is green, self squash-merge with the PR body's last line `Task: T-0583`. In `Result` record the language and reason, any HQ, and the **runtime acceptance item** below for the driver to add to `PROCESS/RuntimeAcceptance.md` (D22), and state that P3-12 may be checked. Remove the task directory with `rm -r` (D29).

   Runtime acceptance item (ADR-0206 decision 7, slice 4; Korean, for the file): 오너의 P2-15 머신에서 실제 Llama 3.2 1B 가중치로 `python -m hilclaw.llm_eval <file>`을 돌린 평가가 `verdict` `match`와 모든 지표를 내고 `peak_memory_bytes`가 bf16 가중치 크기보다 크며, `db/<hw_profile_key>/llm_eval.ndjson`에 한 줄과 데이터 저장소의 commit 하나를 남기는가. RA-0056 뒤에, RA-0070(실제 가중치에서 graph program의 바이트 일치 보고)과 함께 확인한다 — RA-0070이 실패하면 평가는 수치 없이 token tie에서 끝난다. T-0583 착지 뒤 확인 가능.

## Out of Scope

- Given whole-LLM code (HQ-0102 ① (a)), a `db/` index, vendor targets (`model_run` false), GPU/NPU memory figures, batch sizes or request counts above 1, perplexity and evaluation data.
- Any change to the record's form or writer (T-0582's), to `model_check`, `model_forward.c`, `model_forward_run.py`, the graph program or its container path.
- README or UsageCases edits (the module docstring is the command's document).
- Installing anything, pulling any image, or reading real model files.
- Starting `claude` in any form (D16), and a test run (D25).

## Follow-ups

## Result

- **Outcome**: PR #396 squash-merged into `main`, branch `claude/T-0583-llm-eval-command` deleted. Review: 2 rounds (round 1 Approve with two nits — `source_commit` for an untracked package copy, the size figure — both fixed in `4c908023`; round 2 Approve, one nit needing no change). CI green (Python 3.11/3.14, coverage, C, sh, test presence; the real-clang end-to-end test ran in CI). Local full suite on this Windows machine: 40924 passed, 2381 skipped. Not BLOCKED.
- **Landed**: `hilclaw/llm_eval.py` (new; the command `python -m hilclaw.llm_eval <file>`, its docstring is the command's document) and `tests/test_llm_eval.py` (new). `model_check.py`, `model_forward.c`, `model_forward_run.py`, the graph program and its container path and T-0582's record module are untouched. No D21 list assertion changed.
- **Language**: Python, as `model_check` and `given_eval`, whose helpers it reuses; standard library only (no new dependency).
- **Choices the task left to the executor**, each stated in the docstring:
  - The document is `model_check`'s members plus `repetitions` (odd, ≥ 1) and `hw_profile` (`{"key", "record"}` as `instance.json` states it, checked by `instance._keyed`); no member has a default. No further member: the waiter's build flags are the stated target's `Target.waiter_flags` (as `execute_timed`'s docstring names them), and `build_timeout_s`/`run_timeout_s` are reused as the limits of each timed build and timed run.
  - `toolchain.compiler` is the stated record's `toolchain["clang"]` (the bound runs share its key, so it is the version line their kernels were built with); a stated record without a `clang` entry is `refused_document`. `toolchain.image` is `HILCLAW_STANDIN_IMAGE` read once before the timed runs and handed to `execute_timed` as its `environ`.
  - `source_commit` (ADR-0206 6.4, "absent when the source is not exactly one commit"): `HEAD` of the checkout holding `hilclaw/` when `git` names a commit, tracks `hilclaw/__init__.py`, and `git status --porcelain --untracked-files=normal -- .` under the package directory is empty; absent otherwise (not a checkout, no commit, an untracked copy of the package, a change or an untracked file, `git` not runnable).
  - The binding's record entries (`round`, `attempt`) come from `spec_feedback.incumbent` read beside `binding_from_runs` in each derivation; the two derivations must agree on both the kernel references and these entries (`binding_moved` otherwise).
  - New outcomes and statuses 40–51 (`other_target`, `hw_profile_keys`, `hw_profile_differs`, `timed_binding_check`, `timed_container_unavailable`, `timed_build_failed`, `timed_run_failed`, `token_tie`, `binding_moved`, `no_repository`, `record_refused`, `commit_not_made`); every `model_check` outcome is passed through with its name and status.
  - Standard error: besides the two `model_check` cases, the writer `llm_eval_record.append` writes its one line `INDEX_NOT_UPDATED` to the process's standard error when only the index update fails (ADR-0209 decision 3, landed by T-0582); the docstring says so. This differs from Acceptance 4's wording, which the landed ADR overrides.
- **Tests**: `tests/test_llm_eval.py` (match and no_match each one line and one commit; two evaluations; G = 1; R = 1; even/missing/non-int R; unknown/missing members; hw_profile refusals; two keys; stated key differs; `model_run` false and unknown target; each refused parent; `model_check` outcomes before and after the run leaving no line; every timed-run failure; timed build and container failures; token tie on tokens and on the prompt; binding moved between derivations; second derivation failing; no repository; writer refusal and key collision; commit not made; `source_commit` branches; the process entry). The real-clang end-to-end test (`test_the_whole_command_with_real_clang`, the real-waiter fallback of `tests/test_model_graph_container.py`) skips on this Windows machine (no POSIX, no clang on PATH) and runs in CI. `hilclaw/llm_eval.py` line coverage 99 % (only the `__main__` line missed); CI coverage gate for `hilclaw/`: 99.59 % lines, 99.89 % functions.
- **Size (D30)**: module ~610 lines (docstring ~140), tests ~950 lines.
- **HQ**: none.
- **Runtime acceptance item** (for `PROCESS/RuntimeAcceptance.md`, D22): 오너의 P2-15 머신에서 실제 Llama 3.2 1B 가중치로 `python -m hilclaw.llm_eval <file>`을 돌린 평가가 `verdict` `match`와 모든 지표를 내고 `peak_memory_bytes`가 bf16 가중치 크기보다 크며, `db/<hw_profile_key>/llm_eval.ndjson`에 한 줄과 데이터 저장소의 commit 하나를 남기는가. RA-0056 뒤에, RA-0070(실제 가중치에서 graph program의 바이트 일치 보고)과 함께 확인한다 — RA-0070이 실패하면 평가는 수치 없이 token tie에서 끝난다. T-0583 착지 뒤 확인 가능.
- **PLAN**: P3-12 may be checked (slice 4 of ADR-0206 decision 7 landed).
- **Follow-ups**: none.
- **Storage**: task directory `${TMPDIR}/hilclaw-driver/T-0583/` removed; no images, no installs.
