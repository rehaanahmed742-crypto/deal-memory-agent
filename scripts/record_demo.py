"""Automated 1080p demo recording of DealMemory + timed event log for voiceover."""
import json, shutil, time
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path("/tmp/opencode/demo-raw")
OUT.mkdir(parents=True, exist_ok=True)
for f in OUT.glob("*.webm"):
    f.unlink()
BASE = "http://127.0.0.1:8901"
events = []
t0 = time.time()


def mark(key):
    events.append({"t": round(time.time() - t0, 2), "key": key})
    print(key, events[-1]["t"])


def pause(page, seconds):
    page.wait_for_timeout(int(seconds * 1000))


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("google-chrome"),
                                headless=True, args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 1920, "height": 1080},
                              record_video_dir=str(OUT), record_video_size={"width": 1920, "height": 1080})
    page = ctx.new_page()
    mark("intro")
    page.goto(BASE, wait_until="networkidle", timeout=60000)
    page.wait_for_function("document.querySelector('#withMem').innerText.includes('LegacySuite')", timeout=60000)
    page.mouse.move(400, 400, steps=20)
    pause(page, 14)

    mark("problem")
    page.locator("#compareBtn").scroll_into_view_if_needed()
    pause(page, 2)
    page.click("#compareBtn")
    page.wait_for_function("document.querySelector('#withMem').innerText.length > 40", timeout=60000)
    pause(page, 20)

    mark("with_memory")
    page.locator("#withMem").scroll_into_view_if_needed()
    page.mouse.move(700, 500, steps=25)
    pause(page, 16)

    mark("brief")
    page.locator("#briefBtn").scroll_into_view_if_needed()
    page.click("#briefBtn")
    page.wait_for_function("document.querySelector('#genOut').innerText.includes('Acme')", timeout=90000)
    pause(page, 12)

    mark("followup")
    page.click("#followBtn")
    page.wait_for_function("document.querySelector('#genOut').innerText.length > 80", timeout=90000)
    pause(page, 8)

    mark("retain")
    page.locator("#addIx textarea").scroll_into_view_if_needed()
    page.click("#addIx textarea")
    page.keyboard.type("CFO Marc approved the budget on 18 Dec after the SOC2 security review passed.", delay=35)
    pause(page, 2)
    page.click("#addIx button")
    page.wait_for_function("document.querySelector('#memories').innerText.includes('18 Dec')", timeout=30000)
    pause(page, 13)

    mark("ask")
    page.locator("#askQ").scroll_into_view_if_needed()
    page.fill("#askQ", "Did the CFO approve budget?")
    page.click("#askBtn")
    page.wait_for_function("document.querySelector('#askOut').innerText.includes('Marc')", timeout=90000)
    pause(page, 11)

    mark("wrap")
    page.locator("#memories").scroll_into_view_if_needed()
    page.mouse.move(1200, 400, steps=20)
    pause(page, 9)
    ctx.close()
    browser.close()

video = next(OUT.glob("*.webm"))
Path("/tmp/opencode/demo-events.json").write_text(json.dumps({"video": str(video), "events": events}, indent=1))
print("VIDEO:", video)
print(json.dumps(events, indent=1))
