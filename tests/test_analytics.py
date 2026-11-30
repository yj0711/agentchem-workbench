from agentchem.analytics import AnalyticsService

CSV = b"""id,ic50_nm
a,120
b,90
c,12
d,9800
"""


def test_describe():
    svc = AnalyticsService()
    _, rows = svc.parse(CSV)
    stats = {s.name: s for s in svc.describe(rows)}
    assert stats["ic50_nm"].count == 4
    assert stats["ic50_nm"].minimum == 12


def test_best_row_minimize():
    svc = AnalyticsService()
    _, rows = svc.parse(CSV)
    best = svc.best_row(rows, "ic50_nm", maximize=False)
    assert best["id"] == "c"


def test_anomaly_detection():
    svc = AnalyticsService()
    _, rows = svc.parse(CSV)
    anomalies = svc.anomalies(rows, z_thresh=1.4)
    assert any(a.value == 9800 for a in anomalies)
