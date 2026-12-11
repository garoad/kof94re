# 2026-12-04 문구 보존 4행 배치 후보 검증

[Neo 배치·처리량 인계](session-handoff-2026-12-04-neo-layout-rate.md)의 배치 후보 작업을
이어받았다. 사용자 결정은 `work/translation-resume-20261204-01/wording-preserving-four-row-decision.json`:
문구·공백·기존 LF를 보존하고 4행 배치를 조사한다. LF→공백 변환(미승인), 새 native 공백 셀(0),
사람의 최종 배치·배포 승인(없음)이다.

## 결과

`four-row-local/candidate-01/`의 후보를 새 독립 검증기
`four-row-local/verify_four_row_layout.py`(기존 `layout-candidate/verify_layout.py` 사본,
5개 ID만 행 한도4·시작행27·creator rebase 요구로 분리)로 검증했다.

- 상태 `PASS_CONDITIONAL_MECHANICAL_ONLY`: 9,605 checks·오류0·음성 프로브6종 모두 거부.
- 378항목·518쪽, 변경 86쪽(84항목). **기존 LF 삭제0**, 추가 LF91(모두 기존 공백 뒤, 강제 분할0).
- 비LF 글자·공백·`[LAYOUT_RESET]`140개 보존, 12,179셀(공백2,082), 599 코드포인트. 최대 행 17셀.
- 이전 3행 후보(LF5개 삭제)는 보존했고 이 후보는 별도 파생본이다.
- 해시: verification.json `42869412a0a98bf1…`, layout-translations.json `0d2a515e88e2512d…`,
  layout-plan.json `e077fe633ebfec9b…`, verify_four_row_layout.py `e75e40577994ec50…`.

4행이 필요한 승리 5건(dlg.004a4bb0·4c70·4cb0·61b0·71f0)은 각각 `전사가`·`진공의`·`불과해!`·
`하지만`·`실력으로는`처럼 3–6셀 짧은 줄이 생긴다. 승리 시작 row29 대신 row27(CE11)이 필요하다.

## 한계 (미완료)

- row27/CE11 조건은 후보 가정이다. 승리 creator(`0x1ea020`–`0x1ea14c` 명령 발췌는
  `victory-creator-instructions.json`)에서 CE=11 재설정이 5개 ID에만 안전하게 적용되는지,
  다른 장면·scale·anchor와 겹치지 않는지는 확인하지 않았다.
- serializer 통합·새 ELF/ISO 빌드·숨긴 PCSX2 회귀·사람 승인·배포는 모두 하지 않았다.
  PCSX2 실행0회, 소스·폰트·번역 변경0.

## 다음

1. 5건의 4행 모양(짧은 줄 포함)에 대한 사용자 판단.
2. 승리 creator의 row27 재기준 적용 가능성을 정적으로 확인(조건·부작용·ELF 패치 지점).
3. 승인 시 원본 기반 serializer·완전 Expected Write 빌드, 이후 숨긴 백그라운드로
   초대장·긴 대사·승리 5건·main32/SK 회귀 (규칙: `tools/pcsx2_runtime_background.py`, 새 `work/` 폴더).
