#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""아침 순환운동 타이머 v8 — 실제 Chrome 자동 검증 (그림 잘림 0 + 기능 전체)

그림: 카드·썸네일에 object-fit: contain 으로 그림 전체가 보이는지 기하 계산 +
      360/390/430 세 화면에서 7동작을 하나씩 눌러 카드 가장자리 여백(px)을 확인.
기능: 8곡 MP3·자동 전환·알림음·타이머·PWA 캐시.

  export LD_LIBRARY_PATH=/workspace/.sysroot/usr/lib/x86_64-linux-gnu
  export TMPDIR=/workspace/.tmp
  export FONTCONFIG_FILE=/workspace/.config/fontconfig/fonts.conf
  python3 tools/verify_v8.py
"""
import http.server, json, pathlib, socketserver, threading, time, sys
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT.parents[2] / "downloads/lymph-timer-v8/local"
PORT = 8168
BASE = f"http://127.0.0.1:{PORT}"
results = []


def check(name, cond, detail=""):
    results.append((bool(cond), name, detail))
    print(("  OK  " if cond else "  FAIL") + " " + name + (f"  [{detail}]" if detail and not cond else ""))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(ROOT), **k)
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), Quiet)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def new_page(ctx, errors, failed, requests):
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
    page.on("requestfailed", lambda r: failed.append("requestfailed " + r.url) if ".mp3" not in r.url else None)
    page.on("response", lambda r: failed.append(f"HTTP {r.status} {r.url}") if r.status >= 400 else None)
    page.on("request", lambda r: requests.append(r.url))
    return page


def boot(page, url):
    page.goto(url, wait_until="load")
    page.wait_for_function("() => !!window.__lymph", timeout=15000)
    page.wait_for_timeout(600)


def metrics(page):
    return page.evaluate("""() => {
        const d = document.documentElement; const over = [];
        document.querySelectorAll('.app *').forEach(el => {
            if (el.closest('svg')) return;
            const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > window.innerWidth + 0.5 || r.left < -0.5))
                over.push((el.className || '') + ' ' + Math.round(r.left) + '..' + Math.round(r.right));
        });
        return { sw: d.scrollWidth, cw: d.clientWidth, iw: window.innerWidth,
                 sh: d.scrollHeight, ih: window.innerHeight, over: over.slice(0, 6) };
    }""")


state = lambda page: page.evaluate("() => window.__lymph.state")
audio = lambda page: page.evaluate("() => window.__lymph.audio")

# object-fit: contain 기준으로 그림이 실제로 그려지는 사각형을 계산한다.
# over = [왼, 위, 오른, 아래] 로, 값이 +면 그림이 상자를 넘어 잘린 것이다.
PAINT = """(sel) => {
    const out = [];
    document.querySelectorAll(sel).forEach(el => {
        const img = el.tagName === 'IMG' ? el : el.querySelector('img');
        if (!img || !img.naturalWidth) { out.push({err: 'no image'}); return; }
        const box = el.closest('.figure') || el.closest('.tl-btn') || el.closest('.r-thumb') || el;
        const r = box.getBoundingClientRect(), ir = img.getBoundingClientRect();
        const cs = getComputedStyle(img);
        const nw = img.naturalWidth, nh = img.naturalHeight;
        if (cs.objectFit !== 'contain') {
            out.push({ fit: cs.objectFit, cropped: true }); return;
        }
        const s = Math.min(ir.width / nw, ir.height / nh);
        const pw = nw * s, ph = nh * s;
        const px = ir.left + (ir.width - pw) / 2, py = ir.top + (ir.height - ph) / 2;
        out.push({ fit: cs.objectFit, boxW: Math.round(r.width), boxH: Math.round(r.height),
                   painted: [Math.round(pw), Math.round(ph)], scale: +s.toFixed(4),
                   over: [ +(r.left - px).toFixed(1), +(r.top - py).toFixed(1),
                           +(px + pw - r.right).toFixed(1), +(py + ph - r.bottom).toFixed(1) ] });
    });
    return out;
}"""

MP3_PROBE = """async (name) => {
    const res = await fetch('audio/' + name);
    const bytes = new Uint8Array(await res.arrayBuffer());
    const head = String.fromCharCode(...bytes.slice(0, 3));
    return { ok: res.ok && (head === 'ID3' || (bytes[0] === 0xFF && (bytes[1] & 0xE0) === 0xE0)),
             head: head, kb: Math.round(bytes.length / 1024) };
}"""


def content_bbox(path, thr=60):
    # thr 60: 크림 배경·부드러운 원형 광은 무시하고 실제 동작(머리·손끝·발끝·화살표)만 잡는다
    a = np.array(Image.open(path).convert('RGB')).astype(int)
    bg = a[0, 0]
    d = np.abs(a - bg).sum(axis=2)
    ys, xs = np.where(d > thr)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()), a.shape[1], a.shape[0]


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    httpd = serve()
    errors, failed, requests = [], [], []

    print("\n[1] 원본 그림 여백 — 720×1192 안에서 동작이 테두리에 붙지 않았는가")
    margins = {}
    for f in sorted((ROOT / "images").glob("*.png")):
        x0, y0, x1, y1, w, h = content_bbox(f)
        m = (x0, y0, w - 1 - x1, h - 1 - y1)
        margins[f.name] = m
        check(f"{f.name} 여백 L{m[0]} T{m[1]} R{m[2]} B{m[3]} ≥ 5%", min(m) >= 0.05 * w, str(m))

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])

        def context(w, h):
            return browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                       is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")

        ctx = context(390, 844)
        page = new_page(ctx, errors, failed, requests)
        boot(page, BASE + "/index.html")

        print("\n[2] 카드·썸네일 그림이 잘리지 않는 배치인가 (object-fit: contain)")
        f0 = page.evaluate(PAINT, "#figure img")[0]
        check("히어로 그림 object-fit: contain", f0.get("fit") == "contain", json.dumps(f0))
        check("히어로 그림이 카드 밖으로 0px", max(f0["over"]) < 0.6, json.dumps(f0))
        thumbs = page.evaluate(PAINT, ".tl-btn img")
        check("동작 순서 썸네일 7개 모두 contain",
              len(thumbs) == 7 and all(t.get("fit") == "contain" for t in thumbs), json.dumps(thumbs)[:400])
        check("썸네일 그림이 버튼 밖으로 0px",
              all(max(t["over"]) < 0.6 for t in thumbs), json.dumps(thumbs)[:400])

        print("\n[3] 3개 화면 크기 × 7동작: 그림 가장자리에 동작이 닿지 않는지 실제 픽셀로 확인")
        for w, h in [(360, 844), (390, 844), (430, 932)]:
            c = context(w, h)
            pg = new_page(c, errors, failed, requests)
            boot(pg, BASE + "/index.html")
            m = metrics(pg)
            check(f"{w}×{h} 가로 넘침 0px", m["sw"] <= m["iw"] and not m["over"], json.dumps(m, ensure_ascii=False))
            check(f"{w}×{h} 한 화면에 들어감", m["sh"] <= m["ih"] + 1, f"scrollH={m['sh']} innerH={m['ih']}")
            names = []
            for i in range(7):
                pg.evaluate("(i) => document.querySelectorAll('.tl-btn')[i].click()", i)
                pg.wait_for_timeout(320)
                info = pg.evaluate(PAINT, "#figure img")[0]
                src = pg.evaluate("() => document.getElementById('figureImg').currentSrc")
                name = src.split('/')[-1].split('.')[0]
                names.append(name)
                pg.screenshot(path=str(SHOTS / f"card-{w}x{h}-{i+1}.png"),
                              clip=pg.locator("#figure").bounding_box())
                mg = margins[name + ".png"]
                px = [round(mg[k] * info["scale"]) for k in range(4)]
                check(f"{w}×{h} {i+1}번 {name}: 그림 0px 밖 + 가장자리 여백 "
                      f"L{px[0]} T{px[1]} R{px[2]} B{px[3]}px",
                      max(info["over"]) < 0.6 and min(px) >= 8,
                      f"over={info['over']} margins={px}")
            check(f"{w}×{h} 7동작 모두 다른 그림", len(set(names)) == 7, str(names))
            pg.screenshot(path=str(SHOTS / f"full-{w}x{h}.png"))
            c.close()

        print("\n[4] 동작 설명 시트 썸네일")
        page.click("#previewBtn")
        page.wait_for_timeout(500)
        sheet = page.evaluate(PAINT, ".r-thumb img")
        check("설명 시트 썸네일 7개 모두 contain",
              len(sheet) == 7 and all(t.get("fit") == "contain" for t in sheet), json.dumps(sheet)[:300])
        check("설명 시트 썸네일 그림이 칸 밖으로 0px",
              all(max(t["over"]) < 0.6 for t in sheet), json.dumps(sheet)[:300])
        page.screenshot(path=str(SHOTS / "sheet.png"))
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)

        print("\n[5] 정적 그림 · 타이머 · 8곡 MP3 · 알림음")
        page.evaluate("() => document.querySelectorAll('.tl-btn')[0].click()")
        page.wait_for_timeout(300)
        g1 = page.evaluate("() => document.getElementById('figureImg').currentSrc")
        page.click("#playBtn")
        page.wait_for_timeout(900)
        s1 = state(page); a1 = audio(page)
        page.wait_for_timeout(1500)
        s2 = state(page); g2 = page.evaluate("() => document.getElementById('figureImg').currentSrc")
        check("타이머 진행", s1["running"] and s2["remain"] < s1["remain"], f"{s1['remain']}→{s2['remain']}")
        check("운동 중 그림 고정(정적 일러스트)", g1 == g2, f"{g1} / {g2}")
        check("동작 이름 표시", page.inner_text("#stepName").strip().startswith("Lymphatic Hop"), page.inner_text("#stepName"))
        check("MP3 재생 중", a1["playing"] is True, json.dumps(a1, ensure_ascii=False)[:200])
        check("실제 MP3 파일 재생", a1["src"].endswith(".mp3") and a1["src"] != "silence.mp3", a1["src"])
        mp = page.evaluate(MP3_PROBE, a1["src"])
        check("MP3 헤더 정상(ID3)", mp.get("ok"), str(mp))
        check("다음 곡 미리 버퍼링", a1["preloaded"].endswith(".mp3") and a1["preloaded"] != a1["src"], a1["preloaded"])
        before, before_step = a1["track"], state(page)["step"]
        page.evaluate("() => window.__lymph.skip(400)")
        page.wait_for_timeout(1200)
        s3, a2 = state(page), audio(page)
        check("동작 종료 시 다음 동작으로", s3["step"] == before_step + 1, f"{before_step}→{s3['step']}")
        check("동작 전환 시 곡 자동 전환", a2["track"] != before and a2["playing"], f"{before}→{a2['track']}")
        check("동작 전환 알림음(chime)", "chime" in " ".join(a2["sfxLog"]), str(a2["sfxLog"]))
        tr = page.evaluate("() => window.__lymph.tracks")
        check("곡 8개 · 모두 60초 이상", len(tr) == 8 and all(t["dur"] >= 60 for t in tr), str([t["dur"] for t in tr]))
        for nm in ["funk.mp3", "house.mp3", "disco.mp3", "morning.mp3", "latin.mp3",
                   "synthwave.mp3", "tropical.mp3", "swing.mp3", "chime.mp3", "tick.mp3", "fanfare.mp3"]:
            r = page.evaluate(MP3_PROBE, nm)
            check(f"음원 {nm}", r.get("ok"), str(r))

        print("\n[6] PWA · 콘솔")
        sw = page.evaluate("""async () => {
            const r = await fetch('sw.js'); const t = await r.text();
            return (t.match(/lymph-timer-v\\d+/) || [''])[0];
        }""")
        check("서비스 워커 캐시 v8", sw == "lymph-timer-v8", sw)
        check("애니메이션 파일 요청 0건", not [u for u in requests if "/anim/" in u],
              str([u for u in requests if "/anim/" in u][:3]))
        check("콘솔 오류 0건", not errors, str(errors[:3]))
        check("실패 요청 0건", not failed, str(failed[:3]))
        browser.close()
    httpd.shutdown()

    ok = sum(1 for r in results if r[0])
    print(f"\n=== {ok}/{len(results)} 통과 · {time.time()-t0:.1f}s ===")
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
