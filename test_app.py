"""
test_app.py
-----------
Basic smoke tests for the CLV.AI Flask app.

Run:
    python -m pytest test_app.py -v
"""

import json
import os
import tempfile
import pytest

import app as app_module


@pytest.fixture
def client():
    app_module.app.config["TESTING"] = True
    # isolate the users.json used during tests
    fd, path = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    with open(path, "w") as f:
        json.dump({}, f)
    app_module.USERS_FILE = path

    with app_module.app.test_client() as client:
        yield client

    os.remove(path)


def test_home_page(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Predict Customer" in res.data


def test_signup_and_predict_flow(client):
    signup_res = client.post("/signup", data={
        "name": "Test User",
        "email": "test@example.com",
        "password": "test1234",
    })
    payload = signup_res.get_json()
    assert payload["success"] is True

    predict_res = client.post("/predict", data={
        "gender": "Female",
        "age": "28",
        "city": "New York",
        "membership": "Gold",
        "items": "20",
        "rating": "4.5",
        "discount": "1",
        "days": "10",
    })
    result = predict_res.get_json()
    assert result["success"] is True
    assert result["clv"] > 0
    assert result["tier"] in ("Bronze", "Silver", "Gold", "Platinum")


def test_login_requires_valid_credentials(client):
    client.post("/signup", data={
        "name": "Jane",
        "email": "jane@example.com",
        "password": "secretpw",
    })
    client.get("/logout")

    bad = client.post("/login", data={"email": "jane@example.com", "password": "wrong"})
    assert bad.get_json()["success"] is False

    good = client.post("/login", data={"email": "jane@example.com", "password": "secretpw"})
    assert good.get_json()["success"] is True


def test_predict_requires_login(client):
    res = client.get("/predict")
    assert res.status_code == 302  # redirect to login


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"
