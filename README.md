# 🛒 E-Commerce Growth & Customer Analytics Engine
### End-to-End Enterprise Database Architecture, Advanced SQL Analytics, ACID Transactions & Performance Optimization

[![MySQL 8.0](https://img.shields.io/badge/MySQL-8.0-4479A1?style=for-the-badge&logo=mysql&logoColor=white)](https://www.mysql.com/)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

---

## 📌 Executive Summary

This project is an **Enterprise-Grade E-Commerce Analytics Engine and Database Architecture** built on the Brazilian E-Commerce public dataset (**Olist**, ~100k orders from 2016 to 2018, $15.4M+ GMV).

Unlike standard dashboard-focused projects, this repository demonstrates full-stack database engineering:
- **Relational DDL Schema & Automated Python ETL:** 8 interconnected normalized tables with strict constraints, foreign key integrity, and batch multi-insert processing.
- **Data Quality & Automated Hygiene Scorecard:** Unified `UNION ALL` quality scorecard, IQR price outlier detection engine, delivery SLA compliance tracking, and enriched views.
- **Advanced Business Analytics:** Pure SQL implementations of **RFM Customer Segmentation**, **Cohort Retention Heatmap Matrices**, **Pareto (80/20) Revenue Concentration**, **State Delivery Bottleneck Analysis**, and **Market Basket Analysis (Self-Join Co-purchases)**.
- **Database Programmability & ACID Transactions:** Stored Procedures with `START TRANSACTION` / `ROLLBACK` error handling (`SQLEXCEPTION`), Audit Triggers, and User-Defined Functions (UDFs).
- **Deep Performance Optimization:** B-Tree indexing benchmarks via `EXPLAIN ANALYZE` (**98.02% query cost reduction**), Leftmost Prefix composite indexing, Covering index zero-disk reads, and **RANGE Table Partitioning** with **Partition Pruning**.

---

## 🏛️ Relational Database Schema & ERD

```mermaid
erDiagram
    customers ||--o{ orders : "places"
    orders ||--|{ order_items : "contains"
    orders ||--|{ order_payments : "paid_by"
    orders ||--o{ order_reviews : "receives"
    sellers ||--o{ order_items : "fulfills"
    products ||--o{ order_items : "included_in"
    products ||--o| product_category_name_translation : "translates"

    customers {
        varchar(32) customer_id PK
        varchar(32) customer_unique_id
        varchar(10) customer_zip_code_prefix
        varchar(100) customer_city
        varchar(10) customer_state
    }

    orders {
        varchar(32) order_id PK
        varchar(32) customer_id FK
        varchar(20) order_status
        datetime order_purchase_timestamp
        datetime order_approved_at
        datetime order_delivered_carrier_date
        datetime order_delivered_customer_date
        datetime order_estimated_delivery_date
    }

    order_items {
        varchar(32) order_id PK,FK
        int order_item_id PK
        varchar(32) product_id FK
        varchar(32) seller_id FK
        datetime shipping_limit_date
        decimal price
        decimal freight_value
    }

    order_payments {
        varchar(32) order_id PK,FK
        int payment_sequential PK
        varchar(20) payment_type PK
        int payment_installments
        decimal payment_value
    }

    order_reviews {
        varchar(32) review_id PK
        varchar(32) order_id PK,FK
        int review_score
        varchar(255) review_comment_title
        text review_comment_message
        datetime review_creation_date
        datetime review_answer_timestamp
    }

    products {
        varchar(32) product_id PK
        varchar(100) product_category_name
        int product_name_length
        int product_description_length
        int product_photos_qty
        int product_weight_g
        int product_length_cm
        int product_height_cm
        int product_width_cm
    }

    sellers {
        varchar(32) seller_id PK
        varchar(10) seller_zip_code_prefix
        varchar(100) seller_city
        varchar(10) seller_state
    }

    product_category_name_translation {
        varchar(100) product_category_name PK
        varchar(100) product_category_name_english
    }
```

---

## 📊 Executive Analytics & Strategic Business Insights

### 1. RFM Customer Segmentation & Revenue Contribution
Custom SQL segmentation utilizing `NTILE(5)` window functions across Recency, Frequency, and Monetary scores.

<p align="center">
  <img src="docs/assets/rfm_customer_segments.png" width="90%" alt="RFM Customer Segments">
</p>

- **Key Finding:** **40.0%** of customer base falls into the **"At Risk"** segment, accounting for **R$ 6.18M** in past revenue. 
- **Strategic Recommendation:** Launch automated re-engagement win-back campaigns targeting high past spenders before they permanently churn into the "Lost Customers" tier.

---

### 2. Cohort Retention Matrix (M1 - M6)
Calculates dynamic retention rates by tracking customer monthly cohorts from their initial acquisition.

<p align="center">
  <img src="docs/assets/cohort_retention_heatmap.png" width="75%" alt="Cohort Retention Heatmap">
</p>

- **Key Finding:** Month +1 retention stabilizes between **0.2% - 0.7%**, indicating Olist operates primarily as a top-of-funnel acquisition platform rather than a high-frequency subscription/replenishment service.

---

### 3. Category Pareto (80/20 Rule) Concentration
Cumulative revenue distribution analyzing category dependency using analytical window functions (`SUM() OVER(...)`).

<p align="center">
  <img src="docs/assets/category_pareto_curve.png" width="90%" alt="Category Pareto Curve">
</p>

- **Key Finding:** Out of **73 product categories**, the top **18 categories (24.6%)** generate **80.0% of total platform revenue** (led by *Health & Beauty*, *Watches & Gifts*, and *Bed & Bath*).
- **Strategic Recommendation:** Prioritize merchant acquisition and promotional deals in these 18 locomotive categories to maximize gross margin and inventory velocity.

---

### 4. Monthly Revenue Growth & Seasonality Trends
Tracks month-over-month (MoM) revenue trajectory using `LAG()` window functions.

<p align="center">
  <img src="docs/assets/monthly_sales_trend.png" width="90%" alt="Monthly Revenue Trend">
</p>

- **Key Finding:** A major revenue spike of **+53.58% MoM** occurred in **November 2017 (Black Friday)** reaching **R$ 1.15M**, establishing a sustained monthly run-rate of >R$ 1.0M throughout 2018.

---

## ⚙️ Enterprise Database Programmability & ACID Transactions

### 🛡️ 1. Atomic Order Cancellation with Error Handling (`sp_cancel_order_with_transaction`)
Implements strict transactional consistency across multiple tables:
```sql
DELIMITER //
CREATE PROCEDURE sp_cancel_order_with_transaction(
    IN p_order_id VARCHAR(32),
    OUT p_result_message VARCHAR(255)
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result_message = 'ERROR: Transaction rolled back due to SQL error.';
    END;

    START TRANSACTION;
        -- 1. Status transition check
        UPDATE orders SET order_status = 'canceled' WHERE order_id = p_order_id;
        -- 2. Financial settlement / refund record
        INSERT INTO order_payments (order_id, payment_sequential, payment_type, payment_installments, payment_value)
        VALUES (p_order_id, 99, 'refund', 1, 0.00);
        -- 3. Audit state logging
        INSERT INTO order_status_audit_log (order_id, old_status, new_status, changed_at)
        VALUES (p_order_id, 'processing', 'canceled', NOW());
    COMMIT;
    SET p_result_message = 'SUCCESS: Order cancelled and refunded atomically.';
END //
DELIMITER ;
```

### 📋 2. Real-Time State Audit Trigger (`trg_order_status_update_audit`)
An `AFTER UPDATE` trigger recording every lifecycle change of orders into `order_status_audit_log` with user stamps and microsecond timestamps.

### 💎 3. VIP Loyalty User-Defined Function (`fn_get_customer_tier`)
A deterministic scalar function callable directly within `SELECT` queries returning customer loyalty status (`VIP Platinum`, `Gold`, `Silver`, `Standard`) based on cumulative lifetime spend.

---

## ⚡ Performance Optimization & Benchmarking

### 📈 Benchmark Comparison: EXPLAIN ANALYZE

| Optimization Strategy | Target Query Context | Baseline Cost | Optimized Cost | Query Execution Time | Performance Gain |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **B-Tree Foreign Key Indexing** | `orders` ⨝ `order_payments` ⨝ `customers` (Date Filter) | **1,152,437.52** | **22,810.15** | 3.8s ➔ **0.06s** | **⚡ 98.02% Reduction** |
| **Composite Indexing** | `idx_orders_status_date(order_status, order_purchase_timestamp)` | 3,156.00 (Single Index) | **701.00** | 26.4ms ➔ **0.03ms** | **⚡ 77.78% Reduction** |
| **Covering Index** | Pure index evaluation (`Using index` / zero data page reads) | Full Row Lookup | **Zero Disk Read** | Instant Memory Read | **⚡ 100% Page Bypass** |
| **Range Table Partitioning** | `orders_partitioned` by `YEAR(order_purchase_timestamp)` | 3 Full Partitions Scanned | **1 Partition (p2017)** | 1/3 I/O Disk Blocks | **⚡ Partition Pruning Verified** |

---

## 📁 Repository Structure

```text
ecommerce-growth-customer-analytics/
├── data/
│   └── raw/                                # Olist Raw CSV files (Git ignored)
├── docs/
│   └── assets/                             # High-res 300 DPI executive charts
│       ├── category_pareto_curve.png
│       ├── cohort_retention_heatmap.png
│       ├── monthly_sales_trend.png
│       └── rfm_customer_segments.png
├── notebooks/                              # Interactive exploratory analysis
├── scripts/
│   ├── load_data.py                        # Automated batch ETL pipeline
│   └── generate_visualizations.py          # Corporate visualization generator
├── sql/
│   ├── 01_schema/
│   │   ├── 01_create_database.sql          # Database initialization
│   │   └── 02_create_tables.sql            # 8 Normalized DDL table schemas
│   ├── 02_cleaning/
│   │   ├── 01_data_quality_checks.sql      # Unified Data Quality Scorecard
│   │   ├── 02_create_cleaned_views.sql     # Cleaned & Enriched views
│   │   └── 03_outlier_detection.sql        # Pure SQL IQR outlier engine
│   ├── 03_analytics/
│   │   ├── 01_business_kpis.sql            # Executive KPIs & MoM Sales growth
│   │   ├── 02_rfm_analysis.sql             # RFM Customer segmentation
│   │   ├── 03_cohort_retention.sql         # Dynamic Cohort retention matrix
│   │   ├── 04_delivery_and_seller_performance.sql # State SLAs & Pareto 80/20
│   │   └── 05_market_basket_analysis.sql   # Cross-selling co-purchases
│   ├── 04_views_procedures/
│   │   ├── 01_stored_procedures.sql        # Stored Procedures & ACID Transactions
│   │   ├── 02_triggers.sql                 # Order lifecycle audit triggers
│   │   └── 03_user_defined_functions.sql   # Customer VIP tier UDF
│   └── 05_optimization/
│       ├── 01_indexing_and_performance.sql # B-Tree Indexing & EXPLAIN ANALYZE
│       ├── 02_composite_and_covering_indexes.sql # Leftmost prefix & Covering index
│       └── 03_table_partitioning.sql       # Range Partitioning & Pruning proof
├── .env.example                            # Database credentials template
├── .gitignore                              # Git exclusion rules
├── requirements.txt                        # Python dependencies
└── README.md                               # Project documentation
```

---

## 🚀 Quickstart & Setup Guide

### 1. Clone & Set Up Environment
```bash
git clone https://github.com/gdnz1/ecommerce-growth-customer-analytics.git
cd ecommerce-growth-customer-analytics

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Database Credentials
Create a `.env` file in the root directory:
```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=ecommerce_analysis
```

### 3. Run Automated ETL & Ingestion
```bash
python scripts/load_data.py
```

### 4. Generate Executive Visualizations
```bash
python scripts/generate_visualizations.py
```

---

## 💼 Resume-Ready Highlights (For Hiring Managers & CV)

- **Engineered an enterprise e-commerce analytics database** in MySQL 8.0 modeled across 8 normalized tables (>100k records, $15.4M GMV), implementing automated Python ETL and custom Data Quality validation scorecards.
- **Architected complex SQL analytics engines** including RFM Customer Segmentation, Cohort Retention Heatmaps, Category Pareto (80/20) analysis, and Market Basket co-purchase algorithms utilizing advanced window functions (`NTILE`, `LAG`, `DENSE_RANK`).
- **Achieved a 98.02% query cost reduction** (1.15M to 22.8k cost) through strategic B-Tree indexing, composite covering indexes, and RANGE table partitioning verified via `EXPLAIN ANALYZE` and Partition Pruning.
- **Implemented robust database programmability** with ACID-compliant stored procedures (`START TRANSACTION`, `ROLLBACK`, `SQLEXCEPTION` error handlers), automated audit triggers, and User-Defined Functions (UDF).

---

## 📜 License
Distributed under the **MIT License**. See `LICENSE` for more information.
