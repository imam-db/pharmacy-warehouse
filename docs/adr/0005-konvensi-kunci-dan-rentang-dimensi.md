# 0005. Konvensi kunci dan rentang waktu dimensi

- Status: Diterima
- Tanggal: 2026-12-17

## Konteks

Semua tabel fakta (fase 5) akan merujuk dimensi lewat surrogate key dan, untuk dimensi SCD2, memilih versi berdasarkan waktu kejadian. Konvensi ini harus tetap sebelum fakta dibangun, karena mengubahnya nanti berarti membangun ulang semua fakta dan analisis.

## Keputusan

- **Surrogate key berupa hash md5** (VARCHAR): `md5(kunci_natural | epoch_us(valid_from))` untuk dimensi SCD2, `md5(kunci_natural)` untuk SCD1. Kunci yang sama selalu dihasilkan dari data yang sama, sehingga `dbt build --full-refresh` tidak mengubah kunci.
- **Rentang setengah terbuka** `[valid_from, valid_to)` dalam `timestamptz`. Versi yang masih berlaku punya `valid_to = 9999-12-31` (bukan NULL) dan `is_current = true`. Fakta memilih versi dengan `valid_from <= waktu_kejadian < valid_to`.
- **Waktu berlaku = waktu perubahan bisnis**: versi pertama berlaku sejak `created_at`, versi berikutnya sejak `updated_at` di OLTP. Bukan `_extracted_at`, karena data yang telat masuk tetap harus jatuh ke versi yang benar.
- **Pemadatan versi**: state berurutan dengan atribut yang dilacak sama dipadatkan menjadi satu versi, supaya perubahan kolom yang tidak dilacak tidak membuat versi palsu.
- **Anggota khusus** memakai kunci natural negatif dan kunci `'-1'` (mis. "Bukan member"), sehingga fakta tidak pernah punya foreign key NULL.
- **Waktu bisnis** di mart memakai WIB (`Asia/Jakarta`); `date_key` = `yyyymmdd` integer dari tanggal WIB.

## Pilihan lain yang ditimbang

- **Integer surrogate key berurutan**: lebih ringkas, tapi bergantung pada urutan pembangunan, sehingga build ulang dari nol bisa menghasilkan kunci berbeda.
- **`valid_to` NULL untuk versi aktif**: umum dipakai, tapi setiap join harus memakai `coalesce`, dan mudah lupa.
- **`_extracted_at` sebagai awal berlaku**: mencerminkan kapan warehouse tahu, bukan kapan perubahan terjadi. Ini salah untuk data telat.

## Akibat

- Kunci VARCHAR 32 karakter lebih boros ruang dibanding integer. Untuk skala proyek ini bisa diabaikan.
- Bila sebuah baris berubah sebelum extract pertama, atribut versi pertamanya dianggap berlaku sejak `created_at` (keterbatasan yang sama dengan ADR 0004).
- Tes generik `scd2_valid` memastikan rentang tidak bercelah, tidak tumpang tindih, dan tepat satu versi aktif per kunci natural.
