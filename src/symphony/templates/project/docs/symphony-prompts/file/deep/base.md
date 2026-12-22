{{ issue.identifier }}: {{ issue.title }} 티켓을 맡았다.
현재 레인은 {{ issue.state }}이다.
{% if attempt %}재시도 {{ attempt }}회차. 이전 `## Resolution` / `## Blocker` / `## Objections` 섹션을 먼저 읽고 증상의 근본 원인을 해결한다.{% endif %}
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

## 심화 파이프라인(8개 레인)

파생 티켓은 각각 자기 레인에서 `Done`으로 완료된다. 요청 티켓은
Review를 통과한 뒤 `Done`에 도달한다. 이 프리셋은 의도적으로 `Done`에
프롬프트를 두지 않는다. 각 레인의 게이트는 해당 레인의 프롬프트에 있다.

- 요청 티켓은 `Intake -> Research -> Plan -> Review`를 거친다. Plan은 후속 `Build`/`QA`/`Verify`/`Document` 티켓을 DAG(`--blocked-by`)로 생성한다. Build가 배정되기 전에 Review에서 계획을 비판적으로 검토한다. Review의 `verdict: PASS`로 요청 티켓이 `Done`으로 이동하면 파생된 Build 티켓이 작업 가능 상태가 된다.
- 병합 계약: 각 티켓은 독립된 워크트리에서 하나의 `symphony/<ID>` 브랜치를 소유한다. **티켓이 `Done`에 도달하면 오케스트레이터가 해당 브랜치를 병합한다. 어떤 레인도 수동으로 병합하지 않는다.** 워크트리는 병합 대상 브랜치에서 만들어지므로 앞선 작업 단위의 코드가 보인다면 해당 티켓이 이미 `Done`에 도달한 것이다. 아직 병합되지 않은 작업 단위가 필요하면 티켓에 이유를 적고 `Blocked`로 설정한다. 다른 티켓의 브랜치를 직접 체리픽하거나 병합하지 않는다.
- 작업 기록 저장소는 티켓에 `request` 그룹이 있으면 `docs/req/{{ issue.request }}/`, 없으면 `docs/{{ issue.identifier }}/`이다. 레인별 산출물(`brief.md`, `research.md`, `plan.md`, `contracts.md`, `claims.md`, `qa-report.md`, `verification.md`, `delivery.md`)을 여기에 둔다. `claims.md`와 `verification.md`에는 내용 추가만 허용된다.
- `docs/llm-wiki/`는 재사용할 수 있는 지식 저장소다. 저장소를 광범위하게 검색하기 전에 `INDEX.md`를 읽고 Document에서 갱신한다.
- 티켓 파일은 `kanban/{{ issue.identifier }}.md`다. 상태를 전환할 때는 프론트매터의 `state:` 필드를 수정하고, 설명은 본문에 섹션으로 추가한다.
- 요청 티켓의 설명은 승인된 의도를 담으며 전체 주기에서 사람이 승인하는 유일한 게이트다. 범위는 이 설명을 기준으로 한다. 오퍼레이터에게 요청을 다시 확인하지 말고 가정을 작업 기록 저장소에 적는다.
- 종료하기 전에 담당 레인의 필수 게이트를 충족한다. 실패하는 테스트를 무력화하거나 증거를 꾸며내지 않는다. `Not proven`을 사용하고 각 주장에 산출물 경로를 인용한다. 근본 원인을 해결하거나 `Blocked`로 설정한다.
- 상태가 전환될 때 오케스트레이터가 해당 레인의 게이트를 다시 검사한다(작업 기록 파일, 판정 줄, 추가된 티켓 섹션의 존재 여부). 빠진 산출물이 있으면 `## Contract Failure`를 추가하고 티켓을 해당 레인으로 되돌린다.
- 실제로 중대한 개입이나 수동 처리가 필요한 경우에만 `Human Review`를 사용한다.
{% if token_budget %}
- 토큰 예산: 이번 턴의 출력은 {{ token_budget }} 토큰 미만으로 유지한다(단계별 지수 이동 평균: {{ token_ema }}).
{% endif %}
