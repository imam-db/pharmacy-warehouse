"""Simulation parameters. The defaults produce about one year of data for 8 pharmacies."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class SimConfig:
    seed: int = 42
    start: date = date(2025, 1, 1)
    days: int = 365

    # Sales
    tx_per_store_day: float = 70.0  # average transactions per day for a branch of size 1.0
    rx_share: float = 0.18  # share of transactions that carry a prescription
    member_share: float = 0.35  # share of transactions made by members
    member_discount: tuple[tuple[str, float], ...] = (("basic", 0.0), ("silver", 0.05), ("gold", 0.10))
    offline_prob: float = 0.03  # chance that one branch's cashier goes offline on a given day
    offline_max_hours: int = 48
    void_prob: float = 0.005  # chance a transaction is voided the next day
    split_payment_prob: float = 0.04

    # Member
    initial_members: int = 3000
    new_members_per_day: float = 14.0
    member_move_rate: float = 0.0005  # per active member per day
    member_delete_rate: float = 0.00015
    member_mean_lifetime_days: float = 240.0
    silver_spend: int = 750_000
    gold_spend: int = 2_500_000

    # Master data changes (day index, 0 = first simulation day)
    price_change_days: tuple[int, ...] = (95, 200, 300)
    price_change_share: float = 0.2
    reclass_day: int = 150
    mutation_every_days: int = 30

    # Stock
    damage_prob: float = 0.15  # per branch per day
    lost_prob: float = 0.05
    opname_items: int = 5  # items with a discrepancy at the month-end stock count
    affinity_sigma: float = 0.9  # spread of per-branch product affinity (lognormal); larger = branches differ more
    store_min_order: int = 10  # minimum quantity per shipment to a branch (one box)
    store_cover_days: int = 7  # branch reorder point = demand × this many days
    store_order_days: int = 14
    warehouse_buffer_days: int = 10
    warehouse_order_days: int = 30
    warehouse_min_order: int = 100  # supplier MOQ per PO line (one carton)
    min_ship_shelf_days: int = 30  # batches expiring in fewer than N days are not shipped to branches
    shelf_days_solid: tuple[int, int] = (540, 1080)  # shelf life of tablets, capsules, etc.
    shelf_days_short: tuple[int, int] = (240, 480)  # forms in catalog.SHORT_SHELF_FORMS
    shelf_days_short_dated: tuple[int, int] = (90, 200)  # "short-dated" batches from the supplier
    po_cancel_prob: float = 0.01
    payment_term_days: int = 30

    def discount_for(self, tier: str) -> float:
        return dict(self.member_discount)[tier]
