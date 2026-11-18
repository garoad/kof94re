# KOF ’94 Re-Bout 재개 지점 — 2026-11-17

기록 ID: `kof94.session-handoff.counted-title-prompts.2026-11-17`

사용자 지시 **“번역 대상을 찾는거에 집중해서 진행하자”**를 이어 간다. [원문 목록](translation-targets.md)과 [진행 기록](scope-status.json)의 `menu_text_targets_checkpoint`가 현재 기준이다.

PRESS START·PRESS START BUTTON 원문 2곳·2종을 실제 GAUGE_1 글자 원본과 연결했다. 그림 원문 17개 원본·173곳·100종, 이름 슬롯 26개·572바이트, 점수 결산 바이트 UI 12개, FF 종료 안내 7곳·읽기용 철자 6종은 각각 별도로 집계한다. TITLE 로고 조각 1개는 전체 판독이 남아 있다.

[고정 목록](../work/scope/counted-title-prompts-2026-11-17/reviewed-catalog.json)의 `targets` 173곳·`name_targets` 26개·`byte_targets` 12개·`prompt_targets` 7곳·`counted_prompt_targets` 2곳은 각각 별도 모집단이다. FF의 읽기용 철자는 6종, counted PRESS는 2종이다. `prompt_source_observations`의 과거 PRESS 후보 2개는 변경하지 않았으며 `counted_prompt_source_resolutions`에 새 해결 기록이 있다. `pending_counted_prompt_source_observations`는 빈 목록이다. `source_observations`는 source_text null인 TITLE 조각 1개다. 현재 JSON·Markdown은 제품 빌드 입력이 아니다.

PRESS START(0x4B4868)·PRESS START BUTTON(0x4B4880)의 내용/읽기는 11/18바이트, 합계 29바이트다. 저장된 NUL 2개를 해당 호출에서 읽지 않는다. GAUGE_1.GRC의 실제 선택 글자 11개를 타이틀 초기화→파일 조회/해제→일반 큐→공통 텍스처 업로드/TEX0 연결로 확인했다. 첫 글자 큐는 0x50이며 −5는 정점 Z다. 같은 필드의 반복 호출을 문구 수에 추가하지 않는다. 16/32바이트 검사 창은 쓰기 가능한 용량이 아니다. 원본 인덱스 회색조 보기와 제한 정수 명령 모델은 실제 RGB/애니메이션/정상 플레이 검증이 아니다.

FF 안내 7곳의 내용 100바이트·FF 포함 읽기 107바이트·앞뒤 공백 17바이트·FIX 글리프 24개도 보존했다. 그림 17개 원본·173곳·100종과 글꼴 공급 원본 3개를 혼동하지 않는다. GAUGE_1 전체 콘텐츠 조사도 아직 남아 있다.

다음은 TITLE 로고 전체 조합과 아직 판독하지 않은 공통 UI·영상 원문이다. 전체 번역 분모 null·GRC 콘텐츠/소비 미확정 52개·기존 메뉴 미확정 10행·두 MENU_01T 분기를 유지한다. 전체 화면/상태/참조·팔레트·공급/적재/교체 수명·한국어 글꼴과 재삽입 범위는 미확정이다.

이번 `queries/`와 producer는 고정 기록에 묶여 있다. 후속 조사 도우미·증거는 새 work 폴더에서 만든다. 이전 파일 12,505개·mtime·Git 인덱스·스테이징을 보존하며 원본·카드·상태·도우미·증거를 수정하지 않는다. Git staging/reset/commit을 하지 않는다. PCSX2·OCR·제품 빌드·번역 채택·새 테스트 실행은 0이다. PCSX2가 필요하면 [AGENTS.md](../AGENTS.md)와 [백그라운드 실행 안내](pcsx2-background.md)의 숨김 실행·PID 대상 입력을 따른다. 앱 활성화·전역 입력기 전환을 하지 않는다.

[원문 보기](../work/scope/counted-title-prompts-2026-11-17/gallery.html) · [체크포인트](../work/scope/counted-title-prompts-2026-11-17/record.json) · [검증](../work/scope/counted-title-prompts-2026-11-17/validation.json)

```sh
.venv/bin/python -B work/scope/counted-title-prompts-2026-11-17/checkpoint.py verify-final
```

과거 문서 checker를 현재 문서 대상으로 재실행하지 않는다. 변경 전 문서 7개는 이번 `baseline-documents/`에 보관돼 있다.
