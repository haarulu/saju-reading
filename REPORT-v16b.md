# v16b — 카드 문구 겹침 수정

## 시작 확인과 수정 범위

요청한 세 파일의 SHA-256을 구현 전에 확인했고 모두 일치했다. 카드 원문은 수정하지 않았다.

|카드|버전|SHA-256|
|---|---|---|
|life|0.2.1|9cec34009a2bd2ec50b26ff4cb7809aa06faef933d36b02b2a740bb1ebc0fdc2|
|flow|0.5.1|310a61044b7a2d4204027a8e8c9bb294d527a403fd0f7b709fd558f71f018b2c|
|report|0.3.3|ee983554d8cc5a3b68a3b016ac7f9e086e9bb06d235cd1e626a0d2bd676620bb|

- 각 changelog와 실제 JSON 차이를 대조했다. 출력 문장 변경은 love/work status_pair, year.topic.money.wealth, serious_relationship.check_alt뿐이다. version/changelog와 life assembly.status_rule의 문구 작성 설명이 함께 갱신됐으나 선택 계약은 그대로다.
- 런타임 변경은 `life_topics.py`, `flow_topics.py`, `report.py`의 **해시 상수 한 줄씩뿐**이다. 기존 파일을 이전 바이트에서 해당 핀만 치환한 결과와 대조했다.
- headline, 양쪽 상태 문장의 순서, 후보 불일치 시 생략, 650/900자 길이, 원문/alt 선택, KASI 경계, 대운 표, 원국/강약 보류 정책은 바꾸지 않았다.
- 입력 폼·API·CLI·HTML은 불변이다. 상태 질문·추정·저장, 새 문장 창작, 외부 호출, 설치, 개인 출생 입력은 없다.
- 엔진 HEAD `3012c1e65d2b6f1e372df205c9947fa084780fde`와 깨끗한 작업 트리를 유지했다.
- 프로젝트 `saju-evidence-loop` 및 E-018/E-019 지침에 따라 실패 로그와 합성 회귀의 한계를 보존했다.

## 새 골든과 허용 차이 검사

기존 골든 20개는 모두 바이트 단위로 그대로다. 아래 새 파일만 추가했다.

- `prototype/goldens-v16b-life.json`: 12건의 새 표시 본문·결과 전체 해시와 건별 변경 조각.
- `prototype/goldens-v16b-flow.json`: 12건의 새 본문 해시·상태와 건별 변경 조각.
- `prototype/goldens-v16b-previous-prose.json`: 이전 승인 핀 및 허용된 이전 문구만 담은 대조 자료. 이전 v16 커밋의 카드 바이트 해시 확인 후 추출했다. 검사는 네트워크나 Git 과거 이력 없이 재실행할 수 있다.

### 생활 풀이

새 status_pair를 이전 원문으로만 되돌리고 그 본문으로 검사 통계를 다시 산출한 뒤, 이전 source_hash로 대조하면 v16의 **전체 결과 SHA-256**이 같아야 한다. 본문 밖의 headline·근거·순서·변형 선택·보류 사유도 임의 변경을 허용하지 않는다. 추가로 v13의 기존 fragments 전체 불변 검사도 유지한다. 비허용 headline 변조를 넣는 부정 검사도 거절됨을 확인했다.

|사례/주제|실제로 바뀐 조각|
|---|---|
|ordinary/love|love.status_pair.wealth.0, .1|
|ordinary/work|work.status_pair.balanced.0|
|unknown_classified/love|love.status_pair.resource.0, .1|
|ipchun_before/love|love.status_pair.peer.0, .1|
|ipchun_before/work|work.status_pair.independent.0, .1|
|lunar_1940/love|love.status_pair.power.0|
|lunar_1940/work|work.status_pair.structure.0|

12건 중 위 7건만 본문이 달라졌다. 돈 4건과 unknown_classified/work는 본문이 같다. 일부 status_pair 두 번째 문장은 새 카드에서도 그대로이므로 바뀐 것으로 세지 않았다. 12건의 표시 상태는 모두 기존과 같은 ok다.

### 흐름

새 `year.topic.money.wealth`만 이전 문장으로 되돌리면 v16 골든 전체가 같아야 한다. 이어 기존 v16의 love/work 대조를 적용해 v15c/v0.4.2와의 누적 대조도 유지했다.

- 변경: lunar_1940/year, lunar_1940/next_year의 `year.topic.money.wealth` 각 한 조각.
- 나머지 10건: 본문·상태·해시 동일.
- 표시 9건/보류 3건 유지. 기존 골든의 기준일을 그대로 사용했으며 부록용 2026-10-03으로 갈아끼우지 않았다.

### 리포트

동일 합성 ordinary payload로 현재 문구와 이전 승인 문구를 각각 조립했다. 새 생활 status_pair 및 serious_relationship.check_alt만 이전 문구로 돌린 **전체 리포트 표시 문자열**이 이전과 같고, 항목 순서·표시/보류 상태도 같은지 검사했다.

- 2028년 관계 항목: 기존 check 그대로.
- 2029년 관계 항목: check_alt만 ‘관계에서 꼭 지키고 싶은 것 하나를 정해 두세요.’로 변경.
- 원문/alt 제목, why, shows/shows_alt와 선택 연도는 불변이다.
- **허용 밖 차이 0건**이다. 검사 완화나 선택 로직 수정으로 결과를 맞추지 않았다.

## 검사 결과

|단계|결과|로그|
|---|---|---|
|핀 갱신 전 실패|3건 모두 이전 해시 핀으로 오류|tests-v16b-red.log|
|핀 갱신 및 회귀|116건 통과, skip 0|tests-v16b-first.log|
|골든 재생|life 12건·flow 12건, 허용 밖 차이 0|tests-v16b-goldens.log|
|전체 suite|335건 통과, skip 0, 478.038초, exit 0|tests-v16b-full-final.log|
|무결성|카드 3종 일치, 기존 골든 20개 불변, 런타임 핀만 변경, 화면·입력·엔진 불변|tests-v16b-integrity.log|
|보관소 연결|CHECK OK 68 sources, MEMORY OK 14 records/249 links, IMPROVEMENTS OK|tests-v16b-archive.log|

실패 로그를 보존한다. 전체 suite 명령:

```powershell
$env:SAJU_ENGINE_PATH=(Resolve-Path '../../restored-20260924/dhsm/work/saju-kr-engine-resume-20260915').Path
& '../../portable-runtime/python.exe' -B -s -X utf8 prototype/run_tests.py
```

runner는 skip이 하나라도 있으면 실패한다. 이 검사는 풀이 저장소와 포함된 엔진 통합 검사이며, 미수정 엔진의 별도 운영 감사 전체를 새로 실행했다는 의미는 아니다.

## 보류·한계·커밋

- 미구현 보류 없음. 시각 미상 후보 불일치와 원국 보류 등 기존 정책은 유지한다. 합성 회귀 통과를 명리 예측 정확도나 독립 정답 검증으로 해석하지 않는다.
- 화면을 바꾸지 않았으며 기존 DOM/HTTP 검사는 전체 suite에 포함된다. 별도 픽셀·실기기 시각 검사는 하지 않았다.
- 카드 3종·핀·관련 검사·새 골든·로그·이 보고서를 한 로컬 커밋으로 남긴다. 기존 staged `REPORT-v14b.md`는 제외하고 보존한다. push하지 않는다.
- 근거 관리 지침에 따른 실행 기록은 저장소 밖 연구보관소의 로컬 자료다.
- 커밋 메시지: `Refresh approved wording pins and verify prose-only v16b deltas`. 실제 해시는 채팅과 `git log -1 -- REPORT-v16b.md`에서 확인한다.

## 부록 — 합성 ordinary

기존 ordinary 합성 입력을 기준일 2026-10-03으로 재계산했다. 실제 인물의 출생 입력이 아니다.

### 생활 풀이 · 연애

**한 줄로:** 말보다 챙김으로 마음을 보여 주는 사람이에요.

좋아하는 사람이 생기면 티를 크게 내기보다, 그 사람의 일정과 필요를 먼저 챙기는 쪽이에요. 가까워질수록 생활의 리듬을 맞추는 데 마음을 써요. 현실이 맞아야 마음도 편해지죠. 작은 서운함도 마음속에서 여러 번 곱씹다가, 정작 말할 때는 생각보다 날카롭게 나오기도 해요. 지금 지나는 10년은 표현이 깊어지는 시기라, 마음을 꺼내 말하는 연습이 관계의 온도를 바꾸는 결이에요. 만나는 사람이 있다면 돈 쓰는 방식을 한 번쯤 터놓고 이야기해 두면 좋아요. 혼자라면 설렘보다 함께 있을 때 편한지가 더 중요해요.

### 생활 풀이 · 일·사업

**한 줄로:** 역할이 분명할 때 편하게 움직이는 사람이에요.

새로 만들기보다 이미 있는 걸 다듬고 지켜 내는 데 강해요. 혼자 할 일과 함께 할 일의 경계가 분명할 때 가장 편하게 움직여요. 새 일을 시작하기 전에 충분히 알아보고 배우는 편이라, 준비가 끝나면 흔들림이 적어요. 시작하는 힘에 비해 마무리하고 관리하는 힘을 따로 챙겨야 하는 사람이죠. 지금 지나는 10년은 꺼내는 시기라, 만들고 보여 주는 일에 손이 많이 가는 결이에요. 회사에 다닌다면 협업할 때 내 몫을 글로 정리해 두면 평가받을 때 편해요. 내 일을 하거나 준비 중이라면 믿을 만한 사람 한 명과 역할을 나눠 보세요.

### 리포트 · 관계의 방향을 진지하게 생각하는 해

**2028년 · 배우며 책임을 감당하는 해**
그해 들어오는 기운이 약속과 책임을 뜻하는 기운이에요. 만나는 사람이 있다면 함께 살지, 어디까지 이어 갈지 같은 이야기가 자주 나올 수 있어요. 혼자라면 가볍게 만나기보다 오래 갈 사람인지부터 보게 돼요. 어떤 관계를 바라는지 내 기준을 먼저 적어 보세요.

**2029년 · 배운 걸 책임에 써 보는 해**
그해 들어오는 기운이 약속과 책임을 뜻하는 기운이에요. 만나는 사람이 있다면 이 관계를 오래 이어 갈 수 있을지 차분히 따져 보는 때가 와요. 혼자라면 나에게 맞는 사람이 어떤 사람인지 또렷해져요. 관계에서 꼭 지키고 싶은 것 하나를 정해 두세요.

전통 명리 해석을 바탕으로 한 자기 성찰용 풀이이며 성격이나 미래를 증명하지 않습니다.
