"""Offline Chromium smoke test for the standalone dashboard. See README."""
import csv
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent


def check(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 920})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto((ROOT/"FloodPlan.html").as_uri())
    expect(page.locator("#status")).to_contain_text("16 of 35 feasible")
    expect(page.locator("#map rect")).to_have_count(315)
    expect(page.locator("#kpi .spark")).to_have_count(4)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.locator("#play").click()
    expect(page.locator("#time")).not_to_have_value("36")
    page.locator("#play").click()
    expect(page.locator("#play")).to_contain_text("Play")
    page.locator("#layer").select_option("phi")
    expect(page.locator("#mapnote")).to_contain_text("13.1%")
    page.locator("#limit").fill("210")
    expect(page.locator("#best")).to_be_disabled()
    page.locator("#reset").click()
    expect(page.locator("#time")).to_have_value("36")
    expect(page.locator("#split")).to_have_value("60")
    page.locator("#experiment").select_option("8")
    expect(page.locator("#labplot svg")).to_have_count(1)
    with page.expect_download() as event:
        page.locator("#export").click()
    with event.value.path().open() as f:
        table = list(csv.DictReader(f))
    assert len(table) == 35
    assert table[0]["rate_m3d"] == "400" and table[0]["north_fraction"] == "0.6"
    assert sum(r["feasible"] == "true" for r in table) == 16
    assert not errors, errors
    print(f"Offline dashboard passed at {width} px")
    page.close()


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in (1440, 390):
            check(browser, width)
        browser.close()
