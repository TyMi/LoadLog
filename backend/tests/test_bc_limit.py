"""Unsinnige Distanzen oder Punktmengen dürfen die BC-Berechnung nicht beliebig lange laufen lassen."""

from datetime import datetime

import pytest

from loadlog import ballistics
from loadlog.models import Shot, TrackPoint


def _shot(distances: list[float]) -> Shot:
    track = [TrackPoint(i / 1000, 800.0 - i * 0.01, d, None) for i, d in enumerate(distances)]
    return Shot(number=1, taken_at=datetime(2026, 1, 1), weight_g=8.0, v0_ms=800.0, distances_m=[], velocities_ms=[],
                energy0_j=1.0, energies_j=[], power_factor=None, signal_strength=None, track=track)


@pytest.mark.parametrize("shots", [
    [_shot([0, 10, 20, 1e12])],  # eine riesige Distanz
    [_shot([-1e12, 0, 10, 20])],
    [_shot([i / 1000 for i in range(30_000)])],  # sehr viele Punkte
    [_shot([0, 10, 20, 100])] * 500,  # sehr viele Schüsse
])
def test_excessive_series_is_not_simulated(shots, monkeypatch):
    def never(*args):
        raise AssertionError("Simulation gestartet")

    monkeypatch.setattr(ballistics, "_simulate", never)
    bc = ballistics.series_bc(shots)
    assert bc["g1"] == bc["g7"] == {"n": 0, "avg": None, "sd": None}


def test_large_but_realistic_series_is_still_computed():
    speeds = ballistics._simulate("g1", 0.4, 0.0, 800.0, [float(d) for d in range(5, 155, 5)])
    shot = _shot([0.0])
    shot.track = [TrackPoint(0.0, 800.0, 0.0, None),
                  *(TrackPoint(i / 100, v, float(d), None) for i, (d, v) in enumerate(zip(range(5, 155, 5), speeds, strict=True), 1))]
    bc = ballistics.series_bc([shot] * 20)
    assert bc["g1"]["n"] == 20
    assert bc["g1"]["avg"] == pytest.approx(0.4, abs=0.01)
