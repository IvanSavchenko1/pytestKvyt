from helpers import book, cancel, free_seat, new_customer, seat_state


def test_purchase_one_seat():
    """01 Купівля: місце - бронь - confirm - бронь у списку - місце sold - прибирання."""
    with new_customer() as client:
        session_id, seat = free_seat(client)

        r = book(client, session_id, seat["id"])
        assert r.status_code == 201, r.text
        booking = r.json()
        try:
            assert booking["status"] == "HELD"
            assert booking["total_uah"] == seat["price_uah"]

            r = client.post(f"/bookings/{booking['id']}/confirm")
            assert r.status_code == 200, r.text
            assert r.json()["status"] == "CONFIRMED"

            my_ids = [my_booking["id"] for my_booking in client.get("/bookings").json()]
            assert booking["id"] in my_ids

            assert seat_state(client, session_id, seat["id"]) == "sold"
        finally:
            cancel(client, booking["id"])
