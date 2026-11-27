# 2026-11-26 남은 번역 범위 조사 배치

사용자 요청은 “남은조사 진행해 가능하면 배치작업으로”다. 새 담당 폴더로 나눈7배치의 원문 판독·정적 소비 경계 조사를 마쳤다. 온라인 제외, 영어/Roman 이름 보존을 유지한다. 전체 오프라인 번역 대상과 분모는 아직 미확정이다.

| 조사군 | 이번 결과 | 남은 경계 |
|---|---|---|
| DAT 작은 표식6관찰 | CHAR 두 변형의 `カケ・・・` 판독; 미판독6→4 | 축제3·사원1; CHAR의 실제 의미/UV/소비 귀속 |
| GRC 원문 후보7관찰 | BG88 map52 머리 장식 영역을 비문자로 판별; 미확정7→6 | BG80/81 간판과 BG88 복장; 해당 원본·소비 경계 |
| TITLE 조각1 | 영어 Latin 언어 판별 | 완전 원문·실제 placement는 null; 원본 보존 |
| MOVIE/OPENING 표식8관찰 | 벽 표식2·재킷 재봉선2를 해당영역 비문자로 판별; 미확정8→4 | 초대장·모자 배지 각2; 정확한 원화/고해상도 일차 자료 |
| OROCHI/NESTS 부분10기록 | Mature 두페이지 판독 상태1건 확정; 부분10→9, 기존 문구 변경0 | OROCHI 전반1·후반5·NESTS3; 가림·시작/끝 구두점 |
| GRC52파일 및 겹치는 메뉴10행 | offline12·shared5·미귀속35; 영어88영역·메뉴 selector 귀속 해결 | 전체 state/CLUT/lifetime52와 scope 미귀속35는 별도 |
| DAT main337+shared tail2 | 실제 loader/format byte와339기록 identity 고정; 신규 제외0 | 오프라인/공유 소비의 완전성; MC17과 NET_MESS tail 구분 |
| DNAS0/1·KDDI95기록 | 인증/HTTPS 상태 선택·콜백 경로 연결; 모두보류 | 전체 root/branch guard 및 loader뒤 공유 render 소비 |
| KOF DAT2개 | 원본6파일·10slice, selector69,376건·명령어1,529개 검증 | 실제 publisher/read·내부분모·변환·일본어 존재 미확정 |

각 행은 서로 다른 단위 또는 겹치는 모집단이다. 파일·관찰·원문 기록·콜백 수를 번역량으로 합산하지 않는다. 현재 frozen index1776기록/11조사군, 온라인 제외495, 잠정 잔여1281을 유지한다.1281은 최종 오프라인 번역단위 수가 아니다. 스페인어 초대장1참조는 실제 사용자 정책 답변 전까지 보류한다.

Mature의 원문 `「まさか・・・血の\n・・・暴走！？」`는 그대로다.9255–9273의19프레임에서 첫페이지→빈 caption4프레임→점1/2/3개→暴→暴走→！를 확인했다. 여기서 줄바꿈 표기는 서로 다른 두 표시페이지를 구분한다. 선택된 두페이지의 판독만 해결했으며 전체 영상의 시간·variant·실제 소비를 닫지 않는다. 대표도 원본 시트를 독립 검토했다.

CHAR의 `・・・`는 보이는 중간높이 원점3개를 Unicode로 표기한 것이다. 원본 문자 인코딩·레이블 의미는 회수하지 않았다. 대표가 두 변형의 カ/ケ 획을 독립 확인했다. 새 확정 소비자 기반 번역단위는0이다.

중요 정정은 MC loader=`0x214c80`, CONTINUE 배경 loader=`0x214c20`의 분리다. BG bit4의 writer는0..3, bit8은0..7이고 BG0C/D 타일은512B다. HATUDOU372는 HATUDOU0/1과 별도이며 MENU_01T376/405·KOF94_GO404의 실제 selector는 미확정이다. 메뉴10행의 영어88영역 판독은 이미 끝난 것으로 반영했다.

KOF dispatcher의 FE0 high-byte 확대 가설은 `0x2546CC` clear와 독립 원본 명령어 재생으로 반증됐다. **containers-batch01/run-v4가 최종**이다. 앞22slot/20handler는 DAT 내부 entry 분모가 아니다. 선언한 난수 후보168건은 모두 거절했지만 난수채움·압축·암호화 또는 일본어 부재를 채택하지 않는다. 다음 질문은 실제 유효한 목적지·수명과 함께 row47/48 또는 KOF 내부LBA를 선택하는 positive publisher/read다.

현재 판독 변경은 [current-source-reading-overlay.json](../work/scope-batches-20261126-103028/integration/current-source-reading-overlay.json)에 있다. 같은32기록의 판독/해당영역 비문자 해결8·전체 원문 미확정24를 구분한다. frozen targets/cohorts와 기존 원문 카탈로그는 덮어쓰지 않았다. 후속 작업은 원본 근거와 이 additive overlay를 함께 읽어야 한다. 원문 판독·소비 귀속·번역 채택·삽입/제품 자격을 분리하며 모든 product_build_input은false다.

검증과 상세 출처:

- [그래픽14관찰](../work/scope-batches-20261126-103028/marks-batch01/report.md):98검사, 이미지18장.
- [GRC 소비 경계](../work/scope-batches-20261126-103028/consumers-batch01/report.md):418검사.
- [KOF 컨테이너](../work/scope-batches-20261126-103028/containers-batch01/report.md): 원본·산식·철회 이력과 최종v4.
- [DAT339기록](../work/scope-batches-20261126-103028/dat-boundary-batch01/report.md): source identity/format bytes 보존.
- [오프닝 표식](../work/scope-batches-20261126-103028/opening-marks-batch02/report.md):82프레임·30native crop·139검사, 이미지12장.
- [영상 부분 원문](../work/scope-batches-20261126-103028/video-partials-batch02/report.md):62프레임·81crop, 입력74/출력181파일 identity, 이미지11장.
- [인증/연결95기록](../work/scope-batches-20261126-103028/dat-routes-batch02/report.md): 입력26개 불변, disasm34·표3·명령어88 확인.
- [대표 독립 CHAR 검토](../work/scope-batches-20261126-103028/integration/CHAR-independent-review.json)·[Mature 검토](../work/scope-batches-20261126-103028/integration/Mature-independent-review.json): 추가3장, 부모 세션 알려진 총12장.
- [통합 결과](../work/scope-batches-20261126-103028/integration/final-v2/stage-result.json)·[검증](../work/scope-batches-20261126-103028/integration/final-v2/verification.json)·[봉인 checkpoint](../work/scope-batches-20261126-103028/integration/final-v2/checkpoint.json).

이번 배치의 원본/기존 증거/도우미 수정, 번역 채택, ISO빌드, PCSX2실행은0이다. 새 영상 프레임은 저장된 원본과 RGB identity로 대조했다. [이전 폰트 실행 검증](session-handoff-2026-11-26-font-runtime.md)과 시험 ISO는 보존하며 새 source scope 완료의 근거로 합산하지 않는다.

다음은 KOF positive publisher/read, GRC35파일의 실제 오프라인 selector, DAT 공유 render 소비를 작은 정적 배치로 좁히는 것이다. 가려진9부분·DAT4·GRC6·오프닝4의 원문은 식별 가능한 추가 원본 근거가 필요하다. 전체 시간coverage·오프라인 번역 분모·한글 수요H·전체 은행 loader·전체 정상 플레이·제품/실기 자격은 별도로 남는다.

최종 통합은 final-v2다. 과거 GRC25/메뉴7 플래그를 현재 미판독 필드에서 분리했으며, 첫 통합 문서의 정확한 바이트는 [아카이브 manifest](../work/scope-batches-20261126-103028/integration/final-v2/previous-integration-docs-manifest.json)에 보존했다. 원문1776기록/11조사군과 채택 판독 결과는 동일하다.
