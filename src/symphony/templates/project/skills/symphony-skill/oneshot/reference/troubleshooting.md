# 문제 해결

## 오케스트레이터 세션이 계속 코드를 작성합니다

**증상**은 `bootstrap.sh`를 실행한 Claude 세션에서 티켓을 배정하는 대신
파일 구현을 시작하는 것입니다.

**원인**은 SYSTEM.md의 첫 번째 불변 조건을 다시 읽지 않은 것입니다.

**해결 방법**은 작업을 멈추고 `cat .oneshot/SYSTEM.md`를 실행한 다음,
`symphony-skill`의 위임 패턴을 여는 것입니다. 오케스트레이터가 수행할 수 있는 작업은
`symphony board new`, `symphony board mv`, `cat .oneshot/vault/*`, API 폴링뿐입니다.
코드를 변경해야 하면 Build 티켓을 배정하십시오.

## 티켓이 생성됐지만 워커가 가져가지 않습니다

```bash
# Diagnose
symphony doctor ./WORKFLOW.md
ps aux | grep symphony
PORT=$(python3 - <<'PY'
from pathlib import Path
import re
text = Path("WORKFLOW.md").read_text()
print(re.search(r"(?m)^  port: (\d+)$", text).group(1))
PY
)
curl -s "http://127.0.0.1:$PORT/api/v1/state" | jq '.counts, .running'
tail -50 log/symphony.log
```

일반적인 원인과 해결 방법은 다음과 같습니다.
- 서버가 실행되고 있지 않음 → `symphony ./WORKFLOW.md --port "$PORT" 2>> log/symphony.log &`
- 포트 충돌 → `FORCE=1 SYMPHONY_ONESHOT_PORT=auto`로 부트스트랩을 다시 실행하거나 비어 있는 포트를 `SYMPHONY_ONESHOT_PORT=<port>`로 지정하십시오.
- `agent.kind`가 설치된 CLI와 맞지 않음 → `which claude`/`which codex`
- `tracker.active_states`에 레인 이름이 누락됨(예를 들어 `Build`를 `build`로 잘못 표기) → YAML을 수정하십시오.

## 워커가 `worker_exit reason=error`로 종료됩니다

```bash
# Find the failing ticket and read its workspace logs
curl -s "http://127.0.0.1:$PORT/api/v1/state" | jq '.errors'
ls ~/symphony_workspaces/<TICKET-ID>/.symphony/
```

주요 원인과 해결 방법은 다음과 같습니다.
- `after_create` 훅 실패(예를 들어 자리표시자 URL로 `git clone` 실행) → WORKFLOW.md의 훅을 수정하십시오. OneShot 템플릿은 `: noop`을 사용하므로 훅을 변경한 경우에만 해당합니다.
- 에이전트 CLI 인증 누락(`claude`에 로그인하지 않았거나 `codex`에 API 키가 없음) → 인증을 수정하고 다시 시작하십시오.
- 작업 공간 디스크 용량 부족 → `du -sh ~/symphony_workspaces/*`

## 볼트가 계속 커지거나 claims.md가 지나치게 큽니다

**원인**은 항목 추가로 인해 원장 크기가 증가하는 정상 동작일 가능성이 높습니다.
실제로 문제가 될 정도(50MB 초과)라면 워커가 티켓당 너무 많은 턴을 쓰고 있습니다. 확인하십시오.
```bash
wc -l .oneshot/vault/claims.md .oneshot/vault/verification.md
```
한 티켓의 항목이 20개를 넘으면 `agent.max_turns`를 늘리는 것으로 해결되지
않으므로 Plan 레인에서 티켓을 나누십시오.

## Verify 레인이 같은 Build 티켓에 계속 RED를 부여합니다

`verification.md`에서 *정확히 어떤 불일치가 있는지* 확인하십시오. 세부 정보 없이
“테스트 실패”라고만 적혀 있다면 Verify 프롬프트를 따르지 않은 것입니다.
`templates/WORKFLOW.oneshot.md`에서 Verify 레인 프롬프트를 다시 붙여 넣으십시오.

실제 불일치가 있고 Build 워커가 이를 재현할 수 없다면 Verify와 Build의 작업
공간 환경이 달라졌을 가능성이 높습니다. 다음을 실행하십시오.
```bash
diff <(ls ~/symphony_workspaces/BUILD-N) <(ls ~/symphony_workspaces/VERIFY-1)
```
OneShot 패턴은 훅이 두 작업 공간을 동일한 기준 상태로 맞춘다고 가정합니다.
`before_run: git fetch && git reset --hard origin/main`이 없다면 추가하십시오.

## QA 레인이 PDF를 생성했지만 Deliver 게이트의 해시 검사가 실패합니다

**원인**은 `qa-pdf.sh` 실행 후 `qa-report.md`가 수정되어 현재 해시가
`verification.md`에 기록된 해시와 일치하지 않는 것입니다.

**해결 방법**은 QA 레인을 다시 실행하는 것입니다. PDF가 만들어진 후에는 누구도
`qa-report.md`를 수정하지 마십시오. 실제 문제가 발견된 경우 Build 티켓을
`Build`로 되돌리고 다시 QA를 거치게 하십시오.

## verification.md에 문제가 없어 보이지만 Deliver 레인에 `verify not green`이 표시됩니다

```bash
grep '^verdict:' .oneshot/vault/verification.md
```
게이트는 `verdict: GREEN`으로 시작하는 줄을 찾습니다. 대소문자를 구분하며
앞쪽 공백은 허용하지 않습니다. 검증 담당자가 `Verdict: green`으로 적었거나
들여쓰기를 넣었다면 grep이 실패합니다. verification.md를 올바른 형식으로 고치거나
게이트를 완화하십시오. 엄격한 게이트가 핵심이므로 완화는 권장하지 않습니다.

## 종료 상태에 도달하지 않은 티켓이 남은 채 루프가 끝납니다

```bash
symphony board ls
```
`Blocked` 상태이거나 재시도가 `agent.max_turns`를 초과한 티켓이 있으면
루프를 진행할 수 없습니다. 칸반 파일의 `## Blocker` 섹션에서 에이전트가 기록한
차단 사유를 확인하십시오. 일반적으로 API 키나 담당자의 결정이 필요한 외부 차단 요인입니다.
문제를 해결한 뒤 `symphony board mv
<ID> Build` 또는 해당 레인으로 이동하는 명령으로 차단을 해제하십시오.

## 브라우저 앱 QA에서 Playwright가 개발 서버를 찾지 못합니다

```bash
# Check the brief.md "How to run" section is correct
grep -A5 'How to run' .oneshot/vault/brief.md
# Test manually
curl -I http://localhost:3000   # or whatever port
```
QA 레인 프롬프트는 앱이 알려진 URL에서 실행 중이라고 가정합니다.
`brief.md`에 URL이 명시되지 않으면 QA 워커가 잘못 추측하거나
앱 시작이 테스트 실행과 경합할 수 있습니다. Brief 레인을 다시 실행하거나
직접 `brief.md`를 수정한 다음 흐름을 다시 진행하십시오.

## 비용이 급증합니다

OneShot 패턴은 토큰을 많이 소비합니다. 티켓별 새 컨텍스트 윈도우, 자율 반복 실행,
검증 재실행이 겹치면서 비용이 늘어납니다.

완화 방법은 다음과 같습니다.
- `agent.max_turns: 10`(기본값 20)으로 길어지는 루프를 제한하십시오.
- 작업이 세분화되어 있다면 Build/Verify 레인에서 `agent.kind: claude`를 설정하고
  `claude.command`에서 Haiku를 사용하십시오. Haiku 4.5는 Sonnet 성능의 약 90%를
  제공하며 비용은 약 3분의 1입니다.
- 병렬 비용을 제한하도록 `agent.max_concurrent_agents_by_state.Build`에 상한을 설정하십시오.
- 납품 증빙이 충분하면 루프를 일찍 종료하십시오. 산출물이 이미 기준을 충족하면
  이 패턴에서 Polish/Deliver는 필수가 아닙니다.

## 실행을 중단하고 싶습니다

```bash
# Stop the orchestrator process you launched for this WORKFLOW.md.
ps aux | grep 'symphony ./WORKFLOW.md'
symphony board ls                 # see what's where
# Optionally archive vault for later inspection
mv .oneshot .oneshot.aborted-$(date +%s)
```

## 진행이 막혔을 때의 대응 순서

1. `.oneshot/vault/decisions.log`를 읽으십시오. 최근 설계 변경에 이유가 있을 수 있습니다.
2. 실패한 티켓의 칸반 파일에서 `## Blocker` 또는 `## Issues`를 읽으십시오.
3. `verification.md`에서 가장 최근의 판정을 확인하십시오.
4. `qa-report.md`에서 가장 최근의 QA 결과를 확인하십시오.
5. 그래도 진행이 막혔다면 문제 티켓을 이전 레인으로 수동 전환한 뒤 다시 진행하십시오.
6. 최후의 수단으로 `symphony board mv <ID> Cancelled`를 실행하고
   새 Plan 티켓으로 작업을 다시 분해하십시오.
