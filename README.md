# E-commerce growth and customer analytics

SQL analysis of the public [Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) dataset: about 100k orders placed in Brazil between 2016 and 2018. The project covers the schema, data loading, data quality checks, customer and revenue analysis, and query optimization.

**Built with:** MySQL 8.0, Python (pandas, SQLAlchemy)

## What it covers

- **Schema and loading:** 8 related tables with foreign keys, loaded from CSV with a Python script
- **Data quality:** missing and inconsistent value checks, price outliers with the IQR method, cleaned views
- **Analysis:** RFM segmentation, cohort retention, Pareto analysis, delivery performance, products bought together
- **Database programming:** stored procedures with transactions, an audit trigger, a user-defined function
- **Optimization:** single-column, composite and covering indexes, and range partitioning, checked with `EXPLAIN` and `EXPLAIN ANALYZE`

## Database schema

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

## Findings

### RFM customer segments

Customers are scored on recency, frequency and monetary value with `NTILE(5)`.

<p align="center">
  <img src="docs/assets/rfm_customer_segments.png" width="90%" alt="RFM customer segments">
</p>

40.0% of customers fall into the "At Risk" segment. They account for R$ 6.18M of past revenue, so they are the natural first group for a win-back campaign.

### Cohort retention

Customers are grouped by the month of their first order and followed for six months.

<p align="center">
  <img src="docs/assets/cohort_retention_heatmap.png" width="75%" alt="Cohort retention heatmap">
</p>

Only 0.2% to 0.7% of customers order again in the following month. Growth in this period came almost entirely from new customers.

### Revenue by category

Cumulative revenue share per category, calculated with `SUM() OVER (...)`.

<p align="center">
  <img src="docs/assets/category_pareto_curve.png" width="90%" alt="Category Pareto curve">
</p>

18 of 73 categories (24.6%) bring in 80% of revenue, led by Health & Beauty, Watches & Gifts, and Bed & Bath.

### Monthly revenue

Month-over-month change, calculated with `LAG()`.

<p align="center">
  <img src="docs/assets/monthly_sales_trend.png" width="90%" alt="Monthly revenue trend">
</p>

Revenue rose 53.58% in November 2017, the month of Black Friday, and reached R$ 1.15M.

## Procedures, trigger and function

- `sp_get_monthly_executive_report`: orders, revenue, average order value and delay rate for a given month
- `sp_cancel_order_with_transaction`: cancels an order in a transaction. The trigger below writes the log record in the same transaction, so both are rolled back if either step fails
- `trg_order_status_update_audit`: records every order status change in `order_status_audit_log`
- `fn_get_customer_tier`: returns a customer's tier (VIP Platinum, Gold, Silver, Standard) from their total spending on delivered orders

## Query optimization

Costs are the MySQL optimizer's estimates. Times were measured on a local machine.

| Change | Query | Cost before | Cost after | Time |
| :-- | :-- | --: | --: | :-- |
| Indexes on dates and join columns | `orders` joined with `customers`, one month, one state | 1,152,437.52 | 22,810.15 | 3.8 s to 0.06 s |
| Composite index on `(order_status, order_purchase_timestamp)` | `orders` filtered by status and date | 3,156.00 | 701.00 | 26.4 ms to 0.03 ms |

The scripts also show two other cases:

- **Leftmost prefix rule:** the composite index is used when the query filters on `order_status`, and skipped when it filters only on the date.
- **Partition pruning:** `orders_partitioned` is split by year, and a query for 2017 reads only the `p2017` partition.

## Repository structure

```text
├── docs/assets/              Charts used in this README
├── scripts/
│   ├── load_data.py          Loads the CSV files into MySQL
│   └── generate_visualizations.py
├── sql/
│   ├── 01_schema/            Database and tables
│   ├── 02_cleaning/          Quality checks, cleaned views, outliers
│   ├── 03_analytics/         KPIs, RFM, cohorts, delivery, basket analysis
│   ├── 04_views_procedures/  Procedures, trigger, function
│   └── 05_optimization/      Indexes and partitioning
├── .env.example
└── requirements.txt
```

## Setup

1. Clone the repository and install the dependencies:

   ```bash
   git clone https://github.com/gdnz1/ecommerce-growth-customer-analytics.git
   cd ecommerce-growth-customer-analytics
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Download the Olist CSV files into `data/raw/`.
3. Copy `.env.example` to `.env` and enter your MySQL credentials.
4. Run `sql/01_schema/01_create_database.sql`, then create the tables and load the data:

   ```bash
   python scripts/load_data.py
   ```

5. Run the files in `sql/02_cleaning/` through `sql/05_optimization/` in order, but run `02_triggers.sql` before `01_stored_procedures.sql`, because the cancellation procedure relies on the trigger. To recreate the charts:

   ```bash
   python scripts/generate_visualizations.py
   ```

## License

[MIT](LICENSE)
