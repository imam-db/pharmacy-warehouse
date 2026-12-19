"""FEFO stock allocation (first expired, first out)."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date


def allocate_fefo(
    batches: Iterable[tuple[int, date, int]],
    need: int,
    today: date,
    min_expiry: date | None = None,
) -> list[tuple[int, int]]:
    """Take `need` units, starting from the batches that expire soonest.

    batches: (batch_id, expiry_date, qty_available), in any order.
    Expired (expiry <= today) or empty batches are skipped. If `min_expiry` is
    given, only batches with expiry > min_expiry are used.
    Result: [(batch_id, qty_taken)]; the total may be below `need` if stock runs short.
    """
    floor = max(today, min_expiry) if min_expiry else today
    usable = sorted((exp, bid, qty) for bid, exp, qty in batches if qty > 0 and exp > floor)
    taken: list[tuple[int, int]] = []
    for _exp, bid, qty in usable:
        if need <= 0:
            break
        take = min(qty, need)
        taken.append((bid, take))
        need -= take
    return taken
