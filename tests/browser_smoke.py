"""Playwright integration checks for the static site or a standalone export."""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("file", nargs="?", type=Path, default=Path("web/index.html"))
parser.add_argument("--chromium")
args = parser.parse_args()

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=args.chromium)
    page = browser.new_page(viewport={"width": 1280, "height": 720}, has_touch=True)
    page.set_default_timeout(4000)
    errors = []
    external = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: external.append(req.url) if req.url.startswith("http") else None)
    page.goto(args.file.resolve().as_uri())

    def button(name):
        return page.locator(f'button[data-action="{name}"]')

    def screen(name):
        page.wait_for_function("name => player.session.screen === name", arg=name)

    screen("home")
    assert page.evaluate("player.view.buttons.length") >= 4
    button("help").click()
    screen("help")
    page.keyboard.press("Escape")
    screen("home")
    button("solo").click()
    button("normal").click()
    screen("play")
    assert page.evaluate("player.session.match.level") == "normal"
    page.keyboard.down("a")
    page.wait_for_function("player.session.match.bottom.x < 175")
    page.keyboard.up("a")
    button("pause").click()
    screen("paused")
    button("resume").click()
    screen("play")
    page.evaluate("window.dispatchEvent(new Event('blur'))")
    screen("paused")
    button("home").click()
    button("sound").click()
    assert page.evaluate("player.session.muted") is True
    page.reload()
    screen("home")
    assert page.evaluate("player.session.muted") is True
    page.set_viewport_size({"width": 390, "height": 844})
    button("local").tap()
    screen("play")
    assert page.evaluate("player.session.match.height") == 460
    session = page.context.new_cdp_session(page)
    session.send(
        "Input.dispatchTouchEvent",
        {"type": "touchStart", "touchPoints": [{"id": 1, "x": 60, "y": 300}, {"id": 2, "x": 325, "y": 600}]},
    )
    page.wait_for_function("player.session.match.top.x < 150 && player.session.match.bottom.x > 250")
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_function("player.pointers.size === 0")
    # Simulate the last missed ball, then verify the live event loop transitions.
    page.evaluate("""() => {
        const m = player.session.match;
        m.bottom.lives = 1;
        m.countdown = 0;
        m.ball.y = m.height + 6;
        m.ball.vy = 300;
    }""")
    screen("over")
    button("replay").tap()
    screen("play")
    assert page.evaluate("player.session.match.bottom.lives") == 3
    page.keyboard.press("Space")
    screen("paused")
    button("home").tap()
    screen("home")
    assert not errors, errors
    assert not external, external
    browser.close()
    print("Browser checks passed:", args.file.name)
