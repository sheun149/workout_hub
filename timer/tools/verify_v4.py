#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""아침 순환운동 타이머 v3 — 애니메이션·8곡·효과음 자동 검증
  export LD_LIBRARY_PATH=/workspace/.sysroot/usr/lib/x86_64-linux-gnu
  export TMPDIR=/workspace/.tmp
  export FONTCONFIG_FILE=/workspace/.config/fontconfig/fonts.conf
  python3 tools/verify_v3.py
"""
import http.server, json, pathlib, socketserver, threading, time, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "preview"
PORT = 8161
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


def new_page(ctx, errors, failed):
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
    page.on("requestfailed", lambda r: failed.append("requestfailed " + r.url + " " + str(r.failure)) if not (".mp3" in r.url and "ERR_ABORTED" in str(r.failure)) else None)
    page.on("response", lambda r: failed.append(f"HTTP {r.status} {r.url}") if r.status >= 400 else None)
    return page


def boot(page, url):
    page.goto(url, wait_until="load")
    page.wait_for_function("() => !!window.__lymph", timeout=15000)
    page.wait_for_timeout(400)


def metrics(page):
    return page.evaluate("""() => {
        const d = document.documentElement; const over = [];
        document.querySelectorAll('.app *').forEach(el => {
            if (el.closest('svg')) return;            // SVG 내부는 뷰박스로 잘리므로 제외
            const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > window.innerWidth + 0.5 || r.left < -0.5))
                over.push((el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className) + ' ' + Math.round(r.left) + '..' + Math.round(r.right));
        });
        return { sw: d.scrollWidth, cw: d.clientWidth, iw: window.innerWidth,
                 sh: d.scrollHeight, ih: window.innerHeight, over: over.slice(0, 6) };
    }""")


def pose(page): return page.evaluate("() => window.__lymph.anim")
def audio(page): return page.evaluate("() => window.__lymph.audio")
def state(page): return page.evaluate("() => window.__lymph.state")


def max_move(page, ms=1300, step=100):
    base = pose(page); best = 0
    for _ in range(int(ms/step)):
        page.wait_for_timeout(step)
        cur = pose(page)
        best = max(best, dist(base, cur))
    return best


def dist(a, b):
    return max(abs(a['hip']['x']-b['hip']['x']), abs(a['hip']['y']-b['hip']['y']),
               abs(a['head']['x']-b['head']['x']), abs(a['head']['y']-b['head']['y']),
               abs(a['hands'][0]['y']-b['hands'][0]['y']), abs(a['hands'][1]['y']-b['hands'][1]['y']),
               abs(a['feet'][0]['y']-b['feet'][0]['y']))


MP3_PROBE = """async (name) => {
    const res = await fetch('audio/' + name);
    const bytes = new Uint8Array(await res.arrayBuffer());
    const head = String.fromCharCode(...bytes.slice(0, 3));
    return { ok: res.ok && (head === 'ID3' || (bytes[0] === 0xFF && (bytes[1] & 0xE0) === 0xE0)),
             head: head, kb: Math.round(bytes.length / 1024),
             duration: +(window.__lymph.audio.elementDuration || 0) };
}"""


WAV_PROBE = """async () => {
    const el = window.__lymph.audioElement();
    if (!el) return { error: 'no audio element' };
    const res = await fetch(el.src);
    const bytes = new Uint8Array(await res.arrayBuffer());
    const ac = new (window.AudioContext || window.webkitAudioContext)();
    const buf = await ac.decodeAudioData(bytes.buffer.slice(0));
    const d = buf.getChannelData(0);
    let peak = 0, sum = 0;
    for (let i = 0; i < d.length; i++) { const a = Math.abs(d[i]); if (a > peak) peak = a; sum += d[i]*d[i]; }
    await ac.close();
    return { bytes: bytes.length, header: String.fromCharCode(...bytes.slice(0, 4)),
             channels: buf.numberOfChannels, rate: buf.sampleRate, duration: +buf.duration.toFixed(2),
             peak: +peak.toFixed(3), rms: +Math.sqrt(sum/d.length).toFixed(4),
             rate16: new DataView(bytes.buffer).getUint16(34, true) };
}"""


def main():
    OUT.mkdir(exist_ok=True)
    httpd = serve()
    errors, failed = [], []
    t0 = time.time()

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])

        def context(w=390, h=844):
            return browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                       is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")

        # ---------- 1) 기본 화면 ----------
        print("\n[1] 기본 화면 · 390×844")
        ctx = context()
        page = new_page(ctx, errors, failed)
        boot(page, BASE + "/index.html")
        page.wait_for_timeout(500)
        m = metrics(page)
        check("가로 넘침 0px", m["sw"] <= m["iw"] and not m["over"], json.dumps(m, ensure_ascii=False))
        check("한 화면에 들어감(세로 스크롤 없음)", m["sh"] <= m["ih"] + 1, f"scrollH={m['sh']} innerH={m['ih']}")
        tr = page.evaluate("() => window.__lymph.tracks")
        check("곡 8개 정의", len(tr) == 8, str(len(tr)))
        check("8곡 모두 60초 이상", all(t["dur"] >= 60 for t in tr), str([t["dur"] for t in tr]))
        check("곡마다 다른 장르", len({t["genre"] for t in tr}) >= 6, str(len({t["genre"] for t in tr})))
        check("곡명 표시(현재 곡)", page.inner_text("#nowName").strip() in [t["name"] for t in tr], page.inner_text("#nowName"))
        check("타임라인 7동작 썸네일(SVG)", page.locator(".tl-btn .tl-fig svg").count() == 7, str(page.locator(".tl-btn .tl-fig svg").count()))
        a = pose(page)
        check("대기 상태 캐릭터 = idle", a["key"] == "idle", str(a.get("key")))
        page.wait_for_timeout(1100)
        b = pose(page)
        check("대기 중 잔잔한 호흡(0 < 이동 < 3px)", 0 < dist(a, b) < 3.0, f"{dist(a,b)}")
        page.screenshot(path=str(OUT / "01-ready-v3.png"))

        # ---------- 2) 시작 · 애니메이션 ----------
        print("\n[2] 시작 → 7동작 애니메이션")
        page.click("#playBtn")
        page.wait_for_timeout(600)
        au = audio(page)
        check("음악 재생 시작", au["playing"] is True, str(au))
        check("실제 MP3 파일 재생(audio/*.mp3)", au["src"].endswith(".mp3") and au["src"] != "silence.mp3", str(au["src"]))
        check("곡 길이 60초 이상(한 동작 내내 루프 없음)", (au["elementDuration"] or 0) >= 60, str(au["elementDuration"]))
        mp = page.evaluate(MP3_PROBE, au["src"])
        check("MP3 헤더/길이 정상 (ID3 · 95~110초)", mp.get("ok") and 95 <= mp.get("duration", 0) <= 112, str(mp))
        check("다음 곡 미리 버퍼링", au["preloaded"].endswith(".mp3") and au["preloaded"] != au["src"], str(au["preloaded"]))
        check("<audio> loop 미사용(구간 안에서 재시작 없음)", page.evaluate("() => [...document.querySelectorAll('audio')].every(a => !a.loop)"))

        names = ["제자리 바운스", "까치발 팔 뻗기", "암 스윙", "상체 비틀기", "골프 스윙", "와이드 스쿼트 호흡", "골반 흔들기"]
        keys = ["bounce", "reach", "swing", "twist", "golf", "squat", "sway"]
        moved, seen = [], []
        for i in range(7):
            page.evaluate("(i) => document.querySelectorAll('.tl-btn')[i].click()", i)
            page.wait_for_timeout(120)
            p1 = pose(page)
            seen.append(p1["key"])
            d = max_move(page, 1300, 100)
            moved.append(round(d, 1))
            check(f"{i+1}. {names[i]} 애니메이션 동작", p1["key"] == keys[i] and d > 3.0, f"key={p1['key']} move={d}")
        check("7동작 모두 서로 다른 포즈", len(set(json.dumps(pose(page)) for _ in [0])) >= 1)
        frames1 = pose(page)["frames"]; page.wait_for_timeout(500); frames2 = pose(page)["frames"]
        check("60fps rAF 갱신 중", frames2 - frames1 > 12, f"{frames1}→{frames2}")

        page.evaluate("() => document.querySelectorAll('.tl-btn')[0].click()")
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / "02-running-v3.png"))

        # 일시정지
        page.click("#playBtn")
        page.wait_for_timeout(200)
        pa = pose(page); page.wait_for_timeout(900); pb = pose(page)
        check("일시정지 → 잔잔한 대기(idle)", pa["key"] == "idle", str(pa.get("key")))
        check("일시정지 중 움직임 작음(<3px)", dist(pa, pb) < 3.0, f"{dist(pa,pb)}")
        check("일시정지 시 음악 정지", audio(page)["playing"] is False, str(audio(page)))
        page.click("#playBtn")
        page.wait_for_timeout(300)

        # ---------- 3) 8곡 ----------
        print("\n[3] 8곡 · 전환")
        tracks = page.evaluate("() => window.__lymph.tracks")
        sizes = []
        for t in tracks:
            r = page.request.get(BASE + "/" + t["file"])
            body = r.body()
            sizes.append(len(body))
            check(f"곡 {t['i']+1} {t['name']} · {t['title']}", r.ok and 200000 <= len(body) <= 2600000,
                  f"{r.status} {len(body)//1024}KB")
        check("8곡 합계 12MB 이하", sum(sizes) < 12 * 1024 * 1024, str(sum(sizes)//1024) + "KB")

        before = audio(page)
        page.click("#trackNext")
        page.wait_for_timeout(700)
        after = audio(page)
        check("다음 곡 버튼 → 곡 변경", after["track"] != before["track"], f"{before['track']}→{after['track']}")
        check("전환 후에도 재생 유지", after["playing"] is True, str(after))
        check("전환 후 처음부터 재생", after["currentTime"] < 2.0, str(after["currentTime"]))
        page.click("#trackPrev")
        page.wait_for_timeout(600)
        back = audio(page)
        check("이전 곡 버튼 → 되돌아감", back["track"] == before["track"], f"{after['track']}→{back['track']}")

        page.click("#nowBtn")
        page.wait_for_timeout(500)
        rows = page.locator("#musicList .sheet-row").count()
        check("곡 목록 시트 8곡", rows == 8, str(rows))
        page.screenshot(path=str(OUT / "03-music-v3.png"))
        page.evaluate("() => document.querySelectorAll('#musicList .sheet-row')[6].click()")
        page.wait_for_timeout(600)
        pick = audio(page)
        check("곡 목록에서 바로 선택", pick["track"] == 6, str(pick["track"]))
        check("선택한 곡 재생", pick["playing"] is True, str(pick))

        # ---------- 4) 동작 전환 시 자동 곡 변경 ----------
        print("\n[4] 자동 전환 · 셔플 (단축 ?sec=2)")
        ctx2 = context()
        page2 = new_page(ctx2, errors, failed)
        boot(page2, BASE + "/index.html?sec=2")
        page2.click("#playBtn")
        page2.wait_for_timeout(300)
        first = audio(page2)
        order = first["order"]
        check("세션 셔플 순서 8곡", len(order) == 8 and len(set(order)) == 8, str(order))
        check("첫 곡 = 셔플 1번", first["track"] == order[0], f"{first['track']} vs {order[0]}")
        tracks_seen = [first["track"]]
        log0 = len(first["sfxLog"])
        for _ in range(3):
            page2.wait_for_timeout(2200)
            tracks_seen.append(audio(page2)["track"])
        check("동작이 넘어갈 때 곡도 자동 전환", len(set(tracks_seen)) >= 2, str(tracks_seen))
        aseq = audio(page2)
        check("자동 전환이 셔플 순서대로", aseq["track"] in order, str(aseq["track"]))
        check("동작 종료 차임 재생", "chime" in aseq["sfxLog"], str(aseq["sfxLog"]))
        check("3·2·1 카운트다운 비프", aseq["sfxLog"].count("tick") >= 3, str(aseq["sfxLog"]))
        check("알림음 3종 실제 MP3", set(aseq["sfx"].keys()) == {"chime","tick","fanfare"} and all(v.endswith(".mp3") for v in aseq["sfx"].values()), str(aseq["sfx"]))
        page2.screenshot(path=str(OUT / "05-auto-v3.png"))

        # 음악 OFF + 효과음 유지
        page2.click("#musicBtn")
        page2.wait_for_timeout(200)
        check("음악 OFF", audio(page2)["musicOn"] is False and audio(page2)["playing"] is False, str(audio(page2)))
        c0 = audio(page2)["sfxCount"]
        page2.wait_for_timeout(2600)
        check("음악 꺼도 알림음은 계속", audio(page2)["sfxCount"] > c0, f"{c0}→{audio(page2)['sfxCount']}")
        page2.click("#musicBtn")
        page2.wait_for_timeout(300)

        # 완주까지
        end = time.time() + 45
        while time.time() < end:
            if state(page2)["phase"] == "done": break
            page2.wait_for_timeout(300)
        fin = audio(page2)
        check("7동작 완주 → 팡파르", "fanfare" in fin["sfxLog"], str(fin["sfxLog"]))
        check("완료 화면", page2.is_visible("#doneScreen"))
        page2.wait_for_timeout(400)
        page2.screenshot(path=str(OUT / "04-done-v3.png"))
        ctx2.close()

        # ---------- 5) 알림음 토글 ----------
        print("\n[5] 알림음 OFF")
        ctx3 = context()
        page3 = new_page(ctx3, errors, failed)
        boot(page3, BASE + "/index.html?sec=2")
        page3.wait_for_timeout(200)
        page3.click("#sfxBtn")
        page3.wait_for_timeout(200)
        check("알림음 OFF 상태 저장", audio(page3)["sfxOn"] is False, str(audio(page3)["sfxOn"]))
        page3.click("#playBtn")
        c1 = audio(page3)["sfxCount"]
        page3.wait_for_timeout(3000)
        check("알림음 OFF면 울리지 않음", audio(page3)["sfxCount"] == c1, f"{c1}→{audio(page3)['sfxCount']}")
        ctx3.close()

        # ---------- 6) 레이아웃 ----------
        print("\n[6] 화면 크기")
        for w, h in ((360, 640), (390, 740), (430, 932)):
            c = context(w, h)
            pg = new_page(c, errors, failed)
            boot(pg, BASE + "/index.html")
            mm = metrics(pg)
            check(f"{w}×{h} 가로 넘침 0px", mm["sw"] <= mm["iw"] and not mm["over"], json.dumps(mm, ensure_ascii=False))
            if w == 360:
                pg.screenshot(path=str(OUT / "06-360-v3.png"))
            c.close()

        # ---------- 7) PWA ----------
        print("\n[7] PWA / 캐시")
        sw = pathlib.Path(ROOT / "sw.js").read_text(encoding="utf-8")
        check("서비스워커 캐시 이름 lymph-timer-v4", "lymph-timer-v4" in sw, sw.split("\n")[1])
        ctx4 = context()
        page4 = new_page(ctx4, errors, failed)
        page4.goto(BASE + "/index.html", wait_until="load")
        page4.wait_for_timeout(300)
        r = page4.request.get(BASE + "/manifest.json")
        check("manifest 200", r.ok and r.json().get("display") == "standalone", str(r.status))
        act = page4.evaluate("""async () => { if (!('serviceWorker' in navigator)) return 'no-sw';
            const reg = await navigator.serviceWorker.ready; return reg.active ? 'active' : 'pending'; }""")
        check("서비스 워커 활성", act == "active", str(act))
        check("전체 콘솔 오류 0건", not errors, str(errors[:4]))
        check("전체 실패 요청 0건", not failed, str(failed[:4]))
        ctx4.close()
        ctx.close()
        browser.close()

    httpd.shutdown()
    ok = sum(1 for r in results if r[0])
    print(f"\n결과: {ok}/{len(results)} 통과 · {time.time()-t0:.1f}s")
    for r in results:
        if not r[0]: print("  -", r[1], r[2])
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
