# 운영 가이드

> **deep 레인 프리셋으로 제공됩니다.** Symphony는 이 파이프라인을
> 8개 레인의 내장 **deep** 프리셋(`Intake → Research → Plan → Review
> → Build → QA → Verify → Document`)으로 제공합니다. 관리자 UI 설정
> 페이지나 `POST /api/v1/workflow/presets/apply`로 전환할 수 있고 프롬프트는
> `docs/symphony-prompts/file/deep/`에 있습니다. 새 보드에는 프리셋을 우선 사용하고,
> 독립형 단일 파일 템플릿이 필요할 때 이 OneShot 번들을 사용하십시오.
> 이 폴더의 설명과 배포된 동작이 다를 때는 프리셋을 따르십시오.

이 파일에는 OneShot 실행 중 오퍼레이터에게 필요한 세부 사항을 담았습니다.
분량이 많아 `SKILL.md`에서 별도로 분리했습니다.

## OneShot 경로와 개별 Symphony 운영의 차이

| 개별 운영 | OneShot 경로 |
|---|---|
| 작업 하나마다 티켓 하나를 작성합니다. | 프롬프트 하나를 작성하면 라우터가 티켓 N개를 생성합니다. |
| 레인 하나로 충분할 수 있습니다. | 여러 레인으로 구성합니다. Brief, Plan, Build, Verify, QA, Polish, Deliver가 사용됩니다. |
| 지식 공유는 선택 사항이며 오퍼레이터 세션에 국한됩니다. | 모든 티켓이 `.oneshot/vault/`를 읽고 씁니다. |
| 오퍼레이터가 직접 검증을 판단합니다. | Deliver에 들어가기 전에 엄격한 검증 게이트를 통과해야 합니다. |
| 브라우저 QA는 필요에 따라 수행합니다. | 브라우저 QA에는 Playwright, 스크린샷, PDF 보고서가 필요합니다. |

## 범위에 따른 규모 조정

전체 파이프라인은 7개 레인으로 구성되지만 범위가 매우 작으면 일부 레인을 생략합니다.
Plan 레인이 어떤 티켓을 생성할지 결정합니다.

| 범위 | 일반적인 티켓 구성 |
|---|---|
| 한 줄 버그 수정 | Brief -> Plan -> Build 1개 -> Verify -> Deliver. 일반적으로 QA와 Polish는 생략합니다. |
| 단일 기능 | Brief -> Plan -> Build 1~3개 -> Verify -> 브라우저 앱이면 QA -> Deliver. |
| 리팩터링 | Brief -> Plan -> Build N개 -> Verify -> Deliver. |
| 전체 제품 | 레인 7개를 모두 사용하고 필요에 따라 Build 작업을 여러 개로 나눕니다. |

볼트, 게이트, 티켓 배정만 수행하는 오케스트레이션 및 작업 순서에 따른 티켓 번호는
범위에 상관없이 동일합니다.

## 초기화 및 실행

저장소 루트에서 실행하십시오.

```bash
# 0. Preflight
symphony doctor ./WORKFLOW.md

# 1. Bootstrap vault, workflow, and intake ticket
bash skills/symphony-skill/oneshot/templates/bootstrap.sh \
  "<user's one-shot prompt>"

# 2. Launch headless on the port bootstrap wrote into WORKFLOW.md
PORT=$(python3 - <<'PY'
from pathlib import Path
import re
text = Path("WORKFLOW.md").read_text()
print(re.search(r"(?m)^  port: (\d+)$", text).group(1))
PY
)
symphony ./WORKFLOW.md --port "$PORT" 2>> log/symphony.log &

# 3. Poll instead of tight-looping
while true; do
  state=$(curl -s "http://127.0.0.1:$PORT/api/v1/state" | jq -r '.issues[] | select(.identifier|startswith("DELIVER")) | .state' | head -1)
  curl -s "http://127.0.0.1:$PORT/api/v1/state" | jq '.counts'
  case "$state" in
    Delivered) echo "delivered"; break ;;
    Blocked|Cancelled) echo "stopped: $state - see kanban/DELIVER-*.md ## Blocker"; break ;;
  esac
  sleep 30
done

# 4. Inspect proof
ls .oneshot/vault/artifacts/
cat .oneshot/vault/verification.md
cat .oneshot/vault/delivery.md
```

부트스트랩은 기본 포트로 `9999`를 사용하고 사용 중이면 빈 포트를 자동으로 골라
그 값을 `WORKFLOW.md`에 기록합니다. 특정 포트를 지정하려면
`SYMPHONY_ONESHOT_PORT=<port>`로 부트스트랩을 실행하십시오. 항상 자동으로 선택하려면
`SYMPHONY_ONESHOT_PORT=auto`를 사용하십시오.

## Deliver 게이트 요약

`reference/lanes.md`와 `templates/WORKFLOW.oneshot.md`에 정확한 게이트가 있습니다.
Deliver가 요구하는 최소 조건은 다음과 같습니다.

- `brief.md`, `plan.md`, `verification.md`가 존재하며 비어 있지 않아야 합니다.
- `verification.md`에 `verdict: GREEN`이 있어야 합니다.
- 브라우저 앱은 `.oneshot/vault/artifacts/qa-report.pdf`가 필요합니다.
- 브라우저 앱의 `qa-report.md`는 `Verdict: APPROVED FOR DELIVERY`로 끝나야 합니다.

앱 납품에는 저장소 루트의 `release-contract.yaml`과 엄격한
`docs/<verifier>/qa/release-evidence.json` 게이트가 추가됩니다. `symphony release check
./WORKFLOW.md --ticket <current-verifier> --workspace <verifier-workspace>`를 실행하십시오.
현재 대상과 네이티브 산출물이 정확히 검사를 통과해야 합니다. 이전 GREEN은 과거 이력입니다.
수정 후에는 새 검증 티켓이 필요하며 `app-release-finalizer`가 이를 기다립니다.
검증 실행과 수정 사이클 변경은 파일 트래커만 지원합니다. 라벨이 지정된 원격 카드는
에이전트 턴 전에 거부되며 이 기능을 사용하지 않는 원격 워크플로는 그대로 유지됩니다.

CLI 검사는 읽기 전용입니다. 호스트가 관리하는 게이트 세대와 정확한 실행 연결이 수명 주기 제어
권한을 부여합니다. 호스트가 승인을 유지하면 같은 검증 실행을 이어갈 수 있습니다.
호스트가 되돌리거나 다시 배정해 재시작되면 Verify에서 증빙을 다시 생성하십시오.
설정된 로컬 대상 브랜치를 먼저 동기화하십시오. Symphony는 원격 상태를 가져오지 않습니다.
시작 시 증빙 정리는 전용 리스로 보호됩니다. 작업 공간을 수동으로 삭제하여 이를 우회하지 마십시오.

## 번들 템플릿

| 파일 | 용도 |
|---|---|
| `templates/bootstrap.sh` | 원샷 프롬프트에서 볼트, 워크플로, 접수 티켓을 생성합니다. |
| `templates/WORKFLOW.oneshot.md` | 모든 레인 프롬프트와 게이트가 포함된 즉시 사용 가능한 워크플로입니다. |
| `templates/SYSTEM.md` | `.oneshot/`에 복사되는 오케스트레이터 운영 원칙입니다. |
| `templates/playwright-qa.spec.ts` | 브라우저 QA 테스트 기본 틀입니다. |
| `templates/qa-pdf.sh` | Markdown QA 보고서와 스크린샷으로 PDF를 생성합니다. |

## 흔히 하는 실수

| 증상 | 원인 | 해결 방법 |
|---|---|---|
| 오케스트레이터가 코딩을 시작합니다. | 티켓 배정만 해야 한다는 불변 조건을 무시했습니다. | 중단하고 Build 티켓을 배정하십시오. |
| 티켓에서 작업이 중복됩니다. | 워커가 볼트를 건너뛰었습니다. | `reference/lanes.md`에서 레인 프롬프트를 다시 읽으십시오. |
| Verify는 통과했지만 앱이 고장 났습니다. | Verify에서 재실행 없이 작업 기록을 신뢰했습니다. | 처음부터 다시 실행하고 실제 출력을 기록하십시오. |
| `qa-report.pdf`가 없는데 Deliver가 종료되었습니다. | Deliver 게이트를 건너뛰었거나 수정했습니다. | `templates/WORKFLOW.oneshot.md`에서 게이트를 복원하십시오. |
| 볼트 이력이 사라집니다. | 추가 전용 원장을 덮어썼습니다. | Git이나 백업에서 복원하고 원장에는 항목만 추가하십시오. |
