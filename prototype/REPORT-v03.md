# reading-prototype v03 보고

2026-10-03. 받은 지시: 시작 환경 확인, v0.2 카드 연결, 오행 개수 카드·민간 시각 구간·마무리 개선 후 검사.

## 시작 전 확인

|항목|결과|
|---|---|
|엔진 git status|main, 작업 트리 깨끗함|
|미push 커밋|로컬 origin/main 추적 참조 기준 0개. 네트워크 fetch 없이 확인했으므로 원격 실시간 상태 보장은 아님|
|vendor/ephemeris/de442s.bsp|존재함. 이번에는 무결성 해시 검사를 다시 하지 않음|
|KASI_SERVICE_KEY|현재 프로세스 환경에 존재. 값 출력·저장하지 않음|
|ANTHROPIC_API_KEY|현재 프로세스 환경에 없음. LLM 단계 건너뜀|

## 구현

1. 카드 로더를 `../mystica-reading-contract-20260926/reading-cards-draft-v0.2.json`으로 전환했다.
   SHA-256: `032416ac878343a98fd18da7e7a7ade5ecb6a9e846287b4abbd4b0c000ee85d8`.
   원본 문구·draft 상태는 그대로이며 v0.1 파일도 보존한다.
2. 기질 끝에 element_balance 최대 한 장. 비가중 8글자 개수가 완전한지 검사하고
   dominant → missing → balanced 순서를 적용한다. light와 존재하는 shadow를 사용한다.
   missing의 첫 번째는 원본 카드 순서 목·화·토·금·수다. dominant가 여러 개인 경우는
   원문 selection이 정의하지 않아 해당 카드만 보류한다. 후보별 카드가 다를 때도 보류한다.
   건강·체질 금지 검사 및 부모 보류 차단을 유지한다. 강약·용신·세력 값으로 전용하지 않는다.
3. 시각 미상은 카드의 opening/candidate_label로 표시한다. 포함 끝점을 복원해 마이크로초까지
   그대로 표시하고, 떨어진 구간을 사이 공백까지 이어 붙이지 않는다. 퍼센트 계산/출력 필드는 제거했다.
4. “그 곁에서는,”을 제거했다. 마무리는 작은 실천 한 개와 첫 이미지 회수의 두 문장 고정 틀이다.
   실천은 명시적 editorial_suggestion이며 계산 사실·효과 보장이 아니다.
5. 일반·후보 모두 400~800자다. 추가 element_balance의 문장 수만큼 기질 상한을 확장했다.
   원래 3~4문장에 새 카드를 더한 것임을 시제품 계약·말투 적용본에 명시했다.

## 재생성 골든과 검사

기존 엔진의 합성 골든 expected JSON을 읽어 풀이를 재생성했다. 엔진 천문 계산을 새로 실행하거나
엔진 골든 파일을 다시 쓰지 않았다. `goldens-v03.json`에 새 풀이 전문·카드·포인터·검사 결과가 있다.

|골든|v02|v03 글자 수|element_balance|checker|
|---|---:|---:|---|---|
|ordinary|404|494|dominant_fire|통과|
|unknown_classified|460|453|복수 dominant 후보가 있어 선택 미정, 보류|통과|
|ipchun_before|356|471|dominant_earth|통과|
|lunar_1940|340|430|missing_water|통과|

```powershell
& .\portable-runtime\python.exe -B -X utf8 -m unittest discover -s work\reading-prototype -p test_*.py
& .\portable-runtime\python.exe -B -X utf8 work\reading-prototype\check_goldens.py
```

전용 **49건 통과**. 새 테스트 12건, 기존 퍼센트/길이 기대값은 새 계약에 맞게 수정했다.
부정 검사: 두 dominant, 누락 개수, 가중 세력 방식, 부모 보류, 시간 구간 공백, 구간 변조,
건강/체질 문장, 후보 불일치, 최대 한 장·기질 끝 배치. 실제 실패 기록을 보존했다.

- `tests-v03-red.log`: 구현 전 새 검사 4건 실패.
- `tests-v03-first.log`: 새 6건 최초 통과.
- `tests-v03-regression-first.log`: 이전 버전 기대값 6건 실패.
- `tests-v03-final.log`: 갱신 후 49건 통과.

엔진 전체 unittest/감사/동결 검사는 재실행하지 않았다. 엔진은 수정하지 않았다.
카드 해시 고정·실패 기록·합성 평가 구분은 saju-evidence-loop 절차를 따랐다.
기존 보관소 수정 금지 범위를 유지해 작업 기록은 이 폴더에만 남긴다.

## LLM 및 남은 제한

Anthropic 키가 없어 지시 6은 건너뛰었다. 외부 API 호출은 0회이고 LLM 생성 결과는 없다.
문장별 카드 정렬, 용어 whitelist, LLM-judge, 1회 재시도/fallback은 아직 구현·검증하지 않았다.
현재 checker는 고정 조립 일치·어휘·분량·출처 포인터를 검사할 뿐, 자유로운 LLM 문장이나
명리 해석의 진실성/예측 정확성을 인증하지 않는다. 새 키가 생겼다고 이 버전이 자동 호출하지 않는다.

개인 출생 입력·결과는 실행하거나 파일로 저장하지 않았다. 엔진/보관소/원본 카드 변경,
Git 커밋·push는 하지 않았다. 다중 dominant 우선순위는 추가 사용자 결정 전까지 보류한다.

변경: reading.py, unknown_reading.py, check_goldens.py, test_reading.py, test_v02.py,
test_v03.py(신규), README.md, 시제품 VOICE-GUIDE.md/CARD-CONTRACT.md, 이 보고 및 새 합성 출력/로그.
