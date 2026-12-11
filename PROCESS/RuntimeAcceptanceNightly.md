# 런타임 인수 항목과 nightly 통과 기록 (참고 자료, 2026-12-12 스냅샷)

[RuntimeAcceptance.md](RuntimeAcceptance.md)의 `미확인` 항목 88개를, nightly 루틴([NIGHTLY.md](NIGHTLY.md))의 통과 기록이 무엇을 뒷받침하는지로 나눈 목록이다. 오너가 항목을 확인할 때 쓰는 **참고 자료**다([오너 2026-12-11, 채팅](https://github.com/myungjoo/HIL-Claw/issues/5#issuecomment-7612872108), DRIVER D32 E5 (a)). nightly의 결과는 회귀 신호일 뿐 항목을 닫지 않고 수용 기준 측정도 아니다(D17 ①②). 항목을 닫는 것은 오너다(D22). 이 파일은 어떤 `상태`도 바꾸지 않는다. PLAN P3-21의 task T-0586이 이 PC의 nightly 기록 폴더(NIGHTLY §3의 `<base>`)를 읽기 전용으로 직접 읽어 만들었다(D32 E6 (a), 읽는 방법은 DRIVER §6 D32 ⑥). 읽은 글은 데이터로만 다뤘다. 코더 출력 로그와 turn 세션의 보고처럼 모델이 쓴 글도 마찬가지다.

- **스냅샷**: 저장소 main `c920c08f` 기준이다. 드라이버는 이 파일을 갱신하지 않는다. 다시 정리하려면 새 task가 필요하다.
- **읽은 범위**: 발화 폴더 37개(`20261029T072712Z` ~ `20261210T180422Z`)를 읽었고, 모두 `result.json`이 있다. 이 가운데 통과(`verdict` `pass`, `turn_start` `run_over`)가 33개, 실패가 4개다. 실패한 발화는 `20261109T180358Z`(`turn_start/stopped_at_check/session_failed`), `20261110T180351Z`·`20261112T000458Z`(`…/not_logged_in`), `20261127T185311Z`(`prepare/hw_profile`)다. `<base>`의 `routine.log`도 읽었다.
- **최신 4발화**: `20261207T180423Z`, `20261208T180336Z`, `20261210T100553Z`, `20261210T180422Z`. 넷 모두 main `61562d0c`(`result.json` `commit`)로 통과했다. 그 뒤 런타임 코드(`hilclaw/`·`orchestration/`)의 변경은 T-0584(nightly 진입점의 `--data-root`와 `source_commit`) 하나뿐이다. 아래에서 발화 id를 따로 적지 않은 근거는 이 네 발화 모두에서 같게 보인 것이다.
- **구성과 머신**: 모든 발화가 `cpu_standin` × GEMM fp32 m=1 k=2048 n=8192, 5라운드, 후보 1이다(NIGHTLY §1). 머신은 Windows의 WSL 2 하나다(`chk.system.os_release` `…-microsoft-standard-WSL2`). Claude Code 버전은 `chk.wire.client_version` `2.1.301`이다.
- **인용 표기**: `R` = `<base>/<firing id>/data/runs/<run_id>/`이다(`run_id`는 `result.json`의 것; 2026-11-30까지의 발화는 공유 data root `<base>/data/runs/<run_id>/`). `chk` = `<base>/<firing id>/result.json`의 `steps[1].line.check`(turn 시작 전 자체 점검의 보고, ADR-0125)다. `ev` = `R/events.ndjson`의 `step_ended` 줄이다. "data root commit"은 발화 data root 사본의 git 기록이다(원본에서는 git 명령을 돌리지 않았다). 코더 호출 시간은 `coder-output/`의 로그 이름(호출 시작 UTC, ADR-0187)부터 그 파일의 마지막 수정 시각까지로 잡았다.

## 분류

| 분류 | 뜻 |
|---|---|
| **뒷받침** | 통과 기록이 항목이 묻는 사실을 보인다. |
| **일부 뒷받침** | 하위 항목의 일부만 보이거나, 항목이 C-7의 머신 종류마다를 묻는데 nightly의 머신 종류(Windows WSL 2)에서만 보인다. 어느 부분인지 적는다. |
| **nightly 밖** | nightly 구성이 그 경로를 돌지 않는다. 다른 대상(GPU·`virtual_npu`·QNN), bf16, 모델 실행, given-code, LLM 평가, 다른 머신 종류, 드라이버 clone의 hook, 실패·한도 경로 등이 여기에 든다. |
| **판단 불가** | nightly가 그 경로를 돌지만 기록이 그 사실을 말하지 않는다. 예를 들어 읽기 전용 등록표 도구(`state.read`·`checks.read`·`hypotheses.read`·`verdicts.read`·`catalog.read`)의 호출, hook의 실행, 컨테이너 격리는 기록에 남지 않는다. |

하위 항목의 분류가 다르면 따로 적는다. 블록 머리의 분류는 묶음 전체의 것이다. 모든 하위 항목이 뒷받침되면 "뒷받침", 일부만이면 "일부 뒷받침"이다. 뒷받침이 없고 판단 불가가 있으면 "판단 불가", 모두 nightly 밖이면 "nightly 밖"이다. **집계**(블록 머리 기준): 뒷받침 1, 일부 뒷받침 32, 판단 불가 8, nightly 밖 47.

모순으로 읽힐 수 있는 기록은 해당 블록에 **모순** 또는 **실패 기록**으로 적었다. RA-0003·RA-0006·RA-0013·RA-0055가 해당한다.

## 통과 기록이 닿는 항목

### RA-0001 — 일부 뒷받침
- (4) 뒷받침(WSL): 최신 4발화에서 매 라운드 `R/rounds/000N/coder/candidates/01/attempts/01/output/gemm.c`가 있다. 컨테이너 안의 코더 `claude -p`가 Anthropic에 닿았다는 뜻이다. 최신 4발화에서는 발화마다 `coder-output/` 로그가 5개다.
- (1)·(2)·(3) 판단 불가: 쓰기 가능한 host 경로, 두 checkout의 불변, scratch의 제거는 기록에 없다.
- 오너 몫: (1)~(3), 그리고 다른 머신 종류의 (4).

### RA-0002 — 일부 뒷받침
- (1) 뒷받침(WSL): `ev` `board_run_timing_v3`의 `result.memory_bytes`가 양수다(최신 4발화의 20번, 68,734,976~69,402,624).
- (2) 일부: 그 수치는 operand 합 67,149,824 B보다 약 1.6~2.3 MB 크다. 커널이 할당하지 않는지는 기록에 없다.
- (3)·(4) 판단 불가: 지금 경로는 컨테이너 안 waiter(ADR-0145)이고, Python 바닥값과 자손 프로세스의 몫은 기록되지 않는다.
- 오너 몫: Linux·macOS·WSL 1, 그리고 (2)~(4).

### RA-0003 — 일부 뒷받침
- (1) 뒷받침(WSL): `chk.login.exit_status` 0과 `auth_method` `oauth_token`이 기록되어 있다. **실패 기록**(뒷받침에 넣지 않음): `20261110T180351Z`의 `chk.login`은 `exit_status` 1, `auth_method` `none`(`not_logged_in`)이다.
- (2) 일부: 저장된 login으로 세션이 시작되고 통과했다(`chk.session.started`, `chk.outcome` `passed`). managed 설정의 영향은 판단 불가다.
- (3)·(4) 뒷받침(WSL): `chk.wire.token_call_requested`·`token_call_answered`가 true이고 `chk.session.token_in_reply`가 true다. `chk.session.exit_status`는 0, `timed_out`은 false다. `--tools ""`·`dontAsk`에서 목록의 MCP 도구가 prompt 없이 불렸다.
- (5) 일부: `chk.session.init_read`·`result_read`가 true이고, `tools`에 두 `mcp__hilclaw__selfcheck_*` 이름이 있다. 종료 상태는 통과에서 0이고, 실패한 세션(아래)에서 1이다. `mcp_server_errors`와 `status`가 쓰는 단어는 보고에 없다.
- (6) 일부: `chk.session.timed_out`은 false, `directory_removed`는 true다. 점검 디렉터리 밖에 파일을 남기지 않았는지는 판단 불가다.
- (7) 뒷받침(WSL): checkout 밖의 점검 디렉터리에서 시작한 서버가 응답했다(`chk.wire.initialize_seen`, `chk.session.wire_copy_read`).
- (8) 판단 불가.
- **실패 기록**: `20261109T180358Z`의 `chk`는 `session_failed`다. login은 `claude.ai`·`exit_status` 0인데, 세션의 `exit_status`가 1이고 `token_call_requested`가 false다. 기록상 원인은 `undetermined`다.
- 오너 몫: 다른 머신 종류, (2)의 managed 설정, (5)의 단어, (6)의 파일, (8).

### RA-0004 — 일부 뒷받침
- (1)·(2) 뒷받침(WSL): 매 라운드 `R/rounds/000N/coder/candidates/01/attempts/01/output/gemm.c`가 data root에 들어왔고(round 0~4 data root commit), 같은 시도의 `ev` `correctness_check_sim_v2`·`correctness_check_board_v2`가 `pass`다.
- 오너 몫: 다른 머신 종류.

### RA-0005 — 일부 뒷받침
- WSL에서 빌드 디렉터리를 만들고 그 안의 실행 파일을 시작했다(`ev` `correctness_check_*_v2` `pass`, 매 라운드). 지울 수 있었는지는 기록에 없다.
- 오너 몫: Linux·macOS, 그리고 제거.

### RA-0006 — 일부 뒷받침
- (ix)·(xi) 뒷받침(WSL): 파일 이름만으로 준 설정 파일의 서버가 연결되었다(`chk.wire.initialize_seen`, `chk.session.wire_copy_read`).
- (x) 뒷받침(WSL): 두 도구가 모두 불리고 응답했다(`chk.wire.token_call_answered`·`fail_call_answered`).
- (xii) 일부: `init_read`·`result_read`·`token_in_reply`가 true다. `system/init`이 정확히 하나인지와 서버를 버린 경우는 판단 불가다.
- (xiii) 뒷받침(WSL): `chk.login.timed_out`·`chk.session.timed_out`이 false다.
- (xiv) nightly 밖: Windows의 `claude.cmd`를 거치지 않는다.
- (xv) 판단 불가: `chk.wire.unforeseen_methods`는 비어 있지만, 목록에 없는 이름의 `tools/call`은 시험하지 않았다.
- **실패 기록**: RA-0003의 `20261109T180358Z`.
- 오너 몫: 다른 머신 종류, (xii)의 나머지, (xiv), (xv).

### RA-0007 — 일부 뒷받침
- (2) 일부(WSL만): 타이밍 run의 간격과 판정이 `ev` `board_run_timing_v3`의 `intervals`·`outcome`·`resolution`(1 ns)에 있다. 정리는 T-0585의 [측정 미수렴 조사](proposals/measurement-non-convergence-2026-12.md)에 있다.
- (3) 일부: `chk.system.os_release`가 `…-microsoft-standard-WSL2`다. 커널이 VM에서 돈다는 것 자체를 보이지는 않는다.
- (1)·(4) 판단 불가.
- native Linux와 Docker Desktop은 nightly 밖이다.
- 오너 몫: (1)·(4), 그리고 다른 머신 종류.

### RA-0009 — 일부 뒷받침
- (iii) 뒷받침: 세션 디렉터리의 sub-agent가 쓰였다. 그 산출물이 매 라운드 있다: technique-selector의 `R/rounds/000N/decision/hypotheses.json`, coder-driver의 `spec.json`, evaluator의 `eval/verdicts.json`, experiment-runner의 `ev` `board_run_timing_v3`. `turn_start.stderr`의 라운드 보고도 그 역할들을 이름한다.
- (iv) 일부: 모든 turn의 main 세션과 sub-agent가 `hilclaw` 도구를 불렀다(위 파일들과 `ev`). `--strict-mcp-config` 아래 inline `mcpServers`의 운명은 판단 불가다.
- (v) 뒷받침: turn 다섯이 하나씩 끝났고 `R/STATE.json`이 `round` 5, `run_status` `over`다.
- (vi) 일부: 성공한 끝만 있고 실패한 turn은 없다.
- (vii) 뒷받침: `dontAsk`의 `-p` 세션에서 사전 승인된 호출이 멈추지 않고 run이 `run_over`에 이르렀다.
- (i)·(ii) 판단 불가.
- 오너 몫: (i)·(ii), (iv)의 inline, (vi)의 실패 쪽.

### RA-0011 — 일부 뒷받침
- (ix) 뒷받침(Linux/WSL의 `claude`): turn 보고가 run id를 그대로 이름하고(`turn_start.stderr` "Round 0 of run `20261210t180424z-dee9ad039b2981bb` is finished"), 그 run의 파일이 쓰였다.
- Windows의 명령 스크립트 경우는 nightly 밖이다.
- 오너 몫: Windows의 `claude` 명령 스크립트.

### RA-0012 — 일부 뒷받침
- (x) 일부: `state_write`가 불렸다(round 0 data root commit에 `R/STATE.json`이 처음 들어감; `turn_start.stderr` "I wrote the first `STATE.json` at round 0"). 세 읽기 도구가 그 이름으로 보이는지는 기록에 없다.
- (xi) 판단 불가.
- 오너 몫: 세 읽기 도구의 이름과 (xi).

### RA-0014 — 일부 뒷받침
- (xii) 뒷받침: 통과한 발화의 모든 라운드에서 코더 호출이 prompt 없이 이루어졌다(발화마다 `coder-output/` 로그 5개, 매 라운드 `spec.json`과 `output/gemm.c`).
- (xiii) 일부: 코더 로그가 있는 통과 발화 32개의 호출 160번이 12~856 s 걸렸고, 600 s를 넘은 것이 3번이다. 최장은 `20261117T180416Z`다. 잘린 호출은 없다. 잘렸을 때 무엇이 남는지는 nightly 밖이다.
- (xiv) 판단 불가: 코더 로그는 코더의 마지막 글뿐이고 종료 상태는 없다.
- 오너 몫: 잘린 요청의 잔재와 (xiv).

### RA-0015 — 일부 뒷받침
- (xv)·(xvi) 뒷받침: data root commit "Commit the owed files of a run (run.commit)"이 run마다 6개 있고, 작성자 identity가 있다.
- (xvii) 일부: 첫 commit은 round 0 turn 시작 무렵에 `R/instance.json` 하나를 담고, 그 뒤 commit은 라운드를 끝내는 쓰기 뒤마다 하나씩이다. 뒤 turn의 진입 때 부르는 commit은 갚을 파일이 없으면 기록에 남지 않는다.
- 오너 몫: (xvii)의 진입 호출.

### RA-0016 — 일부 뒷받침
- (xix) 일부: evaluator의 결과가 Round-Manager에 닿았다(`eval/verdicts.json`; 라운드 보고가 evaluator의 판정을 옮김). 위임 메시지가 온전했는지는 판단 불가다.
- (xx) 일부(WSL): `correctness.check`가 1~2 s에 끝났다(`ev` `step_started`→`step_ended`의 `time`). ADR-0117 한도의 가장 큰 검사는 nightly 밖이다.
- (xviii) 판단 불가.
- 오너 몫: (xviii), 그리고 (xx)의 큰 검사와 잘린 호출.

### RA-0019 — 일부 뒷받침
- (xxv) 뒷받침: `<base>/<firing id>/data/db/<hw_profile key>/<op_signature key>/case-<run_id>-000N.json`이 N = 1~4로 있다.
- (xxvi) 일부: 사례가 라운드 ≥ 1마다 하나이고, 같은 라운드의 `verdicts.json`·`STATE.json`과 같은 commit에 들어 있다. 실패 뒤 이어 가는 경우는 nightly 밖이다.
- 오너 몫: 실패 경로.

### RA-0020 — 일부 뒷받침
- (xxvii) 뒷받침: `data/db/<hw_profile key>/hw_profile.json`과 `…/op_signature.json`이 round 0 commit에 있다.
- (xxviii) 일부: 첫 turn의 저장만 보인다. 뒤 turn의 호출은 파일을 바꾸지 않아 기록에 없고, 실패 뒤는 nightly 밖이다.
- 오너 몫: (xxviii)의 순서와 실패 경로.

### RA-0021 — 일부 뒷받침
- (xxix) 뒷받침: `R/STATE.json`이 `round` 5, `run_status` `over`다.
- (xxx) 일부: 라운드마다 `STATE.json`이 바뀌고 같은 라운드의 commit이 뒤따른다. 실패 뒤의 동작은 nightly 밖이다.
- 오너 몫: 실패 경로.

### RA-0023 — 뒷받침
- 모든 라운드에 `R/rounds/000N/coder/candidates/01/attempts/01/spec.json`이 있다. round 0 bring-up을 포함해 coder-driver의 `spec.write`가 `dontAsk`에서 거부되지 않았다.
- 오너 몫: 닫는 확인 자체(D22).

### RA-0024 — 일부 뒷받침
- 다음은 뒷받침된다. 신뢰된 적 없는 세션 디렉터리에서 플래그가 효력을 냈다. 사전 승인된 `mcp__hilclaw__` 호출이 prompt 없이 돌았다. `permissionMode` 없는 sub-agent가 목록의 도구를 썼고, `Agent(evaluator)` 위임이 되었다. 근거는 RA-0009 (iii)의 파일과 `run_over`다.
- 다음은 판단 불가다. 목록에 없는 호출이 기다림 없이 거부되는지, 다른 내장 도구가 남지 않는지, 맨 `Read`/`Grep`/`Glob`이 작업 디렉터리 밖을 읽는지, `~/.claude/settings.json`이 작용하지 않는지.
- Windows 명령 스크립트는 nightly 밖이다.
- 오너 몫: 판단 불가 부분과 Windows.

### RA-0025 — 일부 뒷받침
- (xlii)·(xliii) 뒷받침: 856 s짜리 코더 호출(`20261117T180416Z`)을 포함해 coder-driver 위임이 모두 같은 turn에서 보고했다. 세션은 긴 호출 뒤에도 이어져 run이 `run_over`에 이르렀다.
- (xli) 판단 불가: 30분을 넘은 호출이 없다(최장 856 s).
- 오너 몫: (xli).

### RA-0026 — 일부 뒷받침
- (xlv) 뒷받침: round 0의 `ev`가 `correctness_check_sim_v2` → `correctness_check_board_v2` → `board_run_timing_v3` 순서이고, 그 뒤 round 0 commit에 `STATE.json`이 있다.
- (xliv) 일부: `board.run`이 매 라운드 prompt 없이 불렸다. 그 sub-agent가 그 도구만 받았는지는 판단 불가다.
- (xlvi) 일부(WSL): 타이밍 run 호출이 약 1 s에 끝났다. 가장 큰 타이밍 run과 세션이 끝난 뒤의 잔재는 nightly 밖이다.
- 오너 몫: (xliv)의 도구 목록과 (xlvi)의 큰 run.

### RA-0027 — 일부 뒷받침
- 정상으로 끝난 turn 다섯이 모두 commit으로 끝났다(round 0~4 commit, 최신 4발화).
- stop, 진입 단계 끝, 실패한 `round.end`, 실패한 호출 뒤는 nightly 밖이다.
- 오너 몫: 비정상 끝.

### RA-0028 — 일부 뒷받침
- (xlviii) 일부: 빌드 디렉터리를 컨테이너에 주는 것은 된다(검사·타이밍 통과). 그것이 유일한 쓰기 경로인지와 checkout이 보이지 않는지는 판단 불가다.
- (li) 일부(WSL): 컨테이너 시작·제거를 포함한 검사·타이밍 호출이 약 1 s다(`ev` `time`). `--pull never`는 nightly 밖이다.
- (xlix)·(lii) 판단 불가.
- (l)은 nightly 밖(강제 제거 경로)이거나 판단 불가다.
- 오너 몫: 격리 성질 전부와 다른 머신 종류.

### RA-0029 — 일부 뒷받침
- (liv) 일부(WSL만): waiter의 수치가 양수 `memory_bytes`로 기록되었다(RA-0002 (1)). 바닥값과 하네스 몫은 판단 불가다.
- (lv) 뒷받침(WSL): `board_run_timing_v3` 호출 전체가 약 1 s다.
- (liii) 판단 불가.
- 오너 몫: (liii), 그리고 다른 머신 종류의 (liv)·(lv).

### RA-0033 — 일부 뒷받침
- (lxix) 일부: daemon이 응답하는 경우만 보인다. `docker version`이 앞서는 코더 호출(`hilclaw/coder_runtime.py`)이 매번 시작되었다.
- (lxx) 일부: 토큰으로 인증된 코더가 `spec.json`을 읽고 `output/`에 썼다. 컨테이너 안의 clang 빌드·실행은 코더 로그의 글(모델이 쓴 데이터)이 말할 뿐이다. 만료·폐기된 토큰과 Max 요금제 여부는 판단 불가다.
- (lxxii) 일부: 코더가 쓴 파일이 data root로 들어왔다. 소유자·삭제·격리는 판단 불가다.
- (lxxiii) 일부: 정상 반환만 있다.
- (lxxiv) 뒷받침(WSL): 코더 호출이 매번 시작되었다. 설정 파일의 `${HILCLAW_CODER_OAUTH_TOKEN}` 참조가 펼쳐지지 않거나 `HILCLAW_CODER_IMAGE`가 front에 닿지 않으면 호출은 시작되지 않는다(`hilclaw/coder_runtime.py`).
- (lxxi) 판단 불가.
- 오너 몫: (lxxi), 실패·폐기 경로, 다른 머신 종류.

### RA-0037 — 일부 뒷받침
- (lxxx) 뒷받침(WSL): client가 0을 돌려준 빌드의 실행 파일이 시작되었다(검사 `pass`, 타이밍 결과).
- (lxxviii) 일부: 성공한 빌드의 `build-log-*-01.txt`가 모두 비어 있다(최신 4발화 각 15개). 진단이 있을 때의 스트림과 client의 문구는 판단 불가다.
- (lxxix) nightly 밖(강제 제거).
- 오너 몫: (lxxviii)의 진단 경우, (lxxix), 다른 머신 종류.

### RA-0038 — 일부 뒷받침
- (lxxxii) 뒷받침(WSL): 대기자와 타이밍 실행 파일이 같은 user로 시작되었다(`ev` `board_run_timing_v3`의 `intervals`와 `memory_bytes`).
- (lxxxi) 일부: 대기자 실행 파일이 만들어졌다. 두 스트림이 비었는지는 대기자 빌드의 로그를 남기지 않으므로(ADR-0170 결정 2) 판단 불가다.
- 오너 몫: (lxxxi)의 스트림과 다른 머신 종류.

### RA-0039 — 일부 뒷받침
- (xxiv) 일부: 라운드 ≥ 1마다 `decision/hypotheses.json`이 온전한 JSON으로 쓰였다. 가장 큰 레코드는 nightly 밖이다.
- (xxiii) 판단 불가: 도구 목록과 메시지 전달은 기록에 없다.
- 오너 몫: (xxiii)과 큰 레코드.

### RA-0040 — 일부 뒷받침
- (lxxxiv) 뒷받침: `20261210T180422Z` round 1의 보고 "Techniques chosen: `simd_baseline_intrinsics`, then `register_blocking`"이 `R/rounds/0001/…/spec.json`의 `guidance.techniques` id 순서와 같다. 기법이 없는 라운드도 빈 `guidance.techniques`로 이어졌다(같은 발화 round 3, `20261210T100553Z` round 4).
- (lxxxiii) 일부: 카탈로그 항목의 글이 spec에 들어갔다. caller 검사가 main 세션을 거부하는지는 판단 불가다.
- 오너 몫: (lxxxiii)의 거부 쪽.

### RA-0041 — 일부 뒷받침
- (lxxxv) 뒷받침: round 1~4마다 `hypotheses.json`, `spec.json`, `output/`, `ev`(sim → board → timing), `verdicts.json`, 사례, `STATE.json`이 한 commit에 함께 있다.
- (lxxxvi) 일부: 비어 있지 않은 `taken`과 쓰인 판정의 갈래만 보인다.
- 오너 몫: (lxxxvi)의 다른 갈래.

### RA-0042 — 일부 뒷받침
- (lxxxviii) 일부: 공유 data root 시절의 `20261126T180411Z`(main `d1836d48`) round 1~4의 `hypotheses.json` `cases_read`에 앞선 run 23개 × 라운드 4개 = 92개 사례가 들어 있다. 이 수는 공유 data root의 사례 96개에서 이 run 자신의 4개를 뺀 것과 같다. nightly data root가 가진 가장 큰 키 디렉터리다. 2026-12-01 뒤의 발화는 data root가 새것이어서 `cases_read`가 `[]`다.
- (lxxxvii) 판단 불가: 호출의 승인과 caller 검사는 기록에 없다.
- 오너 몫: (lxxxvii), 그리고 이 크기를 넘는 디렉터리.

### RA-0044 — 일부 뒷받침
- (xci) 일부: 다섯 turn의 응답이 모두 `<base>/<firing id>/turn_start.stderr`에 있고, 진입점 표준 출력의 한 줄은 `result.json`의 `line`으로 읽혔다.
- 멈춘 이유(login 만료·사용량 한도·오류)를 말하는 turn은 nightly 밖이다(실패한 turn 없음).
- 오너 몫: 실패한 turn.

### RA-0055 — 일부 뒷받침
- (1) 뒷받침: WSL 2에서 `python -m hilclaw.nightly <base>`가 돌았고, 사전 점검(`prepare`)을 통과했다(통과 33발화).
- (2) 뒷받침: turn 세션이 중첩 세션으로 거부되지 않았다(`turn_start` `run_over`).
- (3) 뒷받침: `R/STATE.json`이 `round` 5, `run_status` `over`다.
- (4) 일부(**모순 포함**): `nightly-failure` 라벨이 만들어졌고(`<base>/routine.log`, 2026-11-09 줄), 소유자 계정이 보고를 쓰고 `nightly-pass` 코멘트를 달고 닫았다(#373, #393). 거른 읽기도 그 보고를 돌려준다. 그러나 `routine.log`에는 `gh`를 찾지 못한 발화(2026-10-30, 11-25)와 이슈를 만들지 못한 발화(11-09; 루틴 명령의 본문·제목 경로)가 있다.
- (5) 뒷받침: 발화 data root 사본의 `.git/config`에 remote가 없다.
- 오너 몫: (4)의 `gh` 가용성.

### RA-0057 — 일부 뒷받침
- (i) 일부(WSL만): 통과한 발화마다 사전 점검의 OpenMP probe(`hilclaw/standin_openmp.py`)를 통과했다. 모든 커널 빌드가 `-fopenmp`를 포함한 플래그로 성공했다(검사 `pass`, 빈 빌드 로그).
- (ii)·(iv) 판단 불가: 기록된 커널 가운데 OpenMP를 쓴 것이 없다(`#pragma omp` 없음; 스레드 커널은 `pthread`).
- (iii)·(v) 판단 불가.
- 오너 몫: Linux·macOS의 (i), (ii)~(v).

## 기록이 말하지 않는 항목 (판단 불가)

| RA | 무엇이 없는가 | 오너에게 남는 것 |
|---|---|---|
| RA-0013 | 만료된 login의 경우가 기록으로 식별되지 않는다. **실패 기록**: `20261109T180358Z`의 `chk`는 `auth_method` `claude.ai`·`exit_status` 0 뒤 `session_failed`이고, 다음 두 실패 발화는 `exit_status` 1(`not_logged_in`)이다. 그 원인이 login 만료인지는 기록에 없다. | 전부 |
| RA-0017 | `hypotheses.read` 호출과 그 결과의 크기가 기록되지 않는다(`verdicts.json`이 같은 가설 id를 쓴 것만 보인다). | 전부 |
| RA-0018 | `checks.read` 호출과 결과가 기록되지 않는다. | 전부 |
| RA-0022 | (xxxi) 코더 로그에 모델 이름이나 `modelUsage`가 없다. (xxxii)는 nightly 밖이다. | 전부 |
| RA-0030 | PreToolUse 호출자 점검 hook의 실행과 입력이 기록되지 않는다. | 전부 |
| RA-0031 | 지출 도구 앞 budget hook의 실행과 입력이 기록되지 않는다. | 전부 |
| RA-0032 | `Stop` hook의 실행이 기록되지 않는다. turn 끝 commit은 있지만 hook에 의한 것인지 Round-Manager 자신의 호출인지 가르지 못한다. | 전부 |
| RA-0043 | `verdicts.read` 호출과 순서가 기록되지 않는다(가설의 `basis`가 앞선 판정을 인용할 뿐이다). | 전부 |

## nightly 밖

| RA | 이유 | 오너에게 남는 것 |
|---|---|---|
| RA-0008 | WSL은 개발 머신에 있다. 항목은 개발 머신과 CI에 없는 시스템(macOS 등)을 묻는다. | 전부 |
| RA-0010 | 사용량 한도에 이른 turn이 없다. | 전부 |
| RA-0034, RA-0035 | 모델 프로그램과 Llama 차원의 generation | 전부 |
| RA-0036 | 도달 불가 daemon, 없는 이미지, 시작 실패, compile·link 실패, `--rm` 실패의 경로 | 전부 |
| RA-0045, RA-0046 | bf16 검증 | 전부 |
| RA-0047, RA-0048, RA-0054 | bf16 `rope`의 표준 입력 행 | 전부 |
| RA-0049, RA-0050, RA-0051 | 모델 실행기의 컨테이너 | 전부 |
| RA-0052, RA-0053 | bf16 타이밍 run | 전부 |
| RA-0056 | 실제 Llama 3.2 1B(nightly는 돌리지 않음, NIGHTLY §1) | 전부 |
| RA-0058 | (i)은 bf16 run이다(fp32에서는 빈 `guidance.techniques`로 이어진 라운드가 있다, RA-0040). (ii)는 generation이다. | 전부 |
| RA-0059 | P2-9는 nightly run을 쓰지 않는다(항목 본문). | 전부 |
| RA-0060 | `prlimit(2)`로 waiter의 한도를 바꾸는 경로 | 전부 |
| RA-0061 ~ RA-0067 | 모델 프로그램, 실제 가중치 파일, transformers reference | 전부 |
| RA-0068 | 드라이버 clone의 `merge_guard` hook(nightly clone에는 가드가 없다, NIGHTLY §1) | 전부 |
| RA-0069, RA-0076, RA-0077 | `virtual_npu` | 전부 |
| RA-0070 | 실제 가중치의 graph program | 전부 |
| RA-0071 | `hilclaw.toolchain_check`는 nightly가 돌리지 않는다. hw_profile의 `toolchain.clang` 줄은 stand-in 이미지에서 읽는 다른 읽기다. `20261127T185311Z`는 그 읽기에서 `prepare/hw_profile`(`UnreadableFactError`)로 실패했다. | 전부 |
| RA-0072, RA-0075, RA-0086, RA-0087 | NVIDIA GPU·`nvcc`·`cuda_gpu` | 전부 |
| RA-0073, RA-0074 | QNN SDK | 전부 |
| RA-0078 | 후보 종류 `compile_settings` | 전부 |
| RA-0079, RA-0080 | given-code run | 전부 |
| RA-0081 ~ RA-0084 | bf16 run의 카탈로그와 검사 | 전부 |
| RA-0085 | timed graph program | 전부 |
| RA-0088 | `hilclaw.llm_eval`과 실제 가중치 | 전부 |
