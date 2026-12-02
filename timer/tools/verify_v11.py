#!/usr/bin/env python3
"""v11 검증 — 운동허브 타이머 탭 + 순환운동 타이머 (10곡 연속 재생 · 알림음 1번 · 음소거).
로컬 HTTP 서버를 띄우고 Headless Chromium(390x844, DSF2)으로 실제 재생 상태까지 확인한다."""
import functools, http.server, json, pathlib, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent   # repos/workout_hub
OUT = ROOT / "preview"
report = {}

class Quiet(http.server.SimpleHTTPRequestHandler):
    """Range 지원 — 오디오 탐색(seek)과 ended 이벤트를 실제로 확인하기 위해."""
    def log_message(self, *a):
        pass

    def send_head(self):
        rng = self.headers.get("Range")
        if not rng or not rng.startswith("bytes="):
            return super().send_head()
        path = self.translate_path(self.path)
        import os
        if os.path.isdir(path):
            return super().send_head()
        try:
            f = open(path, "rb")
        except OSError:
            self.send_error(404, "File not found")
            return None
        size = os.fstat(f.fileno()).st_size
        try:
            spec = rng.split("=", 1)[1].split(",")[0].strip()
            a, _, b = spec.partition("-")
            start = int(a) if a else 0
            end = int(b) if b else size - 1
        except ValueError:
            f.close()
            self.send_error(400, "Bad Range")
            return None
        start = max(0, start)
        end = min(size - 1, end)
        if start > end:
            f.close()
            self.send_error(416, "Range Not Satisfiable")
            return None
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        f.seek(start)
        return _Limited(f, end - start + 1)


class _Limited:
    def __init__(self, f, n):
        self.f, self.n = f, n

    def read(self, amt=None):
        if self.n <= 0:
            return b""
        if amt is None or amt > self.n:
            amt = self.n
        data = self.f.read(amt)
        self.n -= len(data)
        return data

    def close(self):
        self.f.close()


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{PORT}"

def overflow(pg):
    return pg.evaluate("""() => {
        const w = document.documentElement.clientWidth; const bad = [];
        document.querySelectorAll('body *').forEach(el=>{
          const r = el.getBoundingClientRect();
          if (r.width>0 && (r.right > w + 0.6 || r.left < -0.6)) bad.push((el.className||el.tagName)+'');
        });
        return bad.slice(0,8);
    }""")

def audio_state(pg, sel):
    return pg.evaluate("""(sel) => {
        const a = document.querySelector(sel);
        if (!a) return null;
        return { paused:a.paused, muted:a.muted, volume:+a.volume.toFixed(2),
                 t:+a.currentTime.toFixed(2), dur: (isFinite(a.duration)? +a.duration.toFixed(2): null),
                 src: (a.currentSrc||a.src||'').split('/').slice(-1)[0] };
    }""", sel)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True)

    # ---------------- 1) 순환운동 타이머 ----------------
    t = report["timer"] = {"console": [], "pageerror": [], "checks": {}}
    pg = ctx.new_page()
    pg.on("console", lambda m: t["console"].append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: t["pageerror"].append(str(e)))
    pg.goto(f"{BASE}/timer/?sec=2", wait_until="load")
    pg.wait_for_timeout(1200)
    c = t["checks"]
    c["build"] = pg.evaluate("() => window.__lymph.build")
    c["now_name"] = pg.inner_text("#nowName")
    c["now_btn_aria"] = pg.get_attribute("#nowBtn", "aria-label")
    c["sheet_title"] = pg.inner_text("#musicTitle")
    pg.click("#nowBtn")
    pg.wait_for_timeout(450)
    c["music_rows"] = pg.eval_on_selector_all("#musicList .sheet-row", "els=>els.length")
    c["music_titles"] = pg.eval_on_selector_all("#musicList .sheet-row .r-txt b", "els=>els.map(e=>e.textContent)")
    pg.click("#musicClose")
    pg.wait_for_timeout(400)
    c["sfx"] = pg.evaluate("() => window.__lymph.audio.sfx")
    c["order_len"] = pg.evaluate("() => window.__lymph.audio.order.length")

    # 재생 시작
    pg.click("#playBtn")
    pg.wait_for_timeout(4200)   # 3초 준비 + 2초 동작 1칸
    a1 = pg.evaluate("() => window.__lymph.audio")
    c["after_start"] = {k: a1[k] for k in ("playing", "track", "trackName", "src", "musicOn", "sfxOn")}
    c["step_after_start"] = pg.evaluate("() => window.__lymph.state.step")

    # 곡 끝(ended) → 다음 곡 자동 재생 (실제로 끝까지 재생시켜 확인)
    c["seek"] = pg.evaluate("""() => {
        const out = [];
        ['bgmA','bgmB'].forEach(id => {
          const a = document.getElementById(id);
          if (a && !a.paused) { try { a.currentTime = a.duration - 1.0; out.push(id+':'+a.currentTime.toFixed(1)+'/'+a.duration.toFixed(1)); }
                                 catch (e) { out.push(id+' ERR '+e.message); } }
        });
        return out;
    }""")
    pg.wait_for_timeout(3400)
    a2 = pg.evaluate("() => window.__lymph.audio")
    c["after_ended"] = {k: a2[k] for k in ("playing", "track", "trackName", "src")}
    c["track_advanced"] = a2["track"] != a1["track"]

    # 동작이 바뀌어도 곡은 그대로 (연속 재생)
    pg.evaluate("() => { const a=['bgmA','bgmB'].map(i=>document.getElementById(i)).find(x=>x && !x.paused); if(a) a.currentTime = 3; }")
    before = pg.evaluate("() => window.__lymph.audio.track")
    st_before = pg.evaluate("() => window.__lymph.state.step")
    pg.evaluate("() => window.__lymph.skip(150)")
    pg.wait_for_timeout(1200)
    pg.evaluate("() => window.__lymph.skip(150)")
    pg.wait_for_timeout(1500)
    after = pg.evaluate("() => window.__lymph.audio.track")
    st_after = pg.evaluate("() => window.__lymph.state.step")
    c["track_kept_across_steps"] = {"same_track": before == after, "step_before": st_before, "step_after": st_after}
    c["sfx_log_has_chime"] = "chime" in pg.evaluate("() => window.__lymph.audio.sfxLog")
    # 수동 다음 곡 버튼은 그대로 동작 (곡을 새로 시작)
    t_before = pg.evaluate("() => window.__lymph.audio.track")
    pg.click("#trackNext")
    pg.wait_for_timeout(900)
    c["manual_next"] = {"before": t_before, "after": pg.evaluate("() => window.__lymph.audio.track"),
                        "playing": pg.evaluate("() => window.__lymph.audio.playing")}
    c["overflow"] = overflow(pg)
    pg.screenshot(path=str(OUT / "music-v11-timer.png"))
    pg.close()

    # ---------------- 2) 운동허브 타이머 탭 ----------------
    h = report["hub"] = {"console": [], "pageerror": [], "checks": {}}
    pg = ctx.new_page()
    pg.on("console", lambda m: h["console"].append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: h["pageerror"].append(str(e)))
    pg.goto(f"{BASE}/index.html", wait_until="load")
    pg.wait_for_timeout(900)
    pg.click('[data-act="tab"][data-view="timer"]')
    pg.wait_for_timeout(600)
    c = h["checks"]
    c["mute_text"] = pg.inner_text("#tmMute")
    c["now_text"] = pg.inner_text("#tmNow")
    c["audio_elems"] = pg.evaluate("() => [...document.querySelectorAll('audio')].map(a=>a.id+':'+(a.src.slice(0,22)))")
    c["bell_src_head"] = pg.evaluate("() => (document.getElementById('sfxBell')||{}).src?.slice(0,26) || null")

    # 알림음 미리 듣기 = 벨 차임
    pg.click('[data-act="sfxTest"]')
    pg.wait_for_timeout(350)
    c["bell_play"] = audio_state(pg, "#sfxBell")

    # 시작 → 음악 재생
    pg.click("#tmToggle")
    pg.wait_for_timeout(1600)
    c["music_after_start"] = audio_state(pg, "#tmMusic")
    c["tm_now_running"] = pg.inner_text("#tmNow")
    c["toggle_label"] = pg.inner_text("#tmToggle")
    pg.screenshot(path=str(OUT / "music-v11-hub-timer.png"))

    # 음소거 토글 → 정지 + 저장
    pg.click("#tmMute")
    pg.wait_for_timeout(500)
    c["after_mute"] = {"btn": pg.inner_text("#tmMute"), "now": pg.inner_text("#tmNow"),
                       "audio": audio_state(pg, "#tmMusic"),
                       "ls": pg.evaluate("() => localStorage.getItem('workout-hub:music-muted')")}
    pg.click("#tmMute")
    pg.wait_for_timeout(900)
    c["after_unmute"] = {"btn": pg.inner_text("#tmMute"), "audio": audio_state(pg, "#tmMusic"),
                         "ls": pg.evaluate("() => localStorage.getItem('workout-hub:music-muted')")}

    # 다른 탭을 봐도 음악은 계속
    pg.click('[data-act="tab"][data-view="library"]')
    pg.wait_for_timeout(700)
    c["music_after_tab_change"] = audio_state(pg, "#tmMusic")
    pg.click('[data-act="tab"][data-view="timer"]')
    pg.wait_for_timeout(400)

    # 일시정지 → 음악 정지
    pg.click("#tmToggle")
    pg.wait_for_timeout(500)
    c["after_pause"] = {"toggle": pg.inner_text("#tmToggle"), "audio": audio_state(pg, "#tmMusic")}
    # 이어서 시작 → 같은 곡 계속
    src_before_resume = c["after_pause"]["audio"]["src"]
    pg.click("#tmToggle")
    pg.wait_for_timeout(1000)
    c["after_resume"] = {"audio": audio_state(pg, "#tmMusic"), "same_src": src_before_resume}
    # 초기화 → 음악 정지
    pg.click('[data-act="timerReset"]')
    pg.wait_for_timeout(500)
    c["after_reset"] = {"audio": audio_state(pg, "#tmMusic"), "now": pg.inner_text("#tmNow")}

    # 완료(1세트 5초) → 음악 정지
    for _ in range(8):
        pg.click('[data-act="timerStep"][data-f="work"][data-d="-1"]')
        pg.wait_for_timeout(60)
    for _ in range(4):
        pg.click('[data-act="timerStep"][data-f="sets"][data-d="-1"]')
        pg.wait_for_timeout(60)
    c["settings"] = {"work": pg.inner_text(".tnum[data-f='work']") if False else pg.eval_on_selector(".tnum[data-f='work']", "e=>e.value"),
                     "sets": pg.eval_on_selector(".tnum[data-f='sets']", "e=>e.value")}
    pg.click("#tmToggle")
    pg.wait_for_timeout(1500)
    c["mid_run_music"] = audio_state(pg, "#tmMusic")
    pg.wait_for_timeout(5500)
    c["after_done"] = {"audio": audio_state(pg, "#tmMusic"), "now": pg.inner_text("#tmNow"),
                       "toast": pg.inner_text("#toast"), "toggle": pg.inner_text("#tmToggle")}
    c["overflow"] = overflow(pg)
    pg.screenshot(path=str(OUT / "music-v11-hub-done.png"), full_page=False)
    pg.close()

    # ---------------- 3) 음소거 상태 저장 확인 ----------------
    pg = ctx.new_page()
    pg.goto(f"{BASE}/index.html", wait_until="load")
    pg.wait_for_timeout(800)
    pg.click('[data-act="tab"][data-view="timer"]')
    pg.wait_for_timeout(400)
    pg.click("#tmMute")
    pg.wait_for_timeout(300)
    muted = pg.evaluate("() => localStorage.getItem('workout-hub:music-muted')")
    pg.reload(wait_until="load")
    pg.wait_for_timeout(800)
    pg.click('[data-act="tab"][data-view="timer"]')
    pg.wait_for_timeout(400)
    report["persist"] = {"stored": muted, "mute_text_after_reload": pg.inner_text("#tmMute"),
                         "now_text_after_reload": pg.inner_text("#tmNow")}
    pg.close()
    b.close()

srv.shutdown()
print(json.dumps(report, ensure_ascii=False, indent=1))
