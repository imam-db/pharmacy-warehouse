# 0002. Kimball dimensional modelling (star schema) for the marts layer

- Status: Accepted
- Date: 2026-12-17

## Context

The final layer of the warehouse must be easy for analysts to query and must answer questions across business processes (sales, stock, purchasing) using the same dimensions.

## Decision

Use a Kimball-style star schema:

- facts with an **explicitly written grain**, one business process per fact
- shared (*conformed*) dimensions across facts, summarised in a bus matrix
- surrogate keys on all dimensions; SCD Type 2 for attributes whose history matters in analysis (product, member, employee), SCD Type 1 for the rest
- three kinds of fact: transaction, periodic snapshot, accumulating snapshot

## Options considered

- **One Big Table (OBT)**: convenient for a single dashboard, but it duplicates dimension attributes on every row and handles SCD2 and several business processes poorly.
- **Data Vault**: right for integrating many sources that change often, but excessive for one OLTP source and harder to read in a showcase.
- **Querying the OLTP directly**: used as the comparison in analysis 10 to show why the warehouse exists.

## Consequences

- Analyses use a uniform join pattern: fact → dimension.
- Joins to SCD2 dimensions must use the time range (`valid_from`/`valid_to`) when the fact model is built, and the result is stored as a surrogate key.
- An OBT can still be built on top of the star schema if a dashboard needs one later, as a derivative and not a replacement.
