# 아침 순환운동 · 30초 11동작 타이머 (v10)

스레드 영상(@expectgoods / 원본 Kate Nolte `tulumtrainer`)의 **11가지 순환운동을 동작당 30초씩**
자동으로 넘겨주는 모바일 PWA입니다. 외부 라이브러리 없이 **단일 `index.html` + MP3 8곡 + 정적 일러스트 11장**으로 동작합니다.

- 라이브: https://sheun149.github.io/workout_hub/timer/
- v9(11동작 30초)에서 **v10**으로 올렸습니다. 화면을 **v8 형식(왼쪽 큰 그림 · 오른쪽 원형 타이머)**으로 되돌리고,
  뭉개져 보이던 **6번 골프 스윙 일러스트를 새로 그려 선명하게** 바꿨습니다. 타이머·음악·기록·PWA 기능은 v9 그대로입니다.
- 화면·타이머 로직은 시안 (`downloads/lymph-timer-threads-preview/v10-preview/`)을 그대로 쓰고, PWA·음악·기록·화면 유지 기능을 다시 붙였습니다.
- 앱 아이콘은 수현님이 고른 **3C 아이콘**(민트 스톱워치 + 진행 링 + 덤벨)입니다.

```
timer/
├── index.html            앱 전체(마크업·스타일·로직 내장)
├── manifest.json         PWA 매니페스트 (11동작 30초 · 3C 아이콘)
├── sw.js                 오프라인 캐시 서비스 워커 (lymph-timer-v10)
├── audio/                실제 음원 MP3 8곡 + 알림음 3종 + 무음 (10MB)
├── icon-192.png · icon-512.png · apple-touch-icon.png · icon-maskable-512.png   ← 3C 아이콘
├── images/               동작 일러스트 11장 (WebP, 01-hop ~ 11-curtsey)
├── verification-v10.json  Headless Chromium 검증 결과
└── tools/
    └── verify_v10.py      실제 Chrome 자동 검증 (v8형식 좌그림·우타이머·선명한 6번·PWA·완주·넘침)
```

## 동작 11개 (영상 자막 순서)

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
| 10 | Kicks 킥 | `images/10-kicks.webp` |
| 11 | Curtsey 커시 | `images/11-curtsey.webp` |

- 동작당 **30초 연속** = 총 **5분 30초** (영상과 같은 구성, 휴식 없음)
- **휴식 10초** 모드를 켜면 동작 사이 10초 → 총 **7분 10초**

## 기능

| 구간 | 내용 |
|---|---|
| 진행 | 시작 전 **3·2·1 카운트다운** → 11동작 30초씩 자동 진행, 동작이 바뀔 때 차임 |
| 그림 | 동작별 정적 일러스트 11장(`object-fit: contain`) — 잘리지 않음 |
| 타이머 | 원형 진행 링 + 큰 숫자, 마지막 3·2·1 비프음 |
| 컨트롤 | 시작·일시정지, 이전·다음 동작, 리셋, 타임라인 썸네일 11개로 바로 점프 |
| 자세 보기 | 동작 그림·이름을 누르면 설명 + 팁 시트 |
| 음악 | **8곡 MP3** 세션마다 셔플 → **동작이 바뀔 때마다 다음 곡**, 곡명·원제·장르 표시, 이전/다음 곡 버튼 |
| 알림음 | 차임(동작 전환) · 틱(3·2·1) · 팡파르(완주), 음악과 별도 요소라 음악을 꺼도 울림 |
| 기록 | 완주 시 `localStorage`(`lymph-timer.v1`, v8과 같은 키)에 날짜별 완주 횟수·총 완주 저장 → **연속 일수·총 완주·이번 주** 표시 |
| 완료 화면 | 11동작 체크리스트 + 연속/총/이번 주 기록 + 한 번 더 |
| 화면 유지 | `navigator.wakeLock` 지원 시 운동 중 화면 꺼짐 방지 |
| PWA | 홈 화면 추가(3C 아이콘)·오프라인 실행 (`lymph-timer-v10` 캐시) |

### 음악 8곡 (Mixkit Stock Music Free License · 상업·개인 무료)

`audio/` 의 실제 음원 MP3 8곡(각 98~108초, 96kbps). 시작할 때 셔플하고, 동작이 넘어갈 때 다음 곡으로 바뀝니다.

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

- 알림음: `chime.mp3`(3.6초) · `tick.mp3`(0.5초) · `fanfare.mp3`(2.8초) · `silence.mp3`(iOS 오디오 unlock)
- iOS 무음 스위치에서도 들리도록 `navigator.audioSession.type = 'playback'` 설정, 시작 탭에서 무음 재생으로 unlock

## 아이콘 (3C)

| 파일 | 크기 | 쓰임 |
|---|---|---|
| `icon-512.png` | 512×512 | PWA any |
| `icon-192.png` | 192×192 | PWA any · 파비콘 |
| `apple-touch-icon.png` | 180×180 | iOS 홈 화면 |
| `icon-maskable-512.png` | 512×512 | Android maskable — 심볼을 0.86배로 줄여 안전 영역 안에 배치 |

원본: `downloads/app-icons-preview/timer-3c-512.png`.

## 여는 방법

- **휴대폰/브라우저**: `index.html` 을 열면 바로 실행됩니다.
- **로컬 서버(권장, PWA 설치·오프라인 캐시 사용 시)**
  ```bash
  python3 -m http.server 8000
  # http://localhost:8000
  ```
- **GitHub Pages**: `https://sheun149.github.io/workout_hub/timer/`

## 검증 (`tools/verify_v10.py`)

로컬 HTTP 서버로 띄워 Headless Chromium(390×844, DSF 2)에서 확인했습니다 — `verification-v10.json`

```bash
export LD_LIBRARY_PATH=/workspace/.sysroot/usr/lib/x86_64-linux-gnu
export TMPDIR=/workspace/.tmp
export FONTCONFIG_FILE=/workspace/.config/fontconfig/fonts.conf
python3 tools/verify_v10.py
```

- 콘솔 오류 **0** · 페이지 오류 **0** · 실패 요청 **0**
- 정적 파일 21개 HTTP **200** (index·manifest·sw·아이콘 4종·MP3 2곡·이미지 11장)
- 타임라인 **11개**, 동작 이름 11개 순서 일치, 이미지 **14/14** 로드
- 가로 넘침 **0** (320·360·390·430), 네 화면 모두 한 화면에 들어감(세로 스크롤 0)
- 시작 → 3·2·1 준비 → 동작 30초, 일시정지/계속, 다음 동작, 6번 점프, 자세 시트, 휴식 모드 총 7분 10초
- `?sec=1` 단축 모드로 **11동작 완주** → 완료 화면 11개 체크, 기록 저장(`lymph-timer.v1`), 연속/총/이번 주 표시, 한 번 더 → 처음으로
- v10 레이아웃: 왼쪽 동작 그림(187×360) · 오른쪽 원형 타이머(161×166) — v8 형식 복원
- 서비스 워커 등록(`sw.js`) · 캐시 버전 `lymph-timer-v10` · 매니페스트 아이콘 4종 파일 존재

## 이전 버전

- v9: 11동작 30초 · 카드형 타임라인 시안 · 3C 아이콘 (git 히스토리)
- v8: 7동작 60초 · 정적 일러스트 7장 (`downloads/lymph-timer-threads-preview/work/repo-v8-backup/`에 백업, git 히스토리에도 남아 있음)
