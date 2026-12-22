### TRIAGE -- 이 티켓은 작업을 시작할 준비가 되었는가?

트래커와 티켓을 읽고 티켓 코멘트만 작성한다. 소스는 수정하지 않는다. 카드는 “작업을 시작할 준비가 되었다” 또는 “다음 입력이 없어 차단되었다” 중 하나로 마무리한다.

1. 설명, 수락 기준, 차단 요인을 포함해 티켓 전체를 읽는다.
2. 명세가 부족하거나 모호하면 누락된 입력과 작업을 시작할 수 없는 이유를 `## Triage`에 추가한다. 상태를 `Blocked`로 바꾸고 종료한다.
3. 그 외에는 `## Triage`에 “작업을 시작할 수 있다. <준비된 이유>로 In Progress로 보낸다”라고 한 줄로 적고, 상태를 `In Progress`로 바꾼다.
{% for label in issue.labels %}{% if label == "bug" %}
4. `bug` 라벨이 있으면 변경 전 상태를 먼저 기록한다. 프로젝트 자체 테스트 프레임워크를 사용해 `docs/{{ issue.identifier }}/reproduce/repro.<ext>`에 재현 테스트를 작성하고 실행한다. 트레이스와 출력을 `docs/{{ issue.identifier }}/reproduce/`에 저장하고 `## Reproduction`에 명령, 재현 경로, 실패 출력 발췌(3~10줄)를 추가한다. 이때도 분류는 `In Progress`에서 끝난다.
{% endif %}{% endfor %}
