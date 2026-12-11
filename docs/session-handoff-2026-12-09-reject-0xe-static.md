# 2026-12-09 reject 0xe 정적 진단과 공백 폭 A안 확정

`needs_review / development-poc-only`. PCSX2 실행0, 기존 파일 수정0. 증거: `work/translation-resume-20261209-01/reject-static/notes.md`


## 결정
- 공백 폭: 사용자가 **A안(변경 없음)** 으로 확정했다. 번역·글리프·코드 변경 없음. 12-08 공백 폭 조사 선택지 D·C·E·B는 채택하지 않는다.

## reject 0xe 정적 진단 요약
- 위치: v11 훅 `dispatcher`(원본 VA 0x210be0)의 `d_live`. `break 0x352`로 멈추는 진단 거부다.
- 관측과 맞춘 경로: 두 번째 초대장 종료 직후 selector(`u32[0x54bfd4]`)가 0x4d3450(native)이 되는데 owner 0x54bf60 slot0 attachment가 정리되지 않아(`native_owner_clear_calls=0`) `a2!=0` 분기로 `d_live`에 들어간다는 것이 유력 가설이다.
- **주의:** 거부 후 모든 필드가 불변이고 카운터가 1에서 안 올라가므로 이 시점에서 게임이 멈춰 있을 가능성이 있다. 기존 기록은 이를 무해한 현상으로 다뤘으나, 정지 여부는 아직 확인한 적이 없다.
- 미확인: slot0 plane의 0x8000 태그 잔존, break 이후 EE 상태, 거부 뒤 게임 진행 가능 여부.

## 다음 (미승인)
1. 새 숨긴 부팅 1회로 reject 직후 slot0 plane 태그·EE PC·키 입력 후 진행 여부를 읽는다(진단 읽기만, 새 `work/` 폴더).
2. 확인되면 `d_unmanaged_live`에서 native selector일 때 retire하는 최소 훅 수정안을 정적으로 설계한다(구현·빌드는 별도 승인).

## 런타임 확인 결과 (2026-12-09, `work/translation-resume-20261209-02/`)

최신 후보 ISO `a55a070e…`(shorten-05)로 숨긴 새 부팅 2회(`diag-1`·`diag-2`). 상태 적재0·RAM 쓰기0(memory_interventions 0)·PID 전용 입력·포커스 침범0·두 PID 모두 종료 확인.
두 번째 초대장 마지막 쪽 끝에서 일시정지 → 저장 상태 4장(전·해제 4초 후·추가 후·키 후) 읽기. 분석 `analysis/analyze_reject.py`(읽기 전용), 결과 `analysis/summary.json`(sha 앞 `697c52cb23f1`), 상세 로그 `reject-runtime/obs/diag-{1,2}/`.

- **게임이 멈춘다 (확정에 가까움).** 해제 약 2.8초 뒤 reject가 나고 `main_job` 0x398710→0x398640, selector 0→0x4d3450이 된 뒤, 화면은 `PUSH START BUTTON` 한 장으로 고정된다. 이후 시작키(107, diag-2)·109 입력과 6~8초 경과에도 스크린샷이 바이트 동일(`40e94b209d7f…`)이고 main_job·selector·reject_count가 불변이다.
- **EE가 `d_live`의 `break 0x352`(0x01dec4f0)에서 서 있다.** 저장 상태 내부 구조의 PC 후보(offset 0x3ba, 필드 배치는 추정)가 거부 이후 3장 모두 0x01dec4f0이고, EE 메모리에서 그 주소를 역어셈하면 `break 0x352` 바로 그 자리이며 그 뒤 `b d_live 시작`으로 되돌아간다. 해제 전 캡처의 같은 필드는 0x10cb18(게임 코드)이다. 사이클/타이머 카운터와 EE 메모리의 4워드 카운터(0x1522058 등)는 계속 오르는데, 인터럽트 처리가 계속 도는 것으로 보이며 메인 흐름이 멈춘 것과 모순되지 않는다. **앞선 응답에서 "EE가 멈춰 있지 않다·장애 흔적 없음"이라 한 것은 틀렸다(정정).**
- **slot0 plane 가설 부분 확인.** 거부 전후 모두 owner 0x54bf60의 attachment0이 남아 있고(plane ptr 0x1deec50 불변, `native_owner_clear_calls=0`) 실제 plane `0x82b3f0`에 0x8000 태그 항목 3개(217·249·313)가 그대로다. 즉 한글 plane이 해제되지 않은 채 native selector가 선택됐다. d_live 안의 어느 세부 분기인지(`a2!=0`인지 provider 검사인지)는 레지스터 값이 없어 단정하지 못한다.
- **v11에도 같은 현상:** 이전 대조 실행에서 v11·후보 4부팅의 종료 키 후 스크린샷이 `40e94b209d…`로 동일했고, 이번 후보 결과(같은 해시)와 같다. v11의 PC는 이번에 읽지 않았으므로 "v11도 멈춘다"는 해시 일치에 기댄 추정이다.
- **의미:** 이 경로(TEAM PLAY가 아닌 NEOGEO 진입 하네스에서 두 번째 초대장 종료)에서 후보·v11 모두 `break`로 정지한다. 이전 문서의 "무해한 기존 현상" 해석은 철회한다. 정상 플레이에서 이 경로가 실제로 열리는지(NEOGEO MODE 한정인지)는 미확인이다.
- **한계:** PC 필드 위치는 savestate 포맷 문서가 아니라 값 일치로 판단했다. 진단 입력은 NEOGEO 하네스(flags 0x100)에서만 했다. 승인·배포 없음.

## 다음 (미승인)
1. 최소 훅 수정안 정적 설계: `d_unmanaged_live`에서 selector가 native(0도 -1도 아닌 값)일 때 해당 attachment를 retire하고 원본 경로로 넘긴다. 구현·빌드·검증은 별도 승인.
2. 같은 수정이 두 번째 초대장 종료 외 다른 native 전환에도 영향이 없는지 v11 호스트 회귀(기존 69사례·3868 unique case)로 확인.

## TEAM PLAY 경로 확인 (2026-12-09, 기존 관측 재집계·PCSX2 실행0)

새 실행 없이 기존 TEAM PLAY 관측(`translation-resume-20261208-01/team-play`·`-02/victory-route`·`-06/shorten05-runtime`, 52부팅·약 3만 표본)을 다시 읽었다. 집계 코드는 일회성이라 파일로 남기지 않았고, 아래 수치는 해당 `obs/*.jsonl`에서 재계산할 수 있다.

- **body/SK reject는 52부팅 전체에서 0이다.** reason 0xe는 한 번도 없다. flags는 0x1(TEAM PLAY)과 전환 중 0x0만 보인다.
- **초대장 장면 자체가 TEAM PLAY 기록에 없다.** `owner0_C0`이 초대장 대사 범위(0x4d35c0~)에 들어간 표본이 0이고, 멈춤 직전 job `0x398710`·`0x398640`도 TEAM PLAY 표본에 0이다. 반대로 NEOGEO(flags 0x100) 표본에서는 `0x398710` 4651개·`0x398640` 45개가 모두 flags 0x100이다. 두 모드의 job 집합 차이에서도 `0x398640`·`0x398710`·`0x3987d0`은 NEOGEO에만 나온다. 하네스 차이로 보면 TEAM PLAY는 팀 선택으로 곧장 가고, 초대장은 NEOGEO 진입 직후에 나온다.
- **해석:** 지금까지 본 한 멈춤은 NEOGEO MODE의 초대장 종료에서만 발생한다. TEAM PLAY의 승리·스토리·엔딩 경로에서는 같은 훅 경로가 열리지 않았다.
- **한계(중요):** 이것은 "TEAM PLAY에서 열릴 수 없다"는 증명이 아니라 관측 부재다. TEAM PLAY 기록은 진단 시드로 승리를 반복한 것이라 정상 플레이로 오래 진행한 사례가 아니고, 초대장 대사를 TEAM PLAY가 쓰는지는 정적으로 확인하지 않았다. `0x398640`·`0x398710`을 가리키는 코드 참조는 ELF에서 찾지 못했다(오버레이이거나 간접 참조로 추정, 미확인). 새 TEAM PLAY 실행은 하지 않았다.
- **영향:** NEOGEO MODE는 메인 메뉴 10번 행으로 일반 사용자가 들어갈 수 있는 모드다. 따라서 이 멈춤은 정상 플레이어도 만날 수 있는 NEOGEO 모드의 문제이며, TEAM PLAY만 쓰는 사용자에게는 영향이 없을 가능성이 높다. 한글패치 범위에 NEOGEO MODE 플레이를 포함할지는 사용자 판단이 필요하다.

## 다음 (미승인, 위 "다음"을 대체)
1. 사용자 결정: NEOGEO MODE 초대장 종료의 멈춤을 수리할지. 수리한다면 `d_unmanaged_live`에서 native selector일 때 attachment를 retire하는 최소 훅 수정을 정적으로 설계한다(구현·빌드는 별도 승인, 기존 v11 호스트 회귀 필요).
2. 수리하지 않는다면 한계로 문서화하고 TEAM PLAY 경로의 정상 플레이 검증을 이어간다.

## 사용자 결정: NEOGEO MODE 한글화 포함 (2026-12-09) — 수리 설계

사용자가 NEOGEO MODE도 한글화 범위에 포함하기로 했다. 이에 따라 멈춤을 수리 대상으로 삼는다. 이번에는 **정적 설계만** 했다(PCSX2 실행0, 구현·빌드 없음, 기존 파일 수정0). 설계서 `work/translation-resume-20261209-03/reject-fix-design/design.md`.

- **분기 확정(소거법):** d_live의 입구 8곳 중 거부 시점 값(슬롯 일치, a2=0x4d3450, 마커 9)으로 가능한 것은 행 1268 `bne $a2,$zero,d_live` 하나뿐이다. 레지스터를 직접 본 것은 아니며 값 소거로 얻은 결론이다.
- **의미:** 훅의 진단 단언("managed 태그가 남은 채 native selector")이 발동한 것이고, 원본 코드는 a2≠0이면 정상적으로 native 렌더(0x212cc0)로 간다. 이 장면 전환은 정리 훅이 걸린 루틴을 부르지 않는다.
- **제안:** 그 분기만 새 라벨로 보내 attachment를 기존 `lifecycle_native_owner`와 같은 방식으로 retire(비활성 tuple)하고 원본 경로를 진행한다. 나머지 d_live 입구는 진단 정지로 유지한다.
- **남는 위험:** plane에 남는 0x8000 태그 3개가 native 렌더에서 문제가 없는지, 멈춤 이후의 NEOGEO 장면이 모두 미관측이라 추가 거부가 나올 수 있다는 점, NEOGEO MODE 번역 대상 범위가 미확정이라는 점.
- 승인·배포 없음.

## 다음 (미승인)
1. 설계 검토 후 **구현 승인**: 새 빌더 사본(v8 계열)으로 훅 수정·독립 호스트 회귀·빌드 검증(새 `work/` 폴더).
2. 별도: NEOGEO MODE에서 한글화 대상으로 볼 텍스트·화면 목록 확인(정적).

## 구현·빌드·검증 (2026-12-09, 사용자 구현 승인 후) — v12 reject 수리 후보

사용자가 구현을 승인했다. 새 폴더 `work/translation-resume-20261209-05/reject-fix/`(빌더 사본 `hooks/build_multi_provider_v12.py`, 빌드 스크립트 사본 `build/src/`, 본문은 shorten-05 레이아웃 바이트 복사). 결과 `build/report.json`(sha 앞 `5f7afb0a4412`).

- **변경:** `unmanaged_guard`의 `bne $a2,$zero,<fault>` → `<p>_native_selector`, 그리고 17개 명령 블록 추가(검증된 controller를 비활성 tuple로 retire하고 `attachments_retired`·`last_retired_*` 갱신). 나머지 d_live 입구는 진단 정지 유지. 설계서 3절의 `40($sp)` 설명 오류(registration 포인터, controller=+4)는 설계서 하단에 정정했다.
- **빌드:** ELF `d3f98d09…`, ISO `831e02fa…`(직전 `shorten-05` ISO `a55a070e…`). Expected Write·ELF 독립 합성·marker13/native 자산 검증 PASS. 본문·폰트·메타데이터·SK 코드 불변. 단 `build/src/verify_decode_and_diff.py`는 shorten-05 전용이라 재실행하지 않았다.
- **독립 정적 검증** `verify/verify_v12_vs_shorten05.py`: PASS. body-code 밖 변경은 relocated JAL 4워드뿐(대상이 심볼 이동 +80과 일치), 다른 5개 파티션 바이트 동일, 분기 대상 정렬, 훅 명령열 차이는 순수 삽입 17+3개, ISO 차이는 ELF 범위 안 6블록. 1차 실행에서 JAL 매핑 가정이 틀려 FAIL했고 실제 매핑으로 고쳐 재실행했다(검증기 쪽 오류, 빌드 변경 없음).
- **호스트 실행** `verify/host_dispatcher.py`·`host_probes.py`(`probes.json`): 저장된 거부 직전 상태에서 기존 훅은 `d_live`, 새 훅은 `d_unmanaged_done`. 다른 입력 12종(슬롯 불일치, a2=-1 오용, 레코드·registration 손상, 마법값 손상 등)은 결과가 같아 진단 정지는 그대로다. 변하는 것은 `a2`가 0/-1이 아닌 native selector인 정상 레코드 두 경우뿐이다. 인터프리터는 이 훅이 쓰는 명령만 지원한다.
- **런타임:** 숨긴 새 부팅 2회(`v12-1`은 팀7이라 장면 미도달, `v12-2` 도달). 두 부팅 상태 적재0·RAM 쓰기0·포커스 침범0·PID 종료 확인. `v12-2`: 해제 4초 뒤 `reject_count=0`, `main_job` 0x398710→0x398450, 이후 시작키(107)로 GAME SELECT(0x29c050), 109로 팀 선택 계열(0x390770)까지 진행했다. 기존 후보는 같은 지점에서 reject 1과 함께 `PUSH START BUTTON` 화면에 영구 고정이었다(diag-1·diag-2·이전 대조 4부팅). 요약 `work/translation-resume-20261209-02/analysis/summary-v12.json`, 스크린샷 시트 `analysis/v12-2-post-sheet.png`.
- **중요한 한계(과신 금지):**
  1. 표본이 1부팅이다(기존 후보는 8/8 재현). 새 팀 추첨이 달라도 됨을 위해 팀 4에서 확인했고, 이전 대조에서 팀 4도 재현했으므로 팀 차이만으로 설명되지 않는다.
  2. **새 분기가 실제로 실행됐는지 카운터로는 구분되지 않는다.** retire 카운터는 +1, last_retired_owner=0x54bf60, `native_plane_clear` +3인데, 기존 정리 루틴이 먼저 같은 attachment를 retire해도 같은 값이 나온다. 기존 후보는 break에서 멈춰 그 뒤 흐름이 관측되지 않았으므로 두 경우를 이 데이터로 가를 수 없다. 호스트 실행은 새 분기의 동작을, 런타임은 멈춤 해소를 각각 보였을 뿐 둘의 인과는 직접 증명하지 못했다. 새 분기 실행을 직접 보려면 분기 진입 전용 카운터(메타데이터 변경 필요)나 PC 샘플링이 필요하다.
  3. 도달 장면의 이후 화면(일러스트→GAME SELECT→팀 선택)은 NEOGEO MODE에서 처음 관측된 것이다. 한글화 대상 여부는 번역 대상 조사 결과에 맡긴다. 첫 장면(일러스트)이 무엇인지는 판독하지 않았다.
  4. TEAM PLAY 회귀(승리·스토리·초대장 5쪽)와 NEOGEO의 이후 장면은 이번 빌드로 아직 확인하지 않았다. 승인·배포 없음.

## 다음 (미승인)
1. v12의 TEAM PLAY 회귀 1회(승리 대사·스토리 3쪽·초대장 5쪽 텍스트와 reject 0).
2. 같은 NEOGEO 경로 반복 2~3회로 재현성 확인, 가능하면 분기 진입 확인(PC 샘플링 또는 진단 카운터).
3. NEOGEO MODE 이후 장면 진행 관측(번역 대상 조사 결과 기반).

## v12 TEAM PLAY 회귀 결과 (2026-12-09, `work/translation-resume-20261209-06/team-play-v12/`)

v12 ISO `831e02fa…`로 TEAM PLAY(flags 1) 팀 2 숨긴 새 부팅 1회: 상태 적재0·진단 시드 쓰기 9건(기록·실패0, 정상 플레이 아님)·포커스 침범0(샘플 5770)·PID 종료 확인·body/SK reject 0.
- 스토리 `dlg.004d0120` 5쪽(`아버지 / "나도 격투가다. 강한 자에게 / 도전하는 건 당연하지.`)과 `dlg.004d0450` 1쪽을 화면에 띄웠다. 두 캡처 모두 직전 후보 `shorten-05`의 같은 캡처와 **스크린샷 해시가 동일**하고 텍스트 영역 픽셀 차이가 0이다. 따라서 이 두 쪽에서는 v12가 TEAM PLAY 렌더를 바꾸지 않았다.
- 한 번에 잡히지 않은 시도가 있었다: 첫 감시 호출은 `--seconds 55`가 한도(50초)를 넘어 거부됐고, 둘째는 48초 안에 해당 쪽에 닿지 못해 `found null`이었다. 같은 부팅에서 다시 감시해 잡았다(`story-0120-p5.jsonl`/`p5b.jsonl`). 결과에 영향 없음.
- **한계:** 팀 2·스토리 2쪽만 봤다. 승리 대사·엔딩·초대장 5쪽·팀 5/8 경로·TEAM PLAY 승리 4건은 이번에 보지 않았다. 표본 1부팅.

## NEOGEO MODE 번역 대상 정적 조사 결과 (2026-12-09, `work/translation-resume-20261209-04/neogeo-targets/`)

PCSX2 실행0·공유 문서 수정0의 문서 기반 조사. 에이전트는 두 번 실패했다(1차 API 403, 2차 모델 권한 402) 3차(Sonnet)가 완료했고, `report.md`는 에이전트 쓰기가 거부돼 대표 에이전트가 반환 본문을 저장했다. `targets.json` 19항목(known 15·unobserved 4)·`notes.md`·`report.md`. 대사 클래스 개수(9/58/1/76/234)만 대표 에이전트가 `source-classes-01/neo-*16.json`에서 재집계해 일치를 확인했고, 나머지는 에이전트 보고이며 개별 재검증하지 않았다.

- 번역 대상 목록의 NEOGEO용 텍스트는 대사 378(승리 234·엔딩 58·스토리 85·초대장 1)이며 TEAM PLAY와 원문이 같아 번역은 한 벌, 출력만 BG09 16px 경로다. 모두 `runtime_source_observed=false` 조건부 클래스.
- 새 NEOGEO 전용 일본어 텍스트는 문서 근거로 0개다. 관측된 NEOGEO 화면 글자는 영어이며 `English-exclusions.json`에 제외로 있다. **영어 보존 정책을 NEOGEO 화면에도 적용할지는 사용자 확인 필요.**
- NEOGEO 한글 실번역 화면 확인: 초대장 5쪽·승리 id 8개뿐. 스토리·엔딩은 0건.
- 미확인(분모 확정 차단): 초대장 직후 일러스트, 팀 선택 배경 희미한 글자, 순서 선택 124×88 흰 사각형, Neo 엔딩 연출, SINGLE PLAY 분기, 결과·랭킹, Neo 기술표 진입, 초대장의 TEAM PLAY 공유 여부.
- 한계: `shared_with_team_play: false` 일부는 추정, 승리 8개 id의 Neo 관측은 캡처 개별 재판독 없음.
- 다음 런타임 관측 우선순위는 `report.md` (c) 참조(v12로 NEOGEO를 끝까지 따라가며 화면별 캡처가 1순위).

## v12 NEOGEO 장면 진행 관측 (2026-12-10, `work/translation-resume-20261210-01/`)

사용자 결정: **영어 글자는 NEOGEO 포함 그대로 둔다.** 새 숨긴 부팅 1회(`n12-1`)에서 두 번째 초대장 끝 도달 후 8단계를 진행했고 모든 단계 reject 0, 상태 적재0·포커스 침범0(샘플 7662)·PID 종료 확인. 도달 장면: 초대장 마지막 쪽 → 일러스트 → GAME SELECT → 팀 선택 → 2ND PLAYER SELECT → 순서 선택 → 전투 HUD. 멈춤 해소는 v12 부팅 2/2(앞 부팅 포함). 새로 본 글자는 영어뿐. 한계: 2부팅·분기 실행 미구분·전투 이후 미관측. 다음: 전투 이후(승리·CONTINUE·결과)와 일러스트 부분 크롭, TEAM PLAY 회귀 확대.

## 전투 이후·팀 5 관측 (2026-12-10)

- NEOGEO(`work/translation-resume-20261210-01/`, `pf1`): 승리 대사 한글 출력 2건 확인(`004a6990`, `004a7560`), 전투 이후 CONTINUE→팀 선택→순서 선택→새 전투 reject 0. 의심 글자(일러스트·팀 선택 배경·순서 선택)는 영어로 판독돼 번역 대상 추가 없음. `post_fight.sh` 단계 4·5는 미실행(결함, README 참조).
- TEAM PLAY 팀 5(`work/translation-resume-20261210-02/team-play-v12-s5/`): `004d0bb0` p1·`004d0d10` p1이 `shorten-05`와 픽셀 동일, reject 0(진단 시드 쓰기 있음). 팀 2 결과와 합쳐 스토리 4쪽 무변화.
- 아직 미관측: TEAM PLAY 승리 대사·엔딩·팀 1/4/6, NEOGEO 결과·랭킹·엔딩·스토리(count4), 새 분기 실행 직접 증거.

## v12 TEAM PLAY 엔딩 회귀 (2026-12-10, `work/translation-resume-20261210-03/team-play-v12-ending/`)

팀 2·6·1 엔딩 6쪽이 직전 구축의 같은 캡처와 해시·픽셀 동일, reject 0. 팀 2 승리 대사 `004a5950` 정상. 팀 4 `004b2550`은 두 번째 루갈 전투 시작 시 P1 HP 0으로 시드 가드가 거부해 미관측(가드 완화 안 함). 진단 시드이므로 정상 플레이 증거 아님. 남은 것: 팀 4 엔딩, 초대장 5쪽, TEAM PLAY 승리 4건 재확인, NEOGEO 결과·랭킹·엔딩·스토리, v12 새 분기 실행의 직접 증거.
