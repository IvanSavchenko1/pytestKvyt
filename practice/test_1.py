import os

import httpx

BASE_URL = "http://localhost:8080/api/v1"
EMAIL = "anna@kvyt.local"
PASSWORD = os.environ["KVYT_PASSWORD"]


def test_purchase_one_seat():
    client = httpx.Client(base_url=BASE_URL)

    # 1. Логін — як pre-request колекції
    r = client.post("/auth/login", json={"email": EMAIL, "password": PASSWORD})
    assert r.status_code == 200
    client.headers["Authorization"] = "Bearer " + r.json()["access_token"]

    # 2. Подія → сеанс → вільне місце
    event_id = client.get("/events").json()["items"][0]["id"]
    session_id = client.get(f"/events/{event_id}/sessions").json()[0]["id"]
    seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
    seat = next(place for place in seats if place["state"] == "available")

    # 3. Бронь
    r = client.post("/bookings", json={"session_id": session_id, "seat_ids": [seat["id"]]})
    assert r.status_code == 201
    booking = r.json()
    assert booking["status"] == "HELD"
    assert booking["total_uah"] == seat["price_uah"]

    # 4. Підтвердження
    r = client.post(f"/bookings/{booking['id']}/confirm")
    assert r.status_code == 200
    assert r.json()["status"] == "CONFIRMED"

    # 5. Бронь у моєму списку, місце продане
    my_ids = [my_booking["id"] for my_booking in client.get("/bookings").json()]
    assert booking["id"] in my_ids
    seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
    assert next(place for place in seats if place["id"] == seat["id"])["state"] == "sold"

    # 6. Прибирання
    r = client.post(f"/bookings/{booking['id']}/cancel")
    assert r.status_code == 200