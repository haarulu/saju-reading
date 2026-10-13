# v21 / v21b — 만세력·메뉴 정리와 연도 중복 충돌 해결

최초 작성: 2026-10-05. 완료: 2026-10-13. **v21b 완료 — flow v0.5.2 충돌 해결, 전체 450건 통과·실패 0·skip 0, 본 서버 재시작 및 합성 브라우저 GET/POST 확인.**

## 1. 시작 전 카드 확인

| 파일 | 버전 | SHA-256 | 결과 |
|---|---|---|---|
| cards/flow-cards-draft-v0.1.json | 0.5.2 | 75b05ef9a317117d85d0bf5ddad34a0c3665d79dd40b5a059c5dd46c19548ef9 | 일치 |
| cards/manse-cards-draft-v0.1.json | 0.1.1 | 73ac5d057aecdd24dfcbc719e07478a0f7fda158448d6faff205fd39417d0c82 | 일치 |
| cards/me-cards-draft-v0.1.json | 0.1.2 | 70b4e747c275dce8e57b19ab06e276fff83846fadb1fac9027b37fba71e8261e | 일치 |
| cards/menu-cards-draft-v0.1.json | 0.2.0 | 71faad23fd014e8f0ba01cf7a0aece1b1385ea53bdc0625d964e3f487cf0ee6e | 일치 |

카드 4개는 사용자 제공 바이트를 그대로 사용했다. v21b 시작 전, 수정 후, Git staged blob의 SHA-256이 모두 일치했다. 이번 작업에서 카드 원문·엔진 소스는 수정하지 않았다. 기존 골든 JSON은 시작 커밋 `0642065`와 바이트 단위로 대조해 일치했다. 실제 개인 입력은 사용하지 않았다.

## 2. 반영한 범위

- 만세력: 기존 대운 시작 나이 구간의 양 끝을 Decimal HALF_UP 정수 반올림해 카드의 단일/범위 문구로 표시한다. 합성 ordinary의 6.60~6.61은 약 7세다. 대운은 기존 8개, 현재 열을 여는 시점에 화면 안으로 스크롤한다.
- 출생 정보는 두 열 격자. 생극도 원 안의 개수·갈래와 원 밖의 ‘나’를 분리하고, 연결선은 원 가장자리에 닿게 했다. 다섯 갈래 막대와 카드의 십성 표 머리글, 현재 절월 행 전체 강조를 적용했다.
- KASI 로딩 실패는 원국을 지우지 않고 flow_data_error/calendar_error로 구분한다. 달력 요청 실패 문구도 calendar_error다. 원국 자체 보류에는 기존 calc_abstain을 유지한다.
- me: 기존 lack 조립 본문을 고치지 않고 ‘나에게 적은 것’ 아래, ‘해 볼 것’ 앞에 넣는다. 보류 시 제목까지 생략한다. lack 전용 검사와 me 길이 상한 1550을 적용했다.
- 메뉴: 카드의 7개 타일과 무료/유료 구분을 적용했다. report/lack 타일만 제거하고 기존 CLI·조립기는 유지했다.
- 연애 카테고리는 생활 연애, ch3 match/charm, 기존 올해·내년 흐름의 love 조각만 투영한다. 돈·일은 생활 돈/일과 두 해의 money/work 조각만 투영한다. 리포트의 시기 목록과 열 해 목록은 카테고리 매핑에서 제외한다.
- 개인정보 무저장, POST, token/Host/Origin, no-store, 로컬 바인딩은 기존 경로를 유지했다. 새 계산·새 명리 표를 만들지 않았다.

## 3. v21b에서 해결한 충돌

이전 합성 ordinary에서 두 해의 주제 조각이 같은 card_id라 중복 제거 후 2027 행이 사라졌다. 승인된 `year.topic_alt_rule`을 공통 조립부 `flow_topics.topic_choice`에 구현했다.

- 연애·돈·일을 각각 판단한다. 직전 연도가 정상 표시됐고 그 주제·갈래의 원문 조각이 실제 본문에 있으면 alt를 선택한다.
- ID는 `year.topic.<주제>.<갈래>.alt`. 연도를 붙이지 않는다. 연속 선택은 원문→alt→원문이다.
- 다른 갈래, 빠진 주제, 보류·제외·연도 간격, 내년만 단독 요청은 원문으로 돌아간다. 기존 summary 교대 규칙은 변경하지 않았다.
- 선택된 alt도 기존 전체 본문 검사(금지어·끝맺음·숫자·질문·길이 등)를 통과해야 표시된다. 실패하면 정상 본문을 비워 보류한다.
- 기존 `dedupeCategory`와 `mergeCategoryYears`는 v21b에서 바꾸지 않았다. 서로 다른 원문/alt ID로 두 해가 각각 남는다. 동일 ID 중복 제거의 기존 부정 검사는 유지했다.
- CLI와 화면은 `build_flows` 공통 경로를 사용한다. 새 골든은 `prototype/goldens-v21b-topics.json`이며 기존 골든은 덮어쓰지 않았다. 과거 골든 재생 때만 승인된 alt를 원문으로 역변환해 비교하며, 다른 본문 변경은 계속 실패한다.

**신년운세 범위:** 승인된 newyear v0.1.1은 `flow.year.summary`·relations·practice를 공유하고 연애·돈·일 본문은 별도 `newyear.love/money/work` 카드를 사용한다. 따라서 그 본문을 임의로 flow topic_alt로 교체하지 않았다. 기존 summary 원문/alt 교대와 두 연도 탭, 별도 카드 문구 보존을 단위 검사와 브라우저에서 확인했다. flow.topic을 쓰는 CLI·연간 카테고리에는 새 규칙이 동일하게 적용된다.

같은 입력의 기존 선택 방식만 복원한 `tests-v21b-baseline-red.log`에서는 세 DOM 검사가 모두 실패했다. 수정본 `tests-v21b-regression.log`에서는 동일 세 검사가 통과했다.

## 4. 최초 v21 검사 기록 — 실패 이력 보존

실행 환경: 저장소에서 SAJU_ENGINE_PATH를 복원된 saju-kr-engine-resume-20260915로 설정하고 portable-runtime Python을 사용했다. 합성 픽스처만 사용했다.

| 로그 | 결과 | 의미 |
|---|---|---|
| tests-v21-red.log | 구현 전 ImportError | 새 나이 표시 함수 미구현 상태 재현 |
| tests-v21-first.log | 10건 중 2건 실패 | 연간 보류 문구 호출의 key 누락과 구 메뉴 기대값 확인 |
| tests-v21-targeted.log | 55건 중 53건 통과, 2건 실패 | 두 실패는 공통 DOM 하네스의 올해·내년 표시 검사. 위 중복 규칙 충돌 |
| tests-v21-full-first.log | 441건 중 438건 통과, 3건 실패, skip 0, 549.006초 | 세 실패 모두 같은 연도 중복 표시 충돌 |

보류 문구 호출에는 기존 hold_message가 요구하는 period key를 전달하도록 수정했고, 입춘 보류 회귀검사로 검증했다. 오래된 메뉴/카드 버전 기대값은 승인된 v21 계약으로 갱신했으며, 기존 골든 파일 자체는 덮어쓰지 않았다. `git diff --check`는 통과했다.

전체 검사 실패 항목은 `test_v18.NewyearTests.test_actual_menu_dom_and_category_mapping`, `test_v19c.V19cTests.test_actual_page_dedupe_and_mapping`, `test_v21.V21Tests.test_actual_dom_scroll_mapping_and_timeline_absence`다. 모두 `test_v18_dom.js:79`에서 기대한 `[2026, 2027]` 대신 중복 제거 후 `[2026]`이 남아서 실패했다. 이후 DOM 단언은 이 지점에서 중단되었으므로 전체 UI 검증 완료로 보지 않는다. 엔진 Git 작업 트리는 변경 없음. 보관소 검사는 68개 자료·14개 기록·283개 연결 검사 통과(연결된 코드 검사는 해당 도구가 재실행하지 않음).

## 5. 최초 v21 브라우저 확인 — 이전 실행

127.0.0.1:8766의 별도 검토 서버에 합성 입력을 POST하여 확인했다. 개인정보·결과 파일 저장은 하지 않았다.

- 데스크톱: 출생 정보 두 열(각 471px), 원 밖 ‘나’, 원 가장자리 연결선 확인.
- 모바일 390×844: 문서 clientWidth/scrollWidth 모두 375px로 페이지 전체 가로 넘침 없음. 출생 정보는 두 열(각 130.5px).
- 만세력 재진입 시 현재 대운 열이 자동으로 화면 안에 들어옴(scrollLeft 606, 열 전체 가시성 확인).
- me 화면에서 ‘나에게 적은 것’ 본문과 ‘해 볼 것’ 앞 배치 확인.
- 검토 후 뷰포트는 원래 크기로 복구하고 검토 탭 및 임시 8766 서버를 종료했다. 두 해 중복 표시의 최종 시각 검사는 사용자 결정 후 필요하다.

## 6. v21b 실제 검사와 서버

- `START.cmd check`: 런타임 5,172개 파일, 원문 68개, 기록 14개/연결 283개, 동결 파일 52개 검사 통과. 연결된 코드 검사를 이 명령이 실행한 것은 아니다.
- `tests-v21b-targeted-first.log`: 새 전용 검사 9건 통과(106.522초). 15개 alt, 독립 선택, 연속 교대, 보류, 실제 CLI 공통 조립, 부정 문장, 신년운세, 새 골든/허용 밖 변경 거부.
- `tests-v21b-regression.log`: 지정된 기존 실패 3건 모두 통과(3.661초).
- `tests-v21b-five-families-pass.log`: 합성 원국의 2026/28/30/32/34년 시작 쌍으로 5갈래 × 3주제 alt 조립 통과. 내년 본문 310~398자, 기존 900자 상한 및 일반 본문 검사 유지.
- `tests-v21b-cli.log`: 실제 CLI 자식 프로세스 exit 0, 올해·내년 제목 및 원문 3개/alt 3개 카드 문장 대조 통과.
- `tests-v21b-pins.log`: 과거 카드 비교 검사 2개를 승인 flow v0.5.2 해시에 맞춰 갱신 후 통과. 다른 카드 및 기존 골든 비교는 유지했다.
- `tests-v21b-full-pass.log`: 최종 전체 **450건 통과, 실패 0, 오류 0, skip 0, 626.352초**. `SAJU_ENGINE_PATH` 설정, `run_tests.py`의 skip 금지 유지. 지정된 기존 실패 3건도 이 실행에 포함되어 통과했다.
- 첫 샌드박스 전체 실행(`tests-v21b-full.log`)은 450건, 옛 flow 핀 기대값 실패 2건 및 HTTP 환경 오류 116건이었다. HTTP 오류는 모두 WinError 10013으로 `tests-v21b-sandbox-http.log`에서 기존 검사 1개로 분리 재현했다. 보안/제품 코드를 완화하지 않았다. 첫 외부 실행(`tests-v21b-full-final.log`)은 옛 핀 검사 두 개를 이미 메모리에 읽어 둔 상태여서 중단했고, 기대값 수정 후 `full-pass` 로그로 전체를 처음부터 재실행해 통과했다.
- 실제 Edge(임시 프로필, headless)에서 합성 폼을 제출했다. `tests-v21b-browser-pass.log`와 재시작 후 `tests-v21b-browser-restart.log`: GET/POST 200, no-store, 데스크톱 1440×1000·모바일 390×844에서 연애·결혼/돈·일 두 연도 탭·각 원문/alt 카드 일치, 가로 넘침 없음, 신년운세 두 탭 및 카드 본문 일치, JS 오류 0.
- 본 서버 8765에 기존 프로세스가 없어 먼저 기동했다. 이후 이번에 기동한 PID와 실행 파일·포트를 대조해 그 서버만 재시작하고 위 GET/POST를 수행했다. 서버는 127.0.0.1에 유지한다. 검증용 브라우저는 종료했다.
- 캡처: `v21b-love-1440.png`, `v21b-love-390.png`, `v21b-money_work-1440.png`, `v21b-money_work-390.png`. 개인 입력 아닌 합성 결과다.
- 프로젝트 절차에 따라 E-025 오류 기록과 이번 실행기록을 루트 연구보관소에 추가했다. `tests-v21b-archive.log`: 원문 68개·기존 구조화 기록 14개·로컬 연결 292개 검사 통과. 별도 명리 규칙/성능 향상으로 집계하지 않는다.
- 브라우저 검사 초기 실패는 샌드박스 Edge 종료, Cache-Control의 추가 max-age 지시자에 대한 지나치게 엄격한 단언, 설명 문구까지 일치한 돈·일 선택자였다. 검사 코드만 수정하고 실패 로그도 보존했다. 초기 `tests-v21b-red.log`는 3건 통과 로그이므로 실패 재현 근거로 사용하지 않는다.

## 7. 완료 범위와 커밋 정책

로컬 커밋 범위는 v21의 기존 미커밋 카드 3개·flow 카드·코드·테스트와 이번 v21b 변경, 완료 보고서·합성 검증 근거다. push는 하지 않는다. `REPORT-v14b.md`의 기존 staged 상태, `REPORT-v17a.md`/`REPORT-v20a.md`의 untracked 상태와 바이트를 보존하며 커밋에서는 제외한다. 루트 연구보관소의 E-025/실행기록은 별도 로컬 보관이며 이 하위 Git 저장소 밖에 있다.

이번 검증은 표시·카드 선택·회귀 계약의 확인이다. 엔진의 강약·용신 계산, 명리학적 예측 효력, 실제 다른 컴퓨터의 실행 검증을 추가로 수행하거나 완성했다고 주장하지 않는다.

재실행은 이 저장소 루트에서 `SAJU_ENGINE_PATH`를 `../../restored-20260924/dhsm/work/saju-kr-engine-resume-20260915`의 절대경로로 설정하고 `../../portable-runtime/python.exe -B -X utf8 prototype/run_tests.py`를 사용한다. 로컬 소켓 연결이 허용된 실행 환경이 필요하다. 브라우저 검사는 설치된 Edge 및 Playwright가 필요하며 `NODE_PATH`를 앱의 Node 패키지 폴더로 설정한 뒤 `node prototype/check_v21b_browser.js`로 실행한다. 개인 입력 대신 스크립트의 합성 사례만 쓴다.
