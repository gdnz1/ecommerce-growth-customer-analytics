USE ecommerce_analysis;

-- bileşik ve örtücü indeksler
-- amacımız: leftmost prefix deneyini kanıtlamak; bileşik index oluşturduğumuzda en soldaki index kullanılmadan sorgu yapılırsa index kullanılmadan pas geçilir.

-- bileşik indeximizi oluşturuyoruz
CREATE INDEX idx_orders_status_date
ON orders(order_status(20), order_purchase_timestamp);



-- test a, en soldaki index sütunu (order_status) devrede olacak şekilde sorgu yapıyoruz ve index kullanılıyor
EXPLAIN ANALYZE
SELECT
    order_id,
    order_status,
    order_purchase_timestamp
FROM orders
WHERE order_status = 'delivered'
    AND order_purchase_timestamp BETWEEN '2018-01-01' AND '2018-01-31'
;

-- test b, en soldaki index sütunu (order_status) sorguda olmayacak şekilde sorgu yapıyoruz ve bu sefer indexi pas geçiyor ve hiç kullanamıyoruz
EXPLAIN ANALYZE 
SELECT
    order_id,
    order_status,
    order_purchase_timestamp
FROM orders 
WHERE order_purchase_timestamp BETWEEN '2018-01-01' AND '2018-01-31'
;

-- sadec index sütunlarını kullanarak sorgu çalıştırırsak diske hiç gitmeden direkt olarak indexleri kullanarak sorgu anında çalışmış olur. (covering index)
EXPLAIN 
SELECT
    order_status,
    order_purchase_timestamp
FROM orders  
WHERE order_status = 'delivered'
ORDER BY order_purchase_timestamp DESC 
LIMIT 50
;