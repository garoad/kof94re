# Story0 두 페이지·원본 폰트 소비 인계 — 2026-11-25

원본 `story.ja.000 / dlg.004cf4c0`의 두 페이지, 입력 없는 FFFE clear/reset/resume와 NEW_MESS 글리프 소비를 진단 경로로 확인했다. 온라인 제외·영어/Roman 이름 보존은 유지한다. 한글 번역·폰트 수정·ISO 빌드는 0이며 정상 네 팀 승리, 전체 오프라인 한글화와 배포는 완료하지 않았다.

최종 결과는 `work/story-entry-20261125-160420/integration/stage-result.json`, 통합 검증은 같은 폴더의 `verification.json`을 따른다. [직전 봉인](session-handoff-2026-11-25-offline-story.md)의 정적 페이지 계약·원본 SKILL LIST 증거는 수정하지 않았으며 489개 재검사가 통과했다.

## 실제로 확인한 소비

중간 스토리 생성의 `0x35ec40 → 0x1f6d20`은 텍스트 객체 `0x54bf60`과 plane0 `0x82b3f0`를 만든다. 승리대사 때 사용한 객체 `0x54c260` / plane3는 이 장면에서 별도 그림 job `0x35bfe0`다. 이전 조건부 관찰을 중간 스토리에 고정해 적용하면 텍스트를 놓친다.

run04의 페이지1 마지막 포인터 `0x4cf500` / 28셀, FFFE 뒤 첫 commit `0x4cf504` / 빈 plane4096바이트 / 커서 `(192,22)`, 페이지2 끝 `0x4cf552` / 35셀, FFFF 뒤 job `0x35c450`을 연속 관측했다. 페이지 사이 게임 버튼 입력은 없고 기능키 F7/F1로만 pause·저장·resume했다. 원본의 65 parser 호출 정적 계약은 유지하며 정확한 실행 PC·호출 주기·프레임 수는 실측하지 않았다. pause가 더한 벽시계 시간을 정상 재생 시간으로 쓰지 않는다.

각 저장 상태의 NEW_MESS 전체 524,288바이트가 EE `0x82f440`에서 원본 SHA-256 `1d95829920df24e68392df948671d4dea58365dbd6c1312575bfed88fab34c41`과 일치한다. 이 장면의 marker는12다. `0x210c48`의 BEQ는 `PC+4+(0x1e<<2)=0x210cc4`로 가며 plane0·mode0에서 `0x210ccc → 0x2110c0`을 선택한다. marker99 고정이나 marker13의 다른 분기를 적용하지 않는다. GS ordered pixels는 페이지1 28/28, 전환 저장4/4, 페이지2 35/35, 종료35/35가 원본 글리프와 일치한다. [새 프로파일](../work/story-entry-20261125-160420/font-analysis/runtime-followup/dispatch-profile.json)과 [폰트 감사](../work/story-entry-20261125-160420/font-analysis/runtime-followup/report.md)를 따른다.

캡처09의 trigger는 `0x4cf504`이지만 pause가 적용된 저장 상태는 `0x4cf50c` / 4글리프다. 빈 plane은 trigger 당시 읽은 독립 바이너리로 증명하고 저장 화면의 부분 표시와 구분한다. 10과11은 PNG SHA까지 같으며 완성 페이지2가 유지된다. 화면만으로 FFFF 실행을 판단하지 않는다.

독립 이미지 판독은 18/20첨부 안에서 끝냈다. 원문 두 페이지의 28/35글자와 지워진 이전 문장을 확인했고 [전사](../work/story-entry-20261125-160420/image-review/batch-a/story0-independent-transcription.json)에 저장했다. 대표 에이전트 이미지 첨부는0이다.

## 진단 진입과 재현

원본38 SKILL LIST 상태에서 시작했다. 실제 전투 객체는 P1 `0x557a30`, P2 `0x557c50`이며 결과 전역 `0x549500/0x549508`는 전투 중0이므로 직접 player주소로 해석하지 않는다. 적 HP1·정상 타격으로 Chang KO를 관측했고, 이후 원본 TIME UP 경로를 사용했다. P1 회복은 원래207/207 범위만 썼다. 최종 전투의 실제 HUD는 **CLARK vs CHOI BOUNGE**이며 Ralf가 유지됐다고 기록하지 않는다.

선행 완료 팀 mask만 `0→0x0e`로 합성했다. 현재 팀 완료가 원래 경로에서 `0x1e`로 갱신되고 story player `0x557a30`·team0·story index0·owner 원문 포인터가 이어졌다. 직접 함수 호출·job·selector·gate·좌표·AI 쓰기는0이다. 선행 세 팀을 정상으로 이긴 증거는 없다. [진입 계약](../work/story-entry-20261125-160420/entry-analysis/report.md) 255검사와 [TIME UP 계약](../work/story-entry-20261125-160420/entry-analysis-followup/report.md) 401검사가 통과했다.

재현용 상태는 원본 Clark/Choi 전투 캡처에 enemy HP61→1, BCD timer55→1 두 쓰기만 적용한다. subcounter·divisor·원본 terminal/HP comparison caller는 유지한다. 다른 ZIP15멤버는 같고 EE 차이는2바이트다. 고정 ZIP metadata로 다시 생성한 파일도 바이트 단위로 같다(SHA `5f05e1f9766b7df4ae4fe67aa10112aa72e4f900fa9e946a4fc4fcf455fa9d53`). source capture ancestry10에 준비 쓰기2를 더한 run04의 ancestry는12회 개입·4회 적재다.

아직 없는 새 경로를 사용해 다음과 같이 재생한다. 원본을 새로 부팅한 결과가 아니라 명시된 진단 상태 재생이다.

```sh
.venv/bin/python -B work/story-entry-20261125-160420/runtime-control/prepare_story_replay.py \
  --capture work/story-entry-20261125-160420/runtime/original-resume-03/captures/03-current-round-ready \
  --out work/NEW-REPLAY/prepared
.venv/bin/python -B work/story-entry-20261125-160420/runtime-control/launch_observed_v2.py \
  --run-dir work/NEW-REPLAY/runtime \
  --statefile work/NEW-REPLAY/prepared/state.p2s --slot NEW-UNUSED-SLOT
```

새 runtime에 준비 폴더의 `lineage.json`을 `loaded-state-lineage.json`으로 복사하며 `new_run`을 실제 새 runtime 경로로 기록한다. `initial-pause-review.json`에 실제 PINE status1을 기록한다. `watch_story_owner0.py RUN --out NEW-TRACE --seconds 60 --resume`으로 원래 두 페이지를 수집한다. 해당 run의 `pcsx2-background input PID ...`만 쓰며 capture는 저장 상태 Screenshot.png를 읽는다. 종료와 focus-event 감사까지 수행한다.

## 실행 실패와 현재 상태

새 격리 실행4회·캡처18·PID 입력70배치, fresh boot0, local statefile load4다. 적용한 진단 쓰기는 live10회+준비 상태4회이며 마지막 상태 ancestry12와 총 시도14회를 구분한다. 재현 비교용 사본의 쓰기를 적용한 런타임 개입으로 추가하지 않는다.

run01/02는 감시기와 후속 단발 읽기가 동시에 PINE에 연결해 timeout 후 SIGPIPE13으로 종료됐다. run02 읽기 stream의 종료 레코드 누락은 실패로 보존한다. 정확한 SIGPIPE writer는 미확정이다. 2.8.2 원본 소스가 macOS SO_NOSIGPIPE 설정을 시도한다는 반대 근거도 유지한다. 새 `observe_v3.py`부터 파일 잠금으로 연결을 직렬화했고 동시 읽기 두 개가 timeout 없이 순차 종료됐다. 기존 도우미는 덮어쓰지 않았다.

새 launcher는 canonical `tools/pcsx2_runtime_background.py`를 사용하면서 격리 PINE과 UI StartPaused=true만 추가한다. 실제 paused1을 확인해 적재 중 게임 진행을 막았다. run03/04는 정상 SIGTERM·exit0으로 종료됐고 모든 소유 PID가 없다. 전체 focus 표본34,865에서 침범0, hide 반환 실패36은 보존한다. 연속 숨김 인증이나 전역 입력기 불변을 주장하지 않는다. 앱 활성화·IME 전환·다른 세션 소켓 삭제는0이다.

## 남은 일

NEW_MESS와 별도 SK_PV 공급원의 실제 오프라인 소비군·원문 글리프 수요를 연결하고, 한국어 초안의 한글 수요와 보호해야 할 기존 글리프를 계량한다. 이 수요를 근거로 본체 폰트 재할당/표현 방식을 설계한다. 기존 삽입 정책의 FFFE 금지는 아직 변경하지 않았으므로, 원문 제어토큰·페이지 예산을 이번 소비 계약에 연결해 제품 입력 정책을 검증해야 한다. 전체 오프라인 번역 분모·본체 전체 한글 수요는 null, 검증된 재할당 셀은0이다. source index1776/온라인495제외/잠정 잔여1281과 기존 SKILL LIST 증거는 유지한다. 정상 네 팀 승리·전체 정상 플레이·한글 제품·배포는 별도 미완료다.
