# PCSX2 백그라운드 자동 검증

사용자가 다른 앱으로 작업하는 동안 PCSX2가 화면과 포커스를 가져가지 않도록,
자동 테스트는 창을 숨겨 실행하고 입력을 해당 에뮬레이터 PID에만 보낸다.
macOS의 전역 키보드 입력기도 바꾸지 않는다. 이 선호는 [AGENTS.md](../AGENTS.md)에 기록했다.

설치된 macOS용 PCSX2 2.8.2의 `-nogui`는 메인 창만 숨기고 게임 렌더링 창을 별도로 만든다.
현재 도구는 그 앱 전체를 숨겨 Metal 렌더링·저장 상태·게임 캡처를 유지한다.
WindowServer와 네이티브 창은 계속 사용하므로 디스플레이 서버 없이 실행하는 완전한
헤드리스 모드와는 구분한다.

## 적용 도구

[pcsx2_runtime_background.py](../tools/pcsx2_runtime_background.py)는 새 `work/` 폴더에
격리 설정과 BIOS 사본을 만들고 [pcsx2_background.swift](../tools/pcsx2_background.swift)를
컴파일해 실행한다. 원본 ISO·BIOS·PCSX2 버전을 확인하고 설정·도우미·불러온 저장 상태의
해시를 실행 기록에 남긴다. 현재 CLI의 대상은 등록된 원본 ISO다.

- `-nogui -nofullscreen`으로 실행하고 `PauseOnFocusLoss=false`를 적용한다.
- Qt의 `QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM=1`과
  `QT_MAC_SET_RAISE_PROCESS=0`으로 실행 중 앱 활성화를 억제한다.
- 감독 프로세스가 앱을 숨기고 50ms 간격으로 활성 앱을 관찰한다. PCSX2가 활성 앱이
  되는 것을 관찰하면 해당 테스트를 종료하고 이벤트를 기록한다.
- 입력은 `CGEvent.postToPid()`로 보낸다. 기능키와 방향키를 사용하고, 앱 활성화나
  `TISSelectInputSource()`를 호출하지 않는다.
- 저장 상태의 `Screenshot.png`를 읽어 캡처를 수집한다. 창을 표시하지 않아도 된다.
- 격리된 오디오 출력은 음소거한다. 감독 프로세스에 SIGTERM을 보내면 자식 에뮬레이터도
  종료한다.

기존 `tools/pcsx2_input.swift`는 입력마다 앱을 활성화하고 일시적으로 ASCII 입력기로
전환하는 방식이었다. 이 파일과 `tools/pcsx2_runtime.py`는 과거 체크포인트의 해시 기준이므로
보존했다. 후속 세션은 새 도구와 새 실행 폴더를 사용한다.

## 실행과 입력

새 부팅은 아직 없는 폴더 이름으로 실행한다.

```sh
.venv/bin/python tools/pcsx2_runtime_background.py \
  --run-dir work/runtime/new-background-run
```

등록된 원본과 같은 PCSX2·BIOS로 기존 저장 상태를 재사용하려면 `--statefile`을 추가한다.
불러오기 이력은 `launch.json`에 기록되며 새 부팅·정상 플레이 근거로 취급하지 않는다.

```sh
.venv/bin/python tools/pcsx2_runtime_background.py \
  --run-dir work/runtime/new-background-resume \
  --statefile work/scope/grc-label-runtime-2026-11-16/states/16-main-menu-return/state.p2s
```

실제 PCSX2 PID는 실행 출력과 새 폴더의 `session-status.json`에 있다.
`launch.json`의 `supervisor_pid`는 감독 프로세스이며 에뮬레이터 PID와 다르다.

```sh
work/runtime/new-background-run/pcsx2-background status PID
work/runtime/new-background-run/pcsx2-background input PID 125
work/runtime/new-background-run/pcsx2-background input PID 109
work/runtime/new-background-run/pcsx2-background input PID 98
work/runtime/new-background-run/pcsx2-background input PID 122
```

| 동작 | 설정 키 | macOS 키 코드 |
|---|---|---:|
| Start / Select | Return / Backspace | 36 / 51 |
| 위 / 아래 / 왼쪽 / 오른쪽 | 방향키 | 126 / 125 / 123 / 124 |
| ○ / × | F10 / F11 | 109 / 103 |
| □ / △ | F12 / F13 | 111 / 105 |
| 일시정지·재개 | F7 | 98 |
| 저장 상태 / 캡처 | F1 / F8 | 122 / 100 |

이전 세션 사본을 확장할 때 입력 상수와 일시정지 상태 추적도 이 표에 맞춘다.
원본 게임의 메뉴 동작은 별도로 확인한다. 예를 들어 확인한 CHARACTER SETTING 경로는
× 두 번으로 나가지 않았으며 EXIT 항목을 사용했다. 전송한 키 이력만으로 취소 성공을
판정하지 않는다.

## 확인 결과

2026-11-16에 PCSX2 2.8.2·Qt 6.11.1·Metal·등록된 일본판 BIOS로 검증했다.
원본 메인 메뉴 저장 상태를 새 격리 실행에서 불러왔다.

- 메인 메뉴 이동, GAME OPTION과 CHARACTER SETTING 진입, BATTLE SETTING의 EXIT,
  일시정지·재개, 저장 상태와 640×480 캡처를 확인했다.
- 32회 입력 전후의 활성 앱 PID와 한글 입력기 ID가 유지됐으며, 확인한 창은 모두 숨겨져 있었다.
- 9,756회 실행 중 포커스 관찰에서 PCSX2 활성화는 0회였다. 사용자가 다른 앱으로
  이동하는 것은 허용되며 해당 변화도 기록했다.
- 감독 프로세스에 SIGTERM을 보낸 뒤 에뮬레이터와 감독 프로세스가 모두 종료됐다.
  에뮬레이터 종료 코드는 0이었다.

실행 근거는 [새 검증 폴더](../work/runtime/pcsx2-background-2026-11-16/attempt-01/),
상세 입력·캡처는 [navigation-validation.json](../work/runtime/pcsx2-background-2026-11-16/attempt-01/navigation-validation.json),
포커스 이력은 [background-events.jsonl](../work/runtime/pcsx2-background-2026-11-16/attempt-01/background-events.jsonl)에 있다.
초기 경로 가정과 실제 화면이 달랐던 관찰도 같은 폴더에 보존했다. 게임 한글화 범위나
기존 정상 플레이 검증의 완료 수치는 이 도구 검증으로 바꾸지 않는다.

## 지원 범위의 근거

- [PCSX2 2.8.2의 `-nogui` 정의와 시작 동작](https://github.com/PCSX2/pcsx2/blob/v2.8.2/pcsx2-qt/QtHost.cpp#L2127)
- [별도 렌더링 창 생성](https://github.com/PCSX2/pcsx2/blob/v2.8.2/pcsx2-qt/MainWindow.cpp#L2777)
- [Qt 6.11.1의 macOS 실행 시 활성화 제어](https://github.com/qt/qtbase/blob/v6.11.1/src/plugins/platforms/cocoa/qcocoaapplicationdelegate.mm#L157)
- [Qt 6.11.1의 창 올리기 제어](https://github.com/qt/qtbase/blob/v6.11.1/src/plugins/platforms/cocoa/qcocoawindow.mm)

설치된 Cocoa 플랫폼 플러그인에 두 환경 변수 문자열이 존재하는 것도 확인했다.
