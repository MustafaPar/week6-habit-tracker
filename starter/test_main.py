from datetime import date

import pytest
from fastapi.testclient import TestClient

from main import app, get_today

client = TestClient(app)


def test_create_and_list_habit():
    r = client.post("/habits", json={"name": "Read 20 minutes"})
    assert r.status_code == 200
    hid = r.json()["id"]
    r2 = client.get("/habits")
    assert r2.status_code == 200
    assert any(h["id"] == hid for h in r2.json())


def test_checkin_flow():
    hid = client.post("/habits", json={"name": "Stretch"}).json()["id"]
    r = client.post(f"/habits/{hid}/checkin", json={"day": "2026-09-22"})
    assert r.status_code == 200
    r2 = client.get(f"/habits/{hid}/checkins")
    assert r2.json() == ["2026-09-22"]


def test_checkin_unknown_habit_404():
    r = client.post("/habits/99999/checkin", json={"day": "2026-09-22"})
    assert r.status_code == 404


FIXED_TODAY = date(2026, 9, 22)


@pytest.fixture
def fixed_today():
    app.dependency_overrides[get_today] = lambda: FIXED_TODAY
    yield FIXED_TODAY
    app.dependency_overrides.pop(get_today, None)


def checkin(hid: int, day: str) -> None:
    r = client.post(f"/habits/{hid}/checkin", json={"day": day})
    assert r.status_code == 200


def test_streak_no_checkins(fixed_today):
    hid = client.post("/habits", json={"name": "Meditate"}).json()["id"]
    r = client.get(f"/habits/{hid}/streak")
    assert r.status_code == 200
    assert r.json() == {"habit_id": hid, "streak": 0}


def test_streak_multi_day_ending_today(fixed_today):
    hid = client.post("/habits", json={"name": "Run"}).json()["id"]
    for day in ["2026-09-20", "2026-09-21", "2026-09-22", "2026-09-22"]:
        checkin(hid, day)
    r = client.get(f"/habits/{hid}/streak")
    assert r.status_code == 200
    assert r.json()["streak"] == 3


def test_streak_gap_breaks_streak(fixed_today):
    hid = client.post("/habits", json={"name": "Journal"}).json()["id"]
    # 2026-09-20 is missing, so the earlier days do not count.
    for day in ["2026-09-17", "2026-09-18", "2026-09-19", "2026-09-21", "2026-09-22"]:
        checkin(hid, day)
    r = client.get(f"/habits/{hid}/streak")
    assert r.json()["streak"] == 2


def test_streak_zero_when_today_missing(fixed_today):
    hid = client.post("/habits", json={"name": "Floss"}).json()["id"]
    for day in ["2026-09-20", "2026-09-21"]:
        checkin(hid, day)
    r = client.get(f"/habits/{hid}/streak")
    assert r.json()["streak"] == 0


def test_streak_ignores_future_checkins(fixed_today):
    hid = client.post("/habits", json={"name": "Walk"}).json()["id"]
    for day in ["2026-09-21", "2026-09-22", "2026-09-23"]:
        checkin(hid, day)
    r = client.get(f"/habits/{hid}/streak")
    assert r.json()["streak"] == 2  # counts up to and including today only


def test_streak_spans_month_boundary():
    app.dependency_overrides[get_today] = lambda: date(2026, 10, 1)
    try:
        hid = client.post("/habits", json={"name": "Water"}).json()["id"]
        for day in ["2026-09-29", "2026-09-30", "2026-10-01"]:
            checkin(hid, day)
        r = client.get(f"/habits/{hid}/streak")
        assert r.json()["streak"] == 3
    finally:
        app.dependency_overrides.pop(get_today, None)


def test_streak_unknown_habit_404():
    r = client.get("/habits/99999/streak")
    assert r.status_code == 404
    assert r.json()["detail"] == "unknown habit"
