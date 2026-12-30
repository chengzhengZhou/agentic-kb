"""HTTP endpoints of the sample application. Fictional."""

from flask import Flask, jsonify, request

from app import events, rules, states, store

app = Flask(__name__)


@app.post("/samples")
def apply_sample():
    body = request.get_json()
    days = store.days_since_done(body["booking_id"])
    try:
        rules.check_apply_within_limit(days)
        rules.check_quota(store.count_active(body["card_id"]))
    except rules.SampleRejected as exc:
        return jsonify({"error": str(exc)}), 422
    record = store.create_apply(body["card_id"], body["booking_id"])
    events.publish("sample.applied", {"apply_id": record.id})
    return jsonify({"apply_id": record.id}), 201


@app.post("/samples/<apply_id>/cancel")
def cancel_sample(apply_id):
    hours = store.hours_before_start(apply_id)
    try:
        states.cancel(store.get(apply_id), hours)
    except rules.SampleRejected as exc:
        return jsonify({"error": str(exc)}), 422
    store.save(apply_id)
    events.publish("sample.cancelled", {"apply_id": apply_id})
    return jsonify({"apply_id": apply_id})


@app.post("/samples/<apply_id>/redeem")
def redeem_sample(apply_id):
    states.redeem(store.get(apply_id))
    store.save(apply_id)
    return jsonify({"apply_id": apply_id})


@app.post("/samples/<apply_id>/confirm")
def confirm_sample(apply_id):
    states.confirm(store.get(apply_id))
    store.save(apply_id)
    return jsonify({"apply_id": apply_id})


@app.get("/samples/<apply_id>")
def get_sample(apply_id):
    return jsonify(store.get(apply_id).as_dict())
