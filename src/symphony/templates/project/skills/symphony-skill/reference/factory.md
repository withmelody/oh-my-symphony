# 자율 개발 팩토리

입문자를 위한 기본 파일 보드 방식으로 사용하세요. 역할 범위를 좁게 유지합니다.
Supergoal은 Wayfinder 작업 단위 하나를 계획하고 전달합니다. Symphony는 티켓을
스케줄링하고, 격리된 워크트리를 만들고, 실패한 작업을 재시도하고, 독립적인 Verify 턴을
실행합니다.

```bash
git init /path/to/project
symphony factory init /path/to/project --agent opencode
# Commit the generated files before starting workers:
git -C /path/to/project add .
git -C /path/to/project commit -m "Initialize Symphony factory"
# Edit /path/to/project/wayfinder/tickets/*.md
symphony factory sync /path/to/project/wayfinder
symphony factory start /path/to/project/wayfinder
```

Wayfinder 티켓은 YAML 프론트매터에 고정된 `id`, `title`, `route`,
`blocked_by`, `skills` 필드와 함께 `## Acceptance criteria`, `## Proof
commands`(또는 `## Proof`), `## Non-goals` 섹션을 사용합니다. 경로는
`GREENFIELD`, `DEBUG`, `LEGACY` 중 하나입니다. 동기화한 모든 티켓에는
`supergoal`이 할당됩니다. 필요한 경우에만 `superdesign`, `superpm`, `superqa`
보조 스킬을 추가하세요. 선택적 `kind` 값은 `customer-research`, `research`,
`design`, `product-spec`, `qa`, `ui`입니다. 선택적 `browser`는 YAML 불리언이어야
합니다. `factory init`은 복사하여 바로 사용할 수 있는 전체 스키마를 출력합니다.

동기화는 쓰기 전에 전체 의존성 그래프를 검증합니다. 기본적으로 모든 티켓과 티켓을
차단하는 의존 관계를 가져오며, 재실행해도 결과가 달라지지 않도록 원본 정보를
사용합니다. `Ready`를 벗어난 티켓은 다시 쓰지 않습니다. 오퍼레이터가 현재 실행할 수
있는 티켓만 가져오려는 경우 `--frontier-only`를 사용하세요.

패키지에는 런타임에서 사용할 버전이 고정된 `supergoal`, `superdesign`,
`superpm`, `superqa` 사본이 포함됩니다. 초기화와 동기화는 이 스킬들을 프로젝트에
복사하고, 별도의 사용자 지정 스킬은 홈 디렉터리에서 추가로 찾습니다. 오퍼레이터는
프로젝트의 사본을 수정할 수 있습니다. 스킬과 함께 브라우저 런타임이 설치되지는
않습니다. Superdesign 통과 조건에는 Node.js 18+, `@playwright/cli`
(`npm install -g @playwright/cli@latest`), `playwright-cli install --skills`,
그리고 시스템 Chrome 또는 `npx playwright install chromium`이 필요합니다.
SuperQA 브라우저 실행에는 `textual`, `playwright`, `pyyaml`, `pillow`가 필요하며,
그다음 `python -m playwright install chromium`을 실행해야 합니다. 의존성이나
브라우저를 처음 설치할 때 네트워크 액세스가 필요할 수 있습니다.

`Ready`는 시스템이 의존성을 검사하는 상태입니다. 이 단계에는 에이전트가 배정되지
않습니다. 동기화는 범위, 인수 검사, 증거, 경로를 검증합니다. Symphony는 의존성이
해결되지 않은 티켓을 `Ready`에 표시한 채로 두고, 실행 가능한 티켓은 작업 공간을
만들거나 에이전트 슬롯을 사용하지 않고 `Build`로 이동합니다.

`Build`에서 Wayfinder 티켓은 이미 승인된 범위와 계획이며, 그 섹션은 실행 기록으로
사용됩니다. 워커는 Supergoal을 한 번 읽은 뒤 빌드, 전체 명세 확인, 경계 사례 확인,
적대적 관점의 검토, 지정된 방식의 로컬 QA를 차례로 실행합니다. 두 번째 GOAL/PLAN/QA
실행 보관소는 만들지 않습니다. Build 계약에 따라 각 작업의 결과를 비어 있지 않은
짧은 섹션에 기록해야 독립적인 `Verify` 워커가 인수 기준별 증거 표를 추가하고 티켓을
Done으로 옮길 수 있습니다.

검증은 티켓의 Proof 섹션에 선언된 명령을 정확히 사용해야 합니다. 한 기준에 해당하는
표 셀에 인라인 코드 명령 여러 개를 명시할 수 있습니다. 선언된 모든 명령에 증거가
필요합니다. 새 Verify 턴은 현재 UTC 시각과 출력으로 Verification 섹션을 다시
작성합니다. 브라우저 작업에는 워크트리 안에 새로 만든 비어 있지 않은 보고서와 통과,
실패, 부수 효과의 명시적인 건수도 필요합니다. 이 검사들은 워커가 제시한 증거를
검증하고 Verify를 건너뛰는 것을 막습니다. 모델이 보고한 각 명령을 실행했는지는
독립적으로 입증하지 않습니다.

`Blocked`는 권한이나 환경이 부족할 때 작업 공간을 보존하며 자동 복구 티켓을 만들지
않습니다. 명시된 차단 원인을 해결한 뒤
`symphony board update <ID> --state Verify --workflow /path/to/WORKFLOW.md`로
증명 작업을 재시도하거나 제품 작업이 남았다면 `--state Build`를 사용하세요. 기존 턴
및 토큰 예산이 계속 적용되므로 재시도하기 전에 티켓의 예산 진단을 확인하세요.

Git 스냅샷에 실패하면(예: 인덱스 잠금이나 권한 오류) Symphony는 병합이나 제거를
진행하지 않고 제품 워크트리를 보존한 채 티켓을 일시 중지합니다. `## Blocker` 진단을
확인하고 보존된 워크트리를 삭제하지 않은 채 명시된 Git 문제를 해결하세요. 위 명령으로
티켓을 `Verify`로 되돌린 다음 TUI의 `P` 제어 기능 또는 실행 중인 서비스의
`POST /api/v1/<ID>/resume`으로 일시 중지를 해제하세요. 카드 이동과 별개로 저장된
일시 중지를 해제해야 합니다. 결과를 전달하기 전에 Verify를 다시 실행합니다. 원격
게시는 별도로 활성화해야 합니다.

팩토리 검증 워커가 Done을 기록한 뒤 토큰 예산을 초과하여 취소된 경우에도 Symphony는
워크트리를 보존하고 티켓을 안전한 미성공 레인(일반적으로 `Blocked`)에서 일시
중지합니다. 티켓의 Blocker에는 예산을 초과한 단계와 복구 절차가 기록됩니다. 한도를
변경하거나 재시도하기 전에 원인을 확인하세요. Verify에는
`agent.max_total_tokens_by_state.Verify`가 기본값 `agent.max_total_tokens`보다
우선합니다. 카드를 `Verify`로 되돌리고 앞서 설명한 오퍼레이터 제어 기능으로 일시
중지를 해제하세요. 결과를 전달하기 전에 새 검증을 완료해야 합니다. 워커가 작성한
Done 상태만으로는 로컬 병합을 확인할 수 없습니다.

대상에 결과를 성공적으로 전달한 뒤 Symphony는 자신이 작성한 Git 스냅샷 및 토큰
취소 진단에 `Resolved Blocker (history)` 표시를 붙입니다. 감사 목적으로 원본
메시지를 해당 제목 아래에 남깁니다. 오퍼레이터가 작성하거나 편집한 Blocker는
그대로 유지합니다. 두 번째 Blocker 제목이 안에 포함되거나 복구 지침이 반복되는 등
모호한 이전 진단도 유지합니다. 티켓 재개, Done 진입, 워크트리 커밋만으로는 전달
실패가 해결되지 않습니다. 원격에 게시하는 워크플로우에서는 로컬 커밋의 조상 관계만으로는
이전 전달 실패가 해결되었다고 표시할 수 없습니다.

### PowerShell 복구

팩토리 파일 보드의 `Blocker`를 검토한 뒤 다음 절차를 사용하세요. 아래에서
프로젝트 경로와 티켓을 설정하세요. 입력 메시지가 나오면 실행 중인 서비스의 기본
URI를 `factory start`에서 복사하세요. 보존된 워크트리와 데이터베이스를 유지하세요.

```powershell
$projectPath = 'C:\Work\My Product'
$workflow = Join-Path $projectPath 'WORKFLOW.md'
$ticket = 'TASK-1'
$baseUri = (Read-Host 'Paste the running factory service base URI').TrimEnd('/')
$ticketSegment = [Uri]::EscapeDataString($ticket)
symphony board show "$ticket" --workflow "$workflow"
if ($LASTEXITCODE -ne 0) { throw 'Ticket inspection failed; stop here.' }
```

계속하기 전에 명시된 원인을 해결하세요. 제품 작업이 새 검증을 받을 준비가 되었으면
`Verify`를 사용하고 제품 작업이 남았으면 `Build`를 사용하세요. 한도를 변경하기
전에 기존 예산 진단을 확인하세요. 다음 블록은 카드 상태를 변경하고 저장된 일시
중지를 명시적으로 해제합니다. 카드를 옮긴 뒤에는 일시 중지도 해제해야 합니다.

인증이 필요한 서비스라면 HTTP 명령에 구성된 인증 헤더를 전달하세요. 공유하는
출력에 인증 정보를 포함하지 마세요.

```powershell
symphony board show "$ticket" --workflow "$workflow"
if ($LASTEXITCODE -ne 0) { throw 'Ticket inspection failed; resume was not requested.' }
symphony board update "$ticket" --state Verify --workflow "$workflow"
if ($LASTEXITCODE -ne 0) { throw 'State update failed; resume was not requested.' }
$resume = Invoke-RestMethod -Method Post -Uri "$baseUri/api/v1/$ticketSegment/resume" -ErrorAction Stop
if ($resume.changed -eq $true) {
    Write-Output 'Pause cleared; fresh verification and delivery still need inspection.'
} else {
    Write-Warning 'No pause was cleared (changed=false). Inspect the current state; delivery is not confirmed.'
}
```

HTTP 오류가 발생하면 블록이 중단됩니다. 재개 요청에서 `404`가 반환되면 재개할
항목을 찾지 못했음을 뜻합니다. 상세 API에서 반환된 `404` 역시 결과 전달을
입증하지 않습니다. 두 응답 모두 보드와 서비스 로그에서 후속 확인이 필요합니다.

새 Verify가 성공하면 인수 기준 및 증명 명령별 결과를 검사하세요. 호스트는 결과를
전달하기 전에 워커의 커밋을 통합할 수 있으므로 워커가 테스트한 커밋이 대상
브랜치의 조상일 필요는 없습니다. 아래에서 실행에 사용한 실제 대상 브랜치를 사용한
다음, 해당 로그에서 호스트의 전달 커밋을 선택하세요.

```powershell
$targetBranch = Read-Host 'Target branch used by this factory run'
git -C "$projectPath" log -5 --oneline "$targetBranch"
if ($LASTEXITCODE -ne 0) { throw 'Target branch log inspection failed.' }
$deliveryCommit = Read-Host 'Host delivery commit from the target branch log'
git -C "$projectPath" show --stat --oneline "$deliveryCommit"
if ($LASTEXITCODE -ne 0) { throw 'Host delivery commit inspection failed.' }
git -C "$projectPath" status --short
if ($LASTEXITCODE -ne 0) { throw 'Target Git status inspection failed.' }
git -C "$projectPath" worktree list --porcelain
if ($LASTEXITCODE -ne 0) { throw 'Worktree inspection failed.' }
```

의도한 제품 변경 사항과 검증 증거가 호스트의 전달 커밋에 해당하는지 확인하고,
전달된 트리에서 티켓에 기록된 증명 명령을 다시 실행하세요. 변경된 파일이 있다면
검토하고, `Blocker`에 기록된 보존 워크트리 경로를 워크트리 목록 및 디스크와
대조하세요. 예상과 달리 남은 작업은 검토할 수 있도록 보존하세요. 보드의 `Done`,
일시 중지 해제, 로컬 커밋의 조상 관계를 각각 확인한 뒤에도 다른 전달 검사 항목이
남습니다. 원격 게시에는 별도로 구성된 증거가 필요합니다.

### 워커 제한 시간과 복구

로컬 목표는 제한된 시간 안에 실패를 감지하고 작업을 보존하며 복구할 수 있는
경로를 제공하는 것입니다. 호스팅된 모델의 가용성이나 응답 지연 시간을 보장하지
않습니다. 다음은 기존 기본값입니다. 실제 한도는 선택한 백엔드와 상태별
워크플로우 설정에 따라 달라집니다.

| 제한 대상 | 기본 한도 | 한도 초과 시 동작 |
| --- | --- | --- |
| Codex initialize 또는 thread/start 응답 | 요청당 `codex.read_timeout_ms: 20000` | 응답 제한 시간 진단을 보고하고 오퍼레이터가 복구할 수 있도록 티켓을 일시 중지합니다. |
| Codex turn/start 응답 | `codex.turn_timeout_ms: 3600000` | 턴 제한 시간 진단을 보고합니다. |
| 응답 후 Codex 턴 완료 | 같은 턴 제한을 적용해 별도로 대기 | 완료 제한 시간 초과를 보고합니다. 두 대기에는 각각 제한 시간이 적용됩니다. |
| 진행 중인 활동이 없는 워커 | `codex.stall_timeout_ms: 300000`, 상태를 대조할 때 검사 | 멈춘 워커를 취소합니다. 감지에는 폴링 지연(팩토리 기본값 30000 ms)과 프로세스 정리가 포함됩니다. |
| 알려진 일시적 과부하 또는 네트워크 오류 | 기본 재시도 지연은 순서대로 10초, 20초, 40초 | 지수 백오프를 사용합니다. 상한은 `agent.max_retry_backoff_ms`(300000 ms)이며, `agent.max_retries` 기본값은 3입니다. |

일반 제한 시간 초과, 정지, 기타 일시적이지 않은 실패는 티켓을 일시 중지합니다.
명시적으로 재개할 때까지 대기열의 재시도는 보류됩니다. 서비스 로그와 티켓 진단을
검토하고 명시된 의존성 문제를 해결한 뒤, 앞서 설명한 오퍼레이터 제어 기능으로
재개하세요. 재시도를 모두 소진하면 Escalation이 기록되고 티켓이 Blocked 상태가
됩니다. 다른 에이전트 어댑터는 자체 스트림 및 턴 제한 시간 처리 방식을 사용합니다.
Codex의 요청별 읽기 제한은 범용 HTTP 제한 시간으로 적용되지 않습니다.

### Windows 서비스 중단

새 Windows 백엔드 프로세스는 전용 감독 프로세스와 소유권이 지정된 작업 개체
내에서 실행됩니다. 호스트가 소유권을 기록한 뒤에만 감독 프로세스가 백엔드를
시작합니다. 오케스트레이터가 예기치 않게 종료되면 감독 프로세스가 해당 작업의
일반 자식 프로세스를 종료합니다. 서비스를 다시 시작하면 워크스페이스를 재사용하기
전에 기록된 작업 개체가 비었거나 사라졌는지 확인합니다. 오퍼레이터가 일시 중지한
경우에는 명시적으로 재개해야 합니다. 이 제어는 일반적인 자식 프로세스 생성에
적용됩니다. 외부 서비스, WMI, 예약된 작업, 기존 데몬에 제출한 작업에는 적용되지
않습니다.

이 소유권 식별 정보가 없는 이전 실행 기록은 프로세스 정리가 확인되지 않으면 계속
보호됩니다. 숫자로 된 프로세스 ID가 없다는 사실만으로는 이전의 모든 자손
프로세스가 종료되었음을 입증할 수 없습니다. 이러한 기록에 대해서는 워크트리와
실행 데이터베이스를 보존하고 오퍼레이터의 검토를 거쳐 복구하세요. 보류를
해제하려고 데이터베이스를 삭제하지 마세요. 권한이나 격리에 실패하면 백엔드를
격리 없이 시작하지 않고 실패를 보고합니다.

`factory init`은 이어서 사용할 정확한 Supergoal WAYFINDER 프롬프트를 출력합니다.
사용자의 규칙을 교체하지 않고 런타임 무시 규칙을 `.gitignore`에 병합합니다. 보드
카드, 워크트리, 로그, `WORKFLOW-PROGRESS.md`는 로컬 런타임 상태로 남습니다.
Wayfinder 명세와 제품 코드를 커밋하고 `kanban/*.md`는 커밋에서 제외하세요.
`factory start`는 동기화, Doctor(`--port` 재정의 포함), 관리되는 서비스의 순서로
실행합니다. Doctor에 실패하면 프로세스를 시작하기 전에 중단합니다. 검증을 마친
Done 작업은 팩토리를 시작한 브랜치에 로컬로 병합됩니다. 원격 게시를 활성화하려면
업스트림과 `agent.auto_merge_push_target: true`를 구성하세요. 고급 프로덕션
파이프라인에는 `examples/advanced/WORKFLOW.file.example.md`를 사용하세요.

각 워커의 `kanban/`은 호스트 보드를 가리키는 링크여야 합니다. 설정 훅은 비어
있는 체크아웃 디렉터리를 그 링크로 대체하며, 안전하게 다시 실행할 수 있습니다.
이전 저장소에서 추적 중인 카드로 인해 비어 있지 않은 실제 디렉터리가 만들어지면
복구 메시지를 표시하고 중단합니다. 이 상태에서 계속하면 워커가 스케줄러에서
볼 수 없는 오래된 사본을 편집할 수 있습니다.

기본 제공 정리 훅은 Git이 워크트리를 제거하기 전에 보드 링크와 Windows 디렉터리
접합점을 분리합니다. 먼저 워크트리의 저장소, 위치, 등록 정보와 구성된 각 보드
대상을 검증합니다. 정리 진단만으로는 사용자 지정 훅이 디렉터리를 보존한다고
볼 수 없습니다. 훅이 실패해도 Symphony의 기존 작업 공간 관리자는 자체 제거를
계속 진행합니다.

Symphony를 업그레이드해도 기존 프로젝트에 복사된 훅은 다시 쓰지 않습니다.
이전 프로젝트를 Windows에서 사용하기 전에 사용자 지정 내용을 보존하고
`before_run` 및 `before_remove` 블록을 현재
`examples/advanced/WORKFLOW.file.example.md`(Linear의 경우 `WORKFLOW.example.md`)와
비교하세요. 복사된 `scripts/symphony-setup-worktree.sh`도 갱신하세요. 고급
새로고침에서 보존한 워크트리를 제거하고 다시 연결하는 데 이 스크립트를 사용하므로
정리 작업은 동일한 공유 링크를 보호해야 합니다. 오래되고 비어 있는 대상을 처리할
때 설정 스크립트의 기존 메타데이터 정리 기능이 잠기지 않은 다른 오래된 등록
정보도 제거할 수 있습니다. 유효하거나 잠긴 워크트리를 보존하며 일반적인 브랜치
체크아웃 검사를 사용합니다.
팩토리 프로젝트에서는 `scripts/factory-remove-worktree.sh`도 현재 팩토리
템플릿과 비교해야 합니다. 이 정리 어댑터는 패키지 내부의
`symphony._worktree_cleanup` 헬퍼와 Symphony가 제공하는 인터프리터를 사용하므로
설치된 패키지와 함께 갱신하세요. 갱신 내용을 검토한 뒤
`symphony doctor ./WORKFLOW.md`를 실행하세요. Windows에서는 Git이 공유 보드의
디렉터리 접합점을 따라 들어갈 수 있으므로 `git worktree remove --force`를
직접 호출하는 이전 훅을 유지하지 마세요.

## 데이터와 외부 서비스

팩토리는 보드, 워크트리, 진행 상태, 실행 진단을 로컬 프로젝트에 보관합니다.
티켓과 로그에 작업 텍스트, 코드, 명령 출력, 경로, 에이전트 응답이 포함될 수
있습니다. 진단 자료를 묶어 공유하기 전에 확인하세요. 런타임 무시 규칙은 이
파일들을 일반적인 제품 커밋에서 제외합니다. 해당 파일은 암호화되지 않습니다.

선택한 에이전트 CLI는 렌더링된 티켓 프롬프트와 작업 공간에 대한 액세스 권한을
받습니다. 해당 에이전트와 실행하는 도구는 구성된 외부 서비스에 프롬프트, 코드,
파일을 보낼 수 있습니다. 각 서비스의 인증, 요금, 보존 및 데이터 취급 약관이
적용됩니다. 민감한 작업을 배정하기 전에 이러한 설정을 확인하세요. 로컬 파일
보드를 사용해도 호스팅된 코딩 에이전트는 외부에서 실행됩니다.
앞서 설명한 대로 팩토리의 원격 Git 게시는 별도로 활성화해야 합니다.

Symphony는 저장소의 [Apache 2.0 라이선스](../../../LICENSE)에 따라 제공됩니다.
지원 요청이나 의견은 인증 정보와 비공개 프로젝트 내용을 제거한 뒤
[프로젝트 이슈 트래커](https://github.com/cskwork/oh-my-symphony/issues)에
남기세요. 팩토리는 Symphony 제품 계정이나 구독을 생성하지 않습니다.
