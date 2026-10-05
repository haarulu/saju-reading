# v18 — 카테고리 메뉴·신년운세 사전 확인

검사일: 2026-10-05. 조사 기준 커밋: `313424c`.

## 1. 읽기 전용 확인과 진행 판단

**판정: 1단계에서 중단.** 새 카드 두 종과 기존 카드 일곱 종의 해시는 모두 일치한다. 아래 a/b/c의 엔진·풀이 연결 경로는 존재하지만, 신년운세의 무료 본문 구성과 최소 길이 규칙이 동시에 성립하지 않는다. 카드나 검사 기준을 임의로 바꾸지 않았다. 이번 작업에서 작성한 파일은 이 보고서뿐이며, 2단계 구현·테스트 파일·골든·커밋은 만들지 않았다.

### a. 입춘 해의 열두 절월과 월간 십신

- `prototype/kasi_flow.py:19`의 `KasiPeriods`가 엔진의 `load_kasi_terms`, `JIE_METADATA`, 승인된 foundation/관계 레지스트리를 읽는다. KASI 원문 전체 해시 검증 경로를 유지할 수 있다.
- `prototype/kasi_flow.py:52`의 `period(reference, 'year'|'next_year')`로 먼저 선택한 입춘 해의 시작과 다음 입춘 끝을 얻는다. `terms` 중 이 구간에 속하고 `longitude in jie`인 절 시작을 시간순으로 선택하면 열두 절월을 순회할 수 있다. 중기는 월 경계에 포함하지 않는다.
- 각 절월의 내부 날짜로 `period(..., 'month')`를 호출하면 기존 월 순번과 기간 메타데이터를 얻을 수 있다. 정규화된 절 시작 다음 날을 내부 날짜로 쓰는 방식은 `prototype/report.py:132`의 연간 순회와 같은 접근이다. 이는 월간 데이터 조회 방법이지, 사용자의 기준일 보류를 해제하는 근거가 아니다. 사용자 기준일에 대한 v14c 경계 판정을 별도로 보존해야 한다.
- `prototype/kasi_flow.py:81`의 `inputs(payload, 'month', period)`는 엔진 `ganzhi.year_ganzhi/month_ganzhi`와 `mvp_periods.relations`를 사용한다. 반환된 `AnnualMonthlyInput.rows`의 각 `relations.monthly.stem.ten_god.ten_god_id`가 월간 십신이다. 새 십신 계산표는 필요 없다.
- 후보 간 값 일치와 승인 여부를 확인하고, 기존 `assemble_flow(..., annual_monthly=source)`의 후보·관계 검증을 우회하지 않아야 한다. 원국 보류, 일간 후보 차이, 자료/승인 누락과 검사기 실패를 단순히 월간 십신이 있다는 이유로 표시 상태로 바꿀 수 없다.
- 기존 경계 규칙: 입춘 당일은 연·월 모두 보류, 다른 열두 절 당일은 월만 보류, 중기는 제외. 원문 `24:00`은 원문 날짜와 정규화 날짜 모두 경계일이다. 범위 검사와 `time_basis='kasi_published_term'`, 기존 십신 basis를 유지한다. 지원 범위 밖 월을 내부 조회 날짜 변경으로 살리지 않는다.
- 위는 코드 경로 확인이며, 열두 달 새 조립기나 경계 테스트를 구현·실행한 결과는 아니다.

### b. v15와 같은 natal_dominant

- `prototype/report.py:252`의 `build_report`가 사용하는 경로를 그대로 재사용해야 한다.
- `topic-cards.selection.family_of_ten_god`를 매핑으로 하여 각 후보에 `main_qi.count_candidate(candidate, mapping)`을 호출한다. 모든 후보의 집계가 완전할 때만 각 `winner(row)`의 공통값을 대표 갈래로 정한다(`report.py:263`~`265`).
- `prototype/main_qi.py:57`의 동수 규칙: 최다 갈래 중 월지 본기 갈래가 있으면 그것을 선택한다. 아니면 `peer → output → wealth → power → resource` 순으로 선택한다.
- v15는 이 경로에서 `exclude_hour=True`로 재집계하지 않는다. 생활 주제의 시주 제외 대표 갈래 선택을 대신 쓰면 v15와 달라진다. 후보 대표값 불일치/불완전 집계이면 `dominant=None`이고, 신년 카드의 `natal_unknown`에 따라 meet만 생략하는 분기를 연결할 수 있다. 원국 자체 보류·일간 후보 차이는 이 예외와 구별한다.

### c. 기존 올해·내년 흐름 재사용

- `prototype/flow_source.py`의 `build_flows`는 올해를 먼저 처리하고, 내년에 올해 결과를 전달하여 대체 요약을 선택한다. `KasiPeriods`의 연·월 전용 입력을 사용하며 부모 엔진 상태를 덮어쓰지 않는다.
- `prototype/flow_topics.py:158`의 기존 결과에 `stem_family`, `branch_main_family`, `summary_key`가 있다. `selected_relations`는 같은 파일의 기존 우선순위로 최대 두 개를 선택한다. 이 값들과 카드 경로가 기록된 `fragments`를 재사용할 수 있다.
- `prototype/flow_topics.py:47`의 `summary_choice`가 `headline/text` 또는 `headline_alt/text_alt`를 고른다. 인접한 표시 가능 올해·내년의 키가 같은 경우 등에 대한 기존 조건을 유지해야 한다. 직접 키만 비교하는 별도 로직을 만들 필요가 없다.
- 실천 문장은 기존 `year.practice[stem_family]`를 사용한다. 신년 카드의 `practice2`만 그 뒤에 결합하도록 되어 있다.
- **다만, 기존 요약을 그대로 무료 본문으로 쓰면 아래 3장의 길이 조건을 만족하지 못한다.** 기존 흐름 검사에서 통과했다는 사실은 신년 무료 요약만의 길이 통과를 의미하지 않는다. 기존 흐름 본문에는 관계와 실천 등이 함께 들어간다.

## 2. 해시 검증

기존 일곱 종의 비교 기준: 저장소 밖 `../계획/STATE.md` 3번 표. 파일 바이트의 SHA-256을 직접 계산했다. 아래 값 모두 승인값과 일치한다.

| 파일(cards/) | SHA-256 | 결과 |
| --- | --- | --- |
| newyear-cards-draft-v0.1.json | 0742cc718f0d213c66723fe83c3c8818942ef81e6e4c4ff7c8902704dd133d52 | 일치 |
| menu-cards-draft-v0.1.json | fe91b277402273c6fc2602685921c55ba106cefac4cf5cd1ea2343bf00d88dfe | 일치 |
| reading-cards-draft-v0.3.json | 40a750c4f8bbce0f00214c6c72f69f01d5e036f4eeae73f3ac0b680c88a87f01 | 일치 |
| topic-cards-draft-v0.1.json | 64f1968f7d5787f6a407959c8fa1a5de2c332feeb1e369453975e6fcda7bc176 | 일치 |
| life-topic-cards-draft-v0.1.json | 9cec34009a2bd2ec50b26ff4cb7809aa06faef933d36b02b2a740bb1ebc0fdc2 | 일치 |
| lack-cards-draft-v0.1.json | 6cd7121e2882d98953f7b3b980736ec47e6a6c0fe99073ab4c086ced93aeca26 | 일치 |
| flow-cards-draft-v0.1.json | 310a61044b7a2d4204027a8e8c9bb294d527a403fd0f7b709fd558f71f018b2c | 일치 |
| report-cards-draft-v0.1.json | ee983554d8cc5a3b68a3b016ac7f9e086e9bb06d235cd1e626a0d2bd676620bb | 일치 |
| zodiac-cards-draft-v0.1.json | b469ef6c01a3aa532bb70414060b1670ff44004858dec83cf227210f59a8f0bb | 일치 |

## 3. 중단 사유: 무료 본문 최소 길이 충돌

`newyear-cards-draft-v0.1.json:18`~`26`의 무료 섹션은 title과 summary뿐이며, summary는 `{summary.text}` 하나다. 같은 카드 `rules.length`(80행)는 **title을 제외한 무료 부분 80~450자**를 요구한다. paywall은 marker이지 무료 본문이 아니다.

현재 흐름 카드의 요약 25개와 대체 요약 25개를 Python `len(text)`로 직접 셌다(공백·문장부호 포함, 제목·마크다운·UI 문구 제외). **50개 전부 80자 미만**, 전체 범위는 **49~78자**다. 제목이나 paywall 안내를 길이에 포함하거나 임의 문장을 추가하는 우회는 승인된 구성과 다르므로 적용하지 않았다.

| summary key | text 글자 수 | text_alt 글자 수 |
| --- | ---: | ---: |
| peer\|peer | 78 | 73 |
| peer\|output | 72 | 58 |
| peer\|wealth | 67 | 68 |
| peer\|power | 58 | 66 |
| peer\|resource | 71 | 66 |
| output\|peer | 68 | 58 |
| output\|output | 62 | 65 |
| output\|wealth | 60 | 59 |
| output\|power | 67 | 66 |
| output\|resource | 71 | 71 |
| wealth\|peer | 68 | 57 |
| wealth\|output | 76 | 61 |
| wealth\|wealth | 51 | 62 |
| wealth\|power | 63 | 54 |
| wealth\|resource | 77 | 61 |
| power\|peer | 67 | 58 |
| power\|output | 63 | 62 |
| power\|wealth | 60 | 58 |
| power\|power | 49 | 57 |
| power\|resource | 67 | 58 |
| resource\|peer | 68 | 63 |
| resource\|output | 56 | 59 |
| resource\|wealth | 55 | 65 |
| resource\|power | 53 | 54 |
| resource\|resource | 63 | 56 |

메모리 내 검사 명령의 핵심(개인 입력 없음, 파일 출력 없음):

```python
import json
from pathlib import Path
cards = json.loads(Path('cards/flow-cards-draft-v0.1.json').read_text(encoding='utf-8'))
for key, row in cards['year']['summary'].items():
    print(key, len(row['text']), len(row['text_alt']))
```

참고로 유료 고정 문구를 한 칸 공백으로 결합한 길이는 meet·관계·표·제목을 제외해도 갈래별 637~709자이고, meet를 붙인 25개 조합은 704~789자다. 이 정적 길이 확인은 실제 조립기·공통 검사기 통과나 유료 최종 출력 검증을 대신하지 않는다.

### 결정이 필요한 질문

**기존 일곱 카드와 골든을 그대로 보존하려면, 신년 카드의 무료 길이 하한을 현재 요약에 맞게 조정한 카드와 새 SHA-256을 주실 수 있나요?** 예를 들어 40~450자라면 현재 50개 요약을 모두 포함한다. 이는 제안일 뿐, 현재 승인 규칙을 변경하지 않았다.

80자 하한을 유지하려면 신년 무료 영역의 추가 문구/구성을 카드에서 승인해야 한다. 기존 흐름 요약 자체를 늘리면 기존 카드 일곱 종 해시 및 골든 불변 조건과도 충돌하므로 이 작업에서 임의 수정할 수 없다.

## 4. 실행·검증 상태와 미실행 범위

- 해시 9건 일치, 요약 길이 50건 정적 확인 완료. 개인 입력이나 개인 결과는 사용·저장하지 않았다.
- 기존 코드 연결 위치 조사 완료. 새 기능, 카드·엔진 수정, 서버 변경, Git stage/commit/push 없음. 작업 전부터 있던 staged `REPORT-v14b.md`, HTML/기존 테스트 수정 및 `REPORT-v17a.md`는 그대로 보존했다.
- 사용자 지시의 1단계 중단 조건 때문에 25개 meet 조립·10개 월 십신·기본 탭 경계·보류 달·유무료 UI·기존 화면 회귀·전체 suite는 **미실행**이다. skip 0 통과를 주장하지 않는다.
- `tests-v18-*.log`의 실패→수정→통과 기록은 아직 없다. 승인되지 않은 규칙을 수정해 통과시키지 않았다. 기존 골든 파일을 재생성하거나 변경하지 않았다.
- 요청한 합성 ordinary 내년 신년운세 전문 및 메뉴 화면 전문 부록은 구현 후 실제 출력으로 작성해야 하므로 이번 중단 보고서에는 생성하지 않았다.
- 재개 조건: 무료 길이/구성 충돌을 해소한 신년 카드와 승인 해시(또는 명시적인 규칙 변경 지시). 재개 시 다시 해시를 확인하고 2단계와 전체 검사를 진행한다.

## 5. v0.1.1 승인 후 재개 (2026-10-05)

앞의 1~4장은 최초 중단 시점 기록이다. 이번 재개에서는 새 승인 해시로 다시 검사했다.

- 신년 카드 v0.1.1: `b7235e71b0ce1fe3c1535665f7814e40b9261659c6faaae53a740310c1ecb9bc` 일치.
- 메뉴 카드와 기존 일곱 종: 위 2장 값과 모두 일치. 원본 바이트 수정 없음.
- 무료는 summary+why, 유료는 meet부터이며 표·라벨 제외 길이를 Python len으로 검사한다. 섹션 사이 한 칸 공백을 포함하고 제목·라벨·표는 분량에 넣지 않는다. natal_dominant를 정할 수 없을 때 meet만 생략한다.
- `prototype/newyear.py`: a/b/c의 기존 경로로 올해·내년, 월간 십신, 대표 갈래, 관계·실천·alt를 재사용한다. 매 섹션과 월 행은 각각 공통 어휘·어미·질문 규칙을 검사한다. 제목은 문장 어미/본문 분량과 분리하되 금지어·질문·숫자 검사를 면제하지 않는다.
- `prototype/category_menu.py`: 해시 고정 타일/배지/메뉴 문구를 제공한다. 초기 신년 타일 연도는 오늘 기준 KASI 기간 메타데이터다. 계산 후에는 입력 기준일의 기본 탭 연도를 사용한다.
- `prototype/local_web.py/html`: 첫 화면에 타일 아홉 개, 카테고리 내부에 기존 탭/리포트 항목 배치, 메뉴로 복귀. 무료/유료 배지, 미리보기, paywall과 테스트 안내 한 번, 잠금 없이 전체 표시. 기존 입력 폼·공통 안내와 기존 본문은 그대로 두고 신규 메뉴/신년 문구는 카드에서 가져온다.
- 연애는 생활 연애+ch3, 돈·일은 생활 돈·일+ch4+move_years, 빈자리는 기존 빈자리, 평생 리포트는 모든 챕터, 나는 어떤 사람은 기본+기질, 이번 달은 기존 month, 만세력은 기존 표, 띠운세는 기존 띠 화면이다.
- 원국 보류, 일간 후보 차이, 관계/십신 후보 불일치, 미승인 근거, 해시/자료 오류, 지원 범위, 검사기 실패를 유지한다. 입춘 당일 두 연도 탭은 보류한다. 다른 절 당일에는 해당 절 시작 월 행을 남겨 month_unavailable로 표시하며, 원문 24:00의 양쪽 날짜도 같다. 중기는 보류하지 않는다.
- 전체 원국·대운·일주/시주 엔진 계산은 변경하지 않았다. 엔진 HEAD `3012c1e`, 작업 트리 clean 확인.
- 127.0.0.1, POST, 토큰/Origin/Host 검사, no-store, 무로그, 예외 문자열 비노출을 유지한다. 새 HTTP projection에도 개인 입력·원시 payload·후보 근거 경로를 포함하지 않는다. 브라우저의 입력/결과는 메모리에만 있고 지우기/pagehide에서 정리한다.

### 화면 확인

별도 검토 탭에서 메뉴 아홉 개, `2027 · 신년운세`, 합성 날짜 입력 후 내년 기본 선택, 무료 why와 유료 meet 분리, 열두 달 표를 확인했다. 모바일 390px 폭에서 타일은 한 열, 페이지 가로 넘침 없음, 터치 높이는 최소 기준 이상이었다. 임시 viewport와 검토 탭은 정리했다. 사용자 기존 탭의 개인 입력은 조회하거나 저장하지 않았다.

기존 색상 토큰의 계산 대비: muted/paper 5.13:1, ink/paper 11.21:1, gold/night 9.39:1. 신규 타일·배지의 일반 텍스트 AA 기준을 충족하며 색만이 아닌 무료/유료 글자로 구분한다. 모바일 타일 폭 327px, 높이 179~206px를 확인했다. 새 외부 폰트·이미지·의존성은 추가하지 않았다.

## 6. 검사와 실패 보존

`SAJU_ENGINE_PATH`를 복원 엔진 경로로 명시하고 `portable-runtime/python.exe -B -s -X utf8`를 사용했다.

| 로그 | 실제 결과 |
| --- | --- |
| tests-v18-red.log | 신규 모듈 미구현으로 import 오류 1건 |
| tests-v18-first.log | 10건 중 오류 3건: 보류 문구 JSON 경로를 general로 잘못 연결 |
| tests-v18-fixed.log | 위 경로를 timeline.years로 수정 후 10건 통과 |
| tests-v18-ui-first.log | UI/HTTP/24:00 추가 후 13건 통과 |
| tests-v18-zodiac-red.log | 기존 띠 34건 중 실패 4건: DOM bootstrap 미추가 1건, 과거 단계의 화면 영구 동결 assertion 3건 |
| tests-v18-zodiac-fixed.log | bootstrap을 추가하고 과거 불변 비교를 각 승인 커밋 간 비교로 한정한 뒤 34건 통과 |
| tests-v18-preview-red.log | 13건 중 실패 1건: 첫 문단이 전문인 빈자리의 빈 나머지 탭 |
| tests-v18-preview-fixed.log | 빈 일반 탭을 제외하되 리포트 표/하위 항목 보존 후 13건 통과 |
| tests-v18-targeted-final.log | 후보/승인/지원 범위/기존 골든 바이트 검사 추가, 16건 통과·skip 0 |
| tests-v18-headline-red.log | 미리보기의 한 줄로 강조 기호가 그대로 표시되는 실패 1건 재현 |
| tests-v18-headline-fixed.log | 기존 생활 headline 렌더러를 선택하도록 수정, 16건 통과·skip 0 |
| tests-v18-full-first.log | 초기 코드로 로드된 전체 380건, 위 과거 UI/DOM 관련 실패 4건 보존 |
| tests-v18-full-final.log | 전체 386건 중 v15 DOM bootstrap 누락 1건 실패·skip 0, 나머지 통과 |
| tests-v18-report-fixed.log | 기존 리포트 화면 테스트의 메뉴 초기 데이터 연결을 보완한 뒤 32건 통과·skip 0 |
| tests-v18-full-verified.log | 전체 386건 통과·skip 0, 525.651초, 종료 코드 0 |

전용 검사는 25개 meet 조합, meet 생략 5갈래, 10개 월 십신, 9/30·10/1·입춘 전날·당일 기본 탭, 열두 절월, 24:00 두 경계일, 중기 제외, 보류 행 유지, 후보 중복/불일치·미승인 관계, 원국·자료 실패, 지원 범위 끝, 표시 projection, HTTP/CLI 기존 본문 일치, 메뉴 배지·매핑·되돌아가기·키보드·지우기를 포함한다. Node 기반 검사는 실제 HTML의 inline script를 합성 DOM에서 실행한다.

기존 골든 JSON 24개는 기준 커밋 `313424c`의 파일 바이트와 전수 대조해 모두 일치했다. 기존 띠 원문과 runtime의 승인 핀도 그대로 검사한다. 과거 UI 파일 전체 불변 검사를 삭제하거나 현재 화면이 옛 화면과 같다고 가장하지 않고, 과거 승인 범위 검사와 현재 기능 회귀를 구분했다.

보관소 검사: `사주_연구보관소/tools/check.py` 통과(68 sources, 14 records, 256 local links). 이 구조 검사는 연결된 테스트의 실행을 대신하지 않는다. 새 빈 탭 오류는 E-021 및 실행기록에 실패/수정 로그와 연결했다.

기존에 staged였던 REPORT-v14b.md, REPORT-v17a.md 및 이전 글자 크기 변경은 v18 커밋 범위에서 제외하고 보존한다. v18 로컬 커밋에는 두 신규 카드 원본·구현·검사·실패/통과 로그·본 보고서를 포함하며 push하지 않는다.


## 7. 부록 — 합성 ordinary / 내년 탭 전문

기준일 2026-10-03, 표시 입춘 해 2027. 개인 입력이 아닌 기존 합성 fixture다.

상태 `ok`, 요약 키 `wealth|power`, 대표 갈래 `wealth`, 무료 130자, 유료 747자. 길이는 공백·문장부호 포함, 제목·라벨·표 제외.

### 내년 · 결과와 책임을 함께 챙기는 해

돈과 결과를 따지는 동시에, 마감과 규칙도 신경 써야 해요. 할 일도 늘고, 돈 관리에 쓰는 신경도 함께 늘어요.

### 왜 이런 흐름일까

그해 들어오는 기운이 내가 다루고 거두는 쪽이에요. 돈, 성과, 결과처럼 손에 잡히는 것에 자꾸 눈이 가는 까닭이에요.

여기부터는 유료 내용이에요.

테스트 화면이라 유료 내용도 모두 보여 드려요.

### 내 사주와 만나면

원래도 돈과 결과에 밝은 편인데, 그해에는 숫자가 머릿속을 떠나지 않을 만큼 커져요. 더 버는 것만큼 쓰는 규칙을 세우는 데 힘을 써 보세요.

### 연애

이 해에는 연애에서도 현실을 따지는 눈이 밝아져요. 만나는 사람이 있다면 데이트 비용, 함께 쓰는 돈, 사는 방식 같은 이야기가 자주 나와요. 돈 이야기를 피하지 말고 한 번 편하게 정리해 두면 오히려 마음이 가벼워져요. 혼자라면 설렘보다 생활이 맞는 사람인지가 먼저 눈에 들어와요. 상대의 생활 습관을 천천히 지켜보세요.

### 돈

이 해에는 들어오고 나가는 돈에 자꾸 눈이 가요. 월급날이나 카드 명세서를 볼 때마다 계산이 길어질 수 있어요. 버는 방법을 고민하는 만큼 새는 돈을 막는 데 힘을 쓰면 효과가 커요. 매달 빠져나가는 고정비부터 하나씩 확인해 보세요. 모으는 돈은 쓰는 돈과 통장을 나눠 두면 덜 흔들려요.

### 일

이 해에는 새로 벌이기보다 해 둔 일을 마무리하고 결과를 챙기는 데 힘이 가요. 회사에 다닌다면 그동안 한 일을 정리해서 인정받는 데 신경을 써 보세요. 성과를 기록으로 남겨 두면 평가 때 든든해요. 내 일을 하거나 준비 중이라면 수입이 되는 일부터 챙기는 게 좋아요. 손이 많이 가는데 돈이 안 되는 일은 이번에 정리해 보세요.

### 달마다 흐름

| 시기(기간 메타데이터) | 월 제목 | 본문 |
| --- | --- | --- |
| 2027-02-04 ~ 2027-03-06 | 내 속도를 지키는 달 | 남에게 맞추기보다 내 일정대로 움직이고 싶어져요. 혼자 집중할 시간을 하루쯤 따로 비워 두세요. |
| 2027-03-06 ~ 2027-04-05 | 경쟁심이 살아나는 달 | 누군가와 비교하거나 이기고 싶은 마음이 커져요. 함께하는 일에서는 내 몫을 처음부터 분명히 해 두세요. |
| 2027-04-05 ~ 2027-05-06 | 여유를 즐기는 달 | 맛있는 것, 좋아하는 취미에 마음이 가요. 쉬는 만큼 미뤄 둔 일 하나는 꼭 챙겨 두세요. |
| 2027-05-06 ~ 2027-06-06 | 말이 많아지는 달 | 하고 싶은 말이 많아지고 생각이 빨리 튀어나와요. 중요한 자리에서는 한 박자 쉬고 말하세요. |
| 2027-06-06 ~ 2027-07-07 | 기회가 눈에 띄는 달 | 새로운 기회나 제안이 눈에 들어와요. 바로 뛰어들기보다 하루쯤 묵혀서 다시 보세요. |
| 2027-07-07 ~ 2027-08-08 | 살림을 챙기는 달 | 들어오고 나가는 돈을 꼼꼼히 살피게 돼요. 고정비 하나를 골라 줄일 수 있는지 확인해 보세요. |
| 2027-08-08 ~ 2027-09-08 | 부담이 커지는 달 | 해야 할 일이 한꺼번에 몰리기 쉬워요. 급한 것부터 순서를 정하고, 하나씩 지워 가세요. |
| 2027-09-08 ~ 2027-10-08 | 약속을 챙기는 달 | 정해진 일정과 약속을 챙길 일이 많아요. 달력에 마감을 미리 적어 두면 덜 쫓겨요. |
| 2027-10-08 ~ 2027-11-08 | 생각이 깊어지는 달 | 혼자 생각하고 정리하는 시간이 늘어요. 생각이 길어지면 한 사람에게 꺼내 보세요. |
| 2027-11-08 ~ 2027-12-07 | 도움을 받는 달 | 누군가의 조언이나 도움이 반가운 달이에요. 고마운 마음은 말로 꼭 전해 주세요. |
| 2027-12-07 ~ 2028-01-06 | 내 속도를 지키는 달 | 남에게 맞추기보다 내 일정대로 움직이고 싶어져요. 혼자 집중할 시간을 하루쯤 따로 비워 두세요. |
| 2028-01-06 ~ 2028-02-04 | 경쟁심이 살아나는 달 | 누군가와 비교하거나 이기고 싶은 마음이 커져요. 함께하는 일에서는 내 몫을 처음부터 분명히 해 두세요. |

### 눈여겨볼 점

놓기 싫은 일이나 사람이 생기기 쉬워요. 한번 마음이 가면 오래 붙잡게 돼요. 가까운 사람과 사이가 더 끈끈해지기도 해요.

### 이렇게 해 보세요

휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요. 통장을 쓰는 돈과 모으는 돈으로 나눠 두세요.

전통 명리 해석을 바탕으로 한 자기 성찰용 풀이이며 성격이나 미래를 증명하지 않습니다.

### 사용 조각·선택 근거

| 섹션 | 카드 경로 |
| --- | --- |
| title | flow.year.summary.wealth\|power.headline |
| summary | flow.year.summary.wealth\|power.text |
| why | basis.wealth |
| paywall |  |
| meet | meet.wealth\|wealth |
| love | love.wealth |
| money | money.wealth |
| work | work.wealth |
| months |  |
| notice | flow.year.relations.stem_combines_day_master, flow.year.relations.combination_day_branch |
| practice | flow.year.practice.wealth, practice2.wealth |

선택 관계: stem_combines_day_master, combination_day_branch

| 절월 순번(메타데이터) | 월간 십신 | 조각 | 상태 |
| --- | --- | --- | --- |
| 0 | bi_jian | month.bi_jian.headline, month.bi_jian.line | ok |
| 1 | jie_cai | month.jie_cai.headline, month.jie_cai.line | ok |
| 2 | shi_shen | month.shi_shen.headline, month.shi_shen.line | ok |
| 3 | shang_guan | month.shang_guan.headline, month.shang_guan.line | ok |
| 4 | pian_cai | month.pian_cai.headline, month.pian_cai.line | ok |
| 5 | zheng_cai | month.zheng_cai.headline, month.zheng_cai.line | ok |
| 6 | pian_guan | month.pian_guan.headline, month.pian_guan.line | ok |
| 7 | zheng_guan | month.zheng_guan.headline, month.zheng_guan.line | ok |
| 8 | pian_yin | month.pian_yin.headline, month.pian_yin.line | ok |
| 9 | zheng_yin | month.zheng_yin.headline, month.zheng_yin.line | ok |
| 10 | bi_jian | month.bi_jian.headline, month.bi_jian.line | ok |
| 11 | jie_cai | month.jie_cai.headline, month.jie_cai.line | ok |

## 8. 부록 — 메뉴 카드 화면 문장 전문

초기 기준일 2026-10-05의 신년 타일은 공표 입춘 해 메타데이터를 붙여 `2027 · 신년운세`로 표시한다. 나머지 글은 다음 카드 원문 그대로다. 기존 입력 폼·공통 안내는 수정하지 않았다.

| 타일 | 배지 | 설명 |
| --- | --- | --- |
| 만세력 | 무료 | 태어난 날의 네 기둥을 정확하게 계산해요. |
| 나는 어떤 사람 | 무료 | 타고난 성격과 강점, 꼬이기 쉬운 점을 알려 드려요. |
| 띠운세 | 무료 | 띠별 성격과 정미년 운세를 볼 수 있어요. |
| 이번 달 | 무료 | 이번 달 흐름을 한눈에 보여 드려요. |
| 신년운세 | 유료 | 한 해 흐름과 연애·돈·일, 달마다 흐름까지 짚어 드려요. |
| 연애·결혼 | 유료 | 나의 연애 방식과 잘 맞는 사람, 관계를 깊게 생각하는 해를 알려 드려요. |
| 돈·일 | 유료 | 돈 버는 방식과 일하는 방식, 돈에 관심이 모이는 해를 알려 드려요. |
| 빈자리 | 유료 | 내 사주에 적은 기운과 그 자리를 채우는 법을 알려 드려요. |
| 평생 리포트 | 유료 | 열 해마다 바뀌는 큰 흐름과 앞으로 열 해를 정리해 드려요. |

공통 메뉴 UI 원문(이어서 보기는 카드에 있으나 현재 잠금/추가 클릭은 없음):

- `badge_paid`: 유료
- `badge_free`: 무료
- `more`: 이어서 보기
- `back`: 메뉴로
- `paywall`: 여기부터는 유료 내용이에요.
- `local_test_note`: 테스트 화면이라 유료 내용도 모두 보여 드려요.

유료 미리보기에는 기존 `한 줄로`가 있으면 그것과 첫 문단을 먼저 표시하고, 아래에 카드의 paywall과 local_test_note를 한 번 표시한다. 한 문단이 본문 전부인 빈자리는 그 전문이 미리보기에 들어가며 빈 본문 탭은 만들지 않는다. 유료 본문을 임의로 늘리지 않는다.

## 9. 최종 확인

- 전체 검사 386건 통과, 실패·오류·skip 모두 0. 별도 전용 검사 16건, 기존 리포트 32건, 기존 띠 34건도 통과했다.
- 전체 검사 수에는 작업 전부터 있던 글자 크기 회귀 테스트 한 건이 포함된다. 해당 기존 글자 크기 변경 두 줄과 테스트는 이번 커밋에 섞지 않고 작업 트리에 보존했다.
- 카드 9종 승인 해시 일치. 새 카드 두 종은 Git에 추가된 바이트도 승인 SHA-256과 일치한다. 기존 골든 JSON 24개 바이트 불변, 엔진 HEAD `3012c1e` 및 clean 상태 유지.
- 사용자 staged `REPORT-v14b.md`의 blob `4194ba2d31aa5b4698b2599697e2d8f78cc88756`은 변경하지 않는다. 독립 staging index로 v18 파일만 준비하고 로컬 커밋한다. push·공개·배포 없음.
- 실제 개인 입력/결과 파일 없음. 부록은 합성 ordinary만 사용했다. 테스트에서 발생한 과거 실패 로그는 삭제하지 않았다.
- 완료: 카테고리 메뉴, 신년운세, 표시·보류·길이 검사, 회귀검사, 부록. 남은 질문 없음. 현재 실행 중인 로컬 화면은 새로고침하면 메뉴부터 확인할 수 있다.
