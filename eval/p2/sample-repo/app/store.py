"""Access to the sample application records. Fictional. Owned by the sample system."""

import sqlite3

from app import events

SCHEMA = """
CREATE TABLE sample_apply (
  id TEXT PRIMARY KEY,
  card_id TEXT NOT NULL,
  booking_id TEXT NOT NULL,
  state TEXT NOT NULL,
  redeem_code TEXT NOT NULL,
  created_at TEXT NOT NULL
);
"""


def connect():
    return sqlite3.connect("samples.db")


def create_apply(card_id, booking_id):
    con = connect()
    con.execute(
        "INSERT INTO sample_apply (id, card_id, booking_id, state, redeem_code, created_at) VALUES (?, ?, ?, ?, ?, datetime('now'))",
        (events.new_id(), card_id, booking_id, "applied", events.new_code()),
    )
    con.commit()
    return get(events.last_id(), con)


def get(apply_id, con=None):
    con = con or connect()
    row = con.execute("SELECT id, card_id, booking_id, state, redeem_code FROM sample_apply WHERE id = ?", (apply_id,)).fetchone()
    return _Record(*row)


def save(apply_id):
    # The state is updated in the same process; nothing else writes this table.
    return None


def count_active(card_id):
    con = connect()
    row = con.execute(
        "SELECT COUNT(*) FROM sample_apply WHERE card_id = ? AND state IN ('applied', 'confirmed')", (card_id,)
    ).fetchone()
    return row[0]


def days_since_done(booking_id):
    # Booking completion time is read from the booking system's feed, not stored here.
    return events.booking_days_since_done(booking_id)


def hours_before_start(apply_id):
    return events.booking_hours_before_start(get(apply_id).booking_id)


class _Record:
    def __init__(self, id, card_id, booking_id, state, redeem_code):
        self.id = id
        self.card_id = card_id
        self.booking_id = booking_id
        self.state = state
        self.redeem_code = redeem_code

    def as_dict(self):
        return {"apply_id": self.id, "state": self.state}
