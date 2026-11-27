# 본체 한글 폰트 실행 검증 — 2026-11-26

**교체 폰트를 포함한 시험 ISO가 새 부팅부터 실행되고, 본문과 기술표에 한글을 표시하는 것을 확인했다.** 최종 시험판은 NEW_MESS hook v2를 사용한다. 본문 두 페이지·자동 초기화·마지막 페이지 유지, 기술표의 원본 페이지 복원과 본문 이후 재진입까지 통과했다. 완성 번역이나 전체 음절의 런타임 공급 완료를 뜻하지 않는다.

[통합 결과](../work/font-runtime-20261126-084041/integration/stage-result.json) · [시험 ISO 빌드 기록](../work/font-runtime-20261126-084041/integration/build-02/build-report.json) · [본문 독립 검토](../work/font-runtime-20261126-084041/review/new-mess-runtime/report.md) · [기술표 독립 검토](../work/font-runtime-20261126-084041/review/boot-skill/report.md)

## 실제 표시와 전환

최종 ISO의 SHA-256은 `506e8cf2052c48bbd0a3e9a5d86804540344e5f70396852cd535c026d1a43c4a`다. PCSX2 2.8.2·등록된 일본판 BIOS·Metal에서 검증했다. v1의 새 부팅은 타이틀·메뉴·선택 화면의 초기 증거이며, 아래 한글 결과는 v2의 별도 새 부팅에 속한다.

| 경로 | 실제 확인 | 증거 |
| --- | --- | --- |
| 새 부팅 | 타이틀·MAIN MENU·원본 메뉴와 교체 payload 적재 | `boot-02/captures/01-title`, `03-main-menu` |
| Ralf 기술표 | 8필드·22음절, 방향·LP/SP/SK/or·일본어 기술명 보존 | [한글 기술표](../work/font-runtime-20261126-084041/runtime/boot-02/captures/11-skill-managed/Screenshot.png) |
| Heidern 기술표 | 원본 7페이지·일본어·아이콘 복원 | `17-skill-next-player/font-audit-skill-native.json` |
| 본문 페이지1 | 28셀 중 한글23셀, 전 셀의 GS 픽셀 일치 | [첫 페이지](../work/font-runtime-20261126-084041/runtime/boot-02/captures/story-page1/Screenshot.png) |
| FFFE 자동 초기화 | 이전 plane 전체 제거, 둘째 페이지의 한글3셀 prefix | `story-page2-start/font-audit-story.json` |
| 본문 페이지2 | 35셀 중 한글19셀, 서로 다른 한글42개 전체 소비 | [둘째 페이지](../work/font-runtime-20261126-084041/runtime/boot-02/captures/story-page2/Screenshot.png) |
| FFFF | 마지막 plane·화면·은행·불변 payload 유지 | `story-FFFF/font-audit-story.json` |
| 스토리 종료 | BRAZIL vs ITALY 출전순서 진입, 같은 owner에 원본7셀·한글 tag0 | `25-post-story/owner-retirement.json` |
| 기술표 재진입 | 본문 이후 Ralf 한글 기술표 재표시, 7페이지 공급 정상 | `29-managed-reentry/font-audit-skill-managed.json` |

본문 독립 검토는 178검사·GS101셀·42음절을 확인했다. 기술표 독립 검토는 8필드·22음절의 가독성과 원본 복원을 확인했다. 대표의 9개 저장 상태 감사는 265검사를 통과했다. 동일 항목이 포함된 검사 수를 서로 다른 전체 coverage로 합산하지 않는다. 본문 renderer reject는 전 구간0이다.

재진입 기술표의 글자 영역은 첫 표시와 RGB 픽셀이 완전히 같다. 최상단 테두리 한 행은 다른 전투 배경과 섞이므로 넓은 비교의 차이를 보존하고, 글자 전체를 포함한 `y18..453` 영역의 일치로 한정했다. 12번 캡처는 오른쪽 입력 후에도 Ralf selector0에 머물렀다. 이 상태에 원본 페이지 검사를 적용한 실패는 native 진입 미달이며, 실제 복원은 17번 캡처에서 확인했다.

## 저장 공간과 공급

현대 한글11,172음절의 본문32×32/4bpp 은행은5,720,064B, 기술표24×24/4bpp 은행은3,217,536B다. 합계8,937,600B, 약8.52MiB를 재배치한 ELF의 파일 끝에 넣었다. 두 은행은 PT_LOAD 밖에 있으며, 전체 은행을 읽는 스트리밍 loader는 구현하지 않았다.

이번 실행은 새128KiB PT_LOAD 예약 공간 `0x1deb000`에서 본문42음절·기술표22음절·코드·맵을 공급한다. 원래 BSS 끝과 segment 사이2KiB 정렬 간격을 포함해 heap 시작을 `0x1e0b000`으로 옮겼다. 등록된32MiB BIOS/1MiB 초기 stack 조건의 초기 heap 용량은1,132,544B에서999,424B로 줄며, 관측한 live break는 `0x1e4d000`이다. 교체 은행·코드·맵은 모든 검사 구간에서 불변이었다.

ISO9660/UDF 양쪽의 core 위치·크기를 함께 갱신했다. 원본과 최종 디스크의483개 파일 view를 각 파일시스템에서 검증했고, 디스크 크기2,719,744,000B는 유지했다. `NEW_MESS.GRC`, `SK_PV.DAT`, `SKILL.DAT`의 원본 파일을 보존했다. 원본1,024셀이나700셀을 전역 여유 슬롯으로 채택하지 않았다.

원본 NEW_MESS atlas의 EE 전체 일치는 **활성 Story 상태**에서 확인했다. 같은 주소는 다른 장면의 staging에도 쓰이므로, 출전순서 화면에 그 atlas가 계속 남아 있다고 주장하지 않는다. 별도 한글 은행은 그 전환에서도 유지된다.

## 진입 경로와 실행 이력

v2는 새 부팅이며 저장 상태 적재0회다. 첫 한글 기술표·Heidern 원본 복원까지 RAM 개입0회로 진행했다. 본문 진입에는9개 진단 쓰기를 사용했다: 적 HP1 설정3회, BCD timer1 설정3회, P1의 원래207/207 범위 회복2회, 선행3팀 mask 설정1회. 원본 전투·TIME UP·선수 교체·결과·스토리 초기화 코드를 유지했다. source/폰트/코드/heap/job/gate/AI/좌표 RAM 주입은0이다.

상대 미국팀의 실제 순서는 Brian11→Lucky10→Heavy.D!9다. 마지막 선수에서 선행 팀1/2/4의 mask만 `0→0x16`으로 설정했고, 원래 팀3 완료 처리 뒤 `0x1e/popcount4`, P1 team0, Story0 index0, 자연 gate4와 실제 한글 소비를 관측했다. 값의 상관·원본 코드 일치를 확인한 polling이며 명령 PC trace나 정상4팀 승리를 증명하지 않는다. 모든 쓰기의 expected-before·즉시 readback·helper hash는 `memory-interventions.jsonl`에 있다.

capture의 `memory_tainted=false`는 실패하거나 미완료된 진단 쓰기가 없다는 뜻이다. 무개입 여부는 `memory_interventions`와 ledger로 판단하며, 본문 이후는9회다. 독립 검토의 flag 불일치 표현은 이 의미를 반영해 통합에서 정정한다. 원본 캡처와 검토 기록은 보존한다.

두 실행의 캡처22개·PID 입력145배치를 기록했고, 프로세스 모두 종료 코드0으로 종료했다. 포커스 관찰37,652회 중 침범0회, hide() 실패 반환19회를 함께 기록한다. 앱 활성화·전역 입력기 전환은 하지 않았다. 원본 launcher와 과거 도우미·증거는 보존했다. 처음 두 진단 쓰기에 사용한 helper의 초기 버전도 정확한 해시로 별도 보존했다.

## 유지하는 한계와 다음 작업

본체 본문30px·기술표22px의 실행 가능성은 확인했다. fixture는 기능 시험용으로 자연 번역·최종 서체 채택·배포 입력이 아니다. 기술표 제목은 단색이며 일부 하단 획이 원래 회색 경계와 접한다. 검사한22음절의 글자 누락이나 셀 밖 clipping은 관측하지 않았다.

동일 Story0 재진입 때 원본 atlas 재적재, 모든 provider/renderer의 전체 분모와 DMA retirement fence, 모든11,172음절의 런타임 적재, 전체 정상 플레이와 실기 PS2는 미검증이다. 전체 오프라인 번역 분모와 최종 한글 수요H도 미확정이다.

다음 구현은 이 증거를 바탕으로 실제 번역 corpus의 한글H·동시 생존 집합·RAM 예산을 확정하고, 불변 상주 subset을 제품 빌드에 통합하거나 필요한 경우 전체 은행의 page loader/cache를 구현하는 것이다. 원문 누락·매핑 누락을 빌드 실패로 처리하고, 시험 문구와 승인된 번역 입력을 구분한다.

## 재현 산출물

storage·본문·기술표 구현은 `work/font-runtime-20261126-084041/{storage,new-mess,skill}`에 있다. `integration/build_v2.py`가 immutable source에서 최종 ELF·ISO와 전체 차이 감사를 만들고, `runtime-control/launch.py`는 변경하지 않은 `tools/pcsx2_runtime_background.py`를 확장해 해당 감사 ISO만 새 work 폴더에서 실행한다. `runtime-control/audit_capture.py`는 저장 EE·GS의 픽셀을 대조한다. `integration/finalize.py`는 최종 ISO/원본 해시·실행 종료·관측 범위와 provenance를 통합했다.

과거 폰트 설계·원본 스토리 진단·기존 work와 helper는 다시 쓰지 않았다. README·본 문서·폰트 설계의 최신 주석·scope-status·whole-game-scope에 현재 단계를 반영하며, translation-targets 두 파일은 변경하지 않았다.
