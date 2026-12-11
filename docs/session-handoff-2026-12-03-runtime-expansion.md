# 2026-12-03 v10 실제 수명·본문 회귀와 전체 소비 클래스 확장

[이전 clear 수명 인계](session-handoff-2026-12-03-clear-lifecycle.md)를 이어서 검증했다.
새 대표 폴더는 `work/translation-resume-20261203-07/`다. 원문·동결 번역·과거 빌드·도우미·
실패·인계 문서는 보존하고, 진행 중인 실행의 새 입력·캡처만 해당 실행 폴더에 추가했다.

## 고정한 범위와 실제 누적 빌드

오프라인 일본어 텍스트·이미지가 대상이고 온라인·영상은 제외한다. 영어·Roman 이름을
보존하며 본문 378개·기술표 324필드의 동결 문구와 `needs_review / development-poc-only /
distribution_eligible=false` 정책을 유지한다. 이번 단계의 번역 문구 변경은 0이다.

실제 v10 기준은 [artifact manifest](../work/translation-resume-20261203-06/build-development-01/artifact-manifest.json)다.
ELF SHA-256는 `b9d7c722bc0a42596721b721d70e148e8156db09076da22d5041284d7b6b1fe4`,
ISO는 `9dc8bd4faca6d8362f809242c54fb362a7f527d9c4e991e27e7104f2a338cec9`다.
ISO 크기는 2,719,744,000B, 원본과의 변경은 3,104,625B다. 등록 855개·controller 2개·
combined metadata 35,552B·기존 예약 598,016B 안의 7영역·설치 11곳을 소비한다.

- [독립 통합 감사 final-02](../work/translation-resume-20261203-06/integration-audit/final-02/report.json)는
  ELF 489·gate 6·ISO 998의 1,493 stage checks와 별도 native gate host rejection 92개를 통과했다.
  LLVM 재조립·1162 ELF Expected Writes·3 ISO writes·원본 BSS/heap·ISO9660/UDF의 각 483파일·
  native 3자산의 원래 bytes/extent를 확인했다. 감사 도구의 canonical/file hash 혼동과 보고 수치
  정정은 elf-01/final-01에 보존하며 final-02만 최종 감사로 사용한다.
- [독립 actual-binary host](../work/translation-resume-20261203-06/lifecycle-host/report.json)는
  중복을 뺀 3,868사례·8,458,553 instructions를 통과했다. 네 destructive caller의 원 delay/RA·
  low64 복원/upper64 불변·원 callee 결과, actual 855 mapper/dispatcher, 세 renderer,
  FFFE/FFFF·native refill/rebind를 포함한다. 초기 131사례는 full에 들어 있어 다시 더하지 않는다.
- provider2/selector=-1의 합성 reason14는
  [Neo EOF 독립 source 실행](../work/translation-resume-20261203-06/lifecycle-host/neo-eof-01/report.json)으로
  적용 범위를 정정했다. 원본 EOF callback은 flags bit0100에서 selector=-1 쓰기를 건너뛰고
  selector0/provider2를 유지한다. 전체 selector writer 부재나 실제 Neo 경로 합격으로 세지 않는다.

## v10 새 부팅의 실제 main32 회귀

실행은 `work/translation-resume-20261203-06/runtime-boot-01/`의 PID44922/감독44899에서
시작한 새 부팅이다. 저장 상태 적재·RAM 개입은 모두 0이다.
[실행 요약](../work/translation-resume-20261203-07/observations/23-main32-run-final-summary.json)을 따른다.

1. 실제 기술표 진입·퇴출·재진입의 physical source는 `skill.stream.00000c96`다.
   본문 이후 메인 메뉴에서 새 팀을 선택하고 실제 전투 뒤 다시 연 기술표는 `skill.stream.00002254`다.
   request/selection 값을 전역 캐릭터 ID로 해석하지 않는다. 독립 GS·동결 필드 보고서는
   `work/translation-resume-20261203-06/runtime-current-gs/`에서 최종 봉인 중이다.
2. 정상 CPU 팀 승리 `dlg.004a4f50`의 owner3/marker99/provider0 한글 22셀·22,528 GS indices를
   [EOF report](../work/translation-resume-20261203-07/observations/09-main32-eof-residency-GS.json)에서 확인했다.
3. 실제 `CONTINUE 3` 화면·카운트다운 만료·메인 메뉴 복귀를 확인했다. 이전 v9의 GAME OVER
   화면과 별개다. 07 캡처의 이름은 FFFF였지만 실제 캡처 시점은 marker14/native CONTINUE다.
   여기에 main32 GS oracle를 적용한 22셀 실패는
   [원시 FAIL](../work/translation-resume-20261203-07/observations/11-main32-ffff-residency-GS.json)과
   [적용 범위 정정](../work/translation-resume-20261203-07/observations/13-FFFF-capture-scope-correction.json)에
   보존했다. 해당 캡처의 기본 residency/counter/heap 검사는 PASS다.
4. 같은 부팅의 다음 정상 CPU 팀 승리 `dlg.004a5790`에서 font_reset 1→2·attachments_retired 0→1·
   owner3 source_epoch 1→2를 관측했다. 이전 논리 plane을 실제 원 font reset 전에 retire하고
   새 source에 재bind한 증거다. [두 번째 EOF](../work/translation-resume-20261203-07/observations/21-main32-rebind-eof-GS.json)와
   [FFFF 지속](../work/translation-resume-20261203-07/observations/22-main32-rebind-ffff-GS.json)의
   한글 19셀·19,456 GS indices가 모두 exact이며 selectorFFFFFFFF를 포함한다.
5. 모든 body/SK reject는 0이다. 정상 플레이어 4승·엔딩 도달을 주장하지 않는다.
   두 CPU 팀 승리는 정상 입력·자연 진행으로 얻었다.

부정확한 과거 캡처 라벨, 기술표 퇴출 뒤 선택 유지로 다시 기술표를 열었던 메뉴 입력 가정,
main32 oracle의 native 장면 적용 실패는 새 `observations/`의 정정 기록으로 연결했다.
기존 도우미와 캡처·raw FAIL을 덮어쓰지 않았다. 새 `runtime_step.py`는 읽기·PID 기능키·pause·
캡처를 한 bounded process에서 수행해 후속 캡처의 적용 시점이 도구 호출 경계에서 지나가는 일을 줄인다.

PID44922/감독44899는 종료했다. 종료0, 포커스 30,030회·침범0, hide 실패10회, PID 입력65배치·
캡처13개다. [종료 기록](../work/translation-resume-20261203-06/runtime-boot-01/shutdown-review.json)을 따른다.

## 진행 중인 Neo 실행과 소비 클래스 확장

현재 새 `work/translation-resume-20261203-07/runtime-neo-01/`의 PID48864/감독48843에서 같은
v10 ISO를 숨긴 새 부팅으로 실행했다. 기능키·PINE slot29107·상태 적재0/RAM 개입0이며
Neo title/game selection의 flags0100·marker9를 관측했다. 실제 실행 진척은
[checkpoint](../work/translation-resume-20261203-07/checkpoint.json) 및 새 `observations/24-*` 이후를 확인한다.
아직 Neo 본문/EOF/다음 전투 합격이나 해당 PID 종료를 선언하지 않는다.

`body-route-closure/`는 나머지 Story76·ending58·invitation1의 Neo135 tuple과 main32 ending
marker13/slot3/provider0 58개를 원본 creator·inline index·cache·consumer로 연결 중이다.
기존 main Story marker12는 378 baseline과 중복 등록하지 않고 source 근거를 보강한다.
원본 분기는 exact word0100보다 bit0100을 검사하므로 기존 Neo FFFF/0100 predicate와
mask0100/expected0100 후보를 구분해 봉인 중이다. 실제 도달성을 새로 주장하지 않는다.

추가193개가 모두 채택되면 등록1048개다. `integration-audit/allocation-followup/`의 후보는
metadata42KiB·SK code2KiB이며 나머지 VA/end·예약/heap을 유지한다. 실제 serializer의 정렬을
적용하면 combined 41,696B·여유1,312B로 예상된다. count-only 공간 proof를 source tuple의
채택이나 actual 제품 빌드로 오인하지 않는다.

새 [BG0D probe](../work/translation-resume-20261203-07/native-marker13-proof/probe-02/probe.json)는
원본 BG0D/marker13의 table1=0·선택 tile1024B zero·ISO/UDF bytes를 확인했다. 첫 uppercase
UDF 경로 실패는 failure-01에 보존했다. 별도
[actual native producer host](../work/translation-resume-20261203-06/lifecycle-host/native-marker13-01/report.json)의
8사례·118,952 instructions도 PASS다. 현재 v10 native build gate는 BG09/BG0C/NEW_MESS만
검증하므로 BG0D와 ending marker13은 새 통합 gate·등록·빌드·runtime가 필요하다.

## 후속과 완료 조건

- 대표만 현재 Neo PID에 입력·관찰·캡처·종료를 수행하고 포커스 이력을 확정한다.
- `runtime_gs_review_07`: current main32/SK GS 봉인, 이후 새 `root07/neo-gs-review/`의 provider2 oracle.
- `transition_reason10_source_07`: 전체135 source 및 main32 ending58·mode predicate의 원본 byte witness와 후보 봉인.
- `metadata_gap_allocation_07`: 기존 예약의42KiB/2KiB count-only proof, 이후 actual tuple/새 generator 연결 검증.
- 대표는 봉인된 source 클래스·공간·native BG0D 전제를 새 원본 기반 누적 빌드에 반영하고
  독립 Expected Write·ELF/ISO·host·새 숨긴 runtime를 검증한다.
- 전체 오프라인 그래픽 분모·공유 소비 경계, Story/엔딩·정상4승·전체 가독성·최종 번역/서체의
  사람 승인·배포 검증은 남아 있다. 완료하지 않은 범위를 성공한 표본으로 대신하지 않는다.
