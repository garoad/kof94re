# 요청 제한 진단과 번역 배치 인계 — 2026-11-27

사용자는 전체 번역 후 삽입 테스트 진행을 요청했고, 반복되는 rate limit 오류에 대해
요청 범위를 줄인 배치 실행과 원인 진단을 지시했다. 전체 번역·삽입 테스트 목표는 유지한다.

## 실제 오류와 원인

Codex 로컬 로그에서 다음 서버 오류를 확인했다.

> Your requests to gpt-6.1-sol for gpt-6.1-sol in swedencentral have exceeded token rate limit.

이는 서버가 명시한 토큰 처리량 제한이다. 이번 관측에 해당하는 오류를
과거 `413 Payload Too Large`나 이미지 첨부 장수 오류로 분류하지 않는다.
정확한 서버 TPM 한도와 Retry-After 값은 확보하지 못했다.

- 대표 세션 첫 성공 호출 입력: 12,458토큰.
- 대표 세션 15:07 무렵 최근 성공 호출 입력: 120,876토큰, 그중 캐시 입력 119,481토큰.
- 이어진 진단 과정의 최근 성공 호출 입력: 131,263토큰, 캐시 입력 130,781토큰.
- 원문 조사 에이전트 입력도 12,559→87,701토큰, 삽입 준비 에이전트는 12,463→103,539토큰으로 증가했다.
- 큰 도구 출력과 같은 세션의 반복 작업으로 누적 대화가 커졌다. 원문을 18개씩 출력해도
  기존 대화를 다시 포함한 모델 입력은 작아지지 않았다.
- `responses_retry` 로그에는 오류 후 193ms·406ms·749ms·1.632s 간격의 재시도가 기록됐다.
- 캐시 입력이 이 Azure 경로에서 어떻게 제한에 산정되는지는 확인하지 못했다.
  캐시 입력이 많다는 사실만으로 처리량 제한을 피한다고 가정하지 않는다.

[OpenAI 공식 rate limits 문서](https://developers.openai.com/api/docs/guides/rate-limits)는
RPM·TPM이 별도이며, 실패 요청도 제한에 기여하고 서버 지연 안내 및 backoff를 따라야 한다고 설명한다.
이 일반 설명이 해당 Azure 배포의 정확한 수치나 산정 방식을 확정하지는 않는다.

## 적용한 조정과 적용 범위

새 [프로젝트 설정](../.codex/config.toml)에 다음을 기록했다. 모델과 reasoning effort는 바꾸지 않았다.

| 설정 | 값 | 목적 |
| --- | --- | --- |
| `model_auto_compact_token_limit` | 20,000 | 자동 대화 압축을 더 일찍 시도 |
| `tool_output_token_limit` | 1,000 | 개별 도구 출력의 대화 저장량 제한 |
| `model_providers.azure.request_max_retries` | 0 | HTTP 빠른 자동 재시도 방지 |
| `model_providers.azure.stream_max_retries` | 0 | 스트림 빠른 자동 재시도 방지 |

이 값들은 [공식 config reference](https://developers.openai.com/codex/config-reference)에 정의돼 있다.
프로젝트 설정은 trusted project에서 적용된다. **이미 열린 세션에서 즉시 재로드됐다는 검증은 없다.**
현재 긴 대화를 실제로 줄이려면 사용자 앱의 `/compact` 또는 전체 대화를 상속하지 않는 새 대화가 필요하다.
현재 제공된 도구에는 열린 대표 대화의 compaction 호출이 없다.
[공식 app-server 문서](https://developers.openai.com/codex/app-server)는 `thread/compact/start`를 설명하지만,
현재 TUI 도구에는 그 메서드가 노출되지 않았고 외부 연결 가능한 활성 app-server endpoint도 찾지 못했다.
원시 세션 로그나 내부 SQLite 상태를 편집해서 대화를 강제로 줄이지 않았다.

진행 중 에이전트는 체크포인트를 저장하고 종료했다. 이후 모델 작업은 한 배치만 활성화한다.
짧은 원문은 최대10개, 긴 스토리는 제어코드를 포함한 한 장면씩 다루며, 입력·출력 파일을 지정하고 전체 대화·대량 로그를 넘기지 않는다.
배치 결과는 파일로 저장하고 보고는 핵심 수치와 다음 경로만 반환한다.
같은 오류가 나면 빠르게 반복하지 않고 Retry-After가 있으면 그 이상, 없으면 60초부터 간격을 두고 제한된 횟수로 재시도한다.
20,000토큰은 보수적인 초기 운영값이며 실제 서버 한도라고 주장하지 않는다.

## 보존한 번역·삽입 작업

- [원문 corpus 요약](../work/offline-translation-20261127/corpus/summary.json): 본문378·기술표324필드,
  DAT339 범위 보류, structured1·GRC1·별도 확독 관찰4. 최종 오프라인 전체 분모는 null이다.
- [본문 작성 입력](../work/offline-translation-20261127/drafts): 승리 문구234개를 18개씩 13배치로 작성했다.
- [번역 체크포인트](../work/offline-translation-20261127/draft-checkpoint.json): 본문234/378,
  남은 본문144·기술표324·기타 범위 보류 원문. 최종 승인·독립 전체 검토·배포 자격은 없다.
- [원문 연결](../work/offline-translation-20261127/batch-source-bindings.json)과
  [통합 작성 후보](../work/offline-translation-20261127/authored-translations.json)를 저장했다.
  원문 ID·바이트·해시·제어 정보는 변경하지 않았다.
- [삽입 준비 구현 체크포인트](../work/offline-translation-20261127/insertion-prep/impl/checkpoint.json):
  본문378 symbolic relocation·원본 포인터 검증과 기술표26스트림 정적 roundtrip을 완료했다.
  실제234후보는 native 역매핑에 없는 ASCII `! , . ? ~`의 공급 부재로 명시 거부됐다.
  후보를 전각 기호로 임의 치환하지 않았다. `…`는 native 역매핑에 있다.
- 현재 후보의 고유 한글은478음절, 본문 항목별 최대27음절이다.
  기존 훅은64음절 한도로 전체 corpus를 지원하지 않는다. 장면별 은행·공통 기술표 페이지 설계가 남는다.
- 새 번역 ISO와 PCSX2 삽입 실행 테스트는 아직 수행하지 않았다. 과거 게임·폰트·도우미·검증 증거는 보존했다.

## 다음 작은 배치

현재 작성 완료 범위는 `victory.ja.000`–`victory.ja.233`이다.
다음은 `ending.ja.000`부터이며, `source_text`보다 `source_markup`과 `control_tokens`를 먼저 읽는다.
`FFFE:layout-reset`는 작성 입력에서 `[LAYOUT_RESET]`로 표현해 페이지 상태 전환을 보존한다.
후속 작성 도구는 [batch_io.py](../work/offline-translation-20261127/batch_io.py)다.
각 배치 후 `checkpoint`를 실행하여 중복·누락·source binding을 갱신한다.

순서는 남은 ending/story/invitation 후보 작성 → 기술표 후보 작성 → 문자·토큰·수요 검증 →
원문 공급과 전체 라우팅 구현 → 새 개발 ISO → 백그라운드 PCSX2 삽입 테스트다.
범위 미확정 DAT·GRC·BG·KOF와 원문 미판독은 별도 배치에서 해결하고 전체 완료 수치에 임의 포함하지 않는다.
다른 에이전트에 자유문장 번역 전체를 맡기기 전의 샘플 평가 조건은
`create-kr-patch/references/strategy/translation-workflow.md` §3.1을 따른다.
현재 후보는 대표가 작성했으며, 미평가 에이전트가 번역문을 생성하지 않았다.

진단 원문 대신 필요한 필드만 뽑은 증거는 [요청 진단 폴더](../work/request-rate-diagnosis-20261127)에 있다.
`sanitized-rate-errors.json`, `root-token-usage.json`, `request-growth-summary.json` 및 공식 문서 사본을 보존했다.
