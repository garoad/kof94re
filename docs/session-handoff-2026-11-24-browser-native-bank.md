# 브라우저 원본 일본어 보존·한글 뱅크 — 2026-11-24

현재 후속 검증은 [2026-11-25 오프라인 설정·메뉴 인계](session-handoff-2026-11-25-browser-offline.md)를 따른다. 아래 수치와 미검증 설명은 11월24일 당시 이력으로 보존한다.

브라우저 493개 초안은 그대로 유지하면서 원본 일본어 글리프 충돌을 해결했다.
현재 개발 ISO는 `native-bank-v2`다. 이전 [전체 삽입 인계](session-handoff-2026-11-24-browser-full.md)는 당시 결과로 보존하며, 그 ISO는 현재 기준에서 제외한다.
사용자의 `진행해`에 따라 구현·독립 정적 검토·숨긴 새 부팅 검증을 진행했다. 문구 변경·최종 표현 승인·제품 채택·배포는 0이다.

## 현재 결과와 기준

- [개발 ISO](../work/browser-consumers-20261124-125737/build/native-bank-v2/browser-private-bank.iso): 2,719,744,000바이트, 원본과 같은 크기.
- SHA-256: `a3a4b2d9df62793c9431d222c30805a296a2eaea057cb24954a50032b67a40d5`.
- [빌드 보고서](../work/browser-consumers-20261124-125737/build/native-bank-v2/build-report.json): 원본 대비 변경 3,837,911바이트. ELF 재배치에 따른 변경이며 네 등록된 쓰기 범위와 전체 ISO 차이가 일치한다.
- 원본 글꼴 블롭 1,434,984바이트·7,896개 스트림은 모두 그대로다. 정의된 원본 일본어 코드는 새 매핑에 배정하지 않았다.
- 한글 315개와 `·` 1개는 원래 미정의 코드 316개를 통해 별도 32KB 뱅크에서 읽는다. **그 316개의 미정의 입력은 이제 한글·가운뎃점을 표시한다.** 모든 원래 입력의 동작이 불변이라고 주장하지 않는다.
- MESSAGE.INI는 30,164바이트를 유지한다. 초안 493개 교체·원시 레코드 87개 보존·숫자 키 580개·RAM 표 585행이다. 콘텐츠 28,739바이트와 NUL/padding 1,425바이트다.
- [체크포인트](../work/browser-consumers-20261124-125737/integration/checkpoint.json), [실행 증거 검증](../work/browser-consumers-20261124-125737/runtime-final-review/report.json), [화면 갤러리](../work/browser-consumers-20261124-125737/integration/gallery.html)를 따른다. `development-poc-only`, `release_eligible=false`다.

## 충돌과 수정

이전 `d54d30…` ISO의 가운뎃점은 구점 4808/SJIS `98a6`을 사용했다. 이 코드는 원래 일본어 **`丿`**다.
출하 문구의 관측 빈도나 보수적인 정적 보호 목록에 없다는 사실이 일본어 입력 전체의 안전성을 보장하지 못했다.
그 매핑은 결함이 확인된 이전 개발 결과로 보존했다.

현재 `丿`는 원본 조회 경로와 원본 스트림을 사용하고, `·`는 미정의 구점 0215/SJIS `81ad`를 사용한다.
새 getter/remapper 후크는 private 코드만 새 뱅크로 연결하고 다른 코드는 원본 경로를 따른다.
85–94구 추가와 원본 블롭 재포장은 하지 않았다. 미정의 코드 활용이라는 기존 구현 방향을 유지한 수정이다.

새 PT_LOAD는 VA `0x157c000`, ELF 파일 오프셋 `0x496000`, 크기 `0x8000`이다.
첫 segment와 BSS 초기화 끝 `0x157bb94`는 보존했고, libc `sbrk`의 초기 하한을 뱅크 끝 `0x1584000`으로 올렸다.
CRT의 SetupHeap 인수도 맞췄지만 실제 BIOS의 SetupHeap(-1)은 a0를 사용하지 않는다. **하한 보호의 근거는 sbrk 수정**이다.
실제 BIOS LOADFILE/XLOADFILE의 다중 PT_LOAD 적재와 초기 버퍼 안 program-header 조건을 확인했다.

NF의 새 LBA는 1,317,746이며 마지막 파일 뒤의 원본 0 padding을 사용한다.
ISO9660/UDF의 NF 파일 항목을 함께 갱신했고 다른 파일을 이동하지 않았다.
ISO9660 483개·UDF 483개 파일의 실제 내용을 독립 대조했다.
첫 `native-bank-v1`은 pycdlib의 재정렬 좌표를 원시 directory 위치로 오인해 검증에 실패했다. 실행하지 않았으며 실패 기록을 보존했다.
v2는 원시 레코드의 파일명·길이를 확인하고 두 filesystem 검사를 통과한 뒤 최종 파일을 확정한다.

## 정상 실행과 진단 비교

| 실행 | 부팅·개입 | 캡처 | 확인한 범위 |
|---|---|---:|---|
| `native-fresh-01` | 정상 새 부팅, 상태 적재 0·메모리 개입 0 | 11 | 본체→NETWORK MENU→NF 한글 안내/카드/경고→원본 NETWORK MENU→NF 재진입 |
| `alias-native-fresh-01` | SLPS 파일 항목을 NF로 연결한 진단 부팅, 데이터 개입 1 | 2 | 원래 5500 메시지 소비자에서 `丿 가 한 · 丿` 표시 |
| `original-reference-fresh-01` | 원본 NF 코드·글꼴·INI의 같은 부팅 진단, 데이터 개입 1 | 2 | 원본 `丿`와 private 코드의 미정의 표시 비교 |
| `direct-NF-01` | 이전 매핑·SYSTEM.CNF 직접 NF 부팅의 실패 진단 | 0 | 빈 serial로 캡처 파일명 생성 실패; 정상 경로 증거에 합산하지 않음 |

정상 실행의 NF 캡처 7개에서 원본 글꼴과 새 뱅크의 실제 EE 바이트가 일치했다.
첫 진입과 재진입의 PNG도 완전히 같았다. 숫자 값 580개·표 585행을 실제 RAM과 대조했다.
본체 복귀는 저장 상태를 재사용하지 않고 같은 새 부팅에서 수행했다.

진단 두 실행은 각자 새 부팅이며, 일시정지·대상 PID의 숨김/비활성·실제 포인터·기존 데이터·overlay 전역값을 확인했다.
5500 문자열의 기존 데이터 영역만 15바이트 fixture와 NUL padding으로 교체했다. 원본 reference 영역은 종료자를 포함해 50바이트다.
prepared/committed 각 1회와 별도 readback을 기록했고 코드·ISO·INI는 바꾸지 않았다. 프로세스 종료로 RAM 개입을 폐기했다.
5701 이벤트→설정 파일 읽기→5500 lookup→복사→모달의 원래 A 렌더 경로를 확인했다.
이 결과를 정상 구점 입력·HTML·493개 전체 화면의 도달 증거로 확대하지 않는다.

픽셀 비교의 최종 기준은 [complete20 결과](../work/browser-consumers-20261124-125737/runtime-probes/native-pixel-comparison-complete20.json)와 [독립 화면 검토](../work/browser-consumers-20261124-125737/runtime-image-review/sealed-result.json)다.
두 `丿`의 전체 20×20 범위(Y181–200)를 위치 이동 `(-36,0)`으로 정렬하면 각 74 foreground 픽셀이 있고 RGBA·mask 차이는 모두 0이다.
같은 행의 `가/한/·`는 패치에서 167/229/21 foreground 픽셀, 원본에서 각각 0이다.
이전 Y180–199 크롭은 하단의 옅은 AA 3픽셀을 놓친 **71픽셀 부분 증거**로 보존한다.

네 실행의 입력은 52묶음·62키, 성공 캡처는 15개, 상태 적재는 0회다. 메모리 개입 2회는 진단에만 있다.
포커스 감시는 37,115표본·침범 0회이고 감독·PCSX2 8 PID는 모두 종료했다.
hide 호출의 false 반환은 19회다. 이는 전 구간 연속 숨김을 인증하는 수치가 아니며 상태 관측·입력 guard와 별도로 기록한다.
앱 활성화·전역 macOS 입력기 전환을 사용하지 않았다.
새 런처는 기본 배경 도구의 사본을 확장하고 PID에만 기능키를 보냈으며, 저장 상태의 Screenshot.png를 읽었다.

격리 정책은 네트워크를 차단하고 정확한 PINE Unix socket만 허용한다.
진단 런처에서는 위조된 환경변수 거절과 실제 프로세스의 TCP bind/connect 차단을 추가 검증했다.
정상 실행은 그 추가 guard 전의 런처 사본과 정책을 보존한다. 사용한 `/private/tmp/kof94-pine-*` 경로는 종료 후 정리했다.

## 정적 QA와 남은 작업

[493개 폭·행 목록](../work/browser-consumers-20261124-125737/layout/layout-catalog.json)은 원본 파서와 실제 폭 명령으로 측정했다.
기본 A는 전각/한글 advance 18px, ASCII/반각 9px, 행 높이 20px, 요청 raster 18×18이다. 과거 16×18은 다른 명시 요청치였다.
고정 436개·형식 57개 중 유한 공급자를 확인한 것은 7개다. **50개의 최종 변수 상한이 미확정**이며 `%s` 8개는 662/713/2007/2035/2041/2042/2047/2100이다.
확정 본문 51단위·67호출에서 번역이 새로 화면 크기를 넘는 후보는 0개다. 자동 줄바꿈·clamp는 확인한 모달 경로에 없다.
5752는 원문 774→번역 648px로 줄었지만 본문 소비자가 미확정이다. 전체 화면의 clipping 통과로 해석하지 않는다.

[용어 검토](../work/browser-consumers-20261124-125737/terms/report.json)는 이전 19건 중 575/588/719/724의 문맥 4건을 추가 해결했다.
남은 검토 항목은 15건이며 583/720/5167의 소비자·2100 공급자는 미확정이다. 최종 문구 승인도 남았다.
PPP 벡터에는 719와 721–728이 있고 720은 없다. `열기→연결`은 선택 가능한 표현 개선이며 검증된 오류 수정으로 채택하지 않았다.
수신자 부담 전화와 서비스명 프리다이얼의 선택은 5개 문구에 영향을 주는 표현 판단으로 남겨두었다.

[분기 목록](../work/browser-consumers-20261124-125737/routes/route-catalog.json)에서 5600의 없음과 5601의 다음은 설정 파일 읽기로 합류한다.
NETWORK MENU 두 번째 항목은 NTGUI2.ELF, 세 번째는 NF다. 정적 근거의 `40`은 카드 필요 블록 기본값이며 flag가 아니다.
FTMN의 길이 128 이상 분기는 이미지 생략/실패 반환이며 프로세스 종료로 해석하지 않는다.

다음 구분 가능한 정상 경로는 [오프라인 설정 저장 조사](../work/browser-consumers-20261124-125737/offline-config/summary.md)를 따른다.
새 격리 카드에서 원본 NTGUI의 Add Setting→슬롯 1→설정 가이드→저장→연결 시험 No→본체 복귀→NF의 ID 없음→설정 적재를 검증한다.
원본 저장 경로는 `mc0:/BWNETCNF/BWNETCNF`이며 참조 profile/interface 파일도 필요하다. CSV 인덱스만 만들어 통과한다고 가정하지 않는다.
이 경로의 실제 저장 성공·장치 검출·NF 재적재·HTML/입력 UI 진입은 아직 확인하지 않았다.

493개 전체 상태·동적 값·HTML·구점 입력·비영 flag 픽셀, 최종 문구/글꼴/배치 검토가 남았다.
본체 대사·기술표·그림·영상과 미확정 원문, 제품/배포 자격 및 재현 가능한 배포 패치도 미완료다.
이번 결과는 원본 일본어 보존 수정과 관측 경로의 개발 검증이다.

## 재현과 보존

```sh
.venv/bin/python -B tools/browser_private_bank.py \
  --iso "NeoGeo Online Collection Vol. 1 - The King of Fighters '94 Re-Bout (Japan).iso" \
  --inputs work/browser-consumers-20261124-125737/inputs/private-bank-policy-v2.json \
  --output-dir work/browser-consumers-20261124-125737/build/native-bank-v2 --verify
.venv/bin/python -B work/browser-consumers-20261124-125737/runtime-final-review/verify.py --verify
.venv/bin/python -B work/browser-consumers-20261124-125737/integration/verify_checkpoint.py
```

새 빌드를 생성할 때는 새 output 폴더를 지정한다. 위 `--verify`는 기존 산출물 검증이다.
[독립 통합 검토](../work/browser-consumers-20261124-125737/integration-review/report.json)는 실제 내장 뱅크를 읽어 원본 fallback 7,580·private 316·remap 126,336건 등을 대조했다.
별도 외부 뱅크 인수를 받는 standalone 모델 API의 한계는 보존하되, 현재 빌드에서는 전체 readback과 인수 없는 독립 검증이 통과했다.
실제 R5900 상위 128비트 레지스터·모든 cache/loader 수명·모든 상태를 완전히 모델링한 것은 아니다.

과거 봉인 폴더·소스 ISO·BIOS·상태 파일·도우미는 수정하거나 커밋하지 않았다.
현재 문서의 이전 바이트는 새 작업의 `baseline/`에 있고, 현 단계 증거와 도구는 `integration/evidence-manifest.json`으로 고정한다.
