import pytest
from rootcause import root_cause

@pytest.mark.parametrize("bad, rows, ms, expected", [
    (50, 150, 60, "bad_data"),
    (0, 100000, 900, "volume"),
    (0, 100, 60000, "blocking"),
    (0, 100, 60, "unknown"),
])
def test_root_cause(bad, rows, ms, expected):
    assert root_cause(bad, rows, ms, usual_rows=100, usual_ms=60) == expected