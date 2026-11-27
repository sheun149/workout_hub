# 아침 순환운동 · 7분 타이머

림프 순환을 깨우는 아침 7동작을 **1분씩 자동으로 넘겨주는** 모바일 PWA입니다.
`downloads/lymph-7/labeled/` 의 7장 일러스트를 그대로 쓰고, 외부 라이브러리·오디오 파일 없이
단일 `index.html` + 이미지 + PWA 자산만으로 동작합니다.

```
lymph-timer-web/
├── index.html            앱 전체(마크업·스타일·로직 내장)
├── images/               01~07 일러스트 (PNG 원본 + WebP 경량본)
├── manifest.json         PWA 매니페스트
├── sw.js                 오프라인 캐시 서비스 워커
├── icon-192.png · icon-512.png · icon-maskable-512.png
├── preview/              실제 Chrome 캡처 (390×844)
└── tools/
    ├── shoot.py          빠른 화면 캡처
    └── verify.py         기능·레이아웃·PWA 자동 검증 (54개 항목)
```

## 여는 방법

- **휴대폰/브라우저**: `index.html` 을 열면 바로 실행됩니다. `file://` 로 열어도 이미지가 모두 표시됩니다.
- **로컬 서버(권장, PWA 설치·오프라인 캐시 사용 시)**
  ```bash
  cd downloads/lymph-timer-web
  python3 -m http.server 8000
  # http://localhost:8000
  ```
- **GitHub Pages**: 이 폴더는 `sheun149/workout_hub` 저장소의 `timer/` 에 올라가 있습니다.
  → https://sheun149.github.io/workout_hub/timer/
  모든 경로가 `./` 상대경로라 하위 폴더 배포에서도 깨지지 않습니다.

## 기능

| 구간 | 내용 |
|---|---|
| 7동작 자동 진행 | ① 제자리 바운스 ② 까치발 팔 뻗기 ③ 암 스윙 ④ 상체 비틀기 ⑤ 골프 스윙 ⑥ 와이드 스쿼트 호흡 ⑦ 골반 흔들기 |
| 타이머 | 동작당 60초 기본, 원형 프로그레스 링 + 큰 숫자(고정폭 숫자). 마지막 3초는 큰 카운트다운 + 3·2·1 비프 |
| 모드 | `60초 연속`(총 7분) / `45초 운동 + 15초 휴식`(총 6분 45초, 마지막 휴식은 생략) |
| 컨트롤 | 시작·일시정지, 이전 동작, 다음 동작(마지막에서는 완료), 리셋, 다음 동작 미리보기, 동작 순서 썸네일 탭 이동 |
| 기록 | 완주 시 `localStorage` 에 날짜별 완주 횟수 저장 → 연속 일수·총 완주·이번 주 횟수 표시 |
| 완료 화면 | 색종이 애니메이션 + 오늘 기록 요약 + 7동작 체크리스트 |
| 화면 유지 | `navigator.wakeLock` 지원 시 운동 중 화면 꺼짐 방지(일시정지·완료 시 해제) |
| PWA | 홈 화면 추가, 오프라인 실행(서비스 워커가 앱·이미지 캐시) |

### 음악 · 효과음 (외부 오디오 파일 0개)
- 124 BPM 4/4 업비트 루프: 킥·스네어·하이햇·펑키 베이스·밝은 신스 아르페지오·코드 스탭.
  `C – G – Am – F` 진행 **8마디(15.48초)** 를 순수 자바스크립트 신스로 계산해
  **16-bit PCM WAV(모노 44.1kHz, 약 1.37MB)** 로 즉석 생성하고 Blob URL 로 `<audio loop>` 에 물립니다.
- **왜 WAV + `<audio>` 인가**: iOS Safari 는 `AudioContext`(Web Audio) 단독 출력을 측면 **무음 스위치**가
  켜져 있을 때 완전히 막습니다. `<audio>` 요소 재생은 미디어 채널로 나가 무음 스위치를 타지 않습니다.
  (iOS 16.4+ 에서는 `navigator.audioSession.type = 'playback'` 도 함께 설정)
- `시작` 탭 핸들러 안에서 동기적으로 `audio.play()` 를 호출해 자동재생 정책을 통과하고,
  화면 복귀·재생 중단 시 스스로 복구하는 워치독이 있습니다.
- 볼륨: `HTMLMediaElement.volume` 이 먹는 브라우저는 슬라이더를 그대로 연결하고,
  iOS 처럼 `volume` 이 읽기 전용인 곳은 **볼륨을 WAV 진폭에 구워** 다시 만듭니다(재생 위치 유지).
- 음악 ON/OFF(헤더 ♪ · 하단 스피커)와 볼륨 슬라이더, 설정은 저장됩니다.
- 효과음: 동작 전환 딩동 차임, 마지막 3초 비프, 완주 팡파르 — 제스처에서 깨운 `AudioContext` 로 재생.
  (음악을 꺼도 효과음은 유지)
- 서비스 워커 캐시 버전(`lymph-timer-v2`)을 올려 새 버전이 바로 반영됩니다.

### 디자인
- 화이트·민트·블루 기반의 밝은 피트니스 톤, 390×844 한 화면에 일러스트·타이머·컨트롤이 모두 들어갑니다.
- 상단 모드 선택 → 일러스트 카드 + 원형 타이머 → 동작 이름·호흡 큐 → 7동작 썸네일 → 컨트롤 순서.
- 모바일 안전영역(`env(safe-area-inset-*)`) 대응, 360px 폭에서도 가로 넘침 없음.

## 일러스트 가공

`downloads/lymph-7/labeled/*.png` 원본은 아래쪽에 동작 이름 배너가 들어 있어, 앱에서는
**배너를 잘라내고 여백을 정리한 뒤 720×1192 공통 캔버스에 중앙 배치**했습니다.
(그래서 어떤 자세도 잘리지 않고, 카드 배경색을 이미지 배경색에 맞춰 이음새가 보이지 않습니다.)
같은 이미지를 WebP(약 30KB)로도 저장해 `<picture>` 로 먼저 불러오고, PNG 는 폴백입니다.

원본을 다시 만들려면:

```python
# 각 이미지: 배너(y<1442) 제외 → 내용 경계 + 여백 → 공통 캔버스(720×1192)에 contain
```

## 검증

`tools/verify.py` 는 실제 Chromium(Playwright) 390×844 로 다음을 확인합니다.

```bash
export LD_LIBRARY_PATH=/workspace/.sysroot/usr/lib/x86_64-linux-gnu
export TMPDIR=/workspace/.tmp
export FONTCONFIG_FILE=/workspace/.config/fontconfig/fonts.conf
python3 tools/verify.py     # 결과: 63/63 통과
```

- 가로 넘침 0px · 세로 스크롤 없음(390×844, 360×640, 390×740, 430×932)
- 시작 → 카운트다운 → 일시정지 → 재개, 이전/다음/리셋, 모드 전환
- 음악 토글·볼륨, AudioContext running, 효과음 실행 횟수
- `<audio loop>` · Blob WAV 디코드(15.48초 · RIFF/WAVE · peak/RMS), 실제 재생(paused=false · currentTime>0)
- iOS 대응 경로(?volmode=baked): 볼륨이 WAV 진폭에 반영되고 재생이 유지되는지
- 7동작 자동 전환과 완주, 완료 화면, localStorage 기록·연속 일수
- 인터벌 휴식 화면, 3·2·1 카운트다운 표시
- `file://` 실행 시 이미지 표시, manifest·아이콘·서비스 워커 등록
- 콘솔 오류 0건 · 실패 요청 0건

### 시간 단축 테스트 훅

실제 앱에는 영향이 없고, 검증할 때만 씁니다.

- `?sec=3` → 동작 시간을 3초로
- `?restsec=1` → 휴식 시간을 1초로
- `?volmode=baked` → iOS 처럼 `audio.volume` 이 읽기 전용인 환경을 흉내 (볼륨을 WAV에 굽는 경로)
- `window.__lymph.state / .audio / .record` → 현재 상태 읽기 전용 노출

## 참고

- 완료 기록은 이 기기 브라우저에만 저장됩니다(서버 전송 없음).
- 통증이 느껴지면 즉시 멈추고, 무릎·허리에 무리가 가지 않는 범위에서 하세요.
