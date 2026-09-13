USE ecommerce_analysis;


-- özel skaler fonksiyon: müşteri harcama seviyesi

DROP FUNCTION IF EXISTS fn_get_customer_tier;

DELIMITER //

CREATE FUNCTION fn_get_customer_tier(
    p_customer_unique_id VARCHAR(32)
)
RETURNS VARCHAR(20)
DETERMINISTIC
READS SQL DATA 
BEGIN 
    DECLARE total_spent DECIMAL (10,2) DEFAULT 0.00;
    DECLARE customer_tier VARCHAR(20);

    -- müşterinin toplam harcamasını hesapla
    SELECT COALESCE(SUM(p.payment_value), 0.00)
    INTO total_spent
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN order_payments p
        ON o.order_id = p.order_id
    WHERE c.customer_unique_id = p_customer_unique_id
        AND o.order_status = 'delivered'
    ;

    -- harcamaya göre sadakat rozeti belirle
    IF total_spent >= 1000.00 THEN 
        SET customer_tier = 'VIP Platinum';
    ELSEIF total_spent >= 500.00 THEN 
        SET customer_tier = 'Gold';
    ELSEIF total_spent >= 200.00 THEN 
        SET customer_tier = 'Silver';
    ELSE 
        SET customer_tier = 'Standard';
    END IF;

    -- sonucu döndür
    RETURN customer_tier;

END //

DELIMITER ;

-- fonksiyonu denemek için kolon gibi çağırıyoruz

SELECT 
    customer_unique_id,
    fn_get_customer_tier(customer_unique_id) AS customer_tier
FROM customers
LIMIT 10
;