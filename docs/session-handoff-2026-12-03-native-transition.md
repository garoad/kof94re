# 2026-12-03 비활성 버퍼의 native 전환과 reason10 수리

이 문서는 [이전 다중 글꼴 인계](session-handoff-2026-12-03-multiprovider-runtime.md) 뒤의
v8 새 부팅 실패와 재개한 수리를 연결한다. 현재 대표 폴더는
`work/translation-resume-20261203-05/`이며, 독립 호스트 검증과 새 실행은 진행 중이다.
이전 도우미·빌드·실패 증거·인계 문서는 보존한다.

## 범위와 기준

- 일본판 PS2 KOF ’94 Re-Bout SLPS-25448의 오프라인 일본어 텍스트·이미지를 한글화한다.
- 본문378·기술표324필드의 동결 초안은 유지한다. 온라인·영상 제외, 영어·Roman 이름 보존이다.
- 현재 입력은 `needs_review / development-poc-only / distribution_eligible=false`다.
  전체 소비 경로·그래픽 분모·화면 가독성·사람의 최종 문구와 서체 결정은 미완료다.
- v8 실패 기준은 [build-owned-02](../work/translation-resume-20261203-04/build-owned-02/artifact-manifest.json)의
  ELF `2facf0842a6a034fa1d8cf2a471b376867245710b68a367fd600fc4a0af5a86b`,
  ISO `86842c266c36e0ef0df2422849c810ccc04ab5ea96de250d448f9282a387ea9d`다.
  v8 독립 호스트68/68 PASS는 새 실행 실패를 해소하지 않는다.

## 재개 시 보존한 실패와 종료

[runtime-boot-03](../work/translation-resume-20261203-04/runtime-boot-03/)은 정상 TEAM PLAY/Brazil
입력의 새 부팅이다. 상태 적재0·RAM 개입0이며, 본문 mapper22/renderer3512 뒤 reason10으로
멈췄다. `03-completion-series.json`의 C0/selector는 owner3를 고정 관측한 값이며 실제 거부
owner와 동일하다고 해석하면 안 된다. 캡처 이름 `01-completed-source`는 watcher 시도의
이름이고 성공한 완료·복귀 판정을 뜻하지 않는다.

- 실제 scratch/last-rejection owner는 `0x54BF60`/slot0, job=`0x218270`, selector0,
  C0=`0x82838283`, marker14다.
- slot0 controller는 source0/registration0/providerFFFFFFFF/epoch0으로 한 번도 attach되지 않았다.
  v8은 이 버퍼의 bit15 값을 먼저 검사해 live로 분류한 뒤 source-table 하한 검사로 reason10을 냈다.
- owner3의 source는 `dlg.004a4f50`, C0=`0x1E5B4D4`/FFFF, selectorFFFFFFFF다.
  정상 source/registration/provider0/epoch1과 관리22셀은 별도 plane `0x82E3F0`에 남는다.
- 원본 marker14 경로는 native `0x211800` 소비를 선택한다. `0x215070`의4KiB clear와
  `0x2151B0`의 byte tile 복사로 native slot0 버퍼 전체4096B가 재구성된다.
  그 버퍼의258개 bit15 값은 한글 글리프 공급의 증거가 아니다.
- 실패 스크린샷은 파란 영역과 붉은 세 캐릭터 실루엣의 전환 프레임이다.
  이를 완성 대사 화면이나 정상 복귀 합격으로 세지 않았다.
- 재개 후 PID32840/감독32784를 SIGTERM으로 종료했다. 종료0, 포커스 관측12097·침범0,
  hide 실패17이다. 앱 활성화·전역 입력기 전환을 수행하지 않았다.

[실패 상태](../work/translation-resume-20261203-04/runtime-boot-03/captures/01-completed-source/state.p2s)
· [재개 read-only 관측](../work/translation-resume-20261203-05/reason10-state-observation.json)
· [종료 기록](../work/translation-resume-20261203-05/prior-runtime-shutdown-review.json)
· [원본 native 재구성](../work/translation-resume-20261203-05/reason10-source/native-byte-tile-plane-reconstruction.json)

## 수리 후보와 정적 검증

새 [v9 backend](../work/translation-resume-20261203-05/lifetime-repair/build_multi_provider_v9.py)는
canonical owner/slot/plane 검사 뒤 source0/registration0/providerFFFFFFFF인 비활성 tuple을
확인하면 native 버퍼를 glyph ID로 해석하지 않고 원래 dispatcher로 돌아간다.
비활성 tuple의 부분 손상은 reason10으로 거부하고, 실제 attachment의 live 태그·provider·
FFFE·source rebind·clear/retire 검사는 유지한다. epoch/lastC0만으로 비활성을 정하지 않는다.

본문·기술표 문구와 직렬화·한글 은행·메타데이터 payload는 그대로다.
새 [완전 계획](../work/translation-resume-20261203-05/plan-attachment-01/checkpoint.json)과
[개발 빌드](../work/translation-resume-20261203-05/build-development-01/artifact-manifest.json)는
원본 기반 Expected Write1159개, 설치 훅7개, ELF 독립 합성, ISO write3개,
ISO9660/UDF 재추출·최종 차이 검증 PASS다.

- 새 ELF: `b604e620087a07c32ccd6831cb9489581ae84b4c25bee850ac1bc0bcbba6aac9`
- 새 ISO: `cbc8e44d261ae4c64969e0d69e4baf91e11c5377ccc1fe632e59ddfaf718aaaf`
- 실제 실행·회귀 합격과 배포 자격은 아직 부여하지 않았다.

## 진행 담당과 다음 검증

- `reason10-source/`: 원본 실패 버퍼의 byte tile 의미·caller·clear/write 근거와 입력해시.
- `reason10-host/`: exact failure/v9 native parity, inactive·partial tuple·geometry 손상,
  실제 owner3 EOF, FFFE/rebind/CONTINUE/612등록/SK 회귀의 독립 scalar 호스트 검사.
- `graphics-go-consumer/`: GRC404 KOF94_GO.GRC의 원본 reader와 실제 선택 경계 조사.
- 대표만 새 PCSX2를 숨긴 백그라운드 방식으로 실행·입력·캡처·종료한다.
  상태 적재와 RAM 개입 없이 먼저 완료 대사·FFFF 지속 표시·native CONTINUE 복귀·
  기술표 퇴출/재진입을 검증한다. watcher 실패와 저장 상태 적재는 별도로 구분한다.

이후 정상4승·Story/엔딩·추가 폰트 경로·실제 화면과 가독성·미귀속 그래픽의 소비 범위를
계속 연결한다. 알려진 실패를 숨긴 개발 산출물이나 정적 PASS를 완성 패치로 배포하지 않는다.
