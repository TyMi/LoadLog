"""Ein nicht endlicher Power-Faktor in der Messdatei darf die Serie nicht unaufrufbar machen."""

from datetime import datetime
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from loadlog.api import create_app
from loadlog.lbr import build_lbr


@pytest.mark.parametrize("pf", [float("inf"), float("-inf"), float("nan")])
def test_series_with_non_finite_power_factor_can_be_opened(pf):
    record = {"shot": 1, "taken_at": datetime(2026, 1, 1), "weight_g": 8.0, "v0": 800.0, "ke0": 1.0, "pf": pf,
              "vs": [0.0] * 5, "ds": [0.0] * 5, "kes": [0.0] * 5, "signal": 3}
    buf = BytesIO()
    with ZipFile(buf, "w") as zf:
        zf.writestr("LBR/SR0001/SR0001.lbr", build_lbr(1, [record]))
    client = TestClient(create_app(":memory:"), raise_server_exceptions=False)
    sid = client.post("/api/import", files={"file": ("card.zip", buf.getvalue())}).json()["imported"][0]["id"]

    res = client.get(f"/api/series/{sid}")
    assert res.status_code == 200
    assert res.json()["shots"][0]["power_factor"] is None
    assert res.json()["shots"][0]["v0_ms"] == pytest.approx(800.0)
