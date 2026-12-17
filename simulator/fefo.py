"""Alokasi stok FEFO (first expired, first out)."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date


def allocate_fefo(
    batches: Iterable[tuple[int, date, int]],
    need: int,
    today: date,
    min_expiry: date | None = None,
) -> list[tuple[int, int]]:
    """Ambil `need` unit dari batch dengan kedaluwarsa paling dekat lebih dulu.

    batches: (batch_id, expiry_date, qty_tersedia), urutan bebas.
    Batch yang sudah kedaluwarsa (expiry <= today) atau kosong dilewati. Bila
    `min_expiry` diisi, hanya batch dengan expiry > min_expiry yang dipakai.
    Hasil: [(batch_id, qty_diambil)], total bisa kurang dari `need` bila stok tidak cukup.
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
