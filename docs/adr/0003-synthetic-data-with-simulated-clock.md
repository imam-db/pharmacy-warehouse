# 0003. Synthetic data from a simulator with a simulated clock and a fixed seed

- Status: Accepted
- Date: 2026-12-17

## Context

Public datasets (Olist, Northwind and the like) are static: one snapshot, no change history. As a result SCD2, incremental loads and late-arriving data can only be described, not demonstrated. Real pharmacy data cannot be used either, because it is confidential and sensitive.

## Decision

Build a Python simulator that plays the part of a "pharmacy application":

- it writes to the OLTP with INSERTs and UPDATEs like a real application
- it uses a **simulated clock**: it advances one day at a time, and every `created_at`/`updated_at`/`synced_at` is filled from that clock
- it is **deterministic**: the same seed produces exactly the same data
- the extract runs after every simulated day, imitating a daily pipeline

## Options considered

- **Public dataset**: quick, but the data never changes and it is very common in portfolios.
- **One-shot generator** (create all the data, then load it): does not produce row version history in raw.
- **Wall-clock time**: it would take days to collect history, and it cannot be repeated.

## Consequences

- The phenomena to be shown (price rises, transfers, late data, expiry) can be configured and are guaranteed to appear.
- The warehouse can be rebuilt from scratch identically, so reconciliation tests are stable in CI.
- The quality of the story depends on the realism of the simulator; seasonal patterns and distributions need to be documented.
