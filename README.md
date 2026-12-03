# 💪 운동 허브 — 수현님 전용 운동 아카이브 · 월간 트래커

`downloads/workout-hub-web/index.html` **파일 하나**로 동작하는 운동 아카이브 PWA입니다.
유튜브·인스타·스레드 링크를 모아 두고, 앱 안에서 바로 보고, 누른 날은 달력에 자동으로 쌓입니다.
외부 라이브러리·CDN·빌드 없이 HTML 한 파일(약 285KB, 아이콘·매니페스트까지 data URL 로 내장)입니다.

- 파일: `index.html` (이거 하나만 올리면 끝)
- 아이콘: `icon-512.png` (index.html 안에도 들어 있음)
- 디자인: 토스 모던 미니멀 2안 — `#F2F4F6` 바탕, 순백 24px 카드, 블루 `#3182F6` · 에메랄드 `#00C471`, 큼직한 숫자 타이포

## 1. 쓰는 방법

| 곳 | 방법 |
| --- | --- |
| GitHub Pages | 저장소에 `index.html` 커밋 → Settings → Pages → main / root |
| Netlify | app.netlify.com 에 폴더째 드래그&드롭 |
| Neocities | 대시보드에 `index.html` 업로드 |

휴대폰에서 주소를 연 뒤 **홈 화면에 추가**하면 앱처럼(전체 화면) 열립니다.

- iPhone(Safari): 공유 → **홈 화면에 추가**
- Android(Chrome): ⋮ → **앱 설치** / 홈 화면에 추가

데이터는 그 기기의 `localStorage`(`workout-hub-v1`)에만 저장됩니다. 폰을 바꾸기 전에는 **설정 → 백업 → 내보내기**로 JSON을 받아 두세요.

## 2. 무엇이 들어 있나

### 모음 (아카이브)
- `+ 추가하기` → **URL + 제목 + 카테고리 + 핵심 동작 메모** 저장
- **2열 그리드 카드**: 16:9 썸네일 · 우상단 ☆ 즐겨찾기 · 제목 2줄 · 카테고리 태그 · `오늘 ✓` (한 화면에 6~8개)
- 카테고리 줄: `전체` `★ 즐겨찾기` `전체 보기 ▾` `⚙` — 카테고리가 많아도 한 줄로 접혀 있고, **전체 보기**를 누르면 아래로 전부 펼쳐집니다(고른 뒤에도 펼친 채 유지, 접으면 지금 고른 카테고리가 줄에 남음)
- **⚙ 카테고리 관리**: 이름 변경(+8색) · `≡` 끌어서 순서 변경 · 새 카테고리 추가 · 삭제(소속 운동은 `기타`로 이동). 정한 순서가 칩 줄에 그대로 반영되고, 기본 카테고리를 지워도 다시 살아나지 않습니다
- 제목·메모 검색
- **유튜브 링크**(`watch?v=`, `youtu.be/`, `shorts/`, `live/`, `embed/`)는 video ID를 자동으로 뽑아 썸네일을 보여주고,
  카드를 누르면 상세 모달에서 **YouTube 플레이어가 앱 안에서 바로 뜹니다.** (플레이어를 한 번 누르면 재생)
- **인스타 / 스레드 / 기타 링크**는 iframe 차단으로 깨진 화면이 나오지 않도록 **플랫폼 배지 + 정리된 메모 + `원본 링크 열기`** 카드로 표시
- 카드를 누르면 상세에서 **`오늘 했어요 ✓`**(한 번 더 누르면 그날 기록 취소)와 **`📅 날짜 기록`**(어제·그저께·직접 선택)
- 데모 시드: 아침 1억뷰 7분 순환운동(`qPemssElpLE` + 한국어판 `Tj0eKMD6f2Y`) 등 **샘플 운동 8개**

### 달력 (월간 리포트)
- **한 달 히트맵**: 운동한 날은 횟수에 따라 연한 파랑 → 진한 파랑, 쉰 날은 빈 회색 칸, 앞으로의 날은 더 옅게
- 상단 요약: **운동한 날 vs 쉰 날 수**, **달성률 % 프로그레스 바**, **최대 연속 일수(현재 연속 표시)**, **부위별 비율 누적 막대 + 범례**
- 날짜를 누르면 **그날 어떤 운동을 몇 시에 했는지** 바로 아래 카드에 표시되고, 거기서 기록 삭제도 가능

### 오늘
- 오늘 완료한 운동 목록(시간·부위)과 연속 일수, 원탭 취소
- 아직 안 한 운동 **빠른 체크** 목록

### 설정
- **JSON 백업**: 파일로 내보내기(클립보드 복사 겸함) / 파일·붙여넣기로 가져오기
- **Supabase 동기화(선택)**: URL·anon key·방 코드만 넣으면 다른 기기와 기록을 맞춤(15초 폴링)
- **데모 데이터로 되돌리기** / **전체 기록 지우기**

## 3. Supabase 동기화 (선택)

1. [supabase.com](https://supabase.com) 무료 프로젝트 생성
2. SQL Editor 에서 실행 (방 코드는 원하는 값으로)

```sql
create table if not exists public.workouts (
  id text primary key,
  data jsonb not null,
  updated_at timestamptz not null default now()
);
alter table public.workouts enable row level security;
drop policy if exists "workout_hub" on public.workouts;
create policy "workout_hub" on public.workouts
  for all using (id = 'suhyeon-workout') with check (id = 'suhyeon-workout');
```

3. Project Settings → API 의 **Project URL**·**anon public key** 를 앱 설정에 넣고 **연결하고 동기화**

- 바꾸면 0.9초 뒤 자동 업로드(`POST /rest/v1/workouts`, `resolution=merge-duplicates`)
- 15초마다 + 앱을 열 때 최신 내용 확인, `updated_at` 이 더 최신인 쪽을 사용
- ⚠️ anon key는 페이지 소스에 그대로 담깁니다. 가족만 아는 주소에 두고, 위 SQL처럼 방 코드 하나만 열어 두세요.

## 4. 검증한 것 (실제 Chrome, 390×844)

`tools/verify.py` — Playwright Chromium(Chrome 159 엔진)을 **390×844 · iPhone 흉내(mobile, touch, ko-KR, Asia/Seoul)** 로 띄워
실제 화면을 조작하며 **59개 항목 전부 통과**했습니다.

| 검증 | 결과 |
| --- | --- |
| 첫 화면 시드 5개 · 썸네일 로드 | 통과 |
| 부위 필터(상체 → 1개) · 검색(`순환` → 1개) | 통과 |
| 유튜브 **shorts URL** 추가 → video ID 파싱 | 통과 |
| 상세 모달 **YouTube iframe**(`embed/hJuO1AUqLUc`) · 원본↔한국어판 전환 | 통과 |
| 인스타 카드: iframe 없이 링크 카드 + `원본 링크 열기` | 통과 |
| `오늘 했어요` → 저장 → **달력 22일·달성률 79%·오늘 칸 컬러/1회·그날 목록** 반영 | 통과 |
| 쉰 날 칸 탭 → "기록이 없어요" | 통과 |
| 오늘 탭 완료 1개 · 연속 8일 · 빠른 체크 5개 | 통과 |
| **새로고침 후 유지**(카드 6개·오늘 완료) | 통과 |
| JSON 내보내기(파일 다운로드) · 복원 | 통과 |
| Supabase 연결(모의 서버) → 상태 표시 + 업로드 요청 | 통과 |
| 데모 초기화 · 운동 삭제(확인 시트) · 잘못된 URL 차단 · 유산소 빈 상태 | 통과 |
| 달력에서 기록 삭제(3개 → 2개) · 이번 달에서 다음 달 버튼 비활성 | 통과 |
| 전체 지우기 → 새로고침해도 데모가 되살아나지 않음 · 데모 복구 | 통과 |
| **콘솔 오류 0건 · 페이지 예외 0건** | 통과 |
| **가로 넘침 0px** (모음/달력/오늘/설정 + 360px 화면) | 통과 |

화면 캡처(`preview/`): `01-library.png` `02-calendar.png` `03-player.png` `04-linkcard.png` `05-today.png` `06-settings.png`
(+ `-full`, `02-calendar-day.png`, `07-narrow-360.png`)

> 실행: `LD_LIBRARY_PATH=/workspace/.pwlibs/libs python3 tools/verify.py`
> (이 환경에는 Chrome 실행에 필요한 라이브러리가 없어 `tools/setup_browser_libs.py` 로 Debian 패키지를 풀어 `~/.pwlibs` 에 모았습니다.)

## 5. 설계 메모

- **자동재생 대신 "한 번 누르면 재생"**: `autoplay=1` 은 iOS 사파리가 막고(소리 있는 자동재생 차단), 유튜브가 자동화 브라우저로 판단하면
  "봇이 아님을 확인하세요" 화면을 띄웁니다. 그래서 모달에는 플레이어를 바로 띄우고 한 번 탭에 재생되도록 했습니다.
  `autoplay=1` 로 되돌리려면 `openDetail` 의 iframe 주소에 파라미터만 붙이면 됩니다.
- **인스타·스레드**: 플랫폼이 iframe 삽입을 막기 때문에 깨진 플레이어 대신 링크 카드로 정리했습니다.
- **오프라인**: 파일 하나라 한 번 열면 앱은 뜨지만, 완전 오프라인 캐시는 서비스 워커가 필요합니다(단일 파일 배포라 미포함).
  유튜브 재생·썸네일은 어차피 인터넷이 필요합니다.

## 6. 파일

```
downloads/workout-hub-web/
├── index.html          ← 올릴 파일 (아이콘·매니페스트 내장)
├── icon-512.png        ← 앱 아이콘 원본
├── preview/            ← 390×844 화면 캡처
└── tools/
    ├── verify.py           ← Chrome 실제 조작 검증 + 캡처 (54항목)
    ├── verify-report.json  ← 검증 결과 원본
    ├── make_icon.py        ← 아이콘 생성
    ├── embed_assets.py     ← 아이콘·manifest data URL 주입
    └── setup_browser_libs.py ← 이 환경의 Chrome 실행 라이브러리 준비
```
