# Maintainer guide

배포·수집기·출처 관리와 검증을 위한 문서입니다.

# Paper Season

연구자를 위한 학회 탐색, 투고 과정, 일정 비교 서비스입니다. GitHub Pages에서 동작하는 정적 페이지이며 공개 공식 페이지를 확인하는 Python 수집기를 포함합니다.

## 공개 페이지

[Paper Season 열기](https://openprojectarchive.github.io/PaperSeason/)

## 현재 구현

- ML / CV / NLP·LLM / 음성·오디오 / 로보틱스 / AI for Science / Neuroscience / AI 전반의 28종 학회와 NeurIPS 워크숍 5종. 연도별 35개 기록(NeurIPS, ICML은 2026/2027을 함께 수록).
- 가까운 일정 보드, 학회 찾기, 월간 달력, 월·날짜별로 묶은 90일 타임라인(7/30/90일 선택). 한국어·영어 전환을 지원합니다. 학회 개최는 주 경계에서만 나뉘는 연속 기간 막대.
- 유형 / 분야 / 검색 / 관심 학회 / 지난 일정 / 상태 필터와 목록 정렬.
- 정확한 날짜와 시간, KST / UTC / 공식 시간 전환. 시각 미공개 일정은 날짜로만 표시.
- `.ics` 캘린더 저장. 날짜만 공개된 일정은 종일 일정으로 저장.
- CFP부터 논문집 출판까지 23개 관리 단계. 기본 화면은 해당 학회에서 확인된 단계만 표시하며 미확인 단계는 선택해 볼 수 있습니다.
- 확인된 추가 자료, 리뷰, 토론, 채택 발표, 최종본 등도 달력에 표시.
- 공식 출처 링크, 수집 결과 및 마지막 실행 상태 공개.

학회 순위나 자동 적합도 추천을 제공하지 않습니다. 분야와 공식 일정을 비교해 투고 후보를 살펴보는 현재 버전입니다. COLT는 요청에 따라 제외했습니다.

## 내 연구와 투고 사이클

- 상단 `내 연구` 또는 `관심 학회·투고 관리`에서 학회·연도별 관심 항목을 설정합니다. 일정 보드의 관심 필터와 같은 저장값을 사용합니다.
- 논문 작업명과 목표 학회·연도를 선택해 투고 사이클을 만듭니다. 같은 학회에 제출하는 논문도 각각 관리할 수 있습니다.
- 준비 / 제출 / 리뷰·답변 / 채택·미채택 / 철회 / 발표·출판 상태는 직접 기록합니다. 마감이 지났다는 이유로 자동 완료하지 않습니다.
- 해당 에디션의 확인된 공식 날짜만 완료 체크 목록으로 표시합니다. 모든 학회의 모든 심사 단계가 수록된 것은 아니며, 다른 트랙·ARR 회차는 출처에서 확인해야 합니다.
- 개인 준비 목록, 연구 메모, 보관·보관 해제를 지원합니다.
- 개인 기록은 `localStorage`에만 저장하며 저장소나 서버로 전송하지 않습니다. 기기·브라우저·도메인 사이에는 자동 동기화하지 않습니다.
- JSON 백업 저장과 복원을 지원합니다. 복원은 기존 기록을 유지하며 동일 ID는 중복 추가하지 않습니다. 최대 200개 사이클, 사이클당 100개 개인 작업을 지원합니다.
- 공식 일정과 개인 상태를 분리해, 공식 마감이 변경돼도 메모와 체크 기록을 덮어쓰지 않습니다.

개인 기록 검증: `node --test scripts/test_personal.cjs` (5개), 날짜 수집 검증 15개와 함께 배포 시 실행합니다.

## 디자인

PRML 일정 대시보드의 정보 위계를 참고해 단계 배지, 공식 날짜, 큰 D-day를 한 행에 배치했습니다. 선택한 일정 옆에는 정확한 시각과 학회별 투고 과정이 연결됩니다. 은은한 다색 배경과 반투명 패널을 사용합니다. Korea AI Labs는 분야 분류만 참고했습니다.

## 로컬 미리보기

```powershell
python -m http.server 8765 --bind 127.0.0.1
```

http://127.0.0.1:8765 에서 확인합니다. `index.html` 직접 열기도 가능합니다. Google Fonts 연결이 없으면 시스템 글꼴을 사용합니다.

## GitHub Pages 배포와 자동 갱신 활성화

1. 이 폴더 안의 파일을 GitHub 저장소 최상위에 업로드합니다. 숨김 폴더 `.github`도 포함합니다.
2. 기본 브랜치를 `main`으로 설정합니다.
3. **Settings → Pages → Build and deployment → Source → GitHub Actions**를 선택합니다.
4. **Actions → Publish Paper Season → Run workflow**를 실행합니다.
5. **Settings → Actions → General → Workflow permissions**에서 저장소 데이터 커밋을 위한 쓰기 권한이 허용되어야 합니다. 조직 정책 / 브랜치 보호로 직접 push가 차단되면 워크플로가 실패하므로 저장소 정책에 맞는 PR 흐름으로 수정해야 합니다.

배포 후 `https://사용자명.github.io/저장소명/`에서 동작합니다. 이 저장소는 GitHub Actions로 배포합니다. 공개 주소: https://openprojectarchive.github.io/PaperSeason/

워크플로는 **6시간 간격 (UTC 00:17 / 06:17 / 12:17 / 18:17)**, 수동 실행, `main` push 시 실행됩니다. GitHub 스케줄은 정시 실행을 보장하지 않으며 비활성 저장소에서는 중단될 수 있습니다. 화면의 마지막 실행 시각으로 동작 상태를 확인할 수 있습니다.

동작 순서: 공식 사이트 수집 → 검증 → 변경 데이터 커밋 → 같은 워크플로에서 Pages 배포. 봇의 push가 다른 워크플로를 다시 트리거할 필요가 없습니다. 비공개 키나 유료 API는 사용하지 않습니다.

## 자동화 범위

### 날짜 자동 추출 지원: 17개 연도별 일정

- ICML 2026 / ICML 2027
- ICLR 2027
- NeurIPS 2026
- CVPR 2027
- AISTATS 2027
- INTERSPEECH / ICASSP / ICRA / MICCAI / EMBC / ISBI 2027
- NeurIPS 2026 워크숍: Brain & Body FM / Robot Learning / OPT / AI4Mat / Climate Change AI

공식 Dates 페이지의 메인 논문 표 또는 해당 공식 출처 전용 규칙으로 읽습니다. 지원 라벨이 있고 날짜가 하나로 해석되는 경우 갱신합니다. 현재 어댑터는 메인 표에 존재하는 단계만 수집하므로, 다른 저자 안내 페이지에 있는 날짜까지 자동 수집하지는 않습니다.

### 공식 페이지 변경 감시: 나머지 18개 기록

해당 URL의 공개 내용을 비교해 변경 여부를 기록합니다. 날짜를 자동으로 추출하거나 새 학회 에디션을 자동 생성하지 않습니다. 변경이 있으면 수집 상태에 ‘페이지 변경 · 확인 필요’로 표시됩니다. 이 학회까지 날짜 반영을 자동화하려면 출처별 추출 규칙을 추가해야 합니다.

### 발표와 마감 변경

새 공식 날짜를 추출하면 바로 갱신합니다. 연장·앞당김은 `data/changes.json`에 이전/새 날짜와 출처, 감지 시각을 기록하고 UI에서 표시합니다. 취소선으로 폐기한 날짜는 제외합니다. 같은 시각의 시간대 표현 변경은 연장으로 처리하지 않습니다. 새로운 학회 연도나 출처 URL 전환은 자동 발견하지 않습니다. 공식 발표가 다른 페이지로 이동하면 어댑터 수정이 필요합니다.

### 저널 통합

현재 저널 기록은 없습니다. 수시 투고 저널은 투고처 정보로, 공식 고정 마감이 있는 특집호·공모는 회차별 일정으로 추가하는 정책입니다. 수시 투고에는 임의의 마감을 생성하지 않습니다.

### 오류 처리

- TBA, 연도 없는 날짜, 모호한 기간은 추측해서 채우지 않습니다.
- 정확한 시각이 없는 발표 날짜를 자정 또는 AoE 마감으로 바꾸지 않습니다.
- 기존 자동 필드가 사라지면 `needs_review`를 기록하고 이전 값을 유지합니다.
- 네트워크 오류 / 구조 변경 시 해당 출처의 기존 값을 보존하고 실패 상태를 공개합니다.
- 스크립트와 nonce를 제외한 공개 텍스트를 비교해 무의미한 페이지 변경 감지를 줄입니다.
- 모든 일정과 변경 감지가 완전히 자동으로 해결되는 버전은 아닙니다. 어댑터 지원 범위 밖의 일정에는 추가 확인이 필요합니다.

## 워크숍

워크숍은 `kind: workshop`, `parent: NeurIPS`를 가진 독립적인 연도별 투고처입니다. 본 학회의 권장 제출일을 복사하지 않습니다. 각 워크숍의 자체 CFP에서 초록·논문·결과·최종본·개최일을 읽으며, 동일한 6시간 GitHub Actions 실행에서 갱신하고 연장 이력을 남깁니다. 본 학회/워크숍 필터, 관심 저장, 달력, 개인 사이클에 함께 연결됩니다.

수록 및 자동 추출 출처:

- Brain & Body FM: https://brainbodyfm-workshop.github.io/call-for-papers.html
- Robot Learning: https://www.robot-learning.ml/2026/submissions/
- OPT: https://opt-ml.org/index.html
- AI4Mat: https://sites.google.com/view/ai4mat/submissions 및 /schedule
- Climate Change AI: https://www.climatechange.ai/events/neurips2026

NeurIPS 공식 채택 목록: https://blog.neurips.cc/2026/08/10/announcing-the-neurips-2026-workshops/

2026년 등록 출처를 대상으로 하며, 새 워크숍이나 다음 연도 출처를 자동 생성하지 않습니다. 루트 사이트가 2027년으로 바뀌면 2026년 날짜를 덮어쓰지 않고 수집 확인 상태를 남깁니다. 취소선이 옛 날짜를 뜻하는 경우와 종료된 마감 전체를 취소선으로 표시하는 경우를 출처별로 구분합니다. AI4Mat 개최일은 불확정 CFP 문구 대신 확정 일정 페이지에서 읽습니다.

날짜/워크숍 테스트 22개와 개인 기록 테스트 5개를 배포 때 실행합니다.

## 소스 수정

`data/conferences.json`이 원본입니다. `conferences.js`는 생성 파일입니다.

각 학회: `id`, `name`, `year`, `field`, `location`, `source`, `events`, `milestones`.

`milestones`는 `abstract`, `paper`, `supplement`, `reviews`, `rebuttal_start`, `rebuttal_end`, `discussion_end`, `meta`, `commitment`, `notification`, `camera`, `registration`, `poster`, `conference` 등을 키로 사용합니다. 전체 키는 `data/stages.json`을 참고하세요.

- `at`: 시간대 오프셋이 있는 ISO 시각 (예: `2027-01-22T23:59:00-12:00`)
- `on`: 시각 없는 공식 날짜 (예: `2026-12-16`)
- `date` / `end` / `zone`: 개최일 범위와 IANA 현지 시간대
- `source` / `evidence` / `checked`: 공식 URL, 추출 근거, 확인일
- 값이 없으면 미발표 또는 미확인입니다. 확인되지 않은 단계를 자동으로 ‘해당 없음’으로 취급하지 않습니다.

수동 JSON 변경 후 브라우저용 파일 재생성:

```powershell
python scripts/sync_dates.py --offline
```

온라인 수집 및 검증:

```powershell
python scripts/sync_dates.py
python -m unittest discover -s scripts -p 'test_*.py'
```

특정 출처만 실행:

```powershell
python scripts/sync_dates.py --only iclr27,icml27
```

## 한계 및 자료 기준

자료 최초 확인: 2026-12-03. 마지막 자동 확인은 `data/sync-status.json`에 기록합니다. 각 출처에서 정확한 시간을 공지하지 않은 경우 초 단위 카운트다운을 제공하지 않습니다. D-day는 표시 시간대의 달력 날짜 차이이고 정확한 시간 차이는 타이머를 따릅니다. 개최 기간과 날짜만 공개된 심사 일정은 각 공식 달력 날짜를 표시합니다.

ECCV는 2026년 기록이며 ‘지난 일정 포함’으로 볼 수 있습니다. CNS*는 계산신경과학 학회로 Cognitive Neuroscience Society와 별개입니다. ACL 2027 제출일은 추가 공식 확인 대기 상태를 유지합니다. CCN의 8쪽 논문과 2쪽 초록 트랙을 구분합니다. 산업 트랙 / 워크숍 / 참가 지원 등 특수 단계는 현재 일부만 수록되거나 미확인입니다.

관심 학회는 현재 브라우저의 localStorage에 저장됩니다. 계정 동기화 / 알림 발송 / 새 에디션 자동 발견 기능은 포함하지 않습니다.


## Official workshop directories

`sync_catalog.py` refreshes accepted workshop names and links from NeurIPS, ICLR, ICML, CVPR, ACL 2026 and EACL 2027. These directories are distinct from the five workshops whose own CFP deadlines have dedicated adapters. No date or user progress is inherited by name similarity. Catalog identity includes parent conference, edition, official URL and title; all displayed items link to official directories or their listed workshop sites. A failed refresh retains the previous list and marks its status. Next-edition source URLs need validation before being added.

The optional personal paper tracker is collapsed by default. Saving a venue immediately builds an edition-specific preparation sequence from verified milestones, with paper/decision/camera-ready dates emphasized. Preparation hints are general guidance; they are not venue-specific mandatory rules.


## Conference / workshop page separation

`index.html` uses `data-page="conferences"`; `workshops.html` uses `data-page="workshops"`. App event generation, topic counts, calendar, timeline, process selector and saved-venue plans are built from the current page's scoped venue list. They never combine workshops into the default conference board. The workshop catalog loads only on `workshops.html`. Personal paper forms were removed from the interface; existing browser-stored paper records are not deleted or read into the UI. The main page retains the original board and shared design.
