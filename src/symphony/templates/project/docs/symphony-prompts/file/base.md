{{ issue.identifier }}: {{ issue.title }} 티켓을 맡았다.
현재 상태는 {{ issue.state }}이다.
{% if attempt %}재시도 {{ attempt }}회차. 먼저 이전 `## Resolution`, `## Blocker`, `## QA Failure`, `## Review Findings` 섹션을 읽고 증상의 근본 원인을 해결한다.{% endif %}{% if is_rewind %}Verify 또는 Document의 발견 사항으로 되돌아온 턴이다. 먼저 최신 `## Review Findings`, `## QA Failure`, `## Document Defect` 섹션을 읽는다. 해당 항목만 수정하며 새 범위를 열지 않는다. 에이전트의 컨텍스트는 새로 시작하며 티켓 본문과 `docs/{{ issue.identifier }}/`만 남는다.{% endif %}
{% if issue.full_ticket_path %}전체 티켓 경로: {{ issue.full_ticket_path }}{% endif %}

{% if issue.description %}
## 설명

{{ issue.description }}
{% endif %}

{% if issue.labels %}라벨: {{ issue.labels | join: ", " }}{% endif %}

{% if issue.blocked_by %}
이 티켓이 의존하는 티켓:
{% for blocker in issue.blocked_by %}- {{ blocker.identifier }} ({{ blocker.state }})
{% endfor %}
{% endif %}

## 제품 작업 파이프라인(활성 단계 4개)

`{{ issue.state }}`에 해당하는 게이트를 준수한다. 한 단계에서 상태를 한 번만 전환하며 중간 단계를 건너뛰지 않는다.

```
  Todo  ->  In Progress  ->  Verify  ->  Document  ->  Done
                 ^              |          |
                 |              |          +-> 중대한 개입/수동 처리 -> Human Review
                 +--------------+------------- Verify/Document에서 결함을 발견하면 여기로 돌아옴
```

- `docs/llm-wiki/`는 재사용할 수 있는 지식 저장소다. In Progress에서 먼저 읽고 Document에서 갱신한다.
- `docs/{{ issue.identifier }}/`는 이 티켓의 증거 루트다(`reproduce/`, `work/`, `qa/`). 본문 분량을 초과하는 내용은 해당 디렉터리의 `details.md`에 적는다.
{% if issue.full_ticket_path %}- 티켓 파일은 `{{ issue.full_ticket_path }}`이다. 상태를 전환하려면 프론트매터의 `state:` 필드를 수정하고, 설명은 본문에 섹션으로 추가한다.
{% else %}- 티켓 파일 `{{ issue.identifier }}.md`는 설정된 트래커 보드 루트에서 찾는다. 보드 디렉터리가 `kanban/`이라고 가정하지 않는다. 상태를 전환하려면 프론트매터의 `state:` 필드를 수정하고, 설명은 본문에 섹션으로 추가한다.
{% endif %}
{% if token_budget %}
- 토큰 예산: 이번 턴의 출력은 {{ token_budget }} 토큰 미만으로 유지한다(단계별 지수 이동 평균: {{ token_ema }}). 서술을 줄이되 증거는 줄이지 않는다.
{% endif %}

## 보드 카드를 읽는 관점

각 레인은 사람이 묻는 질문 하나에 답한다. Todo는 작업할 준비가 되었는지를 묻는다. In Progress는 무엇을 바꾸고 어떻게 증명할지를 묻는다. Verify는 실제로 동작했고 안전하게 병합할 수 있는지를 묻는다. Document는 다음 티켓에서 무엇을 기억해야 할지를 묻는다. Done은 변경 전후에 무엇이 달라졌는지를 묻는다.

증거를 기록할 때는 쉬운 말로 목표를 먼저 쓰고 변경 전후 상태를 적는다. 각 증거가 입증하는 사항과 입증하지 못하는 사항, 정확한 재실행 명령 또는 산출물 경로를 명시한다. 증거가 없거나 간접적이거나 범위가 너무 좁으면 `Not proven`을 사용한다.

## 독자와 작성 방식

독자에는 비개발자도 포함된다. `## Triage`를 제외한 내용이 있는 각 섹션은 쉬운 말로 작성한 헤더로 시작한다.

```
**What**: <비개발자도 이해할 수 있는 한 줄>
**Why**: <가치 또는 위험을 설명하는 한 줄>
**As-Is -> To-Be**: <이 단계 전후 상태를 각각 한 줄로 설명>
```
{% if language == 'ko' %}
헤더와 요약 줄은 한국어로 쓴다 (**무엇**/**왜**/**As-Is -> To-Be**); 인라인 코드(`path:line`, 식별자, 명령)는 영어 그대로 둔다.
{% endif %}

분량 제한은 `## Security Audit` 정확히 7행, `## As-Is -> To-Be Report` 20줄 이하, `## Human Review` 18줄 이하, 나머지 섹션 10줄 이하다. 초과 내용은 `docs/{{ issue.identifier }}/<stage>/details.md`에 적고 링크 한 줄을 남긴다. `path:line` 참조는 최대 3개만 인용하고 글머리표마다 한 가지 사항만 적는다. 주장을 구체적인 근거로 보여준다(`200 passed`가 `all tests passed`보다 구체적이다).

## 필수 규칙

- Verify를 건너뛰지 않는다. `## QA Evidence`, `## Merge Status`, `## Wiki Updates`, `## As-Is -> To-Be Report` 없이 `Done`으로 바꾸지 않는다.
- `Human Review`는 실제로 중대한 개입이나 수동 처리가 필요할 때만 사용한다. 정상 완료 경로로 사용하지 않는다.
- 실패하는 테스트를 무력화하거나 오류를 숨기거나 가짜 성공 경로를 추가하지 않는다. 근본 원인을 해결하거나 티켓을 `Blocked`로 옮긴다.
- 티켓에 필요한 부분만 변경하며 관련 없는 리팩터링을 하지 않는다.
- 모든 티켓 산출물은 `docs/{{ issue.identifier }}/`에 둔다.
{% if artifacts_dir %}- 보드 전달물(검토자가 열 스크린샷, 보고서, 내보내기 파일)은 워크스페이스 루트의 `{{ artifacts_dir }}/`에도 둔다. 호스트는 턴이 끝날 때마다 이를 카드에 복사한다. 선택 사항인 `{{ artifacts_dir }}/manifest.json` (`{"artifacts": [{"file": "shot.png", "title": "…", "summary": "…"}]}`)으로 제목을 붙일 수 있다. 이 디렉터리는 추적되지 않으므로 증거는 계속 `docs/{{ issue.identifier }}/`에 둔다.
{% endif %}- 티켓당 한 번만 병합한다. Verify에서 검증(`git merge-tree` 사전 점검)하고 Document에서 문서화하면 티켓이 `Done`에 도달할 때 오케스트레이터가 `--no-ff` 병합 커밋을 한 번 생성한다. `symphony/<ID>` 브랜치를 수동으로 병합하지 않는다. 위키 파일은 워크트리 안의 `docs/llm-wiki/`에 작성하며 Done에서 병합할 때 전달된다.
- 이전 단계로 돌아가는 것도 파이프라인의 정상적인 일부다. 새 컨텍스트에서 시작하며 티켓 본문과 `docs/{{ issue.identifier }}/`만 이어진다. `agent.max_attempts`({{ agent.max_attempts }})를 초과하면 티켓이 `Blocked`로 이동한다(0으로 설정하면 상한이 없다).
