"""Optional real Chromium QA against the local dashboard. Requires Playwright."""
from pathlib import Path
import os,json,sys,re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
EVID=ROOT/"evidence"/"screenshots"
EVID.mkdir(parents=True,exist_ok=True)
URL=os.environ.get("DEMANDPULSE_URL","http://127.0.0.1:8501")
exe=os.environ.get("CHROMIUM_PATH")
passed=[]
def see(page,heading):
    head=page.get_by_role("heading",name=heading,exact=True)
    head.wait_for(timeout=60_000)
    head.scroll_into_view_if_needed()
    page.evaluate("document.querySelector('section[data-testid=stMain]')?.scrollTo(0,0); window.scrollTo(0,0)")
    page.wait_for_timeout(500)
def capture(page,filename,heading):
    see(page,heading)
    # All test captures are the actual application browser viewport.
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth+2")
    assert page.locator('[data-testid="stException"]').count()==0
    page.screenshot(path=str(EVID/filename),full_page=False,animations="disabled")
    passed.append(f"{heading}: capture and document-width check passed")
with sync_playwright() as p:
    args=["--no-sandbox","--disable-dev-shm-usage"]
    browser=p.chromium.launch(executable_path=exe,args=args,headless=True) if exe else p.chromium.launch(headless=True,args=args)
    page=browser.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1,accept_downloads=True)
    errors=[]
    page.on("pageerror",lambda exc: errors.append(str(exc)))
    page.goto(URL,wait_until="domcontentloaded")
    see(page,"See the demand signal")
    page.locator(".js-plotly-plot").first.wait_for()
    capture(page,"01_overview_desktop.png","See the demand signal")
    for label,heading,filename in [
        ("SKU forecast","Seven-day forecasting","02_sku_forecast_desktop.png"),
        ("Model evaluation","Evaluate before selecting","03_model_evaluation_desktop.png"),
        ("Inventory planner","Plan replenishment","04_inventory_planner_desktop.png"),
        ("Data lineage","Trace every result","05_data_lineage_desktop.png")
    ]:
        page.get_by_text(label,exact=True).click()
        see(page,heading)
        if label in ("SKU forecast","Model evaluation"):
            page.locator(".js-plotly-plot").first.wait_for()
        capture(page,filename,heading)
        if label=="SKU forecast":
            with page.expect_download() as dl:
                page.get_by_role("button",name="Download SKU forecast CSV").click()
            d=dl.value
            text=Path(d.path()).read_text()
            assert len(text.strip().splitlines())==8
            passed.append("SKU forecast CSV download contained header + seven rows")
        if label=="Inventory planner":
            field=page.get_by_role("spinbutton",name="On-hand units")
            if field.count()==0:
                field=page.get_by_role("spinbutton").first
            field.fill("0");field.press("Enter")
            page.get_by_test_id("stMetric").filter(has_text="Inventory position").get_by_test_id("stMetricValue").get_by_text("0",exact=True).wait_for(timeout=15_000)
            page.get_by_text("Scenario triggers replenishment.",exact=False).first.wait_for(timeout=15_000)
            passed.append("Inventory scenario zero stock triggered replenishment")
            with page.expect_download() as dl:
                page.get_by_role("button",name="Download inventory scenario CSV").click()
            contents=Path(dl.value.path()).read_text()
            assert "suggested_order_units" in contents and len(contents.strip().splitlines())==2
            import csv,io
            assert next(csv.DictReader(io.StringIO(contents)))["inventory_position"]=="0"
            passed.append("Inventory CSV download contains scenario record")
    print("Browser page-error events:",errors)
    assert not errors, errors
    mobile=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
    mobile.goto(URL,wait_until="domcontentloaded")
    see(mobile,"See the demand signal")
    capture(mobile,"06_overview_mobile.png","See the demand signal")
    browser.close()
print(json.dumps({"browser":"Chromium via Playwright","desktop":"1440x1000","mobile":"390x844","checks":passed,"passed":len(passed)},indent=2))
