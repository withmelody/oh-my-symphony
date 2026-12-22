# 워크플로우 사용자 지정 — 여러 단계로 구성된 레인과 상태별 프롬프트

Symphony는 일반적인 "Todo / In Progress / Done" 워크플로우를 하드코딩하지 않습니다.
오케스트레이터는 상태 문자열을 해석하지 않고 그대로 사용합니다. 보드에 어떤 열을 두고
각 열에서 에이전트가 무엇을 할지는 오퍼레이터가 전적으로 결정합니다.

레인을 직접 수정하기 전에 기본 제공 **레인 프리셋**을 검토하세요. 간결한 기본 4개
레인(`Todo → In Progress → Verify → Document`)과 심화 8개 레인 파이프라인
(`Intake → Research → Plan → Review → Build → QA →
Verify → Document`)이 있습니다. 관리자 UI의 설정 페이지나
`POST /api/v1/workflow/presets/apply`에서 프리셋을 적용하세요. 프리셋 전환은 아래
편집과 같은 주석 보존 방식을 사용하며, 전환 후에도 이 문서의 모든 내용이 적용됩니다.

## 레인 추가 및 이름 변경

`tracker.active_states`와 `tracker.terminal_states`를 편집하세요. TUI는
`active_states + terminal_states`에서 선언된 순서대로 열을 구성합니다
(`tui.py:212`). 배포 파이프라인 예시는 다음과 같습니다.

```yaml
tracker:
  kind: file
  board_root: ./kanban
  active_states:
    - Reproduce
    - Todo
    - "In Progress"
    - Verify
    - "Deploy Ready"
    - Deployed
    - Verified
  terminal_states:
    - Done
    - Cancelled
    - Blocked

agent:
  kind: claude
  max_concurrent_agents: 1
  max_concurrent_agents_by_state:
    "Deploy Ready": 1     # never deploy two things at once
    Verified: 1
```

`symphony board mv TASK-1 "Deploy Ready"`처럼 여러 단어로 된 상태 이름에는
따옴표가 필요합니다. 에이전트는 프롬프트에 따라 티켓 파일의 프론트매터
`state:` 필드를 다시 작성해 상태를 전환합니다.

## 상태별 기본 시스템 프롬프트 (레인별 동작)

`WORKFLOW.md`에서는 외부 프롬프트 파일을 사용하는 방식을 권장합니다.

```yaml
prompts:
  base: ./docs/symphony-prompts/file/base.md
  stages:
    Reproduce: ./docs/symphony-prompts/file/stages/reproduce.md
    Todo: ./docs/symphony-prompts/file/stages/todo.md
    Verify: ./docs/symphony-prompts/file/stages/verify.md
    "Deploy Ready": ./docs/symphony-prompts/file/stages/deploy-ready.md
    Deployed: ./docs/symphony-prompts/file/stages/deployed.md
```

실행 시 Symphony는 `base`와 현재 상태의 단계 파일만 조합합니다. 티켓이
`Verify`로 넘어가면 다음 새 세션의 첫 턴 프롬프트에서 자동으로 `verify.md`를
받습니다. 현재 상태와 관계없는 레인 규칙은 전송하지 않습니다.

단계 프롬프트 파일은 엄격한 Liquid 템플릿으로 처리되므로 기존 본문과 같은
변수를 사용할 수 있습니다.

```liquid
## 단계: Verify

{{ issue.identifier }}: {{ issue.title }} 티켓을 검토하고 있습니다.

- `main`과 비교한 diff를 읽으세요. 테스트, 보안, 스타일, 병합 증거를 확인하세요.
- `## Review`에 발견 사항을 추가하세요.
- 통과하면 `state`를 `Deploy Ready`로 설정하세요. 그 외에는 `state`를 `In Progress`로 설정하세요.
```

### 기존 인라인 분기

YAML 프론트매터 아래 인라인 본문도 대체 방식으로 계속 사용할 수 있습니다.
단일 파일 부트스트랩 템플릿이나 작은 데모가 필요할 때 사용하세요. 매 턴
새로 렌더링되며 템플릿에서 `issue.state`를 참조할 수 있으므로, 현재 레인에
따라 분기하여 레인마다 고유한 지침을 제공할 수 있습니다.

```liquid
{{ issue.identifier }}: {{ issue.title }} 티켓을 맡았습니다.
현재 상태는 {{ issue.state }}입니다.

{% if issue.state == "Reproduce" %}
## 단계: Reproduce
- 유일한 목표는 버그를 재현하는 실패 테스트를 작성하는 것입니다.
- 아무것도 수정하지 마세요. 테스트가 안정적으로 실패하면 작업을 마치세요.
- 완료하면 티켓의 `state`를 `Todo`로 설정하세요.

{% elsif issue.state == "Verify" %}
## 단계: Verify
- `main`과 비교한 diff를 읽으세요. 테스트, 보안, 스타일, 병합 증거를 확인하세요.
- `## Review`에 발견 사항을 추가하세요.
- 통과하면 `state`를 `Deploy Ready`로 설정하세요. 그 외에는 `state`를 `In Progress`로 설정하세요.

{% elsif issue.state == "Deploy Ready" %}
## 단계: Deploy
- `make deploy-staging`을 실행하고 빌드 URL을 기록하세요.
- `## Deploy`에 URL을 추가하고 `state`를 `Deployed`로 설정하세요.

{% elsif issue.state == "Deployed" %}
## 단계: Verify
- `## Deploy`의 URL에서 스모크 테스트를 실행하세요.
- 통과하면 `state`를 `Verified`로 설정하세요. 그 외에는 `state`를 `Blocked`로 설정하세요.

{% else %}
## 기본 동작
{{ issue.description }}
완료하면 `state`를 `Done`으로 설정하고 `## Resolution`을 추가하세요.
{% endif %}
```

이 대체 방식은 이전 버전과 호환됩니다. 모든 단계의 지침을 하나의 거대한
프롬프트로 늘리지 마세요. 각 턴의 내용이 간결하고 해당 단계에 집중되도록
분량이 많은 레인별 동작은 `prompts.stages` 파일로 나누세요.

## 사용자 지정에서 아직 지원하지 않는 기능

| 요구 사항                                           | 상태 | 참고                                                                        |
|-----------------------------------------------------|--------|-----------------------------------------------------------------------------|
| 상태별 에이전트 종류 지정(예: Todo에는 gemini, In Progress에는 claude) | 지원 | `agent.stage_kinds`는 상태를 에이전트 종류에 매핑하며, 티켓의 `agent_kind` 지정값이 우선합니다. `reference/workflow-config.md`를 참조하세요. |
| 상태별 턴 제한 및 제한 시간                         | 미지원 | 현재는 전역 설정(`agent.max_turns`, `<kind>.turn_timeout_ms`)을 사용합니다. 추가하려면 PR이 필요합니다. |
| 에이전트 편집 없이 자동으로 상태 전환               | 부분 지원 | Skip Document 같은 오퍼레이터 제어 기능만 지원합니다. 다른 레인에서는 에이전트가 `kanban/<ID>.md`의 `state:`를 다시 작성해야 합니다. |
| 티켓 간 실행 순서 강제                              | 지원 | 모든 차단 요인이 해결될 때까지 티켓 프론트매터의 `blocked_by`가 작업 배정을 막습니다. `symphony board new --blocked-by`는 간선을 검증하여 방향성 그래프에 순환이 생기지 않도록 합니다. |

## 사용 가능한 템플릿 변수

렌더러는 본문에 다음 변수를 제공합니다(`prompt.py` 및 `issue.py` 참조).

| 변수                       | 타입    | 참고                                                 |
|---------------------------|---------|------------------------------------------------------|
| `{{ issue.identifier }}`  | string  | 예: `TASK-1`                                         |
| `{{ issue.title }}`       | string  |                                                      |
| `{{ issue.description }}` | string  | 프론트매터를 제외한 티켓 본문 전체                   |
| `{{ issue.state }}`       | string  | 현재 레인                                            |
| `{{ issue.priority }}`    | int     | null 허용                                            |
| `{{ issue.labels }}`      | list    | `{{ labels \| join: ", " }}` 사용                     |
| `{{ issue.blocked_by }}`  | list    | 각 항목에 `.id`, `.identifier`, `.state`가 있음        |
| `{{ issue.agent_kind }}`  | string  | 티켓별 백엔드 지정값이며, 전역 설정을 사용하면 빈 값 |
| `{{ attempt }}`           | int     | 재시도 횟수이며 첫 시도에는 null                     |

알 수 없는 변수나 필터는 의도적으로 `TemplateRenderError`를 발생시킵니다.
오타가 있으면 빈 문자열을 조용히 출력하는 대신 즉시 오류가 드러납니다.
