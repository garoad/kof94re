# 네오지오 모드 한글 출력 검증 — 2026-11-27

**네오지오 스토리에서 한글 출력과 페이지 전환·원문 복원을 확인했다. 16픽셀 글꼴의 일부 복합 받침은 판독 혼동이 남아 전체 가독성 합격으로 판단하지 않는다.** Noto Bold15 후보의 문제를 재현하고 Neo둥근모16 후보를 별도 시험 ISO에서 비교했다. 개선 후보도 `값·꿇·뛟·읊·힣` 등의 판독을 더 확인해야 한다. 시험 문구는 기능 검사용42음절이며 완성 번역이 아니다.

[통합 기록](../work/neogeo-hangul-20261127/integration/stage-result.json) · [후보 독립 판독](../work/neogeo-hangul-20261127/review-bitmap-v2/report.md) · [초기 후보 판독](../work/neogeo-hangul-20261127/review-03/report.md) · [빌드 기록](../work/neogeo-hangul-20261127/build/build-02/build-report.json)

| 확인 항목 | 결과와 범위 |
| --- | --- |
| 새 부팅·실제 모드 | PCSX2 2.8.2·일본판 BIOS·Metal에서 새 부팅, mode u16 `0x100` |
| 별도 작은 글꼴 | BG09 marker9, 16×16/4bpp·128B/cell; 일반 본문의32×32 경로와 다름 |
| 첫 페이지 | 한글23셀·원본 기호·루갈 그림 보존 |
| FFFE | 이전 plane 전체 제거, 다음 페이지 글자 저장·재개 |
| 둘째 페이지 | 한글19셀, 두 페이지 합계 고유42음절 처리·mapper/renderer reject0 |
| FFFF | 종료 직후 마지막 plane 유지; 원본 종료 타이머가 지난 뒤 다음 문구로 진행 |
| 후속 원문 | 무입력2초 뒤 `「ハッハッハッハッ！」`, 전체 plane의 한글 tag0 |
| 다음 경기 | 원본 출전순서 화면 재진입, 한글 잔상·글자 깨짐 관찰 없음 |
| 가독성 | `맑·앉·읽` 등은 개선됐지만 일부 조밀한 음절의 독립 판독 혼동이 남음 |

실제 후보 페이지는 [첫 페이지](../work/neogeo-hangul-20261127/runtime/fresh-neodgm16-v2-retry/captures/story-page1/Screenshot.png)와 [둘째 페이지](../work/neogeo-hangul-20261127/runtime/fresh-neodgm16-v2-retry/captures/story-page2/Screenshot.png)에 있다. 모든 캡처는 숨긴 창에서 저장 상태의 `Screenshot.png`를 수집했으며 해당 ZIP 멤버와 바이트가 같다. 독립 판독은 예상 문구를 열기 전에 저장했고, 이후 대조에서 원래 판독을 고치지 않았다.

GS 저장 상태에서는 고유41/42음절의128B 전체 픽셀이 후보 은행과 일치했다. `안`은 첫 슬롯의 최종 VRAM 픽셀을 확정하지 못했다. 원본 프레임은 텍스트 처리 뒤 white texture를 slot0에 다시 업로드하며, 관측된128B는 그 원본 white와 같다. 페이지 초기화 직후에는 mapper 저장과 renderer 전송 사이의 시점 차이도 관측했다. 두 후보 각각 원시 GS 실패5건을 보존하고, 이를 전체 픽셀 합격으로 바꾸지 않았다. 실제 화면·원본 source·tag·은행 일치와 최종 VRAM의 관측 한계를 구분한다.

후보 종료 후 원본 EE 글리프1,139셀·1,295검사가 일치했고, 한글 tag 퇴출·원본 타이머·은행/코드 불변·진단 계보와 종료를 함께 확인한79검사가 통과했다. 자세한 분모는 [v2 감사](../work/neogeo-hangul-20261127/gs16-analysis/runtime-v2/)와 [v1 감사](../work/neogeo-hangul-20261127/gs16-analysis/report-runtime-v1.md)에 있다. 호출 횟수를 서로 다른 글리프 수로 계산하지 않는다.

초기16픽셀 시험 ISO의 SHA-256은 `61280fcdab646315bf387ae7dea1a9c3c1f789d52e0167eb308b95c3161b7f36`, 개선 후보는 `54686af4b5f3f6ec46da34dcd5e787356a3688b0a428062e6534282046d0d5cb`다. 개선 후보는 이전 후보와 비교해5,376B 글꼴 범위 안의2,316B만 다르다. 전체 ELF·부팅 payload·ISO에서 이 범위 밖 차이는0이며 코드·맵 인덱스·메타데이터·fixture·원본32픽셀 은행·SK payload를 보존했다. ISO9660/UDF 각각483파일 view 검증과 디스크 크기 유지도 통과했다. 두 ISO 모두 immutable source에서 조합한 개발용 PoC이며 배포 입력이 아니다.

처음 일반 모드 시험판의 기술표를 네오지오 정상 Start 경로에서 시험했으나 중앙 `PAUSE`만 표시됐다. 이 경로의 한글 기술표 양성은0이며 모든 네오지오 기술표 진입의 부재를 증명하지 않는다. 기존32픽셀 Story 훅은 네오지오 BG09 경로를 지원하지 않았으므로, 공통 mapper/dispatcher에 exact mode100/cache9 문맥을 추가하고 별도16픽셀 source adapter를 만들었다. 기존32픽셀 renderer의 cache12 guard는 유지했다. 신규 훅154검사에는 native u16 ID·관리42글리프·stale reject·ABI·R5900 명령 검증이 포함된다.

| 실행 | 상태 적재 | 실제 로컬 진단 쓰기 | 해석 |
| --- | ---: | ---: | --- |
| `fresh-existing-v2` | 0 | 0 | 기존 일반 폰트 시험판으로 네오지오 진입·PAUSE-only 확인 |
| `fresh-neogeo16-v1` | 0 | 6 | Noto16 새 부팅; 타이머 관측 유효기간 guard에서 안전 중단 |
| `resume-neogeo16-last-fighter` | 1 | 3 | 같은 ISO의4쓰기 시점 상태 재사용, Story ancestry7쓰기 |
| `fresh-neodgm16-v2` | 0 | 0 | 새 후보 부팅; 대표의 상태값 비교 오류로 진단 전 안전 중단 |
| `fresh-neodgm16-v2-retry` | 0 | 7 | 개선 후보의 새 부팅·실제 두 페이지와 native 복원 확인 |

마지막 실행은 적 HP1 세 번·자연 감소를 확인한 timer1 세 번·선행3팀 mask 한 번만 조정했다. 실제 상대 raw ID 순서는3→5→4, team1이며 화면의 CHINA/Athena와 연결된다. 네오지오 raw ID에 일반 REBOUT 이름표를 적용하지 않는다. 선행 team2/3/4 mask28 뒤 원본 team1 완료가30/popcount4와 Story0 gate4를 만들었다. source/font/code/job/owner 직접 RAM 주입은0이다. 원본 TIME UP·선수 교체·팀 결과·스토리 초기화 코드를 유지했지만 정상4팀 승리는 증명하지 않는다.

첫 후보 새 부팅에서 같은 Brazil 팀끼리의 대전도 관측했다. 원본 writer는 team0 bit0과8개 bit 전체를 세며 Story selector0을 허용한다는65검사로 이전 Python guard의1..7 관측 한계를 구분했다. 기존 도우미는 보존하고 새 사본으로 확장했다. 대표가 감사 결과의 정확한 상태 문자열을 잘못 비교해 guard 설치가 실패했는데도 다음 명령을 보내 첫 후보 실행이 중단됐다. 메모리 쓰기 전에 guard가 막았으며 게임·폰트 실패가 아니다. 원인·실패 로그·수정은 [별도 기록](../work/neogeo-hangul-20261127/integration/orchestration-error-v2.json)에 보존했다.

새 실행5회·캡처77개·PID 입력318배치를 기록했다. 모두 종료 코드0이며10개 PID가 종료됐다. 포커스 관찰62,059회 중 침범0회, hide() 실패 반환46회도 보존했다. 앱 활성화·전역 입력기 전환은 하지 않았다. 로컬 진단 쓰기 합계16회는 각각의 실행을 합한 수이며, 개별 Story의 계보7회와 혼동하지 않는다.

Neo둥근모 v1.601 공식 커밋·SIL OFL1.1·원본 bitmap 조합·TTF를 고정했다. 현재42음절은 공식 소스와16px TTF raster의 픽셀이 같고 missing/blank/clipping0이다. Unifont16도 비교했지만 가독성 개선은 불충분했다. 전체11,172음절16픽셀 정적 후보는1,430,016B다. 전체 소스/TTF 대조의22음절에서 각각1픽셀 차이가 남아 전체 동등성 합격으로 처리하지 않았다. 원천·재현·후보 판단은 [폰트 보고서](../work/neogeo-hangul-20261127/font16-bitmap-candidate/report.md)를 따른다.

실행은 새128KiB PT_LOAD 안의42음절16픽셀 subset을 사용한다. 기존 본문32/기술표24 전체 은행8,937,600B는 ISO에 디스크 저장 상태로 보존했다. 전체16픽셀 은행은 이번 ISO에 넣지 않았으며, 전체 음절을 읽는 loader/cache는 구현하지 않았다. 전체16은행도 채택하면 세 크기의 raw 저장 수요는10,367,616B가 된다. 이 디스크 수요와 장면별 RAM/VRAM 활성 집합은 별도로 설계해야 한다.

다음 작업은 실제 문장·배경에서16픽셀 복합 모음/받침의 혼동 원인을 좁히고 글꼴 보정 또는 크기·배치 변경의 비용을 비교하는 것이다. 전체 오프라인 번역 분모·한글 수요H·모든 provider/caller·모든 장면·전체11,172 runtime 적재·전체 정상 플레이·실기 PS2·최종 서체와 번역 채택은 미완료로 유지한다. 온라인·영상 제외와 영어/Roman 이름 보존도 유지한다.
