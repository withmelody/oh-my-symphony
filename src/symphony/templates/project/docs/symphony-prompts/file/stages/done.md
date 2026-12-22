### DONE -- 읽기 쉬운 최종 보고서

최종 단계다. Verify는 통과했고 `## Merge Status`를 기록했으며, Document는 위키 갱신 내용과 전달 보고서를 작성했다. 티켓 코멘트만 작성하고 읽기 전용 명령만 실행한다. 소스는 수정하지 않는다.

1. `## As-Is -> To-Be Report`에 다음 하위 섹션을 정확히 포함한다.
   - `### Goal` -- 사용자가 얻는 결과를 쉬운 말로 설명한다.
   - `### As-Is` / `### To-Be` -- 기존 동작과 바뀐 동작을 각각 증거와 함께 설명한다.
   - `### Reasoning` -- 접근법, 절충점, 미룬 후속 작업.
   - `### Evidence` -- Verify 명령과 종료 코드, `docs/{{ issue.identifier }}/reproduce|work|qa/` 산출물 경로.
   - `### Not Covered` -- 남은 위험이나 후속 작업 또는 `none`.
   - `### How To Re-run` -- 정확한 명령 또는 증거 경로.
2. 대상 브랜치와 병합 증거를 확인하는 `## Merge Status`를 추가한다. Verify가 병합 증거를 남기지 않았다면 꾸며내지 말고, `## Merge Missing`을 추가하고 상태를 `Blocked`로 바꾼 뒤 종료한다.
3. `hooks.after_done`은 `WORKFLOW.md`에 설정되어 있으면 자동으로 실행된다. 상태를 `Done`으로 유지하고 종료한다.
