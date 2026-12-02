# 아침 순환운동 · 30초 13동작 타이머 (v12)

**13가지 순환운동**을 동작당 **30초씩** 자동으로 넘겨주는 모바일 PWA입니다.
이제 **13동작 중에서 골라 순서를 바꾼 루틴**을 만들고, **동작 시간·휴식 시간**까지 직접 정할 수 있습니다.
외부 라이브러리 없이 **단일 `index.html` + MP3 10곡 + 정적 일러스트 13장**으로 동작합니다.

- 라이브: https://sheun149.github.io/workout_hub/timer/
- v11(11동작 · 음악 10곡)에서 **v12**로 올렸습니다.
  - 새 일러스트 3종 — **굿모닝 힌지 + 스쿼트**, **사이드 투 푸시**, **킥(손끝-발끝 터치)**
  - **13동작** 기본 배열 (10번 굿모닝 힌지+스쿼트 · 11번 사이드 투 푸시 · 12번 킥 · 13번 커시)
  - **루틴 구성** — 동작별 켜기/끄기 체크 + `≡` 드래그로 순서 변경 + 기본 순서 리셋 + 적용
  - **시간 설정** — 동작 5~300초, 휴식 0~120초 (`− [숫자] +`, 키보드 직접 입력)
  - 루틴과 시간은 `localStorage`(`lymph-timer.v1`)에 저장 → 새로고침해도 그대로

```
timer/
├── index.html            앱 전체(마크업·스타일·로직 내장)
├── manifest.json         PWA 매니페스트 (13동작 · 3C 아이콘)
├── sw.js                 오프라인 캐시 서비스 워커 (lymph-timer-v12)
├── audio/                실제 음원 MP3 10곡 + 알림음 3종 + 무음
├── icon-192.png · icon-512.png · apple-touch-icon.png · icon-maskable-512.png   ← 3C 아이콘
├── images/               동작 일러스트 13장 (WebP, 01-hop ~ 13-side-push)
├── verification-v12.json  Headless Chromium 검증 결과
└── tools/
    └── verify_v12.py      실제 Chrome 자동 검증 (13동작·루틴 편집·드래그·시간 설정·완주·PWA·넘침)
```

## 동작 13개 (기본 순서)

| # | 동작 | 파일 |
|---|---|---|
| 1 | Hop 홉 | `images/01-hop.webp` |
| 2 | Body Wave 바디 웨이브 | `images/02-body-wave.webp` |
| 3 | Arm Swing 암 스윙 | `images/03-arm-swing.webp` |
| 4 | Trunk Twist 트렁크 트위스트 | `images/04-trunk-twist.webp` |
| 5 | High Twist 하이 트위스트 | `images/05-high-twist.webp` |
| 6 | Golf Swing 골프 스윙 | `images/06-golf-swing.webp` |
| 7 | March 마치 | `images/07-march.webp` |
| 8 | Plié 플리에 | `images/08-plie.webp` |
| 9 | Punches 펀치 | `images/09-punches.webp` |
| 10 | Good Morning + Squat 굿모닝 힌지 + 스쿼트 **(NEW)** | `images/12-good-morning-squat.webp` |
| 11 | Side to Push 사이드 투 푸시 **(NEW)** | `images/13-side-push.webp` |
| 12 | Kicks 킥 — 손끝으로 발끝 터치 **(NEW 그림)** | `images/10-kicks.webp` |
| 13 | Curtsey 커시 | `images/11-curtsey.webp` |

- 기본: 13동작 × **30초** = 총 **6분 30초** (휴식 0초)
- 휴식 10초를 넣으면 13×30 + 12×10 = 총 **8분 30초**

## 기능

| 구간 | 내용 |
|---|---|
| 진행 | 시작 전 **3·2·1 카운트다운** → 구성한 루틴을 동작 시간만큼 자동 진행, 동작이 바뀔 때 차임 |
| 루틴 구성 | 상단 ⚙ · 타임라인 옆 **⚙ 루틴 구성** → 13동작 체크(최소 1개 가드) + `≡` 드래그 순서(터치·마우스) + **기본 순서** + 하단 `N동작 · M분 SS초` 실시간 + **적용하기** |
| 시간 설정 | **동작 시간** 5~300초 · **휴식 시간** 0~120초 — `−`/`+` 5초씩, 입력칸에 직접 입력. 바꾸면 상단 총 시간·모드·요약이 즉시 반영되고 저장됨 |
| 그림 | 동작별 정적 일러스트 13장(`object-fit: contain`) — 잘리지 않음 |
| 타이머 | 원형 진행 링 + 큰 숫자, 마지막 3·2·1 비프음 |
| 컨트롤 | 시작·일시정지, 이전·다음 동작, 리셋, 타임라인 썸네일로 바로 점프 |
| 자세 보기 | 동작 그림·이름을 누르면 설명 + 팁 시트 |
| 음악 | **10곡 MP3** 세션마다 셔플 → 한 곡이 끝날 때까지 끊김 없이, 끝나면 다음 곡. 곡명·원제·장르, 이전/다음 곡, 음소거·볼륨 |
| 알림음 | 차임(동작 전환) · 틱(3·2·1) · 팡파르(완주), 음악과 별도 요소라 음악을 꺼도 울림 |
| 기록 | 완주 시 `localStorage`(`lymph-timer.v1`)에 날짜별 완주 횟수·총 완주 저장 → **연속 일수·총 완주·이번 주** |
| 완료 화면 | 구성한 루틴 체크리스트 + 연속/총/이번 주 기록 + 한 번 더 |
| 안전 동작 | 타이머가 돌거나 진행된 상태에서 루틴·시간을 바꾸면 **처음으로 안전하게 리셋** 후 새 설정 적용 |
| 화면 유지 | `navigator.wakeLock` 지원 시 운동 중 화면 꺼짐 방지 |
| PWA | 홈 화면 추가(3C 아이콘)·오프라인 실행 (`lymph-timer-v12` 캐시) |

### 음악 10곡 (Mixkit Stock Music Free License · 상업·개인 무료)

| # | 이름 | 원곡 | 장르 |
|---|---|---|---|
| 1 | 펑키 팝 | Midnight Funk | Funk · Pop |
| 2 | 에너지 하우스 | House Vibez | House |
| 3 | 레트로 디스코 | Disco Ain't Old School | Disco |
| 4 | 상큼 모닝 칠 | Aerobic Fashion | Pop · Aerobic |
| 5 | 라틴 그루브 | Spanish Heart | Latin |
| 6 | 신스웨이브 | Electro Dreams | Electro · House |
| 7 | 트로피컬 댄스 | Summer Dream | Tropical · EDM |
| 8 | 와우 펑크 | My Mind Goes Wah Wah | Funk · Wah |
| 9 | 댄스 팝 | One More Dance | Dance · Pop |
| 10 | 파티 비트 | Dance-Pop Groove | Dance · Pop |

- 알림음: `sfx-bell.wav`(벨 차임) · `tick.mp3`(3·2·1) · `fanfare.mp3`(완주) · `silence.mp3`(iOS 오디오 unlock)
- iOS 무음 스위치에서도 들리도록 `navigator.audioSession.type = 'playback'` 설정, 시작 탭에서 무음 재생으로 unlock

## 아이콘 (3C)

| 파일 | 크기 | 쓰임 |
|---|---|---|
| `icon-512.png` | 512×512 | PWA any |
| `icon-192.png` | 192×192 | PWA any · 파비콘 |
| `apple-touch-icon.png` | 180×180 | iOS 홈 화면 |
| `icon-maskable-512.png` | 512×512 | Android maskable |

## 여는 방법

- **휴대폰/브라우저**: `index.html` 을 열면 바로 실행됩니다.
- **로컬 서버(권장, PWA 설치·오프라인 캐시 사용 시)**
  ```bash
  python3 -m http.server 8000
  # http://localhost:8000
  ```
- **GitHub Pages**: `https://sheun149.github.io/workout_hub/timer/`
- 검증용 단축: `?sec=1`(동작 1초) · `?restsec=2`(휴식 2초)

## 검증 (`tools/verify_v12.py`)

로컬 HTTP 서버(Range 지원)로 띄워 Headless Chromium(390×844, DSF 2, 터치)에서 확인했습니다 — `verification-v12.json`

```bash
export LD_LIBRARY_PATH=/workspace/.pwlibs/libs:/workspace/.chromedeps/lib
python3 tools/verify_v12.py
```

- 콘솔 오류 **0** · 페이지 오류 **0** · 실패 요청 **0**
- 타임라인 **13개**, 이름·순서 일치, 이미지 **14/14** 로드
- 루틴 구성 시트: 13행, 최소 1개 가드(마지막 하나 해제 차단 + 토스트), 기본 순서 리셋
- 체크 해제 2개 → 적용 → 타임라인 **11개**, 총 시간·카운터 갱신
- 마우스 드래그 · **실제 터치(CDP) 드래그** 모두 순서 변경 성공, 적용 후 `order` 변경
- 새로고침 후 루틴·순서·시간 유지 (`lymph-timer.v1`)
- 시간 설정: `+` 2회 → 40초, `+` → 휴식 5초, 입력 45초 반영, 400→300 · 1→5 클램프, 요약·상단 총 시간 즉시 일치
- 타이머 진행 중 루틴 변경 / 시간 변경 → `running:false`, `step:0`, `dur` 새 값으로 리셋
- 동작 5초·휴식 5초 설정 → 준비 건너뛰고 동작 5초 → **휴식 5초** 진입 확인
- `?sec=1` 단축 모드로 **13동작 완주** → `13 / 13 COMPLETE`, 체크리스트 13개, 기록 저장
- 가로 넘침 **0** (360·390 · 시트 열린 상태 포함)
- 서비스 워커 등록 · 캐시 `lymph-timer-v12` · 새 그림 2장(`12-good-morning-squat.webp`, `13-side-push.webp`) 프리캐시 확인

## 이전 버전

- v11: 음악 10곡 연속 재생 · 알림음 1번(벨 차임) · 음소거 토글 (git 히스토리)
- v10: v8 형식(좌 그림·우 타이머) 복원 · 선명한 6번 골프 스윙
- v9: 11동작 30초 · 카드형 타임라인 시안 · 3C 아이콘
- v8: 7동작 60초 · 정적 일러스트 7장
