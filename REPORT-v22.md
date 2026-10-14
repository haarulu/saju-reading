# v22 — 일주 별칭과 오늘의 운세 사전 조사

요청: 승인 별칭 카드를 만세력·나는 어떤 사람에만 연결하고, 오늘의 운세는 기존 코드 조사만 수행한다. 엔진·카드·기존 골든은 수정하지 않고 로컬 커밋만 한다.

## A. 일주 별칭

- 시작 SHA-256 일치: alias v0.1.0 `ab5061dab645b182cd845a90c9dbdd8b3b018495ab4aaeaa3ce9df6553b8987a`.
- `prototype/day_alias.py`: 엔진 `calculation.data.candidates[*].pillars.day.hanja`를 카드의 `stem_hanja → stem_color`, `branch_animal`, `format`에 대입한다. 새 명리 표·날짜 계산 없음. 후보의 일주 한자와 천간/지지 인덱스가 모두 같을 때만 표시한다. 매핑 밖·누락·원국 보류는 생략한다.
- 만세력: 사주표의 기존 table 바로 뒤에 `manse_line`, 작은 `help.what`, `help.vs_zodiac`. 셀·머리글 불변, 오행 섹션 앞. 카드 출처는 `data-copy="alias.…"`로 추적한다.
- 나는 어떤 사람: ‘한 줄로’ 바로 다음 `me_line`, 작은 `help.vs_zodiac`. 기존 body·sections·fragments·문자 수/길이 검사와 분리한 표시 필드다. 별칭은 금지어·숫자만 검사하며 끝맺음·질문·본문 길이 검사를 강요하지 않는다. Markdown 강조만 안전한 DOM의 strong/span으로 표시한다.
- 다른 카테고리, 보류 화면, 후보별 별칭 나열에는 추가하지 않았다. 별칭 카드 무결성 실패는 입력 오류가 아닌 기존 서비스 불가(503) 경로로 처리한다. 내부 오류 내용은 응답에 내보내지 않는다.
- Ponytail의 최소 공통 함수 원칙을 적용했다. 기존 오류 E-018(흐름/전체 검사), E-023(카드 오류 분류), E-024(안전 DOM/관계 식별자)를 대조했다.

### 검증과 보존

| 항목 | 결과 / 근거 |
|---|---|
| 새 단위 검사 | 12건 통과, skip 0. [tests-v22-focused-pass.log](tests-v22-focused-pass.log), 9.334초 |
| 60일주 | 엔진 `ganzhi_from_index(0..59)`의 음양 짝 60개, 카드 예시 6개 전부 일치 |
| 시각 미상 | 기존 합성 `unknown_classified`의 민간 자정~00:44 후보와 이후 후보의 일주 차이에서 별칭·help 생략. 같은 일주로 구성한 별도 합성 투영 입력에서는 표시. 후자는 천문 계산의 새 정답 사례가 아니라 표시 계약 검사 |
| 원문/골든 | manse·me 기존 핀 및 `7349aa6` 시점의 기존 모든 골든 파일 바이트 비교. 새 골든 생성/기존 덮어쓰기 없음 |
| 본문/사주표 | 기존 me body·draft·sections·검사 문자 수 동일, 사주표 table subtree 동일 |
| 전체 suite | **최종 462건 통과, 실패/오류/skip 0, 800.512초.** SAJU_ENGINE_PATH 설정, `prototype/run_tests.py` exit 0. 1차의 보류 projection 필드 오류는 기존 기대값 변경 없이 수정. [1차 실패 로그](tests-v22-full.log), [최종 통과 로그](tests-v22-full-pass.log) |
| 본 서버/브라우저 | 기존 8765 리스너가 없음을 확인 후 본 서버 시작(PID 19436). projection 수정 후 해당 PID/경로/포트를 재확인하고 본 서버를 최종 코드로 재시작(PID 18924). 실제 Edge 합성 GET/POST 모두 200, no-store. 1440×1000·390×844에서 DOM 위치·도움말 작은 글씨·타 카테고리 미표시·가로 넘침 없음·JS 오류 0. [1차](browser-v22.log), [재시작 후 최종](browser-v22-final.log) |
| 캡처 | [만세력 데스크톱](v22-manse-1440.png), [만세력 모바일](v22-manse-390.png), [나는 어떤 사람 데스크톱](v22-me-1440.png), [나는 어떤 사람 모바일](v22-me-390.png). 네 장 모두 육안 확인. 모바일 사주표는 기존 가로 스크롤 유지 |

초기 연결 전 검사는 실패 2·오류 4였으며 원 로그 [tests-v22-initial.log](tests-v22-initial.log)를 보존한다. 이 중 로컬 HTTP 1건은 샌드박스 소켓 권한(WinError 10013) 오류였고, 나머지는 연결 전 alias 필드/DOM 부재다. 연결 후 로컬 소켓 허용 환경의 [tests-v22-focused.log](tests-v22-focused.log)는 12건 통과(104.921초)했다. 그 검사에서 서버 생성 후 renderer를 패치해 실제 계산이 불필요하게 실행된 테스트 배치 문제를 확인했다. renderer를 생성 시 주입하도록 테스트만 수정한 재실행이 9.334초다. 기능 검사를 건너뛰거나 대기 시간 제한을 풀어 통과시킨 것이 아니다.

전체 1차 검사에서는 `test_v19.MeTests.test_parent_and_projection`이 보류 공개 응답의 기존 4개 키를 요구하여 실패했다(462건, 1463.590초, 실패1/오류0/skip0). `alias: null`도 새 필드이므로 `project_me`가 표시할 별칭이 있을 때만 필드를 추가하도록 고쳤다. **기존 test_v19나 골든의 기대값을 바꾸지 않았다.** 새 v22 부정 검사도 `alias` 키 부재를 확인하도록 강화했다. 관련 기존 me 검사 10건이 1.116초에 통과했다([tests-v22-projection-fix.log](tests-v22-projection-fix.log)). 최종 전체 재검사 462건과 본 서버 재시작 후 브라우저 검사가 통과했으며 별도 로그로 보존한다. 두 전체 실행의 시간 차이는 원인 분리 측정이 아니므로 성능 개선이라고 해석하지 않는다.

기존 카드 원문 SHA-256:

| 카드 | 버전 | SHA-256 |
|---|---|---|
| alias | 0.1.0 | `ab5061dab645b182cd845a90c9dbdd8b3b018495ab4aaeaa3ce9df6553b8987a` |
| manse | 0.1.1 | `73ac5d057aecdd24dfcbc719e07478a0f7fda158448d6faff205fd39417d0c82` |
| me | 0.1.2 | `70b4e747c275dce8e57b19ab06e276fff83846fadb1fac9027b37fba71e8261e` |

## B. 오늘의 운세 사전 조사 — 구현하지 않음

판정 표기: **확인**은 저장소 코드/계약 또는 아래 합성 실행에서 확인한 사실, **추측(제안)**은 아직 채택하지 않은 설계 판단, **미확인**은 이번에 검증하지 않은 사항이다. ‘관계가 있음’은 길흉·실제 작용·예측 정확성의 증명이 아니다.

경로 약칭: `R = work/saju-reading`, `E = restored-20260924/dhsm/work/saju-kr-engine-resume-20260915` (둘 다 `saju` 루트 기준). E의 경로 없는 모듈 파일명은 `src/saju_kr_engine/` 아래를 뜻한다. 스크립트는 `scripts/`를 별도로 표시했다.

조사 기준: 풀이층 시작 커밋 `7349aa6`, 엔진 커밋 `3012c1e65d2b6f1e372df205c9947fa084780fde`(작업 전후 엔진 변경 없음).

| 조사 항목 | 확인 결과 | 근거 경로·함수 / 제약 |
|---|---|---|
| 1. 오늘의 일진 날짜 기준 | **확인:** 기존 일진 달력은 민간 날짜의 JDN으로 하루 한 간지를 정한다. 원국과 엔진 일운 참조는 경도·균시차를 반영한 진태양시 **자정**을 쓴다. 23시는 子시 시작이지 일주 변경 시각이 아니다. 보정이 음수이면 민간 자정 직후 전날, 양수이면 민간 23시대 끝에서 다음날 일주가 가능하다. **추측(제안):** 달력과 같은 ‘오늘 하루’ 제품은 민간 날짜 기준이 화면 원칙과 일치한다. 개인 시각별 일운이라면 기존 진태양시 후보 경로가 맞으며 둘을 같은 결과라고 섞어서는 안 된다. 개인 원국의 날짜 기준은 변경하지 않는다. | R `prototype/manse.py::calendar_data`의 `basis='civil_calendar_date'`; E `calendar_math.py::gregorian_to_jdn`, `ganzhi.py::day_ganzhi_from_jdn`, `pillars.py::assemble_four_pillars`, `solar_time.py::calculate_apparent_solar_moment`, `ganzhi.py::hour_branch_index`; E `scripts/run_tongyong_birth_demo.py::POLICY`, `scripts/mvp_engine.py::_reference`; E `references/MVP-contract.md` 23시/자정 계약. 아래 3개 합성 경계 대조 참조 |
| 2. 일진 천간·지지 본기의 십성 | **확인:** 기존 함수만으로 가능하되 ‘본기 선택’은 엔진 십성 함수와 별개다. `relations(foundation, natal_day_stem, today_pillar)`가 일진 천간 및 모든 지장간의 십성을 반환한다. `main_ten`이 기존 본기 ID에 해당하는 유일한 active/eligible 지장간 십성만 고른다. 지장간 첫 항목을 본기로 가정하면 안 된다. | E `src/saju_kr_engine/foundations.py::FoundationEngine.ten_god`, `hidden_stems`; E `src/saju_kr_engine/mvp_periods.py::relations`; R `prototype/manse.py::main_ten`, `ten_name`, `prototype/reading.py::active_ten`, `prototype/main_qi.py::MAIN_STEMS`. **제한:** 본기 전체 표는 기존 사용자 승인 풀이층 표이며 원문 전체 출처 미확인(`MAIN-QI-SOURCE.md`). 엔진에 본기 최종 선택 API가 있다고 주장하지 않는다. 합성 壬 일간 × 2026-10-14 辛酉는 천간/본기 모두 정인 확인 |
| 3. 일진 ↔ 원국 합·충·형 | **확인:** 기존 엔진 `_reference`는 `reference_pillar='day'`를 포함해 원국 4주와 천간합 후보·육합 후보·충·방향 있는 형을 관찰한다. `branch_relations`는 충/형만 반환하며 합은 기존 `STEM_COMBINATION_TARGETS`, `BRANCH_SIX_COMBINATION_PAIRS`를 이용한다. J 관계는 `rule_status=='active' && production_eligible is True`, 그래프 edge/node는 `support_status=='active' && production_eligible is True`; 부모 calculation/reference 보류도 존중해야 한다. K 합 규칙은 `require_active` 및 dependency blockers 확인을 생략하면 안 된다. | E `scripts/mvp_engine.py::_reference`, `Modules`; E `src/saju_kr_engine/foundations.py::branch_relations`, `analysis_graph.py::KRuleRegistry`, `AnalysisGraphBuilder.build`; R `prototype/kasi_flow.py::KasiPeriods.inputs`, `prototype/flow_topics.py::assemble_flow`. **빠진 것:** 민간 날짜 일진 dict를 받는 현재 풀이층 day-mode 어댑터/카드/화면은 없다. `KasiPeriods.period`는 year/next_year/month만 지원. E `scripts/observe_solar_natal_relations.py::observe`도 solar_year/solar_month만 받아 그대로 일진용 호출 불가. 합화·취소·실제 힘·완성 삼합/삼형의 종합 효력 판단은 이 pair 조회로 해결되지 않음 |
| 4. 일진 지지 × 12띠 | **확인:** `FoundationEngine.branch_relations(today_branch, zodiac_branch)`를 12번 적용하여 충/형 관찰 가능. 육합 후보는 동일한 기존 K pair 표/활성화 검증 재사용 가능. 일간이 없는 일반 띠운세에서 개인 십성을 만들 수는 없다. **파·해는 MVP 미제공 확인:** 활성 branch 함수의 12×12 전체 결과 유형은 clash/punishment뿐이며 withheld 계약도 파해 unavailable. | E `src/saju_kr_engine/foundations.py::branch`, `branch_relations`, `analysis_graph.py::BRANCH_SIX_COMBINATION_PAIRS`; E `references/MVP-contract.md`, `STATUS.md`. R `prototype/zodiac_topics.py::assemble_zodiac`는 현재 작성된 2027 연간 카드를 보여 주는 기능이지 오늘 관계 계산 기능이 아니다. ‘관계 없음’을 길함으로 바꾸거나 파해를 새로 추정하지 않는다 |
| 5. 캐시 없는 최소 비용 경로 | **확인:** 신뢰할 수 있는 원국 일간/4주 후보가 이미 입력으로 주어지면 매번 `calculate_mvp` 전체를 재실행할 필요는 없다. 민간 날짜 JDN→일진→foundation 십성/지장간→기존 본기 선택→필요한 pair 관찰만으로 해당 사실은 충분하다. 12띠 일반형은 원국 자체가 불필요하다. **주의:** 새 생년월일만 받는 요청에서 일간을 민간 생일 JDN으로 대신 정하면 기존 진태양시 정책 위반이다. | E `scripts/mvp_engine.py::calculate_mvp`는 강약·격국·조후·대운·참조까지 수행. 더 작은 원국 후보 경로는 E `scripts/run_tongyong_birth_demo.py::make_kernel/parse_request` + `CalculationKernel.calculate_exact`; 미상은 E `scripts/mvp_engine.py::_points`→`partition_day`. 다만 MVP의 범위/음력/모호시각/경계/역사 시간척도/불확실성 검증을 이 저수준 호출이 전부 대신하지는 않는다. **추측(제안):** 원국 최소 어댑터는 별도 계약·검증 후 설계할 수 있다. **미확인:** 완성된 무캐시 일운 API의 종단 지연, ‘전체 MVP 약 6초’의 동일조건 재현. 아래 측정은 그 숫자의 대체 증거가 아님 |
| 6. 입춘·절 당일 보류 | **확인:** 풀이층 `KasiPeriods.period`는 입춘 당일 year/next_year/month 모두 보류, 다른 절 당일은 month만 보류한다(24:00 원 날짜/정규화 날짜 모두 고려). 반면 `calendar_data`는 그날의 민간 일진을 계속 표시한다. 기존 엔진 `_reference`는 연·월·일을 함께 후보화하며 경계/시간척도 경고가 있으면 부모 전체 보류 → `mvp_periods.flow`의 daily도 보류를 물려받는다. 따라서 기존 daily 결과에서 보류만 제거할 수 없다. | R `prototype/kasi_flow.py::period`, `prototype/manse.py::calendar_data`; E `scripts/mvp_engine.py::_reference`, `boundary_checks`; E `src/saju_kr_engine/mvp_periods.py::flow`, `mvp_reference.py::precision`. 2026 같은 예측/외삽 참조는 절입 당일이 아니어도 기존 참조 후보 전체 보류 가능. **추측(제안):** 별도 민간 ‘오늘’ 경로라면 연·월에 의존하지 않는 일진 사실은 독립 표시하고, 연·월 문장만 해당 보류를 적용하는 방식을 검토할 수 있다. 단 원국 보류·일간 후보 차이는 그대로 지켜야 함. 이번에 보류 정책을 수정하지 않음 |

### 날짜 경계의 합성 대조

실행: 기존 `make_kernel().calculate_exact(parse_request(…))`와 민간 JDN 경로를 비교. 개인 자료가 아닌 합성 좌표/시각이다. 커널 수치 결과 확인이며 새로운 물리 정확성 인증/독립 정답은 아니다. [research-v22-boundaries.log](research-v22-boundaries.log)

| 민간 입력(Asia/Seoul) | 동경 | 민간 일진 | 진태양시 날짜·일진 | 차이 |
|---|---:|---|---|---|
| 1990-03-03 00:10 | 126.978 | 丁卯 | 1990-03-02 丙寅 | 민간 자정 직후 아직 진태양시 전날 |
| 1990-05-17 23:50 | 126.978 | 壬午 | 1990-05-17 壬午 | 子시이지만 자정 전이므로 같은 일주 |
| 1990-11-01 23:59 | 131.87 | 庚午 | 1990-11-02 辛未 | 경도·균시차의 순보정이 양수인 사례, 민간 자정 전 다음날 |

시각 미상 합성 fixture `unknown_classified`는 민간 1990-03-03 00:00~약 00:44의 丙寅과 이후 丁卯 후보를 포함한다. A는 이 차이를 숨기지 않고 별칭 전체를 생략한다.

현재 `calculate_mvp`는 같은 요청의 `longitude`를 원국과 `_reference`에 함께 전달한다(`same_location…` 계약). 현재 위치를 별도로 감지하는 기능이 아니다. 여행지 등 현재 위치를 새 일운 기준으로 사용할지는 미확인/미구현이며, 출생 경도가 곧 현재 위치라고 단정하지 않는다.

### 성능·보류 확인의 범위

- 현재 공개된 로컬 `/api/reading`은 R `prototype/local_web.py::build_response → prototype/run_reading.py::evaluate → calculate_mvp`를 호출한다. 서버가 원국 payload를 저장/캐시하지 않으며, 브라우저에 전달하는 표시 결과는 검증된 원국 전체 payload와 같지 않다. 따라서 **현 API를 그대로 다시 호출하면 전체 계산 비용이 든다.** ‘원국 일부로 충분’은 사실 계산의 최소 의존성이 그렇다는 뜻이지, 이미 저렴한 전용 일운 API가 있거나 임의의 클라이언트 원국을 신뢰해도 된다는 뜻이 아니다.
- [research-v22-probes.log](research-v22-probes.log): Python/엔진 import 이후 새 `KasiPeriods()` 0.05685초. 이미 로드한 foundation에서 민간 JDN/일진+십성·본기+12지 충/형 조회 1회 0.000160초. 결과 캐시 미사용; 프로세스 시작·원국 계산·소스 최초 import·HTTP·합 K 규칙 검증·화면 조립은 이 짧은 측정에 포함되지 않는다.
- 새 `make_kernel()` 검증/자료 로드 12.658초. 실제 본 서버의 기존 전체 `/api/reading` POST는 1차 48.741초, 최종 재시작 후 16.201초였다. 각각 전체 suite와 함께 실행된 단일 관찰이며 순수 `calculate_mvp` 시간도, 무캐시 오늘 운세의 예상 시간도 아니다. 편차 원인의 분리 측정은 미확인이다. ‘6초면 된다’ 또는 ‘항상 0.2ms’로 일반화하지 않는다.
- 입춘 2026-02-04 민간 일진 己酉, 한로 2026-10-08 민간 일진 乙卯가 달력 경로에서 계속 생성됨을 확인했다. 연·월 보류 예외를 새로 만든 것은 아니다.
- **미확인:** 일운 작성 카드/표현 정책, 사용자 입력의 현재 위치·현재 시각 사용 정책, 날짜 경계별 제품 수용성, 독립 해석 정확성, 실사용 부하 성능. B용 기능·라우트·캐시·엔진 코드는 추가하지 않았다.

## 재현과 인계

작업 폴더: `C:/Users/user/Documents/Codex/saju-private-windows-x64/saju/work/saju-reading`.

```powershell
$env:SAJU_ENGINE_PATH='C:/Users/user/Documents/Codex/saju-private-windows-x64/saju/restored-20260924/dhsm/work/saju-kr-engine-resume-20260915'
& ../../portable-runtime/python.exe -B -X utf8 prototype/run_tests.py
$env:NODE_PATH='C:/Users/user/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'
& 'C:/Program Files/nodejs/node.exe' prototype/check_v22_browser.js
```

브라우저 검사는 본 서버 `127.0.0.1:8765` 실행 상태에서만 사용한다. 로컬 소켓/브라우저 허용이 필요하다. 새 별칭 제공 카드만 추가하며 기존 카드/골든·엔진 파일은 변경하지 않는다. 제외 파일 상태는 시작과 동일하게 보존한다:

- `REPORT-v14b.md`: staged A, Git blob `4194ba2d31aa5b4698b2599697e2d8f78cc88756`, SHA-256 `ffbdf0acf55dbfe96c52868edae3d85c2291ad01c74011779246878c696db6f2`.
- `REPORT-v17a.md`: untracked, SHA-256 `c31b5a20dde2399412eb6307e64e025be3d9234d5d4e75322593ef734ab3e142`.
- `REPORT-v20a.md`: untracked, SHA-256 `bb281563b9fed455a18bb3c926fc22aae780bfabf9a4dbe82a8d45c02196a18a`.

명시한 v22 파일만 `git commit --only`로 로컬 커밋한다. push·외부 공개·개인 입력 사용/저장 없음. 결과는 표시 계약/기존 코드 재사용 검증이며 사주 예측 효력의 검증이 아니다.
