# 브라우저 493문구 한국어 초안 인계 — 2026-11-20

사용자가 “마침표 수정하고, 이 말투로 493개 초안 진행해”라고 대표 샘플을 평가하고 담당 범위를 승인했다.
[승인 기록](../work/browser-draft-20261120-160706/inputs/human-decision.json)은 샘플 작성자와 원문·말투 기준을 고정한다.
일본어 마침표 `。`는 번역문에서 `.`로 바꾸고, 상태 설명은 합니다/습니다, 지시는 해 주세요를 사용했다.
짧은 UI 라벨은 간결하게 작성했다. 원본 일본어·CP932 바이트·ID·제어 정보는 수정하지 않았다.

## 현재 결과와 편집 권위

- 493개 원문에 한국어 후보 493개를 작성했다. 미작성·null은 0개다.
- 독립 리뷰는 최신 후보 493개를 모두 원문과 비교했다. 7,232개 검사와 후보 SHA 연결을 확인했다.
- 취소 확인의 모호한 표현, 저장 안내의 지시 대상, 하드 디스크 연계 표현 5항목을 수정하고 재검토했다.
- 용어·문맥 질문이 붙은 후보 31개를 보존했다. 구점 번호(536–539)는 최종 용어 검토 대상이다.
- 정식 제품 채택·전체 삽입·전체 화면 검증·배포 자격은 아직 없다.

[CSV 검토표](../work/browser-draft-20261120-160706/browser-draft.csv)는 일본어 원문과 한국어 후보를 나란히 보여준다.
[authored.json](../work/browser-draft-20261120-160706/draft/authored.json)은 기능군별 작성 입력의 통합 결과이며 작성 계보는 `draft/batches`와 `draft/revisions`에 있다.
[translations.json](../work/browser-draft-20261120-160706/translations.json)은 원문·구조·후보·검토 연결을 합친 생성 파생물이다.
CSV와 이 파생물에서 원문이나 번역문을 직접 수정하지 않는다. 후속 수정은 새 작업 폴더의 작성 입력에서 계보와 영향 범위를 남긴다.

현재 결과·한계의 구조화된 기준은 [체크포인트](../work/browser-draft-20261120-160706/integration/checkpoint.json)다.
[번역 담당 요약](../work/browser-draft-20261120-160706/draft/summary.md), [독립 리뷰](../work/browser-draft-20261120-160706/review/summary.md),
[용어·문맥 질문](../work/browser-draft-20261120-160706/draft/terms/questions.json)을 연결한다.
샘플 승인은 초안 담당 범위의 승인이다. 전체 문구·최종 글꼴·레이아웃의 승인이나 배포 적격을 대신하지 않는다.

## 보호 정보와 해결한 문맥

493개의 raw 값·SHA·prefix/suffix·ID를 원본 membership 및 독립 추출과 비교했고, 현재 원본 ISO의 MESSAGE.INI 영역 30,164바이트와 직접 대조했다.
숫자·반각/전각 Roman 이름·조작 기호·서식 변수·줄바꿈·따옴표 escape의 순서와 공백을 보존했다.
원문 목록 및 기존 과거 증거는 그대로이고 번역 후보는 새 작업 폴더의 별도 산출물이다.

5101/5212/5213의 원시 `\性`는 독립 제어토큰이 아니다. 실제 ELF 파서/후처리와 독립 바이트 계산에서
`89 C2 94 5C 5C 90 AB`가 `89 C2 94 5C 90 AB`로 처리되며 표시 원문은 `可能性`다.
원본 raw·기존 인벤토리는 보존하고 [특정 3키의 기술 정책](../work/browser-draft-20261120-160706/inputs/token-policy.json)으로
이 잘못 추정한 제어 후보의 한국어 문자 보존 의무만 제외했다. 다른 `<BR>`·quote·`%s`·숫자·Roman은 그대로다.
전체 3레코드의 실제 ELF 결과가 독립 계산과 일치했다. 원문 오타 교정이나 원본 변경을 하지 않았다.

781–783은 장치 이름에 이어 실제 `%s%s\n%s\n%s\n%s\n` 순서로 조립된다.
공급자는 769 모뎀과 770 이더넷으로 좁혀졌고 두 이름 모두 받침이 있어 781의 `을 사용하여`를 함께 쓸 수 있다.
양쪽 조립 결과를 독립 리뷰했다. 2100은 여섯 변수의 원문 연결 순서를 유지했으며 실제 공급자·경로는 미확정이다.
[정적 문맥 근거](../work/browser-draft-20261120-160706/token-context/summary.md)를 따른다.

## 전체 초안 수요와 삽입의 남은 조건

[후보 수요](../work/browser-draft-20261120-160706/draft-demand.json)는 전체 493개에서 고유 한글 315개·8,281회 출현을 계산했다.
현재 후보의 수요이며 최종 승인 문구와 런타임 변수의 전체 요구량은 아직 확정하지 않았다.
315개 모두 독립 CFF 윤곽·기존 codec 해독·실제 ELF 명령 생성 결과가 일치했다.
1,031개 윤곽 모두 폐쇄됐고 최대 스트림 162바이트·명령 235워드다.

[독립 글리프 검토](../work/browser-draft-20261120-160706/glyph-review/summary.md)는 기존 48구의 94셀로 이 한글 중 최대 92개가 바이트 기준으로 배치됨을 확인했다.
확장된 기존 extent 후보 3,372곳에는 315개 모두 바이트 기준으로 배치할 수 있었다.
이는 글리프 저장 공간의 후보 계산이며 충돌 없는 여유 코드·전체 소비자·flag·실제 출력의 인증이 아니다.
85–94구 추가나 블롭 재포장, 폰트/ISO 쓰기는 하지 않았다. 인증된 자유 셀 수는 여전히 0이다.

한글을 2바이트, 나머지를 CP932로 가정하면 146개 후보가 현재 PoC의 원래 개별 문자열 extent보다 길다.
또한 521/5120/5121/5122는 한국어 가운뎃점 `·`(U+00B7)의 CP932 부호화가 없어 이 가정의 길이가 null이다.
후보 문구를 자동으로 줄이거나 이 기호를 조용히 바꾸지 않았다. 이 한 기호의 공급·인코딩은 별도 기술 검토에 연결한다.
[가운뎃점 검토](../work/browser-draft-20261120-160706/codec-symbol-review/summary.md)는 네 문구의 7회 출현과 CP932 비가용을 확인했다.
Noto `·`는 26바이트·실제 ELF 명령 33워드이며 현재 315개 정적 배치에서 쓰지 않은 기존 32바이트 extent 후보에 바이트 기준으로 들어간다.
한글 315개와 이 기호 1개를 각각 2바이트 custom code로 공급한다는 가정에서 전체 문자열은 23,879바이트이고,
원래 개별 extent 초과는 147개(기존 146개에 521 추가)다. 이는 메모리상의 인코더 계산이며 실제 mapping·삽입은 채택하지 않았다.
기존 `・`와의 윤곽 차이가 있어 동등한 표시라는 근거 없이 alias를 채택하지 않았다.
원래 개별 extent는 현재 PoC 구현의 제약이며 모든 consumer의 한도를 뜻하지 않는다.
후속 삽입은 전체 초안과 변수 수요, 안전한 셀 재활용·다른 flag, 문자열 배치/직렬화, 창별 레이아웃을 함께 확인해야 한다.

## 런타임·과거 증거·봉인

이번 초안 단계의 새 ISO 빌드·PCSX2 실행·이미지 첨부는 모두 0이다. 커밋하지 않았다.
이전 개발용 ISO와 37 상주 글리프·5문구, 실제 3문구 표시·선택·게임 복귀 근거는 [PoC 인계](session-handoff-2026-11-20-browser-hangul.md)에 보존했다.
이전 PoC의 새 부팅 4회·포커스 침범 관측 0회 결과를 이번 전체 493문구 화면 검증으로 확대하지 않는다.

이전 봉인 작업 폴더는 수정하지 않았다. 갱신 전 현재 문서의 정확한 바이트는 새 `baseline/`에 보존했다.
이전 manifest의 변경 가능한 현재 문서 식별자는 이 preimage로 재현하고 나머지 과거 증거의 원래 경로를 유지한다.
[과거 봉인·원본 보존 검사](../work/browser-draft-20261120-160706/integration/preservation.json)는 이전 501파일과 원본 ISO 전체 해시를 확인했다.
후속 작업은 새 작업 폴더에서 진행하며 초안·검토·승인·제품 입력 자격을 구분한다.
[최종 문서 검토](../work/browser-draft-20261120-160706/integration/document-review/review.json)와
[증거 manifest](../work/browser-draft-20261120-160706/integration/evidence-manifest.json)·[SHA256SUMS](../work/browser-draft-20261120-160706/integration/SHA256SUMS)에 현재 기록을 연결한다.

## 읽기 전용 재검증

```sh
.venv/bin/python -B -I work/browser-draft-20261120-160706/integration/draft_pipeline.py --verify
.venv/bin/python -B -I work/browser-draft-20261120-160706/draft/build_authored.py --verify
.venv/bin/python -B -I work/browser-draft-20261120-160706/draft/verify_manifest.py
.venv/bin/python -B -I work/browser-draft-20261120-160706/review/verify.py
.venv/bin/python -B -I work/browser-draft-20261120-160706/token-context/verify.py
.venv/bin/python -B -I work/browser-draft-20261120-160706/glyph-review/verify.py
.venv/bin/python -B -I work/browser-draft-20261120-160706/codec-symbol-review/verify.py
.venv/bin/python -B -I work/browser-draft-20261120-160706/integration/document-review/verify.py
.venv/bin/python -B -I work/browser-draft-20261120-160706/integration/seal_evidence.py --verify
```

다음 단계는 문구·용어 판단과 병행해 전체 후보의 인코딩·안전한 셀 공급·문자열 배치·실제 화면 검증 경로를 구체화하는 것이다.
전체 초안 작성과 독립 검토의 완료는 전체 한글패치 완성·정상 플레이·배포 승인과 구분한다.
