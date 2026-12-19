# 0005. Key and dimension time-range conventions

- Status: Accepted
- Date: 2026-12-17

## Context

All fact tables (phase 5) will refer to dimensions through surrogate keys and, for SCD2 dimensions, pick the version by event time. These conventions must be fixed before the facts are built, because changing them later means rebuilding every fact and analysis.

## Decision

- **Surrogate keys are md5 hashes** (VARCHAR): `md5(natural_key | epoch_us(valid_from))` for SCD2 dimensions, `md5(natural_key)` for SCD1. The same data always produces the same key, so `dbt build --full-refresh` does not change keys.
- **Half-open range** `[valid_from, valid_to)` in `timestamptz`. A version that is still in force has `valid_to = 9999-12-31` (not NULL) and `is_current = true`. Facts pick the version with `valid_from <= event_time < valid_to`.
- **Effective time = business change time**: the first version is effective from `created_at`, later versions from `updated_at` in the OLTP. Not `_extracted_at`, because late-arriving data must still land on the correct version.
- **Version compaction**: consecutive states with the same tracked attributes are collapsed into one version, so changes to untracked columns do not create false versions.
- **Special members** use negative natural keys and the key `'-1'` (e.g. "Bukan member", i.e. not a member), so facts never have a NULL foreign key.
- **Business time** in the marts uses WIB (`Asia/Jakarta`); `date_key` = a `yyyymmdd` integer from the WIB date.

## Options considered

- **Sequential integer surrogate keys**: more compact, but they depend on build order, so a rebuild from scratch could produce different keys.
- **NULL `valid_to` for the current version**: common, but every join needs a `coalesce`, which is easy to forget.
- **`_extracted_at` as the start of validity**: it reflects when the warehouse learned of the change, not when it happened. That is wrong for late-arriving data.

## Consequences

- A 32-character VARCHAR key uses more space than an integer. At the scale of this project that is negligible.
- If a row changes before the first extract, its first version's attributes are treated as effective from `created_at` (the same limitation as ADR 0004).
- The generic test `scd2_valid` checks that ranges have no gaps, no overlaps and exactly one current version per natural key.
