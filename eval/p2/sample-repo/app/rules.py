"""Rules a sample application must satisfy. Fictional, mirrors the P0 and P1 sample domain."""

APPLY_LIMIT_DAYS = 7
CANCEL_BEFORE_HOURS = 2
REDEEM_CODE_VALIDITY_DAYS = 1
MAX_ACTIVE_APPLY_PER_CARD = 3


class SampleRejected(Exception):
    """A business rule was violated."""


def check_apply_within_limit(days_since_done: int) -> None:
    if days_since_done > APPLY_LIMIT_DAYS:
        raise SampleRejected("超过申请时限")


def check_cancel_window(hours_before_start: float) -> None:
    if hours_before_start < CANCEL_BEFORE_HOURS:
        raise SampleRejected("距离开始不足，不能退订")


def check_quota(active_count: int) -> None:
    if active_count >= MAX_ACTIVE_APPLY_PER_CARD:
        raise SampleRejected("同一餐卡的有效申请已达上限")
