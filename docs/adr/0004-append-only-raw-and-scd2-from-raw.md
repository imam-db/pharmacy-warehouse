# 0004. Append-only raw layer, and SCD2 built from the raw history (not dbt snapshots)

- Status: Accepted
- Date: 2026-12-17

## Context

SCD2 needs the version history of rows. dbt provides `snapshot`, but a snapshot keeps its state in a table that is only filled when it runs: if the warehouse is deleted and rebuilt, the history is lost and cannot be reconstructed.

## Decision

- The extract appends every changed row version to `raw.<table>` together with `_extracted_at` and `_batch_id`. Raw is never updated or deleted from.
- SCD2 versions are built in dbt models (`int_*_versions`) from raw with window functions: `valid_from` = the `updated_at` of that version, `valid_to` = the `updated_at` of the next version.
- Soft deletes (`deleted_at`) are carried through as an `is_deleted` attribute and close the last version.

## Options considered

- **dbt snapshot**: idiomatic and little code, but it cannot be rebuilt and is hard to test deterministically in CI.
- **History tables in the OLTP** (e.g. `product_price`): used for prices because that is common in applications, but it cannot be relied on for every table.
- **Log-based CDC (Debezium)**: captures every change, including ones that happen twice between extracts; noted as future work because it adds Kafka and infrastructure.

## Consequences

- `dbt build --full-refresh` always produces the same SCD2 dimensions.
- If a change happens more than once between two extracts, only the last version is captured. This limitation is documented and is the reason CDC is mentioned under future work.
- Raw grows without bound; at the scale of this project that does not matter.
