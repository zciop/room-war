#!/usr/bin/env python3
"""회의실 예약 전쟁 (room-war) — Playwright E2E 검증.

UI 클릭만으로 스테이지 1~5를 전부 클리어하고(별점·점수 저장 확인),
잘못된 배치 경고, 오버레이·HUD 흐름, localStorage 최고 별점 유지(reload),
콘솔 에러 0, 외부 요청 0, 모바일(390×844) 가로 넘침 없음까지 확인한다.

실행:
    python3 test_e2e.py
산출물:
    test-artifacts/screenshots/*.png  (ROOMWAR_SHOTS_DIR 로 변경 가능)
    test-results.json
"""
import functools
import json
import os
import pathlib
import re
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent
SHOTS = pathlib.Path(os.environ.get("ROOMWAR_SHOTS_DIR", str(ROOT / "test-artifacts" / "screenshots")))
SHOTS.mkdir(parents=True, exist_ok=True)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start_server():
    handler = functools.partial(Quiet, directory=str(ROOT))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/index.html"


RESULTS = []


def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append({"name": name, "pass": ok, "detail": str(detail)[:300]})
    print(("  PASS  " if ok else "  FAIL  ") + name + (f" — {detail}" if detail else ""))
    return ok


def shot(page, name):
    page.screenshot(path=str(SHOTS / f"{name}.png"), full_page=False)


def state(page):
    return page.evaluate("() => window.__roomWar.state()")


def place(page, card_id, room, time_idx):
    page.click(f'.card[data-card="{card_id}"]')
    page.click(f'.cell[data-room="{room}"][data-time="{time_idx}"]')


# 스테이지별 정답 배치 — (카드, 방, 시간index 0..3=10:00,11:00,14:00,15:00)
SOLUTIONS = {
    0: [("m1", "A", 0), ("m2", "B", 0), ("m3", "C", 0)],
    1: [("a", "A", 0), ("b", "B", 2), ("c", "C", 0), ("d", "A", 2)],
    2: [("a", "A", 2), ("b", "B", 0), ("c", "C", 0), ("d", "A", 0), ("e", "A", 3)],
    3: [("d", "A", 0), ("f", "A", 1), ("a", "A", 2), ("e", "A", 3), ("b", "B", 0), ("c", "C", 0)],
    4: [("d", "A", 0), ("b", "B", 0), ("c", "C", 0), ("f", "A", 1), ("a", "A", 2), ("e", "A", 3)],
}
STAGE_NAMES = ["월요일 오전", "화요일 점심", "수요일 회의실 대란", "목요일 겹치는 시간표", "금요일 최종 병기"]
STAGE_IDS = ["s1", "s2", "s3", "s4", "s5"]


def attach_guard(page, origin):
    errors, external = [], []

    def on_console(m):
        if m.type == "error":
            errors.append(m.text)

    page.on("console", on_console)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: external.append(r.url) if not (r.url.startswith(origin) or r.url.startswith("data:")) else None)
    return errors, external


def play_desktop(page, origin):
    errors, external = attach_guard(page, origin)
    page.goto(origin, wait_until="load")
    page.wait_for_timeout(250)

    check("스테이지 pill 5개", page.locator(".stage-pill").count() == 5, page.locator(".stage-pill").count())
    check("시작 HUD 1 / 5", page.inner_text("#hudStage").strip() == "1 / 5", page.inner_text("#hudStage"))
    check("첫 스테이지 pill current", page.locator(".stage-pill.current .num").inner_text() == "1")
    check("초기 별점 none", page.locator(".stage-pill .st.none").count() == 5)

    # ── 잘못된 배치 경고 (스테이지 1: 디자인 리뷰는 빔 필요 → 방음실 B는 불가) ──
    page.click('.card[data-card="m1"]')
    page.click('.cell[data-room="B"][data-time="0"]')
    page.wait_for_timeout(80)
    bad_toast = page.inner_text("#toast")
    check("잘못된 배치: 경고 토스트 + mistakes 1", "빔" in bad_toast and state(page)["mistakes"] == 1, (bad_toast, state(page)["mistakes"]))
    check("잘못된 배치 카드는 bad 클래스", "bad" in (page.get_attribute('.card[data-card="m1"]', "class") or ""), page.get_attribute('.card[data-card="m1"]', "class"))
    # 카드 선택 → 다시 눌러 빼기
    page.click('.card[data-card="m1"]')
    page.wait_for_timeout(60)
    page.click('.card[data-card="m1"]')
    page.wait_for_timeout(60)
    check("배치 취소: placements 비었음", state(page)["placements"] == {}, state(page)["placements"])
    check("오버레이 아직 안 뜸", page.locator("#overlay").is_hidden())

    # ── 스테이지 1~5 클리어 ──
    saved_stars = {}
    for idx in range(5):
        st = state(page)
        check(f"스테이지 {idx+1} 시작: stageIdx {idx} · HUD", st["stageIdx"] == idx and page.inner_text("#hudStage").strip() == f"{idx+1} / 5", (st["stageIdx"], page.inner_text("#hudStage").strip()))
        for (cid, room, t) in SOLUTIONS[idx]:
            place(page, cid, room, t)
            page.wait_for_timeout(40)
        page.wait_for_selector("#overlay:not([hidden])", timeout=3000)
        page.wait_for_timeout(180)
        badge = page.inner_text("#ovBadge")
        title = page.inner_text("#ovTitle")
        aria = page.get_attribute("#ovStars", "aria-label") or ""
        m = re.search(r"별점 (\d)점", aria)
        stars = int(m.group(1)) if m else -1
        score = int(page.inner_text("#ovScore"))
        saved_stars[idx] = stars
        if idx < 4:
            check(f"스테이지 {idx+1}: 오버레이 '{'스테이지 '+str(idx+1)+' 클리어'}'", badge == f"스테이지 {idx+1} 클리어", badge)
            check(f"스테이지 {idx+1}: 별점 1~3 (aria)", stars in (1, 2, 3) and page.locator("#ovStars .on").count() == stars, (aria, page.locator("#ovStars .on").count()))
            check(f"스테이지 {idx+1}: 점수 850 이상 → 3★", score >= 850 and stars == 3, (score, stars))
            check(f"스테이지 {idx+1}: 다음 버튼 라벨", page.inner_text("#ovNext").strip() == "다음 스테이지 →", page.inner_text("#ovNext").strip())
            shot(page, f"stage{idx+1}-clear")
            page.click("#ovNext")
            page.wait_for_timeout(220)
            check(f"스테이지 {idx+1} → {idx+2} 진행: HUD {idx+2} / 5", page.inner_text("#hudStage").strip() == f"{idx+2} / 5" and state(page)["stageIdx"] == idx + 1, (page.inner_text("#hudStage"), state(page)["stageIdx"]))
        else:
            check("최종 스테이지: 오버레이 '전체 스테이지 완주'", "전체 스테이지 완주" in badge, badge)
            check("최종 스테이지: 제목 '예약 전쟁의 승리자!'", title == "예약 전쟁의 승리자!", title)
            check("최종 스테이지: 부제 전체 클리어 문구", "모든 조건을 해결" in page.inner_text("#ovSub"), page.inner_text("#ovSub"))
            check("최종 스테이지: 점수 850 이상 → 3★", score >= 850 and stars == 3, (score, stars))
            check("최종 스테이지: 다음 버튼 '처음부터 다시 보기'", page.inner_text("#ovNext").strip() == "처음부터 다시 보기", page.inner_text("#ovNext").strip())
            check("오버레이 한 줄 문구 포함", "회의실 예약 전쟁" in page.inner_text("#ovLine") and "스테이지 5" in page.inner_text("#ovLine"), page.inner_text("#ovLine"))
            shot(page, "stage5-final")

    # ── 별점 저장 확인 ──
    raw = page.evaluate("() => localStorage.getItem('room-war-v1')")
    saved = json.loads(raw) if raw else {}
    best = saved.get("best", {})
    check("localStorage: 5개 스테이지 모두 best 저장", set(best.keys()) == set(STAGE_IDS), sorted(best.keys()))
    match = all(best.get(STAGE_IDS[i], {}).get("stars") == saved_stars[i] for i in range(5))
    check("localStorage: 저장 별점 == 오버레이 별점 (5개 모두)", match, [(i, saved_stars[i], best.get(STAGE_IDS[i], {}).get("stars")) for i in range(5)])
    check("localStorage: 저장 점수 850 이상", all(best.get(sid, {}).get("score", 0) >= 850 for sid in STAGE_IDS), {k: v.get("score") for k, v in best.items()})
    check("localStorage: last == 4", saved.get("last") == 4, saved.get("last"))

    # pill 별점 표시 갱신
    pill_stars = [page.locator(".stage-pill").nth(i).locator(".st").inner_text().strip() for i in range(5)]
    check("pill 별점 표시 ★ 갱신", all(ps.count("★") == saved_stars[i] for i, ps in enumerate(pill_stars)), pill_stars)

    # ── 최종 버튼: 처음부터 다시 보기 → 스테이지 1 ──
    page.click("#ovNext")
    page.wait_for_timeout(220)
    check("'처음부터 다시 보기' → stage 0 · 오버레이 닫힘", state(page)["stageIdx"] == 0 and page.locator("#overlay").is_hidden() and page.inner_text("#hudStage").strip() == "1 / 5", (state(page)["stageIdx"], page.inner_text("#hudStage")))

    # pill을 눌러 마지막 스테이지로 돌아간 뒤 reload → 진행·별점 유지
    page.locator(".stage-pill").nth(4).click()
    page.wait_for_timeout(200)
    check("stage pill 클릭 → 스테이지 5 이동", state(page)["stageIdx"] == 4 and page.inner_text("#hudStage").strip() == "5 / 5", page.inner_text("#hudStage"))
    page.reload(wait_until="load")
    page.wait_for_timeout(250)
    reloaded = state(page)
    check("reload 후 마지막 스테이지(5) 유지", reloaded["stageIdx"] == 4 and page.inner_text("#hudStage").strip() == "5 / 5", (reloaded["stageIdx"], page.inner_text("#hudStage")))
    aria_labels = [page.locator(".stage-pill").nth(i).get_attribute("aria-label") or "" for i in range(5)]
    check("reload 후 pill aria-label에 최고 별점 표시", all(f"최고 별점 {saved_stars[i]}" in aria_labels[i] for i in range(5)), aria_labels)
    check("reload 후 stars 표시 유지", all(page.locator(".stage-pill").nth(i).locator(".st").inner_text().count("★") == saved_stars[i] for i in range(5)))

    # pill을 눌러 스테이지 3으로 이동 확인
    page.locator(".stage-pill").nth(2).click()
    page.wait_for_timeout(200)
    check("stage pill 클릭 → 스테이지 3 이동", state(page)["stageIdx"] == 2 and page.inner_text("#hudStage").strip() == "3 / 5", page.inner_text("#hudStage"))

    check("콘솔 에러 0", len(errors) == 0, errors[:3])
    check("외부 요청 0", len(external) == 0, external[:3])


def play_mobile(browser, origin):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    errors, external = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("request", lambda r: external.append(r.url) if not (r.url.startswith(origin) or r.url.startswith("data:")) else None)
    page.goto(origin, wait_until="load")
    page.wait_for_timeout(250)
    check("모바일: 스테이지 pill 5개", page.locator(".stage-pill").count() == 5)
    page.locator('.card[data-card="m1"]').tap()
    page.locator('.cell[data-room="A"][data-time="0"]').tap()
    page.wait_for_timeout(80)
    page.locator('.card[data-card="m2"]').tap()
    page.locator('.cell[data-room="B"][data-time="0"]').tap()
    page.wait_for_timeout(80)
    page.locator('.card[data-card="m3"]').tap()
    page.locator('.cell[data-room="C"][data-time="0"]').tap()
    page.wait_for_selector("#overlay:not([hidden])", timeout=3000)
    page.wait_for_timeout(150)
    check("모바일: 스테이지 1 클리어 오버레이", page.inner_text("#ovBadge") == "스테이지 1 클리어", page.inner_text("#ovBadge"))
    check("모바일: 가로 넘침 없음", page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]"))
    shot(page, "mobile-clear")
    page.locator("#ovNext").tap()
    page.wait_for_timeout(200)
    check("모바일: 다음 스테이지 → 2 / 5", page.inner_text("#hudStage").strip() == "2 / 5", page.inner_text("#hudStage"))
    check("모바일: 에러 0 · 외부 요청 0", not errors and not external, (errors[:2], external[:2]))
    ctx.close()


SRV, URL = start_server()
ORIGIN = URL.rsplit("/index.html", 1)[0] + "/"

from playwright.sync_api import sync_playwright  # noqa: E402

try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        try:
            play_desktop(page, ORIGIN)
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check("데스크톱 경로 예외 없이 완료", False, repr(exc)[:200])
        ctx.close()
        try:
            play_mobile(browser, ORIGIN)
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check("모바일 경로 예외 없이 완료", False, repr(exc)[:200])
        browser.close()
finally:
    SRV.shutdown()

passed = sum(1 for r in RESULTS if r["pass"])
failed = len(RESULTS) - passed
(ROOT / "test-results.json").write_text(json.dumps({"passed": passed, "total": len(RESULTS), "failed": failed, "results": RESULTS}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\n== {passed}/{len(RESULTS)} PASS · {failed} FAIL ==")
sys.exit(1 if failed else 0)
