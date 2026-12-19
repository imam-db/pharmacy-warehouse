# 0006. Code, docs and commit messages in English

- Status: Accepted
- Date: 2026-12-19

## Context

The repo is part of a public portfolio read by recruiters and engineers who may not read Indonesian. Until now the docs, ADRs, spec, changelog and code comments were written in Indonesian.

## Decision

All code comments, log messages, docs, ADRs, specs, the changelog and commit messages are in English. The existing documents were translated without changing their decisions.

Two things stay as they are:

- Data values stay Indonesian (product categories such as "Vitamin & Suplemen", the company name *Apotek Sehat Bersama*), because the simulated business is Indonesian.
- SQL file names and analysis column names (for example `02_kerugian_kedaluwarsa.sql`, `kerugian_juta`) stay as they are, because they are part of the export contract read by warehouse.vvizh.com.

## Options considered

- Indonesian, matching the owner's other projects: narrows the audience of a portfolio repo.
- Both languages: doubles the upkeep and the two versions drift apart.
- Renaming the SQL files and result columns too: it would break the export contract that warehouse.vvizh.com reads.

## Consequences

- New docs follow this decision, including ADRs and the changelog.
- Result files and column names in `analysis/` and `export/` still contain Indonesian words; the docs explain them where they appear.
