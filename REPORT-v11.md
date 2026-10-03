# v11 — visible absences

Instruction: add the lack topic from the updated pinned card, preserve originals and engine, verify four synthetic examples, commit locally only.
Date: 2026-10-03. Prerequisites: v09 5d42721, v10 7bb20cb.

## Rules and scope

- Card version 0.1.1; SHA-256 6cd7121e2882d98953f7b3b980736ec47e6a6c0fe99073ab4c086ced93aeca26.
- Element counts are the engine's unweighted eight characters with exact method and nonnegative integer total checks. Missing elements: at most two in wood/fire/earth/metal/water order. Otherwise lowest count, same tie order.
- Family counts require stems_and_branch_main and complete usable facts. Missing branches/partial counts never become whole-chart absence claims. At most one missing family; otherwise smallest, peer/output/wealth/power/resource tie order.
- Unknown time retries each disagreeing part separately without the hour. Element retry subtracts the hour's two elements using existing reading-layer vocabularies; family retry excludes both hour stem and branch. No kernel or ten-god calculations added. Remaining disagreement omits that part; no element part means no symbol.
- One symbol follows the first selected element in the same declared priority. Updated missing/none_missing templates are selected separately; approved Korean particles resolved without modifying card text.
- No required/useful energy inference, health claims, questions, digits or fortune-effect claims. Existing word/endings rules retained. Budget 150..450 including spaces; no filler. Failed sections have empty body and structured reasons.
- The CLI now accepts temperament/love/money/work/lack, stdout only. The old topics/cards remain archived, engine and base flow unchanged. No personal example used or persisted. No LLM, network or push.

## Important scope limitation

For unknown_classified the approved retry uses **six visible characters** for elements
and **five ten-god entries** for families. This is not an assertion about every possible
complete eight-character chart. Each part and fragment records hour_excluded and basis.
The pinned prose itself does not spell out this reduced-count scope; consumers should
use the metadata when presenting it. No extra disclaimer sentence was invented in cards.

## Golden results

| Fixture | Characters | Checker | Hour excluded (element/family) |
|---|---:|---|---|
| ordinary | 370 | ok | false/false |
| unknown_classified | 269 | ok | true/true |
| ipchun_before | 254 | ok | false/false |
| lunar_1940 | 258 | ok | false/false |

### ordinary

새로 시작하는 기운, 나무가 비어 있어요. 계획은 많은데 첫발을 떼기까지 오래 걸리는 날이 있죠. 시작을 크게 잡지 말고, 오늘 할 수 있는 만큼으로 작게 쪼개 보세요. 머물고 버티는 기운, 흙이 비어 있어요. 관심이 이곳저곳으로 옮겨 다니고, 한자리에 오래 있으면 답답해지기도 하죠. 하루 중 같은 때에 같은 일을 하나 정해 두면 마음이 내려앉아요. 나를 앞세우는 기운이 적어요. 남에게 먼저 맞추다 보니, 정작 내 몫을 챙기는 걸 잊을 때가 있죠. 하루에 한 번, 내가 원하는 것부터 한 줄 적어 보세요. 전통에서 나무는 초록, 동쪽, 봄과 짝을 이뤄요. 그 색을 곁에 두는 건 운을 바꾸는 장치라기보다, 비어 있는 기운을 잊지 않게 해 주는 작은 표시예요.

Selections: element ["missing",["wood","earth"]]; family ["missing",["peer"]].
Fragments: `element.missing.wood.text`, `element.missing.wood.habit`, `element.missing.earth.text`, `element.missing.earth.habit`, `family.missing.peer.text`, `family.missing.peer.practice`, `symbol.template_missing`.

### unknown_classified

멈추고 돌아보는 기운, 물이 비어 있어요. 쉬지 않고 움직이다가 한참 뒤에야 지친 걸 알아차리는 편이죠. 하루를 마칠 때 오늘 있었던 일을 몇 줄로 적어 보세요. 틀과 마감을 지켜 주는 기운이 적어요. 자유로운 대신, 스스로 정한 약속이 쉽게 흐려지죠. 누군가와 마감을 하나 약속해 보세요. 혼자 정한 것보다 훨씬 잘 지켜져요. 전통에서 물은 남색, 북쪽, 겨울과 짝을 이뤄요. 그 색을 곁에 두는 건 운을 바꾸는 장치라기보다, 비어 있는 기운을 잊지 않게 해 주는 작은 표시예요.

Selections: element ["missing",["water"]]; family ["missing",["power"]].
Fragments: `element.missing.water.text`, `element.missing.water.habit`, `family.missing.power.text`, `family.missing.power.practice`, `symbol.template_missing`.

### ipchun_before

드러내고 표현하는 기운, 불이 비어 있어요. 속으로는 할 말이 많은데, 꺼내기 전에 한 번 더 삼키는 편이죠. 고맙다는 말이나 작은 칭찬부터 소리 내어 건네 보세요. 기대고 채우는 기운이 적어요. 혼자 알아서 하는 데 익숙해서, 도움을 받는 게 어색하죠. 배우거나 물어볼 사람을 한 명 정해 두세요. 전통에서 불은 붉은색, 남쪽, 여름과 짝을 이뤄요. 그 색을 곁에 두는 건 운을 바꾸는 장치라기보다, 비어 있는 기운을 잊지 않게 해 주는 작은 표시예요.

Selections: element ["missing",["fire"]]; family ["missing",["resource"]].
Fragments: `element.missing.fire.text`, `element.missing.fire.habit`, `family.missing.resource.text`, `family.missing.resource.practice`, `symbol.template_missing`.

### lunar_1940

멈추고 돌아보는 기운, 물이 비어 있어요. 쉬지 않고 움직이다가 한참 뒤에야 지친 걸 알아차리는 편이죠. 하루를 마칠 때 오늘 있었던 일을 몇 줄로 적어 보세요. 꺼내 보이는 기운이 적어요. 잘하는 게 있어도 드러내지 않아서, 다른 사람이 늦게 알아보곤 하죠. 해 놓은 일을 한 번은 누군가에게 보여 주세요. 전통에서 물은 남색, 북쪽, 겨울과 짝을 이뤄요. 그 색을 곁에 두는 건 운을 바꾸는 장치라기보다, 비어 있는 기운을 잊지 않게 해 주는 작은 표시예요.

Selections: element ["missing",["water"]]; family ["missing",["output"]].
Fragments: `element.missing.water.text`, `element.missing.water.habit`, `family.missing.output.text`, `family.missing.output.practice`, `symbol.template_missing`.

## Verification

tests-v11-red.log preserves the initial missing-module failure.
tests-v11-unit.log: first 10 tests pass.
tests-v11-unit-final.log: 16 tests pass, covering pin, ties, two absences/one symbol, none-missing correction, partial/stems-only family suppression, unknown-time retry/still ambiguous/known-time ambiguity, count integrity, evidence pointers, no input mutation, no filler and checker boundaries/prohibitions.
Full suite: **180 passed, zero skipped, 117.611 seconds**; see tests-v11-all.log.
Four real-engine CLI runs with all five topics matched their expected text exactly;
all old base-reading comparisons still passed. All four lack checkers passed.
All four card hashes were rechecked unchanged. Engine working tree is clean.
A targeted scan of 32 changed/new files since v08 found no available API-key
values, Anthropic key prefix or the two known personal birth-date markers.
This targeted scan is not a universal privacy guarantee.

Command: python -B -s -X utf8 -m unittest discover -s prototype -p 'test_*.py' -v with SAJU_ENGINE_PATH set.
Synthetic generator: python -B -s -X utf8 prototype/check_lack_goldens.py.
Added lack module/card/tests/generator/goldens/report/logs. Updated CLI menu, existing integration test and README only. No card wording or engine edits.
Locate local commit: git log -1 --format=%H -- REPORT-v11.md.
