#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v12 검증 — 13동작 · 루틴 선택/드래그 편집 · 동작/휴식 시간 설정 · 완주 · 오프라인 캐시.

로컬 HTTP 서버(Range 지원) + Headless Chromium(390x844 DSF2)으로
실제 마우스/터치 드래그, 키보드 입력, localStorage 유지, 타이머 완주까지 확인한다.
"""
import functools
import http.server
import json
import os
import pathlib
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent          # repos/workout_hub/timer
REPO = ROOT.parent                                             # repos/workout_hub
OUT = REPO / "preview"
PORT = 8391
BASE = f"http://127.0.0.1:{PORT}/timer/"

EXPECT_IDS = ['hop', 'wave', 'arm', 'trunk', 'high', 'golf', 'march', 'plie',
              'punches', 'gmsquat', 'sidepush', 'kicks', 'curtsey']
EXPECT_NAMES = ['Hop', 'Body Wave', 'Arm Swing', 'Trunk Twist', 'High Twist', 'Golf Swing',
                'March', 'Plié', 'Punches', 'Good Morning + Squat', 'Side to Push',
                'Kicks', 'Curtsey']

report = {"url": BASE, "console_errors": [], "page_errors": [], "failed_requests": [],
          "checks": {}, "shots": []}


def span(n, w, r):
    s = n * w + (r * (n - 1) if r > 0 else 0)
    return f"{n}동작 · " + (f"{s // 60}분 {s % 60}초" if s >= 60 else f"{s}초")


class Quiet(http.server.SimpleHTTPRequestHandler):
    """Range 지원 — 오디오 탐색이 가능하도록."""

    def log_message(self, *a):
        pass

    def send_head(self):
        rng = self.headers.get("Range")
        if not rng or not rng.startswith("bytes="):
            return super().send_head()
        path = self.translate_path(self.path)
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
            return super().send_head()
        end = min(end, size - 1)
        length = max(0, end - start + 1)
        self.send_response(206)
        self.send_header("Content-type", self.guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(length))
        self.end_headers()
        f.seek(start)
        self._range = (f, length)
        return f


class RangeHandler(Quiet):
    def copyfile(self, source, outputfile):
        rng = getattr(self, "_range", None)
        if not rng:
            return super().copyfile(source, outputfile)
        f, length = rng
        outputfile.write(f.read(length))
        f.close()
        self._range = None


def overflow(pg):
    return pg.evaluate("""() => {
        const w = document.documentElement.clientWidth; const bad = [];
        document.querySelectorAll('body *').forEach(el=>{
          const r = el.getBoundingClientRect();
          if (r.width>0 && (r.right > w + 0.6 || r.left < -0.6)) bad.push((el.id||'')+'|'+(el.className||'')+'|'+el.tagName);
        });
        return bad.slice(0,10);
    }""")


def shot(pg, name):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"v12-{name}.png"
    pg.screenshot(path=str(p))
    report["shots"].append(str(p.relative_to(REPO)))
    return p


def rows(pg):
    return pg.evaluate("""() => [...document.querySelectorAll('#routineList .r-row')].map(li=>({
        id: li.dataset.id,
        on: !li.classList.contains('off'),
        num: (li.querySelector('.r-num')||{}).textContent || '',
        sub: (li.querySelector('.r-sub')||{}).textContent || '',
        name: (li.querySelector('.r-name')||{}).textContent || ''
    }))""")


def time_state(pg):
    return pg.evaluate("() => window.__lymph.time")


def snap(pg):
    return {
        "pill": pg.inner_text("#totalPill"),
        "seg_cont": pg.inner_text("#segCont"),
        "seg_int": pg.inner_text("#segInt"),
        "seg_cont_label": pg.inner_text("#segContLabel"),
        "seg_int_label": pg.inner_text("#segIntLabel"),
        "hero_meta": pg.inner_text("#heroMeta"),
        "work_input": pg.input_value("#workInput"),
        "rest_input": pg.input_value("#restInput"),
        "sum": pg.inner_text("#routineSum"),
        "time": time_state(pg),
        "state": pg.evaluate("() => window.__lymph.state"),
    }


def main():
    handler = functools.partial(RangeHandler, directory=str(REPO))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    c = report["checks"]

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])

        # ---------- 본 검증 ----------
        ctx = browser.new_context(viewport={"width": 390, "height": 844},
                                  device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.on("console", lambda m: report["console_errors"].append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: report["page_errors"].append(str(e)))
        pg.on("requestfailed", lambda r: report["failed_requests"].append(r.url.split("/")[-1]))
        pg.goto(BASE, wait_until="load")
        pg.wait_for_timeout(1200)

        c["title"] = pg.title()
        c["timeline_items"] = pg.eval_on_selector_all("#timeline li", "els=>els.length")
        c["timeline_names"] = pg.evaluate("() => window.__lymph.steps")
        c["initial"] = {
            "routine": pg.evaluate("() => window.__lymph.routine"),
            "pill": pg.inner_text("#totalPill"),
            "hero_meta": pg.inner_text("#heroMeta"),
            "foot": pg.inner_text("#foot"),
            "seg_cont": pg.inner_text("#segCont"),
            "seg_int": pg.inner_text("#segInt"),
            "counter": pg.inner_text("#counter"),
            "time": time_state(pg),
        }
        c["imgs"] = pg.evaluate("""() => ({ total: document.images.length,
            ok: [...document.images].filter(i=>i.complete && i.naturalWidth>0).length })""")
        c["overflow_main"] = overflow(pg)
        c["scrollWidth"] = pg.evaluate("document.documentElement.scrollWidth")
        c["clientWidth"] = pg.evaluate("document.documentElement.clientWidth")
        shot(pg, "01-main")

        # ---------- 루틴 시트 열기 ----------
        pg.click("#routineBtn2")
        pg.wait_for_timeout(420)
        c["sheet_open"] = pg.evaluate("() => !document.getElementById('routineWrap').hidden")
        c["sheet_title"] = pg.inner_text("#routineTitle")
        c["sheet_rows"] = len(rows(pg))
        c["sheet_default"] = {"sum": pg.inner_text("#routineSum"),
                              "work": pg.input_value("#workInput"),
                              "rest": pg.input_value("#restInput"),
                              "work_minus_disabled": pg.evaluate("() => document.getElementById('workMinus').disabled"),
                              "rest_minus_disabled": pg.evaluate("() => document.getElementById('restMinus').disabled")}
        c["sheet_overflow"] = overflow(pg)
        shot(pg, "02-routine-sheet")

        # ---------- 시간 설정 : + 버튼 ----------
        pg.click("#workPlus")
        pg.click("#workPlus")
        pg.wait_for_timeout(200)
        c["work_plus40"] = snap(pg)
        pg.click("#restPlus")
        pg.wait_for_timeout(200)
        c["rest5"] = snap(pg)
        c["rest5_rows_sub"] = sorted({r["sub"] for r in rows(pg)})
        shot(pg, "03-time-set")

        # ---------- 시간 설정 : 키보드 직접 입력 ----------
        pg.fill("#workInput", "45")
        pg.wait_for_timeout(150)
        c["typed45"] = snap(pg)
        pg.fill("#workInput", "400")          # 범위 밖 → 무시
        pg.wait_for_timeout(120)
        c["typed_over"] = {"pill": pg.inner_text("#totalPill"), "time": time_state(pg)}
        pg.press("#workInput", "Tab")         # blur에서 300으로 정리
        pg.wait_for_timeout(200)
        c["typed_over_committed"] = snap(pg)
        pg.fill("#workInput", "1")
        pg.press("#workInput", "Tab")
        pg.wait_for_timeout(200)
        c["typed_under_committed"] = snap(pg)
        # 40초 · 5초로 정리
        pg.fill("#workInput", "40")
        pg.press("#workInput", "Tab")
        pg.wait_for_timeout(150)
        pg.fill("#restInput", "5")
        pg.press("#restInput", "Tab")
        pg.wait_for_timeout(200)
        c["time_final"] = snap(pg)

        # ---------- 최소 1개 가드 ----------
        ids = [r["id"] for r in rows(pg)]
        for sid in ids[1:]:
            pg.click(f"#routineList .r-row[data-id='{sid}'] .r-chk")
            pg.wait_for_timeout(30)
        c["after_all_off"] = {"rows": len(rows(pg)), "on": sum(1 for r in rows(pg) if r["on"]),
                              "sum": pg.inner_text("#routineSum")}
        pg.click(f"#routineList .r-row[data-id='{ids[0]}'] .r-chk")
        pg.wait_for_timeout(150)
        c["guard_last_one"] = {"on": sum(1 for r in rows(pg) if r["on"]),
                               "sum": pg.inner_text("#routineSum"),
                               "toast": pg.inner_text("#toast"),
                               "toast_on": pg.evaluate("() => document.getElementById('toast').classList.contains('is-on')")}
        shot(pg, "04-guard")

        # ---------- 기본 순서 리셋 ----------
        pg.click("#routineReset")
        pg.wait_for_timeout(200)
        c["after_reset"] = {"on": sum(1 for r in rows(pg) if r["on"]),
                            "sum": pg.inner_text("#routineSum"),
                            "first": rows(pg)[0]["id"]}

        # ---------- 체크 해제 → 적용 ----------
        pg.click("#routineList .r-row[data-id='kicks'] .r-chk")
        pg.click("#routineList .r-row[data-id='golf'] .r-chk")
        pg.wait_for_timeout(200)
        c["unchecked_sum"] = pg.inner_text("#routineSum")
        c["unchecked_nums"] = [(r["id"], r["num"]) for r in rows(pg)]
        shot(pg, "05-unchecked")
        pg.click("#routineApply")
        pg.wait_for_timeout(500)
        c["after_apply"] = {
            "routine": pg.evaluate("() => window.__lymph.routine"),
            "timeline": pg.eval_on_selector_all("#timeline li", "els=>els.length"),
            "pill": pg.inner_text("#totalPill"),
            "counter": pg.inner_text("#counter"),
            "sheet_hidden": pg.evaluate("() => document.getElementById('routineWrap').hidden"),
            "toast": pg.inner_text("#toast"),
            "state": pg.evaluate("() => window.__lymph.state"),
        }
        shot(pg, "06-after-apply")

        # ---------- 다시 열어 재선택 ----------
        pg.click("#routineBtn")
        pg.wait_for_timeout(420)
        c["reopen_off_rows"] = [r["id"] for r in rows(pg) if not r["on"]]
        c["reopen_inputs"] = {"work": pg.input_value("#workInput"), "rest": pg.input_value("#restInput")}
        pg.click("#routineList .r-row[data-id='kicks'] .r-chk")
        pg.click("#routineList .r-row[data-id='golf'] .r-chk")
        pg.wait_for_timeout(150)

        # ---------- 드래그로 순서 바꾸기 (목록 맨 위에서 첫 행 → 4번째 자리) ----------
        pg.evaluate("() => { document.getElementById('routineList').scrollTop = 0; }")
        pg.wait_for_timeout(200)
        h = pg.locator("#routineList .r-row").first.locator(".r-handle")
        dest = pg.locator("#routineList .r-row").nth(3)
        hb = h.bounding_box()
        db = dest.bounding_box()
        c["drag_start"] = {"handle": hb, "dest": db}
        pg.mouse.move(hb["x"] + hb["width"] / 2, hb["y"] + hb["height"] / 2)
        pg.mouse.down()
        steps = 14
        for i in range(1, steps + 1):
            y = hb["y"] + (db["y"] + db["height"] * 0.75 - hb["y"]) * i / steps
            pg.mouse.move(hb["x"] + hb["width"] / 2, y)
            pg.wait_for_timeout(18)
        pg.mouse.up()
        pg.wait_for_timeout(260)
        c["after_drag_rows"] = [(r["id"], r["num"]) for r in rows(pg)]
        c["drag_sum"] = pg.inner_text("#routineSum")
        c["drag_overflow"] = overflow(pg)
        shot(pg, "07-after-drag")

        pg.click("#routineApply")
        pg.wait_for_timeout(450)
        c["after_drag_apply"] = {
            "routine": pg.evaluate("() => window.__lymph.routine"),
            "timeline_names": pg.evaluate("() => window.__lymph.steps"),
            "stored": pg.evaluate("() => JSON.parse(localStorage.getItem('lymph-timer.v1')).settings.routine"),
            "stored_settings": pg.evaluate("() => { const s = JSON.parse(localStorage.getItem('lymph-timer.v1')).settings; return {work:s.work, rest:s.rest, mode:s.mode}; }"),
        }

        # ---------- 새로고침 유지 ----------
        pg.reload(wait_until="load")
        pg.wait_for_timeout(1000)
        c["after_reload"] = {
            "routine": pg.evaluate("() => window.__lymph.routine"),
            "timeline": pg.eval_on_selector_all("#timeline li", "els=>els.length"),
            "timeline_names": pg.evaluate("() => window.__lymph.steps"),
            "pill": pg.inner_text("#totalPill"),
            "first_name": pg.inner_text("#stepName"),
            "counter": pg.inner_text("#counter"),
            "time": time_state(pg),
            "seg_cont": pg.inner_text("#segCont"),
            "seg_int": pg.inner_text("#segInt"),
        }
        shot(pg, "08-after-reload")

        # ---------- 타이머가 돌 때 : 남은 시간 확인 + 시간 변경 → 안전 리셋 ----------
        pg.click("#playBtn")
        pg.wait_for_timeout(1400)
        c["running_state"] = pg.evaluate("() => window.__lymph.state")
        pg.click("#routineBtn2")
        pg.wait_for_timeout(400)
        c["hint_while_running"] = pg.inner_text("#routineHint")
        pg.click("#routineList .r-row[data-id='plie'] .r-chk")
        pg.wait_for_timeout(120)
        pg.click("#routineApply")
        pg.wait_for_timeout(500)
        c["after_change_running"] = {
            "state": pg.evaluate("() => window.__lymph.state"),
            "routine": pg.evaluate("() => window.__lymph.routine"),
            "timeline": pg.eval_on_selector_all("#timeline li", "els=>els.length"),
            "play_running_class": pg.evaluate("() => document.getElementById('playBtn').classList.contains('is-running')"),
            "audio_playing": pg.evaluate("() => window.__lymph.audio.playing"),
            "toast": pg.inner_text("#toast"),
        }
        shot(pg, "09-change-while-running")

        # ---------- 타이머가 돌 때 : 동작 시간 변경 → 리셋 + 새 시간 반영 ----------
        pg.click("#playBtn")
        pg.wait_for_timeout(1200)
        c["before_time_change"] = pg.evaluate("() => window.__lymph.state")
        pg.click("#routineBtn2")
        pg.wait_for_timeout(400)
        pg.fill("#workInput", "50")
        pg.press("#workInput", "Tab")
        pg.wait_for_timeout(300)
        c["during_time_change"] = {"state": pg.evaluate("() => window.__lymph.state"),
                                   "time": time_state(pg), "pill": pg.inner_text("#totalPill")}
        pg.click("#routineApply")
        pg.wait_for_timeout(400)
        # 5초로 줄여 한 동작 넘어가며 휴식까지 확인
        pg.click("#routineBtn2")
        pg.wait_for_timeout(400)
        pg.fill("#workInput", "5")
        pg.press("#workInput", "Tab")
        pg.fill("#restInput", "5")
        pg.press("#restInput", "Tab")
        pg.wait_for_timeout(250)
        pg.click("#routineApply")
        pg.wait_for_timeout(300)
        pg.click("#playBtn")
        pg.wait_for_timeout(800)
        c["short_start"] = pg.evaluate("() => window.__lymph.state")
        pg.evaluate("() => window.__lymph.skip(0)")      # 준비 3초 건너뛰기 → 첫 동작
        pg.wait_for_timeout(350)
        c["short_after_skip1"] = pg.evaluate("() => window.__lymph.state")
        pg.evaluate("() => window.__lymph.skip(0)")      # 첫 동작 끝 → 휴식
        pg.wait_for_timeout(350)
        c["short_after_one"] = pg.evaluate("() => window.__lymph.state")
        pg.click("#resetBtn")
        pg.wait_for_timeout(300)

        # ---------- 화면 확인용 : 30초·0초로 되돌리고 터치 드래그 ----------
        pg.click("#routineBtn2")
        pg.wait_for_timeout(420)
        pg.fill("#workInput", "30")
        pg.press("#workInput", "Tab")
        pg.fill("#restInput", "0")
        pg.press("#restInput", "Tab")
        pg.wait_for_timeout(250)
        pg.evaluate("() => { document.getElementById('routineList').scrollTop = 0; }")
        pg.wait_for_timeout(200)
        before = [r["id"] for r in rows(pg)]
        h = pg.locator("#routineList .r-row").first.locator(".r-handle")
        dest = pg.locator("#routineList .r-row").nth(2)
        hb = h.bounding_box()
        db = dest.bounding_box()
        client = ctx.new_cdp_session(pg)
        tx = hb["x"] + hb["width"] / 2
        ty0 = hb["y"] + hb["height"] / 2
        ty1 = db["y"] + db["height"] * 0.8
        client.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": tx, "y": ty0, "id": 1}]})
        for i in range(1, 15):
            yy = ty0 + (ty1 - ty0) * i / 14
            client.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": tx, "y": yy, "id": 1}]})
            pg.wait_for_timeout(18)
        client.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(320)
        after = [r["id"] for r in rows(pg)]
        c["touch_drag"] = {"before": before[:4], "after": after[:4], "changed": after != before,
                           "nums": [r["num"] for r in rows(pg)][:4]}
        shot(pg, "12-touch-drag")
        pg.click("#routineReset")
        pg.wait_for_timeout(250)
        pg.click("#routineApply")
        pg.wait_for_timeout(600)

        # ---------- 미리보기 시트 · 12번 킥 화면 ----------
        pg.click("#previewBtn")
        pg.wait_for_timeout(450)
        c["preview_sheet"] = {
            "title": pg.inner_text("#sheetTitle"),
            "rows": pg.eval_on_selector_all("#sheetList .sheet-row", "els=>els.length"),
            "times": sorted(set(pg.eval_on_selector_all("#sheetList .r-time", "els=>els.map(e=>e.textContent)"))),
        }
        shot(pg, "13-preview-sheet")
        pg.click("#sheetClose")
        pg.wait_for_timeout(420)
        pg.evaluate("() => { const b = document.querySelectorAll('#timeline .tl-btn'); b[11].click(); }")
        pg.wait_for_timeout(450)
        c["step12"] = {"name": pg.inner_text("#stepName"), "cue": pg.inner_text("#stepCue"),
                       "counter": pg.inner_text("#counter"),
                       "img": pg.get_attribute("#figureImg", "src")}
        shot(pg, "14-step-kick")
        pg.click("#resetBtn")
        pg.wait_for_timeout(300)

        # ---------- 서비스 워커 ----------
        pg.wait_for_timeout(400)
        c["service_worker"] = pg.evaluate("""async () => {
            const reg = await navigator.serviceWorker.getRegistration();
            const keys = await caches.keys();
            let cached = [];
            for (const k of keys){
              const cache = await caches.open(k);
              const reqs = await cache.keys();
              cached = reqs.map(r => r.url.split('/').pop());
            }
            return { registered: !!reg, controller: !!navigator.serviceWorker.controller,
                     versions: keys, cached: cached };
        }""")

        # ---------- 좁은 화면 오버플로 ----------
        pg.set_viewport_size({"width": 360, "height": 740})
        pg.wait_for_timeout(350)
        c["narrow_overflow"] = overflow(pg)
        pg.click("#routineBtn")
        pg.wait_for_timeout(420)
        c["narrow_sheet_overflow"] = overflow(pg)
        shot(pg, "10-narrow-360")
        pg.set_viewport_size({"width": 390, "height": 844})
        pg.wait_for_timeout(250)
        ctx.close()

        # ---------- 완주 테스트 (초기 상태 · 1초 모드) ----------
        ctx2 = browser.new_context(viewport={"width": 390, "height": 844},
                                   device_scale_factor=2, is_mobile=True, has_touch=True)
        pg2 = ctx2.new_page()
        pg2.on("console", lambda m: report["console_errors"].append("run:" + m.text) if m.type == "error" else None)
        pg2.on("pageerror", lambda e: report["page_errors"].append("run:" + str(e)))
        pg2.goto(BASE + "?sec=1", wait_until="load")
        pg2.wait_for_timeout(900)
        c["run_start"] = {"routine": pg2.evaluate("() => window.__lymph.routine"),
                          "pill": pg2.inner_text("#totalPill"),
                          "seg_cont": pg2.inner_text("#segCont")}
        pg2.click("#playBtn")
        try:
            pg2.wait_for_selector("#doneScreen.is-on", state="visible", timeout=45000)
            done_ok = True
        except Exception:
            done_ok = False
        c["run_done"] = {
            "visible": done_ok,
            "eyebrow": pg2.inner_text("#doneEyebrow"),
            "title": pg2.inner_text("#doneTitle"),
            "list_rows": pg2.eval_on_selector_all("#doneList .row", "els=>els.length"),
            "list_names": pg2.eval_on_selector_all("#doneList .row > span", "els=>els.map(e=>e.textContent)"),
            "state": pg2.evaluate("() => window.__lymph.state"),
        }
        shot(pg2, "11-done")
        ctx2.close()
        browser.close()

    srv.shutdown()

    s = report["summary"] = {}
    s["timeline_13"] = c["timeline_items"] == 13
    s["order_default"] = c["timeline_names"] == EXPECT_NAMES
    s["images_all"] = c["imgs"]["total"] == c["imgs"]["ok"]
    s["time_default"] = c["sheet_default"]["work"] == "30" and c["sheet_default"]["rest"] == "0"
    s["time_plus"] = (c["work_plus40"]["time"]["work"] == 40
                      and c["work_plus40"]["sum"] == span(13, 40, 0)
                      and c["rest5"]["time"]["rest"] == 5
                      and c["rest5"]["time"]["total"] == 13 * 40 + 12 * 5)
    s["time_typed"] = c["typed45"]["time"]["work"] == 45
    s["time_bounds"] = (c["typed_over_committed"]["time"]["work"] == 300
                        and c["typed_under_committed"]["time"]["work"] == 5)
    s["time_live_top"] = (c["rest5"]["pill"] == c["rest5"]["sum"])
    s["guard_ok"] = c["guard_last_one"]["on"] == 1
    s["apply_ok"] = c["after_apply"]["timeline"] == 11 and c["after_apply"]["pill"] == span(11, 40, 5)
    s["drag_moved"] = c["after_drag_apply"]["routine"]["order"][0] != "hop"
    s["drag_sequence"] = c["after_drag_apply"]["routine"]["active"]
    s["persist_ok"] = (c["after_reload"]["routine"] == c["after_drag_apply"]["routine"]
                       and c["after_reload"]["time"] == c["time_final"]["time"])
    s["running_change_resets"] = (c["after_change_running"]["state"]["running"] is False
                                  and c["after_change_running"]["state"]["step"] == 0)
    s["time_change_resets"] = (c["during_time_change"]["state"]["running"] is False
                               and c["during_time_change"]["state"]["dur"] == 50000)
    s["rest_phase_ok"] = (c["short_after_skip1"]["phase"] == "work"
                           and c["short_after_skip1"]["dur"] == 5000
                           and c["short_after_one"]["phase"] == "rest"
                           and c["short_after_one"]["dur"] == 5000)
    s["touch_drag"] = c["touch_drag"]["changed"]
    s["preview_13"] = (c["preview_sheet"]["rows"] == 13
                        and c["preview_sheet"]["title"] == "오늘의 13동작")
    s["step12_kick"] = (c["step12"]["name"].startswith("Kicks")
                         and "10-kicks" in c["step12"]["img"]
                         and c["step12"]["counter"] == "12 / 13")
    s["sw_v12"] = ("lymph-timer-v12" in c["service_worker"]["versions"]
                   and "12-good-morning-squat.webp" in c["service_worker"]["cached"]
                   and "13-side-push.webp" in c["service_worker"]["cached"])
    s["done_13"] = c["run_done"]["list_rows"] == 13
    s["no_errors"] = not (report["console_errors"] or report["page_errors"])
    s["no_overflow"] = not (c["overflow_main"] or c["sheet_overflow"] or c["drag_overflow"]
                            or c["narrow_overflow"] or c["narrow_sheet_overflow"])

    (ROOT / "verification-v12.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(json.dumps(s, ensure_ascii=False, indent=1))
    print("errors:", report["page_errors"], report["console_errors"], report["failed_requests"])


if __name__ == "__main__":
    main()
