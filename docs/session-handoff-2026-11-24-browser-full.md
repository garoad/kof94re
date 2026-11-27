# 브라우저 493문구 전체 삽입 — 2026-11-24

사용자의 `진행해`를 브라우저 전체 삽입·화면 확인과 용어·문맥 검토의 승인으로 적용했다.
기존 승인 말투의 493개 초안을 그대로 사용했다. 문구 축약·기호 치환·최종 문구 채택은 하지 않았다.
작업은 [새 폴더](../work/browser-full-20261124-105140/)와 새 도구에서 수행했다.
과거 작업·원본 ISO·BIOS·도우미는 보존했다. 커밋하지 않았다.

## 현재 결과

- **브라우저 493문구와 글리프 316개(한글 315개·가운뎃점 1개)를 개발용 ISO에 삽입했다.**
- MESSAGE.INI의 580개 숫자 키 중 번역 493개를 교체하고 나머지 87개 원시 레코드와 모든 주석을 보존했다.
- 전체 콘텐츠는 28,739바이트, 종료 NUL과 padding은 1,425바이트다. 파일은 원래 30,164바이트를 유지한다.
- 기존 개별 문자열 공간을 넘는 147건을 전체 파일 재배치로 해결했다. 원문 제어·숫자·Roman·조작 기호를 보존했다.
- 글꼴의 7,896셀 주소·크기, 미선택 스트림, ELF 코드와 ISO/UDF 메타데이터는 그대로다.
- 원래 게임 명령으로 모든 316글리프 해독·A/B flag=0 조회, 전체 580키의 로더·두 패스 파서·후처리·조회가 일치했다.
- 실제 새 부팅의 저장 상태 EE에서 **316글리프와 번역 493개·원문 유지 87개의 메모리 값이 모두 빌드와 일치**했다.
- 로그인 질문/선택, 메모리카드 안내, 설정 파일 없음 경고, 재시도/중단 설명을 실제로 읽었다. 브라우저 중단 후 본체 확인창까지 돌아왔다.
- 마지막 본체 확인창의 저장 상태를 새 실행에서 불러온 후 NETWORK MENU와 MAIN MENU 복귀를 확인했다. 이 부분은 새 부팅과 구분한다.
- 용어·문맥 질문 31건 중 현재 후보에 대한 우려 12건을 정적 근거로 해소했다. 용어 11건·소비 문맥 7건·2100 공급자 1건, 총 19건이 남았다. 후보 변경·새 한글 추가는 0이다.

이 결과는 **전체 초안의 개발용 삽입과 관측한 오프라인 경로의 검증**이다.
493건 전체의 실제 화면·최종 문구/글꼴/레이아웃·전역 셀 안전성·온라인 접속·정상 플레이 전체·정식 제품 채택 또는 배포 자격은 아직 없다.

## 빌드와 재현

현재 기준: [normal-v3/build-report.json](../work/browser-full-20261124-105140/build/normal-v3/build-report.json).

- ISO: `work/browser-full-20261124-105140/build/normal-v3/browser-full.iso`
- 크기: 2,719,744,000바이트(원본과 같음)
- SHA-256: `d54d30db600e79c9bc77b4aed55a5da52cb8d3d17ac56d5ac5d9e0d7ae6f5832`
- 변경 바이트: 65,979
- 입력: [full-draft-policy-v3.json](../work/browser-full-20261124-105140/inputs/full-draft-policy-v3.json), `development-poc-only`, `release_eligible=false`
- 새 빌더: [browser_full.py](../tools/browser_full.py). 핀된 20개 입력, 원본 ISO, 라이선스가 확인된 Noto Sans KR Bold 2.004를 검사한다.

빌더는 고정된 매핑·문구·직렬화 정책을 소비하며 여유 공간을 새로 추측하거나 문구를 줄이지 않는다.
원본 해시·보호 셀 충돌·글리프 부족·스트림/명령 버퍼 초과·문법/키/토큰 변경·파일 용량 초과·writer 겹침·미설명 ISO 차이를 거절한다.
글리프 명령·조회와 전체 원래 파서의 검증도 매 빌드의 필수 단계다.

```sh
.venv/bin/python -B tools/browser_full.py \
  --iso "NeoGeo Online Collection Vol. 1 - The King of Fighters '94 Re-Bout (Japan).iso" \
  --inputs work/browser-full-20261124-105140/inputs/full-draft-policy-v3.json \
  --output-dir work/browser-full-20261124-105140/build/normal-v3 --verify
```

새 빌드는 기존 출력에 덮어쓰지 않고 다른 새 `work/` 폴더를 지정한다.
[독립 통합 검토](../work/browser-full-20261124-105140/build-review/v3/summary.json)는 필수 단계와 입력 고정 보완 2건의 해결, 전체 ISO 재검증, 실패 차단과 v2/v3 동일 바이트를 확인했다.

### 개발 이력

첫 매핑의 7셀은 넓은 NUL-CP932 데이터 감사 후보와 겹쳤다. 해당 후보는 실제 문자열 소비를 증명한 것이 아니지만 보수적으로 보호했다.
첫 매핑은 `cells/history/v1/`에 보존했고 최종 매핑과 충돌하지 않는다. 이 매핑으로 ISO를 만들지 않았다.
첫 직렬화는 원본 주석 문법을 거절했다. `serialization/history/`에 보존하고 전체/행 끝 주석을 정확히 지원한 v2로 진행했다.

`build/normal`은 정적 통합을 통과했으나 검증기가 JSON 배열과 Python tuple을 직접 비교해 런처가 PCSX2 시작 전에 거절했다.
이를 정규화한 `normal-v2`가 실제 새 부팅에 사용됐다. 필수 반복 oracle·입력 고정을 강화한 `normal-v3`가 현재 빌드다.
세 ISO의 내용 해시는 같으며 과거 빌드·도구 사본을 보존했다. v2의 실제 실행 경로와 생성자 이력을 v3 실행으로 바꾸지 않는다.
v2/v3의 독립 전체 검증과 동일 아티팩트 해시·컴포넌트 바이트로 실행 근거를 연결한다.

## 글꼴과 문자열의 근거·한계

[글꼴 보고서](../work/browser-full-20261124-105140/cells/report.json)와 [보호 목록](../work/browser-full-20261124-105140/cells/protected-cells.json)은
기존 출하 텍스트·보수적인 데이터 패턴·번역문에 남긴 CP932 문자·단일 바이트 공급 셀 등을 보호한다.
보호 합집합 1,841셀, 배치 후보 3,293셀, 선택 316셀의 충돌은 0이다. 이는 **알려진/보수적 정적 범위의 개발용 안전성**이다.
고정 stream 최대 162바이트·명령 235워드다. 가운뎃점 `·`는 48구 8점/SJIS `98a6`, 26바이트 stream/32바이트 기존 extent를 쓴다.

다른 소비자에 대한 전역 인증은 없다. flag 마스크가 `0x100`/`0x80100`이면 316셀 모두 `2A21`로 바뀌고 `0x200`/`0x80200`은 크기가 반감된다.
알려진 A와 B UI 호출자는 flag=0이지만 간접 호출·HTML/웹/서버·사용자 입력의 일본어/문자 요구량은 미확정이다.
원본 일본어 셀의 동적 사용을 전역 미사용으로 주장하지 않는다. 인증된 배포용 자유 셀 수는 여전히 미확정이다.

[직렬화 보고서](../work/browser-full-20261124-105140/serialization/report.json)는 실제 파일 길이로 할당하는 로더와 숫자 키 기반 RAM 표를 확인했다.
원본과 패치의 표는 585행·4,680바이트다. 580숫자 키 외 5개 key=0 주석 행이 앞 문자열 포인터를 재사용하는 원래 동작도 보존했다.
패치는 파일 안의 NUL에서 종료하고 최대 읽기 오프셋 28,739로 파일 밖을 읽지 않는다.
원본에는 파일 안 NUL이 없어 정적 oracle가 끝에 인공 1바이트 guard를 사용한 한계를 기록했다.
파일/할당/입출력은 oracle의 명시적 경계이고 로더·두 패스·문자열 파서·후처리·조회는 원본 정수 명령을 실행했다.

기존 5101/5212/5213의 raw `\性` 정책은 승인 초안의 좁은 기술 정책을 유지한다.
후처리 길이 128바이트를 새로 넘은 후보는 0개다(원문 27개·번역 21개가 그 이상). 이 수치는 실제 소비자/창별 레이아웃 인증을 대신하지 않는다.

## 실행과 화면

[실행 요약](../work/browser-full-20261124-105140/integration/runtime-summary.json),
[실제 EE 값](../work/browser-full-20261124-105140/integration/runtime-memory-verification.json),
[네 프로세스 종료 근거](../work/browser-full-20261124-105140/integration/process-exit-verification.json),
[독립 화면 판독](../work/browser-full-20261124-105140/runtime-visual-review/summary.json)을 따른다.

- `runtime/full-offline-02`: v2 ISO 새 부팅 1회, 캡처 11개, 저장 상태 적재·메모리 개입 0회.
- `runtime/resume-return-01`: v3 동일 바이트 ISO, 위 실행의 마지막 상태 적재 1회, 캡처 2개, 메모리 개입 0회. 본체 확인창 이후 NETWORK MENU→MAIN MENU를 확인했다.
- 전체 입력 37배치, 포커스 감시 11,945표본, PCSX2 활성화 침범 0회, 에뮬레이터·감독 4 PID 모두 종료 코드 0으로 종료.
- hide 반환 false는 두 실행 합계 10회다. 기록한 호출 직후 화면 창 수는 모두 0, active=false였다. 입력 직전 hidden/inactive guard는 37배치 모두 통과했다.
- 입력 배치에서 입력기 ID 변화 관측은 0이다. 앱 활성화·전역 입력기 선택 호출은 하지 않았다. 표본 사이의 연속 입력기 불변을 증명한 것은 아니다.
- 새 실행은 보존한 `pcsx2_runtime_background.py` 설정과 v2 감독을 사용하는 새 artifact/resume 런처를 쓴다. PID에 기능키만 보내고 저장 상태 `Screenshot.png`로 캡처했다.
- 격리 DEV9와 OS 네트워크 차단을 사용했다. 온라인 접속 검증이 아니다.

대표 화면: [로그인 질문](../work/browser-full-20261124-105140/review-images/04-browser-login-loaded.png),
[메모리카드 안내](../work/browser-full-20261124-105140/review-images/06-card-request.png),
[설정 파일 없음](../work/browser-full-20261124-105140/review-images/08-no-settings-file.png),
[재시도/중단](../work/browser-full-20261124-105140/review-images/09-file-warning-ack.png).
실제 버튼 안으로 cursor를 옮겨 클릭한 전환만 인정했다. 전송한 키 또는 예상과 다른 캡처 이름만으로 전환을 주장하지 않는다.
중복 철자의 버튼은 시각 판독만으로 정확한 숫자 키를 확정하지 않는다. cursor에 가린 글자도 판독 한계로 보존한다.
부모 이미지 13장·독립 판독 8장으로 작은 배치에 분리했고 원본 해상도와 바이트 확인 후 새 크롭을 사용했다.

## 남은 작업

1. 전체 UI/간접 소비자·flag·동적 일본어/변수의 셀 안전성과 실제 글리프 표시 범위를 확인한다.
2. 관측하지 못한 493문구의 상태·창별 줄바꿈·선택·변수 조립을 확인한다. 본체 대사·기술표·그림/영상과 전체 범위 조사도 별도로 남는다.
3. [용어·문맥 선택지](../work/browser-full-20261124-105140/terms/review-decisions.json)의 19건을 해결하고 최종 문구·글꼴·레이아웃 판단을 연결한다.
4. 기술/번역/플레이 검증과 제품 입력 자격을 만족한 뒤 정식 제품 빌드·배포 패치를 만든다.

현재 정식 채택 번역·정식 제품 빌드는 0이다. 배포 패치를 만들지 않았다.
상태·현재 문서의 갱신 전 바이트는 새 `baseline/`에 보존했다.
새 작업 증거와 과거 기준 보존은 `integration/checkpoint.json`, `integration/preservation.json`, `integration/evidence-manifest.json`, `integration/SHA256SUMS`에 연결한다.

읽기 전용 후속 검증:

```sh
.venv/bin/python -B -I work/browser-full-20261124-105140/integration/verify_runtime.py --verify
.venv/bin/python -B -I work/browser-full-20261124-105140/integration/verify_preservation.py --verify
.venv/bin/python -B -I work/browser-full-20261124-105140/integration/seal_evidence.py --verify
```
