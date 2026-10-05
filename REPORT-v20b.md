# v20b — 만세력 페이지 구현

작업일: 2026-10-05. 시작 풀이 HEAD `1b61b5a`, 엔진 HEAD `3012c1e`.
개인 입력은 사용하지 않았다. 합성 ordinary 및 기존 합성 fixture만 사용하며 입력·결과를 파일/로그에 저장하지 않는다. 외부 배포와 push는 하지 않는다.

## 1. 시작 확인 및 범위

- `cards/manse-cards-draft-v0.1.json` v0.1.0 SHA-256: `25b39cd44691a4cf3bb889fdea7a74a0cca44411cb7905bb18120ca88e57ff88` 일치.
- 카드 파일은 제공된 원문 그대로 추가한다. 기존 카드·엔진·골든을 수정하지 않는다.
- `REPORT-v20a.md`의 P/C/F/A 경로와 보류 원칙을 사용한다. 신규 `prototype/manse.py`는 표시용 투영이며 엔진 계산을 대체하지 않는다.
- 카드의 대운 설명 중 ‘열 여덟 개’는 사용자 지시의 **기존 8개 유지**에 따라 8개 열로 구현했다. 문구 자체는 수정하지 않았다.
- 기존 공유 메뉴·입력 폼·통신 오류 안내는 유지한다. **새 만세력 결과 페이지**의 문장은 카드 `labels/help/notes/status/required_disclaimer`만 사용한다. 이름·날짜·수치 등 값은 엔진/기존 함수 또는 요청한 표시 변환이다.

## 2. 표시 경로와 보류

|순서|구현/재사용 경로|후보·보류 처리|
|---|---|---|
|출생 정보|메모리의 request/도시, P.calendar_conversion, C.intervals 및 calculation_trace.apparent_solar|정확한 단일 instant만 시각·보정 표시. 미상은 두 행 숨김. 날짜 넘김 포함. 민간시각 대비 총 차이를 Decimal HALF_UP으로 분 반올림하고 부호 표시. offset≠32400이면 카드 고지.|
|사주표|C.pillars, C.facts, F.stem/F.branch, main_qi.MAIN_STEMS|시·일·월·년 순. 한자/한글·음양·오행. 지장간 목록 순서 유지. 본기 stem_id가 하나만 일치하고 십성이 active/eligible인 경우만 사용. 칸마다 후보 공통값, 다른 칸은 differs_cell. 미상 시주 전체는 모름.|
|오행/생극도|C.element_counts 및 기존 element_method, F.element_relation|8글자 집계 공통값만. 카드 지시대로 정수 반올림하여 표시 합계가 100이 아닐 수 있음. SVG 외곽 생 화살표/내부 극 점선·오행 라벨로 색 외 구분. 새 갈래 표 없음.|
|십성|main_qi.count_candidate(exclude_hour=False)|일간 제외·일지 포함 정상 합계 7. complete=false 또는 후보 개수 불일치면 counts_time_unknown. 다섯 갈래 및 열 십성 이름/개수/퍼센트.|
|신강·신약|P.strength.status/method/data.verdict|ok 및 기존 이재승 기준일 때 네 단계 중 판정만 강조. 점수·범위·백분율은 표시하지 않음.|
|합·충·형|C.relations, C.three_combination_frames|active·production_eligible만. 천간합/지지충/지지형/육합/삼합, 후보 공통 관계만. 미상 시주 관련 관계 제외. 비공통 관계가 있으면 differs_cell, 없음으로 위장하지 않음.|
|대운|report.daeun_rows, 기존 mvp_periods.relations + 본기 조회|8개, 늦은 대운이 왼쪽. 시작 연도는 transition_bounds에서 기존 rows가 투영한 start_years. 시작 나이 라벨 재사용. 현재 판정도 기존 rows 재사용. 구분 누락/후보 차이는 카드 보류.|
|연운·월운|KasiPeriods + assemble_flow 검증 + newyear.month_rows의 13개 절 경계|올해/내년과 12절월. 원문 날짜·시각, 십성 및 기준일 소속 행. 입춘 당일 연·월 모두 보류, 다른 절 당일 해당 월 줄 보류. 부모 상태를 덮어쓰지 않음.|
|일진 달력|gregorian_to_jdn → day_ganzhi_from_jdn, KasiPeriods 공표 24절기|민간 달력 날짜 경로만. 개인 일주/시주 보류 해제에 사용하지 않음. 1940-01~2050-12 이동 제한. 24:00은 다음 정규화 날짜 칸에 표시하되 원문 날짜와 24:00을 보존.|

`daeun_rows.start_age_label` 자체가 시작 나이 하한~상한(합성 ordinary: 6.60~6.61)이다. 카드 start_age_value의 두 자리에는 그 범위의 양 끝을 넣는다. `end_age_label`은 첫 대운 종료 나이(약 열 해 뒤)이므로 시작 나이 상한으로 잘못 사용하지 않는다.

KASI 자료 누락/무결성 실패는 정상 원국을 지우지 않고 연·월 및 달력만 보류한다. 입춘/절 경계가 아닌 오류를 경계일 문구로 바꾸지 않는다. 다만 카드에 자료 오류/오프라인 전용 문구가 없어 해당 경우 승인된 `status.calc_abstain`을 재사용한다. 카드 문구를 임의로 보강하지 않았다.

## 3. 서버·화면·개인정보

- manse 메뉴에서 새 9개 섹션 표시. 기존 `summary` API 데이터는 기존 소비자 호환을 위해 남기되 화면의 옛 요약 표는 표시하지 않는다. 다른 카테고리/CLI 조립은 유지한다.
- 서버가 닫힌 태그 집합의 JSON 요소 트리를 반환하고 브라우저가 허용 태그/속성만 `createElement/createElementNS/createTextNode`로 생성한다. `innerHTML` 사용 없음. 사용자 입력을 HTML로 해석하지 않는다.
- localhost 바인딩, Host/Origin/token, JSON POST, no-store, 본문/예외 무로그 및 기존 읽기 전용 guard 유지. 달력 추가 POST에는 year/month만 전송한다.
- 비동기 달력 로딩 중 버튼을 잠그고, 실패 시 이전 달력을 유지·버튼 복구·카드 안내를 표시한다. 입력 지우기/카테고리 전환 뒤의 늦은 응답은 무시한다.
- 표와 대운 목록은 카드 내부 가로 스크롤, 오행 색은 CSS 토큰. 만세력 결과 맨 아래 required_disclaimer 1회, 기존 전역 고지와 중복 표시하지 않는다.

## 4. 검사와 실패 기록

실행 환경: 작업공간 portable Python, `SAJU_ENGINE_PATH`를 고정 엔진 경로로 설정, `-B -s -X utf8`. 전체 명령: `python -B -s -X utf8 prototype/run_tests.py`. 이 실행기는 skip 1건도 실패로 처리한다.

|로그|실제 결과/조치|
|---|---|
|tests-v20b-red.log|구현 전 모듈 없음 실패 보존|
|tests-v20b-first.log|초기 8건 통과|
|tests-v20b-expanded-red.log|14건 중 삼합 1건 실패. 엔진 normalized_topology_kind는 `three_combination`인데 새 투영기가 `branch_three_combination`으로 비교함|
|tests-v20b-fixed.log|실제 payload 식별자 사용 후 14건 통과. 엔진·관계 규칙 변경 없음|
|tests-v20b-targeted-final.log|확장 전용 18건 통과|
|tests-v20b-full-first.log|전체 427건 중 6건 실패. 기존 DOM harness의 새 카드 주입값 누락 및 금지된 HTML 문자열 삽입|
|tests-v20b-dom-fixed.log|트리 렌더링 전환 후 23건 중 기존 legacy summary 표시 기대값 1건 실패|
|tests-v20b-dom-pass.log|카테고리 전용 표시 기대값/DOM 주입 갱신 후 전용 및 관련 DOM 23건 통과. 기존 안전 DOM 금지 검사는 완화하지 않음|
|tests-v20b-full-final.log|**431건 통과, skip 0**, 538.838초, 종료 코드 0|

전용 `test_v20b.py` 18건: 카드 핀, REPORT-v20a 합성 값(오행 0/5/0/2/1·십성 2/3/1/1·일지 午/정재·보정 −28분), 연간지 및 12월, 입춘/절 경계, 13개 미상 후보 공통/차이, 본기 유일 active, 불완전 개수, 대운 구분 없음/현재 후보 차이, 원국/입력 불변, 날짜 넘김/반올림/offset/음력, 삼합/미승인 필터, KASI 자료 실패 격리, 달력 범위 양끝·2030년 실제 24:00 절기·2026-10-03 庚戌, 악성 문자열, 엔드포인트 보안/무로그, 보류 상태의 문장 원문 출처를 확인한다.

기존 DOM 검사에는 새 `MANSE_UI` 주입을 추가했고, manse 트리의 9개 섹션/인라인 SVG/고지 1회/시작 나이 범위/금지 태그 및 속성 차단을 추가 검사한다. 합성 fixture와 기존 골든 파일은 덮어쓰지 않는다. 새로운 결과 골든도 별도 저장하지 않았다.

## 5. 실제 브라우저 확인

사용자 기존 개인 입력 탭은 읽거나 제출하지 않았다. 별도 임시 localhost 탭에서 합성 ordinary만 사용했다.

- 새 트리 렌더러: 9섹션·SVG 1개, 한자/한글·음양·십성 표시, 콘솔 error/warn 없음.
- 내년 탭: 2027 丁未/정미, 입춘부터 소한까지 12행 및 천간/본기 십성 확인.
- 달력 다음 달: 2026년 10월 → 11월, 입동·소설 공표 시각 표시 확인.
- 모바일 390×844 에뮬레이션: viewport/문서 폭 모두 375px. 카드 내부 표 폭 277px에서 각각 640/840px, 대운 1080px 가로 스크롤. 페이지 자체 수평 넘침 없음.
- 임시 서버를 중단한 상태에서 달력 이동: 기존 11월 표 유지, 카드 오류 문장, 이전/다음 버튼 활성 복구 확인. 이후 합성 입력/결과를 지우고 임시 탭과 서버 정리.

## 6. 최종 확인

전체 431건 통과·skip 0. `git diff --check` 통과, 승인 카드 해시 재확인, 기존 카드/골든 diff 없음, 엔진 작업 트리 clean 확인.
본 서버를 127.0.0.1:8765에서 최신 코드로 재시작했다. 합성 GET `/`, POST `/api/reading`, POST `/api/manse-calendar` 모두 200, no-store 및 새 9섹션/트리 응답 확인. 결과는 `tests-v20b-live-smoke.log`에 있다. 개인 요청 본문·결과는 저장하지 않았다.
근거 스킬에 따라 E-024 및 실행 기록을 연구보관소에 남겼다. `tools/check.py` 종료 0: CHECK OK 68 sources, MEMORY OK 14 records/279 links, IMPROVEMENTS OK 1. 이 검사는 문서 연결 확인이며 코드 검사 결과를 대신하지 않는다.
`REPORT-v14b.md`(기존 staged), `REPORT-v17a.md`, `REPORT-v20a.md`는 커밋에서 제외하고 상태를 보존한다. 로컬 커밋만 하며 push하지 않는다.
