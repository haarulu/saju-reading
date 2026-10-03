# reading-prototype v05 — prerequisite check, 2026-10-03

받은 지시 요약: 카드 v0.3.1의 새 조립·검사 규칙 적용과 골든 재생성, 엔진 이전 후 검증을 요청받았다.

## 카드 확인 — 구현 보류

현재 `../mystica-reading-contract-20260926/reading-cards-draft-v0.3.json`은 **0.3.0**이다.
SHA-256: `221e3741fa0351d03e0e9c9610ca8024e199ab7c64ed168378efddd2554d7c4e`.
v04 때의 해시와 같으며 `assembly.time_unknown_layout`, `ten_god.same_element_intro`가 없다.
작업공간에서 발견한 카드 파일은 v0.1/v0.2/v0.3뿐이다.
사용자가 작성한 v0.3.1을 임의로 대신 만들어 원본에 덮어쓰지 않았다. 파일 첨부/경로 확인을 요청했다.

끝맺음 정의 변경은 사용자 결정으로 승인됐지만, 정확한 일반 어절 목록과 새 레이아웃·2순위 note는
실제 카드에서 읽어야 하므로 새 카드 확인 전 로더·코드·계약·테스트를 수정하지 않았다.
v05 골든 전문·글자 수·checker 결과는 아직 생성하지 않았다. v04 결과를 v05 결과로 재사용하지 않는다.

## 독립 실행한 환경·엔진 검사

|검사|현재 결과|로그|
|---|---|---|
|START.cmd check, 제한 환경|런타임 5,172개·패키지·보관소 사본 68개·동결 52개 통과, Tcl 초기화 실패|engine-v05-start-check.log|
|동일 Tcl 초기화, 승인된 제한 밖 읽기 전용|Tkinter 8.6 / Tcl 8.6.12 성공, 창 조작 미검증|engine-v05-tcl-permission-check.log|
|엔진 전체 unittest|1,749건 통과, 722.192초, skip 없음, exit 0|engine-v05-unittest.log|
|audit_a_l.py|passed_with_explicit_release_blockers, exit 0|engine-v05-audit.log|
|동결 검사 별도 재실행|52개 통과, 역사 35개 유지, errors 없음, exit 0|engine-v05-freeze.log|

기존 오류 기록 `사주_연구보관소/02_오류와재발방지/실행환경_주의.md`와 같은
제한 환경 Tcl 접근 문제가 재현됐다. 동일 파일의 초기화가 제한 밖에서 성공했으므로
런타임 파일 누락으로 오진해 재설치하거나 파일·보안 설정을 바꾸지 않았다.
실제 별도 컴퓨터/사용자 화면 조작 성공을 확인한 것은 아니다.

검사는 portable-runtime/python.exe, -B -s -X utf8, 기존 start_saju.child_environment로 실행한다.
입력·출력·로그는 기존 합성 회귀 자료만 사용하며 로그 위치는 이 시제품 폴더다.
엔진 시작·종료 git status는 모두 변경 항목 없음. 사용자 전역 Git ignore 읽기 경고는 있었다.
감사에서 대운 상세 해석·외격·상신/용신 차단 3개는 그대로 유지됐다. 검증기 41개 전체는
이번 요청 항목이 아니므로 재실행하지 않았다. 전체 unittest → 감사 → 동결 순서로 실행했다.
ERFA의 역사 연도 경고와 과거 IERS 극운동 경고는 로그에 보존했다. 성공을 천문 오차 상한이나
풀이의 정확성으로 해석하지 않는다. 테스트 중 수집/출력 관련 메시지는 합성 회귀 출력이며 새 자료 수집 작업이 아니다.

```powershell
# 루트에서 실행. start_saju.child_environment를 사용해 고정 패키지/엔진 경로를 설정했다.
.\START.cmd check
# 엔진 루트에서 고정 Python으로 실행한 검사 인자:
python -B -s -X utf8 -m unittest discover -s tests
python -B -s -X utf8 scripts/audit_a_l.py
python -B -s -X utf8 scripts/validate_l_strength_research_dependency_lock.py
```

실제 사용한 Python은 루트의 `portable-runtime/python.exe`이며 PATH의 python을 호출하지 않았다.
끝나고 카드 버전·해시를 재확인했으며 여전히 위의 v0.3.0/같은 해시였다.

## 수정 범위와 다음 필요 자료

이번 생성물은 이 보고서와 환경/엔진 검증 로그뿐이다. 시제품 코드와 원본 카드는 수정하지 않았다.
LLM·키 읽기·외부 API·개인 입력 저장·엔진/보관소 수정·커밋·push 없음.
스킬의 실패 보존 절차를 사용하되 명시된 금지에 따라 보관소 기록은 수정하지 않는다.

다음에 필요한 것은 **v0.3.1 카드 원본 파일**이다. 정확한 파일이 확인되면 승인된 v05 범위를 이어갈 수 있다.
