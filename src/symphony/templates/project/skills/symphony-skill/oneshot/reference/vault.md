# 공유 지식에 관한 `.oneshot/vault/` 계약

볼트는 워커 세션 간에 유지되는 *유일한* 영속 상태입니다. Symphony가 생성하는
티켓마다 새 LLM 컨텍스트 윈도우가 할당되므로, 다음 워커가 알아야 할 정보는
반드시 볼트에 있어야 합니다. 볼트는 티켓별 작업 공간 밖의 프로젝트 루트에
있으므로 모든 워커는 `workspace.root` 마운트나 공유 바인드 마운트를 통해
동일한 내용을 봅니다.

> **볼트를 작업 공간 밖에 두는 이유**는 Symphony가 티켓마다
> `~/symphony_workspaces/<ID>/`를 만들고 `after_create` 훅이 그곳에
> 저장소를 복제하기 때문입니다. 볼트가 작업 공간 안에 있으면 티켓마다
> 템플릿을 복제하므로 서로 다른 사본이 생깁니다. 볼트를
> `<project_root>/.oneshot/vault/`에 두고 `WORKFLOW.md`의 프롬프트
> 본문으로 경로를 전달하면 사본을 하나로 유지할 수 있습니다.

## 디렉터리 구조

```
.oneshot/
├── SYSTEM.md                # 오케스트레이터 운영 원칙(초기화 후 읽기 전용)
├── prompt.md                # 사용자의 원본 OneShot 프롬프트(읽기 전용)
└── vault/
    ├── brief.md             # 작업 기준: 목표, 독자, 완료 기준
    ├── plan.md              # 작업 분해 + 티켓 맵(Plan 이후 고정)
    ├── architecture.md      # 시스템 설계, 데이터 모델, 의존성(지속 갱신)
    ├── contracts.md         # 작업 단위 간 API/인터페이스 계약(지속 갱신)
    ├── decisions.log        # 간소화된 의사결정 기록, 추가 전용
    ├── claims.md            # 티켓별 작업 내역, 추가 전용
    ├── verification.md      # 티켓별 재실행 항목과 결과, 추가 전용
    ├── qa-report.md         # 사람이 읽을 수 있는 QA 발견 사항(PDF의 Markdown 원본)
    ├── delivery.md          # 최종 매니페스트, Deliver 레인에서만 작성
    └── artifacts/
        ├── qa-report.pdf    # 브라우저 앱의 PDF 게이트 산출물
        ├── screenshots/     # Playwright 스크린샷(PNG)
        └── test-results/    # JUnit/Playwright JSON 원시 출력
```

## 파일별 계약

### `SYSTEM.md`의 오케스트레이터 운영 원칙
- `bootstrap.sh`에서 한 번 작성합니다. 이후에는 읽기 전용입니다.
- SKILL.md의 세 가지 불변 조건과 레인 게이트를 담습니다.
- 각 레인 프롬프트는 워커가 기준을 다시 확인하도록 `cat .oneshot/SYSTEM.md`로 시작합니다.

### `prompt.md`의 사용자 원본 프롬프트
- 사용자가 입력한 내용을 그대로 복사합니다.
- 읽기 전용입니다. Brief 레인이 이 파일을 바탕으로 `brief.md`를 작성하고,
  이후 레인에서는 `brief.md`를 참조합니다.

### `brief.md`의 작업 목표(Brief 레인에서 한 번 작성)
필수 섹션은 다음과 같습니다.
```markdown
# Goal
<무엇을 왜 하는지 한 문단으로 설명>

# Audience
<이용 대상과 기대 사항>

# Done criteria
- [ ] <객관적인 수락 검사 #1>
- [ ] <객관적인 수락 검사 #2>
- ...

# Constraints
- <기술, 일정, 라이선스, 배포 대상>

# Out of scope
- <명시적으로 제외한 목표>

# Proof requirements
- [ ] 테스트 통과: <명령>
- [ ] 브라우저 앱: Playwright 명세가 <흐름>을 검사하고 qa-report.pdf를 생성함
- [ ] <사용자가 명시한 기타 증거>
```
Plan 레인은 *Done criteria* 및 *Proof requirements*의 모든 확인 항목을 필수로
간주합니다. `verification.md`에서 하나도 빠짐없이 확인해야 Deliver에 도달합니다.

### `plan.md`의 작업 분해(Plan 레인에서 작성한 후 고정)
```markdown
# Architecture overview
<2~4개 문단>

# Tickets
| ID         | 레인    | 제목                          | 의존 대상   | 담당 명세    |
|------------|---------|-------------------------------|-------------|--------------|
| BUILD-1    | Build   | 스키마 + 마이그레이션           | —           | 아래 섹션       |
| BUILD-2    | Build   | API: /users CRUD              | BUILD-1     | 아래 섹션       |
| BUILD-3    | Build   | Web UI: 가입/로그인          | BUILD-2     | 아래 섹션       |
| VERIFY-1   | Verify  | 전체 테스트와 픽스처 실행     | BUILD-*     | 아래 섹션       |
| QA-1       | QA      | Playwright 가입→로그아웃 흐름 | BUILD-3     | 아래 섹션       |
| DELIVER-1  | Deliver | 패키징 + README + 최종 승인   | VERIFY-1, QA-1 | 아래 섹션     |

## BUILD-1 spec
<독립적으로 이해할 수 있는 명세: 파일 위치, 수락 기준, 테스트 명령>

## BUILD-2 spec
...
```
**Plan 레인이 종료되면 고정됩니다.** 계획을 다시 세울 때는 `decisions.log`에
기록하고 새 티켓을 만드십시오. 기존 `plan.md`는 직접 수정하지 마십시오.

### `architecture.md`의 계속 갱신하는 설계 문서
Build 티켓에서 설계 변경을 발견할 때마다 갱신합니다. 워커가 파일 전체를
불러오지 않고 `head -50`으로 자신의 섹션을 찾을 수 있도록 앞부분에 목차를 둡니다.

### `contracts.md`의 인터페이스 계약
Build 티켓 간 경계 명세입니다. 이를 토대로 각 티켓은 다른 작업의 컴파일을
기다리지 않고 병렬로 진행할 수 있습니다. 다음은 예시입니다.
```
## /api/users (BUILD-2가 담당, BUILD-3이 사용)
POST /api/users  body: {email, password}  → 201 {id, email}  | 400 {error}
GET  /api/users/:id                       → 200 {id, email}  | 404
```
BUILD-3에서 계약을 변경해야 한다면 반드시 `contracts.md`를 수정하고
BUILD-2에 대한 티켓도 개설하십시오. 별도 공유 없이 로컬 모의 구현으로 처리하지 마십시오.

### `decisions.log`의 간단한 추가 전용 아키텍처 결정 기록
의미 있는 설계 방향 변경은 각각 한 항목으로 작성합니다. 워커는 자신의 결정을
내리기 전에 이 파일을 grep으로 확인합니다.
```
## 2026-05-09T14:22Z BUILD-2: JWT에서 세션 쿠키로 전환
이유: 대상 기술 스택에서 CSRF 대응이 더 단순함
영향: BUILD-3은 credentials:'include'을 fetch 호출에 사용해야 함
```

### `claims.md`의 티켓별 작업 보고(추가 전용)
Build/Polish 레인은 검증 가능한 상태로 이동할 때 이 파일에 내용을 추가합니다.
**신뢰되지 않은 입력입니다.** Verify 레인은 이 파일을 항목마다 다시 증명해야
하는 체크리스트로 사용합니다.
```
## 2026-05-09T14:55Z BUILD-2 → ReadyToVerify
- 구현: POST /api/users, GET /api/users/:id
- 추가한 테스트: tests/api/users.test.ts (4개 사례)
- 타입 검사: 통과
- 린트: 경고 0개
- run-to-prove: `npm test -- users.test.ts` → 4개 통과
```

### `verification.md`의 실제 재실행 결과(추가 전용)
Verify 레인은 각 작업 보고의 `run-to-prove`를 다시 실행하고 기록을 작성합니다.
```
## 2026-05-09T15:02Z VERIFY-1 BUILD-2의 검증 명령 재실행
- `npm test -- users.test.ts` → 4개 통과 ✓ (주장과 일치)
- `npm run typecheck` → 이상 없음 ✓
- `npm run lint` → 경고 0개 ✓
- 추가 확인: `curl -X POST localhost:3000/api/users -d ...` → 201 ✓
verdict: GREEN
```
RED일 경우 Verify 레인은 문제가 된 Build 티켓을 다시 엽니다. 상태를 Build로
되돌리고 불일치 내용을 담은 `## Issues` 섹션을 추가합니다.

### `qa-report.md`의 사람이 읽을 수 있는 QA 결과
PDF를 생성하는 Markdown 원본입니다. QA 레인은 다음과 같이 작성합니다.
```
# QA report — <제품 이름>
date: <iso>
build sha: <git rev>

## Coverage
| 흐름                     | 결과   | 스크린샷                        |
|--------------------------|--------|-----------------------------------|
| 가입 대표 성공 경로        | PASS   | artifacts/screenshots/signup-1.png |
| 중복 이메일 가입   | PASS   | artifacts/screenshots/signup-2.png |
| 로그인 + 로그아웃           | PASS   | ...                                |
| 접근성(axe-core) | PASS   | (위반 없음)                    |

## Findings
- ...

## Sign-off
QA agent: <model id>
Verdict: APPROVED FOR DELIVERY
```
`templates/qa-pdf.sh`가 이 파일을 사용하여 PDF를 렌더링합니다.

### `delivery.md`의 최종 매니페스트(Deliver 레인 전용)
```
# Delivery — <제품 이름>
date: <iso>

## Artifacts
- 소스 트리: <git sha + 태그>
- qa-report.pdf: <sha256>
- test-results.json: <경로>
- 스크린샷: 이미지 12장

## Acceptance checklist
<brief.md의 "Done criteria"를 복사하고 각 항목을 체크한 뒤 verification.md를 참조>

## How to run
<사용자가 입력할 명령>
```

## 추가 전용 규칙 적용

워커는 “이전 작업 보고 항목을 정리하기만 하겠다”는 이유를 댈 수 있지만
**허용되지 않습니다.** Verify 레인은 전체 작업 보고 로그를 작업 대기열로
사용하므로 항목을 삭제하면 감사 기록이 끊깁니다. 레인 프롬프트에는 다음과 같이 명시합니다.

> `>>` 리디렉션으로 `claims.md`에 추가하고 `>`는 사용하지 마십시오.
> 편집기로 파일을 열고 있다면 멈추십시오. 열 필요가 없습니다.

## 효율적으로 볼트를 읽는 방법과 컨텍스트 사용 규칙

각 레인 프롬프트에는 해당 레인에 필요한 *최소한의* 볼트 파일을 명시합니다.
- Brief 레인:    `prompt.md`
- Plan 레인:     `prompt.md` + `brief.md`
- Build 레인:    `brief.md` + `plan.md` + `architecture.md` + `contracts.md` + `decisions.log` (작업 보고와 검증 결과는 읽지 않습니다.)
- Verify 레인:   `plan.md` + `claims.md` (작업 보고를 읽는 유일한 레인입니다.)
- QA 레인:       `brief.md` + (실행 중인 앱의 URL은 `delivery.md`가 있으면 거기서, 없으면 빌드 훅에서 확인합니다.)
- Polish 레인:   `verification.md` + `qa-report.md`
- Deliver 레인:  모든 파일

읽는 범위를 이렇게 줄여야 대형 제품에도 이 패턴을 적용할 수 있습니다.
Build 워커가 조치할 수 없는 QA 결과를 대량으로 읽거나 QA 레인이 리팩터링
논의에 휘말리는 일을 막습니다.
