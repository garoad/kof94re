# 오프라인 원본 스토리·기술표 검증 인계 — 2026-11-25

온라인 제외 결정은 유지한다. 이번 단계는 원본 코드의 페이지 계약과 정상 오프라인 화면을 기록했으며, 한글 번역·ISO를 만들거나 제품 완성을 선언하지 않았다. 현재 결과는 [work/offline-story-20261125-133803/integration/stage-result.json](../work/offline-story-20261125-133803/integration/stage-result.json), 최종 증거 목록은 [checkpoint](../work/offline-story-20261125-133803/integration/checkpoint.json)이다.

## 확인한 결과

story.ja.000/dlg.004cf4c0 원문148바이트는 페이지1 글리프28개, FFFE[64,66), 페이지2 글리프35개, FFFF[146,148)이다. 경계는 버튼 대기가 아니라 65 parser 호출 뒤 자동 clear/reset/resume다. wrapper/parser 0x24e870/0x24e4a0, clear 0x24e6a8→0x1f6b00→0x215380, owner 35c5d0→35c4f0→35c450, plane3 dispatch 0x210b90의 정적 계약을 원본과 재생성 결과로 검증했다. [계약](../work/offline-story-20261125-133803/page-contract/report.md)을 따른다. 실제 호출 주기·두 페이지 화면은 미검증이다.

정상 TEAM PLAY flags1에서 완료 팀 mask는0으로 시작하고 서로 다른 팀4승 뒤 중간 스토리에 진입한다. team0는 HEIDERN/RALF/CLARK이며 일본 팀은 team2다. [정상 경로](../work/offline-story-20261125-133803/normal-route-final/report.md)는 이 정적 범위를 확정했으며 정상4승이나 caller 실행 trace를 증명하지 않는다.

원본 새 부팅1에서 캡처38개·PID 입력181배치를 기록했다. 상태 적재/RAM 개입/새 번역/새 ISO는 모두0이다. CPU LEVEL4→1은 정상 게임 옵션 조작이다. 국가 선택에서 Japan 기본 커서를 Left1로 Ikari로 옮겼고 BRAZIL vs KOREA 출전순서, □Heidern 첫선택→△Ralf 두번째를 확인했다. 실제 HUD는 Heidern vs Chang, 이후 Ralf vs Chang이다. Heidern의 패배 redX1을 확인했으며 플레이어 팀 승리·승리대사·story0는 관측하지 못했다. 전투 입력 후보와 실패 결과를 보존한다.

Ralf 전투의 짧은 Start120ms로 pause menu를 열고 Down1→SKILL LIST→○로 일본어 기술표를 확인했다. 投げ技/必殺技/超必殺技, 기술5개·입력 설명을 [독립 원본 크롭](../work/offline-story-20261125-133803/image-review4/capture38-transcription.md)으로 판독했다. 高角度咽輪落とし와 近離距는 기존 원문 전사와 일치한다. 원문/번역 수정은0이다.

기술표는 NEW_MESS가 아닌 SKILL.DAT/SK_PV.DAT 경로다. 원본 전체26284/229376바이트가 캡처38 EE의 0x171f440/0x16e7440에서 각각 한 번 일치했고 소비 코드5범위도 원본과 일치했다. [별도 감사21개](../work/offline-story-20261125-133803/runtime-review/resume-01/skill-38-audit.json)가 통과했다. 이 근거는 정확한 현 selector·CPU 명령 trace·GS palette/upload·전체26스트림과 story0의 99번 atlas 소비를 확정하지 않는다.

## 중단·재개와 최종 검증

최초 재개 위치는 캡처28 RE-BOUT 로고/로딩이다. 당시 전투 입력은 미실행이었다. 원문 경로 및 이미지 작업의 이전 rate-limit, 보조 static-country 작업의 agent thread limit, 최종 provenance 에이전트의 gpt-6.1-sol eastus2 token rate limit를 구분해 보존했다. 전체 대화를 복제하지 않은 작은 image-review4 세션(전체10+크롭4=14첨부)과 저장 감사 도구로 이어갔다. 대표 에이전트의 추가 이미지 첨부는0이며 과거 누적19장이다.

runtime 최종 감사216개가 통과했다. 최종 감사1차 실패는 새 종료 기록을 input으로 판정한 분류 문제다. 실패 보고/기존 helper는 보존하고 root-final 새 사본에서 종료 notice·시간순서·양 PID 부재를 검증해 수정했다. 이전 임의30초 창과 입력전 레코드 시각 오판, 직접 player주소/null pointer 오판도 삭제하지 않았으며 후자의 팀 필드 채택은0이다. [최종 보고](../work/offline-story-20261125-133803/runtime-review/root-final/final-02.json)와 [사본 기원](../work/offline-story-20261125-133803/runtime-review/root-final/copy-origin.json)을 따른다.

PCSX2 PID74962와 감독74926을 정상 종료했고 unified exec52040 완료와 양 PID 부재를 확인했다. 포커스137184표본에서 PCSX2 침범0, 모든181입력 guard는 hidden/inactive였다. hide() 실패11회(초기9 포함)와 사용자의 foreground/input-source 관측 변화는 보존한다. 전 구간 연속 숨김을 인증한 결과가 아니다. PINE은 비활성이며 다른 세션 소켓을 삭제하지 않았다. 캡처05는 화면 판독 미완료지만 모든38저장 상태의 CRC/PNG/원본 바이트를 감사했다.

## 남은 작업과 재개

원본 story.ja.000의 두 페이지·FFFE 자동 clear/reset/resume·NEW_MESS 99번 decoded atlas 소비를 확인할 재현 가능한 진입 경로를 확정한다. Ikari 정상 4개 팀 승리 경로와, 진입 조건을 검증한 별도 진단 경로의 증거 범위·비용을 비교하고 동일한 실패 전투 입력은 반복하지 않는다. SKILL LIST의 SK_PV 자원은 별도로 유지한다. 본체 한글 수요·공급 설계는 이 소비 근거에 묶어 진행한다.

원문1776개/11조사군, 온라인495제외·잠정1281을 유지하고 최종 오프라인 분모는null이다. 대사378참조·기술표324필드는 기존 유한 원문 수치다. 본체 한글 전체 수요null·검증된 재할당 셀0, 번역·삽입·정상 전체 플레이·제품/배포는 미완료다. 이전 브라우저 초안/ISO/도우미/봉인은 역사로 보존한다.

기존 원본 실행은 종료됐다. 새 실행은 tools/pcsx2_runtime_background.py와 새 work 폴더를 사용한다. 저장 상태를 재사용하면 load 이력을 기록하고 새 부팅·정상4승과 구분한다. 입력은 해당 PID만, 기능키/방향키를 사용하며 앱 활성화·전역 입력기 전환은 하지 않는다. 원본 증거와 이전 helper를 덮어쓰지 않는다. 자세한 규칙은 [AGENTS.md](../AGENTS.md), [background 사용법](pcsx2-background.md)이다.

통합 증거를 다시 검사할 때는 새 출력 경로를 지정한다.

```sh
.venv/bin/python -B work/offline-story-20261125-133803/integration/verify_integration.py --report work/offline-story-recheck-NEW/verification.json
```
