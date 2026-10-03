# v13 — 생활 카드 반영 및 흐름 풀이 사전 점검

받은 지시: [A] 생활 카드 v0.1.3 반영 후 별도 로컬 커밋, [B] 흐름 카드 v0.3.1의 올해·내년·이번 달 구현을 별도 커밋하며, 애매한 점은 구현 전에 질문한다.
날짜: 2026-10-03. **현재 [A] 완료, [B] 엔진 사전 점검 완료·월간 주제 규칙 답변 대기. v13 전체 완료 아님.**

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

## B — 엔진 사전 확인 (아직 구현하지 않음)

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
