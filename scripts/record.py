"""Run against a disposable workspace. No token is captured in clear text."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

from palimpsest import MemoryClient
from playwright.sync_api import sync_playwright

from backend.app.database import Store
from scripts.demo import demo
from scripts.server import serve


def record():
    out = Path("release")
    out.mkdir(exist_ok=True)
    with TemporaryDirectory() as home:
        store = Store(home)
        store.init()
        with store.tx() as t:
            token = t.issue("ADMIN")
        with (
            serve(store) as url,
            MemoryClient(url, token) as c,
            sync_playwright() as pw,
        ):
            raw = demo(c, False)
            browser = pw.chromium.launch(
                channel=os.getenv("PAL_BROWSER", "msedge"), headless=True
            )
            size = dict(width=1440, height=940)
            ctx = browser.new_context(
                viewport=size, record_video_dir=home, record_video_size=size
            )
            page = ctx.new_page()
            page.set_default_timeout(18000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)

            def click(name):
                page.get_by_role("button", name=name, exact=True).first.click()

            def see(name):
                page.get_by_text(name, exact=True).first.wait_for()
                page.wait_for_timeout(1400)

            page.locator("input").fill(token)
            page.keyboard.press("Enter")
            see("Checkpoint verified")
            page.screenshot(path=str(out / "overview.png"))
            click("Memory Explorer")
            see("Version inspector")
            click("Verify current")
            see("VERIFIED")
            click("Trace")
            page.locator("canvas").first.wait_for(state="attached")
            page.wait_for_timeout(1800)
            page.screenshot(path=str(out / "lineage.png"))
            click("Security Operations")
            see("DENY")
            click("Evaluate proposal")
            page.wait_for_timeout(1800)
            click("Recovery Center")
            page.get_by_label("Version or source ID").fill(raw["source_id"])
            page.get_by_label("Incident reason").fill("Demo bulletin review")
            click("Preview impact")
            see("2 affected · 1 verified roots outside scope")
            assert page.get_by_role("button", name="Commit recovery").is_disabled()
            page.get_by_role("checkbox").check()
            click("Commit recovery")
            see("Recovery recorded")
            assert [v["content"] for v in c.recall("backup")["items"]] == [
                "Backup window on Sundays"
            ]
            click("Verify audit")
            click("Verify chain")
            see("VERIFIED")
            click("Research Lab")
            click("Run 120 cases")
            see("B5 · all")
            click("Configuration")
            see("Public signing key")
            click("Command Center")
            see("Checkpoint verified")
            page.set_viewport_size(dict(width=390, height=844))
            page.wait_for_timeout(700)
            assert page.locator("body").evaluate("(el)=>el.scrollWidth") <= 390
            ctx.close()
            page.video.save_as(str(out / "demo.webm"))
            browser.close()
            assert not errors, errors
            print("Eight pages, confirmation, recall, audit and mobile viewport passed")


if __name__ == "__main__":
    record()
