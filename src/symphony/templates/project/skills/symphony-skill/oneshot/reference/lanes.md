> **기준 파일**은 `templates/WORKFLOW.oneshot.md`입니다. 레인 프롬프트는
> 이 파일을 기준으로 합니다. 이 문서는 그렇게 구성한 *이유*와 레인의 동작을
> 요약하여 설명합니다. 이 문서와 템플릿의 설명이 서로 다르면 템플릿을 따르십시오.
>
> **참고**: Symphony는 이후 이 레인 모델을 8개 레인의 내장 **deep**
> 프리셋(`Intake → Research → Plan → Review → Build → QA →
> Verify → Document`, 프롬프트 위치는 `docs/symphony-prompts/file/deep/`)으로
> 제공하기 시작했습니다. 이 폴더의 설명과 실제 배포된 동작이 다르면 최신 형태인
> deep 프리셋을 따르십시오.

# 일곱 레인의 정의와 상태별 프롬프트

이 스킬은 Symphony의 `tracker.active_states`와 레인별 프롬프트 규칙으로
각 레인에 개별 지침을 제공합니다. 최신 Symphony 워크플로는 이 규칙을
`prompts.base`와 `prompts.stages` 파일로 나눌 수 있습니다. 번들로 제공되는
OneShot 템플릿은 단일 파일만으로 초기화할 수 있도록 기존 인라인 Liquid 본문을
사용합니다. 어떤 방식을 사용하든 워커는 현재 상태에 맞게 렌더링된 프롬프트만
보므로 적은 컨텍스트로 역할을 분리할 수 있습니다.

## 레인 순서

```
Brief → Plan → Build → Verify → QA → Polish → Deliver
                ▲                         │
                └─── Polish reopens ──────┘
```

QA에서 문제를 발견하면 Polish가 Build 티켓을 다시 열 수 있습니다. Verify는
보고된 결과를 재현하지 못하면 Build 티켓을 다시 열 수 있습니다. 나머지 단계는
모두 순방향으로 진행합니다.

## 레인별 역할

| 레인     | 읽기(볼트) | 쓰기(볼트) | 종료 시 상태 | 종료 전 필수 게이트 |
|----------|------------|------------|---------------|---------------------|
| Brief    | `prompt.md` | `brief.md` | `Plan` | brief.md에 필수 섹션이 모두 있음 |
| Plan     | `prompt.md`, `brief.md` | `plan.md`, `architecture.md`, `contracts.md`, *Build/Verify/QA/Deliver 티켓 N개를 생성* | `Done`(이 티켓) | plan.md의 티켓 표 완성 |
| Build    | `brief.md`, `plan.md`, `architecture.md`, `contracts.md`, `decisions.log` | 작업 공간의 코드와 `claims.md`에 항목 추가 | `Verify` | 로컬 테스트 통과 및 작업 보고 작성 |
| Verify   | `plan.md`, `claims.md` | `verification.md`에 추가 | `QA`(웹이면) 또는 `Polish`(그 외) **또는** Build를 다시 열어 `Build`로 이동 | 작업 보고를 모두 재실행하고 판정 작성 |
| QA       | `brief.md`, 실행 중인 앱 | `qa-report.md`, `artifacts/screenshots/*`, `artifacts/qa-report.pdf` | `Polish` **또는** Build를 다시 열어 `Build`로 이동 | qa-report.pdf가 존재하고 SHA-256 해시가 기록됨 |
| Polish   | `verification.md`, `qa-report.md` | `decisions.log`에 추가하고 필요한 경우 수정 티켓 생성 | `Deliver` | 미해결 중요 발견 사항 없음 |
| Deliver  | 모든 파일 | `delivery.md` | `Delivered` | Bash 게이트(아래 참조) |

## Deliver 게이트의 Bash 코드

```bash
set -e
test -s .oneshot/vault/brief.md
test -s .oneshot/vault/plan.md
test -s .oneshot/vault/verification.md
grep -q '^verdict: GREEN' .oneshot/vault/verification.md || { echo "verify not green"; exit 1; }
if [ -f .oneshot/vault/.is_browser_app ]; then
  test -s .oneshot/vault/artifacts/qa-report.pdf
  grep -q '^Verdict: APPROVED FOR DELIVERY' .oneshot/vault/qa-report.md
fi
```

이 블록을 Deliver 레인의 프롬프트(`templates/WORKFLOW.oneshot.md` 참조)에
붙여 넣으면 게이트 검사가 기계적으로 이루어집니다. 셸의 종료 코드가 0이 아니면
에이전트가 `Delivered`로 표시할 수 없으며 게이트를 통과하거나
`agent.max_turns`에 도달할 때까지 Symphony가 티켓을 재시도합니다.

## 레인별 프롬프트

번들에 포함된 단일 파일 부트스트랩 `templates/WORKFLOW.oneshot.md`의 프롬프트 본문입니다.
수동으로 관리하는 보드에서는 `{% if issue.state == ... %}` 분기마다
`prompts.stages` 아래에 파일을 만들고 공통 "ALWAYS START BY" 블록을
`prompts.base`에 둘 수 있습니다.

오케스트레이터는 티켓 상태가 바뀔 때마다 첫 턴 프롬프트를 새로 구성합니다.
외부 프롬프트 파일을 사용할 때는 `prompts.base`와 현재 상태의 단계 파일을
결합합니다. 인라인 템플릿은 현재 `issue.state`를 사용해 같은 본문을 다시 렌더링합니다.

```liquid
티켓 {{ issue.identifier }}: {{ issue.title }}을 담당하는 Symphony OneShot 워커입니다.
현재 레인은 {{ issue.state }}입니다.

항상 다음 작업으로 시작하십시오:
  cat .oneshot/SYSTEM.md            # 3 invariants — re-anchor every turn
  cat .oneshot/vault/brief.md 2>/dev/null || true

The vault is at .oneshot/vault/ in the project root (NOT inside this workspace).
볼트는 프로젝트 루트의 .oneshot/vault/에 있습니다(이 작업 공간 안에 있지 않습니다).
claims.md, verification.md, decisions.log는 추가 전용입니다. `>>`로 리디렉션하십시오.

----- 레인별 지침 -----

{% if issue.state == "Brief" %}
Brief 레인입니다. 사용자의 원본 프롬프트를 구조화된 브리프로 변환하십시오.
입력: .oneshot/prompt.md
출력: .oneshot/vault/brief.md (섹션: Goal, Audience, Done criteria, Constraints, Out of scope, Proof requirements)
완료 기준은 반드시 객관적이어야 합니다(실행할 수 있는 명령, 존재해야 하는 파일, 확인할 수 있는 동작).
브라우저 앱의 Proof requirements 섹션에는 기본 사용자 흐름을 검증하는 Playwright 명세가 반드시 포함되어야 합니다.
If the app appears to be a web/browser app (HTML, React, Vue, Svelte, Next, etc.), `touch .oneshot/vault/.is_browser_app`.
When done: set this ticket's state to `Plan` AND create the next ticket:
완료 시 이 티켓의 상태를 `Plan`으로 설정하고 다음 티켓을 생성하십시오:
  symphony board new PLAN-1 "Decompose into work tickets" --priority 1
이후 kanban/{{ issue.identifier }}.md를 편집하고 state: Done으로 전환한 뒤 `## Resolution`을 추가하십시오.
{% elsif issue.state == "Plan" %}
Plan 레인입니다. 완전한 작업 분해만 수행하십시오.
입력: .oneshot/vault/brief.md, .oneshot/vault/prompt.md
출력:
  .oneshot/vault/plan.md          # 티켓 표와 티켓별 명세 섹션
  .oneshot/vault/architecture.md  # 시스템 설계, 구성 요소, 데이터 모델
  .oneshot/vault/contracts.md     # Build 작업 간 인터페이스 계약
plan.md의 Build/Verify/QA/Deliver 티켓을 각각 다음과 같이 생성하십시오:
  symphony board new BUILD-N "<title>" --priority 2 \
    --description "$(cat <<'EOF'
Goal:
- <one outcome this ticket owns>

Scope:
- In: <files, flows, components, APIs>
- Out: <nearby work this ticket must not touch>

Dependencies:
- blocked_by: <ids or none>
- Contract: <contracts.md section owned or consumed>
- Plan anchor: .oneshot/vault/plan.md §BUILD-N

Acceptance criteria:
- WHEN <event> THEN <observable behavior>
- IF <edge/error case> THEN <observable behavior>

Verification:
- <focused command>
- <lint/type/build/full-suite command if relevant>

Done evidence:
- Append a claims.md, verification.md, QA, or delivery entry as appropriate.
EOF
)"
보드의 설명이 워커 프롬프트가 됩니다. `plan.md`를 참조할 수 있지만 설명에도
목표, 범위, 의존성, 수락 기준, 검증, 완료 증빙이 있어야 합니다.
작업 표의 순서대로 레인별 티켓 번호를 부여하고, 같은 순서로 `symphony board new`를
실행하십시오. 티켓 번호는 Symphony에서 배정 순서를 나타내는 메타데이터입니다.
나중 작업에 더 작은 번호를 부여하지 마십시오.
다른 티켓에 의존하는 BUILD 티켓은 칸반 파일의 프론트매터에 blocked_by를 설정하십시오.
모든 티켓을 만든 뒤 이 티켓의 상태를 `Done`으로 설정하십시오(이것으로 Plan 티켓 자체가 종료됩니다).
제약: 구현 코드는 직접 작성하지 마십시오. 구현을 시작했다면 멈추십시오.

{% elsif issue.state == "Build" %}
작업 한 단위를 맡은 Build 레인 워커입니다.
입력: .oneshot/vault/brief.md, plan.md (자신의 §섹션만 읽으십시오), architecture.md, contracts.md, decisions.log
출력: 이 작업 공간의 코드와 .oneshot/vault/claims.md에 추가한 항목
작업 흐름:
  1. `plan.md`를 읽고 §{{ issue.identifier }}의 명세를 찾으십시오.
  2. 구현하십시오. contracts.md를 정확히 따르십시오. 계약 변경이 필요하면 contracts.md를 수정하고 해당 작업을 맡은 티켓에 대한 별도 티켓을 개설하십시오. 공유 없이 모의 구현으로 처리하지 마십시오.
  3. 구현한 작업의 테스트를 작성하고 실행하십시오. 반드시 통과해야 합니다.
  4. 프로젝트에 타입 검사와 린트 검사가 있으면 실행하십시오.
  5. run-to-prove 명령과 함께 claims.md에 추가하십시오:
       cat >> .oneshot/vault/claims.md <<EOF
       ## $(date -u +%FT%TZ) {{ issue.identifier }} → ReadyToVerify
       - <what you implemented>
       - tests: <files added/modified>
       - run-to-prove: \`<exact command(s)>\`
       - last run: <PASS/FAIL + counts>
       EOF
  6. 상태를 `Verify`로 설정하십시오. 별도 워커의 작업이므로 Verify 티켓을 종료하지 마십시오.
설계 변경이 필요하다는 사실을 발견하면 decisions.log에 먼저 기록하고 진행하십시오.

{% elsif issue.state == "Verify" %}
Verify 레인입니다. claims.md의 기록을 의심하고 항목마다 다시 증명하십시오.
입력: .oneshot/vault/plan.md, .oneshot/vault/claims.md
출력: .oneshot/vault/verification.md에 추가
작업 흐름:
  1. 티켓이 Verify 상태인 작업 보고마다 깨끗한 작업 공간에서 `run-to-prove` 명령을 실행하십시오.
  2. 작업 사이의 통합 지점도 검사하십시오(예를 들어 개발 서버를 시작하고 curl로 접속하십시오).
  3. 해당 작업의 테스트뿐 아니라 전체 테스트 모음(`npm test` / `pytest` / `go test ./...`)을 실행하십시오.
  4. 해당 작업을 포함한 프로젝트 전체의 타입과 린트를 검사하십시오.
  5. verification.md에 추가하십시오:
       cat >> .oneshot/vault/verification.md <<EOF
       ## $(date -u +%FT%TZ) Verify ran <ticket list>
       - claim re-runs: <results>
       - integration probes: <results>
       - full suite: <results>
       verdict: <GREEN | RED>
       EOF
  6. GREEN이면 검증한 Build 티켓마다 `.is_browser_app`이 있는 경우 `QA`, 그 외에는 `Polish`로 상태를 설정하십시오.
  7. RED이면 보고한 결과가 재현되지 않은 티켓을 각각 `Build`로 되돌리고 해당 kanban/<ID>.md 본문에 불일치를 설명하는 `## Issues` 섹션을 추가하십시오.
애플리케이션 코드를 편집하지 마십시오. Verify에서 코드베이스는 읽기 전용입니다.

{% elsif issue.state == "QA" %}
QA 레인입니다(브라우저 앱 전용). Playwright로 실행 중인 앱을 조작하십시오.
입력: .oneshot/vault/brief.md (Done criteria + Proof requirements)
출력:
  .oneshot/vault/qa-report.md
  .oneshot/vault/artifacts/screenshots/<flow>-<step>.png
  .oneshot/vault/artifacts/qa-report.pdf
설정:
  - brief.md의 "How to run"에 따라 앱을 시작하고 URL을 기록하십시오.
  - Playwright 설정이 없으면 기본 틀을 복사하십시오:
      cp .claude/skills/symphony-skill/oneshot/templates/playwright-qa.spec.ts tests/e2e/qa.spec.ts
      npm i -D @playwright/test axe-playwright
      npx playwright install chromium
  - brief.md의 Proof requirements에 나열된 흐름을 모두 다루도록 qa.spec.ts를 수정하십시오.
실행:
  npx playwright test tests/e2e/qa.spec.ts \
    --reporter=list,json --output=.oneshot/vault/artifacts/test-results
  # Each test must call await page.screenshot({ path: '.oneshot/vault/artifacts/screenshots/<name>.png', fullPage: true });
Markdown 보고서를 작성하십시오:
  - 검증 범위 표(흐름당 한 행, 결과와 스크린샷 경로 포함)
  - 발견 사항(간헐적 실패, 레이아웃 버그, 접근성 위반)
  - `Verdict: APPROVED FOR DELIVERY` 또는 `Verdict: BLOCKED — see Findings`로 끝나는 승인 블록
PDF로 렌더링하십시오:
  bash .claude/skills/symphony-skill/oneshot/templates/qa-pdf.sh
  # uses Playwright itself to render qa-report.md → qa-report.pdf — no pandoc/wkhtmltopdf needed
산출물이 있는지 확인하고 SHA-256을 기록하십시오:
  test -s .oneshot/vault/artifacts/qa-report.pdf || exit 1
  shasum -a 256 .oneshot/vault/artifacts/qa-report.pdf >> .oneshot/vault/verification.md
상태 전환:
  - APPROVED → 상태를 `Polish`로 설정하십시오.
  - BLOCKED  → 해당 Build 티켓을 `Build`로 되돌리고 재현 절차를 적으십시오.

{% elsif issue.state == "Polish" %}
Polish 레인입니다. 발견 사항을 읽고 대응이 필요한지, 어떤 조치를 할지 결정하십시오.
입력: .oneshot/vault/verification.md, .oneshot/vault/qa-report.md
출력: .oneshot/vault/decisions.log에 추가한 결정 및 필요한 경우 새 수정 티켓
규칙:
  - P0/P1 발견 사항(보안, 데이터 손실, 주요 정상 경로 장애)은 수정용 Build 티켓을 생성하고 해당 티켓의 blocked_by를 이 Polish 티켓으로 설정하십시오. 수정이 적용되어 다시 Verify와 QA를 거칠 때까지 이 Polish 티켓을 `Blocked`로 전환하십시오.
  - brief.md에 따라 외형상의 문제이며 범위 밖이면 decisions.log에 결정을 기록한 뒤 진행하십시오.
  - 모두 수용 가능하면 상태를 `Deliver`로 설정하십시오.

{% elsif issue.state == "Deliver" %}
Deliver 레인입니다. 최종 패키징과 승인을 수행하십시오.
입력: .oneshot/vault/의 모든 파일
출력: .oneshot/vault/delivery.md
필수 게이트(맨 먼저 실행하고 종료 코드가 0이 아니면 중단하십시오):
  set -e
  test -s .oneshot/vault/brief.md
  test -s .oneshot/vault/plan.md
  test -s .oneshot/vault/verification.md
  grep -q '^verdict: GREEN' .oneshot/vault/verification.md
  if [ -f .oneshot/vault/.is_browser_app ]; then
    test -s .oneshot/vault/artifacts/qa-report.pdf
    grep -q '^Verdict: APPROVED FOR DELIVERY' .oneshot/vault/qa-report.md
  fi
게이트를 통과했을 때:
  - .oneshot/vault/delivery.md를 작성하십시오(SHA-256 해시가 포함된 산출물 목록, 실행 지침, ✓ 표시와 verification.md 타임스탬프 인용을 포함한 brief.md 완료 기준 체크리스트).
  - Git 커밋에 태그를 붙이십시오: `git tag -a oneshot-delivered -m "..."`
  - 상태를 `Delivered`로 설정하십시오. 이 티켓에 `## Resolution`을 추가하여 delivery.md를 가리키십시오.
게이트를 통과하지 못했을 때:
  - 상태를 `Blocked`로 설정하고 `## Blocker`에 정확히 어떤 검사가 실패했는지 열거하십시오.

{% else %}
알 수 없는 레인: {{ issue.state }}. 상태를 `Blocked`로 설정하고 `## Blocker` 섹션에 인식할 수 없는 레인이라고 기록하십시오.
{% endif %}

----- 항상 다음 작업으로 마무리 -----
echo "{{ issue.identifier }} turn complete: lane={{ issue.state }} at $(date -u +%FT%TZ)" >> log/oneshot.log
```

## 레인별로 볼트 읽기를 최소화하는 이유

모든 워커가 볼트 전체를 읽는 단순한 설계는 다섯 번째 티켓에서
컨텍스트가 넘칩니다.

이 설계에서는 레인마다 *필요한 최소한의* 파일을 지정합니다.
- Build는 작업 보고와 검증 결과를 읽지 않습니다(다른 레인의 작업을 파악하는 것은 Build의 역할이 아닙니다).
- Verify는 brief.md를 읽지 않습니다(옳고 그름을 판단하는 대신 작업 보고의 결과가 재현되는지 확인합니다).
- QA는 코드를 읽지 않습니다(실제 QA 엔지니어처럼 앱을 블랙박스로 다룹니다).
- Polish는 원시 출력 대신 발견 사항만 읽습니다.

OneShot은 **작업 범위뿐 아니라 읽는 파일로도 역할을 분리합니다.**
파일을 불러오지 않은 워커가 해당 파일을 맡은 작업자의 판단에 개입할 일은 없습니다.

## 동시 실행

WORKFLOW.md에서 설정하십시오.
```yaml
agent:
  max_concurrent_agents: 1
  max_concurrent_agents_by_state:
    Brief: 1        # only one brief
    Plan: 1         # only one plan
    Build: 1        # raise only when intentionally parallelizing implementation
    Verify: 1       # one verifier — avoids conflicting reruns
    QA: 1           # one QA — avoids screenshot collisions in artifacts/
    Polish: 1
    Deliver: 1
```
기본값인 `max_concurrent_agents: 1`은 OneShot을 순차 실행합니다.
의도적으로 구현을 병렬화할 때만 최상위 한도와 `Build` 레인 한도를 함께 높이십시오.

## 관련 스킬

localhost가 아닌 배포 환경에서 승인하기 위해 QA 레인이 사용자의
기존 `qa-engineer` 스킬을 실행해야 하는 경우
QA 프롬프트 본문 앞에 다음 내용을 추가하십시오.
```
brief.md의 "How to run"에 배포 URL(https://*)이 명시되어 있다면 이 레인의
localhost 흐름 대신 qa-engineer 스킬을 실행하십시오. 해당 스킬에서 별도의
증빙 묶음을 생성하므로 상태를 전환하기 전에 그 결과물을
.oneshot/vault/artifacts/에 복사하십시오.
```
