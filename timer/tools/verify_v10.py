#!/usr/bin/env python3
"""v10 시안 검증 + 스크린샷 (Headless Chromium, 390x844, DSF 2)."""
import json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = (ROOT / "index.html").as_uri()
report = {"console_errors": [], "page_errors": [], "failed_requests": [], "checks": {}}

def overflow(pg):
    return pg.evaluate("""() => {
        const w = document.documentElement.clientWidth; const bad = [];
        document.querySelectorAll('body *').forEach(el=>{
          const r = el.getBoundingClientRect();
          if (r.width>0 && (r.right > w + 0.6 || r.left < -0.6)) bad.push(el.className || el.tagName);
        });
        return bad.slice(0,10);
    }""")

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        ctx = b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.on("console", lambda m: report["console_errors"].append(m.text) if m.type=="error" else None)
        pg.on("pageerror", lambda e: report["page_errors"].append(str(e)))
        pg.on("requestfailed", lambda r: report["failed_requests"].append(r.url.split("/")[-1]))
        pg.goto(URL, wait_until="load")
        pg.wait_for_timeout(1200)

        c = report["checks"]
        c["timeline_items"] = pg.eval_on_selector_all("#timeline li", "els=>els.length")
        c["step_name"] = pg.inner_text("#stepName")
        c["step_cue"] = pg.inner_text("#stepCue")
        c["total_pill"] = pg.inner_text("#totalPill")
        c["hero_meta"] = pg.inner_text("#heroMeta")
        c["imgs_ok"] = pg.evaluate("() => [...document.images].filter(i=>i.complete && i.naturalWidth>0).length")
        c["imgs_total"] = pg.evaluate("() => document.images.length")
        c["scrollWidth"] = pg.evaluate("document.documentElement.scrollWidth")
        c["clientWidth"] = pg.evaluate("document.documentElement.clientWidth")
        c["overflow_elems"] = overflow(pg)
        c["app_height"] = pg.evaluate("document.querySelector('.app').getBoundingClientRect().height")
        c["body_scrollHeight"] = pg.evaluate("document.body.scrollHeight")
        c["layout"] = pg.evaluate("""() => {
            const f = document.querySelector('#figure').getBoundingClientRect();
            const r = document.querySelector('#ring').getBoundingClientRect();
            return {figure:{x:Math.round(f.x),y:Math.round(f.y),w:Math.round(f.width),h:Math.round(f.height)},
                    ring:{x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)}};
        }""")
        # 1번 화면 캡처
        pg.screenshot(path=str(ROOT/"preview-1-hop.png"))

        # 6번 (Golf Swing) 화면 — 타임라인 6번 탭
        pg.click("#timeline li:nth-child(6) .tl-btn")
        pg.wait_for_timeout(500)
        c["six_name"] = pg.inner_text("#stepName")
        c["six_cue"] = pg.inner_text("#stepCue")
        c["six_img"] = pg.evaluate("() => document.querySelector('#figureImg').src.split('/').pop()")
        pg.screenshot(path=str(ROOT/"preview-6-golf.png"))
        pg.screenshot(path=str(ROOT.parent/"work/v10/shot-6-golf.png"))

        # 자세 시트
        pg.click("#previewBtn")
        pg.wait_for_timeout(700)
        c["sheet_open"] = pg.eval_on_selector("#sheetWrap","e=>e.classList.contains('is-on')")
        c["sheet_rows"] = pg.eval_on_selector_all("#sheetList .sheet-row","els=>els.length")
        pg.screenshot(path=str(ROOT.parent/"work/v10/shot-sheet.png"))
        pg.click("#sheetClose"); pg.wait_for_timeout(300)

        # 동작 자세히 펼치기
        pg.click("#moreBtn")
        pg.wait_for_timeout(400)
        c["bullets_open"] = pg.eval_on_selector("#stepBullets","e=>!e.hidden")
        c["bullets_text_len"] = pg.evaluate("() => document.querySelector('#stepBullets').innerText.length")
        c["overflow_expanded"] = overflow(pg)
        pg.screenshot(path=str(ROOT.parent/"work/v10/shot-expanded.png"), full_page=True)
        pg.click("#moreBtn"); pg.wait_for_timeout(300)

        # 재생 → 준비 카운트다운 → 운동 진행
        pg.click("#playBtn")
        pg.wait_for_timeout(1200)
        c["phase_prep"] = pg.inner_text("#phaseLabel")
        c["time_prep"] = pg.inner_text("#timeText")
        pg.screenshot(path=str(ROOT.parent/"work/v10/shot-prep.png"))
        pg.wait_for_timeout(2600)
        c["phase_work"] = pg.inner_text("#phaseLabel")
        c["time_work"] = pg.inner_text("#timeText")
        c["audio_playing"] = pg.evaluate("() => window.__lymph.audio.playing")
        c["audio_src"] = pg.evaluate("() => window.__lymph.audio.src")
        c["audio_sfx"] = pg.evaluate("() => window.__lymph.audio.sfx")
        pg.screenshot(path=str(ROOT.parent/"work/v10/shot-running.png"))

        # 휴식 모드 전환 → 총시간
        pg.click("#playBtn"); pg.wait_for_timeout(200)   # 일시정지
        pg.click(".seg-btn[data-mode='interval']"); pg.wait_for_timeout(300)
        c["interval_total"] = pg.inner_text("#totalPill")
        c["interval_meta"] = pg.inner_text("#heroMeta")
        pg.click(".seg-btn[data-mode='continuous']"); pg.wait_for_timeout(200)
        c["cont_total"] = pg.inner_text("#totalPill")

        # 30초짜리 실제 진행 확인 (sec=2 로 단축)
        pg2 = ctx.new_page()
        pg2.on("pageerror", lambda e: report["page_errors"].append(str(e)))
        pg2.on("console", lambda m: report["console_errors"].append(m.text) if m.type=="error" else None)
        pg2.goto(URL + "?sec=2", wait_until="load")
        pg2.wait_for_timeout(700)
        pg2.click("#playBtn")
        pg2.wait_for_timeout(2200)   # 준비 3초 중
        c["fast_prep"] = pg2.inner_text("#phaseLabel")
        pg2.wait_for_timeout(3200)   # 1번 동작 진행/전환
        c["fast_after"] = pg2.evaluate("() => window.__lymph.state")
        pg2.wait_for_timeout(24000)  # 11동작 완주까지 (2초×11 + 준비 3초)
        c["fast_state_end"] = pg2.evaluate("() => window.__lymph.state")
        c["done_open"] = pg2.eval_on_selector("#doneScreen","e=>e.classList.contains('is-on')")
        pg2.screenshot(path=str(ROOT.parent/"work/v10/shot-done.png"))

        # 좁은 폭 확인
        for w,h in [(320,700),(360,800),(430,932)]:
            pgx = ctx.new_page()
            pgx.set_viewport_size({"width":w,"height":h})
            pgx.goto(URL, wait_until="load")
            pgx.wait_for_timeout(500)
            c[f"overflow_{w}"] = overflow(pgx)
            c[f"app_height_{w}"] = pgx.evaluate("document.querySelector('.app').getBoundingClientRect().height")
            c[f"scroll_h_{w}"] = pgx.evaluate("document.documentElement.scrollWidth")
            pgx.screenshot(path=str(ROOT.parent/f"work/v10/shot-{w}.png"))
            pgx.close()
        b.close()

    c = report["checks"]
    report["ok"] = (not report["page_errors"] and not report["console_errors"]
                    and not report["failed_requests"]
                    and c["scrollWidth"] <= c["clientWidth"]
                    and not c["overflow_elems"]
                    and c["timeline_items"] == 11
                    and c["imgs_ok"] == c["imgs_total"])
    (ROOT/"verification-v10.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["ok"] else 1

if __name__ == "__main__":
    sys.exit(main())
