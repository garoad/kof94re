# 오프라인 본체 한글 폰트 설계 — 2026-11-25

2026-11-27 네오지오 추가 검증: **BG09는 별도16×16/4bpp 경로이며, 전용 한글42음절의 실제 표시·페이지 전환·원문 복원을 확인했다.** Noto Bold15의 복합받침 판독 문제를 Neo둥근모16과 비교해 일부 개선했지만 전체 가독성은 미합격이다. GS41/42·안 미확정과 원시5실패를 보존했다. 전체16픽셀 정적 후보1,430,016B는 이번 ISO에 넣지 않았고 전체loader/수요H/최종서체는 미완료다. 기존32/24폰트 설계·은행과 아래 기록은 보존한다. [네오지오 검증](session-handoff-2026-11-27-neogeo-font-runtime.md)을 따른다.

2026-11-26 실행 확인: **본문30px·기술표22px의 별도 한글 공급을 새 시험 ISO에서 검증했다.** 본문42음절의 두 페이지·FFFE/FFFF와 기술표22음절·원본7페이지 복원·본문 이후 재진입이 통과했다. 전체11172음절 두 은행은 디스크8,937,600B에 저장하며 이번 subset은 새128KiB PT_LOAD에서 공급한다. 전체 은행 loader와 최종 서체/번역 채택은 남아 있다. [실행 검증](session-handoff-2026-11-26-font-runtime.md)·[통합 기록](../work/font-runtime-20261126-084041/integration/stage-result.json)을 따른다. 아래는 당시 정적 설계 기록이다.

**Noto Sans KR Bold 2.004를 원천 후보로 공유하고, 본문은 32×32 셀에 30px, 기술표는 24×24 셀에 22px로 별도 생성한다. 원본 글리프는 보존하고 한글 공급을 분리한다.** 이는 측정에 근거한 조건부 설계다. 새 hook·ISO·한글 런타임 소비와 최종 서체 승인은 아직 없다.

[크기 비교](../work/font-design-20261125-170234/visuals/gallery.html) · [재현 입력](../config/body-font-design.json) · [전체 음절 측정](../work/font-design-20261125-170234/visuals/raster-final/report.json) · [42음절 PoC 은행 계획](../work/font-design-20261125-170234/integration/subset-reference/plan.json)

## 자형과 크기

원천은 SHA-256 `5a6ceb287ed2fc6cfc6213144ebea68cbd94b20fc9eb873d8486493bf02d9bda`의 Noto Sans KR Bold 2.004다. 고정 upstream commit과 SIL OFL 1.1 원문을 [출처 기록](../work/font-design-20261125-170234/visuals/source-font.json)·[라이선스 기록](../work/font-design-20261125-170234/visuals/license-source.json)에 연결했다. 폰트 파일을 저장소에 추가하지 않았다.

현대 한글 `AC00–D7A3` 11,172음절을 네 프로파일에서 모두 rasterize했다. Pillow 13.0.0·FreeType 2.14.3·fontTools 4.68.0, BASIC layout, baseline anchor `ls`, threshold128, 전경 인덱스1·배경0, low-nibble-first 4bpp를 고정한다. 축소된 32px 비트맵으로 24px 한글을 만들지 않는다.

| 소비 경로·후보 | 셀 | x / baseline | 원천 누락 | 빈 출력 | 셀 밖 원천 ink | 전체 ink 범위 |
|---|---|---|---:|---:|---:|---|
| 본문 기존 PoC 32px |32×32|1 / 28|0|0|70음절|`[1,0,31,33)`|
| **본문 후보 30px** |32×32|2 / 27|0|0|**0**|`[2,1,30,32)`|
| 기술표 후보 24px |24×24|1 / 21|0|0|349음절|`[1,0,23,25)`|
| **기술표 후보 22px** |24×24|2 / 20|0|0|**0**|`[2,0,23,24)`|

ink 검사는 threshold 이전의 영점이 아닌 원천 mask 전체를 포함한다. 실패 후보의 reference bank는 비교 증거이며 제품 입력으로 쓰지 않는다. 선택된 두 후보는 모든 음절의 비어 있지 않은 출력·셀 경계·독립 4bpp decoder 대조를 통과했다. 같은 프로파일을 별도 새 폴더에서 세 번 생성해 모든 bank와 표본의 해시 일치를 확인했다. 각 프로파일의11,172비트맵에서 서로 다른 음절이 동일 출력이 되는 경우도0이다.

연속 한국어 두 줄, 받침·겹받침·복합모음·고밀도 음절과 공백·숫자·Latin을 [작은 독립 검토](../work/font-design-20261125-170234/visual-review/report.md)에 연결했다. 22px의 `읊`, `꿇`, `뛟`은 조밀한 하단 획과 작은 내부 빈칸을 실제 필터·배경에서 확인해야 한다. 작은 셀에 들어간다는 사실만으로 가독성 승인을 대신하지 않는다.

미리보기는 대비 확인용 정적 표본이다. NEW_MESS의 Latin·숫자·구두점은 원본 셀이다. ASCII comma 표본의 별칭은 원본 `、` 셀0074이며 제품 인코딩 결정이 아니다. 24/22px 비교 그림의 Latin은 원본32셀을 NEAREST로 줄인 참고 표시여서 실제 SK_PV의 Latin·버튼·padding 공급을 증명하지 않는다. 새 한글 팔레트 인덱스1도 기술표의 실제 CLUT에서 검증해야 한다.

## 원문과 용량

[원문 수요 계량](../work/font-design-20261125-170234/source-demand/report.md)은 알려진 대사378참조와 기술표324필드를 전부 대조했다. 전체 오프라인 번역 분모, 완성 한국어 수요, 실제 동시 생존 집합은 `null`이다.

| 구분 | 확인된 원문 | 용도와 한계 |
|---|---|---|
| NEW_MESS 일본어 |11,742출현·665ID, 518저장 페이지|페이지 최대43출현·34고유 ID. 완성 번역이나 동시 owner의 상한이 아님|
| NEW_MESS 전체 알려진 원문 |380참조·678ID|영어·Roman 이름과 원문 공급 보존|
| SK_PV 일본어 |324필드·2,052출현·281ID|제목87·기술명172·입력설명65|
| SK_PV 전체 원문 |26스트림·444행·283ID|스트림 최대75고유 ID, 행 최대24. 실제 수명과 분리|
| 전역 재할당 공급 |**0셀**|영점·비참조·디코더 실패로 자유 셀을 만들지 않음|

11,172음절의 compact reference bank는 본문5,720,064B, 기술표3,217,536B다. 합계8,937,600B는 전체 커버리지 비교 비용이며, 이를 모두 EE/GS에 상주시킨다는 요구가 아니다. 실제 제품은 선택된 번역 corpus와 허용 런타임 입력의 고유 Unicode 음절 집합을 정렬해 membership와 배치를 결정적으로 파생한다. 별도 편집한 atlas나 슬롯표를 권위 입력으로 삼지 않는다.

이번 표본의 합집합42음절은 본문21,504B, 기술표 compact12,096B다. 기술표256×256 한 페이지32,768B로 배치한 뒤 행 stride128을 이용한 독립 decoder로42셀을 전부 회수했다. 이 은행은 다음 제한 PoC에 쓸 준비 자료이며 번역본이나 원본 atlas 교체물이 아니다.

## NEW_MESS 공급 설계

[원본 코드 계약과 비교안](../work/font-design-20261125-170234/new-mess-design/report.md)을 따른다. 기존1,024셀과 palette·UV 역할을 유지하고, **완성 입력에서 파생한 H음절의 불변 별도 은행을 상주시키는 방식**을 우선 검토한다. 추가 font payload는 `H×512B`, map은 dense22,344B 또는 sparse약4H와 metadata다. 안전한 RAM·IO 공간과 수명이 확인되면 장면별 remap·LRU·FFFE별 교체가 필요 없다.

관리되는 번역 unit/source-pointer manifest와 owner generation을 함께 확인한다. 그 문맥의 `AC00–D7A3`만 새 map으로 변환해 plane의 u16에 `0x8000|subset_index`를 쓴다. renderer source adapter는 동일한 은행 identity·owner·tag를 검사하고 `bank_base+index×512`를 선택한다. 원문 코드와 영어/Roman 이름은 기존 mapper로 보낸다. 이 tag는 전역 자유 코드가 아니며 byte2 palette selector와 byte3 UV flags를 메타데이터로 재사용하지 않는다.

원본 parser가 BE16을 읽을 수 있는 범위와 원본 글리프 공급 범위는 다르다. `0..511`만 직접 분기하며 `512..1023`은 identity 결과를 내더라도 등록/진단 fallback을 지난다. Unicode 한글은 새 hook 없이 원본 atlas 밖을 읽는다. `F000..FFFD`의 masked-add도 일부가1,024셀을 넘는다. 기존 encoding 요약·임시 PoC 슬롯272–303을 이 설계의 배포용 공급으로 승격하지 않는다.

Story0의 실제 marker12/plane0 → `0x2110c0` 연결은 기존 진단 증거다. 이 renderer는 nonzero 셀512B를 전송하고64개씩 packet을 제출한다. **64배치, 1,024 plane 위치, H 전체 수요, 동시 working set은 별도 수치다.** 다른 renderer는 다른 소스·셀 크기를 쓰므로 tag 유출을 실패로 처리한다.

FFFE의4,096B plane clear는 은행이나 pending GS 작업의 해제 신호가 아니다. FFFF 뒤에도 최종 plane이 남아 재그린다. 불변 은행은 이 두 경계에서 교체하지 않는다. 관리 plane의 실제 파괴·마지막 재그리기·DMA/packet retirement 이후에만 해제한다. H 상주가 검증된 RAM을 넘으면 장면의 모든 페이지와 동시 owner 합집합을 선적재하고 늦게 해제하는 캐시가 대안이다. 조합 방식은 자형·문맥별 부품·완성 셀 검증 비용이 추가되므로 현재 필수 조건으로 정하지 않는다.

## SK_PV 공급 설계

[기술표 구조 계약](../work/font-design-20261125-170234/skill-design/report.md)은 별도로 유지한다. 원본은7페이지×100셀,24×24/4bpp이고 `FFFD` 이동·`FFFE` 개행·`FFFF` 종료의 LE16 stream이다. 원본 reader에는700 미만 범위 검사가 없어 Unicode나700 이상의 ID를 넣는 것만으로 공급이 생기지 않는다.

원본 폰트 뒤 EE에는 `16E7440+38000=171F440`의 SKILL 데이터가, GS에는 `3480+7×80=3800`의 CLUT가 있다. 8번째 페이지를 제자리로 추가하면 양쪽을 침범한다. 새 은행의 EE·GS 공간을 별도로 확인하고 translated token adapter와 새 page descriptor를 붙이는 안을 먼저 PoC에서 비교한다. 원본7페이지와 원문 버튼/방향/Latin ID를 유지하려면 추가 texture 공간이 필요하다. 목록별 remap으로 원본 texture를 교체하는 대안은 모든 consumer·상태·보호 토큰과 복원 수명이 입증된 뒤 검토한다.

공통 Unicode identity와 원천 폰트는 공유하지만 본문 tag나32px 픽셀을 이 경로에 전파하지 않는다. 입력 아이콘·`or`·LP/LK/SP/SK의 분리된 원본 셀·비영점 padding7은 `(provider, ID)`로 보존한다. 최종 원문 사용 제거를 가정한24/25ID 보호 집합의 차이는 아래에 설명한다. 지금은 원본283ID뿐 아니라 전체700셀 파일을 그대로 보존한다.

기술표 두 계량의 보호 수는 모순이 아니다. source-demand의25ID는 모든 필드 밖 원문과 보호 metadata의 넓은 합집합이며, skill-design의24ID는 **324필드가 전부 번역됐다는 가정 아래** 남을 정확한 토큰 집합이다. 두 집합 모두 재할당 승인이 아니다. H, 실제 GS 여유, active 목록 union과 번역 필드의 쓰기 폭은 아직 미확정이다.

## 다음 조건부 PoC

먼저 NEW_MESS의 제한 unit에서 별도 은행·owner tag·source pointer 분리의 안전성을 검증한다. immutable 원본·코드 예상 바이트·branch/delay-slot·ABI·파일 적재/주소/수명 계획이 없는 상태에서는 후보 ISO를 만들지 않는다. 제품 전체 corpus는 후속 번역 단계 입력이고, 제한 PoC는 명시된 비승인 표본 정책을 유지한다.

| 관찰 결과 | 판단과 다음 선택 |
|---|---|
| 은행 전체 EE 일치, tagged cell의 실제 NEW_MESS pixels 일치, 원문/Latin byte·pixels 유지, FFFE/FFFF 이후 재그리기·exit/reentry·provider 복원 통과 |제한 경로의 별도 은행 설계를 지지. 다른 owner/mode와 기술표를 각각 확장 검증|
| 예산 초과·원문 충돌·OOB·tag의 다른 renderer 유출·해제 뒤 참조·필수 glyph/CLUT 실패 |후보 실패. allocator/라우팅을 수정하거나 scene-pinned cache·별도 SK texture 공급안 비교|
| 정상 진입이나 DMA/fence/CLUT·실제 소비를 관측하지 못함 |결론 보류. 동일 artifact의 좁은 관측을 추가하고 성공으로 기록하지 않음|

샘플에는 조밀한 음절, 문장·구두점·공백, 원문 Latin/숫자와 페이지 양쪽 경계를 포함한다. Story0의 기존 진단 상태를 재사용하면 적재 이력을 기록하고 새 부팅·정상 플레이와 분리한다. 한글 visibility 이후 실제 배경·CLUT·filter·창/필드 폭·인접 UI와 기술표 입력 아이콘을 검증한다.

누락 map/원천 glyph, 빈 필수 glyph, clipping, 적용 예산 초과, 미지 consumer/owner, 보호 범위 쓰기, source/provider identity 불일치는 실패한다. 제품 빌드의 H와 배치를 최종 corpus에서 다시 파생한다. 모든 원문·Unicode·control·glyph provider를 구분하고 자동 대체나 문구 축소를 하지 않는다.

자동 실행은 새 `work/`와 `tools/pcsx2_runtime_background.py`, PID 전용 기능키 입력, 저장 상태 Screenshot.png 수집, 종료 후 focus 로그 감사로 수행한다. 이번 폰트 설계 단계의 PCSX2 실행·입력·캡처는0이다.

## 재현과 기록

```sh
.venv/bin/python -B tools/body_font_design.py \
  --out work/font-design-NEW/visuals/raster
```

새 출력 폴더를 요구하고 정확한 폰트·도구 버전을 검사한다. 비교 후보의 실패를 보고하되 선택된 프로파일이 누락/빈 출력/clipping을 가지면 명령도 실패한다. [이번 인계](session-handoff-2026-11-25-font-design.md)와 [단계 기록](../work/font-design-20261125-170234/integration/stage-result.json)에 근거·보존·남은 조건을 연결한다.
