# 본체 폰트 설계 인계 — 2026-11-25

사용자 요청 **“폰트설계로 넘어가자”**에 따라 본체 폰트 구조·자형·크기·공급안을 계량했다. 온라인 제외, 영어/Roman 이름 보존과 [직전 Story0 진단 증거](session-handoff-2026-11-25-story0-runtime.md)를 유지한다.

**완료한 범위는 정적 설계·전체 음절 측정·표본 검토다.** 최종 서체 채택, 작동 hook, 새 ISO, 실제 한글 소비 검증은 아직 없다.

- [설계 본문](body-font-design.md)·[크기 비교](../work/font-design-20261125-170234/visuals/gallery.html)
- [고정 입력](../config/body-font-design.json)·[생성 도구](../tools/body_font_design.py)
- [단계 결과](../work/font-design-20261125-170234/integration/stage-result.json)·[검증](../work/font-design-20261125-170234/integration/verification.json)·[봉인](../work/font-design-20261125-170234/integration/checkpoint.json)

## 결과

Noto Sans KR Bold 2.004의 정확한 파일·commit·SIL OFL 1.1을 식별했다. 원천의 현대 한글11172음절 누락0이다. 같은 원천에서 본문32×32/4bpp와 기술표24×24/4bpp를 별도로 만든다.

| 프로파일 | 빈 출력 | 셀 밖 gray ink | 판단 |
|---|---:|---:|---|
|32px / baseline28 / x1|0|70|전체 음절 후보로 실패, 비교 증거 보존|
|30px / baseline27 / x2|0|0|본문 조건부 권고|
|24px / baseline21 / x1|0|349|전체 음절 후보로 실패, 비교 증거 보존|
|22px / baseline20 / x2|0|0|기술표 조건부 권고|

네 프로파일의 독립4bpp 회수, 세 번 생성 결과의 bank/표본 해시 동일, 각 프로파일11172비트맵의 서로 다른 음절 간 동일 출력0을 확인했다. 기능적 coverage/geometry와 시각적 가독성은 구분한다.

독립 새 에이전트가 작은 표본8장·48,874바이트를 검토했다. 부모 이미지 첨부0. 30/22px는 셀 여유가 늘며 공백·복합모음이 구분된다. 22px `읊/꿇/뛟`의 하단 획·작은 내부 빈칸은 실제 배경/CLUT/filter 검증 대상이다. 기술표 비교 그림의 Latin은 원본 NEW_MESS 축소 참고이며 실제 SK_PV 소비 증거가 아니다.

표본42음절의 결정적 subset은 본문21,504B, 기술표compact12,096B와 새256×256page32,768B다. page를 독립 pixel decoder로 회수했고 새 폴더 재생성도 일치한다. 원본 Latin/구두점/control과 영어/Roman 이름을 이 새 은행으로 합치지 않았다.

## 다음 작업

NEW_MESS는 원본1024셀을 보존하고 선택 corpus/runtime에서 파생한 H×512B 불변 별도 상주 은행을 우선 검토한다. 관리 번역 unit/source-pointer·owner generation 안에서만 Unicode→subset ID와 u16 `8000|index` tag를 사용한다. palette/UV bytes는 기존 역할을 유지하며 `2110c0`의 source pointer를 분리한다. 다른 renderer로 tag가 유출되면 실패한다.

FFFE는 plane만 clear하고 자동 재개하며 FFFF는 마지막 plane을 남긴다. 은행을 해당 경계에서 해제하지 않는다. 실제 plane 파괴·마지막 재그리기·DMA/packet retirement를 검증한다. H 상주 공간이 성립하면 장면별 cache가 필요 없고, 예산을 넘으면 모든 페이지와 동시 owner union을 pin하는 cache를 비교한다.

SK_PV는 원본700셀·7page이며8번째페이지를 제자리 확장하면 EE의 SKILL과 GS의 CLUT를 침범한다. 새24×24 은행·texture descriptor·공급 adapter를 분리하거나, 모든 consumer/보호/복원 수명을 확인한 뒤 목록 remap을 검토한다. 방향/버튼/or/Latin/padding7의 ID와 픽셀을 보존한다.

[NEW_MESS 조건부 PoC](../work/font-design-20261125-170234/new-mess-design/conditional-poc.json)는 build7 gate와 runtime9단계로 한정했다. 제한 unit의 안전한 코드/RAM/IO 배치·source 예상 바이트·ABI·적재 수명을 먼저 확정하고 실제 별도 은행/owner 라우팅/두 페이지/exit/reentry/provider 복원을 검증한다. 현재 제품/런타임 실행 허용 false는 미충족 gate를 뜻하며 사용자 승인 요청을 뜻하지 않는다.

## 유지하는 한계와 보존

알려진 대사378참조·기술표324필드는 전부 계량했지만 전체 오프라인 분모·완성 한글H·실제active union·새 RAM/GS/IO 공간은null이다. 검증된 원본 재할당0. 전체11172은행은coverage 기준이고 전체 상주 의무가 아니다. 비참조/영점/decoder 실패로 free set을 만들지 않는다.

mapper 수치 identity와 실제0..511 직접 branch/등록 fallback을 구분했다. code1의 OR2는 plane palette byte다. 등록count는81dbb8, SKILL은171f440이다. 정정을 새 원본코드 핀에 남겼고 과거 파일은 수정하지 않았다.

새 PCSX2 실행/입력/캡처/ISO/번역 채택0. 후속 runtime은 새work/숨김 launcher/PID 기능키/저장 상태 Screenshot.png/종료·focus 감사 규칙을 따른다. 상태를 쓰면 진단 재생과 새 부팅/정상 플레이를 구분한다.

공유 문서는 README·scope-status·whole-game-scope 세 파일에 새 단계를 반영했다. 이전 바이트는baseline에 보관했다. translation-targets 두 파일, 과거work/사용된 helper/직전 봉인은 변경하지 않았다. 최종 검증과 해시는 위 단계 기록에 있다.
