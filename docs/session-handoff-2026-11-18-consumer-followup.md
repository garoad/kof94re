# 원문·소비 경로 후속 조사 인계 — 2026-11-18

현재 방향은 [사용자 결정](../work/scope/japanese-scope-2026-11-17/decision.json)의 일본어 중심·영어 원문 보존이다.
[현재 목록](translation-targets.md), [현재 상태](scope-status.json),
[동결 체크포인트](../work/scope/japanese-consumer-followup-2026-11-18/integration/checkpoint.json)와 [최종 검증](../work/scope/japanese-consumer-followup-2026-11-18/integration/validation.json)을 사용한다.
이전 [첫 인계](session-handoff-2026-11-18.md)와
[원문 확장 인계](session-handoff-2026-11-18-source-expansion.md)는 당시 기록 그대로 보존한다.

영상 원문 2곳을 독립 판독해 부분 전사를 보완했다. OROCHI 전반은 완전 62·부분 1·미판독 0, 후반은 완전 65·부분 6·보호 기호 1이며 NESTS는 완전 99·부분 3·보호 기호 1을 유지한다. GRC 52파일의 정적 경계와 KOF 두 컨테이너의 selector 후보를 더 좁혔고, 원본 새 부팅 2회에서 로컬 메뉴·MC17 원본 상주를 확인했다. 전체 소비·번역 분모는 계속 미확정이다.

| 조사군 | 확인한 원문 단위 | 원문·검증 기록과 한계 |
|---|---:|---|
| 대사 | 378 | [원문](../work/scope/japanese-scope-2026-11-17/dialogue-membership.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/integration/memberships-validation.json) — 승리 234·엔딩 58·스토리 85·일본어 초대장 1. 기존 380참조 중 영어 1 제외·스페인어 1 정책 보류. |
| 기술표 | 324 | [원문](../work/scope/japanese-scope-2026-11-17/skill-membership.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/integration/memberships-validation.json) — 제목 87·기술명 172·입력 설명 65. 26스트림·444행·283개 원본 글리프 검토와 구분. |
| 브라우저 메시지 | 493 | [원문](../work/scope/japanese-scope-2026-11-17/message-membership.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/integration/memberships-validation.json) — 580개 숫자 키의 언어 분류. 기타 비공백 42·공백 45. 마크업·서식·이스케이프 보호. |
| DAT main 그림 원문 | 337 | [원문](../work/scope/japanese-parallel-resume-2026-11-18/dat-catalog/catalog.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/dat-catalog/validation.json) — 315면: 확정 215·제외 94·미해결 6. 원문 철자 141개. 미해결 면의 확정 블록도 보존. 꼬리 109개는 면 분모 밖. |
| MOVIE·OPENING | 2 | [원문](../work/scope/japanese-parallel-resume-2026-11-18/opening-final/catalog.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/opening-final/validation.json) — 각 영상의 全日本異種格闘技大会. 철자 1개·출현 2곳. 382개 표본 스크리닝; 작은 표식 8관찰 미확정. |
| 저장 제목·로컬 HTML | 3 | [원문](../work/scope/japanese-parallel-resume-2026-11-18/nf-final/catalog.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/nf-final/validation.json) — 일본어 포함 ICON.SYS 제목 2개·HTML 본문 1개. 전각 Roman NF 저장 제목 1개 제외. 기존 카드 정적 비교 2개. |
| OROCHI 전반 300초 미만 | 완전 62 / 부분 1 / 미판독 0 | [현재 원문](../work/scope/japanese-consumer-followup-2026-11-18/integration/current-membership-v2/orochi-first.json) · [검증](../work/scope/japanese-consumer-followup-2026-11-18/integration/current-membership-v2/orochi-first-validation.json) — 기존 63화면 모집단을 유지. 이오리 null→부분 전사; 시작 괄호는 가려져 채택하지 않음. |
| OROCHI 후반 300초부터 | 완전 65 / 부분 6 / 보호 기호 1 | [현재 원문](../work/scope/japanese-consumer-followup-2026-11-18/integration/current-membership-v2/orochi-last.json) · [검증](../work/scope/japanese-consumer-followup-2026-11-18/integration/current-membership-v2/orochi-last-validation.json) — 기존 72기록 유지. 부활 대사에서 직접 보인 遅い만 추가; 앞부분은 가려져 부분 유지. |
| NESTS | 완전 99 / 부분 3 / 보호 기호 1 | [원문](../work/scope/japanese-parallel-resume-2026-11-18/nests-terminal/catalog.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/nests-terminal/validation.json) — 기존 전사 73개와 새 후반 판독을 연결. 부분 원문과 보호 기호만 있는 반응 화면은 일본어 완전 전사 수와 분리. |
| DAT tail 공통 선택 원문 | 공통2 / 물리116 | [원문](../work/scope/japanese-source-expansion-2026-11-18/dat-tails/catalog.json) · [검증](../work/scope/japanese-source-expansion-2026-11-18/dat-tails/validation.json) — はい·いいえ 각58위치. 기존 main 각64동철자; 새 고유 철자0. main337블록과 다른 단위. 정상 플레이·CLUT·편집 미확정. |
| GRC 추가 일본어 그림 | 1 | [원문](../work/scope/japanese-source-expansion-2026-11-18/grc/catalog-final-v2/catalog.json) · [검증](../work/scope/japanese-source-expansion-2026-11-18/grc/catalog-final-v2/validation.json) — 2004年12月末発売予定. 숫자·영문 로고 보호. KOF94_GO 원본 좌표·바이트 확인; 실제 selector/소비 미확정. |

[원문 변경 기록](../work/scope/japanese-consumer-followup-2026-11-18/video-recovery/source-change-register.json)과 [독립 판독](../work/scope/japanese-consumer-followup-2026-11-18/review-source-runtime/review.json)에 두 변경을 결부했다. 이오리 `ぐうおおおぉぉぉ！！」`는 큰 お 3개·작은 ぉ 3개·！ 2개와 닫는 」만 채택했다. 시작 「는 화자 庵과 겹쳐 보완하지 않았다. 부활 대사는 기존 조각 `「目
が来た。
器の力を
ももう`에 `遅い`만 붙였다. 두 항목 모두 partial이며 완전한 문장이나 번역문을 만들지 않았다. 후속 카탈로그의 10기록은 기존 조사군에 겹치는 부분 기록이다. 현재 OROCHI membership은 기존 모집단+검토된 delta의 파생 목록이며 각 항목의 원본 권위는 따로 연결한다. 이오리의 과거 null 관찰은 비활성 이력으로 보존하고 활성 원문은 같은 stable ID 1개만 둔다.

| 후속 조사 | 확인된 근거 | 남은 경계 |
|---|---|---|
| [GRC](../work/scope/japanese-consumer-followup-2026-11-18/grc-consumers/catalog.json) | 52파일·기존 backlog25·영어146블록·일본어1블록 보존; 새 일본어0 | BG278 base map/36,267슬롯 중 밖18,764; portrait78; COMMAND74/tail62; NEWPAL64/2,048색. 전체 소비52·간판7 미확정 |
| [KOF selector](../work/scope/japanese-consumer-followup-2026-11-18/kof-selectors/findings.json) | 세 scratch 후보 반증; FIRST row57의 각31초기화 슬롯 확인 | 실제47/48 publisher/read·변환·언어·내부 분모 |
| [영상 원문](../work/scope/japanese-consumer-followup-2026-11-18/video-recovery/catalog.json) | 후속10부분 기록 중 변경2·불변8; 원본 index/PTS/RGB와 native crop 대조 | 가려진 원문·전체 시간 범위·실제 영상 소비 |
| [한글 공급·예산](../work/scope/japanese-consumer-followup-2026-11-18/font-feasibility/final-v1/catalog.json) | 원본380문자열·678글리프; 272–304의33개 ○셀은 알려진 대사 사용0·원본 비공백 | 전역 여유 셀·채택 한글 요구량·실제 활성 작업집합은 null |
| [DAT 로컬 런타임](../work/scope/japanese-consumer-followup-2026-11-18/dat-runtime/catalog.json) | 원본2부팅·13스냅샷·MC17 전체323,584바이트의3화면 상주; checked error callback은 body-only | 실제 NET_MESS choice·CLUT·편집; hide27·입력기 관측1 원인 |

GRC는 52개 원본/해제/compiled 경계와 COMMAND 2×37×0x4B4=89,096바이트,
원본 duration의 5,171쌍, NEWPAL 64레코드/2,048색을 검증했다.
비영 COMMAND tail 62개와 BG 기본 참조 밖 18,764슬롯은 미사용·여유 공간으로 제외하지 않는다.
간판/표식 7crop은 완전한 언어·원문이 미확정이다. 일부 大/元/上은 공유 CJK 관찰로만 남겼다.
FIX/FIX2·MOJI3·GAUGE strip·HATUDOU 전체·동적 BG/팔레트/상태 소비도 미확정이다.

KOF는 0xB2F758/0xB2F760에 실제 읽기 index/destination을 게시하는 writer,
nonzero 0xB2F780 publisher 또는 실제 KOF LBA 요청이 다음 판별 근거다.
FIRST row57 적재와 31슬롯 초기화·조건부 operand 계산은 그 자체로 KOF47/48 선택을 입증하지 않는다.
반증된 scratch 후보 3개와 원본 코드 경계를 재사용하며 전체 writer 부재를 주장하지 않는다.

[글리프 예산](../work/scope/japanese-consumer-followup-2026-11-18/font-feasibility/final-v1/catalog.json)은 NEW_MESS 32×32/1,024셀, SK_PV 24×24/700배치 슬롯, MOZI16 16×16/512셀과 S_JIS 1,168맵 슬롯을 분리한다. 272–304는 알려진 380대사에서 사용0회인 원본 비공백 ○셀 33개이며 보호·공유 소비자 검증 전에는 여유 공간이 아니다. 전역 재할당 수·채택된 한글 요구량·실제 상태별 동시 작업집합은 null이다. 새 한글 글리프·매핑·번역·삽입·제품 빌드는 0이다.

[로컬 런타임 근거](../work/scope/japanese-consumer-followup-2026-11-18/dat-runtime/catalog.json)를 DAT tail 원문 2개/116위치와 별도로 기록한다. MC17 원본의 상주는 기존 main의 선택 안내이며 NET_MESS 꼬리의 소비를 증명하지 않는다. NTMESS01/0D의 평평한 choice 팔레트는 원본 코드에서 확인한 에러 callback이 body bit1만 요청하는 경로와 연결됐다. 다른 호출자·선택 bit4/8·실제 GS CLUT·출력은 미확정이므로 보이는 선택창 결함이나 전역 미사용으로 판정하지 않는다.

원본 cold boot 2회·스냅샷 13개, 저장 상태 적재·메모리 개입 0회다. 첫 실행은 어댑터 미연결 안내, 두 번째는 새 DEV9 설정과 OS 소켓 차단 아래 로컬 네트워크/설정 메뉴까지 관찰했다. 온라인 접속·정상 플레이의 검증은 아니다. 두 감독·에뮬레이터를 모두 종료했다. 포커스 표본 33,483회 중 PCSX2 침범 0회, 입력 직전 숨김·불활성 guard 26개 통과를 확인했다. hide() 실패 27회와 입력기 관측 변화 1건은 원인 미확정으로 남겨 전 실행 연속 숨김이나 입력기 불변을 통과했다고 주장하지 않는다. 후속 실행 전에 이 원인을 조사한다.

런타임 04-network-entry-yes는 시도 이름이며 실제 화면은 03과 동일한 no 선택이다.
05-network-initialization은 no 확인 후 MAIN MENU다. 위 입력으로 선택이 바뀌지 않았고
06의 Left 입력에서 yes를 선택해 07 NETWORK MENU에 도달했다.
08과 09는 네트워크 설정 메뉴이며 저장 연결 성공은 확인하지 않았다.
창 활성화·전역 입력기 선택 API는 바인딩된 새 helper에 없다.
F1 저장 호출 전후 입력기 ABC→Korean 관측 1건은 iTerm2가 foreground인 상태였고 원인은 미확정이다.
hide() 실패 27회의 화면 노출 여부·원인도 확인되지 않았으므로 다음 실행 전에 조사한다.
원본 global 주소는 decimal 5689416=0x56D048 / 5689408=0x56D040이며
07에서 0xD76D40 / 0xDBD140을 읽었다. 그 alias에서 109 DAT 원본의 전체/팔레트/main/tail 일치는 0이다.
BBM CHAR의 auxiliary 소유·수명과 실제 NET_MESS choice 소비는 계속 미확정이다.

남은 범위는 GRC 전체 소비·상태 52파일과 기존 언어/표현 후보 25파일, 그 파일들과 겹치는 간판/표식 7crop, KOF 컨테이너 2개의 실제 publisher/read·변환·내용·언어, DAT tail 58atlas의 실제 선택 상태·CLUT·편집 경계, DAT main 작은 표식 6관찰, 오프닝 표식 8관찰, TITLE 미판독 조각 1개와 영상 표본 사이 시간·소비 경로다. OROCHI 전반 부분 1·후반 부분 6·NESTS 부분 3을 유지하며 연결 issue·부재 관찰을 더해 세지 않는다. 스페인어 초대장 1참조는 실제 사용자 답변이 없는 보류 상태다. 채택할 한글 요구량·보호 셀·활성 작업집합과 삽입·정상 플레이·제품 자격도 미확정이다.

참조·필드·레코드·물리 블록·공통 문구·글리프·파일·영상 화면의 수는 서로 다른 단위다.
11조사군의 활성 source-index record 1,776개는 목록의 cardinality이며 번역 작업량이나 전체 게임 분모가 아니다.
전체 게임 번역 분모는 null, 모든 translation은 null·product_build_input은 false이며 새 번역·제품 빌드는 0이다.
기존 영어 메뉴 PoC는 과거 증거로만 유지한다.

독립 [영상 원문·로컬 화면/출처 검토](../work/scope/japanese-consumer-followup-2026-11-18/review-source-runtime/review.json),
[GRC 검토](../work/scope/japanese-consumer-followup-2026-11-18/review-grc/review.json), [통합 candidate 검토](../work/scope/japanese-consumer-followup-2026-11-18/review-integration/source-candidate-v2/review.json)를 체크포인트에 결부했다.
생성자 카탈로그의 pending-at-generation 필드는 당시 이력이고 채택 여부는 이 완료 검토가 결정한다.
문서 투영은 별도 독립 검토 후 기록된 preimage를 확인하고 각 파일을 원자 교체했다.

각 결과와 도우미 사용법:

- [grc](../work/scope/japanese-consumer-followup-2026-11-18/grc-consumers/summary.md)
- [kof](../work/scope/japanese-consumer-followup-2026-11-18/kof-selectors/summary.md)
- [video](../work/scope/japanese-consumer-followup-2026-11-18/video-recovery/summary.md)
- [font](../work/scope/japanese-consumer-followup-2026-11-18/font-feasibility/final-v1/summary.md)
- [runtime](../work/scope/japanese-consumer-followup-2026-11-18/dat-runtime/summary.md)

프로젝트 root에서 현재 결과를 읽기 전용으로 검증한다.

```sh
.venv/bin/python -B work/scope/japanese-consumer-followup-2026-11-18/integration/prepare_checkpoint_v2.py --verify
.venv/bin/python -B work/scope/japanese-consumer-followup-2026-11-18/integration/project_documents_v2.py --verify
.venv/bin/python -B work/scope/japanese-consumer-followup-2026-11-18/integration/verify_checkpoint_v2.py --verify
```

컴포넌트 봉인 확인은 다음과 같다. 기존 결과를 재생성하거나 덮어쓰지 않는다.

```sh
.venv/bin/python -B work/scope/japanese-consumer-followup-2026-11-18/grc-consumers/verify.py --verify
.venv/bin/python -B work/scope/japanese-consumer-followup-2026-11-18/kof-selectors/verify_findings.py --verify-sealed
.venv/bin/python -B work/scope/japanese-consumer-followup-2026-11-18/video-recovery/finalize.py verify-frozen
.venv/bin/python -B work/scope/japanese-consumer-followup-2026-11-18/font-feasibility/probe_mapping_budget_v1.py --verify
.venv/bin/python -B work/scope/japanese-consumer-followup-2026-11-18/dat-runtime/freeze_runtime_v1.py --verify
```

영상 294프레임의 index/PTS/RGB는 기계 대조했고 기록된 직접 판독은 10시트의 39원본 프레임이다.
영상 verifier의 원본 decode 재계산은 새 출력 경계를 준비한 후 summary의 지침을 따른다.
과거 integration 문서 검사기는 당시 아카이브의 이력이다. 현재 문서는 위 새 검사기를 사용한다.
[보존 기준](../work/scope/japanese-consumer-followup-2026-11-18/upstream-identities.json)의 기존 14,514파일과
[8개 문서 preimage](../work/scope/japanese-consumer-followup-2026-11-18/baseline-documents/manifest.json), 두 과거 인계,
새 동결 근거·검토·정확한 투영은 [최종 보존 검증](../work/scope/japanese-consumer-followup-2026-11-18/integration/final-preservation.json)에 SHA256·mtime으로 기록한다.
ISO·BIOS·기존 제품·도우미·과거 work·Git index·스테이징은 보존한다.

적용한 스킬은 로컬 create-kr-patch (`/Users/hmc/.codex/skills/create-kr-patch/SKILL.md`)다.
실제 적용 위치와 해시는 컴포넌트 검토 기록에 남아 있다.
[AGENTS.md](../AGENTS.md)의 요청 크기·작은 배치·별도 폴더 병렬 기준을 사용했다.
부모는 상속 이미지 47장 이후 추가 첨부 0장이다. GRC 담당20장·독립 검토11장,
영상 담당의 기록된10시트·영상/런타임 독립 검토15장으로 세션별 범위만 기록하며 서로 합산해 한 세션 한도로 보지 않는다.
후속 이미지 검토는 fork_turns=none의 새 세션, 계획20장 이내·30장 전 저장/교체를 따른다.

다음 작업: 추가 PCSX2 실행 전에 hide() 실패 27회와 입력기 관측 변화 1건의 원인을 새 격리 도우미에서 확인한다. 병렬로 GRC 동적 소비·간판 7개, KOF47/48의 실제 publisher/read, 경로별 한글 요구량·보호 셀·활성 작업집합을 조사한다.
