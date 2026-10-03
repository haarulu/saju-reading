# v08: optional topic readings

Instruction: add three deterministic topic readings from the supplied pinned
card, without engine/card changes or personal-data persistence; test and commit
locally, no push. Date: 2026-10-03 (Asia/Seoul).

## Contract and implementation

Topic card version 0.1.0, SHA-256 verified before implementation:
`64f1968f7d5787f6a407959c8fa1a5de2c332feeb1e369453975e6fcda7bc176`.
The user-supplied card is included unchanged. Base v0.3.3 card and engine unchanged.

The current engine's `scripts/mvp_engine.py`, `Modules.facts`, exposes per-pillar
`ten_god` (visible stem) and `hidden_stems` (each hidden stem's ten god). It does
**not** expose a branch principal-qi ten-god field or a principal-qi marker. No
array position, external branch table or element count is substituted for it.

- Actual basis: `stems_only`, counting year/month/hour visible ten gods, excluding
  the day master. All facts must be active, production-eligible and reference the
  candidate's day stem. Missing/unapproved facts cause abstention, not zero counts.
- Maximum count wins. Month principal qi is unavailable, so ties use the supplied
  peer > output > wealth > power > resource order. Metadata states this limitation.
- Unknown-time candidate disagreements trigger recounting without hour. If the
  winners still differ, omit that topic. Known-time ambiguous candidates do not
  silently drop their hour. No birth time, strength or useful-god calculation changes.
- Opening uses the existing deterministic variant function across all candidates;
  text order is opening/light/shadow/practice, without rewriting card sentences.
- `--topic temperament relationship work` (or repeated `--topic`) appends requested
  sections after the base reading. Duplicates are removed in first-requested order.
  No topic fields reach `calculate_mvp`; one disclaimer is printed at the end.
- Each topic independently checks 100..250 characters, zero questions, the same
  forbidden/term/end-word rules and other basic lexical restrictions. No global
  800-character cap is imposed on base plus topics; the base retains its own cap.
- Failed/ambiguous topics are omitted without losing a valid base reading.
  Structured metadata includes family, basis, candidate counts/winners, hour
  exclusion, evidence pointers, card IDs, source hash and omission reasons.
- CLI remains stdout-only, with existing file-write/network guard and diagnostic
  suppression. Only synthetic fixtures were executed. No personal input/result
  was saved, no LLM was used, and no engine code was copied.

## Results: four synthetic fixtures by three topics

Counts include spaces and punctuation, exclude headings/disclaimer. All twelve
use `stems_only` and pass the checker. They are implementation regressions, not
independent validation of personality or prediction accuracy.

| Fixture | Family | Hour excluded | Temperament | Relationship | Work |
|---|---|---|---:|---:|---:|
| ordinary | resource / 인성 | no | 124 | 126 | 118 |
| unknown_classified | output / 식상 | yes, after candidate disagreement | 144 | 152 | 114 |
| ipchun_before | output / 식상 | no | 144 | 152 | 114 |
| lunar_1940 | peer / 비겁 | no | 136 | 155 | 137 |

Unknown-time and Ipchun select identical cards/opening and therefore have identical
topic text. This is expected for a five-family deterministic draft; no extra
personalization or unapproved wording is invented to hide the repetition.

### ordinary — temperament — resource — 124 characters

조금 더 깊이 들어가 볼게요. 이해하고 배울 때 마음이 차오르는 사람이에요. 한 가지를 깊이 생각해 보고 나서야 움직이죠. 생각이 길어지면, 시작이 한 박자씩 늦어져요. 고민 중인 일 하나를 오늘 아주 작게 시작해 보세요.

### ordinary — relationship — resource — 126 characters

사람 사이에서는 이런 결로 드러나기 쉬워요. 상대의 이야기를 끝까지 들어 주는 편이에요. 곁에 있으면 차분해지는 결이 있죠. 받는 데 익숙해지면, 내 마음을 먼저 꺼내는 게 어색해져요. 이번에는 내가 먼저 안부를 물어 보세요.

### ordinary — work — resource — 118 characters

일과 재능 쪽으로 보면요. 배우고 정리하고 가르치는 일에 재능이 있어요. 복잡한 걸 이해하기 쉽게 풀어내는 힘이 있죠. 완벽하게 알기 전에는 손을 대기 어려워해요. 어느 정도 준비됐다 싶을 때 한번 꺼내 보세요.

### unknown_classified — temperament — output — 144 characters

조금 더 깊이 들어가 볼게요. 안에 있는 걸 밖으로 꺼낼 때 살아나는 사람이에요. 말이든 손이든, 무언가를 만들어 낼 때 표정이 밝아지죠. 꺼낼 곳이 막히면 마음이 답답해지고, 생각이 한쪽으로 쏟아지기도 해요. 오늘 떠오른 생각 하나를 짧게라도 적어 두세요.

### unknown_classified — relationship — output — 152 characters

사람 사이에서는 이런 결로 드러나기 쉬워요. 마음을 표현하는 데 솔직한 편이에요. 재치 있는 말로 분위기를 풀어 주는 역할을 자주 맡죠. 생각이 바로 말이 되다 보니, 의도보다 날카롭게 닿을 때가 있어요. 중요한 대화 전에는 한 박자 쉬고, 첫마디를 고른 뒤 꺼내 보세요.

### unknown_classified — work — output — 114 characters

일과 재능 쪽으로 보면요. 만들고 기획하고 전하는 일에 재능이 있어요. 같은 것도 새롭게 보여 주는 감각이 있죠. 반복만 이어지는 일에서는 흥미가 빨리 식어요. 익숙한 일에 작은 변화 하나를 더해 보세요.

### ipchun_before — temperament — output — 144 characters

조금 더 깊이 들어가 볼게요. 안에 있는 걸 밖으로 꺼낼 때 살아나는 사람이에요. 말이든 손이든, 무언가를 만들어 낼 때 표정이 밝아지죠. 꺼낼 곳이 막히면 마음이 답답해지고, 생각이 한쪽으로 쏟아지기도 해요. 오늘 떠오른 생각 하나를 짧게라도 적어 두세요.

### ipchun_before — relationship — output — 152 characters

사람 사이에서는 이런 결로 드러나기 쉬워요. 마음을 표현하는 데 솔직한 편이에요. 재치 있는 말로 분위기를 풀어 주는 역할을 자주 맡죠. 생각이 바로 말이 되다 보니, 의도보다 날카롭게 닿을 때가 있어요. 중요한 대화 전에는 한 박자 쉬고, 첫마디를 고른 뒤 꺼내 보세요.

### ipchun_before — work — output — 114 characters

일과 재능 쪽으로 보면요. 만들고 기획하고 전하는 일에 재능이 있어요. 같은 것도 새롭게 보여 주는 감각이 있죠. 반복만 이어지는 일에서는 흥미가 빨리 식어요. 익숙한 일에 작은 변화 하나를 더해 보세요.

### lunar_1940 — temperament — peer — 136 characters

조금 더 깊이 들어가 볼게요. 내 힘으로 서야 마음이 놓이는 사람이에요. 남의 손을 빌리기보다 스스로 해내며 자신을 확인하죠. 그래서 도움이 필요할 때도 말을 꺼내기까지 오래 걸려요. 이번 주에 한 번, 작은 일이라도 먼저 도움을 청해 보세요.

### lunar_1940 — relationship — peer — 155 characters

사람 사이에서는 이런 결로 드러나기 쉬워요. 곁에 있는 사람과 어깨를 나란히 하는 관계가 편해요. 기대기보다 함께 걷는 사이를 좋아하죠. 의견이 부딪치면 쉽게 물러서지 않아서, 가까운 사이일수록 팽팽해지기도 해요. 다툼이 생기면 이기는 말보다 듣는 말을 하나 먼저 꺼내 보세요.

### lunar_1940 — work — peer — 137 characters

일과 재능 쪽으로 보면요. 스스로 판단하고 끌고 가는 일에서 힘이 나요. 맡겨 주면 끝까지 밀고 나가는 추진력이 있죠. 남이 정한 방식만 따라야 하는 자리에서는 금방 답답해져요. 맡은 일 가운데 내 방식으로 정할 수 있는 부분을 하나 찾아보세요.

### Shared disclaimer (shown once by CLI)

전통 명리 해석을 바탕으로 한 자기 성찰용 풀이이며 성격이나 미래를 증명하지 않습니다.

## Verification

- `tests-v08-red.log`: test module fails before topic implementation exists.
- `tests-v08-first.log`: caught a new question-detector false positive: standalone
  `나요` in the declarative `힘이 나요` was incorrectly treated as a question.
  The detector now requires a preceding Korean stem for that interrogative ending;
  question marks and forms such as `맞나요` remain rejected. Card text unchanged.
- `tests-v08-topics.log`: 19 unit tests passed after the targeted fix, including
  all 15 cards with both openings, tie rules, hidden-stem non-inference, unknown
  time retry/abstention, active-fact gates, engine immutability and CLI separation.
- `tests-v08-all.log`: full configured suite, including real-engine CLI runs of
  all four synthetic cases with all three topics and the existing v07 end-to-end
  cases. Exact output comparison includes unchanged base bodies and disclaimer.
- Full suite: 141 tests passed, zero skipped, in 124.712 seconds. All twelve
  topic goldens passed; all four real-engine CLI comparisons matched exactly.
- Both topic and base card SHA-256 values still match their pinned values.
  Engine working tree is clean. A targeted scan of the twelve changed/new files
  found no available API-key values, Anthropic key prefix or known personal
  birth-date markers. This is a targeted check, not a universal privacy proof.

Reproduce with `SAJU_ENGINE_PATH` set and the engine's pinned Python environment:

```powershell
python -B -s -X utf8 -m unittest discover -s prototype -p 'test_*.py' -v
python -B -s -X utf8 prototype/check_topic_goldens.py
```

Changed: `prototype/run_reading.py`, README. Added: supplied topic card, topics
module, dedicated tests, synthetic golden generator and twelve-result JSON, this
report and test logs. No engine, vault, base card or old golden changes. One local
commit only, no push. Identify it with `git log -1 --format=%H -- REPORT-v08.md`.
