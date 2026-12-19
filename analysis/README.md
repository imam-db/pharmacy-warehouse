# Analysis

Ten business questions for Apotek Sehat Bersama (a fictional pharmacy chain), answered from the star schema (`marts`) built from a one-year simulation (seed 42, 2025). Each analysis has a SQL file, full results in [`results/`](results/), and findings below.

```bash
uv run python analysis/run.py                       # analyses 1–9 (DuckDB), writes results/*.md
PHARMACY_OLTP_DSN=postgresql://... uv run python analysis/10_oltp_vs_star/compare.py   # analysis 10
```

Analysis 10 needs a Postgres OLTP filled by a simulation with the same seed as the warehouse.

Besides the markdown in `results/`, both scripts write the raw values to `../export/results/NN.json` for the warehouse.vvizh.com site (format: `jsonout.py`).

Results are deterministic: every `order by` and `ntile()` has a tie-breaker (e.g. `member_id`), so two runs on the same data produce identical files.

**A note on synthetic data.** The simulator deliberately puts in a few patterns: one supplier (PBF-04) is late more often and sends short-dated batches, liquid forms expire faster, tills sometimes go offline, and there are price rises and product reclassifications. If the warehouse finds those patterns again, the modelling is right. For things the simulator does *not* model (price elasticity, seasonality in deliveries, differences in pattern between branches), the findings below say so instead of inventing an explanation.

| # | Question | Fact used | Result |
| --- | --- | --- | --- |
| 1 | [Stock near expiry per branch](01_stok_mendekati_kedaluwarsa.sql) | periodic snapshot | [result](results/01_stok_mendekati_kedaluwarsa.md) |
| 2 | [Expiry losses per supplier](02_kerugian_kedaluwarsa.sql) | stock movement, `dim_batch` | [result](results/02_kerugian_kedaluwarsa.md) |
| 3 | [Supplier performance](03_kinerja_supplier.sql) | accumulating snapshot | [result](results/03_kinerja_supplier.md) |
| 4 | [Margin before/after a price rise](04_margin_kenaikan_harga.sql) | sales + product SCD2 | [result](results/04_margin_kenaikan_harga.md) |
| 5 | [Member cohort retention](05_retensi_kohort_member.sql) | sales + member SCD2 | [result](results/05_retensi_kohort_member.md) |
| 6 | [RFM segmentation](06_segmentasi_rfm.sql) | sales + member SCD2 | [result](results/06_segmentasi_rfm.md) |
| 7 | [Stock transfer recommendations](07_rekomendasi_transfer.sql) | snapshot + sales | [result](results/07_rekomendasi_transfer.md) |
| 8 | [Prescription vs. non-prescription, busy hours](08_resep_dan_jam_sibuk.sql) | sales + junk dimension | [result](results/08_resep_dan_jam_sibuk.md) |
| 9 | [Impact of offline tills](09_dampak_kasir_offline.sql) | sales + staging version history | [result](results/09_dampak_kasir_offline.md) |
| 10 | [OLTP vs. star schema](10_oltp_vs_star/) | OLTP Postgres vs. `fct_sales_line` | [result](results/10_oltp_vs_star.md) |

## 1. Stock near expiry

Of the chain's stock worth Rp 613.5 million (at cost) on 31 December, only Rp 3.3 million (0.5%) expires within 90 days. Almost half of that (44%) is in the central warehouse. The highest share is at YOG-01 (2.7% of branch stock). The risk is concentrated in slow sellers, for example Glimepirid 1 mg (144 tablets across two branches, 89 days from expiry). FEFO and the rule "do not ship batches with < 30 days left" keep the expiry risk low. The next two analyses look for where the remaining losses come from.

## 2. Expiry losses per supplier

A batch that arrives already short-dated (< 210 days left) ends up expired **25.8%** of the time, against **0.8%** for a normal batch, so it is 32 times as likely. PBF-04 sends the most short-dated batches (15.7% of its batches) and has the highest loss ratio against purchases (0.27%, three times PBF-05). Total expiry loss for the year is Rp 8.5 million.

Recommendation: refuse, or ask for a right of return on, batches with < 210 days of remaining life, especially from PBF-04.

## 3. Supplier performance

PBF-04 is the slowest (4.5 days on average against a promised 4) and is late most often (24.7% of PO lines). PBF-03 is rarely late but short-ships most often (10.7%), with the remaining goods waiting about 4 days. Payment is always 30 days after complete receipt; that is a simulator rule.

Monthly lateness varies between 3% and 19% with no rainy-season pattern: January–March are among the lowest. The simulator does not model seasonality in deliveries. With about 25 POs a month (an average of 4 lines per PO, late together), a swing that size is within chance.

A lesson from this analysis: the first version of the query showed 66% of December POs as late. The cause was 6 opening-stock POs dated 24 December 2024 that got mixed into December 2025 because the grouping used the month without the year. The query is now limited to the 2025 simulation period.

## 4. Margin before and after a price rise

For the 66 products that went up in price, gross margin rose by 1–7 points in every category, for example Analgesik 28.4% → 34.7% and Kulit 29.9% → 37.0%. Daily volume changed by −10% to +9% with no consistent direction. The simulator does not model price elasticity, so this volume change is noise. With real data, the same query answers directly whether a price rise reduces sales.

This before/after split is only possible because every sales line is linked to the product version in force at the time. If `dim_product` were SCD1 (latest price only), the year's revenue would be recorded as Rp 8.18 billion instead of Rp 7.92 billion, **3.3% too high**.

## 5. Member cohort retention

Month 1 retention (71–78%) is higher than month 0 (51–66%) because month 0 is only a partial month: members sign up part-way through it. After that retention falls steadily to 32–38% in month 6. The pattern is similar across cohorts, slightly lower for newer ones. No cohort stands out, so a new member programme need not differ by sign-up month.

## 6. RFM segmentation

17% of members (**Champions**) bring 42% of member revenue. The most important segment to act on is **Berisiko hilang** (at risk): 21% of members who used to shop often (18 transactions on average) and contribute 27% of revenue, but whose last purchase was 198 days ago on average. They are the target for a win-back programme.

Member tier does not reflect current activity: a third of silver and gold members are already inactive (recency score ≤ 2), and gold members' spend score is slightly below silver. Tier is computed from accumulated spend and never goes down, so campaigns should use RFM instead.

## 7. Stock transfer recommendations

Once the warehouse is counted with the combined sales rate of all the stores it supplies, only small moves between stores remain. The top fifteen recommendations save about Rp 0.9 million, for example 10 tubes of Natrium Diklofenak gel from YOG-01 to SBY-01 (46 days from expiry). The first version of the query treated the warehouse's sales rate as zero, so it suggested "transferring" Vitamin D3 out of a warehouse that would run it down through FEFO anyway. The conclusion is that reactive transfers give little. The bigger lever is keeping short-dated batches out in the first place (analysis 2).

## 8. Prescription vs. non-prescription, busy hours

About 18% of transactions in every branch carry a prescription (the simulator's setting, the same for all branches). Prescription transactions bring 21–24% of sales value because their basket is larger: Rp 44–61 thousand against Rp 31–46 thousand. The hourly pattern has two peaks, 09:00–11:00 and 17:00–19:00, with the same shape on weekdays and weekends. The simulator uses one hourly curve for all branches and days; only Saturday (+15%) and Sunday (−10%) volume differ. The difference in "busiest hour" between branches (10:00 vs. 18:00) is chance, because those two hours carry the same weight.

## 9. Impact of offline tills

0.7–3.9% of transactions per branch arrive more than 1 hour after they happen (median 7–18 hours, maximum 47 hours). The effect on the daily report is larger than that figure suggests:
- Net sales in the morning report (built after the 00:30 extract) are revised by **2.0%** on average.
- The revision exceeds 1% on 101 of 364 days.
- The largest revision is **+25.9%**, on 22 March, when 91 transactions from offline tills arrived late.
- Downward revisions are more common (283 days) because transactions voided the next day still count in the morning report. Upward revisions are rarer but larger.

Recommendation: mark the morning report as provisional, and show which branches have tills that have not synced yet. This analysis can only be computed because the raw layer keeps every version of a transaction together with its extract time (ADR 0004).

## 10. OLTP vs. star schema

The question: net sales per month × category × city × member/non-member.

| | OLTP (Postgres) | Star schema (DuckDB) |
| --- | --- | --- |
| Joins | 6 (7 tables) | 4 (1 fact + 4 dimensions) |
| Time (median of 5, laptop; changes every run) | about 1 s | about 0.03 s |
| Total net sales | Rp 7,919,080,365 | Rp 7,919,080,365 |

The totals are identical. The breakdown differs: the OLTP only knows a product's *current* category, so **Rp 476.9 million** of sales from 6 products reclassified as Imunomodulator is recorded as Imunomodulator all year, although before the reclassification they sold as Vitamin & Suplemen. The star schema gets it right because `dim_product` keeps versions.

Most of the difference in execution time comes from the engines (columnar DuckDB vs. row-based Postgres), not only from the model. The Postgres plan shows six hash joins over 335 thousand rows that spill to disk with the default `work_mem`. The fair comparison here is the shape of the query and the correctness of the result. The full execution plans are in `results/10_plan_*.txt`.
