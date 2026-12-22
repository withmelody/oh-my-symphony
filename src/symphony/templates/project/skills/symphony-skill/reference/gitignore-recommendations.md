# Symphony로 운영하는 프로젝트의 권장 .gitignore

파일 보드의 참조 `hooks.after_create` 훅은 `kanban/`과 같이 호스트가 소유한
보드 루트만 티켓별 작업 공간에 심볼릭 링크로 연결합니다. `docs/`는 기본적으로
브랜치에 남습니다. 티켓별 보고서, QA 증거, `docs/llm-wiki/` 변경 사항은
검토할 수 있는 산출물이며 `symphony/<ID>` 브랜치와 함께 병합됩니다.

작업 공간에서 연결된 루트는 작업 환경을 구성하는 데 사용합니다. 이를 `120000`
심볼릭 링크 블롭으로 커밋하지 마세요. 파일 워크플로우 훅은 `skip-worktree`,
워크트리의 로컬 `info/exclude`, `git add -A` 제외 규칙으로 호스트가 소유한
루트를 숨깁니다. 훅을 사용자 지정할 때도 이 보호 장치를 유지하세요.

## 권장 패턴 (그대로 복사)

```gitignore
# Symphony runtime logs + pid — keep local, never commit.
log/

# Symphony host state: run registry, stats, and collected ticket
# artifacts. Operational data, not history — the artifact store alone
# can hold up to `artifacts.max_ticket_mb` of binaries per ticket.
.symphony/

# Symphony agent-generated docs: keep markdown reports only.
# Binary artefacts (per-ticket node_modules, e2e traces/videos,
# screenshots, zips) stay local — too heavy for git history.
docs/**
!docs/
!docs/**/
!docs/**/*.md
# Re-ignore vendored / generated subtrees so their internal *.md
# (e.g. Playwright README.md, package READMEs) don't sneak back in.
docs/**/node_modules/
docs/**/traces/
docs/**/report/data/
docs/**/coverage/
```

## 포함 및 제외 항목

| 경로 패턴                          | 포함 여부  | 이유                                              |
|---------------------------------------|--------|--------------------------------------------------|
| `docs/<ID>/explore/notes.md`          | ✅     | 작은 텍스트 보고서                                |
| `docs/<ID>/work/feature.md`           | ✅     | 작은 텍스트 보고서                                |
| `docs/<ID>/qa/details.md`             | ✅     | 작은 텍스트 보고서                                |
| `docs/llm-wiki/*.md`                  | ✅     | 장기 참조 자료로 쓰이는 위키 항목     |
| `docs/<ID>/qa/node_modules/`          | ❌     | 다시 생성할 수 있는 티켓별 Playwright 의존성          |
| `docs/<ID>/qa/traces/*.zip`           | ❌     | 큰 바이너리 파일로, 공유가 필요하면 LFS 사용         |
| `docs/<ID>/qa/report/data/`           | ❌     | HTML 보고서의 바이너리 블롭                         |
| `docs/<ID>/evidence/*.webm,*.png`     | ❌     | 기본적으로 제외하며, 특정 파일은 `!path` 규칙으로 포함 |
| `log/*` (런타임 로그 및 PID)          | ❌     | 오케스트레이터가 다시 생성하는 부수 데이터        |
| `.symphony/artifacts/<ID>/`           | ❌     | 웹 보드에서 제공하는 보드 산출물      |
| `.symphony/state.db`, `stats.jsonl`   | ❌     | 호스트 실행 레지스트리와 토큰 통계이며 해당 장비에만 보관   |

## 호스트에 연결하는 기존 문서 방식

문서는 브랜치에 두는 방식을 권장합니다. 의도적으로 호스트의 `docs/`를 연결하면
해당 파일이 `symphony/<ID>` 브랜치의 diff에 나타나지 않으므로 별도의 수집 정책을
추가해야 합니다. 위의 .gitignore와 함께 사용하면 Markdown 파일만 수집할 수 있습니다.

```yaml
agent:
  auto_merge_on_done: true
  auto_merge_capture_untracked: ["docs"]   # legacy opt-in
```
