import datetime as dt
import json
import os
import tempfile

import ce_credit_tracker as cct


def test_parse_date():
    assert cct.parse_date("2026-01-15") == dt.date(2026, 1, 15)


def test_is_expired_date():
    future = (dt.date.today() + dt.timedelta(days=10)).isoformat()
    past = (dt.date.today() - dt.timedelta(days=10)).isoformat()
    assert cct.is_expired_date(future) is False
    assert cct.is_expired_date(past) is True


def test_days_until():
    future = (dt.date.today() + dt.timedelta(days=5)).isoformat()
    past = (dt.date.today() - dt.timedelta(days=3)).isoformat()
    assert cct.days_until(future) == 5
    assert cct.days_until(past) == -3


def test_total_hours():
    credits = [
        {"hours": 2.0},
        {"hours": 1.5},
        {"hours": 0.5},
    ]
    assert cct.total_hours(credits) == 4.0


def test_hours_by_category():
    credits = [
        {"category": "pain", "hours": 2.0},
        {"category": "bias", "hours": 1.0},
        {"category": "pain", "hours": 1.0},
    ]
    assert cct.hours_by_category(credits) == {"pain": 3.0, "bias": 1.0}


def test_expired_credits():
    future = (dt.date.today() + dt.timedelta(days=30)).isoformat()
    past = (dt.date.today() - dt.timedelta(days=30)).isoformat()
    credits = [
        {"expiry_date": future, "title": "a"},
        {"expiry_date": past, "title": "b"},
    ]
    expired = cct.expired_credits(credits)
    assert len(expired) == 1
    assert expired[0]["title"] == "b"


def test_summary_logic():
    data = {
        "licenses": {
            "rn1": {
                "holder": "Test Nurse",
                "number": "RN1",
                "renewal_deadline": (dt.date.today() + dt.timedelta(days=10)).isoformat(),
                "required_hours": 30.0,
                "category_requirements": {"pain": 2},
            }
        },
        "credits": [
            {"license_id": "rn1", "hours": 5.0, "category": "pain", "expiry_date": (dt.date.today() + dt.timedelta(days=60)).isoformat()},
            {"license_id": "rn1", "hours": 20.0, "category": "general", "expiry_date": (dt.date.today() - dt.timedelta(days=5)).isoformat()},
        ],
    }
    s = cct.license_summary(data, "rn1")
    assert s["total_hours"] == 25.0
    assert s["hours_left"] == 5.0
    assert s["days_until_renewal"] == 10
    assert s["renewal_overdue"] is False
    assert len(s["expired"]) == 1
    assert s["by_category"]["pain"] == 5.0


def test_cli_roundtrip(tmp_path):
    data_file = str(tmp_path / "ce_credits.json")
    assert cct.cmd_init(type("A", (), {"file": data_file})()) == None
    assert os.path.exists(data_file)

    args = type("A", (), {"id": "rn1", "holder": "T. Nurse", "number": "RN1", "renewal_deadline": "2027-09-30", "required_hours": 30.0, "file": data_file})()
    assert cct.cmd_add_license(args) == 0

    future = (dt.date.today() + dt.timedelta(days=365)).isoformat()
    args = type("A", (), {"license": "rn1", "title": "Pain CE", "hours": 2.0, "category": "pain", "earned_date": "2026-01-01", "expiry_date": future, "pdf": "./certs/pain.pdf", "file": data_file})()
    assert cct.cmd_add_credit(args) == 0

    with open(data_file) as fh:
        data = json.load(fh)
    assert len(data["credits"]) == 1
    assert data["credits"][0]["title"] == "Pain CE"
    assert data["credits"][0]["pdf_path"] == "./certs/pain.pdf"

    args = type("A", (), {"license": "rn1", "file": data_file})()
    s = cct.license_summary(data, "rn1")
    assert s["total_hours"] == 2.0

    args = type("A", (), {"id": data["credits"][0]["id"], "file": data_file})()
    assert cct.cmd_remove_credit(args) == 0
    with open(data_file) as fh:
        data = json.load(fh)
    assert len(data["credits"]) == 0
