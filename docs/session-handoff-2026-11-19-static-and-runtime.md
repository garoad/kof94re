# 정적 분석 3갈래·런타임 관측 도구 인계 — 2026-11-19

이전 [소비 경로 후속 인계](session-handoff-2026-11-18-consumer-followup.md)와 앞선 인계들은 당시 기록 그대로 보존한다.
이 문서는 그 이후의 추가 결과와 정정만 적는다. 새 번역·한글 글리프·삽입·제품 빌드는 0이다.

## 방침

사용자 결정(2026-11-19): 한글패치만 하므로 **팔레트·CLUT 조사는 하지 않는다**. 인덱스 색 그림은 원본 팔레트 인덱스를 그대로 쓰면 되므로
팔레트 표의 기록원, NEWPAL 포인터 관계, 실제 CLUT 색 적용은 범위에서 제외한다.

## 정정

| 항목 | 이전 | 정정 | 근거 |
|---|---|---|---|
| BG 슬롯 | 36,267슬롯 중 기본 참조 밖 18,764 | **철회**. 파일 89·90은 타일이 512바이트인데 128바이트로 세어 유령 슬롯 13,826개 포함 | [grc-bit4](../work/scope/japanese-next-2026-11-19/grc-bit4/findings.json) |
| bit4 오프셋 | +253..255 또는 -3..-1 | **부호 없는 0..+3**. `0x213BF0 bgez`는 항상 성립해 지연 슬롯 `andi 3`만 저장 | 524,288개 조합 에뮬레이션, 98개 검사 |
| 슬롯 분류 | 도달 후보 1,486 / 3,058 / 17,278 | 도달 가능 21,507 · 미확정 1,419 · 도달 불가능 3(BG09 공백) | 같은 폴더. 전체 프로그램 증명 아님 |
| hide() 실패 27회 | 원인 미확정 | 반환값 false는 창이 보인다는 뜻이 아님. 기동 완료 전에는 반영되지 않고, 기동 후에는 false를 반환해도 `isHidden`이 true. 호출 직후 화면 창 수 0 | [hide-diagnosis](../work/runtime/hide-diagnosis-2026-11-19/findings.json) |
| `.git/index` 불일치 | 원인 미확인 | 인덱스 mtime이 커밋 `ea52928` 시각과 초 단위 일치. 체크포인트는 커밋 전 빈 인덱스를 고정했고 이후 커밋으로 바뀐 것 | [git-index-note](../work/runtime/hide-diagnosis-2026-11-19/git-index-note.json) |

과거 hide 27회가 모두 같은 거동이었는지는 당시 로그에 `isHidden`이 없어 증명할 수 없다.

## 정적 분석 결과

| 조사 | 결론 | 남은 경계 |
|---|---|---|
| [한글 요구량·보호 셀](../work/scope/japanese-next-2026-11-19/font/summary.md) (아래 소비자 조사로 일부 보정) | NEW_MESS 일본어 고유 글리프 665(영어·스페인어 포함 678). 동시 N개 상한 N=1:85, 4:273, 16:482, 64이상:665. SK_PV 참조 283셀. MOZI16 280/512, S_JIS 280/1,168. 272–304 ○셀 33개는 여유 0 | 상태별 동시 표시 수, 경로별 한글 요구량, 전역 여유 셀은 null |
| [브라우저 글리프 경로](../work/scope/japanese-next-2026-11-19/browser-font/summary.md) | 493건은 본체 폰트가 아닌 `NF25_CD.ELF` 내장 폰트 블롭(ACCESS/NEC, 504레코드). Shift-JIS. 시스템 폰트 아님 | 정적 키 연결 122건 외 나머지 |
| [브라우저 블롭 해독](../work/scope/japanese-next-2026-11-19/browser-blob/summary.md) | **아웃라인 폰트**(선·3차 베지어), 압축 없음. 7,896셀 전부 파싱·재인코딩 동일, 게임 루틴 `0x2250d0` 에뮬레이션 일치. 493건은 고유 셀 455개, 2바이트는 1~5구·16~47구만 사용. 한글 삽입 후보: 48~84구 미사용 셀 재활용(추정), 85~94구 추가(추정, +940칸), 제자리 재포장(KS X 1001 2,350자 탐침 867,416바이트 ≤ 원본 1,434,984). 인덱스 8,836칸이라 현대 한글 11,172자 전체는 불가 | 최종 래스터라이저, 곡선 피연산자 9조합, 웹 렌더링 사용 여부, 변경 ELF의 로더 수용, 조회 변환 변경(null). 렌더·탐침은 로컬 폰트 의존. 한글 글리프 산출물 0 |
| [폰트 소비자](../work/scope/japanese-next-2026-11-19/font-consumers/summary.md) (부분) | NEW_MESS 21곳=17개 함수, 대사 글리프를 그리는 곳은 `0x211390` 1곳. NEW_MESS는 EE 정적(1,024셀 전체 상주)이므로 **한글 상한은 동시 글자 수가 아니라 고유 글리프 총수**. SK_PV는 7쪽 정적 상주, 상한은 26개 스트림 ID 합집합. 대사 상자 최대: 승리 2줄×17, 엔딩·스토리·초대 3줄×16 | 다른 화면 NEW_MESS 경로 전수, SK_PV 동시 스트림 수, MOZI16 업로드 방식, 경로별 한글 요구량 |
| [간판 7개](../work/scope/japanese-next-2026-11-19/signage/summary.md) | 정확한 원문 확정 0. BG81 map2 네온 후보 通/行/止/め(불확실), 안내판 후보 上石神井/五反田(미채택). BG80=BG01, BG81=BG02, BG88=BG09, 선택은 가변 바이트 `0x54CEF8` | 스테이지·레이어 확정, 글자 판독은 기계 검증 아님 |
| [GRC 동적 소비·간판](../work/scope/japanese-next-2026-11-19/grc/summary.md) | 간판 7개의 정확한 원문은 모두 null. BG81 map2 네온에 가나 모양 가능성 있으나 미확인 | 가변 인자 출처, BG09 나머지 101맵, 비BG 39파일 |
| [GRC bit4·여유 슬롯](../work/scope/japanese-next-2026-11-19/grc-bit4/summary.md) | BG 파일 안에 정적 근거로 쓸 한글 타일 공간 없음. 약한 후보는 BG09 공백 3슬롯(384바이트)뿐. BG88 912개는 글리프 시트로 보이는 구간이 있어 여유 아님 | 오버레이 호출자 `0x24E724`, 일부 간접 경로 |
| [KOF 47/48 writer](../work/scope/japanese-next-2026-11-19/kof-vm/summary.md) | 읽기 경로 확인(`0x21E510`·`0x21E620`). "VM"은 바이트코드 인터프리터가 아닌 스크래치패드 레지스터를 쓰는 네이티브 코드. `0xB2F740`을 `obj+0x80`에 쓰는 113곳은 저장만 하고 읽히지 않음. 가설은 지지되지 않았으나 반증도 못 함 | 인자 포인터 경유 reader 99건, 간접 핸들러 표 4곳, `NF25_CD.ELF`·`NTGUI2.ELF` |

각 폴더의 `verify.py`는 쓰기 없이 검증만 하며 독립 재실행으로 모두 통과했다. 이 검증은 해시·개수·명령어 재계산이며 소비나 언어를 증명하지 않는다.

## 런타임 관측 도구 (새 파일, 기존 도우미 불변)

- `tools/pcsx2_background_v2.swift`: hide 전후 상태와 입력 중 입력기·포그라운드 변화를 기록한다. 입력기 선택·앱 활성화 호출 없음.
- `tools/pcsx2_runtime_background_v2.py`: 격리 부팅에 PINE 소켓(포트 28211)을 켠다.
- `tools/pcsx2_pine_poll.py`: **읽기 전용** 32비트 읽기 opcode만 보낸다. 쓰기 명령은 코드에 없다. 값 변화만 보며 쓰기 PC는 알 수 없다.
- `tools/pcsx2_scripted_run_v2.py`: 타이밍이 정해진 PID 전용 입력, 폴링, 저장 시점별 스크린샷을 한 번에 실행한다.
- `tools/pcsx2_runtime_background_v2_ctl.py`: PINE을 끈 대조용 사본.

첫 PINE 시도는 부팅 직후 연결 중 렌더 창을 얻지 못해 PCSX2가 포그라운드가 되어 감독이 종료했다(포커스 침범 1회). 12초 지연 후 연결한 5회는 재발하지 않았다. 원인을 PINE으로 단정하지 않는다.

## KOF 47/48 폴링 결과

[findings](../work/runtime/kof-poll-2026-11-19/findings.json): 새 부팅 1회(478초, 폴링 39,045회), 저장 상태 적재 0, 메모리 개입 0.
TITLE → MAIN MENU → 캐릭터 선택 → 승리 대사(일본어)까지 도달했다. 요청 변수 `0xB2F758/760/768/780`은 한 번도 0이 아니었고,
`0xB2F788`만 값 3을 두 번 보였다(의미 미해독). 이 시나리오에서 KOF 요청은 게시되지 않았다. 엔딩·데모·NEOGEO MODE·NETWORK MATCH·PRACTICE는 가지 않았다.
이는 KOF 미사용의 증거가 아니며 두 컨테이너는 번역 범위에서 제외하지 않는다. 정상 플레이 전체 검증도 아니다.

포커스: 입력 53+98배치에서 PCSX2 활성화 0회. 입력기 ABC→Korean 변화가 1건 더 관측됐으나 그 시점 포그라운드는 Chrome이었고 헬퍼에는 입력기 선택 호출이 없다.
포그라운드 앱 쪽 전환 가능성이 있으나 원인은 계속 미확정이다. 연속 입력기 불변을 통과했다고 주장하지 않는다.

## 정정 추가 (폰트 소비자 조사)

- 이전 "동시 N개 상한"(N=1:85, 4:273, 16:482, 64이상:665)은 NEW_MESS 경로에서는 의미가 약하다. EE 쪽이 정적이므로 총량이 상한이다.
- MOZI16 "동시 ≤18"은 가정이었다. 호출자의 1회 그리기는 이름 8 + 숫자 2 = 10셀이다. S_JIS 표에는 0xFFFF 888개, 0x0FFF 0개라 "FFFF 건너뜀"은 확인되지 않았다.

## 사용자 결정 (2026-11-20)

- 브라우저 메시지 493건은 **번역 범위에 둔다**. 한글 삽입은 **미사용 셀 재활용**(48~84구 레벨2 한자 칸과 빈 레코드)으로 한다. 85~94구 추가와 제자리 재포장은 채택하지 않는다.
- 이 결정은 방침만 정한 것이다. 재활용 셀 목록, 한글 필요량, 글리프, 삽입은 0/null이다.
- 이번 세션의 문서 반영은 커밋하지 않는다. 수정 전 사본은 [preimage-3](../work/scope/japanese-next-2026-11-19/integration/preimage-3/SHA256SUMS)에 해시와 함께 있다.

## 다음 작업

1. 재활용 대상 셀 확정: 48~84구 칸이 다른 소비자에서 쓰이지 않는지, 보호할 칸이 있는지, 493건 번역에 필요한 한글 수와 비교. 변경 ELF의 로더 수용·체크섬 검증. 번역문이 48구 이상 SJIS 코드를 내보내는 경로(조회 변환 변경 필요 여부, 현재 null).
2. 다른 화면의 NEW_MESS 출력 경로 전수, SK_PV 동시 스트림, MOZI16 업로드 방식 등 폰트 소비자 잔여 null.
3. 필요하면 엔딩·NEOGEO MODE 등으로 KOF 폴링을 확장(입력 시나리오가 길다).

검증은 프로젝트 root에서 읽기 전용으로 실행한다.

```sh
.venv/bin/python -B work/scope/japanese-next-2026-11-19/font/build_font_budget.py --verify
.venv/bin/python -B work/scope/japanese-next-2026-11-19/grc/verify.py
.venv/bin/python -I work/scope/japanese-next-2026-11-19/grc-bit4/verify.py
.venv/bin/python -B work/scope/japanese-next-2026-11-19/kof-vm/verify.py
.venv/bin/python -B work/scope/japanese-next-2026-11-19/browser-font/verify.py
.venv/bin/python -B work/scope/japanese-next-2026-11-19/browser-blob/verify.py   # --full은 약 4분
.venv/bin/python -B work/scope/japanese-next-2026-11-19/font-consumers/verify.py
.venv/bin/python -B work/scope/japanese-next-2026-11-19/signage/verify.py
```

수정 전 문서는 [preimage](../work/scope/japanese-next-2026-11-19/integration/preimage/SHA256SUMS)(1차)와 [preimage-2](../work/scope/japanese-next-2026-11-19/integration/preimage-2/SHA256SUMS)(2차 반영 직전)에 해시와 함께 보존했다.
