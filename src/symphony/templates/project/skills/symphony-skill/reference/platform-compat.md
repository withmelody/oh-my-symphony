# 플랫폼 간 호환성 (macOS / Linux / Windows)

Symphony 오케스트레이터는 세 플랫폼 모두에서 실행됩니다. 에이전트 CLI
(Codex, Claude Code, Gemini, OpenCode, Pi)도 모두 여러 플랫폼을 지원합니다.
주의할 부분은 다음 세 가지입니다.

1. 훅을 실행하는 Bash 바이너리
2. doctor가 의존하는 `Path.home()`의 동작 방식
3. `_shell.safe_proc_wait`가 사용하는 POSIX 전용 `os.WIF*` 헬퍼

이 문서는 플랫폼별 확인 항목과 이미 수정된 결함을 설명합니다.

## 플랫폼별 기본 지원 기능

| 기능                          | macOS | Linux | Windows                                         |
|-------------------------------|-------|-------|-------------------------------------------------|
| `symphony` CLI                | ✓     | ✓     | ✓ (`py -3.11 -m pip install -e .` 사용)          |
| `symphony tui` (Textual)      | ✓     | ✓     | ✓ (Windows Terminal / ConHost, 레거시 cmd.exe 콘솔에서는 색상이 깨질 수 있음) |
| `symphony doctor`             | ✓     | ✓     | ✓                                               |
| `:9999`의 JSON API           | ✓     | ✓     | ✓                                               |
| 파일 트래커 (`tracker.kind: file`) | ✓ | ✓   | ✓                                               |
| 워크트리 기본 `after_create` | ✓   | ✓     | ✓ (2026-05-15 수정 이후, 아래 참조)              |

## Windows 필수 설정

- **Bash**는 Git Bash(Git for Windows)를 반드시 설치해야 합니다. Symphony의
  `_shell.resolve_bash()`는 WSL 런처
  (`C:\Windows\System32\bash.exe` / `WindowsApps\bash.exe`)를 거부하며
  `C:\Program Files\Git\(usr\\)?bin\bash.exe`를 우선합니다. 둘 다 없으면
  `symphony doctor`가 `FAIL shell.bash`를 보고하며 작업을 배정할 수 없습니다.
  설치 주소는 <https://git-scm.com/download/win>입니다.
- **Python**은 3.11~3.13 중 하나가 PATH에 있어야 합니다. 워크트리 기본
  `after_create` 훅은
  `python3.11 → python3.12 → python3.13 → python3 → python` 순으로 찾아봅니다.
  아무것도 없으면 명확한 경고를 표시합니다. 작업 배정은 계속되며, 가상 환경은
  개발 중 편집 가능 모드로 설치할 때만 사용합니다.
- **PATH 순서**에서 Git Bash의 `usr\bin`이 `C:\Windows\System32`보다
  앞에 있는지 확인합니다. 순서가 뒤바뀌면 Symphony 헬퍼 외부의
  `subprocess.run(["bash", ...])` 호출이 여전히 WSL 런처를 실행할 수 있습니다.
  테스트 모음은 2026-05-15까지 이 문제의 영향을 받았습니다.
- **바이러스 백신 / 파일 인덱서**의 경우 Windows Defender 및 유사 도구가
  새로 생성한 디렉터리의 핸들을 잠시 잡아 둡니다. 2026-05-15 수정에서
  스캔과 경합하던 `worktree add` 전의 `rmdir`를 제거했습니다.
  `~/symphony_workspaces`를 바이러스 백신 예외에 추가하는 것은 선택 사항이며,
  추가하면 훅이 더 빠르게 시작됩니다.

## macOS 주의 사항

- `safe_proc_wait`는 원래 Python 3.12 + asyncio + Textual의 SIGCHLD 경합을
  우회하기 위해 도입되었습니다. macOS에서 스레드를 통한 `os.waitpid` 실행 경로를
  단순한 `proc.wait()`로 교체하지 마세요. 감시자가 자식 프로세스를 회수하지 못해
  `<defunct>` 상태의 좀비 하위 프로세스가 생기고 이벤트 루프가 멈춥니다.
- `pi` 백엔드를 사용하면 `~/.pi/agent/auth.json`은 실제 `$HOME` 아래에
  위치합니다. Homebrew 설치 경로에서는 찾을 수 없습니다.

## Linux 주의 사항

- 배포판의 Python 패키지에 `venv`(Debian/Ubuntu의 경우 `python3-venv`)가
  없으면 워크트리 기본 `after_create` 훅이
  `after_create: pip install failed; ...`를 기록하고 계속 진행합니다. 이 로그를
  없애려면 `python3-venv`를 설치하거나 포크에서 가상 환경 단계를 교체하세요.

## 플랫폼 간 동작 일치 테스트

`tests/test_shell.py`는 `safe_proc_wait`를 대상으로 POSIX에서 건너뛰는 테스트와
Windows에서 건너뛰는 테스트를 쌍으로 둡니다. 한 플랫폼의 CI 통과가 다른
플랫폼의 회귀를 가리는 일을 방지합니다.

| 테스트                                                | POSIX | Windows |
|-------------------------------------------------------|:-----:|:-------:|
| `test_safe_proc_wait_reaps_via_thread`                | ✓     | 건너뜀  |
| `test_safe_proc_wait_short_circuits_when_returncode_set` | ✓  | 건너뜀  |
| `test_safe_proc_wait_timeout_returns_none`            | ✓     | 건너뜀  |
| `test_safe_proc_wait_windows_delegates_to_proc_wait`  | 건너뜀 | ✓       |
| `test_safe_proc_wait_windows_short_circuits_*`        | 건너뜀 | ✓       |
| `test_safe_proc_wait_windows_timeout_returns_none`    | 건너뜀 | ✓       |

`tests/test_doctor.py::_isolate_home`은 테스트에서 `Path.home()`이 임시
디렉터리를 가리키도록 하는 크로스 플랫폼 `monkeypatch` 헬퍼입니다.
`~`를 탐색하는 doctor 검사 코드를 다룰 때마다 사용하세요.

`tests/test_workspace.py`는 하위 프로세스를 호출할 때 `symphony._shell`에서
가져온 `_BASH = resolve_bash()`를 사용합니다. 훅을 모의 실행하기 위해 Bash를
시작하는 새 테스트에도 같은 방식을 사용하세요. `"bash"`를 하드코딩하지 마세요.

## 2026-05-15에 수정한 결함 (회귀 이력)

Windows 호스트에서 아래 증상이 나타나면 현재 Symphony 빌드가 `dev`의 두 번째
플랫폼 호환성 개선 작업의 커밋들보다 오래된 버전입니다. 업데이트하세요.

| 증상                                                                                 | 근본 원인                                                                              |
|--------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|
| `~/.pi/agent/auth.json`이 없어도 doctor의 `agent.kind=pi.auth` 검사가 `pass`를 보고함 | Windows에서 `Path.home()`이 `HOME`을 무시하며, 테스트는 `HOME`만 몽키 패치함 |
| `test_after_run_amend_*`가 `Author identity unknown`으로 실패하고 `wip:` 커밋이 없음 | 테스트에서 경로 없이 `bash`를 호출해 WSL 런처가 실행되었으며, 런처가 `GIT_AUTHOR_*` 환경 변수를 제거함 |
| `worker_exit reason=error error="module 'os' has no attribute 'WIFEXITED'"`         | `safe_proc_wait`가 POSIX 전용 `os.WIF*` / `os.waitpid`를 무조건 사용함 |
| `hook_failed after_create rc=1 stderr="rmdir: ... Device or resource busy"`         | `worktree add` 전의 `rmdir`가 새 디렉터리를 스캔하는 Windows 파일 인덱서와 경합함 |
| `hook_failed after_create rc=128 stderr="missing but already registered worktree"`   | 앞선 시도가 비정상 종료되면서 `.git/worktrees/<ID>` 등록이 남아 새 추가 작업이 덮어쓰기를 거부함 |
| `hook_failed after_create rc=127 stderr="python3.11: command not found"`            | 워크트리 기본 훅이 `python3.11`을 하드코딩했으며, 시스템은 3.12만 제공함 |

각 결함에 회귀 테스트 또는 실패를 명확히 드러내는 훅이 있습니다. 문제가 다시
생기면 즉시 드러나므로 티켓이 끝없는 재시도에 빠지지 않습니다.

## Symphony를 새 플랫폼으로 이식할 때

1. 먼저 `pytest -q`를 실행합니다. 테스트 모음에 플랫폼 간 동작이 일치해야
   하는 조건이 정의되어 있습니다.
2. `symphony doctor ./WORKFLOW.md`를 실행합니다. 모든 검사 결과가 PASS여야 합니다.
3. 스모크 테스트용 보드를 만들고(`symphony board init ./kanban_smoke && symphony
   board new MINI-1 "..."`), `: noop` 훅을 사용하는 `examples/WORKFLOW.smoke.md`가
   해당 보드를 가리키게 합니다. 빈 포트에서 헤드리스로 실행하여 `log/symphony.log`에
   `dispatch → hook_completed → agent_session_started
   → agent_turn_completed`가 나타나는지 확인합니다. 네 이벤트가 모두 발생하면
   오케스트레이터와 백엔드 파이프라인이 정상적으로 연결된 것입니다.
4. 그다음 실제 티켓으로 워크트리 기본 `after_create` 훅을 테스트합니다.
   플랫폼별 경로나 핸들 문제는 이 단계에서 가장 먼저 드러납니다.
