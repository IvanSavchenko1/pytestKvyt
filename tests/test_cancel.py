import pytest

from helpers import book, cancel, free_seat, new_customer, seat_state


@pytest.mark.parametrize("confirm", [False, True], ids=["held", "confirmed"])
def test_cancelled_booking_frees_the_seat(confirm):
    """Скасування броні HELD або CONFIRMED - CANCELLED, місце знову available"""
    with new_customer() as client, new_customer() as next_buyer:
        session_id, seat = free_seat(client)

        r = book(client, session_id, seat["id"])
        assert r.status_code == 201, r.text
        booking = r.json()
        next_booking_id = None
        try:
            expected_state = "held"
            if confirm:
                r = client.post(f"/bookings/{booking['id']}/confirm")
                assert r.status_code == 200, r.text
                assert r.json()["status"] == "CONFIRMED"
                expected_state = "sold"
            assert seat_state(client, session_id, seat["id"]) == expected_state

            r = cancel(client, booking["id"])

            assert r.status_code == 200, r.text
            cancelled = r.json()
            assert cancelled["id"] == booking["id"]
            assert cancelled["status"] == "CANCELLED"
            assert [item["seat_id"] for item in cancelled["items"]] == [seat["id"]]

            r = client.get(f"/bookings/{booking['id']}")
            assert r.status_code == 200, r.text
            assert r.json()["status"] == "CANCELLED"

            r = cancel(client, booking["id"])
            assert r.status_code == 409, r.text
            assert r.json()["error"]["code"] == "invalid_booking_status"

            assert seat_state(client, session_id, seat["id"]) == "available"

            r = book(next_buyer, session_id, seat["id"])
            if r.status_code == 201:
                next_booking_id = r.json()["id"]
            assert r.status_code == 201, r.text
            assert r.json()["status"] == "HELD"
        finally:
            if next_booking_id:
                cancel(next_buyer, next_booking_id)
            cancel(client, booking["id"])
