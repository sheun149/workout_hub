#!/usr/bin/env python3
"""순환운동 타이머 v9 검증 — 11동작 30초 · PWA · 아이콘 (Headless Chromium, 390x844 DSF2).

로컬 HTTP 서버로 띄워 서비스 워커·매니페스트·아이콘까지 실제로 확인합니다.
"""
import json, os, pathlib, subprocess, sys, time, socket
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = 8765
BASE = f"http://127.0.0.1:{PORT}/"
MOVES = ["Hop","Body Wave","Arm Swing","Trunk Twist","High Twist","Golf Swing","March","Plié","Punches","Kicks","Curtsey"]

report = {"console_errors": [], "page_errors": [], "failed_requests": [], "checks": {}, "http": {}}

def serve():
    p = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"],
                         cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", PORT), timeout=0.2):
                return p
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("local server did not start")

def main():
    srv = serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
            ctx = b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            pg = ctx.new_page()
            pg.on("console", lambda m: report["console_errors"].append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: report["page_errors"].append(str(e)))
            pg.on("requestfailed", lambda r: report["failed_requests"].append(r.url.split("/")[-1]))

            # --- 정적 파일 HTTP 상태 ---
            for path in ["", "index.html", "manifest.json", "sw.js", "icon-192.png", "icon-512.png",
                         "apple-touch-icon.png", "icon-maskable-512.png", "audio/funk.mp3",
                         "audio/chime.mp3"] + [f"images/{n}" for n in [
                             "01-hop.webp","02-body-wave.webp","03-arm-swing.webp","04-trunk-twist.webp",
                             "05-high-twist.webp","06-golf-swing.webp","07-march.webp","08-plie.webp",
                             "09-punches.webp","10-kicks.webp","11-curtsey.webp"]]:
                r = ctx.request.get(BASE + path)
                report["http"][path or "/"] = r.status

            man = json.loads((ROOT / "manifest.json").read_text())
            report["checks"]["manifest_name"] = man["name"]
            report["checks"]["manifest_icons"] = [i["src"] for i in man["icons"]]
            for i in man["icons"]:
                fp = ROOT / i["src"].lstrip("./")
                report["checks"][f"icon_exists_{i['src']}"] = fp.exists()
            report["checks"]["sw_version"] = (ROOT / "sw.js").read_text().split("VERSION = '")[1].split("'")[0]
            report["checks"]["sw_core_count"] = (ROOT / "sw.js").read_text().count("./images/")

            # --- 첫 화면 ---
            pg.goto(BASE, wait_until="load")
            pg.wait_for_timeout(900)
            report["checks"]["title"] = pg.title()
            report["checks"]["timeline_items"] = pg.eval_on_selector_all("#timeline li", "els=>els.length")
            report["checks"]["timeline_labels"] = pg.eval_on_selector_all("#timeline .tl-btn img", "els=>els.map(i=>i.getAttribute('src'))")
            report["checks"]["first_move"] = pg.inner_text("#titleEn")
            report["checks"]["total_pill"] = pg.inner_text("#totalPill")
            report["checks"]["imgs_ok"] = pg.evaluate("[...document.images].filter(i=>i.complete&&i.naturalWidth>0).length")
            report["checks"]["imgs_total"] = pg.evaluate("document.images.length")
            report["checks"]["clock_initial"] = pg.inner_text("#clockNum")
            report["checks"]["foot"] = pg.inner_text("#foot")
            report["checks"]["overflow_390"] = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            report["checks"]["offenders_390"] = pg.evaluate("""() => {
                const w = document.documentElement.clientWidth, bad = [];
                document.querySelectorAll('body *').forEach(el=>{ const r = el.getBoundingClientRect();
                  if (r.width>0 && (r.right > w + 0.6 || r.left < -0.6)) bad.push(el.className || el.tagName); });
                return bad.slice(0,8); }""")
            report["checks"]["sw_registered"] = pg.evaluate("""async () => {
                if (!('serviceWorker' in navigator)) return 'no-api';
                const regs = await navigator.serviceWorker.getRegistrations();
                return regs.length ? regs[0].active?.scriptURL || regs[0].installing?.scriptURL || 'pending' : 'none'; }""")
            pg.screenshot(path=str(ROOT / "_v9-idle.png"))

            # --- 시작 → 준비 → 동작 ---
            pg.click("#playBtn")
            pg.wait_for_timeout(600)
            report["checks"]["phase_prep"] = pg.inner_text("#phaseChip")
            report["checks"]["play_label_running"] = pg.inner_text("#playLabel")
            pg.wait_for_timeout(3200)
            report["checks"]["phase_work"] = pg.inner_text("#phaseChip")
            report["checks"]["clock_running"] = pg.inner_text("#clockNum")
            report["checks"]["track_playing"] = pg.inner_text("#trackName")
            pg.screenshot(path=str(ROOT / "_v9-running.png"))

            # --- 일시정지 / 다음 / 점프 / 시트 ---
            pg.click("#playBtn")
            pg.wait_for_timeout(300)
            report["checks"]["play_label_paused"] = pg.inner_text("#playLabel")
            pg.click("#nextBtn2"); pg.wait_for_timeout(250)
            report["checks"]["after_next"] = pg.inner_text("#titleEn")
            pg.click("#timeline li:nth-child(6) .tl-btn"); pg.wait_for_timeout(250)
            report["checks"]["after_jump_6"] = pg.inner_text("#titleEn")
            pg.click("#detailBtn"); pg.wait_for_timeout(350)
            report["checks"]["sheet_open"] = pg.eval_on_selector("#sheetWrap", "e=>e.classList.contains('on')")
            report["checks"]["sheet_title"] = pg.inner_text("#shEn")
            pg.click("#shClose"); pg.wait_for_timeout(200)

            # --- 휴식 모드 총 시간 ---
            pg.click(".seg-btn[data-mode='rest']"); pg.wait_for_timeout(200)
            report["checks"]["rest_total"] = pg.inner_text("#totalPill")
            report["checks"]["rest_phase_chip"] = pg.inner_text("#phaseChip")
            pg.click(".seg-btn[data-mode='continuous']"); pg.wait_for_timeout(200)
            report["checks"]["cont_total"] = pg.inner_text("#totalPill")

            # --- 좁은/넓은 화면 넘침 ---
            for w, h in [(320,700),(360,800),(430,932)]:
                pg.set_viewport_size({"width": w, "height": h})
                pg.wait_for_timeout(250)
                report["checks"][f"overflow_{w}"] = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            pg.set_viewport_size({"width": 390, "height": 844})
            pg.wait_for_timeout(200)

            # --- 완주 (sec=1 로 단축) ---
            pg2 = ctx.new_page()
            pg2.on("console", lambda m: report["console_errors"].append(m.text) if m.type == "error" else None)
            pg2.on("pageerror", lambda e: report["page_errors"].append("finish: " + str(e)))
            pg2.on("requestfailed", lambda r: report["failed_requests"].append("finish: " + r.url.split("/")[-1]))
            pg2.goto(BASE + "?sec=1&restsec=1", wait_until="load")
            pg2.wait_for_timeout(500)
            report["checks"]["fast_clock_start"] = pg2.inner_text("#clockNum")
            pg2.click("#playBtn")
            # 준비 3초 + 1초 동작 11개 (+전환) — 넉넉히 22초
            pg2.wait_for_function("() => document.querySelector('#donePanel').classList.contains('on')", timeout=30000)
            pg2.wait_for_timeout(500)
            report["checks"]["done_visible"] = pg2.eval_on_selector("#donePanel", "e=>e.classList.contains('on')")
            report["checks"]["done_items"] = pg2.eval_on_selector_all("#doneList li", "els=>els.length")
            report["checks"]["stats"] = {
                "streak": pg2.inner_text("#stStreak"), "total": pg2.inner_text("#stTotal"), "week": pg2.inner_text("#stWeek")}
            report["checks"]["record_saved"] = pg2.evaluate("() => localStorage.getItem('lymph-timer.v1')")
            report["checks"]["all_done_marks"] = pg2.eval_on_selector_all("#timeline li.is-done", "els=>els.length")
            pg2.screenshot(path=str(ROOT / "_v9-done.png"))
            # 한 번 더 → 초기화
            pg2.click("#againBtn"); pg2.wait_for_timeout(300)
            report["checks"]["after_again_move"] = pg2.inner_text("#titleEn")
            report["checks"]["after_again_phase"] = pg2.inner_text("#phaseChip")

            # --- 동작 이름 순서 확인 ---
            report["checks"]["move_titles"] = pg.evaluate("() => MOVES.map(m=>m.en)")

            b.close()
    finally:
        srv.terminate()
        srv.wait(timeout=5)

    ok_status = all(v == 200 for k, v in report["http"].items())
    ok = (ok_status and not report["page_errors"] and not report["console_errors"]
          and not report["failed_requests"]
          and report["checks"]["timeline_items"] == 11
          and report["checks"]["imgs_ok"] == report["checks"]["imgs_total"]
          and report["checks"]["overflow_390"] <= 0
          and report["checks"]["done_visible"] is True
          and report["checks"]["done_items"] == 11
          and report["checks"]["total_pill"].startswith("11동작")
          and report["checks"]["sw_version"] == "lymph-timer-v9")
    report["ok"] = ok
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
