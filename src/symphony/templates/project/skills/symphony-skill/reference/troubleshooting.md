# 문제 해결

## 1단계 — 사전 점검 실행

```bash
symphony doctor ./WORKFLOW.md
```

첫 실행에서 흔히 발생하는 포트 충돌, `$PATH`의 에이전트 CLI 누락, 기본 복제 URL의 자리표시자 미교체, 쓰기 불가능한 작업공간, 보드 디렉터리 누락을 확인합니다. 모든 검사를 통과하면 0으로 종료합니다.

## 2단계 — 구조화된 로그 읽기

Symphony는 기본적으로 **stderr에만** 기록합니다(`src/symphony/logging.py:48`). 다음 명령으로 로그를 수집합니다.

```bash
mkdir -p log
symphony tui ./WORKFLOW.md 2>> log/symphony.log
tail -F log/symphony.log
```

## 흔한 오류 로그와 해결 방법

| 로그 행 | 의미 | 해결 방법 |
|------------------------------------------|----------------------------------------------------------|-------------------------------------------------------------------------------------|
| `hook_failed hook=after_create rc=128` | 워크트리 생성 또는 복제 실패(예: 저장소가 아닌 경로에서 `git worktree add` 실행, 자리표시자 URL 사용, 다른 위치에서 이미 체크아웃한 브랜치 사용) | `SYMPHONY_WORKFLOW_DIR`가 대상 Git 저장소인지 확인하고 `git -C "$HOST_REPO" worktree list --porcelain`의 출력을 살펴봅니다. 활성 워크트리와 잠긴 워크트리를 보존하고 재시도 전에 전체 훅 진단을 확인합니다. 복제 모드 훅은 설정된 저장소 URL을 수정합니다. 훅이 티켓 프런트매터를 파싱할 때는 아래의 after_create 종료 코드 128 항목에서 YAML 값을 처리하는 awk와 sed의 차이를 참고합니다. |
| `hook_failed hook=after_create rc=1 stderr="rmdir: ... Device or resource busy"`(Windows) | `worktree add` 전에 실행한 `rmdir`가 Windows 파일 인덱서와 경합 | 2026-05-15 이후 빌드로 업데이트합니다. 제공되는 훅은 이제 rmdir을 사용하지 않습니다. `reference/platform-compat.md`를 참고합니다. |
| `hook_failed hook=after_create rc=128 stderr="missing but already registered worktree"` | 이전 시도에서 오래된 워크트리 등록 정보가 남음 | 작업공간을 보존하고, 복사한 설정 스크립트와 정리 훅을 일치하는 Symphony 패키지 버전으로 업데이트합니다. 현재 설정은 기존 메타데이터 정리 및 일반 추가 절차 전에 정확한 대상이 오래된 등록인지 검증합니다. 정리 절차는 잠기지 않은 다른 오래된 등록도 제거할 수 있으며 유효하거나 잠긴 등록은 남습니다. 공유 정션이 연결된 동안에는 직접 삭제로 대체하지 않습니다. |
| `.git/symphony-*` 아래에서 `hook_failed hook=after_create ... Not a directory` | 훅이 `.git/...` 아래에 임시 파일을 쓰려 했으나 연결된 워크트리의 `.git`은 실제 메타데이터 디렉터리를 가리키는 파일인 경우가 많음 | 임시 파일 경로를 `.git/<name>`으로 고정하는 대신 `git rev-parse --git-path <name>`을 사용합니다. |
| `hook_failed hook=after_create rc=127 stderr="python3.11: command not found"` | 훅에 설치되지 않은 Python 버전이 고정되어 있음 | 일치하는 소스 리비전의 설정 스크립트로 교체합니다. 가상 환경에 사용할 실행 파일은 `python3.12/3.13/3.11/python3/python` 순서로 확인합니다. 정리 단계에서는 별도로 Symphony가 전달한 인터프리터를 사용합니다. |
| `worker_exit reason=error error="module 'os' has no attribute 'WIFEXITED'"`(Windows) | `_shell.safe_proc_wait`가 POSIX 전용 `os.WIF*`를 호출함 | 2026-05-15 이후 Symphony 빌드로 업데이트합니다. 이제 Windows에서 `safe_proc_wait`는 `proc.wait()`에 위임합니다. |
| `worker_exit reason=error` | 워커가 비정상 종료됨 | 원인은 직전의 `hook_failed` 이벤트나 백엔드 stderr에서 확인합니다. |
| `outcome=turn_error` | 턴이 오류로 끝남(시간 초과, 에이전트 비정상 종료, 도구 실패) | 백엔드 stderr를 확인합니다. 시간 초과라면 `<kind>.turn_timeout_ms`를 늘립니다. |
| `hook_timeout` | 훅 실행 시간이 한도를 초과함 | 훅 실행 시간을 줄이거나 실행을 가로막는 명령을 제거합니다. |
| `hook_after_run_skipped_missing_cwd` | `after_run` 실행 전에 작업공간이 삭제됨 | INFO 수준입니다. 보통 에이전트나 훅이 자체 작업공간을 삭제했다는 뜻입니다. 정상이며 `after_run`에 의존할 때만 확인합니다. |
| `reconcile_skip_active_worker` | 상태 조정 중 종료 상태를 발견했으나 워커가 여전히 이벤트를 보냄. 워커가 정상 종료할 수 있도록 `last_event_age_s` < 10초 동안 유예 | 정보성 로그입니다. 이전에는 경합으로 `agent_turn_completed`가 누락되고 정리 도중에 작업공간이 삭제되었으며, 이 유예가 이를 방지합니다. |
| `agent_compaction phase=start/end` | Pi 백엔드가 컨텍스트 압축을 실행함(`/compact` 또는 모델의 컨텍스트 한도에 가까워져 자동 실행) | 정보성 로그입니다. 다음 턴에서 토큰 수가 갑자기 감소했다면 이 이벤트로 설명할 수 있습니다. |
| `agent_internal_retry phase=start/end` | Pi 백엔드가 일시적 오류 때문에 상위 LLM 호출을 내부에서 재시도함 | 정보성 로그이며 복구 가능합니다. `final_error`가 설정되면 결국 턴이 실패한 것입니다. |
| `empty_response_loop consecutive_empty_turns=N`과 함께 매 턴 `input_tokens=0`, `output_tokens=0` | 백엔드 CLI 출력 스키마가 바뀌어(흔히 opencode 또는 gemini 업그레이드 이후) Symphony가 텍스트와 토큰을 파싱하지 못하고 모든 턴을 빈 것으로 판단함 | 아래의 백엔드 CLI 업데이트 후 응답 파싱 실패 항목을 참고해 백엔드 추출 로직을 수정합니다. 임계값을 높이면 안 됩니다. |
| 비어 있지 않은 턴 이후 `worker_exit reason=issue_state_refresh_failed` | 워커는 완료했으나 Symphony가 티켓 상태를 다시 읽지 못함. 파일 트래커에서 프런트매터 구문이 잘못되면 보드에서 티켓이 사라질 수 있음 | `symphony board ls --workflow ./WORKFLOW.md`를 실행하고, 티켓의 YAML 프런트매터를 확인해 들여쓰기나 키 구문을 수정합니다. v0.9.3은 흔히 발생하는 최상위 키 `  updated_at:` 들여쓰기 오류를 읽을 때 자동으로 복구합니다. |
| `workspace kanban points to <other-project>/kanban`을 동반한 `hook before_run exited 42` | 재사용한 작업공간 경로가 같은 티켓 ID를 가진 다른 Symphony 보드에 속하여 호스트 보드 링크가 잘못된 프로젝트를 가리킴 | `~/symphony_workspaces/<project>`처럼 프로젝트별 `workspace.root`를 사용한 뒤 재개합니다. 다른 프로젝트의 워크트리는 보존합니다. 폐기가 필요하면 해당 프로젝트의 운영자가 검증된 정리 절차를 따릅니다. |
| 시작 시 `OSError [Errno 48]` | 사용 중인 포트 | `lsof -ti :9999 \| xargs -r kill` |
| `workflow_path_missing` | 전달한 경로에 `WORKFLOW.md`가 없음 | 경로를 명시적으로 전달합니다. 기본값은 `./WORKFLOW.md`입니다. |
| `dispatch_validation_failed` | 선택한 `agent.kind`의 설정이 유효하지 않음 | `WORKFLOW.md`에서 대응하는 `<kind>:` 블록의 명령과 타임아웃 설정을 확인합니다. |
| TUI가 오류 메시지 없이 즉시 종료됨 | 비대화형 셸에서 실행되어 TTY가 없음 | 실제 터미널에서 실행하거나 `--port 9999` 헤드리스 모드를 사용합니다. |
| Review가 `kanban/`이나 `prompt/` 같은 호스트 기반 루트에서 대량 삭제 또는 `120000` 심볼릭 링크 항목을 보고함 | 티켓 브랜치가 실제 코드 변경 대신 호스트가 소유하는 작업공간 구성 요소를 기록함 | 서비스를 중지하고 문제가 생긴 `symphony/<ID>` 브랜치를 트리가 정상인 마지막 커밋으로 되돌립니다. 파일 워크플로 훅에서 호스트 심볼릭 링크 루트를 Git에 노출하지 않도록 한 후 다시 시작합니다. |

## 3단계 — 런타임 상태 확인

문제를 진단할 때는 JSON 스냅샷을 기준으로 삼습니다.

```bash
curl -s http://127.0.0.1:9999/api/v1/state | jq '.workers'
curl -s http://127.0.0.1:9999/api/v1/<ID>  | jq
```

다음 필드를 확인할 수 있습니다.
- `.running[]` — 현재 실행 중인 워커와 last_event, tokens, turn_count
- `.retrying[]` — 재시도 대기열의 티켓과 각각의 마지막 오류
- `.counts` — 헤더에 표시되는 요약 개수
- 티켓별 `.recent_events[]` — 타임스탬프가 포함된 이벤트 스트림

## 자주 발생하는 개별 문제

### TUI가 시작되지만 화면이 비어 있음

tmux나 screen 같은 멀티플렉서에서 실행했는지 확인합니다. `rich`가 색상 지원 여부를
잘못 감지하는 경우가 있습니다. `TERM=xterm-256color`
`COLORTERM=truecolor symphony tui ./WORKFLOW.md`를 시도합니다.

### 워커가 계속 재시도함

`max_turns`에 도달하면 오케스트레이터가 워커를 재시도 대상으로 표시합니다.
재시도 대기열은 `agent.max_retry_backoff_ms`를 상한으로 하는 지수 백오프를 사용합니다.
에이전트 CLI 고장처럼 근본 문제를 해결할 수 없다면 `mv` 명령으로 티켓을 `Blocked`로
옮겨 반복을 멈춥니다.

### 작업공간 심볼릭 링크 때문에 Review가 반복해서 이전 단계로 돌아감

검토자는 현재 작업공간의 코드를 확인해야 합니다. `git diff`는 전체 변경을 살펴보는 데 참고합니다.
`kanban/` 또는 `prompt/` 같은 호스트 기반 루트의 전체 트리 삭제나 모드 `120000`인
심볼릭 링크 항목이 표시되면 작업공간 브랜치에 Symphony의 작업공간 구성 요소가 잘못 기록된 것입니다.
일반적으로 `docs/`는 실제 브랜치 로컬 트리여야 합니다. 이 경로가 심볼릭 링크 루트로
표시된다면 워크플로가 호스트에 링크되는 기존 문서 설정을 사용 중이므로 Review를 계속하기 전에
해당 설정을 재검토해야 합니다.

근본 원인은 다음과 같습니다.
- 파일 보드의 `after_create`가 호스트 보드와 프롬프트 루트를 작업공간에 링크했지만 추적 파일을
  `skip-worktree`로 표시하거나 링크 루트를 이 워크트리의 `info/exclude`에 추가하지 않았습니다.
- `after_run`이 별도 경로 제외 없이 `git add -A`를 사용해 작업공간 구성용 루트를 스테이징했습니다.
- `after_create`가 다시 실행되지 않아 재사용된 작업공간에 오래된 실제 디렉터리나
  심볼릭 링크가 남았습니다.

다음 절차로 복구합니다.
1. 해당 보드의 오케스트레이터를 중지합니다.
2. 해당 루트가 실제 트리였던 마지막 정상 커밋을 찾습니다.
   `git -C <workspace> ls-tree <sha> kanban prompt`의 출력에 `040000 tree`가 표시되어야 합니다.
   `120000 blob`이 표시되면 해당 루트는 심볼릭 링크입니다.
3. 티켓 작업공간에서 필요한 경우 해당 경로의 skip-worktree 설정을 해제하고
   문제가 있는 링크 항목을 제거한 다음 정상 커밋으로 하드 리셋합니다.
4. `WORKFLOW.md`를 수정합니다.
   - 호스트 심볼릭 링크나 정션에 의존하는 파일 보드 워크플로에는 `workspace.reuse_policy: refresh`를 적용합니다.
   - `after_create`에서 임시 파일에 `git rev-parse --git-path`를 사용합니다. 호스트 기반 루트 아래의
     추적 파일을 `skip-worktree`로 표시하고 루트를 `info/exclude`에 추가한 다음 링크를 다시 생성합니다.
   - `before_run`에서 루트가 여전히 `$SYMPHONY_WORKFLOW_DIR`를 가리키는지 검증합니다.
   - `after_run`에서 해당 루트를 `git add -A`의 대상에서 제외합니다.
5. `symphony doctor ./WORKFLOW.md`를 실행한 뒤 서비스를 다시 시작합니다.

이후 재사용한 작업공간은 할당되기 전에 호스트 링크를 갱신하고, 에이전트의 카드 수정 사항은
계속 호스트 보드에 반영됩니다. 문서는 브랜치에서 검토할 수 있는 산출물로 유지되고 Review는
작업공간 구성 요소를 코드 변경으로 간주하지 않습니다.

### 카드가 `Done`에 있지만 작업공간이 남아 있음

Done 표시만으로는 전달을 확인할 수 없습니다. 서비스 로그, 호스트 브랜치,
`git worktree list --porcelain`의 출력을 확인합니다. 작업공간에 전달되지 않은 작업이나
실패한 정리의 흔적, 또는 검사를 위해 의도적으로 보존한 데이터가 있을 수 있습니다.
전달을 확인할 때까지 작업공간을 보존합니다.

기본 워크트리 생명주기를 사용하는 경우 복사한 설정 훅과 정리 훅을 해당 패키지와 함께
갱신하고 보고된 오류를 해결한 뒤 Doctor를 실행합니다. 관리형 서비스가 검증 절차를 갖춘
기존 정리 작업을 재시도하도록 두세요. 이 절차는 Git에서 작업공간을 제거하기 전에 공유 링크를
분리하고 기능 브랜치를 보존합니다. 공유 보드 정션이 있는 작업공간에는 직접 재귀 삭제를
사용하면 안 됩니다. 사용자 지정 복제 훅에는 자체 검토를 거친 정리 절차가 필요합니다.
기본 헬퍼는 다른 프로젝트의 경로나 등록되지 않은 경로를 거부합니다.

### 브랜치는 있지만 새 커밋이 없이 에이전트의 작업이 사라짐

이 경우 `git log symphony/<ID>`에 기준 커밋만 표시되고 워크트리가 사라져 병합할 내용이 없습니다. 거의 항상 다음 중 하나가 원인입니다.

1. **`before_run: git reset --hard origin/<base>`**는 에이전트가 이전 턴에서 작업한 내용을 지웁니다.
   `before_run`에서 `reset --hard`를 제거하고 `git fetch`만 실행합니다. 제공되는 예제도 이 규칙을 따릅니다.
2. **턴별 amend 훅이 없거나 `after_run`에서 제거됨**. 이 훅이 없으면 실행 중간의 작업이
   커밋되지 않으므로 오케스트레이터가 종료 정리를 하기 전에 강제 종료되면 작업을 모두 잃습니다.
   `WORKFLOW.example.md`의 커밋 또는 amend 구문을 복원합니다.
3. **`auto_commit_on_done: false`가 설정되어 있고 에이전트가 Done 이외의 종료 상태(Cancelled, Blocked)로 전환함**.
   에이전트에 커밋할 기회가 없었고 오케스트레이터 또한 커밋하지 않도록 설정된 경우입니다.
   `auto_commit_on_done: true`(기본값)로 전환하거나 `before_remove`에서 직접 커밋합니다.
4. **호스트 저장소의 pre-commit 훅이 자동 커밋을 거부함**. `log/symphony.log`에서
   훅의 stderr가 포함된 `auto_commit_failed`를 확인합니다. 훅이 보고한 위반 사항을 해결하거나
   작업공간이 정리되기 전에 복사본에서 수동으로 커밋합니다.
5. **`auto_commit_on_done`의 적용 범위 확대 전 Symphony 버전 사용**. 이전 빌드는
   `state == "Done"`일 때만 자동 커밋하여 다른 종료 상태에 도달하면 작업을 잃었습니다. 업그레이드합니다.

이미 사라진 작업을 복구하려면 `git fsck --no-reflog --lost-found`로 참조가 끊긴 커밋을 나열합니다.
커밋 제목에 티켓 ID가 있으면 `git branch recover-<ID> <sha>`를 실행합니다. `symphony/<ID>`가
여전히 `wip: turn …` 커밋을 가리키면 턴별 amend가 남은 것이므로, 그 브랜치를 체크아웃한 상태에서
`git -C <host> commit --amend -m "<ID>: <title>"`을 실행해 제목만 바꿉니다.
에이전트가 한 번도 커밋하지 않았다면 객체 데이터베이스에 관련 객체가 없어 복구할 수 없습니다.

### 두 TUI 세션에서 서로 다른 상태가 표시됨

두 세션은 같은 오케스트레이터 인스턴스를 통해 JSON 스냅샷을 읽습니다. *한 보드에는 한 번에
하나의 오케스트레이터 프로세스만 실행할 수 있습니다*. 새 프로세스를 시작하기 전에 기존 프로세스를
중지합니다. 두 프로세스를 동시에 실행하면 훅 잠금을 두고 경합합니다.

### 재시도할 때마다 after_create가 같은 오류를 내며 128로 종료됨

훅이 티켓 프런트매터를 파싱해 복제 URL을 구하는 경우, 가장 흔한 원인은 모든 콜론에서
값을 나누는 필드 구분자 `awk -F':'` 사용입니다. `repo: https://github.com/owner/repo.git`
같은 값을 처리하면 `$2 = "https"`가 되므로 `git clone`이 종료 코드 128로 거부합니다.
파싱 결과는 항상 같으므로 재시도해도 같은 오류가 납니다.

```bash
# Wrong — splits on every colon:
REPO=$(awk -F': *' '/^repo:/ {print $2; exit}' "$TICKET")

# Right — captures everything after the first `: `:
REPO=$(sed -n 's/^repo: *\(.*\)$/\1/p' "$TICKET" | head -1 | tr -d '\r"')
```

CRLF, 절대 경로, `set -e` 등 관련 주의 사항 전체는 `reference/workflow-config.md`의 훅 작성 규칙에 나와 있습니다.

### Linear 트래커의 티켓이 표시되지 않음

- `LINEAR_API_KEY`가 설정되어 있는지 확인합니다.
- `tracker.project_slug`가 Linear 프로젝트 URL의 슬러그와 일치하는지 확인합니다.
- Linear API의 요청 한도에 도달했는지 확인합니다. 상위 서비스의 헤더 정보가
  `/api/v1/state`의 `rate_limits`에 표시됩니다.

### Pi 또는 Claude 백엔드에서 턴이 실패했으나 원인이 명확하지 않음

관측성 패치 이후 `agent_turn_failed`와 `worker_exit reason=turn_error`의 `stderr_tail` 필드에는
백엔드 CLI의 stderr 마지막 20줄이 담깁니다. 인증, 네트워크, 요청 한도, 모델 오류처럼 실제 실패한
원인은 이 필드에서 확인할 수 있습니다. 구조화된 로그에서 다음과 같이 검색합니다.

```bash
grep agent_turn_failed log/symphony.log | jq -R 'fromjson?'  # if you log JSON
grep -A1 agent_turn_failed log/symphony.log                   # plain k=v
```

`reason` 필드에도 사람이 읽을 수 있는 실패 메시지에 stderr 내용을 이어 붙이므로
`tail -F log/symphony.log`만으로도 같은 줄에서 확인할 수 있습니다.

### Pi 백엔드에서 첫 턴이 즉시 실패하고 원인을 알려 주는 오류가 없음

가장 흔한 원인은 `~/.pi/agent/auth.json`이 없거나 오래된 것입니다. 이 경우 `pi --mode json`은
이벤트를 내보내기 전에 종료하며 Symphony는 일반적인 `turn_error`로 표시합니다.
재시도 결과도 동일합니다.

```bash
symphony doctor ./WORKFLOW.md             # WARNs when the auth file is absent
ls -la ~/.pi/agent/auth.json              # confirm presence + recency
pi                                        # then `/login` to refresh OAuth credentials
```

캐시된 자격 증명은 Symphony가 생성하는 모든 하위 프로세스에 자동으로 상속되므로
`WORKFLOW.md`나 `pi:` 블록에 `PI_API_KEY` 또는 다른 제공업체의 환경 변수를
넣을 필요가 없습니다.

### Pi 백엔드에서 에이전트가 N초 동안 응답이 없고 로그에 이벤트가 없음

TUI는 마지막 이벤트 발생 시점이 30초를 넘은 실행 중 카드에 노란색 `silent Ns` 배지를 표시해
멈춤 상태를 화면에서 바로 확인할 수 있게 합니다. 헤드리스 실행에서는 다음과 같이 검색합니다.

```bash
grep agent_session_started log/symphony.log     # session id minted
grep agent_turn_completed log/symphony.log      # turn finished
```

`agent_session_started` 이후 5분 이상 `agent_turn_completed`가 없다면 Pi가 오랜 시간이 걸리는
도구 호출에서 멈춰 있을 수 있습니다. 예를 들어 느린 fetch나 에이전트가 시작한 하위 프로세스가
stdin을 기다리는 상황입니다. 턴당 제한은 `pi.turn_timeout_ms`이며 기본값은 약 1시간입니다.
멈춘 턴이 오래 대기하지 않고 빠르게 실패해 재시도되도록 하려면 이 값을 낮춥니다.

```yaml
pi:
  command: 'pi --mode json -p ""'
  resume_across_turns: true
  turn_timeout_ms: 600000        # 10 min instead of the default 1h
```

### 같은 작업에서 Pi 백엔드의 토큰 합계가 Claude보다 2~4배 높게 보임

정상적인 동작입니다. Pi는 한 턴 내에서 어시스턴트 메시지마다 LLM API를 한 번 호출하고,
각 호출의 프롬프트에 다시 비용을 부과합니다. 캐시 읽기에는 할인된 비용을 부과합니다.
시스템 프롬프트가 3만 토큰이고 한 턴에 4번 호출하면 약 12만 `input_tokens`로 보고됩니다.
Claude는 `result` 이벤트에서 턴 단위로 집계하므로 같은 작업이 약 3만 토큰으로 보고됩니다.
두 수치 모두 각자의 집계 단위에 따른 정확한 값입니다. 다음 JSON 진단 명령으로 확인합니다.

```bash
echo "<prompt>" | pi --mode json -p "" 2>/dev/null \
  | jq -c 'select(.type=="message_end") | .message.usage'
# one usage block per LLM call
```

### 백엔드 CLI 업데이트 후 응답 파싱이 실패해 작업을 수행한 티켓이 `empty_response_loop`로 Blocked에 들어감

이 문제는 업데이트된 에이전트 CLI(opencode, gemini 등)가 `--format json` 출력 구조를 바꾸고,
Symphony 백엔드 파서가 이전 구조를 기대하여 아무 내용도 추출하지 못하면서 발생합니다.
티켓에서 커밋하거나 파일을 편집하는 등 실제 작업은 계속 진행되지만, Symphony는 각 턴이 비어
있다고 판단하여 G2의 빈 응답 반복 방지 로직이 3턴 뒤 티켓을 차단합니다.

`agent_turn_completed` 로그에 빈 `last_message=`와 함께 **모든 턴에서 `input_tokens=0` 및
`output_tokens=0`**이 표시됩니다. 프롬프트에 수천 토큰이 들어 있으므로 실제 입력 토큰 수가
0일 수는 없습니다. 0은 파서가 사용량을 전혀 찾지 못했음을 뜻합니다. 응답 텍스트도 거의 확실히
찾지 못했으며, 이에 따라 `current_turn_message`가 비어 G2가 작동합니다.

다음 단계로 2분 안에 진단할 수 있습니다.

```bash
grep -a agent_turn_completed log/symphony.log | tail -5
# input_tokens=0 AND output_tokens=0 every turn = parser mismatch (smoking gun)

# Capture the CLI's REAL output schema. Use the exact command from WORKFLOW.md's
# <kind>: block. opencode buffers all stdout until the turn ends, so give it time:
cd "$(mktemp -d)"
timeout 600 opencode run --format json "reply with the word DONE" | head -c 2000
# See where the assistant text and token usage actually live in the JSON.
```

이후 `src/symphony/backends/<kind>.py`의 백엔드 추출 로직과 비교합니다. 텍스트는
`_response_from_events` 및 `_extract_text`에서, 토큰은 `_update_usage_from_events` 및
`_usage_dicts`에서 추출합니다. 최신 opencode(>= 1.x)는
`{"type":"text","sessionID":...,"part":{"type":"text","text":...}}` 형태의 JSONL 프레임을 전송하고
`step_finish.part.tokens`에서 토큰을 보고합니다. 그 안에는 중첩된 `cache.read`와 `cache.write`도
포함됩니다. 최상위 키만 검색하는 이전 방식으로는 두 중첩 경로를 찾지 못합니다. v0.9.3부터
`_text_from_event`가 `type=="text"`인 프레임에서 `part.text`를 읽고, `_usage_dicts`는
토큰 집계를 위해 사용량이 들어 있는 `part` 및 `info` 내부를 탐색합니다.

백엔드의 텍스트 및 사용량 추출 로직을 확장해 새 스키마를 처리합니다.
`EMPTY_TURN_LOOP_THRESHOLD`를 높이면 잘못된 차단이 늦어질 뿐이며 모든 백엔드의
실제 빈 응답 반복 감지가 약해집니다. 해당 임계값을 높이지 않습니다.

백엔드의 `EVENT_TURN_COMPLETED` 페이로드에는 미리보기 키(`message`) 아래 응답이 있어야
G2 방지 로직과 TUI 미리보기에서 모두 확인할 수 있습니다. 백엔드가 내부 키(`result` 또는
`response`) 아래에만 텍스트를 반환하면 빈 턴으로 해석됩니다.
`docs/dispatch-stability/G2-empty-response-loop.md`를 참고합니다.
