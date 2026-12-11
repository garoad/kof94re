# 2026-12-03 다중 글꼴 실행과 지속 plane 수명 인계

이 문서는 [이전 번역·실행 인계](session-handoff-2026-12-03-translation-runtime.md) 이후의
실제 실행과 새 오류를 기록한다. 새 대표 작업 폴더는
`work/translation-resume-20261203-04/`이다. 기존 문서·도우미·실패 증거는 보존한다.

## 현재 기준과 완료되지 않은 것

- 본문378·기술표324필드의 동결 초안은 그대로다. 원문·제어 토큰·문구 변경0,
  사람의 최종 번역·서체 승인과 배포 자격은 미완료다.
- 새 시험 기준은 `work/translation-resume-20261203-03/build-development-01/`의
  ELF `5f998e8fde2bc5af96ae957fe15bc61f9ae9f19649ce7620c970cf7403c2faee`,
  ISO `14f1c172ec47e8abb22f249f06bc76fcbacd2aa2a30c67370f7400ca41e7a70c`다.
- 실제 승리 source234개의 조건부 클래스는 owner54C260/slot3/marker99/selector0/main32다.
  mode 무제약 v6는 기존 mode1 조립본과 코드·SK·은행이 같고 등록의 mode 필드702B만 다르다.
  최종03 delta33검사와 기존 최종02의 재사용 가능한42검사, 빌드 ELF 바인딩을 연결했다.
  폐기된 mode1 전용 거부1검사를 최종03의 요구로 세지 않는다.
- source378의 실제 owner 전체, alternate32·BG09 16의 실제 추가 등록,
  Story0 두 페이지·정상4승·전체 장면·가독성·그래픽 소비 분모는 남아 있다.

[최종03 독립 검증](../work/translation-resume-20261203-03/multiprovider-validation/handoff-final03-2026-12-03.md)
· [증거 해시](../work/translation-resume-20261203-03/multiprovider-validation/final03-validation-hashes.json)

## 첫 새 부팅에서 확인한 표시와 새 실패

`runtime-boot-01`은 정상 입력의 새 부팅이며 저장 상태 적재0·RAM 개입0이다.
CPU 승리 `dlg.004a5b00 / victory.ja.064`에서 “평화로운 세상이 최고다!”가 표시됐다.
한글10+별도 느낌표1의11개 관리 셀이 main32에서 공급된 뒤 reason14로 중단했다.
이 표시를 정상 복귀나 전체 승리234개 합격으로 세지 않는다.

- 실제 source 범위 `[0x1E5C0F0, 0x1E5C10C)`, C0=`end-2`의FFFF,
  owner54C260/slot3/marker99, selectorFFFFFFFF, FB4=54D8B0다.
- controller는 같은 source/registration/provider0/epoch1을 유지하고
  plane82E3F0에 관리11셀이 남아 있었다.
- 원본1EA3C0은 완료 뒤 selector를-1로 바꾸면서 plane을 비우지 않는다.
  원본210BE8의 selector=-1/slot3 분기는 여전히2110C0을 호출한다.
  기존 훅은 현재 parser 등록을 다시 찾다가 이를 미지원 native plane으로 오인했다.
- 원래 main32는 plane의 셀 ID를 읽으며 글리프 공급에서 현재 C0/selector/FB4를 읽지 않는다.
  기존 호스트 FFFF fixture는 selector0·원래 FB4를 유지해 실제 완료 전환을 놓쳤다.
- 후기 실패 저장 상태의 전체 상주598016B·padding·7hook은 일치한다. 스크린샷은 읽히지만
  GS11셀은 현재 oracle과 불일치여서 픽셀 exact 합격으로 세지 않는다. 원래 packet의
  TBP0 시작3480은 별도 소스·RAM packet 근거로 확인했다.

[실패 저장 상태](../work/translation-resume-20261203-04/runtime-boot-01/captures/06-victory-full/state.p2s)
· [실제 관측](../work/translation-resume-20261203-04/runtime-boot-01/09-victory-full-observation.jsonl)
· [실패 호스트 재현](../work/translation-resume-20261203-04/lifetime-host/investigation-01/report.json)
· [지속 plane 계약 감사](../work/translation-resume-20261203-04/lifetime-host/cached-plane-audit-01/report.json)

`05-pause-menu`라는 캡처 이름은 일시정지 진입 시도에서 나온 이름이며 실제 화면은 승리다.
대표의 초기 CPU US 그림 분류는 잘못이었다. 그림에는 Terry/Andy/Joe가 있고,
확정 source ID와 원문을 기준으로 기록한다. `04-skill-entry`도 기술표 합격이 아닌 진입
시도 당시 대전 화면이다. 원시 캡처 이름과 최초 판독을 덮어쓰지 않았다.

## 같은 ISO의 기술표 퇴출·재진입

`runtime-boot-02`는 같은 ISO의 별도 새 부팅, 상태 적재0·RAM 개입0이다.
정상 최초 피격을 읽기 전용으로 관찰한 뒤 해당 PID에 Start/Down/Circle을 보내 기술표에
진입했다. 활성 Ralf character1/selector0의 원본17200D6→관리1E625C0 스트림을 확인했다.

- entry·reentry 각각 GS7페이지/458752 indices가 전부 exact, 합917504다.
- 전체 상주·padding·7hook·원본 SKILL/SK_PV·26정적 바인딩·힙·두 거부0을 확인했다.
- exit는 request=-1/callback277910이며 selection1은 남는다. 활성 판정을 selection만으로
  하지 않는다. 퇴출 GS 재사용은 실패나 활성 페이지 합격으로 세지 않았다.
- entry와 reentry 스크린샷은 byte 동일이다. 관측 물리 스트림은1/26이다.
- 가독성 검토에서 “목떨구기”의 떨/덜 혼동을 보존했다. 정확한 글리프 공급·문구 일치와
  사람의 가독성 승인을 분리하며 조용히 다른 문구로 치환하지 않는다.

[기술표 독립 검사](../work/translation-resume-20261203-04/gs-independent/skill-cycle-01/report.json)
· [진입](../work/translation-resume-20261203-04/runtime-boot-02/captures/01-command-list/)
· [퇴출](../work/translation-resume-20261203-04/runtime-boot-02/captures/02-command-exit/)
· [재진입](../work/translation-resume-20261203-04/runtime-boot-02/captures/03-command-reentry/)

## 백그라운드 종료와 관찰 한계

| 실행 | PID | 종료 | 포커스 관측 | 침범 | hide 실패 |
| --- | ---: | ---: | ---: | ---: | ---: |
| runtime-boot-01 |23971|0|6075|0|9|
| runtime-boot-02 |24829|0|17546|0|9|

두 격리 프로세스는 모두 종료했다. 앱 활성화·전역 입력기 전환 API를 호출하지 않았다.
사용자가 활성 앱·입력기를 바꿀 수 있으며 최종 foreground 관측을 실행 기록에 보존했다.
두 실행은 정상 패배/기술표 경로이며 정상4승이나 저장 상태 재사용 경로가 아니다.

## 수리 후보와 바로 다음 작업

새 [v7 backend](../work/translation-resume-20261203-04/lifetime-repair/build_multi_provider_v7.py)는
mapper의 source/FB4 검증을 보존하고 renderer를 attached source/registration/provider/owner/
plane에 연결한다. dispatcher는 C0 변경만으로 새 source를 붙이지 않고 실제 원본 분기가
같은 provider를 선택하는지 검사한다. FFFE에서 같은 source의 clear는 epoch를 유지하며,
다른 source의 attach는 mapper가 관리 태그 없는 plane에서만 수행한다.

owner0/1/2 selector=-1의265560은 별도 UI 소비자로 조사 중이므로 main32로 alias하지 않았다.
marker12는slot0만main32, marker13은slot3만main32라는 원래 선택표도 보존한다.

- [완전 Expected Write 계획](../work/translation-resume-20261203-04/plan-owned-01/checkpoint.json)은
  정적 PASS이며 예상 ELF는 `2e1e11c26619fdd5593d27f8b474feb46c9500b1f1fbbef989a79e7b1721a11c`다.
  새 실행 합격이나 배포 자격은 아직 부여하지 않았다.
- 독립 host에서 실제14/3 실패, 지속 셀과 parser 변경, 안전한 provider 선택,
  cache 포인터/owner/slot/plane/provider 손상,576×3공급,FFFE,mapper rebind,SK26,
  native CONTINUE와scalar ABI를 검사한다.
- 검사 뒤 원본 기반 새 ISO를 만들고 새 숨긴 부팅으로 문장 출력·FFFF 후 지속 표시·
  정상 게임 복귀와 기술표를 확인한다. 이전 실패 상태를 재배치/변경 ISO에 그대로 적재하지 않는다.
- BG09 source 연결과 그래픽 DAT339/GRC1/저장 제목1의 실제 소비 경계는 별도 미완료다.
  과거 [오프라인 저장 조사](../work/translation-resume-20261203-03/offline-graphics-consumer/report.md)를
  전체 그래픽 귀속이나 번역 분모 확정으로 승격하지 않는다.
