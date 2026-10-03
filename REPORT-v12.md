# v12 — 생활 주제 카드 v0.1.1 반영

받은 지시: 승인 카드의 해시를 확인하고 결정적 변형 선택·문맥별 돈 문장을 적용한 뒤, 골든 12건을 v10과 비교하고 테스트 후 로컬 커밋한다. push하지 않는다.
실행 날짜: 2026-10-03.

## 승인값과 변경 범위

- 카드 version 0.1.1 / SHA-256 `46bab3c8b5203cc73ad076154b3e066380e7b51d7253e1f7696ed7e2e6a1ad2f` 일치.
- 사용자가 갱신한 카드 파일은 그대로 포함하며 이번 작업에서 바이트를 수정하지 않았다.
- 이전 카드 대비 차이는 승인된 배열 변형, output_link 두 형태와 규칙, peer_link_rule, day_branch.wealth 문장, 버전·변경 이력이다. 그 외 카드 변경 없음.
- 기본 풀이의 `reading.variant`를 재사용한다. 후보 전부에서 같은 정수 인덱스만 알려진 값으로 보고, 그 합을 배열 길이로 나눈 나머지를 선택한다. 불확실한 시각의 대표 후보를 임의로 고르지 않는다.
- 변형 조각에는 `variant_index`(0부터)를 기록한다. 카드 ID와 집계 basis는 유지한다.
- money.output_link는 실제 pattern 조각이 붙었을 때만 after_pattern, 아니면 first를 선택한다.
- money.peer_link 앞에 pattern과 output_link가 모두 없으면 맨 앞의 `다만 `만 제거한다. 이때 `text_rule=money.peer_link_rule`로 기록한다.
- 집계·조각 조건·시각 미상 공통 결과·강약 및 대운 게이트·검사 기준은 바꾸지 않았다. 엔진, 기본 풀이, 기질, 빈자리 및 기존 골든 파일은 수정하지 않았다.
- 개인 입력은 실행·저장하지 않았다. 합성 픽스처만 사용했으며 네트워크·LLM·push는 사용하지 않았다.

## v10 대비 바뀐 문장만

12건 중 5건의 본문이 바뀌었고 7건은 완전히 동일하다. 아래는 마침표 등 문장 종결 뒤 공백으로 나눈 문장에 SequenceMatcher(autojunk=False)를 적용한 차이다. 연속으로 바뀐 문장은 한 행에 묶었다.

| 사례 | 주제 | v10 | v12 |
|---|---|---|---|
| ordinary | love | 가까워질수록 현실적인 부분을 함께 챙기려 해요. 생활의 리듬이 맞는지가 마음만큼 중요하죠. 서운함을 바로 말하지 않고 쌓아 두다가, 엉뚱한 순간에 날이 서기도 해요. | 가까워질수록 생활의 리듬을 맞추는 데 마음을 써요. 현실이 맞아야 마음도 편해지죠. 작은 서운함도 마음속에서 여러 번 곱씹다가, 정작 말할 때는 생각보다 날카롭게 나오기도 해요. |
| unknown_classified | money | 솜씨나 아이디어를 돈과 연결하는 감각도 있어요. | 솜씨나 아이디어를 돈과 연결하는 감각이 있어요. |
| lunar_1940 | love | 서운함을 바로 말하지 않고 쌓아 두다가, 엉뚱한 순간에 날이 서기도 해요. | 작은 서운함도 마음속에서 여러 번 곱씹다가, 정작 말할 때는 생각보다 날카롭게 나오기도 해요. |
| lunar_1940 | money | 다만 사람이 얽히면 계산이 흐려져요. 가까운 사람의 부탁이나 "같이 해 보자"는 말 앞에서 지갑이 먼저 열리곤 하죠. | 다만 가까운 사이일수록 돈 이야기를 꺼내기 어려워해요. 정에 밀려 계산을 뒤로 미루다가 나중에 마음이 무거워지곤 하죠. |
| lunar_1940 | work | 동업이나 공동 작업은 처음엔 호흡이 잘 맞다가, 몫을 나누는 단계에서 생각이 갈리기 쉬운 구조예요. | 여럿이 함께하는 일에서는 누가 무엇을 맡는지 처음에 정해 두는 게 중요해요. 역할이 흐려지면 내 몫을 두고 마음이 상하기 쉬운 구조예요. |

## 문장 반복 비교

같은 주제의 골든 네 건 안에서 **완전히 같은 문장**이 몇 개의 결과에 등장하는지 센다. 한 결과 안의 중복은 한 번만 세며, 주제 간 중복은 합치지 않는다. 문장 분리 정규식은 `(?<=[.!?])\s+`이다.
- 반복 문장 종류: 두 결과 이상에 나타난 서로 다른 문장 수.
- 추가 반복 횟수: 각 문장의 등장 결과 수 n에 대해 max(n−1, 0)의 합.
- 겹친 결과 쌍: 각 반복 문장의 n×(n−1)/2 합. 세 결과가 공유하면 세 쌍이다.

| 주제 | 반복 문장 종류 v10→v12 | 추가 반복 횟수 v10→v12 | 겹친 결과 쌍 v10→v12 | 한 문장 최대 등장 v10→v12 |
|---|---:|---:|---:|---:|
| love | 2→2 | 3→2 | 4→2 | 3→2 |
| money | 8→7 | 10→7 | 12→7 | 3→2 |
| work | 6→6 | 8→7 | 10→8 | 3→3 |

추가 반복은 전체 21→16회, 겹친 결과 쌍은 26→17쌍이다. 승인된 세 조각(love.tension.punishment, money.peer_link, work.partnership)은 각각 같은 조각 최대 등장 수가 3→2건으로 줄었다. 결정적 선택이므로 모든 사람에게 서로 다른 문장을 보장하지 않는다.

남은 반복: 일·사업의 “새 일을 시작하기 전에 충분히 알아보고 배우는 편이라, 준비가 끝나면 흔들림이 적어요.”는 3건에 그대로 나온다. 이번 승인 범위에 변형이 없어 수정하지 않았다. 반복 감소는 이 합성 골든 네 건의 관찰이며 실제 사용자 전체나 풀이 정확도 개선 수치가 아니다.

## 새 골든 12건

전문·조각·근거·검사 결과는 [goldens-v12-life.json](prototype/goldens-v12-life.json)에 저장했다. 비교 기준 [goldens-v10-life.json](prototype/goldens-v10-life.json)은 그대로 보존했다.

| 사례 | 주제 | 글자 수(공백 포함) | 검사 | 선택 변형(0부터) |
|---|---|---:|---|---|
| ordinary | love | 207 | ok | love.tension.punishment=1 |
| ordinary | money | 152 | ok | 없음 |
| ordinary | work | 222 | ok | 없음 |
| unknown_classified | love | 103 | ok | 없음 |
| unknown_classified | money | 149 | ok | money.peer_link=0 |
| unknown_classified | work | 164 | ok | work.partnership=0 |
| ipchun_before | love | 213 | ok | love.tension.punishment=0 |
| ipchun_before | money | 226 | ok | money.peer_link=0 |
| ipchun_before | work | 230 | ok | work.partnership=0 |
| lunar_1940 | love | 178 | ok | love.tension.punishment=1 |
| lunar_1940 | money | 206 | ok | money.peer_link=1 |
| lunar_1940 | work | 246 | ok | work.partnership=1 |

## 재현 검사와 한계

1. 새 스키마를 읽도록 테스트에서만 승인 해시를 주입한 뒤 구 구현으로 검사: 8건 모두 문자열 결합 TypeError. [실패 로그](tests-v12-red.log)를 보존했다. 실제 제품 해시 검사는 우회하지 않는다.
2. 구현 후 새 테스트 구성 오류 두 곳 발견: 전체 픽스처 중 calculation이 없는 사례를 포함한 점, 관계 edge에서 from/to를 빠뜨린 점. [중간 로그](tests-v12-unit.log)를 보존하고 네 합성 골든과 완전한 관계 필드로 바로잡았다. 엔진 오류로 집계하지 않는다.
3. 수정 후 신규 8건 통과: [단위 검사 로그](tests-v12-unit-fixed.log). 모든 배열 인덱스·충 우선 선택·후보 순서·시각 미상 공통 인덱스·돈 첫 문장·접속어 예외를 검사한다.
4. 전체 테스트 **188건 통과, 생략 0건, 121.273초**: [전체 로그](tests-v12-all.log). 실제 엔진 CLI 네 사례, 기존 기본/기질/빈자리 골든, 쓰기 차단·입력 검증도 포함한다.

루트에서 실행:

```powershell
& ./portable-runtime/python.exe -B -s -X utf8 work/saju-reading/prototype/check_life_goldens.py > work/saju-reading/prototype/goldens-v12-life.json
$env:SAJU_ENGINE_PATH = (Resolve-Path 'restored-20260924/dhsm/work/saju-kr-engine-resume-20260915').Path
& ./portable-runtime/python.exe -B -s -X utf8 -m unittest discover -s work/saju-reading/prototype -p 'test_*.py' -v
```

지지 본기 전체 표의 원문 출처 미확인 상태, 강약·용신의 기존 제한, 시각 미상 빈자리의 축소 집계 범위는 그대로다. 새 연구 근거를 확보하거나 엔진의 운영 판정을 승격한 작업이 아니다.
