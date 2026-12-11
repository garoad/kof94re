# 2026-12-03 본문·기술표 번역 통합과 실행 검증 인계

이 문서는 12월 2일 설정 변경 뒤 수행한 번역·정적 빌드·첫 실행 결과를 연결한다.
기존 인계·원본·실패 증거는 보존한다. 후속 작업은 새
`work/translation-resume-20261203-03/`에서 진행하며, 진행 중인 별도 담당 폴더는 아래와 같다.

## 목표와 범위

- 일본판 PS2 KOF ’94 Re-Bout / SLPS-25448의 오프라인 일본어 텍스트·이미지를 한글화한다.
- 온라인과 영상은 기존 사용자 결정으로 제외하고, 영어·Roman 이름은 보존한다.
- 본문378·기술표324는 현재 확인된 구조화 텍스트 분모다. 미귀속 그래픽·공유 소비 경계가
  남아 있어 전체 오프라인 번역 분모는 계속 미확정이다.
- 초안·개발 빌드와 배포 가능한 완성품을 구분한다. 현재 입력은
  `needs_review / development-poc-only / distribution_eligible=false`다.

## 번역과 동결 입력

`work/translation-resume-20261203-01/integration-final/`에 본문378개와 기술표324필드를
ID·원문 바이트·출처별로 통합했다. 본문은 승리234·엔딩58·스토리85·초대장1이다.
누락·중복·비 NFC·보호 원문 변경 없이 동결했으며, 규칙 기반 문장 치환은0회다.
기존 개별 검토에 따른 본문2건과 기술표24건 교정을 연결했다.

- [동결 입력](../work/translation-resume-20261203-01/integration-final/freeze-manifest.json)
- [통합 검사](../work/translation-resume-20261203-01/integration-final/integration-checks.json)
- [본문 후보](../work/translation-resume-20261203-01/integration-final/body-translations.json)
- [기술표 후보](../work/translation-resume-20261203-01/integration-final/command-translations.json)
- [기술표 개별 교정·한계](../work/technical-corrected-20261201-v3/static-validation-report.md)

본문 독립 의미 검토는0–291의292개와 이전292–377의86개를 중복 없이 연결했다.
새292개 검토에서 확정된 큰 의미 오류는0이며, 승리047·194·214의 문맥을 별도로 조사했다.
194의 부자 관계와214의 오합지졸 해석은 근거가 강화됐고,047의 배우자 관계는 미확정이다.
이 조사로 동결 문구나 사람 승인 상태를 바꾸지 않았다. 기술표의 의미 불확실성19건과
기존 장음 예외46건도 보존한다.

- [본문292개 의미 검토](../work/translation-resume-20261203-02/body-semantic-review/report.md)
- [승리3건 문맥 근거](../work/translation-resume-20261203-02/victory-context/report.md)

## 공급·삽입과 정적 빌드

본문은 한글570음절과 원문 전각 기호와 구분한 ASCII6글리프, 총576개를 공급한다.
기술표는 한글259음절을 원본 SK_PV의3–5페이지에 공급하며 원본 나머지4페이지를 보존한다.
본문378개·FFFE anchor140개와 기술표26개 물리 스트림을 새 영역에 직렬화했다.
원본 일본어 leaf378개, 코드·메타데이터·은행·힙·헤더·패딩을 완전 Expected Write 계획에
등록하고, ELF와 ISO9660/UDF 양쪽 디렉터리·최종 차이를 검사했다.

- [직렬화 manifest](../work/translation-resume-20261203-01/serialization-final-01/serialization-manifest.json)
- [본문 소비·plane 경계](../work/translation-resume-20261203-01/body-consumer-audit/report.md)
- [기존 글꼴 API와 정적 공급](../work/translation-resume-20261202-05/font-implementation/API.md)
- [재도전 수정 완전 계획](../work/translation-resume-20261203-02/context-fix/final-contract-v2/README.md)
- [수정 개발 빌드](../work/translation-resume-20261203-02/build-development-01/artifact-manifest.json)

원본 ELF SHA-256은 `3ad96d47556cfb32982e7fa04413d93316133f86de402c9550a41653e9daad08`다.
첫 실행 ISO는 `1002f4435c2a8d0000b21f7d57ace27149021eefdf21f122c87d2aea54838cab`,
재도전 수정 ISO는 `3287c5127f9fcbfd24c57d9a49d77fe4e535f15da5456001ef29a8ea9f41b9d8`다.
수정 ELF는 `90a1c53df5ab61d5ffb507392cec1c9b2e0367c8124a9d27e7b9f9a19c5eb0b5`다.
정적 plane 경계378/378 합격은 실제 화면 폭·합성·가독성 합격을 대신하지 않는다.

## 실행에서 확인한 것과 실패

자동 실행은 새 폴더의 숨긴 백그라운드 방식과 PID 전용 기능키 입력으로 진행했다.
두 실행 모두 새 부팅·저장 상태 적재0·RAM 개입0이며 종료 코드0이다.

| 실행 | PID | 포커스 관측 | 포커스 침범 | hide 실패 |
| --- | ---: | ---: | ---: | ---: |
| runtime-boot-01 |13201|11166|0|15|
| runtime-boot-02 |15619|15145|0|10|

첫 실행의 Clark 기술표는 퇴출·재진입 뒤에도 GS7페이지 전체가 공급 데이터와 일치했다.
두 활성 상태의917504픽셀 인덱스가 exact이며, 한 장의 독립 판독에서 기술명·입력 기호를
읽을 수 있었다. 이는26스트림 전체·모든 음절·사람의 가독성 승인을 뜻하지 않는다.

- [Clark GS·퇴출·재진입 감사](../work/translation-resume-20261203-02/runtime-gs-audit/final/report.md)
- [첫 실행 종료](../work/translation-resume-20261203-02/runtime-boot-01/shutdown-review.json)
- [수정 실행 종료](../work/translation-resume-20261203-02/runtime-boot-02/shutdown-review.json)

첫 실행은 패배 후 원본 CONTINUE owner의 홀수 C0 job 필드를 등록 텍스트로 오인해
reason4로 멈췄다. source/provider 등록을 정렬 검사보다 먼저 찾도록 수정했다.
별도 호스트 검증에서 실제 실패 입력·복귀 ABI·576글리프·378source 경계와SK26을
검사한41사례, FB4/C0 수정의 추가14사례가 통과했다. 첫 계측 실패와Unicorn observer
오염 재현도 보존했다. 호스트 검증은 실제 R5900·GS·전체128비트 레지스터 검증과 구분한다.

- [훅 독립 검증](../work/translation-resume-20261203-02/context-fix-validation/final-summary.md)

수정 실행은 그 원본 job을 통과했으나 CPU Korea 승리 대사에서 reason6로 멈췄다.
`06-after-count.p2s`의 실제 owner는 `0x54C260`/slot3, marker99, selector0, mode1이며,
C0는 `dlg.004a63b0` 번역의 `0x1E5CA60`이다. 기존 본문 훅은 owner54BF60/marker12만
등록했으므로 이 실패는 다른 owner/글꼴 경로의 미지원이다. 같은 실패 빌드를 다시 부팅해
관측을 늘리기 전에 이 첫 미연결 경로를 연결한다.

- [실제 승리 실패 상태](../work/translation-resume-20261203-02/runtime-boot-02/captures/06-after-count-observation.json)
- [경로·주소·현재 thread 힙 근거](../work/translation-resume-20261203-02/runtime-route-plan/report.md)

현재 thread1의 실제 BIOS heap top은 `0x1EFF000`, 기존 실행 libc break는 `0x1EAD000`이고
남은 공간은335872B다. thread0의 값0을 현재 힙 상한으로 쓰지 않는다. 이 한 표본은
전체 정상 플레이의 할당 여유를 증명하지 않는다.

## 추가 폰트·그래픽과 진행 중인 담당 작업

추가 폰트 후보는 main32·alternate32·BG09 16을 다른 provider로 분리한다.
기존 v4는 합성 배치·추가 실제 등록0인 개발 후보다. NeoDGM16 후보576셀의 누락·빈 셀·
클리핑0 및 bitmap oracle 일치는 확인했지만, 과거16픽셀 가독성 미합격을 해소했다고
주장하지 않는다. 기존 후보·증거는 보존한다.

- [추가 폰트 v4 조사·호스트 검증](../work/translation-resume-20261203-01/additional-font-routes/report.md)
- `/root/additional_font_routes_03`: 새 `additional-font-routes/actual-victory-route/`에서 실제
  marker99/slot3/main32 분기와 승리234개 공유 소비 근거를 조사하고 새v5 후보를 작성한다.
- `/root/multiprovider_allocation_04`: 새
  `work/translation-resume-20261203-02/allocation-multiprovider/`에서 메타데이터32KiB·
  추가16은행72KiB를 포함한 배치, 양쪽 힙 시작·BSS·스택·loader 조건을 정적으로 검증한다.
- `/root/context_fix_validation_04`: 새
  `work/translation-resume-20261203-03/multiprovider-validation/`에서 실제 실패 입력과
  최종 multi-provider 훅을 독립 호스트 검증한다. PCSX2는 대표 에이전트만 실행한다.

대표의 통합 후보는 body code `0x1DEB000/0x2000`, metadata `0x1DED000/0x8000`,
SK code `0x1DF5000/0x1000`, SK pages `0x1DF8000/0x18000`, body32 bank
`0x1E10000/0x4B000`, streams `0x1E5B000/0x10000`, body16 bank
`0x1E6B000/0x12000`, segment end/두 힙 시작 `0x1E7D000`이다. 아직 실제 설치·실행
합격으로 승격하지 않는다. SK table/counter는 multi metadata 뒤의 명시적 별도 구간에 넣는다.

그래픽341개 출처 분류·8개 평가 표본은 별도 개발 결과다. DAT339·GRC1의 오프라인 소비
귀속과 구조 저장 제목1의 표시 경계가 남아 있으며,341을 확정 번역 분모로 더하지 않는다.

- [그래픽 출처·표본·한계](../work/translation-resume-20261203-01/graphics-translation-sample/report.md)

## 다음 작업과 완료 조건

1. 실제 승리의 첫 미지원 경로를 정적 원본 분기·실패 RAM과 연결하고, source234개가 같은
   규칙을 공유하는지 구분한다. 필요한 등록만 허용하고 관측1개를 전체234개 관측으로 쓰지 않는다.
2. 새 배치의 정적 proof를 통합하고 전체 literal·J target·SK code를 최종VA에서 재조립한다.
   코드·은행·카운터·메타데이터·패딩을 하나의 원본 기반 Expected Write 계획으로 검증한다.
3. 독립 호스트 검증 뒤 새 개발ISO를 만들고 새 숨긴 PCSX2 부팅에서 패배→CONTINUE→승리
   대사와 기술표 퇴출·재진입을 확인한다. 이후 Story0의 두 페이지·FFFE 초기화·FFFF 유지,
   추가32·BG09 16의 필요한 실제 경로·메모리 수명을 확인한다.
4. 상태 적재나HP/timer/선행팀mask 진단을 사용하면 별도 적재·개입 이력을 남기고 정상
   획득·정상4승과 구분한다. 원본·fixture 상태를 다른 재배치ISO에 그대로 적재하지 않는다.
5. 번역·서체·장면별 화면·입력·플레이 검증과 미귀속 그래픽 소비 경계를 닫은 뒤 사람의
   최종 문구·품질 판단과 배포 범위를 검토한다. 개발 산출물을 완성 패치로 배포하지 않는다.
