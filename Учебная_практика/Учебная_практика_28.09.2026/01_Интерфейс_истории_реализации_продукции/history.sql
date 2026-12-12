SELECT p.product_name, s.quantity, to_char(s.sale_date, 'DD.MM.YYYY') AS sale_date
FROM sales_history s
JOIN products p ON p.product_id = s.product_id
WHERE s.partner_id = :'partner_id'::integer
ORDER BY s.sale_date DESC, s.sale_id DESC;
