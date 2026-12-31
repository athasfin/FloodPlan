"""Offline and live Chromium smoke test for the standalone dashboard. See README."""
import argparse
import csv
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent


LIVE_URL = "https://athasfin.github.io/FloodPlan/"


def check(browser, width, live):
    page = browser.new_page(viewport={"width": width, "height": 920})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    html = ROOT / "FloodPlan.html"
    response = page.goto(LIVE_URL if live else html.as_uri(), timeout=60000)
    if live:
        assert response is not None and response.status == 200, page.url
        assert page.url == LIVE_URL
        assert response.body() == html.read_bytes(), "Live and committed dashboards differ"
        print(f"HTTP 200, exact match to FloodPlan.html at {page.url}")
    expect(page.locator("#status")).to_contain_text("15 of 35 feasible")
    expect(page.locator("#neighbors .entry")).to_have_count(4)
    expect(page.locator("#gap")).to_contain_text("20/20")
    page.locator("#limit").fill("-1")
    expect(page.locator("#warning")).to_contain_text("Preview only")
    expect(page.locator("#export")).to_be_disabled()
    page.locator("#reset").click()
    expect(page.locator("#map rect")).to_have_count(315)
    expect(page.locator("#kpi .spark")).to_have_count(4)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    expect(page.locator("#vMonth option")).to_have_count(104)
    expect(page.locator("#vNote")).to_contain_text("20 April")
    page.locator("#vSlider").press("Home")
    expect(page.locator("#vValues")).to_contain_text("Missing")
    page.locator("#vMonth").select_option("17")
    page.locator("#vMetric").select_option("oil")
    expect(page.locator("#vValues")).to_contain_text("-14,339.93")
    for name in ("cut","gas","split","liquid"):
        page.locator("#vMetric").select_option(name)
        expect(page.locator("#vPlot svg")).to_have_count(1)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    with page.expect_download() as exported:
        page.locator("#saveVolve").click()
    with exported.value.path().open() as fp:
        rows = list(csv.DictReader(fp))
    assert len(rows)==104 and rows[0]["injected"]=="" and float(rows[1]["injected"])==0
    assert abs(sum(float(r["oil"]) for r in rows)-10037080.61)<.01
    page.locator("#reset").click()
    expect(page.locator("#vMonth")).to_have_value("98")
    expect(page.locator("#candidate option")).to_have_count(1291)
    expect(page.locator("#controlCase option")).to_have_count(20)
    expect(page.locator("#controlsSchedule")).to_contain_text("95.400")
    page.locator("#riskWeight").press("End")
    expect(page.locator("#riskLabel")).to_have_text("100%")
    page.locator("#candidate").select_option("0")
    page.locator("#controlCase").select_option("25")
    expect(page.locator("#controlChart polyline")).to_have_count(3)
    expect(page.locator("#controlCoverage")).to_contain_text("20 tests")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.locator("#reset").click()
    expect(page.locator("#riskLabel")).to_have_text("50%")
    expect(page.locator("#mlId option")).to_have_count(20)
    expect(page.locator("#mlStats")).to_contain_text("0.113%")
    expect(page.locator("#mlInterval")).to_contain_text("14 of 20")
    expect(page.locator("#mlInterval")).to_contain_text("inside")
    page.locator("#mlId").select_option("25")
    page.locator("#mlDay").select_option("3")
    expect(page.locator("#mlValues")).to_contain_text("490,583")
    expect(page.locator("#mlInterval")).to_contain_text("outside")
    sw = page.locator("#mlPred").evaluate("c=>c.toDataURL()")
    page.locator("#mlField").select_option("1")
    page.locator("#mlMetric").select_option("3")
    expect(page.locator("#mlValues")).to_contain_text("bar")
    expect(page.locator("#mlChart polyline")).to_have_count(3)
    assert sw != page.locator("#mlPred").evaluate("c=>c.toDataURL()")
    assert page.locator("#mlRef").evaluate("c=>c.toDataURL()") != page.locator("#mlPred").evaluate("c=>c.toDataURL()")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.locator("#reset").click()
    expect(page.locator("#mlId")).to_have_value("2")
    expect(page.locator("#trace option")).to_have_count(101)
    expect(page.locator("#quantiles")).to_contain_text("503,235")
    expect(page.locator("#chance")).to_contain_text("72 of 100")
    page.locator("#forecastMode").select_option("mc")
    expect(page.locator("#quantiles")).to_contain_text("503,035")
    page.locator("#trace").select_option("54")
    expect(page.locator("#quantiles")).to_contain_text("499,101")
    page.locator("#forecastDay").press("Home")
    expect(page.locator("#chance")).to_contain_text("0 of 100")
    page.locator("#targetOil").fill("19080")
    expect(page.locator("#chance")).to_contain_text("100 of 100")
    for metric in range(7):
        page.locator("#forecastMetric").select_option(str(metric))
        expect(page.locator("#fan polyline")).to_have_count(4)
        expect(page.locator("#distribution rect")).to_have_count(18)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    with page.expect_download() as download:
        page.locator("#saveForecast").click()
    assert download.value.path().read_bytes() == (ROOT/"results/ensemble/forecast.csv").read_bytes()
    page.locator("#reset").click()
    expect(page.locator("#forecastDay")).to_have_value("119")
    expect(page.locator("#testcase option")).to_have_count(37)
    expect(page.locator("#verdict")).to_contain_text("9 of 9")
    page.locator("#observable").select_option("7")
    expect(page.locator("#readout")).to_contain_text("401.29")
    page.locator("#compareday").press("Home")
    expect(page.locator("#when")).to_contain_text("day 30")
    page.locator("#rate").select_option("400")
    page.locator("#split").select_option("60")
    page.locator("#inspect").click()
    expect(page.locator("#testcase")).to_have_value("400_60")
    expect(page.locator("#peer")).to_contain_text("350.60 bar")
    expect(page.locator("#status")).to_contain_text("Over pressure limit")
    page.locator("#best").click()
    expect(page.locator("#split")).to_have_value("40")
    expect(page.locator("#status")).to_contain_text("Within pressure limit")
    page.locator("#play").click()
    expect(page.locator("#time")).not_to_have_value("36")
    page.locator("#play").click()
    expect(page.locator("#play")).to_contain_text("Play")
    for layer in ("sw", "p", "kx", "ky", "ratio", "pv", "phi"):
        page.locator("#layer").select_option(layer)
        expect(page.locator("#map rect")).to_have_count(315)
        expect(page.locator("#mapnote")).not_to_contain_text("NaN")
    expect(page.locator("#mapnote")).to_contain_text("13.1%")
    page.locator("#limit").fill("210")
    expect(page.locator("#best")).to_be_disabled()
    page.locator("#reset").click()
    expect(page.locator("#time")).to_have_value("36")
    expect(page.locator("#split")).to_have_value("40")
    for i in range(9):
        page.locator("#experiment").select_option(str(i))
        expect(page.locator("#labplot svg")).to_have_count(1)
    page.locator("summary").first.click()
    page.locator("#price").fill("0")
    expect(page.locator("#warning")).to_contain_text("shut-in")
    page.locator("#reset").click()
    initial = page.locator("#kpi b").first.inner_text()
    page.locator("#cost").fill("30")
    expect(page.locator("#kpi b").first).not_to_have_text(initial)
    page.locator("#reset").click()
    with page.expect_download() as event:
        page.locator("#export").click()
    with event.value.path().open() as f:
        table = list(csv.DictReader(f))
    assert len(table) == 35
    assert all((float(r["opm_peak_bar"])<=350)==(r["opm_feasible"]=="true") for r in table)
    assert table[0]["rate_m3d"] == "300" and table[0]["north_fraction"] == "0.4"
    assert sum(r["feasible"] == "true" for r in table) == 15
    assert not errors, errors
    mode = "Live" if live else "Offline"
    print(f"{mode} dashboard passed at {width} px")
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Check the public GitHub Pages URL")
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in (1440, 390):
            check(browser, width, args.live)
        browser.close()
