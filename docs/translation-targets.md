# 일본어 중심 번역 대상 원문 목록

2026-11-20 현재 초안 결과: 승인된 UI 말투와 마침표 수정으로 브라우저 **493개 한국어 후보를 작성하고 독립 검토**했다. 미작성 0개, 고유 한글 315개·8,281회이며 [현재 초안 인계](session-handoff-2026-11-20-browser-draft.md), [CSV 검토표](../work/browser-draft-20261120-160706/browser-draft.csv), [현재 체크포인트](../work/browser-draft-20261120-160706/integration/checkpoint.json)를 따른다. 원문 목록은 그대로이고 최종 문구·글꼴·레이아웃·전체 삽입·배포 승인은 남아 있다.

이전 개발용 PoC의 37글리프·5문구 적재, 실제 3문구 표시·선택·게임 메뉴 복귀는 [PoC 인계](session-handoff-2026-11-20-browser-hangul.md)와 [독립 화면 검토](../work/browser-hangul-20261120-144137/integration/runtime-review/review.json)에 보존했다. 이번 초안 단계의 새 ISO 빌드·PCSX2 실행은 0이다.

현재 방향은 **일본어를 조사·번역 대상으로 삼고, 영어 문구와 Roman 이름은 원문으로 보존**하는 것이다.
[사용자 결정](../work/scope/japanese-scope-2026-11-17/decision.json)의 일본어·영어 혼합 문구에서는 일본어 부분을 대상으로 삼되
영문 제품명·이름·숫자·URL·조작 기호와 제어 정보를 보호한다. 알 수 없는 언어는 파일명이나 OCR 실패로 제외하지 않는다.

이 문서의 원문 목록과 [현재 JSON](translation-targets.json)의 원문 필드는 [동결된 범위 체크포인트](../work/scope/japanese-consumer-followup-2026-11-18/integration/catalog.json)의 읽기용 투영이다. 현재 개발용 PoC의 결과·한계는 [2026-11-20 체크포인트](../work/browser-hangul-20261120-144137/integration/checkpoint.json)를 따른다.
각 원문·바이트·좌표·해시·판독 상태의 권위는 연결된 조사군 카탈로그에 있다. 번역문은 아직 채택하지 않았으며 제품 빌드 입력은 모두 false다.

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
| [GRC](../work/scope/japanese-consumer-followup-2026-11-18/grc-consumers/catalog.json) | 52파일·기존 backlog25·영어146블록·일본어1블록 보존; 새 일본어0 | BG278 base map; 2026-11-19 정정: 타일 슬롯 수와 '기본 참조 밖 18,764'는 철회(89·90은 512바이트 단위를 128로 센 유령 슬롯 13,826 포함), 도달 불가능 3·미확정 1,419; portrait78; COMMAND74/tail62; NEWPAL64/2,048색. 전체 소비52·간판7 미확정 |
| [KOF selector](../work/scope/japanese-consumer-followup-2026-11-18/kof-selectors/findings.json) | 세 scratch 후보 반증; FIRST row57의 각31초기화 슬롯 확인 | 실제47/48 publisher/read·변환·언어·내부 분모 |
| [영상 원문](../work/scope/japanese-consumer-followup-2026-11-18/video-recovery/catalog.json) | 후속10부분 기록 중 변경2·불변8; 원본 index/PTS/RGB와 native crop 대조 | 가려진 원문·전체 시간 범위·실제 영상 소비 |
| [한글 공급·예산](../work/scope/japanese-consumer-followup-2026-11-18/font-feasibility/final-v1/catalog.json) | 원본380문자열·678글리프; 272–304의33개 ○셀은 알려진 대사 사용0·원본 비공백 | 전역 여유 셀·채택 한글 요구량·실제 활성 작업집합은 null |
| [2026-11-18 DAT 로컬 런타임](../work/scope/japanese-consumer-followup-2026-11-18/dat-runtime/catalog.json) | 원본2부팅·13스냅샷·MC17 전체323,584바이트의3화면 상주; checked error callback은 body-only | 실제 NET_MESS choice·CLUT·편집; 당시 hide27·입력기 관측1 원인 |

[글리프 예산](../work/scope/japanese-consumer-followup-2026-11-18/font-feasibility/final-v1/catalog.json)은 NEW_MESS 32×32/1,024셀, SK_PV 24×24/700배치 슬롯, MOZI16 16×16/512셀과 S_JIS 1,168맵 슬롯을 분리한다. 272–304는 알려진 380대사에서 사용0회인 원본 비공백 ○셀 33개이며 보호·공유 소비자 검증 전에는 여유 공간이 아니다. 전역 재할당 수·채택된 한글 요구량·실제 상태별 동시 작업집합은 null이다. 본체 대사·기술표의 새 한글 글리프·삽입은 0이다. 브라우저 개발용 글리프·문구는 위 현재 PoC를 따른다. 2026-11-19 추가: 브라우저 블롭은 아웃라인 폰트로 해독됐고(504레코드, 7,896셀) 한글은 미사용 셀 재활용·85~94구 추가·제자리 재포장 후보가 있으나 모두 미적용이다. NEW_MESS는 EE 정적 상주라 한글 상한은 고유 글리프 총수이며 이전 동시 N개 상한은 참고용이다. 간판 7개의 정확한 원문은 모두 null이다. 2026-11-20 사용자 결정: 브라우저 메시지 493건은 번역 범위에 두고 한글은 **미사용 셀 재활용**으로 넣는다(85~94구 추가·제자리 재포장은 채택하지 않음). 후속 PoC에서 셀 명세·개발용 37글리프/5문구 삽입·로더 수용·3문구 표시·선택·복귀를 확인했다. 최종 승인 문구와 런타임 변수까지 포함한 한글 요구량·다른 소비자/flag의 안전한 재활용 증명은 미확정이다. 전체 초안의 315음절 수요는 현재 초안 인계를 따른다.

[로컬 런타임 근거](../work/scope/japanese-consumer-followup-2026-11-18/dat-runtime/catalog.json)를 DAT tail 원문 2개/116위치와 별도로 기록한다. MC17 원본의 상주는 기존 main의 선택 안내이며 NET_MESS 꼬리의 소비를 증명하지 않는다. NTMESS01/0D의 평평한 choice 팔레트는 원본 코드에서 확인한 에러 callback이 body bit1만 요청하는 경로와 연결됐다. 다른 호출자·선택 bit4/8·실제 GS CLUT·출력은 미확정이므로 보이는 선택창 결함이나 전역 미사용으로 판정하지 않는다.

2026-11-18 런타임 이력은 원본 cold boot 2회·스냅샷 13개, 저장 상태 적재·메모리 개입 0회다. 첫 실행은 어댑터 미연결 안내, 두 번째는 새 DEV9 설정과 OS 소켓 차단 아래 로컬 네트워크/설정 메뉴까지 관찰했다. 온라인 접속·정상 플레이의 검증은 아니다. 두 감독·에뮬레이터를 모두 종료했다. 포커스 표본 33,483회 중 PCSX2 침범 0회, 입력 직전 숨김·불활성 guard 26개 통과를 확인했다. 당시 hide() 실패 27회와 입력기 관측 변화 1건은 원인 미확정으로 보존한다. 2026-11-20의 별도 실행·숨김 후 창 관측과 남은 입력기 한계는 [현재 인계](session-handoff-2026-11-20-browser-hangul.md)를 따른다.

DAT 꼬리109·일본어 atlas58·공통 원문2·물리 위치116과 기존 main337블록은 서로 다른 측정 단위다. 11조사군의 활성 index record 1,776개는 목록 수이며 최종 번역량·전체 게임 분모로 합산하지 않는다. 좌표·크롭은 원문 판독 위치로만 사용하고 편집 마스크·한국어 레이아웃·수용량을 뜻하지 않는다.

영어 제외 기록은 [과거 조사 220개 원문](../work/scope/japanese-scope-2026-11-17/English-exclusions.json)에 적용했다.
그림 173곳·이름 슬롯 26개·점수 UI 12개·FF 안내 7개·PRESS 입력 2개는 이 제외 이력의 세부 집계다.
새로 확인한 영어·영문 로고도 원문을 유지한다. [이전 영어 목록](../work/scope/japanese-parallel-resume-2026-11-18/baseline-documents/docs/translation-targets.json)과
[메뉴 PoC](menu-poc.md)는 과거 증거로 남으며 현재 일본어 제품에 채택된 변경을 뜻하지 않는다.

남은 범위는 GRC 전체 소비·상태 52파일과 기존 언어/표현 후보 25파일, 그 파일들과 겹치는 간판/표식 7crop, KOF 컨테이너 2개의 실제 publisher/read·변환·내용·언어, DAT tail 58atlas의 실제 선택 상태·CLUT·편집 경계, DAT main 작은 표식 6관찰, 오프닝 표식 8관찰, TITLE 미판독 조각 1개와 영상 표본 사이 시간·소비 경로다. OROCHI 전반 부분 1·후반 부분 6·NESTS 부분 3을 유지하며 연결 issue·부재 관찰을 더해 세지 않는다. 스페인어 초대장 1참조는 실제 사용자 답변이 없는 보류 상태다. 채택할 한글 요구량·보호 셀·활성 작업집합과 삽입·정상 플레이·제품 자격도 미확정이다.

정식 제품에 채택한 새 번역·제품 빌드는 0이며 모든 제품 입력 자격은 false다. 개발용 브라우저 PoC는 위 현재 인계를 따른다. 정적 영상 원문 판독·로컬 새 부팅·정상 플레이·제품 검증을 구분한다.

다음 조사와 재현 명령은 [현재 인계](session-handoff-2026-11-20-browser-draft.md)와 [현재 상태](scope-status.json)에서 확인한다. 이전 원문 조사의 재현 근거는 [2026-11-18 인계](session-handoff-2026-11-18-consumer-followup.md)와 [당시 통합 검증](../work/scope/japanese-consumer-followup-2026-11-18/integration/validation.json)에 보존한다.
