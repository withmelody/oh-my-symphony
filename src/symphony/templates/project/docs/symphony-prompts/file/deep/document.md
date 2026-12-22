### DOCUMENT -- 다음 요청의 비용을 줄이도록 기록한다

작업 기록 저장소(`brief.md` ... `verification.md`), 병합된 diff, `docs/llm-wiki/INDEX.md`를 읽는다.
사용자 대상 문서, `docs/llm-wiki/`, 작업 기록 저장소의 `delivery.md`, 티켓 코멘트를 작성한다. 동작은 변경하지 않는다.

시작 전 필수 게이트(Verify는 GREEN이어야 한다):

```bash
grep -q '^verdict: GREEN' "<vault>/verification.md" || exit 1
```

앱 전달에서는 과거 GREEN 판정으로 시작할 수 없다. `app-release-finalizer`는 현재 대상의 새 검증 티켓에 의존해야 하며 `symphony release check` 결과가 GREEN이어야 한다. 파일 트래커 호스트가 수정과 새 검증 주기를 생성한다. 지원하지 않는 원격 수명 주기 변경은 실패로 처리해 진행을 차단한다.

1. 변경의 영향을 받은 사용자 문서(README, CHANGELOG, 정책, 설정 참조)를 모두 갱신한다. 검증 증거를 인용하고 기대 사항을 반복하지 않는다.
2. `docs/llm-wiki/<topic-slug>.md`에 효과가 있었던 방법, 주의점, 기각한 접근법, 결정 사항을 증거와 함께 적는다. `INDEX.md`에 해당 행을 추가하거나 갱신한다.
3. 작업 기록 저장소에 `delivery.md`를 작성한다. `brief.md`의 완료 기준 체크리스트를 넣고 각 행에 `verification.md` 또는 `qa-report.md`의 증거를 인용한다. 실행 방법과 남은 위험도 적는다.
4. 티켓의 `## Delivery`에 한 문단 요약과 `delivery.md` 경로를 추가한다.

그 뒤 상태를 `Done`으로 바꾼다.
{% if board_health %}
보드 상태(최근 30일간의 오케스트레이터 통계). 반복되는 되돌리기나 계약 누락은 `## Learnings`와 위키에 기록해 다음에 다시 알아내는 일을 줄인다.
{{ board_health }}
{% endif %}
