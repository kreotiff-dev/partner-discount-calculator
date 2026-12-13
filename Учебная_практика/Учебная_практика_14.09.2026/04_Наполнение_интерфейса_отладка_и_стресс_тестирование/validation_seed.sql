begin;

insert into partners (partner_name, inn, email, phone, rating, legal_address)
values
    ('ООО Проверка 0%', '9900000001', 'practice-zero@example.test', '+70000000001', 4.0, 'Тестовый адрес'),
    ('ООО Проверка 5%', '9900000002', 'practice-five@example.test', '+70000000002', 4.5, 'Тестовый адрес'),
    ('ООО Проверка 10%', '9900000003', 'practice-ten@example.test', '+70000000003', 5.0, 'Тестовый адрес'),
    ('ООО Проверка 15%', '9900000004', 'practice-fifteen@example.test', '+70000000004', 5.5, 'Тестовый адрес')
on conflict (inn) do nothing;

insert into product_categories (category_name)
values ('Проверка скидок 14 сентября')
on conflict (category_name) do nothing;

insert into products (product_category_id, sku, product_name, unit_of_measure, current_unit_price)
select product_category_id, 'PIV-0914-TEST', 'Тестовый товар', 'шт.', 1.0
from product_categories
where category_name = 'Проверка скидок 14 сентября'
on conflict (sku) do nothing;

insert into deliveries (partner_id, delivery_date, shipment_number, status)
select p.partner_id, date '2026-09-14', source.shipment_number, 'delivered'
from (
    values
        ('9900000002', 'PIV-0914-TEST-1'),
        ('9900000002', 'PIV-0914-TEST-2'),
        ('9900000003', 'PIV-0914-TEST-3'),
        ('9900000004', 'PIV-0914-TEST-4')
) as source(inn, shipment_number)
join partners p on p.inn = source.inn
on conflict (shipment_number) do nothing;

insert into delivery_items (delivery_id, product_id, quantity, unit_price)
select d.delivery_id, p.product_id, source.quantity, 1.0
from (
    values
        ('PIV-0914-TEST-1', 9999),
        ('PIV-0914-TEST-2', 1),
        ('PIV-0914-TEST-3', 50000),
        ('PIV-0914-TEST-4', 300000)
) as source(shipment_number, quantity)
join deliveries d on d.shipment_number = source.shipment_number
join products p on p.sku = 'PIV-0914-TEST'
on conflict (delivery_id, product_id) do nothing;

commit;
