# v13 — 생활 카드 반영 및 흐름 풀이 사전 점검

받은 지시: [A] 생활 카드 v0.1.3 반영 후 별도 로컬 커밋, [B] 흐름 카드 v0.3.1의 올해·내년·이번 달 구현을 별도 커밋하며, 애매한 점은 구현 전에 질문한다.
날짜: 2026-10-03. [A] 완료(커밋 fdc93f7). [B] 승인된 생략 정책까지 구현·회귀검사 완료. 단, 골든 표시 4건/보류 8건이며 카드 검사 미통과 5건은 문구를 수정하지 않고 보류한다. 아래 사전 점검은 당시 기록이며 후속 B 결과에서 갱신한다.

## 시작 전 승인값

- life-topic-cards-draft-v0.1.json: version 0.1.3, SHA-256 `abf14d1d0166a0f27783844cac7f6138261284b496f07e1b593f802b61bac747`.
- flow-cards-draft-v0.1.json: version 0.3.1, SHA-256 `7a19006ccdad904b66c22650aa6b2e4acd497bedfb4755518e5df59d2d4d2a2b`.
- 두 파일 모두 실제 바이트 해시/버전 일치. 카드 바이트는 수정하지 않음. 흐름 카드는 사용자가 제공한 미추적 파일 상태를 유지하며 A 커밋에 넣지 않는다.

## A — 생활 카드 반영

기존 v12 조립 구현이 새 카드 구조와 호환된다. 배열 선택은 기존 reading.variant의 공통으로 알려진 천간·지지 인덱스 합 modulo 방식, 돈 첫 문장은 실제 pattern 존재 기준, peer_link의 첫 접속어만 승인 조건에 따라 제거한다. 이 규칙을 다시 구현하거나 변경하지 않고 해시 고정·현재 골든 기대값을 갱신했다.

v0.1.1→v0.1.3 변경은 money.peer_link[2], money.strength.junghwa_sin_yak, money.practice.none, work.partnership[2] 네 문구와 버전/이력이다. 이 네 문구는 기존 네 골든에서 선택되지 않아 **v12 대비 골든 12건 본문은 모두 동일**하다. 카드 해시 메타데이터는 갱신된다. 바뀐 문구 자체는 신규 V13LifeTests로, 변형 선택·실제 조립은 기존 V12Tests로 검사한다.

### v10 대비 바뀐 문장만

마침표/느낌표/물음표 뒤 공백으로 문장을 나누고 SequenceMatcher(autojunk=False)로 비교했다. 12건 중 5건 변경, 7건 동일.

| 사례 | 주제 | v10 | v13 |
|---|---|---|---|
| ordinary | love | 가까워질수록 현실적인 부분을 함께 챙기려 해요. 생활의 리듬이 맞는지가 마음만큼 중요하죠. 서운함을 바로 말하지 않고 쌓아 두다가, 엉뚱한 순간에 날이 서기도 해요. | 가까워질수록 생활의 리듬을 맞추는 데 마음을 써요. 현실이 맞아야 마음도 편해지죠. 작은 서운함도 마음속에서 여러 번 곱씹다가, 정작 말할 때는 생각보다 날카롭게 나오기도 해요. |
| unknown_classified | money | 솜씨나 아이디어를 돈과 연결하는 감각도 있어요. | 솜씨나 아이디어를 돈과 연결하는 감각이 있어요. |
| lunar_1940 | love | 서운함을 바로 말하지 않고 쌓아 두다가, 엉뚱한 순간에 날이 서기도 해요. | 작은 서운함도 마음속에서 여러 번 곱씹다가, 정작 말할 때는 생각보다 날카롭게 나오기도 해요. |
| lunar_1940 | money | 다만 사람이 얽히면 계산이 흐려져요. 가까운 사람의 부탁이나 "같이 해 보자"는 말 앞에서 지갑이 먼저 열리곤 하죠. | 다만 가까운 사이일수록 돈 이야기를 꺼내기 어려워해요. 정에 밀려 계산을 뒤로 미루다가 나중에 마음이 무거워지곤 하죠. |
| lunar_1940 | work | 동업이나 공동 작업은 처음엔 호흡이 잘 맞다가, 몫을 나누는 단계에서 생각이 갈리기 쉬운 구조예요. | 여럿이 함께하는 일에서는 누가 무엇을 맡는지 처음에 정해 두는 게 중요해요. 역할이 흐려지면 내 몫을 두고 마음이 상하기 쉬운 구조예요. |

### 골든 간 같은 문장 반복

같은 주제의 네 결과에서 완전 일치하는 문장의 등장 결과 수 n을 센다. 같은 결과 내부 중복은 한 번만 센다. 반복 종류는 n≥2인 문장 수, 추가 반복은 Σ(n−1), 겹친 결과 쌍은 Σn(n−1)/2이다. 주제 간 비교는 섞지 않는다.

| 주제 | 반복 종류 v10→v13 | 추가 반복 v10→v13 | 겹친 결과 쌍 v10→v13 | 최대 등장 v10→v13 |
|---|---:|---:|---:|---:|
| love | 2→2 | 3→2 | 4→2 | 3→2 |
| money | 8→7 | 10→7 | 12→7 | 3→2 |
| work | 6→6 | 8→7 | 10→8 | 3→3 |

추가 반복 합계 21→16회, 겹친 결과 쌍 합계 26→17쌍. v12와 같은 수치다. 일의 준비 성향 문장은 여전히 세 결과에서 반복된다. 개인별 문구 유일성이나 해석 정확도 개선을 의미하지 않는다.

### A 골든과 검증

[goldens-v13-life.json](prototype/goldens-v13-life.json)에 12건 전문·조각·검사 결과를 보존했다. 기존 v10/v12 골든은 수정하지 않았다.

| 사례 | 주제 | 글자 수 | 검사 |
|---|---|---:|---|
| ordinary | love | 207 | ok |
| ordinary | money | 152 | ok |
| ordinary | work | 222 | ok |
| unknown_classified | love | 103 | ok |
| unknown_classified | money | 149 | ok |
| unknown_classified | work | 164 | ok |
| ipchun_before | love | 213 | ok |
| ipchun_before | money | 226 | ok |
| ipchun_before | work | 230 | ok |
| lunar_1940 | love | 178 | ok |
| lunar_1940 | money | 206 | ok |
| lunar_1940 | work | 246 | ok |

- 구현 전: 신규 세 테스트에서 승인 해시 불일치와 구 해시 차단을 확인. [실패 로그](tests-v13-A-red.log) 보존(실패 1, 오류 13: 12개 subtest 포함).
- 반영 후: 전체 **191건 통과, 생략 0건, 117.346초**. [전체 로그](tests-v13-A-all.log).
- 실제 엔진 CLI, 기본 풀이/기질/빈자리 기존 기대값, 개인 입력 쓰기 차단, 기존 v12 변형 회귀검사 포함.
- 개인 입력은 실행·저장하지 않았다. 합성 사례만 사용. LLM·네트워크·push 없음.

루트에서 실행한 명령:

```powershell
& ./portable-runtime/python.exe -B -s -X utf8 work/saju-reading/prototype/check_life_goldens.py > work/saju-reading/prototype/goldens-v13-life.json
$env:SAJU_ENGINE_PATH = (Resolve-Path 'restored-20260924/dhsm/work/saju-kr-engine-resume-20260915').Path
& ./portable-runtime/python.exe -B -s -X utf8 -m unittest discover -s work/saju-reading/prototype -p 'test_*.py' -v
```

## B — 엔진 사전 확인 (구현 전 기록)

엔진 기준 경로: `../../restored-20260924/dhsm/work/saju-kr-engine-resume-20260915`. 엔진 파일·상태·동결 자료는 변경하지 않았다.

| 필요한 값 | 확인한 출력/코드 | 처리 방향 |
|---|---|---|
| 세운·월운 간지 | flow.data.candidate_results[].pillars.year / month; src/saju_kr_engine/mvp_periods.py의 flow | 일치하는 모든 기준일 후보를 확인하고 부모 abstain을 그대로 존중 |
| 천간 십신 | 같은 row의 relations.annual / monthly → stem.ten_god | 엔진 ten_god_id를 기존 갈래 맵으로 연결, 새 십신 계산 없음 |
| 지지 본기 십신 | relations.annual / monthly → branch.hidden_stems[].stem_id와 ten_god | v09 MAIN_STEMS로 정기 항목을 찾고 엔진 ten_god를 사용. 누락/중복/미승인 값은 보류 |
| 세운 천간-일간 천간합 | reference_observations.data.candidates[].observations[]의 reference_pillar=year, natal_pillar=day, stem_combination_candidate | 기존 엔진 값 사용 |
| 원국-세운 육합 | 위 observation의 branch_six_combination_candidate | 기존 엔진 값 사용 |
| 원국-세운 충·형 | 위 observation의 branch_relations.relations[]; FoundationEngine.branch_relations | 기존 엔진 값 사용. rule_status/production_eligible 및 원국 후보 일치 확인 |
| 원국-세운 삼합 완성 | MVP observation은 두 기둥 관계만 반환. analysis_graph는 원국 visible_branches 세 개로 삼합을 만들지만 흐름과 합친 완성 결과는 없음 | 이 부분만 풀이 저장소 통용 삼합 표가 필요. 구현 시 '통용 표, 원문 출처 확인 필요' 명시 |
| 연·월 전체 시작/끝 | flow.intervals는 해당 기준일 안의 후보 구간이며 한 해/절기월 전체 구간이 아님 | 이 intervals를 기간 전체로 오표시하면 안 됨. 기존 엔진 절기 공급자의 경계를 별도로 사용해야 함 |

엔진 함수 위치: scripts/mvp_engine.py의 _reference(189행 부근), src/saju_kr_engine/mvp_periods.py의 relations / flow, src/saju_kr_engine/foundations.py의 branch_relations(506행 부근), src/saju_kr_engine/analysis_graph.py의 BRANCH_THREE_COMBINATION_TARGETS 및 원국 삼합 생성(778행 부근).

실제 저장된 합성 ordinary 예: reference_date=2000-01-01의 flow status=ok, 세운 기묘·월운 병자. annual.stem.ten_god는 정관(power), annual.branch.hidden_stems의 정기 yi는 상관(output)이어서 year.summary 키는 power|output. 입춘 전 기준일의 연주가 양력 연도와 다름을 확인했다. 다른 세 기존 픽스처에는 flow 자체가 없어 B 골든은 기준일을 갖춘 엔진 결과를 새로 생성해야 한다.

주의:
- 엔진 형 결과에는 삼형 쌍 외 자묘형·자형도 들어간다. 사용자가 명시한 '삼형 쌍' 범위와 일반 punishment_day_branch를 혼동하지 않아야 한다.
- 삼합은 단순 세 글자 구성 관찰이며 합화·길흉·실제 작용 판정으로 승격하지 않는다.
- src/saju_kr_engine/mvp_reference.py는 관측 자료 범위를 벗어나면 예측/외삽을 사용하고, scripts/mvp_engine.py의 _reference는 이를 abstain으로 유지한다. 미래 흐름이 생략될 수 있으며 이 게이트를 해제하지 않는다.
- 기준일이 입절일이면 하루 안에 서로 다른 간지 후보가 생길 수 있다. 임의 정오나 첫 후보로 확정하지 않는다.
- 새 해/달의 레이아웃·길이 검사, --flow CLI, 흐름 골든 12건, B 커밋은 아직 수행하지 않았다.

### 구현 전 질문

**--flow month와 --topic love/money/work를 함께 쓸 때, 월간에는 주제 한 줄을 생략하고 연간에만 붙여도 되는가?**

사용자 지시 6은 병용 시 주제 한 줄을 요구하지만 카드에는 year.topic만 있고 month.layout에는 주제 영역이 없다. year.topic에는 '해예요/준비하는 해' 등 연간 표현도 있어 그대로 월간에 재사용하거나 임의로 고칠 수 없다. 권장안은 월간 layout을 그대로 유지하고, 주제 한 줄은 year/next_year에만 붙이는 것이다. 월간도 필요하면 승인된 월간 주제 카드를 받아야 한다. 이 판단은 답변 전에 구현하지 않는다.

## B — 승인 답변 반영 및 구현 결과

월간에는 주제 문장을 붙이지 않는 것으로 승인됨. `--flow`와 함께 주어진 `--topic`은 흐름용 선택이며, 생활 주제 전문을 별도로 덧붙이지 않는다. year/next_year에는 선택한 love/money/work 한 조각씩 붙이고 month는 전부 무시한다. 월간 결과의 `ignored_topics`, `ignored_topics_reason=month_has_no_topic_cards`에 기록한다. `--flow`가 없으면 기존 생활 주제 동작을 유지한다.

### 구현·근거·검사 범위

- `flow_topics.py`: 승인 카드 해시 고정, 부모 상태/후보의 모든 조합 검사, 천간 십신과 본기 십신 재사용, 관계 공통 결과/우선순위/개수 제한, 카드 문장만 조립.
- `flow_source.py`: 선택된 로컬 엔진의 기존 절기 공급자만 호출해 기간 메타데이터를 얻는다. 달력이나 십신 공식은 새로 계산하지 않는다.
- 내년은 기준일이 속한 입춘 해의 다음 입춘 이후 첫 완전한 날짜를 엔진에 재질의한다. 그 날짜에서 연간 값만 사용한다. 예를 들어 양력 이천 년 새해 첫날의 올해는 직전 입춘 해, 내년은 이천 년 입춘 해다. 단순 reference_date.year+1을 쓰지 않는다.
- 입절 날짜 전체가 한 기간에 들어가지 않으면 보류한다. 시작은 포함, 끝은 제외하며 ISO 시각/표시 날짜/태양력 연도/조회 기준일은 period 메타데이터에만 둔다.
- 관측/역사/미래 어댑터는 기존 엔진 분기를 따른다. 미래 KASI 분 단위 경계는 published_minute로, 그 외는 engine_numerical_root로 구분한다. 엔진의 예측·외삽/원국 후보 보류를 해제하지 않는다.
- 천간합·육합·충·형은 reference_observations를 사용한다. 형은 요청된 삼형 쌍 범위(寅巳申, 丑戌未)만 허용하고 자형/자묘형은 추가하지 않는다.
- 삼합 구성만 풀이 층에 `申子辰 / 亥卯未 / 寅午戌 / 巳酉丑` 통용 표를 둔다. 세운/월운 글자와 서로 다른 원국 두 글자가 완전한 세 글자 집합을 이룰 때 후보로 삼는다. **통용 표, 원문 출처 확인 필요**. 기존 원국 삼합을 운의 결과인 것처럼 복사하거나 합화로 해석하지 않는다.
- 시각 미상에서는 동일 관계 종류뿐 아니라 관여 원국 위치까지 공통이어야 채택한다. 공통 관계를 먼저 구한 뒤 우선순위로 연간 최대 두 개/월간 최대 한 개를 고른다.
- 검사 본문은 큰 제목·소제목·Markdown 목록 기호를 제외한 실제 문장을 공백 하나로 이어 센다. 표제도 금지어/숫자/질문 검사에서는 예외가 아니다.
- 연간 일반 부분 120..450자, 주제 포함 전체 120..650자, 월간 60..250자. 주제를 덧붙여 일반 부분의 분량 미달을 숨기지 않는다. 기존 끝맺음 규칙을 완화하지 않는다.
- 카드 검사 실패 시 `body=''`, `draft_body`와 실패 이유를 구조화 메타데이터에만 남기고 CLI에서 생략한다. 임의 채움/문장 수정 없음.
- 선택 기능의 오류는 해당 흐름만 보류하고 기본 풀이를 보존한다. 예외 원문·개인 입력을 출력하지 않는다.
- CLI는 텍스트만 출력하며 메타데이터는 `flow_source.build_flows` / `flow_topics.assemble_flow`의 반환값으로 제공한다. 새로운 저장/로그 옵션은 만들지 않았다.

### B 골든 결과

기존 네 합성 출생 사례 사용. ordinary는 원래 기준일 2000-01-01, 나머지는 새 기준일 2024-06-15를 명시했다. 연간에는 love/money/work를 모두 선택하고 월간은 같은 선택을 무시한다. 현재 실제 사용자의 입력은 사용하지 않았다.

**12건 중 표시 가능 4건, 보류 8건**이다. 보류 3건은 시각 미상 원국의 일간 후보 차이에 따른 엔진 보류, 나머지 5건은 고정 카드 조합의 분량/끝맺음 검사 실패다. 이 결과를 '골든 문장 12건 모두 통과'라고 보고하지 않는다. 구현 회귀검사는 이 실패 시 생략 동작까지 기대값으로 검증한다.

| 사례 | 흐름 | 상태 | 일반/전체 글자 수 | 사유 |
|---|---|---|---|---|
| ordinary | year | abstain | 111 / 233 | flow_checker_failed |
| ordinary | next_year | abstain | 112 / 238 | flow_checker_failed |
| ordinary | month | ok | — / 110 | 없음 |
| unknown_classified | year | abstain | — / — | upstream_unavailable_or_abstained |
| unknown_classified | next_year | abstain | — / — | upstream_unavailable_or_abstained |
| unknown_classified | month | abstain | — / — | upstream_unavailable_or_abstained |
| ipchun_before | year | abstain | 169 / 291 | flow_checker_failed |
| ipchun_before | next_year | abstain | 108 / 230 | flow_checker_failed |
| ipchun_before | month | ok | — / 73 | 없음 |
| lunar_1940 | year | ok | 126 / 241 | 없음 |
| lunar_1940 | next_year | ok | 126 / 241 | 없음 |
| lunar_1940 | month | abstain | — / 59 | flow_checker_failed |

승인 카드의 문장/기준 충돌:
- ordinary 올해·내년: 일반 본문 각각 111/112자로 최소 120자 미달. 주제 포함 시 '쉬워요' 끝맺음이 반복되어 검사 실패.
- ipchun_before 올해: 일반 본문은 통과하지만 주제 포함 시 끝맺음 반복. 내년은 일반 본문 108자 미달 및 주제 포함 끝맺음 반복.
- lunar_1940 이번 달: 실제 문장 59자로 최소 60자에 한 글자 부족.
- unknown_classified 세 흐름: `natal_day_stem_candidates_differ`. 대표 일간을 선택하거나 부모 abstain을 무시하지 않음.
- 해당 보류를 없애려면 카드 문구 또는 검사 정책의 별도 승인이 필요하다. 이번 작업에서 어느 것도 변경하지 않았다.

전문은 아래에만 기록한다. 회귀용 `goldens-v13-flow-hashes.json`에는 사례/모드/상태/초안 UTF-8 SHA-256만 저장하며 전문과 조각을 중복 저장하지 않는다. 보류된 초안은 연구 검사용일 뿐 사용자가 보는 CLI 본문이 아니다.

### ordinary / year

- 상태: abstain
- 기간 메타데이터: {"start":"1999-02-04T15:57:01.981650+09:00","end_exclusive":"2000-02-04T21:40:22.675138+09:00","start_date":"1999-02-04","end_date":"2000-02-04","solar_year":1999,"reference_date":"2000-01-01","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}
- 조합 키: power|output
- 무시된 주제: 없음
- 선택 관계: 없음
- 사용 조각: `year.summary.power|output.headline`, `year.summary.power|output.text`, `year.topic.love.power`, `year.topic.money.power`, `year.topic.work.power`, `year.practice.power`
- 전체 검사 실패 항목: endings_passed
- 일반 부분 검사 실패 항목: length_passed

검사 실패로 표시하지 않는 조립 초안:

```text
### 올해 · 책임과 하고 싶은 말 사이

맡은 역할은 커지는데, 하고 싶은 말도 많아지는 해예요. 할 말을 하되 상황에 맞게 다듬는 연습이 필요해지기 쉬워요.

**연애**
연애에서는 가볍게 만나기보다 이 관계를 어떻게 이어 갈지 진지하게 고민하게 되기 쉬워요.

**돈**
돈에서는 꼭 써야 할 곳, 책임져야 할 지출이 늘기 쉬워요.

**일**
일에서는 맡는 역할이 커지거나, 평가받는 자리에 서게 되기 쉬워요.

**이렇게 해 보세요**
지금 맡은 일을 적어 보고, 그중 줄이거나 넘길 수 있는 것 하나를 골라 보세요.
```

### ordinary / next_year

- 상태: abstain
- 기간 메타데이터: {"start":"2000-02-04T21:40:22.675138+09:00","end_exclusive":"2001-02-04T03:28:49.641353+09:00","start_date":"2000-02-04","end_date":"2001-02-04","solar_year":2000,"reference_date":"2000-02-05","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root","requested_reference_date":"2000-01-01"}
- 조합 키: resource|power
- 무시된 주제: 없음
- 선택 관계: 없음
- 사용 조각: `year.summary.resource|power.headline`, `year.summary.resource|power.text`, `year.topic.love.resource`, `year.topic.money.resource`, `year.topic.work.resource`, `year.practice.resource`
- 전체 검사 실패 항목: endings_passed
- 일반 부분 검사 실패 항목: length_passed

검사 실패로 표시하지 않는 조립 초안:

```text
### 내년 · 준비하며 책임을 맡는 해

배우고 준비하고 싶은 마음과, 맡은 일이 늘어나는 흐름이 함께 와요. 자격이나 실력을 갖춰 달라는 요구를 받기 쉬워요.

**연애**
연애에서는 설렘보다 편하게 기댈 수 있는 사람이 더 그리워지기 쉬워요.

**돈**
돈에서는 버는 것보다 배우거나 나를 채우는 데 쓰는 돈이 늘기 쉬워요.

**일**
일에서는 새 기술이나 자격을 배우고 싶어지기 쉬워요. 준비하는 해로 삼아 보세요.

**이렇게 해 보세요**
배우고 싶던 것 하나를 골라, 이번 달 안에 첫 수업이나 첫 장을 시작해 보세요.
```

### ordinary / month

- 상태: ok
- 기간 메타데이터: {"start":"1999-12-07T22:47:27.620892+09:00","end_exclusive":"2000-01-06T10:00:40.881045+09:00","start_date":"1999-12-07","end_date":"2000-01-06","solar_year":1999,"reference_date":"2000-01-01","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}
- 조합 키: wealth|peer
- 무시된 주제: love, money, work
- 선택 관계: clash_day_branch (day)
- 사용 조각: `month.headline.wealth`, `month.opener.wealth`, `month.relations.clash_day_branch`, `year.practice.wealth`
- 전체 검사 실패 항목: 없음

표시 전문:

```text
### 이번 달 · 돈 계산이 많은 달

이번 달은 돈 계산할 일이 눈앞에 많아지기 쉬운 달이에요. 일상의 리듬이 흔들려 다시 맞춰야 할 일이 생기기 쉬워요.

**이렇게 해 보세요**
휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요.
```

### unknown_classified / year

- 상태: abstain
- 기간 메타데이터: 없음 — 상위 엔진 보류
- 조합 키: 없음
- 무시된 주제: 없음
- 선택 관계: 없음
- 사용 조각: 없음

전문 없음. 엔진 보류 상태를 유지하며 조립하지 않음.

### unknown_classified / next_year

- 상태: abstain
- 기간 메타데이터: 없음 — 상위 엔진 보류
- 조합 키: 없음
- 무시된 주제: 없음
- 선택 관계: 없음
- 사용 조각: 없음

전문 없음. 엔진 보류 상태를 유지하며 조립하지 않음.

### unknown_classified / month

- 상태: abstain
- 기간 메타데이터: 없음 — 상위 엔진 보류
- 조합 키: 없음
- 무시된 주제: love, money, work
- 선택 관계: 없음
- 사용 조각: 없음

전문 없음. 엔진 보류 상태를 유지하며 조립하지 않음.

### ipchun_before / year

- 상태: abstain
- 기간 메타데이터: {"start":"2024-02-04T17:27:07.586468+09:00","end_exclusive":"2025-02-03T23:10:28.141027+09:00","start_date":"2024-02-04","end_date":"2025-02-03","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}
- 조합 키: power|peer
- 무시된 주제: 없음
- 선택 관계: clash_day_branch (day)
- 사용 조각: `year.summary.power|peer.headline`, `year.summary.power|peer.text`, `year.relations.clash_day_branch`, `year.topic.love.power`, `year.topic.money.power`, `year.topic.work.power`, `year.practice.power`
- 전체 검사 실패 항목: endings_passed
- 일반 부분 검사 실패 항목: 없음

검사 실패로 표시하지 않는 조립 초안:

```text
### 올해 · 책임 속에서 내 자리를 지키는 해

맡은 일과 책임이 무거워지는데, 내 방식도 지키고 싶어요. 역할과 내 뜻이 부딪칠 때 어디에 선을 그을지 고민하게 되기 쉬워요.

**눈여겨볼 점**
- 익숙한 생활 방식을 바꿔야 할 일이 생기기 쉬워요. 일상의 리듬을 다시 짜게 될 수 있어요.

**연애**
연애에서는 가볍게 만나기보다 이 관계를 어떻게 이어 갈지 진지하게 고민하게 되기 쉬워요.

**돈**
돈에서는 꼭 써야 할 곳, 책임져야 할 지출이 늘기 쉬워요.

**일**
일에서는 맡는 역할이 커지거나, 평가받는 자리에 서게 되기 쉬워요.

**이렇게 해 보세요**
지금 맡은 일을 적어 보고, 그중 줄이거나 넘길 수 있는 것 하나를 골라 보세요.
```

### ipchun_before / next_year

- 상태: abstain
- 기간 메타데이터: {"start":"2025-02-03T23:10:28.141027+09:00","end_exclusive":"2026-02-04T05:02:07.996240+09:00","start_date":"2025-02-03","end_date":"2026-02-04","solar_year":2025,"reference_date":"2025-02-04","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root","requested_reference_date":"2024-06-15"}
- 조합 키: power|resource
- 무시된 주제: 없음
- 선택 관계: 없음
- 사용 조각: `year.summary.power|resource.headline`, `year.summary.power|resource.text`, `year.topic.love.power`, `year.topic.money.power`, `year.topic.work.power`, `year.practice.power`
- 전체 검사 실패 항목: endings_passed
- 일반 부분 검사 실패 항목: length_passed

검사 실패로 표시하지 않는 조립 초안:

```text
### 내년 · 배우며 책임을 감당하는 해

맡은 일이 늘어나는 만큼, 그 일을 잘하기 위해 배우고 준비하고 싶어져요. 도움을 받을 곳을 찾게 되기 쉬워요.

**연애**
연애에서는 가볍게 만나기보다 이 관계를 어떻게 이어 갈지 진지하게 고민하게 되기 쉬워요.

**돈**
돈에서는 꼭 써야 할 곳, 책임져야 할 지출이 늘기 쉬워요.

**일**
일에서는 맡는 역할이 커지거나, 평가받는 자리에 서게 되기 쉬워요.

**이렇게 해 보세요**
지금 맡은 일을 적어 보고, 그중 줄이거나 넘길 수 있는 것 하나를 골라 보세요.
```

### ipchun_before / month

- 상태: ok
- 기간 메타데이터: {"start":"2024-06-05T13:09:53.503477+09:00","end_exclusive":"2024-07-06T23:20:03.079549+09:00","start_date":"2024-06-05","end_date":"2024-07-06","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}
- 조합 키: output|resource
- 무시된 주제: love, money, work
- 선택 관계: 없음
- 사용 조각: `month.headline.output`, `month.opener.output`, `year.practice.output`
- 전체 검사 실패 항목: 없음

표시 전문:

```text
### 이번 달 · 말과 일이 많아지는 달

이번 달은 하고 싶은 말이나 일이 많아지는 달이에요.

**이렇게 해 보세요**
하고 싶은 일을 쭉 적어 보고, 그중 끝까지 해낼 것 하나에만 표시해 보세요.
```

### lunar_1940 / year

- 상태: ok
- 기간 메타데이터: {"start":"2024-02-04T17:27:07.586468+09:00","end_exclusive":"2025-02-03T23:10:28.141027+09:00","start_date":"2024-02-04","end_date":"2025-02-03","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}
- 조합 키: wealth|resource
- 무시된 주제: 없음
- 선택 관계: 없음
- 사용 조각: `year.summary.wealth|resource.headline`, `year.summary.wealth|resource.text`, `year.topic.love.wealth`, `year.topic.money.wealth`, `year.topic.work.wealth`, `year.practice.wealth`
- 전체 검사 실패 항목: 없음
- 일반 부분 검사 실패 항목: 없음

표시 전문:

```text
### 올해 · 벌기와 채우기 사이에서 고민하는 해

현실적인 결과를 챙기고 싶은 마음과, 잠시 쉬며 배우고 싶은 마음이 함께 와요. 지금 벌 것인지, 나중을 위해 채울 것인지 고민하게 되기 쉬워요.

**연애**
연애에서는 좋아하는 마음과 현실적인 조건을 함께 따져 보게 돼요.

**돈**
돈에서는 들어오고 나가는 돈을 자주 들여다보게 되는 해예요.

**일**
일에서는 새로 벌이기보다 해 둔 일을 마무리하고 결과를 챙기는 데 손이 가요.

**이렇게 해 보세요**
휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요.
```

### lunar_1940 / next_year

- 상태: ok
- 기간 메타데이터: {"start":"2025-02-03T23:10:28.141027+09:00","end_exclusive":"2026-02-04T05:02:07.996240+09:00","start_date":"2025-02-03","end_date":"2026-02-04","solar_year":2025,"reference_date":"2025-02-04","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root","requested_reference_date":"2024-06-15"}
- 조합 키: wealth|power
- 무시된 주제: 없음
- 선택 관계: 없음
- 사용 조각: `year.summary.wealth|power.headline`, `year.summary.wealth|power.text`, `year.topic.love.wealth`, `year.topic.money.wealth`, `year.topic.work.wealth`, `year.practice.wealth`
- 전체 검사 실패 항목: 없음
- 일반 부분 검사 실패 항목: 없음

표시 전문:

```text
### 내년 · 결과와 책임을 함께 챙기는 해

돈과 결과를 따지게 되는 동시에, 마감과 규칙도 신경 써야 할 일이 많아져요. 할 일도 늘고, 돈을 관리하며 신경 쓸 일도 함께 늘어나기 쉬워요.

**연애**
연애에서는 좋아하는 마음과 현실적인 조건을 함께 따져 보게 돼요.

**돈**
돈에서는 들어오고 나가는 돈을 자주 들여다보게 되는 해예요.

**일**
일에서는 새로 벌이기보다 해 둔 일을 마무리하고 결과를 챙기는 데 손이 가요.

**이렇게 해 보세요**
휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요.
```

### lunar_1940 / month

- 상태: abstain
- 기간 메타데이터: {"start":"2024-06-05T13:09:53.503477+09:00","end_exclusive":"2024-07-06T23:20:03.079549+09:00","start_date":"2024-06-05","end_date":"2024-07-06","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}
- 조합 키: peer|power
- 무시된 주제: love, money, work
- 선택 관계: 없음
- 사용 조각: `month.headline.peer`, `month.opener.peer`, `year.practice.peer`
- 전체 검사 실패 항목: length_passed

검사 실패로 표시하지 않는 조립 초안:

```text
### 이번 달 · 내 속도를 챙기는 달

이번 달은 내 속도를 챙기고 싶어지는 달이에요.

**이렇게 해 보세요**
달력에 내 일정만 있는 날을 한 달에 하루씩 정해 두세요.
```

### B 실행 기록

- 최초 회귀: 모듈 미구현 ImportError 확인, tests-v13-B-red.log 보존.
- 초기 일곱 단위검사 통과, tests-v13-B-unit-first.log.
- 확장 단위검사 첫 실행은 통합 검사 클래스에 두 단위 메서드를 잘못 배치해 함께 skip된 점을 발견했다. tests-v13-B-unit.log 보존. 두 메서드를 단위 클래스에 돌려놓은 뒤 23건 중 단위 20건 통과/엔진 3건만 의도된 skip: tests-v13-B-unit-fixed.log.
- 전체 검사: SAJU_ENGINE_PATH를 설정하여 **214건 통과, 생략 0건, 295.454초**. tests-v13-B-all.log 참고. 테스트 통과는 보류 동작까지 포함하며 카드 조합 12건 모두의 표시 통과를 뜻하지 않는다.
- 실제 CLI month+topic, 입춘 전/당일/후, 절기월 전/당일/후, 연초 next_year, 원국 후보 누락/중복, 십신 정기 누락/오염, 삼합 구성/불완전 구성, 관계 우선순위/최대 개수, 월간 무시 메타데이터, 분량 경계/금지어/질문/숫자, 선택 오류 격리 등을 검사한다.
- engine 전체 회귀/감사 1,749건을 이번에 재실행했다고 주장하지 않는다. 풀이 저장소의 전체 검사 및 실제 엔진 호출 회귀만 실행하며 엔진 파일은 변경하지 않는다.
- 시작/종료 시 두 승인 카드 해시 일치. 기본/생활/빈자리 코드 및 과거 골든은 A 커밋 대비 동일. 엔진 Git 작업트리도 무변경. 개인 입력 실행·저장 및 push 없음.

재현 명령(루트, 합성 사례만):

```powershell
$env:SAJU_ENGINE_PATH = (Resolve-Path 'restored-20260924/dhsm/work/saju-kr-engine-resume-20260915').Path
& ./portable-runtime/python.exe -B -s -X utf8 -m unittest discover -s work/saju-reading/prototype -p 'test_*.py' -v
```
