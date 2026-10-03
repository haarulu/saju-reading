# reading-prototype v06 — 2026-10-03

받은 지시 요약: 지정 카드 v0.3.2를 확인하고 관계 변형·합 연결어·마무리 우선순위를 적용한 뒤 골든 4건과 v05 반복 정도를 비교했다.

## 결과

- version **0.3.2**, 시작/종료 SHA-256 모두
  `954b4ab7e2edfd23dcf28c96cd692ba849016e709d8782bcd31126dcd75ffbeb` — 지정값 일치.
- 전체 시제품 unittest **97건 통과**(기존 81 + 신규 16), 0.678초. `tests-v06-final.log`.
- 골든 4건 checker 통과, 저장 출력과 새 재조립 결과·검사 결과 완전 일치.
- `check_endings` 및 `validate` 소스는 변경 전과 정확히 같다. 검사 완화 없음.
- 원본 카드/계약/규칙서, 엔진, 보관소 수정 없음. 엔진 검사는 재실행하지 않았다.
  엔진 git status는 시작·종료 모두 변경 항목 없음. 전역 Git ignore 읽기 권한 경고는 있었다.
- LLM 비활성, 환경변수 키 읽기·외부 호출·개인 입력 실행/저장·커밋·push·저장소 생성 없음.

|골든|v05 → v06 글자 수|checker|주요 변경|
|---|---:|---|---|
|일반|578 → 586|통과|형 카드 variants[1]|
|시각 미상|311 → 311|통과|본문 그대로, 13후보/두 일주 구간 유지|
|입춘 직전|532 → 523|통과|합 “그리고”, 오행 “또”, 중화신강 실천|
|역사|500 → 504|통과|형 카드 variants[1], 신약 실천|

Python len(body), 공백·줄바꿈 포함, 고지/메타데이터 제외. 일반 400~800, 시각 미상 300~800.
4건 모두 승인된 분량 제거가 필요 없었다. 초안 상태와 production_eligible=false 유지.

## 반복 비교 — 일부 감소, 제거 완료 아님

비교 대상은 동일한 네 합성 골든이다. 본문만 비교하고 고지·메타데이터는 제외했다.
문단은 빈 줄로 구분한다. 문장 경계의 공백을 구분자로 삼되 문장 글자·문장부호는 그대로 대조한다.
한 문단 안의 연속 일치만 세며 문단 경계를 넘겨 이어 붙이거나 의미가 비슷한 문장을 합치지 않는다.

|측정|v05|v06|
|---|---:|---:|
|3문장 이상 완전히 같은 문단 종류|1|1|
|그 문단의 등장 횟수|3|2|
|첫 등장 제외 중복 횟수|2|1|
|연속 3문장 이상 최대 일치 구간 종류|2|2|
|위 구간을 공유하는 서로 다른 골든 쌍|3|1|

- v05: 일반·입춘·역사의 긴장 문단이 동일했다.
- v06: 입춘은 variants[0], 일반·역사는 모두 variants[1]을 선택했다.
  따라서 일반·역사의 긴장 문단은 여전히 완전히 같다.
- 일반·역사의 “배운 걸 자기 것으로 익히는 힘도 있죠.”부터 이어지는 신약 설명까지
  세 문장도 그대로 공통이다. 이번 카드 범위에서 이 부분의 변형은 제공되지 않았다.
- 결정적 인덱스 합의 나머지가 같으면 같은 변형이 선택된다. 골든마다 달라 보이게 하려고
  선택식·후보 사실·카드 문구를 바꾸지 않았다. 문장 변형은 유일성이나 사용자별 차이를 보장하지 않는다.

자동 집계: `compare_goldens.py`, 상세 문장/골든 위치: `repetition-v05-v06.json`.

## 적용 내용

1. 관계 카드에 variants가 있으면 기존 `assembly.variant_rule`을 재사용한다.
   원래 관계 관찰/질문을 유지하고 제공된 필드만 선택 변형으로 대체한다.
   선택 변형 인덱스를 카드 ID에 남긴다. 변형이 없는 관계는 원래 필드를 유지한다.
2. 실제 관찰된 일간 포함 합 문장에 카드의 lead를 붙인다.
   같은 기질 문단에서 강약 설명 뒤에 오는 다음 오행 연결어는 connector_alt를 사용한다.
   합이 없으면 원래 connector다. 카드 문구는 변경하지 않았다.
3. 마무리는 사용 가능한 flow A 테마 → 원래 aggregate 이재승 강약의 실천 → default 순서다.
   강약의 status/method/verdict 근거 포인터를 유지한다. 강약 보류·다른 기준·카드 없음은 default.
   이어서 기존 closing_echo를 사용한다. 일주 미확정 모드에서는 마무리 이미지를 임의 선택하지 않는다.
4. 시각 미상 본문·안전 금지·질문 수·분량·끝 어절 검사는 유지했다.
   통과는 고정 카드 조립과 명시한 검사 결과이지 성격의 진실성·예측 정확도 검증이 아니다.

## 검증과 실패 보존

- 신규 11개 검사에서 구현 전 3개 실패를 확인: `tests-v06-red.log`.
- 구현 후 신규 11개 통과: `tests-v06-first.log`.
- 첫 전체 실행 95개 중 이전 버전/길이 기대값 4개 실패: `tests-v06-integration-first.log`.
  승인된 카드 버전과 실제 새 골든 길이로 기대값만 갱신했고 checker는 바꾸지 않았다.
- 변형 전체 선택/미확정 인덱스 제외, 우선순위·보류·다른 기준, 반복 집계, 시각 미상 본문 불변까지
  최종 **97개 통과**: `tests-v06-final.log`.
- 저장 골든 4건 재조립 및 출처 고정 해시 확인: `goldens-v06-verification.log`.
- 누적 지식 스킬의 전후 대조·실패 보존 원칙을 적용했다. 보관소 쓰기 금지에 따라 기록은 이 폴더에만 남겼다.
- v05 골든 보존 SHA-256:
  `f507fb84c2cbb680b129a4a1624495b92badf2025c3210f77c38a8f33fb3949f` — 시작/종료 동일.

재현 명령(이 폴더에서):

```powershell
& ../../portable-runtime/python.exe -B -s -X utf8 -m unittest discover -p 'test_*.py' -v
& ../../portable-runtime/python.exe -B -s -X utf8 check_goldens.py
& ../../portable-runtime/python.exe -B -s -X utf8 compare_goldens.py
```

## 변경 파일

기존 수정: `reading.py`, `unknown_reading.py`(출력 스키마 버전만),
`test_reading.py`, `test_v03.py`, `test_v04.py`, `test_v05.py`,
`VOICE-GUIDE.md`, `CARD-CONTRACT.md`, `llm-config.json`, `README.md`.

신규: `test_v06.py`, `compare_goldens.py`, `goldens-v06.json`,
`repetition-v05-v06.json`, `REPORT-v06.md`,
`tests-v06-red.log`, `tests-v06-first.log`, `tests-v06-integration-first.log`,
`tests-v06-final.log`, `goldens-v06-verification.log`.

## 골든 4건 전문

공통 고지: **전통 명리 해석을 바탕으로 한 자기 성찰용 풀이이며 성격이나 미래를 증명하지 않습니다.**

### 일반 출생 — 586자, checker 통과

볕이 무르익는 여름, 한낮에 태어났네요. 당신은 큰 강물이에요. 조용해 보여도 깊고, 멈춰 있는 것 같아도 늘 어딘가로 흐르고 있죠.

이 사주에는 쇠 기운이 강물 곁에 있어요. 독특한 눈으로 깊이 파고들어요. 논리로 설명하기 전에 감각으로 먼저 짚어보는 편이죠. 다만 생각이 깊어지면, 혼자만의 세계로 멀어질 때가 있어요. 그 기운은 이런 모습으로도 나타나요. 배운 걸 자기 것으로 익히는 힘도 있죠. 힘의 결로 보면, 혼자 밀어붙이기보다 곁의 흐름을 타고 멀리 가는 쪽이에요. 한꺼번에 많이 벌이면 쉽게 지치니, 쉬어 갈 자리를 미리 정해 두면 좋아요. 그리고 불 기운이 환해서, 표현하고 드러내는 힘이 커요. 불꽃이 크면 빨리 타오르는 만큼, 숨 고르는 시간도 필요해요.

한편 서로 날을 세우며 다듬는 자리가 하나 있어요. 작은 어긋남도 그냥 넘기지 못하고, 마음속으로 여러 번 되짚곤 해요. 그 꼼꼼함이 결국 나를 단단하게 다듬어 줘요.

지금 당신은 나를 세우는 일과 쌓아 가는 일이 함께 오는 10년을 지나고 있어요. 나를 단단히 세우는 시기예요.

남의 속도 말고 내 속도로 걷는 날을 하루 정해 보세요. 그게 다음 물길을 열어줘요.

사용 카드: `portrait.template`, `day_master.ren`, `ten_god.pian_yin`, `element_words.metal`, `ten_god.zheng_yin`, `strength_lee2019.sin_yak`, `element_balance.dominant_fire`, `relations.branch_punishment`, `relations.branch_punishment.variants.1`, `flow.themes.peer`, `flow.themes.wealth`, `closing.practice.peer`.

### 시각 미상 — 311자, checker 통과

태어난 시각에 따라 두 가지 결이 있어요.

땅이 막 풀리는 봄에 태어났네요.

오전 12시부터 12시 44분 무렵 사이에 태어났다면, 당신은 한낮의 해예요. 숨기지 않고 있는 그대로 환하게 비춰요. 곁에 있으면 따뜻해지죠.

오전 12시 44분 무렵부터 오후 11시 59분 사이에 태어났다면, 당신은 어두운 방을 밝히는 촛불이에요. 조용하지만 한 사람, 한 가지를 깊이 비춰요. 그 따뜻함이 오래 남죠.

힘의 결로 보면, 스스로를 믿고 앞으로 나아가는 힘이 커요. 남는 힘은 쏟을 곳을 정해 두면 좋아요.

태어난 시각을 알면 이 부분이 더 선명해져요.

사용 카드: `uncertainty.birth_time_candidates`, `portrait.season_atmos`, `portrait.template_candidate`, `day_master.bing`, `day_master.ding`, `strength_lee2019.sin_gang`, `uncertainty.birth_time_unknown`.

### 입춘 직전 — 523자, checker 통과

물이 깊이 가라앉는 겨울, 해 질 무렵에 태어났네요. 당신은 큰 산이에요. 서두르지 않고, 흔들리는 사람들의 중심을 잡아줘요. 기대면 든든하죠.

이 사주에는 물 기운이 산 곁에 있어요. 차곡차곡 쌓아 올리는 성실함이 있어요. 현실 감각이 밝아서 믿고 맡길 수 있죠. 다만 여러 번 따져 보다가, 기회를 한 박자 늦게 잡기도 해요. 나무 기운도 곁에 있어요. 맡은 일을 끝까지 책임지는 면도 있죠. 그리고 한번 마음을 준 일이나 사람에게는 쉽게 손을 놓지 못하는 결이 있어요. 힘의 결은 고르게 놓였지만 안쪽으로 살짝 기운 저울 같아요. 흔들리는 자리에서도 자기 속도를 지키죠. 또 흙 기운이 두터워서, 묵묵히 버티고 품어내는 힘이 커요. 한자리에 단단히 서 있다 보니, 방향을 바꾸는 데 시간이 걸려요.

한편 서로 날을 세우며 다듬는 자리가 하나 있어요. 그만큼 자신에게 엄격하고, 예민해지는 날이 있어요. 그래도 그 덕분에 스스로를 갈고닦는 힘이 생겨요.

다른 사람의 속도를 한 번 기다려 주세요. 그게 산을 더 든든하게 해요.

사용 카드: `portrait.template`, `day_master.wu`, `ten_god.zheng_cai`, `element_words.water`, `ten_god.zheng_guan`, `element_words.wood`, `relations.stem_combination_day_master`, `strength_lee2019.junghwa_sin_gang`, `element_balance.dominant_earth`, `relations.branch_punishment`, `relations.branch_punishment.variants.0`, `closing.practice_by_strength.junghwa_sin_gang`.

### 역사 구간·1940년 음력 — 504자, checker 통과

땅이 막 풀리는 봄, 한낮에 태어났네요. 당신은 빛을 머금은 작은 보석이에요. 섬세한 눈으로 아름다운 걸 알아봐요. 자기만의 기준이 분명하죠.

보석과 같은 결의 기운이 곁에 있어요. 한번 붙으면 끝까지 가는 승부의 불씨가 있어요. 사람을 모아 함께 밀고 나가는 힘도 크죠. 다만 승부에 마음이 쏠리면 힘을 한곳에 몰아 쓰기도 해요. 흙 기운도 곁에 있어요. 배운 걸 자기 것으로 익히는 힘도 있죠. 힘의 결로 보면, 혼자 밀어붙이기보다 곁의 흐름을 타고 멀리 가는 쪽이에요. 한꺼번에 많이 벌이면 쉽게 지치니, 쉬어 갈 자리를 미리 정해 두면 좋아요. 그리고 물 기운이 비어 있어서, 잠시 멈춰 돌아보는 시간이 흐름을 부드럽게 해 줘요.

한편 서로 날을 세우며 다듬는 자리가 하나 있어요. 작은 어긋남도 그냥 넘기지 못하고, 마음속으로 여러 번 되짚곤 해요. 그 꼼꼼함이 결국 나를 단단하게 다듬어 줘요.

오늘 하루 중 쉬어 갈 시간을 하나 먼저 정해 보세요. 그게 보석을 더 맑게 빛나게 해요.

사용 카드: `portrait.template`, `day_master.xin`, `ten_god.jie_cai`, `element_words.metal`, `ten_god.same_element_intro`, `ten_god.zheng_yin`, `element_words.earth`, `strength_lee2019.sin_yak`, `element_balance.missing_water`, `relations.branch_punishment`, `relations.branch_punishment.variants.1`, `closing.practice_by_strength.sin_yak`.
