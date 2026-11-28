# 아침 순환운동 · 7분 타이머 (v5)

림프 순환을 깨우는 아침 7동작을 **1분씩 자동으로 넘겨주는** 모바일 PWA입니다.
외부 라이브러리 없이 **단일 `index.html` + 음원 MP3 + 애니메이션 WebP** 로 동작합니다.

- 7동작 캐릭터는 **3D 클레이 스타일(시안 C)** 애니메이션 WebP 7개(360×540, 총 1.5MB)로 표시합니다.
  실행 중에만 움직이고, 일시정지·대기 상태에서는 같은 장면의 정지 포스터를 보여줍니다.
- 동작 이름은 원본 유튜브(Kate Nolte) 챕터 기준 **영문**, 설명은 한국어로
  자세·호흡·힘 빼는 곳·주의를 담은 2~3줄 가이드 + "동작 자세히" 접기/펼치기입니다.

```
timer/
├── index.html            앱 전체(마크업·스타일·로직 내장, 약 107KB)
├── manifest.json         PWA 매니페스트
├── sw.js                 오프라인 캐시 서비스 워커 (lymph-timer-v5)
├── anim/                 동작별 애니메이션 WebP 7개 + 정지 포스터 PNG 7개
├── audio/                실제 음원 MP3 8곡 + 알림음 3종 (10MB)
├── icon-192.png · icon-512.png · icon-maskable-512.png
├── images/               (v2까지 쓰던 정적 일러스트 · v3부터 사용하지 않음)
└── tools/verify_v4.py    실제 Chrome 자동 검증 (64개 항목)
```

## 여는 방법

- **휴대폰/브라우저**: `index.html` 을 열면 바로 실행됩니다.
- **로컬 서버(권장, PWA 설치·오프라인 캐시 사용 시)**
  ```bash
  python3 -m http.server 8000
  # http://localhost:8000
  ```
- **GitHub Pages**: 이 폴더는 `sheun149/workout_hub` 저장소의 `timer/` 에 올라가 있습니다.
  → https://sheun149.github.io/workout_hub/timer/

## 기능

| 구간 | 내용 |
|---|---|
| 7동작 자동 진행 | ① 제자리 바운스 ② 까치발 팔 뻗기 ③ 암 스윙 ④ 상체 비틀기 ⑤ 골프 스윙 ⑥ 와이드 스쿼트 호흡 ⑦ 골반 흔들기 |
| 캐릭터 | 7동작 각각의 실제 움직임을 **IK(두 관절 역기구학) SVG 캐릭터**로 60fps 재생. 실행 중에는 동작 리듬에 맞춰 움직이고, 시작 전·일시정지·휴식에는 잔잔한 호흡 대기 |
| 타이머 | 동작당 60초 기본, 원형 프로그레스 링 + 큰 숫자. 마지막 3초는 큰 카운트다운 |
| 모드 | `60초 연속`(총 7분) / `45초 운동 + 15초 휴식`(총 6분 45초) |
| 컨트롤 | 시작·일시정지, 이전·다음 동작, 리셋, 다음 동작 미리보기, 동작 순서 썸네일 탭 이동 |
| 음악 | **8곡**(112~130 BPM) 중 세션마다 셔플 → **동작이 바뀔 때마다 다음 곡으로 자동 전환** · 현재 곡명/BPM 표시 · 이전/다음 곡 버튼 · 곡 목록에서 바로 선택 |
| 기록 | 완주 시 `localStorage` 에 날짜별 완주 횟수 저장 → 연속 일수·총 완주·이번 주 횟수 |
| 완료 화면 | 색종이 애니메이션 + 오늘 기록 요약 + 7동작 체크리스트 |
| 화면 유지 | `navigator.wakeLock` 지원 시 운동 중 화면 꺼짐 방지 |
| PWA | 홈 화면 추가, 오프라인 실행 |

### 8곡 · 실제 음원 MP3 (Mixkit Stock Music Free License)

`audio/` 에 **실제 음원 MP3 8곡**(각 98~108초, 96kbps, 곡당 1.1~1.3MB)을 넣었습니다.
상업·개인 사용이 무료인 Mixkit Stock Music Free License 음원이라 별도 결제·표기가 필요 없습니다.

| # | 이름 | 원곡 | 장르 | 길이 |
|---|---|---|---|---|
| 1 | 펑키 팝 | Midnight Funk | Funk · Pop | 1:47 |
| 2 | 에너지 하우스 | House Vibez | House | 1:48 |
| 3 | 레트로 디스코 | Disco Ain't Old School | Disco | 1:38 |
| 4 | 상큼 모닝 칠 | Aerobic Fashion | Pop · Aerobic | 1:37 |
| 5 | 라틴 그루브 | Spanish Heart | Latin | 1:47 |
| 6 | 신스웨이브 | Electro Dreams | Electro · House | 1:48 |
| 7 | 트로피컬 댄스 | Summer Dream | Tropical · EDM | 1:48 |
| 8 | 와우 펑크 | My Mind Goes Wah Wah | Funk · Wah | 1:48 |

- **세션 셔플**: 운동을 시작할 때마다 8곡 순서를 새로 섞습니다.
- **동작마다 자동 전환**: 동작이 다음 단계로 넘어갈 때(1분마다) 다음 곡으로 바뀝니다. 7동작 동안 7곡이 흐릅니다.
- **끊김 없음**: 곡이 98초 이상이라 한 동작(60초) 안에서 **루프·재시작이 일어나지 않습니다**.
  `<audio>` 두 개(A/B)를 번갈아 쓰며 **다음 곡을 미리 받아 두었다가** 전환 순간에 바로 재생합니다
  (이전 15초 루프 WAV·1.5초 워치독 같은 재시작 로직은 제거).
- **화면**: 지금 나오는 곡명·장르·길이 표시 + `‹ ›` 이전/다음 곡 버튼 + 곡명을 누르면 8곡 목록.
- **볼륨**: `HTMLMediaElement.volume` 이 동작하는 브라우저(Chrome·Android)는 슬라이더가 그대로 먹습니다.
  iOS Safari 는 `volume` 이 읽기 전용이라 슬라이더가 소리를 바꾸지 않습니다(기기 볼륨 사용).

### 알림음 (음악과 분리 · 실제 MP3)

| 파일 | 쓰임 | 길이 |
|---|---|---|
| `audio/chime.mp3` | 동작 종료 딩동 차임 | 3.6초 |
| `audio/tick.mp3` | 3·2·1 카운트다운 비프 | 0.5초 |
| `audio/fanfare.mp3` | 7동작 완주 팡파르 | 2.8초 |
| `audio/silence.mp3` | iOS 오디오 unlock 용 무음 | 0.6초 |

- 알림음은 음악과 **별도 `<audio>` 요소**로 재생되어 **음악을 꺼도 계속 울립니다**(하단 `알림음` 버튼으로 따로 끔).
- iOS 무음 스위치에서도 들리도록 `navigator.audioSession.type = 'playback'` 을 함께 설정하고,
  `시작` 탭 안에서 무음 재생으로 각 요소를 열어 둡니다(unlock).
- 서비스 워커가 재생된 MP3 를 런타임 캐시에 담아 두어 두 번째부터는 오프라인에서도 재생됩니다.

## 검증

`tools/verify_v4.py` — 실제 Chrome(Playwright)으로 64개 항목 자동 검사.

```bash
export LD_LIBRARY_PATH=/workspace/.sysroot/usr/lib/x86_64-linux-gnu
export TMPDIR=/workspace/.tmp
export FONTCONFIG_FILE=/workspace/.config/fontconfig/fonts.conf
python3 tools/verify_v4.py
```

- 7동작 애니메이션 전환·실행/일시정지 시 움직임(관절 좌표 변화량) 확인
- 8곡 MP3 파일·길이(98~108초)·전환·자동 전환·셔플 순서, 다음 곡 프리로드, loop 미사용 확인
- 차임·카운트다운·팡파르 트리거, 음악 OFF 시 알림음 유지, 알림음 OFF 확인
- 콘솔 오류 0건, 가로 넘침 0px(360/390/430), 한 화면에 들어감, PWA 캐시 v4
