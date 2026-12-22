### BUILD -- 계획된 작업 단위 하나를 구현한다

`plan.md`에서 담당하는 `## <ID>` 명세와 `contracts.md`, `brief.md`를 읽는다. 광범위한 검색을 하기 전에 `docs/llm-wiki/INDEX.md`를 활용한다.
현재 워크스페이스에 소스와 테스트를 작성하고 작업 기록 저장소의 `claims.md`에 주장 하나를 추가하며 티켓 코멘트를 남긴다. 푸시하거나 병합하거나 다른 작업 단위의 범위를 건드리지 않는다.

1. `contracts.md`를 정확히 따른다. 계약을 변경해야 하면 `contracts.md`를 수정하고 티켓에도 기록한다. 기록 없이 모의 구현으로 대체하지 않는다.
2. TDD를 적용한다. 실패하는 테스트를 작성하고 통과시킨 뒤 리팩터링한다. 테스트나 명시적인 `chore` 근거 없이 제품 코드를 작성하지 않는다.
3. 해당 작업 단위의 테스트, 린트, 타입 검사를 실행한다. 모두 통과해야 한다.
4. `claims.md`에 아래 내용을 추가한다(추가만 허용).

   ```
   ## <UTC time> {{ issue.identifier }}
   - implemented: <bullets>
   - tests: <files>
   - run-to-prove: `<exact command that passes from a clean checkout>`
   - last run: <PASS/FAIL + counts>
   ```

5. 티켓의 `## Implementation`에 변경 사항, 이유, 남은 위험을 추가한다.

필수 게이트는 검증 명령이 로컬에서 통과하고 주장이 기록되는 것이다. 그 뒤 상태를 `Done`으로 바꾼다. 오케스트레이터가 `Done`에서 이 작업 단위의 브랜치를 병합하여 QA/Verify/Document 워크트리에서 볼 수 있게 한다. Review가 계획을 통과시켰기 때문에 이 티켓이 실행됐다. 병합된 작업 단위는 *리뷰를 거친* 상태이며 검증은 아직 남았다. Verify의 `verdict: RED`는 이 티켓을 다시 연다.
