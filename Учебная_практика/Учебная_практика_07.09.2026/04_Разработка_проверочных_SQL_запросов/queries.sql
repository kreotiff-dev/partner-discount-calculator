-- 1. Запрос для вывода списка партнеров с сортировкой по названию и выводом общего количества сделанных ими доставок (используйте LEFT JOIN и COUNT).
select
    p.partner_id,
    p.partner_name,
    p.inn,
    p.email,
    p.phone,
    count(d.delivery_id) as delivery_count
from partners p
left join deliveries d on d.partner_id = p.partner_id
group by p.partner_id, p.partner_name, p.inn, p.email, p.phone
order by p.partner_name;


-- 2. Запрос для добавления/обновления данных (демонстрация транзакции: создание нового партнера и запись о его первой тестовой доставке в рамках одного блока BEGIN...COMMIT).
begin;

with new_partner as (
    insert into partners (partner_name, inn, email, phone, legal_address)
    values (
        'Тестовый партнёр',
        '7700000000',
        'test_partner@example.ru',
        '+79990000000',
        'г. Москва, тестовый адрес'
    )
    returning partner_id
),
test_product as (
    select product_id, current_unit_price
    from products
    order by product_id
    limit 1
),
new_delivery as (
    insert into deliveries (partner_id, delivery_date, shipment_number, status)
    select
        np.partner_id,
        current_date,
        'TEST-' || to_char(clock_timestamp(), 'YYYYMMDDHH24MISSMS'),
        'delivered'
    from new_partner np
    returning delivery_id
)
insert into delivery_items (delivery_id, product_id, quantity, unit_price)
select nd.delivery_id, tp.product_id, 1, tp.current_unit_price
from new_delivery nd
cross join test_product tp;

commit;


-- 3. Запрос для истории реализации: вывод детальной истории отгрузок конкретного партнера за указанный период (с названиями продуктов, датами, объемами в штуках и итоговой суммой поставки).
select
    d.shipment_number,
    d.delivery_date,
    pr.product_name,
    di.quantity as quantity_units,
    di.unit_price,
    di.quantity * di.unit_price as line_total,
    sum(di.quantity * di.unit_price) over (partition by d.delivery_id) as delivery_total
from deliveries d
join delivery_items di on di.delivery_id = d.delivery_id
join products pr on pr.product_id = di.product_id
where d.partner_id = 1
  and d.delivery_date >= date '2026-03-01'
  and d.delivery_date <= date '2026-03-31'
order by d.delivery_date, d.shipment_number, pr.product_name;
