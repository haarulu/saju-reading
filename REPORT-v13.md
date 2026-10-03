# v13 — 생활 카드 반영 및 흐름 풀이

최신 반영(v0.4.2): 표시 9건·엔진 보류 3건·검사 실패 0건 유지. 마지막 절에 변경된 두 골든 전문과 검증을 기록했다. 과거 절은 당시 버전의 결과다.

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

## v13 후속 — 흐름 카드 v0.4.0 (2026-10-03)

받은 지시: 승인 해시 확인, 흐름 골든 12건 재생성 및 엔진 보류 3건 외 9건 표시 여부 확인, 공통 금지 패턴 다섯 개 추가, 기존 카드 충돌은 수정하지 않고 보고, 테스트 후 로컬 커밋만 수행.

### 적용 범위와 표시 결과

- 승인 파일 version 0.4.0 / SHA-256 `464eba3f17506fbbb9a86e0fc71728e2e0b32967b55fbfa66050a4cd6965cfff` 일치. 사용자가 갱신한 카드 바이트를 그대로 사용했다.
- 카드 assembly.length도 변경되어 연간 일반 본문 80~450자, 주제 포함 80~650자, 월간 50~250자를 반영했다. 길이 경계 테스트 갱신. 임의로 분량을 채우지 않는다.
- 결과: **표시 6건 / 엔진 보류 3건 / 검사 보류 3건**. 요청한 9건 표시 여부는 **미충족**이다. 재현 테스트 통과와 표시 성공은 별개다.
- 기존 v0.3.1 골든 해시/실패 전문은 보존했다. 새 기대값은 `prototype/goldens-v13-flow-v040-hashes.json`에 상태·본문 해시만 기록했다. 새 전문·사용 조각·관계는 이 보고서에만 기록한다.
- 월간에는 주제 문장을 넣지 않고 ignored_topics 및 이유를 유지한다. 엔진·십신 계산·관계 선택·시각 미상·절기 기간 정책은 변경하지 않았다.

|합성 사례|흐름|상태|본문 글자 수|연간 일반 글자 수|사유|
|---|---|---|---:|---:|---|
|ordinary|year|ok|248|109|통과|
|ordinary|next_year|abstain|218|102|flow_checker_failed|
|ordinary|month|ok|111|—|통과|
|unknown_classified|year|abstain|—|—|upstream_unavailable_or_abstained|
|unknown_classified|next_year|abstain|—|—|upstream_unavailable_or_abstained|
|unknown_classified|month|abstain|—|—|upstream_unavailable_or_abstained|
|ipchun_before|year|ok|302|163|통과|
|ipchun_before|next_year|ok|252|113|통과|
|ipchun_before|month|ok|73|—|통과|
|lunar_1940|year|abstain|229|122|flow_checker_failed|
|lunar_1940|next_year|abstain|215|108|flow_checker_failed|
|lunar_1940|month|ok|59|—|통과|

### 남은 검사 충돌과 질문

1. ordinary / next_year: `year.summary.resource|power.text`의 **늘어나요**를 기존 질문 정규식 `[가-힣]+(?:나요|까요|습니까)`가 질문으로 오인한다. 일반 본문과 전체 본문 모두 questions_passed=false. 이는 문장 자체의 질문이 아니라 검사기 오탐이다. 이번에는 새 금지 패턴만 추가하며 기존 질문 판별은 변경하지 않았다.
2. lunar_1940 / year: 두 번째~다섯 번째 문장이 **돼요**로 끝난다. 세 문장 연속 동일 끝맺음 금지에 걸린다(시작 문장 2, 3).
3. lunar_1940 / next_year: 세 번째~다섯 번째 문장이 **돼요**로 끝난다(시작 문장 3). 문구 수정 또는 기존 끝맺음 규칙 변경 없이 표시할 수 없다.
4. 질문 목록: **질문 판별의 '늘어나요' 오탐을 별도 수정할지**, **끝맺음 충돌 두 조합은 카드 개정으로 해결할지** 결정이 필요하다. 카드 수정 금지와 기존 검사 규칙은 유지했다. 새 금지 패턴 때문에 흐름 본문이 차단된 건은 없다.

### 기존 카드 금지 패턴 충돌 목록

검사는 다섯 문자열의 정확한 부분 문자열 일치이며 띄어쓰기 변형이나 유사 어미로 범위를 넓히지 않았다. 공통 FORBIDDEN을 기본 validate와 모든 주제 검사기가 공유하므로 기본·기질·생활·빈자리·흐름에 모두 적용된다. 흐름 제목도 예외가 아니다.

|파일|JSON 경로|금지 패턴|해당 문장|
|---|---|---|---|
|cards/life-topic-cards-draft-v0.1.json (v0.1.3)|money.peer_link[2]|지기 쉬워요|다만 함께하는 사람이 많아질수록 내 몫이 흐려지기 쉬워요.|

- 기본 v0.3.3, 빈자리 v0.1.1, 기존 기질/주제 카드: 충돌 0건. 보존된 기본 v0.1/v0.2도 0건.
- 생활 카드의 위 조각은 **미수정**. 해당 문장을 선택하면 기존 fail-closed 동작대로 생활 주제를 보류한다. 현재 생활 골든 12건은 이 변형을 선택하지 않아 그대로 통과한다. 카드 모든 조합의 통과를 의미하지 않는다.
- 흐름 출력용 year/month 문구: 충돌 0건. style_rules[0..2]에 인용된 금지 예시는 출력 문장이 아니므로 충돌 목록에서 제외했다.
- 회귀검사 `StyleTests.test_card_scan_has_only_reported_existing_collision`으로 파일/경로/패턴 목록을 고정하고, `test_existing_life_card_collision_is_not_exempted_or_rewritten`으로 해당 조각을 면제하지 않음을 확인한다.

### v0.4.0 골든 전문·사용 조각·선택 관계

아래 abstain의 draft는 검토용이며 사용자 화면에는 표시하지 않는다. unknown_classified 세 건은 엔진 보류이므로 draft도 없다. 기존 합성 입력만 사용했다.

#### ordinary / year

- 상태: ok; 사유: 없음; 원래 엔진 사유: [].
- 갈래: power|output; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"1999-02-04T15:57:01.981650+09:00","end_exclusive":"2000-02-04T21:40:22.675138+09:00","start_date":"1999-02-04","end_date":"2000-02-04","solar_year":1999,"reference_date":"2000-01-01","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: `year.summary.power|output.headline`, `year.summary.power|output.text`, `year.topic.love.power`, `year.topic.money.power`, `year.topic.work.power`, `year.practice.power`.
- 검사: `{"passed":true,"character_count":248,"forbidden_matches":[],"term_count":0,"length_passed":true,"forbidden_passed":true,"terms_passed":true,"questions_passed":true,"no_hanja":true,"no_parentheses":true,"no_numeric_score":true,"daman_passed":true,"minute_time_passed":true,"connector_passed":true,"endings_passed":true,"repeated_endings":{},"consecutive_endings":[],"limitation":"Lexical/template checks, not personality truth or semantic safety proof","headings_passed":true,"flow_words_passed":true}`.

```text
### 올해 · 책임과 하고 싶은 말 사이

맡은 역할은 커지는데, 하고 싶은 말도 많아지는 해예요. 할 말은 하되, 상황에 맞게 다듬어서 말하는 게 좋아요.

**연애**
연애에서는 가볍게 만나기보다, 이 관계를 어떻게 이어 갈지 진지하게 고민하게 돼요.

**돈**
돈에서는 꼭 필요한 곳에 써야 하는 돈이 늘어날 수 있어요.

**일**
일에서는 팀을 이끌거나 책임자 역할을 맡게 될 수 있어요. 그만큼 내 결과를 지켜보는 사람도 많아져요.

**이렇게 해 보세요**
지금 맡은 일을 적어 보고, 그중 줄이거나 넘길 수 있는 것 하나를 골라 보세요.
```

#### ordinary / next_year

- 상태: abstain; 사유: flow_checker_failed; 원래 엔진 사유: [].
- 갈래: resource|power; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2000-02-04T21:40:22.675138+09:00","end_exclusive":"2001-02-04T03:28:49.641353+09:00","start_date":"2000-02-04","end_date":"2001-02-04","solar_year":2000,"reference_date":"2000-02-05","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root","requested_reference_date":"2000-01-01"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: `year.summary.resource|power.headline`, `year.summary.resource|power.text`, `year.topic.love.resource`, `year.topic.money.resource`, `year.topic.work.resource`, `year.practice.resource`.
- 검사: `{"passed":false,"character_count":218,"forbidden_matches":[],"term_count":0,"length_passed":true,"forbidden_passed":true,"terms_passed":true,"questions_passed":false,"no_hanja":true,"no_parentheses":true,"no_numeric_score":true,"daman_passed":true,"minute_time_passed":true,"connector_passed":true,"endings_passed":true,"repeated_endings":{},"consecutive_endings":[],"limitation":"Lexical/template checks, not personality truth or semantic safety proof","headings_passed":false,"flow_words_passed":true}`.

```text
### 내년 · 준비하며 책임을 맡는 해

배우고 준비하고 싶은 마음에, 맡은 일까지 늘어나요. 자격이나 실력을 갖추라는 말을 들을 수 있어요.

**연애**
연애에서는 설레는 사람보다 편하게 기댈 수 있는 사람이 더 그리워져요.

**돈**
돈에서는 버는 것보다 배우거나 나를 위해 쓰는 돈이 늘어요.

**일**
일에서는 새 기술이나 자격을 배우고 싶어져요. 준비하는 해로 삼아 보세요.

**이렇게 해 보세요**
배우고 싶던 것 하나를 골라, 이번 달 안에 첫 수업이나 첫 장을 시작해 보세요.
```

#### ordinary / month

- 상태: ok; 사유: 없음; 원래 엔진 사유: [].
- 갈래: wealth|peer; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"1999-12-07T22:47:27.620892+09:00","end_exclusive":"2000-01-06T10:00:40.881045+09:00","start_date":"1999-12-07","end_date":"2000-01-06","solar_year":1999,"reference_date":"2000-01-01","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `["love","money","work"]`; 이유: month_has_no_topic_cards.
- 선택 관계: `[{"kind":"clash_day_branch","positions":["day"]}]`.
- 사용 조각: `month.headline.wealth`, `month.opener.wealth`, `month.relations.clash_day_branch`, `year.practice.wealth`.
- 검사: `{"passed":true,"character_count":111,"forbidden_matches":[],"term_count":0,"length_passed":true,"forbidden_passed":true,"terms_passed":true,"questions_passed":true,"no_hanja":true,"no_parentheses":true,"no_numeric_score":true,"daman_passed":true,"minute_time_passed":true,"connector_passed":true,"endings_passed":true,"repeated_endings":{},"consecutive_endings":[],"limitation":"Lexical/template checks, not personality truth or semantic safety proof","headings_passed":true,"flow_words_passed":true}`.

```text
### 이번 달 · 돈 계산이 많은 달

이번 달은 돈 계산할 일이 눈앞에 많아지기 쉬운 달이에요. 일상의 리듬이 흔들려서 다시 맞춰야 할 때가 올 수 있어요.

**이렇게 해 보세요**
휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요.
```

#### unknown_classified / year

- 상태: abstain; 사유: upstream_unavailable_or_abstained; 원래 엔진 사유: ["natal_day_stem_candidates_differ"].
- 갈래: 없음; basis: 없음.
- 기간 메타데이터: `null`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: 없음.
- 검사: `null`.

```text
(엔진 보류: 표시 본문 및 검토 초안 없음)
```

#### unknown_classified / next_year

- 상태: abstain; 사유: upstream_unavailable_or_abstained; 원래 엔진 사유: ["natal_day_stem_candidates_differ"].
- 갈래: 없음; basis: 없음.
- 기간 메타데이터: `null`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: 없음.
- 검사: `null`.

```text
(엔진 보류: 표시 본문 및 검토 초안 없음)
```

#### unknown_classified / month

- 상태: abstain; 사유: upstream_unavailable_or_abstained; 원래 엔진 사유: ["natal_day_stem_candidates_differ"].
- 갈래: 없음; basis: 없음.
- 기간 메타데이터: `null`.
- 무시된 주제: `["love","money","work"]`; 이유: month_has_no_topic_cards.
- 선택 관계: `[]`.
- 사용 조각: 없음.
- 검사: `null`.

```text
(엔진 보류: 표시 본문 및 검토 초안 없음)
```

#### ipchun_before / year

- 상태: ok; 사유: 없음; 원래 엔진 사유: [].
- 갈래: power|peer; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2024-02-04T17:27:07.586468+09:00","end_exclusive":"2025-02-03T23:10:28.141027+09:00","start_date":"2024-02-04","end_date":"2025-02-03","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[{"kind":"clash_day_branch","positions":["day"]}]`.
- 사용 조각: `year.summary.power|peer.headline`, `year.summary.power|peer.text`, `year.relations.clash_day_branch`, `year.topic.love.power`, `year.topic.money.power`, `year.topic.work.power`, `year.practice.power`.
- 검사: `{"passed":true,"character_count":302,"forbidden_matches":[],"term_count":0,"length_passed":true,"forbidden_passed":true,"terms_passed":true,"questions_passed":true,"no_hanja":true,"no_parentheses":true,"no_numeric_score":true,"daman_passed":true,"minute_time_passed":true,"connector_passed":true,"endings_passed":true,"repeated_endings":{},"consecutive_endings":[],"limitation":"Lexical/template checks, not personality truth or semantic safety proof","headings_passed":true,"flow_words_passed":true}`.

```text
### 올해 · 책임 속에서 내 자리를 지키는 해

맡은 일과 책임은 무거워지는데, 내 방식도 지키고 싶어요. 역할과 내 뜻이 부딪칠 때 어디에 선을 그을지 고민하게 돼요.

**눈여겨볼 점**
- 익숙한 생활 방식을 바꿔야 할 때가 올 수 있어요. 일상의 리듬을 새로 짜게 되는 거죠.

**연애**
연애에서는 가볍게 만나기보다, 이 관계를 어떻게 이어 갈지 진지하게 고민하게 돼요.

**돈**
돈에서는 꼭 필요한 곳에 써야 하는 돈이 늘어날 수 있어요.

**일**
일에서는 팀을 이끌거나 책임자 역할을 맡게 될 수 있어요. 그만큼 내 결과를 지켜보는 사람도 많아져요.

**이렇게 해 보세요**
지금 맡은 일을 적어 보고, 그중 줄이거나 넘길 수 있는 것 하나를 골라 보세요.
```

#### ipchun_before / next_year

- 상태: ok; 사유: 없음; 원래 엔진 사유: [].
- 갈래: power|resource; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2025-02-03T23:10:28.141027+09:00","end_exclusive":"2026-02-04T05:02:07.996240+09:00","start_date":"2025-02-03","end_date":"2026-02-04","solar_year":2025,"reference_date":"2025-02-04","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root","requested_reference_date":"2024-06-15"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: `year.summary.power|resource.headline`, `year.summary.power|resource.text`, `year.topic.love.power`, `year.topic.money.power`, `year.topic.work.power`, `year.practice.power`.
- 검사: `{"passed":true,"character_count":252,"forbidden_matches":[],"term_count":0,"length_passed":true,"forbidden_passed":true,"terms_passed":true,"questions_passed":true,"no_hanja":true,"no_parentheses":true,"no_numeric_score":true,"daman_passed":true,"minute_time_passed":true,"connector_passed":true,"endings_passed":true,"repeated_endings":{},"consecutive_endings":[],"limitation":"Lexical/template checks, not personality truth or semantic safety proof","headings_passed":true,"flow_words_passed":true}`.

```text
### 내년 · 배우며 책임을 감당하는 해

맡은 일이 늘어나는 만큼, 그 일을 잘하려고 배우고 준비하게 돼요. 혼자 버티기보다 도움받을 곳을 찾아 두는 게 좋아요.

**연애**
연애에서는 가볍게 만나기보다, 이 관계를 어떻게 이어 갈지 진지하게 고민하게 돼요.

**돈**
돈에서는 꼭 필요한 곳에 써야 하는 돈이 늘어날 수 있어요.

**일**
일에서는 팀을 이끌거나 책임자 역할을 맡게 될 수 있어요. 그만큼 내 결과를 지켜보는 사람도 많아져요.

**이렇게 해 보세요**
지금 맡은 일을 적어 보고, 그중 줄이거나 넘길 수 있는 것 하나를 골라 보세요.
```

#### ipchun_before / month

- 상태: ok; 사유: 없음; 원래 엔진 사유: [].
- 갈래: output|resource; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2024-06-05T13:09:53.503477+09:00","end_exclusive":"2024-07-06T23:20:03.079549+09:00","start_date":"2024-06-05","end_date":"2024-07-06","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `["love","money","work"]`; 이유: month_has_no_topic_cards.
- 선택 관계: `[]`.
- 사용 조각: `month.headline.output`, `month.opener.output`, `year.practice.output`.
- 검사: `{"passed":true,"character_count":73,"forbidden_matches":[],"term_count":0,"length_passed":true,"forbidden_passed":true,"terms_passed":true,"questions_passed":true,"no_hanja":true,"no_parentheses":true,"no_numeric_score":true,"daman_passed":true,"minute_time_passed":true,"connector_passed":true,"endings_passed":true,"repeated_endings":{},"consecutive_endings":[],"limitation":"Lexical/template checks, not personality truth or semantic safety proof","headings_passed":true,"flow_words_passed":true}`.

```text
### 이번 달 · 말과 일이 많아지는 달

이번 달은 하고 싶은 말이나 일이 많아지는 달이에요.

**이렇게 해 보세요**
하고 싶은 일을 쭉 적어 보고, 그중 끝까지 해낼 것 하나에만 표시해 보세요.
```

#### lunar_1940 / year

- 상태: abstain; 사유: flow_checker_failed; 원래 엔진 사유: [].
- 갈래: wealth|resource; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2024-02-04T17:27:07.586468+09:00","end_exclusive":"2025-02-03T23:10:28.141027+09:00","start_date":"2024-02-04","end_date":"2025-02-03","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: `year.summary.wealth|resource.headline`, `year.summary.wealth|resource.text`, `year.topic.love.wealth`, `year.topic.money.wealth`, `year.topic.work.wealth`, `year.practice.wealth`.
- 검사: `{"passed":false,"character_count":229,"forbidden_matches":[],"term_count":0,"length_passed":true,"forbidden_passed":true,"terms_passed":true,"questions_passed":true,"no_hanja":true,"no_parentheses":true,"no_numeric_score":true,"daman_passed":true,"minute_time_passed":true,"connector_passed":true,"endings_passed":false,"repeated_endings":{},"consecutive_endings":[{"sentence_start1":2,"word":"돼요"},{"sentence_start1":3,"word":"돼요"}],"limitation":"Lexical/template checks, not personality truth or semantic safety proof","headings_passed":true,"flow_words_passed":true}`.

```text
### 올해 · 벌기와 채우기 사이에서 고민하는 해

현실적인 결과를 챙기고 싶은 마음과, 잠시 쉬며 배우고 싶은 마음이 함께 와요. 지금 벌 것인지, 나중을 위해 배울 것인지 고민하게 돼요.

**연애**
연애에서는 좋아하는 마음과 현실적인 조건을 함께 따져 보게 돼요.

**돈**
돈에서는 들어오고 나가는 돈을 자주 들여다보게 돼요.

**일**
일에서는 새로 벌이기보다, 해 둔 일을 마무리하고 결과를 챙기게 돼요.

**이렇게 해 보세요**
휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요.
```

#### lunar_1940 / next_year

- 상태: abstain; 사유: flow_checker_failed; 원래 엔진 사유: [].
- 갈래: wealth|power; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2025-02-03T23:10:28.141027+09:00","end_exclusive":"2026-02-04T05:02:07.996240+09:00","start_date":"2025-02-03","end_date":"2026-02-04","solar_year":2025,"reference_date":"2025-02-04","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root","requested_reference_date":"2024-06-15"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: `year.summary.wealth|power.headline`, `year.summary.wealth|power.text`, `year.topic.love.wealth`, `year.topic.money.wealth`, `year.topic.work.wealth`, `year.practice.wealth`.
- 검사: `{"passed":false,"character_count":215,"forbidden_matches":[],"term_count":0,"length_passed":true,"forbidden_passed":true,"terms_passed":true,"questions_passed":true,"no_hanja":true,"no_parentheses":true,"no_numeric_score":true,"daman_passed":true,"minute_time_passed":true,"connector_passed":true,"endings_passed":false,"repeated_endings":{},"consecutive_endings":[{"sentence_start1":3,"word":"돼요"}],"limitation":"Lexical/template checks, not personality truth or semantic safety proof","headings_passed":true,"flow_words_passed":true}`.

```text
### 내년 · 결과와 책임을 함께 챙기는 해

돈과 결과를 따지는 동시에, 마감과 규칙도 신경 써야 해요. 할 일도 늘고, 돈 관리에 쓰는 신경도 함께 늘어요.

**연애**
연애에서는 좋아하는 마음과 현실적인 조건을 함께 따져 보게 돼요.

**돈**
돈에서는 들어오고 나가는 돈을 자주 들여다보게 돼요.

**일**
일에서는 새로 벌이기보다, 해 둔 일을 마무리하고 결과를 챙기게 돼요.

**이렇게 해 보세요**
휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요.
```

#### lunar_1940 / month

- 상태: ok; 사유: 없음; 원래 엔진 사유: [].
- 갈래: peer|power; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2024-06-05T13:09:53.503477+09:00","end_exclusive":"2024-07-06T23:20:03.079549+09:00","start_date":"2024-06-05","end_date":"2024-07-06","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `["love","money","work"]`; 이유: month_has_no_topic_cards.
- 선택 관계: `[]`.
- 사용 조각: `month.headline.peer`, `month.opener.peer`, `year.practice.peer`.
- 검사: `{"passed":true,"character_count":59,"forbidden_matches":[],"term_count":0,"length_passed":true,"forbidden_passed":true,"terms_passed":true,"questions_passed":true,"no_hanja":true,"no_parentheses":true,"no_numeric_score":true,"daman_passed":true,"minute_time_passed":true,"connector_passed":true,"endings_passed":true,"repeated_endings":{},"consecutive_endings":[],"limitation":"Lexical/template checks, not personality truth or semantic safety proof","headings_passed":true,"flow_words_passed":true}`.

```text
### 이번 달 · 내 속도를 챙기는 달

이번 달은 내 속도를 챙기고 싶어지는 달이에요.

**이렇게 해 보세요**
달력에 내 일정만 있는 날을 한 달에 하루씩 정해 두세요.
```

### v0.4.0 검증 기록

- 신규 금지 패턴 테스트를 먼저 실행: 4개 테스트, 31개 하위 실패. `tests-v13-v040-red.log` 보존. 검사 추가 후 해당 실패 해소.
- 중간 단위 실행: 32개 테스트 중 29개 통과, 엔진 환경 변수 없는 실행에서 통합 3개 의도된 생략. `tests-v13-v040-unit-final.log`.
- 전체 테스트: **220건 통과, 생략 0건, 286.693초**. `tests-v13-v040-all.log`. 엔진 통합 3건 및 기존 모든 풀이 회귀 포함. 표시 9건 통과가 아니라 현재 6건 표시/6건 보류를 정확히 유지하는지 검사했다.
- 종료 해시 재확인: 승인 흐름 해시 및 기본·생활·빈자리·기질 카드 기존 해시 모두 일치. 엔진 Git 상태 무변경.
- 보관소 검사: 68개 사본, 12개 오류 기록, 204개 로컬 링크 검사 통과. 질문 오탐 E-014는 미해결 상태이며 이번 회귀 통과를 수정 완료로 올리지 않았다.
- 개인 입력 실행/저장 없음, push 없음. 엔진 원문 출처 및 운영 판정 승인 상태 변경 없음.


## v13 마무리 — 흐름 카드 v0.4.1 (2026-10-03)

받은 지시: 승인 해시 확인, 질문 판별을 문장 끝 물음표 기준으로 변경, '지기 쉬워요'만 금지 패턴에서 제외, 골든 12건 재생성 및 9건 표시 확인, 카드 무수정·테스트 후 로컬 커밋(push 없음).

### 적용 결과

- 카드 version 0.4.1 / SHA-256 `dd9d5ebf0d37f009ff41682f197cd9fa70fb02dad75b151f3d0e03c8550a7e1a` 일치. 사용자 수정 4문장 및 작성 규칙/변경 이력을 그대로 사용하며 카드 파일을 편집하지 않았다.
- 질문 판별: 어미 기반 정규식을 제거하고 `[?？](?=\\s|$)`만 사용한다. 물음표 뒤 공백·개행·문서 끝을 문장 끝으로 본다. 기존 전각 물음표 지원은 유지한다. '늘어나요/빛나요/만나요/끝나요'는 물음표 없으면 질문이 아니다. 물음표 없는 의문형 문장도 사용자 승인 정책에 따라 질문으로 추정하지 않는다.
- 기본 풀이의 승인된 질문 최대 한 개 규칙은 기존 물음표 개수 검사 그대로다. 주제의 질문 금지 규칙은 새 물음표 판별을 공유한다. 금지어·길이·끝맺음·숫자·용어 등 나머지 검사는 유지한다.
- 공통 FORBIDDEN에서 '지기 쉬워요'만 제외했다. '일이 생길 수', '필요해지', '자리에 설', '할 일이 생기기 쉬워' 네 패턴은 기본·기질·생활·빈자리·흐름 모두 유지한다.
- 생활 money.peer_link[2]: 파일/문구는 그대로이며 금지 패턴 충돌 해소. 해당 조각을 포함하는 합성 검사 본문이 통과한다. 출력용 카드 전수 스캔에서 남은 네 패턴 충돌 0건. 흐름 style_rules의 금지 예시 인용은 출력이 아니므로 제외한다.
- **골든 12건 중 표시 9건, 엔진 보류 3건, 검사 실패 0건.** 시각 미상 unknown_classified는 일간 후보가 달라 기존 엔진 보류를 유지한다. 엔진 보류를 표시로 승격하지 않았다.
- 과거 v0.3.1/v0.4.0 실패 보고와 해시 기대값은 보존한다. 현재 기대값은 `prototype/goldens-v13-flow-v041-hashes.json`이며 전문이 아닌 상태/해시만 저장했다. 새 전문은 이 절에만 기록한다.

|합성 사례|흐름|상태|본문 글자 수|연간 일반 글자 수|사유|
|---|---|---|---:|---:|---|
|ordinary|year|ok|238|109|통과|
|ordinary|next_year|ok|218|102|통과|
|ordinary|month|ok|111|—|통과|
|unknown_classified|year|abstain|—|—|upstream_unavailable_or_abstained|
|unknown_classified|next_year|abstain|—|—|upstream_unavailable_or_abstained|
|unknown_classified|month|abstain|—|—|upstream_unavailable_or_abstained|
|ipchun_before|year|ok|292|163|통과|
|ipchun_before|next_year|ok|242|113|통과|
|ipchun_before|month|ok|73|—|통과|
|lunar_1940|year|ok|224|122|통과|
|lunar_1940|next_year|ok|210|108|통과|
|lunar_1940|month|ok|59|—|통과|

### v0.4.1 골든 전문

모든 사례는 기존 합성 픽스처다. 개인 입력은 실행하거나 저장하지 않았다. 월간 주제 무시 정책과 기간 메타데이터 처리는 그대로다.

#### v0.4.1 ordinary / year

- 상태: ok; 사유: 없음; 엔진 사유: [].
- 갈래: power|output; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"1999-02-04T15:57:01.981650+09:00","end_exclusive":"2000-02-04T21:40:22.675138+09:00","start_date":"1999-02-04","end_date":"2000-02-04","solar_year":1999,"reference_date":"2000-01-01","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: `year.summary.power|output.headline`, `year.summary.power|output.text`, `year.topic.love.power`, `year.topic.money.power`, `year.topic.work.power`, `year.practice.power`.

```text
### 올해 · 책임과 하고 싶은 말 사이

맡은 역할은 커지는데, 하고 싶은 말도 많아지는 해예요. 할 말은 하되, 상황에 맞게 다듬어서 말하는 게 좋아요.

**연애**
연애에서는 가벼운 만남보다 오래 갈 수 있는 관계에 마음이 가요.

**돈**
돈에서는 꼭 필요한 곳에 써야 하는 돈이 늘어날 수 있어요.

**일**
일에서는 팀을 이끌거나 책임자 역할을 맡게 될 수 있어요. 그만큼 내 결과를 지켜보는 사람도 많아져요.

**이렇게 해 보세요**
지금 맡은 일을 적어 보고, 그중 줄이거나 넘길 수 있는 것 하나를 골라 보세요.
```

#### v0.4.1 ordinary / next_year

- 상태: ok; 사유: 없음; 엔진 사유: [].
- 갈래: resource|power; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2000-02-04T21:40:22.675138+09:00","end_exclusive":"2001-02-04T03:28:49.641353+09:00","start_date":"2000-02-04","end_date":"2001-02-04","solar_year":2000,"reference_date":"2000-02-05","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root","requested_reference_date":"2000-01-01"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: `year.summary.resource|power.headline`, `year.summary.resource|power.text`, `year.topic.love.resource`, `year.topic.money.resource`, `year.topic.work.resource`, `year.practice.resource`.

```text
### 내년 · 준비하며 책임을 맡는 해

배우고 준비하고 싶은 마음에, 맡은 일까지 늘어나요. 자격이나 실력을 갖추라는 말을 들을 수 있어요.

**연애**
연애에서는 설레는 사람보다 편하게 기댈 수 있는 사람이 더 그리워져요.

**돈**
돈에서는 버는 것보다 배우거나 나를 위해 쓰는 돈이 늘어요.

**일**
일에서는 새 기술이나 자격을 배우고 싶어져요. 준비하는 해로 삼아 보세요.

**이렇게 해 보세요**
배우고 싶던 것 하나를 골라, 이번 달 안에 첫 수업이나 첫 장을 시작해 보세요.
```

#### v0.4.1 ordinary / month

- 상태: ok; 사유: 없음; 엔진 사유: [].
- 갈래: wealth|peer; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"1999-12-07T22:47:27.620892+09:00","end_exclusive":"2000-01-06T10:00:40.881045+09:00","start_date":"1999-12-07","end_date":"2000-01-06","solar_year":1999,"reference_date":"2000-01-01","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `["love","money","work"]`; 이유: month_has_no_topic_cards.
- 선택 관계: `[{"kind":"clash_day_branch","positions":["day"]}]`.
- 사용 조각: `month.headline.wealth`, `month.opener.wealth`, `month.relations.clash_day_branch`, `year.practice.wealth`.

```text
### 이번 달 · 돈 계산이 많은 달

이번 달은 돈 계산할 일이 눈앞에 많아지기 쉬운 달이에요. 일상의 리듬이 흔들려서 다시 맞춰야 할 때가 올 수 있어요.

**이렇게 해 보세요**
휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요.
```

#### v0.4.1 unknown_classified / year

- 상태: abstain; 사유: upstream_unavailable_or_abstained; 엔진 사유: ["natal_day_stem_candidates_differ"].
- 갈래: 없음; basis: 없음.
- 기간 메타데이터: `null`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: 없음.

```text
(엔진 보류: 표시 본문 없음)
```

#### v0.4.1 unknown_classified / next_year

- 상태: abstain; 사유: upstream_unavailable_or_abstained; 엔진 사유: ["natal_day_stem_candidates_differ"].
- 갈래: 없음; basis: 없음.
- 기간 메타데이터: `null`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: 없음.

```text
(엔진 보류: 표시 본문 없음)
```

#### v0.4.1 unknown_classified / month

- 상태: abstain; 사유: upstream_unavailable_or_abstained; 엔진 사유: ["natal_day_stem_candidates_differ"].
- 갈래: 없음; basis: 없음.
- 기간 메타데이터: `null`.
- 무시된 주제: `["love","money","work"]`; 이유: month_has_no_topic_cards.
- 선택 관계: `[]`.
- 사용 조각: 없음.

```text
(엔진 보류: 표시 본문 없음)
```

#### v0.4.1 ipchun_before / year

- 상태: ok; 사유: 없음; 엔진 사유: [].
- 갈래: power|peer; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2024-02-04T17:27:07.586468+09:00","end_exclusive":"2025-02-03T23:10:28.141027+09:00","start_date":"2024-02-04","end_date":"2025-02-03","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[{"kind":"clash_day_branch","positions":["day"]}]`.
- 사용 조각: `year.summary.power|peer.headline`, `year.summary.power|peer.text`, `year.relations.clash_day_branch`, `year.topic.love.power`, `year.topic.money.power`, `year.topic.work.power`, `year.practice.power`.

```text
### 올해 · 책임 속에서 내 자리를 지키는 해

맡은 일과 책임은 무거워지는데, 내 방식도 지키고 싶어요. 역할과 내 뜻이 부딪칠 때 어디에 선을 그을지 고민하게 돼요.

**눈여겨볼 점**
- 익숙한 생활 방식을 바꿔야 할 때가 올 수 있어요. 일상의 리듬을 새로 짜게 되는 거죠.

**연애**
연애에서는 가벼운 만남보다 오래 갈 수 있는 관계에 마음이 가요.

**돈**
돈에서는 꼭 필요한 곳에 써야 하는 돈이 늘어날 수 있어요.

**일**
일에서는 팀을 이끌거나 책임자 역할을 맡게 될 수 있어요. 그만큼 내 결과를 지켜보는 사람도 많아져요.

**이렇게 해 보세요**
지금 맡은 일을 적어 보고, 그중 줄이거나 넘길 수 있는 것 하나를 골라 보세요.
```

#### v0.4.1 ipchun_before / next_year

- 상태: ok; 사유: 없음; 엔진 사유: [].
- 갈래: power|resource; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2025-02-03T23:10:28.141027+09:00","end_exclusive":"2026-02-04T05:02:07.996240+09:00","start_date":"2025-02-03","end_date":"2026-02-04","solar_year":2025,"reference_date":"2025-02-04","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root","requested_reference_date":"2024-06-15"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: `year.summary.power|resource.headline`, `year.summary.power|resource.text`, `year.topic.love.power`, `year.topic.money.power`, `year.topic.work.power`, `year.practice.power`.

```text
### 내년 · 배우며 책임을 감당하는 해

맡은 일이 늘어나는 만큼, 그 일을 잘하려고 배우고 준비하게 돼요. 혼자 버티기보다 도움받을 곳을 찾아 두는 게 좋아요.

**연애**
연애에서는 가벼운 만남보다 오래 갈 수 있는 관계에 마음이 가요.

**돈**
돈에서는 꼭 필요한 곳에 써야 하는 돈이 늘어날 수 있어요.

**일**
일에서는 팀을 이끌거나 책임자 역할을 맡게 될 수 있어요. 그만큼 내 결과를 지켜보는 사람도 많아져요.

**이렇게 해 보세요**
지금 맡은 일을 적어 보고, 그중 줄이거나 넘길 수 있는 것 하나를 골라 보세요.
```

#### v0.4.1 ipchun_before / month

- 상태: ok; 사유: 없음; 엔진 사유: [].
- 갈래: output|resource; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2024-06-05T13:09:53.503477+09:00","end_exclusive":"2024-07-06T23:20:03.079549+09:00","start_date":"2024-06-05","end_date":"2024-07-06","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `["love","money","work"]`; 이유: month_has_no_topic_cards.
- 선택 관계: `[]`.
- 사용 조각: `month.headline.output`, `month.opener.output`, `year.practice.output`.

```text
### 이번 달 · 말과 일이 많아지는 달

이번 달은 하고 싶은 말이나 일이 많아지는 달이에요.

**이렇게 해 보세요**
하고 싶은 일을 쭉 적어 보고, 그중 끝까지 해낼 것 하나에만 표시해 보세요.
```

#### v0.4.1 lunar_1940 / year

- 상태: ok; 사유: 없음; 엔진 사유: [].
- 갈래: wealth|resource; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2024-02-04T17:27:07.586468+09:00","end_exclusive":"2025-02-03T23:10:28.141027+09:00","start_date":"2024-02-04","end_date":"2025-02-03","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: `year.summary.wealth|resource.headline`, `year.summary.wealth|resource.text`, `year.topic.love.wealth`, `year.topic.money.wealth`, `year.topic.work.wealth`, `year.practice.wealth`.

```text
### 올해 · 벌기와 채우기 사이에서 고민하는 해

현실적인 결과를 챙기고 싶은 마음과, 잠시 쉬며 배우고 싶은 마음이 함께 와요. 지금 벌 것인지, 나중을 위해 배울 것인지 고민하게 돼요.

**연애**
연애에서도 마음만큼 현실적인 조건이 눈에 들어와요.

**돈**
돈에서는 들어오고 나가는 돈에 자꾸 눈이 가요.

**일**
일에서는 새로 벌이기보다, 해 둔 일을 마무리하고 결과를 챙기는 데 힘을 쏟아요.

**이렇게 해 보세요**
휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요.
```

#### v0.4.1 lunar_1940 / next_year

- 상태: ok; 사유: 없음; 엔진 사유: [].
- 갈래: wealth|power; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2025-02-03T23:10:28.141027+09:00","end_exclusive":"2026-02-04T05:02:07.996240+09:00","start_date":"2025-02-03","end_date":"2026-02-04","solar_year":2025,"reference_date":"2025-02-04","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root","requested_reference_date":"2024-06-15"}`.
- 무시된 주제: `[]`; 이유: 없음.
- 선택 관계: `[]`.
- 사용 조각: `year.summary.wealth|power.headline`, `year.summary.wealth|power.text`, `year.topic.love.wealth`, `year.topic.money.wealth`, `year.topic.work.wealth`, `year.practice.wealth`.

```text
### 내년 · 결과와 책임을 함께 챙기는 해

돈과 결과를 따지는 동시에, 마감과 규칙도 신경 써야 해요. 할 일도 늘고, 돈 관리에 쓰는 신경도 함께 늘어요.

**연애**
연애에서도 마음만큼 현실적인 조건이 눈에 들어와요.

**돈**
돈에서는 들어오고 나가는 돈에 자꾸 눈이 가요.

**일**
일에서는 새로 벌이기보다, 해 둔 일을 마무리하고 결과를 챙기는 데 힘을 쏟아요.

**이렇게 해 보세요**
휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요.
```

#### v0.4.1 lunar_1940 / month

- 상태: ok; 사유: 없음; 엔진 사유: [].
- 갈래: peer|power; basis: engine_stem_and_branch_main_ten_gods.
- 기간 메타데이터: `{"start":"2024-06-05T13:09:53.503477+09:00","end_exclusive":"2024-07-06T23:20:03.079549+09:00","start_date":"2024-06-05","end_date":"2024-07-06","solar_year":2024,"reference_date":"2024-06-15","boundary_source":"engine_solar_term_provider","time_mode":"observed","boundary_precision":"engine_numerical_root"}`.
- 무시된 주제: `["love","money","work"]`; 이유: month_has_no_topic_cards.
- 선택 관계: `[]`.
- 사용 조각: `month.headline.peer`, `month.opener.peer`, `year.practice.peer`.

```text
### 이번 달 · 내 속도를 챙기는 달

이번 달은 내 속도를 챙기고 싶어지는 달이에요.

**이렇게 해 보세요**
달력에 내 일정만 있는 날을 한 달에 하루씩 정해 두세요.
```

### v0.4.1 검증 및 미해결 항목

- 먼저 수정 정책에 맞춘 회귀 테스트 실행: 10개 테스트 중 14개 하위 실패. `tests-v13-v041-red.log` 보존. 질문 오탐과 생활 패턴 충돌을 재현한 후 코드를 수정했다.
- 중간 검사: 202개 중 193개 통과, 엔진 환경 변수 미설정으로 통합 9개 생략. `tests-v13-v041-unit.log`.
- 전체 검사: **224건 통과, 생략 0건, 287.752초**. `tests-v13-v041-all.log`. 실제 CLI·12건 골든 재현·절기 경계·기존 풀이 회귀를 포함한다. 골든은 9건 표시/엔진 보류 3건을 재확인했다.
- 보관소 검사 통과: 68개 사본, 12개 오류 기록, 211개 로컬 링크. E-014 수정 근거를 갱신하고 과거 실패는 보존했다. 엔진 Git 상태 무변경, 종료 카드 해시도 승인값과 일치.
- 기존 질문 어미로 차단하던 v08/v10/v11의 부정 예시를 '맞나요?'로 갱신했다. 새 회귀는 평서형/물음표 의문형/본문 중간 물음표/전각 물음표/모든 주제 검사기 전파를 함께 확인한다.
- 카드·엔진 직접 수정, 개인 입력 저장, push 없음. 새 UI 구현은 이번 요청에 포함하지 않았다.
- 현재 골든 실패 항목 없음. 이번 검사는 합성 사례의 결정적 재현과 표시 게이트 확인이며 모든 사주 조합의 통과나 미래 예측 정확도를 의미하지 않는다.


## 흐름 카드 v0.4.2 반영 (2026-10-03)

받은 지시: 카드 해시 확인, 지정 세 문장 변경 반영, 골든 해시 갱신, 9건 표시 유지 확인, 테스트 후 로컬 커밋(push 없음).

- version 0.4.2 / SHA-256 `34c35cf71d331608a9eb90026a891d626253484b0897711251d834234ae07e4e` 일치.
- v0.4.1 대비 출력 문구 변경은 `year.summary.resource|power.text`, `year.practice.resource`, `month.opener.wealth` 세 경로뿐이다. 그 밖에는 version/changelog 갱신만 확인했다.
- 사용자가 제공한 카드 바이트 그대로 반영했다. 조립·검사·엔진·질문 판별 정책은 변경하지 않았다.
- 기존 합성 입력으로 12건을 재생성했다. **9건 표시 / 엔진 보류 3건 / 검사 실패 0건**. 보류는 unknown_classified의 일간 후보 불일치이며 종전 그대로다.
- 새 기대값: `prototype/goldens-v13-flow-v042-hashes.json`. 과거 버전 파일은 보존했다. 본문 해시 변경은 ordinary/next_year, ordinary/month 두 건뿐이며 나머지 10건(보류 3건 포함)은 동일하다. 갈래·선택 관계·사용 조각 ID·기간 메타데이터는 12건 모두 v0.4.1과 동일하다.

|합성 사례|흐름|상태|본문 글자 수|v0.4.1 대비 본문|
|---|---|---|---:|---|
|ordinary|year|ok|238|동일|
|ordinary|next_year|ok|237|변경|
|ordinary|month|ok|102|변경|
|unknown_classified|year|abstain|—|동일|
|unknown_classified|next_year|abstain|—|동일|
|unknown_classified|month|abstain|—|동일|
|ipchun_before|year|ok|292|동일|
|ipchun_before|next_year|ok|242|동일|
|ipchun_before|month|ok|73|동일|
|lunar_1940|year|ok|224|동일|
|lunar_1940|next_year|ok|210|동일|
|lunar_1940|month|ok|59|동일|

### 변경된 골든 전문

변경된 두 건 전문만 아래에 기록한다. 나머지 일곱 표시 본문은 위 v0.4.1 절과 동일하고, 엔진 보류 세 건은 본문이 없다. 개인 입력이 아닌 기존 합성 사례만 사용했다.

#### v0.4.2 ordinary / next_year

- 갈래: resource|power; 선택 관계: `[]`.
- 사용 조각: `year.summary.resource|power.headline`, `year.summary.resource|power.text`, `year.topic.love.resource`, `year.topic.money.resource`, `year.topic.work.resource`, `year.practice.resource`.

```text
### 내년 · 준비하며 책임을 맡는 해

배우고 준비하고 싶은데, 맡은 일까지 늘어나요. 자격이나 실력을 갖추라는 말을 들을 수 있어요.

**연애**
연애에서는 설레는 사람보다 편하게 기댈 수 있는 사람이 더 그리워져요.

**돈**
돈에서는 버는 것보다 배우거나 나를 위해 쓰는 돈이 늘어요.

**일**
일에서는 새 기술이나 자격을 배우고 싶어져요. 준비하는 해로 삼아 보세요.

**이렇게 해 보세요**
배우고 싶던 것 하나를 골라 이번 달 안에 시작해 보세요. 책이면 첫 장을, 강의면 첫 수업을 들어 보는 걸로 충분해요.
```

#### v0.4.2 ordinary / month

- 갈래: wealth|peer; 선택 관계: `[{"kind":"clash_day_branch","positions":["day"]}]`.
- 사용 조각: `month.headline.wealth`, `month.opener.wealth`, `month.relations.clash_day_branch`, `year.practice.wealth`.

```text
### 이번 달 · 돈 계산이 많은 달

이번 달은 돈 계산할 일이 많은 달이에요. 일상의 리듬이 흔들려서 다시 맞춰야 할 때가 올 수 있어요.

**이렇게 해 보세요**
휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요.
```

### v0.4.2 검증

- 빠른 회귀: 36개 중 33개 통과, 엔진 환경 변수 없는 실행에서 통합 3개 생략. `tests-v13-v042-unit.log`.
- 전체 회귀: **224건 통과, 생략 0건, 285.674초**. `tests-v13-v042-all.log`. 실제 CLI·절기 경계·골든 12건 재현에서 표시 9건/엔진 보류 3건 유지 확인.
- 보관소 검사 통과: 68개 사본, 12개 오류 기록, 213개 로컬 링크. 종료 카드 해시 일치 및 엔진 Git 상태 무변경 확인.
- 새 오류/질문 없음. 이전 E-014 회귀 및 엔진 보류를 유지한다. 과거 실패 기록을 삭제하거나 독립 평가 정답으로 승격하지 않았다.
- 카드 직접 편집·엔진 수정·개인 입력 실행/저장·push 없음.
