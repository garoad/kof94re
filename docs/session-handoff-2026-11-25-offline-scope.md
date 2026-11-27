# 온라인 모드 제외·오프라인 한글화 범위 — 2026-11-25

사용자의 **“그럼 온라인모드는 대상에서 제외하자”**를 [현재 범위 정책](../config/localization-scope.json)에 채택했다. 일본어 중심·영어/Roman 이름 보존 방향은 유지한다. 범위 선택은 번역 승인·제품 완성·배포 승인이 아니다.

## 현재 대상과 제외

본체 대사·기술표·오프라인 메뉴/그림·영상의 일본어와 미확정 소비 경계를 조사한다. NF/NetFront 브라우저, NTGUI 네트워크 설정, DNAS/실패 HTML, MMBB 외부 콘텐츠, 로컬 SAMPLE1 진단, NF 구점/편집/저장 입력 QA는 제외한다. 온라인 메뉴를 삭제하거나 비활성화하는 코드 변경은 하지 않았다.

원문1,776개/11조사군은 그대로 보존한다. [별도 범위 오버레이](../work/offline-scope-20261125-131612/source-filter/scope-overlay.json)에서 확인된 온라인 원문495개를 제외했다: MESSAGE493개, 네트워크 설정 저장 제목 `.000.icon-title`, SAMPLE1 본문1개다. `.000`은 원본 `/CNF/ICON.SYS;1`과 새 NTGUI `/BWNETCNF/icon.sys`의 바이트 일치로 연결했고, 별도 게임 저장 제목 `.206`은 유지했다. 잠정 잔여1,281개는 이질적인 원문 인덱스이며 **최종 오프라인 번역 분모는 null**이다. DAT337개·공유 선택 꼬리2개는 실제 소비 경계를 확인할 때까지 유지한다.

기존 catalog 밖 NTGUI334슬롯/303비공백/277고유 표 및 NF profile3개·DNAS fallback2개 물리 원문도 온라인 후속 과제에서 제외한다. 기존 원문 기록에 새로 채택하거나 번역하지 않았다. [과제 제외 기록](../work/offline-scope-20261125-131612/source-filter/online-task-retirement.json)은 당시 미완료와 현재 범위 제외를 구분한다.

## 보존한 결과와 산출물

이전 브라우저493초안·한글 뱅크·개발/별칭 ISO·카드·상태·도우미·봉인은 보존한다. 해당 ISO는 현재 오프라인 제품이나 활성 개발 결과로 승격하지 않는다. 새 번역·제품 채택·ISO 빌드·PCSX2 실행은 모두0이다.

[이전 브라우저 인계](session-handoff-2026-11-25-browser-offline.md)의57캡처·새 부팅3·포커스130,785/침범0은 당시 범위의 증거다. 범위 변경 전 현재 문서6개의 바이트는 [baseline](../work/offline-scope-20261125-131612/baseline/manifest.json)에 보존했다. 이전 검증기는 그때의 문서/범위를 전제로 하므로 바뀐 현재 문서에 그대로 실행해 새 범위 판정으로 사용하지 않는다. 원본 증거의 해시와 당시 검증 결과는 보존한다.

KOF94 RE-BOUT의 MMBB 사용 및 서비스2011-06-30 종료는 [공식 출처 조사](../work/online-service-history-20261125/REPORT.md)에 있다. [KDDI 발표](https://www.kddi.com/corporate/news_release/2011/0210/)와 [SNK 안내](https://game.snk-corp.co.jp/official/kof94/mmbb/network06.html)를 확보했다. 호스트 DNS/HTTPS 실패와 이전 네트워크 차단 DNAS 오류는 이 종료 공지와 별도 관찰이다.

## 다음 구분 작업

원본 story.ja.000(dlg.004cf4c0)의 1개 FFFE 경계에서 페이지 재개 caller와 NEW_MESS dispatch를 먼저 연결한다. 고정 원본의 두 쪽·진행 입력·커서 초기화/이전 쪽 삭제·99번 atlas 상주를 확인한 뒤, 이 근거에 묶은 본체 대사 한글 수요·공급 설계로 진행한다.

[오프라인 다음 단계 검토](../work/offline-scope-20261125-131612/offline-next-review/recommendation.json)에서 기존21-site 버퍼 조사를 반복하지 않고 이 페이지 경계를 먼저 좁히도록 정했다. 현재 확인한 대사378참조·기술표324필드는 유한 원문 수치다. 본체 전체 한글 수요는null, 검증된 재할당 셀은0이다. 33개 placeholder나 조건부 셀 상한은 실제 공급으로 채택하지 않는다. 공유 NEW_MESS/MC/CONT/BG/LOGO 자원은 파일명이나 온라인 진입에서 보였다는 이유만으로 제외하지 않는다.

본체의 원문/소비 전수 경계, 한글 수요·공급·삽입, 번역·문구/배치 승인, 오프라인 정상 플레이 및 제품/배포 검증은 미완료다. 다음 새 빌드는 원본에서 시작하고 온라인 전용 영역을 보존하며, 공유 영역의 오프라인 쓰기 경계를 먼저 확인한다.

현재 [체크포인트](../work/offline-scope-20261125-131612/integration/checkpoint.json)와 범위 정책/소스 오버레이가 활성 기록이다. 공유 문서·상태 반영은 대표 에이전트가 맡고, 원문 범위 및 다음 단계는 독립 에이전트가 별도 새 폴더에서 검토했다.
