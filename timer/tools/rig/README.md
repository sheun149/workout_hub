# 동작 애니메이션 제작 도구 (3D 클레이 컷아웃 리그)

`anim/step-01~07.webp` 는 이 스크립트로 만든 것입니다.

- `parts.py`  기준 이미지(`samples/base/base-c-3d.png`)에서 부위(몸통·골반·팔·다리·신발)를 분리
- `render.py`  관절 회전·스쿼시로 한 프레임을 그리는 리그 렌더러
- `anim.py`    7동작 포즈 함수 → 프레임 생성 → animated WebP/GIF 인코딩 (360×540)

```bash
python3 anim.py          # 7동작 전부 다시 만들기 (약 2분)
python3 anim.py step-01  # 한 동작만
```

필요 패키지: numpy, opencv-python, Pillow / 기준 이미지 경로는 `parts.SRC` 상수.
