USE ecommerce_analysis;


-- tablo bölümleme ve budama



-- bölümlenmiş tabloyu oluşturuyoruz
DROP TABLE IF EXISTS orders_partitioned;

CREATE TABLE orders_partitioned (
    order_id VARCHAR(32) NOT NULL,
    customer_id VARCHAR(32) NOT NULL,
    order_status VARCHAR(20),
    order_purchase_timestamp DATETIME NOT NULL,
    order_approved_at DATETIME,
    order_delivered_carrier_date DATETIME,
    order_delivered_customer_date DATETIME,
    order_estimated_delivery_date DATETIME,
    PRIMARY KEY (order_id, order_purchase_timestamp)
)
PARTITION BY RANGE (YEAR(order_purchase_timestamp)) (
    PARTITION p2016 VALUES LESS THAN (2017),
    PARTITION p2017 VALUES LESS THAN (2018),
    PARTITION p2018 VALUES LESS THAN (2019),
    PARTITION p_future VALUES LESS THAN MAXVALUE
);


-- bölümlenmiş tabloya orders tablosundan bilgileri aktarıyoruz
INSERT INTO orders_partitioned
SELECT
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp,
    order_approved_at,
    order_delivered_carrier_date,
    order_delivered_customer_date,
    order_estimated_delivery_date
FROM orders
;

-- hangi bölümde kaç satır var kontrol ediyoruz
SELECT
    table_name,
    partition_name,
    table_rows,
    ROUND(data_length / 1024 , 2) AS data_size_b,
    ROUND(index_length / 1024 , 2) AS index_size_b
FROM information_schema.partitions
WHERE table_schema = 'ecommerce_analysis'
    AND table_name = 'orders_partitioned'
;



-- partition runing doğrulaması yapıyoruz; sadece 2017 verilerini sorgulayınca yalnızca 'p2017' bölümünü taradığını göreceğiz
EXPLAIN
SELECT *
FROM orders_partitioned 
WHERE order_purchase_timestamp BETWEEN '2017-01-01' AND '2017-12-31 23:59:59'
;