BEGIN;

ALTER TABLE partners ADD COLUMN IF NOT EXISTS director varchar(200) NOT NULL DEFAULT '';
ALTER TABLE partners ADD COLUMN IF NOT EXISTS partner_type varchar(20) NOT NULL DEFAULT 'Другое';
ALTER TABLE partners ADD COLUMN IF NOT EXISTS rating decimal(3, 1);
ALTER TABLE partners ALTER COLUMN rating TYPE numeric;
ALTER TABLE partners ALTER COLUMN rating SET DEFAULT 0;

UPDATE partners
SET partner_type = split_part(partner_name, ' ', 1)
WHERE partner_type = 'Другое'
  AND split_part(partner_name, ' ', 1) IN ('ЗАО', 'ООО', 'ИП', 'АО', 'ПАО', 'ОАО');

CREATE OR REPLACE VIEW sales_history AS
SELECT di.delivery_item_id AS sale_id, d.partner_id, di.product_id,
       d.delivery_date AS sale_date, di.quantity, di.quantity * di.unit_price AS amount
FROM deliveries d
JOIN delivery_items di ON di.delivery_id = d.delivery_id;

CREATE TABLE IF NOT EXISTS product_types (
    product_type_id integer PRIMARY KEY,
    name varchar(100) NOT NULL UNIQUE,
    coefficient numeric(12, 6) NOT NULL CHECK (coefficient > 0)
);

CREATE TABLE IF NOT EXISTS material_types (
    material_type_id integer PRIMARY KEY,
    name varchar(100) NOT NULL UNIQUE,
    defect_percent numeric(7, 4) NOT NULL CHECK (defect_percent BETWEEN 0 AND 100)
);

INSERT INTO product_types (product_type_id, name, coefficient) VALUES
    (1, 'Стандарт', 1.20), (2, 'Усиленный', 1.50)
ON CONFLICT (product_type_id) DO NOTHING;
INSERT INTO material_types (material_type_id, name, defect_percent) VALUES
    (1, 'Материал A', 5.00), (2, 'Материал B', 2.50)
ON CONFLICT (material_type_id) DO NOTHING;

COMMIT;
