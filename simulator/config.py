"""Parameter simulasi. Nilai bawaan menghasilkan ±1 tahun data untuk 8 apotek."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class SimConfig:
    seed: int = 42
    start: date = date(2025, 1, 1)
    days: int = 365

    # Penjualan
    tx_per_store_day: float = 70.0  # rata-rata transaksi per hari untuk cabang ber-size 1.0
    rx_share: float = 0.18  # porsi transaksi yang membawa resep
    member_share: float = 0.35  # porsi transaksi oleh member
    member_discount: tuple[tuple[str, float], ...] = (("basic", 0.0), ("silver", 0.05), ("gold", 0.10))
    offline_prob: float = 0.03  # peluang kasir satu cabang offline di satu hari
    offline_max_hours: int = 48
    void_prob: float = 0.005  # peluang transaksi dibatalkan esok harinya
    split_payment_prob: float = 0.04

    # Member
    initial_members: int = 3000
    new_members_per_day: float = 14.0
    member_move_rate: float = 0.0005  # per member aktif per hari
    member_delete_rate: float = 0.00015
    member_mean_lifetime_days: float = 240.0
    silver_spend: int = 750_000
    gold_spend: int = 2_500_000

    # Perubahan master data (indeks hari, 0 = hari pertama simulasi)
    price_change_days: tuple[int, ...] = (95, 200, 300)
    price_change_share: float = 0.2
    reclass_day: int = 150
    mutation_every_days: int = 30

    # Stok
    damage_prob: float = 0.15  # per cabang per hari
    lost_prob: float = 0.05
    opname_items: int = 5  # item yang selisih saat stock opname akhir bulan
    affinity_sigma: float = 0.9  # sebaran afinitas produk per cabang (lognormal); besar = makin beda antar cabang
    store_min_order: int = 10  # jumlah minimum per kiriman ke cabang (satu boks)
    store_cover_days: int = 7  # titik pesan ulang cabang = permintaan × hari ini
    store_order_days: int = 14
    warehouse_buffer_days: int = 10
    warehouse_order_days: int = 30
    warehouse_min_order: int = 100  # MOQ supplier per baris PO (satu karton)
    min_ship_shelf_days: int = 30  # batch yang kedaluwarsa < N hari lagi tidak dikirim ke cabang
    shelf_days_solid: tuple[int, int] = (540, 1080)  # umur simpan tablet, kapsul, dll.
    shelf_days_short: tuple[int, int] = (240, 480)  # sediaan di catalog.SHORT_SHELF_FORMS
    shelf_days_short_dated: tuple[int, int] = (90, 200)  # batch "short-dated" dari supplier
    po_cancel_prob: float = 0.01
    payment_term_days: int = 30

    def discount_for(self, tier: str) -> float:
        return dict(self.member_discount)[tier]
