from pathlib import Path
from streamlit.testing.v1 import AppTest
def ui():return AppTest.from_file(str(Path(__file__).resolve().parents[1]/"dashboard"/"app.py"),default_timeout=30).run()
def test_all_v2_pages():
    at=ui()
    assert not at.exception
    for page in ["Demand diagnostics","Product forecast","Model comparison","Uncertainty","Inventory scenarios","Data lineage","Overview"]:
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception,page
def test_v2_inventory_max_lead_and_controls():
    at=ui()
    at.sidebar.radio[0].set_value("Inventory scenarios").run()
    next(s for s in at.slider if s.label=="Lead time (days)").set_value(7).run()
    assert not at.exception
    assert next(s for s in at.selectbox if s.label=="Review window (days)").value==0
    next(s for s in at.number_input if s.label=="On-hand units").set_value(0).run()
    assert not at.exception
    assert next(s for s in at.metric if s.label=="Inventory position").value=="0"
def test_v2_model_controls():
    at=ui()
    at.sidebar.radio[0].set_value("Model comparison").run()
    next(s for s in at.radio if s.label=="Scoring period").set_value("Development selection").run()
    assert not at.exception
    assert next(s for s in at.metric if s.label=="Selected daily WAPE").value=="92.88%"
