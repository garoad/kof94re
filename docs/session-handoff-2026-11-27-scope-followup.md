# 2026-11-27 텍스트·이미지 잔여 조사 인계

현재 사용자 범위는 오프라인 일본어 텍스트와 비영상 이미지다. 온라인·영상은 제외하고 영어/Roman 이름을 보존한다. 스페인어 초대장 정책은 보류한다.

## 이번 결과

- GRC52파일 중 BG09(088), NEWSFACE(394), S2(397)의 실제 오프라인 guard·파일명·loader를 연결했다. 분류는 offline15/shared5/미귀속32다. offline은 오프라인 소비 경로가 있다는 의미이며 다른 소비자 부재나 전체 상태 완료를 뜻하지 않는다. 전체 소비·상태가 닫힌 파일은0, 잔여52다.
- NEWSFACE와 S2는 loader가 지우는 첫 word만 반영하면 원본 디코딩 결과 전체가 정상 새 부팅 오프라인 대전 RAM과 일치한다. 최종 출력의 모든 상태·팔레트·보호 영역은 별도 미완료다.
- DNAS 프로필 비교는 `Ethernet (Network Adaptor)`와의 문자열 비교다. 공유 callback→소비 flag→palette/tile→GIF DMA 입력을 정적으로 연결했다. 여섯 오프라인 상태에서도 KDDI status1을 확인했으므로 status1만으로 온라인 전용이라 할 수 없다. 인증/HTTPS95기록과 전체 DAT339기록을 보류하며 추가 제외0이다.
- KOF read 직접 callsite7개와 named stream의 file-search→base LBA→request를 연결했다. startup stream의 이름은 `0flistht.dir`다. 실제 KOF47/48 선택·성공 read·내용 유형·내부 항목은 미확정이다.
- 정상 Mexico 대전의 classic stage는 KOF가 아니라 PAOPAO1 row116을 사용한다. 실제 raw bank는0x82f440이다. 원본 첫368바이트와184record/2,024pointer field의 relocation 결과를 연결했다. 전체파일 차이989,169바이트는 미해석이며 전체 내용 일치로 주장하지 않는다.
- BG_BIN은 GRC와 별개인30물리파일/64,812,448바이트다. 실제 raw-stage 경로를 연결했으나 전체 픽셀·언어·표식 모집단은 미확정으로 남긴다. 이는 원문 인덱스에30번역 단위를 더한다는 뜻이 아니다.
- DAT4·GRC6의 작은 미판독 표식은 그대로다. 이번 새 판독·일본어 단위·원문 인덱스 제외·번역·ISO 빌드·제품 빌드0이다. 원문1776/11·제외733·잠정잔여1043·최종 번역분모null을 유지한다.

## 주소 정정

BG 캐시는0x82f418/0x82f410이며 classic raw bank는0x82f440이다. LUI0x83에 signed immediate를 더해야 한다. 옛0x83f418/410의 값3/1은 payload 값이며 BG03 선택 근거가 아니다. callback table은0x4ac600이며0x4bc600/string table 가설을 취소했다. 원본 캡처와 이전 기록은 보존하고 각 상태의 `address-correction.json` 및 GRC `runtime-adjudication.json`에 정정을 기록했다.

## 실행 증거와 실패

원본 ISO 새 부팅2회, 상태 적재0·RAM쓰기0, 캡처7·입력guard36개 통과다. fresh01은 정상 팀·순서 선택→Mexico 대전, fresh02는 정상 팀·순서 선택→USA 대전까지 확인했다. 중간 화면을 전부 기록한 플레이스루나 한글패치 제품 검증은 아니다.

PCSX2 입력은 격리 PID에만 보냈으며 입력 직전 숨김·불활성 guard가 모두 통과했다. 포커스12,798표본/침범0, hide() 실패20을 함께 보존한다. 앱 활성화·전역 입력기 변경 명령은 사용하지 않았다. 연속적인 초기 창 비노출을 증명한 것으로 확대하지 않는다.

PINE descriptor 관찰은150.003초/10,741poll/112변화/60고유descriptor이며 KOF sector overlap 관측0이다. 두 번째 indexed 동시연결은 첫 poll 전 timeout으로 유효 관찰0이다. 관찰 시작 이전 부팅 구간은 미관측이고 read 성공 자체도 별도 검증하지 않았으므로 KOF 미사용 증거로 삼지 않는다.

fresh01은 감독 종료로 exit0이다. fresh02는 관찰 종료 무렵 exit13/termination_reason2로 비정상 종료했다. 감독이 이미 없어 stop 명령이 실패했고, 별도 사후 검사로 감독·에뮬레이터 두 PID가 모두 없음을 확인했다. SIGPIPE 계열 종료의 실제 sender는 trace하지 않았다. 두 실행의 종료·포커스·실패 로그를 보존한다. 같은 동시 PINE 관찰을 반복하지 않고 다음 실행에는 timeout/연결 종료를 먼저 분리해야 한다.

## 현재 파일

- [통합 결과](../work/scope-followup-20261127-083636/integration/stage-result.json)
- [잔여 원문 CSV](../work/scope-followup-20261127-083636/integration/remaining-sources.csv):1043기록, 이전 목록과 바이트 동일
- [미귀속 GRC32 CSV](../work/scope-followup-20261127-083636/integration/pending-grc-files.csv)
- [GRC 분류·주소 정정](../work/scope-followup-20261127-083636/grc-selectors/source-scope-delta.json)
- [DAT 공유 소비](../work/scope-followup-20261127-083636/dat-routes/report.md), [상위 root](../work/scope-followup-20261127-083636/dat-roots-02/report.md)
- [KOF read 경로](../work/scope-followup-20261127-083636/kof-read-path/report.md), [classic source 연결](../work/scope-followup-20261127-083636/kof-classic-02/report-v2.md)
- [런타임 요약](../work/scope-followup-20261127-083636/integration/runtime-review.json), [descriptor 관찰](../work/scope-followup-20261127-083636/runtime/read-descriptor-observations.json)
- [최종 검증](../work/scope-followup-20261127-083636/integration/verification.json), [체크포인트](../work/scope-followup-20261127-083636/integration/checkpoint.json)
- [독립 source 검토](../work/scope-followup-20261127-083636/review/report.md):3파일 분류·정확한 filename·NETWORK 분기·부호 주소 계산을 원본 ELF와 대조해 PASS

## 다음 판별 근거

가장 큰 미해결은 KOF47/48의 실제 선택 publisher→성공 read→유효 buffer→내용·오프라인 소비다. 현재 EE read 경로만으로 닫히지 않으면 IOP/다른 stream 경로를 확인한다. 관찰 부재나 파일명으로 제외하지 않는다.

DAT는 활성 root·0x56ccd0 flags·input0x40·status1/9의 공동조건과 전환별 buffer lifetime을 확인한다. DNAS의 profile index/validity writer와0x205430 부모 selector도 남아 있다.

GRC는32미귀속 파일의 selector를 이어가되 현재 정상 TEAM PLAY의 classic 경로를 GRC stage 관측으로 재사용하지 않는다. 전체52상태 소비는 별도 유지한다. BG_BIN30의 실제 픽셀과 작은 표식, DAT4·GRC6 미판독 영역은 식별 가능한 새 원본 근거로 판독한다.

본문378·기술표324의 소비 문맥·번역과 채택 한글수요H, 전체 한글 은행 loader·보호 원문·재삽입·전체 오프라인 검증도 남아 있다. 독립 조사와 판독은 새 폴더·좁은 에이전트 배치로 분리하고, PCSX2는 대표 담당자가 숨긴 백그라운드에서 순차 실행한다.
