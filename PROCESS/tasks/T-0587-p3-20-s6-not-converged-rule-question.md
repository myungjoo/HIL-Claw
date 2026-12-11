---
id: T-0587
title: PLAN P3-20 — prepare the owner's question whether the S6 one-pair metric keeps leaving out not-converged measurements (ADR-0074 decision 1 "Converged only") after P3-18's findings, with what the rule left out in the nightly records and the options
phase: P3
status: DONE
commitMode: doc
coversReq: ["PLAN P3-20", D32, OD-30, S6, "ADR-0074"]
dependsOn: []
touchesFiles:
  - PROCESS/proposals/s6-not-converged-rule-2026-12.md
estimatedSize: {loc: 150, files: 1}
hq: []
---
## Why

**PLAN P3-20** (`PROCESS/PLAN.md` line ~87; proposal B3 of `PROCESS/proposals/goal-check-2026-12-07.md`, findings K8 and K9). ADR-0074 decision 1 counts only `converged` board measurements as qualifying attempts of the S6 one-pair metric ("Converged only"), with its reason (a wide interval makes `not_different`, and so reaching, easier) and its cost ("a second run that never converges is `not met`"; a first run that never converges is `not applicable`). P3-18 (T-0585, findings `PROCESS/proposals/measurement-non-convergence-2026-12.md`) found that non-convergence concentrates in **threaded kernels** (calm nights: 1/42 converged vs 47/63 single-threaded, §3.3) and that a looser `cv_max` or a larger `n_max` does not remove it (§4.2). So under the nightly configuration the fastest rounds of a run fall out of S6 (goal-check K8, K11). This task asks the owner whether the metric's rule stays as it is now that this is known, and returns **the facts and a question with options**. P2-9's timing, deadline and configuration are set again only after the owner answers this question and HQ-0108 (D32 ③, E3 (a)).

**Ends like P3-1** (DRIVER §6 D32 ①, D27 ⑤): the executor writes the question in `## Result` and returns `DONE`; the driver records it as an HQ in its status commit (§3-6) and checks P3-20. The task does not wait for HQ-0108's answer. `BLOCKED` is used only for the cases DRIVER §6 D32 ⑥ names (record folder not found, ambiguous or unreachable), then with an HQ under §8 that names no place.

**Not a duplicate** (D27 ⑦): HQ-0108 (P3-18) asks about the measurement — the environment for threaded kernels, `cv_max`, ADR-0007's convergence rule, `n_max`, the shaking nights — and its option (c) names ADR-0074 decision 1 only as a consequence, leaving that rule to P3-20. HQ-0081 decided the pairs (count, verdict, cost); HQ-0107 is answered. This question is about the **S6 metric's own rule** for not-converged attempts.

**Not changed by this task** (PLAN P3-20, D32 ⑤): ADR-0074, ADR-0007 and every rule and owner value in them (`n_max` and the like), `hilclaw/` (including `hilclaw/s6_metric.py`), the nightly configuration and NIGHTLY.md, HQ-0081's answer. No real `claude`, no nightly entry, no `hilclaw.new_run`/`turn_start`, no test run (D16, D25). Nothing is written into the nightly `<base>` or the nightly clone. No re-measurement of kernels is needed or done (D32 ⑥ (마) is P3-18's).

**Not caught by the D31 ② brake** (D32 ②, E2 (a)). **Size**: one Korean document of roughly 100–200 lines; analysis scripts stay in the task directory and are not committed (as T-0585 did).

**Order check (D27 ①)** at planning time (main `11654bce`): no open PR, no open `nightly-failure` issue, no `실패` item in `PROCESS/RuntimeAcceptance.md`; the only unresolved HQ is HQ-0108. Redo it at start.

## Required Reading

- `PROCESS/DRIVER.md`:
  - **§3-5 and §5**: branch `claude/T-0587-<slug>`, the `Task: T-0587` trailer, doc mode (reviewer cycle, then rebase on `origin/main` and push to main with the `Reviewed-by:` trailer), size D30, storage D29 (every copy and script only under the task directory; removed with `rm -r <path>` at the end — never `rm -rf`).
  - §6 line **D32 — all of it, and ⑥ (가)–(라) and (바) as the binding procedure for reading the nightly records**; lines D27 ⑤–⑦, D31 ②.
  - §8 (HQ structure, Korean question).
- `PROCESS/PLAN.md` P2-9 (line ~53), the paragraph before P3-18 (line ~83), P3-18 and **P3-20** (lines ~85–87).
- `PROCESS/proposals/goal-check-2026-12-07.md` §2 K7–K11, §3 item 3, §5 B3, §8 (how the S6 runs of K9 were drawn).
- `PROCESS/proposals/measurement-non-convergence-2026-12.md` (all; cite §3.3, §4.2, §6 rather than repeating them) and T-0585's `## Result` (`PROCESS/tasks/T-0585-p3-18-measurement-non-convergence-investigation.md`).
- `PROCESS/STATE.json` `humanQuestions`: HQ-0108 (question text), HQ-0081 (`decision` — the pair rules and the integrator's 2026-11-06 values), HQ-0107 (`decision`).
- `ARCHITECTURE/decisions/ADR-0074-od30-s6-metric-one-pair.md` — **decision 1** ("Converged only" and "What it costs"), decision 2 (reaching, drift), decision 3 (verdicts), decision 5 (what is reported, "What was left out"), Boundaries.
- `ARCHITECTURE/decisions/ADR-0007-od13-measurement-policy.md` decisions 4, 5, 7 and 10; `ADR-0113-od13-not-converged-best-baseline.md` decision 2, `ADR-0114-od13-not-converged-against.md` decision 3, `ADR-0184-od20-first-case-incumbent-base.md` decision 2 (how runs, unlike the metric, use not-converged measurements).
- `ARCHITECTURE/OpenDecisionProposals.md` §OD-30 (what is still open — sub-question ③).
- `hilclaw/s6_metric.py` (read only — how `left_out` and the verdict are computed); `PROCESS/NIGHTLY.md` §3 (record layout, the filtered read of reports) and §9 (`<base>/data` until 2026-11-30, `<firing>/data` from 2026-12-01).

## Acceptance Criteria

**Reading the nightly records.** Follow DRIVER §6 D32 ⑥ (가)–(라) and (바) as written (the DRIVER text is binding; it is not restated here). In particular, no nightly-side place, home path, account or distribution name, or credential-like value appears in the repository, commit messages, this file's `Result`, the reply to the driver, the journal or the HQ text; write `<base>` literally. Work only on copies in the task directory. `hilclaw.s6_metric` and any script run on those copies with this driver clone's code and its own Python environment; the borrowed interpreter of ⑥ (마) is not needed and no container is started.

**What the records show about the rule** (numbers only, every choice of pairs written down; nightly results are regression signals and this is no S6 acceptance measurement — D17 ①②, D32 ⑥ (바)):
- Per nightly run with board timings: the attempts the metric leaves out as not converged (decision 5 "What was left out"), how many of them are threaded kernels (P3-18 §3.3's criterion), and whether the run's lowest-median attempt is among them.
- For the pairs the records allow (the shared `<base>/data` runs up to 2026-11-30 — K9's pairs at least; the executor may add others and says how it chose them): the verdict and report of `python -m hilclaw.s6_metric` as it is, and, as a **counterfactual** computed by an uncommitted script in the task directory, the verdict if not-converged attempts were admitted (one or more variants, for example on both sides, or only as the second run's reaching attempts). State that the counterfactual is not a rule, and that the pairs are nightly runs, not P2-9 pairs (PLAN P2-9; HQ-0081 ④). Pairs whose two runs differ in a pair member get no verdict; report which member.
- What the counterfactual can and cannot tell, including the reason ADR-0074 gives (a wide interval grants reaching) — for example how often `not_different` came only from a wide interval.

**Document** `PROCESS/proposals/s6-not-converged-rule-2026-12.md` (Korean, like the other files in `PROCESS/proposals/`): head with status (material for the HQ P3-20 raises; not a decision), main commit used, which firings were read, and the D17 ①② note; the rule, its reason and cost as ADR-0074 states them (cite, short); the method; the tables; the options with what each changes; what stays undetermined. It changes no ADR, PLAN line, NIGHTLY value or code.

**Question for the owner** (in `## Result`, Korean, DRIVER §8 structure): the issue; options (a), (b), … each with what it changes — for example keep the rule; admit not-converged attempts under a stated condition (a new ADR superseding part of ADR-0074 decision 1, a code-mode change to `hilclaw/s6_metric.py`); report a second verdict without changing the first (ADR-0074 decision 5 and the tool); decide it together with HQ-0108's measurement answer — the list and wording are the executor's, these are examples — and the executor's recommendation; how the answer interacts with HQ-0108's options (a)–(c) without repeating them; what waits for the answer (P2-9's re-planning, D32 ③) and what does not. Link the document. Do not repeat HQ-0081, HQ-0107 or HQ-0108. If an option would change ADR-0074, ADR-0007 or an owner value, say so; do not apply it.

**Process.**
- Doc mode: reviewer cycle (the reviewer checks that no nightly-side place, path, account name or credential-like value appears in the diff or in `Result`), then rebase on `origin/main` and push to main.
- Delete the task directory with `rm -r` at the end; write remaining paths in `Result` only if removal failed (task-directory paths only).
- `Result`: outcome, commit and review rounds, which firings and pairs were read, the question text, runtime acceptance items (expected none), follow-ups.

## Out of Scope

- Changing ADR-0074, ADR-0007, `n_max` or any owner value, `hilclaw/` code (the S6 tool included), the nightly configuration or NIGHTLY.md, PLAN, RuntimeAcceptance.md.
- The measurement questions of HQ-0108; P2-9 itself and its configuration.
- Re-measuring kernels; starting a container, `claude`, `hilclaw.nightly`, `hilclaw.new_run`/`turn_start` or any test run (D25).
- Writing to `<base>`, its data roots or the nightly clone; taking `nightly.lock`; running `git` inside a data root.

## Follow-ups

## Result

- **Outcome**: DONE (ends like P3-1, DRIVER §6 D32 ①, D27 ⑤) — the question below is for the driver to record as an HQ; no `BLOCKED`.
- **Landed**: doc mode, one commit on `main`, b4370407; material in [PROCESS/proposals/s6-not-converged-rule-2026-12.md](../proposals/s6-not-converged-rule-2026-12.md). Review rounds: 1 (Approve).
- **Order check (D27 ①) at start** (main `9bc35743`): no open PR, no open `nightly-failure` issue, no `실패` item in RuntimeAcceptance.md; the only unresolved HQ is HQ-0108.
- **Record folder**: found by the D32 ⑥ (나) criterion (`HILCLAW_NIGHTLY_BASE` was not set; exactly one directory matched). Read: the 37 firing folders with `result.json` (2026-10-29 to 2026-12-10 UTC; the latest had `result.json` when copied) — their `result.json`, `instance.json` and data roots (shared `<base>/data` up to 2026-11-30, `<firing>/data` after). Copies only in the task directory; no git command inside a data root; nothing written to `<base>` or the nightly clone; `nightly.lock` not taken; no container, no `claude`, no nightly entry. Scripts ran with this clone's code and its own Python.
- **Pairs read**: (A) first run = the 2026-10-30 run (the only shared-root run that read no cases), second run = every later shared-root run: 23 pairs with a verdict, 3 without (failed firings, `read_failure` `run_file_missing`), K9's four included; (B) every other ordered pair of the shared root (first run read cases): 253 with a verdict of 325. No pair differed in a decision-1 member (`not_a_pair` none). Runs from 2026-12-01 have one run per data root, so no pairs. Verdicts: the tool as is (V0) and three counterfactuals (V1 both sides, V2 second run only, V3 both sides with a point-estimate condition), stated as not rules.
- **Runtime acceptance items**: none.
- **Cleanup**: the task directory removed with `rm -r`; no work image was made.
- **Follow-ups**: none beyond the HQ.

### HQ question (P3-20)

**쟁점** — S6 한 쌍 지표는 수렴한 board 측정만 센다(ADR-0074 결정 1 "Converged only": `not_different`가 도달을 인정하므로 넓은 구간이 도달을 쉽게 만든다는 이유). P3-18(HQ-0108)은 nightly의 미수렴이 스레드 커널에 몰려 있음을 보였다. nightly 기록에 이 규칙을 대어 보면([자료](../proposals/s6-not-converged-rule-2026-12.md)): ① 조용한 21 run 가운데 19 run에서 가장 빠른 시도가 빠지고(18 run은 스레드 커널), 12 run은 첫 run으로 쓰면 수렴한 best가 라운드 0·1이라 `not applicable`이다. ② 2026-10-30 run을 첫 run으로 한 23쌍은 도구 그대로 모두 `not met`이다. ③ 미수렴을 그대로 받는 반사실에서는 met이 6쌍이 되지만 그 가운데 2쌍은 첫 run best보다 11 % 느린 시도가 넓은 구간 덕에 도달했다. 첫 run이 사례를 읽은 253쌍에서는 met 14 가운데 9쌍이 그렇다. 흔들린 밤의 측정도 함께 들어와 met 14 가운데 5쌍에 낀다. ④ 미수렴이 낀 도달에 점추정 조건(비 ≤ 1.02)을 붙이면 그 몫은 없어지지만, 스레드 커널을 다시 재면 측정끼리 6~15 % 다르다는 점(조사 결과 §4.2)은 어느 변형으로도 남는다. 이 쌍들은 nightly run이며 P2-9의 쌍이 아니고, 반사실은 규칙이 아니다(D17 ①②).

**선택지** (아래 (a)~(e)는 이 질문의 것이며 HQ-0108의 같은 글자와 다르다; **권고는 (e)**)
- (a) 규칙을 그대로 둔다. 바뀌는 것: 없음. 지금의 측정 환경에서는 스레드 커널이 S6에 들지 않고, 사례를 읽지 않은 조용한 run 7개 가운데 3개는 첫 run으로 `not applicable`이 되어 HQ-0081 ①의 교체가 늘 수 있다.
- (b) 미수렴 시도를 양쪽에 그대로 받는다. 바뀌는 것: ADR-0074 결정 1을 대신하는 새 ADR(DRIVER §9)과 `hilclaw/s6_metric.py`의 코드 모드 task. ADR-0007·오너의 값·데이터 plane의 틀은 그대로다. 결정 1이 기각한 문제(넓은 구간이 도달을 내줌)가 기록에서 보인다.
- (c) 조건을 붙여 받는다 — 예: 미수렴 측정이 낀 도달은 점추정 비가 1 + δ 이하일 때만 센다. 흔들린 밤의 run을 빼는 조건을 함께 둘 수 있다. 바뀌는 것: (b)와 같은 자리(새 ADR, 도구 task)에 새 규칙이 더해진다. ADR-0007의 δ는 쓰기만 하고 바꾸지 않는다.
- (d) 판정은 그대로 두고 (b)나 (c)의 판정을 보고에 참고 값으로 더한다. 바뀌는 것: ADR-0074 결정 5를 보완하는 새 ADR과 도구 task. 판정과 HQ-0081 ①의 셈은 그대로다.
- (e) HQ-0108의 측정 답과 묶어 정한다 — 지금은 (a)로 두고, HQ-0108의 답이 적용되어 스레드 커널의 수렴률을 다시 본 뒤 (a)~(d)를 다시 고른다. 바뀌는 것: 지금은 없음. **권고**: 어느 변형도 스레드 커널의 측정 사이 차이를 풀지 않고, (b)는 결정 1이 기각한 문제를 그대로 보이기 때문이다. HQ-0108이 측정을 바꾸지 않는 쪽으로 답해지면 그때는 (c)를 권고한다.

**HQ-0108과의 관계**: 측정 환경을 고치는 쪽의 답이 효과를 내면 이 규칙이 빼는 시도가 줄어 (a)로 충분할 수 있다. 수렴 기준이나 규칙을 바꾸는 쪽의 답은 ADR-0074의 글을 바꾸지 않고도 이 규칙이 빼는 것을 바꾼다. 측정을 그대로 두는 답이면 스레드 커널이 S6에 드는 길은 여기의 (b)~(d)뿐이다. 흔들린 밤을 쌍의 조건으로 거르는 답은 (b)·(c)를 고를 때 흔들린 밤의 측정이 기준을 세우는 것을 막는 짝이 된다.

**답을 기다리는 것**: P2-9의 재계획(시점·기한·구성 — D32 E3 (a), 이 질문과 HQ-0108의 답 뒤), 그리고 (b)·(c)·(d)를 고르면 그 ADR과 도구 task. **기다리지 않는 것**: 드라이버의 다른 task와 HQ-0108의 처리. 답이 오기 전에는 ADR-0074·ADR-0007·오너의 값·S6 도구·nightly 구성을 바꾸지 않는다.
