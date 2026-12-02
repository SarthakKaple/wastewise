import io

import pytest

import db


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_NAME", str(tmp_path / "test.db"))
    db.init_db()
    import app as app_module
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def register(client, name="Home", members="4", appliances=None):
    appliances = appliances or ["Shower", "Washing machine"]
    return client.post("/register", data={"name": name, "members": members,
                                          "appliances": appliances})


def test_register_valid_and_invalid(client):
    assert register(client).status_code == 302
    bad = register(client, name="", members="0")
    assert bad.status_code == 200 and b"Please enter a household name" in bad.data


def test_unknown_household_is_404(client):
    assert client.get("/household/99").status_code == 404


def test_add_reading_validation(client):
    register(client)
    bad = client.post("/household/1/add",
                      data={"date": "2026-11-01", "resource": "water", "value": "-5"})
    assert b"0 or more" in bad.data
    ok = client.post("/household/1/add",
                     data={"date": "2026-11-01", "resource": "water", "value": "500"})
    assert ok.status_code == 302 and db.count_readings(1) == 1


def test_csv_upload_skips_invalid_rows(client):
    register(client)
    csv = (b"date,resource,value\n2026-11-01,water,520\n2026-11-01,gas,0.4\n"
           b"2026-11-02,water,-50\n2026-11-02,solar,12\nnot-a-date,water,100\n")
    r = client.post("/household/1/upload", data={"file": (io.BytesIO(csv), "t.csv")},
                    content_type="multipart/form-data", follow_redirects=True)
    assert b"Uploaded 1 readings. Skipped 4 invalid rows." in r.data


def test_csv_upload_wrong_columns(client):
    register(client)
    r = client.post("/household/1/upload", data={"file": (io.BytesIO(b"a,b\n1,2\n"), "t.csv")},
                    content_type="multipart/form-data")
    assert b"CSV must have the columns" in r.data


def test_dashboard_needs_readings(client):
    register(client)
    r = client.get("/household/1/dashboard", follow_redirects=True)
    assert b"Add some readings first" in r.data


def test_full_flow_sample_data_to_dashboard(client):
    register(client)
    client.post("/household/1/sample")
    assert db.count_readings(1) == 60
    r = client.get("/household/1/dashboard")
    assert r.status_code == 200
    assert b"Score by resource" in r.data and r.data.count(b"<canvas") == 2  # water + weekly


def test_dashboard_is_water_only(client):
    register(client)
    client.post("/household/1/sample")
    page = client.get("/household/1/dashboard").data.lower()
    assert b"electricity" not in page and b"gas" not in page and b"weights" not in page


def test_night_leak_flows_to_dashboard(client):
    register(client)
    client.post("/household/1/sample")
    r = client.post("/household/1/night", data={"date": "2026-11-02", "night": "1000", "morning": "1012"},
                    follow_redirects=True)
    assert b"Possible leak" in r.data
    page = client.get("/household/1/dashboard").data
    assert b"Possible water leak" in page and b"Night-time water flow detected" in page


def test_night_check_rejects_backwards_meter(client):
    register(client)
    r = client.post("/household/1/night", data={"date": "2026-11-02", "night": "1000", "morning": "990"})
    assert b"cannot be lower" in r.data


def test_delete_reading_route(client):
    register(client)
    client.post("/household/1/add", data={"date": "2026-11-01", "resource": "water", "value": "500"})
    rid = db.get_recent_readings(1)[0]["id"]
    client.post(f"/household/1/delete/{rid}")
    assert db.count_readings(1) == 0


def test_register_accepts_own_appliances(client):
    import db as dbm
    client.post("/register", data={"name": "Home", "members": "4",
                                   "appliances": ["Shower", "shower", "  Drip   irrigation "],
                                   "appliances_text": "Water softener, , RO purifier"})
    assert dbm.get_household(1)["appliances"] == "Shower, Drip irrigation, Water softener, RO purifier"


def test_register_page_offers_suggestions_and_own_entry(client):
    page = client.get("/register").data
    assert b'id="appliance-input"' in page and b"Washing machine" in page
    assert b'type="checkbox"' not in page


def test_delete_household_removes_everything(client):
    import db as dbm
    register(client)
    client.post("/household/1/sample")
    client.post("/household/1/night", data={"date": "2026-11-02", "night": "1000", "morning": "1005"})
    assert dbm.count_readings(1) == 60
    r = client.post("/household/1/delete", follow_redirects=True)
    assert b"deleted" in r.data
    assert dbm.get_household(1) is None and dbm.count_readings(1) == 0
    assert dbm.get_night_checks(1) == []
    assert client.get("/household/1").status_code == 404


def test_delete_only_that_household(client):
    import db as dbm
    register(client, name="A")
    register(client, name="B")
    client.post("/household/2/delete")
    assert dbm.get_household(1) is not None and dbm.get_household(2) is None
    assert client.post("/household/99/delete").status_code == 404
