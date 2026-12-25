"""Unbrauchbare Serien- und Schussnummern im Report sind ein Dateifehler mit Meldung, kein Serverfehler."""

from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from loadlog.api import create_app


def _import(series_no: str, shot_ids: list[str]):
    rows = "".join(f"{i};800;790;01-01-2026;10:00:0{n}\n" for n, i in enumerate(shot_ids))
    report = f"sep=;\nDevice ID;LBR-1;;\nSeries No;{series_no};;\nShot ID;V0;V10;Date;Time\n{rows}"
    buf = BytesIO()
    with ZipFile(buf, "w") as zf:
        zf.writestr("SR0001/SR0001 Report.csv", report.encode("latin-1"))
    client = TestClient(create_app(":memory:"), raise_server_exceptions=False)
    return client.post("/api/import", files={"file": ("card.zip", buf.getvalue())})


@pytest.mark.parametrize("series_no", ["²", "1³", "9" * 30, "9" * 5000])
def test_unusable_series_number_is_reported(series_no):
    res = _import(series_no, ["1"])
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "no_series"


def test_unusable_shot_numbers_are_skipped():
    res = _import("1", ["1", "²", "9" * 30])
    assert res.status_code == 200
    assert res.json()["imported"][0]["number"] == 1
