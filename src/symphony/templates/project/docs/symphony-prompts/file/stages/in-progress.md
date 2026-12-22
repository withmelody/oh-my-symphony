### IMPLEMENT -- 변경하고 검증에 필요한 근거를 남긴다

소스, 테스트, `docs/{{ issue.identifier }}/work/`, 티켓 코멘트를 작성하고 테스트와 포매터를 실행한다. 푸시, 병합, PR 생성은 금지한다. 병합 게이트는 Verify가 담당한다. 처음 보는 검증자가 추측 없이 확인할 수 있는 최소한의 올바른 변경을 수행한다.

1. `docs/llm-wiki/INDEX.md`가 있으면 먼저 읽는다. 저장소를 광범위하게 검색하기 전에 기존 지식을 활용한다. CLI가 지원한다면 광범위한 조사나 검증은 새 컨텍스트를 가진 서브에이전트에 위임한다.
2. 소스를 수정하기 전에 다음 항목을 작성하거나 갱신한다.
   - `## Plan` -- 사용자 목표, 변경 전 상태, 목표 상태, 구체적인 작업 단계.
   - `## Acceptance Tests` -- 수락 기준마다 증거 하나씩(관찰 신호와 명령 또는 산출물).
   - `## Done Signals` -- Verify에서 실제로 확인해야 할 상태와 여전히 `Not proven`으로 남을 항목.
   - `## Difficulty` -- `trivial` / `standard` / `complex` 중 하나와 한 줄 근거.
3. TDD를 적용한다. 실패하는 테스트를 작성하고 통과시킨 다음 리팩터링한다. 테스트나 명시적인 `chore` 근거 없이 제품 코드를 작성하지 않는다.
4. `docs/{{ issue.identifier }}/work/` 아래에 작업 기록을 파일로 하나 이상 남긴다.
5. `## Implementation`에 변경 사항, 접근법을 택한 이유, 기각한 대안을 추가한다.
6. null, 빈 값, 경계값, 오류 경로를 다시 점검한 뒤 `## Self-Critique`에 위험, 확인하지 않은 항목, Verify에서 중점적으로 볼 사항을 추가한다.
   - `file://`을 직접 지원하는 정적 브라우저 앱은 `file://`에서 시작되어야 한다. 수락 경로가 HTTP로 제공된다고 명시되지 않았다면 `<script type="module">` 또는 동적 `import()`를 사용하지 않는다.
7. `## Pipeline Route`를 추가한다. 항상 `Verify`로 보낸다. 실행 동작에 영향이 없는 경미한 변경에 간소화된 QA를 적용할 수 있다면 기록하되 Verify는 건너뛰지 않는다.
8. 상태를 `Verify`로 바꾼다.

되돌아온 경우 `$SYMPHONY_REWIND_SCOPE`에 `## Review Findings` 또는 `## QA Failure`의 JSON 행이 들어 있을 수 있다. 추가 파일이 필요한 이유를 한 줄짜리 `## Scope Expansion`으로 설명한 경우를 제외하고 이번 턴은 해당 행의 범위로 제한한다.
