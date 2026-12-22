# 운영

프로젝트, 티켓, 오케스트레이터를 관리하는 일상적인 명령입니다.

## 프로젝트와 허브

`oh-my-symphony` 소스 체크아웃에서는 프로젝트 워크플로를 실행하면 안 됩니다. Doctor와 런타임은 연결된 워크트리까지 포함해 이 원본 Git 저장소를 보호합니다. 초기 설정을 갖춘 별도의 형제 저장소를 만들거나 기존 프로젝트를 등록합니다.

```bash
symphony project create "My App" --path ../my-app
symphony project add /path/to/existing-repo --name "Existing App"
symphony project list
symphony project start my-app
symphony hub
```

허브는 제어 영역이며, 각 카드는 해당 프로젝트의 독립 서비스를 엽니다.
허브에는 프로젝트 추가 및 가져오기 양식과 프로젝트 카드가 있고, 각 프로젝트 보드에는
**Manage projects**와 프로젝트 선택기가 있습니다. 두 화면 모두 원본 저장소와 워크플로,
보드 경로를 표시합니다. 경로가 없으면 디렉터리를 만들어 Git 저장소로 초기화하고,
Git을 사용하지 않는 기존 디렉터리는 그 자리에서 초기화합니다. 기존 Git 저장소는
그대로 사용합니다. 누락된 Symphony 파일만 추가하며 관련 없는 변경 사항은 스테이징하지 않습니다.

프로젝트를 전환하면 필요에 따라 대상 서비스를 시작하고 해당 화면으로 이동합니다.
기존 워커의 대상을 바꾸거나 워커를 중지하지 않습니다. 각 서비스는 자체 `WORKFLOW.md`,
보드, Git 저장소, 프로젝트별 작업공간, Product Preview를 계속 관리합니다. 허브는
소스 체크아웃 한 곳에서 여러 프로젝트를 처리하지 않습니다.

Git을 사용하지 않는 기존 디렉터리에서 Symphony는 자신이 새로 추가한 운영자 파일만
커밋합니다. 할당하기 전에 기존 제품 파일을 검토하고 커밋하세요. Git 워크트리에는
추적되지 않은 파일이 포함되지 않습니다.

## 티켓(파일 기반 트래커)

### 보드 초기화

```bash
symphony board init ./kanban
```

`kanban/`과 샘플 `DEMO-001.md`를 생성합니다. 멱등성을 보장하므로 다시 실행해도 안전합니다.

### 티켓 추가

```bash
symphony board new TASK-1 "Fix flaky pagination test" \
  --priority 2 \
  --labels backend,test \
  --agent-kind claude \
  --description "tests/test_pagination.py::test_cursor_advance is flaky on CI."

# Structured creation: dependencies, request grouping, body from file/stdin.
symphony board new TASK-2 "Add regression test" \
  --blocked-by TASK-1 \
  --request REQ-1 \
  --label test --label ci \
  --description-file ./spec.md      # or `-` to read stdin
```

식별자는 `^[A-Za-z][A-Za-z0-9_-]{0,63}$` 형식이어야 합니다(예: `TASK-1`, `BUG-007`,
`PROD-2026-05-09`). 슬래시, 역슬래시, 공백 또는 `..`이 들어 있으면 보드 루트 밖으로
벗어나기 전에 거부됩니다. 관례상 `<PREFIX>-<NUMBER>`를 사용하며 이 형식은 강제하지 않습니다.
파일은 `kanban/<ID>.md`에 생성됩니다. `--agent-kind`를 생략하면 `WORKFLOW.md`의
전역 설정인 `agent.kind`를 사용합니다. 다른 백엔드가 필요한 티켓에만 이 옵션을 지정하세요.

`new`는 쓰기 전에 ID가 유효하고 고유한지, 상태가 `tracker.active_states` 또는
`terminal_states`에 있는지, 각 `--blocked-by` 대상이 보드에 존재하는지, 추가된
연결로 인해 의존성 그래프에 순환이 생기는지 검사합니다. 조건을 위반하면 순환 경로를
출력하고 0이 아닌 코드로 종료합니다. 웹 API의 티켓 생성 및 수정 엔드포인트에도 같은 규칙을 적용합니다.

### 티켓 수정

티켓 프런트매터를 직접 편집하면 순환 검사를 건너뛰게 되므로 아래 명령을 사용합니다.

```bash
symphony board update TASK-2 --add-blocked-by BUG-7   # keep existing blockers
symphony board update TASK-2 --blocked-by TASK-1      # replace the list
symphony board update BUILD-1 --state Build           # reopen a slice
symphony board update TASK-2 --request REQ-2
```

할당받은 워커는 확인된 CLI 경로를 `$SYMPHONY_CLI`로 전달받습니다. 프롬프트는
`${SYMPHONY_CLI:-symphony} board ...`를 호출하므로 가상 환경에 설치된 CLI가 워커의
PATH에 없어도 동작합니다. `symphony doctor`는 이를 `board.cli`로 표시합니다.

여러 티켓을 만들 때는 작업 목록 순서에 맞춰 `TASK-001`, `TASK-002`, `TASK-003`
순서로 ID를 할당합니다. Symphony는 우선순위나 업데이트 시간처럼 바뀔 수 있는 필드보다
고정된 숫자 접미사를 할당 순서의 첫 기준으로 사용합니다. 기존 접두사에 이어서 추가할
때는 먼저 보드 목록을 조회하거나 내용을 확인하고, 가장 큰 기존 접미사 다음 번호부터
같은 순서로 파일을 생성합니다. 사람이 보는 순서와 셸의 정렬 결과가 Symphony와 같도록
앞에 0을 붙여 자릿수를 일관되게 맞춥니다.

### 티켓 목록 조회

```bash
symphony board ls                       # everything
symphony board ls --state Todo          # one column
symphony board ls --state "In Progress" # quote multi-word states
```

### 티켓 상세 조회

```bash
symphony board show TASK-1
```

### 의존성 방향 비순환 그래프 조회

```bash
symphony board graph                 # topological, indented
symphony board graph --request REQ-1 # only one request group
```

### 티켓 수동 이동

```bash
symphony board mv TASK-1 Blocked
```

일반적으로 에이전트가 직접 티켓 상태를 전환합니다. 진행이 막힌 경우에만 이 명령을 사용합니다.

### 채팅에서 요청 의도 승인

웹 **Chat** 페이지에 입력한 소프트웨어 요청은 의도 카드로 표시됩니다. 운영자가 같은 브라우저에서
버튼을 누르거나 `approve` 또는 `approve <slug>`만 입력해 한 번 승인하면, 서버가
`request: <slug>`를 포함한 요청 티켓을 등록하고 `.sdlc/work/<slug>/intent.md`를 작성합니다.

```bash
# Same call the Approve button makes; the confirmation header is the
# browser-held capability created when the session started.
curl -X POST "http://127.0.0.1:9999/api/v1/chat/sessions/<session>/intent/<action_id>/approve" \
  -H "X-Symphony-Chat-Confirmation: <token>" -H "Content-Type: application/json" -d '{}'
```

deep 프리셋 보드는 `Intake`에서 티켓을 받고, 기본 보드는 첫 번째 활성 상태에서 받습니다.
제안은 30분 후 만료되며 일반 답변을 보내면 대체됩니다. 새 애플리케이션을 만들려면 편집 모드에서
요청하세요. 에이전트가 `preset: deep`을 적용한 별도 프로젝트를 제안합니다.

## 오케스트레이터 실행

### 관리형 서비스(일반 헤드리스 모드)

```bash
symphony service start ./WORKFLOW.md --port 9999
symphony service status ./WORKFLOW.md
symphony service restart ./WORKFLOW.md
symphony service stop ./WORKFLOW.md
```

**오케스트레이터를 열려면 `--port`로 지정한 웹 앱(기본값 9999)을 엽니다.**
오케스트레이터는 `http://127.0.0.1:<--port>/`(기본값 `9999`)에서 내장 관리 웹 앱 전체를
제공하며, `/api/v1/` 아래에서는 JSON API를 제공합니다. 이 앱이 유일한 보드이며 별도의
보드 뷰어 프로세스나 `--viewer-port` 옵션은 없습니다. 운영자가 오케스트레이터를 열라고
하면 서비스의 `--port`를 엽니다.

```bash
open http://127.0.0.1:9999/        # macOS
xdg-open http://127.0.0.1:9999/    # Linux
start http://127.0.0.1:9999/       # Windows
```

일반 헤드리스 운영에는 `symphony service ...`를 사용합니다. 이 명령은 워크플로별 실행 상태를
`.symphony/run/` 아래의 파일에 기록합니다. 같은 `WORKFLOW.md`를 다른 포트에서 두 번째로
시작하려는 요청을 거부해 여러 오케스트레이터가 같은 보드의 티켓을 중복으로 할당하는 일을 방지합니다.

관리 UI에서 실행 중인 카드에는 Pause / Resume 버튼이 표시되고 헤더의 새로고침 버튼은
오케스트레이터의 폴링과 상태 조정(`poll + reconcile`)을 실행합니다. 로컬 Git 브랜치 선택기는
`agent.feature_base_branch`와 `agent.auto_merge_target_branch`를 제어합니다. 설정 페이지에서는
레인 프리셋(기본 4개 레인 ↔ deep 8개 레인)을 전환할 수 있습니다. Chat 페이지는 소프트웨어
요청을 의도 카드로 바꾸고, 한 번 승인하면 검증된 요청 티켓으로 등록합니다.

### TUI 모드(대화형)

```bash
symphony tui ./WORKFLOW.md
```

**TTY가 필요합니다.** 백그라운드 프로세스와 스크립트에서는 TUI를 렌더링할 수 없어
프로세스가 메시지 없이 종료됩니다. 에이전트가 비대화형 셸에서 사용자를 위해 Symphony를
시작하려면 아래 헤드리스 모드를 사용합니다.

### 헤드리스(TUI 없이 실행)

```bash
symphony ./WORKFLOW.md                  # progress mirror auto-on
symphony ./WORKFLOW.md --no-progress-md # disable the WORKFLOW-PROGRESS.md file
```

실시간 `WORKFLOW-PROGRESS.md`는 매 틱과 상태가 변경될 때마다 워크플로 파일 옆에 다시
생성됩니다. TTY 없이 진행 상황을 보려면 편집기에서 이 파일을 엽니다. 현재 칸반 보드의
상태별 내역과 최근 `progress.max_transitions`개(기본값 20)의 상태 변경이 포함되어 있습니다.

위치와 제한을 재정의하려면 `WORKFLOW.md`의 프런트매터를 사용합니다.

```yaml
progress:
  enabled: true                # default true; CLI --no-progress-md wins
  path: docs/STATUS.md         # default: WORKFLOW-PROGRESS.md beside WORKFLOW.md
  max_transitions: 20
```

일회성 경로 재정의에는 CLI 옵션 `--progress-md-path docs/STATUS.md`를 사용합니다.

### 헤드리스와 JSON API

```bash
symphony ./WORKFLOW.md --port 9999
curl -s http://127.0.0.1:9999/api/v1/state | jq
curl -s http://127.0.0.1:9999/api/v1/TASK-1 | jq
curl -s -X POST -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:9999/api/v1/refresh   # force a poll tick (mutations need JSON, even empty)
```

API 엔드포인트는 다음과 같습니다.

| 메서드 | 경로 | 용도 |
|--------|----------------------------|----------------------------------------------|
| GET    | `/api/v1/state`            | 실행 중인 항목, 재시도 중인 항목, 합계, 한도 스냅샷 |
| GET    | `/api/v1/<identifier>`     | 티켓 상세 정보(404일 때 구조화된 오류 반환) |
| POST   | `/api/v1/refresh`          | 중복 요청을 합쳐 폴링과 상태 조정 실행 |

### 응답하지 않는 서버 중지

```bash
lsof -ti :9999 | xargs -r kill        # SIGTERM (graceful)
lsof -ti :9999 | xargs -r kill -9     # only if SIGTERM doesn't take
```

### 로그

Symphony는 기본적으로 **stderr에만** 구조화된 로그를 기록합니다(`src/symphony/logging.py:48`).
로그를 보관하려면 다음을 실행합니다.

```bash
mkdir -p log
symphony tui ./WORKFLOW.md 2>> log/symphony.log
# or, headless with tee for live tail:
symphony ./WORKFLOW.md --port 9999 2>&1 | tee -a log/symphony.log
```

## 에이전트 CLI 설치 없이 시연

`src/symphony/mock_codex.py`에는 codex 백엔드가 구동할 수 있는 JSON-RPC 모의 구현이
포함되어 있습니다. `$PATH`에 `codex`, `claude`, `gemini`가 없어도 이를 사용해
시연하거나 스모크 테스트를 할 수 있습니다.

```yaml
agent:
  kind: codex
codex:
  command: python -m symphony.mock_codex
```

조정 가능한 환경 변수는 다음과 같습니다.

| 변수 | 기본값 | 효과 |
|-------------------------------------|---------|---------------------------------|
| `SYMPHONY_MOCK_TURN_SECONDS`        | 12      | 전체 턴 소요 시간 |
| `SYMPHONY_MOCK_TICK_SECONDS`        | 2       | 토큰 사용량 갱신 간격 |
| `SYMPHONY_MOCK_TOKENS_PER_TICK`     | 250     | 틱마다 추가되는 토큰 수 |
| `SYMPHONY_MOCK_FAIL_EVERY_N_TURNS`  | 0       | N번째 턴을 강제로 실패 처리 |
| `SYMPHONY_MOCK_MAX_TURNS`           | 0       | N턴 이후 새 턴 수락 중지 |

모의 구현은 티켓 파일을 **다시 쓰지 않습니다**. 카드는 기존 열에 남고 실행 상태를 나타내는
● 표시만 겹쳐 표시됩니다. 실제 열 전환을 확인하려면 실제 에이전트 백엔드를 사용합니다.
