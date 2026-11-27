# KOF ’94 Re-Bout 한글패치 작업

PS2 일본판 SLPS-25448의 한글패치 분석·빌드 도구와 조사 기록이다.
현재는 **오프라인 일본어 텍스트·이미지의 원문 조사·한글화**를 진행하며 온라인 모드와 영상은 범위에서 제외한다.
영어 문구와 Roman 이름은 원문으로 보존한다.

작업 요약은 [작업 기록](docs/worklog.md)에, 상세 결과와 다음 작업은 `docs/session-handoff-*.md`에 기록한다.
원문 목록과 범위는 [번역 대상](docs/translation-targets.md)과 [진행 상태](docs/scope-status.json)를 따른다.

## 설치된 환경

- create-kr-patch 스킬 3.4.0, 안정 채널 main
- Python 3.15.2, 프로젝트 전용 .venv
- pycdlib 1.22.0: ISO9660/UDF 조사·추출
- Pillow 13.0.0, fonttools 4.68.0: 글리프·이미지 처리와 문자 공급 확인
- Capstone 5.0.9, pyelftools 0.33: ELF·명령 분석; PS2 R5900 전체 ISA 지원을 뜻하지 않음
- Rabbitizer 1.16.2: R5900 명령 분석에 사용; 코드·참조 전체의 도달성 증명을 뜻하지 않음
- 7-Zip 26.06, xdelta3 3.2.2: 디스크 조사·향후 배포 패치 생성
- PCSX2 2.8.2, 일본판 BIOS v2.00

원본 ISO의 기준은 [source-profile.json](config/source-profile.json),
에뮬레이터·BIOS 기준은 [runtime-profile.json](config/runtime-profile.json)에 있다.
이 프로필은 현재 조사 기준이며, 패치 빌드의 지원 리비전 인증은 이후에 확정한다.

## 다른 환경에서 도구 준비

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    brew install xdelta sevenzip
    brew install --cask pcsx2

Mac 기본 앱 경로 외에 설치했다면 configure_pcsx2.py와 run_original.py의
--emulator 옵션으로 실행 파일을 지정한다.

## BIOS 연결

    .venv/bin/python tools/configure_pcsx2.py --bios bios/Scph70000.bin

선택한 BIOS의 크기·SHA-256을 검증하고 local/PCSX2/bios에 작업용 복사본을 만든다.
MEC·NVM 등 동반 파일도 처음 설정할 때 복사한다.
PCSX2의 설정·메모리카드·캐시는 local/PCSX2 아래에 둔다.
실행 중 BIOS 설정 데이터가 바뀌어도 제공한 원본 BIOS 폴더에는 쓰지 않는다.

## 원본 검증과 조사

아래 명령은 현재 폴더에 ISO가 하나 있을 때 바로 사용할 수 있다.
다른 원본 위치는 --iso에 파일 경로를 지정한다.

    .venv/bin/python tools/disc.py verify --iso ./*.iso
    .venv/bin/python tools/disc.py survey --iso ./*.iso

survey는 조사 전용이며 새 입력도 살펴볼 수 있다.
verify와 extract는 원본 크기·해시 및 디스크 구조가 등록된 기준과 일치해야 진행한다.
조사 결과는 work/disc-manifest.json에 생성된다.
ISO9660 파일의 LBA·바이트 범위와 UDF의 실제 경로를 각각 기록한다.

## 분석 후보 추출

    .venv/bin/python tools/disc.py extract --iso ./*.iso \
      --path '/SYSTEM.CNF;1' \
      --path '/SLPS_254.48;1' \
      --path '/DATA/BASE/TITLE.BIN;1' \
      --path '/DATA/BASE/PSEL.BIN;1' \
      --path '/DATA/BG/NEW_MESS.GRC;1' \
      --path '/DATA/SUB/WIN_DEM/WDEM0.GRC;1'

파일은 work/extracted에 추출하며, 원본 ISO의 해당 범위와 크기·SHA-256이
일치하는지 확인한다. 동일한 기존 결과는 재사용하고 다른 내용은 덮어쓰지 않는다.
파일명에서 추정한 화면 역할은 [후보 지도](docs/text-map.json)에 기록한다.

## 자동 런타임 검증

자동 검증은 [창을 숨긴 백그라운드 실행](docs/pcsx2-background.md)을 따른다.
새 work/ 폴더·PID 전용 입력·저장 상태 캡처와 종료 후 포커스 로그를 확인한다.
앱 활성화와 전역 입력기 전환은 하지 않는다.

## 대사 추출과 검증

    .venv/bin/python tools/dialogue.py extract --iso ./*.iso
    .venv/bin/python tools/dialogue.py verify --iso ./*.iso
    .venv/bin/python tools/dialogue_audit.py --iso ./*.iso

번역 작업용 CSV는 work/dialogue/dialogue.csv에 생성한다.
원문·코드·제어 토큰·좌표·포인터 관계는 source.json에 보존하고,
글리프 사용량과 원본 한자 그림은 glyph-usage.json, font-kanji.png에 기록한다.
재추출은 CSV의 status, target_text, translator_note를 보존한다.
원문 필드 변경이나 ID 누락·중복은 오류로 처리하며 기존 CSV를 덮어쓰지 않는다.

추출 구조와 검증 방법은 [대사 조사 문서](docs/dialogue-extraction.md)를 따른다.

## 버전 관리

ISO·BIOS·추출물·실행 캡처는 .gitignore로 제외한다.
도구·설정 기준·조사 기록만 버전 관리하며 원본 이미지나 BIOS는 커밋하지 않는다.
