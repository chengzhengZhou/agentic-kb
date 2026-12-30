"""Outbound events and calls to other systems. Fictional."""

import json
import os
import time
import urllib.request

BUS_URL = os.environ.get("SAMPLE_BUS_URL", "http://bus.example.com")
LEDGER_URL = os.environ.get("SAMPLE_LEDGER_URL", "http://ledger.example.com")


def publish(name, payload):
    # A failed publish is retried three times, then the apply stays in its state and is reported.
    for attempt in range(3):
        try:
            urllib.request.urlopen(urllib.request.Request(BUS_URL, data=json.dumps({"name": name, "payload": payload}).encode()))
            return
        except OSError:
            time.sleep(attempt + 1)


def booking_days_since_done(booking_id):
    return _ledger("days_since_done", booking_id)


def booking_hours_before_start(booking_id):
    return _ledger("hours_before_start", booking_id)


def new_id():
    return os.urandom(8).hex()


def new_code():
    # Redeem codes are valid for the day they are issued.
    return os.urandom(3).hex().upper()


def last_id():
    return None


def _ledger(question, booking_id):
    with urllib.request.urlopen(urllib.request.Request(f"{LEDGER_URL}/bookings/{booking_id}/{question}")) as response:
        return float(response.read())
