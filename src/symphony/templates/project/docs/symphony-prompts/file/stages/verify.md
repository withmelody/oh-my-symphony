### VERIFY -- 동작과 병합 가능성을 입증한다

전체 diff, 테스트, `docs/{{ issue.identifier }}/work/`, 티켓 섹션을 읽는다. 실제 명령을 실행하고 증거를 `docs/{{ issue.identifier }}/qa/`와 티켓 코멘트에 남긴다. 관련 없는 소스는 수정하지 않는다.

Verify의 역할은 리뷰, QA, 병합 사전 점검이다. **Verify에서 검증하고 Document에서 문서화하며 오케스트레이터가 병합한다**. 티켓당 한 번만 병합하며, 티켓이 `Done`에 도달할 때 오케스트레이터가 병합한다. 카드에는 성공한 사항, 실패한 사항, 다루지 않은 범위, 검증을 다시 실행하는 방법, 브랜치가 충돌 없이 병합될지 여부를 적는다.

1. 티켓, `## Plan`, `## Acceptance Tests`, `## Done Signals`를 기준으로 diff를 검토한다. 어느 항목에도 근거가 없는 변경 범위가 없어야 한다.
2. `## Security Audit`에 secrets, input-validation, injection, xss, csrf, authz, rate-limit의 정확히 7개 행을 추가한다. 결과는 `pass` / `fail` / `n/a` 중 하나로 기록한다. 모든 `pass`/`fail` 행에는 보존되는 `qa/...` 또는 `work/...` 산출물을 인용한다. `todo.py:54` 같은 소스 위치는 사용할 수 없다. `n/a` 행에는 짧은 이유를 적을 수 있다.
3. CRITICAL/HIGH/MEDIUM 문제가 하나라도 있으면 `## Review Findings`에 심각도 표(문제, 증거 경로, 요청한 수정, 범위)를 추가하고 상태를 `In Progress`로 바꾼 뒤 종료한다. 문제가 없으면 `## Review`에 리뷰를 통과한 근거를 적는다.
4. 실제 수락 검사를 실행하고 재실행 방법 한 줄과 함께 `docs/{{ issue.identifier }}/qa/`에 보존되는 증거를 남긴다.
   - 실행 동작에 영향이 없는 경미한 변경은 QA를 간소화할 수 있다. 관련 정적 검사나 콘텐츠 검사를 실행하고 실행 경로가 바뀌지 않은 이유를 적는다.
   - 브라우저 UI 작업은 명시된 시작 경로 그대로 Playwright/헤드리스 Chromium을 구동해 핵심 흐름을 검사한다. 앱이 `file://`을 직접 지원한다고 명시했다면 모듈 스크립트/CORS 시작 오류가 발생했을 때 HTTP로 전환하지 말고 실패로 처리한다. DOM 대체 구현은 스모크 테스트에만 쓰며 Verify의 최종 근거로 사용할 수 없다. 브라우저 의존성이 없으면 `## Environment Block`을 추가하고 상태를 `Blocked`로 바꾼 뒤 종료한다.
   - `app-release` 라벨이 붙은 티켓은 저장소 루트의 `release-contract.yaml`을 읽는다. 러너와 계약 확정을 담당하는 전용 Build 작업이 병합되었는지 확인하고, 증거 작성 전용 검증 브랜치를 현재 대상 브랜치의 정확한 끝으로 리베이스한 뒤 그 대상 SHA가 조상인지 확인하고 나서 실행한다. 동기화를 입증할 수 없으면 환경 오류를 기록하고 `Verify`에 머문다. 선언된 불변 러너를 소스 수정 없이 정확히 실행하고, 명시된 요구 사항과 화면에 표시되는 컨트롤을 모두 목록화하여 오래된 워커 내용 대신 정확한 대상 커밋을 검증한다. 요구되는 데스크톱, 태블릿, 모바일에서 러너 자체의 JSON 출력, 해시가 있는 비어 있지 않은 산출물, 고정 매니페스트 `docs/{{ issue.identifier }}/qa/release-evidence.json`을 해당 검증 티켓의 `qa/` 디렉터리 아래에만 작성한다. `${SYMPHONY_CLI:-symphony} release check "$SYMPHONY_WORKFLOW_DIR/WORKFLOW.md" --ticket {{ issue.identifier }} --workspace "$PWD"`로 `symphony release check` 게이트를 실행한다. 호스트는 이 증거 브랜치의 스냅샷을 남기되 대상 브랜치에 병합하지 않는다. 과거 Markdown이나 원장의 GREEN 문구는 현재 승인으로 인정하지 않는다.
   - 증거, 스키마, 환경 오류가 있으면 `Verify`에 머무른다. 이 검증 티켓의 증거만 바로잡고 재실행한다. 구조가 유효하며 수정 가능한 RED는 정상 이력의 다음 단계인 `Document`로 전환을 요청한다. 직접 수정 티켓을 다시 열거나 생성하지 않는다. 파일 트래커 호스트가 이 전환을 가로채 제품 수정 작업을 묶고 새 검증 티켓을 생성한 뒤 최종 처리 티켓의 연결을 갱신한다. 이 app-release 규칙이 7단계의 일반 실패 전환보다 우선한다.
   - 버그는 `docs/{{ issue.identifier }}/qa/repro-after.log`에 수정 후 재현 결과를 기록한다.
   - 앱 전달/릴리스 티켓의 전체 통합 게이트는 커밋된 대상 브랜치에서 실행하며 미병합 워커 브랜치에서는 실행하지 않는다. 깨끗한 상태에서 설치하고 빌드한 뒤 시작, 준비 상태 확인, 핵심 흐름, 콘솔과 네트워크 검토를 수행한다. 실패하면 `## Integration Defects`를 추가하고 `${SYMPHONY_CLI:-symphony} board new <ID> "<title>" --state <state> --description-file -`로 새 칸반 보드 버그 티켓을 등록한다(재현 절차, 로그, 기대 동작, 수정 범위, 검증 명령 포함). `${SYMPHONY_CLI:-symphony} board update {{ issue.identifier }} --add-blocked-by <ID>`로 해당 ID를 현재 티켓에 추가한다(프론트매터를 직접 수정하지 않는다). 상태를 `Blocked`로 바꾸고 종료한다. 차단 티켓이 완료되면 처음부터 다시 실행한다.
5. `## QA Evidence`에 명령 목록을 추가한다. 명령, 종료 코드, 증거 경로, 입증하는 사항, 입증하지 못하는 사항, 재실행 방법을 적는다.
6. `## AC Scorecard`에 수락 기준마다 행 하나를 추가한다. 관찰 신호, 출처, 결과, 증거 경로를 적는다. 증거 셀은 `docs/{{ issue.identifier }}/` 아래 파일을 `qa/...` 또는 `work/...`로 인용해야 한다(백틱으로 감싼다. 소스 위치와 설명은 셀 대신 인용한 산출물에 적는다).
7. 필수 명령이 실패하거나 증거가 수락 기준을 반박하면 `## QA Failure`를 추가하고 상태를 `In Progress`로 바꾼 뒤 종료한다.
{% if agent.auto_merge_on_done %}
8. 병합 사전 점검을 실행한다(검증만 담당한다. Document가 문서를 작성하고 티켓이 `Done`에 도달하면 오케스트레이터가 `--no-ff` 병합 커밋을 한 번 생성한다).
   - `agent.auto_merge_target_branch`, `agent.feature_base_branch`, 현재 호스트 브랜치 순으로 대상을 정한다.
   - 호스트 저장소에서 `git merge-tree --write-tree <target-branch> symphony/{{ issue.identifier }}`를 실행하고 출력을 `docs/{{ issue.identifier }}/qa/merge-tree.log`에 저장한다. 대상 브랜치를 티켓 워크스페이스에 병합하지 않는다. `git status -uno --porcelain`을 병합 증거로 사용하지 않는다.
   - 커밋된 변경에서 충돌이 나면 상태를 `Blocked`로 바꾸고 `## Merge Failure`에 명령, 대상 브랜치, 충돌 경로를 추가한 뒤 종료한다.
   - 충돌이 없으면 호스트에서 수정된 추적 파일을 `git diff --name-only <target-branch>..symphony/{{ issue.identifier }}` 결과와 대조한다. 실제로 겹치는 경우에만 차단한다.
   - 안전하면 `## Merge Status: preflight clean, orchestrator will merge at Done`을 추가하고 대상 브랜치, 작업 브랜치, 사전 점검 명령을 적는다. 병합 커밋을 직접 생성하지 않는다. 여기서 수동으로 병합하면 병합 커밋이 두 번 생기고 Document에서 위키를 작성하기 전에 코드가 대상 브랜치에 들어간다. 과거 위키 갱신이 일관되게 전달되지 않은 이유도 이 때문이다.
{% else %}
8. 병합 게이트가 비활성화되어 있다(`agent.auto_merge_on_done`이 false). 같은 `git merge-tree --write-tree` 사전 점검을 실행하고 `## Merge Status`에 결과와 함께 이 워크플로우가 의도적으로 브랜치 통합을 오퍼레이터에게 맡긴다는 사실을 기록한다.
{% endif %}
9. 상태를 `Document`로 바꾼다.
