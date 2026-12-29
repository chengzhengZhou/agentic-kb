"""States of a sample application and the allowed transitions. Fictional."""

from app.rules import check_cancel_window

APPLIED = "applied"
CONFIRMED = "confirmed"
REDEEMED = "redeemed"
CANCELLED = "cancelled"
NO_SHOW = "no-show"

TRANSITIONS = {
    APPLIED: {CONFIRMED, CANCELLED, NO_SHOW},
    CONFIRMED: {REDEEMED, CANCELLED, NO_SHOW},
    REDEEMED: set(),
    CANCELLED: set(),
    NO_SHOW: set(),
}


def confirm(apply, now):
    _move(apply, CONFIRMED)
    return apply


def cancel(apply, hours_before_start):
    check_cancel_window(hours_before_start)
    _move(apply, CANCELLED)
    return apply


def redeem(apply):
    _move(apply, REDEEMED)
    return apply


def mark_no_show(apply):
    _move(apply, NO_SHOW)
    return apply


def _move(apply, target):
    if target not in TRANSITIONS.get(apply.state, set()):
        raise ValueError("状态不允许迁移")
    apply.state = target
