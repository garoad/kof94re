# 브라우저 오프라인 설정·메뉴 소비 검증 — 2026-11-25

현재는 [온라인 모드 제외 후 오프라인 범위](session-handoff-2026-11-25-offline-scope.md)를 따른다. 아래 증거·수치·미완료 과제는 범위 변경 전 이력으로 보존하며 온라인 후속 QA는 활성 과제가 아니다.

원본 NTGUI에서 설정을 저장하고, 정상 본체 메뉴를 거쳐 NF가 이를 다시 읽어 사용가능한 `せってい1`로 표시하는 경로를 확인했다. 같은 개발 ISO를 유지했으며 새 문구·원문 채택·ISO 빌드·제품/배포는 0이다. 온라인 인증은 외부 네트워크 차단 아래 DNAS −612로 끝났다. 별도 부팅 별칭 진단에서는 실제 `SAMPLE1.HTM`을 표시했지만 편집 필드에는 도달하지 않았다.

현재 기준은 [체크포인트](../work/browser-offline-20261125-075601/integration/checkpoint.json), [화면 갤러리](../work/browser-offline-20261125-075601/integration/gallery.html), [단계 봉인](../work/browser-offline-20261125-075601/integration-v2/evidence-manifest.json)이다. [11월24일 일본어 보존 인계](session-handoff-2026-11-24-browser-native-bank.md)의 빌드·픽셀 결과는 당시 증거로 유지한다.

## 고정 산출물과 실행 범위

- Canonical 개발 ISO: `work/browser-consumers-20261124-125737/build/native-bank-v2/browser-private-bank.iso`, SHA256 `a3a4b2d9df62793c9431d222c30805a296a2eaea057cb24954a50032b67a40d5`. 기존 `native-bank-v2`를 재사용했다.
- 별칭 진단 ISO: `work/browser-consumers-20261124-125737/build/alias-native-v1/browser-alias-diagnostic.iso`, SHA256 `e43225d344d39bfac0a65f4bc13d3b25f074e04aa7930fd7132141a014dc8321`. SLPS 부팅 항목만 별칭이며 NF/INI/bank는 같다. 정상 원래 진입 증거로 합산하지 않는다.
- 초안493·숫자값580·RAM표585·원본 글꼴1,434,984바이트/7,896스트림·private32KB/원래 미정의316코드 정책을 유지했다. 원문 catalog1,776/11조사군과 MESSAGE493의 원문 필드9개는 바꾸지 않았다. 전체 게임 번역 분모는 null이다.
- 세 실행은 각각 새 부팅이며 저장 상태 적재0·RAM 개입0·새 ISO 빌드0이다. 상태 파일은 캡처와 읽기 분석에만 사용했다.

| 실행 | 분류 | 캡처 | 입력 묶음/키 | 감독+입력 포커스 표본 | hide false |
|---|---|---:|---:|---:|---:|
| `normal-01` | 정상 새 부팅 | 42 | 88/109 | 79164 | 6 |
| `local-01` | 기존 부팅 별칭의 새 진단 부팅 | 8 | 22/22 | 18521 | 5 |
| `local-menu-01` | 기존 부팅 별칭의 새 진단 부팅 | 7 | 21/21 | 33100 | 5 |
| 합계 | 본 단계만 | 57 | 131/152 | 130785 | 16 |

감독·PCSX2 6 PID는 모두 종료했고 자식·감독 exit0, 해당 세 PINE 디렉터리만 정리했다. 포커스 침범 관측은0이며 입력 guard는 모두 숨김/비활성이었다. hide false와 hidden_after는 별도 기록이고 전 구간 연속 숨김을 인증하지 않는다. 사용자 앱·입력기 변화는 허용·관측됐으며 전역 입력기 불변을 주장하지 않는다. 앱 활성화·전역 macOS 입력기 전환 API는 사용하지 않았다.

## 정상 저장·재적재와 실패 HTML

`normal-01`은 새 카드에서 원본 NTGUI format→기본 `せってい1` 저장(NoPPPoE/IPAuto/DNSAuto)→연결 시험 No→종료→실제 SLPS NETWORK MENU→NF ID 없음→slot1을 거쳤다. 33에서 적재 완료, 34/35에서 이름과 사용가능 안내, Ethernet 확인 뒤 38/39에서 DNAS 진행, 40에서 통신 오류 −612, 41에서 생성 일본어 실패 HTML을 관찰했다. △42의 PNG는41과 같다. 이는 단일 입력 결과이며 모든 메뉴 부재 증거가 아니다.

[정상 실행 봉인](../work/browser-offline-20261125-075601/runtime-final-review-v2/report.json)과 [카드 독립 검토](../work/browser-offline-20261125-075601/card-final-review/report.json)는 별개 책임이다. 카드 CSV의 NET `Combination1`, IFC `せってい1`, DEV `SCE/Ethernet (Network Adaptor)`와 실제 NF 객체·interface match를 연결했다. 실제 IOP의 NETCNF 회전 schedule로 변환된 `.dat`를 복원하고 원시↔복원 roundtrip, IFC `type nic`/`dhcp`, DEV vendor/product/`phy_config auto`를 확인했다. 명시 DNS/PPPoE directive는 없었다. NF33–42의 10개 post-read 캡처에서 객체/interface 검사가 통과했다.

ECC/spare bytes·전체 profile 문법·외부 seed API 의미·실제 DNS 전달·온라인 성공은 미확정이다. −612는 OS 외부 네트워크 차단 조건에서의 관찰이며 패치 결함 또는 온라인 성공으로 분류하지 않는다.

41의 페이지는 NF ELF에 내장된 DNAS fallback HTML이다. 표시 본문은 ASCII 따옴표와 전각 `ＤＮＡＳ`의 `"ＤＮＡＳ"認証に失敗しました。`이며 복원 href는 `x-avefront://---.config/start?retry`다. 기존 MESSAGE5339의 curly quote 모달과 물리 저장물이 다르고 SAMPLE1 파일 reader와도 다르다. 링크 클릭/재진입과 fallback branch의 live PC는 관측하지 않았다. [원문·소비자 검토](../work/browser-offline-20261125-075601/source41-static/report.md)를 따른다.

## 별칭 로컬 페이지와 메뉴 요청

정상 종료 후 카드2개와 NVM/MEC를 [닫힌 스냅샷](../work/browser-offline-20261125-075601/closed-state/normal-01/manifest.json)으로 고정했다. `local-01`과 `local-menu-01`은 이를 새 runtime에 복사한 새 별칭 부팅이다. 세 닫힌 세트의 4개 파일 해시는 모두 같다. 닫힌 입력은0444, seeded runtime card1/NVM/MEC는0600, unseeded card2는0644다.

첫 helper의 copy2가0444를 runtime에 전파해 O_RDWR를 거절하는 것을 실제 사본으로 확인했다. `launch_local_v2.py`는 미실행 준비, v3는 소유한 runtime destination만0600으로 고치고 해시/readback을 확인한 뒤 실행했다. 등록된 `bios/Scph70000.bin`만 지원 범위이며 non-.bin 이름 충돌은 제외된 이력이다. [v3 검토](../work/browser-offline-20261125-075601/seed-review-v3/manifest.json)를 보존한다.

두 별칭 실행 모두 profile 적재 후 05에서 실제 `SAMPLE1.HTM`을 표시했다. local06의△는05와 같고 Right07은 포인터를 이동했으며 Select08은07과 같다. [local03 카드 검토](../work/browser-offline-20261125-075601/local-card-review/report.json)는 정상33과 전체 복원 NET/IFC 객체·schedule/seed 일치를 확인했지만 범위는 local03뿐이다. [별칭 실행 봉인](../work/browser-offline-20261125-075601/runtime-local-final-review-v3/report.json)을 따른다.

SAMPLE1에는 form/input이0개다. 기본 Jump/Home/Config/Bookmark source record는 disabled/zero geometry로 focus에서 건너뛰는 것으로 정적 확인했다. CONFIG의 SAMPLE2/3/4 참조 파일은 출하 ISO/UDF HTML 목록에 없으며 다른 로컬 페이지 전부의 필드/진입을 조사한 것은 아니다.

v4는 새 실행 사본에 L2=F2/mac120, R2=F3/mac99를 배정하고 plain F2/F3 hotkey 충돌 제거·6개 binding readback을 확인했다. 이전 F14 권고는 analog-left와 충돌해 거절했으며 과거 helper/검토는 그대로다. [키 검토](../work/browser-offline-20261125-075601/menu-key-launch-review/sealed-result.json)를 따른다.

menu06의 R2와 누르는 동안 저장한07은05와 full PNG가 같다. EE의 held/newpress mask2와 pending request2를 읽기 전용 PINE1614표본에서 동시에 관찰했고 profile6/allow1/modals0을 유지했다. sampler는 Read32 opcode2만 사용했다. [실시간 관찰](../work/browser-offline-20261125-075601/menu-hold-root/live-edge-observation.json), [실행 봉인](../work/browser-offline-20261125-075601/runtime-local-menu-final-review-v4/report.json), [이미지 봉인](../work/browser-offline-20261125-075601/image-review4/sealed-result.json)이 각각 책임을 분리한다.

후속 [메뉴 소비 분석](../work/browser-offline-20261125-075601/menu-request-static/report.md)에서 `0x58ff00=2`는 메뉴열림 상태가 아니라 packed event `0x03f10193`의 parameter2임을 확인했다. 큐 producer가 값을 복사하고0으로 지운다. 기본 case1/2는 semaphore 사이의 flag 초기화 뒤 return0이며 현재19개 binding에는 `(0x3f1,0)`만 있고 parameter1/2가 없다. L2도 같은 처리·miss이므로 추가 시험하지 않았다. 원본/current/saved EE의22구간이 같다. 실제 소비 callback의 PC 실행 trace는 없으므로 전체 런타임 원인 확정이나 모든 상태의 메뉴 부재로 확대하지 않는다. **현재 편집 필드·구점 입력·한글 입력 QA는 미도달/미수행이다.**

## 추가 원문 후보와 검증 이력

원본 NTGUI 일본어 표는334슬롯/303비공백/277고유 문자열이다. 이는 유한 표의 수치이며 전체 NTGUI 분모가 아니다. NF profile 안내/확인/복귀의3개 물리 원문과 DNAS fallback의2개 물리 원문도 기존 catalog에 없다. 같은 DAT 문구나 MESSAGE5339가 별도 물리 출처를 대신 색인하지 않는다. [NF inline 검토](../work/browser-offline-20261125-075601/source34-static/report.md)와 [DNAS 검토](../work/browser-offline-20261125-075601/source41-static/report.md)에 미채택 후보로 보존했다. 원문 catalog·번역·문구 변경/채택0이다.

정상 reviewer의 최초 withheld는 UI metadata와 종료 결과 형식 기준이 너무 좁았던 기록이다. failed/provisional 결과와 reconstructed 초기 verifier를 보존하고 v2의 허용 범위·별도 재검증을 기록했다. **실패 전 동시점 verifier hash는 없었다.** 사후 재구성은 그 동시점 hash를 대신하지 않는다. [revision history](../work/browser-offline-20261125-075601/runtime-final-review-v2/verification-revision-history.json)를 따른다.

menu v4a의 준비 hash/snapshot을 유지했다. 후속 reviewer 도착 전에 v4b가 기존 local-v3 이름 전용 PNG 비교를 v4의 일반 인접 캡처 비교로 바꾼 상태였으며 두 버전·차이·도착시 hash를 [version origin](../work/browser-offline-20261125-075601/runtime-local-menu-final-review-v4/reviewer-version-v4b/origin.json)에 보존했다. 이 도착시 기록은 이전 변경 시점/작성자를 증명하지 않는다. 안전 assertion을 약화한 것은 아니다.

이미지 검토는14/19/14/4장, root 직접 검토1장으로 본 단계52장 첨부를 작은 독립 세션에 나눴다. 기록57개 중 동일 이미지 재사용은 이미지 검토에서5개다. root의 기존 누적 첨부17장과 본 단계 신규1장을 구분한다. 큰 이미지/전체 로그/Base64를 부모 메시지에 다시 붙이지 않았다. [앞선 이미지 검토](../work/browser-offline-20261125-075601/image-review3/final-summary.json)와 현재 image-review4의 attachment 기록을 따른다.

최종 단계 v1 봉인 뒤 사전 점검에서 검증기가 닫힌 스냅샷의 `copies`를 `files`로 참조하는 구조 불일치를 확인했다. 아직 최종 재검증하지 않은 v1 봉인·도우미와 변경 전 인계를 보존하고, 새 `integration-v2/` 검증기·봉인으로 이어갔다. 요청 크기 오류 후에는 이미지를 추가하지 않고 전체 대화를 복제하지 않는 작은 새 에이전트 세션에서 처리했다. 원본 증거·런타임 결과와 검증 기준은 유지했다.

## 남은 검증과 다음 진입 조건

다음 구분 작업은 실제 편집 필드를 생성하는 정상 UI caller와 진입 조건을 연결하는 것이다. 현재 상태에서 R2/L2 반복·임의 profile 변경은 구분 증거가 아니다. 정상 button sequence를 확정한 뒤 새 격리 runtime으로 입력→편집/취소/확정→재표시/저장까지 검증한다. 문서/상태/루틴 강제는 자연 진입과 다른 실험으로 기록해야 한다.

493개 전체 상태·화면/변수 QA, 최종 변수 상한50, 비영 font flag 픽셀, 용어/문맥15건과 최종 문구·글꼴·배치 승인, 본체 대사·기술표·그림·영상/미확정 원문, 제품·배포 자격과 재현 가능한 배포 패치는 미완료다. 스킬의 제품 closure 기준을 충족했다고 주장하지 않는다.

대표 에이전트만 PCSX2 실행·입력·캡처·종료와 공유 문서·상태·최종 해시를 담당했다. 독립 정적·이미지·카드·provenance·통합 검토는 좁은 새 세션과 별도 owner 폴더에서 병렬 수행했다. 원본 ISO/BIOS/카드/상태와 이전 봉인/도우미를 수정하거나 커밋하지 않았다.

## 재검증

```sh
.venv/bin/python -B work/browser-offline-20261125-075601/runtime-final-review-v2/verify.py --verify
.venv/bin/python -B work/browser-offline-20261125-075601/runtime-local-final-review-v3/verify.py --verify
.venv/bin/python -B work/browser-offline-20261125-075601/runtime-local-menu-final-review-v4/verify.py --verify
.venv/bin/python -B -I work/browser-offline-20261125-075601/menu-request-static/analyze.py --verify
.venv/bin/python -B work/browser-offline-20261125-075601/integration-v2/verify_stage.py
```

위 명령은 저장된 증거의 검증이며 새 실행이 아니다. 추가 실험은 새 work 폴더에 기록하고 원본 증거는 보존한다.
