# Noto Sans KR 라이선스 확인 — 2026-11-27

사용자 질문 “notesans 폰트는 저작권 문제 없나?”에 대해 프로젝트에서 실제 사용하는
**Noto Sans KR Bold 2.004는 SIL Open Font License 1.1 조건으로 한글 패치에 사용·변환·포함·재배포할 수 있음**을 확인했다.
저작권이 없는 폰트라는 뜻은 아니다. 폰트 데이터를 배포할 때 저작권 고지와 라이선스를 보존해야 한다.

## 확인한 파일과 근거

- 선택 원천: [config/menu-poc.json](../config/menu-poc.json)의 Noto Sans KR Bold 2.004.
- upstream commit: `523d033d6cb47f4a80c58a35753646f5c3608a78`.
- `local/fonts/NotoSansKR-Bold.otf`와 `work/reference/NotoSansKR-Bold.otf`는 각각
  4,816,044바이트, SHA-256 `5a6ceb287ed2fc6cfc6213144ebea68cbd94b20fc9eb873d8486493bf02d9bda`로
  선택 원천과 일치한다.
- 선택 OTF의 name table에서 `© 2014-2021 Adobe (http://www.adobe.com/).`, 버전 2.004,
  SIL OFL 1.1 선언을 직접 읽었다.
- [선택 커밋의 공식 LICENSE](https://github.com/notofonts/noto-cjk/blob/523d033d6cb47f4a80c58a35753646f5c3608a78/LICENSE)를
  다시 내려받았다. 4,301바이트, SHA-256
  `6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2`로 기존 폰트 설계 증거와 같다.
- [공식 OFL FAQ](https://openfontlicense.org/ofl-faq/)의 1.1.1·1.1.2·1.3·1.4·1.20·1.21·3.1·3.2·3.3·5.6을 확인했다.
  확인 당시 FAQ 표기는 `1.1-update8 (November 2026)`이다.

직전 폰트 후보·검증 상태는 [네오지오 폰트 인계](session-handoff-2026-11-27-neogeo-font-runtime.md)와
[본문 폰트 설계 인계](session-handoff-2026-11-25-font-design.md)를 확인했다.
이번 확인은 최종 서체 채택이나 가독성 합격을 뜻하지 않는다.

## 현재 사용 방식에 적용되는 조건

1. OFL은 사용·수정·embedding·재배포와 다른 소프트웨어에 포함한 상업적 배포를 허용한다.
   FAQ 1.4에는 게임도 명시돼 있다. 별도 사용료나 사용 허락을 받을 필요가 없다.
2. 실행 중 문자 코드로 선택하는 비트맵 글리프 은행은 폰트 데이터를 변환한 결과로 관리한다.
   OFL의 Modified Version 정의에는 형식 변경과 다른 환경으로 이식하는 경우가 포함된다.
   이 글리프 데이터에 OFL을 유지하고, 배포본에는 선택 폰트의 저작권 고지와 영문 OFL 전문을 동봉한다.
   출처 링크만 있는 현재 설정·개발 기록을 최종 배포본의 고지 동봉 확인으로 간주하지 않는다.
3. 폰트로 문구를 그린 고정 메뉴 이미지 등 완성 그래픽은 별도다.
   FAQ 1.1.1·1.1.2는 일반적인 그래픽 결과물 자체에 OFL 적용이나 저작권 표기가 필요하지 않다고 설명한다.
   현재 프로젝트에는 실행용 글리프 은행도 있으므로 최종 배포본에 폰트 고지를 함께 넣는 방식을 사용하면 된다.
4. OFL 유지 의무는 폰트 기반 부분에 적용된다. 이 폰트를 포함한다고 게임이나 패치 코드 전체를 OFL로 공개할 의무가 생기지는 않는다(FAQ 1.3).
5. 폰트 또는 개별 폰트 구성요소만 단독으로 판매할 수 없다. 저작권자나 저자의 이름을
   수정판을 보증·추천한다는 광고에 사용할 수 없다.
6. Reserved Font Name이 선언된 폰트의 수정판에는 해당 이름 제한이 적용된다.
   확인한 선택 OTF의 저작권·라이선스 name record와 선택 커밋의 LICENSE에서는 별도 RFN 선언을 확인하지 않았다.
   Noto 계열의 다른 파일이나 다른 폰트로 이 확인 범위를 확대하지 않는다.

## 증거와 다음 작업

- [파일·라이선스 검증](../work/font-license-20261127/verification.json)
- [현재 OTF의 name table](../work/font-license-20261127/font-name-records.json)
- [보존한 공식 LICENSE](../work/font-license-20261127/upstream-LICENSE.txt)
- [공식 FAQ 출처·해시](../work/font-license-20261127/faq-source.json)
- [관련 FAQ 원문 발췌](../work/font-license-20261127/faq-relevant-excerpts.txt)

병렬 FAQ 조사 에이전트는 모델 rate limit으로 시작에 실패했다. 대표가 공식 FAQ를 직접 내려받아 확인했다.
시스템 Python에는 fontTools가 없어 기존 `.venv/bin/python`으로 OTF name table을 확인했다.
과거 증거·도우미·폰트·게임 데이터는 변경하지 않았고, 새 빌드나 PCSX2 실행은 하지 않았다.

최종 배포 패키지를 만들 때 저작권 고지와 영문 OFL 전문을 실제 동봉하고,
변환한 글리프 은행의 출처와 OFL 적용 범위를 명시한 뒤 패키지에서 확인한다.
이번 작업은 배포 패키지 자체의 고지 검증을 수행한 단계가 아니다.
