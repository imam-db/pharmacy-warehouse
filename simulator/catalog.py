"""Static reference data for the simulator: cities, branches, suppliers, categories, products, names.

All product names use generic active-ingredient names (no brand names). Prices are in
rupiah per sales unit and purely illustrative. Person names are built from common lists
and do not refer to anyone.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- Locations -------------------------------------------------------------------

# (city name, province, metro area the branch serves)
CITIES: list[tuple[str, str, str | None]] = [
    ("Jakarta", "DKI Jakarta", "Jakarta"),
    ("Bekasi", "Jawa Barat", "Jakarta"),
    ("Depok", "Jawa Barat", "Jakarta"),
    ("Bandung", "Jawa Barat", "Bandung"),
    ("Cimahi", "Jawa Barat", "Bandung"),
    ("Surabaya", "Jawa Timur", "Surabaya"),
    ("Sidoarjo", "Jawa Timur", "Surabaya"),
    ("Yogyakarta", "DI Yogyakarta", "Yogyakarta"),
    ("Sleman", "DI Yogyakarta", "Yogyakarta"),
    ("Semarang", "Jawa Tengah", None),
]


@dataclass(frozen=True)
class BranchSpec:
    code: str
    name: str
    branch_type: str
    city: str
    size: float  # transaction volume multiplier
    transit_days: int  # shipping time from the central warehouse
    opened_on: str


BRANCHES: list[BranchSpec] = [
    BranchSpec("GDG-01", "Gudang Pusat Cakung", "warehouse", "Jakarta", 0.0, 0, "2018-03-01"),
    BranchSpec("JKT-01", "Apotek Sehat Bersama Tebet", "store", "Jakarta", 1.3, 1, "2018-06-01"),
    BranchSpec("JKT-02", "Apotek Sehat Bersama Kemang", "store", "Jakarta", 1.0, 1, "2019-02-15"),
    BranchSpec("JKT-03", "Apotek Sehat Bersama Rawamangun", "store", "Jakarta", 0.8, 1, "2021-09-01"),
    BranchSpec("BDG-01", "Apotek Sehat Bersama Dago", "store", "Bandung", 1.1, 1, "2019-08-01"),
    BranchSpec("BDG-02", "Apotek Sehat Bersama Buahbatu", "store", "Bandung", 0.7, 1, "2022-04-01"),
    BranchSpec("SBY-01", "Apotek Sehat Bersama Darmo", "store", "Surabaya", 1.2, 2, "2020-01-10"),
    BranchSpec("SBY-02", "Apotek Sehat Bersama Rungkut", "store", "Surabaya", 0.8, 2, "2023-02-01"),
    BranchSpec("YOG-01", "Apotek Sehat Bersama Kaliurang", "store", "Yogyakarta", 0.9, 2, "2021-03-01"),
]


@dataclass(frozen=True)
class SupplierSpec:
    code: str
    name: str
    city: str
    lead_days: int
    late_prob: float  # chance of arriving late
    short_dated_prob: float  # chance of shipping a short-dated batch
    partial_prob: float  # chance of a short delivery at the first receipt


SUPPLIERS: list[SupplierSpec] = [
    SupplierSpec("PBF-01", "PBF Nusantara Medika", "Jakarta", 2, 0.08, 0.02, 0.03),
    SupplierSpec("PBF-02", "PBF Sinar Farma", "Jakarta", 3, 0.15, 0.05, 0.08),
    SupplierSpec("PBF-03", "PBF Mitra Sehat Utama", "Bandung", 3, 0.10, 0.03, 0.05),
    SupplierSpec("PBF-04", "PBF Karya Husada", "Surabaya", 4, 0.25, 0.12, 0.12),
    SupplierSpec("PBF-05", "PBF Bina Farmasi", "Semarang", 4, 0.12, 0.04, 0.06),
    SupplierSpec("PBF-06", "PBF Cahaya Abadi", "Jakarta", 2, 0.05, 0.08, 0.04),
]

# --- Products -------------------------------------------------------------------

CATEGORIES: list[str] = [
    "Analgesik & Antipiretik",
    "Batuk & Flu",
    "Antibiotik",
    "Vitamin & Suplemen",
    "Saluran Cerna",
    "Kulit",
    "Mata & THT",
    "Kardiovaskular",
    "Antidiabetes",
    "Antialergi",
    "Sistem Saraf",
    "Obat Luar & P3K",
]

# Category created mid-simulation, and the active ingredients moved into it.
RECLASS_CATEGORY = "Imunomodulator"
RECLASS_INGREDIENTS = ("Vitamin C", "Zinc", "Echinacea")

# Rainy-season (November–March) demand multiplier per category.
RAINY_SEASON_FACTOR: dict[str, float] = {
    "Batuk & Flu": 1.6,
    "Vitamin & Suplemen": 1.3,
    RECLASS_CATEGORY: 1.3,
    "Antialergi": 1.15,
    "Saluran Cerna": 1.1,
}
RAINY_MONTHS = (11, 12, 1, 2, 3)

# (dosage form, strength, sales unit, selling price in rupiah)
Variant = tuple[str, str | None, str, int]


@dataclass(frozen=True)
class Ingredient:
    name: str
    category: str
    drug_class: str
    popularity: float
    variants: tuple[Variant, ...]


def _i(name: str, category: str, drug_class: str, popularity: float, *variants: Variant) -> Ingredient:
    return Ingredient(name, category, drug_class, popularity, tuple(variants))


A, B, AB, VS, SC, KL, MT, KV, AD, AA, SS, P3K = CATEGORIES

INGREDIENTS: list[Ingredient] = [
    # Analgesics & antipyretics
    _i("Paracetamol", A, "bebas", 10, ("tablet", "500 mg", "strip", 6000), ("tablet", "650 mg", "strip", 8000),
       ("sirup", "120 mg/5 ml", "botol", 18000), ("tetes", "100 mg/ml", "botol", 25000)),
    _i("Ibuprofen", A, "bebas_terbatas", 6, ("tablet", "200 mg", "strip", 7000), ("tablet", "400 mg", "strip", 10000),
       ("suspensi", "100 mg/5 ml", "botol", 28000)),
    _i("Asam Mefenamat", A, "keras", 5, ("tablet", "500 mg", "strip", 8000), ("kapsul", "250 mg", "strip", 6000)),
    _i("Natrium Diklofenak", A, "keras", 3, ("tablet", "50 mg", "strip", 9000), ("gel", "1%", "tube", 35000)),
    _i("Meloksikam", A, "keras", 2, ("tablet", "7,5 mg", "strip", 12000), ("tablet", "15 mg", "strip", 18000)),
    _i("Tramadol", A, "keras", 0.8, ("kapsul", "50 mg", "strip", 15000)),
    _i("Kodein", A, "narkotika", 0.4, ("tablet", "10 mg", "strip", 25000), ("tablet", "20 mg", "strip", 40000)),
    # Cough & flu
    _i("Dekstrometorfan", B, "bebas_terbatas", 5, ("sirup", "15 mg/5 ml", "botol", 16000), ("tablet", "15 mg", "strip", 5000)),
    _i("Guaifenesin", B, "bebas", 4, ("sirup", "100 mg/5 ml", "botol", 15000), ("tablet", "100 mg", "strip", 4500)),
    _i("Ambroksol", B, "keras", 5, ("tablet", "30 mg", "strip", 6000), ("sirup", "15 mg/5 ml", "botol", 22000)),
    _i("Bromheksin", B, "bebas_terbatas", 3, ("tablet", "8 mg", "strip", 5500), ("sirup", "4 mg/5 ml", "botol", 19000)),
    _i("Pseudoefedrin", B, "bebas_terbatas", 3, ("tablet", "30 mg", "strip", 9000)),
    _i("Obat Flu Kombinasi", B, "bebas_terbatas", 7, ("tablet", None, "strip", 4000), ("sirup", None, "botol", 17000)),
    _i("Salbutamol", B, "keras", 2, ("tablet", "2 mg", "strip", 5000), ("tablet", "4 mg", "strip", 7000),
       ("inhaler", "100 mcg", "pcs", 85000)),
    # Antibiotics
    _i("Amoksisilin", AB, "keras", 5, ("kapsul", "500 mg", "strip", 12000), ("sirup kering", "125 mg/5 ml", "botol", 20000)),
    _i("Sefadroksil", AB, "keras", 3, ("kapsul", "500 mg", "strip", 25000), ("sirup kering", "125 mg/5 ml", "botol", 35000)),
    _i("Siprofloksasin", AB, "keras", 2.5, ("tablet", "500 mg", "strip", 18000)),
    _i("Azitromisin", AB, "keras", 2.5, ("tablet", "500 mg", "strip", 45000), ("sirup kering", "200 mg/5 ml", "botol", 60000)),
    _i("Metronidazol", AB, "keras", 1.5, ("tablet", "500 mg", "strip", 9000)),
    _i("Kotrimoksazol", AB, "keras", 1.5, ("tablet", "480 mg", "strip", 7000), ("suspensi", "240 mg/5 ml", "botol", 18000)),
    _i("Klindamisin", AB, "keras", 1.2, ("kapsul", "300 mg", "strip", 30000)),
    _i("Doksisiklin", AB, "keras", 1, ("kapsul", "100 mg", "strip", 15000)),
    # Vitamins & supplements
    _i("Vitamin C", VS, "bebas", 8, ("tablet", "500 mg", "strip", 10000), ("tablet effervescent", "1000 mg", "tube", 45000),
       ("tablet hisap", "50 mg", "botol", 15000)),
    _i("Vitamin B Kompleks", VS, "bebas", 4, ("tablet", None, "strip", 5000)),
    _i("Vitamin B1 B6 B12", VS, "bebas", 3, ("tablet", None, "strip", 12000)),
    _i("Vitamin D3", VS, "bebas", 3, ("kapsul", "1000 IU", "botol", 65000), ("kapsul", "5000 IU", "botol", 110000)),
    _i("Zinc", VS, "bebas", 3, ("tablet", "20 mg", "strip", 25000), ("sirup", "10 mg/5 ml", "botol", 40000)),
    _i("Multivitamin Anak", VS, "bebas", 4, ("sirup", None, "botol", 35000), ("tablet kunyah", None, "botol", 45000)),
    _i("Asam Folat", VS, "bebas", 2, ("tablet", "400 mcg", "botol", 20000), ("tablet", "1 mg", "strip", 6000)),
    _i("Kalsium Laktat", VS, "bebas", 2, ("tablet", "500 mg", "botol", 18000)),
    _i("Echinacea", VS, "bebas", 1.5, ("kapsul", "250 mg", "botol", 75000)),
    _i("Ferro Sulfat", VS, "bebas", 2, ("tablet", "300 mg", "strip", 6000)),
    _i("Minyak Ikan Omega-3", VS, "bebas", 2.5, ("kapsul lunak", "1000 mg", "botol", 95000)),
    # Digestive
    _i("Antasida", SC, "bebas", 6, ("tablet kunyah", None, "strip", 3500), ("suspensi", None, "botol", 15000)),
    _i("Omeprazol", SC, "keras", 4, ("kapsul", "20 mg", "strip", 15000)),
    _i("Lansoprazol", SC, "keras", 2, ("kapsul", "30 mg", "strip", 22000)),
    _i("Famotidin", SC, "keras", 1.5, ("tablet", "20 mg", "strip", 12000)),
    _i("Loperamid", SC, "bebas_terbatas", 3, ("tablet", "2 mg", "strip", 6000)),
    _i("Oralit", SC, "bebas", 4, ("serbuk", "200 ml", "sachet", 2000)),
    _i("Domperidon", SC, "keras", 3, ("tablet", "10 mg", "strip", 9000), ("suspensi", "5 mg/5 ml", "botol", 30000)),
    _i("Bisakodil", SC, "bebas_terbatas", 2, ("tablet", "5 mg", "strip", 5000), ("supositoria", "10 mg", "pcs", 12000)),
    _i("Attapulgit", SC, "bebas", 3, ("tablet", "600 mg", "strip", 7000)),
    _i("Ondansetron", SC, "keras", 1, ("tablet", "4 mg", "strip", 25000), ("tablet", "8 mg", "strip", 40000)),
    # Skin
    _i("Hidrokortison", KL, "keras", 2, ("krim", "1%", "tube", 15000), ("krim", "2,5%", "tube", 20000)),
    _i("Mikonazol", KL, "bebas_terbatas", 2.5, ("krim", "2%", "tube", 18000), ("bedak", "2%", "botol", 25000)),
    _i("Ketokonazol", KL, "keras", 2, ("krim", "2%", "tube", 22000), ("sampo", "2%", "botol", 45000),
       ("tablet", "200 mg", "strip", 20000)),
    _i("Asam Salisilat", KL, "bebas", 2, ("salep", "2%", "tube", 9000)),
    _i("Asiklovir", KL, "keras", 1.5, ("krim", "5%", "tube", 15000), ("tablet", "400 mg", "strip", 20000)),
    _i("Kalamin", KL, "bebas", 2.5, ("losion", None, "botol", 15000)),
    _i("Gentamisin", KL, "keras", 1.5, ("salep", "0,1%", "tube", 12000)),
    # Eye & ENT
    _i("Tetrahidrozolin", MT, "bebas_terbatas", 3, ("tetes mata", "0,05%", "botol", 18000)),
    _i("Kloramfenikol", MT, "keras", 2, ("tetes mata", "0,5%", "botol", 20000), ("salep mata", "1%", "tube", 15000)),
    _i("Air Mata Buatan", MT, "bebas", 2, ("tetes mata", "15 ml", "botol", 30000)),
    _i("Ofloksasin", MT, "keras", 1, ("tetes telinga", "0,3%", "botol", 45000)),
    # Cardiovascular
    _i("Amlodipin", KV, "keras", 5, ("tablet", "5 mg", "strip", 8000), ("tablet", "10 mg", "strip", 12000)),
    _i("Kaptopril", KV, "keras", 2, ("tablet", "12,5 mg", "strip", 4000), ("tablet", "25 mg", "strip", 5000)),
    _i("Lisinopril", KV, "keras", 1.5, ("tablet", "10 mg", "strip", 12000)),
    _i("Kandesartan", KV, "keras", 2.5, ("tablet", "8 mg", "strip", 25000), ("tablet", "16 mg", "strip", 40000)),
    _i("Bisoprolol", KV, "keras", 2, ("tablet", "2,5 mg", "strip", 20000), ("tablet", "5 mg", "strip", 28000)),
    _i("Simvastatin", KV, "keras", 3.5, ("tablet", "10 mg", "strip", 9000), ("tablet", "20 mg", "strip", 12000)),
    _i("Atorvastatin", KV, "keras", 3, ("tablet", "20 mg", "strip", 25000)),
    _i("Furosemid", KV, "keras", 1.2, ("tablet", "40 mg", "strip", 5000)),
    _i("Klopidogrel", KV, "keras", 1.5, ("tablet", "75 mg", "strip", 30000)),
    # Antidiabetics
    _i("Metformin", AD, "keras", 5, ("tablet", "500 mg", "strip", 6000), ("tablet", "850 mg", "strip", 8000)),
    _i("Glimepirid", AD, "keras", 3, ("tablet", "1 mg", "strip", 12000), ("tablet", "2 mg", "strip", 16000)),
    _i("Glibenklamid", AD, "keras", 1.5, ("tablet", "5 mg", "strip", 4000)),
    _i("Akarbose", AD, "keras", 1, ("tablet", "50 mg", "strip", 25000)),
    # Antiallergics
    _i("Klorfeniramin Maleat", AA, "bebas_terbatas", 5, ("tablet", "4 mg", "strip", 2500)),
    _i("Setirizin", AA, "keras", 4, ("tablet", "10 mg", "strip", 6000), ("sirup", "5 mg/5 ml", "botol", 25000)),
    _i("Loratadin", AA, "keras", 2.5, ("tablet", "10 mg", "strip", 9000)),
    _i("Deksametason", AA, "keras", 3, ("tablet", "0,5 mg", "strip", 3000)),
    _i("Metilprednisolon", AA, "keras", 2.5, ("tablet", "4 mg", "strip", 10000), ("tablet", "16 mg", "strip", 30000)),
    # Nervous system
    _i("Alprazolam", SS, "psikotropika", 0.6, ("tablet", "0,5 mg", "strip", 20000), ("tablet", "1 mg", "strip", 32000)),
    _i("Diazepam", SS, "psikotropika", 0.6, ("tablet", "2 mg", "strip", 8000), ("tablet", "5 mg", "strip", 12000)),
    _i("Klobazam", SS, "psikotropika", 0.3, ("tablet", "10 mg", "strip", 30000)),
    _i("Amitriptilin", SS, "keras", 0.6, ("tablet", "25 mg", "strip", 8000)),
    _i("Betahistin", SS, "keras", 1.2, ("tablet", "6 mg", "strip", 15000), ("tablet", "24 mg", "strip", 45000)),
    _i("Flunarizin", SS, "keras", 1, ("kapsul", "5 mg", "strip", 12000)),
    # Topicals & first aid
    _i("Povidon Iodin", P3K, "bebas", 3, ("larutan", "10% 30 ml", "botol", 18000), ("larutan", "10% 60 ml", "botol", 30000)),
    _i("Alkohol 70%", P3K, "bebas", 2.5, ("larutan", "100 ml", "botol", 12000)),
    _i("Minyak Kayu Putih", P3K, "bebas", 5, ("cairan", "60 ml", "botol", 25000), ("cairan", "120 ml", "botol", 45000)),
    _i("Balsem Mentol", P3K, "bebas", 3, ("salep", "20 g", "pot", 12000)),
    _i("Plester Luka", P3K, "bebas", 4, ("plester", "isi 10", "kotak", 8000)),
    _i("Kasa Steril", P3K, "bebas", 2, ("kasa", "16x16 cm", "kotak", 10000)),
]

PRESCRIPTION_CLASSES = ("keras", "psikotropika", "narkotika")

# Liquids, drops and semi-solids generally have a shorter shelf life than tablets/capsules.
SHORT_SHELF_FORMS = frozenset({
    "sirup", "suspensi", "sirup kering", "tetes", "tetes mata", "tetes telinga", "salep mata", "krim", "gel", "losion",
})

# --- Person names ----------------------------------------------------------------

FIRST_NAMES: list[tuple[str, str]] = [
    ("Adi", "M"), ("Agus", "M"), ("Andi", "M"), ("Arif", "M"), ("Bayu", "M"), ("Budi", "M"),
    ("Dedi", "M"), ("Dimas", "M"), ("Eko", "M"), ("Fajar", "M"), ("Fikri", "M"), ("Galih", "M"),
    ("Hendra", "M"), ("Ilham", "M"), ("Joko", "M"), ("Kurniawan", "M"), ("Lukman", "M"), ("Rizky", "M"),
    ("Taufik", "M"), ("Wahyu", "M"), ("Yoga", "M"), ("Yusuf", "M"), ("Rahmat", "M"), ("Teguh", "M"),
    ("Ayu", "F"), ("Bunga", "F"), ("Citra", "F"), ("Dewi", "F"), ("Dian", "F"), ("Eka", "F"),
    ("Fitri", "F"), ("Indah", "F"), ("Intan", "F"), ("Kartika", "F"), ("Lestari", "F"), ("Maya", "F"),
    ("Nadia", "F"), ("Nur", "F"), ("Putri", "F"), ("Ratna", "F"), ("Rina", "F"), ("Sari", "F"),
    ("Sinta", "F"), ("Siti", "F"), ("Tari", "F"), ("Wulan", "F"), ("Yuni", "F"), ("Anisa", "F"),
]

LAST_NAMES: list[str] = [
    "Pratama", "Saputra", "Wijaya", "Hidayat", "Santoso", "Kusuma", "Nugroho", "Setiawan",
    "Gunawan", "Halim", "Siregar", "Nasution", "Lubis", "Simanjuntak", "Harahap", "Wibowo",
    "Susanto", "Purnomo", "Rahman", "Hakim", "Permana", "Ramadhan", "Firmansyah", "Kurnia",
    "Utami", "Lestari", "Maharani", "Puspita", "Anggraini", "Rahmawati", "Handayani", "Yulianti",
    "Sitompul", "Tanjung", "Hutapea", "Manurung", "Sembiring", "Ginting", "Tarigan", "Daulay",
]

DOCTOR_SUFFIXES: list[str] = ["", "", "", ", Sp.PD", ", Sp.A", ", Sp.THT-KL", ", Sp.KK", ", Sp.JP", ", Sp.N"]
