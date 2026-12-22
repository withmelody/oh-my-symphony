### QA -- 블랙박스 방식으로 동작을 증명한다

`brief.md`의 증명 요구 사항과 `plan.md`를 읽고 개요대로 앱을 실행해 확인한다.
작업 기록 저장소에 `qa-report.md`, 스크린샷과 산출물을 작성하고 티켓 코멘트를 남긴다. 테스트 명세 이외의 앱 코드는 수정하지 않는다.

1. 사용자 관점에서 앱을 조작한다. 사용자 유형별 대표 성공 경로, 경계 사례(빈 값/크기 초과/중복/뒤로 가기), 범위에 포함된 접근성을 검사한다.
2. 브라우저 앱은 명시된 시작 경로 그대로 Playwright/헤드리스 Chromium을 사용한다. 화면에 보이는 단계마다 스크린샷을 한 장 남긴다. DOM 대체 구현은 스모크 테스트에만 사용한다.
   앱 전달에서는 요구되는 데스크톱, 태블릿, 모바일 환경에서 계약에 지정된 러너를 정확한 대상 SHA로 직접 실행한다. 러너 자체의 JSON 출력과 해시가 있는 비어 있지 않은 산출물을 `docs/<verifier>/` 아래에 저장한 뒤 엄격한 형식의 `docs/<verifier>/qa/release-evidence.json`을 작성한다. 원장의 판정으로 대체하지 않는다.
3. `qa-report.md`에 흐름별 결과, 증거 경로, 재실행 방법을 적는다. 마지막 줄은 정확히 `Verdict: APPROVED` 또는 `Verdict: BLOCKED` 중 하나여야 한다.
4. BLOCKED이면 `${SYMPHONY_CLI:-symphony} board update <BUILD-ID> --state Build`로 문제를 일으킨 BUILD 티켓을 다시 연다. 해당 티켓의 `## QA Failure`에 재현 절차를 추가하고 판정 줄을 `Verdict: BLOCKED`로 유지한다. 다른 티켓의 프론트매터를 직접 수정하지 않는다.

종료 전 필수 게이트:
```bash
grep -q '^Verdict: ' "<vault>/qa-report.md" || exit 1
```

그 뒤 상태를 `Done`으로 바꾼다.
