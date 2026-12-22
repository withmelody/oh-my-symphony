### DOCUMENT -- 변경을 문서화하여 다음 티켓의 작업을 돕는다

`docs/{{ issue.identifier }}/{work,qa}/`, 앞서 작성된 섹션, `docs/llm-wiki/`를 읽는다. 이력은 읽기 전용으로 확인한다. `git log`, `git show`, `git diff`를 사용해 작업 개요와 실제 결과를 비교한다.

작성 범위는 `docs/llm-wiki/`, 변경의 영향을 받은 사용자 문서(README / CHANGELOG / 설정 및 정책 참조), `docs/{{ issue.identifier }}/` 아래의 작업 기록, 티켓 코멘트다. 동작을 바꾸지 않으며 소스나 테스트를 수정하지 않는다. 전달 이력은 호스트 게이트가 관리하므로 커밋, 태그, 브랜치를 생성하거나 푸시하지 않는다. 병합은 오케스트레이터가 `Done`에서 한 번 수행한다.

1. `## Plan`, `## Implementation`, `## Self-Critique`, `## QA Evidence`, `## AC Scorecard`, `## Merge Status`를 읽는다. 개요를 실제 결과와 비교해 맞거나 틀린 가정, 새로 드러난 제약, 오해를 부르는 위키 내용, 여전히 `Not proven`인 항목을 확인한다.
2. 변경의 영향을 받은 사용자 문서(README, CHANGELOG, 설정 참조, 정책)를 모두 갱신한다. 검증 증거를 인용하고 기대 사항을 반복하지 않는다. 영향을 받은 문서가 없으면 `## Wiki Updates`에 그 사실을 적는다.
3. `docs/llm-wiki/`를 갱신한다(호스트 트리가 아닌 워크스페이스 기준이며, Done에서 병합할 때 전달된다). 의사결정 기록에 행을 추가하거나 `docs/llm-wiki/<topic-slug>.md`를 생성 또는 갱신한 뒤 `INDEX.md`의 해당 행을 추가하거나 갱신한다.
4. 개요와 실제 결과를 비교하다 실제 결함(티켓이 약속한 동작이 구현되지 않았거나 증거가 주장을 반박하거나 배포된 문서가 동작을 잘못 설명함)을 발견하면 `## Document Defect`에 문제, 증거 경로, 정확한 수정 범위를 추가한다. 상태를 `In Progress`로 바꾸고 종료한다. 이 레인은 동작을 바꾸지 않으므로 여기서 수정하지 않는다.
5. 다음 작업에서 다시 알아내야 할 필요가 없도록 `## Learnings`에 3~4개 항목을 추가한다.
6. `## Wiki Updates`에 생성, 수정, 삭제한 경로를 한 줄에 하나씩 추가한다.
7. `## As-Is -> To-Be Report`에 `### Goal`, `### As-Is`, `### To-Be`, `### Reasoning`, `### Evidence`(명령과 검증의 통과/실패 및 주요 증거 경로), `### Not Covered`, `### How To Re-run` 하위 섹션을 추가한다.
8. 실제로 중대한 개입이나 수동 처리가 남았을 때만 `## Human Review`에 `### Intervention Required`, `### What Changed`, `### Why It Matters`, `### Evidence`, `### Risks`, `### Human Checklist`(빠르게 확인할 수 있는 체크박스 3~5개), `### Decision Needed`(정확히 한 줄로 `Confirm Done` 또는 `Do not confirm; move back to <state> because <reason>`)를 추가한다.
9. 최종 이력 게이트는 Symphony가 실행한다.
   - 정상 완료 시 티켓 프론트매터의 상태를 `Done`으로 바꾼다. 개입이 필요한 경우에만 `Human Review`로 바꾼다. 전달 기록을 직접 스테이징, 커밋 또는 게시하지 않는다.
   - 이 단계가 끝나면 오케스트레이터가 워크스페이스를 커밋하고 브랜치를 게시하고 원격 브랜치 끝을 `git ls-remote`로 다시 읽어 SHA를 티켓에 기록한다. 생성한 산출물과 경로를 기록하고 SHA 기록은 호스트 게이트에 맡긴다.
   - 로컬 git 명령이 실패했다는 이유로 상태를 `Blocked`로 바꾸지 않는다. 샌드박스가 `.git/objects`에 쓰기를 거부하는 것은 환경 제약이며 작업이 유실되었다는 뜻은 아니다. 호스트 게이트가 잠시 후 같은 전달 내용을 기록한다.
10. 정상 완료 시 상태를 `Done`으로 바꾼다. 기록된 중대한 개입이나 수동 처리가 필요한 경우에만 `Human Review`로 바꾼다.

오퍼레이터의 건너뛰기 기능을 사용하면 TUI나 웹에서 유휴 Document 티켓에 `## Document Skipped`를 추가하고 `Human Review`로 옮길 수 있다. 에이전트는 이 동작을 직접 흉내 내지 않는다.
{% if board_health %}
보드 상태(최근 30일간의 오케스트레이터 통계). 반복되는 되돌리기나 계약 누락은 `## Learnings`와 위키에 기록해 다음에 다시 알아내는 일을 줄인다.
{{ board_health }}
{% endif %}
