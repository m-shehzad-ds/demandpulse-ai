from pathlib import Path
from streamlit.testing.v1 import AppTest

def test_all_pages():
    at=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"dashboard"/"app.py"),default_timeout=20)
    at.run()
    assert not at.exception
    for page in ["SKU forecast","Model evaluation","Inventory planner","Data lineage","Overview"]:
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception, page

def test_inventory_max_lead_and_controls():
    at=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"dashboard"/"app.py"),default_timeout=20).run()
    at.sidebar.radio[0].set_value("Inventory planner").run()
    next(s for s in at.slider if s.label=="Lead time (days)").set_value(7).run()
    assert not at.exception
    assert next(s for s in at.selectbox if s.label=="Review window (days)").value==0
    at.number_input[0].set_value(0).run()
    assert not at.exception
