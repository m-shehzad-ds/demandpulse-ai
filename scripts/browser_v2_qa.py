"""Real local Chrome QA: every V2 page at desktop and mobile, exports and input actions."""
from pathlib import Path
import os,json,csv,io
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
EVID=ROOT/"evidence"/"v2_screenshots";EVID.mkdir(parents=True,exist_ok=True)
URL=os.getenv("DEMANDPULSE_URL","http://127.0.0.1:8501")
pages=[("Overview","Forecasting with honest evidence","01_overview"),
       ("Demand diagnostics","Why was forecasting difficult?","02_diagnostics"),
       ("Product forecast","Explain product forecasts","03_forecast"),
       ("Model comparison","A fair model comparison","04_comparison"),
       ("Uncertainty","Measure uncertainty, not confidence alone","05_uncertainty"),
       ("Inventory scenarios","Stress-test replenishment choices","06_inventory"),
       ("Data lineage","Trace the experiment","07_lineage")]
passed=[];errors=[]
def see(p,h):
    elt=p.get_by_role("heading",name=h,exact=True)
    elt.wait_for(timeout=50000);elt.scroll_into_view_if_needed()
    p.evaluate("document.querySelector('section[data-testid=stMain]')?.scrollTo(0,0); window.scrollTo(0,0)")
    p.wait_for_timeout(450)
def capture(p,h,fn,device):
    see(p,h)
    if p.locator(".js-plotly-plot").count():p.locator(".js-plotly-plot").first.wait_for()
    assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth+2"),h
    assert p.locator('[data-testid="stException"]').count()==0,h
    p.screenshot(path=str(EVID/f"{fn}_{device}.png"),animations="disabled")
    passed.append(f"{device}: {h} rendered, root width passed")
def download(p,button):
    with p.expect_download() as d:p.get_by_role("button",name=button,exact=True).click()
    return Path(d.value.path()).read_text()
def mobile_nav(p,label):
    sidebar=p.get_by_test_id("stSidebar")
    box=sidebar.bounding_box()
    if not box or box["x"]<0 or box["width"]<50:
        p.get_by_test_id("stExpandSidebarButton").click(timeout=15000)
        p.wait_for_function("document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().width > 200 && document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().x >= -1")
    sidebar.get_by_text(label,exact=True).click(timeout=15000)
    collapse=p.get_by_test_id("stSidebarCollapseButton")
    if collapse.count() and collapse.first.is_visible():collapse.first.click()
    p.wait_for_timeout(350)
with sync_playwright() as w:
    browser=w.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"),headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
    desktop=browser.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1,accept_downloads=True)
    desktop.on("pageerror",lambda x:errors.append(str(x)))
    desktop.goto(URL,wait_until="domcontentloaded")
    for i,(label,h,fn) in enumerate(pages):
        if i:desktop.get_by_test_id("stSidebar").get_by_text(label,exact=True).click()
        capture(desktop,h,fn,"desktop")
        if label=="Overview":
            s=download(desktop,"Download V2 analytical report")
            assert "Retrospective" in s and "UCI Online Retail" in s
            passed.append("Overview HTML analytical report verified")
        if label=="Product forecast":
            s=download(desktop,"Download V2 SKU forecast CSV");assert len(list(csv.DictReader(io.StringIO(s))))==7
            r=download(desktop,"Download product report");assert "Archive-end forecast" in r
            passed.append("Product CSV seven rows and HTML report verified")
        if label=="Inventory scenarios":
            field=desktop.get_by_role("spinbutton",name="On-hand units")
            if field.count()==0:field=desktop.get_by_role("spinbutton").first
            field.fill("0");field.press("Enter")
            desktop.get_by_test_id("stMetric").filter(has_text="Inventory position").get_by_test_id("stMetricValue").get_by_text("0",exact=True).wait_for(timeout=15000)
            t=list(csv.DictReader(io.StringIO(download(desktop,"Download scenario CSV"))))
            assert len(t)==3 and {x["candidate"] for x in t}=={"V1 incumbent","V2 experimental point","V2 experimental stress"}
            assert "V1 incumbent" in download(desktop,"Download inventory analytical report")
            passed.append("Inventory control readback, three scenario CSV rows, HTML report verified")
    mobile=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
    mobile.on("pageerror",lambda x:errors.append(str(x)))
    mobile.goto(URL,wait_until="domcontentloaded")
    for i,(label,h,fn) in enumerate(pages):
        if i:mobile_nav(mobile,label)
        capture(mobile,h,fn,"mobile")
    browser.close()
assert not errors,errors
print(json.dumps({"browser":"Chromium 158 via Playwright","desktop":"1440x1000","mobile":"390x844","checks":passed,"passed":len(passed),"page_errors":errors},indent=2))
