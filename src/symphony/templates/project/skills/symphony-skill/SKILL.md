---
name: symphony-skill
description: Single Symphony operator router for Kanban tickets, service/TUI runs, WORKFLOW.md and prompt config, lane customization, delegation, production-ready app delivery planning, OneShot runs, repo and monorepo bootstrap, and worker failure triage.
---

# Symphony 사용법

Symphony는 칸반 티켓을 주기적으로 읽고 티켓마다 격리된 워크스페이스에서
코딩 에이전트 CLI(Codex, Claude Code, Gemini, AGY/Antigravity, Kiro, OpenCode,
Pi 또는 Prime Agent)를 실행하는 오케스트레이터다. 이 파일은 오퍼레이터의
단일 라우터다. 요청을 분류하고 해당 참조 문서만 읽은 뒤 작업한다.

먼저 대상 `WORKFLOW.md`와 실제 `kanban/*.md` 파일 한두 개를 읽는다.
Symphony의 동작은 워크플로우마다 다르며 포크별로 레인, 프롬프트, 훅,
워크스페이스 루트, 에이전트 백엔드를 사용자 정의하는 경우가 많다.

## 경로 선택

어떤 경로를 사용할지 한 줄로 말하고 해당 경로에 필요한 참조 문서만 연다.

| 요청 유형 | 경로 | 읽을 파일 |
| --- | --- | --- |
| 프로젝트 생성/등록, 허브 열기, 티켓 추가/목록/조회/이동, 서비스/TUI/API 시작 | OPERATE | `reference/operations.md` |
| `WORKFLOW.md`, 에이전트 종류, 훅, 프롬프트, 워크스페이스, Slack 훅 편집 | CONFIGURE | `reference/workflow-config.md` |
| 레인 이름 변경, 상태 프롬프트 추가, 파이프라인 구조 변경 | CUSTOMIZE | `reference/customization.md` |
| 큰 요청을 Symphony 보드 티켓으로 분해 | DELEGATE | `reference/delegation.md` |
| 프롬프트 하나를 증거 게이트가 있는 전체 전달 파이프라인으로 전환 | ONESHOT | `oneshot/reference/operations.md` |
| OneShot 계획 품질, 티켓 분할, QA/PDF, 작업 기록 저장소 또는 레인 게이트 | ONESHOT-DEEP | `oneshot/reference/decomposition.md`, 그다음 필요한 OneShot 참조 문서 |
| 다른 저장소에 Symphony 설치 | BOOTSTRAP | `reference/bootstrapping.md` |
| 초보자용 자율 개발 팩토리 초기화 또는 실행 | FACTORY | `reference/factory.md` |
| 모노레포/폴리레포에 격리된 워크트리 초기 설정 | MONOREPO | `monorepo/references/workflow-template.md` 및 `monorepo/scripts/setup-monorepo.sh` |
| `worker_exit`, `hook_failed`, 인증 지연, 빈 TUI, 서비스 멈춤 | TRIAGE | `reference/troubleshooting.md` |
| Windows, macOS, Linux에서 설정하거나 문제 진단 | PLATFORM | `reference/platform-compat.md` |
| Symphony가 생성하는 문서와 로그의 `.gitignore` 설정 | GITIGNORE | `reference/gitignore-recommendations.md` |

`oneshot/`과 `monorepo/` 아래의 경로별 하위 폴더에는 의도적으로 별도의
`SKILL.md`가 없다. 이 라우터가 사용하는 템플릿, 스크립트, 심화 참조 문서를 제공한다.

## 기본 동작

- `oh-my-symphony` 소스 체크아웃은 제어용으로 유지한다. 별도의 Git 저장소를
  `symphony project create` / `symphony project add`로 생성하거나 등록한 뒤
  허브에서 운영한다. 런타임과 doctor는 Symphony 자체의 정식 Git 저장소에 있는 워크플로우를 거부한다.
- 오케스트레이터는 티켓 파일을 읽고 조건에 맞는 작업을 배정한다. 워커 에이전트는
  티켓 파일을 수정해 상태를 전환하고 보고서를 추가한다.
- 티켓마다 `workspace.root` 아래의 독립된 워크스페이스에서 실행된다(기본값
  `~/symphony_workspaces/<ID>`). 기본 훅은 호스트 작업 트리를 건드리지 않고
  이 디렉터리를 `symphony/<ID>`의 `git worktree`로 연결한다.
- 티켓 ID는 처리 순서에 대한 계약이다. 여러 티켓을 만들 때는 작업 목록 순서대로
  `TASK-001`, `TASK-002`, `TASK-003`을 생성한다. Symphony는 우선순위처럼
  바뀔 수 있는 필드에 앞서 고정된 숫자 접미사로 정렬한다.
- 기본 Verify 프롬프트는 `symphony/<ID>` 브랜치가 설정된 대상 브랜치에
  충돌 없이 병합될 수 있음을 입증한다. 티켓이 `Done`에 도달하면 오케스트레이터가
  직접 한 번 병합한다(`agent.auto_merge_on_done`, 기본값 true).

## 보드 티켓 품질 게이트

티켓을 두 개 이상 등록한다면 먼저 작업 목록을 작성하고 파일을 생성하기 전에
각 항목이 아래의 모든 규칙을 충족하는지 확인한다.

- 작업 유형별 경로: 티켓을 만들기 전에 요청을 분류한다. 결함은 버그 수정,
  범위가 정해진 동작 변경은 기능 개발/개선, 고객용 제품은 앱 전달, 최종 통합 검증은
  릴리스 검증, 실행 동작에 영향이 없는 편집은 문서/설정, 불확실한 사항은 조사/탐색
  유형을 사용한다. 모든 작업을 제품 전달 유형에 억지로 맞추지 않는다.
- 독립적으로 테스트 가능: 아직 구현되지 않은 작업이 있어야 테스트할 수 있다면
  작업 단위를 합치거나 `blocked_by`를 추가한다.
- 독립적으로 이해할 수 있는 프롬프트: 티켓 설명에 목표, 범위, 파일, 수락 기준,
  테스트, 의존성, 완료 증거를 포함한다.
- 앱 전달 작업은 대상 고객, 핵심 흐름, 필수 기능, 데이터/인증/배포 가정,
  병합된 앱의 최종 릴리스 검증 티켓을 확인하는 것부터 시작한다.
- Human Review 이력 게이트: Human Review에 도달하는 모든 티켓은 최종 카드,
  위키, 증거 기록을 커밋 및 푸시하고 원격 SHA를 기록해야 한다. 커밋/푸시를
  입증할 수 없다면 티켓을 Blocked에 둔다.
- 최종 통합 반복: 구현 티켓을 커밋, 푸시, 병합한 뒤 릴리스 검증 티켓이
  병합된 대상을 상대로 전체 기능 QA를 실행한다. 발견한 결함은 재현 증거와
  `blocked_by`를 갖춘 새 칸반 버그 티켓으로 만들고 통합을 통과할 때까지 릴리스 티켓에서 반복 검증한다.
- 계약 담당자는 하나로 둔다. 티켓 하나는 하나의 동작/API/데이터 계약을 맡는다.
- 워커 하나로 처리할 수 있는 크기: Build 티켓당 대략 파일 5개 이하, 순 변경 500줄 이하다.
- 순서가 있는 ID: 작업 목록을 위에서 아래로 읽으며 접미사를 배정한 뒤 같은 순서로 파일을 생성한다.

티켓 설명은 워커 프롬프트다. `implement frontend`처럼 모호한 티켓은
등록하지 않는다. 관찰 가능한 검증 기준과 범위가 정해진 작업 단위를 등록한다.

### 자동 app-release 게이트

운영용 앱 전달에만 적용한다.

- 저장소 루트에 `release-contract.yaml`을 작성하고 검증 티켓에 `app-release`,
  지정된 전달 티켓에 `app-release-finalizer` 라벨을 붙인다.
- 검증 티켓은 정확한 현재 대상을 기준으로 엄격한 형식의
  `docs/<verifier>/qa/release-evidence.json`을 작성하고 `symphony release check`를 실행한다.
  과거 GREEN 문구는 승인으로 인정하지 않는다.
- 대상은 로컬 브랜치의 끝이다. Symphony는 fetch를 실행하지 않으므로 명시적으로 동기화한다.
- 라벨로 적용을 선택한다. 라벨이 사라져도 호스트가 관리하는 SQLite 세대 정보와
  정확한 검증/최종 처리 실행 연결을 기준으로 삼는다.
- 같은 실행이 살아 있는 상태에서 이어가는 작업은 승인 후 진행할 수 있다.
  승인된 검증 작업을 재시작하면 대기 중인 Verify로 초기화되며 새 증거를 제출해야 한다.
- 수정 가능한 파일 보드 실패가 나면 수정 작업을 묶고 새 검증 티켓을 생성한다.
  시작 시 정리에는 다른 실행 인스턴스와의 동시 작업을 차단하는 임대를 사용한다.
- 원격 트래커의 수명 주기 변경은 지원하지 않는다. 라벨이 붙은 상태 전환은
  수정 티켓을 만들기 전에 멈추며 이미 진행된 원격 카드는 오퍼레이터가 되돌려야 한다.
  Doctor는 선택하지 않은 원격 워크플로우에 대해 경고하거나 변경하지 않는다.

## 필수 사전 점검

워크플로우를 시작하거나 문제를 진단하기 전에 아래 명령을 실행한다.

```bash
symphony doctor ./WORKFLOW.md
```

FAIL이 표시된 항목을 먼저 해결한다. Doctor는 흔한 시작 차단 요인인 포트 충돌,
에이전트 CLI 누락, Pi 인증 누락, 자리표시자 클론 URL, 쓰기 불가능한 워크스페이스,
누락된 보드 디렉터리를 찾아낸다.

## 준수 사항

- 다른 프로젝트에 Symphony를 설정할 때는 실행 스크립트, 스킬 참조,
  `docs/symphony-prompts`, 플랫폼별 진입 파일을 복사한다. `WORKFLOW.md` 하나만
  남기지 않는다. 정확한 구성은 `reference/bootstrapping.md`를 읽는다.
- 사용자가 사용자 정의 워크플로우나 심화 파이프라인을 명시적으로 요청하지 않으면
  기본 제공 활성 레인 4개(`Todo`, `In Progress`, `Verify`, `Document`)를 유지한다.
  8개 레인의 심화 프리셋(`Intake → Research → Plan → Review →
  Build → QA → Verify → Document`)은 레인을 수동 편집하지 말고 설정 페이지 또는
  `POST /api/v1/workflow/presets/apply`로 적용한다. 레인을 수동 변경하는 경우
  `tracker.active_states`와 `prompts.stages`를 모두 갱신한다.
- 트래커에 맞는 프롬프트 유형을 고른다.
  `tracker.kind: file`은 `docs/symphony-prompts/file/...`을 사용하고
  `tracker.kind: linear`는 `docs/symphony-prompts/linear/...`를 사용한다.
- 자세한 레인 동작은 `prompts.base` 및 `prompts.stages` 파일에 둔다.
  `WORKFLOW.md` 본문에 길게 넣지 않는다.
- `before_run`에서 `git reset --hard`를 사용하지 않는다. 확정하기 전에 에이전트의 이전 턴 작업을 지울 수 있다.

## 일반적인 시작 방법

독립된 제품 저장소에서 초보자용 자율 개발 팩토리를 시작한다.

```bash
symphony factory init ../my-app --agent opencode
```

그래프 생성, Git 초기화, Doctor 검사를 거치는 시작 절차는 FACTORY 경로를 따른다.
고급 파일 워크플로우는 `examples/advanced/WORKFLOW.file.example.md`에서 확인할 수 있다.

별도의 프로젝트를 만들거나 기존 저장소를 등록한 다음 허브를 사용한다.

```bash
symphony project create "My App" --path ../my-app
symphony project add /path/to/existing-repo
symphony hub
```

파일 보드 티켓 하나를 추가한 뒤 해당 프로젝트에서 TUI를 연다.

```bash
symphony board init ./kanban
symphony board new TASK-001 "<title>" --description "<spec>"
symphony tui ./WORKFLOW.md
```

의존성이 있는 여러 티켓을 만들 때는 검증되는 옵션 `--blocked-by`(반복 가능),
그룹 지정용 `--request REQ-<n>`, `--description-file PATH|-`를 사용한다.
`symphony board graph [--request REQ-n]`으로 DAG를 확인한다. 알 수 없는 상태,
누락된 차단 티켓, 순환 의존성이 있으면 생성이 거부된다.

서비스 상태를 확인할 수 있는 헤드리스 모드로 실행한다.

```bash
symphony service start ./WORKFLOW.md --port 9999
symphony service status ./WORKFLOW.md
curl -s http://127.0.0.1:9999/api/v1/state | jq
```

`--port`(9999)의 루트에서는 JSON API와 함께 내장 관리 웹 앱(보드, 워크플로우
편집기, 채팅, 통계, 설정)을 브라우저로 이용할 수 있다.
**“오케스트레이터 열기”는 기본적으로 `http://127.0.0.1:9999/`를 여는 것이다**
(`open`/`xdg-open`/`start`). 별도의 보드 뷰어는 없으며 오케스트레이터 포트의
관리 UI가 유일한 보드다.

일반적인 헤드리스 운영에서는 `symphony service ...`를 사용한다. 워크플로우별
실행 상태를 `.symphony/run/` 아래에 기록한다. 같은 `WORKFLOW.md`의 중복 시작을
거부해 오케스트레이터 두 개가 같은 보드의 작업을 배정하지 않도록 한다.

설치된 에이전트 CLI 없이 스모크 데모를 실행하려면 `codex.command: python -m
symphony.mock_codex`로 설정한다. `reference/operations.md`를 참조한다.

### 선택 사항인 Slack 알림

오퍼레이터가 요청하면 상태 전환 알림을 설정한다. `reference/workflow-config.md`에서 Slack 블록을 확인하고 알림을 보낼 곳과 대상 상태를 파악하며 게시에 대한 명시적 권한을 유지한다. 알림이 요청된 설정 범위를 벗어나면 블록을 생략한다.

## 헤드리스 문제 진단 신호

서비스가 멈춘 것처럼 보이면 `log/symphony.log`와 JSON 상태를 읽는다. 다음 이벤트를 확인한다.

- `dispatch issue_id=...` - 티켓을 배정했다
- `hook_completed hook=after_create` - 워크스페이스를 초기화했다
- `agent_session_started session_id=` - 백엔드 CLI를 시작했다
- `agent_turn_completed turn=N total_tokens=...` - 한 턴을 마쳤다
- `agent_turn_failed ... stderr_tail=[...]` - 백엔드 오류가 발생했다. stderr를 확인한다
- `worker_exit reason=normal` - 전체 처리가 정상 완료되었다

`dispatch`가 나타나고 약 1분 이내에 `agent_session_started`가 이어지지 않으면
백엔드 인증, 명령, stdin 동작을 확인한다. `reference/troubleshooting.md`를 참조한다.

## 이 스킬을 사용하지 않는 경우

- 사용자가 Symphony에서 이미 만들어 준 워크스페이스 안에서 코드를 작성하려 한다면
  해당 에이전트 백엔드의 규칙에 따라 일반 코딩 작업으로 처리한다.
- 사용자가 Symphony 워크플로우와 무관한 일반 Linear API를 묻는다면
  프로젝트 README와 Linear 공식 문서를 사용한다.
