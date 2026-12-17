from datetime import date

from simulator.fefo import allocate_fefo

TODAY = date(2025, 6, 1)


def test_mengambil_batch_dengan_kedaluwarsa_terdekat_dulu():
    batches = [(1, date(2026, 1, 1), 10), (2, date(2025, 9, 1), 10), (3, date(2025, 12, 1), 10)]
    assert allocate_fefo(batches, 5, TODAY) == [(2, 5)]


def test_memecah_ke_beberapa_batch_bila_satu_batch_tidak_cukup():
    batches = [(1, date(2026, 1, 1), 10), (2, date(2025, 9, 1), 3)]
    assert allocate_fefo(batches, 8, TODAY) == [(2, 3), (1, 5)]


def test_melewati_batch_kedaluwarsa_dan_kosong():
    batches = [(1, TODAY, 10), (2, date(2025, 5, 1), 10), (3, date(2025, 7, 1), 0), (4, date(2025, 8, 1), 4)]
    assert allocate_fefo(batches, 2, TODAY) == [(4, 2)]


def test_mengembalikan_sebagian_bila_stok_kurang():
    assert allocate_fefo([(1, date(2026, 1, 1), 2)], 5, TODAY) == [(1, 2)]
    assert allocate_fefo([], 5, TODAY) == []


def test_min_expiry_menolak_batch_yang_hampir_kedaluwarsa():
    batches = [(1, date(2025, 6, 20), 10), (2, date(2025, 12, 1), 10)]
    assert allocate_fefo(batches, 5, TODAY, min_expiry=date(2025, 7, 1)) == [(2, 5)]


def test_seri_kedaluwarsa_diurutkan_berdasarkan_batch_id():
    batches = [(9, date(2025, 9, 1), 5), (4, date(2025, 9, 1), 5)]
    assert allocate_fefo(batches, 7, TODAY) == [(4, 5), (9, 2)]
