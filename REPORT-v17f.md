# v17f — zodiac v0.3.1 문장 교체

## 범위·대조

- 작업일: 2026-10-04. 시작 전 SHA-256 `b469ef6c01a3aa532bb70414060b1670ff44004858dec83cf227210f59a8f0bb` 일치. 제공 카드 원문은 수정하지 않았다.
- 이전 승인 카드: 커밋 `494f13b39d75dc671174b93662ece0264c278be6`의 v0.3.0, 해시 `2c43deb4ddd88f5e21491b13ca3d9c3149278f14e6d9c33a51c2864b3c65f564`.
- 문장 변경은 47개 필드: personality.strength 11개(뱀 제외), personality.love 12개, personality.work 12개, yearly.2027.money 12개.
- love 12개·money 12개·work 10개는 각 '연애에서는 ', '돈에서는 ', '일에서는 ' 머리말만 삭제됐음을 글자 단위 대조한다. chen·shen work 두 개는 추가 문장 변경이 승인 범위다.
- 위 필드를 이전 값으로 되돌린 메모리 사본에 version/changelog만 복구하면 전체 JSON이 이전 카드와 정확히 같다. 키 추가·삭제, 구조·레이아웃·검사 규칙·선택 조건·ui_text 변경은 없다. changelog는 v0.3.1 한 항목만 추가됐다.
- 런타임 파일 변경은 zodiac_topics.py의 핀 한 줄뿐임을 검사한다. local_web.html/local_web.py는 바이트 동일. 엔진·개인 입력·상태 질문·API 변경 없음.
- 기존 v17b~e의 핀/버전 기대값은 현재 승인본으로 갱신했다. v17e 전문 부록은 v0.3.0 원문과 대조해 그대로 보존한다. 현재 화면의 24개 카드 원문·소제목·ui_text 검사는 계속 현재 카드로 수행한다.
- 기존 골든 JSON 23개, staged REPORT-v14b.md 및 미추적 REPORT-v17a.md는 보존하고 이번 커밋에서 제외한다. 카드 포함 로컬 커밋만 수행하며 push하지 않는다.
- 프로젝트 saju-evidence-loop의 E-018(skip 0)·E-020(소제목 검사) 절차를 사용하고 보관소 실행 기록을 남긴다. 검사 규칙은 이번에 변경하지 않았다.

## 검사

|로그|결과|
|---|---|
|tests-v17f-red.log|3 tests, 실패 1/오류 1. 구 핀·미작성 보고서 검출. 카드 변경 범위 검사는 통과. 보존|
|tests-v17f-targeted.log|34 tests 통과, 실패 0, skip 0, 60.269초|
|tests-v17f-full-final.log|369 tests 통과, 실패 0, skip 0, exit 0, 542.133초|
|tests-v17f-archive.log|CHECK OK 68 sources / MEMORY OK 14 records·255 links / IMPROVEMENTS OK 1|

전용 검사: prototype에서 SAJU_ENGINE_PATH 지정 후 `python -B -s -X utf8 -m unittest test_v17f test_v17e test_v17d test_v17c test_v17b -v`.

전체 검사(저장소 루트):

```powershell
$env:SAJU_ENGINE_PATH=(Resolve-Path '../../restored-20260924/dhsm/work/saju-kr-engine-resume-20260915').Path
& '../../portable-runtime/python.exe' -B -s -X utf8 prototype/run_tests.py *> tests-v17f-full-final.log
```

개인 출생 입력·외부 API는 사용하지 않는다. 기존 합성 회귀만 실행하며, 실기기 픽셀·스크린리더 검사나 예측 타당성 검증을 뜻하지 않는다.

최종 확인: skip을 실패로 처리하는 전체 runner로 skip 0 통과. 기존 골든 JSON 23개 불변, flow 재생·HTTP/CLI 대조·v17b~f 회귀가 통과했다. 카드 해시 재확인 일치, 엔진 3012c1e65d2b6f1e372df205c9947fa084780fde 및 작업 트리 불변. 보류한 구현 항목 없음.

## 열두 띠 조립·검사와 글자 수

기존 prose() 기준: 제목·소제목을 제외한 각 카드의 본문을 공백 하나로 연결해 센다. 성격 150~450자, 연간 250~650자 및 기존 금지어·어미·숫자·질문·용어·원문 일치 검사를 적용한다. 요청에 따라 문장 전문 부록은 생략한다.

|띠|성격 글자 수|연간 글자 수|조립·검사|
|---|---:|---:|---|
|쥐띠|255|293|통과|
|소띠|249|301|통과|
|호랑이띠|225|299|통과|
|토끼띠|210|271|통과|
|용띠|227|293|통과|
|뱀띠|223|267|통과|
|말띠|213|311|통과|
|양띠|218|290|통과|
|원숭이띠|232|302|통과|
|닭띠|214|279|통과|
|개띠|212|317|통과|
|돼지띠|218|301|통과|
