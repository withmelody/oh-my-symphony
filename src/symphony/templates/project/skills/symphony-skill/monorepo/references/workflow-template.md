# WORKFLOW.md 템플릿

자리표시자 `<...>`를 실제 값으로 바꿉니다. 오케스트레이션할 서비스마다 파일 하나를 작성합니다.

```yaml
---
tracker:
  kind: file
  board_root: ./.symphony/kanban
  active_states: [Todo, "In Progress", Verify, Document]
  terminal_states: [Closed, Cancelled, Canceled, Duplicate, Done, Archive, Blocked]
  archive_state: Archive
  archive_after_days: 30
  state_descriptions:
    Todo: "Triage; route to In Progress"
    "In Progress": "Plan, build, and self-critique"
    Verify: "Review, QA, and merge proof"
    Document: "Document changes, distill learnings, append to docs/"
    Done: "As-Is -> To-Be report"
    Archive: "Auto-archived after 30 days idle"

polling:
  interval_ms: 30000

workspace:
  root: ./.symphony/workspaces

# Optional: HTTP API alongside TUI
server:
  port: 8765

hooks:
  after_create: |
    set -e
    ISSUE_ID="$(basename "$PWD")"
    SERVICE_DIR="$SYMPHONY_WORKFLOW_DIR/<service-subdir>"
    BRANCH="<branch-prefix>/$ISSUE_ID"
    BASE_REF="origin/<base-branch>"

    case "$ISSUE_ID" in
      <protected-branch-1>|<protected-branch-2>)
        echo "[symphony] ISSUE_ID '$ISSUE_ID' collides with a protected branch — refusing." >&2
        exit 1
        ;;
    esac

    git -C "$SERVICE_DIR" fetch origin
    [ -e "$PWD/.git" ] && exit 0

    if git -C "$SERVICE_DIR" worktree list --porcelain | grep -qE "^branch refs/heads/${BRANCH}$"; then
      echo "[symphony] ${BRANCH} occupied — skip workspace creation" >&2
      exit 0
    fi

    if git -C "$SERVICE_DIR" show-ref --verify --quiet "refs/heads/${BRANCH}"; then
      git -C "$SERVICE_DIR" worktree add "$PWD" "${BRANCH}"
    else
      git -C "$SERVICE_DIR" worktree add "$PWD" -b "${BRANCH}" "$BASE_REF"
    fi

  before_run: |
    git worktree list | awk '/\[(<protected-branch-1>|<protected-branch-2>)\]/ {print "[symphony WARN] protected branch occupied - " $0 > "/dev/stderr"}' || true
    git status --porcelain || true

  after_run: |
    git worktree list | awk '/\[(<protected-branch-1>|<protected-branch-2>)\]/ {print "[symphony WARN] protected branch occupied - " $0 > "/dev/stderr"}' || true
    echo "run finished at $(date)"

prompts:
  base: ./.symphony/prompts/base.md
  stages:
    Todo: ./.symphony/prompts/stages/todo.md
    "In Progress": ./.symphony/prompts/stages/in-progress.md
    Verify: ./.symphony/prompts/stages/verify.md
    Document: ./.symphony/prompts/stages/document.md
    Done: ./.symphony/prompts/stages/done.md

agent:
  kind: claude         # or codex / gemini / pi
  max_concurrent_agents: 2
  max_turns: 40
  max_retry_backoff_ms: 300000
  auto_commit_on_done: false

claude:
  command: >
    claude -p --output-format stream-json --verbose
    --dangerously-skip-permissions
    --disable-slash-commands
    --setting-sources project
    --add-dir "$SYMPHONY_WORKFLOW_DIR"
  resume_across_turns: true
  turn_timeout_ms: 3600000
  read_timeout_ms: 30000
  stall_timeout_ms: 300000

tui:
  language: en
---

서비스는 **<svc-name>**(`<service-subdir>`)입니다. 기준 브랜치는 `<base-branch>`, 브랜치 접두사는 `<branch-prefix>/`입니다.
Verify 단계에서는 빌드 관문으로 `<build-command>`를 실행합니다(예: `./gradlew :build -x test` 또는 `npm run build`).
```

## 채워야 할 자리표시자

| 자리표시자 | 예시 |
|-------------|---------|
| `<service-subdir>` | `services/api-gateway` |
| `<branch-prefix>` | `fix`, `feat`, `team-feat` 중 하나 |
| `<base-branch>` | `main`, `develop`, `release/x.y` |
| `<protected-branch-1..N>` | `main`, `develop`, `release` 등. 티켓 ID가 이 중 하나와 일치하지 않도록 합니다. |
| `<build-command>` | 서비스의 빌드 및 테스트 명령 |

## 작성 후 실행

```bash
symphony doctor WORKFLOW.<svc>.md   # validates schema + hook env
symphony --tui WORKFLOW.<svc>.md    # TUI + HTTP API (if server.port set)
```
