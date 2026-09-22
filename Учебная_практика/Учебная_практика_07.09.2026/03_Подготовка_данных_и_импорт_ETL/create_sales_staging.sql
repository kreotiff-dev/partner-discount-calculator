create table if not exists sales_staging (
    sale_id integer primary key,
    partner_id integer not null,
    product_name varchar(200) not null,
    sale_date date not null,
    quantity decimal(12, 3) not null,
    total_amount decimal(12, 2) not null
);
