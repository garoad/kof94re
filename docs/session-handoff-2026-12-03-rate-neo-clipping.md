# 2026-12-03 처리량 제한 수리·v11 Neo 재진입·클리핑 조사

[이전 runtime 확장 인계](session-handoff-2026-12-03-runtime-expansion.md)를 이어받았다.
이번 대표 폴더는 `work/translation-resume-20261203-09/`다. 기존 원문·동결 번역·도우미·
빌드·실패·인계를 보존했다. 진행 중이던 v11 실행에는 새 입력·캡처를 추가하고 종료했다.

## 현재 범위와 누적 제품

오프라인 일본어 텍스트·이미지가 대상이며 온라인·영상은 제외한다. 영어와 Roman 이름을
보존한다. 본문 378개·기술표 324필드의 동결 문구는 `needs_review / development-poc-only`
상태다. 이번 문구 변경·새 제품 빌드는 0이다. 최종 오프라인 분모와 배포 적격은 미완료다.

현재 v11은 [artifact manifest](../work/translation-resume-20261203-08/build-development-01/artifact-manifest.json)의
ELF `f35c5788b39bfd0bde6a5692a69599f439f7bc09dc2f179a202f78af74e6309a`,
ISO `d26c88622e20feb467876497912af4149ba94ec0e7308fd245d57a40b3d9b80a`다.
ISO 2,719,744,000B의 원본 대비 변경은 3,106,514B다. 등록 1048·controller 2·metadata
41,696/43,008B·기존 예약 598,016B·7영역·11설치 지점이며 추가 RAM/heap 손실은 0이다.

- [독립 통합 감사](../work/translation-resume-20261203-08/integration-audit/final-01/report.json):
  1563 checks, ELF 1162 쓰기·ISO 3 쓰기, source byte·재조립 SK·ISO9660/UDF 각 483파일·
  native 4자산/16 views·BG0D 별도 LBA 637897·qualification 필수 거부 검증 PASS.
- [actual-binary host](../work/translation-resume-20261203-08/actual-host/final-01/report.json):
  10002 distinct cases·26,276,802 instructions. source 클래스·bit0100·native marker13·
  clear/EOF·SK 26×7페이지 경계를 포함한다. 실제 플레이 경로 수가 아니다.
- 기존 378 baseline owner0/marker12 등록은 378 실제 경로 증거가 아니다. Alternate32의
  actual 등록은 0이며, Neo16 조건부 378등록 중 현재 실제 관측 source는 2개다.

## 처리량 제한의 원인과 설정 수리

[최종 진단](../work/translation-resume-20261203-09/rate-diagnosis/final-01/report.json)의 실제 오류는
`gpt-6.1-sol / eastus ... exceeded token rate limit`이다. 대표 입력 약 13만, 세 담당은
15만·17만·23만 토큰으로 커졌다. 05:37–05:39 UTC에 세 담당이 같은 오류를 받고
약 0.2초–1.5초 간격으로 재시도했다. 당시 max retries는 5였다. 정확한 TPM/window·
Retry-After·캐시 산정은 확보하지 못했다.

로그의 현재 실행 context는 258,400, 자동 요약은 244,800이며 당시 둘 다 미도달이었다.
과거 900,000/200,000 저장 기록과 달리 프로젝트 설정 파일은 없었다. 두 요청값을 복구했다.
추가 `config/read`에서 프로젝트 provider table이 로드된 layer에서 빠져 실제 retry 값은
null/default로 남는 것을 확인했다. 따라서 프로젝트에 retry0을 써 두는 방식으로는
적용되지 않았다.

사용자 전역 `/Users/hmc/.codex/config.toml`의 Azure HTTP/stream retry 두 필드만 0으로
수정했다. 나머지 모든 TOML 값은 동일하다. 원본 전역 설정은 같은 개인 폴더의
`config.toml.kof94-rate-20261203.bak`에 0600으로 보존했으며 원문·자격 정보는 출력하지 않았다.
프로젝트 [설정](../.codex/config.toml)에는 사용자 요청 900000/200000을 유지한다.
[새 격리 config/read](../work/translation-resume-20261203-09/rate-diagnosis/effective-config-final.json)는
900000/200000/retry0/retry0을 검증하고 종료0했다. 열린 대표 TUI의 재로드는 미확인이다.
서버 quota나 실제 context 용량을 늘렸다는 검증은 아니다.

커진 세 담당은 확보 결과를 봉인해 종료했다. 후속 독립 조사는 좁은 새 세션으로 나누고,
네이티브 입력·페이지 캡처는 로컬 순차 orchestrator에서 처리해 경로와 핵심 수치만 반환한다.
[OpenAI 공식 rate limits](https://developers.openai.com/api/docs/guides/rate-limits)를 실제로
내려받았다. Codex 설정 문서는 learn.chatgpt.com으로 이동한 뒤 현재 회사 필터에 차단돼
열지 못했으며 그 내용을 새 근거로 채택하지 않았다.

## 실제 v11 Neo 새 부팅의 연속 경로

`work/translation-resume-20261203-08/runtime-neo-01/`의 PID59658/감독59637을 이어서 관측했다.
같은 ISO의 새 부팅이며 저장 상태 적재·RAM 개입은 모두 0이다. 다음 자료는
`work/translation-resume-20261203-09/observations/`에 있다.

1. 최초 초대장 5쪽은 이전 root08에서 custom40을 처리했다. CPU 팀 승리
   `dlg.004a5b00`/owner3/provider2의 한글 11셀 `평화로운 세상이 최고다!`를 확인했다.
   01/03 residency는 PASS이며 EOF 뒤 selector0과 source attachment가 유지된다.
   [승리 검토](../work/translation-resume-20261203-09/neo-output-review/final-01/report.json)는
   두 상태의 Screenshot이 같고 source-derived foreground 3798px/차이0임을 확인했다.
   saved GS는 10/11셀 exact·256 indices FAIL을 보존한다.
2. 04/05 native 전환에서 실제 `CONTINUE 8`과 owner3 retirement를 관측했다.
   attachments_retired는 1→2, font_reset은 6→7이다. 카운트다운을 자연 만료시켰다.
3. 06–10 재진입 초대장 watcher는 owner0/provider2/marker9/epoch2의 5쪽을 각각
   page-end에서 정지·캡처했다. 누적 custom53/59/73/88/91이며 이번 초대장 처리량은 40이다.
   이전 v10의 `dlg.004d35c0` reason6 중단을 통과했다. 현재 캡처의 서명은
   custom3(이/상/점)+native4, 총7셀이다. 옛 “마침표3셀” 표현과 혼동하지 않는다.
4. 11–15 정상 기능키로 팀/국가/순서 선택을 거쳐 다음 대전에 진입했다.
   16 residency는 PASS, 실제 main job262270·P1/P2 HP207·timer96·marker3이다.
   초대장 attachment가 retire돼 총3이며 body/SK reject는 0이다. 정상 플레이어 4승·
   엔딩이나 현재 ISO의 main32/SK 실제 소비를 주장하지 않는다.

총 캡처18·입력86배치, 두 PID 모두 종료0이다.
[종료 기록](../work/translation-resume-20261203-08/runtime-neo-01/shutdown-review.json)의
포커스 관측77,105·침범0·hide false10을 보존한다. 입력은 해당 PID의 기능키였고 앱 활성화·
전역 입력기 전환을 하지 않았다. 저장 상태는 검사할 목적으로 만들었으며 다시 적재하지 않았다.

## 새로 드러난 초대장 표시 문제

5쪽 모두 원문/동결 stream·EE 상주·controller·page plane·목적 좌표는 PASS다.
2–5쪽 foreground는 종이/봉인 도형 등의 겹침에 의한 raw FAIL214/508/240/98px를 보존한다.
Native 팔레트 intensity와 연속 animation timing은 미검증이다.

[클리핑 증거](../work/translation-resume-20261203-09/neo-output-review/clipping-evidence.json)의
3쪽 마지막 `로`는 native bbox[608,192,640,224], Screenshot bbox[608,205,640,240]다.
예상386 foreground 중196이 [624,209,638,234]에서 검게 누락되며 chromatic overlap0이다.
saved viewport/두 SCISSOR는640×448이고 그 밖 예상 ink는0이다.
[정적 후속](../work/translation-resume-20261203-09/invitation-clip-source/report.json)은
원본 source176B·geometry57 words의 원본/actual ELF/saved EE exact, 좌우16px 전체 검정,
x624 cut 예측과 실제 foreground의 차이0을 확인했다. 공식 HW renderer는 SCISSOR를
실제 target 크기와 intersect한다. 실제 draw-time target/scissor·Merge 전 출력이 없으므로
원인을 확정하지 않았으며 코드나 문구를 바꾸지 않았다.

원본 stream은 big-endian이다. 초기 little-endian probe가 FFFE를 FEFF로 읽어 한 쪽으로
집계한 실패는 보존하고 [v2 anchors](../work/translation-resume-20261203-09/observations/original-invitation-anchors-v2.json)로
5쪽·원문 hash를 확인했다. ELF header·EE logical plane의 little-endian과 구분한다.

## 소비 경계 조사와 다음 작업

- [DAT 저장 루트](../work/translation-resume-20261203-09/dat-save-routes/report.json)는
  MC02/03/04에서 오프라인 static7 ID를 추가했다. 누적33/341·미확정308/341,
  DAT만306/339 미확정이다. 직접 호출77개·미정 인수14곳 복구·명령102/분기19·
  보호22구간 검증과46파일 seal PASS다. MC05/1B/1D/1E·body-only 강조4·인증95는
  보류하며 전역 제외·runtime·제품 입력으로 전용하지 않는다.
- [GRC20 후속](../work/translation-resume-20261203-09/grc-residual/completion-01/report.json)은
  새 귀속/제외0이다. 20개는 모두 unresolved이며55불변 입력·원문/해제40·lookup20·
  57범위/3101명령·33operand PASS다. Neo의 BG0C/0D skip, BG00–07 정상 task/selector,
  BG08 특수조건·MOJI ending·MENU_S4 score/timer producer의 다음 판별점을 기록했다.
- 다음 최저비용 검증은 같은 초대장 draw의 target 폭/scale·최종 SCISSOR·Merge 전 출력,
  또는 상태 호환성을 기록한 HW/SW 비교와 주변 프레임이다. 저장 상태 비교는 적재 이력을
  기록하고 새 부팅·정상 플레이와 구분한다. 현재 관측만으로 viewport 또는 폰트를 원인으로
  확정하거나 문구를 축약하지 않는다.
- 이후 같은 누적 제품의 main32/SK 새 실행·대표 Story/ending·전체 배치/가독성·
  오프라인 소비 분모·최종 문구/서체 승인·배포 검증을 이어간다.

모든 모델 검토는 사람의 최종 승인과 별개다. 본문/기술표 동결 입력·ROM·ISO·기존 도우미·
봉인·인계를 덮어쓰지 않았다. Python 실행은 Pillow/Capstone이 있는 `.venv/bin/python`을 쓴다.
