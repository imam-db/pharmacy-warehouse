"""Simulation engine: plays the part of the pharmacy application writing to the OLTP day by day.

Principles (ADR 0003):
* All times come from the simulation clock, not the wall clock.
* A single `random.Random(seed)` drives every decision, and every iteration order is
  deterministic, so the same seed produces an identical database.
* Row ids are set explicitly by the simulator so that in-memory state and database
  rows can be referenced without reading back.
* Sales from an offline cashier are held in memory and only written to the OLTP
  when the cashier reconnects (synced_at). Physical stock (stock_batch) is already
  reduced when the sale happens.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from itertools import accumulate
from typing import Any

import psycopg

from . import catalog
from .config import SimConfig
from .fefo import allocate_fefo
from .writer import Writer, sync_identity_sequences

WIB = timezone(timedelta(hours=7))
SETUP_DATE = date(2018, 1, 1)

SALE_HOURS = list(range(7, 22))
SALE_HOUR_WEIGHTS = [2, 5, 9, 10, 9, 7, 6, 6, 6, 7, 9, 10, 9, 6, 3]

# (value, weight)
NONRX_ITEMS = ([1, 2, 3], [55, 30, 15])  # number of non-prescription products in a regular sale
RX_ITEMS = ([1, 2], [70, 30])  # number of prescription products in a prescription sale
RX_OTC_ITEMS = ([0, 1, 2], [50, 35, 15])  # extra non-prescription products in a prescription sale
OTC_QTY = ([1, 2, 3], [70, 22, 8])
RX_QTY = ([1, 2, 3], [50, 30, 20])
# The first variant of an active ingredient sells best; later variants sell less (long tail).
VARIANT_POPULARITY = (1.0, 0.4, 0.15, 0.06)
PAYMENT_METHODS = (["cash", "qris", "debit", "ewallet"], [35, 35, 15, 15])

SQL_PRICE_CLOSE = "UPDATE pharmacy.product_price SET valid_to = %s, updated_at = %s WHERE price_id = %s"
SQL_PRODUCT = "UPDATE pharmacy.product SET category_id = %s, updated_at = %s WHERE product_id = %s"
SQL_EMPLOYEE = "UPDATE pharmacy.employee SET branch_id = %s, updated_at = %s WHERE employee_id = %s"
SQL_MEMBER = ("UPDATE pharmacy.member SET city_id = %s, tier = %s, deleted_at = %s, updated_at = %s"
              " WHERE member_id = %s")
SQL_PO = ("UPDATE pharmacy.purchase_order SET status = %s, paid_at = %s, cancelled_at = %s, updated_at = %s"
          " WHERE po_id = %s")
SQL_TRANSFER = "UPDATE pharmacy.stock_transfer SET status = %s, received_at = %s, updated_at = %s WHERE transfer_id = %s"
SQL_STOCK = "UPDATE pharmacy.stock_batch SET qty_on_hand = %s, updated_at = %s WHERE stock_batch_id = %s"
SQL_SALE_VOID = "UPDATE pharmacy.sale SET status = %s, voided_at = %s, updated_at = %s WHERE sale_id = %s"


def at(d: date, hour: int, minute: int = 0, second: int = 0) -> datetime:
    return datetime.combine(d, time(hour, minute, second), WIB)


def poisson(rng: random.Random, lam: float) -> int:
    if lam <= 0:
        return 0
    if lam > 30:
        return max(0, round(rng.gauss(lam, math.sqrt(lam))))
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def round_price(x: float) -> int:
    return max(100, int(round(x / 100.0)) * 100)


def weighted_mean(values: list[int], weights: list[int]) -> float:
    return sum(v * w for v, w in zip(values, weights)) / sum(weights)


# --- In-memory state -------------------------------------------------------------


@dataclass(eq=False)
class Branch:
    id: int
    code: str
    type: str
    city_id: int
    metro: str | None
    size: float
    transit_days: int


@dataclass(eq=False)
class Supplier:
    id: int
    spec: catalog.SupplierSpec


@dataclass(eq=False)
class Product:
    id: int
    ingredient: str
    category: str
    category_id: int
    rx: bool
    popularity: float
    price: int
    cost: int
    supplier_id: int
    form: str
    price_id: int = 0
    base_daily: float = 0.0


@dataclass(eq=False)
class Batch:
    id: int
    product_id: int
    expiry: date


@dataclass(eq=False)
class Stock:
    id: int
    branch_id: int
    batch_id: int
    qty: int
    created_at: datetime
    updated_at: datetime
    persisted: bool = False
    indexed: bool = True


@dataclass(eq=False)
class Employee:
    id: int
    branch_id: int
    role: str


@dataclass(eq=False)
class Member:
    id: int
    city_id: int
    tier: str
    registered_at: datetime
    churn_on: date
    loyalty: float
    spend: int = 0
    deleted_at: datetime | None = None


@dataclass(eq=False)
class POLine:
    id: int
    product_id: int
    qty_ordered: int
    unit_cost: int
    qty_received: int = 0


@dataclass(eq=False)
class PurchaseOrder:
    id: int
    supplier_id: int
    status: str
    lines: list[POLine]
    paid_at: datetime | None = None
    cancelled_at: datetime | None = None


@dataclass(eq=False)
class Transfer:
    id: int
    to_branch_id: int
    lines: list[tuple[int, int, int]]  # (batch_id, qty, product_id)


@dataclass
class VoidPlan:
    sale_id: int
    branch_id: int
    member: Member | None
    total: int
    lines: list[tuple[int, int]]  # (batch_id, qty)


# --- Simulation ------------------------------------------------------------------------


class Simulation:
    def __init__(self, cfg: SimConfig, conn: psycopg.Connection, log: Callable[[str], None] | None = print) -> None:
        self.cfg = cfg
        self.conn = conn
        self.log = log or (lambda _msg: None)
        self.rng = random.Random(cfg.seed)
        self.w = Writer()
        self.stats: dict[str, int] = defaultdict(int)

        self._ids: dict[str, int] = defaultdict(int)
        self._docseq: dict[tuple[str, str, date], int] = defaultdict(int)

        self.city_ids: dict[str, int] = {}
        self.city_metro: dict[int, str | None] = {}
        self.metro_cities: dict[str, list[int]] = defaultdict(list)
        self.branches: list[Branch] = []
        self.stores: list[Branch] = []
        self.warehouse: Branch
        self.categories: dict[str, int] = {}
        self.suppliers: list[Supplier] = []
        self.products: list[Product] = []
        self.products_by_supplier: dict[int, list[Product]] = defaultdict(list)
        self.affinity: dict[tuple[int, int], float] = {}
        self.store_levels: dict[tuple[int, int], tuple[int, int]] = {}  # (reorder_point, reorder_qty)
        self.warehouse_daily: dict[int, float] = defaultdict(float)

        self.staff: dict[int, list[Employee]] = defaultdict(list)
        self.members: list[Member] = []
        self.metro_members: dict[str, list[Member]] = defaultdict(list)

        self.batches: dict[int, Batch] = {}
        self.stock: dict[tuple[int, int], Stock] = {}
        self.stock_index: dict[tuple[int, int], list[int]] = defaultdict(list)  # (branch, product) → batch ids
        self.branch_stock_keys: dict[int, list[tuple[int, int]]] = defaultdict(list)
        self.dirty_stock: dict[tuple[int, int], None] = {}

        self.in_transit: dict[tuple[int, int], int] = defaultdict(int)
        self.on_order: dict[int, int] = defaultdict(int)
        self.arrivals: dict[date, list[Transfer]] = defaultdict(list)
        self.receipts_due: dict[date, list[tuple[PurchaseOrder, str]]] = defaultdict(list)
        self.payments_due: dict[date, list[PurchaseOrder]] = defaultdict(list)
        self.cancels_due: dict[date, list[PurchaseOrder]] = defaultdict(list)
        self.pending_sync: dict[date, list[list[tuple[str, tuple[Any, ...]]]]] = defaultdict(list)
        self.voids_due: dict[date, list[VoidPlan]] = defaultdict(list)
        self.offline: dict[int, tuple[datetime, datetime]] = {}

    # --- utilities ---------------------------------------------------------------

    def nid(self, table: str) -> int:
        self._ids[table] += 1
        return self._ids[table]

    def docno(self, prefix: str, code: str, d: date) -> str:
        self._docseq[(prefix, code, d)] += 1
        return f"{prefix}-{code}-{d:%Y%m%d}-{self._docseq[(prefix, code, d)]:04d}"

    def person_name(self) -> tuple[str, str]:
        first, gender = self.rng.choice(catalog.FIRST_NAMES)
        return f"{first} {self.rng.choice(catalog.LAST_NAMES)}", gender

    def random_time(self, d: date, h0: int, h1: int) -> datetime:
        return at(d, self.rng.randint(h0, h1), self.rng.randint(0, 59), self.rng.randint(0, 59))

    def pick_staff(self, branch_id: int, role: str) -> Employee:
        return self.rng.choice([e for e in self.staff[branch_id] if e.role == role])

    # --- stock -------------------------------------------------------------------

    def change_stock(self, branch_id: int, batch_id: int, delta: int, ts: datetime) -> None:
        key = (branch_id, batch_id)
        entry = self.stock.get(key)
        if entry is None:
            entry = Stock(self.nid("stock_batch"), branch_id, batch_id, 0, ts, ts)
            self.stock[key] = entry
            self.branch_stock_keys[branch_id].append(key)
            self._index_add(branch_id, batch_id)
        elif not entry.indexed and entry.qty + delta > 0:
            entry.indexed = True
            self._index_add(branch_id, batch_id)
        entry.qty += delta
        if entry.qty < 0:
            raise AssertionError(f"negative stock at {key}")
        entry.updated_at = max(entry.updated_at, ts)
        self.dirty_stock[key] = None

    def _index_add(self, branch_id: int, batch_id: int) -> None:
        batch = self.batches[batch_id]
        ids = self.stock_index[(branch_id, batch.product_id)]
        ids.append(batch_id)
        ids.sort(key=lambda b: (self.batches[b].expiry, b))

    def batches_at(self, branch_id: int, product_id: int) -> list[tuple[int, date, int]]:
        return [(b, self.batches[b].expiry, self.stock[(branch_id, b)].qty)
                for b in self.stock_index[(branch_id, product_id)]]

    def on_hand(self, branch_id: int, product_id: int, after: date) -> int:
        return sum(q for _b, exp, q in self.batches_at(branch_id, product_id) if exp > after)

    def _prune_index(self) -> None:
        """Drop empty batches from the lookup index (they stay in self.stock)."""
        for key, ids in self.stock_index.items():
            keep = []
            for b in ids:
                entry = self.stock[(key[0], b)]
                if entry.qty > 0:
                    keep.append(b)
                else:
                    entry.indexed = False
            ids[:] = keep

    def adjust(self, branch_id: int, batch_id: int, delta: int, reason: str, ts: datetime, note: str | None) -> None:
        emp = self.pick_staff(branch_id, "pharmacist")
        self.w.insert("stock_adjustment", (self.nid("stock_adjustment"), branch_id, batch_id, delta, reason, ts,
                                           emp.id, note, ts, ts))
        self.change_stock(branch_id, batch_id, delta, ts)
        self.stats[f"adjustment_{reason}"] += 1

    def random_stock(self, branch_id: int, d: date) -> Stock | None:
        keys = self.branch_stock_keys[branch_id]
        for _ in range(30):
            entry = self.stock[self.rng.choice(keys)]
            if entry.qty > 0 and self.batches[entry.batch_id].expiry > d:
                return entry
        return None

    # --- bootstrap ----------------------------------------------------------------

    def bootstrap(self) -> date:
        cfg, rng = self.cfg, self.rng
        setup = at(SETUP_DATE, 8)
        day0 = cfg.start - timedelta(days=1)

        for name, province, metro in catalog.CITIES:
            cid = self.nid("city")
            self.city_ids[name] = cid
            self.city_metro[cid] = metro
            if metro:
                self.metro_cities[metro].append(cid)
            self.w.insert("city", (cid, name, province, setup, setup))

        for spec in catalog.BRANCHES:
            bid = self.nid("branch")
            city_id = self.city_ids[spec.city]
            opened = date.fromisoformat(spec.opened_on)
            branch = Branch(bid, spec.code, spec.branch_type, city_id, self.city_metro[city_id], spec.size,
                            spec.transit_days)
            self.branches.append(branch)
            street = spec.name.split()[-1]
            self.w.insert("branch", (bid, spec.code, spec.name, spec.branch_type, city_id,
                                     f"Jl. {street} Raya No. {rng.randint(1, 200)}", opened, at(opened, 8), at(opened, 8)))
        self.warehouse = next(b for b in self.branches if b.type == "warehouse")
        self.stores = [b for b in self.branches if b.type == "store"]

        for name in catalog.CATEGORIES:
            self._new_category(name, setup)

        for spec in catalog.SUPPLIERS:
            sid = self.nid("supplier")
            self.suppliers.append(Supplier(sid, spec))
            self.w.insert("supplier", (sid, spec.code, spec.name, self.city_ids[spec.city],
                                       f"IZIN-{spec.code}-2019", spec.lead_days, setup, setup))

        self._bootstrap_products(setup)
        self._bootstrap_employees(day0)
        self._bootstrap_members(day0)
        self._bootstrap_stock(day0)
        return day0

    def _new_category(self, name: str, ts: datetime) -> int:
        cid = self.nid("product_category")
        self.categories[name] = cid
        self.w.insert("product_category", (cid, name, ts, ts))
        return cid

    def _bootstrap_products(self, setup: datetime) -> None:
        cfg, rng = self.cfg, self.rng
        rows = []
        for ing in catalog.INGREDIENTS:
            supplier = rng.choice(self.suppliers)
            rx = ing.drug_class in catalog.PRESCRIPTION_CLASSES
            for k, (form, strength, unit, price) in enumerate(ing.variants):
                pid = self.nid("product")
                p = Product(pid, ing.name, ing.category, self.categories[ing.category], rx,
                            ing.popularity * VARIANT_POPULARITY[k], price, round(price * rng.uniform(0.62, 0.78)),
                            supplier.id, form)
                self.products.append(p)
                self.products_by_supplier[supplier.id].append(p)
                name = " ".join(x for x in (ing.name, strength, form) if x)
                rows.append((p, f"PRD-{pid:04d}", name, ing.drug_class, form, strength, unit))

        # Estimated daily demand per product for a branch of size 1.0.
        otc_items = (1 - cfg.rx_share) * weighted_mean(*NONRX_ITEMS) + cfg.rx_share * weighted_mean(*RX_OTC_ITEMS)
        rx_items = cfg.rx_share * weighted_mean(*RX_ITEMS)
        pop_sum = {False: sum(p.popularity for p in self.products if not p.rx),
                   True: sum(p.popularity for p in self.products if p.rx)}
        for p in self.products:
            items, qty = (rx_items, weighted_mean(*RX_QTY)) if p.rx else (otc_items, weighted_mean(*OTC_QTY))
            p.base_daily = cfg.tx_per_store_day * items * qty * p.popularity / pop_sum[p.rx]

        for p, sku, name, drug_class, form, strength, unit in rows:
            reorder_point = max(2, math.ceil(p.base_daily * cfg.store_cover_days))
            reorder_qty = max(3, math.ceil(p.base_daily * cfg.store_order_days))
            self.w.insert("product", (p.id, sku, name, p.category_id, drug_class, p.rx, form, strength, unit,
                                      reorder_point, reorder_qty, setup, setup))
            p.price_id = self.nid("product_price")
            self.w.insert("product_price", (p.price_id, p.id, p.price, setup, None, setup, setup))

        # Branch affinity: the same product can sell well at one branch and poorly at another.
        for b in self.stores:
            for rx in (False, True):
                group = [p for p in self.products if p.rx == rx]
                for p in group:
                    self.affinity[(b.id, p.id)] = rng.lognormvariate(0, cfg.affinity_sigma)
                total = sum(p.popularity * self.affinity[(b.id, p.id)] for p in group)
                group_pop = pop_sum[rx]
                for p in group:
                    share = p.popularity * self.affinity[(b.id, p.id)] / total
                    daily = p.base_daily * (share * group_pop / p.popularity) * b.size
                    self.store_levels[(b.id, p.id)] = (max(2, math.ceil(daily * cfg.store_cover_days)),
                                                       max(cfg.store_min_order, math.ceil(daily * cfg.store_order_days)))
                    self.warehouse_daily[p.id] += daily

    def _bootstrap_employees(self, day0: date) -> None:
        rng = self.rng
        roster = {"store": [("pharmacist", 2), ("assistant_pharmacist", 2), ("cashier", 3)],
                  "warehouse": [("pharmacist", 1), ("warehouse_staff", 4)]}
        for b in self.branches:
            opened = date.fromisoformat(next(s.opened_on for s in catalog.BRANCHES if s.code == b.code))
            for role, count in roster[b.type]:
                for _ in range(count):
                    eid = self.nid("employee")
                    hired = opened + timedelta(days=rng.randint(0, max(0, (day0 - opened).days - 30)))
                    license_no = f"SIPA/{eid:05d}/{hired.year}" if role == "pharmacist" else None
                    name, _gender = self.person_name()
                    self.w.insert("employee", (eid, b.id, name, role, license_no, hired, at(hired, 8), at(hired, 8)))
                    self.staff[b.id].append(Employee(eid, b.id, role))

    def _bootstrap_members(self, day0: date) -> None:
        rng = self.rng
        for _ in range(self.cfg.initial_members):
            registered = self.random_time(day0 - timedelta(days=rng.randint(0, 730)), 8, 20)
            tier = rng.choices(["basic", "silver", "gold"], [80, 15, 5])[0]
            self._new_member(registered, tier)

    def _new_member(self, ts: datetime, tier: str = "basic") -> Member:
        cfg, rng = self.cfg, self.rng
        branch = rng.choices(self.stores, [b.size for b in self.stores])[0]
        if rng.random() < 0.85:
            city_id = rng.choice(self.metro_cities[branch.metro])
        else:
            city_id = rng.choice(list(self.city_ids.values()))
        mid = self.nid("member")
        lifetime = int(rng.expovariate(1 / cfg.member_mean_lifetime_days))
        m = Member(mid, city_id, tier, ts, ts.date() + timedelta(days=lifetime), rng.lognormvariate(0, 0.8))
        name, gender = self.person_name()
        phone = "08" + str(rng.randint(10**9, 10**10 - 1))
        self.w.insert("member", (mid, f"M{mid:07d}", name, phone, rng.randint(1950, 2005), gender, city_id, tier,
                                 branch.id, ts, ts, ts))
        self.members.append(m)
        metro = self.city_metro[city_id]
        if metro:
            self.metro_members[metro].append(m)
        return m

    def _bootstrap_stock(self, day0: date) -> None:
        cfg, rng = self.cfg, self.rng
        ordered = at(day0 - timedelta(days=7), 10)
        for s in self.suppliers:
            lines = [(p, max(60, math.ceil(self.warehouse_daily[p.id] * 45))) for p in self.products_by_supplier[s.id]]
            po = self._create_po(s, day0 - timedelta(days=7), ordered, lines, schedule=False)

            def opening_expiry(qty: int, product_id: int) -> list[tuple[int, date]]:
                old = round(qty * 0.4)
                parts = [(old, day0 + timedelta(days=rng.randint(30, 400))),
                         (qty - old, day0 + timedelta(days=rng.randint(*self._shelf_range(product_id))))]
                return [(q, exp) for q, exp in parts if q > 0]

            self._receive(po, day0, at(day0, 8), {ln.id: ln.qty_ordered for ln in po.lines}, opening_expiry)

        min_expiry = day0 + timedelta(days=cfg.min_ship_shelf_days)
        for b in self.stores:
            lines = []
            for p in self.products:
                rp, rq = self.store_levels[(b.id, p.id)]
                for batch_id, take in allocate_fefo(self.batches_at(self.warehouse.id, p.id), rp + rq, day0, min_expiry):
                    lines.append((batch_id, take, p.id))
            transfer = self._ship(b, day0, at(day0, 9), lines, arrive_on=None)
            self._receive_transfer(transfer, at(day0, 15))

    # --- daily process -----------------------------------------------------------------

    def run(self, on_day_end: Callable[[date], None] | None = None) -> dict[str, int]:
        day0 = self.bootstrap()
        self.flush()
        if on_day_end:
            on_day_end(day0)
        for i in range(self.cfg.days):
            d = self.cfg.start + timedelta(days=i)
            self.simulate_day(i, d)
            self.flush()
            if on_day_end:
                on_day_end(d)
            if (i + 1) % 30 == 0 or i + 1 == self.cfg.days:
                self.log(f"day {i + 1}/{self.cfg.days} ({d}): {self.stats['sales']} sales, "
                         f"{self.stats['sale_lines']} lines")
        sync_identity_sequences(self.conn)
        return dict(self.stats)

    def flush(self) -> None:
        for key in self.dirty_stock:
            e = self.stock[key]
            if e.persisted:
                self.w.update(SQL_STOCK, e.id, (e.qty, e.updated_at, e.id))
            else:
                self.w.insert("stock_batch", (e.id, e.branch_id, e.batch_id, e.qty, e.created_at, e.updated_at))
                e.persisted = True
        self.dirty_stock.clear()
        self.w.flush(self.conn)

    def simulate_day(self, i: int, d: date) -> None:
        cfg = self.cfg
        self._expire_stock(d)
        if i in cfg.price_change_days:
            self._change_prices(d)
        if i == cfg.reclass_day:
            self._reclassify(d)
        if cfg.mutation_every_days and i % cfg.mutation_every_days == cfg.mutation_every_days // 2:
            self._mutate_employee(d)
        if d.day == 1:
            self._upgrade_tiers(d)
        self._receive_transfers(d)
        self._po_events(d)
        self._member_changes(d)
        self._sales(i, d)
        self._sync_offline(d)
        self._apply_voids(d)
        self._damage_and_loss(d)
        if (d + timedelta(days=1)).month != d.month:
            self._stock_opname(d)
        self._replenish_stores(d)
        self._reorder_warehouse(d)
        self._prune_index()

    def _expire_stock(self, d: date) -> None:
        ts = at(d, 0, 10)
        for entry in list(self.stock.values()):
            if entry.qty > 0 and self.batches[entry.batch_id].expiry <= d:
                self.adjust(entry.branch_id, entry.batch_id, -entry.qty, "expired", ts, "Dimusnahkan: kedaluwarsa")

    def _change_prices(self, d: date) -> None:
        rng = self.rng
        ts = at(d, 6)
        for p in rng.sample(self.products, round(len(self.products) * self.cfg.price_change_share)):
            pct = rng.uniform(0.05, 0.15)
            new_price = max(round_price(p.price * (1 + pct)), p.price + 100)
            p.cost = round(p.cost * (1 + pct * rng.uniform(0.6, 1.0)))
            self.w.update(SQL_PRICE_CLOSE, p.price_id, (ts, ts, p.price_id), before_inserts=True)
            p.price_id = self.nid("product_price")
            p.price = new_price
            self.w.insert("product_price", (p.price_id, p.id, new_price, ts, None, ts, ts))
            self.stats["price_changes"] += 1

    def _reclassify(self, d: date) -> None:
        ts = at(d, 6, 30)
        cid = self._new_category(catalog.RECLASS_CATEGORY, ts)
        for p in self.products:
            if p.ingredient in catalog.RECLASS_INGREDIENTS:
                p.category, p.category_id = catalog.RECLASS_CATEGORY, cid
                self.w.update(SQL_PRODUCT, p.id, (cid, ts, p.id))
                self.stats["reclassified_products"] += 1

    def _mutate_employee(self, d: date) -> None:
        rng = self.rng
        ts = at(d, 8)
        candidates = [e for b in self.stores for e in self.staff[b.id]
                      if sum(1 for x in self.staff[b.id] if x.role == e.role) >= 2]
        if not candidates:
            return
        emp = rng.choice(candidates)
        dest = rng.choice([b for b in self.stores if b.id != emp.branch_id])
        self.staff[emp.branch_id].remove(emp)
        emp.branch_id = dest.id
        self.staff[dest.id].append(emp)
        self.w.update(SQL_EMPLOYEE, emp.id, (dest.id, ts, emp.id))
        self.stats["employee_mutations"] += 1

    def _update_member(self, m: Member, ts: datetime) -> None:
        self.w.update(SQL_MEMBER, m.id, (m.city_id, m.tier, m.deleted_at, ts, m.id))

    def _upgrade_tiers(self, d: date) -> None:
        cfg = self.cfg
        ts = at(d, 1)
        for m in self.members:
            if m.deleted_at is not None:
                continue
            new_tier = m.tier
            if m.tier == "basic" and m.spend >= cfg.silver_spend:
                new_tier = "silver"
            elif m.tier == "silver" and m.spend >= cfg.gold_spend:
                new_tier = "gold"
            if new_tier != m.tier:
                m.tier = new_tier
                self._update_member(m, ts)
                self.stats["tier_upgrades"] += 1

    def _is_active(self, m: Member, d: date) -> bool:
        return m.deleted_at is None and m.churn_on > d and m.registered_at.date() < d

    def _member_changes(self, d: date) -> None:
        cfg, rng = self.cfg, self.rng
        for _ in range(poisson(rng, cfg.new_members_per_day)):
            self._new_member(self.random_time(d, 8, 20))
            self.stats["new_members"] += 1

        active = sum(1 for m in self.members if self._is_active(m, d))
        all_cities = list(self.city_ids.values())
        for _ in range(poisson(rng, active * cfg.member_move_rate)):
            m = self._random_active_member(d)
            if m is None:
                continue
            old_metro = self.city_metro[m.city_id]
            same_metro = [c for c in self.metro_cities.get(old_metro or "", []) if c != m.city_id]
            choices = same_metro if same_metro and rng.random() < 0.6 else [c for c in all_cities if c != m.city_id]
            m.city_id = rng.choice(choices)
            new_metro = self.city_metro[m.city_id]
            if old_metro != new_metro:
                if old_metro:
                    self.metro_members[old_metro].remove(m)
                if new_metro:
                    self.metro_members[new_metro].append(m)
            self._update_member(m, self.random_time(d, 8, 20))
            self.stats["member_moves"] += 1

        for _ in range(poisson(rng, active * cfg.member_delete_rate)):
            m = self._random_active_member(d)
            if m is None:
                continue
            m.deleted_at = self.random_time(d, 8, 20)
            self._update_member(m, m.deleted_at)
            self.stats["member_deletes"] += 1

    def _random_active_member(self, d: date) -> Member | None:
        for _ in range(50):
            m = self.rng.choice(self.members)
            if self._is_active(m, d):
                return m
        return None

    # --- sales -------------------------------------------------------------------------

    def _product_pools(self, b: Branch, month: int) -> dict[bool, tuple[list[Product], list[float]]]:
        rainy = month in catalog.RAINY_MONTHS
        pools: dict[bool, tuple[list[Product], list[float]]] = {}
        for rx in (False, True):
            group = [p for p in self.products if p.rx == rx]
            weights = [p.popularity * self.affinity[(b.id, p.id)]
                       * (catalog.RAINY_SEASON_FACTOR.get(p.category, 1.0) if rainy else 1.0) for p in group]
            pools[rx] = (group, list(accumulate(weights)))
        return pools

    def _pick(self, pool: tuple[list[Product], list[float]], k: int) -> list[Product]:
        products, cum = pool
        chosen: list[Product] = []
        for _ in range(k * 4):
            if len(chosen) >= k:
                break
            p = self.rng.choices(products, cum_weights=cum)[0]
            if all(p is not c for c in chosen):
                chosen.append(p)
        return chosen

    def _sales(self, i: int, d: date) -> None:
        cfg, rng = self.cfg, self.rng
        dow_factor = {5: 1.15, 6: 0.9}.get(d.weekday(), 1.0)
        members: dict[str, tuple[list[Member], list[float]]] = {}
        for metro, lst in self.metro_members.items():
            act = [m for m in lst if self._is_active(m, d)]
            members[metro] = (act, list(accumulate(m.loyalty for m in act)))

        for b in self.stores:
            pools = self._product_pools(b, d.month)
            window = self.offline.get(b.id)
            if (i < cfg.days - 3 and (window is None or window[1] < at(d, 7))
                    and rng.random() < cfg.offline_prob):
                start = at(d, rng.randint(8, 18), rng.randint(0, 59))
                self.offline[b.id] = (start, start + timedelta(minutes=rng.randint(60, cfg.offline_max_hours * 60)))
                self.stats["offline_episodes"] += 1
            n = poisson(rng, cfg.tx_per_store_day * b.size * dow_factor)
            times = sorted(at(d, rng.choices(SALE_HOURS, SALE_HOUR_WEIGHTS)[0], rng.randint(0, 59), rng.randint(0, 59))
                           for _ in range(n))
            for ts in times:
                self._make_sale(i, d, b, ts, pools, members.get(b.metro or "", ([], [])))

    def _make_sale(self, i: int, d: date, b: Branch, ts: datetime,
                   pools: dict[bool, tuple[list[Product], list[float]]],
                   members: tuple[list[Member], list[float]]) -> None:
        cfg, rng = self.cfg, self.rng
        member = None
        if members[0] and rng.random() < cfg.member_share:
            member = rng.choices(members[0], cum_weights=members[1])[0]

        items: list[tuple[Product, int]] = []
        if rng.random() < cfg.rx_share:
            items += [(p, rng.choices(*RX_QTY)[0]) for p in self._pick(pools[True], rng.choices(*RX_ITEMS)[0])]
            n_otc = rng.choices(*RX_OTC_ITEMS)[0]
        else:
            n_otc = rng.choices(*NONRX_ITEMS)[0]
        items += [(p, rng.choices(*OTC_QTY)[0]) for p in self._pick(pools[False], n_otc)]

        lines: list[tuple[Product, int, int]] = []
        for p, qty in items:
            alloc = allocate_fefo(self.batches_at(b.id, p.id), qty, d)
            if sum(t for _b, t in alloc) < qty:
                self.stats["short_items"] += 1
            lines += [(p, batch_id, take) for batch_id, take in alloc]
        if not lines:
            self.stats["lost_sales"] += 1
            return

        window = self.offline.get(b.id)
        offline = window is not None and window[0] <= ts < window[1]
        synced_at = (window[1] if offline else ts) + timedelta(seconds=rng.randint(1, 600 if offline else 30))

        sale_id = self.nid("sale")
        rows: list[tuple[str, tuple[Any, ...]]] = []
        prescription_id = None
        if any(p.rx for p, _b, _q in lines):
            prescription_id = self.nid("prescription")
            doctor, _g = self.person_name()
            received = ts - timedelta(minutes=rng.randint(2, 20))
            issued = d - timedelta(days=rng.choices([0, 1, 2, 3], [60, 25, 10, 5])[0])
            rows.append(("prescription", (prescription_id, self.docno("RX", b.code, d), b.id,
                                          member.id if member else None,
                                          f"dr. {doctor}{rng.choice(catalog.DOCTOR_SUFFIXES)}", issued, received,
                                          received, synced_at)))

        cashier = self.pick_staff(b.id, "cashier")
        rows.append(("sale", (sale_id, self.docno("S", b.code, d), b.id, cashier.id, member.id if member else None,
                              prescription_id, "completed", ts, synced_at, None, ts, synced_at)))
        pct = cfg.discount_for(member.tier) if member else 0.0
        total = 0
        for n, (p, batch_id, qty) in enumerate(lines, start=1):
            discount = 0 if p.rx else round(qty * p.price * pct)
            total += qty * p.price - discount
            rows.append(("sale_line", (self.nid("sale_line"), sale_id, n, batch_id, qty, p.price, discount,
                                       ts, synced_at)))
            self.change_stock(b.id, batch_id, -qty, ts)

        method = rng.choices(*PAYMENT_METHODS)[0]
        if total >= 20_000 and rng.random() < cfg.split_payment_prob:
            cash = min(total - 100, round_price(total * rng.uniform(0.2, 0.6)))
            parts = [("cash", cash), ("qris", total - cash)]
        else:
            parts = [(method, total)]
        for method, amount in parts:
            rows.append(("payment", (self.nid("payment"), sale_id, method, amount, ts, ts, synced_at)))

        if member:
            member.spend += total
        self.stats["sales"] += 1
        self.stats["sale_lines"] += len(lines)
        if offline:
            self.pending_sync[synced_at.date()].append(rows)
            self.stats["offline_sales"] += 1
            return
        for table, row in rows:
            self.w.insert(table, row)
        if i + 1 < cfg.days and rng.random() < cfg.void_prob:
            self.voids_due[d + timedelta(days=1)].append(
                VoidPlan(sale_id, b.id, member, total, [(batch_id, qty) for _p, batch_id, qty in lines]))

    def _sync_offline(self, d: date) -> None:
        for rows in self.pending_sync.pop(d, []):
            for table, row in rows:
                self.w.insert(table, row)

    def _apply_voids(self, d: date) -> None:
        for plan in self.voids_due.pop(d, []):
            ts = self.random_time(d, 8, 11)
            self.w.update(SQL_SALE_VOID, plan.sale_id, ("voided", ts, ts, plan.sale_id))
            for batch_id, qty in plan.lines:
                self.change_stock(plan.branch_id, batch_id, qty, ts)
            if plan.member:
                plan.member.spend -= plan.total
            self.stats["voids"] += 1

    # --- stock: adjustments, transfers, purchasing ----------------------------------------------

    def _damage_and_loss(self, d: date) -> None:
        cfg, rng = self.cfg, self.rng
        for b in self.branches:
            if rng.random() < cfg.damage_prob and (e := self.random_stock(b.id, d)):
                self.adjust(b.id, e.batch_id, -rng.randint(1, min(2, e.qty)), "damaged", self.random_time(d, 10, 19),
                            "Kemasan rusak")
            if b.type == "store" and rng.random() < cfg.lost_prob and (e := self.random_stock(b.id, d)):
                self.adjust(b.id, e.batch_id, -1, "lost", self.random_time(d, 10, 19), "Tidak ditemukan saat cek rak")

    def _stock_opname(self, d: date) -> None:
        ts = at(d, 21, 30)
        for b in self.stores:
            for _ in range(self.cfg.opname_items):
                e = self.random_stock(b.id, d)
                delta = self.rng.choice([-2, -1, -1, 1])
                if e and e.qty + delta >= 0:
                    self.adjust(b.id, e.batch_id, delta, "opname", ts, "Selisih stock opname bulanan")

    def _ship(self, to: Branch, d: date, ts: datetime, lines: list[tuple[int, int, int]],
              arrive_on: date | None) -> Transfer:
        wh = self.warehouse
        tid = self.nid("stock_transfer")
        self.w.insert("stock_transfer", (tid, self.docno("TR", wh.code, d), wh.id, to.id, "in_transit", ts, None, ts, ts))
        for batch_id, qty, product_id in lines:
            self.w.insert("stock_transfer_line", (self.nid("stock_transfer_line"), tid, batch_id, qty, ts, ts))
            self.change_stock(wh.id, batch_id, -qty, ts)
            self.in_transit[(to.id, product_id)] += qty
        transfer = Transfer(tid, to.id, lines)
        if arrive_on:
            self.arrivals[arrive_on].append(transfer)
        self.stats["transfers"] += 1
        return transfer

    def _receive_transfer(self, transfer: Transfer, ts: datetime) -> None:
        self.w.update(SQL_TRANSFER, transfer.id, ("received", ts, ts, transfer.id))
        for batch_id, qty, product_id in transfer.lines:
            self.change_stock(transfer.to_branch_id, batch_id, qty, ts)
            self.in_transit[(transfer.to_branch_id, product_id)] -= qty

    def _receive_transfers(self, d: date) -> None:
        for transfer in self.arrivals.pop(d, []):
            self._receive_transfer(transfer, self.random_time(d, 8, 10))

    def _replenish_stores(self, d: date) -> None:
        wh = self.warehouse
        ts = at(d, 20, self.rng.randint(0, 30))
        min_expiry = d + timedelta(days=self.cfg.min_ship_shelf_days)
        for b in self.stores:
            lines = []
            for p in self.products:
                reorder_point, reorder_qty = self.store_levels[(b.id, p.id)]
                if self.on_hand(b.id, p.id, d) + self.in_transit[(b.id, p.id)] >= reorder_point:
                    continue
                for batch_id, take in allocate_fefo(self.batches_at(wh.id, p.id), reorder_qty, d, min_expiry):
                    lines.append((batch_id, take, p.id))
            if lines:
                self._ship(b, d, ts, lines, arrive_on=d + timedelta(days=b.transit_days))

    def _reorder_warehouse(self, d: date) -> None:
        cfg = self.cfg
        min_expiry = d + timedelta(days=cfg.min_ship_shelf_days)
        for s in self.suppliers:
            lines = []
            for p in self.products_by_supplier[s.id]:
                daily = self.warehouse_daily[p.id]
                available = self.on_hand(self.warehouse.id, p.id, min_expiry) + self.on_order[p.id]
                if available < daily * (s.spec.lead_days + cfg.warehouse_buffer_days):
                    qty = math.ceil(daily * cfg.warehouse_order_days / 10) * 10
                    lines.append((p, max(cfg.warehouse_min_order, qty)))
            if lines:
                self._create_po(s, d, self.random_time(d, 16, 17), lines, schedule=True)

    def _create_po(self, s: Supplier, d: date, ts: datetime, lines: list[tuple[Product, int]],
                   schedule: bool) -> PurchaseOrder:
        cfg, rng = self.cfg, self.rng
        po_id = self.nid("purchase_order")
        expected = d + timedelta(days=s.spec.lead_days)
        self.w.insert("purchase_order", (po_id, self.docno("PO", self.warehouse.code, d), s.id, self.warehouse.id,
                                         "ordered", ts, expected, ts, ts))
        po = PurchaseOrder(po_id, s.id, "ordered", [])
        for p, qty in lines:
            line = POLine(self.nid("purchase_order_line"), p.id, qty, p.cost)
            po.lines.append(line)
            self.w.insert("purchase_order_line", (line.id, po_id, p.id, qty, p.cost, ts, ts))
            self.on_order[p.id] += qty
        self.stats["purchase_orders"] += 1
        if not schedule:
            return po
        if rng.random() < cfg.po_cancel_prob:
            self.cancels_due[d + timedelta(days=1)].append(po)
            return po
        delay = rng.randint(1, 5) if rng.random() < s.spec.late_prob else rng.choice([0, 0, 0, 0, -1])
        arrive = max(d + timedelta(days=1), expected + timedelta(days=delay))
        kind = "partial" if rng.random() < s.spec.partial_prob else "full"
        self.receipts_due[arrive].append((po, kind))
        return po

    def _shelf_range(self, product_id: int) -> tuple[int, int]:
        form = self.products[product_id - 1].form
        return self.cfg.shelf_days_short if form in catalog.SHORT_SHELF_FORMS else self.cfg.shelf_days_solid

    def _set_po_status(self, po: PurchaseOrder, status: str, ts: datetime) -> None:
        po.status = status
        self.w.update(SQL_PO, po.id, (status, po.paid_at, po.cancelled_at, ts, po.id))

    def _po_events(self, d: date) -> None:
        rng = self.rng
        for po in self.cancels_due.pop(d, []):
            po.cancelled_at = self.random_time(d, 8, 9)
            for line in po.lines:
                self.on_order[line.product_id] -= line.qty_ordered - line.qty_received
            self._set_po_status(po, "cancelled", po.cancelled_at)
            self.stats["po_cancelled"] += 1

        for po, kind in self.receipts_due.pop(d, []):
            ts = self.random_time(d, 10, 15)
            remaining = {ln.id: ln.qty_ordered - ln.qty_received for ln in po.lines}
            if kind == "partial":
                qty = {lid: max(1, math.floor(r * rng.uniform(0.6, 0.9))) for lid, r in remaining.items() if r > 0}
                self.stats["po_partial"] += 1
            else:
                qty = remaining
            self._receive(po, d, ts, qty)
            if any(ln.qty_received < ln.qty_ordered for ln in po.lines):
                self.receipts_due[d + timedelta(days=rng.randint(2, 6))].append((po, "full"))

        for po in self.payments_due.pop(d, []):
            po.paid_at = self.random_time(d, 11, 14)
            self._set_po_status(po, "paid", po.paid_at)

    def _receive(self, po: PurchaseOrder, d: date, ts: datetime, qty_by_line: dict[int, int],
                 expiry_split: Callable[[int, int], list[tuple[int, date]]] | None = None) -> None:
        rng = self.rng
        wh = self.warehouse
        supplier = next(s for s in self.suppliers if s.id == po.supplier_id)
        if not any(q > 0 for q in qty_by_line.values()):
            return
        rid = self.nid("goods_receipt")
        staff = self.pick_staff(wh.id, "warehouse_staff")
        self.w.insert("goods_receipt", (rid, self.docno("GR", wh.code, d), po.id, wh.id, ts, staff.id, ts, ts))
        for line in po.lines:
            qty = qty_by_line.get(line.id, 0)
            if qty <= 0:
                continue
            if expiry_split:
                parts = expiry_split(qty, line.product_id)
            elif rng.random() < supplier.spec.short_dated_prob:
                parts = [(qty, d + timedelta(days=rng.randint(*self.cfg.shelf_days_short_dated)))]
                self.stats["short_dated_batches"] += 1
            else:
                parts = [(qty, d + timedelta(days=rng.randint(*self._shelf_range(line.product_id))))]
            for part_qty, expiry in parts:
                bid = self.nid("batch")
                self.batches[bid] = Batch(bid, line.product_id, expiry)
                batch_no = f"{supplier.spec.code.replace('PBF-', 'P')}-{d:%y%m}-{bid:05d}"
                self.w.insert("batch", (bid, line.product_id, supplier.id, batch_no, expiry, line.unit_cost, ts, ts))
                self.w.insert("goods_receipt_line", (self.nid("goods_receipt_line"), rid, line.id, bid, part_qty, ts, ts))
                self.change_stock(wh.id, bid, part_qty, ts)
            line.qty_received += qty
            self.on_order[line.product_id] -= qty
        if all(ln.qty_received >= ln.qty_ordered for ln in po.lines):
            self._set_po_status(po, "received", ts)
            self.payments_due[d + timedelta(days=self.cfg.payment_term_days)].append(po)
        else:
            self._set_po_status(po, "partially_received", ts)
