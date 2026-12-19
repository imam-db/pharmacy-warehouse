-- OLTP schema smoke test: minimal valid data must go in, and the important
-- constraints must reject bad data. Everything runs in one transaction that is
-- then ROLLED BACK, so it is safe to run on any database that already has the schema.
--   psql -v ON_ERROR_STOP=1 -f oltp/smoke_test.sql

BEGIN;
SET search_path TO pharmacy;

-- Creates a temporary helper function (pg_temp) to make sure a statement is rejected.
CREATE FUNCTION pg_temp.expect_error(stmt text, label text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    EXECUTE stmt;
    RAISE EXCEPTION 'FAILED: % should have been rejected', label;
EXCEPTION
    WHEN check_violation OR unique_violation OR foreign_key_violation OR not_null_violation THEN
        RAISE NOTICE 'ok: % rejected (%)', label, SQLSTATE;
END;
$$;

-- --- Valid data -------------------------------------------------------------
INSERT INTO city (city_id, name, province, created_at, updated_at)
VALUES (1, 'Bandung', 'Jawa Barat', '2025-01-01', '2025-01-01');

INSERT INTO branch (branch_id, code, name, branch_type, city_id, address, opened_on, created_at, updated_at)
VALUES (1, 'BDG-01', 'Apotek Sehat Bersama Dago', 'store', 1, 'Jl. Example 1', '2020-01-01', '2025-01-01', '2025-01-01');

INSERT INTO employee (employee_id, branch_id, full_name, role, license_no, hired_on, created_at, updated_at)
VALUES (1, 1, 'Example Pharmacist', 'pharmacist', 'SIPA-0001', '2020-01-01', '2025-01-01', '2025-01-01');

INSERT INTO product_category (category_id, name, created_at, updated_at)
VALUES (1, 'Analgesik', '2025-01-01', '2025-01-01'), (2, 'Antibiotik', '2025-01-01', '2025-01-01');

INSERT INTO product (product_id, sku, name, category_id, drug_class, requires_prescription, dosage_form, strength, sales_unit, reorder_point, reorder_qty, created_at, updated_at)
VALUES
  (1, 'PRD-0001', 'Paracetamol 500 mg tablet', 1, 'bebas', false, 'tablet', '500 mg', 'strip', 20, 100, '2025-01-01', '2025-01-01'),
  (2, 'PRD-0002', 'Amoxicillin 500 mg kapsul', 2, 'keras', true, 'kapsul', '500 mg', 'strip', 10, 50, '2025-01-01', '2025-01-01');

INSERT INTO product_price (product_id, unit_price, valid_from, created_at, updated_at)
VALUES (1, 5000, '2025-01-01', '2025-01-01', '2025-01-01');

INSERT INTO supplier (supplier_id, code, name, city_id, license_no, typical_lead_days, created_at, updated_at)
VALUES (1, 'SUP-01', 'Example PBF', 1, 'PBF-0001', 3, '2025-01-01', '2025-01-01');

INSERT INTO batch (batch_id, product_id, supplier_id, batch_no, expiry_date, unit_cost, created_at, updated_at)
VALUES (1, 1, 1, 'B001', '2027-01-01', 3500, '2025-01-01', '2025-01-01');

INSERT INTO stock_batch (branch_id, batch_id, qty_on_hand, created_at, updated_at)
VALUES (1, 1, 100, '2025-01-01', '2025-01-01');

INSERT INTO sale (sale_id, sale_no, branch_id, cashier_id, status, sold_at, synced_at, created_at, updated_at)
VALUES (1, 'S-0001', 1, 1, 'completed', '2025-01-02 10:00+07', '2025-01-03 09:00+07', '2025-01-02 10:00+07', '2025-01-03 09:00+07');

INSERT INTO sale_line (sale_id, line_no, batch_id, qty, unit_price, created_at, updated_at)
VALUES (1, 1, 1, 2, 5000, '2025-01-02 10:00+07', '2025-01-03 09:00+07');

INSERT INTO payment (sale_id, method, amount, paid_at, created_at, updated_at)
VALUES (1, 'qris', 10000, '2025-01-02 10:00+07', '2025-01-02 10:00+07', '2025-01-03 09:00+07');

-- --- Constraints that must reject ---------------------------------------------
SELECT pg_temp.expect_error($$
  INSERT INTO product (sku, name, category_id, drug_class, requires_prescription, dosage_form, sales_unit, reorder_point, reorder_qty, created_at, updated_at)
  VALUES ('PRD-X1', 'Prescription drug without prescription', 2, 'keras', false, 'tablet', 'strip', 1, 1, now(), now())
$$, 'prescription drug with requires_prescription = false');

SELECT pg_temp.expect_error($$
  INSERT INTO product_price (product_id, unit_price, valid_from, created_at, updated_at)
  VALUES (1, 5500, '2025-02-01', now(), now())
$$, 'two active prices for one product');

SELECT pg_temp.expect_error($$
  UPDATE stock_batch SET qty_on_hand = -1 WHERE batch_id = 1
$$, 'negative stock');

SELECT pg_temp.expect_error($$
  INSERT INTO sale (sale_no, branch_id, cashier_id, status, sold_at, synced_at, created_at, updated_at)
  VALUES ('S-X1', 1, 1, 'completed', '2025-01-02 10:00+07', '2025-01-02 09:00+07', now(), now())
$$, 'synced_at before sold_at');

SELECT pg_temp.expect_error($$
  INSERT INTO sale (sale_no, branch_id, cashier_id, status, sold_at, synced_at, created_at, updated_at)
  VALUES ('S-X2', 1, 1, 'voided', '2025-01-02 10:00+07', '2025-01-02 10:00+07', now(), now())
$$, 'voided sale without voided_at');

SELECT pg_temp.expect_error($$
  INSERT INTO stock_adjustment (branch_id, batch_id, qty_delta, reason, adjusted_at, employee_id, created_at, updated_at)
  VALUES (1, 1, 5, 'damaged', now(), 1, now(), now())
$$, 'damage adjustment that adds stock');

SELECT pg_temp.expect_error($$
  INSERT INTO employee (branch_id, full_name, role, hired_on, created_at, updated_at)
  VALUES (1, 'Pharmacist without SIPA', 'pharmacist', '2024-01-01', now(), now())
$$, 'pharmacist without SIPA number');

SELECT pg_temp.expect_error($$
  INSERT INTO sale_line (sale_id, line_no, batch_id, qty, unit_price, discount_amount, created_at, updated_at)
  VALUES (1, 2, 1, 1, 5000, 6000, now(), now())
$$, 'discount above the line value');

SELECT pg_temp.expect_error($$
  INSERT INTO stock_transfer (transfer_no, from_branch_id, to_branch_id, status, shipped_at, created_at, updated_at)
  VALUES ('T-X1', 1, 1, 'in_transit', now(), now(), now())
$$, 'transfer to the same branch');

DO $$ BEGIN RAISE NOTICE 'OLTP schema smoke test: all passed'; END $$;

ROLLBACK;
