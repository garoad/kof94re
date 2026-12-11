# 한글 패치 (xdelta)

상태: `needs_review / development-poc-only`. 개발 후보이며 사람 승인·배포 전입니다.

## 만들어지는 결과
- 원본: 일본판 `NeoGeo Online Collection Vol. 1 - The King of Fighters '94 Re-Bout (Japan).iso`
  - 2,719,744,000바이트
  - SHA-256 `2d70e34a9c968070979644e4c3789ebffec7d1f78d59a1b4f8b3a4e232058ade`
- 결과 ISO SHA-256 `27ff963c911049188ebbc41a715d752687274624e24b9e6c3ea4088fd40da62b`

## 적용 (OS 무관)
xdelta3 3.x가 있으면 됩니다(Windows는 xdelta3 실행 파일, macOS `brew install xdelta`, Linux 패키지).
```
xdelta3 -d -s "원본.iso" patch/xdelta/kof94-ko-dev.xdelta kof94-ko.iso
shasum -a 256 kof94-ko.iso      # 위 결과 SHA-256과 같아야 합니다
```
Windows PowerShell은 `Get-FileHash -Algorithm SHA256 kof94-ko.iso`로 확인합니다.

| 파일 | 크기 | 설명 |
|---|---|---|
| `xdelta/kof94-ko-dev.xdelta` | 약 120KB | 기본판. xdelta3 명령줄·최신 도구용 |
| `xdelta/kof94-ko-dev-compat.xdelta` | 약 168KB | 보조 압축·앱 헤더 없음. LZMA를 못 푸는 구형 GUI 패처용 |

원본 ISO가 다르면 xdelta3가 중간에 실패하거나 SHA-256이 달라집니다. 결과 SHA-256을 꼭 확인하세요.

## 바뀌는 것
- 실행 파일 `SLPS_254.48`: 한글 렌더링 코드와 글리프 데이터를 넣은 판으로 교체(ISO 안에서 위치 이동)
- `DATA/MC/*.DAT` 28개, `DATA/LOGO/LOGO02.DAT`: 번역한 화면 그림
- ISO9660/UDF 디렉터리 기록

## 글꼴 고지
- NEOGEO MODE 16px 글리프: Neo둥근모(NeoDGM) v1.601, SIL OFL 1.1 → `licenses/OFL-NeoDGM.txt`
  (예약 이름 "Neo둥근모", "NeoDunggeunmo" 등은 이 패치의 이름으로 쓰지 않습니다.)
- TEAM PLAY 32px 글리프: Noto Sans KR Bold 2.004, © 2014-2021 Adobe, SIL OFL 1.1 → `licenses/OFL-NotoSansKR.txt`
- OFL은 글꼴 부분에만 적용되며 패치 전체를 OFL로 공개할 의무는 없습니다. 글꼴만 따로 판매할 수 없습니다.

## 한계
- 에뮬레이터(PCSX2)에서만 확인했고 실기 검증은 없습니다.
- 미관측 화면이 있습니다(메모리 카드 화면 일부, 승리 대사 일부).
- 네트워크 관련 화면·영상은 번역 범위 밖이고 영어 글자는 그대로 둡니다.
- 위 고지는 법률 자문이 아닙니다.
