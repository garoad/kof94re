# 2026-12-03 대사 완료·native 복귀와 destructive clear 수명 통합

[이전 native 전환 인계](session-handoff-2026-12-03-native-transition.md)의 v9 실행을 이어서
검증했다. 대표 작업 폴더는 `work/translation-resume-20261203-06/`다. 기존 원문·초안·도우미·
실패·빌드·인계 문서는 보존하고 새 폴더에 수리와 검증을 추가한다.

## 현재 기준과 완료한 v9 검증

오프라인 일본어 텍스트·이미지가 대상이며 온라인·영상은 제외한다. 영어·Roman 이름과
본문378개·기술표324필드의 동결 문구를 유지한다. 입력은
`needs_review / development-poc-only / distribution_eligible=false`다.

v9 ELF SHA-256는 `b604e620087a07c32ccd6831cb9489581ae84b4c25bee850ac1bc0bcbba6aac9`,
ISO는 `cbc8e44d261ae4c64969e0d69e4baf91e11c5377ccc1fe632e59ddfaf718aaaf`다.
새 부팅을 계속 사용했고 저장 상태 적재·RAM 개입은 모두0이다.

- `dlg.004a5fe0`/owner54C260/slot3/marker99/provider0/epoch3의 완료 한글18셀을 확인했다.
  [독립 EOF 보고서](../work/translation-resume-20261203-05/runtime-gs-review/body-eof-01/report.json)의
  GS18×1024=18432 indices는 전부 exact다.
- [07-ffff-persistent](../work/translation-resume-20261203-05/runtime-boot-01/captures/07-ffff-persistent/)
  에서 같은 source·epoch3·FFFF와 selectorFFFFFFFF의 지속 표시를 확인했다. 06과 화면 바이트가 같다.
- [08-native-continue](../work/translation-resume-20261203-05/runtime-boot-01/captures/08-native-continue/)
  의 실제 화면은 **GAME OVER**다. 감시 파일의 `native-CONTINUE-entry`는 job218270/marker14의
  native 진입 관측이며, CONTINUE 글자·카운트다운·선택 완료를 뜻하지 않는다. slot0의 tuple은
  source0/registration0/providerFFFFFFFF/epoch0이며 native byte tile 전체4096B가 재구성된다.
  현재 lookup의 fallback과 raw bit15 개수는 이전 v8 실패 프레임과 달라 별도 증거로 남긴다.
- [17 복귀 감시](../work/translation-resume-20261203-05/runtime-boot-01/17-native-return-observation.jsonl)
  와 [18 메뉴 복귀](../work/translation-resume-20261203-05/runtime-boot-01/18-main-menu-return-observation.jsonl)
  에서 native 전환→attract→Start→메인 메뉴job277260을 확인했다. body/SK reject는 모두0이다.
- 정상 팀 재선택·대전 뒤 [12-post-body-skill](../work/translation-resume-20261203-05/runtime-boot-01/captures/12-post-body-skill/)
  의 기술표7페이지를 확인했다. 실제 source171FD40/`skill.stream.00000900`는 하이데른 기술표다.
  request/selection0을 전역 캐릭터 ID나 Kyo로 해석하지 않는다. 이전 Clark 스트림과 합해
  실제 물리 스트림은2/26이며, 전체 상주·원본SKILL/SK_PV·7훅·GS 페이지·heap 검토는 진행 보고서에 연결한다.
- 새 경로 도우미가 TEAM PLAY의 flags bit1을 native pause 상태로 오인해 한 차례 진입 감시를
  놓쳤다. [도우미 실패 기록](../work/translation-resume-20261203-06/skill-navigation-failed-observer.json)
  에 원본 도우미와 경로 로그를 보존했다. 이후 실제 전투에서 Start 메뉴를 화면으로 확인하고
  Down/Circle로 기술표를 열었다. 이 감시 실패를 게임 수리 실패나 합격으로 세지 않는다.
- PID36400/감독36320은 종료했다. 종료0, 포커스 관측52321회·침범0, hide 실패9회다.
  [종료 기록](../work/translation-resume-20261203-05/runtime-boot-01/shutdown-review.json)을 따른다.

v9 독립 호스트의 [최종 회귀](../work/translation-resume-20261203-05/reason10-host/candidate-validation-01/full-regression/report.json)
는69사례 PASS이며 변경된612 dispatcher와 SK26×7페이지를 실행했다. 이전 v8의 원본 실패
상태와 최초 잘못된 분기는 보존한다. 새 runtime 보고서의 최종 봉인과 통합 해시는 후속에 확정한다.

## 새 수명 문제와 통합 중인 v10

[정적 clear 감사](../work/translation-resume-20261203-05/lifecycle-clear-contract/report.md)는 active
attachment가 native clear/refill이나 global clear를 지나도 과거 C0 때문에 유지될 수 있는
조건부 반례를 보존한다. 실제 v9 active native clear를 관측했다는 주장은 하지 않는다.
단순히 이후 plane의 bit15를 검사해서는 물리 clear의 발생 시점을 알 수 없다.

새 `work/translation-resume-20261203-06/lifecycle-repair/`에서 2150C8·213DC4·214DA0·native
caller21EDC8의 pre-call hook을 구현하고 있다. 원래 JAL delay·RA와 원 callee로의 tail jump를
유지하며 해당 controller를 물리 clear 전에 retire한다. FFFE의 공유 owner-clear와 FFFF/no-clear는
원본 경로로 남긴다. 실제 R5900의 low64 복원·upper64 불변·원 memset 결과를 함께 검증한다.
현재 조립 후보6980B는 기존 code8192B 안에 들어가지만 독립 회귀·새 ELF/ISO·runtime는 아직 미완료다.

[새 공간 proof](../work/translation-resume-20261203-05/allocation-extended-metadata/validation-01/report.md)
는 기존598016B PT_LOAD 안에서 metadata40960B와 SK code1DF7000을 배치한다. 추가 RAM 예약과
heap 손실은0이다. 등록855개/controller2의 combined metadata35552B는 여유5408B를 남긴다.
루트 `allocation-extended-metadata/`의 첫 attempt는 실패를 보존한 unsealed 결과이므로
**validation-01만** 최종 배치 근거로 사용한다. 기존 contract의 BSS explicit-protected 열거
한계 때문에 pinned core composer의 실제 BSS writer 거부와 전체 원본 보존 검사를 유지한다.

새 [등록 입력477개](../work/translation-resume-20261203-06/registration-class-inputs.json)는
기존 승리main32 234개·Neo flags0100 승리provider2 234개·count4 Story provider2 9개다.
원래378개와 합해855개이며 각 witness 해시와 tuple을 대조했다. Neo243개는 조건부 정적
클래스이고 현재 빌드의 실제 도달성·한글 출력 합격을 뜻하지 않는다.

## 진행 담당과 다음 작업

- 대표: 새 `integrate_multiprovider_v5.py`/`build_multiprovider_v2.py`에서 설치11곳의 J/JAL·
  원 delay·재조립 SK·combined metadata·완전 Expected Write·독립 원본 합성·ISO 재추출을 검증한다.
- `lifecycle-repair/`: clear 훅·폭·native callee 결과·기존 mapper/render/dispatcher 보존 후보를 봉인한다.
- `native-managed-contract/`: allocator/producer의 실제 초기화와 rebind bit15 검사의 전제를 감사한다.
  retirement만으로 native→managed producer 문제를 해결했다고 선언하지 않는다.
- 기존 `runtime-gs-review/`: v9 EOF·지속 표시·native GAME OVER·메인 메뉴·본문 이후 기술표의
  독립 보고서와 작은 크롭 판독을 봉인한다. 미확정 가독성과 최초 잘못된 라벨은 보존한다.
- 대표만 새 PCSX2 실행을 숨긴 백그라운드 방식으로 순차 수행한다. 새 work 폴더·PID 전용
  기능키 입력·저장 상태 Screenshot 캡처·종료 후 포커스 이력을 기록한다.

새 빌드에서 native clear/rebind·same-source FFFE·FFFF·Neo16 승리와 다음 대전·기술표를
검증한 뒤 정상4승·Story/엔딩·추가 본문 소비·그래픽의 오프라인 분모를 이어간다.
전체 문구·서체의 사람 승인, 가독성, 전체 경로와 배포 합격은 남아 있다.
