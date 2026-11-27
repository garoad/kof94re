# 2026-11-27 잔여 텍스트·이미지 조사

현재 범위는 오프라인 일본어 텍스트와 비영상 이미지다. 온라인·영상은 제외하고 영어와 Roman 이름을 보존한다. 이번 배치는 조사이며 새 번역·ISO·제품 빌드는 없다.

## 확정된 변화

- 한국 배경 KOREA1/2/3의 texture08에서 `SNKネオジオ`, `SNKプレイモア`를 독립 판독했다. 원문2개·물리 출현6개·팔레트 형태12개다. KOREA1은 실제 대전 RAM까지 연결했지만 표식의 polygon/UV·최종 화면 노출, 다른 변형과 브랜드 번역 정책은 남는다. 영문 로고와 URL을 보존한다.
- GRC 추가11파일의 실제 파일명·selector·bounded root를 연결해 offline19/shared12/미귀속21로 좁혔다. 이어서 정상 네오지오 모드 이탈리아 대전의 BG05(physical84)를 원본 selector→Ncmd→완료 flag→압축·해제 데이터 상주에 연결해 **offline20/shared12/미귀속20**으로 갱신했다. 전체52파일의 모든 소비·상태는 별도 미완료다.
- BG05의 원본 압축147,513바이트는 EE `0xB0AC40`, 해제408,832바이트는 `0x92F440`에서 전체 일치한다. 이 loader는 `0x21E1A0`의 순수 decode 경로다. 다른 GRC의 `0x21E350` first-word clear를 적용하지 않는다. 원문 word와 기존 증거를 보존했다.
- DAT의 옛 공동조건 해석을 정정했다. high gate가0이 아니면 status1/9 검사로 가며, high gate0·메인 mode bit40이면 별도 플레이어 처리로 간다. `0x53C480`은 입력 버튼이 아니라 메인 모드 플래그다. 조건부 상태 등록→KDDI loader→소비예약과 DNAS validity producer·parent selector를 추가 연결했다. high gate의 실제 정상 producer와 전체 root는 미해결이므로 DAT339 및 인증/HTTPS95를 계속 보류하며 추가 제외하지 않는다.

## 배경 그림 판독 범위

BG_BIN30파일에서 texture575개·팔레트1,150개를 추출하고 unchanged roundtrip을 검증했다. 기존 대표6파일146texture 이후 오프라인427texture를 정리해, 이전 indices와 같은100개를 재사용하고 나머지327물리texture의251고유indices를7시트로 screening했다. NETWORK.BIN의2texture는 온라인 제외 범위다. 추가36native slot과 좁은한자ROI를14첨부로 판독했다.

이 추가 배치에서 새 확정 일본어는0이다. 중국 배경의 `拳皇`, `拾周年記念`, `上海拳皇`, `記念大会` 등은 원문 조각을 기록했으나 중국어/일본어 귀속이 미정이다. 콘솔의1–3px 글자, 일부 낙서·광고 작은 글자도 미판독이다. **573개 오프라인texture screening은 전체 언어·팔레트·화면 판정 완료를 뜻하지 않는다.** 팔레트1 변형·polygon/UV·mode별 노출을 남긴다.

## 원문 목록과 남은 작업

기존 원문 인덱스1,776기록/11조사군, 온라인495+영상238=제외733, 잠정잔여1,043기록은 유지한다. 새 일본어2개는 확인된 **원문 관찰**로 별도 overlay·CSV에 채택했다. 소비자가 정의하는 번역 단위와 최종 문구로 채택한 것이 아니므로 기존 인덱스와 최종 번역 분모에 임의 합산하지 않는다. 최종 오프라인 번역 분모는null이다.

| 남은 모집단 | 미해결 경계 |
|---|---|
| GRC 미귀속20·전체상태52 | 남은root, 선택·팔레트·출력·lifetime |
| KOF 두 컨테이너1,259,602,843B | 실제 이름/numeric sector 선택·성공read·내부텍스트/이미지·소비 |
| DAT339·그중인증/HTTPS95 | 정상high-gate producer·전체root·개별selector·공유buffer lifetime |
| DAT 표식4·GRC 표식6 | 정확한 원문과 언어·소비 귀속 |
| BG_BIN30 | 한자언어·작은글자·팔레트1·최종화면·브랜드문구 |
| 본문378·기술표324 | 소비문맥·번역·채택한글수요H·전체한글은행loader·재삽입·오프라인QA |

MENU_S4·S3의 named load와 callback publisher는 확장했으나 정상 오프라인 root가 아직 없다. 긴 LUI/ADDIU 검색의 잘못된 주소 쌍도 반증했다. 해당 후보를 새 귀속 근거로 재사용하지 않는다.

## 런타임 증거와 한계

이번 remaining-find 단계의 원본 새 부팅은 Local VS와 NeoGeo2회이며 상태 적재·RAM 쓰기는0이다. NeoGeo는 MAIN MENU→NEOGEO MODE→GAME SELECT→팀·순서선택→이탈리아 Joe Higashi 거울대전까지 관찰했다. 순서선택의 중앙 흰 사각형은 원인 미정으로 보존한다. 라운드·플레이스루 완료나 한글패치 제품 검증을 주장하지 않는다.

NeoGeo의 단일 read-only PINE 관찰은20,151poll·258고유Ncmd descriptor이며 KOF extent 겹침은0이다. 관찰 부재는 KOF 제외 근거가 아니다. PINE token은첫8슬롯을 표본 관찰했으며 초기 nonzero1건이 있었다. 저장 순간6개는32슬롯 전부0이고, 설치IOP5모듈×6상태는 원본명령·relocation과 일치했다. 단순히 FILEIO 전체가 비활성이었다고 확대하지 않는다.

NeoGeo 종료코드0·감독/에뮬레이터두PID없음·포커스7,107표본/침범0·hide실패9를 확인했다. 입력은 격리PID에만 전송했다. 입력기 전후변화1건과 전체타임라인의변화는 보존하며 전역입력기변경·앱활성화 명령은 사용하지 않았다. PINE의Broken pipe와 종료로그 사이의 정밀한 시각순서는 로그만으로 독립확정할 수 없다. 이전 실패·원본·도우미·해시기준은 수정하지 않았다.

## 근거

- [통합 결과](../work/remaining-followup-20261127-02/integration/stage-result-v2.json), [기존잔여CSV](../work/remaining-followup-20261127-02/integration/remaining-sources.csv), [새원문관찰CSV](../work/remaining-followup-20261127-02/integration/additional-source-observations.csv), [미귀속GRC20](../work/remaining-followup-20261127-02/integration/pending-grc-files.csv)
- [BG_BIN추출·상주](../work/remaining-find-20261127-091144/bg-bin/report.md), [독립일본어판독](../work/remaining-find-20261127-091144/japanese-review/report.md), [추가배경판독](../work/remaining-followup-20261127-02/bg-visual/report.md)
- [GRC추가11root](../work/remaining-find-20261127-091144/grc-rest/report.md), [남은named-root](../work/remaining-followup-20261127-02/grc-roots/report.md), [BG05정상런타임](../work/remaining-followup-20261127-02/grc-bg05-runtime/report.md)
- [DAT분기·parent교정](../work/remaining-followup-20261127-02/dat-roots/report.md), [KOF의IOP경로](../work/remaining-find-20261127-091144/kof-io/report.md), [설치IOP소스연결](../work/remaining-find-20261127-091144/kof-snapshot/report.md)
- [NeoGeo분석](../work/remaining-followup-20261127-02/runtime-analysis/review.json), [독립런타임검토](../work/remaining-followup-20261127-02/runtime-review/report.md), [LocalVS최종검토](../work/remaining-find-20261127-091144/runtime-review/report-v2.md)
- [최종검증](../work/remaining-followup-20261127-02/integration/verification.json), [체크포인트](../work/remaining-followup-20261127-02/integration/checkpoint-v2.json), [봉인해시](../work/remaining-followup-20261127-02/integration/sealed-manifest.json)

독립 조사·판독은 새 폴더와 좁은 새 에이전트 세션으로 계속 나눈다. PCSX2는 한 담당자가 순차 실행하고, 사용자 화면·포커스를 가져오지 않는 백그라운드 규칙을 따른다.
