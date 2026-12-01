from helpers import book, cancel, free_seat, new_customer


def test_second_buyer_gets_conflict_on_held_seat():
    """03 Конфлікт: перший покупець тримає місце, другий бронює те саме - 409."""
    with new_customer() as first, new_customer() as second:
        session_id, seat = free_seat(first)

        r = book(first, session_id, seat["id"])
        assert r.status_code == 201, r.text
        first_booking = r.json()
        second_booking_id = None
        try:
            assert first_booking["status"] == "HELD"

            r = book(second, session_id, seat["id"])
            if r.status_code == 201:
                # Баг: сервер продав місце двічі — бронь другого теж прибираємо.
                second_booking_id = r.json()["id"]
            assert r.status_code == 409, r.text
            assert r.json()["error"]["code"] == "seat_already_held"
        finally:
            if second_booking_id:
                cancel(second, second_booking_id)
            cancel(first, first_booking["id"])
