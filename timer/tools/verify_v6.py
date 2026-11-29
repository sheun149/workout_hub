#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""아침 순환운동 타이머 v6 — 정적 일러스트 · 8곡 MP3 · 알림음 자동 검증

  export LD_LIBRARY_PATH=/workspace/.sysroot/usr/lib/x86_64-linux-gnu
  export TMPDIR=/workspace/.tmp
  export FONTCONFIG_FILE=/workspace/.config/fontconfig/fonts.conf
  python3 tools/verify_v6.py
"""
import http.server, json, pathlib, socketserver, threading, time, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT.parent / "preview"
PORT = 8166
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
    page.on("requestfailed", lambda r: failed.append("requestfailed " + r.url) if not (".mp3" in r.url) else None)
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


def audio(page): return page.evaluate("() => window.__lymph.audio")
def state(page): return page.evaluate("() => window.__lymph.state")


FIG = """() => {
    const f = document.querySelector('#figure');
    const img = document.getElementById('figureImg');
    const r = f.getBoundingClientRect(), ir = img.getBoundingClientRect();
    const cs = getComputedStyle(img);
    return { src: img.currentSrc || img.src, alt: img.alt, complete: img.complete,
             natW: img.naturalWidth, natH: img.naturalHeight,
             fig: [Math.round(r.width), Math.round(r.height)],
             img: [Math.round(ir.width), Math.round(ir.height)],
             fit: cs.objectFit, opacity: cs.opacity,
             svgStage: !!f.querySelector('svg.stage'),
             animImgs: f.querySelectorAll('.a-img').length };
}"""

MP3_PROBE = """async (name) => {
    const res = await fetch('audio/' + name);
    const bytes = new Uint8Array(await res.arrayBuffer());
    const head = String.fromCharCode(...bytes.slice(0, 3));
    return { ok: res.ok && (head === 'ID3' || (bytes[0] === 0xFF && (bytes[1] & 0xE0) === 0xE0)),
             head: head, kb: Math.round(bytes.length / 1024) };
}"""


def main():
    OUT.mkdir(exist_ok=True)
    t0 = time.time()
    httpd = serve()
    errors, failed, requests = [], [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])

        def context(w=390, h=844):
            return browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                       is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")

        ctx = context()
        page = new_page(ctx, errors, failed, requests)
        boot(page, BASE + "/index.html")

        print("\n[1] 정적 일러스트 표시")
        f = page.evaluate(FIG)
        check("SVG 캐릭터 스테이지 없음", f["svgStage"] is False, json.dumps(f, ensure_ascii=False))
        check("애니메이션 레이어(.a-img) 없음", f["animImgs"] == 0, str(f["animImgs"]))
        check("그림 로딩 완료", f["complete"] and f["natW"] > 0, json.dumps(f, ensure_ascii=False))
        check("그림이 카드에 꽉 차게 표시", f["img"][0] >= f["fig"][0] - 1 and f["img"][1] >= f["fig"][1] - 1,
              json.dumps(f, ensure_ascii=False))
        check("1번 그림 = 01-bounce", "images/01-bounce" in f["src"], f["src"])

        print("\n[2] 7동작 정적 그림 전환")
        seen = []
        for i in range(7):
            page.evaluate("(i) => document.querySelectorAll('.tl-btn')[i].click()", i)
            page.wait_for_timeout(350)
            g = page.evaluate(FIG)
            seen.append(g["src"].split("/")[-1])
            check(f"{i+1}. {g['alt']} 로딩", g["complete"] and g["natW"] > 0, json.dumps(g, ensure_ascii=False))
            page.screenshot(path=str(OUT / f"v6-step-{i+1}.png"))
        check("7동작 모두 다른 그림", len(set(seen)) == 7, str(seen))
        check("애니메이션 파일 요청 0건", not [u for u in requests if "/anim/" in u],
              str([u for u in requests if "/anim/" in u][:3]))

        print("\n[3] 재생 중에도 정적 그림 유지")
        page.evaluate("() => document.querySelectorAll('.tl-btn')[0].click()")
        page.click("#playBtn")
        page.wait_for_timeout(900)
        g1 = page.evaluate(FIG); s1 = state(page)
        page.wait_for_timeout(1500)
        g2 = page.evaluate(FIG); s2 = state(page)
        check("운동 중 그림 동일(움직이지 않음)", g1["src"] == g2["src"], g1["src"])
        check("타이머 진행 중", s1["running"] and s2["remain"] < s1["remain"], f"{s1['remain']}→{s2['remain']}")
        check("동작 이름 표시", page.inner_text("#stepName").strip().startswith("Lymphatic Hop"), page.inner_text("#stepName"))
        page.screenshot(path=str(OUT / "v6-running.png"))

        print("\n[4] 8곡 MP3 · 자동 전환 · 알림음")
        tr = page.evaluate("() => window.__lymph.tracks")
        check("곡 8개 정의", len(tr) == 8, str(len(tr)))
        check("8곡 모두 60초 이상", all(t["dur"] >= 60 for t in tr), str([t["dur"] for t in tr]))
        au = audio(page)
        check("음악 재생 중", au["playing"] is True, json.dumps(au, ensure_ascii=False)[:300])
        check("실제 MP3 재생(audio/*.mp3)", au["src"].endswith(".mp3") and au["src"] != "silence.mp3", au["src"])
        mp = page.evaluate(MP3_PROBE, au["src"])
        check("MP3 헤더 정상(ID3)", mp.get("ok"), str(mp))
        check("다음 곡 미리 버퍼링", au["preloaded"].endswith(".mp3") and au["preloaded"] != au["src"], au["preloaded"])
        before = au["track"]; before_step = state(page)["step"]
        page.evaluate("() => window.__lymph.skip(400)")   # 동작 종료 시점으로 → 자동으로 다음 동작
        page.wait_for_timeout(1200)
        au2 = audio(page); st2 = state(page)
        check("동작 종료 시 다음 동작으로 자동 진행", st2["step"] == before_step + 1, f"{before_step}→{st2['step']}")
        check("동작 전환 시 곡 자동 전환", au2["track"] != before and au2["playing"], f"{before}→{au2['track']}")
        check("동작 전환 알림음(chime) 재생", "chime" in " ".join(au2["sfxLog"]), str(au2["sfxLog"]))
        for nm in ["funk.mp3", "house.mp3", "disco.mp3", "morning.mp3", "latin.mp3", "synthwave.mp3", "tropical.mp3", "swing.mp3"]:
            r = page.evaluate(MP3_PROBE, nm)
            check(f"음원 파일 {nm}", r.get("ok"), str(r))
        for nm in ["chime.mp3", "tick.mp3", "fanfare.mp3"]:
            r = page.evaluate(MP3_PROBE, nm)
            check(f"알림음 {nm}", r.get("ok"), str(r))

        print("\n[5] 레이아웃 · 콘솔 · PWA")
        for w, h in [(360, 780), (390, 844), (430, 932)]:
            c = context(w, h)
            pg = new_page(c, errors, failed, requests)
            boot(pg, BASE + "/index.html")
            m = metrics(pg)
            check(f"{w}×{h} 가로 넘침 0px", m["sw"] <= m["iw"] and not m["over"], json.dumps(m, ensure_ascii=False))
            check(f"{w}×{h} 한 화면에 들어감", m["sh"] <= m["ih"] + 1, f"scrollH={m['sh']} innerH={m['ih']}")
            c.close()
        sw = page.evaluate("""async () => {
            const r = await fetch('sw.js'); const t = await r.text();
            return (t.match(/lymph-timer-v\\d+/) || [''])[0];
        }""")
        check("서비스 워커 캐시 v6", sw == "lymph-timer-v6", sw)
        check("콘솔 오류 0건", not errors, str(errors[:3]))
        check("실패 요청 0건", not failed, str(failed[:3]))

        browser.close()
    httpd.shutdown()

    ok = sum(1 for r in results if r[0])
    print(f"\n=== {ok}/{len(results)} 통과 · {time.time()-t0:.1f}s ===")
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
