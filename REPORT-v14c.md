# v14c — KASI 공표 절기 기준 연·월 흐름 분리

사용자 승인대로 풀이 저장소에 연·월 전용 입력 경로를 추가하고 원국 엔진·기존 부모 보류 상태는 변경하지 않는다.

## 범위와 계약

- 엔진 소스와 카드 원본은 수정하지 않았다. 외부 공개·배포·push 없음. 개인 입력으로 실행하거나 개인 결과를 저장하지 않았다.
- `prototype/kasi_flow.py`의 `KasiPeriods`가 엔진의 해시 검증된 KASI 표를 읽는다. `AnnualMonthlyInput`은 별도 입력 계약이며 엔진 payload의 `flow`나 `reference_observations` 상태를 덮어쓰지 않는다.
- `flow_source.build_flows` → `KasiPeriods.period/inputs` → `flow_topics.assemble_flow(..., annual_monthly=...)`로 CLI와 HTTP가 같은 경로를 사용한다.
- 기존 `assemble_flow(payload, ...)` 직접 호출의 세 부모 확인은 유지했다. 새 계약에서는 원국 `calculation.status == ok`가 필수다. 원래 일·시 후보, 현재 대운, 기본·생활 풀이의 정책은 변경하지 않았다.
- 기존 `EnginePeriods`는 이전 수치 경계 회귀검사에만 남겼으며 새 경로의 실패 fallback으로 사용하지 않는다. 내년 표시를 위해 엔진 전체를 다시 계산하지 않는다.

## 절기·지원 범위

|조건|올해|내년|이번 달|
|---|---|---|---|
|입춘 원문/정규화 경계일|보류|보류|보류|
|나머지 열한 절의 원문/정규화 경계일|다른 조건 통과 시 표시|다른 조건 통과 시 표시|보류|
|열두 중기|경계일 사유로 보류하지 않음|동일|동일|
|원국 보류·일간 후보 차이·후보별 관계 불일치|보류|보류|보류|
|자료 누락/해시 오류·미승인 관계·검사 실패|해당 섹션 보류|동일|동일|
|기준일 범위 밖|보류|보류|보류|

범위는 `1940-01-01..2050-12-30` 그대로다. 1월의 ‘올해’는 아직 끝나지 않은 이전 입춘 해, ‘내년’은 그 다음 입춘 해다. 내년 입춘 다음 날이 지원 범위 밖이면 내년을 보류한다. 요청 기준일이 입춘일일 때 날짜를 옮겨 보류를 우회하지 않는다.

12절은 엔진 `solar_terms.JIE_METADATA`를 재사용한다. 원문 `24:00`은 해당 날짜와 다음 정규화 날짜를 모두 경계일로 본다. 실제 `2030:2` 우수의 24:00은 중기이므로 두 날짜 모두 이 사유로 보류하지 않는다. 입춘/경칩 24:00 정책은 합성 행으로 별도 검사한다.

KASI의 고정 UTC+09:00 공표 시각을 그대로 사용하며 EOP·ΔT로 재계산하지 않는다. 역사적 표준시 보정 및 진태양시 계산을 이 경로에 추가하지 않는다. 이는 공표표 기준 계약이지 미래 물리적 정확도 보증이나 원국 정책의 완화가 아니다.

## 재사용한 엔진 자료·함수

|필요한 값|재사용 경로|
|---|---|
|KASI 원문 검증·24:00 정규화|`solar_boundary_review.load_kasi_terms`, `KasiTerm.published/longitude`|
|연간지·월간지|`ganzhi.year_ganzhi`, `ganzhi.month_ganzhi`|
|천간 십신·지장간 십신|`mvp_periods.relations`, `FoundationEngine.ten_god/hidden_stems`|
|지지 관계|`FoundationEngine.branch_relations`의 active/production_eligible 값|
|천간합·육합 관측|엔진 `STEM_COMBINATION_TARGETS`, `BRANCH_SIX_COMBINATION_PAIRS`|
|삼형 쌍·삼합 완성·우선순위|기존 v13 조립/선택 구현 그대로 재사용|
|지지 정기|기존 v09 `MAIN_STEMS`로 hidden_stems 항목 선택, 재계산 없음|

K/J 규칙 상태와 의존성 확인을 거친다. 십신·관계 데이터가 미승인/불완전하면 조립하지 않는다. 실제 합화·길흉 판정을 추가하지 않았다. 같은 일간 후보라도 선택 근거인 관계 집합이 다르면 보류하며 공통 부분만 남겨 단일 결과로 만들지 않는다.

## 메타데이터·표시

- 기간에 `time_basis='kasi_published_term'`. 십신 집계는 기존 `basis='engine_stem_and_branch_main_ten_gods'` 유지.
- 기간의 원문 파일명, SHA-256, 시작/끝 행 ID(`연도:절기번호`), 원문 날짜/시각, 정규화 시각, 반개구간 시작/끝, 입춘 해, 월 순번을 보존한다. 본문에는 날짜·숫자 메타데이터를 섞지 않는다.
- KASI SHA-256: `508761248c7d18eb1ca1bcb1fcace2ba29f3f511d085321ae1e633c74d8e9e34`.
- 엔진 checkout: `3012c1e65d2b6f1e372df205c9947fa084780fde`, 작업 트리 변경 없음. 흐름 카드 SHA-256 `34c35cf71d331608a9eb90026a891d626253484b0897711251d834234ae07e4e`, 생활 카드 `abf14d1d0166a0f27783844cac7f6138261284b496f07e1b593f802b61bac747` 유지.
- 새 관측/십신 근거는 결과의 `annual_monthly.references/rows`에 있고, 해당 포인터는 `/annual_monthly/...`를 가리킨다. 원국 근거 포인터 `/calculation/...`는 원래 engine payload를 가리킨다. 이 구조는 메모리에서만 사용하며 HTTP 응답에는 보내지 않는다.
- 원국·후보 불일치·범위·자료·검사 실패와 입춘/기타 절 경계일을 고정 문구로 구분한다. 예외 문자열·입력값은 화면에 내보내지 않는다.
- 24:00 경계는 이틀일 수 있으므로 ‘내일부터’라고 약속하지 않고 ‘경계일이 지난 뒤 다시 확인해 주세요’로 안내한다.
- 이번 달은 기존 layout과 주제 무시 메타데이터를 유지한다.

## 검증

합성 회귀 사례만 사용했다. 실패 로그는 지우지 않는다.

|검사|결과/근거|
|---|---|
|수정 전 동일 검사|`tests-v14c-red.log`: 1건 실패, 요청한 세 흐름이 기존 경로에서 모두 보류됨|
|신규 전용 검사|`tests-v14c-first.log`: 15건 통과, skip 0, 20.736초|
|1차 전체 검사|`tests-v14c-full-first.log`: 263건 통과, skip 0, 464.089초|
|안내 누락 재현|`tests-v14c-natal-message-red.log`: 1건 실패. 원국 조기 반환 때 일반 문구만 나오는 경로를 확인 후 수정|
|최종 전용+화면 단위 검사|`tests-v14c-final-targeted.log`: 29건 통과, skip 0, 18.768초|
|최종 전체 검사|`tests-v14c-full-final.log`: 266건 통과, skip 0, 464.040초|
|기존 흐름 골든|최종 전체에서도 기존 v0.4.2 해시 12건 전부 일치. 표시 9건, 일간 후보 차이 보류 3건|
|보관소 검사|`tests-v14c-archive.log`: CHECK/MEMORY/IMPROVEMENTS OK. 근거 파일·연결 검사이며 원문 진실성/명리 효력 검증 아님|

전용 검사는 모든 24기 전날/당일/다음 날 × 세 모드, 입춘 및 기타 절의 24:00 원문/정규화 날짜, 1월 의미, 지원 범위 양 끝/범위 밖, 원국 보류, 시각 미상 일간 차이, 관계 후보 불일치, 자료 누락/변조, 미승인 관계, checker 실패, 새 계약 검증, engine 함수 호출 재사용, 일진 경로 금지, 고정 안내 및 skip 실패 처리를 포함한다.

최종 보강에서는 절 전후 월 순번/월지 변화와 입춘에서만 연 변경, 수치 kernel/옛 기간 공급자 호출 차단, 새 근거 포인터 해석을 추가했다. 원국 및 기본 풀이 검사에서 조기 반환되어도 흐름 탭에 원국 보류/문장 검사 실패 고정 문구가 전달되도록 보완했다.

실제 엔진 합성 원국으로 2027-08-14 이음새와 2036-10-03 외삽 기준일을 검사했다. 두 날짜 모두 원래 reference/flow의 보류·불가 상태를 유지하면서 새 세 흐름이 표시됐다. 조립 전후 payload 전체가 동일했다. 2026-10-03 HTTP 올해·내년·이번 달 표시 및 네 합성 입력 HTTP/CLI 글자 단위 일치도 최종 전체에서 통과했다.

전체 실행 명령(작업공간 루트, PowerShell):

```powershell
$env:SAJU_ENGINE_PATH=(Resolve-Path 'restored-20260924/dhsm/work/saju-kr-engine-resume-20260915').Path
& ./portable-runtime/python.exe -B -s -X utf8 work/saju-reading/prototype/run_tests.py
if ($LASTEXITCODE -ne 0) { throw 'Full suite failed (including any skipped tests).' }
```

`run_tests.py`는 환경변수/엔진 파일을 먼저 확인하고, unittest가 성공이라고 표시해도 skipped가 하나 이상이면 비정상 종료한다. 이전 11 skip을 통과 건수로 합산하지 않는다.

여기서 전체 검사는 saju-reading 전체 suite이며 실제 엔진 통합 검사도 모두 포함한다. 수정하지 않은 엔진 저장소 자체의 별도 전체 suite/운영 감사는 재실행하지 않았다. 엔진 실행 중 ERFA 미래 연도 경고는 기존 정책대로 남으며 새 경로가 이를 관측값으로 바꾸지 않는다.

## 남은 한계·보존한 변경

- 합성 회귀/프로그램 계약 검증이며 독립적인 명리 효력이나 모든 입력의 문장 표시 보장이 아니다. 카드 checker가 거절하는 다른 조합은 계속 보류한다.
- 미래 윤초·시간대 변경이나 공표표의 물리적 오차를 판정하지 않는다. 일진과 기준일 일·시주에는 새 예외가 적용되지 않는다.
- 이전 사용자 요청의 고딕체 HTML 변경은 보존하고 이번 로컬 커밋에서 제외한다. 미추적 v15 리포트 카드도 수정·커밋하지 않는다.
- 기존 v14b 보고서는 그대로 보존하며 이번 커밋에는 포함하지 않는다. 재발 방지 기록 E-018과 실행 기록은 보관소에 갱신했다.
- 로컬 서버를 새 코드로 재시작했다. `127.0.0.1:8765` GET 200, no-store, 입력 폼 존재 확인. 사용자 브라우저는 강제 새로고침하지 않았고 개인 입력을 전송하지 않았다. 실제 화면의 시각 렌더링 검사는 이번 범위에서 수행하지 않았다.
- 로컬 커밋 대상은 이번 코드·검사·실패/성공 로그·README·이 보고서뿐이다. 커밋 메시지: `Add published KASI annual-monthly flows without relaxing engine abstention`. 실제 커밋 해시는 채팅 및 `git log -1 -- REPORT-v14c.md`로 확인한다. push 없음.
