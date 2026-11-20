# 브라우저 한글 표시·선택·복귀 인계 — 2026-11-20

현재 개발용 기준은 `work/browser-hangul-20261120-144137/build/normal-v3/build-report.json`이다.
현재 결과·한계의 구조화된 기준은 [체크포인트](../work/browser-hangul-20261120-144137/integration/checkpoint.json)다.
일본어 중심·영어/Roman 이름 보존, 브라우저 메시지 493건 포함, 미사용 셀 재활용 방침을 따른다.
이전 인계와 원본·기존 도우미·과거 work 증거는 보존했다. 커밋하지 않았다.

## 현재 결과

- 개발용 메시지 후보 5건(777·778·5600·5700·5701), 한글 글리프 37개를 생성·삽입했다.
- 정상 새 부팅에서 MAIN MENU → NETWORK MATCH → NETWORK MENU의 세 번째 `MMBBブラウザ` → NF25로 진입했다.
- 실제로 읽은 문구는 5600 `ＭＭＢＢ 로그인 ＩＤ가 있습니까？`, 5700 `있음`, 5701 `없음`의 **3건·고유 한글 10개**다.
- 한글 선택 버튼으로 다음 메모리카드 안내에 진행했고, 설정 파일 없음 안내의 `中止`를 선택해 원본 SLPS의 NETWORK MENU로 복귀했다.
- 저장 상태 EE에서 **37글리프와 후처리된 5문구 모두** 빌드 바이트와 일치했다. 777·778의 실제 화면 표시는 아직 확인하지 않았다.
- 브라우저 493건과 대사 378건의 원문·ID·보호 토큰을 유지한 미번역 작업표를 작성했다. 전량 한국어 초안과 전체 한글 수요는 아직 null이다.

이 결과는 선언한 브라우저 표시·선택·복귀 PoC다. 전체 493건, 최종 글꼴·문구 승인, 정상 플레이 전체, 제품 빌드 채택 또는 배포 자격을 뜻하지 않는다.

## 빌드와 고친 결함

새 [browser_hangul.py](../tools/browser_hangul.py)는 원본 ISO·ELF·INI·핀된 OFL Noto Sans KR Bold 2.004의 해시를 확인한다.
브라우저 폰트는 기존 48구 셀의 **원래 스트림 크기·주소 안에서** 교체한다. 블롭 재포장이나 85~94구 추가는 하지 않는다.
7,896셀의 모든 extent·헤더·레코드표·미선택 스트림, ELF 실행 코드, INI 파일 크기·키·레코드 오프셋, ISO/UDF 메타데이터를 유지한다.
선택 문자열의 남은 원본 extent는 따옴표 안 ASCII 공백으로 채운다. ASCII/전각 Roman·숫자·마크업·이스케이프를 보호하며
누락 글리프, 빈 선택 번역, 원시 따옴표·역슬래시, 길이 초과, 중복 ID와 writer 겹침을 거절한다.

| 개발용 빌드 | 후보 / 글리프 | 변경 ISO 바이트 | 상태 |
|---|---:|---:|---|
| `build/normal` | 2 / 32 | 3,545 | NF 적재·첫 로그인 질문 관찰. 생성 윤곽 폐쇄 결함은 다음 시험에서 발견 |
| `build/normal-v2` | 5 / 37 | 4,301 | 일부 획 누락으로 정상 표시 실패. 이력 보존 |
| `build/normal-v3` | 5 / 37 | 4,420 | 폐쇄 수정 후 실제 3문구 표시·선택·게임 복귀 확인 |

v2에서 `니` 세로획이 빠져 `있습-까`처럼 표시됐다. Noto CFF의 `closePath`를 버린 것이 원인이었다.
원본 윤곽 42,987개는 모두 명시적으로 시작점에 돌아가며, 게임의 명령 `0x83`은 포인터만 넘기고 폐쇄선을 그리지 않는다.
v3는 미폐쇄 윤곽 87개에 `L(start)`만 추가했다. 115윤곽 모두 폐쇄했고 다른 점·곡선은 그대로다.
실제 게임 해독기와 래스터 명령 dispatch, 독립 CFF 기하 대조, v2/v3 화면에서 `니` 획 복원을 확인했다.
이전 32/37 해독기 oracle 통과만으로는 이 결함을 찾지 못했으므로 최종 소비자의 폐쇄 조건을 새 빌드에서 강제한다.

최신 ISO: `work/browser-hangul-20261120-144137/build/normal-v3/browser-poc.iso`

- 크기: 2,719,744,000바이트(원본과 같음)
- SHA256: `4da36f8586b051ab2c848a79323483eeaa2c60f4313ac7df750ed126b007611c`
- 입력: `build/poc-inputs-v2.json` (대표 PoC 후보, human_review pending)
- 전체 ISO 차이를 원본 + 사전 write plan과 대조했다. ISO·폰트·추출 ELF·캡처는 버전 관리에 넣지 않는다.

## 재활용 코드와 파서

새 [셀 명세](../work/browser-hangul-20261120-144137/parser/candidate-cells.json)는 48~84구와 빈 레코드의 합집합 4,137셀을 기록한다.
전각 공백 1셀·보수적 trail `0x5C` 21셀을 보호한 **4,115개는 PoC 코드 후보**다. 배포용 자유 셀 수나 고정 extent에 들어갈 한글 수가 아니다.
첫 시험은 48구 `989F`~`98FC` 중 글리프 바이트가 들어가는 기존 extent만 선택한다.

실제 INI 파서·후처리·두 렌더 조회 앞부분을 코드로 실행해 후보·정상 ASCII 이스케이프 문맥을 검증했다.
ASCII만 문자 단계에서 이스케이프해야 한다. SJIS 전체 바이트의 `0x5C`를 일괄 치환하면 문자가 손상될 수 있다.
정상 ASCII 직렬화에서는 trail `0x5C` 보존도 확인했지만 이번 PoC 매핑은 계속 제외한다.
두 조회 경로의 알려진 호출자는 flag 0이다. 마스크 결과 `0x100`·`0x80100`은 48~84구를 `2A21`로 바꾸므로 그대로 확장할 수 없다.
웹·간접 소비자, 전량 요구량, 다른 상태의 flag·레이아웃은 미확정이다.

## 런타임과 입력

[runtime 요약](../work/browser-hangul-20261120-144137/runtime/summary.json): 새 부팅 **4회(원본 1·개발용 3)**, 캡처 28개,
저장 상태 적재 0·메모리 개입 0이다. 최신 실행은 `runtime/patched-offline-v3`다.
PCSX2·감독 8 PID 모두 종료했다. 입력 73배치의 직전 hidden/inactive guard는 모두 통과했다.
포커스 감시 **41,755회·PCSX2 침범 0회**, hide 반환 false 20회에서 호출 후 화면 창 수는 모두 0이었다.
입력 배치 중 입력기 관측 변화 1건이 있어 연속 입력기 불변은 주장하지 않는다. 헬퍼에 앱 활성화·입력기 선택 호출은 없다.

원본 실행의 어댑터 미연결 안내는 SLPS 그림이다. NF 메시지 778과 다른 화면이다.
후속 실행은 새 격리 DEV9 설정과 OS `deny network*` 아래에서 로컬 브라우저를 관찰했다. 온라인 접속 검증은 아니다.
[새 런처](../tools/pcsx2_runtime_background_artifact.py)는 보존한 `pcsx2_runtime_background.py` 설정 함수와 v2 감독을 사용하고,
변경 ISO를 빌더의 전체 재검증·해시에 통과시킨 후 실행한다. 원본 런처와 Swift 도우미는 수정하지 않았다.

브라우저는 Circle을 마우스 클릭으로 쓴다. 초기 cursor `(452,216)`은 오른쪽 버튼 native 범위 `[333,453)×[217,241)` 바로 위여서 클릭이 안 됐다.
새 격리 설정에서 좌스틱은 F14(왼쪽)·F15(오른쪽)·F16(위)·F6(아래)이고, 충돌하는 해당 실행의 hotkey만 해제했다.
커서를 버튼 안으로 이동한 뒤 F10(Circle)으로 선택했다. 모든 키는 같은 PID에만 보냈다.
복귀 캡처 10은 마지막 NF 프레임, 캡처 11은 정상 SLPS NETWORK MENU다.
원본 SLPS 첫 PT_LOAD(file offset `0x100` → EE `0x100000`)의 4,096바이트 일치와 NF→SLPS LoadExec 로그를 함께 확인했다.

## 대사 예산과 번역 작업표

[대사 예산](../work/browser-hangul-20261120-144137/dialogue-budget/summary.md): NEW_MESS는 1,024셀 EE 정적 상주다.
현재 원문을 유지할 때 알려진 보호 합집합은 712셀이고 남은 312도 미인증이다.
일본어를 전량 제거하고 원문 기호·Roman·영어 초대장·보류 스페인어·제어·○셀을 보존한다는 조건에서는 보호 하한 78·후보 상한 946이다.
이 수량은 인증된 여유 공간이 아니다. 전체 한국어 요구량은 null이고 인증된 가용 수는 0이다.
`鳥合の衆`, `優め言葉` 두 원문 해석은 미확정으로 보존했다.

[브라우저 작업표](../work/browser-hangul-20261120-144137/browser-translation/summary.md)는 493 원문을 보존한 미번역 skeleton이다.
정적 즉시 키 연결 122건 외 371건의 실제 소비·문맥은 미확정이고, 5101/5212/5213의 비표준 raw `\性`는 질문으로 남겼다.
번역 담당 에이전트의 평가 후보 4개와 본체 대사 후보 3개는 미선택이다. 본체 샘플 60·브라우저 샘플 49음절을 전량 수요로 쓰지 않는다.

## 인간 평가와 다음 작업

`integration/sample-evaluation-request.json`은 493개 초안을 에이전트에 맡기기 위한 대표 샘플 평가 **답변 대기**다.
[create-kr-patch](/Users/hmc/.codex/skills/create-kr-patch/SKILL.md)의 로컬 실제 경로는 `/Users/hmc/.codex/skills/create-kr-patch/SKILL.md`다.
그 스킬이 참조하는 `references/strategy/translation-workflow.md` §3.1은
“Before assigning substantial drafting to another model or agent … A human evaluates accuracy … then approves the assigned scope.”를 요구한다.
사용자의 `진행해`는 기술 작업과 PoC 수행의 승인으로 적용했고, 아직 보지 않은 에이전트 샘플의 인간 평가를 대신한 것으로 처리하지 않았다.

평가가 통과하면 승인된 조건·문맥에서 493건 초안을 작성하고, 원문/토큰·글리프 수요·직렬화/레이아웃·독립 검토에 연결한다.
평가 수정이면 영향받는 표현·조건을 고쳐 해당 샘플을 재평가한다. 평가 전 전체 자유문장 초안을 에이전트에 맡기지 않는다.
독립 작업은 본체 폰트 소비자 잔여 null, 미확정 원문·키/flag 경로와 KOF47/48 범위 조사다.
기술 PoC 통과는 문구·최종 폰트 승인이나 배포 자격이 아니다.

## 재검증

프로젝트 루트에서 읽기 전용으로 실행한다. 과거 빌드·검토·도우미는 재생성하거나 덮어쓰지 않는다.

```sh
.venv/bin/python -B tools/browser_hangul.py --iso "NeoGeo Online Collection Vol. 1 - The King of Fighters '94 Re-Bout (Japan).iso" --inputs work/browser-hangul-20261120-144137/build/poc-inputs-v2.json --output-dir work/browser-hangul-20261120-144137/build/normal-v3 --verify
.venv/bin/python -B -I work/browser-hangul-20261120-144137/integration/outline-closure/verify.py
.venv/bin/python -B -I work/browser-hangul-20261120-144137/integration/runtime-review/verify.py
.venv/bin/python -B -I work/browser-hangul-20261120-144137/browser-translation/verify.py
.venv/bin/python -B -I work/browser-hangul-20261120-144137/dialogue-budget/verify.py
```

폐쇄 수정 전 `parser/verify.py`와 `builder-review/postfix/verify.py`는 해당 normal/normal-v2 코드 해시의 이력이다.
현재 코드의 폐쇄 수정·런타임 증거는 위 새 검증을 따른다. 현재 15건 fail-closed/정상 입력 검사는 `integration/final-verification`에 별도 보존한다.

최종 증거는 [evidence-manifest.json](../work/browser-hangul-20261120-144137/integration/final-verification/evidence-manifest.json)과 [SHA256SUMS](../work/browser-hangul-20261120-144137/integration/final-verification/SHA256SUMS)에 연결한다.
새 작업 폴더 전체, 기존 저장소 기준 116파일, 새 도구·인계, 체크포인트 파일 식별자를 SHA256으로 봉인한다. 원본 ISO·BIOS·폰트 식별자는 핀된 프로필·빌드 기록을 따른다.
원문 목록과 과거 도우미·증거의 보존 및 실행 종료는 [최종 참조 검사](../work/browser-hangul-20261120-144137/integration/final-verification/references-and-preservation.json)에 기록했다.
[독립 문서 검토](../work/browser-hangul-20261120-144137/integration/document-review/review.json)는 현재 수치·출처·과거 원문 보존과 인계 링크를 확인한다.
실패 당시 issue JSON은 `integration/final-verification/outline-issue-preclosure.json`에 보존하고 현재 issue 상태에 수정 증거를 연결했다.

```sh
.venv/bin/python -B -I work/browser-hangul-20261120-144137/integration/final-verification/seal_evidence.py --verify
```

이 검사는 봉인된 파일 전체를 읽어 해시와 파일 목록을 대조한다. 봉인 뒤 새 조사·초안·검증은 새 작업 폴더에서 이어간다.
