# 2026-11-26 텍스트·이미지 범위

사용자 결정은 “일단 텍스트와 이미지만 대상으로하자”다. 오프라인 일본어 텍스트와 비디오가 아닌 이미지/타일/네이티브 스프라이트만 한글화 대상으로 둔다. 온라인 제외와 영어/Roman 이름 보존은 유지한다. 스페인어 초대장 언어 정책은 별도 보류한다.

영상 MOVIE/OPENING·OROCHI/NESTS는 원본 그대로 보존한다. 영상의 일본어 자막·대사·작은 표식 판독, 시간/variant/소비 coverage, 자막 합성·영상 재인코딩 및 영상QA는 활성 과제에서 제외한다. 동일한 문구가 독립된 게임 텍스트나 이미지에도 존재하면 그 별도 자원은 유지한다.

| frozen 원문 인덱스 | 기록 수 |
|---|---:|
| 보존한 원문 전체 | 1776 / 11조사군 |
| 기존 온라인 제외 | 495 |
| 새 영상 제외 | 238 (opening2·orochi-first63·orochi-last71·nests102) |
| 제외 합계 | 733 |
| 텍스트·이미지 잠정 잔여 | 1043 |

1043은 최종 번역단위 수가 아니다. 대사378·기술표324·DAT337·저장제목1·공통tail2·GRC추가1의 서로 다른 원문 단위를 유지한 인덱스 수다. 공유/온라인 소비 경계가 남은 DAT339, GRC35파일의 실제 오프라인 selector 및 전체state52, 미판독 DAT4·GRC6과 KOF2컨테이너의 내용 유형/실제read가 남아 있다. KOF와 출처불명 자원을 영상으로 추정해 제외하지 않는다.

[범위 결정](../work/text-image-scope-20261126-132119/decision.json)·[누적 원문 범위 overlay](../work/text-image-scope-20261126-132119/scope-overlay.json)·[원문 판독 projection](../work/text-image-scope-20261126-132119/reading-projection.json)·[정책 검증 보고](../work/text-image-scope-20261126-132119/report.json)·[현재 결과](../work/text-image-scope-20261126-132119/stage-result.json)·[봉인 checkpoint](../work/text-image-scope-20261126-132119/checkpoint.json). 원문/기존작업의 정확한 바이트는 [변경 전 manifest](../work/text-image-scope-20261126-132119/baseline/manifest.json)에 보존했다.

기존 targets1776/cohorts11, source identity9필드와 판독 사실은 변경하지 않았다. 원문 판독32관찰 중 영상18은 비활성, 비디오가 아닌14관찰은 유지한다. 이전 [7배치 조사](session-handoff-2026-11-26-scope-batches.md)와 [폰트 실행](session-handoff-2026-11-26-font-runtime.md)은 역사 근거로 보존한다. 영상 제외는 기술적 판독/삽입 완료가 아니며 텍스트·이미지 원문 분모/H/전체은행loader/전체정상플레이/제품 자격은 미완료다. 이번 신규 번역·글리프·ISO·PCSX2실행은0이다.
