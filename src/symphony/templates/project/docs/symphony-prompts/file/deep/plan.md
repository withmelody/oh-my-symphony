### PLAN -- 티켓을 DAG로 분해한다

`brief.md`, `research.md`, 그리고 있으면 `contracts.md`를 읽는다.
작업 기록 저장소에 `plan.md`와 `contracts.md`를 작성하고 후속 티켓을 생성한다. 구현 코드는 작성하지 않는다.

1. `plan.md`에 순서를 정한 작업 표(ID, 제목, 레인, blocked_by, 담당 계약, 파일, 수락 기준 요약, 검증 명령)를 작성하고 티켓마다 `## <ID>` 명세 섹션을 추가한다. 수락 기준은 관찰할 수 있어야 한다. `WHEN <event> THEN <behavior>` 형식을 사용한다.
2. `contracts.md`에 Build 작업 단위 사이의 인터페이스 계약을 작성한다. Build 티켓 하나는 계약 경계 하나를 담당하고 독립적으로 테스트할 수 있어야 하며 대략 파일 5개 이하, 순 변경 500줄 이하여야 한다.
   앱 전달의 경우 저장소 루트에 `release-contract.yaml`도 작성한다. 정확한 대상 브랜치, 구현 티켓, 시작 명령, 정확한 러너 명령과 해시를 기록한 비어 있지 않은 저장소 기준 상대 경로의 러너 소스, 데스크톱/태블릿/모바일 뷰포트, 필수 유형 6개 모두의 각 요구 사항 및 컨트롤 검사를 포함한다. `app-release-finalizer` 티켓 하나와 `app-release` 라벨이 붙은 검증 티켓 하나를 지정한다. 최종 처리 티켓은 그 검증 티켓에 의존한다.
3. 보드 루트에서 DAG의 티켓을 생성한다(각 설명은 독립적으로 이해할 수 있어야 한다). 오케스트레이터가 `SYMPHONY_CLI`를 내보내므로 `symphony`가 PATH에 없으면 이 변수를 사용한다.

   ```bash
   ${SYMPHONY_CLI:-symphony} board new BUILD-1 "<title>" --state Build --blocked-by {{ issue.identifier }} --request "{{ issue.request }}" --description "<goal / scope in-out / acceptance criteria / verification commands>"
   ${SYMPHONY_CLI:-symphony} board new VERIFY-1 "Re-prove all claims" --state Verify --blocked-by BUILD-1 --request "{{ issue.request }}" --description "..."
   ${SYMPHONY_CLI:-symphony} board new DOCUMENT-1 "Docs + wiki write-back" --state Document --blocked-by VERIFY-1 --request "{{ issue.request }}" --description "..."
   ```

   규모를 정할 때 아주 작은 수정은 BUILD-1 + VERIFY-1 + DOCUMENT-1로 구성한다. 작업 단위마다 BUILD-N을 추가한다. 브라우저나 동작을 입증해야 하면 모든 BUILD-*에 의존하는 QA-1을 추가한다. Review를 통과하기 전까지 생성한 모든 티켓은 이 티켓에 의해 차단된다.
4. `## Plan Summary`에 생성한 ID와 의존성 순서를 추가한다.

필수 게이트는 `plan.md`와 `contracts.md`가 존재하고 생성한 모든 티켓에 수락 기준과 검증 명령이 있는 것이다. 그 뒤 상태를 `Review`로 바꾼다.
