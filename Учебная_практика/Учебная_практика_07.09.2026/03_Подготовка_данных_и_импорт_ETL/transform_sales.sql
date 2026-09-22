begin;

insert into product_categories (category_name)
values ('Бытовая химия')
on conflict (category_name) do nothing;

insert into products (
    product_category_id,
    sku,
    product_name,
    unit_of_measure,
    current_unit_price
)
select
    pc.product_category_id,
    'CLEAN-' || ss.sale_id,
    ss.product_name,
    'шт.',
    ss.total_amount / ss.quantity
from sales_staging ss
join product_categories pc on pc.category_name = 'Бытовая химия'
on conflict (sku) do nothing;

insert into deliveries (partner_id, delivery_date, shipment_number, status)
select
    ss.partner_id,
    ss.sale_date,
    'SALE-' || ss.sale_id,
    'delivered'
from sales_staging ss
on conflict (shipment_number) do nothing;

insert into delivery_items (delivery_id, product_id, quantity, unit_price)
select
    d.delivery_id,
    pr.product_id,
    ss.quantity,
    ss.total_amount / ss.quantity
from sales_staging ss
join deliveries d on d.shipment_number = 'SALE-' || ss.sale_id
join products pr on pr.sku = 'CLEAN-' || ss.sale_id
on conflict (delivery_id, product_id) do nothing;

commit;
