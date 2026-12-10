from app.consistency import consistency


def test_matches_dashboard_case():
    r = consistency([190.90, -392.64])
    assert r["profit_needed"] == 583.54
    assert not r["passes"]


def test_passes_at_exactly_half():
    r = consistency([100, 100])
    assert r["passes"] and r["score_pct"] == 50.0