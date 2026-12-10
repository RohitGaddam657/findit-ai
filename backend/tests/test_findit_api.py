import os
import sys
from pathlib import Path

os.environ["DISABLE_RATE_LIMIT"] = "1"
os.environ["DATABASE_URL"] = "sqlite:///./test_findit_ai.db"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_health_and_seeded_benchmark(client: TestClient):
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["app"] == "FindIt AI"
    assert h.json()["ai_mode"] in ("simulated", "live")

    pub = client.get("/api/public/overview")
    assert pub.status_code == 200
    data = pub.json()
    assert data["stats"]["total_lost"] >= 4
    assert data["stats"]["total_found"] >= 4
    top = data["featured_matches"][0]
    assert top["lost_item"]["item_name"] == "Samsung Galaxy Smartphone"
    assert top["found_item"]["item_name"] == "Android Smartphone"
    assert top["overall_score"] == 96.1
    assert top["image_similarity"] == 94.0
    assert top["description_similarity"] == 96.0
    assert top["location_similarity"] == 98.0
    assert top["timestamp_similarity"] == 100.0


def test_security_never_exposes_private_answers(client: TestClient):
    alex_token = _login(client, "alex@findit.demo", "DemoUser123!")
    headers = {"Authorization": f"Bearer {alex_token}"}

    items = client.get("/api/items").json()
    for it in items:
        assert "private_verification_notes" not in it

    matches = client.get("/api/matches", headers=headers).json()
    phone_match = next(m for m in matches if m["lost_item"]["item_name"] == "Samsung Galaxy Smartphone")

    ver_res = client.post(f"/api/matches/{phone_match['match_id']}/verify/initiate", headers=headers)
    assert ver_res.status_code == 200
    ver = ver_res.json()
    assert len(ver["questions"]) == 3
    assert "encrypted_answers" not in ver


def test_end_to_end_report_match_verify_recover(client: TestClient):
    # Register two fresh users: owner and finder
    r1 = client.post(
        "/api/auth/register",
        json={"name": "Owner Sam", "email": "sam.owner@findit.demo", "password": "Password123!"},
    )
    assert r1.status_code == 201
    sam_token = r1.json()["access_token"]

    r2 = client.post(
        "/api/auth/register",
        json={"name": "Finder Lee", "email": "lee.finder@findit.demo", "password": "Password123!"},
    )
    assert r2.status_code == 201
    lee_token = r2.json()["access_token"]

    # Step 1: Owner reports lost blue bottle
    lost_res = client.post(
        "/api/items",
        headers={"Authorization": f"Bearer {sam_token}"},
        json={
            "item_type": "lost",
            "item_name": "Blue Metal Water Bottle",
            "category": "Drinkware",
            "description": "Lost my blue metal water bottle near North Campus Science Quad with a red rocket sticker.",
            "brand": "Yeti",
            "color": "Blue",
            "distinctive_features": "Red rocket sticker near top rim and slight dent on base",
            "private_verification_notes": "Red rocket sticker near top rim; slight dent on bottom",
            "location": "North Campus Science Quad",
            "latitude": 37.4301,
            "longitude": -122.1711,
        },
    )
    assert lost_res.status_code == 201

    # Step 2: Finder reports matching drinking flask nearby
    found_res = client.post(
        "/api/items",
        headers={"Authorization": f"Bearer {lee_token}"},
        json={
            "item_type": "found",
            "item_name": "Blue Drinking Flask",
            "category": "Drinkware",
            "description": "Blue drinking flask discovered outside North Campus Science Quad steps with rocket decal.",
            "brand": "Yeti",
            "color": "Blue",
            "distinctive_features": "Rocket sticker and small dent on bottom",
            "location": "North Campus Science Quad Steps",
            "latitude": 37.4302,
            "longitude": -122.1710,
        },
    )
    assert found_res.status_code == 201
    found_data = found_res.json()
    assert len(found_data["matches_found"]) >= 1
    match = found_data["matches_found"][0]
    match_id = match["match_id"]
    assert match["overall_score"] >= 60.0

    # Step 3: Owner initiates and passes verification
    sam_h = {"Authorization": f"Bearer {sam_token}"}
    lee_h = {"Authorization": f"Bearer {lee_token}"}

    init_v = client.post(f"/api/matches/{match_id}/verify/initiate", headers=sam_h)
    assert init_v.status_code == 200
    qs = init_v.json()["questions"]

    sub_v = client.post(
        f"/api/matches/{match_id}/verify/submit",
        headers=sam_h,
        json={
            "answers": [
                {"id": qs[0]["id"], "answer": "Red rocket sticker near top rim and slight dent on base"},
                {"id": qs[1]["id"], "answer": "slight dent on bottom"},
                {"id": qs[2]["id"], "answer": "North Campus Science Quad"},
            ]
        },
    )
    assert sub_v.status_code == 200
    assert sub_v.json()["verification_status"] == "passed"

    # Step 4: Schedule recovery & dual-confirm -> RECOVERED
    sched = client.post(
        f"/api/recoveries/{match_id}/schedule",
        headers=sam_h,
        json={"suggested_location": "Campus Security Main Desk (24/7 CCTV)", "scheduled_at": "2026-12-12T15:00:00Z"},
    )
    assert sched.status_code == 200
    assert sched.json()["recovery_status"] == "recovery_scheduled"

    c1 = client.post(f"/api/recoveries/{match_id}/confirm", headers=sam_h)
    assert c1.status_code == 200
    assert c1.json()["recovery_status"] == "awaiting_collection"

    c2 = client.post(f"/api/recoveries/{match_id}/confirm", headers=lee_h)
    assert c2.status_code == 200
    assert c2.json()["recovery_status"] == "recovered"


def test_admin_rbac_and_overview(client: TestClient):
    user_token = _login(client, "alex@findit.demo", "DemoUser123!")
    r_denied = client.get("/api/admin/overview", headers={"Authorization": f"Bearer {user_token}"})
    assert r_denied.status_code == 403

    admin_token = _login(client, "admin@findit.demo", "AdminFindIt123!")
    r_ok = client.get("/api/admin/overview", headers={"Authorization": f"Bearer {admin_token}"})
    assert r_ok.status_code == 200
    assert r_ok.json()["metrics"]["total_users"] >= 4
