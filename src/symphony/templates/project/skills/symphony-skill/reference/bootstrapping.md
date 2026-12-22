# 다른 프로젝트에 Symphony 도입하기

표준 운영자 번들이 아직 없는 저장소에 Symphony를 도입할 때 사용합니다.
Symphony 소스 체크아웃은 보호되므로 프로젝트 저장소로 사용하면 안 됩니다.

초급 파일 보드 구성에는 별도의 제품 저장소에서 `symphony factory init <target>`을
실행하고 [팩토리](factory.md) 안내를 따릅니다. 이 명령은 설치된 패키지에서 Ready -> Build -> Verify
프롬프트와 워크트리 훅, 번들에 포함된 스킬을 복사합니다. 다른 파이프라인에는 아래의 고급 워크플로를 사용합니다.

## 프로젝트 생성 또는 등록(권장)

```bash
symphony project create "My App" --path ../my-app
# Or bootstrap an existing repository first, then register it:
symphony project add /path/to/existing-repo --name "My App"
symphony hub
```

`project create`는 필요한 번들을 새 Git 저장소에 복사하고 독립 서비스를 등록합니다.
사용자 지정 번들이 필요한 기존 저장소를 조정할 때만 아래 수동 복사 절차를 사용합니다.

## 전체 운영자 번들 수동 복사

`oh-my-symphony` 체크아웃에서 다음을 실행합니다.

```bash
TARGET=/path/to/target-project
# Pick the example that matches the tracker you will use:
#   advanced file board -> examples/advanced/WORKFLOW.file.example.md
#   Linear                                                 -> WORKFLOW.example.md
cp examples/advanced/WORKFLOW.file.example.md "$TARGET/WORKFLOW.md" # then edit
mkdir -p "$TARGET/docs" "$TARGET/scripts"
cp -R docs/symphony-prompts "$TARGET/docs/"
cp scripts/symphony-setup-worktree.sh "$TARGET/scripts/"  # required by default after_create hook
chmod +x "$TARGET/scripts/symphony-setup-worktree.sh"
cp -R skills "$TARGET/"
cp examples/project/AGENTS.md "$TARGET/AGENTS.md"
mkdir -p "$TARGET/.claude/skills"
ln -s ../../skills/symphony-skill "$TARGET/.claude/skills/symphony-skill"
```

> 브라우저 보드는 오케스트레이터의 `--port`에서 제공되는 내장 관리 웹 앱입니다.
> 이 앱을 위해 추가로 복사할 항목은 없습니다.

> Claude 워커에는 `--permission-mode acceptEdits`(무인 파일 쓰기)와
> `--add-dir "$SYMPHONY_WORKFLOW_DIR/<board-root>"`(호스트 보드 링크를 통한 쓰기)가 필요합니다.
> 제공되는 두 예제에는 모두 이 옵션이 들어 있습니다. `claude.command`를 직접 작성하는 경우에도
> 두 옵션을 유지하세요. 빠뜨리면 워커가 오류 메시지 없이 티켓 이동에 실패하고
> 오케스트레이터가 계속 재할당합니다. CLI를 사용하는 레인(`symphony board new/update`)에는
> Bash를 허용하는 권한 모드도 필요합니다. `symphony doctor`는 이를 `board.cli`로 표시합니다.

`symphony tui`는 시작하기 전에 에이전트 CLI와 `after_create` 훅을 확인하고 서버 포트를
점유한 프로세스 이름을 표시합니다. 전체 검사를 수행하려면 먼저 `symphony doctor`를 실행합니다.

대상 프로젝트에 가상 환경이 없으면 Symphony를 전역으로 설치하거나 로컬 가상 환경을 준비합니다.

```bash
python3.12 -m venv .venv
.venv/bin/pip install -e <oh-my-symphony>
```

## 파일별 역할

| 파일 또는 디렉터리 | 용도 |
| --- | --- |
| `WORKFLOW.md` | 런타임 설정 및 프롬프트 진입점 |
| `docs/symphony-prompts/` | 할당받은 에이전트가 읽는 워커 프롬프트 |
| `skills/symphony-skill/` | 운영자 라우터 스킬 원본 |
| `skills/symphony-skill/oneshot/`, `skills/symphony-skill/monorepo/` | 템플릿, 스크립트, 참조 자료가 담긴 라우터의 분기별 하위 폴더 |
| `.claude/skills/symphony-skill` | Claude Code가 라우터를 찾는 데 사용하는 심볼릭 링크 |
| `AGENTS.md` | 저장소 스킬을 가리키는 에이전트 진입점(Gemini CLI에서는 `context.fileName`을 `AGENTS.md`로 설정) |
| `scripts/symphony-setup-worktree.sh` | 두 WORKFLOW 예제의 기본 `after_create` 훅이 호출하는 워크트리 설정 스크립트. 이 파일이 없으면 신규 티켓 할당 때마다 훅 단계에서 `No such file or directory` 오류가 발생합니다. |

`skills/symphony-skill/SKILL.md`는 운영자 스킬을 활성화하는 유일한 경로입니다.
수정은 `skills/` 아래의 원본 파일에만 적용하고, 플랫폼별 진입점은 해당 원본을 가리키도록 합니다.

## 기본 파이프라인 유지

두 WORKFLOW 예제는 모두 지원되는 운영 흐름을 포함합니다.

```text
Todo -> In Progress -> Verify -> Document -> Done
```

사용자가 명시적으로 요청한 경우에만 레인 수를 줄입니다. 기본 프롬프트에는 각 단계의 이름이
명시되어 있습니다. Verify는 검토, QA, 병합을 위한 필수 관문이며, Document는 이후 티켓에서
참조할 내용을 `docs/llm-wiki/`에 기록합니다. `Human Review`는 명시적인 운영자 검토나
중대한 수동 결정이 필요한 경우에만 사용하는 종료 상태입니다. 에이전트는 이를 일반적인 완료 경로로 사용하면 안 됩니다.

대상 프로젝트에 다른 워크플로가 꼭 필요하다면 다음 항목을 함께 수정합니다.

- `tracker.active_states`
- `tracker.terminal_states`
- `prompts.stages`
- `docs/symphony-prompts/<flavor>/stages/` 아래의 해당 단계 파일

레인과 프롬프트를 변경할 때는 `reference/customization.md`를 참고합니다.

## 프롬프트 유형 선택

- `tracker.kind: file`은 `docs/symphony-prompts/file/...`을 사용합니다. 에이전트는
  단계별 기록을 티켓 파일 본문에 작성합니다. `WORKFLOW.file.example.md`를 기반으로 설정합니다.
- `tracker.kind: linear`는 `docs/symphony-prompts/linear/...`를 사용합니다. 에이전트는
  단계별 기록을 Linear 댓글로 작성합니다. `WORKFLOW.example.md`를 기반으로 설정합니다.

대상 저장소의 용량을 줄이려면 필요한 유형만 복사합니다. 디스크 사용량보다 절차의 간편함이
더 중요하다면 두 유형을 모두 복사해도 됩니다.

## 첫 실행

보드 화면을 포그라운드에서 실행합니다.

```bash
symphony doctor ./WORKFLOW.md
symphony tui ./WORKFLOW.md
```

관리형 헤드리스 운영과 관리 웹 앱 사용 방법은 `reference/operations.md`를 참고합니다.
