"""FRB-080: detection and clean labels must select the same geometry population."""
import pytest

from research.clean_labels.builder import _geometry as clean_geometry
from research.episodes.projectors.detection import _geometry as detection_geometry


@pytest.mark.xfail(strict=True, reason="FRB-080")
@pytest.mark.parametrize("tp", [None, "missing", float("nan")], ids=["none", "missing", "nan"])
def test_invalid_tp_has_identical_population_selection(tp):
    record = dict(entry=100, sl=99, direction="long", timestamp="2024-05-22 00:00:00")
    if tp != "missing":
        record["tp"] = tp
    assert clean_geometry(record) is None
    assert detection_geometry(record) == clean_geometry(record), "projectors selected different unit populations"
