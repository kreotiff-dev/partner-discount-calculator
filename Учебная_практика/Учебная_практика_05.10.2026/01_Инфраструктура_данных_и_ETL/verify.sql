SELECT 'partners' AS relation, count(*) FROM partners
UNION ALL SELECT 'products', count(*) FROM products
UNION ALL SELECT 'sales_history', count(*) FROM sales_history;

SELECT sale_id, partner_id, product_id, sale_date, quantity, amount
FROM sales_history ORDER BY sale_id;

SELECT count(*) AS orphan_sales
FROM sales_history s
LEFT JOIN partners p ON p.partner_id = s.partner_id
LEFT JOIN products pr ON pr.product_id = s.product_id
WHERE p.partner_id IS NULL OR pr.product_id IS NULL;

SELECT count(*) AS untrimmed_fields
FROM partners
WHERE partner_name <> btrim(partner_name) OR email <> btrim(email);
