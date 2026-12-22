# `WORKFLOW.md` 작성

`WORKFLOW.md`는 두 가지 내용을 담는 **혼합 파일**입니다.
- **YAML 프런트매터**는 오케스트레이터 설정(트래커, 훅, 에이전트 등)을 담습니다.
- **프롬프트 소스**는 `prompts:` 아래에 선언한 외부 파일을 사용합니다. 일치하는 프롬프트
  파일이 설정되어 있지 않으면 프런트매터 뒤의 엄격 모드 Liquid 본문을 사용합니다.

편집할 때 런타임 설정과 에이전트 지침을 구분합니다. 새 워크플로에는 `prompts.base`와
`prompts.stages`를 우선 사용합니다. 본문은 기존 워크플로와의 호환을 위한 대체 경로입니다.

## 최소 템플릿

```markdown
---
tracker:
  kind: file
  board_root: ./kanban
  active_states: [Todo, "In Progress", Verify, Document]
  terminal_states: ["Human Review", Done, Blocked, Archive]

workspace:
  root: ~/symphony_workspaces

hooks:
  after_create: |
    : noop
  before_run: |
    : noop
  after_run: |
    echo "run finished at $(date)"

agent:
  kind: claude          # codex | claude | gemini | opencode | pi | prime-agent
  max_concurrent_agents: 1
  max_turns: 20
  crash_continuation: true

claude:
  command: claude -p --output-format stream-json --verbose
  resume_across_turns: true
  turn_timeout_ms: 3600000

prime_agent:
  command: prime-agent -p --mode json
  resume_across_turns: true
  turn_timeout_ms: 3600000

server:
  port: 9999

prompts:
  base: ./docs/symphony-prompts/file/base.md
  stages:
    Todo: ./docs/symphony-prompts/file/stages/todo.md
    "In Progress": ./docs/symphony-prompts/file/stages/in-progress.md
    Done: ./docs/symphony-prompts/file/stages/done.md
---

`prompts:`를 제거했거나 현재 단계와 일치하는 프롬프트가 없을 때만 이 본문을 사용합니다.

티켓 {{ issue.identifier }}: {{ issue.title }} 작업을 시작합니다.
…
```

## 에이전트 선택

`agent.kind`를 설정합니다.
- **`codex`** — Codex `app-server`. 여러 턴으로 구성된 JSON-RPC 세션에 가장 적합하며 가장 성숙한 백엔드입니다. stdio JSON-RPC 연결을 장기간 유지하며 실행 전체에서 프로세스 하나를 사용합니다.
- **`claude`** — Claude Code. 매 턴 새 하위 프로세스를 실행하고 2번째 턴부터 `--resume <session-id>`를 사용합니다. 이벤트 스트림은 NDJSON입니다.
- **`gemini`** — Gemini CLI. 매 턴 새 하위 프로세스를 실행합니다. 현재 릴리스에는 특정 세션을 정확히 재개하는 옵션이 없으므로 Symphony는 호출마다 독립된 한 턴으로 처리하고 로컬 세션 UUID는 원격 측정에만 사용합니다.
- **`opencode`** — OpenCode CLI(`opencode run --format json --auto`). 매 턴 새 하위 프로세스를 실행합니다. Symphony는 문서에 지정된 `message` 인수로 프롬프트를 전달하며, OpenCode가 세션 ID를 보고한 이후 이어지는 턴에는 `--session <id>`를 추가합니다. JSON 이벤트에서 사용량을 가능한 범위까지 파싱합니다.
- **`pi`** — Pi 코딩 에이전트(`pi --mode json -p ""`). 매 턴 하위 프로세스를 실행하고 2번째 턴부터 `--session <id>`로 재개합니다. 이벤트는 JSONL입니다. 하나의 CLI에서 Anthropic, OpenAI, Gemini, Bedrock 백엔드를 사용할 수 있어 Symphony 설정을 바꾸지 않고 LLM 제공업체를 전환할 수 있습니다. 인증하려면 `pi`를 실행해 `/login`으로 한 번 로그인합니다(OAuth). 자격 증명은 `~/.pi/agent/auth.json`에 캐시되며 Symphony가 시작하는 모든 하위 프로세스에 상속됩니다. 인증 파일이 없으면 `symphony doctor`가 경고합니다.
- **`prime-agent`** — Prime Agent(`prime-agent -p --mode json`). 매 턴 하위 프로세스를 실행하고 `--resume <id>`로 세션을 이어 갑니다. Pi와 같은 JSONL 이벤트 프로토콜을 사용합니다. `prime-agent`를 실행한 뒤 `/login`을 사용하거나 제공업체 API 키로 인증합니다. 자격 증명은 `~/.prime/agent/auth.json`에 캐시되며 인증 파일이 없으면 `symphony doctor`가 경고합니다.

각 백엔드는 자신의 설정 블록(`codex`, `claude`, `gemini`, `opencode`, `pi`, `prime_agent`)만 읽습니다.
`codex.linear_graphql` 클라이언트 도구는 `agent.kind: codex`일 때만 노출됩니다.

`agent.kind`는 워크플로 전체의 기본값입니다. 파일 기반 보드에서는 개별 티켓의
프런트매터에 다른 백엔드를 지정할 수 있습니다.

```yaml
---
id: TASK-001
title: Run this one with Codex
state: Todo
agent:
  kind: codex
---
```

Symphony는 수동으로 편집한 카드에서 중첩 없는 별칭인 `agent_kind: codex`도 허용합니다.
이 재정의는 백엔드 종류만 지정합니다. 명령, 시간 제한, 재개, 샌드박스 설정은 여전히
`WORKFLOW.md`의 해당 전역 백엔드 블록에서 가져옵니다. 파일 보드 CLI로 티켓을 만들 때는
`symphony board new TASK-001 "title" --agent-kind codex`를 사용합니다.

티켓에 고정한 설정과 전역 기본값 사이에는 선택적으로 상태별 라우팅을 적용할 수 있습니다.
`agent.stage_kinds`로 보드 상태를 에이전트 종류에 연결하면, 간단한 레인은 저렴하고 빠른
에이전트가 맡고 복잡한 레인은 성능이 높은 기본 에이전트가 맡게 할 수 있습니다.

```yaml
agent:
  kind: claude
  stage_kinds:
    Todo: gemini
    Document: gemini
```

할당 시에는 티켓에 고정한 `agent_kind`, `agent.stage_kinds[state]`, `agent.kind` 순서로
백엔드를 선택합니다. 한 번의 할당 중에 방문하는 레인 전환까지 포함해 단계가 바뀔 때마다
백엔드를 다시 결정합니다.

### 비정상 종료 후 작업 재개

`agent.crash_continuation`의 기본값은 `true`입니다. 강제 종료나 관리형 서비스 재시작 이후
Symphony는 먼저 이전 백엔드 프로세스를 격리하고 종료한 다음 마지막으로 완료된 턴의
체크포인트에서 새 Run 시도를 만듭니다. Codex, Claude Code, OpenCode, Pi, Prime Agent는
정확한 세션 식별자로 재개합니다. Gemini, AGY, Kiro, 에이전트나 상태가 일치하지 않는 경우,
애플리케이션 릴리스 검증 또는 마무리 실행의 경우에는 보존된 작업공간에서 새 세션을 시작합니다.
Codex는 작업 시작 전에 누락된 세션을 거부하고 즉시 대체 경로로 전환할 수 있습니다. 턴마다
실행하는 CLI는 첫 호출을 정확한 ID에 연결합니다. 거부되면 해당 복구 시도를 실패 처리하고
이후 재시도에서 새 세션을 시작합니다. 중단된 턴은 다시 실행될 수 있으며, 임의의 외부 도구 작업에
대해 정확히 한 번 실행을 보장하지 않습니다. 재시작 시 새 세션을 사용하는 동작을 유지하려면
`crash_continuation: false`를 설정합니다.

### Codex 작업공간 샌드박스와 패키지 레지스트리

스레드 샌드박스의 범위를 워커 작업공간으로 제한합니다. Codex 워커가 패키지 레지스트리에서
의존성을 설치해야 할 때는 v2 턴 정책에서만 네트워크를 허용합니다.

```yaml
codex:
  thread_sandbox: workspace-write
  turn_sandbox_policy: {type: workspaceWrite, networkAccess: true}
```

문자열 단축 표기인 `turn_sandbox_policy: workspace-write`도 계속 유효하며, 이 방식의 v2
페이로드는 기본적으로 네트워크 접근을 허용하지 않습니다. 유형 태그가 있는 정책은 파일시스템
범위를 제한한 채 턴에 네트워크를 허용하므로 레지스트리 다운로드 실패만으로는
`danger-full-access`가 필요하지 않습니다. 플랫폼 샌드박스가 브라우저 런타임을 차단하는 경우처럼
작업공간 및 네트워크 권한 범위를 벗어나는 OS 기능이 필요하다는 것을 확인한 후에만
`danger-full-access`를 사용합니다.

Symphony는 유형 태그가 있는 정책 딕셔너리를 Codex로 그대로 전달하고 자동 감지한 심볼릭 링크와
Git 워크트리 경로를 계속 `writableRoots`에 병합합니다. `thread_sandbox` 아래에는 유형 태그가 있는
객체를 지정하지 않습니다. Codex는 스레드를 시작할 때 이 필드에 케밥 표기법 문자열을 기대합니다.

## 프롬프트 파일

현재 권장하는 형식은 다음과 같습니다.

```yaml
prompts:
  base: ./docs/symphony-prompts/file/base.md
  stages:
    Todo: ./docs/symphony-prompts/file/stages/todo.md
    "In Progress": ./docs/symphony-prompts/file/stages/in-progress.md
    Verify: ./docs/symphony-prompts/file/stages/verify.md
    Document: ./docs/symphony-prompts/file/stages/document.md
    Done: ./docs/symphony-prompts/file/stages/done.md
```

할당할 때 Symphony는 `base`와 현재 티켓의 `state`에 해당하는 파일만 보냅니다.
경로는 `WORKFLOW.md`를 기준으로 해석하며 `$VAR` 값은 일반적인 설정 간접 참조를 통해 확장합니다.
단계 키는 앞뒤 공백을 제거한 뒤 대소문자를 구분하지 않고 비교합니다.

프롬프트 파일이 없으면 `prompt file not found` 오류와 함께 설정 검증에 실패합니다. `prompts:`가
없거나 해당 상태에 단계 파일이 설정되지 않았다면 Symphony는 프런트매터 아래 인라인 본문을
사용합니다. 본문은 기존 워크플로와의 호환을 위한 짧은 대체 프롬프트로만 유지하고, 모든 단계의
규칙을 저장하는 기본 위치로 사용하지 않습니다.

## 훅

각 훅은 작업공간 디렉터리에서 실행하는 셸 스크립트입니다.

| 훅 | 실행 시점 | 일반적인 용도 |
|-----------------|-------------------------------------|-------------------------------------|
| `after_create` | 작업공간 최초 생성 시(`reuse_policy: preserve`), 또는 `reuse_policy: refresh`에서 재사용할 때마다 | `symphony/<ID>` 브랜치에 호스트 저장소의 `git worktree`를 연결하고 마지막 스쿼시에 쓸 분기 지점을 기록합니다(`git config symphony.basesha <HEAD>`). |
| `before_run` | 매 턴 실행 전 | `git fetch`로 최신 원격 참조를 가져옵니다. 실행 중인 에이전트 작업이 사라지므로 **`git reset --hard`는 절대 실행하지 않습니다**. |
| `after_run` | 매 턴 실행 후 | 턴마다 **커밋하거나 기존 커밋을 갱신**합니다. 첫 턴에서 `wip: turn …` 커밋을 만들고 이후 턴마다 `--amend --no-edit`로 갱신합니다. 브랜치에는 커밋 하나만 남지만 매 턴의 결과가 `.git/objects`에 영구 기록됩니다. |
| `before_remove` | 작업공간 정리 전 | 소유한 워크트리를 검증하고 공유 링크를 분리한 다음 Git 등록 정보와 디렉터리를 제거합니다. |

### 기본 작업공간 구성 방식인 `git worktree`

`WORKFLOW.example.md`와 `WORKFLOW.file.example.md`에 포함된 `after_create` 훅은 새
`symphony/<ID>` 브랜치에서 티켓별 작업공간을 `$SYMPHONY_WORKFLOW_DIR`의 **Git 워크트리**로
연결합니다. 코드 변경은 전달할 때까지 해당 브랜치에 유지되며 공유 보드 파일은 호스트 체크아웃에서
실시간으로 반영됩니다. 운영자는 각 기능 브랜치를 즉시 확인할 수 있습니다.
`agent.feature_base_branch`는 새 `symphony/<ID>` 브랜치의 시작점을 지정하며 비어 있으면
현재 호스트 브랜치를 사용합니다. 기본 Document 프롬프트는 티켓을 `Done`으로 옮기기 전에
`symphony/<ID>`를 `agent.auto_merge_target_branch`에 병합합니다. 값이 비어 있으면 기능 브랜치의
기준 브랜치 또는 현재 호스트 브랜치를 사용합니다. 관리 웹 앱은 두 값 모두에 실제 로컬 Git
브랜치 선택기를 제공하며, Done 이후의 자동 병합은 이전 프롬프트 팩과의 호환을 위한 대체 동작입니다.
워크트리는 호스트의 객체 데이터베이스를 공유하므로 전체 복제보다 설정 시간이 훨씬 짧고
호스트 측 `git` 명령에서 브랜치를 즉시 확인할 수 있습니다. 기본 설정인 `reuse_policy: preserve`에서는
Symphony가 임의의 `after_create` 본문을 다시 실행하지 않습니다. 기존 작업공간의 경우 이 워크플로
저장소를 공유하고 연결 관계가 정확하며, 무시되지 않은 미추적 파일을 포함해 깨끗하고,
`symphony/<ID>`의 최신 커밋이 설정된 로컬 대상 브랜치에 포함되면서 엄격히 뒤처져 있을 때만
패스트포워드합니다. Symphony는 대상 브랜치의 불변 SHA를 캡처해 해당 위치에서
`git merge --ff-only`를 수행합니다. 그 뒤 대상 브랜치에 추가된 커밋은 정상적인 변경으로
취급해 전달 관문에서 처리합니다. 워크트리 로컬 `symphony.basesha`는 캡처한 대상 SHA로
갱신됩니다. 변경 사항이 있거나, 브랜치가 갈라졌거나, 최신 커밋이 같거나, 대상이 없거나,
예상치 못한 상태이거나 경합 중인 작업공간은 그대로 둡니다. 작업공간이 정리되어 셸 설정 훅이
다시 만들어야 하는 경우, 훅은 워크트리를 연결하기 전에 비교 후 교환 방식으로 제한된 범위에서
브랜치 참조를 갱신합니다. 재사용 시 설정된 생명주기 훅을 의도적으로 다시 실행할 경우에만
`reuse_policy: refresh`를 설정합니다.

서로 호환되는 설정 훅과 `before_remove` 훅은 검증을 포함한 정리 절차를 공유합니다. 작업공간의
위치, 저장소, 등록 정보, 보드 링크를 확인한 다음 링크를 분리하고 워크트리를 제거합니다.
Windows에서는 해당 제거 명령에 한해 Git의 긴 경로 지원을 활성화합니다. 디렉터리 정션이 연결된
채로 직접 삭제하면 호스트 보드가 삭제될 수 있습니다.

미리 만든 새 빈 디렉터리는 `worktree add`에 사용할 수 있도록 그대로 둡니다. 오래된 빈 등록으로
검증되면 설정은 워크트리를 일반 방식으로 다시 연결하기 전에 기존 Git 기본 메타데이터 정리 절차를
유지합니다. 이 정리는 관련 없는 등록 중 잠기지 않은 오래된 등록도 제거할 수 있으며, 유효하거나
잠긴 등록은 보존합니다. 오류가 발생하거나 정리 후에도 등록이 남아 있으면 명시적으로 설정을
중지합니다. 훅은 브랜치를 강제로 두 번째로 체크아웃하지 않습니다.

기존 프로젝트에 복사한 `scripts/symphony-setup-worktree.sh`와 정리 훅은 Symphony 패키지와 함께
갱신하되 사용자 지정 내용을 보존합니다. 패키지 설치만으로는 이 파일들이 갱신되지 않습니다.
사용자 지정 훅은 기존 생명주기 동작을 유지합니다. 훅이 실패해도 작업공간 관리자가 디렉터리를
보존한다는 보장은 없습니다.

코드가 WORKFLOW.md가 있는 저장소와 *다른* 원격 저장소에 있다면(설정 전용 저장소가 있는 Linear
구성에서 흔함) 워크트리 명령을 `git clone <remote> .`으로 바꿉니다. 저장소 없이 실험하는 동안에는
`: noop`을 사용합니다.

### 티켓당 커밋 하나(`agent.auto_commit_on_done`)

기본값인 `agent.auto_commit_on_done: true`는 `symphony/<ID>` 브랜치에서
**티켓당 커밋 하나를 보장**합니다.

1. `after_create`가 분기 지점을 기록합니다(`git config symphony.basesha
   $(git rev-parse HEAD)`).
2. `after_run`은 매 턴의 변경 사항을 브랜치에 있는 `wip: turn …` 커밋 하나로 모읍니다.
   첫 턴에 커밋을 만들고 나머지는 커밋을 갱신합니다. 각 턴의 트리가 `.git/objects`에 저장되므로
   SIGKILL 또는 호스트 재부팅 같은 강제 종료 후에도 남습니다.
3. 워커가 정상 종료할 때(Done, Cancelled, Blocked)와 모든 정리 경로
   (`reconcile_terminate_terminal`, `_startup_terminal_cleanup`)에서 오케스트레이터의
   `commit_workspace_on_done`은 다음을 수행합니다.
   - `symphony.basesha`를 읽습니다.
   - `git reset --soft <basesha>`로 임시 커밋과 에이전트가 작성한 모든 커밋을 인덱스에 모읍니다.
   - `git commit -m "<ID>: <title>[ <suffix>]"`로 티켓에 해당하는 커밋 하나를 만듭니다.

결과적으로 `git log symphony/<ID>`에는 정확히 **기준 커밋과 추가 커밋 하나**가 표시됩니다.
Document 단계에서는 티켓을 `Done`으로 옮기기 전에 해당 브랜치를 실제 병합 또는 PR로 대상 브랜치에
병합합니다.

`agent.auto_merge_push_target`의 기본값은 `true`입니다. 대상에 로컬 `--no-ff` 병합을 수행한 뒤
Symphony는 대상 브랜치를 설정된 업스트림에 게시하고 확인합니다. 로컬에서만 작업하려면
`false`로 설정합니다. 이 경우에도 동일한 로컬 병합 안전 검사를 실행하며, 기능 브랜치 최종
이력 검사와 대상 병합에서 `git push` 또는 `git ls-remote`를 실행하지 않습니다. 릴리스 증빙
티켓은 이 설정과 관계없이 로컬 감사 스냅샷으로 유지됩니다.

커밋 제목 규칙은 다음과 같습니다.

| 종료 방식 | 제목 |
|------------------------------------|----------------------------------------------------|
| `Done`에 도달한 후 워커 정상 종료 | `<ID>: <title>` |
| 기타 종료 상태(Cancelled) | `<ID>: <title> [state: Cancelled]` |
| 상태 조정 또는 시작 과정에서 강제 정리 | `<ID>: <title> [state: <state>]` 또는 `[exit: …]` |

**실행 도중 강제 종료 후 복구**. 정리가 시작되기 전에 Symphony 자체에 SIGKILL이 발생해도
턴별 amend 처리 덕분에 브랜치에는 마지막으로 완료된 턴의 임시 커밋이 남습니다. 영구 저장 위치는
`.git/refs/heads/symphony/
<ID>` 및 `.git/objects`입니다. 운영자는 `git -C <host> commit --amend -m "<ID>: <title>"`로
수동으로 제목을 변경한 후 병합할 수 있습니다.

**pre-commit 훅 호환성**. 턴별 커밋과 최종 스쿼시 커밋 모두 호스트 저장소의 pre-commit 훅을
따릅니다. 훅이 실패하면 자동 커밋도 실패하고 운영자는 `log/symphony.log`에서 거부 사유를
확인할 수 있습니다. 작업은 워크트리 디스크에 그대로 남습니다.

**자동 커밋 해제**. 작업공간이 엄격한 커밋 규칙을 적용하는 기존 저장소이며 자동 작업을 피해야 할
때만 `auto_commit_on_done: false`를 설정합니다. 이때는 `before_remove`에서 스냅샷을 만들고
스쿼시하는 절차를 직접 관리해야 합니다. 이 절차 없이 워크트리가 폐기되었다면
`git fsck --lost-found`로 복구를 시도할 수 있으나 성공을 보장할 수 없습니다.

### 파일 보드의 호스트 링크

`after_create`가 `kanban/`이나 `prompt/` 같은 호스트 소유 루트를 작업공간에 연결하는 경우
`workspace.reuse_policy: refresh`를 설정합니다. 해당 루트가 워크트리의 Git 상태에 표시되지
않도록 `skip-worktree`와 `info/exclude`를 사용하고, `before_run`에서 연결 대상을 검증하며
`after_run`의 `git add -A`에서 해당 루트를 제외합니다.

기본적으로 `docs/`는 브랜치에 유지합니다. 티켓별 보고서, QA 증빙, `docs/llm-wiki/` 갱신은
검토할 수 있는 산출물입니다. 대상 브랜치에 `--no-ff`로 병합하기 전에 `symphony/<ID>`에 반영해야
합니다. 필요에 따라 브랜치 밖에서 문서를 관리하고 별도의 수집 및 커밋 정책을 적용할 때만
호스트에서 `docs/`를 링크합니다.

훅의 임시 파일 경로에는 `git rev-parse --git-path <scratch-name>`을 사용합니다. 연결된 워크트리의
`.git`은 흔히 디렉터리가 아닌 파일입니다. Review에서 해당 루트가 모드 `120000`인 심볼릭 링크 블롭으로
표시되면 브랜치가 코드 변경 대신 워크플로 구성 요소를 기록한 것입니다. 참조용 훅은
`WORKFLOW.file.example.md`를 확인합니다.

**실패 동작**. `after_create`가 0이 아닌 코드로 종료하면 워커가 `worker_exit reason=error`로 즉시
종료됩니다. 기본 샘플의 워크트리 훅은 `$SYMPHONY_WORKFLOW_DIR`가 Git 저장소가 아니거나
`symphony/<ID>`가 다른 워크트리에 이미 체크아웃되어 있으면 실패합니다.
복제 모드로 재정의할 때 자리표시자 URL인 `git@github.com:my-org/my-repo.git`을 사용해도
동일하게 실패합니다. `symphony doctor`로 자리표시자 사용 여부를 확인할 수 있습니다.

### 훅 작성 규칙

훅은 작업공간 디렉터리에서 `bash -lc`로 실행되며 `os.environ.copy()`만 상속받습니다.
티켓별 환경 변수는 전달되지 않습니다(`workspace.py:155-167`). 티켓 ID를 가져오려면
`basename "$PWD"`를 사용합니다. 나머지는 모두 `<board_root>/<ID>.md`에서 직접 파싱해야 합니다.
훅 작성 시 발생하기 쉬운 오류를 피하려면 다음 여섯 가지 규칙을 따릅니다.

1. **`awk -F':'`로 YAML 프런트매터를 파싱하면 안 됩니다.** 이 방식은 콜론마다 값을 나누므로
   `repo: https://github.com/owner/repo.git` 같은 값에서 `$2 = "https"`가 됩니다. 이후
   `git clone https .`이 종료 코드 128로 실패하고 워커는 같은 오류로 계속 재시도합니다.
   첫 번째 `: ` 뒤의 내용을 모두 추출합니다.
   ```bash
   # Wrong:
   REPO=$(awk -F': *' '/^repo:/ {print $2; exit}' "$TICKET")

   # Right:
   REPO=$(sed -n 's/^repo: *\(.*\)$/\1/p' "$TICKET" | head -1 | tr -d '\r"')
   ```
2. **TUI를 실행하기 전에 훅 본문을 따로 검증합니다.** `after_create` 본문을
   `/tmp/sym-verify-<ID>`에 넣고 직접 실행합니다. Symphony는 실패한 작업공간을 적극적으로
   정리하므로 사후 진단이 어렵습니다.
3. **간단한 훅이 아니라면 첫 줄에 `set -e`를 넣습니다.** 빠뜨리면 `git clone`이 실패한
   뒤에도 `git checkout`을 실행해 오류 발생 경위를 파악하기 어려워집니다.
4. **훅 본문에서는 절대 경로를 사용합니다.** `./kanban/$ID.md`는 WORKFLOW.md가 있는
   디렉터리 대신 작업공간의 현재 디렉터리를 기준으로 해석되므로 존재하지 않는 파일을
   가리키게 됩니다. 보드의 절대 경로를 명시합니다.
   ```bash
   BOARD="/abs/path/to/kanban"
   TICKET="$BOARD/$(basename "$PWD").md"
   ```
5. **파싱 후 CR 문자와 따옴표를 제거합니다.** sed로 추출한 모든 값에 `tr -d '\r"'`를 적용합니다.
   Windows에서 작성한 프런트매터는 CRLF 줄바꿈을 사용하며, 문자열을 둘러싼 따옴표가 남아
   셸 치환이 깨지는 경우가 많습니다.
6. **`after_create`는 멱등성을 가정하지 않습니다.** 기본 설정인 `reuse_policy: preserve`에서는
   기존 작업공간에 다시 실행하지 않고, `reuse_policy: refresh`에서는 의도적으로 다시 실행합니다.
   훅이 실패하면 Symphony가 재시도 전에 작업공간을 삭제하므로 처음부터 다시 실행할 수 있습니다.
   복제는 성공하고 체크아웃은 실패하는 등 일부만 성공한 경우에는 Symphony가 작업공간을 삭제하기
   전에 해당 위치에서 진단해야 합니다. 앞부분에 `[ -d .git ] && exit 0`을 추가하거나
   `git rev-parse
   HEAD`로 복제를 검증하는 등의 방어적 검사도 추가할 가치가 있습니다.

## 트래커

다음 두 유형을 사용할 수 있습니다.

```yaml
# File-backed (no external deps):
tracker:
  kind: file
  board_root: ./kanban

# Linear-backed:
tracker:
  kind: linear
  project_slug: my-team-project
  api_key: $LINEAR_API_KEY      # $VAR expands from environment
```

`active_states`는 오케스트레이터가 조회하고 할당할 대상 열입니다.
`terminal_states`는 종료 열입니다. 티켓이 종료 열에 들어가면 오케스트레이터가 해당 티켓의
감시를 중단합니다.

### 열 설명(`tracker.state_descriptions`)

선택 항목입니다. 상태 이름을 한 줄 설명에 연결하면 TUI가 각 열 헤더 아래에 표시합니다.
분류, 수정, 자체 검토, 배포 등의 워크플로 역할이 레인 이름만으로 분명하지 않을 때 유용합니다.

```yaml
tracker:
  active_states: [Todo, "In Progress", Verify, Document]
  terminal_states: ["Human Review", Done, Blocked, Archive]
  state_descriptions:
    Todo: "Triage: decide if actionable"
    "In Progress": "Plan, implement, and self-critique"
    Verify: "Review, QA, and merge proof"
    Document: "Write back docs; Done unless intervention"
    "Human Review": "Manual intervention or explicit review before Done"
```

키를 비교할 때는 대소문자를 구분하지 않습니다. 빈 문자열과 문자열이 아닌 값은 버립니다.
기존처럼 열 이름만 헤더에 표시하려면 이 필드를 생략합니다.

## 작업공간과 동시 실행

```yaml
workspace:
  root: ~/symphony_workspaces       # one subdirectory per ticket created here
  reuse_policy: preserve            # default; use refresh for host symlink roots

agent:
  max_concurrent_agents: 1
  max_concurrent_agents_by_state:    # optional per-lane throttle
    Todo: 1
    "In Progress": 1
    "Deploy Ready": 1                # never deploy two things at once
```

## 선택 사항인 HTTP API

```yaml
server:
  port: 9999    # omit to disable; --port on CLI overrides
```

설정하지 않으면 오케스트레이터는 HTTP 서버 없이 실행됩니다. 이 경우 stderr 로그, TUI 또는
아래에 설명된 진행 상황 파일 `WORKFLOW-PROGRESS.md`를 통해 상태를 확인할 수 있습니다.

## 진행 상황 파일(`WORKFLOW-PROGRESS.md`)

헤드리스로 실행하면(`tui` 없이 `symphony ./WORKFLOW.md` 실행), 매 틱과 상태 변경 때마다
워크플로 파일 옆에 칸반 보드의 Markdown 스냅샷이 자동으로 기록됩니다. TTY나 HTTP 서버 없이
진행 상황을 가장 간편하게 확인할 수 있는 방법입니다.

```yaml
progress:
  enabled: true                     # default true; CLI --no-progress-md wins
  path: docs/STATUS.md              # default: WORKFLOW-PROGRESS.md beside WORKFLOW.md
  max_transitions: 20               # how many recent state changes to keep
```

다음 CLI 옵션으로 설정을 재정의할 수 있습니다.

```bash
symphony ./WORKFLOW.md --no-progress-md           # disable
symphony ./WORKFLOW.md --progress-md-path docs/STATUS.md
```

Symphony가 이 파일을 원자적으로 다시 쓰므로 읽기 전용 출력으로 취급합니다.

## TUI 표시 설정

```yaml
tui:
  language: en               # `en` (default) or `ko`. Aliases like `Korean` /
                             # `ko-KR` also resolve. Unknown → English.
```

### `language`

TUI의 인터페이스 요소만 현지화합니다. 여기에는 열 자리표시자, 헤더 및 푸터의 필드 라벨,
카드 메타데이터 문구인 `turn`, `retry #`, `blocked by`가 포함됩니다. 트래커 상태 이름,
티켓 제목, `tracker.state_descriptions`는 사용자 데이터에서 가져오며 작성된 그대로 유지됩니다.

각 키의 영어 대체 처리는 메시지 없이 이루어집니다. 새 로캘에 키가 빠져 있어도 TUI가 중단되지는
않습니다. 번역이 누락되면 보드에 키 문자열 자체(예: `card.turn`)가 표시되어 실행 중에 누락을
확인할 수 있습니다.

`SYMPHONY_LANG` 환경 변수는 현재 세션의 `tui.language`를 재정의합니다. 이를 통해 운영자 한 명이
다른 운영자에게도 적용될 설정 변경을 커밋하지 않고 로캘을 바꿀 수 있습니다.

```bash
SYMPHONY_LANG=ko symphony tui ./WORKFLOW.md
```

레인별 스크롤, 마우스 휠, 포커스 이동, 티켓 상세 모달은 Textual 프레임워크가 처리하므로
별도 설정이 필요하지 않습니다.

## 알림(Slack)

선택 기능입니다. 오케스트레이터가 트래커에 상태 전환을 성공적으로 기록하면 수신 웹훅 URL을
통해 Slack 채널에 한 줄 메시지를 보낼 수 있습니다. 블록 전체를 생략하면 이 기능이 비활성 상태로
유지되어 메시지를 보내지 않습니다.

```yaml
notifications:
  slack:
    webhook_url: $SLACK_WEBHOOK_URL    # required; $VAR resolution at load time
    enabled: true                       # default true when webhook_url is set
    notify_on_states: []                # empty = every transition
    templates:                          # optional per-target-state override
      Done: "✅ ${identifier} ${title}"
      Blocked: "🚧 ${identifier} blocked — ${title}"
    username: Symphony
    icon_emoji: ":robot_face:"
    channel: ""                         # optional override; webhook default usually wins
    timeout_ms: 5000
```

템플릿에는 `string.Template`의 자리표시자를 사용합니다.
`${identifier}` `${title}` `${prev_state}` `${next_state}` `${workflow}`
`${reason}`. 알 수 없는 키는 safe_substitute에서 그대로 출력되며 예외를 발생시키지 않습니다.

`notify_on_states`가 비어 있으면 트래커의 모든 상태 전환을 알립니다. 프로젝트 관리에 필요한
상태만 구독하려면 `["Done", "Blocked"]`처럼 상태를 지정합니다. 대소문자는 구분하지 않습니다.

실패 시 동작은 다음과 같습니다.
- 웹훅 누락 → 오류 없이 기능을 비활성화하며 사용하지 않기로 한 것으로 처리합니다.
- 2xx가 아닌 응답 → `slack_notify_non_2xx`를 기록합니다. 상태 전환은 성공하며 다음 이벤트에서 다시 전송을 시도합니다.
- 네트워크 오류 → `slack_notify_network_error`를 기록하고 재시도하지 않습니다.

Slack은 보조 채널입니다. 트래커에 상태를 정확히 기록하는 작업은 Slack과 독립적으로 수행되어야 합니다.

### 요청받은 알림 설정

운영자가 Slack 알림을 요청하면 웹훅을 가리키는 환경 변수 참조와 게시할 상태를 확인합니다. 승인받은 범위에서만 게시합니다. Done 이벤트만 전송하려면 `notify_on_states: [Done]`을 설정합니다. 알림 요청이 없으면 이 블록을 생략합니다.

## Product Preview

`preview:`를 사용하면 관리 UI에 로컬 제품을 한 번의 클릭으로 시작하는 기능이 추가됩니다.
항상 `agent.auto_merge_target_branch`의 정확한 커밋을 미리보기 전용 분리 워크트리에 체크아웃합니다.
호스트 체크아웃이나 티켓 작업공간에서는 실행하지 않습니다.

허브에서 Product Preview에 프로젝트 간 라우팅을 설정할 필요는 없습니다. 등록된 프로젝트는 각각
자체 `WORKFLOW.md`로 독립 서비스를 실행하므로, 미리보기는 해당 워크플로에 연결된 Git 저장소와
대상 브랜치를 사용합니다.

```yaml
preview:
  enabled: true
  cwd: todo-app
  command: python3 -m http.server ${PORT} --bind ${HOST}
  health_path: /
  url_path: /
  startup_timeout_ms: 10000
  release_ticket: SMA-32
  acceptance:
    - All acceptance scenarios pass
    - Browser console is clean
    - README and screenshot evidence exist
```

명령은 신뢰할 수 있는 운영자 설정으로 취급하고 `shlex`로 파싱한 뒤 셸 없이 시작합니다.
관리되는 실행 자리표시자는 `${PORT}`와 `${HOST}`뿐이며 `PORT`, `HOST`, `SYMPHONY_PREVIEW_SHA`도
환경 변수로 내보냅니다. `command`를 설정하면 Preview는 기본적으로 활성화됩니다. 실행 설정을
버전 관리에 남겨 두면서 실행을 막으려면 `enabled: false`를 설정합니다. `preview:` 블록 전체를
생략해도 유효하며 이 경우 Preview 설정이 없는 상태로 유지됩니다.
Symphony는 실행할 때마다 운영체제에 현재 사용 가능한 루프백 포트를 요청합니다. 중지와 재시작은
해당 프로젝트 서비스가 소유한 프로세스 그룹만 종료합니다. 포트를 확보하려고 관련 없는 리스너를
종료하는 일은 없습니다. 드물게 다른 프로세스가 선택한 포트를 먼저 사용하는 경합이 발생하면
안전하게 실패하며 다음 실행에서는 새 포트를 선택합니다.
`cwd`는 상대 경로여야 하며 변경 사항이 없는 체크아웃 내부에 있어야 합니다. 상태 확인 경로와 제품
경로는 `/`로 시작해야 합니다. 상태 확인은 성공 또는 리디렉션 응답만 허용하며 미리보기 실행 중에
갱신됩니다. 설정된 릴리스 티켓이 정확히 `Done` 상태일 때만 시작 및 재시작할 수 있습니다.
Preview 프로세스 제어 엔드포인트는 Symphony 자체가 루프백에 바인딩된 경우에만 사용할 수 있습니다.
재시작은 현재 프로세스를 중지하고 체크아웃을 삭제한 뒤 대상 브랜치의 최신 SHA를 확인해 다시
실행합니다. 중지하거나 Symphony를 종료하면 프로세스 그룹을 종료하고 관리 대상 체크아웃을 제거합니다.
