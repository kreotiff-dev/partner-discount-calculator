-- Развёртывание структуры БД «Партнёры и отгрузки» (PostgreSQL)

-- Сначала удаляется зависимое представление, затем таблицы-потомки.
drop view if exists partner_shipment_history;
drop table if exists delivery_items;
drop table if exists deliveries;
drop table if exists products;
drop table if exists product_categories;
drop table if exists partners;

create table partners (
    partner_id integer generated always as identity primary key,
    partner_name varchar(200) not null,
    inn varchar(12) not null unique,
    email varchar(254) not null unique,
    phone varchar(30) not null,
    rating decimal(3, 1),
    legal_address varchar(500) not null,
    created_at timestamp not null default current_timestamp,
    constraint partners_inn_format check (inn ~ '^[0-9]{10}([0-9]{2})?$')
);

create table product_categories (
    product_category_id integer generated always as identity primary key,
    category_name varchar(100) not null unique
);

create table products (
    product_id integer generated always as identity primary key,
    product_category_id integer not null,
    sku varchar(64) not null unique,
    product_name varchar(200) not null,
    unit_of_measure varchar(20) not null,
    current_unit_price decimal(12, 4) not null,
    constraint products_current_unit_price_nonnegative check (current_unit_price >= 0),
    constraint products_product_category_id_fkey
        foreign key (product_category_id)
        references product_categories(product_category_id)
        on delete restrict
);

create table deliveries (
    delivery_id integer generated always as identity primary key,
    partner_id integer not null,
    delivery_date date not null,
    shipment_number varchar(50) not null unique,
    status varchar(20) not null,
    constraint deliveries_status_valid
        check (status in ('draft', 'shipped', 'delivered', 'cancelled')),
    constraint deliveries_partner_id_fkey
        foreign key (partner_id)
        references partners(partner_id)
        on delete restrict
);

create table delivery_items (
    delivery_item_id integer generated always as identity primary key,
    delivery_id integer not null,
    product_id integer not null,
    quantity decimal(12, 3) not null,
    unit_price decimal(12, 4) not null,
    constraint delivery_items_quantity_positive check (quantity > 0),
    constraint delivery_items_unit_price_nonnegative check (unit_price >= 0),
    constraint delivery_items_delivery_product_unique unique (delivery_id, product_id),
    constraint delivery_items_delivery_id_fkey
        foreign key (delivery_id)
        references deliveries(delivery_id)
        on delete cascade,
    constraint delivery_items_product_id_fkey
        foreign key (product_id)
        references products(product_id)
        on delete restrict
);

create index deliveries_partner_date_idx on deliveries(partner_id, delivery_date desc);

-- Представление для вывода истории отгрузок партнёров.
create view partner_shipment_history as
select
    p.partner_id,
    p.partner_name,
    d.delivery_id,
    d.delivery_date,
    d.shipment_number,
    d.status,
    pr.sku,
    pr.product_name,
    di.quantity,
    di.unit_price,
    di.quantity * di.unit_price as line_total
from partners p
join deliveries d on d.partner_id = p.partner_id
join delivery_items di on di.delivery_id = d.delivery_id
join products pr on pr.product_id = di.product_id;
