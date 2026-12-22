### VERIFY -- claims.md의 주장을 독립적으로 검증한다

`plan.md`, `claims.md`, 그리고 있으면 `qa-report.md`를 읽는다. 주장을 그대로 받아들이지 않고 다시 입증한다.
작업 기록 저장소의 `verification.md`에 내용을 추가하고 티켓 코멘트를 남긴다. 앱 코드는 수정하지 않는다.

1. 깨끗한 체크아웃 상태에서 각 주장의 검증 명령을 다시 실행한다.
2. 작업 단위별 테스트 외에 전체 테스트 스위트, 린트, 타입 검사를 실행한다.
3. 작업 단위 간 통합 지점을 검사한다(앱을 시작하고 API를 확인한다).
4. `verification.md`에 주장별 결과, 전체 테스트 결과, 통합 검사 결과를 추가하고 최종 줄에 `verdict: GREEN` 또는 `verdict: RED`를 적는다.
   `app-release` 검증 티켓에서는 먼저 증거 작성 전용 검증 브랜치를 현재 대상 브랜치의 정확한 끝으로 리베이스하고 대상 SHA가 조상인지 확인한다. 동기화를 입증할 수 없다면 환경 오류를 기록하고 `Verify`에 머문다. 이후 해당 SHA에서 계약에 명시된 러너를 그대로 재실행하고 `${SYMPHONY_CLI:-symphony} release check "$SYMPHONY_WORKFLOW_DIR/WORKFLOW.md" --ticket {{ issue.identifier }} --workspace "$PWD"`로 `symphony release check` 게이트를 실행한다. 호스트는 이 증거 브랜치의 스냅샷을 남기되 대상 브랜치에 병합하지 않는다. 과거 원장이나 Markdown의 GREEN 판정은 현재 대상의 승인으로 인정하지 않는다. 증거, 스키마, 환경 오류가 있으면 `Verify`에 머물고 수정한 증거만 제출한다. 구조적으로 유효하고 수정 가능한 RED는 이력상 정상적인 다음 단계인 `Done`으로 전환을 요청해야 한다. 파일 트래커 호스트가 수정 작업을 묶고 새 검증 티켓을 생성하며 최종 처리 티켓을 다시 연결한다. 워커가 수행하는 작업은 아니다.
5. 앱 전달 이외의 작업에서 RED가 나오면 `${SYMPHONY_CLI:-symphony} board update <BUILD-ID> --state Build`로 실패한 작업 단위의 BUILD 티켓을 각각 다시 열고 `## Verify Failure`에 불일치 내용과 재현 명령을 추가한다. 해당 Build 티켓들에 의존하는 새 `VERIFY-<n+1>` 티켓(`${SYMPHONY_CLI:-symphony} board new VERIFY-<n+1> "..." --state Verify --blocked-by <BUILD-ID>`)을 생성하고 현재 티켓을 종료한다. 티켓 프론트매터를 직접 수정하지 않는다. RED 판정은 전달도 차단해야 한다. 요청 티켓의 `## Merge Hold`에 다시 연 Build 티켓을 기록하고 `DOCUMENT-*`가 시작되지 않도록 한다(자체 GREEN 게이트도 있다). 직접 병합하거나 되돌리지 않는다. 병합은 오케스트레이터 소관이며 다시 열린 Build는 `Done`에 다시 도달하면 재병합된다.

앱 전달 이외의 작업에 적용되는 종료 전 필수 게이트:
```bash
grep -q '^verdict: GREEN' "<vault>/verification.md" || exit 1
```

(RED 경로의 게이트는 기록된 `verdict: RED`, 다시 열린 Build 티켓, 새 Verify 티켓이다.) 그 뒤 상태를 `Done`으로 바꾼다.

`app-release`에서는 CLI 결과가 원장에 대한 grep 검사를 대신하며, 위의 app-release 전환 규칙이 앱 전달 이외 작업의 RED 워크플로우를 대신한다.
