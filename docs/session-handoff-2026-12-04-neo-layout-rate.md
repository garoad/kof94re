# 2026-12-04 Neo 초대장 잘림 원인·토큰 처리량 제한·배치 수리

[이전 v11 인계](session-handoff-2026-12-03-rate-neo-clipping.md)를 이어받았다.
새 대표 폴더는 `work/translation-resume-20261204-01/`이며, 기존 원문·번역·빌드·
도우미·캡처·실패·인계 문서를 보존했다. 진행 중인 배치 후보는 아래 경로에서 확인한다.

## 범위와 고정한 제품

오프라인 일본어 텍스트·이미지가 대상이고 온라인·영상은 제외한다. 영어와 Roman
이름을 보존한다. 본문378·기술표324필드의 동결 입력은 `needs_review /
development-poc-only / distribution_eligible=false`다. 이번 단계의 문구·폰트 변경과
새 제품 빌드는 아직0이다. 최종 번역·서체·배치 승인, 전체 경로·분모·배포는 미완료다.

v11 기준은 `work/translation-resume-20261203-08/build-development-01/artifact-manifest.json`이다.
ELF `f35c5788b39bfd0bde6a5692a69599f439f7bc09dc2f179a202f78af74e6309a`,
ISO `d26c88622e20feb467876497912af4149ba94ec0e7308fd245d57a40b3d9b80a`다.
1048등록·metadata41696/43008B·기존598016B 예약이며, v11의 통합1563 checks와
actual-binary host10002사례는 이전 인계의 정확한 증거를 따른다. v10 실행 결과를
v11 main32/SK 실제 실행 검증으로 전용하지 않는다.

## 초대장 잘림의 원인 확정

[원인 보고서](../work/translation-resume-20261204-01/gs-pipeline-source/report.json)의
HW frame2 draw39는 원본 게임의 좌우 검정 마스크28개를 그린다. 실제 정점은
x[-16,16)·[624,656), y[0,448)이고, SCISSOR와 target 폭은640이다.

표시 버퍼의 `로`는 마스크 전252 native foreground·오른쪽128px이며, 마스크 뒤124·
오른쪽0이다. Merge 전 출력도 뒤124와 exact다. 다음 backbuffer의 글자 draw55는
full252를 다시 그린다. 원인은 원본 게임의 다음 프레임 검정 띠 덮어쓰기이며,
폰트 누락·작은 target·SCISSOR·명시적 crop로 돌리지 않는다. 이전 Screenshot의
448→480 변환에서 사라진196px와 native128px는 서로 다른 분모다.

독립 source/실제 ELF/saved EE834 words와245 checks, 입력244파일·출력89파일 해시가
PASS다. 원본 검정 tile·CLUT도 보존됐다. 원인 확정은 이 장면에 적용되며 다른 장면의
모든 배치·겹침을 통과했다는 뜻은 아니다.

## 숨긴 진단 실행과 비교 한계

[실행 요약](../work/translation-resume-20261204-01/runtime-diagnosis-summary.json)의
4실행은 모두 같은 v11 ISO의 호환 저장 상태 적재다. 새 부팅0·적재4·RAM개입0·캡처4·
PID 입력11배치다. PID9117/10044/10319/10617은 모두 종료0이다.
포커스5726회·침범0·hide false52를 보존한다. 앱 활성화·전역 입력기 전환은 하지 않았다.

- HW01: 원래 page3 상태를 적재해 다시 그렸고 같은 오른쪽 잘림을 재현했다.
- SW01: 첫 복원 프레임의 Screenshot은 전체 검정이다. 실제 글자는 backbuffer1180에
  그렸지만 GetOutput은 아직 빈 표시 버퍼0을 읽었다. 잘림 비교 PASS로 세지 않는다.
- HW02: F5 `FrameAdvance(1)` 세 번, frame2만 draw 기록을 수집했다. 진단 저장 상태의
  HW cache 동기화를 위해 새 격리 설정에만 `UserHacks_ReadTCOnClose=true`를 썼다.
- SW02: HW02의 동기화 상태를 적재했다. HW/SW Screenshot 전체 RGB 차이0이며
  SHA256 `8159f2`로 시작하는 정확한 해시는 독립 비교 보고서를 따른다.

최초 `runtime_step_v2.py` 출력의 `state_loads=0`은 단계에서 새 적재를 하지 않았다는
뜻으로만 읽는다. run의 `launch.json`과 capture는1이다. 새 v3는
`state_loads_in_step`과 `run_state_loads`를 분리했고 기존 출력은 보존했다.

## 전체 배치 후보와 남은 검증

[표시 변환](../work/translation-resume-20261204-01/gs-pipeline-source/consumer-screen-transforms.json)은
default32px에서 main32와 Neo16의 실제 별도 계산을 확인한다. 현재 Neo의 CA2에서
온전히 보이는 한 줄은17셀이다. 조건부378본문/518쪽 중86쪽이17셀을 넘는다
(승리59·엔딩12·스토리14·초대장1). 승리 시작 row29의3행을 함께 지켜야 한다.
특수 scale·다른 anchor·다른 장면의 겹침은 별도 미확인이다.

새 단일 담당 `/root/layout_candidate_small_04`는
`work/translation-resume-20261204-01/layout-candidate/`에 배치 후보와 독립 검증기를 작성 중이다.
동결 입력과 모든 non-LF 문자·공백·보호 `[LAYOUT_RESET]`를 보존하고,
필요한 LF 변경만 별도 derivative로 기록한다. 현재 후보 채택·serializer 통합·새 빌드·
수리 뒤 회귀는 완료하지 않았다. 다른 에이전트는 실행하지 않는다.

## 소비 경계 조사

[DAT 결과](../work/translation-resume-20261204-01/dat-offline-followup/report.json)는
MC05/1B/1D/1E14개 ID에 새 양성0이다. MC 직접77콜·일반 적재25부모·배경896개
table 시작·signed-byte256사례·보호17span 등을 확인했다. 입력28·260명령·9분기·
48파일 seal PASS이며, 누적33/341·DAT 미확정306/339를 유지한다. 계산/간접/변경된
메모리 producer와 콜백·수명이 남아 있다. 인증95나 shared DAT339를 전역 제외하지 않는다.

GRC 담당은 처리량 제한으로 종료됐다. 원래9파일은 보존했고,
대표가 새 `grc-audit-01/verify-replay.py`로 재검증한
[독립 결과](../work/translation-resume-20261204-01/grc-audit-01/verification-independent.json)는
71범위·3215명령 word·5table·host184사례/2554892 instructions PASS다.
과거 BG08 flag주소568138은 signed low를 적용한558138로 정정된다. 로컬 분기·필드
검증은 전역 callee 완료·파일 소비·실제 경로가 아니다. 새 귀속·제외0/잔여20을 유지하고,
bit40 producer·alternate stage UI의 정상 진입·MOJI 전체 소비는 남아 있다.

## 다시 발생한 처리량 제한

사용자가 스트림 오류를 물었고 이후 다시 제한을 관측했다. 실제 담당 실패는
`gpt-6.1-sol / eastus2 ... exceeded token rate limit`이다.
[현재 진단](../work/translation-resume-20261204-01/stream-diagnosis/current-rate-limit.json)에
오류·출처·최근 token usage를 보존했다. 대표 최근 입력152139·담당 최대222081이다.
서버의 정확한 TPM/window·Retry-After·cache 산정은 확보하지 못했다.

전역 Azure HTTP/stream retry는 이미0이다. 프로젝트900000/200000 요청값을 보존했고
설정·계정 quota·모델 용량을 변경하지 않았다. 실패 담당을 재시작하지 않았으며,
큰 대표 문맥과 병렬 호출을 반복하지 않도록 후속 모델 작업을 좁은 새 단일 세션으로 나눴다.
이번 오류는 HTTP413/요청 본문 제한이나 컨텍스트 초과로 세지 않는다.

공식 [스트리밍 문서](https://developers.openai.com/api/docs/guides/streaming-responses)와
[오류 설명](https://developers.openai.com/api/docs/guides/error-codes)을 실제 내려받아
`stream-diagnosis/official-fetch.json`에200응답·해시를 보존했다. 최초 스트림 중단 자체의
정확한 상세 오류는 확보하지 못했고, 이후 담당의 토큰 처리량 제한만 확정했다.

## 다음

배치 후보의 원문·공백·보호 제어·줄 폭·행 수를 독립 확인한 뒤 원본 기반 serializer와
완전 Expected Write 빌드에 연결한다. 실제 누적 ELF/ISO·host 검증과 숨긴 새 부팅의
초대장·긴 대사·main32/SK·대표 Story/ending 회귀를 수행한다. 최종 사람 승인·전체 오프라인
분모·전체 정상 플레이·물리 PS2·배포 검증은 별도 미완료로 유지한다.
