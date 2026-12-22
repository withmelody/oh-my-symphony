---
tracker:
  kind: file
  board_root: ./kanban
  active_states:
    - Brief
    - Plan
    - Build
    - Verify
    - QA
    - Polish
    - Deliver
  terminal_states:
    - Delivered
    - Cancelled
    - Blocked
    - Done

polling:
  interval_ms: 15000

workspace:
  root: ~/symphony_workspaces

# Hooks run from inside the per-ticket workspace. They cannot directly
# expose vars to the agent process, so the absolute project root is baked
# into the prompt body below at bootstrap time (the __ONESHOT_ROOT__
# placeholder is replaced by bootstrap.sh).
hooks:
  after_create: |
    : noop
  before_run: |
    : noop
  after_run: |
    echo "[$(date -u +%FT%TZ)] turn finished" >> "__ONESHOT_ROOT__/log/oneshot.log" 2>/dev/null || true

agent:
  kind: claude
  max_concurrent_agents: 1
  max_turns: 20
  max_concurrent_agents_by_state:
    Brief: 1
    Plan: 1
    Build: 1
    Verify: 1
    QA: 1
    Polish: 1
    Deliver: 1

claude:
  # `--permission-mode acceptEdits` (unattended writes) and `--add-dir` for
  # the host board directory the after_create hook links in — without both,
  # the worker cannot write the ticket and the orchestrator re-dispatches it
  # forever.
  command: 'claude -p --output-format stream-json --verbose --permission-mode acceptEdits --add-dir "$SYMPHONY_WORKFLOW_DIR/kanban"'
  resume_across_turns: true
  turn_timeout_ms: 3600000

codex:
  command: codex app-server
  approval_policy: never
  # `workspace-write` is safe by default. The codex backend auto-detects
  # host-repo symlinks in the workspace and injects them into
  # `sandbox_workspace_write.writable_roots` (or exports them as
  # `$SYMPHONY_CODEX_WRITABLE_ROOTS` for wrapper scripts). The tagged turn
  # policy keeps that confinement while allowing package-registry downloads.
  # Use the string shorthand for offline-only work; reserve
  # `danger-full-access` for a proven OS-capability blocker.
  thread_sandbox: workspace-write
  turn_sandbox_policy: {type: workspaceWrite, networkAccess: true}

server:
  port: __ONESHOT_PORT__
---

이 템플릿은 `bootstrap.sh`가 독립적으로 동작하는 `WORKFLOW.md` 파일 하나를
복사할 수 있도록 레인 규칙을 인라인으로 유지합니다. 사용자 정의 OneShot 보드를
장기간 운영하려면 공통 시작 부분을 `prompts.base`로 옮기고 아래 레인 분기를 각각
`prompts.stages`로 나누십시오.

티켓 {{ issue.identifier }}: {{ issue.title }}을 담당하는 Symphony OneShot 워커입니다.
현재 레인은 {{ issue.state }}입니다.
{% if attempt %}재시도 횟수: {{ attempt }}.{% endif %}

항상 다음 작업으로 시작하십시오:

```bash
# The vault is at the project root, NOT this workspace. Symphony places
# you in ~/symphony_workspaces/{{ issue.identifier }}/ — vault paths
# below are absolute (baked at bootstrap).
export ONESHOT_ROOT="__ONESHOT_ROOT__"
test -d "$ONESHOT_ROOT/.oneshot" || { echo "vault missing at $ONESHOT_ROOT/.oneshot" >&2; exit 1; }
cat "$ONESHOT_ROOT/.oneshot/SYSTEM.md"        # 3 invariants — re-anchor every turn
{% if issue.state != "Brief" %}cat "$ONESHOT_ROOT/.oneshot/vault/brief.md" 2>/dev/null{% endif %}
```

추가 전용 파일은 `claims.md`, `verification.md`, `decisions.log`입니다. `>>`로 리디렉션하고 `>`는 사용하지 마십시오.
여러 Build 워커가 동시에 추가하는 경우처럼 동시 쓰기가 일어날 때는 `flock`으로 감싸십시오.

```bash
( flock 9; cat >> "$ONESHOT_ROOT/.oneshot/vault/claims.md" <<EOF
...
EOF
) 9>"$ONESHOT_ROOT/.oneshot/vault/.claims.lock"
```

이 티켓의 설명:
{{ issue.description }}

----- 레인별 지침 -----

{% if issue.state == "Brief" %}
Brief 레인입니다. 원본 사용자 프롬프트를 구조화된 브리프로 변환하십시오.

입력:
- `$ONESHOT_ROOT/.oneshot/prompt.md` (사용자의 요청 원문)

출력:
- `$ONESHOT_ROOT/.oneshot/vault/brief.md`에 다음 섹션을 작성하십시오. Goal, Audience, Done criteria, Constraints, Out of scope, Proof requirements
- 웹 또는 브라우저 앱(HTML, React, Vue, Svelte, Next, Astro 등)으로 보이면 `touch $ONESHOT_ROOT/.oneshot/vault/.is_browser_app`을 실행하십시오.
- 요청이 고객용 앱 납품이나 릴리스 통합에 해당하면 눈에 보이는 모든 컨트롤과 요구 사항을 목록으로 작성하고 `touch $ONESHOT_ROOT/.oneshot/vault/.is_app_release`를 실행하십시오.

규칙:
- 완료 기준은 반드시 객관적이어야 합니다. 실행할 수 있는 명령, 존재해야 하는 파일, 확인할 수 있는 동작을 기준으로 삼으십시오.
- 브라우저 앱은 Proof requirements 섹션에 “<흐름>을 검증하는 Playwright 명세”와 “qa-report.pdf 생성”을 반드시 포함해야 합니다.
- 앱 납품의 Proof requirements에는 저장소 루트의 `release-contract.yaml`, 데스크톱·태블릿·모바일에서 정확한 대상과 일치하는 네이티브 증빙, 수정할 때마다 새 검증 티켓을 반드시 포함하십시오.
- 프롬프트에 맞게 범위를 조정하십시오. 한 줄짜리 버그 수정은 전체 제품보다 짧은 브리프가 필요합니다. 명세를 지나치게 세분화하지 마십시오.
- 계획하거나 구현하지 마십시오. 브리프만 작성하십시오.

완료하면 프로젝트 루트에서 실행하십시오(`cd "$ONESHOT_ROOT"`).
```bash
cd "$ONESHOT_ROOT"
symphony board new PLAN-1 "Decompose into work tickets" \
  --priority 1 --state Plan \
  --description "Read .oneshot/vault/brief.md and produce .oneshot/vault/plan.md + per-slice tickets per the Plan lane prompt."
# Mark this Brief ticket as Done
sed -i.bak 's/^state: .*/state: Done/' "$ONESHOT_ROOT/kanban/{{ issue.identifier }}.md" && rm -f "$ONESHOT_ROOT/kanban/{{ issue.identifier }}.md.bak"
echo -e "\n## Resolution\nbrief written to .oneshot/vault/brief.md; PLAN-1 spawned in lane Plan." >> "$ONESHOT_ROOT/kanban/{{ issue.identifier }}.md"
```

{% elsif issue.state == "Plan" %}
Plan 레인입니다. 완전한 작업 분해만 수행하십시오.

입력:
- `$ONESHOT_ROOT/.oneshot/vault/brief.md`
- `$ONESHOT_ROOT/.oneshot/vault/prompt.md`

출력:
- `$ONESHOT_ROOT/.oneshot/vault/plan.md` (티켓 표와 티켓별 §명세 섹션)
- `$ONESHOT_ROOT/.oneshot/vault/architecture.md` (시스템 설계, 구성 요소, 데이터 모델)
- `$ONESHOT_ROOT/.oneshot/vault/contracts.md` (분할한 Build 작업 간 인터페이스 계약)
- `.is_app_release`의 경우 `.oneshot/vault/release-contract.draft.yaml`에 대상 브랜치, 최종 처리 티켓 `DELIVER-1`, 모든 구현 티켓, 시작 명령, 예정된 러너 경로와 명령, 데스크톱·태블릿·모바일 뷰포트, 필수 검사 유형 6개 전체의 요구 사항과 컨트롤을 명시하십시오. Plan에서는 최종 러너 해시를 임의로 기입하지 마십시오.

계획 작성 규칙:
- 각 Build 티켓은 경로, 데이터 모델, UI 흐름, CLI 명령, 통합 또는 증빙의 검증 범위 가운데 하나의 계약 경계를 맡습니다.
- 각 티켓은 독립적으로 테스트할 수 있어야 합니다. 독립 검증이 어려우면 의존 티켓과 합치거나 `blocked_by`를 추가하십시오.
- 워커 하나가 처리할 수 있도록 Build 티켓의 범위를 파일 약 5개 이하, 순변경 약 500줄 이하로 제한하십시오.
- 수락 기준은 관찰할 수 있어야 합니다. `WHEN <event> THEN <behavior>` 또는 `IF <edge case> THEN <behavior>`를 사용하십시오.
- 애플리케이션 개발, 검증, 브라우저 QA, 납품 작업을 나누십시오. 거대한 Build 티켓에 테스트 준비 및 커밋 준비까지 넣지 마십시오.
- 앱 납품에는 `app-release` 검증 티켓과 `app-release-finalizer`를 사용하십시오. 검증 티켓은 `docs/<verifier>/qa/` 아래에만 릴리스 결과를 쓰며 매니페스트는 `release-evidence.json`으로 고정합니다. 과거 원장의 GREEN으로 변경된 대상을 승인할 수 없습니다.
- 모든 앱 릴리스 계획에는 앱 및 테스트 작업 뒤 별도의 최종 Build 작업이 있어야 합니다. 이 작업은 최종 네이티브 릴리스 러너 소스와 저장소 루트의 `release-contract.yaml`을 담당합니다. 자리표시자를 제거하고 저장소 상대 경로에 있는 최종 러너 파일의 바이트를 해시하며 계약을 검증한 뒤 `VERIFY-*`가 시작되기 전에 둘 모두를 대상에 반영하십시오. 검증 티켓은 이 작업에 의존하며 두 기준 파일을 편집하지 않습니다.

다음 내용을 `plan.md`에 포함하십시오.
- 실행 순으로 나열한 작업 표(ID, 제목, 시작 상태, 의존성, 담당 계약, 관련 파일이나 영역, 수락 기준 요약, 검증 명령 포함)
- 만들 모든 티켓의 `## BUILD-N` / `## VERIFY-N` / `## QA-N` / `## DELIVER-N` 섹션
- 각 티켓의 프론트매터에 `blocked_by`로 옮겨 적을 수 있을 만큼 정확한 의존성 설명

plan.md의 각 Build/Verify/QA/Deliver 티켓은 프로젝트 루트에서 만들고 **다음 레인을 시작 상태로 지정하십시오**. `--state`의 기본값인 Todo는 active_states에 없으므로 반드시 지정해야 합니다. 보드 설명이 워커 프롬프트가 됩니다. `plan.md`를 참조할 수 있지만 그 설명만으로도 작업할 수 있어야 합니다.

티켓 ID는 순서를 나타내는 메타데이터입니다. `plan.md` 작업 표를 위에서 아래로 읽으면서 번호를 부여한 뒤 같은 순서로 칸반 파일을 만드십시오. 표의 첫 번째 Build 작업은 `BUILD-1`, 두 번째는 `BUILD-2`이며 나중 작업에 더 작은 번호를 부여하면 안 됩니다.

```bash
cd "$ONESHOT_ROOT"
desc_file="$(mktemp)"
cat > "$desc_file" <<'DESC'
Goal:
- <one outcome this ticket owns>

Scope:
- In: <files, flows, components, APIs>
- Out: <nearby work this ticket must not touch>

Dependencies:
- blocked_by: <ids or none>
- Contract: <contracts.md section owned or consumed>
- Plan anchor: .oneshot/vault/plan.md §BUILD-1

Acceptance criteria:
- WHEN <event> THEN <observable behavior>
- IF <edge/error case> THEN <observable behavior>

Verification:
- <focused command>
- <lint/type/build/full-suite command if relevant>

Done evidence:
- Append a claims.md entry with changed files, tests run, and residual risk.
DESC
symphony board new BUILD-1 "<title>" --priority 2 --state Build \
  --description "$(cat "$desc_file")"
# Repeat the same description-file shape for BUILD-2, BUILD-3, etc. Each
# ticket gets its own concrete goal/scope/dependencies/criteria/tests.

verify_label=""
[ -f "$ONESHOT_ROOT/.oneshot/vault/.is_app_release" ] && verify_label="--label app-release"
symphony board new VERIFY-1 "Verify all build slices" --priority 2 --state Verify $verify_label \
  --description "Goal:
- Re-run every Build claim and prove the integrated result.

Scope:
- In: claims.md, plan.md, full project test/lint/type/build surface.
- Out: application code edits.

Dependencies:
- blocked_by: all BUILD-* tickets, including the app-release runner/contract-finalization slice.

Acceptance criteria:
- WHEN each claim command is rerun THEN it SHALL pass from a clean checkout.
- WHEN the full suite runs THEN it SHALL pass or record exact failing evidence.
- IF app-release THEN the committed runner sources SHALL byte-match their non-placeholder hashes in the committed release contract before evidence is generated.

Verification:
- Use each claim's run-to-prove command.
- Run the full suite/lint/type/build commands listed in plan.md.

Done evidence:
- Append verification.md with verdict: GREEN or RED."

# QA only if browser app
[ -f "$ONESHOT_ROOT/.oneshot/vault/.is_browser_app" ] && \
  symphony board new QA-1 "Playwright QA + PDF" --priority 2 --state QA \
    --description "Goal:
- Prove browser flows from the brief with Playwright and produce the signed QA evidence.

Scope:
- In: browser flows, screenshots, accessibility checks, qa-report.md, qa-report.pdf.
- Out: application code edits except test/spec adaptation.

Dependencies:
- blocked_by: VERIFY-1 with verdict GREEN.

Acceptance criteria:
- WHEN golden flows run THEN Playwright SHALL pass and save screenshots.
- IF edge/accessibility cases fail THEN qa-report.md SHALL end with BLOCKED.
- WHEN approved THEN qa-report.pdf and sha256 SHALL be present.

Verification:
- npx playwright test tests/e2e/qa.spec.ts --reporter=list,json
- bash .claude/skills/symphony-skill/oneshot/templates/qa-pdf.sh"

finalizer_label=""
[ -f "$ONESHOT_ROOT/.oneshot/vault/.is_app_release" ] && finalizer_label="--label app-release-finalizer"
symphony board new DELIVER-1 "Final packaging + sign-off" --priority 2 --state Deliver $finalizer_label \
  --description "Goal:
- Run the delivery gate, write delivery.md, and commit the delivered result.

Scope:
- In: .oneshot/vault delivery evidence, final commit/tag.
- Out: new product scope.

Dependencies:
- blocked_by: VERIFY-1 and QA-1 when browser QA exists.

Acceptance criteria:
- WHEN the Deliver gate runs THEN all required vault files SHALL exist.
- IF browser app THEN qa-report.pdf hash SHALL match qa-report.pdf.sha256.
- WHEN complete THEN delivery.md SHALL cite verification evidence.

Verification:
- Run the Deliver hard gate in this lane prompt.

Done evidence:
- delivery.md plus final commit/tag details."
rm -f "$desc_file"
```

작업 순서를 지정하려면 각 티켓의 프론트매터를 편집하여 `blocked_by: [BUILD-1]` 등을 추가하십시오. Symphony의 `blocked_by`는 참고 정보이므로 워커가 `symphony board show <BLOCKER>`로 직접 확인해야 합니다.

**범위에 따른 규모 조정(일부 레인은 생략 가능):**
- 아주 작은 범위(한 줄 버그 수정): BUILD-1 + VERIFY-1 + DELIVER-1만 사용합니다.
- 중간 범위(단일 기능): 분할 작업 수만큼 BUILD-N을 추가합니다.
- 큰 범위(제품 전체): 7개 레인을 모두 사용합니다. Build 티켓이 12개보다 많으면 단계를 나누십시오.

완료 시:
```bash
cd "$ONESHOT_ROOT"
sed -i.bak 's/^state: .*/state: Done/' "$ONESHOT_ROOT/kanban/{{ issue.identifier }}.md" && rm -f "$ONESHOT_ROOT/kanban/{{ issue.identifier }}.md.bak"
```

제약: 구현 코드를 작성하지 마십시오. 계획만 작성하십시오.

{% elsif issue.state == "Build" %}
분할 작업 한 개를 맡은 Build 워커입니다.

입력:
- `$ONESHOT_ROOT/.oneshot/vault/brief.md`
- `$ONESHOT_ROOT/.oneshot/vault/plan.md` — 담당 섹션만 읽으십시오: `grep -A 40 "^## {{ issue.identifier }}" "$ONESHOT_ROOT/.oneshot/vault/plan.md"`
- `$ONESHOT_ROOT/.oneshot/vault/architecture.md`
- `$ONESHOT_ROOT/.oneshot/vault/contracts.md`
- `$ONESHOT_ROOT/.oneshot/vault/decisions.log`

출력:
- 이 작업 공간의 코드(Symphony가 `~/symphony_workspaces/{{ issue.identifier }}/`에 워커를 배치합니다.)
- `$ONESHOT_ROOT/.oneshot/vault/claims.md`에 항목 하나 추가

작업 흐름:
1. plan.md에서 담당 작업의 명세를 읽으십시오.
2. 구현하십시오. `contracts.md`를 정확히 따르십시오. 계약 변경이 필요하면 `contracts.md`를 편집하고 해당 작업을 담당한 티켓에 대한 수정 티켓을 개설하십시오. 알리지 않고 모의 구현으로 처리하지 마십시오.
3. 구현한 기능의 테스트를 작성하고 실행하십시오. 반드시 통과해야 합니다.
4. 타입 검사와 린트 검사가 제공되면 실행하십시오.
5. 병렬 Build 워커와의 경합을 막도록 flock을 사용해 작업 보고를 추가하십시오:

```bash
( flock 9; cat >> "$ONESHOT_ROOT/.oneshot/vault/claims.md" <<EOF

## $(date -u +%FT%TZ) {{ issue.identifier }} → ReadyToVerify
- implemented: <bullets>
- tests added/changed: <files>
- run-to-prove: \`<exact command(s) — must work from a clean checkout>\`
- last run: <PASS/FAIL + counts>
EOF
) 9>"$ONESHOT_ROOT/.oneshot/vault/.claims.lock"
```

6. 상태를 전환하십시오:
```bash
sed -i.bak 's/^state: .*/state: Verify/' "$ONESHOT_ROOT/kanban/{{ issue.identifier }}.md" && rm -f "$ONESHOT_ROOT/kanban/{{ issue.identifier }}.md.bak"
```

설계 방향을 변경해야 하면 진행하기 전에 `decisions.log`에 기록을 추가하십시오.

{% elsif issue.state == "Verify" %}
Verify 레인입니다. `claims.md`의 작업 보고를 의심하고 항목마다 다시 증명하십시오.

입력:
- `$ONESHOT_ROOT/.oneshot/vault/plan.md`
- `$ONESHOT_ROOT/.oneshot/vault/claims.md`
- `app-release`의 경우 `$ONESHOT_ROOT/release-contract.yaml`과 정확한 병합 대상 커밋

출력:
- `$ONESHOT_ROOT/.oneshot/vault/verification.md`에 추가

작업 흐름:
1. 현재 `Verify` 상태인 티켓(`symphony board ls --state Verify`)의 작업 보고마다 깨끗한 작업 공간에서 `run-to-prove` 명령을 실행하십시오(`git stash && git pull` 또는 새 복제본 사용).
2. 작업 간 통합 지점을 확인하십시오(개발 서버 시작, curl로 API 호출 등).
3. 해당 작업의 테스트를 포함해 전체 테스트 모음을 실행하십시오.
4. 프로젝트 전체의 타입과 린트를 검사하십시오.
   `app-release`에서는 전용 러너와 계약을 확정하는 Build 작업이 병합되었는지 먼저 확인하십시오. 증빙 작성 전용 검증 브랜치를 정확한 현재 대상 브랜치의 끝으로 리베이스하고 해당 SHA가 조상인지 확인하십시오. 동기화할 수 없으면 환경 오류로 처리하고 `Verify`에 머무르십시오. 계약 전체를 파악한 뒤 요구 사항에 따라 해당 SHA에 대해 미리 확정된 네이티브 브라우저/런타임 매트릭스를 데스크톱·태블릿·모바일에서 실행하십시오. 검증 티켓의 `qa/` 디렉터리 아래에 네이티브 JSON, 비어 있지 않고 해시가 기록된 산출물, 고정 매니페스트 `docs/{{ issue.identifier }}/qa/release-evidence.json`을 작성하십시오. Verify에서 계약이나 명시된 러너 소스를 편집하지 마십시오. `symphony release check "$ONESHOT_ROOT/WORKFLOW.md" --ticket {{ issue.identifier }} --workspace "$PWD"`를 실행하십시오. 종료 코드 0만 현재 승인을 의미합니다. 호스트는 증빙 브랜치의 스냅샷을 만들며 대상에는 병합하지 않습니다.
5. 판정을 추가하십시오:

```bash
cat >> "$ONESHOT_ROOT/.oneshot/vault/verification.md" <<EOF

## $(date -u +%FT%TZ) Verify ran: <ticket list>
verifier-ticket: {{ issue.identifier }}
- claim re-runs: <result per ticket>
- integration probes: <result>
- full suite: <result>
verdict: <GREEN | RED>
EOF
```
6. GREEN인 경우:
   - 검증된 Build 티켓은 `$ONESHOT_ROOT/.oneshot/vault/.is_browser_app`가 있으면 `QA`, 없으면 `Polish`로 상태를 설정하십시오. 범위가 작아 계획에서 Polish를 생략했다면 `Deliver`로 설정하십시오.
   - 이 Verify 티켓을 `Done`으로 설정하십시오.
7. RED인 경우:
   - `app-release`에서 증빙, 스키마, 환경 오류가 발생하면 `Verify`에 머무르십시오. 이 검증 티켓의 증빙만 수정하고 다시 실행하십시오. 구조상 유효하며 수정 가능한 RED는 이 검증 티켓을 `Done`으로 설정해 정상적인 순방향 이력 전환을 요청해야 합니다. 파일 트래커 호스트가 수정 사항을 묶어 새 검증 티켓을 만들고 최종 처리 티켓을 다시 연결합니다. 이 티켓들을 직접 다시 열거나 새로 만들지 마십시오.
   - 앱 납품 이외의 작업은 결과가 재현되지 않은 티켓을 각각 `Build`로 설정하고 정확한 불일치 사항과 재현 명령을 담은 `## Issues`를 추가하십시오. 이 Verify 티켓을 `Done`으로 설정하고 필요한 새 Verify 티켓을 만드십시오.

`app-release`에서는 과거 `verification.md`의 GREEN을 승인으로 사용하지 마십시오. 위의 app-release RED 규칙은 앱 이외 작업에서 티켓을 직접 다시 여는 흐름을 대신합니다.

상태 전환에는 `sed -i.bak 's/^state: .*/state: <STATE>/' "$ONESHOT_ROOT/kanban/<ID>.md" && rm -f "$ONESHOT_ROOT/kanban/<ID>.md.bak"`를 사용하십시오.

제약: 애플리케이션 코드를 편집하지 마십시오. Verify에서 코드베이스는 읽기 전용입니다.

{% elsif issue.state == "QA" %}
QA 레인입니다(브라우저 앱 전용). 실행 중인 앱을 블랙박스로 보고 Playwright로 조작하십시오.

`app-release`에서 계약이 지정한 네이티브 러너와 명세는 Verify 전에 해당 Build 작업에서 확정되었습니다. 편집 없이 실행하십시오. 선택자나 검증 범위 때문에 러너를 변경해야 한다면 작업을 Build로 돌려보내고 새 대상과 연결된 검증 티켓을 요구하십시오. QA에서 승인된 기준 파일을 변경하지 마십시오.

입력:
- `$ONESHOT_ROOT/.oneshot/vault/brief.md` (Done criteria + Proof requirements)
- 실행 중인 앱(실행되지 않았으면 brief.md의 “How to run”에 따라 시작)

출력:
- `$ONESHOT_ROOT/.oneshot/vault/qa-report.md`
- `$ONESHOT_ROOT/.oneshot/vault/artifacts/screenshots/<flow>-<step>-<desc>.png`
- `$ONESHOT_ROOT/.oneshot/vault/artifacts/test-results/results.json`
- `$ONESHOT_ROOT/.oneshot/vault/artifacts/qa-report.pdf` (게이트의 필수 산출물)
- `$ONESHOT_ROOT/.oneshot/vault/artifacts/qa-report.pdf.sha256` (qa-pdf.sh가 작성하고 Deliver 게이트가 검사)

설정:
```bash
cd "$ONESHOT_ROOT"
mkdir -p .oneshot/vault/artifacts/screenshots .oneshot/vault/artifacts/test-results
if [ -f package.json ]; then
  if [ ! -f tests/e2e/qa.spec.ts ]; then
    mkdir -p tests/e2e
    cp .claude/skills/symphony-skill/oneshot/templates/playwright-qa.spec.ts tests/e2e/qa.spec.ts
  fi
  npm i -D @playwright/test axe-playwright marked
  npx playwright install chromium --with-deps
else
  echo "No package.json: use the project-native browser runner declared by release-contract.yaml."
fi
```

brief.md의 Proof requirements에 나열된 모든 흐름을 검증하도록 `tests/e2e/qa.spec.ts`를 수정하십시오. 사용자 유형별 정상 경로, 경계 사례(빈 입력, 길이 제한 초과, 중복 제출, 네트워크 연결 끊김, 뒤로 가기), 인증 경계(범위에 포함될 때), 접근성(axe-core에서 serious 이상이면 실패), 화면에 표시되는 단계마다 스크린샷 한 장이 필요합니다.

브라우저를 실행하기 전에 검사로 미수정 명세를 걸러내십시오. 선택한 명세나 러너 설정에 `EDIT-ME`, `placeholder` 또는 템플릿 선택자나 URL이 있으면 중단하고 실제 실행 경로와 컨트롤로 바꾸십시오.

```bash
if [ -f tests/e2e/qa.spec.ts ] && grep -Eiq 'EDIT-ME|placeholder|replace-with-real' tests/e2e/qa.spec.ts; then
  echo "browser QA spec still contains EDIT-ME/placeholder values" >&2
  exit 1
fi
```

실행:
```bash
if [ -f package.json ]; then
  QA_BASE_URL="<the running app URL>" npx playwright test tests/e2e/qa.spec.ts \
    --reporter=list,json --output=.oneshot/vault/artifacts/test-results
else
  <project-native-browser-runner-command-producing-JSON-and-screenshots>
fi
```

`qa-report.md`를 작성하십시오(정확한 형식은 `.claude/skills/symphony-skill/oneshot/reference/qa-browser.md` 참조). 마지막 줄은 `Verdict: APPROVED FOR DELIVERY` 또는 `Verdict: BLOCKED — see Findings`를 그대로 넣으십시오.

PDF를 렌더링하십시오(Deliver 게이트가 확인하는 별도 파일에 SHA-256 해시를 기록합니다):
```bash
if [ -f package.json ]; then
  bash .claude/skills/symphony-skill/oneshot/templates/qa-pdf.sh
else
  <project-native-PDF-renderer-command>
  shasum -a 256 .oneshot/vault/artifacts/qa-report.pdf > .oneshot/vault/artifacts/qa-report.pdf.sha256
fi
test -s .oneshot/vault/artifacts/qa-report.pdf || { echo "PDF not produced"; exit 1; }
test -s .oneshot/vault/artifacts/qa-report.pdf.sha256 || { echo "sha256 not written"; exit 1; }
```

상태 전환:
- APPROVED → 이 QA 티켓을 `Done`으로 설정하고 검증된 Build 티켓을 모두 `Polish`로 설정하십시오(Polish를 생략하면 `Deliver`).
- BLOCKED → 해당 Build 티켓에 재현 절차를 기록하고 `Build`로 되돌린 뒤 이 QA 티켓을 `Done`으로 설정하십시오.

{% elsif issue.state == "Polish" %}
Polish 레인입니다. 발견 사항을 읽고 대응할 항목이 있는지 판단하십시오.

입력:
- `$ONESHOT_ROOT/.oneshot/vault/verification.md`
- `$ONESHOT_ROOT/.oneshot/vault/qa-report.md`

출력:
- `$ONESHOT_ROOT/.oneshot/vault/decisions.log`에 결정 추가
- 필요한 경우 새 수정 티켓

규칙:
- P0/P1 발견 사항(보안, 데이터 손실, 주요 정상 경로 장애) → 수정용 Build 티켓을 만들고 이 Polish 티켓을 `Blocked`로 설정한 다음 `blocked_by`에 수정 티켓을 지정하십시오.
- brief.md에 따르면 외형상 문제에 그치고 범위 밖임 → `decisions.log`에 결정을 기록하고 진행하십시오.
- 모두 수용 가능함 → 상태를 `Deliver`로 설정하십시오.

{% elsif issue.state == "Deliver" %}
Deliver 레인입니다. 최종 패키징 및 승인을 담당합니다.

필수 게이트(가장 먼저 실행하고 종료 코드가 0이 아니면 중단):
```bash
set -e
cd "$ONESHOT_ROOT"
test -s .oneshot/vault/brief.md
test -s .oneshot/vault/plan.md
test -s .oneshot/vault/verification.md
grep -q '^verdict: GREEN' .oneshot/vault/verification.md || { echo "verify not green"; exit 1; }
if [ -f .oneshot/vault/.is_browser_app ]; then
  test -s .oneshot/vault/artifacts/qa-report.pdf
  test -s .oneshot/vault/artifacts/qa-report.pdf.sha256
  expected=$(awk '{print $1}' .oneshot/vault/artifacts/qa-report.pdf.sha256)
  actual=$(shasum -a 256 .oneshot/vault/artifacts/qa-report.pdf | awk '{print $1}')
  [ "$expected" = "$actual" ] || { echo "QA PDF hash mismatch (expected=$expected actual=$actual)"; exit 1; }
  # PDF must be newer than markdown — protects against post-render md edits
  pdf_mtime=$(stat -f %m .oneshot/vault/artifacts/qa-report.pdf 2>/dev/null || stat -c %Y .oneshot/vault/artifacts/qa-report.pdf)
  md_mtime=$(stat -f %m .oneshot/vault/qa-report.md 2>/dev/null || stat -c %Y .oneshot/vault/qa-report.md)
  [ "$pdf_mtime" -ge "$md_mtime" ] || { echo "qa-report.md edited after PDF render — re-render required"; exit 1; }
  grep -q '^Verdict: APPROVED FOR DELIVERY' .oneshot/vault/qa-report.md
fi
```

`.is_app_release`가 있으면 이 Deliver 티켓이 `app-release-finalizer`입니다. 과거 원장의 GREEN을 근거로 시작하지 마십시오. 차단 요인인 현재 검증 티켓은 호스트가 소유한 현재 세대의 정확한 실행에서 `symphony release check`를 통과해야 합니다. 재시작되었거나 호스트가 되돌린 검증 티켓은 Verify로 돌아가 증빙을 다시 생성해야 합니다. 수정 후 이전 사이클을 닫기 전에 호스트가 이 의존성을 새 검증 티켓으로 바꿉니다.

게이트를 통과한 경우:
1. `.oneshot/vault/delivery.md`을 작성하십시오(산출물과 SHA-256 목록, 실행 지침, verification.md의 타임스탬프를 인용한 brief.md 완료 기준 체크리스트).
2. `git add -A && git commit -m "deliver: oneshot-delivered" && git tag -a oneshot-delivered -m "Symphony OneShot delivery"`를 실행하십시오(태그가 이미 있으면 태그 지정은 생략).
3. 이 티켓의 상태를 `Delivered`로 설정하십시오. `delivery.md`를 가리키는 `## Resolution`을 추가하십시오.

게이트를 통과하지 못한 경우:
- 상태를 `Blocked`로 설정하고 실패한 검사를 `## Blocker`에 정확히 나열하십시오.

{% else %}
알 수 없는 레인: {{ issue.state }}. 상태를 `Blocked`로 설정하고 `## Blocker` 섹션에 알 수 없는 레인과 예상한 레인을 기록하십시오.
{% endif %}
