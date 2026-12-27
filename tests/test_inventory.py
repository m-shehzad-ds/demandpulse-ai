import pytest
from demandpulse.inventory import calculate

def test_zero_gap():
    rec=calculate([10]*7,0,100,0,3,2,.95)
    assert rec["reorder_point"]==30 and rec["suggested_order_units"]==0
def test_trigger_true():
    rec=calculate([10]*7,0,15,5,3,2,.95)
    assert rec["reorder_triggered"] and rec["inventory_position"]==20
    assert rec["order_up_to_target"]==50 and rec["suggested_order_units"]==30
def test_exact_trigger_and_review_window():
    rec=calculate([10]*7,0,30,0,3,2,.95)
    assert rec["reorder_triggered"] and rec["suggested_order_units"]==20
@pytest.mark.parametrize("args",[
    ([10]*7,2,0,0,5,3,.95),([10]*7,2,-1,0,3,1,.95),
    ([-1]*7,2,0,0,3,1,.95),([10]*7,2,0,0,0,1,.95),
    ([10]*7,2,0,0,3,1,1.0),([float('nan')]*7,0,0,0,3,1,.95)])
def test_invalid(args):
    with pytest.raises(ValueError):calculate(*args)
