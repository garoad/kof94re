# 일본어 원문 조사 확장 인계 — 2026-11-18

현재 방향은 [사용자 결정](../work/scope/japanese-scope-2026-11-17/decision.json)의 일본어 중심·영어 원문 보존이다.
활성 원문·상태는 [현재 목록](translation-targets.md), [상태 JSON](scope-status.json),
[새 체크포인트](../work/scope/japanese-source-expansion-2026-11-18/integration/checkpoint.json)와 [검증](../work/scope/japanese-source-expansion-2026-11-18/integration/validation.json)에 있다.
수치·출처·소비 한계·보존 방식은 [독립 검토](../work/scope/japanese-source-expansion-2026-11-18/integration-review/candidate-review.json)에서도 확인했다.
이전 [동일 날짜 인계](session-handoff-2026-11-18.md)는 당시 완료 기록으로 보존한다.

일본어 중심·영어 원문 보존 방향을 적용했다. 대사 378참조, 기술표 324필드, 브라우저 메시지 493레코드, DAT 일본어 337블록, 오프닝 배너 2곳, 구조화 제목·HTML 3필드를 각각 원문 증거와 연결했다. OROCHI 전반 일본어 완전 전사 62개·부분 전사 0개·미판독 1관찰; OROCHI 후반 일본어 완전 전사 65개·부분 전사 6개; NESTS 일본어 완전 전사 99개·부분 전사 3개. 기호만 있는 반응은 각 영상의 보호 항목으로 따로 기록했다. 서로 다른 단위의 합계와 전체 게임 번역 분모는 선언하지 않는다. 이번 확장에서는 DAT 꼬리109개를 모두 분류하고 공유 선택 원문2개·116물리 위치를 연결했다. DAT에서 새 고유 철자는0개다. GRC 일본어 포함 출시 안내1블록과 글꼴·맵2자료를 별도로 기록했다.

| 조사군 | 확인한 원문 단위 | 원문·검증 기록과 한계 |
|---|---:|---|
| 대사 | 378 | [원문](../work/scope/japanese-scope-2026-11-17/dialogue-membership.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/integration/memberships-validation.json) — 승리 234·엔딩 58·스토리 85·일본어 초대장 1. 기존 380참조 중 영어 1 제외·스페인어 1 정책 보류. |
| 기술표 | 324 | [원문](../work/scope/japanese-scope-2026-11-17/skill-membership.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/integration/memberships-validation.json) — 제목 87·기술명 172·입력 설명 65. 26스트림·444행·283개 원본 글리프 검토와 구분. |
| 브라우저 메시지 | 493 | [원문](../work/scope/japanese-scope-2026-11-17/message-membership.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/integration/memberships-validation.json) — 580개 숫자 키의 언어 분류. 기타 비공백 42·공백 45. 마크업·서식·이스케이프 보호. |
| DAT main 그림 원문 | 337 | [원문](../work/scope/japanese-parallel-resume-2026-11-18/dat-catalog/catalog.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/dat-catalog/validation.json) — 315면: 확정 215·제외 94·미해결 6. 원문 철자 141개. 미해결 면의 확정 블록도 보존. 꼬리 109개는 면 분모 밖. |
| MOVIE·OPENING | 2 | [원문](../work/scope/japanese-parallel-resume-2026-11-18/opening-final/catalog.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/opening-final/validation.json) — 각 영상의 全日本異種格闘技大会. 철자 1개·출현 2곳. 382개 표본 스크리닝; 작은 표식 8관찰 미확정. |
| 저장 제목·로컬 HTML | 3 | [원문](../work/scope/japanese-parallel-resume-2026-11-18/nf-final/catalog.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/nf-final/validation.json) — 일본어 포함 ICON.SYS 제목 2개·HTML 본문 1개. 전각 Roman NF 저장 제목 1개 제외. 기존 카드 정적 비교 2개. |
| OROCHI 전반 300초 미만 | 완전 62 / 부분 0 / 미판독 1 | [원문](../work/scope/japanese-parallel-resume-2026-11-18/orochi-first/catalog.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/orochi-first/validation.json) — 선별 원본 화면과 기존 보충 프레임 판독. 준비·해시 검증·직접 판독·전 프레임 범위를 분리. |
| OROCHI 후반 300초부터 | 완전 65 / 부분 6 / 보호 기호 1 | [원문](../work/scope/japanese-parallel-resume-2026-11-18/orochi-last-finish/catalog.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/orochi-last-finish/validation.json) — 혈의 폭주·오로치 혈의 맹약 카드와 대사 화면. 잘린 끝부분·미판독 관찰은 별도 보존. |
| NESTS | 완전 99 / 부분 3 / 보호 기호 1 | [원문](../work/scope/japanese-parallel-resume-2026-11-18/nests-terminal/catalog.json) · [검증](../work/scope/japanese-parallel-resume-2026-11-18/nests-terminal/validation.json) — 기존 전사 73개와 새 후반 판독을 연결. 부분 원문과 보호 기호만 있는 반응 화면은 일본어 완전 전사 수와 분리. |
| DAT tail 공통 선택 원문 | 공통2 / 물리116 | [원문](../work/scope/japanese-source-expansion-2026-11-18/dat-tails/catalog.json) · [검증](../work/scope/japanese-source-expansion-2026-11-18/dat-tails/validation.json) — はい·いいえ 각58위치. 기존 main 각64동철자; 새 고유 철자0. main337블록과 다른 단위. 정상 플레이·CLUT·편집 미확정. |
| GRC 추가 일본어 그림 | 1 | [원문](../work/scope/japanese-source-expansion-2026-11-18/grc/catalog-final-v2/catalog.json) · [검증](../work/scope/japanese-source-expansion-2026-11-18/grc/catalog-final-v2/validation.json) — 2004年12月末発売予定. 숫자·영문 로고 보호. KOF94_GO 원본 좌표·바이트 확인; 실제 selector/소비 미확정. |

| 저장 자료 조사 | 모집단·결과 | 남은 경계 |
|---|---|---|
| [DAT 꼬리](../work/scope/japanese-source-expansion-2026-11-18/dat-tails/catalog.json) | 109꼬리: 일본어 atlas58·숫자/기호51·미해석0 | 정상 플레이·flat source palette2·편집 경계의 연결 issue3개 |
| [역사 GRC 집합](../work/scope/japanese-source-expansion-2026-11-18/grc/catalog-final-v2/catalog.json) | 52파일·메뉴10행 overlap. 기록된 후보 미확정25 | 전체 소비/상태 미확정52; 관찰 밖 원문·font bank·tail·strip |
| [KOF_0000/0001](../work/scope/japanese-source-expansion-2026-11-18/kof-containers/catalog.json) | 2컨테이너·1,259,602,843바이트 identity 확인 | 실제 selector·변환·내용·언어·내부 분모 |

DAT 꼬리109개·1,159,168바이트는 숫자·기호 글리프51개와 NET_MESS 선택 atlas58개다. はい·いいえ는 각각58저장 위치를 갖는 공통 원문2개이며 기존 main에도 각64블록의 같은 철자가 있다. 새 고유 철자0개와 추가 물리 위치116곳을 구분한다. 기존 main315면·337블록과 꼬리 바이트는 겹치지 않는다. 109꼬리·58atlas·262전송 면·2공통 문구·116블록을 합산하지 않는다. NTMESS01/NTMESS0D의 같은P8와 평평한 원본RGB는 실제 선택·CLUT 표시 확인 과제로 남겼다.

GRC52파일은 전체80에서 WDEM27과 기존 NEW_MESS provider1을 뺀 정확한 집합이다. 기존 메뉴10행은 모두 이 집합과 겹치며 영어88블록을 연결했다. GRC 영어146블록/16파일은 기존 보호 증거의 재사용이다. KOF94_GO의2004年12月末発売予定는 고정 숫자2004/12와 영문 로고를 보호하는 그림1블록이다. MOZI16/S_JIS의 적재·맵·글리프 연결은 고정 문구 수에 포함하지 않는다. 미확정25파일은 기록된 원문 관찰·표현 후보의 언어/해석 수이며 파일 전체의 언어 분류 완료를 뜻하지 않는다. 52파일의 전체 소비·상태 범위는 계속 미확정이고 검토 밖 tail/font bank/strip을 보존한다.

KOF 두 컨테이너는 전체1,259,602,843바이트의 원본·compiled lookup metadata와 일반 읽기 경로를 확인했다. 실제47/48selector·변환·내부 엔트리·언어는 미확정으로 유지한다. raw 서명 후보 검증은 그 후보에만 적용한다.

남은 범위는 GRC 전체 소비·상태52파일과 기록된 언어/표현 후보25파일, DAT tail의 정상 플레이·두 평평한 원본 팔레트·편집 경계, DAT main 작은 표식6관찰, 오프닝 표식8관찰, KOF 컨테이너2개, TITLE 미판독 조각1개와 영상 표본 사이 시간·소비 경로다. OROCHI 전반 미판독1관찰, 후반 부분 원문6개·연결 issue4개, NESTS 부분 원문3개는 기존 원문에서 보존한다. 부분 원문·미판독·연결 issue·부재 관찰은 겹칠 수 있어 합산하지 않는다. 스페인어 초대장1참조는 실제 사용자 정책 답변이 없는 보류 상태다. 한국어 글리프·삽입·정상 플레이와 전체 게임 번역 분모도 미확정이다.

대사·필드·레코드·물리 블록·공통 문구·글리프·파일·영상 화면의 수는 서로 다른 단위다.
기존 아홉 조사군의 원문과 부분 전사·미판독·보호 기호는 그대로 연결했다.
전체 게임 번역 분모는 null이며 새 번역·제품 빌드·PCSX2 실행은 0이다.
스페인어 초대장 정책은 실제 사용자 답변이 없는 보류 상태다.

각 조사 도우미와 재현 방법은 아래 기록에 있다. 생성은 새 출력 폴더에서만 수행한다.

- [dat-tails](../work/scope/japanese-source-expansion-2026-11-18/dat-tails/summary.md)
- [grc](../work/scope/japanese-source-expansion-2026-11-18/grc/catalog-final-v2/summary.md)
- [kof-containers](../work/scope/japanese-source-expansion-2026-11-18/kof-containers/summary.md)

현재 결과의 읽기 전용 검증은 다음 명령을 사용한다.

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python work/scope/japanese-source-expansion-2026-11-18/dat-tails/verify_sealed_outputs_v1.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python work/scope/japanese-source-expansion-2026-11-18/integration/prepare_checkpoint_v2.py --verify
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python work/scope/japanese-source-expansion-2026-11-18/integration/project_documents.py --verify
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python work/scope/japanese-source-expansion-2026-11-18/integration/verify_checkpoint.py --verify
```

과거 문서 투영 검사기는 당시 문서 아카이브에 대한 이력이다. 현재 문서에는 위 새 검사기를 사용한다.
[보존 기준](../work/scope/japanese-source-expansion-2026-11-18/upstream-identities.json)에 등록한 기존 파일 14,001개와
[문서 원본](../work/scope/japanese-source-expansion-2026-11-18/baseline-documents/manifest.json), 새 동결 증거는
[최종 보존 검증](../work/scope/japanese-source-expansion-2026-11-18/integration/final-preservation.json)에서 SHA256·mtime으로 확인한다.
기존 인계·도우미·ISO·BIOS·제품·Git index·스테이징은 이 확장에서 변경하지 않았다.

[AGENTS.md](../AGENTS.md)의 요청 크기·이미지 배치·병렬 기준을 적용한다.
각 에이전트에 좁은 목표와 별도 새 폴더를 배정하며 공유 문서는 부모가 갱신한다.
부모는 상속된 이미지 47장 이후 추가 이미지를 첨부하지 않았다.
이번 새 DAT 세션의 이미지 첨부는5장, GRC 세션은8장, 독립 정적 검토는0장이다.
한 세션은 20장 이내로 계획하고 30장 전에 저장·교체하며 대량 이미지·Base64를 보고에 붙이지 않는다.

PCSX2 후속 검증은 [백그라운드 지침](pcsx2-background.md)을 따른다.
새 격리 폴더·PID 전용 입력·숨긴 창의 저장 상태 Screenshot.png를 사용하고 종료 후 포커스 로그를 확인한다.
저장 상태 재사용은 적재 이력을 기록하며 새 부팅·정상 플레이와 구분한다.

다음 작업: GRC의 기록된 미확정 후보와 실제 source lookup/소비 경계, KOF selector/요청 writer, 영상 부분 원문·시간 경계를 먼저 구별한다. DAT tail의 정상 플레이·CLUT·편집 제약과 한국어 글리프/삽입 조건은 별도로 검증한다. 독립 정적 조사는 새 좁은 병렬 세션으로 나누고 공유 기록은 부모가 통합한다.
