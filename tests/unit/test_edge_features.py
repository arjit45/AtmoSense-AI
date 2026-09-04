from app.pipeline.edge.range_check import check_range
from app.pipeline.edge.missingness import check_missingness

def test_range_check():
    assert check_range(25.0, -80.0, 60.0) is True
    assert check_range(100.0, -80.0, 60.0) is False

def test_missingness():
    assert check_missingness({"t": 20.0, "p": None}) is True
    assert check_missingness({"t": 20.0, "p": 1013.25}) is False
