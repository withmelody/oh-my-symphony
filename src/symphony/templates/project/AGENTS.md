# Symphony 관리 프로젝트

이 저장소에는 사용자의 제품이 들어 있습니다. Symphony는 `kanban/`의 티켓을
코딩 에이전트에게 배정하는 별도의 오케스트레이터입니다. 각 Markdown 티켓이
속한 보드 열은 프론트매터의 `state:` 값으로 정해집니다.

- 제품을 변경하기 전에 `WORKFLOW.md`와 관련 티켓을 읽으십시오.
- 오케스트레이터를 시작하기 전에 `symphony doctor ./WORKFLOW.md`를 실행하십시오.
- `defaults: standard`는 기본 제공되는 4개 레인의 프롬프트와 워크트리 훅을
  불러옵니다. 명시적인 워크플로우 설정이 이 기본값보다 우선합니다.
- 사용자 정의가 가능한 프로젝트별 기본 파일을 생성하려면 `symphony eject prompts`,
  `symphony eject hooks`, `symphony eject all` 중 하나를 사용하십시오. Eject는 기존 파일 덮어쓰기를 거부합니다.
- 워커 프롬프트는 워크플로우의 `prompts` 설정에서 렌더링됩니다.
  워커는 오퍼레이터 스킬을 사용하지 않습니다.
- 각 티켓은 독립된 `symphony/<ID>` Git 워크트리에서 실행됩니다. 턴 사이에
  워커 워크트리를 하드 리셋하면 진행 중인 작업을 잃으므로 절대 실행하지 마십시오.
- `--with-skill`로 생성한 경우 `skills/symphony-skill/SKILL.md`가
  오퍼레이터 라우터입니다. `.claude/skills/`는 이 스킬의 원본 디렉터리에 연결됩니다.

## Codex 작업 라우팅

`codex.routing: sol-astra`가 활성화되면 새 Markdown 티켓마다 `task_type`을
설정하십시오. 문서 작성에는 `docs`(Sol low), 일반적인 변경에는
`implementation`(Sol medium), 상세 확인에는 `verification`(Sol high),
동작 추적에는 `investigation`(Astra medium), 여러 구성 요소에 걸친 장애에는
`complex-debugging`(Astra high)을 사용하십시오. 필드가 없거나 `auto`이면
워크플로우의 모델과 추론 수준을 사용합니다. 자유 형식 텍스트로 분류를 추론하지 않습니다.

선택 필드인 `model`과 `reasoning_effort`는 각각 선택된 값을 재정의합니다.
gpt-6.2-sol과 gpt-6.3-astra 모두 low, medium, high를 지원합니다.
xhigh, max, ultra는 Sol에서만 지원합니다. 표준 워크플로우로 복원하려면
`codex` 아래에 `routing: disabled`를 설정하십시오. 프로젝트 생성과 실행
모두 라우팅이 활성화된 Symphony 체크아웃에서 수행하십시오.
