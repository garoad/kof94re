# 다른 PC에서 작업 시작하기

저장소에는 프로젝트가 작성한 도구·설정·문서·테스트와 조사 스크립트만 포함한다.
원본 게임·BIOS, 추출/OCR 근거, 실행 상태, 생성 ISO·패치는 `.gitignore`로 제외한다.
저장소를 받은 뒤 **그 PC의 저장소 루트**에서 아래 작업을 진행한다.

## Python 도구 준비

기존 검증 환경은 Python 3.15.2다. `.venv`는 PC마다 새로 만든다.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/restore_checkpoint_helpers.py
.venv/bin/python -m unittest discover -s tests
```

Windows에서는 `python3` 대신 설치된 `python`을, `.venv/bin/python` 대신
`.venv\Scripts\python.exe`를 사용한다. 영상 조사 스크립트에 필요한 PyAV는 별도로
`python -m pip install -r requirements-media.txt`로 설치한다. 이때도 가상환경의 Python을 사용한다.

`tools/checkpoint_helpers/`는 기존 조사 스크립트의 바이트 그대로를 보관한 버전 관리 원본이다.
복원 도구는 매니페스트 SHA-256을 확인하고 기존 검증기가 사용하는 `work/probes/`와
`work/scope/consumers/` 경로로 복사한다. 동일한 기존 파일은 재사용하고 다른 파일은
덮어쓰지 않는다. 보관본을 직접 실행하면 경로 해석이 달라질 수 있으므로 복원 경로에서 실행한다.
새 체크포인트에서 스크립트를 변경하면 보관본과 매니페스트를 함께 갱신한다.
이전 검증을 재현해야 하는 동안 해당 체크포인트의 스크립트 지문을 유지한다.

## Git 밖에서 준비할 자료

| 자료 | 준비 방식 |
|---|---|
| 원본 ISO | 해당 PC에 별도로 준비하고 [source-profile.json](../config/source-profile.json)의 크기·SHA-256으로 검증 |
| BIOS | 별도로 준비하고 [runtime-profile.json](../config/runtime-profile.json)의 기준으로 검증 |
| 이전 조사 근거 | 이전 PC의 `work/`를 같은 상대 경로로 별도 복사; 지문과 원시 OCR 수정 시각 보존 |
| 에뮬레이터 상태 | 필요한 경우 `local/PCSX2/`를 별도 복사하고 새 PC의 실행 파일·BIOS 경로를 다시 설정 |
| 기존 시험판·캡처 | 필요한 경우 `build/`·`captures/`를 별도 보존하거나 등록된 입력으로 재생성 |

Git과 복원 스크립트만으로 이전 쿼리 JSON·원시 OCR·추출 이미지가 복원되지는 않는다.
기존 체크포인트를 같은 지문으로 재검증하려면 `work/`도 필요하다. 근거를 옮기지 않았으면
현재 문서의 결론을 출발점으로 삼되 새 원본 추출·분석 결과는 별도 근거로 기록한다.

ISO 위치는 각 도구의 `--iso`에 전달한다. 저장소 루트에 ISO가 하나 있을 때 POSIX 셸에서는
`.venv/bin/python tools/disc.py verify --iso ./*.iso`를 사용할 수 있다. 그 외에는 실제 파일 경로를 지정한다.
PCSX2 경로는 `tools/configure_pcsx2.py --emulator`로 지정하며 BIOS는 `--bios`로 연결한다.
현재 Swift/Vision OCR과 창·입력 자동화는 macOS용이다. Windows/Linux에서는 기본 Python 분석과
테스트를 사용할 수 있지만 해당 OCR·실행 자동화는 별도 대체가 필요하다.

## 조사 재개

[새 세션 인수인계](session-handoff-2026-11-13.md)와
[현재 진행 상태](scope-status.json)를 읽는다. 최신 완료 분량은 MENU_S2 이름·화면 조각이며
다음 범위는 GAUGE_2.GRC의 구조와 공용 버퍼 적재 전환이다.

```text
이 저장소 루트에서 docs/session-handoff-2026-11-13.md와 docs/scope-status.json을 읽고
다음 작은 조사 분량부터 재개해줘. 원본과 이전 근거를 보존하고 순차적으로 진행해줘.
```
