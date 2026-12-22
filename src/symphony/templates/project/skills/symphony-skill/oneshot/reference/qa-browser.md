# 브라우저 앱 QA의 Playwright, 스크린샷 및 PDF 게이트

`.oneshot/vault/.is_browser_app`이 있는 제품은 QA 레인에서 Playwright로
블랙박스 방식의 종단 간 검사를 수행하고 흐름의 단계별 스크린샷을 찍습니다.
Deliver 레인 게이트에 필요한 산출물로 *공식 승인된* QA 보고서 PDF를 생성합니다.

애플리케이션 릴리스에서는 `release-contract.yaml`에 지정된 러너를 선택하며
`package.json`으로 러너를 추정하지 않습니다. 정확한 러너 명령과 비어 있지 않은
해시가 기록된 모든 저장소 상대 경로 소스는 수정 불가능한 계약에 포함됩니다.
러너는 지정된 뷰포트에서 네이티브 구조화 결과와 비어 있지 않은 해시가 기록된
산출물을 생성한 뒤 엄격한 형식의 `docs/<verifier>/qa/release-evidence.json`을
작성해야 합니다. `EDIT-ME`나 자리표시자 선택자 또는 URL이 있는 명세는 실행 전에
거부됩니다. 수정이 실패하면 이 보고서를 재사용하지 않습니다. 새 검증 티켓에서
새로운 정확한 대상 SHA를 증명합니다.

> **PDF 게이트를 사용하는 이유**는 Markdown을 마지막 순간에 직접 수정하여
> 승인된 것처럼 기록할 수 있기 때문입니다. Markdown과 스크린샷으로 새 PDF를
> 렌더링하면 스냅샷을 만들 수 있습니다. SHA-256 해시를 `verification.md`에
> 기록하므로 이후 Markdown을 수정하면 게이트가 무효화됩니다. 올바른 해시와
> 일치하는 파일 바이트가 실제로 있어야 통과합니다.

## QA 레인의 산출물

```
.oneshot/vault/
├── qa-report.md                   # Markdown 원본(사람이 읽을 수 있고 버전으로 관리됨)
└── artifacts/
    ├── qa-report.pdf              # 게이트 산출물로 Deliver 레인이 존재 여부를 확인함
    ├── screenshots/
    │   ├── signup-1-empty-form.png
    │   ├── signup-2-validation-errors.png
    │   ├── signup-3-success-redirect.png
    │   ├── login-1-form.png
    │   ├── login-2-dashboard.png
    │   └── ...
    └── test-results/
        ├── results.json           # Playwright JSON 리포터 출력
        └── trace.zip              # 실패 시 Playwright 트레이스
```

## Playwright 명세의 검증 범위

QA 레인은 `brief.md`의 “Proof requirements”와 “Done criteria”를 읽고 사용자가
확인할 수 있는 항목별로 Playwright 테스트를 만듭니다. 필수 범위는 다음과 같습니다.

1. **정상 경로** — `brief.md`의 Audience 섹션에 있는 모든 주요 사용자 유형의 정상 흐름을 처음부터 끝까지 테스트합니다.
2. **중요한 경계 사례** — 최소 범위는 빈 입력, 길이 제한을 넘는 입력, 중복 제출, 흐름 중 네트워크 장애(`route.abort()` 사용), 흐름 중 뒤로 가기입니다.
3. **인증 경계** — 인증이 범위에 포함되는 경우 미인증 상태에서 보호된 경로에 접근하면 로그인으로 이동하고 로그아웃은 실제로 세션을 무효화해야 합니다.
4. **접근성** — 정상 경로에 있는 모든 페이지에서 `axe-playwright` 검사를 실행하고 `serious` 또는 `critical` 위반 시 실패 처리합니다.
5. **시각적 증빙** — 렌더링된 DOM을 바꾸는 모든 테스트 단계에서 `page.screenshot({ fullPage: true })`를 호출해 `artifacts/screenshots/`에 저장합니다.

`templates/playwright-qa.spec.ts`의 기본 틀에 다섯 범주가 모두 구현되어 있습니다.
URL과 선택자를 제품에 맞추되 범주를 삭제하지 마십시오. 앱 릴리스에서는 Verify 전
전용 Build 작업에서 네이티브 러너와 `release-contract.yaml`의 해시를 확정하며,
제품에 맞춘 수정도 그때 수행합니다. QA는 커밋된 내용을 수정 없이 실행합니다.
러너를 바꿔야 하면 해당 Build 작업을 다시 열고 새 대상에 연결된 릴리스 검증 티켓을
만들어야 합니다.

## 스크린샷 파일명 규칙

`<flow>-<step-number>-<short-description>.png`

예시 파일명은 `signup-1-empty-form.png`, `checkout-3-stripe-modal.png`,
`a11y-2-dashboard.png`입니다. QA 보고서의 검증 범위 표에서 경로를 그대로
인용하므로 이 규칙을 지켜야 합니다. 경로가 잘못되면 보고서에 문제가 생깁니다.

## 의존성을 추가하지 않는 PDF 렌더링 방법

`templates/qa-pdf.sh`는 QA 명세 실행에 이미 사용하는 Playwright 자체로
Markdown 보고서를 PDF로 렌더링합니다. 흐름은 다음과 같습니다.

```
qa-report.md  ─marked─▶  qa-report.html  ─Playwright page.pdf()─▶  qa-report.pdf
                ▲
                절대 경로를 사용해 스크린샷을 <img src="…">로 삽입
```

이 방식은 설치 규모가 크고 버전 변경에 취약한 일반 PDF 도구 조합
(`pandoc + wkhtmltopdf + LaTeX`)이 필요 없습니다. QA 명세에 Playwright가
이미 필요하므로 의존성이 추가되지 않습니다.

스크립트는 PDF 메타데이터(Title, Subject, Producer, CreationDate)를 작성하고
스크린샷을 본문에 삽입합니다. 기본 용지는 A4이며 여백은 18mm입니다.

## QA 보고서 형식

```markdown
# QA 보고서 — <brief.md의 제품 이름>

| 필드         | 값                                  |
|--------------|----------------------------------------|
| 날짜         | 2026-05-09T15:42Z                      |
| Build SHA    | abc1234                                |
| 브랜치       | main                                   |
| QA 에이전트  | claude-opus-4-7 (OneShot 경로)      |
| 명세 파일    | tests/e2e/qa.spec.ts                   |
| 전체 테스트  | 14                                     |
| 통과         | 14                                     |
| 실패         | 0                                      |

## 1. 대표 성공 경로

### 1.1 가입 → 대시보드(익명 사용자)
| 단계 | 동작 | 기대 결과 | 실제 결과 | 스크린샷 |
|------|--------|----------|--------|------------|
| 1 | /signup 방문 | 빈 폼 표시 | ✓ 표시됨 | `signup-1-empty.png` |
| 2 | 유효한 인증 정보를 입력하고 제출 | /dashboard로 리디렉션 | ✓ 302 → /dashboard | `signup-2-success.png` |
| 3 | 대시보드 인사말 확인 | “Hi, <user>!” 표시 | ✓ 표시됨 | `signup-3-dashboard.png` |

(대표 성공 경로마다 반복)

## 2. 경계 사례

| 사례 | 기대 결과 | 실제 결과 | 스크린샷 |
|------|----------|--------|------------|
| 빈 가입 폼 | 유효성 검사 오류 표시 | ✓ | `signup-edge-empty.png` |
| 중복 이메일 | “Already registered” 오류 | ✓ | `signup-edge-dup.png` |
| 제출 중 네트워크 연결 끊김 | 재시도 버튼 표시 | ✓ | `signup-edge-netfail.png` |

## 3. 인증 경계
...

## 4. 접근성(axe-core)
| 페이지       | 위반(심각 이상)        | 참고 |
|--------------|-----------------------|-------|
| /            | 0                     | 이상 없음 |
| /signup      | 0                     | 이상 없음 |
| /dashboard   | 1                     | 중간 심각도 1건(건너뛰기 링크 누락), 차단 사유 아님 |

## 5. 성능 스모크 테스트(선택이지만 권장)
| 페이지 | LCP | CLS | TBT |
|------|-----|-----|-----|
| /    | 1.2s | 0.04 | 80ms |

## Findings
- (없음 / 목록)

## Sign-off
QA agent: claude-opus-4-7
검증 대상: <git sha>
PDF 렌더링 시각: 2026-05-09T15:43Z
sha256: <qa-pdf.sh에서 해시를 계산하고 verification.md에 기록>

Verdict: APPROVED FOR DELIVERY
```

승인 블록의 마지막 줄은 Deliver 게이트에서 grep으로 찾는 리터럴 트리거인
`^Verdict: APPROVED FOR DELIVERY`입니다.

## Deliver 레인이 PDF를 사용하는 방법

```bash
# Inside Deliver lane prompt's gate
if [ -f .oneshot/vault/.is_browser_app ]; then
  test -s .oneshot/vault/artifacts/qa-report.pdf || { echo "QA PDF missing"; exit 1; }
  expected=$(grep -o '[0-9a-f]\{64\}' .oneshot/vault/verification.md | tail -1)
  actual=$(shasum -a 256 .oneshot/vault/artifacts/qa-report.pdf | awk '{print $1}')
  [ "$expected" = "$actual" ] || { echo "QA PDF hash mismatch — possible tampering"; exit 1; }
  grep -q '^Verdict: APPROVED FOR DELIVERY' .oneshot/vault/qa-report.md \
    || { echo "QA verdict not APPROVED"; exit 1; }
fi
```

검사에 하나라도 실패하면 Deliver 티켓은 구체적인 `## Blocker` 섹션과 함께
`Blocked`로 이동합니다. 게이트를 통과하거나 `agent.max_turns`에 도달할 때까지
Symphony는 다음 폴링에서 재시도합니다.

## 사용자의 `qa-engineer` 스킬을 적용하는 경우

`qa-engineer` 스킬은 사용자 회사의 기술 환경에 *배포된* 개발, 스테이징,
운영 환경을 위한 것입니다. 다음 경우에는 localhost Playwright 흐름 대신
해당 스킬을 사용하십시오.

- `brief.md`의 “How to run”이 `localhost:*`가 아닌 사내 배포 URL(예: `https://app.example.com`)을 가리킵니다.
- 제품을 빌드하는 데서 그치지 않고 실제 환경에 배포합니다.

이 경우 QA 레인 프롬프트에서 다음과 같이 지시하십시오.
1. 배포 URL을 대상으로 `qa-engineer` 스킬을 실행합니다.
2. 스킬의 산출물을 `.oneshot/vault/artifacts/`에 복사합니다.
3. 해당 산출물에서 같은 형식의 `qa-report.md`와 `qa-report.pdf`를
   렌더링하여 기존 Deliver 게이트 로직을 그대로 사용할 수 있게 합니다.

그 결과 증빙을 수집하는 방법과 상관없이 같은 게이트를 사용합니다.

## 피해야 할 패턴

| 증상 | 원인 | 해결 방법 |
|------------------------------------------------|-----------------------------------------------|--------------------------------------------------|
| 테스트를 실행하지 않았는데 PDF가 존재합니다. | QA 에이전트가 명세를 실행하지 않은 채 Markdown을 작성했습니다. | qa-pdf.sh는 `artifacts/test-results/results.json`을 요구합니다. 파일이 없으면 렌더링을 거부하십시오. |
| 스크린샷에 흰 화면만 표시됩니다. | 앱이 준비되기 전에 스크린샷을 찍었습니다. | `page.screenshot()`을 호출하기 전에 반드시 `await expect(locator).toBeVisible()`을 실행하십시오. |
| 실행할 때마다 스크린샷 크기가 다릅니다. | 기본 뷰포트가 바뀌었습니다. | `playwright.config.ts`: `use: { viewport: { width: 1440, height: 900 } }` |
| QA에서 승인했는데 기능이 동작하지 않습니다. | 명세가 정상 경로만 다룹니다. | 경계 사례 섹션을 필수로 지정하고 누락 시 리뷰어가 PR을 거부하십시오. |
| Deliver 게이트의 해시 검사가 계속 실패합니다. | PDF를 렌더링한 후 qa-report.md를 수정했습니다. | PDF를 다시 렌더링하고 승인 후에는 Markdown을 수정하지 마십시오. |
